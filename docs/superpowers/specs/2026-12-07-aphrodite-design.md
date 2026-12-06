# Aphrodite — Tasarım Belgesi

Tarih: 2026-12-07 · Durum: kullanıcı onayı bekliyor

## 1. Ne ve neden

Kullanıcının eski kedisi **Afrodit**'in, masaüstünde kendi kendine yaşayan küçük bir piksel sanat hâli.
Kedi ekranın alt kenarında dolaşır, uyur, mama yer, su içer, gerinir, patisini yalar, bazen imleçle oynar,
bazen dönüp kullanıcıyı izler.

- **Neden:** Eğlence, Afrodit'in anısı ve GitHub'da herkese açık bir vitrin projesi. Ticari amaç yok.
- **Kim yapar:** Kullanıcı + Claude. Bütçe yok (her şey ücretsiz), tarih sınırı yok.
- **Başarı:** Kullanıcı ekranına baktığında "bu Afrodit" der ve kedi **canlı** hissettirir: hiç donup kalmaz,
  kendi iradesi varmış gibi davranır.

## 2. Afrodit'in karakteri ve görünüşü

Kullanıcının anlattığı karakter: yeri gelince hareketli ve oyuncu, yeri gelince uyuşuk; oyun oynamayı, koşmayı,
zıplamayı sever; hep kullanıcıyla birlikte uyurdu; sadık; rahatına düşkün.

Fotoğraflardan (kaynak: `kaynak-fotograflar/afrodit/`, Git'e girmez) görünüş:
- **Scottish Fold:** öne katlanmış küçük kulaklar, çok yuvarlak kafa, kısa boyun, tıknaz gövde.
- **Renk (colorpoint):** krem / açık bej gövde; mavi-gri yüz maskesi, kulaklar, patiler ve kuyruk;
  kuyruk ucu ve kulaklar en koyu.
- **Gözler:** iri, yuvarlak, bakır/amber.
- **Kuyruk:** kalın ve kabarık, uca doğru koyulaşan.

Kural: Reels'te görülen benzer projeye bakılmaz, ondan kopyalanmaz. Benzer bir his serbest.

## 3. Hedefler, hedef olmayanlar, istenmeyenler

**Hedefler**
- Afrodit'e benzeyen, detaylı piksel sanat kedi (gövde yüksekliği ~96 piksel).
- Ekranda **küçük**: kedi ~100 ekran pikseli boyunda (1920×1080 ekranda). Piksel sanat bozulmasın diye
  çizim ekrana **1:1** (tam sayı ölçek) basılır.
- **Sürekli canlılık:** her durumda en az bir hareket sürer (nefes, kuyruk ucu, kulak kıpırtısı, göz kırpma).
- **Kendi iradesi:** davranışlar ihtiyaçlardan ve ruh hâlinden doğar; geçişler doğal sırayla olur
  (uyanınca önce yatarken gerinir, esner, patisini yalar, sonra kalkar). Süreler uzun ve değişkendir.
- İki görünüm: **yandan** (yürüme, koşma, zıplama, uyuma vb.; sağa/sola ayna) ve **önden**
  (kullanıcıya dönüp oturur ve izler; 2D ama derinlik hissi veren bir poz).
- Tıklamalar kedinin arkasındaki pencerelere geçer; yalnızca kedinin kendi gövdesi tıklanabilir.
- Hafif: boşta işlemci kullanımı %2'nin altında.
- **Sakin varsayılan (kullanıcı kararı, 2026-12-07):** Uygulama kullanıcı çalışırken hep açık durur, dikkat
  dağıtmamalı. Zamanın büyük kısmı (≥ %85) uyku, loaf ve oturma gibi sakin durumlarda geçer; canlılık küçük ve
  yumuşak hareketlerle verilir (nefes, yavaş göz kırpma, kuyruk ucu). Yürüme kısa ve seyrek; koşma/zıplama/oyun
  gibi hareketli anlar **nadir** (ortalama saatte en fazla bir kez) ve kısa sürer, ardından uzun dinlenme gelir.
- **Bağımsız çalışma (kullanıcı kararı, 2026-12-07):** Uygulama **internete ve yapay zekâya bağlı değildir**;
  tüm davranış yerel kuralla çalışır, ağ bağlantısı açmaz, dışarıya veri göndermez.

**Hedef olmayanlar (ilk sürümde yok)**
- Pencerelerin üstünde yürümek (Wayland pencere konumlarını vermiyor).
- Birden çok monitör (yalnızca ana ekran).
- Ses, ayarlar penceresi, istatistik/oyunlaştırma.
- Windows/Mac desteğinin test edilmesi (kod taşınabilir yazılır ama yalnızca Ubuntu'da denenir).

**İstenmeyenler (çalışsa bile başarısızlık sayılır)**
- Kedinin bir pozda donup kalması.
- Hareketler arasında ani, "fala" gibi hızlı geçişler.
- Diken diken tüyler, oval yapıştırılmış patiler: "kodla çizilmiş" görünüm.
- Kullanıcının işini bölen davranış (tıklamaları engelleme, sürekli imlecin önüne geçme).
- Bilgisayarı yoran ya da donduran bir uygulama.

## 4. Kısıtlar

- **Bilgisayar:** Ubuntu 22.04.5, GNOME 42.9, **Wayland** oturumu, 1920×1080, ölçek 1.0, dock solda (30 px ikon),
  NVIDIA GTX 1650 Ti. Xorg oturumu da mevcut ama kullanıcı Wayland'de.
- **Wayland sınırları:** Uygulama XWayland üzerinden çalışır (`QT_QPA_PLATFORM=xcb`). Böylece şeffaf, her zaman
  üstte, tıklama geçiren pencere mümkün olur. İmleç konumu yalnızca XWayland pencerelerinin (Chrome, VS Code vb.)
  üstündeyken bilinir; Dosyalar, Terminal gibi yerel Wayland pencerelerinde bilinmez. Kullanıcı kararı:
  sorun değil, imleçle oyun zaten ara sıra olacak.
- **Boşta kalma süresi:** GNOME'un `org.gnome.Mutter.IdleMonitor` arayüzü bu bilgisayarda çalışıyor (denendi).
- **Kurulum ön koşulu:** Qt 6.5+ XWayland'de `libxcb-cursor0` sistem paketini ister (kurulu değil, `sudo apt` gerekir).
  PySide6 kurulu değil (pip ile proje sanal ortamına kurulur).
- **Gizlilik:** Afrodit'in gerçek fotoğrafları ve Reels ekran görüntüleri depoya **girmez** (`.gitignore`).
  Depoda yalnızca bizim çizdiğimiz sanat ve kod olur.
- **Bellek kuralı (genel):** Proje klasöründe büyük gereksiz klasör tutulmaz; şüpheli sunucular bellek sınırıyla denenir.

## 5. Yöntem seçimi (Approaches)

### 5a. Uygulama altyapısı
| Seçenek | Artı | Eksi |
|---|---|---|
| **A) Python + PySide6 (Qt), XWayland üzerinden** ✅ | Taşınabilir, kolay hata ayıklama, hata masaüstünü dondurmaz | Wayland'de imleç her yerde görünmez |
| B) GNOME Shell eklentisi | İmleç her yerde, tam entegrasyon | Yalnızca GNOME, sürümler arası kırılır, hata masaüstünü dondurabilir |
| C) Electron / Godot | Zengin araçlar | Wayland'de A ile aynı sınırlar, çok daha ağır |

