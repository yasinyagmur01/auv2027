"""Gorev adimlari.

docs/MIMARI.md:
  K2  Her adim neye ihtiyac duydugunu ilan eder. Gerekli girdi yoksa adim
      BASLAMAZ ya da DURUR; sessizce devam etmez ve "basarili" donmez.
  K4  Her beklemenin zaman asimi vardir. Zaman asimsiz adim yasaktir.

Gecen yilin uc hatasi burada yapisal olarak imkansiz:
  ArmStep zaman asimsizdi (primitives.py:81-97); FC reddederse gorev sonsuza
    kadar asili kaliyordu. Artik taban sinif timeout_s olmadan adim kurulmasina
    izin vermiyor.
  GotoTargetStep hedef ya da origin yoksa True donuyordu (primitives.py:381-384),
    yani "vardim" diyordu. Artik requires kapisi adimi hic baslatmaz.
  CaptureOriginStep zaman asiminda "gorev DR origin OLMADAN devam ediyor" deyip
    True donuyordu (primitives.py:354-356). Artik FAILED doner.
"""

import math

# Adim sonuclari
RUNNING = 'running'
DONE = 'done'
FAILED = 'failed'


class Step:
    """Adim taban sinifi.

    requires : bu adimin calismasi icin gerekli yetenekler (Capabilities alanlari)
    timeout_s: adimin en fazla ne kadar surebilecegi. None YASAK.
    """

    name = 'adim'
    requires = ()

    def __init__(self, timeout_s, name=None):
        if timeout_s is None:
            raise ValueError(
                '%s: timeout_s zorunlu. Zaman asimsiz adim yasak (MIMARI.md K4).'
                % type(self).__name__)
        t = float(timeout_s)
        if t <= 0.0:
            raise ValueError('%s: timeout_s pozitif olmali, %r verildi'
                             % (type(self).__name__, timeout_s))
        self.timeout_s = t
        if name:
            self.name = name
        self.reason = ''

    def enter(self, ctx):
        ctx.set_axes(0.0, 0.0, 0.0, 0.0)

    def update(self, ctx, dt):
        raise NotImplementedError

    def exit(self, ctx):
        ctx.set_axes(0.0, 0.0, 0.0, 0.0)

    def fail(self, reason):
        self.reason = reason
        return FAILED


# --- yetenek gerektirmeyen adimlar -----------------------------------------

class WaitStep(Step):
    """Nötr bekleme. Geri sayim istenirse mesaj yayinlar."""

    requires = ()

    def __init__(self, seconds, announce=False, name=None):
        super().__init__(timeout_s=float(seconds) + 5.0,
                         name=name or 'bekle %.0f s' % float(seconds))
        self.seconds = float(seconds)
        self.announce = bool(announce)
        self.t = 0.0

    def enter(self, ctx):
        self.t = 0.0
        ctx.set_axes(0.0, 0.0, 0.0, 0.0)

    def update(self, ctx, dt):
        self.t += dt
        ctx.set_axes(0.0, 0.0, 0.0, 0.0)
        if self.announce:
            ctx.message = 'Geri sayim: %d' % max(0, int(self.seconds - self.t) + 1)
        return DONE if self.t >= self.seconds else RUNNING


class ArmStep(Step):
    """ARM ya da DISARM. Zaman asiminda FAILED doner, sonsuza kadar beklemez."""

    requires = ()

    def __init__(self, arm=True, timeout_s=10.0, retry_after_s=2.0):
        super().__init__(timeout_s, name='arm' if arm else 'disarm')
        self.arm = bool(arm)
        self.retry_after = float(retry_after_s)
        self.t = 0.0
        self._son_istek = 0.0

    def enter(self, ctx):
        self.t = 0.0
        self._son_istek = 0.0
        ctx.set_axes(0.0, 0.0, 0.0, 0.0)
        ctx.request_arm(self.arm)

    def update(self, ctx, dt):
        self.t += dt
        ctx.set_axes(0.0, 0.0, 0.0, 0.0)
        if ctx.armed == self.arm:
            return DONE
        if self.t - self._son_istek >= self.retry_after:
            self._son_istek = self.t
            ctx.request_arm(self.arm)
            ctx.message = '%s yeniden deneniyor (%.0f s)' % (self.name, self.t)
        return RUNNING    # zaman asimini FSM uygular


