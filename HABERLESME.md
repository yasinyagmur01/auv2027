# Haberleşme — Jetson · CUAV V6X · Yer istasyonu

**Son doğrulama:** 2026-12-20 · Bu dosyadaki her değer canlı sistemden okundu, varsayım yok.

Amaç: avyoniğe bir daha girildiğinde haberleşmeyle uğraşılmaması. Aşağıdaki adreslerin
hepsi kalıcıdır (Jetson tarafında NetworkManager profilinde, CUAV tarafında uçuş
kontrolcüsünün `NET_` parametrelerinde). Yeniden başlatma bunları bozmaz.

---

## 1. Topoloji

İki ayrı Ethernet segmenti var ve Jetson ikisinin arasında durur. Jetson'ın iki fiziksel
Ethernet portu vardır, ikisi de doludur. Kablosuz adaptörü yoktur.

```
  [ Yer istasyonu laptop ]
       Wi-Fi 192.168.3.51 (DHCP)
              |
         [ Modem / router ]  192.168.3.1
              |  Ethernet
              |
       enP8p1s0 192.168.3.30            <- Jetson "modem tarafı"
  +---------------------------------+
  |      Jetson Orin  tunga-orin    |
  +---------------------------------+
       enP7p1s0 192.168.1.50 + 192.168.2.135   <- Jetson "araç tarafı"
              |  Ethernet (doğrudan kablo)
              |
       [ CUAV V6X ]  192.168.2.20
```

Aynı topolojinin görsel hâli: `HABERLESME-sema.html` (tarayıcıda aç).

İki segment birbirine yönlendirilmez. Laptop CUAV'ı doğrudan göremez; CUAV'a Jetson
üzerinden, `mavlink-router`'ın TCP 5760 portundan ulaşılır.

---

## 2. Adres tablosu

| Cihaz | Arayüz | IP | MAC | Nasıl sabitlenmiş |
|---|---|---|---|---|
| Jetson — modem tarafı | `enP8p1s0` | `192.168.3.30/24` | `4C:BB:47:BE:04:54` | NetworkManager profili `tunga-lan`, `ipv4.method=manual` |
| Jetson — araç tarafı | `enP7p1s0` | `192.168.1.50/24` ve `192.168.2.135/24` | `00:18:1A:F3:02:B3` | NetworkManager profili `tunga-lidar`, `ipv4.method=manual` |
| CUAV V6X (ArduSub) | Ethernet | `192.168.2.20/24` | `C2:AF:51:F5:AA:30` | FC parametreleri: `NET_DHCP=0`, `NET_IPADDR=192.168.2.20` |
| Modem / ağ geçidi | — | `192.168.3.1` | `78:F0:9B:D0:D2:06` | Modem kendi ayarı |
| Yer istasyonu laptop | Wi-Fi | `192.168.3.51` | `F4:6D:3F:92:43:2F` | Modemden DHCP (sabit değil, sorun değil — istemci) |

Jetson kullanıcı adı `qayra`, SSH portu 22. Anahtar tabanlı giriş kuruludur; parola
gerekmez. Parola ekipten ayrıca alınır, bu dosyaya yazılmaz.

### `192.168.2.135` adresi değiştirilemez

CUAV, MAVLink paketlerini kendi parametrelerine yazılı olan hedefe gönderir:
`NET_P1_TYPE=1` (UDP Client), hedef `NET_P1_IP=192.168.2.135`, port `NET_P1_PORT=14550`.
Yani `192.168.2.135` adresi uçuş kontrolcüsünün içine gömülüdür. Jetson'ın CUAV'a bakan
portundan bu adres kaldırılırsa telemetri akışı durur. Değiştirmek gerekirse önce FC'nin
`NET_P1_IP*` parametreleri güncellenmelidir.

---

## 3. MAVLink akışı

`mavlink-router` Jetson'da systemd servisi olarak çalışır, `enabled` durumdadır, yani
açılışta kendiliğinden başlar. Yapılandırma: `/etc/mavlink-router/main.conf`.

```
CUAV 192.168.2.20  --UDP 14550-->  Jetson 192.168.2.135  (mavlink-router)
                                        |
                                        +--> TCP  5760   (yer istasyonu, herkese açık)
                                        +--> UDP 14551   (127.0.0.1, ROS 2 köprüsü)
                                        +--> UDP 14550   (192.168.2.1 — şu an ulaşılamaz)
                                        +--> UDP 14552   (192.168.2.1 — şu an ulaşılamaz)
```

Servis `ExecStartPre` içinde CUAV'ın `192.168.2.20` adresine ping atılabilmesini 60 saniye
bekler. CUAV'a güç gelmeden servis başlamaz; güç gelince kendiliğinden ayağa kalkar.

Doğrulanan telemetri: `sysid=1`, `compid=1`, MAVLink v2, mod `MANUAL`. Akan mesajlar
arasında `HEARTBEAT` (0), `SYS_STATUS` (1), `ATTITUDE` (30), `GLOBAL_POSITION_INT` (33),
`VFR_HUD` (74), `POWER_STATUS` (125), `AHRS`/`AHRS2` (163/178) var.

