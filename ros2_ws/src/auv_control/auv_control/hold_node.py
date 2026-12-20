#!/usr/bin/env python3
"""hold_node — Oto Kerteriz / Oto Irtifa gosterim dugumu.

Sartname 2.4.3.1: finale giris sarti olan videoda Oto Irtifa ve Oto Kerteriz'in
calistigi, kontrol ekrani goruntusuyle birlikte gosterilmeli. Bu dugum tam o
gosterim icindir: tek basina kosar, hedefi tutar, panel degerleri gorur.

Gorev sirasinda BU DUGUM CALISTIRILMAZ. Gorev dugumu ayni denetleyicileri
kutuphane olarak kullanir ve eksenleri kendisi birlestirir (holds.py basligi).
Ikisi ayni anda kosarsa coklayici tek kazanan secer ve biri digerini ezer.

Kullanim:
    ros2 launch auv_control hold.launch.py mode:=heading
    ros2 launch auv_control hold.launch.py mode:=altitude target:=1.5
    ros2 launch auv_control hold.launch.py mode:=both target:=1.5
"""

import time

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy

from auv_msgs.msg import (
    Attitude, Capabilities, ManualCommand, StatusText, VerticalState,
)

from .holds import AltitudeHold, HeadingHold


class HoldNode(Node):

    def __init__(self):
        super().__init__('hold_node')

        self.declare_parameter('mode', 'heading')        # heading | altitude | both
        self.declare_parameter('rate_hz', 10.0)
        self.declare_parameter('stale_after_s', 1.0)
        # Kerteriz hedefi: bos birakilirsa ilk gecerli yaw yakalanir.
        self.declare_parameter('heading_target_deg', -1.0)
        self.declare_parameter('altitude_target_m', 1.0)
        self.declare_parameter('heading_kp', 0.8)
        self.declare_parameter('heading_ki', 0.05)
        self.declare_parameter('heading_kd', 0.15)
        self.declare_parameter('altitude_kp', 0.6)
        self.declare_parameter('altitude_ki', 0.15)
        self.declare_parameter('altitude_kd', 0.1)

        self.mode = str(self.get_parameter('mode').value).lower()
        if self.mode not in ('heading', 'altitude', 'both'):
            raise ValueError('mode heading, altitude ya da both olmali: %r' % self.mode)
        self.stale = float(self.get_parameter('stale_after_s').value)

        self.heading = HeadingHold(
            float(self.get_parameter('heading_kp').value),
            float(self.get_parameter('heading_ki').value),
            float(self.get_parameter('heading_kd').value))
        self.altitude = AltitudeHold(
            float(self.get_parameter('altitude_kp').value),
            float(self.get_parameter('altitude_ki').value),
            float(self.get_parameter('altitude_kd').value))

        hedef_deg = float(self.get_parameter('heading_target_deg').value)
        if hedef_deg >= 0.0:
            import math
            self.heading.set_target(math.radians(hedef_deg))
        self.altitude.set_target(float(self.get_parameter('altitude_target_m').value))

        self._yaw = None
        self._yaw_t = None
        self._alt = None
        self._alt_t = None
        self._caps = None
        self._son_tick = None
        self._uyarildi = set()

        qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.create_subscription(Attitude, '/auv/fc/attitude', self._on_att, qos)
        self.create_subscription(VerticalState, '/auv/state/vertical', self._on_vert, qos)
        self.create_subscription(Capabilities, '/auv/capabilities', self._on_caps, 10)

        self.pub_cmd = self.create_publisher(ManualCommand, '/auv/cmd/manual/mission', qos)
        self.pub_text = self.create_publisher(StatusText, '/auv/fc/text', 10)

        self.create_timer(1.0 / max(1.0, float(self.get_parameter('rate_hz').value)),
                          self._tick)
        self.get_logger().info('hold_node kipi: %s' % self.mode)

    def _on_att(self, msg: Attitude):
        if msg.valid:
            self._yaw = float(msg.yaw)
            self._yaw_t = time.monotonic()
            if self.heading.target_rad is None:
                self.heading.set_target(self._yaw)
                self.get_logger().info('kerteriz hedefi yakalandi: %.1f derece'
                                       % (self._yaw * 57.29577951308232))

    def _on_vert(self, msg: VerticalState):
        if msg.altitude_m.valid:
            self._alt = float(msg.altitude_m.value)
            self._alt_t = time.monotonic()

    def _on_caps(self, msg: Capabilities):
        self._caps = msg

    def _uyar(self, anahtar, metin):
        """Ayni uyariyi bir kez yazar; gunlugu doldurmasin."""
        if anahtar in self._uyarildi:
            return
        self._uyarildi.add(anahtar)
        self.get_logger().warn(metin)
        t = StatusText()
        t.stamp = self.get_clock().now().to_msg()
        t.severity = 4
        t.text = metin
        t.source = 'hold_node'
        self.pub_text.publish(t)

    def _tick(self):
        now = time.monotonic()
        dt = 0.0 if self._son_tick is None else (now - self._son_tick)
        self._son_tick = now

        yaw_ok = self._yaw is not None and self._yaw_t is not None \
            and (now - self._yaw_t) < self.stale
        alt_ok = self._alt is not None and self._alt_t is not None \
            and (now - self._alt_t) < self.stale

        yaw_cikti = 0.0
        dikey_cikti = 0.0

        if self.mode in ('heading', 'both'):
            if yaw_ok:
                yaw_cikti, _, _ = self.heading.update(self._yaw, dt)
            else:
                self.heading.reset()
                self._uyar('yaw', 'Oto Kerteriz calisamiyor: yaw verisi yok')

        if self.mode in ('altitude', 'both'):
            if alt_ok:
                dikey_cikti, _, _ = self.altitude.update(self._alt, dt)
            else:
                self.altitude.reset()
                # Bugun altimetre takili degil; bu uyari beklenen durumdur.
                self._uyar('alt', 'Oto Irtifa calisamiyor: irtifa verisi yok '
                                  '(altimetre / eko sonar / DVL takili degil)')

        cmd = ManualCommand()
        cmd.stamp = self.get_clock().now().to_msg()
        cmd.source = 'mission'
        cmd.forward = 0.0
        cmd.lateral = 0.0
        cmd.vertical = dikey_cikti
        cmd.yaw = yaw_cikti
        cmd.neutral = (yaw_cikti == 0.0 and dikey_cikti == 0.0)
        self.pub_cmd.publish(cmd)


def main(args=None):
    rclpy.init(args=args)
    node = HoldNode()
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
