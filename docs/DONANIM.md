# Donanım envanteri — 2026-12-20

Bu dosya **o günkü gerçeği** yazar, hedefi değil. Bir şey takılıp çalıştığı doğrulandığında
burası güncellenir. Yazılım tarafında "sensör var mı" sorusunun cevabı burasıdır.

Şartnamenin zorunlu tuttuğu donanım listesi: `SARTNAME-2027.md` bölüm 4.

---

## 1. Şu an araçta bağlı ve çalıştığı doğrulanmış

| Parça | Ayrıntı | Doğrulama |
|---|---|---|
| CUAV V6X otopilot | ArduSub 4.7.0 (`fw_version=0x040703ff`), sysid 1 | MAVLink v2 akıyor, 1102 parametre okundu |
| Jetson Orin NX 16GB | `tunga-orin`, JetPack L4T 5.15.185-tegra, Ubuntu 22.04, ROS 2 Humble | SSH, `ros2 pkg list` |
| Ethernet bağlantısı | Jetson `enP7p1s0` 192.168.2.135 ↔ CUAV 192.168.2.20 | `ping` %0 kayıp, `tcpdump` ~58 paket/s |
| Jetson ↔ modem | `enP8p1s0` 192.168.3.30 | `ping` %0 kayıp |
| 8 itici | Vectored 6DOF (BlueROV2 Heavy), `FRAME_CONFIG=2` | `rc-kurulum/README.md` yerleşim şeması |
| Dahili barometre ×2 | `BARO1_DEVID=1394449`, `BARO2_DEVID=1074177` | 925 hPa @ 40.5/46.2 °C — ikisi de kart içi, hava okuyor |
| IMU | `INS_ACCOFFS` 2026-12-20'de yeniden kalibre edildi | X=-0.0164 Y=0.00568 Z=-0.00501 |
| Pusula ×3 | `COMPASS_USE/USE2/USE3 = 1` | `COMPASS_OFS` 32.70 / 44.33 / -316.13 |
| Acil durdurma | Geçen yılki buton; ekip sorunsuz çalıştığını bildirdi | saha kullanımı |
| Kumanda | Elde var, **henüz entegre edilmedi** | — |

## 2. Araçta bağlı DEĞİL

| Parça | Durum | Yazılımda görünümü |
|---|---|---|
| **Bar30 derinlik sensörü** | Takılı değil | `BARO3_DEVID=0`, `SCALED_PRESSURE3` gelmiyor, `SYS_STATUS`'ta ABSOLUTE_PRESSURE **present değil** |
| **Ping sonar / altimetre** | Takılı değil | `RNGFND1_TYPE=0`, `SERIAL1_PROTOCOL=2` |
| **GPS / GNSS (F9P DroneCAN)** | Takılı değil | `GPS1_TYPE=1`, `GPS1_CAN_NODEID=0`, `fix=0 sat=0 hdop=65535`, EKF `CONST_POS_MODE` |
| **ZED 2i kamera** | Takılı değil | `lsusb`'de yok, `/dev/video*` yok. ZED SDK 5.4.0 Jetson'da kurulu |
| **Sızıntı probu** | Devre bağlı değil | `LEAK1_PIN=-1` — FC sızıntı üretemez |
| **Batarya monitörü** | Güç modülü görünmüyor | `BATT_MONITOR` 2026-12-20'de 8 (DroneCAN) yazıldı, FC yeniden başlatılmadı, okuma yok |
| **Aydınlatma** | Takılı değil | — |
| **Kablo (≥50 m telemetri)** | Yok | — |
| **DVL** | Yok | — |

Yani **hiçbir dış sensör araca bağlı değil**. Parametrelerdeki `TYPE=0` değerleri bozulma
değil, bu gerçeğin yansımasıdır. Sensörler takıldıkça ilgili parametreler açılacak.

## 3. Yazılıma düşen doğrudan sonuç

Sensör yokluğu yazılımın davranışını belirler. Buradaki tek kural:

> **Bir sensör yoksa düğüm sıfır yayınlamaz, "geçersiz" yayınlar.**

