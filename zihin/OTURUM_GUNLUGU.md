# ida-2.sezon — Oturum günlüğü

- 2026-12-21 · **ROS 2 otonomi temeli.** Altı paket yazıldı, Jetson'da derlendi ve canlı
  CUAV V6X'e karşı doğrulandı; hiçbir görev başlatılmadı, araç ARM edilmedi. 54 test
  geçiyor. Yol boyunca üç gerçek hata bulundu ve düzeltildi: mavlink-router'ın
  `ros2bridge` ucu `Mode = Server` olduğu için köprü boşta susunca router adresimizi hiç
  öğrenmiyordu (heartbeat artık boşta da gidiyor); altimetre mesaj göndermediği için
  `/auv/fc/altitude` hiç yayın yapmıyor, bekleyen düğüm asılı kalıyordu (mesajın
  gelmemesi de açıkça geçersiz yayınlanıyor); komut abonelikleri `RELIABLE`, yayıncılar
  `BEST_EFFORT` olduğu için komut köprüye **hiç ulaşmıyordu** ve bu sessizce oluyordu.
  Geçen yılın üç hatası yapısal olarak imkânsız kılındı: zaman aşımsız adım kurulamıyor,
  hedef/origin yokken "vardım" denemiyor, sensörsüz derinlik adımı başlamıyor.

- 2026-12-21 · **Kumanda zinciri.** Arkadaşın (İclal) planı doğrulandı: telsiz suyun
  altına geçmediği için alıcı su üstünde kalmak zorunda, komutlar kablodan inmek zorunda.
  Benim "alıcıyı araca koyup CUAV'a SBUS ile bağla" önerim bu yüzden geçersizdi. Arduino
  taslağı (`pulseIn` zaman aşımı 1 s yerine 25 ms) ve laptop köprüsü yazıldı; FC'ye
  doğrudan `tcp:192.168.3.30:5760` üzerinden gidiyor, ROS beklemiyor.

- 2026-12-21 · **Kurtarma.** Geçen yılın commit edilmemiş saha çalışması
  `auv-mini-rov-system` deposuna iki arşiv dalı olarak gönderildi. Jetson'ın GitHub'a
  HTTPS çıkışı olmadığı için Jetson'daki commit laptoptan SSH ile çekilip push edildi.
  Aynı yoldan laptop → Jetson push-to-deploy kuruldu
  (`receive.denyCurrentBranch=updateInstead`).

- 2026-12-21 · **Şartname temeli.** `docs/SARTNAME-2027.md` yazıldı; her tasarım kararı
  buna dayanıyor. İki şey plana sonradan girdi: Oto İrtifa ve Oto Kerteriz 7.2.2'de
  zorunlu ve finale giriş şartı olan 2.4.3.1 videosunda gösterilmek zorunda; Komuta
  Kontrol Yeterlilik Testi (7.1.4) ilk lig maçından önce ve geçemeyen takım maçlara
  alınmıyor. Ayrıca `uwsim` yarışma yazılımına **hiçbir koşulda** import edilmeyecek
  (7.3.2.3: simüle veri tespiti maç puanını 0 yapıyor).

- 2026-12-21 · **Donanım gerçeği kaydedildi.** Araçta hiçbir dış sensör bağlı değil.
  Dünkü "sabahki QGC oturumu GPS ve sonar ayarlarını bozmuş" teşhisim yanlıştı; FC
  sensörleri görmüyor çünkü takılı değiller.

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