---

## 4. Bağlanma adımları

### 4.1 Laptopu ağa al

Laptop modemin Wi-Fi ağına bağlanır. Ek bir ayar gerekmez; adres DHCP ile gelir.
Kontrol:

```powershell
ping 192.168.3.30
```

Cevap geliyorsa Jetson'a erişim vardır.

### 4.2 Jetson'a SSH

`C:\Users\yasin\.ssh\config` içinde kısayollar tanımlıdır:

```
ssh jetson            # 192.168.3.30 üzerinden, birincil yol
ssh jetson-hub        # aynı adres, eski isim
```

Kısayol kullanılmayacaksa:

```
ssh qayra@192.168.3.30
```

### 4.3 Yer istasyonu yazılımı

`mavlink-router` TCP 5760'ta dinler ve her istemciyi kabul eder.

- **Mission Planner:** sağ üstte bağlantı türü **TCP** → **BAĞLAN** → host `192.168.3.30`, port `5760`.
- **QGroundControl:** Application Settings → Comm Links → Add → tür **TCP**, server `192.168.3.30`, port `5760` → Connect.

### 4.4 Kendi Python kodundan

Laptoptan:

```python
from pymavlink import mavutil
m = mavutil.mavlink_connection('tcp:192.168.3.30:5760')
m.wait_heartbeat()
print('bağlandı', m.target_system, m.flightmode)
```

Jetson'ın içinden (SSH ile girdikten sonra). `ros2bridge` ucu UDP *Server* modundadır,
bu yüzden önce bizim paket göndermemiz gerekir:

```python
from pymavlink import mavutil
m = mavutil.mavlink_connection('udpout:127.0.0.1:14551', source_system=250, source_component=190)
m.mav.heartbeat_send(6, 8, 0, 0, 0)
m.wait_heartbeat()
```

Jetson'da `pymavlink` 2.4.49 kuruludur.

---

## 5. Arıza bulma

Sırayla kontrol et; ilk başarısız adım sorunun yeridir.

```powershell
ping 192.168.3.30                 # laptop -> Jetson
```

```bash
ssh jetson 'ping -c3 192.168.2.20'              # Jetson -> CUAV
ssh jetson 'ip -4 -br addr'                     # adresler yerinde mi
ssh jetson 'systemctl is-active mavlink-router' # servis ayakta mı
ssh jetson 'sudo ss -lunp | grep 14550'         # router CUAV'ı dinliyor mu
```

Telemetrinin gerçekten aktığını görmek için Jetson'da:

```bash
sudo timeout 5 tcpdump -i enP7p1s0 -n udp port 14550
```

`192.168.2.20.<port> > 192.168.2.135.14550: UDP` satırları akmalıdır.

### Belirti → neden → çözüm

| Belirti | Neden | Çözüm |
|---|---|---|
| `ping 192.168.3.30` cevapsız | Laptop modem ağında değil, ya da Jetson'ın modem kablosu çıkmış | Laptopun Wi-Fi ağını kontrol et; Jetson `enP8p1s0` kablosunu modeme tak |
| Jetson'dan `ping 192.168.2.20` cevapsız, ama paketler telde görünüyor | `192.168.2.135/24` yanlış arayüzde tanımlı; çekirdek ARP'ı yanlış porttan atıyor | Adres `enP7p1s0`'de olmalı: `ip -4 -br addr`. Değilse bölüm 6'daki komutları uygula |
| `mavlink-router` sürekli yeniden başlıyor | CUAV'a güç yok, `ExecStartPre` ping'i geçemiyor | CUAV'a güç ver; servis kendiliğinden düzelir |
| TCP 5760 bağlanıyor ama veri gelmiyor | CUAV ayakta değil ya da `NET_` parametreleri bozulmuş | `NET_ENABLE`, `NET_DHCP`, `NET_IPADDR*`, `NET_P1_*` değerlerini bölüm 2'deki tabloyla karşılaştır |

---

## 6. Adresleri yeniden kurmak gerekirse

Jetson'daki kalıcı yapılandırma NetworkManager profillerindedir:

```bash
nmcli -g ipv4.method,ipv4.addresses con show tunga-lan      # enP8p1s0, modem tarafı
nmcli -g ipv4.method,ipv4.addresses con show tunga-lidar    # enP7p1s0, araç tarafı
```

Beklenen çıktı:

```
tunga-lan     manual   192.168.3.30/24
tunga-lidar   manual   192.168.1.50/24, 192.168.2.135/24
```

Bozulmuşsa düzeltme:

```bash
sudo nmcli con mod tunga-lan   ipv4.method manual ipv4.addresses 192.168.3.30/24
sudo nmcli con mod tunga-lidar ipv4.method manual ipv4.addresses 192.168.1.50/24,192.168.2.135/24
```

Profil değişikliği `nmcli con up <profil>` çalıştırılana ya da cihaz yeniden
başlatılana kadar uygulanmaz. `nmcli con up tunga-lan` komutu modem bağlantısını
koparır, yani uzaktan SSH oturumu düşer; bu komutu yalnız Jetson'a doğrudan erişimin
varken çalıştır. Oturumu kesmeden anlık düzeltme için:

```bash
sudo ip addr add 192.168.2.135/24 dev enP7p1s0
sudo ip addr del 192.168.2.135/24 dev enP8p1s0
```

---

## 7. Bilinen açıklar

Bunlar haberleşmeyi şu an engellemiyor, ama ileride sorun çıkarabilir.

1. **Jetson'ın `192.168.3.30` adresi modemin DHCP havuzunun içinde olabilir.** Adres
   Jetson tarafında sabit, ama modem aynı adresi başka bir cihaza dağıtırsa IP çakışır.
   Kalıcı çözüm: modem arayüzünde `4C:BB:47:BE:04:54` MAC adresine `192.168.3.30` için
   DHCP rezervasyonu tanımlamak, ya da Jetson'ı havuz dışında bir adrese almak.

2. **Jetson'ın saati her açılışta `1970`'e düşer; bu ağda NTP ile düzelmez.**

   2026-12-20'de yapılanlar:

   ```bash
   # Ölü varsayılan ağ geçidi (192.168.3.60) modeme çevrildi
   sudo ip route replace default via 192.168.3.1 dev enP8p1s0 proto static metric 20100
   sudo nmcli con mod tunga-lan ipv4.gateway 192.168.3.1

   # DNS modeme çevrildi (dış DNS sunucuları bu ağda engelli)
   sudo nmcli con mod tunga-lan ipv4.dns '192.168.3.1,8.8.8.8'
   sudo resolvectl dns enP8p1s0 192.168.3.1

   # Saat yer istasyonu laptopunun saatinden elle ayarlandı ve RTC'ye yazıldı
   sudo date -u -s 'YYYY-AA-GG SS:DD:SS'
   sudo hwclock -w
   ```

   Saat şu an doğru (`timedatectl` → `RTC time` de doğru). Ama **kalıcı değil**: RTC pili
   tutmuyorsa bir sonraki açılışta yine `1970` olur.

   Bu ağın gerçekte neye izin verdiği ölçüldü:

   | Test | Sonuç |
   |---|---|
   | `ping 1.1.1.1` | çalışıyor |
   | DNS (UDP 53) → `192.168.3.1` | çalışıyor |
   | DNS (UDP 53) → `8.8.8.8`, `1.1.1.1` | zaman aşımı |
   | NTP (UDP 123) → `192.168.3.1`, `162.159.200.1`, `216.239.35.0` | hepsi zaman aşımı |
   | TCP 443 → `140.82.121.3` | `No route to host` |

   Yani dışarıya yalnız ICMP ve modeme DNS geçiyor. `chrony` yalnız NTP konuşur, UDP 123
   kapalı olduğu için **hangi kaynağı eklersen ekle senkron olamaz**. `chrony.conf` içinde
   zaten `ntp.ubuntu.com` ve `*.ubuntu.pool.ntp.org` havuzları tanımlı; `chronyc sources`
   çıktısında yalnız ulaşılamayan iç sunucu `tunga-xavier` (`192.168.3.136`) görünür.

   Kalıcı çözüm için seçenekler: modemde UDP 123'ü açmak, yer istasyonu ağında bir NTP
   sunucusu çalıştırıp `chrony.conf`'a eklemek, ya da Jetson'ın RTC pilini değiştirmek.
   Geçici çözüm, her açılıştan sonra laptoptan:

   ```bash
   ssh jetson "sudo date -u -s '$(date -u +'%Y-%m-%d %H:%M:%S')' && sudo hwclock -w"
   ```

3. **`mavlink-router`'ın `qgc` ve `panel` UDP uçları `192.168.2.1` adresine gidiyor.** Bu,
   eski yer istasyonu PC'sinin adresi ve artık o segmentte değil, yani o iki akış boşa
   gidiyor. Çalışan yol TCP 5760'tır. Gerekirse `/etc/mavlink-router/main.conf` içinde
   güncellenir.

4. **`enP7p1s0` arayüzünün NetworkManager profil adı hâlâ `tunga-lidar`.** Bu port artık
   LiDAR'a değil CUAV'a bakıyor. Yalnız isim karışıklığı, işlevsel etkisi yok.

5. **`/etc/mavlink-router/main.conf` başlığındaki yorum `NET_P1_TYPE=2 (UDP Server)` diyor,
   ama FC'den okunan gerçek değer `NET_P1_TYPE=1` (UDP Client).** Yapılandırmanın kendisi
   doğru (`[UdpEndpoint fc] Mode = Server`), yanlış olan yalnız yorum satırı.

6. **Jetson'daki `~/Desktop/jetson-pixhawk-ethernet/BAGLANTI.md` eski topolojiyi anlatıyor**
   (her şey tek `192.168.2.0/24` hub'ında, Jetson `192.168.2.135` üzerinden erişilir).
   Bugünkü kurulum bu değil. O dosya güncellenene kadar bu dosya esas alınmalıdır.
