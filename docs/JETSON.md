# Jetson — canlı durum envanteri

**Okuma zamanı:** 2026-12-20 19:39–19:42 UTC · Her değer `tunga-orin` üzerinden canlı
okundu, varsayım yok. Ağ ve MAVLink ayrıntısı: `HABERLESME.md`.

---

## 1. Donanım ve sistem

| Alan | Değer |
|---|---|
| Model | NVIDIA Jetson Orin NX 16GB — taşıyıcı kart AVerMedia D115S |
| Hostname / kullanıcı | `tunga-orin` / `qayra` (parolasız `sudo`) |
| CPU | 8 × Cortex-A78AE, 115 MHz – 1984 MHz |
| RAM | 15 GiB (okuma anında 2,7 GiB kullanımda), swap 7,6 GiB (boş) |
| Disk | `/dev/nvme0n1p1`, 915 GB, %5 dolu (41 GB kullanımda, 828 GB boş) |
| Güç modu | `MAXN` (nvpmodel 0) |
| Sıcaklık / güç | CPU 37,8 °C, GPU 35,8 °C, tj 38,1 °C · VDD_IN 5,9 W |
| Çalışma süresi | okuma anında 3 sa 19 dk, yük 0,27 |

## 2. Yazılım yığını

| Alan | Sürüm |
|---|---|
| İşletim sistemi | Ubuntu 22.04.5 LTS, çekirdek `5.15.185-tegra` |
| L4T | R36.5.0 (GCID 43688277, 2026-01-16) |
| JetPack | 6.2.2+b24 |
| CUDA | 12.6 (V12.6.68), `/usr/local/cuda-12.6` |
| cuDNN / TensorRT | cuDNN 9.3.0.75 · TensorRT 10.3.0.30 (+cuda12.5) |
| ROS 2 | Humble, `ROS_DOMAIN_ID=7`, RMW `rmw_cyclonedds_cpp` |
| Python | 3.10.12 · numpy 2.2.6, scipy 1.8.0, opencv-python 5.0.0.93, pymavlink 2.4.49, websockets 16.1, Flask 3.1.3, FastAPI 0.139.0 |

PyTorch, ONNX Runtime, Ultralytics ve TensorFlow **kurulu değil**. Docker ve containerd
çalışıyor ama hiç imaj ya da kap yok; `docker0` köprüsü DOWN.

## 3. Ağ (okuma anındaki canlı değerler)

```
enP7p1s0  UP    192.168.1.50/24  192.168.2.135/24   <- araç tarafı (lidar + CUAV)
enP8p1s0  UP    192.168.3.30/24                     <- modem tarafı
l4tbr0    DOWN  192.168.55.1/24                     <- USB cihaz modu
docker0   DOWN  172.17.0.1/16
```

NetworkManager profilleri `tunga-lan` (enP8p1s0) ve `tunga-lidar` (enP7p1s0) etkin, ikisi
de `manual`. DNS yalnız `enP8p1s0` üzerinde, sunucu `192.168.3.1` (modem) — ad çözümleme
çalışıyor (`github.com` → `140.82.121.4`).

**Varsayılan ağ geçidi iki tanedir ve ölü olan kazanıyor:**

```
default via 192.168.3.60 dev enP8p1s0 metric   100   <- ölü, ARP INCOMPLETE
default via 192.168.3.1  dev enP8p1s0 metric 20100   <- modem, REACHABLE
```

Düşük metrik kazandığı için dış trafik hâlâ `192.168.3.60`'a gidiyor; `ping 1.1.1.1`
%100 kayıp veriyor. Yani önceki oturumda gelen internet **şu an yok**.

Sebep: kalıcı ayar doğru, çalışma zamanı eski. `tunga-lan` profili diske doğru yazılmış
(`address1=192.168.3.30/24,192.168.3.1`, `route-metric=100`) ama bağlantı düzeltmeden
sonra yeniden etkinleştirilmemiş — `nmcli -f IP4.GATEWAY device show enP8p1s0` hâlâ
`192.168.3.60` diyor. Yanına elle eklenen `192.168.3.1` rotası ise 20100 metrikle
geldiği için kaybediyor.

Düzeltmek için ya ölü rota atılır:

```bash
sudo ip route del default via 192.168.3.60 dev enP8p1s0
```

ya da profil yeniden uygulanır (`sudo nmcli con up tunga-lan` — enP8p1s0 bir an düşer,
SSH oturumu kopabilir). Yeniden başlatma da düzeltir, çünkü diskteki değer doğrudur.

### Profil dosya adları yanıltıcı

Bağlantı adları ile dosya adları birbirine karışmış:

