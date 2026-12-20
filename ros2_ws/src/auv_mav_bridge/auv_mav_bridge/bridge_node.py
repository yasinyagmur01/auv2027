#!/usr/bin/env python3
"""auv_mav_bridge — CUAV V6X ile ROS 2 arasindaki tek gecis noktasi.

docs/MIMARI.md:
  K1  Sensor yoksa sifir degil valid=false yayinlanir.
  K3  FC'ye hareket komutu yazan TEK dugum budur.
  K4  Her beklemenin zaman asimi vardir.

Topolojı: bu dugum Jetson'da kosar ve mavlink-router'in ROS ucuna baglanir
(udpout:127.0.0.1:14551). Router FC'ye 192.168.2.20 uzerinden ulasir. Ayrinti:
HABERLESME.md.
"""

import threading
import time

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy

from auv_msgs.msg import (
    ArmRequest, Attitude, Battery, Capabilities, EkfStatus, FcState, Gnss,
    ManualCommand, ModeRequest, Scalar, StatusText,
)

from .capability import CapabilityTracker
from .command_mux import CommandMux, to_manual_control

# ArduSub kip numaralari (custom_mode)
SUB_MODLARI = {
    0: 'STABILIZE', 1: 'ACRO', 2: 'ALT_HOLD', 3: 'AUTO', 4: 'GUIDED',
    7: 'CIRCLE', 9: 'SURFACE', 16: 'POSHOLD', 19: 'MANUAL', 20: 'MOTOR_DETECT',
}
MOD_NUMARALARI = {v: k for k, v in SUB_MODLARI.items()}

# EKF_STATUS_REPORT bayraklari
EKF_ATTITUDE = 1 << 0
EKF_VELOCITY_HORIZ = 1 << 1
EKF_VELOCITY_VERT = 1 << 2
EKF_POS_HORIZ_REL = 1 << 3
EKF_POS_HORIZ_ABS = 1 << 4
EKF_POS_VERT_ABS = 1 << 5
EKF_CONST_POS_MODE = 1 << 7

G = 9.80665


