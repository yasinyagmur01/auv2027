"""Oto Kerteriz ve Oto Irtifa — kutuphane, dugum degil.

Sartname 7.2.2 ikisini de zorunlu tutuyor:
  Oto Irtifa   deniz dibinden istenen yukseklikte sabit kalma
  Oto Kerteriz istenen yone bakmaya devam etme
2.4.3.1 videosu ikisinin calistigini kontrol ekrani goruntusuyle birlikte
gostermeyi sart kosuyor ve o asama finale giris sartidir.

Neden kutuphane: bir AUV'de eksenler birlikte surulur. Arac ileri giderken
kerterizini tutar, ayni anda irtifasini korur. Her denetleyici ayri bir dugum
olsaydi ve her biri tam bir hareket komutu yayinlasaydi, coklayici tek kazanan
secmek zorunda kalirdi ve biri digerini ezerdi. Bunun yerine gorev dugumu
eksenleri kendisi birlestirir.

ONEMLI: Oto Irtifa DERINLIK degil IRTIFA tutar. ArduSub'in kendi ALT_HOLD kipi
basinctan derinlik tutar; sartnamenin istedigi deniz dibinden yukseklik ve o
altimetre/eko sonar/DVL ister. Ikisi karistirilirsa egimli dipte arac dibe surter.
"""

from .pid import PID, wrap_rad


class HeadingHold:
    """Oto Kerteriz. Girdi yaw (radyan), cikti yaw ekseni (-1..+1)."""

    # ArduSub varsayilani ATC_RAT_YAW_P=0.18. Bu kazanclar OLCULMEDI; havuzda
    # ayarlanmali. Kucuk baslanmasinin sebebi salinim yerine yavas donustur.
    def __init__(self, kp=0.8, ki=0.05, kd=0.15, max_out=0.6, deadband_rad=0.035):
        self.pid = PID(kp, ki, kd, max_out=max_out, wrap=wrap_rad)
        self.deadband = abs(float(deadband_rad))   # ~2 derece
        self.target_rad = None

    def set_target(self, yaw_rad):
        """Hedefi degistirir ve PID'i sifirlar. Yeni bir manevra icin kullanin."""
        self.target_rad = float(yaw_rad)
        self.pid.reset()

    def retarget(self, yaw_rad):
        """Hedefi PID durumunu SIFIRLAMADAN gunceller.

        Hedefe dogru surerken kerteriz her cevrimde yeniden hesaplanir. Her
        cevrimde set_target cagirmak integrali ve turevi sifirlar, yani
        denetleyici hicbir zaman calismaya baslayamaz.
        """
        self.target_rad = float(yaw_rad)

    def reset(self):
        self.pid.reset()

    def update(self, yaw_rad, dt):
        """(yaw_ekseni, hata_rad, hazir) doner. Hedef yoksa (0, 0, False)."""
        if self.target_rad is None:
            return 0.0, 0.0, False
        cikti, hata = self.pid.update(self.target_rad, float(yaw_rad), dt)
        if abs(hata) <= self.deadband:
            # Olu bolgede itme: pervane bosuna calismasin, pusula gurultusu
            # araci surekli sagdan sola sallamasin.
            return 0.0, hata, True
        return cikti, hata, True


class AltitudeHold:
    """Oto Irtifa. Girdi dipten yukseklik (m), cikti dikey eksen (-1..+1).

    Kaldirma kuvveti farki surekli bir ofset yaratir, bu yuzden integral sarttir.
    """

    def __init__(self, kp=0.6, ki=0.15, kd=0.1, max_out=0.5, deadband_m=0.1):
        self.pid = PID(kp, ki, kd, max_out=max_out, wrap=None)
        self.deadband = abs(float(deadband_m))
        self.target_m = None

    def set_target(self, altitude_m):
        self.target_m = float(altitude_m)
        self.pid.reset()

    def reset(self):
        self.pid.reset()

    def update(self, altitude_m, dt):
        """(dikey_eksen, hata_m, hazir) doner.

        Hedeften YUKSEK isek hata negatif olur ve asagi itilmemiz gerekir; PID'in
        isareti bunu dogrudan verir cunku dikey eksen + yukaridir.
        """
        if self.target_m is None:
            return 0.0, 0.0, False
        cikti, hata = self.pid.update(self.target_m, float(altitude_m), dt)
        if abs(hata) <= self.deadband:
            return 0.0, hata, True
        return cikti, hata, True
