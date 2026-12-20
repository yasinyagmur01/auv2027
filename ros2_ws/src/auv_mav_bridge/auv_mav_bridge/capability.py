"""Yetenek kapisi: o anda hangi sensorun GERCEKTEN kullanilabilir oldugunu belirler.

Tek dogruluk kaynagi budur (docs/MIMARI.md K1, K2). Hicbir dugum "sensor var mi" diye
kendi basina karar vermez; buraya bakar.

Neden SYS_STATUS maskeleri: FC hangi sensorun takili oldugunu zaten biliyor ve
SYS_STATUS'un uc maskesinde bildiriyor. Sezgisel kural gerekmiyor.

ArduSub ABSOLUTE_PRESSURE bitini yalniz BARO_EXT_BUS uzerinde bir barometre bulursa
set eder. Kartin KENDI ic barometreleri bu biti set ETMEZ. Bu yuzden harici Bar30
takili degilken SCALED_PRESSURE ve SCALED_PRESSURE2 pekala 925 hPa yayinlar (hava
basinci, 40 C kart ici sicaklik) ama derinlik yine de gecersiz sayilir. Bu ayrimi
kaciran kod araci dibe gonderir: gecen yil vertical_state_node.py:64-67 sensor yokken
depth_m=0.0 yayinliyordu ve gorev bunu gercek saniyordu.
"""

# MAV_SYS_STATUS_SENSOR bitleri
SENSOR_GYRO = 1 << 0
SENSOR_ACCEL = 1 << 1
SENSOR_MAG = 1 << 2
SENSOR_ABSOLUTE_PRESSURE = 1 << 3      # ArduSub: harici derinlik sensoru
SENSOR_GPS = 1 << 5
SENSOR_LASER_POSITION = 1 << 8         # mesafe sensoru / altimetre
SENSOR_AHRS = 1 << 21
SENSOR_BATTERY = 1 << 25


def bit_saglam(present: int, enabled: int, health: int, bit: int) -> bool:
    """Bir sensor ancak uc maskede birden isaretliyse kullanilabilir sayilir.

    present : donanim takili
    enabled : yapilandirmada acik
    health  : su an saglikli

    Ornek: BATT_MONITOR=0 iken batarya present=1 ama enabled=0 gelir. Yalniz present'e
    bakan kod bataryayi var sanir.
    """
    return bool(present & bit) and bool(enabled & bit) and bool(health & bit)


class CapabilityTracker:
    """SYS_STATUS maskeleri ve mesaj tazeligine bakarak yetenekleri hesaplar.

    Mesaj tazeligi ayrica gereklidir: SYS_STATUS bir sensoru "var" dese bile mesaji
    gelmiyorsa o sensorden veri okunamaz.
    """

    def __init__(self, stale_after_s: float = 3.0):
        self.stale_after_s = float(stale_after_s)
        self.present = 0
        self.enabled = 0
        self.health = 0
        self._sys_status_t = None
        self._seen = {}          # mesaj adi -> son gorulme (monotonic)

    def on_sys_status(self, present: int, enabled: int, health: int, now: float) -> None:
        self.present, self.enabled, self.health = present, enabled, health
        self._sys_status_t = now

    def saw(self, name: str, now: float) -> None:
        self._seen[name] = now

    def fresh(self, name: str, now: float) -> bool:
        t = self._seen.get(name)
        return t is not None and (now - t) <= self.stale_after_s

    def _bit(self, bit: int) -> bool:
        return bit_saglam(self.present, self.enabled, self.health, bit)

    def snapshot(self, now: float) -> dict:
        """Yetenek adi -> bool. FC ile baglanti yoksa hepsi False."""
        link = self._sys_status_t is not None and (now - self._sys_status_t) <= self.stale_after_s
        if not link:
            return {k: False for k in
                    ('attitude', 'heading', 'depth', 'altitude', 'position', 'camera', 'battery')}
        return {
            'attitude': self._bit(SENSOR_AHRS) and self.fresh('ATTITUDE', now),
            'heading': self._bit(SENSOR_MAG) and self.fresh('ATTITUDE', now),
            # ArduSub: bu bit yalniz HARICI barometre varsa set edilir
            'depth': self._bit(SENSOR_ABSOLUTE_PRESSURE),
            'altitude': self._bit(SENSOR_LASER_POSITION) and self.fresh('DISTANCE_SENSOR', now),
            # konum ayrica EKF'in yatay kestirim yaptigini ister; bridge ekf_ok ile tamamlar
            'position': self._bit(SENSOR_GPS) and self.fresh('GPS_RAW_INT', now),
            'camera': False,     # kamera dugumu yayinlar, FC bilmez
            'battery': self._bit(SENSOR_BATTERY),
        }
