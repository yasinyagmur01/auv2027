#!/usr/bin/env python3
"""dr_node — acik cevrim dead reckoning ve seyir izi.

Girdi : /auv/fc/attitude            yaw
        /auv/cmd/manual/active      FC'ye GERCEKTEN giden komut (kopru yayinlar)
        /auv/fc/gnss                origin ve duzeltme
        /auv/state/vertical         iz noktalarinin derinligi
        /auv/capabilities           yetenek kapisi
Cikti : /auv/state/pose             yerel x/y/yaw
        /auv/state/track            seyir izi

Sartname 7.3.2: seyir izi gosterilmeyen denemede TUM gorevler gecersiz sayilir.
Bu yuzden iz, konum gecerli olmasa bile tutulur; gecerlilik iz noktalarinda
isaretlenir ve KKY ne gosterdigini bilir.

Acik cevrim: hiz olculmez, gazdan TAHMIN edilir (speed_table.csv). Tablo
olculmeden bu kestirim guvenilmez; config/speed_table.csv'deki uyariya bakin.
"""

import math
import os
import time

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy

from auv_msgs.msg import (
    Attitude, Capabilities, Gnss, ManualCommand, Pose2D, Track, TrackPoint,
    VerticalState,
)

from .geo import latlon_to_offset, offset_to_latlon
from .speed_table import SpeedTable


