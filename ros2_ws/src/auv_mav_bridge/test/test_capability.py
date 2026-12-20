"""Yetenek kapisinin dogrulanmasi. ROS gerekmez:  python -m pytest test/ -q"""
from auv_mav_bridge.capability import (
    CapabilityTracker, bit_saglam,
    SENSOR_ABSOLUTE_PRESSURE, SENSOR_BATTERY, SENSOR_GPS, SENSOR_LASER_POSITION,
)

# 2026-12-20'de CUAV V6X'ten canli okunan maskeler. Hicbir dis sensor bagli degil.
CANLI_PRESENT = 0x1331fc07
CANLI_ENABLED = 0x10219c07
CANLI_HEALTH = 0x13319c07


def test_bit_saglam_uc_maskeyi_birden_ister():
    assert bit_saglam(0b111, 0b111, 0b111, 0b001)
    assert not bit_saglam(0b111, 0b110, 0b111, 0b001), 'enabled=0 iken gecti'
    assert not bit_saglam(0b111, 0b111, 0b110, 0b001), 'health=0 iken gecti'
    assert not bit_saglam(0b110, 0b111, 0b111, 0b001), 'present=0 iken gecti'


def test_canli_maskelerde_hicbir_dis_sensor_yok():
    """Bugunku gercek: Bar30, GPS ve altimetre takili degil."""
    for bit, ad in ((SENSOR_ABSOLUTE_PRESSURE, 'derinlik'),
                    (SENSOR_GPS, 'gps'),
                    (SENSOR_LASER_POSITION, 'altimetre')):
        assert not bit_saglam(CANLI_PRESENT, CANLI_ENABLED, CANLI_HEALTH, bit), ad


def test_batarya_present_ama_enabled_degil():
    """BATT_MONITOR=0 iken batarya present=1, enabled=0 gelir.

    Yalniz present'e bakan kod bataryayi var sanardi.
    """
    assert CANLI_PRESENT & SENSOR_BATTERY, 'canli maske degisti, test guncellenmeli'
    assert not CANLI_ENABLED & SENSOR_BATTERY
    assert not bit_saglam(CANLI_PRESENT, CANLI_ENABLED, CANLI_HEALTH, SENSOR_BATTERY)


def test_canli_durumda_derinlik_gecersiz():
    """En kritik test: ic barometreler veri yayinlasa bile derinlik gecersiz kalir.

    Gecen yil bu ayrim yoktu; SCALED_PRESSURE2'den gelen 925 hPa (hava basinci)
    derinlik sanildi ve SetDepthStep tam dalis komutu verir hale geldi.
    """
    c = CapabilityTracker(stale_after_s=3.0)
    now = 100.0
    c.on_sys_status(CANLI_PRESENT, CANLI_ENABLED, CANLI_HEALTH, now)
    c.saw('ATTITUDE', now)
    c.saw('SCALED_PRESSURE2', now)   # ic barometre veri YAYINLIYOR
    s = c.snapshot(now)
    assert s['depth'] is False, 'ic barometre derinlik sanildi'
    assert s['altitude'] is False
    assert s['position'] is False
    assert s['battery'] is False
    assert s['attitude'] is True, 'AHRS var, gecerli olmali'
    assert s['heading'] is True, 'pusula var, gecerli olmali'


def test_baglanti_kopunca_her_sey_gecersiz():
    c = CapabilityTracker(stale_after_s=3.0)
    c.on_sys_status(0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF, 100.0)
    c.saw('ATTITUDE', 100.0)
    assert c.snapshot(100.0)['attitude'] is True
    # 5 saniye sonra SYS_STATUS bayat
    assert all(v is False for v in c.snapshot(105.0).values()), 'baglanti yokken gecerli kaldi'


def test_mesaj_bayatlayinca_yetenek_duser():
    """SYS_STATUS sensoru var dese bile mesaj gelmiyorsa veri okunamaz."""
    tam = 0xFFFFFFFF
    c = CapabilityTracker(stale_after_s=2.0)
    c.on_sys_status(tam, tam, tam, 100.0)
    c.saw('ATTITUDE', 100.0)
    c.saw('GPS_RAW_INT', 100.0)
    assert c.snapshot(101.0)['position'] is True
    c.on_sys_status(tam, tam, tam, 102.5)       # SYS_STATUS taze kalsin
    assert c.snapshot(102.5)['position'] is False, 'GPS_RAW_INT bayatladi ama gecerli kaldi'
