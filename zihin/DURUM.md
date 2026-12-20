# ida-2.sezon — DURUM

**Son güncelleme:** 2026-12-20

## Güncel durum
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
- Saati kalıcı çöz: modemde UDP 123'ü aç, ya da yer istasyonunda NTP sunucusu çalıştır,
  ya da Jetson'ın RTC pilini değiştir. Ayrıntı: `HABERLESME.md` bölüm 7.
- Modemde Jetson MAC'ine (`4C:BB:47:BE:04:54`) DHCP rezervasyonu tanımla.
- Jetson'daki `~/Desktop/jetson-pixhawk-ethernet/BAGLANTI.md` eski topolojiyi anlatıyor,
  güncellenmeli.
- `GIRIS.md`'yi koddan doldur.