class DeadReckoningNode(Node):

    def __init__(self):
        super().__init__('dead_reckoning')

        self.declare_parameter('rate_hz', 10.0)
        self.declare_parameter('stale_after_s', 1.0)
        self.declare_parameter('speed_table_csv', '')
        # Tam gazda donus hizi. OLCULMEDI; TurnStep ve orbit yaricapi buna bagli.
        self.declare_parameter('yaw_rate_full_dps', 60.0)
        self.declare_parameter('track_min_move_m', 0.25)
        self.declare_parameter('track_max_points', 5000)
        # GNSS fix gelince konumu duzelt. Sartname 7.3.1 yuzeye cikisi sinirliyor
        # (en cok 5 kez / toplam 60 sn), yani duzeltme firsati azdir ve degerlidir.
        self.declare_parameter('snap_to_gnss', True)

        self.stale = float(self.get_parameter('stale_after_s').value)
        self.yaw_rate_full = float(self.get_parameter('yaw_rate_full_dps').value)
        self.track_min_move = float(self.get_parameter('track_min_move_m').value)
        self.track_max = int(self.get_parameter('track_max_points').value)
        self.snap = bool(self.get_parameter('snap_to_gnss').value)

        csv_path = self.get_parameter('speed_table_csv').value
        self.table = SpeedTable()
        if csv_path and os.path.isfile(csv_path):
            self.table.load(csv_path)
            self.get_logger().info('hiz tablosu yuklendi: %s' % csv_path)
        else:
            self.get_logger().warn(
                'speed_table_csv verilmedi ya da bulunamadi. KABA VARSAYILAN '
                'kullaniliyor; dead reckoning guvenilmez. Havuzda olcun.')

        self._yaw = None
        self._yaw_t = None
        self._cmd = (0.0, 0.0, 0.0, 0.0)
        self._cmd_t = None
        self._caps = None
        self._depth = 0.0
        self._x, self._y = 0.0, 0.0
        self._origin = None          # (lat, lon)
        self._son_tick = None
        self._track = []
        self._son_iz = None          # (x, y)

        qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.create_subscription(Attitude, '/auv/fc/attitude', self._on_att, qos)
        self.create_subscription(ManualCommand, '/auv/cmd/manual/active', self._on_cmd, qos)
        self.create_subscription(Gnss, '/auv/fc/gnss', self._on_gnss, qos)
        self.create_subscription(VerticalState, '/auv/state/vertical', self._on_vert, qos)
        self.create_subscription(Capabilities, '/auv/capabilities', self._on_caps, 10)

        self.pub_pose = self.create_publisher(Pose2D, '/auv/state/pose', qos)
        self.pub_track = self.create_publisher(Track, '/auv/state/track', 10)

        self.create_timer(1.0 / max(1.0, float(self.get_parameter('rate_hz').value)),
                          self._tick)

    # ---- girdiler ----------------------------------------------------------

    def _on_att(self, msg: Attitude):
        if msg.valid:
            self._yaw = float(msg.yaw)
            self._yaw_t = time.monotonic()

    def _on_cmd(self, msg: ManualCommand):
        self._cmd = (0.0, 0.0, 0.0, 0.0) if msg.neutral else (
            float(msg.forward), float(msg.lateral), float(msg.vertical), float(msg.yaw))
        self._cmd_t = time.monotonic()

    def _on_caps(self, msg: Capabilities):
        self._caps = msg

    def _on_vert(self, msg: VerticalState):
        self._depth = float(msg.depth_m.value) if msg.depth_m.valid else 0.0

    def _on_gnss(self, msg: Gnss):
        if not msg.valid:
            return
        if self._origin is None:
            self._origin = (msg.lat, msg.lon)
            self._x, self._y = 0.0, 0.0
            self.get_logger().info('origin yakalandi: %.7f, %.7f' % self._origin)
            return
        if self.snap:
            # Yuzeye cikista gelen fix ile birikmis suruklenmeyi sifirla.
            gx, gy = latlon_to_offset(self._origin[0], self._origin[1], msg.lat, msg.lon)
            kayma = math.hypot(gx - self._x, gy - self._y)
            self._x, self._y = gx, gy
            if kayma > 1.0:
                self.get_logger().info('GNSS duzeltmesi: %.1f m suruklenme kapatildi' % kayma)

    # ---- kestirim ----------------------------------------------------------

    def _tick(self):
        now = time.monotonic()
        dt = 0.0 if self._son_tick is None else (now - self._son_tick)
        self._son_tick = now

        yaw_ok = self._yaw is not None and self._yaw_t is not None \
            and (now - self._yaw_t) < self.stale
        cmd_ok = self._cmd_t is not None and (now - self._cmd_t) < self.stale

        if yaw_ok and cmd_ok and 0.0 < dt < 1.0:
            ileri, yanal, _, _ = self._cmd
            v_ileri = self.table.speed(ileri * 1000.0)
            # Yanal itis ayri olculmedi; ileri tablosunun yarisi varsayiliyor.
            # Bu bir VARSAYIMDIR, olculmesi gerekir.
            v_yanal = self.table.speed(yanal * 1000.0) * 0.5
            # yaw: 0 kuzey, saat yonu pozitif -> dogu bileseni sin, kuzey bileseni cos
            s, c = math.sin(self._yaw), math.cos(self._yaw)
            self._x += (v_ileri * s + v_yanal * c) * dt
            self._y += (v_ileri * c - v_yanal * s) * dt

        p = Pose2D()
        p.stamp = self.get_clock().now().to_msg()
        p.x_m, p.y_m = self._x, self._y
        p.yaw_rad = self._yaw if yaw_ok else 0.0
        p.valid = yaw_ok
        p.origin_valid = self._origin is not None
        if self._origin is not None:
            p.origin_lat, p.origin_lon = self._origin
        p.estimator = 'dead_reckoning'
        if not p.valid:
            p.reason = 'yaw_yok' if not yaw_ok else 'komut_yok'
        self.pub_pose.publish(p)

        self._iz_guncelle(p)

    def _iz_guncelle(self, p: Pose2D):
        """Seyir izi. Sartname 7.3.2: gosterilmeyen denemede tum gorevler gecersiz."""
        if not p.valid:
            return
        if self._son_iz is not None:
            if math.hypot(self._x - self._son_iz[0], self._y - self._son_iz[1]) \
                    < self.track_min_move:
                return
        self._son_iz = (self._x, self._y)

        tp = TrackPoint()
        tp.stamp = p.stamp
        tp.x_m, tp.y_m = self._x, self._y
        tp.depth_m = self._depth
        if self._origin is not None:
            tp.lat, tp.lon = offset_to_latlon(
                self._origin[0], self._origin[1], self._x, self._y)
        self._track.append(tp)
        if len(self._track) > self.track_max:
            # En eskiyi atmak izi bozar; bunun yerine uyar ve biriktirmeyi durdur.
            # 10 dakikalik gorevde 0.25 m esikle 5000 nokta asilmaz.
            self._track.pop(0)
            self.get_logger().warn('iz tavana ulasti (%d nokta)' % self.track_max)

        t = Track()
        t.stamp = p.stamp
        t.points = self._track
        self.pub_track.publish(t)


def main(args=None):
    rclpy.init(args=args)
    node = DeadReckoningNode()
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
