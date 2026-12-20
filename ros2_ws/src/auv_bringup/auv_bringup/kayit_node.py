#!/usr/bin/env python3
"""kayit_node — saha kosusunu auv_sim'in okuyabilecegi bicimde kaydeder.

NEDEN: simulatorun dogrulanabilmesi icin gercek aractan olculmus bir kosu
gerekiyor. Simulator kendi ciktisini `# source: sim` ile etiketliyor ve her
kosuya bir meta.json koyuyor; bu dugum ayni semayi `source: real` ile yazar,
boylece iki veri asla karismaz (sartname 7.3.2.3: simule veri tespiti mac
puanini sifirlar).

UC DOSYA yazilir, her kosu icin ayri klasore:

  olcum.csv            auv_sim sutun semasi. OLCULMEYEN SUTUN BOS BIRAKILIR.
  olcum.csv.meta.json  hangi sutun gercekten olculdu, hangisi yok ve NEDEN.
  ham.jsonl            her ornegin tam hali: valid bayraklari, reason metinleri,
                       komut kaynagi, gorev adimi. Gurultulu veriyi sonradan
                       ayiklamak icin asil kaynak budur.

SIFIR YERINE BOS: olculmeyen bir buyukluge 0 yazmak yalan olur — duran bir arac
ile olcemedigimiz bir arac ayni gorunur. K1 kurali (docs/MIMARI.md).
"""

import json
import math
import os
import time
from datetime import datetime, timezone

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy

from auv_msgs.msg import (Attitude, Capabilities, FcState, ManualCommand,
                          MissionState, Pose2D, VerticalState)

# auv_sim/uwsim/io/logger.py ile AYNI sira. Degistirilmez: simulator bu sirayi
# bekliyor ve meta.json'daki columns listesi bununla karsilastiriliyor.
DURUM_SUTUNLARI = ("x", "y", "z", "qw", "qx", "qy", "qz",
                   "u", "v", "w", "p", "q", "r")
# Verdigimiz komut. Simulatoru ayni girdiyle surup ciktiyi karsilastirmak icin.
KOMUT_SUTUNLARI = ("cmd_forward", "cmd_lateral", "cmd_vertical", "cmd_yaw")

# Hangi sutun bugun olculebiliyor, olculemiyorsa NEDEN. meta.json'a aynen gider.
SUTUN_KAYNAGI = {
    "x": "dead_reckoning (hiz tablosu KALIBRE EDILMEDI, buyuklugu guvenilmez)",
    "y": "dead_reckoning (hiz tablosu KALIBRE EDILMEDI, buyuklugu guvenilmez)",
    "z": "harici barometre (Bar30)",
    "qw": "ATTITUDE", "qx": "ATTITUDE", "qy": "ATTITUDE", "qz": "ATTITUDE",
    "u": "olculmuyor - DVL ya da kalibre hiz tablosu yok",
    "v": "olculmuyor - DVL ya da kalibre hiz tablosu yok",
    "w": "dikey hiz, harici barometrenin turevi",
    "p": "ATTITUDE rollspeed", "q": "ATTITUDE pitchspeed", "r": "ATTITUDE yawspeed",
}


def rpy_to_quat(roll, pitch, yaw):
    """Gerekli, cunku auv_sim yonelimi kuaterniyonla tutuyor, Euler ile degil."""
    cr, sr = math.cos(roll * 0.5), math.sin(roll * 0.5)
    cp, sp = math.cos(pitch * 0.5), math.sin(pitch * 0.5)
    cy, sy = math.cos(yaw * 0.5), math.sin(yaw * 0.5)
    return (cr * cp * cy + sr * sp * sy,
            sr * cp * cy - cr * sp * sy,
            cr * sp * cy + sr * cp * sy,
            cr * cp * sy - sr * sp * cy)


