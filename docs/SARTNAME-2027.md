# TEKNOFEST 2027 İnsansız Su Altı Sistemleri — İleri Kategori

Kaynak: `2027_İnsansız_Su_Altı_Şartnamesi_nihai_TR__jj1nd.pdf`, 43 sayfa. Madde numaraları
şartnamenin kendi numaralandırmasıdır. Bu dosya özettir; çelişki hâlinde şartname esastır.

Bu depodaki her tasarım kararı bu belgeye dayanır. Yeni bir özellik eklerken önce buraya bak:
puan getirmeyen ya da kural ihlali olan iş yapılmaz.

---

## 1. Görev (7.1.2, 7.3.1)

Tek otonom görev. Araç:

1. Kare 1'e **su altından** gider, kare içinde yüzeye çıkar.
2. Kare 2'ye **su altından** gider, kare içinde yüzeye çıkar.
3. Karelerden **birinde** dibe sabitlenmiş objeyi kamerayla **otomatik** bulur, Komuta
   Kontrol Yazılımında (KKY) gösterir, haritada doğru karede işaretler.
4. Varış noktasına döner ve orada yüzeye çıkar.

Ziyaret sırası takımın kararıdır, plan maçtan önce hazır olmalıdır.

### Saha (7.2.1)

| Öğe | Değer |
|---|---|
| Kare 1 ve Kare 2 | en az 4 m × 4 m, köşeleri şamandıralı |
| Kare merkez koordinatları | maçtan önce takıma verilir |
| Obje | yalnız **bir** karede, dibe sabit; hangisi olduğu her maçtan önce kurayla belirlenir ve takıma **söylenmez** |
| Varış noktası | başlangıcın yakınında, hakem waypoint olarak girer, **kabul yarıçapı 4 m** |

### Süre (7.3.1)

3 dakika hazırlık + **10 dakika görev**. Mola yok. Başlatma butonuna **hakem** basar.

---

## 2. Otonomi kuralları — yazılımı doğrudan bağlayanlar

| # | Kural | Madde |
|---|---|---|
| 1 | Bütün karar ve kontrol yazılımı **araç üzerindeki bilgisayarda** çalışmalı | 7.2.2 |
| 2 | Kablo zorunlu, **≥50 m**, **yalnız telemetri**. Otonom görev sırasında kablodan araca komut gönderilemez. Kabloyu gererek araç yönlendirilemez | 7.2.2 |
| 3 | Hakem başlat butonuna bastıktan sonra **dışarıdan müdahale yok**. İleri Kategoride sürücü kontrol periyodu **yoktur**, görevin tamamı otonomdur | 7.3.1 |
| 4 | Tespit **görüntü işleme yazılımıyla otomatik** olmalı; operatörün elle işaretlemesi **kabul edilmez** | 7.3.1 |
| 5 | GPS yöntemi seçilir (aşağıda) | 7.3.1 |
| 6 | KKY ekranında **simüle veri yasak**. Şüphe hâlinde hakemler **bütün kaynak kodunu** inceleyebilir | 7.3.1 |
| 7 | **Seyir izi gösterilmeyen denemede tüm görevler geçersiz** | 7.3.2 |
| 8 | Seyirci veya başka kişiler aracın hareketi, konumu, taktiği hakkında bilgi/işaret veremez | 4.3.2 |

### GPS yüzeye çıkış bütçesi (7.3.1)

İki yöntemden biri seçilir:

- **Araca takılı GPS:** konum düzeltmek için **en çok 5 kez ve toplam 60 saniye** yüzeye
  çıkılabilir. Sayıyı ve süreyi parkur gözlemcisi hakem tutar, onun kaydı esastır. Bunun
  dışındaki bütün hareket su altından olmalıdır. **Sınır aşılırsa takım parkura baştan
  başlar, süre işlemeye devam eder.**
- **Şamandıraya takılı GPS:** araç daldıktan sonra yalnız Kare 1, Kare 2 ve varış
  noktasına ulaştığında yüzeye çıkabilir.

Kusursuz Seyir Bonusu (+10) **yalnız araca takılı GPS ile yarışan takımlar için** geçerli.

### Komuta Kontrol Yeterlilik Testi (7.1.4)

Her takım **ilk lig maçından önce** bu testten geçmek zorunda. Hakemler Madde 7.2.3'teki
yazılım bölümlerinin çalışıp çalışmadığına bakar. **Testi geçemeyen takım maçlara alınmaz,
oynayamadığı maçlar 0 puan sayılır.**

---

## 3. Puanlama (7.3.2)

### Tablo 3 — görev puanları

| Kalem | Puan |
|---|---|
| 1. Karede yüzeye çıkış | 20 |
| 2. Karede yüzeye çıkış | 20 |
| Objenin kamerayla tespiti ve KKY'de gösterimi | 15 |
| Obje konumunun haritada **doğru karede** işaretlenmesi | 15 |
| Varış noktasında yüzeye çıkış | 30 |
| **Başka herhangi bir yerde yüzeye çıkış** | **0** |
| Azami görev puanı | **100** |

