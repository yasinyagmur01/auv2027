#!/usr/bin/env python3
"""mission_node — gorev FSM'i ve on kosul kapilari.

docs/MIMARI.md:
  K2  Her adim requires ilan eder. Gerekli yetenek yoksa adim BASLAMAZ ve
      calisirken duserse adim DURUR. Sessizce devam etmek ve "basarili" donmek
      yasak.
  K4  Her adimin zaman asimi vardir; asilirsa gorev ABORTED'a gider.
  K6  Yer istasyonundan yalniz Baslat ve Iptal gelir (sartname 7.2.3).

Gorev YAML'dan yuklenir. Hedefler (kare merkezleri, varis noktasi) maçtan once
verilir (sartname 7.2.1) ve ayni YAML'da tutulur.
"""

import math
import time

import rclpy
import yaml
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from std_srvs.srv import Trigger

from auv_control.holds import AltitudeHold, HeadingHold
from auv_msgs.msg import (
    ArmRequest, Attitude, Capabilities, FcState, ManualCommand, MissionEvent,
    MissionState, ModeRequest, Pose2D, StatusText, VerticalState,
)
from auv_state.geo import bearing_distance

from .steps import ADIM_KAYDI, DONE, FAILED, RUNNING


class Context:
    """Adimlarin gordugu durum ve eylem yuzeyi.

    Adimlar ROS'u dogrudan gormez: test edilebilirlik ve tek yazar disiplini
    (K3) icin her sey buradan gecer.
    """

    def __init__(self, heading, altitude_hold):
        self.heading = heading
        self.altitude_hold = altitude_hold
        self.targets = {}
        self.message = ''

        self.yaw = 0.0
        self.armed = False
        self.mode = ''
        self.depth = 0.0
        self.depth_valid = False
        self.depth_reason = 'veri_gelmedi'
        self.altitude = 0.0
        self.altitude_valid = False
        self.altitude_reason = 'veri_gelmedi'
        self.origin_valid = False
        self.origin_lat = 0.0
        self.origin_lon = 0.0
        self.est_lat = 0.0
        self.est_lon = 0.0

        self._axes = (0.0, 0.0, 0.0, 0.0)
        self._arm_request = None
        self._mode_request = None
        self._events = []

    def set_axes(self, forward, lateral, vertical, yaw):
        self._axes = (float(forward), float(lateral), float(vertical), float(yaw))

    def request_arm(self, arm):
        self._arm_request = bool(arm)

    def request_mode(self, mode):
        self._mode_request = str(mode)

    def event(self, kind, label='', note=''):
        self._events.append((kind, label, note))

    def bearing_distance_to(self, hedef):
        """hedef: (lat, lon). (kerteriz_derece, mesafe_m) doner."""
        return bearing_distance(self.est_lat, self.est_lon, hedef[0], hedef[1])


