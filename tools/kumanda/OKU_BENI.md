# Kumanda ile elle sürüş

Yarınki havuz denemesinin komuta zinciri. Otonomi **değildir**; şartname 7.2.2 otonom
görev sırasında kablodan komut gönderilmesini yasaklıyor, 7.3.2.3 yaptırımı görevin
sonlandırılması. Bu zincir yalnız elle sürüş ve hareket kabiliyeti testi içindir.

## Neden bu yoldan

2,4 GHz telsiz suyun altına geçmez. Alıcı su üstünde kalmak zorunda, komutlar kablodan
inmek zorunda. Alıcıyı araca koyup CUAV'a SBUS ile bağlamak bu yüzden işe yaramaz.

```
AT9S kumanda
  → alıcı  (kıyıda, su üstünde)
  → Arduino  D2..D6, PWM darbe genişliği okur
  → USB seri  115200, satır başına 5 kanal
  → laptop  rc_kopru.py
  → MAVLink MANUAL_CONTROL
  → TCP 192.168.3.30:5760  (mavlink-router, Jetson)
  → CUAV V6X
```

Jetson'da hiçbir şeyin çalışmasına gerek yok; `mavlink-router` servisi zaten `enabled`
ve açılışta kalkıyor (`HABERLESME.md`).

## Bağlantı

Alıcı → Arduino Uno/Nano:

| Alıcı | Arduino | Eksen |
|---|---|---|
| CH1 sinyal | D2 | sağa / sola (yanal) |
| CH2 sinyal | D3 | ileri / geri |
| CH3 sinyal | D4 | yukarı / aşağı |
| CH4 sinyal | D5 | dönüş (yaw) |
| CH5 sinyal | D6 | arm anahtarı |
| herhangi bir kanalın + | 5V | besleme |
| herhangi bir kanalın − | GND | **ortak toprak — şart** |

Ortak toprak olmadan darbe genişliği ölçülemez.

## Kurulum

```
Arduino IDE → arduino_rc_okuyucu/arduino_rc_okuyucu.ino → yükle
pip install pyserial pymavlink
```

## Kullanım sırası

Her adım bir öncekini doğrular. Atlamayın.

**1 — Kanalları gör (araçsız, masada).**
```
python rc_kopru.py --port COM5 --izle
```
Her çubuğu uçtan uca gezdirin. Beklenen: her kanal ~1000..2000 µs arası, `kayip=0`.
Uçlar farklıysa `rc_kopru.py` içindeki `CH_MIN`, `CH_MID`, `CH_MAX` düzeltilir.
Kumandayı kapatın: `kayip` sıfırdan farklı olmalı ya da kanallar 0 dönmeli.

**2 — Eksen yönlerini gör (hâlâ araçsız).**
```
python rc_kopru.py --port COM5 --kuru
```
Çubuğu ileri itince `ileri` pozitif olmalı, sağa itince `yanal` pozitif, yukarı itince
`dikey` pozitif, sağa döndürünce `yaw` pozitif. Ters çıkan eksen için betikteki
`TERS_ILERI` / `TERS_YANAL` / `TERS_DIKEY` / `TERS_YAW` değerini `-1` yapın.
Motor yönleri FC'de ayarlı ve değiştirilmeyecek (mekaniğe teslim edildi, kaydı onlarda),
yani düzeltme **burada** yapılır.

**3 — Kuru tezgahta motor testi (pervaneler SÖKÜLÜ, araç suyun dışında).**
```
python rc_kopru.py --port COM5
```
Her eksende kısa dokunuşlar. Hangi iticinin hangi komutta döndüğüne bakın.

**3b — FC gerçekten ne yapıyor, motor döndürmeden gör.**

`MANUAL_CONTROL` DISARM hâldeyken FC'de **hiçbir iz bırakmaz** — 2026-12-21'de canlı
ölçüldü: ne `RC_CHANNELS` ne `SERVO_OUTPUT_RAW` kıpırdıyor, sekizi de 1500'de kalıyor.
Yani ArduSub'ın komutu sekiz iticiye nasıl dağıttığı ancak **ARM hâlde** görünür.

Bunu motor döndürmeden görmenin iki yolu var, tercih sırasıyla:

1. **İtici gücünü kes** (ESC besleme hattını ayır, FC kendi beslemesinden açık kalsın),
   sonra ARM et ve çubukları oynat:
   ```
   python rc_kopru.py --port COM8 --servo
   ```
   Motor çıkışları çubukla birlikte 1500'den sapar, ama güç olmadığı için hiçbir şey
   dönmez. Karıştırıcının tamamı doğrulanmış olur.
2. **Güç ayrılamıyorsa pervaneleri sök**, sonra ARM et. Motorlar çıplak döner: hem
   hangi iticinin hangi komutta döndüğünü hem dönüş yönünü görürsün, itme kuvveti ve
   yaralanma riski olmaz.

