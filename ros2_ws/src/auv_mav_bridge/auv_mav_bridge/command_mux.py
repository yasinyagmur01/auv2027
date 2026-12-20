"""Hareket komutu coklayicisi (mux).

docs/MIMARI.md K3: FC'ye hareket komutunu yalniz auv_mav_bridge yazar. Birden fazla
kaynak ayni anda komut uretebilir (elle surus, gorev, kerteriz tutucu); hangisinin
gececegine burasi karar verir.

Kural: en kucuk oncelik sayisi kazanir, ama yalniz komutu TAZE ise. Hicbir kaynak taze
degilse notr doner.

Neden notr, neden "son degeri tut" degil: ArduSub son MANUAL_CONTROL setpoint'ini
yeni mesaj gelmese de tutar. Kaynak susunca gondermeyi kesmek iticileri durdurmaz,
son komutu kalici hale getirir. Bu yuzden kaynak kaybinda ACIKCA notr gonderilir.
"""

NEUTRAL = (0.0, 0.0, 0.0, 0.0)   # ileri, yanal, dikey, yaw

# Kucuk sayi = yuksek oncelik
ONCELIK = {
    'teleop': 1,       # insan surucu her zaman gorevi ezer
    'mission': 2,
    'heading_hold': 3,
    'altitude_hold': 3,
}
VARSAYILAN_ONCELIK = 9


class CommandMux:
    def __init__(self, timeout_s: float = 1.0):
        self.timeout_s = float(timeout_s)
        self._kaynaklar = {}     # ad -> (eksenler, zaman)

    def submit(self, source: str, axes, now: float) -> None:
        """axes: (ileri, yanal, dikey, yaw), her biri -1.0..+1.0."""
        self._kaynaklar[str(source)] = (tuple(float(v) for v in axes), float(now))

    def resolve(self, now: float):
        """(eksenler, kazanan_kaynak) doner. Taze kaynak yoksa (NEUTRAL, None)."""
        kazanan, kazanan_oncelik = None, None
        for ad, (eksenler, t) in self._kaynaklar.items():
            if now - t > self.timeout_s:
                continue
            o = ONCELIK.get(ad, VARSAYILAN_ONCELIK)
            if kazanan_oncelik is None or o < kazanan_oncelik:
                kazanan, kazanan_oncelik = (ad, eksenler), o
        if kazanan is None:
            return NEUTRAL, None
        return kazanan[1], kazanan[0]

    def clear(self, source: str) -> None:
        self._kaynaklar.pop(str(source), None)


def to_manual_control(axes):
    """(-1..1) eksenleri MAVLink MANUAL_CONTROL alanlarina cevirir.

    ArduSub: x, y, r -1000..1000 ; z 0..1000 ve 500 = notr (dikey itis yok).
    z'nin 500 merkezli olmasi onemlidir: 0 gondermek TAM ASAGI demektir.
    """
    ileri, yanal, dikey, yaw = (max(-1.0, min(1.0, float(v))) for v in axes)
    return (
        int(round(ileri * 1000)),
        int(round(yanal * 1000)),
        int(round(500 + dikey * 500)),
        int(round(yaw * 1000)),
    )
