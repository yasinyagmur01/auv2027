"""PID ve tutucular. ROS gerekmez."""
import math

from auv_control.holds import AltitudeHold, HeadingHold
from auv_control.pid import PID, wrap180, wrap_rad


def test_wrap180():
    assert wrap180(0) == 0
    assert wrap180(190) == -170
    assert wrap180(-190) == 170
    assert wrap180(360) == 0
    assert abs(wrap180(179.9) - 179.9) < 1e-9


def test_wrap_rad():
    assert abs(wrap_rad(0.0)) < 1e-12
    assert abs(wrap_rad(math.pi * 1.5) - (-math.pi * 0.5)) < 1e-9
    assert abs(wrap_rad(-math.pi * 1.5) - (math.pi * 0.5)) < 1e-9


def test_oransal_isaret():
    p = PID(kp=1.0, max_out=10.0)
    cikti, hata = p.update(10.0, 0.0, 0.1)
    assert hata == 10.0 and cikti == 10.0
    cikti, hata = p.update(0.0, 10.0, 0.1)
    assert hata == -10.0 and cikti == -10.0


def test_cikti_kirpilir():
    p = PID(kp=100.0, max_out=1.0)
    cikti, _ = p.update(10.0, 0.0, 0.1)
    assert cikti == 1.0
    cikti, _ = p.update(-10.0, 0.0, 0.1)
    assert cikti == -1.0


def test_integral_sarmasi_engellenir():
    """Doymus ciktida integral buyumemeli.

    Yoksa yuzeye dayanmis bir arac integrali doldurur ve engel kalkinca ters
    yone firlar.
    """
    p = PID(kp=1.0, ki=1.0, max_out=1.0, max_integral=100.0)
    for _ in range(50):
        p.update(10.0, 0.0, 0.1)        # surekli doymus, hata hep ayni yonde
    assert p.integral < 1.5, 'integral sardi: %s' % p.integral


def test_integral_doymamis_durumda_birikir():
    p = PID(kp=0.0, ki=1.0, max_out=10.0)
    for _ in range(10):
        p.update(1.0, 0.0, 0.1)
    assert abs(p.integral - 1.0) < 1e-9, 'integral birikmedi: %s' % p.integral


def test_reset_temizler():
    p = PID(kp=1.0, ki=1.0, kd=1.0, max_out=10.0)
    p.update(1.0, 0.0, 0.1)
    p.reset()
    assert p.integral == 0.0
    # reset sonrasi ilk cagri turev uretmemeli
    cikti, _ = p.update(1.0, 0.0, 0.1)
    assert abs(cikti - (1.0 + 0.1)) < 1e-9, 'reset sonrasi turev sizdi: %s' % cikti


def test_dt_sifirken_cokmez():
    p = PID(kp=1.0, ki=1.0, kd=1.0, max_out=10.0)
    cikti, hata = p.update(1.0, 0.0, 0.0)
    assert hata == 1.0 and cikti == 1.0, 'dt=0 iken turev/integral karisti'


def test_kerteriz_en_kisa_yoldan_doner():
    """350 dereceden 10 dereceye gidis +20 derecelik yol olmali, -340 degil."""
    h = HeadingHold(kp=1.0, ki=0.0, kd=0.0, max_out=1.0, deadband_rad=0.0)
    h.set_target(math.radians(10.0))
    cikti, hata, hazir = h.update(math.radians(350.0), 0.1)
    assert hazir
    assert hata > 0, 'kisa yol bulunamadi, hata=%s rad' % hata
    assert abs(math.degrees(hata) - 20.0) < 1e-6


def test_kerteriz_hedefsiz_notr():
    h = HeadingHold()
    cikti, hata, hazir = h.update(1.0, 0.1)
    assert (cikti, hata, hazir) == (0.0, 0.0, False)


def test_kerteriz_olu_bolgede_itmez():
    h = HeadingHold(deadband_rad=math.radians(2.0))
    h.set_target(0.0)
    cikti, hata, hazir = h.update(math.radians(1.0), 0.1)
    assert cikti == 0.0, 'olu bolgede pervane calisti'
    assert hazir is True


def test_irtifa_isareti_dogru():
    """Hedeften ALCAKSA yukari itmeli, YUKSEKSE asagi.

    Dikey eksen + yukari. Hedef 2 m, olculen 1 m ise yukselmeliyiz.
    """
    a = AltitudeHold(kp=1.0, ki=0.0, kd=0.0, max_out=1.0, deadband_m=0.0)
    a.set_target(2.0)
    yukari, _, _ = a.update(1.0, 0.1)
    assert yukari > 0, 'alcakken asagi itti'
    a.set_target(2.0)
    asagi, _, _ = a.update(3.0, 0.1)
    assert asagi < 0, 'yuksekken yukari itti'


def test_irtifa_integrali_kaldirma_ofsetini_kapatir():
    """Sabit hata altinda integral birikip ciktiyi buyutmeli."""
    a = AltitudeHold(kp=0.0, ki=0.5, kd=0.0, max_out=1.0, deadband_m=0.0)
    a.set_target(2.0)
    ilk, _, _ = a.update(1.5, 0.1)
    for _ in range(10):
        son, _, _ = a.update(1.5, 0.1)
    assert son > ilk, 'integral kaldirma ofsetini kapatmiyor'


def test_irtifa_hedefsiz_notr():
    a = AltitudeHold()
    a.target_m = None
    assert a.update(1.0, 0.1) == (0.0, 0.0, False)