class KayitNode(Node):

    def __init__(self):
        super().__init__('kayit')
        self.declare_parameter('rate_hz', 20.0)
        self.declare_parameter('dizin', '')
        self.declare_parameter('etiket', '')
        self.declare_parameter('havuz_derinligi_m', 0.0)   # 0 = bilinmiyor
        self.declare_parameter('su_yogunlugu_kgm3', 997.0)

        hz = float(self.get_parameter('rate_hz').value)
        kok = self.get_parameter('dizin').value or os.path.expanduser(
            '~/auv2027/logs/kayit')
        etiket = self.get_parameter('etiket').value
        self.havuz = float(self.get_parameter('havuz_derinligi_m').value)
        self.rho = float(self.get_parameter('su_yogunlugu_kgm3').value)

        ad = datetime.now().strftime('%Y%m%d_%H%M%S')
        if etiket:
            ad += '_' + str(etiket).replace(' ', '_')
        self.dizin = os.path.join(kok, ad)
        os.makedirs(self.dizin, exist_ok=True)

        self.t0 = time.monotonic()
        self.satir = 0
        # Hangi sutuna gercekten deger yazildi. meta.json bunu kullanir:
        # caps 'var' dese bile sutun bos kaldiysa 'olculdu' demek yalan olur.
        self.yazilan = {c: 0 for c in DURUM_SUTUNLARI}
        self._son_gorev = None

        # Her durum mesajinin SON hali. Ornekleme ZOH: simulatorun log_interval
        # mantigiyla ayni, boylece iki veri ayni sekilde ornekli olur.
        self.att = None
        self.vert = None
        self.pose = None
        self.cmd = None
        self.caps = None
        self.fc = None
        self.gorev = None

        # HEPSI BEST_EFFORT. Kural tek yonlu: BEST_EFFORT abone hem RELIABLE hem
        # BEST_EFFORT yayinciyla eslesir, ama RELIABLE abone BEST_EFFORT
        # yayinciyla ESLESMEZ ve bu SESSIZCE olur — hata yok, uyari yok, veri
        # yok. /auv/state/vertical ve /auv/state/pose BEST_EFFORT yayinlaniyor;
        # burada RELIABLE abone olundugu icin z, w, x, y sutunlari bos kaldi,
        # meta.json ise caps'e bakip "olculdu" dedi. Kaydedici icin best-effort
        # zaten dogru secim: kaybolan tek ornek onemsiz.
        be = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.create_subscription(Attitude, '/auv/fc/attitude', self._att, be)
        self.create_subscription(VerticalState, '/auv/state/vertical', self._vert, be)
        self.create_subscription(Pose2D, '/auv/state/pose', self._pose, be)
        self.create_subscription(ManualCommand, '/auv/cmd/manual/active', self._cmd, be)
        self.create_subscription(Capabilities, '/auv/capabilities', self._caps, be)
        self.create_subscription(FcState, '/auv/fc/state', self._fc, be)
        self.create_subscription(MissionState, '/auv/mission/state', self._gorev_cb, be)

        self.csv = open(os.path.join(self.dizin, 'olcum.csv'), 'w',
                        encoding='utf-8', newline='\n')
        self.csv.write('# source: real\n')
        self.csv.write(','.join(('t',) + DURUM_SUTUNLARI + KOMUT_SUTUNLARI) + '\n')
        self.ham = open(os.path.join(self.dizin, 'ham.jsonl'), 'w', encoding='utf-8')

        self.create_timer(1.0 / hz, self._ornekle)
        self.create_timer(5.0, self._meta_yaz)        # cokmede son hali kalsin
        self.get_logger().info('kayit basladi: %s' % self.dizin)

    # --- abonelikler ---
    def _att(self, m): self.att = m
    def _vert(self, m): self.vert = m
    def _pose(self, m): self.pose = m
    def _cmd(self, m): self.cmd = m
    def _caps(self, m): self.caps = m
    def _fc(self, m): self.fc = m

    def _gorev_cb(self, m):
        self.gorev = m
        imza = (m.phase, m.step_index, m.step_name)
        if imza != self._son_gorev:
            self._son_gorev = imza
            self.ham.write(json.dumps({
                'tur': 'gorev_olayi', 't': round(time.monotonic() - self.t0, 4),
                'faz': int(m.phase), 'adim': int(m.step_index),
                'adim_adi': m.step_name, 'gorev': m.mission_name,
                'iptal_nedeni': m.abort_reason,
            }, ensure_ascii=False) + '\n')

    # --- ornekleme ---
    def _ornekle(self):
        t = time.monotonic() - self.t0
        d = {k: None for k in DURUM_SUTUNLARI}

        if self.att is not None and self.att.valid:
            qw, qx, qy, qz = rpy_to_quat(self.att.roll, self.att.pitch, self.att.yaw)
            d.update(qw=qw, qx=qx, qy=qy, qz=qz,
                     p=self.att.rollspeed, q=self.att.pitchspeed,
                     r=self.att.yawspeed)
        if self.vert is not None:
            if self.vert.depth_m.valid:
                d['z'] = self.vert.depth_m.value
            if self.vert.vertical_speed_mps.valid:
                # auv_sim'de w gemi ekseninde ASAGI +, bizim dikey hiz YUKARI +
                d['w'] = -self.vert.vertical_speed_mps.value
        if self.pose is not None and self.pose.valid:
            # EKSEN CEVRIMI, atlanirsa simulasyon dogrulamasi SESSIZCE bozulur.
            # Bu depo bastan sona x=DOGU, y=KUZEY kullaniyor (geo.py'deki
            # offset_to_latlon(lat, lon, x_east_m, y_north_m) imzasi, dr_node ve
            # mission_node hepsi boyle). auv_sim ise NED: x=KUZEY, y=DOGU
            # (SIM_SPEC.md). Ayni ada sahip sutunlar FARKLI buyukluk, o yuzden
            # yer degistiriyorlar.
            d['x'] = self.pose.y_m      # sim x = kuzey  <- bizim y
            d['y'] = self.pose.x_m      # sim y = dogu   <- bizim x

        k = (0.0, 0.0, 0.0, 0.0)
        if self.cmd is not None:
            k = (self.cmd.forward, self.cmd.lateral, self.cmd.vertical, self.cmd.yaw)

        for c in DURUM_SUTUNLARI:
            if d[c] is not None:
                self.yazilan[c] += 1
        hucre = ['%.17g' % t]
        hucre += ['' if d[c] is None else '%.17g' % d[c] for c in DURUM_SUTUNLARI]
        hucre += ['%.17g' % v for v in k]
        self.csv.write(','.join(hucre) + '\n')
        self.satir += 1
        if self.satir % 20 == 0:
            self.csv.flush()

        # Ham kayit: CSV'nin anlatamadigi her sey. Gurultulu veriyi sonradan
        # ayiklarken asil kaynak bu.
        h = {'t': round(t, 4)}
        if self.att is not None:
            h['attitude'] = {'roll': self.att.roll, 'pitch': self.att.pitch,
                             'yaw': self.att.yaw, 'valid': bool(self.att.valid),
                             'reason': self.att.reason}
        if self.vert is not None:
            h['dikey'] = {
                'derinlik': {'v': self.vert.depth_m.value,
                             'valid': bool(self.vert.depth_m.valid),
                             'reason': self.vert.depth_m.reason},
                'irtifa': {'v': self.vert.altitude_m.value,
                           'valid': bool(self.vert.altitude_m.valid),
                           'reason': self.vert.altitude_m.reason},
            }
        if self.pose is not None:
            h['konum'] = {'x': self.pose.x_m, 'y': self.pose.y_m,
                          'yaw': self.pose.yaw_rad, 'valid': bool(self.pose.valid),
                          'origin': bool(self.pose.origin_valid),
                          'kestirici': self.pose.estimator,
                          'reason': self.pose.reason}
        if self.cmd is not None:
            h['komut'] = {'kaynak': self.cmd.source, 'forward': self.cmd.forward,
                          'lateral': self.cmd.lateral, 'vertical': self.cmd.vertical,
                          'yaw': self.cmd.yaw, 'notr': bool(self.cmd.neutral)}
        if self.fc is not None:
            h['fc'] = {'armed': bool(self.fc.armed), 'kip': self.fc.mode,
                       'bagli': bool(self.fc.connected),
                       'link_yasi': self.fc.link_age_s}
        self.ham.write(json.dumps(h, ensure_ascii=False) + '\n')
        if self.satir % 20 == 0:
            self.ham.flush()

    # --- meta ---
    def _meta_yaz(self):
        # Olcut: sutuna GERCEKTEN deger yazildi mi. Yetenek bayragina bakmak
        # yanlisti — caps 'depth var' derken QoS uyusmazligi yuzunden z sutunu
        # bastan sona bos kalmisti ve meta.json 'olculdu' diyordu.
        olculen, eksik = [], {}
        for c in DURUM_SUTUNLARI:
            n = self.yazilan.get(c, 0)
            if n > 0:
                olculen.append(c)
            else:
                eksik[c] = SUTUN_KAYNAGI.get(c, 'olculmuyor')
        kismi = {c: n for c, n in self.yazilan.items()
                 if 0 < n < self.satir}

        meta = {
            'source': 'real',           # auv_sim 'sim' yazar; ikisi karismasin
            'columns': list(('t',) + DURUM_SUTUNLARI + KOMUT_SUTUNLARI),
            'olculen_sutunlar': olculen,
            'eksik_sutunlar': eksik,
            'dolu_hucre_sayisi': dict(self.yazilan),
            'kismi_sutunlar': kismi,      # kosunun bir kisminda veri yok

            'sutun_kaynagi': SUTUN_KAYNAGI,
            'bos_hucre_anlami': 'olculmedi. SIFIR DEGIL: duran arac ile '
                                'olcemedigimiz arac ayni gorunmesin.',
            'eksen_kurallari': {
                'cerceve': 'NED — x kuzey, y dogu, z asagi (auv_sim SIM_SPEC.md)',
                'uyari': 'Bu depo kendi icinde x=DOGU, y=KUZEY kullanir '
                         '(geo.py, dr_node, mission_node). Bu dosyaya '
                         'yazilirken x ve y YER DEGISTIRIR. /auv/state/pose '
                         'ile bu CSV dogrudan karsilastirilmaz.',
            },
            'isaret_kurallari': {
                'z': 'asagi +  (derinlik)',
                'w': 'asagi +  (/auv/state/vertical yukari + yayinlar, isareti '
                     'cevrildi)',
                'cmd_vertical': 'yukari +  (ROS sozlesmesi, cevrilmedi)',
            },
            'environment': {'name': 'pool', 'rho': self.rho, 'g': 9.80665,
                            'flat_depth': self.havuz or None},
            'vehicle': {'name': 'auv2027', 'frame_config': 'vectored_6dof'},
            'run': {
                'n_rows': self.satir,
                'log_interval': 1.0 / float(self.get_parameter('rate_hz').value),
                'duration': round(time.monotonic() - self.t0, 3),
                'started_utc': datetime.fromtimestamp(
                    time.time() - (time.monotonic() - self.t0),
                    timezone.utc).isoformat(),
            },
            'uyarilar': [
                'Jetson saati RTC pili yuzunden yanlis olabilir; t sutunu '
                'monotonic saattir ve kosu basindan itibaren saniyedir, '
                'duvar saatinden bagimsizdir.',
                'x ve y dead reckoning; hiz tablosu havuzda olculmeden '
                'buyuklukleri guvenilmez, yalniz sekil/egilim anlamlidir.',
            ],
        }
        if self.gorev is not None:
            meta['run']['mission'] = self.gorev.mission_name
        yol = os.path.join(self.dizin, 'olcum.csv.meta.json')
        with open(yol, 'w', encoding='utf-8') as f:
            json.dump(meta, f, ensure_ascii=False, indent=2, sort_keys=True)

    def kapat(self):
        self._meta_yaz()
        for f in (self.csv, self.ham):
            try:
                f.flush()
                f.close()
            except Exception:
                pass
        self.get_logger().info('kayit kapandi: %s (%d satir)'
                               % (self.dizin, self.satir))


def main(args=None):
    rclpy.init(args=args)
    n = KayitNode()
    try:
        rclpy.spin(n)
    except KeyboardInterrupt:
        pass
    finally:
        n.kapat()
        n.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
