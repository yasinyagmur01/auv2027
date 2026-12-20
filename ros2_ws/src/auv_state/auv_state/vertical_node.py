#!/usr/bin/env python3
"""vertical_node — dikey durumu birlestirir ve yayinlar.

Girdi : /auv/fc/depth, /auv/fc/altitude  (auv_msgs/Scalar, valid tasir)
Cikti : /auv/state/vertical              (auv_msgs/VerticalState)

depth ve altitude AYRI seylerdir:
  depth    yuzeyden asagi, basinc sensorunden
  altitude deniz dibinden yukari, altimetre / eko sonar / DVL'den
Sartname 7.2.2 Oto Irtifa'yi zorunlu tutuyor ve o altitude ister.

docs/MIMARI.md K1: gecersiz girdi gecersiz cikti verir. Bu dugum hicbir kosulda
eksik veriyi 0.0 diye yayinlamaz; valid=false ve reason yayinlar. Gecen yilki
vertical_state_node depth_valid'i dogru yayinliyordu ama degeri ayri bir alanda
tuttugu icin tuketici (mission_node.py:219-222) bayragi okumayi atladi ve degeri
gercek sandi. Scalar degeri ve gecerliligi AYNI mesajin icinde tasir; okumayi
atlamak artik zor.
"""

import time
from collections import deque
from statistics import median

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy

from auv_msgs.msg import Scalar, VerticalState


class VerticalNode(Node):

    def __init__(self):
        super().__init__('vertical_state')

        self.declare_parameter('rate_hz', 10.0)
        self.declare_parameter('stale_after_s', 1.0)
        self.declare_parameter('median_window', 5)
        # Bar30 menzili 0..300 m; havuz icin ust sinir dusuk tutulur ki sacma
        # bir okuma sessizce kabul edilmesin.
        self.declare_parameter('depth_max_m', 50.0)
        self.declare_parameter('altitude_min_m', 0.3)
        self.declare_parameter('altitude_max_m', 30.0)

        self.stale = float(self.get_parameter('stale_after_s').value)
        n = int(self.get_parameter('median_window').value)
        self.depth_max = float(self.get_parameter('depth_max_m').value)
        self.alt_min = float(self.get_parameter('altitude_min_m').value)
        self.alt_max = float(self.get_parameter('altitude_max_m').value)

        self._depth = deque(maxlen=n)
        self._alt = deque(maxlen=n)
        self._depth_t = None
        self._alt_t = None
        self._depth_reason = 'veri_gelmedi'
        self._alt_reason = 'veri_gelmedi'
        self._son_depth = None        # (derinlik, zaman) - dikey hiz icin

        qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.create_subscription(Scalar, '/auv/fc/depth', self._on_depth, qos)
        self.create_subscription(Scalar, '/auv/fc/altitude', self._on_alt, qos)
        self.pub = self.create_publisher(VerticalState, '/auv/state/vertical', qos)

        self.create_timer(1.0 / max(1.0, float(self.get_parameter('rate_hz').value)),
                          self._tick)

    def _on_depth(self, msg: Scalar):
        if not msg.valid:
            self._depth.clear()
            self._depth_t = None
            self._depth_reason = msg.reason or 'kaynak_gecersiz'
            return
        if not (0.0 <= msg.value <= self.depth_max):
            self._depth_reason = 'menzil_disi'
            return
        self._depth.append(float(msg.value))
        self._depth_t = time.monotonic()

    def _on_alt(self, msg: Scalar):
        if not msg.valid:
            self._alt.clear()
            self._alt_t = None
            self._alt_reason = msg.reason or 'kaynak_gecersiz'
            return
        if not (self.alt_min <= msg.value <= self.alt_max):
            self._alt_reason = 'menzil_disi'
            return
        self._alt.append(float(msg.value))
        self._alt_t = time.monotonic()

    def _scalar(self, value, valid, reason=''):
        s = Scalar()
        s.stamp = self.get_clock().now().to_msg()
        s.value = float(value)
        s.valid = bool(valid)
        s.reason = '' if valid else reason
        return s

    def _tick(self):
        now = time.monotonic()
        out = VerticalState()
        out.stamp = self.get_clock().now().to_msg()

        depth_ok = bool(self._depth) and self._depth_t is not None \
            and (now - self._depth_t) < self.stale
        alt_ok = bool(self._alt) and self._alt_t is not None \
            and (now - self._alt_t) < self.stale

        if depth_ok:
            d = float(median(self._depth))
            out.depth_m = self._scalar(d, True)
            # Dikey hiz: + yukari, yani derinlik azaliyorsa pozitif.
            if self._son_depth is not None:
                d0, t0 = self._son_depth
                dt = now - t0
                if dt > 1e-3:
                    out.vertical_speed_mps = self._scalar(-(d - d0) / dt, True)
                else:
                    out.vertical_speed_mps = self._scalar(0.0, False, 'dt_cok_kucuk')
            else:
                out.vertical_speed_mps = self._scalar(0.0, False, 'ilk_olcum')
            self._son_depth = (d, now)
        else:
            reason = self._depth_reason if self._depth_t is None else 'bayat'
            out.depth_m = self._scalar(0.0, False, reason)
            out.vertical_speed_mps = self._scalar(0.0, False, reason)
            self._son_depth = None

        out.altitude_m = self._scalar(float(median(self._alt)), True) if alt_ok else \
            self._scalar(0.0, False, self._alt_reason if self._alt_t is None else 'bayat')

        self.pub.publish(out)


def main(args=None):
    rclpy.init(args=args)
    node = VerticalNode()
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
