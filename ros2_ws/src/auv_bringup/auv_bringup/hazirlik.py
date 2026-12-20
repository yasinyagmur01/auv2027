#!/usr/bin/env python3
"""hazirlik — saha hazirlik kontrolu. SALT OKUMA.

Bu arac hicbir sey GONDERMEZ: ARM etmez, kip degistirmez, parametre yazmaz,
motor dondurmez. Yalniz dinler ve ne gordugunu soyler. Suya girmeden once ve
her denemeden once kosturulur.

    ros2 run auv_bringup hazirlik
    ros2 run auv_bringup hazirlik --gorev yarisma_gorevi

Cikti sonunda tek satirlik hukum: HAZIR ya da SORUN. Sorun varsa her biri tek
satirda, ne oldugu ve ne yapilacagi ile.
"""

import argparse
import sys
import time

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from std_srvs.srv import Trigger

from auv_msgs.msg import (
    Attitude, Battery, Capabilities, EkfStatus, FcState, ManualCommand,
    MissionState, Pose2D, VerticalState,
)

BEKLEME_S = 6.0


class Hazirlik(Node):

    def __init__(self):
        super().__init__('hazirlik')
        qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.son = {}
        self.sayac = {}

        def kaydet(ad):
            def _cb(msg):
                self.son[ad] = msg
                self.sayac[ad] = self.sayac.get(ad, 0) + 1
            return _cb

        self.create_subscription(FcState, '/auv/fc/state', kaydet('fc'), 10)
        self.create_subscription(Attitude, '/auv/fc/attitude', kaydet('att'), qos)
        self.create_subscription(Battery, '/auv/fc/battery', kaydet('batt'), qos)
        self.create_subscription(EkfStatus, '/auv/fc/ekf', kaydet('ekf'), qos)
        self.create_subscription(Capabilities, '/auv/capabilities', kaydet('caps'), 10)
        self.create_subscription(VerticalState, '/auv/state/vertical', kaydet('vert'), qos)
        self.create_subscription(Pose2D, '/auv/state/pose', kaydet('pose'), qos)
        self.create_subscription(ManualCommand, '/auv/cmd/manual/active',
                                 kaydet('active'), qos)
        self.create_subscription(MissionState, '/auv/mission/state', kaydet('mission'), 10)


def _satir(durum, metin):
    isaret = {'ok': '  OK  ', 'uyari': ' UYARI', 'hata': ' HATA ', 'bilgi': ' bilgi'}[durum]
    print('[%s] %s' % (isaret, metin))


