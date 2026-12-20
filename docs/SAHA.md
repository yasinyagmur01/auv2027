# Saha sırası — ilk otonom deneme

Bu belge havuz başında takip edilmek için yazıldı. Sıra önemli: her aşama bir
öncekinin kanıtlanmış olmasına dayanıyor.

Bugünkü donanım durumu için `DONANIM.md`, ağ için `../HABERLESME.md`, kumanda
zinciri için `../tools/kumanda/OKU_BENI.md`.

---

## Önce bilinmesi gerekenler

**`MOT_SPIN_ARM = 0.1`.** ARM komutunun kendisi, hiçbir çubuğa dokunulmadan
sekiz iticiyi de %10 gazda döndürür. Pervaneler takılı ve güç açıkken ARM
etmek, komut vermeden pervanelerin dönmesi demektir.

**Acil durdurma tek şeydir: DISARM.** Komutu kesmek durdurmaz, çünkü araç ARM
kaldığı sürece iticiler dönmeye devam eder.

```
python tools/dur.py
```

Bu doğrudan FC'ye gider. Jetson'daki ROS yığını kilitlenmiş, çökmüş ya da hiç
çalışmıyor olsa bile çalışır. Normal disarm tutmazsa zorla disarm dener.
Bağlantı yoksa bunu açıkça söyler. Bu betik havuz başındaki kişinin açık
terminalinde hazır beklemeli.

**Elle sürüş ile otonom yığın asla aynı anda çalıştırılmaz.** `rc_kopru.py`
doğrudan `tcp:192.168.3.30:5760` adresine yazar, ROS'un komut çoklayıcısını
atlar. İkisi birden açıkken FC'ye iki ayrı yazar komut gönderir ve FC en son
geleni uygular. Hangi komutun geçtiği öngörülemez. Bir aşamadan diğerine
geçmeden önce öncekini **Ctrl+C ile kapat**.

**Derinlik sensörü yok.** Araç suda yüzmeyi ya da batmayı yalnız kendi
sephiyesine göre yapar. Hiçbir görev adımı derinliği düzeltemez.

**Batarya izlenmiyor.** `BATT_MONITOR = 0`. Gerilim görünmüyor, yani dalış
süresini saatle elle sınırla.

---

## Aşama 0 — Eve giderken / gelmeden önce

Araçta enerji kalmasın. Jetson ve FC açık bırakılırsa araç bataryasından
besleniyorlarsa batarya iner; LiPo aşırı boşalırsa kalıcı zarar görür.

Havuza gelince sıra aşağıdaki gibi.

---

## Aşama 1 — Tek komut

Kontrol PC'sinde, herhangi bir dizinde:

```
saha
```

Jetson'ı kendi bulur (laboratuvarda `192.168.2.135`, uzaktan `192.168.3.30`),
zinciri sırayla doğrular, bozuk halkayı onarır ve hüküm verir. Beklenen:

```
A) Ag          enP7p1s0 (arac) link var, rx_packets > 0
B) FC          192.168.2.20 cevap veriyor
C) router      mavlink-router aktif
D) Telemetri   AKIYOR — sysid=1 armed=False
E) ROS yigini  calisiyor (kaydedici dahil)
F) Hazirlik    HAZIR (uyarilarla)
   -> SISTEM HAZIR
```

**Tüpten sonraki ilk açılışta** FC Jetson'dan yavaş gelir. O zaman:

```
saha bekle 120
```

`SORUN VAR` çıkarsa numaralı yapılacaklar listesini sırayla uygula, listeyi
atlamadan. Zincirin alt halkası düzelmeden üstü düzelmez.

Her koşu `~/auv2027/logs/kayit/<tarih_saat>/` altına kendiliğinden kaydedilir.
Elle başlatılacak bir şey yok. Havuza özel ad ve derinlik vermek istersen yığını
böyle kaldır:

```
saha menu   ->  7) Yigini durdur
ssh jetson
cd ~/auv2027/ros2_ws && . install/setup.bash
ros2 launch auv_bringup auv.launch.py kayit_etiketi:=havuz1 havuz_derinligi_m:=3.0
```

---

## Aşama 2 — Motor doğrulaması, elektrikçiler yanındayken

Bu, FC ile motorlar arasındaki zincirin tek kanıtıdır ve tek başına yapılmaz.

İki yoldan biri, tercih sırasıyla:

1. **İtici güç hattını kes** (ESC beslemesi ayrı kesilebiliyorsa), FC kendi
   beslemesinden açık kalsın.
2. **Pervaneleri sök.** Güç ayrılamıyorsa bu.

Sonra:

```
python tools/kumanda/rc_kopru.py --port COM8 --servo
```

CH5 ile ARM et ve her ekseni tek tek ver. Motor çıkışları çubukla birlikte
1500'den sapmalı. Eşleme (`DONANIM.md`): SERVO1-8 sırasıyla Motor 5, 1, 7, 3,
4, 8, 6, 2. Hangi fiziksel iticinin hangi komutta döndüğünü yaz.

