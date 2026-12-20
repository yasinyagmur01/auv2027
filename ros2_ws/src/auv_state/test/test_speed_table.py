"""Hiz tablosu ve cografi donusumler. ROS gerekmez."""
import math
import os
import tempfile

from auv_state.geo import bearing_distance, latlon_to_offset, offset_to_latlon
from auv_state.speed_table import SpeedTable

CSV = """# yorum satiri atlanmali
throttle,speed_mps
0,0.0
500,0.5
1000,1.0
"""


def _tablo():
    fd, yol = tempfile.mkstemp(suffix='.csv')
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        f.write(CSV)
    t = SpeedTable(yol)
    os.unlink(yol)
    return t


def test_kalibre_edilmemis_tablo_isaretlenir():
    assert SpeedTable().calibrated is False, 'kalibrasyonsuz tablo kalibre gorundu'
    assert _tablo().calibrated is True


def test_interpolasyon():
    t = _tablo()
    assert abs(t.speed(0) - 0.0) < 1e-9
    assert abs(t.speed(500) - 0.5) < 1e-9
    assert abs(t.speed(250) - 0.25) < 1e-9
    assert abs(t.speed(1000) - 1.0) < 1e-9


def test_isaret_korunur():
    t = _tablo()
    assert t.speed(-500) == -0.5
    assert t.speed(-1000) == -1.0


def test_tablo_disi_degerler_kirpilir():
    t = _tablo()
    assert t.speed(5000) == 1.0, 'tablo disi deger ekstrapole edildi'
    assert t.speed(-5000) == -1.0


def test_ters_arama_tutarli():
    t = _tablo()
    for gaz in (0, 100, 250, 500, 750, 1000):
        assert abs(t.throttle_for(t.speed(gaz)) - gaz) < 1e-6, 'gaz=%s' % gaz


def test_geo_gidis_donus():
    lat0, lon0 = 40.7658, 29.9412      # ornek saha
    for dx, dy in ((10.0, 0.0), (0.0, 10.0), (-35.0, 120.0), (0.0, 0.0)):
        lat, lon = offset_to_latlon(lat0, lon0, dx, dy)
        x, y = latlon_to_offset(lat0, lon0, lat, lon)
        assert abs(x - dx) < 0.05 and abs(y - dy) < 0.05, 'gidis-donus hatasi %s' % ((dx, dy),)


def test_geo_kerteriz_yonleri():
    lat0, lon0 = 40.0, 30.0
    kuzey = offset_to_latlon(lat0, lon0, 0.0, 100.0)
    dogu = offset_to_latlon(lat0, lon0, 100.0, 0.0)
    brg_k, d_k = bearing_distance(lat0, lon0, *kuzey)
    brg_d, d_d = bearing_distance(lat0, lon0, *dogu)
    assert abs(brg_k - 0.0) < 1.0 or abs(brg_k - 360.0) < 1.0, 'kuzey kerterizi %s' % brg_k
    assert abs(brg_d - 90.0) < 1.0, 'dogu kerterizi %s' % brg_d
    assert abs(d_k - 100.0) < 0.5 and abs(d_d - 100.0) < 0.5


def test_varis_yaricapi_olceginde_hata_kabul_edilebilir():
    """Sartname 7.3.1 varis kabul yaricapi 4 m. Yaklastirmanin hatasi cok altinda."""
    lat0, lon0 = 40.0, 30.0
    lat, lon = offset_to_latlon(lat0, lon0, 300.0, 300.0)
    x, y = latlon_to_offset(lat0, lon0, lat, lon)
    assert math.hypot(x - 300.0, y - 300.0) < 0.1
