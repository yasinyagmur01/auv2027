# ida-2.sezon — TEKNOFEST 2027 İnsansız Su Altı, İleri Kategori

İkinci sezon. Geçen yılın aracı ve avyonik kutusu toplandı, haberleşmesi kuruldu;
yazılım bu depoda 2027 şartnamesine göre yeniden kuruluyor.

Depo: `github.com/yasinyagmur01/auv2027`

## Nereden başlanır

| Önce oku | Ne anlatır |
|---|---|
| `docs/SARTNAME-2027.md` | **Her kararın dayanağı.** Görev, puanlama, zorunlu donanım, KKY'nin zorunlu bölümleri, ceza maddeleri |
| `docs/SAHA.md`, `docs/DONANIM.md` | Bugün araçta ne bağlı, ne bağlı değil. "Sensör var mı" sorusunun cevabı |
| `docs/MIMARI.md` | ROS 2 düğümleri, topic sözleşmesi, değişmez kurallar, ön koşul kapıları |
| `HABERLESME.md` | Ağ topolojisi, IP'ler, bağlanma adımları, arıza bulma |
| `docs/JETSON.md` | Jetson canlı envanteri: donanım, servisler, kurulu yığın |

## Klasörler

| Klasör | İçerik |
|---|---|
| `docs/` | şartname özeti, mimari, donanım, Jetson envanteri |
| `ros2_ws/src/` | ROS 2 paketleri (araç üstü yazılım) |
| `fc/params/` | CUAV V6X parametre dökümleri, tarihli |
| `tools/` | saha betikleri, sağlık kontrolü |
| `mekanik/` | çizimler, Fusion / STEP / baskı |
| `elektrik/` | kartlar, şemalar |
| `malzeme/` | malzeme listeleri |
| `notlar/` | notlar (kasada tutulur, depoya girmez) |
| `zihin/` | proje defteri |

## Hızlı başlangıç

```bash
ssh jetson                 # qayra@192.168.3.30, anahtarla, parolasız
cd ~/auv2027
```

Araçla konuşmanın doğrulanması, IP'ler ve arıza bulma sırası için `HABERLESME.md`.

## Geçmiş

Geçen yılın deposu: `github.com/yasinyagmur01/auv-mini-rov-system`. Araç hiç yüzmedi ama
otonomi iskeleti, saha araçları ve engel envanteri kıymetli. Commit edilmemiş saha
çalışması iki arşiv dalına alındı: `arsiv/2026-saha` (laptop) ve `arsiv/2026-saha-jetson`.

Simülasyon doğrulama deposu: `github.com/yasinyagmur01/auv_sim`. **Bu depoya import
edilmez** — gerekçe `docs/MIMARI.md` K5.