Bu aşama bitmeden suya girilmez. Yanlış bağlanmış bir itici suda teşhis
edilmez, araç sadece tuhaf davranır.

---

## Aşama 3 — Suda elle sürüş

Araç suda, **kimse tutmuyor**, pervaneler takılı, güç açık.

```
python tools/kumanda/rc_kopru.py --port COM8
```

Betik çubuklar ortada değilse başlamaz. Gaz çubuğu kendiliğinden ortaya
dönmediği için onu elle ortala.

Dört ekseni ayrı ayrı dene: ileri, geri, yanal, dönüş. Ters tepki veren ekseni
not et; düzeltme `rc_kopru.py` içindeki `TERS_*` sabitlerinden yapılır, FC'deki
motor yönlerine dokunulmaz.

Araç ARM'lıyken bir kol boyundan fazla yaklaşma. ARM/DISARM ve `dur.py` kıyıdaki
kişide olsun.

---

## Aşama 4 — Otonom

Önce **`rc_kopru.py`'yi Ctrl+C ile kapat.** İki yazar olmayacak.

```
saha hazirlik                 # hukum HAZIR mi
```

Sonra Jetson'da, iki ayrı terminalde:

```
ros2 topic echo /auv/mission/state                    # izleme
ros2 service call /auv/mission/check std_srvs/srv/Trigger
ros2 service call /auv/mission/start std_srvs/srv/Trigger
```

`check` `success=False` derse görev **başlamaz** ve bu doğrudur: eksik yeteneği
yazar. Zorlama.

### Görev ne yapacak — `hareket_kabiliyeti`, 12 adım, ~49 saniye

| # | Adım | Süre | Ne olur |
|---|---|---|---|
| 1 | `wait` | 3 s | duyuru, kimse araca yakın olmasın diye |
| 2 | `arm` | ≤10 s | **sekiz itici %10 gazda dönmeye başlar** |
| 3 | `wait` | 2 s | |
| 4 | `drive` | 8 s | %40 gazda ileri, **başlangıç kerterizini tutarak** |
| 5 | `wait` | 2 s | eksenler nötr, araç hâlâ ARM |
| 6 | `drive` | 8 s | %40 gazda geri, aynı kerterizi tutarak |
| 7 | `wait` | 2 s | |
| 8 | `spin` | 6 s | kendi ekseninde bir yöne, 0.4 |
| 9 | `wait` | 2 s | |
| 10 | `spin` | 6 s | diğer yöne, 0.4 |
| 11 | `wait` | 2 s | |
| 12 | `arm false` | ≤10 s | DISARM, iticiler durur |

`drive` adımı mesafe değil **süre** tabanlıdır. Hız tablosu ölçülmediği için
mesafe hedefi vermiyoruz; uydurma bir mesafe raporlamaktansa süre tabanlı
gitmek dürüsttür.

`drive` sırasında kerteriz PID'i çalışır ve adımın başladığı andaki kerterizi
tutmaya çalışır. **PID kazançları tahmindir, havuzda ölçülmedi.** Araç ileri
giderken yalpalarsa sebebi budur; görevi iptal et ve kazançları düşür
(`auv_control/holds.py`, `HeadingHold`).

### Görev kendiliğinden durur

- Bir adım zaman aşımına uğrarsa görev iptal olur.
- Yetenek kaybolursa (IMU verisi bayatlarsa) iptal olur.
- İptal artık **DISARM da ister** — eksenleri sıfırlamak yetmez, çünkü ARM
  kaldığı sürece iticiler döner.

Elle iptal:

```
ros2 service call /auv/mission/abort std_srvs/srv/Trigger
```

Buna güvenme. Gerçek acil durdurma `python tools/dur.py`.

### Oto Kerteriz göstermek istenirse

`kerteriz_gosterimi` 0, 90, 180, 270 derecelere dönüp her birinde 4 saniye
kalır. Şartname 7.2.2 bunu zorunlu tutuyor, 2.4.3.1 videosunda gösterilmesi
gerekiyor. Yığını `mission_file` parametresiyle o göreve ayarlayıp çalıştır.

Oto İrtifa gösterilemez: altimetre takılı değil, adım `requires: altitude`
yüzünden başlamaz.

---

## Bugün yapılamayacaklar

| Ne | Neden |
|---|---|
| Dalış, yüzeye çıkış, derinlik tutma | derinlik sensörü yok (`requires: depth`) |
| Oto İrtifa | altimetre yok (`requires: altitude`) |
| Bir noktaya gitme, yarışma görevi | konum yok (`requires: position`) |
| Obje tespiti, işaretleme | kamera yok |
| Batarya süresi takibi | `BATT_MONITOR = 0` |

Bunların hiçbiri yazılım eksiği değil; hepsi donanım takıldığında yetenek
kapısından kendiliğinden açılır. Her sensör takıldığında
`ros2 run auv_bringup hazirlik` ile doğrula ve `DONANIM.md`'yi güncelle.