Kullanıcı **A**'yı seçti.

### 5b. Görünüm tarzı
Gerçek fotoğraf kesiti, yumuşak vektör çizim ve piksel sanat karşılaştırıldı. Kullanıcı **detaylı piksel sanat**ı
seçti (detay 96, boyut "küçük" ~100 px).

### 5c. Çizim ve animasyon yöntemi
| Seçenek | Sonuç |
|---|---|
| Elipslerden kod ile çizim (ilk denemeler) | Hareket akıcı ama "blob", diken tüy, oval pati. Kullanıcı memnun kalmadı. |
| Her kareyi elle piksel piksel çizmek | Yüzlerce kare; gerçekçi değil |
| Yapay zekâ ile kare üretmek | Kareler tutarsız; kullanıcı "kendimiz yapalım" dedi |
| **Kukla (cut-out) yöntemi** ✅ | Detaylı çizilmiş parçalar eklemlerden oynatılır; kalite + akıcılık |

Kullanıcı yöntemi Claude'a bıraktı; seçilen **kukla yöntemi**.

## 6. Kararlaştırılan tasarım

### 6.1 Çizim stüdyosu (tarayıcıda, `studio/`)
- Afrodit'in parçaları ayrı ayrı ve detaylı çizilir: kafa (yandan + önden), katlanık kulaklar, gövde, göğüs yelesi,
  ön/arka bacaklar (üst + alt + **parmaklı pati**), kuyruk (birkaç parça), göz/ağız durumları (açık, kırpık, kapalı, esneme, dil).
