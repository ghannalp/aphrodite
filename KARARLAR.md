# Kararlar günlüğü — Aphrodite

Her satır: `- YYYY-AA-GG · Konu: karar — neden` ya da `DENENDİ, TUTMADI — neden`. Oturum başında okunur.
Eski kararlar `CLAUDE.md` içindeki "Oturum notları"nda.

- 2026-12-08 · Skill'ler: grill-me, web-design-guidelines, antislop-ui, unslop projeye bağlandı (kütüphane `~/Desktop/claude/my_skills`, denetim temiz) — tasarım ve arayüz işlerinde yardım için. Bağlantılar `.git/info/exclude` ile Git dışında; ana klasör + studyo + uygulama kopyalarında var.
- 2026-12-08 · Efor: Stüdyo xhigh → high, Uygulama → medium — limit tasarrufu; çizimde işe yarayan fotoğraftan ölçmek, derin akıl yürütme değil. Çizim kalitesi düşerse Stüdyo yeniden yükseltilir.
- 2026-12-08 · loaf_front (önden yatış): kullanıcı onayladı (Stüdyo `b6f5719`) — katlanık kulaklar olduğu gibi, çene/omuz yalnızca gölgeyle, ω ağız belirgin. Çok değiştirmeden küçük rötuş tercih edildi.
- 2026-12-08 · Önden animasyonlar 1. grup (loaf_front döngüsü, front_blink, front_slow_blink): kullanıcı onayladı (Stüdyo `81a8f7a`).
- 2026-12-08 · Önden 2. grup (sleep_front pozu, döngü, dalma/uyanma geçişleri): kullanıcı onayladı (Stüdyo `2384f82`).
- 2026-12-08 · knead (yoğurma) + geçişler: kullanıcı onayladı (Stüdyo `6891f26`), hareket inceliği olduğu gibi kaldı. Kullanıcının bir avlanma animasyonu fikri var; çizimlerden sonraki tartışmada ele alınacak (Adım 12 imleçle oyunla ilişkili).
- 2026-12-08 · Avlanma fikri: kullanıcının tam metni `docs/fikirler/avlanma.md`'ye kaydedildi; çizimler bitince tartışılıp Adım 12 ile birleştirilecek.
- 2026-12-08 · sit_corner: kullanıcı genel hâlden memnun; yalnızca kolların incelip kalınlaşması düzeltilecek ve gölgelendirme artırılacak. Yöneticinin önerdiği kafa/bacak/yaslanma değişiklikleri istenmedi.
- 2026-12-09 · sit_corner (köşe/Buda oturuşu) 2. tur onaylandı (Stüdyo `fee3058`). Kullanıcı: bu oturuşu **çok sık yapmasın** → Adım 7'de davranış beyninde sit_corner'a düşük seçim ağırlığı (nadir) verilecek.
- 2026-12-09 · Yandan 1. grup (stand_idle, walk_sniff, blink'ler, stand_to_sit/sit_to_stand, Stüdyo `db89773`): onaylandı. **turn TUTMADI:** "3B cismi kendi ekseninde döndürmek gibi" → yeniden yapılacak. stand_to_walk geçişi eklenecek.
- 2026-12-09 · Kalan v1'in hepsi isteniyor: gerinme, esneme, pati yalama, etrafa bakınma, kuyruk sallama, loaf_to_front/front_to_loaf.
- 2026-12-09 · YENİ: ekran kenarına (sağ/sol) gelince kenara tırnak törpüleme + patileri yukarı uzatıp sırt germe (wall_scratch). Çizim Stüdyo'da; kenar tetiklemesi Adım 7'de Uygulama'ya.
- 2026-12-09 · turn 2. tur (`94cc36f`) DENENDİ, TUTMADI — önden geçiş karesi yüzünden sağ-sol yalpalama, ön bacaklar tuhaf. Bundan sonra önce anahtar poz şeridi onaylatılır, sonra animasyon; önden kare kullanılmaz (U/C kıvrımlı dönüş).
- 2026-12-10 · turn anahtar poz şeridi (6 poz, U/C kıvrımlı, Stüdyo `82e9e22`) onaylandı — 3. resimde kopuk kafa, 4. resimde geride kalan kafa, 5. resimde boyun çıkıntısı düzeltildi. Sıradaki: bu pozlardan animasyon.
- 2026-12-10 · turn (yandan dönüş) 3. tur animasyonu: kullanıcı onayladı (Stüdyo `4d634ee`) — onaylı anahtar şeritten, önden kare yok. Sıradaki: stand_to_walk.
- 2026-12-10 · stand_to_walk (ayaktan yürümeye geçiş): kullanıcı onayladı (Stüdyo `c6e2709`). Sıradaki: G2 (loaf + uyanma zinciri) → G3 gerinme/esneme/yalama → G4 mikrolar → G5 önden loaf geçişleri → wall_scratch.
- 2026-12-10 · Token / görseller: resimler bağlamda kalıp her mesajda yeniden okunduğu için en büyük maliyet (Stüdyo oturumlarında 141–259 resim). Kurallar: (1) kullanıcıya gösterilen resim dosya olarak gönderilir, Claude ayrıca okumaz; canlı panel varken ekran görüntüsü alınmaz. (2) Claude bakmak zorundaysa küçük (kareler 2–3×), tek yan yana şerit ya da yalnız ilgili bölge kırpılarak bakar. (3) Ölçü/karşılaştırma betikle yapılır, sonucu yazı olarak okunur. (4) Her animasyon onayı + commit'ten sonra Stüdyo `/handoff` ile kapanır, yeni oturum açılır — kalite kaybı yok, onayı kullanıcı verir.
- 2026-12-10 · G2 (loaf_idle, loaf_blink, sit_to_loaf/loaf_to_sit, loaf_to_sleep, sleep_to_loaf): kullanıcı onayladı (Stüdyo `809a5dd`).
- 2026-12-10 · Stüdyo token düzeni: her iş (animasyon/grup) sonunda devir dosyasını (`studio/HANDOFF.md`) güncelleyip commit eder; bağlam büyüyünce yönetici eskisini bırakıp yeni Stüdyo oturumu açar. Görsel tasarrufu kuralları `studio/HANDOFF.md` başında.
- 2026-12-10 · G3 (sit_yawn, sit_lick, loaf_lick, stand_stretch, loaf_stretch): kullanıcı onayladı (Stüdyo `8e8cc3f`). Sıradaki G4.
- 2026-12-10 · Avlanma tetiklenmesi: uyku ve mama/su dışında her an; imleç yakında (~300 px) ve hareketsizse başlar (eski "saatte ≤ 1" sınırı avlanmaya uygulanmaz). Tartışma sürüyor (yatıştan kalkış, bekleme süresi).
- 2026-12-10 · Avlanmada yakalama: pati imlece temas ederse yakalandı sayılır (imleç kedinin altına çekilmez).
- 2026-12-10 · Sakin varsayılan oranı: dinlenme ≥ %85 → ~%70 (kullanıcı isteği). Yeni hareket fikirleri (yürümeden koşmaya, hayali fare kovalama, zıplama, hızlanıp yavaşlama) TARTIŞILIYOR — henüz iş yok.
- 2026-12-10 · G4 (etrafa bakınma, kuyruk sallama): ONAYLANDI (`7324c9d`) — sıradaki G5 (loaf_to_front/front_to_loaf).
- 2026-12-10 · Avlanma, yatarken: imleç yakında ve hareketsizse başını çevirip izler. Kalkıp avlanma olasılığı enerjiye eşit: enerji %40 ve üstündeyse olasılık enerji yüzdesi kadar (%100 → kesin, %80 → %80), %40'ın altında %0. Ayakta ya da otururken doğrudan avlanır — kedinin kendi iradesi ve canlılık hissi için.
- 2026-12-10 · Durum paneli (fikir, ileride): masaüstünde açılan küçük, şık bir panel; açlık, enerji vb. gerçeğe yakın değerler. Ayrıntı: `docs/fikirler/durum-paneli.md`.
- 2026-12-10 · Avlar arası bekleme: SABİT BEKLEME YOK (10–15 dk fazla bulundu; kullanıcı bazen 3–4 dk aralıksız oynamak istiyor). Sınırı enerji koyar: her av/oyun hareketi gerçekçi ölçüde biraz enerji harcar (değerleri yönetici/Uygulama ayarlar). İmleç uzaklaşırsa (ör. ekranın ortası) kendi hâline döner; yeniden avlanması için imlecin yine ~300 px içine gelip durması gerekir.
- 2026-12-10 · %70 dinlenme tanımı: uyku, loaf, oturma, yalanma, gerinme = dinlenme; yürüme, koşma, av, oyun = hareketli. ONAYLANDI.
- 2026-12-10 · G6 av + oyun ortak çizim grubu: ONAYLANDI — koşma, hayali fare kovalama ve avlanma aynı pozları paylaşır (sinme, popo sallama, atılma, konma, koşu döngüsü, zıplama). Sıra: G5 düzeltmesi → wall_scratch → G6.
- 2026-12-10 · G5 önden yatış zinciri: TUTMADI — yatarken yerinde dönmek kötü göründü. Yeni yol: ayağa kalkar, döner, önden yatar (front_to_loaf tersi). Stüdyo'ya düzelttirildi.
- 2026-12-10 · Koşma / hayali fare sıklığı: uyanıkken saatte 1–2 kez, her biri 5–15 sn. ONAYLANDI.
- 2026-12-10 · Ayakta/otururken av ve enerji: enerji %40'ın altındaysa avlanmaz, yalnız izler. ONAYLANDI.
- 2026-12-10 · G5 2. tur (kalk → dön → önden yat): ONAYLANDI (`55ef0ee`). Sıradaki wall_scratch, sonra G6.
- 2026-12-10 · crouch_wiggle (popo sallama): TUTMADI — yalnız yukarı-aşağı titriyor. Yeni: baş gömük ve sabit, kalça yüksek, arka patiler sırayla basar, omurgada S dalgası, kuyruk ucu ters fazda kıvrılır, sonra donma. Stüdyo yeniden yapıyor.
- 2026-12-10 · wall_scratch (`ce2c0ac`), G6a av (`505414e` + kalça `60c5a97`), G6b koşu (`6936f66`), G6c loaf baş takibi (`606ec5b`): kullanıcı "gayet güzel" dedi — ONAYLANDI. crouch_wiggle yılan gibi (`23e92cf`): ONAYLANDI ("çok iyi olmuş"). v1 çizimleri bitti → sıradaki manifest v2 dışa aktarımı (`app/assets/`), yeni Stüdyo oturumunda.
- 2026-12-11 · Manifest v2 dışa aktarımı bitti (Stüdyo `b9b9e2f`): 67 animasyon `app/assets/`, sözleşme eki-3. v1 çizim aşaması (Adım 4) tamam.
- 2026-12-11 · Durum paneli: göstergeler açlık, susuzluk, enerji, keyif, tuvalet; tepsideki kedi simgesinden açılan şeffaf, animasyonlu panel. Mama/su/kum yalnızca kullanıcı karşılar; ekranda kum kabı olur. Kapalıyken zaman işler (zahmetliyse durabilir). Ayrıntı: `docs/fikirler/durum-paneli.md`.
- 2026-12-11 · Çizilmeyen 5 anim (sit_idle_b, loaf_idle_b, stand/sit/loaf_watch): yönetici atlamayı önerdi, kullanıcı cevabı bekleniyor.
- 2026-12-11 · İhtiyaç sırası: her ihtiyaç hafif/orta/acil; birden fazla acilse tuvalet > su > mama > uyku (enerji < %10 ise olduğu yerde uyur). Kap boş / kum doluysa kabın başında bekler + balon, sonra vazgeçip uzanır; doldurulunca hemen gider. ONAYLANDI.
- 2026-12-11 · Kapalıyken zaman işler; ihtiyaçlar "acil"de durur, daha kötüye gitmez (Afrodit hastalanmaz). ONAYLANDI.
- 2026-12-11 · Balonlar: küçük piksel simgeler (sinir: kum dolu; kalp: 1–2 oyun/yakalama/sevme; su damlası; mama; uykuda z; ünlem: imleci fark etti; soru: av kaçtı). Nadir ve kısa. ONAYLANDI.
- 2026-12-11 · Panel ek bilgileri: şu an ne yapıyor, bugünkü av (yakaladı/kaçırdı), birlikte geçen gün, keyfe göre küçük Afrodit yüzü. Hepsi ONAYLANDI.
- 2026-12-11 · Tuvalet animasyonu basit: kum kabına çıkar, oturur, sonra patileriyle kumu örter, iner.
- 2026-12-11 · Çizilmeyen 5 anim (sit_idle_b, loaf_idle_b, stand/sit/loaf_watch) ATLANDI (yönetici önerisi, kullanıcı itiraz etmedi; gerekirse sonra).
- 2026-12-11 · Paralel çalışma: Stüdyo → Adım 9 çizimleri (kaplar, yeme, içme, tuvalet, boş kap başında bekleme, balonlar); Uygulama → Adım 7 (gerçek kareler + davranış kuralları + 5 ihtiyaçlı model). Panel ve kapların uygulamaya bağlanması sonra.