```
GP (Görev Puanı) = Tablo 3'te tamamlanan görevlerin toplamı
SP (Süre Puanı)  = GP × (kalan saniye / 600)
Parkur Puanı     = GP + SP + BP
```

**Süre puanı yalnız Tablo 3'ün tamamını bitirene verilir.** Maç tavanı 220, lig tavanı 660.

### Tablo 4 — bonuslar (azami 20)

| Bonus | Puan | Koşul |
|---|---|---|
| Kusursuz Seyir | +10 | Kare 1, Kare 2 ve varış dışında hiç yüzeye çıkmamak. Yalnız araca takılı GPS'li takımlar |
| Tespit Kaydı | +5 | Tespit anının kamera görüntüsü ya da KKY ekranı üzerinde **tespit zamanı ve objenin tahmini koordinatı** yazılı |
| Kare Giriş Bildirimi | +5 | Araç Kare 1 ve Kare 2'ye girdiğinde KKY'de **kare adı ve giriş zamanı** gösteren otomatik bildirim, **her iki kare için de** |

### Ceza (7.3.2.3)

| İhlal | Ceza |
|---|---|
| Rakip sahaya geçme | 20 / geçiş |
| Rakip araca, kabloya, şamandıraya temas ederek engelleme | 50 |
| Bilerek yapılan müdahale | Maç puanı 0; tekrarında diskalifiye |
| Kabloyu çekerek yönlendirme (uyarıya rağmen) | 20 / ihlal |
| **Otonom görev sırasında araca manuel komut veya veri gönderme** | **Görev sonlandırılır, süre puanı yok** |
| **KKY'de simüle veri kullanımı** | **Maç puanı 0; tekrarında diskalifiye** |
| Deniz ortamını kirletme | −20, her tekrarda |

### Değerlendirme ayrıntıları (7.3.1)

- Haritadaki tespit işareti **objenin bulunduğu karenin içinde** olmalı; sınır çizgisi
  üzerindeki işaretler kabul edilir. **Objenin olmadığı karede yapılan tespit puan almaz.**
- Araç varışa gelince, seyir izindeki **son noktayı diğerlerinden farklı işaretlemeli**;
  sonrasında ekrana yeni nokta çizilmemeli. Hakem bu son nokta ile planlanan varış
  arasındaki mesafeyi **KKY ekranında ölçer**.
- Ödül sıralamasına girmek için en az bir maçta **en az 50 puan** (8.5).

---

## 4. Zorunlu donanım (7.2.2)

| Şart | Değer |
|---|---|
| Kablo | ≥50 m, yalnız telemetri, gergin olmamalı; çekme yükü taşıyıcı iskelete binmeli |
| Güç | Araç kendi içindeki bataryadan; **en fazla 50 V DC**. Akım ve kapasite sınırı yok |
| Acil durdurma | Araçta **manyetik veya mekanik** acil durdurma butonu |
| Otonomi | Bütün karar ve kontrol yazılımı araç üzerindeki bilgisayarda |
| **Zorunlu sensörler** | **Kamera** · kameranın görüş açısını aydınlatan **ışık** · deniz dibine yüksekliği (irtifa) ölçen sensör (**altimetre, eko sonar, DVL vb.**) · **IMU veya manyetometre** · **GPS veya GNSS** |
| **Zorunlu oto fonksiyonlar** | **Oto İrtifa** (deniz dibinden istenen yükseklikte sabit kalma) ve **Oto Kerteriz** (istenen yöne bakmaya devam etme). Hakem/jüri çalıştığını görmek isteyebilir |
| Boyut | En, boy, yükseklikten hiçbiri **120 cm**'yi geçemez |
| Ağırlık | **En fazla 25 kg** (kablo hariç her parça dahil); daha ağırı yarışamaz |
| Basınç dayanımı | Gövde ve suyla temas eden bütün elektronik **en az 20 m** derinliğe dayanmalı (4.1.1) |
| Keskin kenar | İnsana, canlıya, saha ekipmanına zarar verecek keskin köşe olmayacak (4.1.1) |

Boyut ve ağırlık için **puan verilmez** (4.4); yalnız sınırdır.

---

## 5. Komuta Kontrol Yazılımı — zorunlu bölümler (7.2.3)

