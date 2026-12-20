# ida-2.sezon — DURUM

**Son güncelleme:** 2026-12-21 (gece)

## Güncel durum
- 2026-12-21: **`saha` tek komutu kuruldu.** Kontrol PC'sinde `saha` yazmak Jetson'ı
  bulur (laboratuvarda `192.168.2.135`, uzaktan `192.168.3.30`), altı halkayı sırayla
  doğrular, bozuğu onarır. `saha gorev` / `saha basla` / `saha izle` / `saha iptal`
  görev kontrolü, `saha dur` acil durdurma. Ayrıntı: `tools/saha/OKU_BENI.md`.
- 2026-12-21: **Otonominin test edilemeyen yarısı sahte FC ile koşturuldu.**
  `tools/sahte_fc.py` ArduSub taklidi yapıyor; `yarisma_gorevi` 13/13 adım baştan
  sona tamamlandı (`phase: FINISHED`). `set_depth`, `surface`, `capture_origin`,
  `goto_target` ilk kez çalıştı. Yetenek kapısı iki yönde de doğrulandı:
  `--eksik depth,position` ile hem ön koşul hem başlatma reddediyor.
- 2026-12-21: **Koşu kaydı kuruldu.** `kayit_node` her koşuyu `auv_sim`'in
  okuyabileceği biçimde `~/auv2027/logs/kayit/<tarih_saat>/` altına yazıyor:
  `olcum.csv` (`# source: real`), `olcum.csv.meta.json`, `ham.jsonl`. Launch'a bağlı,
  havuzda elle iş yok. Ölçülmeyen sütun boş bırakılıyor, sıfır yazılmıyor.
- 2026-12-21: Arduino Uno'ya RC okuyucu yüklendi (arduino-cli, COM8). Alıcıdan beş
  kanal da okunuyor, kayıp maskesi 0. Çıkış hızı 11 Hz (beklenen ~40 değil, sebebi
  `pulseIn`'in sıralı okuması).
- 2026-12-21: `BATT_MONITOR` 8'e yazılıp **ARM tamamen kilitlendi**
  (`PreArm: Battery 1 unhealthy`), 0'a geri alındı. Ayrıntı: `TUZAKLAR.md`.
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

### Yarın havuzda, bu sırayla
1. **`saha`** → `SISTEM HAZIR`. `SORUN VAR` çıkarsa numaralı listeyi sırayla uygula.
2. **Motor doğrulaması, elektrikçilerle** (tek başına değil). İtici güç hattı kesik ya
   da pervaneler sökülü → ARM → `rc_kopru.py --port COM8 --servo`. Hangi fiziksel
   iticinin hangi komutta döndüğünü yaz. Bu bitmeden suya girilmez.
3. **Suda elle sürüş.** `rc_kopru.py --port COM8`. Ters eksen çıkarsa `TERS_*`
   sabitinden düzelt; FC'deki motor yönlerine dokunma.
4. **Otonom.** Elle sürüşü Ctrl+C ile kapat → `saha gorev` → `saha basla` → `saha izle`.
5. Seanstan sonra kayıtları çek:
   `scp -r qayra@192.168.3.30:~/auv2027/logs/kayit ./`

### Havuzda ölçülecek, ölçülmeden güvenilmez
- **Hız tablosu** (`auv_state/config/speed_table.csv`). En az 6 gaz × 2 yön. Bu
  ölçülmeden dead reckoning ve süre tabanlı seyir güvenilmez.
- **Kerteriz PID kazançları** (`auv_control/holds.py`). Şu anki değerler tahmin.
  Araç ileri giderken yalpalarsa görevi iptal et ve kazançları düşür.
- Yanal itiş oranı ve dönüş hızı.

### Havuzdan sonra
- **FC'yi yeniden başlat** ve `BATT_MONITOR`'ü doğru değere ayarla. Güç modülünün
  bağlantısı öğrenilince muhtemelen 4 (analog gerilim + akım), 8 değil. Batarya
  görünene kadar dalış süresi elle sınırlanmalı.
- **Sensörleri tak** — elektrikçilerle, tek başına değil. En yüksek getirili olan
  Bar30: derinlik tutma ile dalış/yüzeye çıkışı açar, 2.4.3.1'in eksik en büyük
  parçası. Gövde geçişi ve O-ring gerektirdiği için su testinden önceki gece
  yapılmaz. Her sensörden sonra `saha hazirlik` ile doğrula ve `docs/DONANIM.md`'yi
  güncelle.
- **Komuta Kontrol Yazılımı** — şartname 7.2.3'ün yedi zorunlu bölümü. 7.1.4
  Yeterlilik Testi ilk lig maçından önce; geçemeyen takım maçlara alınmıyor ve
  oynanmayan maçlar 0 sayılıyor. Tamamen masa işi. Geçen yılın `ui/` paneli
  (FastAPI + WebSocket, özellik başına ayrı process, kayıt + playback) iskelet
  olarak devralınabilir ama tamamı ZED ve Docker'a bağlı; veri kaynağı 2027 topic
  sözleşmesine göre baştan yazılır.
- **Görüntü işleme hattı** — tespit 15 + doğru karede işaretleme 15 puan, elle
  işaretleme kabul edilmiyor (7.3.1). Geçen yılın deposunda yok, simülatördekini
  kullanmak yasak (`docs/MIMARI.md` K5).
- **Arduino 50 Hz** — `pulseIn` yerine pin değişim kesmeleri. 11 Hz elle sürüş için
  yeterli; gecikme hissedilirse yapılır.
- Saati kalıcı çöz: modemde UDP 123'ü aç, yer istasyonunda NTP çalıştır ya da RTC
  pilini değiştir. Jetson saati bir gün geride. Tespit zaman damgası ve kare giriş
  bildirimi bonusu doğru saat ister. Ayrıntı: `HABERLESME.md` bölüm 7.
- Modemde Jetson MAC'ine (`4C:BB:47:BE:04:54`) DHCP rezervasyonu tanımla.
- Jetson'daki `~/Desktop/jetson-pixhawk-ethernet/BAGLANTI.md` eski topolojiyi
  anlatıyor, güncellenmeli.
- `GIRIS.md`'yi koddan doldur.

### Bugün yapılamayanlar ve nedeni
| Ne | Neden |
|---|---|
| Dalış, yüzeye çıkış, derinlik tutma | derinlik sensörü yok (`requires: depth`) |
| Oto İrtifa | altimetre yok (`requires: altitude`) |
| Bir noktaya gitme, yarışma görevi | konum yok (`requires: position`) |
| Obje tespiti, işaretleme | kamera yok |
| Batarya süresi takibi | `BATT_MONITOR = 0` |

Hiçbiri yazılım eksiği değil; hepsi donanım takıldığında yetenek kapısından
kendiliğinden açılıyor. Sahte FC ile hepsinin çalıştığı doğrulandı.