| Bağlantı adı | Dosya |
|---|---|
| `tunga-lan` (enP8p1s0, 192.168.3.30) | `Wired connection 2.nmconnection` |
| `tunga-lidar` (enP7p1s0, 192.168.1.50 + 192.168.2.135) | `tunga-lan.nmconnection` |
| `Wired connection 1` (enP7p1s0, `method=auto`, pasif) | `Wired connection 1.nmconnection` |

Yani `tunga-lan.nmconnection` dosyasını açan kişi aslında lidar profilini görür. Dosyayı
doğrudan düzenlemek yerine `nmcli ... con show <ad>` / `con mod <ad>` kullanılmalıdır;
`HABERLESME.md` bölüm 6'daki komutlar ada göre çalıştığı için doğrudur. `enP7p1s0`
üzerinde pasif duran `Wired connection 1` profili bir gün etkinleşirse DHCP'ye düşer.

## 4. Çalışan servisler ve veri akışı

| Servis | Durum | Ne yapıyor |
|---|---|---|
| `mavlink-router.service` | active, 0 restart | CUAV UDP 14550 → TCP 5760 + UDP 14551 |
| `tunga-lidar.service` | active, 0 restart | Livox Mid-360 sürücüsü + `perception_node` |
| `tunga-cloud-ws.service` | active, 0 restart | `/cloud_ui` → `ws://0.0.0.0:8090/ws` |
| `chrony.service` | active | saat kaynağı, **senkron değil** |
| `avt.service` | oneshot, exited | AVerMedia taşıyıcı kart init (`avt_tool -I`) |
| `docker` / `containerd` | active | boş, kap yok |

Üçü de (`mavlink-router`, `tunga-lidar`, `tunga-cloud-ws`) `enabled`, açılışta kendiliğinden
kalkıyor. Birim dosyaları `/etc/systemd/system/` altında.

### Dinlenen portlar

| Port | Süreç | Ne |
|---|---|---|
| TCP 22 | sshd | SSH |
| TCP 5760 | mavlink-routerd | yer istasyonu MAVLink (herkese açık) |
| TCP 8090 | `cloud_ws_bridge.py` | 3D nokta bulutu WebSocket (`/ws`; kök yol 404 döner) |
| UDP 14550 | mavlink-routerd | CUAV'dan telemetri girişi |
| UDP 14551 | mavlink-routerd | 127.0.0.1, ROS 2 köprüsü ucu |
| UDP 9150/9151/9160-9165 | livox sürücü, perception, bridge | CycloneDDS |
| TCP 111/631, UDP 5353 | rpcbind, CUPS, mDNS | sistem varsayılanı, proje dışı |

### MAVLink — akıyor

Jetson ↔ CUAV: `ping 192.168.2.20` 0,39 ms. `tcpdump` 5 saniyede 292 paket saydı
(≈58 paket/s), hepsi `192.168.2.20 → 192.168.2.135:14550`.

Laptoptan TCP `192.168.3.30:5760` üzerinden okunan akış: `sysid=1`, mod `MANUAL`,
**disarm**. 6 saniyede gelen mesajlar: NAMED_VALUE_FLOAT 108, ATTITUDE 24, AHRS2 24,
VFR_HUD 24, AHRS 12, GLOBAL_POSITION_INT 12, SYS_STATUS 12, POWER_STATUS 12, MEMINFO 12,
NAV_CONTROLLER_OUTPUT 12, MISSION_CURRENT 12, SERVO_OUTPUT_RAW 12.

Uçuş yazılımı sürümü `0x040703ff` → 4.7.3 (dev), vendor `0x1209`, product `0x5740`.
`SYS_STATUS` batarya gerilimini **0,00 V** bildiriyor: batarya ya da gerilim sensörü bağlı
değil, araç tezgâh beslemesinde. İşlemci yükü %28,6.

### LIDAR — sürücü ayakta, cihaz yok

ROS 2 grafiği (domain 7) ayakta: `/livox_lidar_publisher`, `/perception_node`,
`/cloud_ws_bridge`. Konular var: `/livox/lidar`, `/scan`, `/scan_front`, `/cloud_ui`,
`/obstacle_cloud`, `/obstacles_json`, `/perception/status`, `/perception/profile`,
`/zed/points`, `/hss/turret_state`.