class SetModeStep(Step):
    requires = ()

    def __init__(self, mode, timeout_s=10.0, retry_after_s=2.0):
        super().__init__(timeout_s, name='kip: %s' % mode)
        self.mode = str(mode).upper()
        self.retry_after = float(retry_after_s)
        self.t = 0.0
        self._son_istek = 0.0

    def enter(self, ctx):
        self.t = 0.0
        self._son_istek = 0.0
        ctx.set_axes(0.0, 0.0, 0.0, 0.0)
        ctx.request_mode(self.mode)

    def update(self, ctx, dt):
        self.t += dt
        ctx.set_axes(0.0, 0.0, 0.0, 0.0)
        if ctx.mode == self.mode:
            return DONE
        if self.t - self._son_istek >= self.retry_after:
            self._son_istek = self.t
            ctx.request_mode(self.mode)
        return RUNNING


# --- kerteriz gerektiren adimlar -------------------------------------------

class TurnStep(Step):
    """Verilen aciya don ve orada kal. Aci mutlak (derece, 0 = Kuzey)."""

    requires = ('attitude', 'heading')

    def __init__(self, heading_deg, tolerance_deg=5.0, settle_s=1.0,
                 timeout_s=45.0):
        super().__init__(timeout_s, name='don: %.0f derece' % float(heading_deg))
        self.hedef_rad = math.radians(float(heading_deg))
        self.tolerance_rad = math.radians(abs(float(tolerance_deg)))
        self.settle_s = float(settle_s)
        self._settle = 0.0

    def enter(self, ctx):
        self._settle = 0.0
        ctx.heading.set_target(self.hedef_rad)
        ctx.set_axes(0.0, 0.0, 0.0, 0.0)

    def update(self, ctx, dt):
        yaw_cikti, hata, hazir = ctx.heading.update(ctx.yaw, dt)
        if not hazir:
            return self.fail('kerteriz denetleyicisi hazir degil')
        ctx.set_axes(0.0, 0.0, 0.0, yaw_cikti)
        ctx.message = 'kerteriz hatasi %.1f derece' % math.degrees(hata)
        if abs(hata) <= self.tolerance_rad:
            self._settle += dt
            if self._settle >= self.settle_s:
                return DONE
        else:
            self._settle = 0.0
        return RUNNING


class DriveStep(Step):
    """Sureyle ileri git, kerterizi tutarak. Mesafe degil SURE tabanli.

    Mesafe tabanli surus icin hiz tablosu olculmus olmali; olculmeden sure
    tabanli gitmek daha durust, cunku uydurma bir mesafe raporlamaz.
    """

    requires = ('attitude', 'heading')

    def __init__(self, seconds, throttle=0.4, heading_deg=None, timeout_s=None):
        super().__init__(timeout_s if timeout_s else float(seconds) + 10.0,
                         name='ileri %.0f s' % float(seconds))
        self.seconds = float(seconds)
        self.throttle = max(-1.0, min(1.0, float(throttle)))
        self.heading_deg = heading_deg
        self.t = 0.0

    def enter(self, ctx):
        self.t = 0.0
        hedef = ctx.yaw if self.heading_deg is None else math.radians(self.heading_deg)
        ctx.heading.set_target(hedef)
        ctx.set_axes(0.0, 0.0, 0.0, 0.0)

    def update(self, ctx, dt):
        self.t += dt
        yaw_cikti, hata, hazir = ctx.heading.update(ctx.yaw, dt)
        if not hazir:
            return self.fail('kerteriz denetleyicisi hazir degil')
        ctx.set_axes(self.throttle, 0.0, 0.0, yaw_cikti)
        ctx.message = 'ileri %.1f/%.0f s, sapma %.1f derece' % (
            self.t, self.seconds, math.degrees(hata))
        return DONE if self.t >= self.seconds else RUNNING


class SpinStep(Step):
    """Kendi ekseninde don. Sartname 2.4.3.1 hareket kabiliyeti gosteriminde isteniyor."""

    requires = ('attitude',)

    def __init__(self, seconds, rate=0.5, timeout_s=None):
        super().__init__(timeout_s if timeout_s else float(seconds) + 10.0,
                         name='kendi ekseninde don %.0f s' % float(seconds))
        self.seconds = float(seconds)
        self.rate = max(-1.0, min(1.0, float(rate)))
        self.t = 0.0

    def enter(self, ctx):
        self.t = 0.0

    def update(self, ctx, dt):
        self.t += dt
        ctx.set_axes(0.0, 0.0, 0.0, self.rate)
        return DONE if self.t >= self.seconds else RUNNING