- Çizim ilkeleri (kullanıcı geri bildirimi):
  - Tüy **diken diken değil**: yumuşak tutamlar, kenarda hafif düzensiz siluet, içte tonlama ve dither ile verilir.
  - Patiler: parmak ayrımı, yuvarlak ama oval değil; oturunca/yürürken şekli değişir.
  - Afrodit'e benzerlik: yuvarlak kafa, katlanık kulak, colorpoint geçişi, bakır gözler.
- Parçalar eklemlerle bir iskelete bağlanır; pozlar eklem açılarıyla tanımlanır; ara kareler hesaplanır.
- Son görüntü 1:1 piksele indirilir: sınırlı palet, koyu dış çizgi, yarı saydamlık yok.
- Stüdyo her parçayı/pozu **büyük** ve **gerçek boyutta (1:1)** yan yana gösterir, sahte masaüstü (kullanıcının
  ekran görüntüsü) üzerinde de oynatır. Kullanıcı geri bildirimiyle döngü kurulur.
- Stüdyo bittiğinde her animasyonu **hazır kare dizisi** (PNG sprite sheet + JSON: kare süreleri, ayak/zemin noktası,
  tıklanabilir alan) olarak `app/assets/` altına dışa aktarır.

### 6.2 Animasyon listesi
Yandan (sağa bakan çizilir, sola ayna):
- Yürüme, koşma, zıplama (aşağı-yukarı), dönme
- Oturma (boşta), oturur hâlde kuyruk oynatma / kulak kıpırtısı / esneme
- Yatma (loaf) ve yan yatma; uyuma (nefes alıp veren döngü), uykuda kulak/pati seğirmesi
- Geçişler: oturmak ↔ ayakta, yatmak ↔ oturmak, uykuya dalma, uyanma
- Uyanırken: yatarken gerinme, esneme; ayakta gerinme (öne uzanma)
- Pati yalama (oturarak ve **yatarak**), yüz yıkama
- Mama yeme, su içme (kaba eğilmiş)
- İmleçle oyun: pusuya yatma, popo sallama, atılma/zıplama, pati savurma
- Sürüklenirken sarkma, bırakılınca konma
- Sevilince (tıklanınca) mırlama: gözler kısılır, kafa sürtme

Önden:
- Oturup kullanıcıyı izleme (göz kırpma, kafa eğme, yavaş göz kırpma "kedi sevgisi")
- Önden esneme

### 6.3 Davranış beyni (`app/`)
- **İhtiyaçlar** zamanla değişir: enerji (uyku), açlık, susuzluk, oyun isteği, ilgi isteği.
- **Durum makinesi:** her davranışın izinli giriş/çıkış geçişleri vardır (örn. uyku → uyanma → yatarken gerinme →
  oturma → kalkma). Bir durumdan diğerine geçerken gerekirse geçiş animasyonu araya girer; ani atlama yoktur.
- **Seçim:** ihtiyaçlar + ruh hâli + rastgelelik (ağırlıklı). Süreler uzun ve değişken (uyku dakikalarca sürer).
- **Mikro hareketler:** her durumda nefes; rastgele aralıklarla göz kırpma, kulak, kuyruk ucu.
- **Kişilik ayarları** (sabit, koda gömülü): **sakin varsayılan** (bkz. 3. bölüm): çoğu zaman uyuşuk; enerji
  patlaması (koşma, zıplama, oyun) nadir ve kısa.
- **Kullanıcıyla birlikte uyuma:** bilgisayar uzun süre boşta kalınca (IdleMonitor) Afrodit de uykuya gider;
  kullanıcı geri dönünce yavaşça uyanır.
- **İmleç:** yalnızca kedi uyumuyor/yemiyor/izlemiyor ve "oyun isteği" yüksekken, imleç yakındaysa bazen oynar,
  bazen umursamaz. İmleç bilinmiyorsa bu davranış hiç tetiklenmez.
- **İzleme:** ilgi isteği yüksekken önden oturup kullanıcıya bakar.

### 6.4 Masaüstü uygulaması (`app/`, Python 3.10 + PySide6)
- **Kedi boyunda (112×112)** şeffaf, çerçevesiz, her zaman üstte, görev çubuğunda görünmeyen, **odak almayan**
  pencere; kedi hareket ettikçe pencere taşınır. Tıklama bölgesi yalnızca kedinin şekli. Kapların her biri de
  kendi küçük penceresinde. (Ekran boyunda pencere denendi ve elendi, bkz. 7. madde.)