def main(args=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--gorev', default='', help='kontrol edilecek gorev adi (bilgi amacli)')
    ap.add_argument('--bekle', type=float, default=BEKLEME_S)
    a, ros_args = ap.parse_known_args()

    rclpy.init(args=ros_args)
    node = Hazirlik()
    t0 = time.monotonic()
    while rclpy.ok() and (time.monotonic() - t0) < a.bekle:
        rclpy.spin_once(node, timeout_sec=0.2)

    sorunlar = []
    uyarilar = []

    print('')
    print('=== Yigin ===')
    beklenen = {
        'fc': '/auv/fc/state', 'att': '/auv/fc/attitude', 'caps': '/auv/capabilities',
        'vert': '/auv/state/vertical', 'pose': '/auv/state/pose',
        'active': '/auv/cmd/manual/active', 'mission': '/auv/mission/state',
    }
    for ad, topic in beklenen.items():
        n = node.sayac.get(ad, 0)
        if n == 0:
            _satir('hata', '%s: hic mesaj gelmedi' % topic)
            sorunlar.append('%s sessiz - ilgili dugum calismiyor olabilir '
                            '(ros2 node list ile bakin)' % topic)
        else:
            _satir('ok', '%s: %d mesaj' % (topic, n))

    print('')
    print('=== Otopilot ===')
    fc = node.son.get('fc')
    if fc is None:
        _satir('hata', 'FC durumu okunamadi')
        sorunlar.append('FC durumu yok - mavlink-router calisiyor mu? '
                        '(systemctl is-active mavlink-router)')
    else:
        if fc.connected:
            _satir('ok', 'baglanti var, link yasi %.2f s' % fc.link_age_s)
        else:
            _satir('hata', 'FC baglantisi YOK, link yasi %.1f s' % fc.link_age_s)
            sorunlar.append('FC baglantisi yok - HABERLESME.md ariza bulma sirasi')
        _satir('bilgi', 'sysid=%d kip=%s armed=%s' % (fc.sysid, fc.mode, fc.armed))
        if fc.armed:
            _satir('uyari', 'ARAC SU AN ARM DURUMDA')
            uyarilar.append('Arac ARM durumda. Yanina yaklasmadan once DISARM edin.')

    print('')
    print('=== Yetenekler ===')
    caps = node.son.get('caps')
    if caps is None:
        _satir('hata', 'yetenek bilgisi yok')
        sorunlar.append('/auv/capabilities sessiz - kopru calismiyor')
    else:
        for ad in ('attitude', 'heading', 'depth', 'altitude', 'position',
                   'camera', 'battery'):
            var = getattr(caps, ad)
            _satir('ok' if var else 'bilgi', '%-9s %s' % (ad, 'var' if var else 'YOK'))
        if not caps.attitude or not caps.heading:
            sorunlar.append('attitude ya da heading yok - hicbir hareket adimi '
                            'calismaz. FC baglantisini ve AHRS sagligini kontrol edin.')

    print('')
    print('=== Durum kestirimi ===')
    vert = node.son.get('vert')
    if vert is not None:
        for ad, s in (('derinlik', vert.depth_m), ('irtifa', vert.altitude_m),
                      ('dikey hiz', vert.vertical_speed_mps)):
            if s.valid:
                _satir('ok', '%-9s %.3f' % (ad, s.value))
            else:
                _satir('bilgi', '%-9s gecersiz (%s)' % (ad, s.reason))
    pose = node.son.get('pose')
    if pose is not None:
        _satir('ok' if pose.valid else 'bilgi',
               'konum x=%.2f y=%.2f yaw=%.1f derece valid=%s origin=%s'
               % (pose.x_m, pose.y_m, pose.yaw_rad * 57.29577951308232,
                  pose.valid, pose.origin_valid))
    ekf = node.son.get('ekf')
    if ekf is not None:
        if ekf.const_pos_mode:
            _satir('bilgi', 'EKF CONST_POS_MODE: yatay konum kestirimi yok')
        _satir('ok' if ekf.attitude_valid else 'hata',
               'EKF attitude=%s pos_horiz=%s pos_vert=%s'
               % (ekf.attitude_valid, ekf.pos_horiz_valid, ekf.pos_vert_valid))
        if not ekf.attitude_valid:
            sorunlar.append('EKF attitude gecersiz - arac hareket ettirilmemeli')

    print('')
    print('=== Emniyet ===')
    batt = node.son.get('batt')
    if batt is None or not batt.valid:
        neden = batt.reason if batt is not None else 'veri yok'
        _satir('uyari', 'batarya izlenmiyor (%s)' % neden)
        uyarilar.append('Batarya gerilimi gorunmuyor (%s). Suda gerilim '
                        'izlenemeyecek; sureyi elle sinirlayin.' % neden)
    else:
        _satir('ok', 'batarya %.2f V, %.1f A' % (batt.voltage_v, batt.current_a))
        if batt.voltage_v > 50.0:
            sorunlar.append('Batarya 50 V ustunde - sartname 7.2.2 siniri asiliyor')

    active = node.son.get('active')
    if active is not None:
        _satir('ok' if active.neutral else 'uyari',
               'aktif komut kaynagi=%s notr=%s' % (active.source, active.neutral))
        if not active.neutral:
            uyarilar.append('Aktif komut notr degil (kaynak=%s). Bir dugum su an '
                            'itis komutu veriyor.' % active.source)

    print('')
    print('=== Gorev ===')
    ms = node.son.get('mission')
    if ms is not None:
        _satir('bilgi', '%s: %d adim, faz=%d'
               % (ms.mission_name or '(yuklu degil)', ms.step_count, ms.phase))
        if ms.abort_reason:
            _satir('uyari', 'son iptal sebebi: %s' % ms.abort_reason)

    istemci = node.create_client(Trigger, '/auv/mission/check')
    if istemci.wait_for_service(timeout_sec=3.0):
        gelecek = istemci.call_async(Trigger.Request())
        rclpy.spin_until_future_complete(node, gelecek, timeout_sec=5.0)
        if gelecek.done() and gelecek.result() is not None:
            r = gelecek.result()
            _satir('ok' if r.success else 'uyari', 'hazirlik: %s' % r.message)
            if not r.success:
                uyarilar.append('Yuklu gorev baslatilamaz: %s' % r.message)
        else:
            _satir('uyari', '/auv/mission/check yanit vermedi')
    else:
        _satir('uyari', '/auv/mission/check servisi yok - gorev dugumu calismiyor')
        uyarilar.append('Gorev dugumu calismiyor.')

    node.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()

    print('')
    print('=' * 64)
    if sorunlar:
        print('SORUN')
        for s in sorunlar:
            print('  - ' + s)
    for u in uyarilar:
        print('  ! ' + u)
    if not sorunlar:
        print('HAZIR' if not uyarilar else 'HAZIR (uyarilarla)')
    print('=' * 64)
    return 1 if sorunlar else 0


if __name__ == '__main__':
    sys.exit(main())