Geçen yılki kodda `vertical_state_node.py:64-67` sensör yokken ya da veri bayatken
`depth_m=0.0` yayınlıyordu, `mission_node.py:219-222` de gelen `depth_valid` bayrağını hiç
okumuyordu. Bu iki hata birlikte şunu yapar: `SetDepthStep` hedef derinliğe hiç ulaşamadığı
hâlde 0.5 m hata görüp **30 saniye tam dalış** komutu verir ve "tamam" der; `SurfaceStep`
`depth_m=0` gördüğü için **hiç yüzeye çıkmadan** biter. Sensörsüz başladığımız için bu
tasarım hatası 2027 kodunda baştan kapatılıyor.

## 4. Eksikler ve şartname

`SARTNAME-2027.md` 7.2.2 zorunlu tutuyor: kamera, aydınlatma, irtifa sensörü
(altimetre/eko sonar/DVL), IMU veya manyetometre, GPS veya GNSS. Ayrıca **Oto İrtifa** ve
**Oto Kerteriz** çalışır hâlde gösterilmek zorunda (2.4.3.1 videosu, finale giriş şartı).

| Zorunlu | Durum |
|---|---|
| Kamera | **yok** — tespit görevi (15+15 puan) ve video aşaması buna bağlı |
| Işık | **yok** |
| İrtifa sensörü | **yok** — Oto İrtifa bu olmadan çalışmaz |
| IMU / manyetometre | **var** |
| GPS / GNSS | **yok** — konum, seyir izi, varış noktası ve Kusursuz Seyir bonusu buna bağlı |
| Kablo ≥50 m | **yok** |
| Acil durdurma | **var** |
| Batarya ≤50 V, araç içi | var, ama **izlenmiyor** |

## 5. Bilinen açıklar

- **Sızıntı zinciri ölü.** `LEAK1_PIN=-1` olduğu için FC "Leak Detected" üretmez, ama geçen
  yılın paneli "izleniyor" yazıyordu. Bu sahte güvendir; devre de 5 V ↔ 3.3 V uyumsuz.
- **`ARMING_SKIPCHK=16776767`** — neredeyse bütün arming kontrolleri atlanıyor. Araç bozuk
  EKF ve eksik sensörle ARM olur.
- **`LOG_DISARMED=0`** — disarm hâlindeki hiçbir şey loglanmıyor, kuru tezgah testleri kayıtsız.
- **Jetson'da NTP yok.** Ağ UDP 123'ü ve TCP 443'ü engelliyor; saat elle ayarlandı ve RTC'ye
  yazıldı. Tespit zaman damgası ve kare giriş bildirimi bonusu doğru saat ister
  (`HABERLESME.md` bölüm 7).

## Motor çıkışı — 2026-12-21 canlı okuma

`FRAME_CONFIG=2` (Vectored 6DOF), `MOT_PWM_TYPE=0` (normal PWM).
Sekiz iticinin tamamı atanmış. Arkadaşın yaptığı kanal eşlemesi sıralı değil:

| FC çıkışı | `SERVO*_FUNCTION` | Anlamı |
|---|---|---|
| SERVO1 | 37 | Motor5 |
| SERVO2 | 33 | Motor1 |
| SERVO3 | 39 | Motor7 |
| SERVO4 | 35 | Motor3 |
| SERVO5 | 36 | Motor4 |
| SERVO6 | 40 | Motor8 |
| SERVO7 | 38 | Motor6 |
| SERVO8 | 34 | Motor2 |

Bu tablo **değiştirilmeyecek** — mekaniğe teslim edildi, kaydı onlarda. Fiziksel
itici ile bu eşlemenin tuttuğu ancak suya girmeden, pervaneler sökülü olarak
doğrulanabilir.

**`MOT_SPIN_ARM = 0.1`** — ARM komutu, çubuğa hiç dokunulmadan sekiz iticiyi de
%10 gazda döndürür. `MOT_SPIN_MIN = 0.15`.

Motor çıkışları DISARM hâlde komuta tepki vermez: sekizi de 1500'de kalır.
Karıştırıcının doğruluğu yalnız ARM hâlde görülebilir.

## Batarya izleme

`BATT_MONITOR = 0` (kapalı). 2026-12-21'de 8 (DroneCAN) denendi; ortada DroneCAN
batarya olmadığı için `PreArm: Battery 1 unhealthy` çıktı ve **araç hiç ARM
olamadı**. 0'a geri alındı, ön kontrol temizlendi. Ayrıntı: `zihin/TUZAKLAR.md`.

Güç modülünün nasıl bağlı olduğu öğrenilince doğru değer muhtemelen 4 (analog
gerilim + akım). Batarya gerilimi görünene kadar dalış süresi elle sınırlanmalı.
