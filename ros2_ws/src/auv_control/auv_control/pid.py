"""Integral sarmasina karsi korumali PID.

Oto Kerteriz ve Oto Irtifa icin ortak. Iki denetleyicinin ihtiyaci farkli:
  kerteriz  — akintiya karsi kucuk bir integral yeter, cogunlukla PD gibi calisir
  irtifa    — kaldirma kuvveti farki surekli bir ofset yaratir, integral SART

Sarmaya karsi koruma: cikti doydugunda ve hata ayni yonde devam ediyorsa integral
biriktirilmez. Boyle bir koruma olmadan su yuzeyine dayanmis bir arac integrali
doldurur ve sonra ters yone firlar.
"""
import math


def wrap180(aci_derece: float) -> float:
    """Aciyi -180..+180 araligina getirir."""
    return (float(aci_derece) + 180.0) % 360.0 - 180.0


def wrap_rad(aci_radyan: float) -> float:
    """Aciyi -pi..+pi araligina getirir."""
    return (float(aci_radyan) + math.pi) % (2.0 * math.pi) - math.pi


class PID:

    def __init__(self, kp, ki=0.0, kd=0.0, max_out=1.0, max_integral=None,
                 wrap=None):
        """wrap: hata donusumu. Aci denetimi icin wrap180 ya da wrap_rad verin."""
        self.kp = float(kp)
        self.ki = float(ki)
        self.kd = float(kd)
        self.max_out = abs(float(max_out))
        self.max_integral = self.max_out if max_integral is None else abs(float(max_integral))
        self.wrap = wrap
        self.reset()

    def reset(self):
        self._integral = 0.0
        self._onceki_hata = None

    @property
    def integral(self):
        return self._integral

    def update(self, hedef, olculen, dt):
        """(cikti, hata) doner. dt <= 0 ise turev ve integral atlanir."""
        hata = float(hedef) - float(olculen)
        if self.wrap is not None:
            hata = self.wrap(hata)

        turev = 0.0
        if self._onceki_hata is not None and dt > 0.0:
            d = hata - self._onceki_hata
            if self.wrap is not None:
                d = self.wrap(d)
            turev = d / dt
        self._onceki_hata = hata

        # Integral once denenir, doyma kontrolu sonra yapilir (kosullu biriktirme).
        aday_integral = self._integral
        if dt > 0.0 and self.ki != 0.0:
            aday_integral += hata * dt
            aday_integral = max(-self.max_integral, min(self.max_integral, aday_integral))

        ham = self.kp * hata + self.ki * aday_integral + self.kd * turev
        cikti = max(-self.max_out, min(self.max_out, ham))

        # Sarma korumasi: cikti doydu ve hata ciktiyi daha da doyuracak yondeyse
        # integrali buyutme.
        doydu = ham != cikti
        ayni_yon = (ham > 0 and hata > 0) or (ham < 0 and hata < 0)
        if not (doydu and ayni_yon):
            self._integral = aday_integral

        return cikti, hata
