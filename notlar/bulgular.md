# Bulgular günlüğü

Deneylerden çıkan ve makalede kullanılabilecek bulgular. Her bulgu, onu destekleyen veri ve grafikle birlikte not edildi. Makaleye geçirirken kendi cümlelerinle yaz.

---

## Tek kavşak (yöntem doğrulama)

### B1. Adaptif kontrol başarısızlık sınırını ileri itiyor (Deney 02)
- Sola dönüş %20 iken başarısızlık sınırı: sabit zamanlı ~600, araç algılamalı ~860, gecikme temelli ~890 araç/saat/yön.
- Veri: `deneyler/02_izgara_tarama/ozet.csv` · Grafik: `sekiller/basarisizlik_haritasi`

### B2. Başarısızlık iki değişkenin birleşimine bağlı (Deney 02)
- Sola dönüş oranı arttıkça sistem daha düşük talepte çöküyor (sınır eğik).
- Araç algılamalı: %5 solda ~1150, %30 solda ~820 araç/saat.
- Sola dönüş yoksa (%0) 1200 araç/saatte bile hiçbir yöntem çökmüyor.

### B3. Başarısızlığın mekanizması: sola dönenlerin sıkışması (Deney 02)
- Başarısız koşuların hepsinde neden "bekleme" (`kosular.csv`, `neden` sütunu).
- Ayrı sola dönüş şeridi olmadığı için sola dönen araç karşı yönde boşluk bulamayınca sol şeridi tıkıyor.

### B4. Ortalama iyi görünürken gizli başarısızlık (Deney 01/04 testleri)
- Araç algılamalı, 1000/400 araç/saat: ortalama gecikme ~22 sn (iyi) ama bazı sola dönen araçlar 3–5 dk bekliyor → başarısız.
- Tek ölçüte (ortalama gecikme) bakmak yanıltıcı; çok ölçütlü kritiklik puanı bunu yakalıyor.

### B5. SUMO'nun hazır TimeLoss değeri çöküşü gizliyor
- Ağa giremeyen araçlar ve girişte bekleme (departDelay) TimeLoss'a dahil değil.
- Örnek: araç algılamalı, talep ×2,5 → TimeLoss 73 sn (eşik altı) ama 198 araç ağa giremedi; gerçek gecikme ~100 sn.
- Bu yüzden ölçüm kodunda girişte bekleme ve giremeyen araçlar gecikmeye eklendi (yöntem bölümünde belirt).