- Kedi ekranın **alt kenarında** yaşar (yatay hareket). Zıplama dikey hareket ekler ama zemine döner.
- **Mama ve su kabı:** sağ alt köşede küçük piksel kaplar (Claude önerisi; kullanıcı sürükleyerek yerini değiştirebilir,
  yer hatırlanır). Kaplar zamanla boşalır, tıklayınca dolar (Claude önerisi).
- Etkileşimler: kediye tıklama = sevme; sürükle-bırak = taşıma.
- Sistem tepsisi (tray) menüsü: göster/gizle, uyut/uyandır, çıkış, "oturum açılınca başlat".
- Tek dosyalık kayıt (`~/.config/aphrodite/state.json`): kap konumu, ihtiyaçların son hâli.

### 6.5 Depo ve paylaşım
- Herkese açık GitHub deposu; kod lisansı MIT; sanat lisansı (öneri) CC BY 4.0.
- README: Afrodit'in hikâyesi, ekran kaydı (GIF), kurulum, Wayland notu.
- Proje kuralları dosyası `CLAUDE.md` + yol haritası (`[ ]` / `[~]` / `[x]` biçimi, `/takip` paneli bunu okur).

## 7. Kontrolden sonra netleşenler (Claude'un kararları, kullanıcı itiraz edebilir)

1. **Çizimi kim yapar:** Parçaları Claude **kod ile** çizer, ama elips değil: kavisli hatlar (bezier yollar),
   tüy tutamı şekilleri, tonlama ve dither. Kullanıcı çizmez, stüdyoda bakıp geri bildirim verir.
   "Bitti" ölçüsü: kullanıcının stüdyoda onayı. Projenin en büyük riski budur; bu yüzden ilk iş olarak yapılır.
2. **Önce dar bir dilim:** İlk sürüm (v1) = yürüme, oturma, yatma, uyku (nefes), göz kırpma, uyanma zinciri
   (yatarken gerinme → esneme → kalkma), ayakta gerinme, pati yalama (oturarak + yatarak). Kalan animasyonlar
   (koşma, zıplama, mama/su, imleçle oyun, sürükleme, sevme, önden izleme) sonraki adımlarda eklenir.
3. **Boyutlar:** Kare tuvali ~112×112 piksel; ayakta kedi ~96–100 piksel boyunda; ekrana 1:1 basılır.
4. **Önden görünüm:** Yandan kuklayı paylaşmaz; kendi parçalarıyla (önden kafa, önden gövde, ön patiler) ayrı,
   küçük bir kukla. Yalnızca birkaç animasyon (izleme, yavaş göz kırpma, esneme).
5. **Ara kareler:** Tamamen kukladan üretilir; her kare ayrı ayrı piksele indirilir (döndürülmüş bulanık piksel
   olmaz, çünkü indirme son adımdır). Elle düzeltme yok.
6. **Uygulama stüdyodan bağımsız:** Önce kare dizisi + JSON biçimi tanımlanır; uygulama geçici yer tutucu karelerle
   geliştirilebilir.
7. **Tıklama alanı:** Pencerenin tıklama bölgesi (X Shape **input** şekli, `app/aphrodite/xshape.py`) kedinin o anki
   karesinin şekline göre güncellenir; Qt'nin `setMask`'i tek başına yetmez (yalnızca görünüm şeklini ayarlar).
   2026-12-07 denemesi: ekran boyunda pencerede, kedinin üstüne bir kez tıklanınca GNOME 42 tıklamaları bir daha
   alttaki pencerelere vermiyordu → pencere kedi boyunda yapıldı ve sorun kalmadı. Pencere odak da almaz
   (`WindowDoesNotAcceptFocus`), yoksa klavye kediye gider.
   Zemin ekranın alt kenarıdır; sol kenar sınırı dock'un sağıdır (dock genişliği ekrandan okunur).
8. **Takip paneli:** `/takip` kullanıcının mevcut aracıdır; `CLAUDE.md` yol haritası `[ ]` / `[~]` / `[x]` biçiminde tutulur.
9. **Testler:** Davranış beyni (ihtiyaçlar, geçiş kuralları) için otomatik testler (pytest); işlemci kullanımı elle ölçülür.

## 8. Kurucuya bırakılanlar
- Klasör yapısının ayrıntısı, kare hızları (12–15 fps civarı), palet renklerinin son değerleri.
- İhtiyaç sayılarının ve olasılıkların ince ayarı (kullanıcı denemeleriyle düzeltilir).
- Kare dizilerinin dosya biçimi ayrıntısı.
- Stüdyonun iç yapısı (tek HTML + JS dosyaları yeterli; derleme aracı gerekmez).