# --- derinlik gerektiren adimlar -------------------------------------------

class SetDepthStep(Step):
    """Hedef derinlige in ve orada kal.

    requires=('depth',) oldugu icin harici barometre takili degilken bu adim
    HIC BASLAMAZ. Gecen yil tam burasi araci dibe gonderiyordu: sensor yokken
    derinlik 0.0 okunuyor, hata 0.5 m'den buyuk kaliyor ve adim 30 saniye TAM
    DALIS komutu verip "tamam" diyordu.
    """

    requires = ('depth',)

    def __init__(self, depth_m, tolerance_m=0.2, settle_s=2.0, gain=0.8,
                 max_cmd=0.5, timeout_s=60.0):
        super().__init__(timeout_s, name='derinlik %.2f m' % float(depth_m))
        self.hedef = float(depth_m)
        self.tolerance = abs(float(tolerance_m))
        self.settle_s = float(settle_s)
        self.gain = float(gain)
        self.max_cmd = abs(float(max_cmd))
        self._settle = 0.0

    def enter(self, ctx):
        self._settle = 0.0
        ctx.set_axes(0.0, 0.0, 0.0, 0.0)

    def update(self, ctx, dt):
        if not ctx.depth_valid:
            return self.fail('derinlik verisi gecersiz: %s' % ctx.depth_reason)
        hata = ctx.depth - self.hedef          # + ise cok derindeyiz
        cikti = max(-self.max_cmd, min(self.max_cmd, self.gain * hata))
        ctx.set_axes(0.0, 0.0, cikti, 0.0)     # dikey eksen + yukari
        ctx.message = 'derinlik %.2f / %.2f m' % (ctx.depth, self.hedef)
        if abs(hata) <= self.tolerance:
            self._settle += dt
            if self._settle >= self.settle_s:
                return DONE
        else:
            self._settle = 0.0
        return RUNNING


class SurfaceStep(Step):
    """Yuzeye cik ve dogrula.

    Sartname 7.3.2 puanlarinin cogu yuzeye cikisa bagli (Kare 1 ve Kare 2 icin
    20'ser, varista 30). "Baska herhangi bir yerde yuzeye cikis 0 puan", yani
    nerede cikildigi puanin kendisi kadar onemli.
    Derinlik dogrulanmadan bu adim BITMEZ: gecen yil depth=0 okuyup hic
    yukselmeden bitiyordu.
    """

    requires = ('depth',)

    def __init__(self, surface_depth_m=0.25, climb_cmd=0.6, settle_s=2.0,
                 timeout_s=60.0, label=''):
        super().__init__(timeout_s, name='yuzeye cik%s' % (' (%s)' % label if label else ''))
        self.surface_depth = abs(float(surface_depth_m))
        self.climb = abs(float(climb_cmd))
        self.settle_s = float(settle_s)
        self.label = label
        self._settle = 0.0
        self._bildirildi = False

    def enter(self, ctx):
        self._settle = 0.0
        self._bildirildi = False

    def update(self, ctx, dt):
        if not ctx.depth_valid:
            return self.fail('derinlik verisi gecersiz: %s' % ctx.depth_reason)
        ctx.set_axes(0.0, 0.0, self.climb, 0.0)
        ctx.message = 'yukseliyor, derinlik %.2f m' % ctx.depth
        if ctx.depth <= self.surface_depth:
            self._settle += dt
            if self._settle >= self.settle_s:
                if not self._bildirildi:
                    # Tablo 4 bonusu: KKY'de zaman damgasiyla bildirim
                    ctx.event('surface', self.label)
                    self._bildirildi = True
                return DONE
        else:
            self._settle = 0.0
        return RUNNING