Hazır ya da açık kaynak yazılım kullanılabilir (lisansa uyulur, KTR'de kaynak gösterilir),
ama şu bölümler **mutlaka** bulunmalı:

1. **Harita** — yarışma sahası harita üzerinde (internetli veya internetsiz).
2. **Mesafe cetveli** — haritada iki nokta arası **metre** olarak ölçülebilmeli.
3. **Rota noktaları** — koordinat yazarak veya haritaya tıklayarak **en az 3 noktalık** rota.
4. **Görevi Başlat / İptal Et** — otonom görevi başlatan ve **hemen durduran** butonlar.
5. **Canlı telemetri** — aracın anlık konumu, seyir izi, dibe yüksekliği ve yönü **ayrı bir
   pencerede**.
6. **Kamera** — görüntü **ayrı bir alanda**.
7. **Hedef tespit gösterimi** — bulunan obje, bulunduğu andaki görüntü üzerinde **işaretli**
   (örneğin çerçeve içinde); objenin **tahmini yeri haritada farklı bir simgeyle**.

**Görev başlayınca ekranda en az şunlar görünmeli (7.3.1):** irtifa, kerteriz açısı, aracın
hesapladığı anlık konum, seyir izi, kamera görüntüsü.

**Tespit bulunduğunda (7.3.1):** o andaki kamera görüntüsü obje işaretli olarak ayrı alanda;
objenin tahmini yeri haritada farklı simgeyle; **hangi karede bulunduğu yazılı**.

---

## 6. Yarışma süreci — yazılımı bağlayan aşamalar (2.4)

- **2.4.1 Teknik Yeterlilik Formu (TYF):** mekanik, elektronik ve **yazılım** tasarımı. Ön
  eleme buna göre, sonucuna itiraz alınmaz.
- **2.4.2 Kritik Tasarım Raporu (KTR):** en fazla **20 sayfa** (kapak, içindekiler,
  kaynaklar dahil). Sınırı aşan rapor değerlendirilmez. Baraj puanı ve maddi destek buradan.
- **2.4.3.1 Sızdırmazlık, Hareket Kabiliyeti ve Görev Gösterimi Videosu** — **bu aşamayı
  geçen takımlar finale katılmaya hak kazanır.**
  - Video **tek parça ve kesintisiz**, kurgu/hızlandırma/efekt yok, en fazla **5 dakika**.
    Başında takım adı, takım ID'si ve çekim tarihi yazılı levha.
  - **Sızdırmazlık:** araç **elektriği açık** hâlde **en az 2 dakika** tamamen su altında;
    sonra çıkarılıp elektronik bölmeleri kamera önünde açılarak içeride su olmadığı gösterilir.
  - **Hareket kabiliyeti:** ileri-geri, sağa-sola, dalış-yüzeye çıkış, kendi ekseni etrafında
    dönüş. **Oto İrtifa ve Oto Kerteriz'in çalıştığı, kontrol ekranı görüntüsüyle birlikte**
    (bölünmüş ekran kabul).
  - **Görev gösterimi:** KKY'de planlanan **en az 2 waypoint'lik** görevin **otonom** yapılması
    **ve** kameranın bir objeyi **otomatik** tespit edip KKY'de göstermesi.
  - Teslim YouTube "liste dışı" + KYS. Teslimden sonra değişiklik yok. İsterleri eksiksiz
    göstermeyen video **başarısız** sayılır.
- **2.4.4 Alan jürisi:** finalde, ≤30 dk, bir kez. Yalnız prestij ödülleri için.

---

## 7. Bu depoya düşen sonuçlar

Aşağıdakiler yukarıdaki maddelerin doğrudan karşılığıdır.

1. **`uwsim` (auv_sim deposu) yarışma yazılımına hiçbir koşulda import edilmez.** Madde 6 ve
   7.3.2.3 yüzünden: KKY'de simüle veri tespiti maç puanını 0 yapar, tekrarı diskalifiye
   ettirir. Simülatörün kendi kuralı da bunu söylüyor ve her çıktısına `source: sim` etiketi
   koyuyor. Simülatör doğrulama aracıdır, çalıştırma yazılımı değildir.
2. **Otonomi Jetson üzerinde koşar** (madde 7.2.2). Yer istasyonu yalnız görüntüler ve
   başlatır/iptal eder.
3. **Oto İrtifa ve Oto Kerteriz zorunlu** ve video aşamasında gösterilmek zorunda. İrtifa
   için altimetre/eko sonar/DVL, kerteriz için IMU/manyetometre şart.
4. **Görüntü işleme hattı yazılmak zorunda.** Elle işaretleme kabul edilmiyor. Geçen yılın
   deposunda görüntü işleme **yok**; simülatördeki `mission/detection.py` bir vekildir
   (kamera modeli değil, hedefin yerini bilerek çalışır) ve kullanılamaz.
5. **Seyir izi (track) kaydı ve gösterimi zorunlu**, yoksa deneme tümden geçersiz.
6. **Kare giriş bildirimi ve tespit kaydı** +5'er puan; ikisi de KKY tarafında otomatik
   bildirim ve zaman damgası ister. Saatin doğru olması gerekir.
7. **Zaman puanı tamamlayana veriliyor**, yani "yarım görev + hızlı" diye bir strateji yok.
   Önce bütün kalemleri bitirmek, sonra hızlanmak.
8. **Komuta Kontrol Yeterlilik Testi ilk maçtan önce.** KKY'nin yedi bölümü çalışmadan
   maçlara alınmıyoruz. Bu, araç suya girmeden de yapılabilecek bir iş.