Pervaneler takılıyken havada çalıştırmak son çaredir. İki sebeple kaçınılmalı:
açık pervane ciddi yaralanma riskidir, ve su ile yağlanan yataklı iticiler (T200 ve
benzerleri) kuru çalıştırılmak için yapılmamıştır.

**4 — Suda.** Aşağıdaki emniyet kurallarıyla.

## Emniyet

Aracın yanında yüzen biri varken sekiz itici ve açık pervaneler ciddi yaralanma riskidir.
Üç kural atlanmamalı: araç ARM'lıyken ona bir kol boyundan fazla yaklaşılmaz; ARM/DISARM'ı
ve acil durdurmayı **kıyıdaki kişi** yönetir, suda yüzen kişi değil; araç kimse onu
tutmazken suya bırakılır.

Betiğin kendi korumaları:

- Başlarken araç ARM durumdaysa **başlamaz**.
- Başlarken CH5 anahtarı yukarıdaysa **başlamaz** — fişi takınca araç anında ARM olmasın diye.
- Başlarken çubuklar ortada değilse **başlamaz** ve hangi eksenin ne kadar saptığını yazar.
  AT9S'te gaz çubuğu kendiliğinden ortaya dönmez; uçta bırakılmış bir gaz çubuğu dikey
  eksende tam itiş demektir, yani betik başlar başlamaz araç tam yukarı ya da tam aşağı
  komutu alırdı.
- Başlarken alıcıdan sinyal gelmiyorsa **başlamaz**.
- 300 ms seri satır gelmezse sinyal kayıp sayılır: önce **nötr** gönderir (iticiler hemen
  dursun), sonra göndermeyi keser. Yalnız kesmek yetmez, ArduSub son komutu tutar.
- Ctrl+C'de nötr gönderir.

Zincirdeki asıl emniyet FC'dedir ve bugün kurulu:

| Parametre | Değer | Etki |
|---|---|---|
| `FS_PILOT_INPUT` | 2 | MANUAL_CONTROL akışı kesilince **DISARM** |
| `FS_GCS_ENABLE` | 2 | GCS heartbeat kesilince **DISARM** |

Betik her çevrimde heartbeat de gönderir; laptop çökerse ya da kablo çıkarsa ikisi de
devreye girer.

## Bilinen açıklar

- **Batarya izlenmiyor.** `BATT_MONITOR=0` idi, 2026-12-20'de 8 (DroneCAN) yazıldı ama
  FC yeniden başlatılmadığı için okuma gelmiyor. Suda gerilim görünmeyecek. Geçen sene
  batarya bir kez dibe indi.
- **`ARMING_SKIPCHK=16776767`** — neredeyse bütün arming kontrolleri atlanıyor. Araç
  eksik sensörle ve bozuk EKF ile ARM olur.
- **`LOG_DISARMED=0`** — kuru tezgah testleri loglanmaz.
- `pulseIn` beş kanalı sırayla okur; küçük bir seğirme olur, 40 Hz'de sorun değil.
- Alıcı kapanınca bazı modeller **son konumu tutar**. Arduino bunu göremez; bu durumda
  koruma laptop zaman aşımı ve FC failsafe'idir.

## Dosyalar

| Dosya | Ne |
|---|---|
| `arduino_rc_okuyucu/arduino_rc_okuyucu.ino` | Arduino tarafı, 5 kanal PWM → seri satır |
| `rc_kopru.py` | laptop tarafı, seri satır → MAVLink MANUAL_CONTROL |
| `test_rc_kopru.py` | donanımsız özdenetim: `python test_rc_kopru.py` |

## Bu kurulumda ölçülen değerler

| Ne | Değer |
|---|---|
| Arduino seri portu | `COM8` (CH340) |
| FC adresi | `tcp:192.168.3.30:5760` |
| DISARM'da motor çıkışları | sekizi de 1500, komutla değişmiyor |
| Arduino çıkış hızı | **11 Hz** (beklenen ~40 değil) |
| Kanal orta değerleri | CH1 1499 · CH2 1525 · CH3 (gaz) · CH4 1518 · CH5 1495 |

### Neden 11 Hz

`pulseIn` ilgili pinde bir sonraki yükselen kenarı bekler. Alıcının kanalları 20 ms'lik
çerçeve içinde sırayla ateşlendiği için, CH1 okunduktan sonra CH2'nin darbesi çoktan
geçmiş olur ve bir sonraki çerçeve beklenir. Beş kanal × 20 ms = 100 ms, yani ~10 Hz.
Ölçülen 11 Hz tam olarak bu.

Elle sürüş için kullanılabilir — ArduSub'ın beklediği `MANUAL_CONTROL` hızı zaten
10 Hz mertebesinde. Gecikme hissedilirse çözüm `pulseIn` yerine pin değişim kesmeleri
(pin-change interrupt): beş kanal aynı çerçevede paralel okunur, 50 Hz'e çıkar.