class HoldAltitudeStep(Step):
    """Oto Irtifa. Sartname 7.2.2 zorunlu tutuyor."""

    requires = ('altitude',)

    def __init__(self, altitude_m, seconds, timeout_s=None):
        super().__init__(timeout_s if timeout_s else float(seconds) + 15.0,
                         name='irtifa tut %.2f m' % float(altitude_m))
        self.hedef = float(altitude_m)
        self.seconds = float(seconds)
        self.t = 0.0

    def enter(self, ctx):
        self.t = 0.0
        ctx.altitude_hold.set_target(self.hedef)

    def update(self, ctx, dt):
        if not ctx.altitude_valid:
            return self.fail('irtifa verisi gecersiz: %s' % ctx.altitude_reason)
        self.t += dt
        cikti, hata, hazir = ctx.altitude_hold.update(ctx.altitude, dt)
        if not hazir:
            return self.fail('irtifa denetleyicisi hazir degil')
        ctx.set_axes(0.0, 0.0, cikti, 0.0)
        ctx.message = 'irtifa %.2f / %.2f m' % (ctx.altitude, self.hedef)
        return DONE if self.t >= self.seconds else RUNNING


# --- konum gerektiren adimlar ----------------------------------------------

class CaptureOriginStep(Step):
    """GNSS origin yakala. Alinamazsa FAILED.

    Gecen yil zaman asiminda "gorev DR origin OLMADAN devam ediyor" deyip True
    donuyordu. Origin olmadan konum tabanli hicbir sey anlamli degil ve seyir
    izi haritaya oturtulamaz; sartname 7.3.2 geregi izi gosterilemeyen deneme
    tumden gecersiz. Bu yuzden devam etmek degil durmak dogru.
    """

    requires = ('position',)

    def __init__(self, timeout_s=60.0):
        super().__init__(timeout_s, name='origin yakala')

    def update(self, ctx, dt):
        ctx.set_axes(0.0, 0.0, 0.0, 0.0)
        if ctx.origin_valid:
            ctx.message = 'origin: %.6f, %.6f' % (ctx.origin_lat, ctx.origin_lon)
            return DONE
        ctx.message = 'GNSS fix bekleniyor'
        return RUNNING


class GotoTargetStep(Step):
    """Hedefe kerteriz duzelterek git. Hedef yoksa FAILED, "vardim" DEMEZ."""

    requires = ('attitude', 'heading', 'position')

    def __init__(self, target, arrive_radius_m=4.0, throttle=0.5, timeout_s=240.0):
        super().__init__(timeout_s, name='hedefe git: %s' % target)
        self.target = str(target)
        # Sartname 7.3.1 varis kabul yaricapi 4 m
        self.arrive = float(arrive_radius_m)
        self.throttle = max(0.0, min(1.0, float(throttle)))

    def enter(self, ctx):
        ctx.set_axes(0.0, 0.0, 0.0, 0.0)

    def update(self, ctx, dt):
        hedef = ctx.targets.get(self.target)
        if hedef is None:
            return self.fail('hedef tanimli degil: %s' % self.target)
        if not ctx.origin_valid:
            return self.fail('origin yok, hedefe gidilemez')
        brg, dist = ctx.bearing_distance_to(hedef)
        if dist <= self.arrive:
            ctx.message = '%s hedefine varildi (%.1f m)' % (self.target, dist)
            ctx.event('arrival', self.target)
            return DONE
        # retarget: PID durumunu sifirlamadan hedefi guncelle. Her cevrimde
        # set_target cagirmak integrali ve turevi sifirlardi.
        ctx.heading.retarget(math.radians(brg))
        yaw_cikti, hata, hazir = ctx.heading.update(ctx.yaw, dt)
        if not hazir:
            return self.fail('kerteriz denetleyicisi hazir degil')
        # Hedefe dogru donene kadar yavas git; yanlis yone tam gazla gitme.
        gaz = self.throttle if abs(hata) < math.radians(30.0) else self.throttle * 0.3
        ctx.set_axes(gaz, 0.0, 0.0, yaw_cikti)
        ctx.message = '%s: %.1f m, kerteriz %.0f derece' % (self.target, dist, brg)
        return RUNNING


ADIM_KAYDI = {
    'wait': WaitStep,
    'arm': ArmStep,
    'set_mode': SetModeStep,
    'turn': TurnStep,
    'drive': DriveStep,
    'spin': SpinStep,
    'set_depth': SetDepthStep,
    'surface': SurfaceStep,
    'hold_altitude': HoldAltitudeStep,
    'capture_origin': CaptureOriginStep,
    'goto_target': GotoTargetStep,
}
