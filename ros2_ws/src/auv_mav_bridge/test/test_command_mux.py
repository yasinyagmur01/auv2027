"""Komut coklayicisinin dogrulanmasi."""
from auv_mav_bridge.command_mux import CommandMux, to_manual_control, NEUTRAL


def test_taze_kaynak_yoksa_notr():
    m = CommandMux(timeout_s=1.0)
    assert m.resolve(100.0) == (NEUTRAL, None)


def test_teleop_gorevi_ezer():
    m = CommandMux(timeout_s=1.0)
    m.submit('mission', (0.5, 0, 0, 0), 100.0)
    m.submit('teleop', (-0.5, 0, 0, 0), 100.0)
    eksenler, kazanan = m.resolve(100.0)
    assert kazanan == 'teleop'
    assert eksenler[0] == -0.5


def test_bayat_kaynak_dikkate_alinmaz():
    m = CommandMux(timeout_s=1.0)
    m.submit('teleop', (1.0, 0, 0, 0), 100.0)
    m.submit('mission', (0.3, 0, 0, 0), 102.0)
    eksenler, kazanan = m.resolve(102.0)
    assert kazanan == 'mission', 'bayat teleop hala kazandi'
    assert eksenler[0] == 0.3


def test_butun_kaynaklar_bayatlayinca_notr():
    m = CommandMux(timeout_s=1.0)
    m.submit('teleop', (1.0, 1.0, 1.0, 1.0), 100.0)
    assert m.resolve(100.5)[1] == 'teleop'
    assert m.resolve(102.0) == (NEUTRAL, None), 'bayatlayinca son deger tutuldu'


def test_bilinmeyen_kaynak_en_dusuk_oncelik():
    m = CommandMux(timeout_s=1.0)
    m.submit('rastgele', (1.0, 0, 0, 0), 100.0)
    m.submit('mission', (0.2, 0, 0, 0), 100.0)
    assert m.resolve(100.0)[1] == 'mission'


def test_z_ekseni_500_merkezli():
    """ArduSub'da z 0..1000 ve 500 = notr. 0 gondermek TAM ASAGI demektir."""
    assert to_manual_control((0, 0, 0, 0)) == (0, 0, 500, 0)
    assert to_manual_control((0, 0, 1.0, 0))[2] == 1000      # tam yukari
    assert to_manual_control((0, 0, -1.0, 0))[2] == 0        # tam asagi
    assert to_manual_control((0, 0, 0.5, 0))[2] == 750


def test_eksenler_kirpilir():
    x, y, z, r = to_manual_control((5.0, -5.0, 5.0, -5.0))
    assert (x, y, z, r) == (1000, -1000, 1000, -1000)
    for v in (x, y, r):
        assert -1000 <= v <= 1000
    assert 0 <= z <= 1000


def test_clear_kaynagi_dusurur():
    m = CommandMux(timeout_s=1.0)
    m.submit('teleop', (1.0, 0, 0, 0), 100.0)
    m.clear('teleop')
    assert m.resolve(100.0) == (NEUTRAL, None)
