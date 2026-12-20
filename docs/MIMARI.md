# ROS 2 mimarisi

Hedef: sensörlerin hiçbiri bağlı değilken de güvenli çalışan, sensörler takıldıkça
kendiliğinden yeteneği açılan bir yığın. Şartname dayanağı: `SARTNAME-2027.md`.
Bugünkü donanım gerçeği: `DONANIM.md`.

ROS 2 Humble, Python, `ros2_ws/src/` altında. Jetson üzerinde koşar (şartname 7.2.2:
bütün karar ve kontrol yazılımı araç üzerindeki bilgisayarda).

---

## 1. Değişmez kurallar

Bunlar tasarım tercihi değil, geçen yılın hatalarından ve şartnameden çıkan zorunluluklar.

**K1 — Sensör yoksa sıfır değil, geçersiz yayınlanır.** Her durum mesajında `valid` alanı
vardır. Sensör yokken, veri bayatken ya da kestirim güvenilmezken `valid=false` yayınlanır.
Hiçbir düğüm "veri yok" yerine 0.0 koymaz. Geçen yıl `vertical_state_node.py:64-67`
derinlik sensörü yokken `depth_m=0.0` yayınlıyordu ve görev bunu gerçek sanıyordu.

**K2 — Her görev adımı neye ihtiyaç duyduğunu ilan eder.** Adım `requires` listesindeki
girdilerden biri `valid=false` ise görev **başlamaz** ya da **durur**; sessizce devam etmez
ve "başarılı" dönmez. Geçen yıl `GotoTargetStep` hedef yoksa `True` dönüyordu
(`primitives.py:381-384`).

**K3 — Aktüatöre tek yazar.** Yalnız `auv_mav_bridge` FC'ye hareket komutu gönderir.
Öncelikli çoklayıcı (mux) köprünün içindedir: `teleop` > `mission`. Sahipsiz kalan komut
2 saniyede nötre düşer.

**K4 — Her bekleyen işin zaman aşımı vardır.** Zaman aşımsız bekleme yok. Geçen yıl
`ArmStep` (`primitives.py:81-97`) FC reddederse sonsuza kadar asılı kalıyordu.

**K5 — `uwsim` (auv_sim deposu) buraya asla import edilmez.** Şartname 7.3.2.3: KKY'de
simüle veri tespiti maç puanını 0 yapar, tekrarı diskalifiye ettirir. Simülatör doğrulama
aracıdır; çalıştırma yazılımı değildir. Simülatörden gelen her değer `source: sim`
etiketlidir ve yarışma yazılımına girmez.

**K6 — Telemetri tek yön.** Kablo yalnız telemetri (7.2.2). Otonom görev sırasında yer
istasyonundan araca komut gitmez. Yalnız iki istisna şartnamede açıkça var: hakemin
bastığı **Görevi Başlat** ve **İptal Et** (7.2.3).

---

## 2. Paketler

| Paket | Sorumluluk | Durum |
|---|---|---|
| `auv_msgs` | 17 mesaj. Her durum mesajında `valid` ve `reason` | **bitti**, Jetson'da derlendi |
| `auv_mav_bridge` | MAVLink ↔ ROS. Tek aktüatör yazarı, yetenek kapısı, komut mux'u | **bitti**, canlı FC'ye karşı doğrulandı, 14 test |
| `auv_state` | Dikey durum + dead reckoning + seyir izi | **bitti**, 8 test |
| `auv_control` | **Oto İrtifa** ve **Oto Kerteriz** (şartname 7.2.2 zorunlu) | **bitti**, 14 test |
| `auv_mission` | Görev FSM'i, 11 adım, ön koşul kapıları | **bitti**, 18 test |
| `auv_bringup` | Tek komutla yığın + saha hazırlık kontrolü | **bitti** |
| `auv_perception` | Kamera ve otomatik obje tespiti | kamera gelince |

Elle sürüş ROS'tan geçmiyor: alıcı su üstünde kaldığı için komutlar Arduino ve laptop
üzerinden doğrudan FC'ye gidiyor (`tools/kumanda/`). Otonomi gelince `auv_teleop`
düğümü yazılacak, çünkü o zaman görev ile elle sürüş arasında öncelik hakemliği
gerekecek.

Geçen yılın `auv_dead_reckoning` ve `auv_vertical_state` paketleri `auv_state` altında
birleşiyor: ikisi de aynı girdileri dinliyordu, ayrı tutmanın faydası yoktu.

---

## 3. Topic sözleşmesi

Ön ek `/auv/`. Zaman damgası her mesajda.

### Köprüden çıkan (FC → ROS)

| Topic | Tip | Not |
|---|---|---|
| `/auv/fc/state` | `auv_msgs/FcState` | armed, mode, sysid, bağlantı yaşı |
| `/auv/fc/attitude` | `auv_msgs/Attitude` | roll/pitch/yaw + `valid` |
| `/auv/fc/depth` | `auv_msgs/Scalar` | metre, aşağı pozitif. Harici baro yoksa `valid=false` |
| `/auv/fc/altitude` | `auv_msgs/Scalar` | dipten yükseklik. Altimetre yoksa `valid=false` |
| `/auv/fc/gnss` | `auv_msgs/Gnss` | fix tipi, uydu, lat/lon + `valid` |
| `/auv/fc/battery` | `auv_msgs/Battery` | `BATT_MONITOR=0` iken `valid=false` |
| `/auv/fc/ekf` | `auv_msgs/EkfStatus` | flags, `pos_horiz_valid`, `const_pos_mode` |
| `/auv/fc/text` | `auv_msgs/StatusText` | STATUSTEXT |