### B6. Bayesçi arama kritik senaryoları ~2 kat verimli buluyor (Deney 03, 20 tekrar — Test 3 ile güncellendi)
- Tek kavşak, 2 değişken, bütçe 100 simülasyon (20 senaryo × 5 seed), her yöntem 20 tekrar.
- Bulunan başarısız senaryo (ort. ± std): Bayesçi 10,95 ± 1,10 · evrimsel 7,70 ± 3,42 · LHS 6,05 ± 1,00 · rastgele 5,55 ± 2,16. Kruskal-Wallis p = 1,6·10⁻⁸.
- Bayesçi–rastgele p = 2,0·10⁻⁷ (anlamlı). Evrimsel–rastgele p = 0,027 (Bonferroni α = 0,0167 ile anlamlı değil). LHS–rastgele p = 0,16 (anlamlı değil).
- İlk başarısızlığa kadar simülasyon: 14,0–27,0; Kruskal-Wallis p = 0,47 → fark yok.
- Sınır doğruluğu: LHS 0,930 · rastgele 0,922 · Bayesçi 0,920 · evrimsel 0,898. Kruskal-Wallis p = 0,037 ama rastgeleye göre hiçbir ikili fark anlamlı değil (en küçük p: evrimsel 0,054). "Her şey güvenli" taban değeri 0,70 (araç algılamalı ızgarasında senaryoların %30'u başarısız); 2 değişkenli uzayda dört yöntem de sınırı iyi haritalıyor.
- Evrimsel arama en tutarsız yöntem (std 3,42): 20 senaryo / 5'erlik nesil = 4 nesil, az.
- 5 tekrarlık ilk sonuçta dört yöntem farkı anlamlı değildi (Kruskal-Wallis p = 0,064); 20 tekrarla anlamlı hâle geldi → tekrar sayısını artırmak gerekliydi.
- Koridorla (B18–B20) karşılaştırma: 2 değişkende de Bayesçi en çok kritik senaryo buluyor, ama sınır doğruluğundaki ödünleşim (LHS > Bayesçi) yalnızca 6 değişkenli uzayda belirgin.
- Veri: `deneyler/03_arama/` · Grafik: `sekiller/arama_butce_egrisi`, `sekiller/arama_noktalari`, `sekiller/arama_olcutler`

### B7. Karşı-olgusal analiz doğrulandı ve duyarlılığı gösteriyor (Deney 04)
- 8 analizin 8'i ızgara haritasıyla uyumlu; bulunan sınır noktaları haritadaki sınır çizgisinin üstüne düşüyor.
- Aynı başarısızlığı düzeltmenin maliyeti değişkene göre çok farklı: 900 araç/saat, %35 sol → talepte %5 azalma yeterli, sola dönüşte %58 azalma gerekiyor.
- Sola dönüş üzerinden düzeltme hep büyük değişiklik istiyor (%55–80).
- Veri: `deneyler/04_karsi_olgusal/` · Grafik: `sekiller/karsi_olgusal`

### B8. Tek kavşakta kaza ve şerit kapanmasının etkisi sınırlı (Deney 05)
- Tek şeritlik kaza (30 dk) ve şerit kapanması kritikliği çok az düşürüyor: kalan tek şerit trafiği taşımaya yetiyor.
- Tam kapanma ≥ 5 dk talepten bağımsız olarak her yöntemi çökertiyor (bekleme eşiği aşılıyor).
- Kazanın asıl etkisi (komşu kavşağa taşma) tek kavşakta ölçülemiyor → çok kavşaklı ağ gerekli.
- Veri: `deneyler/05_olay_testi/` · Grafik: `sekiller/olay_testi`

---

## Koridor (3 kavşak)

### B9. Kaza kuyruğu komşu kavşağa taşıyor (formdaki Şekil 3)
- B çıkışında tam kapanma: kuyruk A–B arasını doldurup A'yı aşıyor. Görsel: `izle.py --ag koridor --olay kaza_tam --talep 800 --sure 900 --ekran`
- Taşma talep × kaza süresine bağlı: 400 araç/saatte ~15 dk, 1200 araç/saatte ~5 dk kaza yetiyor.

### B10. Adaptif kontrol taşmayı önlemiyor
- Üç kontrol yönteminin taşma sınırları neredeyse aynı. Yol fiziksel olarak kapandığında sinyal kontrolünün akıllı olması işe yaramıyor.
- Grafik: `sekiller/koridor_harita_tasma`

### B11. Kavşağı tıkayan sürücüler durumu kötüleştiriyor ve öngörülemez yapıyor
- %30 tıkayan sürücüde taşma daha erken (bazı noktalarda 3–4 dk kazada) ve sınır düzensiz.
- Araç algılamalı, 15 dk kaza: ortalama gecikme 86 → 142 sn.
- Etki doğrusal değil: 800 araç/saat, 10 dk kaza: tıkama %0 / %30 / %100 → gecikme 39 / 42 / 73 sn.
- Tam tıkamada B kavşağı içinde araç durma süresi ~6 dk → ~15 dk (kavşak kilitlenmesi).

### B12. Formdaki başarısızlık tanımı kaza senaryolarında süreye indirgeniyor
- Tam kapanma > ~3 dk olunca bekleme eşiği (2·C = 180 sn) kazaya takılan araçlar yüzünden otomatik aşılıyor; bu kontrolün değil kazanın sonucu.
- Bu yüzden iki tanım birlikte kaydediliyor: tüm araçlar (form) ve dolaylı etki (kaza yolunu kullanmayan araçlar).

### B13. Sıra başı tıkanması (head-of-line blocking)
- 400 araç/saat, 4 dk kaza: tüm araçlara göre başarısız (r = −0,34), dolaylı etkiye göre güvenli (r = 0,82).
- Kaza uzayınca / talep artınca dolaylı etki de başarısız: paylaşımlı şeritte kazanın yoluna gidecek araç ışıkta durunca arkasındaki dönecek araç da kilitleniyor.
- Kazanın ağa yayılmasının ilk adımı; taşmadan önce geliyor.

### B14. Dolaylı etki tanımıyla gerçek bir başarısızlık sınırı ortaya çıkıyor (Deney 06)
- Tüm araçlara göre: 4 dk'dan uzun her tam kapanma her yerde başarısız (sınır yalnızca kaza süresine bağlı).
- Kaza yolunu kullanmayan araçlara göre: sınır hem talebe hem kaza süresine bağlı, eğik.
- Veri: `deneyler/06_koridor_harita/` · Grafik: `sekiller/koridor_harita_kritiklik`, `sekiller/koridor_harita_kritiklik_dolayli`

### B15. Adaptif kontrolün üstünlüğü kaza uzadıkça kayboluyor (Deney 06, dolaylı etki, tıkama 0)
- Hesaplanan değerler (temel eşikler 80/180; "ilk başarısızlıktan önceki en yüksek talep", 100 araç/saat adımlı ızgara): adaptifin üstünlüğü kaza yok %43 · 2 dk %43 · 4 dk %17 · 6 dk %25 · 8 dk ve üstü tanımsız (iki yöntem de en düşük talepte başarısız).
- DÜZELTME: Önceki notta yazan +%47 / +%38 / +%11 değerleri haritadan göz kararı okunmuştu; makalede yukarıdaki hesaplanan değerleri kullan (`deneyler/09_duyarlilik_esik/deney06_sinirlar.csv`).
- Eğilim azalan ama düzgün değil (4 dk → 6 dk'da küçük artış): ızgara adımı 100 araç/saat olduğu için yüzdeler sıçramalı.
- Adaptif kontrol en çok ihtiyaç duyulan anda avantajını yitiriyor.

### B16. Dolaylı başarısızlık taşmadan önce başlıyor (Deney 06)
- 800 araç/saat, araç algılamalı: dolaylı başarısızlık ~4 dk kazada, komşu kavşağa taşma ~7 dk kazada başlıyor.
- Aradaki sürede etkinin kaynağı sıra başı tıkanması (B13'ü sayısal olarak doğruluyor).

### B17. Tıkayan sürücüler en çok adaptif yöntemlere zarar veriyor (Deney 06)
- %30 tıkayan sürücüde adaptif yöntemlerin dolaylı sınırı belirgin şekilde aşağı iniyor (ör. araç algılamalı, 900 araç/saat: ~4 dk → ~3 dk); sabit zamanlıda değişim az.
- Gecikme temelli ve araç algılamalı birbirine yakın; gecikme temelli orta-yüksek talepte, kısa kazalarda biraz daha dayanıklı.

### B18. 6 değişkenli uzayda Bayesçi arama rastgelenin ~2 katı kritik senaryo buluyor (Deney 07)
- Koridor, 6 değişken, bütçe 200 simülasyon (40 senaryo × 5 seed), her yöntem 20 tekrar. Referans kümesinde başarısız oran %30.
- Bulunan başarısız senaryo (ort. ± std): Bayesçi 28,95 ± 5,78 · evrimsel 24,40 ± 6,52 · rastgele 14,95 ± 3,35 · LHS 12,60 ± 1,79.
- Kruskal-Wallis p = 1,5·10⁻¹⁰. Bayesçi–rastgele p = 7,7·10⁻⁷; evrimsel–rastgele p = 4,8·10⁻⁵ (Mann-Whitney U).
- LHS rastgeleden az buluyor (p = 0,018; Bonferroni düzeltmesiyle α = 0,0167 sınırında, kesin anlamlı değil).
- Fark ~60. simülasyondan sonra açılıyor (Bayesçi ilk 10 senaryoyu rastgele seçiyor) → bütçe çok küçükse akıllı yöntemlerin avantajı yok.
- Evrimsel arama tek kavşaktaki deneye göre çok daha tutarlı: bütçe ve nesil sayısı arttı.
- Veri: `deneyler/07_koridor_arama/` · Grafik: `sekiller/arama_koridor_butce`, `sekiller/arama_koridor_olcutler`

### B19. Ödünleşim: Bayesçi çok bulur ama aynı yerde bulur (Deney 07)
- Çeşitlilik (64 bölgeden kaçına dağıldığı): rastgele 11,6 · LHS 10,35 · evrimsel 10,25 · Bayesçi 8,80.
- Bayesçi–rastgele p = 0,004: Bayesçi anlamlı derecede daha az çeşitli. Kruskal-Wallis p = 0,030.
- Bayesçi bir kritik bölge bulunca oraya yoğunlaşıyor; bulduğu senaryolar birbirine benziyor.

### B20. Sınırı haritalamada en iyi LHS (Deney 07)
- Sınır doğruluğu: LHS 0,804 · rastgele 0,775 · evrimsel 0,732 · Bayesçi 0,718. Kruskal-Wallis p = 1,0·10⁻⁵.
- LHS–rastgele p = 0,004 (LHS daha iyi); Bayesçi–rastgele p = 0,008 (Bayesçi daha kötü).
- DİKKAT: "her şey güvenli" diyen boş model 0,70 alır (senaryoların %70'i güvenli). Bayesçinin 0,718'i bu tabana çok yakın; doğruluğu makalede bu taban değerle birlikte ver.

### B21. İlk başarısızlığı bulma hızında fark yok (Deney 07)
- Ortalama 14–23 simülasyon (3–5 senaryo); Kruskal-Wallis p = 0,72.
- Sebep: başarısızlık uzayın %30'unda; bu kadar yaygın başarısızlığı bulmak için akıllı yönteme gerek yok. Nadir başarısızlıkta (ör. %2) bu ölçüt ayırt edici olur.

### Genel sonuç (B18–B21): Arama yöntemi amaca göre seçilmeli
- Çok sayıda kritik senaryo → Bayesçi. Farklı türde zayıflıklar → rastgele / LHS. Sınırı haritalamak → LHS.
- Gelecek çalışma önerisi: önce LHS ile uzayı kapla, sonra Bayesçi ile kritik bölgelere yoğunlaş (karma strateji).
- 2 değişkenli uzayda (Deney 03) farklar küçük ve tutarsızdı; 6 değişkende büyük ve anlamlı → değişken sayısı arttıkça akıllı aramanın değeri artıyor.

### B22. Kaza süresi ve konumu en güvenilir "kurtarıcı" değişkenler (Deney 08)
- Deney 07'nin bulduğu, sınıra yakın ve birbirinden farklı 8 başarısız senaryoda her değişken tek tek güvenli yöne değiştirildi.
- Kaç senaryoyu tek başına düzeltebildi (zaten güvenli uçta olanlar hariç): kaza süresi 8/8 · kaza konumu 6/6 · ana yol talebi 5/7 · sola dönüş 4/6 · tıkayan sürücü 4/7 · yan yol talebi 3/7.
- Veri: `deneyler/08_koridor_karsi_olgusal/` · Grafik: `sekiller/karsi_olgusal_koridor`

### B23. Kaza kavşağa yakınsa talebi azaltmak işe yaramıyor (Deney 08)
- Kazanın kavşağa uzaklığı 23–40 m olan senaryolar (S2, S4, S5): ana/yan yol talebi ve sola dönüş ile düzeltilemiyor; yalnızca kaza süresi ya da kazanın uzaklığı düzeltiyor.
- S2: ana yol talebi aralığın en altında (306 araç/saat) olduğu hâlde başarısız; kaza 31 m → ~102 m'ye uzaklaşırsa ya da süresi 471 → ~306 sn'ye inerse düzeliyor.
- S4: kaza 23 m → ~54 m'ye uzaklaşırsa (aralığın %14'ü) düzeliyor; talep ve sürücü davranışı etkisiz.
- Sonuç: kazanın yeri en az süresi kadar belirleyici. Kavşağa yakın kazada kuyruk için alan kalmıyor, kavşak hemen kilitleniyor.

### B24. Kavşağı tıkayan sürücüler kök neden değil, güçlendirici (Deney 08)
- Tıkayan sürücü oranını sıfıra indirmek 7 senaryonun yalnızca 4'ünü düzeltiyor; S2, S4 ve S6'da (S6'da oran 0,96) işe yaramıyor.
- Sürücü davranışı başarısızlığı derinleştiriyor ama tek başına ortadan kaldıramıyor.

### B25. Sınıra yakın senaryolar çok küçük değişikliklerle tersine dönüyor (Deney 08)
- S1, S3, S7, S8'de en az bir değişkende aralığın %1–2'si kadar değişiklik yeterli (ör. S1: ana yol talebi 857 → 850; S8: 331 → 325).
- Sistem bu bölgede kırılgan: talepteki ya da kaza süresindeki küçük dalgalanmalar sonucu değiştiriyor. Bu senaryoların 5 seed'in çoğunluk kararıyla başarısız sayılıp ortalama kritikliğinin pozitif çıkması da bunu gösteriyor.

---

## Duyarlılık ve sağlamlık analizleri

### B26. Bulgular başarısızlık eşiklerine duyarlı değil (Test 1)
- 9 eşik bileşimi denendi: gecikme 60/80/100 sn × bekleme 135/180/270 sn (1,5·C / 2·C / 3·C). Simülasyon gerekmedi; CSV'lerden yeniden hesaplandı.
- Tek kavşak (Deney 02): adaptifin üstünlüğü 9 bileşimin hepsinde %49–52. Senaryoların yalnızca %0–6'sının kararı değişiyor.
- Koridor (Deney 06, dolaylı etki): "kaza uzadıkça üstünlük kayboluyor" bulgusu her bekleme eşiğinde korunuyor; yalnızca üstünlüğün kaybolduğu kaza süresi eşiğe göre kayıyor: 135 sn → 4 dk'da %0; 180 sn → 4–6 dk'da %17–25, 8 dk'da tanımsız; 270 sn → 6 dk'da %20, 8 dk'da %0. Kararı değişen senaryo %0–8,5.
- Gecikme eşiğini 60/80/100 yapmak hiçbir sonucu değiştirmiyor: başarısızlığa her zaman bekleme (ya da kuyruk) ölçütü karar veriyor. Kritiklik puanı fiilen en kötü durumdaki araca göre belirleniyor (B3, B4 ile tutarlı).
- Veri: `deneyler/09_duyarlilik_esik/` · Grafik: `sekiller/duyarlilik_esik`

### B27. Senaryo başına 5 seed yeterli (Test 2)
- Deney 02 (270 senaryo) ve Deney 06'nın tıkama 0 kısmı (189 senaryo) 15 ek seed ile (toplam 20) çalıştırıldı; 6885 ek simülasyon. Referans: 20 seed'in çoğunluk kararı (koridorda dolaylı etki).
- Kullanılan seed'lerle (1–5) verilen karar referansla örtüşüyor: tek kavşak %98,5 (270'te 4 senaryo farklı), koridor %98,9 (189'da 2 senaryo farklı).
- Kararı değişen senaryoların 20 seed'deki başarısızlık oranı: tek kavşak 0,50 / 0,55 / 0,60 / 0,80; koridor 0,50 / 0,55. Biri (0,80) dışında hepsi sınırın tam üstünde, yani zaten belirsiz senaryolar.
- Rastgele seçilen k seed ile uyum (200 tekrar, ortalama ve %95 aralığı): tek kavşak k=3 %98,2 [96,7–99,6], k=5 %98,5 [97,0–99,6], k=10 %99,3 [98,1–100]; koridor k=3 %97,0 [93,6–98,9], k=5 %97,5 [94,7–99,5], k=10 %98,4 [97,4–99,5].
- 5'ten 10 seed'e çıkmak uyumu yalnızca ~1 puan artırıyor, simülasyon maliyetini ise iki katına çıkarıyor.
- Veri: `deneyler/10_seed_testi/` · Grafik: `sekiller/seed_testi`

### B28. Arama yöntemlerinin sıralaması kontrol yönteminden bağımsız (Test 4)
- Deney 07 aynen gecikme temelli kontrolle tekrarlandı (6 değişken, bütçe 200, 20 tekrar). Referans kümesi aynı 200 senaryo; başarısız oran %29,5 (araç algılamalıda %30,0) → "her şey güvenli" taban değeri 0,705.
- Bulunan başarısız senaryo (gecikme temelli | araç algılamalı): Bayesçi 30,75 | 28,95 · evrimsel 25,05 | 24,40 · rastgele 14,75 | 14,95 · LHS 12,65 | 12,60. Sıralama aynı. Kruskal-Wallis p = 7,1·10⁻¹².
- Rastgeleye göre (gecikme temelli): Bayesçi p = 6,4·10⁻⁸, evrimsel p = 2,0·10⁻⁵ (anlamlı); LHS p = 0,049 (Bonferroni α = 0,0167 ile anlamlı değil, araç algılamalıda da öyleydi).
- Çeşitlilik: rastgele 11,35 · evrimsel 10,40 · LHS 10,35 · Bayesçi 8,40. Bayesçi–rastgele p = 5,9·10⁻⁴ → Bayesçinin daha az çeşitli olduğu bulgusu (B19) korunuyor.
- Sınır doğruluğu: LHS 0,804 · rastgele 0,776 · evrimsel 0,740 · Bayesçi 0,698. Bayesçi–rastgele p = 2,9·10⁻⁴ (Bayesçi daha kötü; korunuyor). LHS–rastgele p = 0,025: LHS yine en iyi, ama bu sefer Bonferroni eşiğinin üstünde (araç algılamalıda p = 0,004 idi) → LHS'nin rastgeleden üstünlüğü daha zayıf bir bulgu.
- İlk başarısızlık: fark yok (Kruskal-Wallis p = 0,99).
- Sonuç: B18–B21'deki bulguların tamamı gecikme temelli kontrolde de geçerli; yalnızca "LHS sınırı rastgeleden daha iyi haritalar" kısmı ikinci kontrolde istatistiksel olarak zayıflıyor.
- Veri: `deneyler/07_koridor_arama_gecikme/` · Grafik: `sekiller/arama_koridor_butce_gecikme`, `sekiller/arama_koridor_olcutler_gecikme`

---

## Yöntemle ilgili kararlar (yöntem bölümü için)
- Kritiklik puanı: r = min(1 − d/80, 1 − q/L, 1 − w/180); seed'lerin ≥ %50'si başarısızsa senaryo başarısız.
- Rastgele (Poisson) araç gelişi; sürücü kusurluluğu sigma = 0,5.
- Işınlanma (teleport) kapalı: kilitlenme gerçekten ölçülüyor.
- Kaza ve şerit kapanması: duran "engel" araçlarıyla modellendi.
- Kontrol dosyaları ağdan otomatik üretiliyor (`kontrol_uret.py`), elle yazılanlarla birebir aynı.
- Kısıt: Sabit zamanlı kontrolde kavşaklar arası koordinasyon (yeşil dalga) yok, offset = 0. Deney olarak test edilmedi; sabit zamanlı yöntem yalnızca referans olduğu için makalede kısıt olarak belirtilecek.
- İstatistik: yöntemler arası fark Kruskal-Wallis, rastgeleye göre fark Mann-Whitney U (çift yönlü). Her ölçütte 3 karşılaştırma olduğu için Bonferroni düzeltmesiyle α = 0,05 / 3 ≈ 0,0167 kullanılabilir.
- Deney 07 arama uzayı aralıkları, rastgele senaryonun başarısız olma olasılığı ~%25–30 olacak şekilde seçildi (referans kümesinde %30).
