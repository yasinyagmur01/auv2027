"""Gorev adimlari. ROS gerekmez: saf FSM mantigi."""
import math

import pytest

from auv_control.holds import AltitudeHold, HeadingHold
from auv_mission.steps import (
    ADIM_KAYDI, ArmStep, DONE, DriveStep, FAILED, GotoTargetStep, RUNNING,
    SetDepthStep, Step, SurfaceStep, TurnStep, WaitStep,
)


class SahteContext:
    """Adimlarin gordugu yuzeyin testlik karsiligi."""

    def __init__(self, **kw):
        self.heading = HeadingHold(deadband_rad=0.0)
        self.altitude_hold = AltitudeHold(deadband_m=0.0)
        self.targets = {}
        self.message = ''
        self.yaw = 0.0
        self.armed = False
        self.mode = ''
        self.depth = 0.0
        self.depth_valid = False
        self.depth_reason = 'veri_gelmedi'
        self.altitude = 0.0
        self.altitude_valid = False
        self.altitude_reason = 'veri_gelmedi'
        self.origin_valid = False
        self.origin_lat = self.origin_lon = 0.0
        self.est_lat = self.est_lon = 0.0
        self.axes = (0.0, 0.0, 0.0, 0.0)
        self.arm_requests = []
        self.mode_requests = []
        self.events = []
        for k, v in kw.items():
            setattr(self, k, v)

    def set_axes(self, f, l, v, y):
        self.axes = (f, l, v, y)

    def request_arm(self, arm):
        self.arm_requests.append(arm)

    def request_mode(self, mode):
        self.mode_requests.append(mode)

    def event(self, kind, label='', note=''):
        self.events.append((kind, label, note))

    def bearing_distance_to(self, hedef):
        return self._bd


# --- K4: zaman asimi zorunlu ------------------------------------------------

def test_zaman_asimsiz_adim_kurulamaz():
    """MIMARI.md K4. Gecen yil ArmStep zaman asimsizdi ve sonsuza kadar bekliyordu."""
    class Kotu(Step):
        def update(self, ctx, dt):
            return RUNNING

    with pytest.raises(ValueError):
        Kotu(timeout_s=None)
    with pytest.raises(ValueError):
        Kotu(timeout_s=0)
    with pytest.raises(ValueError):
        Kotu(timeout_s=-5)


def test_her_kayitli_adimin_zaman_asimi_var():
    ornekler = {
        'wait': {'seconds': 1},
        'arm': {},
        'set_mode': {'mode': 'MANUAL'},
        'turn': {'heading_deg': 0},
        'drive': {'seconds': 1},
        'spin': {'seconds': 1},
        'set_depth': {'depth_m': 1.0},
        'surface': {},
        'hold_altitude': {'altitude_m': 1.0, 'seconds': 1},
        'capture_origin': {},
        'goto_target': {'target': 'a'},
    }
    assert set(ornekler) == set(ADIM_KAYDI), 'kayit ile test listesi ayrismis'
    for tur, kw in ornekler.items():
        adim = ADIM_KAYDI[tur](**kw)
        assert adim.timeout_s > 0, '%s zaman asimsiz' % tur


# --- K2: requires kapisi ----------------------------------------------------

def test_requires_beyanlari():
    """Sensor gerektiren adimlar bunu ilan etmeli, yoksa kapi calismaz."""
    assert SetDepthStep(depth_m=1.0).requires == ('depth',)
    assert SurfaceStep().requires == ('depth',)
    assert ADIM_KAYDI['hold_altitude'](altitude_m=1, seconds=1).requires == ('altitude',)
    assert ADIM_KAYDI['capture_origin']().requires == ('position',)
    assert 'position' in GotoTargetStep(target='a').requires
    assert WaitStep(seconds=1).requires == ()
    assert ArmStep().requires == ()


# --- davranis ---------------------------------------------------------------

def test_wait_sure_dolunca_biter():
    ctx = SahteContext()
    a = WaitStep(seconds=1.0)
    a.enter(ctx)
    assert a.update(ctx, 0.5) == RUNNING
    assert a.update(ctx, 0.6) == DONE
    assert ctx.axes == (0.0, 0.0, 0.0, 0.0)


def test_arm_istek_gonderir_ve_onay_bekler():
    ctx = SahteContext()
    a = ArmStep(arm=True, retry_after_s=1.0)
    a.enter(ctx)
    assert ctx.arm_requests == [True]
    assert a.update(ctx, 0.1) == RUNNING, 'onay gelmeden bitti'
    ctx.armed = True
    assert a.update(ctx, 0.1) == DONE


def test_arm_yeniden_dener():
    ctx = SahteContext()
    a = ArmStep(arm=True, retry_after_s=1.0)
    a.enter(ctx)
    a.update(ctx, 1.2)
    assert ctx.arm_requests == [True, True], 'yeniden denemedi'


def test_set_depth_gecersiz_veriyle_basarisiz_olur():
    """En kritik test. Gecen yil bu durumda 30 s TAM DALIS komutu veriliyordu."""
    ctx = SahteContext(depth_valid=False, depth_reason='harici_baro_yok')
    a = SetDepthStep(depth_m=1.5)
    a.enter(ctx)
    assert a.update(ctx, 0.1) == FAILED
    assert 'harici_baro_yok' in a.reason
    assert ctx.axes == (0.0, 0.0, 0.0, 0.0), 'basarisiz adim itis birakti'


