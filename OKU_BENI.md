# ida-2.sezon — TEKNOFEST 2027 İnsansız Su Altı, İleri Kategori

İkinci sezon. Geçen yılın aracı ve avyonik kutusu toplandı, haberleşmesi kuruldu;
yazılım bu depoda 2027 şartnamesine göre yeniden kuruluyor.

Depo: `github.com/yasinyagmur01/auv2027`

## Nereden başlanır

| Önce oku | Ne anlatır |
|---|---|
| `docs/SARTNAME-2027.md` | **Her kararın dayanağı.** Görev, puanlama, zorunlu donanım, KKY'nin zorunlu bölümleri, ceza maddeleri |
| `docs/SAHA.md`, `docs/DONANIM.md` | Bugün araçta ne bağlı, ne bağlı değil. "Sensör var mı" sorusunun cevabı |
| `docs/SAHA.md` | **Havuzda adım adım ne yapılacağı** |
| `docs/MIMARI.md` | ROS 2 düğümleri, topic sözleşmesi, değişmez kurallar, ön koşul kapıları |
| `HABERLESME.md` | Ağ topolojisi, IP'ler, bağlanma adımları, arıza bulma |
| `docs/JETSON.md` | Jetson canlı envanteri: donanım, servisler, kurulu yığın |

## Klasörler

| Klasör | İçerik |
|---|---|
| `docs/` | şartname özeti, mimari, donanım, Jetson envanteri |
| `ros2_ws/src/` | ROS 2 paketleri (araç üstü yazılım) |
| `fc/params/` | CUAV V6X parametre dökümleri, tarihli |
| `tools/` | `saha/` tek komut saha kontrolü · `kumanda/` elle sürüş · `dur.py` acil durdurma · `sahte_fc.py` doğrulama |
| `mekanik/` | çizimler, Fusion / STEP / baskı |
| `elektrik/` | kartlar, şemalar |
| `malzeme/` | malzeme listeleri |
| `notlar/` | notlar (kasada tutulur, depoya girmez) |
| `zihin/` | proje defteri |

## Havuzda ne yapılır — kısa sıra

Ayrıntı ve gerekçeler `docs/SAHA.md`'de. Burası sahada bakılacak özet.

Tek komut, kontrol PC'sinde, herhangi bir dizinde:

| Komut | Ne yapar |
|---|---|
| `saha` | **Sistemi hazırla ve doğrula.** Jetson'ı bulur, altı halkayı sırayla kontrol eder, bozuğu onarır, `SISTEM HAZIR` / `SORUN VAR` der. Aracı hareket ettirmez |
| `saha bekle 120` | Aynısı, FC için 120 sn bekleyerek (tüpten sonraki ilk açılış) |
| `saha gorev` | Görev başlayabilir mi, başlayamazsa hangi yetenek eksik |
| `saha basla` | **Görevi başlat.** Önce ön koşulu kontrol eder, sonra elle onay ister |
| `saha izle` | Görev adımlarını canlı izle |
| `saha iptal` | Görevi iptal et |
| `saha dur` | **ACİL DURDURMA.** Aracı DISARM eder |
| `saha menu` · `saha hazirlik` · `saha yigin` · `saha kabuk` | menü, hazırlık hükmü, yığın durumu, Jetson kabuğu |

### Sıra

1. **`saha`** → `SISTEM HAZIR` bekle. `SORUN VAR` çıkarsa numaralı listeyi
   **sırayla** uygula; alt halka düzelmeden üstü düzelmez.
2. **Motor doğrulaması** (elektrikçilerle, tek başına değil). İtici güç hattı
   kesik ya da pervaneler sökülü. `python tools/kumanda/rc_kopru.py --port COM8 --servo`
3. **Suda elle sürüş.** `python tools/kumanda/rc_kopru.py --port COM8`
4. **Otonom.** Elle sürüşü **Ctrl+C ile kapat**, sonra `saha gorev` → `saha basla`
   → `saha izle`.

### Üç kural

**`MOT_SPIN_ARM = 0.1`** — ARM komutunun kendisi, hiçbir çubuğa dokunulmadan
sekiz iticiyi de %10 gazda döndürür. Görevin ilk saniyesinde pervaneler döner.

**Acil durdurma tek şeydir: DISARM.** `saha dur`. Jetson'a hiç uğramaz, ROS
kilitlenmiş olsa bile çalışır. Kıyıdaki kişinin açık terminalinde hazır beklesin.
Komutu kesmek durdurmaz.

**Elle sürüş ile otonom yığın asla aynı anda çalıştırılmaz.** `rc_kopru.py`
doğrudan `tcp:…:5760`'a yazar, ROS'un komut çoklayıcısını atlar; ikisi birden
açıkken FC'ye iki ayrı yazar komut gönderir ve FC en son geleni uygular.

### Kayıt

Her koşu `~/auv2027/logs/kayit/<tarih_saat>/` altına **kendiliğinden** kaydedilir.
Havuzda elle başlatılacak bir şey yok. Seanstan sonra tek iş kayıtları çekmek:

```bash
scp -r qayra@192.168.3.30:~/auv2027/logs/kayit ./
```

## Hızlı başlangıç (geliştirme)

```bash
ssh jetson                 # qayra@192.168.3.30, anahtarla, parolasız
cd ~/auv2027/ros2_ws && source install/setup.bash
```

Araçla konuşmanın doğrulanması, IP'ler ve arıza bulma sırası için `HABERLESME.md`.

## Geçmiş

Geçen yılın deposu: `github.com/yasinyagmur01/auv-mini-rov-system`. Araç hiç yüzmedi ama
otonomi iskeleti, saha araçları ve engel envanteri kıymetli. Commit edilmemiş saha
çalışması iki arşiv dalına alındı: `arsiv/2026-saha` (laptop) ve `arsiv/2026-saha-jetson`.

Simülasyon doğrulama deposu: `github.com/yasinyagmur01/auv_sim`. **Bu depoya import
edilmez** — gerekçe `docs/MIMARI.md` K5.