### Köprüye giren (ROS → FC)

| Topic | Tip | Öncelik |
|---|---|---|
| `/auv/cmd/manual/teleop` | `auv_msgs/ManualCommand` | 1 (yüksek) |
| `/auv/cmd/manual/mission` | `auv_msgs/ManualCommand` | 2 |
| `/auv/cmd/arm` | `auv_msgs/ArmRequest` | servis değil topic; sonuç `/auv/fc/state`'ten okunur |
| `/auv/cmd/mode` | `auv_msgs/ModeRequest` | |

Köprü **2 saniye** komut almazsa nötre düşer ve bunu `/auv/fc/text` üzerinden duyurur.

### Durum kestirimi

| Topic | Tip | Not |
|---|---|---|
| `/auv/state/vertical` | `auv_msgs/VerticalState` | derinlik, irtifa, dikey hız, `valid` |
| `/auv/state/pose` | `auv_msgs/Pose2D` | yerel x/y/yaw, origin'e göre, `valid` |
| `/auv/state/track` | `auv_msgs/Track` | seyir izi. **Şartname 7.3.2: izi gösterilmeyen deneme geçersiz** |

### Görev

| Topic | Tip |
|---|---|
| `/auv/mission/state` | `auv_msgs/MissionState` — faz, adım adı, adım yaşı, neden durduğu |
| `/auv/mission/event` | `auv_msgs/MissionEvent` — kare girişi, tespit, yüzeye çıkış (bonus bildirimleri) |

---

## 4. Ön koşul kapıları

Her adım bir `requires` kümesi ilan eder. `mission_node` adımı başlatmadan önce ve her
çevrimde kontrol eder; biri düşerse adım **hata** ile biter ve görev `ABORTED`'a gider.

| Yetenek | Kaynak | Bugün |
|---|---|---|
| `attitude` | FC AHRS | **var** |
| `heading` | pusula | **var** |
| `depth` | harici baro | yok |
| `altitude` | altimetre / eko sonar / DVL | yok |
| `position` | GNSS + EKF `pos_horiz_valid` | yok |
| `camera` | kamera akışı | yok |
| `battery` | batarya monitörü | yok |

Bugünkü donanımla yalnız `attitude` ve `heading` gerektiren adımlar koşabilir: `ArmStep`,
`DisarmStep`, `SetModeStep`, `WaitStep`, `TurnStep`, `DriveStep` (süre tabanlı), `SpinStep`.
`SetDepthStep`, `SurfaceStep`, `HoldAltitudeStep`, `GotoTargetStep`, `DetectStep` **başlamaz**.

Bu, yarın havuzda istenen "basit hareket kabiliyeti" testinin yapılabilir, aracı dibe
gönderecek adımların ise bloke olduğu anlamına gelir.

---

## 5. Oto İrtifa ve Oto Kerteriz

Şartname 7.2.2 ikisini de zorunlu tutuyor, 2.4.3.1 videosu çalıştığını **kontrol ekranı
görüntüsüyle** göstermeyi şart koşuyor ve o aşama finale giriş şartı.

- **Oto Kerteriz** — `auv_control/heading_hold.py`. Girdi `/auv/fc/attitude`, çıktı
  `/auv/cmd/manual/mission` yaw ekseni. Bugünkü donanımla **çalışabilir**; pusula var.
- **Oto İrtifa** — `auv_control/altitude_hold.py`. Girdi `/auv/fc/altitude`, çıktı dikey
  eksen. Altimetre gelene kadar `requires: altitude` yüzünden **başlamaz**.

İkisi de ArduSub'ın kendi `ALT_HOLD` kipinden ayrıdır: şartname "deniz dibinden istenen
yükseklik" diyor, ArduSub'ın `ALT_HOLD`'u ise basınçtan derinlik tutar. Dipten yükseklik
altimetre ister.

---

## 6. Komuta Kontrol Yazılımı (KKY)

Yer istasyonunda koşar, araçta değil. Şartname 7.2.3'ün yedi zorunlu bölümü ve 7.1.4
Yeterlilik Testi burayı bağlar. Araçla tek bağı telemetri (K6).

Geçen yılın `jetson/cockpit.html` paneli ve `ros2_web_bridge.py` köprüsü başlangıç noktası,
ama yedi bölümün hiçbiri tam değil. Ayrıntı ve iş listesi ayrı belgeye yazılacak.

Dikkat: panelde **simüle ya da yer tutucu veri gösterilemez** (7.3.2.3). Bir alan için veri
yoksa panel "veri yok" gösterir, sıfır ya da uydurma değer değil. Bu, K1'in panel tarafındaki
karşılığıdır.
