# Fikir: Avlanma animasyonu (kullanıcının isteği, 2026-12-08)

Durum: **kaydedildi, çizimler bitince kullanıcıyla tartışılacak**. Adım 12 (imleçle oyun) ile birleşir.
Aşağıdaki metin kullanıcının sözleridir, olduğu gibi.

---

Masaüstü kedime bir AVLANMA animasyonu eklemek istiyorum. Sadece bu özelliği ekle, başka bir şeyi değiştirme.

ÖNEMLİ – ÇALIŞMA ŞEKLİ
- Mevcut yürüme ve koşma animasyonlarını bozma. Aynı çizim stilini ve aynı yöntemi kullan.

AV HEDEFİ
- Av: ekrandaki fare imleci.
- Başlama: imleç kedinin yakınında (yaklaşık 300 piksel) 2 saniye kıpırdamadan durursa kedi ava başlar.
- Sıçrama başlamadan önce imleç hızla uzaklaşırsa kedi vazgeçer ve normal davranışına döner. Sıçrama başladıysa yarıda kesilmez.
- Kedi imleç hangi taraftaysa o yöne baksın (sağ/sol).

HAREKET SIRASI (gerçek kedi referansı)
Her aşama ayrı bir durum olsun ki sonra tek tek düzeltebileyim. Süreler yaklaşık değerler.

1. Fark etme (~0.5 sn): Kedi durur. Kulaklar dikilip öne döner, kafa hedefe çevrilir, kuyruğun ucu seğirmeye başlar.
2. Sinsice yaklaşma (hedefe yaklaşana kadar): Normal yürüyüşten yaklaşık 2 kat yavaş. Gövde alçak, karın yere yakın, omuz kemikleri sırttan yukarı çıkık. Kafa alçak ve ileri uzanmış, yürürken kafa yukarı aşağı oynamaz. Arada kısa donmalar olur.
3. Çömelme (~0.5–1 sn): Karın yere yapışık, dört pati gövdenin altında toplanmış, arka taraf hafif havada. Kuyruk yerde uzanmış, ucu seğiriyor. Gözler ve kulaklar hedefte.
4. Popo sallama (~0.6–1 sn): Kedi ağırlığını iki arka bacağı arasında hızla sağa sola aktarır, kalça 3–5 kez sallanır. KAFA TAMAMEN SABİT kalır, hedefe kilitli. Son sallanmadan sonra çok kısa bir donma olur (0.1–0.2 sn), bu sıçramanın habercisi.
5. Sıçrama (~0.3–0.5 sn): Arka bacaklar bir anda açılır, gövde en uzun hâline gelir (uzama). Ön patiler öne uzanır, pençeler açık. Yüksek değil, alçak ve hızlı bir yay çizer.
6. İniş (~0.3 sn): Ön patiler hedefin üstüne kapanır, gövde kısa bir an sıkışır (basılma), kafa aşağı iner.
7. Sonuç:
   - Yakaladıysa: patileriyle 1 saniye bastırır, sonra gururla oturup kuyruğunu sallar.
   - Kaçırdıysa: kısa bir şaşkınlıkla etrafına bakar, oturup kendini yalar, sonra normal davranışına döner.

REFERANSLAR (vücudun uzayıp kısalmasını görmek için; bu fotoğraflar kamu malı)
- https://www.nga.gov/artworks/220470-plate-number-716-cat-walking-change-galloping
- https://www.nga.gov/collection/art-object-page.220472.html

KOŞUL: Uyurken ve mama/su tüketirken yapmasın; yalnızca gezme (yürüme) ve oturma pozisyonundayken çalışsın.