def test_set_depth_gecerli_veriyle_asagi_iter():
    ctx = SahteContext(depth_valid=True, depth=0.0)
    a = SetDepthStep(depth_m=2.0, gain=1.0, max_cmd=0.5)
    a.enter(ctx)
    assert a.update(ctx, 0.1) == RUNNING
    assert ctx.axes[2] < 0, 'sig iken asagi itmedi: %s' % (ctx.axes,)
    ctx.depth = 4.0
    a.update(ctx, 0.1)
    assert ctx.axes[2] > 0, 'derin iken yukari itmedi'


def test_surface_gecersiz_veriyle_basarisiz_olur():
    """Gecen yil depth=0 okuyup hic yukselmeden bitiyordu."""
    ctx = SahteContext(depth_valid=False, depth_reason='harici_baro_yok')
    a = SurfaceStep()
    a.enter(ctx)
    assert a.update(ctx, 0.1) == FAILED


def test_surface_dogrulanmadan_bitmez_ve_olay_uretir():
    ctx = SahteContext(depth_valid=True, depth=3.0)
    a = SurfaceStep(surface_depth_m=0.25, settle_s=1.0, label='Kare 1')
    a.enter(ctx)
    assert a.update(ctx, 0.5) == RUNNING
    assert ctx.axes[2] > 0, 'yukari itmedi'
    ctx.depth = 0.1
    assert a.update(ctx, 0.5) == RUNNING, 'settle beklemeden bitti'
    assert a.update(ctx, 0.6) == DONE
    assert ctx.events == [('surface', 'Kare 1', '')], 'yuzeye cikis olayi uretilmedi'


def test_goto_target_hedef_yoksa_basarisiz_olur():
    """Gecen yil True donuyordu, yani "vardim" diyordu (primitives.py:381-384)."""
    ctx = SahteContext(origin_valid=True)
    a = GotoTargetStep(target='kare1')
    a.enter(ctx)
    assert a.update(ctx, 0.1) == FAILED
    assert 'kare1' in a.reason


def test_goto_target_origin_yoksa_basarisiz_olur():
    ctx = SahteContext(origin_valid=False)
    ctx.targets['kare1'] = (40.0, 30.0)
    a = GotoTargetStep(target='kare1')
    a.enter(ctx)
    assert a.update(ctx, 0.1) == FAILED
    assert 'origin' in a.reason


def test_goto_target_varista_olay_uretir():
    ctx = SahteContext(origin_valid=True)
    ctx.targets['varis'] = (40.0, 30.0)
    ctx._bd = (0.0, 2.0)                       # 2 m kaldi, kabul yaricapi 4 m
    a = GotoTargetStep(target='varis', arrive_radius_m=4.0)
    a.enter(ctx)
    assert a.update(ctx, 0.1) == DONE
    assert ctx.events == [('arrival', 'varis', '')]


def test_goto_target_yanlis_yone_tam_gazla_gitmez():
    ctx = SahteContext(origin_valid=True, yaw=0.0)
    ctx.targets['k'] = (40.0, 30.0)
    ctx._bd = (180.0, 50.0)                    # tam arkamizda
    a = GotoTargetStep(target='k', throttle=1.0)
    a.enter(ctx)
    a.update(ctx, 0.1)
    assert ctx.axes[0] <= 0.31, 'hedefe donmeden tam gaz verdi: %s' % (ctx.axes,)


def test_turn_toleransta_settle_bekler():
    ctx = SahteContext(yaw=0.0)
    a = TurnStep(heading_deg=0, tolerance_deg=5, settle_s=1.0)
    a.enter(ctx)
    assert a.update(ctx, 0.5) == RUNNING, 'settle beklemeden bitti'
    assert a.update(ctx, 0.6) == DONE


def test_turn_uzaktayken_yaw_iter():
    ctx = SahteContext(yaw=0.0)
    a = TurnStep(heading_deg=90, tolerance_deg=5)
    a.enter(ctx)
    a.update(ctx, 0.1)
    assert ctx.axes[3] != 0.0, 'donmedi'
    assert ctx.axes[0] == 0.0 and ctx.axes[2] == 0.0, 'donerken baska eksen surdu'


def test_drive_kerterizi_tutar_ve_ileri_gider():
    ctx = SahteContext(yaw=0.0)
    a = DriveStep(seconds=2.0, throttle=0.4)
    a.enter(ctx)
    sonuc = a.update(ctx, 0.1)
    assert sonuc == RUNNING
    assert abs(ctx.axes[0] - 0.4) < 1e-9
    ctx.yaw = math.radians(20.0)               # sapti
    a.update(ctx, 0.1)
    assert ctx.axes[3] != 0.0, 'sapmaya ragmen duzeltmedi'


def test_drive_sure_dolunca_biter():
    ctx = SahteContext(yaw=0.0)
    a = DriveStep(seconds=1.0, throttle=0.4)
    a.enter(ctx)
    assert a.update(ctx, 0.5) == RUNNING
    assert a.update(ctx, 0.6) == DONE
