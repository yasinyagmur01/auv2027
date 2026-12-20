"""Gaz (0..1000) -> ileri hiz (m/s) tablosu.

Dead reckoning'in butun dogrulugu bu tabloya baglidir. config/speed_table.csv
OLCULMEDI, kaba tahmindir; havuzda olculmeden otonom seyir denenmemeli.
"""
import csv


class SpeedTable:
    """Dogrusal interpolasyonlu gaz-hiz tablosu."""

    def __init__(self, csv_path=None):
        self.points = [(0.0, 0.0), (1000.0, 1.0)]   # kalibrasyondan onceki kaba varsayilan
        self.calibrated = False
        if csv_path:
            self.load(csv_path)

    def load(self, csv_path):
        pts = []
        with open(csv_path, newline='', encoding='utf-8') as f:
            satirlar = [s for s in f if s.strip() and not s.lstrip().startswith('#')]
        for row in csv.DictReader(satirlar):
            pts.append((float(row['throttle']), float(row['speed_mps'])))
        if not pts:
            raise ValueError('%s icinde veri yok' % csv_path)
        pts.sort()
        if pts[0][0] > 0:
            pts.insert(0, (0.0, 0.0))
        self.points = pts
        self.calibrated = True

    def speed(self, throttle: float) -> float:
        """Gazdan hiz. Isaret korunur; negatif gaz icin simetri varsayilir."""
        t = abs(float(throttle))
        isaret = 1.0 if throttle >= 0 else -1.0
        pts = self.points
        if t <= pts[0][0]:
            return isaret * pts[0][1]
        for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
            if t <= t1:
                f = (t - t0) / (t1 - t0) if t1 > t0 else 0.0
                return isaret * (v0 + f * (v1 - v0))
        return isaret * pts[-1][1]

    def throttle_for(self, speed_mps: float) -> float:
        """Ters arama: istenen hiz icin gaz."""
        s = abs(float(speed_mps))
        isaret = 1.0 if speed_mps >= 0 else -1.0
        pts = self.points
        if s <= pts[0][1]:
            return isaret * pts[0][0]
        for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
            if s <= v1:
                f = (s - v0) / (v1 - v0) if v1 > v0 else 0.0
                return isaret * (t0 + f * (t1 - t0))
        return isaret * pts[-1][0]