class MavBridge(Node):

    def __init__(self):
        super().__init__('mav_bridge')

        self.declare_parameter('connection_url', 'udpout:127.0.0.1:14551')
        self.declare_parameter('target_system', 1)
        self.declare_parameter('manual_rate_hz', 10.0)
        self.declare_parameter('command_timeout_s', 1.0)
        self.declare_parameter('link_timeout_s', 3.0)
        self.declare_parameter('stale_after_s', 3.0)
        self.declare_parameter('water_density_kgm3', 997.0)   # deniz suyu: 1024.0
        self.declare_parameter('write_when_idle', False)

        self.url = self.get_parameter('connection_url').value
        self.target = int(self.get_parameter('target_system').value)
        rate = float(self.get_parameter('manual_rate_hz').value)
        self.cmd_timeout = float(self.get_parameter('command_timeout_s').value)
        self.link_timeout = float(self.get_parameter('link_timeout_s').value)
        self.rho = float(self.get_parameter('water_density_kgm3').value)
        self.write_when_idle = bool(self.get_parameter('write_when_idle').value)

        self.caps = CapabilityTracker(float(self.get_parameter('stale_after_s').value))
        self.mux = CommandMux(self.cmd_timeout)
        self._lock = threading.Lock()

        self._hb_t = None            # son HEARTBEAT (monotonic)
        self._armed = False
        self._mode = 'BILINMIYOR'
        self._custom_mode = 0
        self._sysid = 0
        self._compid = 0
        self._sensors = (0, 0, 0)
        self._ekf_flags = 0
        self._ekf_pos_horiz = False
        self._p0_hpa = None          # harici barometre yuzey referansi (auto-zero)
        self._son_kazanan = None

        qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)

        self.pub_fc = self.create_publisher(FcState, '/auv/fc/state', 10)
        self.pub_att = self.create_publisher(Attitude, '/auv/fc/attitude', qos)
        self.pub_depth = self.create_publisher(Scalar, '/auv/fc/depth', qos)
        self.pub_alt = self.create_publisher(Scalar, '/auv/fc/altitude', qos)
        self.pub_gnss = self.create_publisher(Gnss, '/auv/fc/gnss', qos)
        self.pub_batt = self.create_publisher(Battery, '/auv/fc/battery', qos)
        self.pub_ekf = self.create_publisher(EkfStatus, '/auv/fc/ekf', qos)
        self.pub_text = self.create_publisher(StatusText, '/auv/fc/text', 10)
        self.pub_caps = self.create_publisher(Capabilities, '/auv/capabilities', 10)
        # FC'ye GERCEKTEN giden komut. Dead reckoning bunu dinler; mux mantigini
        # ikinci kez yazmak yerine koprunun sonucunu okur.
        self.pub_active = self.create_publisher(ManualCommand, '/auv/cmd/manual/active', qos)

        # Hareket komutlari BEST_EFFORT: 10 Hz akis, kaybolan tek kare onemsiz ve
        # yayincilar da BEST_EFFORT. QoS uyusmazsa BEST_EFFORT yayinci RELIABLE
        # aboneyle ESLESMEZ ve mesaj hic ulasmaz.
        self.create_subscription(ManualCommand, '/auv/cmd/manual/teleop',
                                 lambda m: self._on_manual(m, 'teleop'), qos)
        self.create_subscription(ManualCommand, '/auv/cmd/manual/mission',
                                 lambda m: self._on_manual(m, 'mission'), qos)
        # ARM ve kip tek atislik, ulasmak zorunda: RELIABLE kalir.
        self.create_subscription(ArmRequest, '/auv/cmd/arm', self._on_arm, 10)
        self.create_subscription(ModeRequest, '/auv/cmd/mode', self._on_mode, 10)

        from pymavlink import mavutil
        self.mavutil = mavutil
        self.get_logger().info('MAVLink baglantisi: %s' % self.url)
        self.mav = mavutil.mavlink_connection(
            self.url, source_system=250, source_component=191)

        self.create_timer(1.0 / max(1.0, rate), self._tx_manual)
        self.create_timer(1.0, self._tx_heartbeat)
        self.create_timer(0.5, self._tx_caps)

        self._rx = threading.Thread(target=self._rx_loop, daemon=True)
        self._rx.start()

    # ---- yardimcilar -------------------------------------------------------

    def _stamp(self):
        return self.get_clock().now().to_msg()

    def _scalar(self, value, valid, reason=''):
        s = Scalar()
        s.stamp = self._stamp()
        s.value = float(value)
        s.valid = bool(valid)
        s.reason = '' if valid else reason
        return s

    def _link_ok(self, now=None):
        now = now if now is not None else time.monotonic()
        return self._hb_t is not None and (now - self._hb_t) <= self.link_timeout

    def _engaged(self, now):
        """Bosta FC'ye yazilmaz: QGC ile ayni anda calisilabilsin diye.

        Gecen yil iki yazar (QGC 14550 + kopru 14551) ayni FC portuna koyulunca
        koprunun surekli trafigi QGC'nin motor test akisini bozup ~5 s icinde
        oto-disarm'a yol aciyordu. ARM'li iken ise susmak tehlikelidir:
        FS_PILOT_INPUT=2 oldugu icin arac disarm olur, ama once son setpoint'i
        tutmaya devam eder. Bu yuzden ARM'li iken HER ZAMAN yazilir.
        """
        if self.write_when_idle or self._armed:
            return True
        _, kazanan = self.mux.resolve(now)
        return kazanan is not None

    # ---- gonderim ----------------------------------------------------------

    def _tx_manual(self):
        """Komutu coz, ne cozuldugunu HER ZAMAN yayinla, FC'ye yalniz gerekince gonder.

        Yayin ile gonderim ayridir. Bosta FC'ye yazilmaz ama cozulen komut yine de
        yayinlanir: yoksa /auv/cmd/manual/active sessiz kalir ve onu bekleyen dugum
        (dead reckoning, panel) asili kalir. Sessizlik de acik bir deger olmali (K1).
        """
        now = time.monotonic()
        with self._lock:
            eksenler, kazanan = self.mux.resolve(now)

        if kazanan != self._son_kazanan:
            self.get_logger().info(
                'komut kaynagi: %s' % (kazanan if kazanan else 'yok -> NOTR'))
            self._son_kazanan = kazanan

        aktif = ManualCommand()
        aktif.stamp = self._stamp()
        aktif.source = kazanan if kazanan else 'notr'
        aktif.forward, aktif.lateral, aktif.vertical, aktif.yaw = eksenler
        # neutral: hicbir eksende itis yok. Hem "kaynak yok" hem "kaynak sifir
        # istiyor" durumunu kapsar; tuketici icin anlamli olan budur.
        aktif.neutral = kazanan is None or all(v == 0.0 for v in eksenler)
        self.pub_active.publish(aktif)

        if not self._link_ok(now) or not self._engaged(now):
            return
        x, y, z, r = to_manual_control(eksenler)
        try:
            self.mav.mav.manual_control_send(self.target, x, y, z, r, 0)
        except Exception as e:
            self.get_logger().warn('manual_control gonderilemedi: %s' % e)

    def _tx_heartbeat(self):
        """Heartbeat HER ZAMAN gider, bosta bile.

        Iki sebep:
        1) mavlink-router'in ros2bridge ucu Mode = Server. Router 14551'e baglanip
           istemcinin kendisine paket gondermesini bekler; biz hic gondermezsek
           adresimizi ogrenmez ve bize hicbir sey iletmez. Heartbeat bu kaydi yapar.
        2) Trafik ihmal edilebilir. Gecen yil QGC'yi bozan sey 10 Hz MANUAL_CONTROL
           akisiydi, 1 Hz heartbeat degil. MANUAL_CONTROL hala bosta gonderilmez.
        """
        try:
            self.mav.mav.heartbeat_send(
                self.mavutil.mavlink.MAV_TYPE_ONBOARD_CONTROLLER,
                self.mavutil.mavlink.MAV_AUTOPILOT_INVALID, 0, 0, 0)
        except Exception as e:
            self.get_logger().warn('heartbeat gonderilemedi: %s' % e)

    def _tx_caps(self):
        now = time.monotonic()
        snap = self.caps.snapshot(now)
        # Yatay konum ayrica EKF'in gercekten kestirim yaptigini ister. GPS takili olsa
        # bile EKF CONST_POS_MODE'da ise yatay konum YOKTUR.
        snap['position'] = snap['position'] and self._ekf_pos_horiz

        m = Capabilities()
        m.stamp = self._stamp()
        for ad, deger in snap.items():
            setattr(m, ad, bool(deger))
        m.missing = sorted(ad for ad, deger in snap.items() if not deger)
        self.pub_caps.publish(m)

        fc = FcState()
        fc.stamp = m.stamp
        fc.sysid = self._sysid
        fc.compid = self._compid
        fc.armed = self._armed
        fc.mode = self._mode
        fc.custom_mode = self._custom_mode
        fc.connected = self._link_ok(now)
        fc.link_age_s = 0.0 if self._hb_t is None else (now - self._hb_t)
        fc.sensors_present, fc.sensors_enabled, fc.sensors_health = self._sensors
        self.pub_fc.publish(fc)

        # Mesajin HIC GELMEMESI de acikca "gecersiz" olarak yayinlanir (K1).
        # Yoksa sessiz kalan topik tuketiciyi sonsuza kadar bekletir: altimetre
        # takili degilken DISTANCE_SENSOR hic gelmez, /auv/fc/altitude hic yayin
        # yapmaz ve o veriyi bekleyen dugum asili kalir.
        if not snap['altitude']:
            self.pub_alt.publish(self._scalar(0.0, False, 'altimetre_yok'))
        if not snap['depth'] and not self.caps.fresh('SCALED_PRESSURE2', now):
            self.pub_depth.publish(self._scalar(0.0, False, 'harici_baro_yok'))
        if not self.caps.fresh('GPS_RAW_INT', now):
            g = Gnss()
            g.stamp = m.stamp
            g.hdop = 99.99
            g.valid = False
            g.reason = 'gps_mesaji_yok'
            self.pub_gnss.publish(g)

    # ---- abonelikler -------------------------------------------------------

    def _on_manual(self, msg: ManualCommand, kaynak: str):
        eksenler = (0.0, 0.0, 0.0, 0.0) if msg.neutral else (
            msg.forward, msg.lateral, msg.vertical, msg.yaw)
        src = msg.source if msg.source else kaynak
        with self._lock:
            self.mux.submit(src if src in ('teleop', 'mission') else kaynak,
                            eksenler, time.monotonic())

    def _on_arm(self, msg: ArmRequest):
        if not self._link_ok():
            self.get_logger().warn('ARM istegi reddedildi: FC baglantisi yok')
            return
        self.mav.mav.command_long_send(
            self.target, 1, self.mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM, 0,
            1.0 if msg.arm else 0.0, 21196.0 if msg.force else 0.0, 0, 0, 0, 0, 0)
        self.get_logger().info('%s komutu gonderildi (kaynak=%s%s)' % (
            'ARM' if msg.arm else 'DISARM', msg.source, ', force' if msg.force else ''))

    def _on_mode(self, msg: ModeRequest):
        num = MOD_NUMARALARI.get(msg.mode.upper())
        if num is None:
            self.get_logger().warn('bilinmeyen kip: %s' % msg.mode)
            return
        self.mav.mav.set_mode_send(
            self.target, self.mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, num)
        self.get_logger().info('kip istegi: %s (kaynak=%s)' % (msg.mode, msg.source))

    # ---- alim --------------------------------------------------------------

    def _rx_loop(self):
        isleyiciler = {
            'HEARTBEAT': self._h_heartbeat,
            'ATTITUDE': self._h_attitude,
            'SYS_STATUS': self._h_sys_status,
            'SCALED_PRESSURE2': self._h_pressure,
            'SCALED_PRESSURE3': self._h_pressure,
            'DISTANCE_SENSOR': self._h_distance,
            'GPS_RAW_INT': self._h_gps,
            'BATTERY_STATUS': self._h_battery,
            'EKF_STATUS_REPORT': self._h_ekf,
            'STATUSTEXT': self._h_statustext,
        }
        while rclpy.ok():
            try:
                m = self.mav.recv_match(blocking=True, timeout=1.0)
            except Exception as e:
                self.get_logger().warn('MAVLink alim hatasi: %s' % e)
                time.sleep(0.5)
                continue
            if m is None or m.get_srcSystem() != self.target:
                continue
            tip = m.get_type()
            self.caps.saw(tip, time.monotonic())
            h = isleyiciler.get(tip)
            if h is None:
                continue
            try:
                h(m)
            except Exception as e:
                self.get_logger().warn('%s islenemedi: %s' % (tip, e))

    def _h_heartbeat(self, m):
        self._hb_t = time.monotonic()
        self._sysid = m.get_srcSystem()
        self._compid = m.get_srcComponent()
        self._armed = bool(m.base_mode & self.mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED)
        self._custom_mode = int(m.custom_mode)
        self._mode = SUB_MODLARI.get(self._custom_mode, 'MOD_%d' % self._custom_mode)

    def _h_attitude(self, m):
        a = Attitude()
        a.stamp = self._stamp()
        a.roll, a.pitch, a.yaw = float(m.roll), float(m.pitch), float(m.yaw)
        a.rollspeed = float(m.rollspeed)
        a.pitchspeed = float(m.pitchspeed)
        a.yawspeed = float(m.yawspeed)
        a.valid = True
        self.pub_att.publish(a)

    def _h_sys_status(self, m):
        self._sensors = (int(m.onboard_control_sensors_present),
                         int(m.onboard_control_sensors_enabled),
                         int(m.onboard_control_sensors_health))
        self.caps.on_sys_status(*self._sensors, now=time.monotonic())
        # BATT_MONITOR=0 iken ArduSub volt=0 ve akim=-1 gonderir. Bunu 0 V diye
        # yayinlamak yanlis olur; yetenek kapisina birakilir.
        if not self.caps.snapshot(time.monotonic())['battery']:
            b = Battery()
            b.stamp = self._stamp()
            b.remaining_pct = -1
            b.valid = False
            b.reason = 'batarya_monitoru_kapali'
            self.pub_batt.publish(b)

    def _h_pressure(self, m):
        """Derinlik. Yalniz HARICI barometre varken gecerli sayilir.

        Kartin ic barometreleri de SCALED_PRESSURE2 yayinlar (hava basinci, kart ici
        sicaklik). Yetenek kapisi olmadan bu veri derinlik sanilir ve arac dibe gider.
        """
        var = self.caps.snapshot(time.monotonic())['depth']
        if not var:
            self.pub_depth.publish(self._scalar(0.0, False, 'harici_baro_yok'))
            return
        if self._p0_hpa is None:
            self._p0_hpa = float(m.press_abs)
            self.get_logger().info('yuzey basinc referansi: %.2f hPa' % self._p0_hpa)
        dp_pa = (float(m.press_abs) - self._p0_hpa) * 100.0
        self.pub_depth.publish(self._scalar(max(0.0, dp_pa / (self.rho * G)), True))

    def _h_distance(self, m):
        """Dipten yukseklik. Sartname 7.2.2 Oto Irtifa bunu ister."""
        if not self.caps.snapshot(time.monotonic())['altitude']:
            self.pub_alt.publish(self._scalar(0.0, False, 'altimetre_yok'))
            return
        d_m = float(m.current_distance) / 100.0
        menzilde = (m.min_distance / 100.0) <= d_m <= (m.max_distance / 100.0)
        self.pub_alt.publish(self._scalar(d_m, menzilde, 'menzil_disi'))

    def _h_gps(self, m):
        g = Gnss()
        g.stamp = self._stamp()
        g.fix_type = int(m.fix_type)
        g.satellites = int(m.satellites_visible)
        g.lat = m.lat / 1e7
        g.lon = m.lon / 1e7
        g.alt_m = m.alt / 1000.0
        g.hdop = 99.99 if m.eph in (0, 65535) else m.eph / 100.0
        g.valid = g.fix_type >= 3 and g.hdop < 5.0
        if not g.valid:
            g.reason = 'fix_yok' if g.fix_type < 3 else 'hdop_yuksek'
        self.pub_gnss.publish(g)

    def _h_battery(self, m):
        b = Battery()
        b.stamp = self._stamp()
        volt = m.voltages[0]
        b.voltage_v = 0.0 if volt in (0, 65535) else volt / 1000.0
        b.current_a = 0.0 if m.current_battery < 0 else m.current_battery / 100.0
        b.consumed_mah = float(max(0, m.current_consumed))
        b.remaining_pct = int(m.battery_remaining)
        b.valid = b.voltage_v > 0.0
        b.reason = '' if b.valid else 'gerilim_okunamadi'
        self.pub_batt.publish(b)

    def _h_ekf(self, m):
        f = int(m.flags)
        self._ekf_flags = f
        e = EkfStatus()
        e.stamp = self._stamp()
        e.flags = f
        e.attitude_valid = bool(f & EKF_ATTITUDE)
        e.vel_horiz_valid = bool(f & EKF_VELOCITY_HORIZ)
        e.vel_vert_valid = bool(f & EKF_VELOCITY_VERT)
        e.pos_horiz_valid = bool(f & (EKF_POS_HORIZ_REL | EKF_POS_HORIZ_ABS))
        e.pos_vert_valid = bool(f & EKF_POS_VERT_ABS)
        e.const_pos_mode = bool(f & EKF_CONST_POS_MODE)
        e.velocity_variance = float(m.velocity_variance)
        e.pos_horiz_variance = float(m.pos_horiz_variance)
        e.pos_vert_variance = float(m.pos_vert_variance)
        # CONST_POS_MODE: EKF yatay konumu kestirmiyor, sabit varsayiyor
        self._ekf_pos_horiz = e.pos_horiz_valid and not e.const_pos_mode
        self.pub_ekf.publish(e)

    def _h_statustext(self, m):
        t = StatusText()
        t.stamp = self._stamp()
        t.severity = int(m.severity)
        t.text = m.text if isinstance(m.text, str) else m.text.decode('utf-8', 'replace')
        t.source = 'fc'
        self.pub_text.publish(t)


def main(args=None):
    rclpy.init(args=args)
    node = MavBridge()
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
