# `saha` — tek komut

Kontrol PC'sinde, herhangi bir dizinde:

```
saha
```

SSH'ı kendi yapar, Jetson'ı kendi bulur, zinciri sırayla doğrular, bozuk halkayı
onarır ve sonunda **SİSTEM HAZIR** ya da **SORUN VAR + numaralı yapılacaklar
listesi** verir. Çıkış kodu 0 = hazır, 1 = sorun.

## İki bağlantı yolu

Komut hangisinin canlı olduğunu kendi bulur, ikisini sırayla dener:

| Nerede | Laptop | Jetson | Nasıl |
|---|---|---|---|
| Uzaktan çalışırken | modem ağında `192.168.3.x` | `192.168.3.30` | Wi-Fi |
| Laboratuvar / havuz | araç segmentinde `192.168.2.1` | `192.168.2.135` | ethernet + fiber converter |

Jetson'ın iki ethernet portu iki ayrı segmentte:

| Arayüz | Adres | Hangi taraf |
|---|---|---|
| `enP7p1s0` | `192.168.2.135/24` | **araç segmenti** — FC burada |
| `enP8p1s0` | `192.168.3.30/24` | modem ağı — uzaktan erişim |

Araç segmenti zorunlu, modem ağı değil: havuzda modem olmayabilir.

Bu, QGroundControl'ün nasıl bağlanacağını da değiştirir. `mavlink-router`'ın
`qgc` ve `panel` UDP uçları `192.168.2.1`'e yazıyor, yani **yalnız laboratuvar
yolunda** kendiliğinden gelir. Uzaktan çalışırken o uçlar ölüdür; QGC'yi TCP ile
bağla (`192.168.3.30:5760`). TCP her iki yolda da çalışır.

## Komutlar

| Komut | Ne yapar |
|---|---|
| `saha` | Başlat + doğrula + onar, sonra menü |
| `saha bekle 120` | FC için 120 sn bekle (tüp / soğuk açılış) |
| `saha menu` | Doğrudan menü, başlatma ve onarma yapmaz |
| `saha hazirlik` | Yalnız hazırlık hükmü |
| `saha yigin` | Yığın çalışıyor mu |
| `saha kabuk` | Jetson Linux kabuğu |
| `saha dur` | **ACİL DURDURMA** — aracı DISARM eder |

`saha dur` Jetson'a hiç uğramaz, doğrudan FC'ye gider. ROS kilitlenmiş ya da hiç
çalışmıyor olsa bile işe yarar.

## Doğrulanan zincir

```
A) Ağ / fiziksel      enP7p1s0 carrier + rx_packets > 0   ← "bakır up ama fiber ölü" tuzağı
B) Uçuş kontrolcüsü   FC 192.168.2.20 pingi (60 sn'e kadar bekler)
C) mavlink-router     aktif değilse yeniden başlatır
D) Telemetri          GERÇEK heartbeat okunur   ← belirleyici ölçüt
E) ROS 2 yığını       çalışmıyorsa başlatır
F) Hazırlık hükmü     yetenekler + emniyet + görev ön koşulu
```

**D neden böyle:** 2026'da `systemctl` üç servisi de "active" gösterirken
telemetri tamamen boştu. Boot yarışıydı: FC Jetson'dan yavaş hazır olunca yığın,
router daha FC'yi bulmadan başlıyordu. Servis durumuna bakmak bu hatayı
göremez, o yüzden burada gerçekten bir heartbeat okunuyor.

Saat kontrolü de var: Jetson'ın RTC pili tutmuyor, 1970'te takılı kalırsa her
zaman damgası ve her log anlamsız olur.

## Menü

```
   0) BASLAT & DOGRULA      (tüpten sonra ilk iş)
   1) Haberlesme kontrolu   (ağ + FC + router + telemetri)
   2) Hazirlik hukmu        (yetenekler + emniyet + görev)
   3) Yetenekler            (hangi sensör var, yoksa neden)
   4) Gorev on kosullari    (hangi görev başlayabilir)
   5) Canli durum           (topic akışı)
   6) Yigini baslat
   7) Yigini durdur
   8) Jetson kabugu
   q) Cikis
```

**Hiçbir seçim ARM etmez ve görev başlatmaz.** 0 ve 6 servis/düğüm başlatır,
7 durdurur, geri kalan her şey salt okunur. Yığın `autostart=False` ile kalkar.

Yığını durdurmak aracı **DISARM etmez**. Araç ARM ise `saha dur`.

## Kurulum

`saha.cmd`'nin bulunduğu klasör kullanıcı PATH'ine eklenir:

```
C:\Users\yasin\Kod\TEKNOFEST\ida-2-sezon\tools\saha
```

Jetson tarafında betikler `~/auv2027/tools/saha/` altından çalışır; laptoptan
`git push` ile güncellenir (`receive.denyCurrentBranch=updateInstead`).

Eski 2026 komutu (`C:\Users\yasin\auv-mini-rov-system\saha`) hâlâ PATH'te.
2027 klasörü önüne eklendiği için `saha` yenisini çalıştırır, ama kafa
karışıklığı istemiyorsan eski girdiyi PATH'ten çıkar.
