# ida-2.sezon — DURUM

**Son güncelleme:** 2026-12-21

## Güncel durum
- 2026-12-21: **ROS 2 otonomi temeli kuruldu ve Jetson'da canlı FC'ye karşı doğrulandı.**
  Altı paket: `auv_msgs` (17 mesaj), `auv_mav_bridge`, `auv_state`, `auv_control`,
  `auv_mission` (11 adım), `auv_bringup`. 54 birim testi geçiyor. Tek komutla kalkıyor:
  `ros2 launch auv_bringup auv.launch.py`. Ayrıntı: `docs/MIMARI.md`, `ros2_ws/OKU_BENI.md`.
- 2026-12-21: Depo 2027 şartnamesine göre yeniden düzenlendi. `docs/SARTNAME-2027.md`
  her kararın dayanağı; `docs/DONANIM.md` neyin bağlı olduğunu yazar.
- 2026-12-21: **Araçta hiçbir dış sensör bağlı değil** — Bar30, Ping sonar, GPS, ZED 2i,
  sızıntı probu, aydınlatma, kablo yok. FC'deki `RNGFND1_TYPE=0` ve `GPS1_TYPE=1`
  bozulma değil, bu gerçeğin yansıması. Yetenek kapısı bunu `SYS_STATUS`'un
  `present & enabled & health` maskelerinden okuyor; dahili barolar 925 hPa yayınlasa
  bile derinlik `harici_baro_yok` diyor.
- 2026-12-21: Kumanda zinciri hazır (`tools/kumanda/`). Telsiz su altına geçmediği için
  alıcı su üstünde kalıyor: Arduino → USB seri → laptop → MAVLink MANUAL_CONTROL →
  `tcp:192.168.3.30:5760`. Jetson'da hiçbir şey çalışmasına gerek yok.
- 2026-12-21: Geçen yılın commit edilmemiş saha çalışması kurtarıldı ve
  `auv-mini-rov-system` deposuna iki arşiv dalı olarak gönderildi: `arsiv/2026-saha`
  (laptop, 22 dosya) ve `arsiv/2026-saha-jetson` (60 dosya, 36 saha log'u dahil).
- 2026-12-21: `BATT_MONITOR` 0'dan 8'e (DroneCAN) yazıldı. Alt parametreler ve okuma
  için FC yeniden başlatılmalı; henüz yapılmadı.
- 2026-12-20: Haberleşme ayakta ve doğrulandı. Yer istasyonu laptop → modem Wi-Fi →
  Jetson (`192.168.3.30`) → CUAV V6X (`192.168.2.20`). MAVLink v2 akıyor, `sysid=1`,
  TCP 5760'tan okunuyor. Adresler iki tarafta da kalıcı: Jetson'da NetworkManager
  profilleri (`tunga-lan`, `tunga-lidar`), CUAV'da `NET_` parametreleri (`NET_DHCP=0`).
  Ayrıntı: `HABERLESME.md`.
- 2026-12-20: Jetson'ın iki Ethernet portu takas edilmişti; `192.168.2.135/24` adresi
  yanlış arayüzdeydi ve CUAV'a ARP gitmiyordu. Adres `enP7p1s0`'e taşındı, kalıcı yapıldı.
- 2026-12-20: Proje Merkez'den kuruldu (klasör, defter, Obsidian kartı, havuz satırı).
- 2026-12-20: Jetson'ın varsayılan ağ geçidi `192.168.3.60`'tan `192.168.3.1`'e çevrildi
  (çalışma zamanı + `tunga-lan` profili). Internet geldi, ama saat hâlâ `1970`: `chrony`'nin
  tek kaynağı ulaşılamayan `tunga-xavier`.
- 2026-12-20: Ağ ölçüldü — dışarıya yalnız ICMP, DNS yalnız modem üzerinden geçiyor;
  UDP 123 (NTP) ve TCP 443 kapalı. Bu yüzden chrony bu ağda senkron olamıyor. DNS modeme
  çevrildi, saat laptoptan elle ayarlanıp RTC'ye yazıldı. RTC pili tutmuyorsa açılışta
  yine `1970` olur.
- 2026-12-20: Depo `github.com/yasinyagmur01/auv2027` bağlandı, `HABERLESME.md` ilk commit
  olarak gönderildi (`e86db0a`).

## Sıradaki
- **Kumanda zincirini masada kur ve kalibre et.** `tools/kumanda/OKU_BENI.md` dört adımlı
  sıra: `--izle` ile kanal uçlarını ölç → `--kuru` ile eksen yönlerini doğrula →
  pervaneler sökülü kuru tezgahta motor testi → su. Eksen yönü ters çıkarsa düzeltme
  `rc_kopru.py` içindeki `TERS_*` sabitlerinden yapılır; FC'deki motor yönlerine
  dokunulmaz (mekaniğe teslim edildi, kaydı onlarda).
- **FC'yi yeniden başlat** ki `BATT_MONITOR=8` alt parametreleri açılsın ve batarya
  gerilimi görünsün. Pervaneler takılıyken ve yanında insan varken yapılmaz.
- **Havuzda hız tablosunu ölç** (`auv_state/config/speed_table.csv`). En az 6 gaz × 2
  yön. Bu ölçülmeden dead reckoning ve süre tabanlı seyir güvenilmez.
- **Kerteriz PID'ini havuzda ayarla** (`auv_control/auv_control/holds.py`). Şu anki
  kazançlar tahmin.
- Sensörler takıldıkça yetenek kapısı kendiliğinden açılacak; her birinde
  `ros2 run auv_bringup hazirlik` ile doğrula ve `docs/DONANIM.md`'yi güncelle.
- **Komuta Kontrol Yazılımı** — şartname 7.2.3'ün yedi zorunlu bölümü. 7.1.4 Yeterlilik
  Testi ilk lig maçından önce; geçemeyen takım maçlara alınmıyor ve oynanmayan maçlar
  0 sayılıyor. Araç suya girmeden yapılabilecek en yüksek getirili iş.
- **Görüntü işleme hattı** — tespit 15 + doğru karede işaretleme 15 puan, elle
  işaretleme kabul edilmiyor (7.3.1). Geçen yılın deposunda yok, simülatördekini
  kullanmak yasak (`docs/MIMARI.md` K5).
- Saati kalıcı çöz: modemde UDP 123'ü aç, ya da yer istasyonunda NTP sunucusu çalıştır,
  ya da Jetson'ın RTC pilini değiştir. Tespit zaman damgası ve kare giriş bildirimi
  bonusu doğru saat ister. Ayrıntı: `HABERLESME.md` bölüm 7.
- Modemde Jetson MAC'ine (`4C:BB:47:BE:04:54`) DHCP rezervasyonu tanımla.
- Jetson'daki `~/Desktop/jetson-pixhawk-ethernet/BAGLANTI.md` eski topolojiyi anlatıyor,
  güncellenmeli.
- `GIRIS.md`'yi koddan doldur.