class MissionNode(Node):

    def __init__(self):
        super().__init__('mission')

        self.declare_parameter('rate_hz', 10.0)
        self.declare_parameter('mission_file', '')
        self.declare_parameter('autostart', False)
        self.declare_parameter('stale_after_s', 1.0)
        self.declare_parameter('heading_kp', 0.8)
        self.declare_parameter('heading_ki', 0.05)
        self.declare_parameter('heading_kd', 0.15)

        self.stale = float(self.get_parameter('stale_after_s').value)
        self.ctx = Context(
            HeadingHold(float(self.get_parameter('heading_kp').value),
                        float(self.get_parameter('heading_ki').value),
                        float(self.get_parameter('heading_kd').value)),
            AltitudeHold())

        self._caps = None
        self._caps_t = None
        self._att_t = None
        self._steps = []
        self._mission_name = ''
        self._index = -1
        self._phase = MissionState.PHASE_IDLE
        self._step_t0 = None
        self._mission_t0 = None
        self._abort_reason = ''
        self._blocked_by = []
        self._son_tick = None

        qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.create_subscription(Attitude, '/auv/fc/attitude', self._on_att, qos)
        self.create_subscription(VerticalState, '/auv/state/vertical', self._on_vert, qos)
        self.create_subscription(Pose2D, '/auv/state/pose', self._on_pose, qos)
        self.create_subscription(FcState, '/auv/fc/state', self._on_fc, 10)
        self.create_subscription(Capabilities, '/auv/capabilities', self._on_caps, 10)

        self.pub_cmd = self.create_publisher(ManualCommand, '/auv/cmd/manual/mission', qos)
        self.pub_state = self.create_publisher(MissionState, '/auv/mission/state', 10)
        self.pub_event = self.create_publisher(MissionEvent, '/auv/mission/event', 10)
        self.pub_arm = self.create_publisher(ArmRequest, '/auv/cmd/arm', 10)
        self.pub_mode = self.create_publisher(ModeRequest, '/auv/cmd/mode', 10)
        self.pub_text = self.create_publisher(StatusText, '/auv/fc/text', 10)

        # Sartname 7.2.3: KKY'de Gorevi Baslat ve Iptal Et butonlari zorunlu.
        self.create_service(Trigger, '/auv/mission/start', self._srv_start)
        self.create_service(Trigger, '/auv/mission/abort', self._srv_abort)
        # Hazirlik kontrolu: gorev baslatilabilir mi, HICBIR SEY YAPMADAN soyler.
        # Sahada gerekli: hakem baslata basmadan once KKY hazir oldugunu
        # gostermeli (sartname 7.1.4 Komuta Kontrol Yeterlilik Testi), ve ARM
        # etmeden kontrol edebilmek emniyet acisindan sart.
        self.create_service(Trigger, '/auv/mission/check', self._srv_check)

        yol = str(self.get_parameter('mission_file').value)
        if yol:
            try:
                self.load_mission(yol)
            except Exception as e:
                self.get_logger().error('gorev yuklenemedi: %s' % e)

        self.create_timer(1.0 / max(1.0, float(self.get_parameter('rate_hz').value)),
                          self._tick)

        if bool(self.get_parameter('autostart').value) and self._steps:
            self.get_logger().warn('autostart acik: gorev kendiliginden baslayacak')
            self._start()

    # ---- gorev yukleme -----------------------------------------------------

    def load_mission(self, yol):
        with open(yol, 'r', encoding='utf-8') as f:
            veri = yaml.safe_load(f) or {}
        self._mission_name = str(veri.get('name', yol))
        self.ctx.targets = {
            str(k): (float(v[0]), float(v[1]))
            for k, v in (veri.get('targets') or {}).items()
        }
        adimlar = []
        for i, ham in enumerate(veri.get('steps') or []):
            if not isinstance(ham, dict) or len(ham) != 1:
                raise ValueError('adim %d: her adim tek anahtarli bir sozluk olmali' % i)
            (tur, args), = ham.items()
            sinif = ADIM_KAYDI.get(tur)
            if sinif is None:
                raise ValueError('adim %d: bilinmeyen tur %r. Gecerli: %s'
                                 % (i, tur, ', '.join(sorted(ADIM_KAYDI))))
            adimlar.append(sinif(**(args or {})))
        if not adimlar:
            raise ValueError('gorevde hic adim yok')
        self._steps = adimlar
        self.get_logger().info('gorev yuklendi: %s (%d adim, %d hedef)'
                               % (self._mission_name, len(adimlar), len(self.ctx.targets)))

    # ---- girdiler ----------------------------------------------------------

    def _on_att(self, msg: Attitude):
        if msg.valid:
            self.ctx.yaw = float(msg.yaw)
            self._att_t = time.monotonic()

    def _on_vert(self, msg: VerticalState):
        self.ctx.depth = float(msg.depth_m.value)
        self.ctx.depth_valid = bool(msg.depth_m.valid)
        self.ctx.depth_reason = msg.depth_m.reason
        self.ctx.altitude = float(msg.altitude_m.value)
        self.ctx.altitude_valid = bool(msg.altitude_m.valid)
        self.ctx.altitude_reason = msg.altitude_m.reason

    def _on_pose(self, msg: Pose2D):
        self.ctx.origin_valid = bool(msg.origin_valid)
        self.ctx.origin_lat = float(msg.origin_lat)
        self.ctx.origin_lon = float(msg.origin_lon)
        if msg.origin_valid:
            from auv_state.geo import offset_to_latlon
            self.ctx.est_lat, self.ctx.est_lon = offset_to_latlon(
                msg.origin_lat, msg.origin_lon, msg.x_m, msg.y_m)

    def _on_fc(self, msg: FcState):
        self.ctx.armed = bool(msg.armed)
        self.ctx.mode = str(msg.mode)

    def _on_caps(self, msg: Capabilities):
        self._caps = msg
        self._caps_t = time.monotonic()

    # ---- servisler ---------------------------------------------------------

    def _srv_start(self, req, res):
        if not self._steps:
            res.success, res.message = False, 'yuklu gorev yok'
            return res
        if self._phase == MissionState.PHASE_RUNNING:
            res.success, res.message = False, 'gorev zaten calisiyor'
            return res
        eksik = self._eksik_yetenekler(self._gereken_yetenekler())
        if eksik:
            # Baslatmadan once TUM gorevin ihtiyaci kontrol edilir: yarisi
            # yapilip ortada kalan bir gorev puan getirmez (sartname 7.3.2,
            # sure puani yalniz tamamlayana).
            res.success = False
            res.message = 'eksik yetenekler: %s' % ', '.join(eksik)
            self._uyar(res.message)
            return res
        self._start()
        res.success, res.message = True, 'gorev basladi: %s' % self._mission_name
        return res

    def _srv_check(self, req, res):
        """Gorev baslatilabilir mi? Hicbir sey degistirmez, ARM etmez."""
        if not self._steps:
            res.success, res.message = False, 'yuklu gorev yok'
            return res
        gereken = self._gereken_yetenekler()
        eksik = self._eksik_yetenekler(gereken)
        res.success = not eksik
        if eksik:
            res.message = ('%s: %d adim, eksik yetenekler: %s'
                           % (self._mission_name, len(self._steps), ', '.join(eksik)))
        else:
            res.message = ('%s: %d adim, gereken yetenekler karsilandi (%s)'
                           % (self._mission_name, len(self._steps),
                              ', '.join(sorted(gereken)) or 'yok'))
        return res

    def _srv_abort(self, req, res):
        if self._phase != MissionState.PHASE_RUNNING:
            res.success, res.message = False, 'calisan gorev yok'
            return res
        self._abort('operator iptali')
        res.success, res.message = True, 'gorev iptal edildi'
        return res

    # ---- FSM ---------------------------------------------------------------

    def _gereken_yetenekler(self):
        gereken = set()
        for adim in self._steps:
            gereken.update(adim.requires)
        return gereken

    def _eksik_yetenekler(self, gereken):
        now = time.monotonic()
        if self._caps is None or self._caps_t is None or (now - self._caps_t) > 3.0:
            return sorted(gereken) if gereken else ['yetenek_bilgisi_yok']
        return sorted(ad for ad in gereken if not getattr(self._caps, ad, False))

    def _start(self):
        self._index = 0
        self._phase = MissionState.PHASE_RUNNING
        self._mission_t0 = time.monotonic()
        self._abort_reason = ''
        self._blocked_by = []
        self.ctx.heading.reset()
        self.ctx.altitude_hold.reset()
        self._adima_gir()
        self.get_logger().info('gorev basladi: %s' % self._mission_name)

    def _adima_gir(self):
        self._step_t0 = time.monotonic()
        adim = self._steps[self._index]
        self.ctx.message = ''
        adim.enter(self.ctx)
        self.get_logger().info('adim %d/%d: %s'
                               % (self._index + 1, len(self._steps), adim.name))

    def _abort(self, neden):
        self._abort_reason = neden
        self._phase = MissionState.PHASE_ABORTED
        if 0 <= self._index < len(self._steps):
            try:
                self._steps[self._index].exit(self.ctx)
            except Exception as e:
                self.get_logger().warn('adim exit hatasi: %s' % e)
        self.ctx.set_axes(0.0, 0.0, 0.0, 0.0)
        # Eksenleri sifirlamak YETMEZ. MOT_SPIN_ARM=0.1, yani arac ARM kaldigi
        # surece sekiz itici de %10 gazda doner, komut notr olsa bile. Iptal
        # edilmis bir gorev araci donen pervanelerle birakmamali.
        if self.ctx.armed:
            self.ctx.request_arm(False)
        self._uyar('GOREV IPTAL: %s' % neden)

    def _uyar(self, metin):
        self.get_logger().warn(metin)
        t = StatusText()
        t.stamp = self.get_clock().now().to_msg()
        t.severity = 3
        t.text = metin
        t.source = 'mission'
        self.pub_text.publish(t)

    def _tick(self):
        now = time.monotonic()
        dt = 0.0 if self._son_tick is None else (now - self._son_tick)
        self._son_tick = now

        if self._phase == MissionState.PHASE_RUNNING:
            self._calistir(now, dt)

        self._komut_yayinla()
        self._istekleri_gonder()
        self._olaylari_gonder()
        self._durum_yayinla(now)

    def _calistir(self, now, dt):
        adim = self._steps[self._index]

        # Yetenek kapisi her cevrimde: adim calisirken sensor duserse durur.
        eksik = self._eksik_yetenekler(set(adim.requires))
        self._blocked_by = eksik
        if eksik:
            self._abort('adim "%s" icin eksik yetenek: %s' % (adim.name, ', '.join(eksik)))
            return

        # Yaw tazeligi ayrica: kerteriz tutan adimlar bayat yaw ile surulemez.
        if 'heading' in adim.requires:
            if self._att_t is None or (now - self._att_t) > self.stale:
                self._abort('adim "%s": yaw verisi bayat' % adim.name)
                return

        if (now - self._step_t0) > adim.timeout_s:
            self._abort('adim "%s" zaman asimi (%.0f s)' % (adim.name, adim.timeout_s))
            return

        try:
            sonuc = adim.update(self.ctx, dt)
        except Exception as e:
            self._abort('adim "%s" hata verdi: %s' % (adim.name, e))
            return

        if sonuc == FAILED:
            self._abort('adim "%s" basarisiz: %s' % (adim.name, adim.reason or 'sebep yok'))
            return
        if sonuc != DONE:
            return

        adim.exit(self.ctx)
        self._index += 1
        if self._index >= len(self._steps):
            self._phase = MissionState.PHASE_FINISHED
            self.ctx.set_axes(0.0, 0.0, 0.0, 0.0)
            self.get_logger().info('gorev tamamlandi: %s (%.1f s)'
                                   % (self._mission_name, now - self._mission_t0))
            return
        self._adima_gir()

    # ---- cikti --------------------------------------------------------------

    def _komut_yayinla(self):
        """Gorev komutu. Calismiyorken de NOTR yayinlanir.

        Susmak degil notr gondermek gerekir: ArduSub son setpoint'i tutar, ayrica
        FS_PILOT_INPUT=2 oldugu icin akis kesilince arac disarm olur. Gecen yil
        mission_node IDLE ve MANUAL'de hic yayin yapmiyordu (mission_node.py:380-381),
        bu yuzden ARM edip beklemek failsafe disarm'a yol aciyordu.
        """
        f, l, v, y = self.ctx._axes
        cmd = ManualCommand()
        cmd.stamp = self.get_clock().now().to_msg()
        cmd.source = 'mission'
        cmd.forward, cmd.lateral, cmd.vertical, cmd.yaw = f, l, v, y
        cmd.neutral = (f == 0.0 and l == 0.0 and v == 0.0 and y == 0.0)
        self.pub_cmd.publish(cmd)

    def _istekleri_gonder(self):
        if self.ctx._arm_request is not None:
            m = ArmRequest()
            m.stamp = self.get_clock().now().to_msg()
            m.source = 'mission'
            m.arm = self.ctx._arm_request
            m.force = False
            self.pub_arm.publish(m)
            self.ctx._arm_request = None
        if self.ctx._mode_request is not None:
            m = ModeRequest()
            m.stamp = self.get_clock().now().to_msg()
            m.source = 'mission'
            m.mode = self.ctx._mode_request
            self.pub_mode.publish(m)
            self.ctx._mode_request = None

    def _olaylari_gonder(self):
        while self.ctx._events:
            kind, label, note = self.ctx._events.pop(0)
            e = MissionEvent()
            e.stamp = self.get_clock().now().to_msg()
            e.kind = kind
            e.label = label
            e.note = note
            e.position_valid = self.ctx.origin_valid
            if self.ctx.origin_valid:
                e.lat, e.lon = self.ctx.est_lat, self.ctx.est_lon
            self.pub_event.publish(e)
            self.get_logger().info('olay: %s %s' % (kind, label))

    def _durum_yayinla(self, now):
        m = MissionState()
        m.stamp = self.get_clock().now().to_msg()
        m.phase = self._phase
        m.mission_name = self._mission_name
        m.step_index = self._index
        m.step_count = len(self._steps)
        if 0 <= self._index < len(self._steps):
            adim = self._steps[self._index]
            m.step_name = adim.name
            m.step_timeout_s = adim.timeout_s
            m.step_age_s = 0.0 if self._step_t0 is None else (now - self._step_t0)
        m.mission_age_s = 0.0 if self._mission_t0 is None else (now - self._mission_t0)
        m.abort_reason = self._abort_reason
        m.blocked_by = self._blocked_by
        self.pub_state.publish(m)


def main(args=None):
    rclpy.init(args=args)
    node = MissionNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
