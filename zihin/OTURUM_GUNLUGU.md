# ida-2.sezon — Oturum günlüğü

- 2026-12-20 · Haberleşme topolojisinin görsel şeması `HABERLESME-sema.html` olarak
  çizildi (bağımlılıksız tek dosya SVG); `HABERLESME.md` bölüm 1'den bağlandı.

- 2026-12-20 · Jetson'ın ölü varsayılan ağ geçidi (`192.168.3.60`) modeme (`192.168.3.1`)
  çevrildi; internet geldi. Saat düzelmedi, sebebi `chrony`'nin ulaşılamayan tek kaynağı.
  Depo `github.com/yasinyagmur01/auv2027` bağlandı, `HABERLESME.md` commit `e86db0a` ile
  gönderildi.
- 2026-12-20 · Haberleşme kuruldu ve doğrulandı. Jetson (`tunga-orin`) modem ağında
  `192.168.3.30`, CUAV V6X araç segmentinde `192.168.2.20`. Jetson'ın portları takas
  edilmiş olduğu için `192.168.2.135/24` yanlış arayüzdeydi; `enP7p1s0`'e taşındı ve
  NetworkManager profillerinde kalıcı yapıldı. `mavlink-router` TCP 5760'tan telemetri
  dağıtıyor; laptoptan okunan akışta HEARTBEAT, ATTITUDE, GLOBAL_POSITION_INT var.
  `HABERLESME.md` yazıldı. SSH kısayolları `~/.ssh/config` içinde (`jetson`, `jetson-hub`).
- 2026-12-20 · Proje Merkez'den kuruldu.