Ama **veri akmıyor**: `/livox/lidar` yayıncı sayısı 0, `/perception/status` `hz: 0,
pts_in: 0` diyor, `perception_node` 5 saniyede bir "son 5 s içinde bulut YOK" uyarıyor.
Sebep cihazın kendisi: yapılandırma (`src/tunga_lidar/config/MID360_config.json`) lidarı
`192.168.1.135` adresinde bekliyor, o adrese ping %100 kayıp veriyor, ARP tablosunda
karşılık yok. Lidar ya kablosuz ya da güçsüz. Yazılım tarafında yapılacak bir şey yok;
lidar bağlanınca sürücü kendiliğinden yakalar.

## 5. Çevre birimleri

| Birim | Durum |
|---|---|
| Kamera | `/dev/video*` **yok** — hiçbir kamera bağlı değil (ZED dahil) |
| USB | yalnız kök hub'lar ve bir Terminus hub; takılı cihaz yok |
| USB seri | `/dev/ttyUSB*`, `/dev/ttyACM*`, `/dev/ttyFC` **yok** (CUAV ethernet üzerinden) |
| Tegra seri | `/dev/ttyTHS1`, `ttyTHS2`, `ttyTHS3` var |
| CAN | `can0` arayüzü var, **DOWN** |
| I²C | `/dev/i2c-0`, `i2c-1`, `i2c-2` |
| Wi-Fi | yok (kablosuz adaptör takılı değil) |

## 6. Saat — hâlâ çözülmedi

`System clock synchronized: no`. `chrony` artık Canonical havuzuna bakıyor
(`prod-ntp-{3,4,5}.ntp1.ps5.canonical.com`, `alphyn.canonical.com`) ama dördünün de
`Reach` değeri 0: ağ UDP 123'ü geçirmiyor (`HABERLESME.md` bölüm 7).

Bu açılışta **RTC tutmamıştır**: servislerin `ExecMainStartTimestamp` değerleri
`1970-01-01` gösteriyor, yani sistem 1970'te açılmış, saat sonradan elle düzeltilmiştir.
Şu an sistem saati ve RTC tutarlı (19:39 UTC) ama yeniden başlatmada yine 1970'e döner.
Zaman dilimi `Etc/UTC`; yerel saat Türkiye'den 3 saat geridir.

`fake-hwclock.service` etkin, yani kapanışta saati diske yazıp açılışta geri yüklüyor —
ama 1970 damgaları bunun da yetmediğini gösteriyor.

## 7. Diskte ne var (`/home/qayra`)

| Yol | Ne |
|---|---|
| `tunga_orin_ws/` | aktif ROS 2 çalışma alanı: `src/livox_ros_driver2`, `src/tunga_lidar` (ikisi de kurulu) |
| `tunga_orin/` | lidar getirme/derleme logları, `cloud_ws_bridge.py`, `o3_env.sh`, `Livox-SDK2` (git, `master` 08f523c), zemin kalibrasyonu JSON'ları |
| `tunga_lio_ws/` | ayrı LIO çalışma alanı |
| `auv/` | git deposu, `main` da49dfc (2026-07-13) |
| `hss/`, `tunga/` | ayrı klasörler |
| `TABELA_*` (4 adet + tar.gz) | eski tabela/algı denemeleri; `TABELA_LAPTOP_EXACT` git, dal `feat/combined-perception-ros2` (56db227a, 2026-09-07) |
| `Desktop/jetson-pixhawk-ethernet/` | `BAGLANTI.md` — **eski topolojiyi** anlatıyor, güncellenmeli |
| `Desktop/*.md` | `AUV-JETSON-SISTEM-VE-BOLUM3.md`, `JETSON-KURULUM-OZETI.md`, `UBUNTU-CLAUDE-GOREV.md` |
| `ZED_SDK.run`, `zed_launch.log` | ZED SDK kurulum kalıntıları; kamera takılı değil |

---

## 8. Özet — neyin hazır, neyin eksik

**Hazır:** Jetson ayakta ve uzaktan erişilebilir; CUAV telemetrisi uçtan uca akıyor
(TCP 5760); lidar yazılım zinciri (sürücü → algı → WebSocket köprüsü) ayakta ve cihazı
bekliyor; CUDA/TensorRT yığını tam; disk ve sıcaklık rahat.

**Eksik:**
1. **Lidar bağlı değil** — `192.168.1.135` sessiz, veri yok.
2. **İnternet yok** — ölü `192.168.3.60` varsayılan rotası düşük metrikle öne geçiyor.
3. **Saat senkron değil** — ağ NTP'yi engelliyor, RTC açılışta tutmuyor.
4. **Kamera yok** — `/dev/video*` boş, ZED takılı değil.
5. **CAN kapalı** — `can0` DOWN, kullanılmıyor.
6. PyTorch / ONNX / Ultralytics kurulu değil; görüntü işleme modeli çalıştırılacaksa gerekir.
