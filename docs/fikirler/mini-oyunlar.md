# Mini oyunlar: mama, su, kum (taslak — 2026-12-11)

Kullanıcı fikri: tepsiden "Mama koy / Su koy / Kum temizle" seçilince kap kendiliğinden dolmasın,
kullanıcı küçük bir yakın plan sahnede kendisi yapsın. Kedi bu sırada sahnenin yanında bekleyebilir
(merakla bakar, mamada miyavlar).

## Ortak
- Kabın yakın planı ekranın ortasında (ya da kabın üstünde) küçük bir pencerede açılır (~360×260, piksel sanat, 3× büyütülmüş).
- Süre kısa: 10–20 sn. Esc / dışarı tıklama = vazgeç (hiçbir şey değişmez).
- Hareketler fareyle: sürükle, basılı tut, bırak. Yazı en az; ipuçları küçük ikonlarla.
- Bitince sahne kapanır, kap masaüstünde yerinde, yeni seviyesiyle.

## Mama
1. Kap yakınlaşır. **Kap tamamen boş değilse** doldurulamaz ("önce bitsin" ipucu) — kullanıcı kararı.
2. Raf: açık, bitmemiş paket varsa o gelir (kalan miktarı görünür); yoksa yeni paket — kullanıcı köşesinden yırtar / makasla keser.
3. Paketi kabın üstüne sürükle, basılı tutup eğ → mama tanecikleri dökülür, kap seviyesi dolar. Bir paket = 5 kap.
4. Kap dolunca (ya da kullanıcı bırakınca) kabı yerine sürükle → sahne kapanır.

## Su
- Sürahi/şişe ile aynı akış (paket yok, sınırsız): eğ, dök, dolunca bırak. Taşma olmasın, dolu çizgide durur.

## Kum
1. Kum kabı yakınlaşır; içinde topaklar (son temizlikten beri kaç tuvalet yapıldıysa o kadar).
2. Kürekle topağı al → kenardaki çöp kovasına götür (kürek eler, temiz kum geri düşer).
3. Kum seviyesi azaldıysa: açık kum paketi varsa o, yoksa yenisi açılır, dökülür. Bir paket = (öneri) 4 doldurma.

## Kim yapar
- Stüdyo (çizim): yakın plan kaplar (seviyeli), paketler (kapalı/açık/kalan miktar), sürahi, kürek, topaklar, çöp kovası, dökülme tanecikleri.
- Uygulama (kod): sahne penceresi, sürükle/eğ fiziği (basit), paket envanteri (kayıt dosyasında), seviyeler.

## Açık sorular (kullanıcıya)
- KARAR (2026-12-11): yakın plan EKRANIN ORTASINDA, arka plan karartılmış (önizleme B); ileride değişebilir.
- KARAR (2026-12-11): iki seçenek de olacak — "hızlı doldur" (1–2 sn otomatik animasyon) ve mini oyun.
- KARAR (2026-12-11): arka plan krem duvar + ahşap zemin, 3/4 üst açı; yakın plan kaplar seçili kap/kum rengini kullanır; paket yalnız yırtılır (makas yok).
