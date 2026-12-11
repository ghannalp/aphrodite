# Stüdyo oturumu — devir notu (2026-12-12)

## ŞU AN (2026-12-12) — ADIM 10 sevme ONAYLI ve DIŞA AKTARILDI
- Kullanıcı `e0ad8a2` taslağını olduğu gibi onayladı. 4 animasyon `app/assets/`'te (manifest 86 animasyon), sözleşme
  **eki-7**, `check_assets.py` EDGES'e `sit_to_pet`/`pet_to_sit`, SIT mikrolarına `head_rub` → TAMAM (130 dikiş).
  Ayrıca `check_assets.py` düzeltmesi: kum kabı tipleri (props.litter) kap paletiyle denetlenmiyor (eski
  `prop_litter_box_<kap paleti>` PNG'leri Adım 7'de silinmişti → 7 sahte hata). Node 42/42. Yarım iş yok.
### Taslak dönemi (aşağısı)
- `main` birleştirildi (yalnız belgeler). `anims_side.js` "Adım 10 — sevme" bölümü (`PET`, `HR`):
  `sit_to_pet` (0,8 sn, 15 fps; sit_idle kare 0 → pet_purr kare 0, birebir) → `pet_purr` (döngü 3,2 sn, 15 fps, 48 kare:
  kafa ele doğru kalkık (head −8, neck −3), gözler yarı kapalı (`eyes` 0,45 → "half" damgası), kulaklar gevşek/geride,
  okşama 1,6 sn'de bir kafa hafif iner-kalkar, mırlama = kare aşırı nefes +0,35 (göğüs/sırt ~1 px, 7,5 Hz), yavaş nefes,
  kuyruk ucu salınır, döngüde bir yavaş göz kırpma) → `pet_to_sit` (tersi). `head_rub` (3,6 sn, 12 fps, mikro sit_idle →
  sit_idle): öne uzanır (spine +7, boyun öne kayar), iki sürtme (kafa çene yukarı −14°, view 0,3 yanak hissi, gözler kapalı).
- Ne tutmadı: tüm gövdeyi ±0,35 px titretmek kare başı 250–340 px değiştiriyordu (kıpırtı/gürültü) → yalnız nefes.
- Ölçü: `python3 local/olcum/pet_olc.py <ad>...` (kare farkı, dikiş, sit_idle kare 0 eşitliği). Dikişler 0 px; x 24–97.
- Önizleme: `local/onizleme/anim-{sit_to_pet,pet_purr,pet_to_sit,head_rub}.gif`, zincir `adim10-sevme-zincir.gif`.
- Testler: `test/anims.test.mjs` IDLE'a `pet: "pet_purr"`, MICRO'ya `head_rub` eklendi; 42/42.
- Onaydan sonra: dışa aktarım + sözleşme eki (yeni adlar), `check_assets.py` EDGES/mikrolar. Önden çizim yapılmadı.


Dal: `claude/studyo-4b9dd0` (çalışma kopyası `/home/cihan/claude-calisma-kopyalari/Aphrodite/studyo-4b9dd0`).
`main`'e birleştirme ve push YOK (yönetici yapar). İletişim yalnız beni başlatan yönetici oturumu
üzerinden (kimlik hesaba göre değişir); kullanıcıya doğrudan soru sorulmaz, rapor yöneticiye verilir.

## ŞU AN (2026-12-11) — mini oyun ONAYLI ve DIŞA AKTARILDI
- **Mini oyun yakın plan çizimleri ONAYLI** (kullanıcı, `cf1c9bd` olduğu gibi: yırtılma şeridi, kova simgesi, kapaklı
  kapta açık tepsi kalır; ana depo KARARLAR `e262e85`). Dışa aktarım: `python3 studio/tools/minigame_anim.py export`
  → `app/assets/minigame/` (16 parça, 30 şerit, 212 KB) + manifest `minigame` bloğu; sözleşme **eki-6**
  (`docs/sprite-format.md`). `check_assets.py` mini oyun bölümü TAMAM; node 42/42.
- Önizlemeler: `local/onizleme/mini-oyun-paletler.png`, `mini-oyun-kareler.png`, `mini-oyun-{mama,su,kum}.gif`.
- **main'e birleştirildi (2026-12-11):** Uygulama oturumu mini oyun kodunu bitirdi, kullanıcı denedi ve hepsini onayladı.
  İki dal `main`'e birleşti (`68c706b`; bu dal `7906938` ile önce; çakışma yok; main'de check_assets TAMAM, node 42/42).
- **Yarım iş:** yok. **Sıradaki:** yeni görevden ÖNCE bu çalışma kopyasında `git merge main` çalıştır; sonra yöneticiden gelen görev.
- **Kurallar hatırlatma:** `check_assets.py` TAMAM + `(cd studio && node --test test)` 42/42 her aktarımda; `studio/local/`
  commit edilmez; push/merge yok; `app/` koduna dokunma; `.claude/launch.json` izlenmeden kalır; 8766 portundaki sunucuyu
  durdurma (benimki 8765).

## Görsel tasarrufu (kullanıcı kuralı, 2026-12-10) — resimler token tüketiminin en büyük sebebi
1. Kullanıcıya gösterilecek resim/GIF dosya olarak üretilir (`local/onizleme/`), yolu yöneticiye bildirilir; o resmi
   ayrıca okuma. Canlı panel açıkken ekran görüntüsü alma.
2. Kendin bakman şartsa: kareleri en fazla 2–3× büyüt, birden çok kareyi tek yan yana şeritte oku, yalnız düzelttiğin
   bölgeyi kırp. Aynı resmi iki kez okuma.
3. Ölçü/karşılaştırma (boyut, piksel farkı, hizalama, IoU) betikle yapılır, sonuç yazı olarak okunur.
4. Her animasyon onaylanıp commit edilince bu dosya güncellenir ve commit edilir; yönetici oturumu kapatıp yeni Stüdyo
   açabilir (biriken resimler sıfırlanır).

## Oturumlar arası dil (kullanıcı kuralı, 2026-12-10)
Yöneticiye giden tüm rapor ve mesajlar **İngilizce** yazılır (token tasarrufu); kullanıcının görmesi gerekeni yönetici
çevirir. Kullanıcıya dönük dosyalar (CLAUDE.md, KARARLAR.md, handoff.md, bu dosya) Türkçe kalır; kod yorumları ve
commit mesajları projenin mevcut biçimini korur.

## ŞU AN (her tur sonunda güncellenir — hesaplar arası devir)
- **Şu anki iş (2026-12-11): ADIM 9 çizimleri**, gruplar A eşyalar → B kaplarla kedi → C kum → D balonlar. Her grup
  sonunda commit + bu dosya + `local/onizleme` + yöneticiye kısa İngilizce rapor, **onay gelmeden sonraki gruba geçme**.
  Kullanıcı kararları (KARARLAR.md 2026-12-11): ihtiyaçlar açlık/susuzluk/enerji/keyif/tuvalet; mama/su/kumu kullanıcı
  karşılar; kedi boş kap / dolu kum başında bekler + balon; tuvalet animasyonu BASİT (kaba gir, çömel, patilerle ört, çık);
  balonlar küçük, nadir, kısa.
- **A (eşyalar) — ŞEKİLLER ONAYLI; paletler `90df97d`.** `studio/tools/props.py`: `prop_food_bowl`, `prop_water_bowl`
  (32×16; empty/half/full; su 2 kare parıltı), `prop_litter_box` (88×26; clean/used). Her durum `back` + `front`
  katmanı. Yönetici isteğiyle paletler kullanıcı seçimi oldu: 7 palet (mercan = varsayılan, hardal, pastel, klasik,
  koyu, lila, ahsap); `app/assets/prop_<ad>_<palet>.png` + ortak `prop_<ad>.json`, manifest `props.palettes`/`default`.
  Hepsi bir arada: `local/onizleme/props-paletler.png`. `check_assets.py` eşyaları da denetler (TAMAM).
- **B (kaplarla kedi) — ONAYLI ve DIŞA AKTARILDI** (çizim `9766e44`/`ba3ad0c`; aktarım: manifest 74 animasyon, `check_assets` 115 dikiş TAMAM). `studio/js/cat/anims_side.js` "Adım 9 B" bölümü:
  `stand_to_eat` / `eat` (döngü 3,2 sn) / `eat_to_stand`, `stand_to_drink` / `drink` (döngü 2 sn, 8 dil vuruşu) /
  `drink_to_stand`, `sit_wait_bowl` (6,7 sn, sit_idle'dan sit_idle'a; kaba bak → izleyiciye dön, "miyav" → kaba bak).
  Kap yeri `BOWL_DX` = 44 (kabın ax'ı = kedi zemin x + 44; eki-4'e yazıldı). Kuyruk yemekte öne dolanır (`tailFront`),
  geçişte kökten uca dalga gibi iner + uçlar hafif kıvrılır (sol kenara değmez — betikle ölçüldü). `parts/face.js`:
  `face.clipGround` (yalnız kap pozlarında) bıyığı zemin altına çizmez; onaylı eski kareler birebir aynı (betikle). Dikişler 0 px (betik), testler 40/40.
  GIF'ler (kap mercan paletinde, arka→kedi→ön): `local/onizleme/b-yeme.gif`, `b-icme.gif`, `b-bos-kap.gif`
  (`local/olcum/bowl_chain.py`). `check_assets.py`: EDGES'e eat/drink geçişleri, SIT mikrolarına `sit_wait_bowl`.
- **Ense tutma — ONAYLI ve DIŞA AKTARILDI** (çizim `335d5d8`, aktarım `9b12ccd`: manifest 76 animasyon,
  `check_assets` 117 dikiş TAMAM; EDGES'e `("scruff_land", "drag_scruff", STAND)` = başı drag_scruff kare 0, sonu
  stand_idle). `drag_scruff` 60 kare = 5 yatma düzeyi (`order` [0,1,2,-1,-2], 9°/düzey) × 12 kare salınma (10 fps),
  `nape` [45,21], `lean` alanı; `scruff_land` 1,5 sn, dx 24. Sözleşme eki-4 "Sürükleme: ense tutma (onaylı)".
  GIF: `local/onizleme/anim-drag_scruff.gif`, `ense-tutma-inis.gif`.
- **C (kum kabı) — ONAYLI ve DIŞA AKTARILDI** (çizim `f00220a`, aktarım `b862195`: manifest 80 animasyon, `check_assets`
  dikişleri TAMAM). `anims_side.js` "Adım 9 C" (`LITTER`): `litter_in` (3,6 sn, dx 69) → `litter_squat` (döngü 2,4 sn) →
  `litter_cover` (4,6 sn) → `litter_out` (3,2 sn, dx 70). Kap çapası = başlangıç zemin x + 69, kumda patiler +13 px.
  `footWalk`/`planX` (dünyada pati planı) burada. GIF: `local/onizleme/kum-kabi-zincir.gif` (`local/olcum/litter_chain.py`).
- **C2 (kapaklı kum kabı + kum kabı paletleri) — ONAYLI ve DIŞA AKTARILDI** (çizim `95ab208`, aktarım `3b47a84`; manifest 82 animasyon + `props.litter`, `check_assets` TAMAM, eski `prop_litter_box_<kap paleti>` yerinde). Yönetici isteği:
  kum kabı 2 tip (açık = mevcut, kapaklı = kapıdan girip kaybolur, kap sallanır, ters yöne çıkar), tip başına basit
  paletler, kap paletlerinden bağımsız. `props.py`: `LITTER_PALETTES` gri/bej/nane, `build_litter(lp)` (açık +
  `prop_litter_hooded` 100×88 ax 44 ay 87; durumlar clean/used/wobble 4 kare 160 ms; hepsi `back`, `front` boş;
  kapı sol uçta, zeminden 73 px), komut `props.py litter` → `local/onizleme/kum-kaplari.png`. `render.js`: `pose.clip`
  ([c, dir] sütunları siler). `anims_side.js` "Adım 9 C2" (`HOOD`, `HIN`, `HOUT`): `litter_hooded_in` (3,4 sn, 41 kare,
  dx 95, kap ax = kare-0 zemin + 92), `litter_hooded_out` (5 sn, 60 kare, dx 130, kanonik kare-0 zemin = aynalı kap
  ax − 33; `HOUT.off` 10 kuyruk sol kenara taşmasın diye; kuyruk `HOOD_TAIL_OUT` −280 + kıvrılma 60). Ölçüm (betik):
  kapı düzlemi ihlali 0, kapı sütununda kedi en çok 71 px (kapı 73), kare kenarına taşma yok (burun sağ sütunda 1 px).
  GIF: `local/onizleme/kapakli-zincir.gif`, `kapakli-zincir-bej.gif` (`local/olcum/hood_chain.py`; ölçüm
  `local/olcum/hood.js`). Sözleşme eki-4 "Kum kabı tipleri ve kum kabı paletleri (C2, ÖNERİLEN)".
  Onaydan sonra: `export()` kum kabını `LITTER_PALETTES` ile yazsın (`prop_litter_box_<gri|bej|nane>`,
  `prop_litter_hooded_*`, manifest `props.litter`), eski `prop_litter_box_<kap paleti>` dosyalarını **SİLME** (yönetici
  2026-12-11: uygulama hâlâ okuyor; yeniler yanına yazılır, eskiler sonra yönetici onayıyla temizlenir), `meta_of` `state_ms`/`door` alanlarını yazsın, `check_assets.py` EDGES:
  `("litter_hooded_in", STAND, None)`, `("litter_hooded_out", None, STAND)`.
- **Hızlı dolum — ONAYLI ve DIŞA AKTARILDI** (çizim `a77d8de`; paletsiz `prop_refill_<tür>.png/.json`, manifest `props.refill`). `props.py` "hızlı dolum" bölümü: `refill_frames(kind)`,
  `build_refill()`, komut `props.py refill` → `local/onizleme/refill-food.gif`, `refill-water.gif`, `refill-litter.gif`,
  `refill-anlar.png`. 19 kare × 83 ms (`RF_PLAN`: beliriş 3, yatma 3, döküm 8 iki sallama, doğrulma 3, kayboluş 2),
  `fill_at` 10. Mama/su 56×56 (ax 28 ay 55, hedef = kap ağzı [28,45]), kum 64×64 (ax 32 ay 63, hedef [32,48]).
  Sürahide su dünyada yatay (iç hacmin en alttaki kısmı, döktükçe azalır). Ölçüm: kenara taşma yok, akış/taneler
  hedefe iniyor, eşya kabın üstünde kalıyor. Sözleşme eki-4 "Hızlı dolum (ÖNERİLEN)". Kapaklı kapta dolum çizimi yok:
  yalnız `used`→`clean` (yönetici onayladı). Onaydan sonra: `export()` `prop_refill_*` yazsın, `meta_of`
  `state_ms`/`fill_at`/`target` alanlarını yazsın.
- **D (balonlar, eki-5) — ONAYLI ve DIŞA AKTARILDI** (öneri `6f4a034`; `app/assets/balloon_*`, manifest `balloons`; `check_assets` balon denetimi ekli). `studio/tools/balloons.py`: 7 balon
  (`angry`, `heart`, `drop`, `food`, `zzz`, `exclaim`, `question`), simgeler elle piksel haritası (`ICONS`), kare 21×20,
  çapa = kuyruk ucu (4,18); intro [0] küçük baloncuk, loop [1,2] (simge 1 px oynar), zzz baloncuksuz 4 kare.
  `HEAD_TOP` = 19 döngünün kulak ucu (kafa ekleminin ±10 sütunu, `app/assets` karelerinden betikle; çakışma 0).
  Komutlar: `balloons.py preview` → `local/onizleme/balonlar.png`, `balonlar.gif`; `balloons.py scene` →
  `balon-sahne.gif` (gerçek kedi kareleriyle); `balloons.py export` (onaydan sonra; manifest `balloons`).
- **Mini oyun çizimleri — İLK ÖNİZLEME SAYFASI, ONAY BEKLİYOR** (`studio/tools/minigame.py`, dışa aktarım yok).
  Tarif: ana depo `docs/fikirler/mini-oyunlar.md` (yakın plan ekran ortasında, arka plan karartılmış). Panel 120×86
  doğal piksel, ekranda 3×; kaplar 3/4 açıdan (seviye görünsün). `minigame.py preview` → `local/onizleme/mini-oyun-sahneler.png`
  (mama/su/kum sahnesi, karartılmış masaüstünde) ve `mini-oyun-parcalar.png` (mama kabı 6 seviye, su kabı 4 seviye + dolu
  çizgisi, sürahi, mama paketi kapalı/açık 5-3-1/5, kum torbası kapalı/açık, kum kabı temiz/topaklı, kürek, topaklı kürek,
  kova kapalı/açık, tanecikler). Eğik paket/sürahinin içi yerçekimiyle en alta toplanır (`gravity_cut`).
  Kullanıcıya sorulacak zevk soruları yöneticide (arka plan, açı, renkler).
- **Sıradaki (sıra yönetici kararı, 2026-12-11):** ense ✅ → C ✅ → C2 ✅ → hızlı dolum ✅ → D balonlar ✅ → **mini oyun çizimleri (önizleme sayfası onay bekliyor)** → **hızlı dolum
  animasyonları** (yalnız eşya, kedi/el yok, 1–2 sn; nötr renkler; eşyanın çapasına bağlı):
  `prop_refill_food` (mama poşeti kabın üstünde belirir, yana yatar, 1–2 sallamayla döker, kaybolur),
  `prop_refill_water` (sürahi/şişe), `prop_refill_litter` (kum torbası) — ad ve sözleşme alanlarını öner → D balonlar
  (eki-5) → **dolum mini oyunu** çizimleri (ayrı, sonraki grup; yönetici spesifikasyon gönderecek). Kullanıcı İKİSİNİ
  de istiyor: hızlı dolum (kendiliğinden kısa animasyon) VE kullanıcının oynadığı mini oyun (yakın plan sahne: mama
  poşetini aç, dök, kabı yerine koy; kum: topakları kürekle çöpe at, yeni kum dök). Mini oyun kararı: yakın plan **ekranın ortasında**, arka plan
  karartılmış (spesifikasyon: ana depo `docs/fikirler/mini-oyunlar.md`).
- (Aşağısı Adım 4 dönemi.)
- **Önceki iş (2026-12-11): DIŞA AKTARIM BİTTİ** (`b9b9e2f`). Onaylı 67 animasyon (yandan 52, önden 15; 2390 kare,
  ~1,1 MB) `app/assets/`'te, manifest **v2** (`variants`: walk → walk_sniff, run → run_hop). Tepsi simgeleri
  (`app/assets/tray_icon.png` 64 px, `tray_icon_22.png`) güncel kafadan yeniden üretildi (`snapIcon` + `tools/tray_icon.py`).
  Sözleşmeye **eki-3** yazıldı (yeni adlar + isteğe bağlı `track` alanı). `metaOf`/`buildSheet` artık `track`'i JSON'a taşır.
- **Denetim:** `python3 studio/tools/check_assets.py` → dosyalar, 112×112, alfa 0/255, ms/ax/ay/dx, manifest, çeşitler ve
  105 geçiş/mikro dikişi (zemin noktası hizalı, piksel piksel) TAMAM. Uygulamanın `load_library`'si (dal
  `claude/uygulama-d8677c`) 67'sini uyarısız yükledi. `tests/test_placeholders.py` v1/v2 manifest kabul eder (3/3), stüdyo 40/40.
- **Yeniden dışa aktarma:** sunucu 8765 (bu çalışma kopyası) → sayfada her model için (`afrodit`, `afrodit_front`)
  `await window.studio.exportAnim(ad)`; serve.py manifesti v1 biçiminde ekler → sonra manifesti v2 olarak yeniden yaz
  (sıra: anims_side, anims_front tanım sırası; variants yukarıdaki) ve `check_assets.py` çalıştır.
- **Çizilmeyenler (manifestte yok):** `sit_idle_b`, `loaf_idle_b`, `stand_watch`, `sit_watch`, `loaf_watch`.
- **Sıradaki:** yönetici raporu; Adım 7 (Uygulama oturumu). Çizim işi yok.
- (Aşağısı önceki turların ayrıntısı.)
- **crouch_wiggle yeniden (kullanıcı: "sadece aşağı-yukarı titriyor"):** `WIG` sabitleri (`T` 2,6 sn, 15 fps,
  2,5 Hz). Kafa+göğüs sabit (`pinChest`: göğüs kökü crouch'taki yerde tutulur, omurga/göğüs açısı telafi eder), sağrı
  4 px kalkar, ileri-geri ±3,2 px + yukarı-aşağı sallanır; omuzdan kuyruk köküne S dalgası (göğüs/boyun ters faz);
  arka patiler sırayla 3 px kalkıp basar; uyluklar ters fazda kayar + uyluk genişliği ±%10 (yana salınım
  yanılsaması); kuyruk alçakta öne kıvrık S, uç ters fazda seğirir. 0,15–1,4 sn güçlenir, 1,9–2,15 sn söner,
  2,15–2,6 sn donuk bekleme (birebir crouch). Ölçü: arka bölge ağırlık merkezi x aralığı 3,2 px, kafa 0,46 px;
  uçlar = crouch, min IoU 0,88, kuyruk ucu min x −2,1 (crouch −3,2). GIF + yakaladı/kaçırdı zincirleri yenilendi.
- **G6a düzeltme (kullanıcı geri bildirimi, vazgeçti/kaçırdı zincirleri):** sağrıdaki çıkıntı arka bacak değil
  **kuyruk kökü** idi: ayakta dik kuyruk için kök 5,5 px yukarıda (`stand.shifts.tail0 = [0, −5,5]`); avlanma
  pozlarında kuyruk aşağı sarkınca (açı 95–120) bu kök sağrı çizgisinin ~6 px üstünde ayrı yumru + arkasında çentik
  bırakıyordu (`local/olcum/kalca.py` sütun üst çizgisi). `lowPose` artık `shifts.tail0 = HUNT_TAIL_ROOT = [0, 2]`
  (kök 7,5 px aşağı, sağrının içinde); LAND/pounce/sonuçlar bunu miras alır, geçişler karıştırır. Sağrı üst çizgisi tek
  eğri. Bütün G6a GIF'leri ve üç zincir yeniden üretildi. Bilinen (eskiden beri): sarkan kuyruk karenin sol kenarına
  değip kesiliyor (x 0 sütununda ≤ 12 px, sağa sarma yok).
- **G6c** (`anims_side.js`, "G6c" bölümü, `TRACK`): yeni ad `loaf_head_track` (sözleşmeye eklenecek). Zaman değil
  YÖN çizelgesi, loop yok, 10 kare × 100 ms, dx 0; `track: {levels:5, step:7, back:5}` üst verisi. Kare = taraf×5 +
  yükseklik: 0–4 imleç önde (kafa ileri, her basamak 7° yukarı), 5–9 imleç arkada (kafa aynalı, omzun üstünden geri,
  aynı yükseklikler). Kare 0 = `loaf_idle` ilk karesi. Uygulama hedefe komşu karelerden 100 ms'de bir basamak yürür;
  taraf değişirken önce yükseklik 0'a iner (0 ↔ 5 geçişi), bitince kare 0'a dönüp loaf_idle'a geçer. Yalnız kafa/boyun/
  kulak/yüz değişir (test: `loaf_head_track_only_moves_head`). Ölçü: min IoU 0,96, x 21–100. Önizleme:
  `local/onizleme/g6c-kafa-izleme.gif`, `anim-loaf_head_track.gif`.
- **G6b ayrıntısı (`6936f66`):**
- **Son commit:** bu dosyayla birlikte "feat(anim): crouch_wiggle yılan gibi popo sallama" (40/40 test yeşil).
- **G6b** (`anims_side.js`, "G6b: koşu" bölümü). Yeni adlar (sözleşmeye eklenecek — yönetici, manifest v2):
  `run` (döngü 10 kare 15 fps, dx 4 → 40 px/0,67 sn ≈ yürümenin 2,5 katı; dörtnal: uzak arka → yakın arka → uzak ön →
  yakın ön, son karede dört pati havada; kuyruk dik yukarı, ucu öne kıvrık; kulaklar biraz geride; `RUN`),
  `run_hop` (run çeşidi, 14 kare: uçuş 5 kareye uzar, gövde 5 px kalkar; ilk kare = run'ın ilk karesi),
  `walk_to_run` (1 sn 15 fps, pencere 2 → 4 px/kare), `run_to_walk` (1,2 sn, 4 → 2).
- **Yöntem:** geçişler `steppedTransition`: pencere DX tablosuyla ilerler, her pati yalnız kendi adım aralığında kalkar;
  ara basış yeri = o andaki gövdeye göre dinlenme yeri + (sonraki kalkışa kadar pencere kayması)/2 → bacak gerilmez.
  Bacak gerilmesi ve kuyruk ucu ölçüsü: `node local/olcum/reach.mjs <ad>...` (omuz/kalça–pati uzaklığı; ayakta 34–38).
- **Ölçü:** uçlar birebir; IoU en düşük run 0,84, run_hop 0,82, walk_to_run 0,85, run_to_walk 0,86; x 3–100 (kenara
  değmiyor). Resim OKUNMADI.
- **Önizleme:** `anim-{run,run_hop,walk_to_run,run_to_walk}.gif`, `run-serit.png`, zincir `g6b-kosu-zincir.gif`
  (walk → walk_to_run → run ×3 → run_hop → run ×2 → run_to_walk → walk).
- **Ne tutmadı + neden:** arkaya yatay kuyruk (açı −150/−132/−122) karenin soluna taşıyordu (kalça x≈30, kuyruk
  kaydırmalarla ~40 px) → kuyruk dik (−110, kıvrım 4/8/12/16/20; x min 5). İlk geçişte eşit aralıklı basışlarla
  run_to_walk'ta arka bacak 47 px'e geriliyordu → basış yeri gövdeye göre hesaplanır, yakın arkaya 3. adım.
- **Yarım kalan:** yok. **Sıradaki:** G6c (loaf'ta yalnız kafa imlece döner, izleme).
- (G6a ayrıntısı, doğrulandı:)
- **G6a** (`js/cat/anims_side.js`, "G6a: avlanma" bölümü). Yeni adlar (sözleşmeye eklenmeli — yönetici):
  `stand_to_stalk` (2,4 sn: fark etme — kafa kalkar, kulaklar öne, donar — sonra alçalır, patiler sırayla),
  `stalk` (döngü, 16 kare 10 fps, dx 1 → 16 px/1,6 sn; gövde 7 px alçak, kafa sırt hizasında sabit, kuyruk alçak, patiler
  1,4–2 px kalkar; `STALK`), `stalk_to_stand` (tersi, vazgeçme), `stalk_to_crouch` (1 sn), `crouch` (döngü 4 sn: hızlı nefes,
  kuyruk ucu seğirir; `CROUCH` 13 px alçak, arka patiler toplanmış), `crouch_wiggle` (mikro 2,4 sn 15 fps: sağrı kalkar
  ve sallanır, arka patiler sırayla basar, kuyruk ucu), `pounce` (1,4 sn 15 fps: yüklenme → itme (arka patiler yerde) →
  uçuş (pencere 36 px ilerler, kare başına ≤ 8) → konma (ön patiler yerde) → `LAND`), `pounce_caught` (3,8 sn: patilerle
  iki kez bastırır, çene yukarıda kalkıp oturur → `sit_idle`; uygulama ardından `sit_tail_swish`), `pounce_missed` (4,2 sn:
  ön patileri kaldırıp altına bakar, şaşkın kafa + kulak, oturur → `sit_idle`; ardından `sit_look_around`/`sit_lick`).
  Sonuçlarda pencere 20 px ilerler (oturuş kompakt; ön patiler yerinde kalır, arka patiler öne toplanır).
- **Yöntem:** atılma ve sonuçlar "dünya" konumunda kurulur, kare pozu = dünya − pencere kayması (`worldAnim`,
  `shiftPose`); yerdeki pati ekranda sabit (test `hunt_chain_connects_and_paws_hold`).
- **Ölçü** (`microolc.py`): uçlar birebir; IoU en düşük: stand_to_stalk 0,82, stalk_to_crouch 0,90, crouch_wiggle 0,94,
  stalk 0,96, sonuçlar 0,83, pounce 0,60 (atılma hızlı, beklenen). Kuyruk ucu eklemi her karede x ≥ 1,6; ön pati uçuşta
  kare sağ kenarına (x 111) değiyor. Resim OKUNMADI (ASCII döküm + eklem konumu ile kuruldu).
- **Önizleme** (`local/onizleme/`): `anim-{stand_to_stalk,stalk,crouch_wiggle,pounce,pounce_caught,pounce_missed}.gif`,
  `pounce-serit.png`; zincirler `g6a-yakaladi-zincir.gif` (stand → sinsi yürüyüş → çömelme → popo sallama → atılma →
  yakaladı → kuyruk sallama → oturma), `g6a-kacirdi-zincir.gif`, `g6a-vazgecti-zincir.gif` (stalk → stand).
- **Ne tutmadı + neden:** konma pozunda kuyruk havada (açı 220) direk gibi dikiliyordu; uçuşta arkaya uzanan kuyruk
  karenin solundan taşıyor ve **taşan çizgi satır sonundan sağ kenara sarıyordu** (x < 0 çizimi bir üst satırın sonuna
  düşüyor) → kuyruk alçak tutuldu (konma 105, uçuş 120). stand_to_stalk 1,8 sn'de IoU 0,76 → 2,4 sn (0,82).
- Yeni hesapta: önce bu dosyayı ve `git log --oneline -5`'i oku; stüdyo sunucusu `.claude/launch.json` "studio" (8765),
  yöneticinin paneli 8766 (durdurma). Zincir GIF aracı (`local/olcum/gif_chain.py`) dx ile ilerletir; `ad@N` uzun döngüyü ilk+son N/2 kareye kısaltır.

## 0. Son iş: köşe (Buda) oturuşu — sit_corner + geçişler, 2. tur (ONAYLANDI `fee3058`, 2026-12-09)

`corner.js` (yeni), `model_front.js` (`sitCorner`, `sitFrontTuck`, `delegate`), `anims_front.js`, `render.js`:
- Ölçü (`poz-b.jpeg`, 1200×1600): kafa genişliği 147 px = 25 kare px → k 0,17; sıfır = göbek ortası x 640, zemin y 1200.
  Kafa merkezi zeminden 66,3 px, ~4° yatık; toplam ~77×77 px. Parçalar (gövde, kalça/uyluk, iki arka bacak tabanları
  izleyiciye dönük, iki ön bacak, kuyruk zeminde önde) `corner.js` başında [x, h] olarak, fotoğraf yönünde.
  Karşılaştırma: `python3 local/olcum/kose_karsilastirma.py <çıktı.png>` (foto | çizim | dış hat fotoğrafta).
- YÖN: çizim fotoğrafın AYNASI → sırt SOL ekran kenarına yaslı, arka bacaklar sağa uzanır. Neden: yandan kareler sağa
  bakar; yandan oturan kedinin sırtı solda → geçiş tutarlı. Sağ kenarda uygulama yatay aynalar (yandan kural).
- `pose.front.corner.out`: 1 Buda oturuşu, 0 toplu önden oturuş (aynı parçalar, nokta sayıları eşit, doğrusal karışım;
  0'da boy `TUCK_VS` 0,74 ile basılır → kafa merkezi zeminden 51 px, yandan oturuşla aynı). Aynasız (tek yanlı poz).
- Yandan→önden: `model.delegate(pose)` — önden animasyonda `pose.front` yoksa kare yandan modelle çizilir
  (`renderFrame` ve `drawHi`).
- Animasyonlar: `sit_corner` (döngü 12 sn, nefes 4 sn, bir göz kırpma; ilk kare `sitCorner`). YENİ: `sit_to_corner`
  (3,6 sn: yandan oturuşta kafa izleyiciye döner → 1,0 sn'de önden toplu oturuşa kesme, kafa ~4 px kayar → arka
  bacaklar yavaşça öne kayar, gövde kenara yaslanır; ilk kare `sit_idle`, son kare `sit_corner` ilk karesi),
  `corner_to_sit` (tersi). Uçlar birebir eşit; test `sit_corner_loop_and_transitions_connect_to_side_sit`. 32/32.
- Önizleme: `local/onizleme/anim-sit_corner.gif`, `anim-sit_to_corner.gif`, `anim-corner_to_sit.gif`,
  `kose-zincir.gif` (sit_idle → sit_to_corner → sit_corner → corner_to_sit → sit_idle), `kose-oturus.png` (tek kare 4×),
  `kose-karsilastirma.png` (poz-b | çizim | dış hat), `kose-gecis-serit.png` (geçişte 7 ara kare).
- 2. tur (kullanıcı: "kolları incelip kalınlaşıyor … biraz daha gölgelendirme"):
  - NEDEN: bacaklar üst/alt kenar noktalarından oluşan bantlardı; geçişte noktalar doğrusal karışıyordu. Bacak dönerken
    (ön sol: toplu oturuşta dik, Buda'da çapraz) ara karelerde bant inceliyordu (ölçü: 5,4 → 4,0 → 7,1 px); iki uçtaki
    kalınlıklar da farklıydı. Döngüde bacak değişmiyor (nefes yalnız gövdeyi büyütür).
  - ÇÖZÜM: bacaklar TÜP (orta çizgi 4 nokta + SABİT yarıçap, iki uçta aynı). Orta çizgi kutupsal karışır (kök gövdeyle
    aynı yoldan; her parçanın boyu ve en kısa açısı karışır), tüp piksel uzayında kurulur → kalınlık her karede aynı.
    Pati ucun ucuna kaymayla bağlı. Buda ucu eski bantlardan hesaplandı (poz/oran aynı). Test `corner.test.mjs`.
  - GÖLGE (poz-b parlaklık haritasından, ışık sol üstten): göğüs en açık → göbek orta ton → kalça/arka bacaklar gölgede;
    gövde yanları koyu (hacim); yana inen ön bacak ile göbek arası kıvrım gölgesi, yana uzanan ön bacağın ve üstteki arka
    bacağın altına düşen gölge (`castShadow`, source-atop); her bacağın ışıktan uzak yanı bir ton koyu hilal; en alt
    ~2 px zemin teması gölgesi. Denendi, tutmadı: ayrı göğüs ışığı (piksele inince hedef gibi daire).

**3. grup ONAYLANDI** (`6891f26`; kullanıcı: "animasyonlar bu şekilde iyi devam edelim").
**2. grup ONAYLANDI** (`2384f82`; kullanıcı: "beğendim devam edebiliriz"). **1. grup ONAYLANDI** (`81a8f7a`;
kullanıcı: "tamam gayet güzel olmuş").

3. grup (`model_front.js`, `anims_front.js`, `render.js`):
- Ölçü (`video-tirmalama.mp4`, 29,93 fps, 441 kare; burun + iki pati `cv2.matchTemplate` ile izlendi): patiler sırayla
  (zıt evre) basar, bir patinin vuruşu ~1,7 sn arayla (sol+sağ ~3,5 sn); pati kalkışı kafa genişliğine (25 px) oranla
  2–4,5 px (bir kısmı perspektif) → 3 px seçildi (2 px 1:1'de zor seçiliyordu). Kafa sabit, gözler yarı kapalı;
  kalkan pati bükülünce alttan yastıkçıklar, basarken açılan parmaklar görünür.
- Tek yanlı pati, aynalı modelde: `model.splitPose(pose)` iki simetrik poz verir (her birinde iki pati de sol / sağ
  patinin durumunda); `renderFrame` sol yarıyı (sütun ≤ round(pose.x)) birinden, sağı ötekinden alır. Kafa ve yüz iki
  çizimde aynı → dikiş yok. Pati alanları: `lift` (px), `spread` (0..1 parmak açılır, pati %9 genişler), `pads`
  (≥0,5: parmak çizgileri yerine `pad` tonlu yastıkçık damgası, overlay).
- Animasyonlar: `knead` (sözleşmedeki mikro, 8 sn: gözler yarıya → sol, sağ, sol, sağ → gözler açılır; loaf_front
  ile başlar/biter). YENİ adlar (sözleşmeye işlenecek): `knead_loop` (döngü 3,4 sn, bir sol + bir sağ vuruş, gözler
  yarı), `front_to_knead` / `knead_to_front` (0,6 sn, gözler yarıya iner / açılır). Uçlar piksel piksel eşit.
- Önizleme: `local/onizleme/anim-knead.gif`, `anim-knead_loop.gif`, `knead-zincir.gif` (loaf_front → front_to_knead →
  knead_loop ×3 → knead_to_front). Testler 30/30.

### Önden 2. grup (onaylı `2384f82`): sleep_front + geçişler

2. grup (`model_front.js` `sleepFront`, `anims_front.js`):
- `sleepFront` poz: Afrodit'in bu pozda fotoğrafı YOK → onaylı loaf_front'tan türetildi: kafa 11 px iner (çene
  patilerin üstünde), patiler ±8,6'ya açılır, omuz kamburu alçalır (`front.top` 0,62: h 18 üstü ölçeklenir; kulaklar
  kamburun 1–2 px üstünde kalsın, siluet kutu olmasın), kafanın alt hattında ince iç çizgi (`front.chinLine`) →
  kafa kollardan ayrışır. Gözler kapalı, breathAmp 2,4. `loafFront.front.top: 1` açıkça yazılı (lerpPose eksik
  sayıyı 0 sayıyordu).
- `sleep_front` döngü 11,4 sn (nefes 3,8 sn), `front_to_sleep_front` 3,4 sn (gözler ağırlaşır → kafa iner),
  `sleep_front_to_front` 3,6 sn (kafa kalkar → kısa esneme → gözler açılır). Uçlar piksel piksel eşit (kontrol edildi).
- Önizleme: `local/onizleme/uyku-onden.png` (yatış | uyku, 5× + 1:1), `anim-sleep_front.gif`,
  `anim-front_to_sleep_front.gif`, `anim-sleep_front_to_front.gif`. Testler 29/29.

### Önden 1. grup (onaylı `81a8f7a`): loaf_front döngü, front_blink, front_slow_blink

**loaf_front statik poz ONAYLANDI** (`b6f5719`; kullanıcı: "bu haliyle güzel olmuş devam edebiliriz").

1. grup (`js/cat/anims_front.js`, testler `test/anims_front.test.mjs`; stüdyoda model "Afrodit (önden)"):
- `loaf_front` döngü 12 sn / 8 fps: nefes 4 sn'de bir (gövde yanları + kafa ~1 px), 5,2 sn'de bir göz kırpma.
  İlk kare = onaylı temel poz birebir.
- `front_blink` (0,6 sn) ve `front_slow_blink` (2,8 sn: yarıya iner, bekler, tam kapanır, kafa 1 px selam, açılır);
  ikisi de döngünün ilk karesiyle başlar/biter.
- Önden poz aynalı (`front.mirror`) → hareketler SİMETRİK olmak zorunda (tek kulak/kafa eğme görünmez).
- Zemin noktası yandan animasyonlarla ortak (`GROUND_POINT` [48,109]) → yandan ↔ önden geçişte pencere kaymaz.
- Önizleme: `local/onizleme/anim-loaf_front.gif`, `anim-front_blink.gif`, `anim-front_slow_blink.gif`
  (şeritler `local/snaps/anim-<ad>.png/.json`; GIF: `python3 local/olcum/gif.py <ad> [tekrar]`).

### loaf_front 4. tur (onaylı)

4. tur (kullanıcı 3. turdan memnun, "çok değiştirme"; kulak/bıyık/pati/gövde biçimi aynı kaldı):
- **Çene/omuz ayrımı yalnız gölgeyle** (`model_front.js`): kafanın alt hattı (`head.outline(1)`) 2,6 px (cream2)
  ve 1,3 px (cream3) aşağı kaydırılıp gövde kırpımı içinde basılıyor; kafa üstüne gelince yanaktan çeneye 1–3 px
  yumuşak hilal kalır. Dış hat değişmedi.
- **Ağız** (`face.js` önden `MUZZLE`): `kmkmk` / `mkmkm` — ω çizgisi en koyu çizgi tonu `k` (blue5 maskede
  kayboluyordu), aradaki pikseller açık yastık `m` → 1:1'de seçiliyor. `tongue` varyantı da aynı tonda.

### 3. tur (temel)

Kullanıcı 2. turu (`8ca8c5f`) beğendi (boyun çözüldü); 3. tur istekleri: simetrik 2–3 bıyık, burun altında okunur
ağız (ω), poz-a'daki gibi katlanık kulak (dik/sivri değil), kutu/kaide yerine yuvarlak gövde + öne uzanan iki ayrı
iri yuvarlak pati (parmak çizgili), hafif zemin gölgesi. Çizilip bakılarak (6 render turu) yapıldı:
- `parts/face.js` (önden): `MUZZLE.closed` = `.NNN.` / `m.N.m` / `q.q.q` / `.q.q.` → burun, kısa dikey çizgi, iki
  yana kıvrılan ω; `m` (mist1) yastık pikseli ağzı açık zeminde ayırır. `WHISKERS` sağ yarı 3 çizgi (aralarında
  ≥1 px boşluk, dışa hafif aşağı yelpaze), piksel piksel aynalanıyor, yanaktan 2–4 px taşar.
- `parts/head.js` (v≥0,5): maske kafa ekseninde; burun köprüsü blue4; iki açık yastık mist1 (±3,0; 4,4; r 3,0).
- `parts/ears.js` (v≥0,75): `frontEar` — dar kapak (iç kenar ±6,2, dış ±13), üstü yuvarlak kubbe (kat yeri, blue2
  açık şerit), ucu dışa-aşağı sarkar ve yanağı ~2 px aşar, altında çentik; alt kenarın altında alına gölge çizgisi.
  Dolgu `addFill` ile katmanı örter (kafa çizgileri kulağın içine sızmaz).
- `model_front.js`: gövde çan biçimi (en geniş ±16,2 h 8; foto ±16,1), alt köşeler ve orta yükseltildi → patiler
  gövdenin önünde/altında okunur, aralarında koyu çentik; gövde dolgusu radyal (dikey bant yok → sütun hissi gitti).
  Ön kol: kısa iç "Λ" çizgisi (uzun yatay üst çizgi raf gibi okunuyordu). `frontPaw`: mist1 kubbe + cream2 üst ışık,
  3 parmak çizgisi, alt kenar mist2 (temas gölgesi). Patiler ±7,4, `pawW` 10,6, `pawH` 7,4.
- Simetri: 4 asimetrik piksel (göz parlaması, satır 77, sütun 49/51/59/61) — bilerek.
- Zemin gölgesi: alfa yalnız 0/255 → siluet içi temas gölgesi (gövde alt bandı, pati altları mist2, pati arası çentik).
- Çıktılar: `local/onizleme/loaf-onden.png`, `loaf-onden-karsilastirma.png` (foto | çizim | üst üste + 4× yüz
  yakın planı, fotoğraftan aynı bölge yanında). Bilinen küçük şeyler: pati başına ~5 dikey koyu çizgi (yan kontur
  + 3 parmak); dirsek–pati arasında içbükey çentik yok (köşe yumuşak çapraz).
- Yan model kontrolü: `sleep_to_curl` orta kareleri (view 0,88–1) temiz; kulak v=0,75'te tek karede biçim değiştirir
  (geçiş göz kapalıyken, hızlı) — kabul. Yan profil (v<0,5) kodu değişmedi.

**Tuzaklar:**
- Yüz damgaları `round(head x)` sütununa ortalı → simetri için `pose.x` = tam sayı + 0,45 (55.45).
- Sayfayı yenileme ve snap ayrı JS çağrılarında (yenilemeden sonra ~1,5 sn bekle); PIL için sistem `python3`.
- `window.studio.state.model='afrodit_front'` yapıp sonra geri al.
- Yinele: `S.snap('front4',[p],4,1)` → `python3 local/olcum/onden_karsilastirma.py local/onizleme/loaf-onden-karsilastirma.png 55.45`;
  `S.snapPreview('loaf-onden', p, 'loaf_front (önden yatış)')`.

## 1. Hedef ve kullanıcı kararları

Afrodit'i (mavi nokta Scottish Fold) 112×112 piksel sanat kukla olarak çizip v1/v2 animasyonlarını üretmek, sonunda
`app/assets/`'e sözleşmeye (`docs/sprite-format.md`, v2 + eki-2) uygun şerit PNG + JSON olarak dışa aktarmak.

**Onaylananlar (dokunma, yalnız istenirse):**
- Adım 3 (yandan kukla) onaylı (`1d0f75d` onay commit'i).
- Ayakta poz: referans yan profilden **ölçülerek** kuruldu (arka bacak ölçülen kontur, dolgun ön yarı, göğüs ölçülen hatta).
- Yan profil kafa (varsayılan bakış yönü: öne, yürürken hafif yere): kafa yüksekliği **0,34 L** (HS 0,88), alın kubbesi
  + yumuşak stop, öne çıkan burun-ağız, yumuşak 4 tonlu maske, kulak kafanın tepesinde öne katlı kapak ve
  **%30 büyük** (`7eeec32`). İzleyiciye dönük yüz (yalnız *_watch / önden model). Gözler **buz mavisi**.
- Uyku grubu beğenildi (sleep, sleep_side, geçişler, twitch, sigh); sleep_curl eki-2'ye göre yeniden yapıldı (`56a18d8`).
- Kullanıcı genel tercihleri: "bol animasyon" (her boşta duruma ≥3–4 mikro, 2 döngü çeşidi); sakin varsayılan
  (nefes 1 px, kuyruk/kulak yavaş/seyrek; uyku nefesi belirgin 2–3 px); geçişler ≥0,8 sn yumuşak; yürürken
  kedi izleyiciye bakmaz.

**Reddedilen / işe yaramayanlar ve nedenleri:**
- **Tahminle düzeltme turları** (ayakta poz 6+ tur): her tur yeni bir kusur. → **Referans fotoğraftan ÖLÇ** (silüet eşik,
  satır profilleri, işaret noktaları, oranlar L'ye göre), sonra kur ve üst üste (IoU) doğrula. Bu yöntem onaylandı.
- "Z kıvrımlı / dinozor" arka bacak (topuk açısı abartılı), şişkin "kaslı" uyluk, kısa kütük bacaklar.
- Öne taşan "yele/guatr" göğüs (dolgun göğüs yayı) → ölçülen boğaz–göğüs hattı + ön kol borusu gövdeye kaydırıldı.
- Kafa 0,45 L "maymun", 0,29 L "küçük" → 0,34 L. Düz alın rampası "darbe almış" → alın kubbesi.
- Kulak kafanın yanında (C iç çizgili) "maymun kulağı" → tepede kapak. Maske "levha" → yumuşak geçiş.
- Amber/bakır göz yanlış → buz mavisi. Eski elips kedi denemesi (`.superpowers/.../afrodit-deneme-2.html`) kullanılmaz.

## 2. Dosya / modül haritası (`studio/`)

| Dosya | Ne |
|---|---|
| `js/geom.js` | matrisler, bezier, `ik2` (iki kemikli IK) |
| `js/rig.js` | kemikler, `worldTransforms` (absRot, scales, shifts) |
| `js/pose.js` | `lerpPose` (eksik sayı = 0!), `sampleAnimation`, eğriler (easeInOut, easeInOutSoft) |
| `js/pixelize.js` | alan ortalaması → palet (`PALETTE.quant`, göz/burun renkleri hariç) → alfa 0/255 → dış çizgi |
| `js/palette.js` | renkler `C`, `DARKER`, `nameOf` |
| `js/lines.js` | iç çizgi katmanı (Bresenham, örtülme, siluet kenarına değmez) |
| `js/draw.js` | `fluffOutline`, `tubeOutline`, degrade yardımcıları |
| `js/render.js` | `renderFrame` (8× çiz → 112 pikselle → overlay) |
| `js/anim.js` | `sampleFrames`, `procFrames`, `GROUND_POINT` [48,109], `mergeDuplicateFrames`, `metaOf` |
| `js/export.js` | `buildSheet`, saf JS PNG kodlayıcı |
| `js/app.js` | stüdyo sayfası + konsol araçları `window.studio.{snapPreview, snapFace, snapAnim, snap, snapSmooth, snapIcon, previewAll, previewFace, exportAnim, exportAll}`; modeller `afrodit` (yandan), `afrodit_front` (önden) |
| `serve.py` | 127.0.0.1; `POST /export/<ad>` → `app/assets` + manifest; `POST /snap/<ad>` → `local/snaps/`, `POST /onizleme/<ad>` → `local/onizleme/` (isteğe bağlı `json` kare süreleri) |
| `js/cat/rig_side.js` | yandan iskelet, `GROUND`=109, `LEG` |
| `js/cat/common.js` | `HS` = 0,88 (kafa ölçeği), `P`, `inBone`, `tone` |
| `js/cat/parts/*.js` | `body` (gövde+boyun tek hat; `body.sy/fat/tuck/front`, `breathAmp`), `chest`, `foreleg` (`legX.f1/f2`, `wristAt`, `foreW`, `foreBack`, `drawPaw`), `hindleg` (ölçülen kontur `CONTOUR`), `paw`, `tail`, `head` (`face.view` 0 profil/1 dönük, `face.flip` ayna), `ears` (`earN/F`, `earLiftN/F`), `face` (elle piksel damgaları) |
| `js/cat/poses_side.js` | `stand`, `sit`, `loaf`, `sleep`, `sleepCurl`, `sleepSide`, `REVIEW`; `withDefaults` (çarpan varsayılanları — ŞART, yoksa geçişte gövde çöker) |
| `js/cat/anims_side.js` | `WALK` (yanal sıralı yürüyüş, dx 2, adım 24), sit_idle, uyku grubu, `turn` (`TURN_K`, `turnKey`, `TURN_KEYS`), `turnTransition`, `earTwitch`, `withAngles` |
| `js/cat/model_side.js` | çizim sırası (pawsOverTail), `headModel` (tepsi simgesi) |
| `js/cat/model_front.js` | ÖNDEN model: kendi rig (root+head), `loafFront` pozu, `frontPaw` |
| `test/*.test.mjs` | `node --test studio/test` (24 yeşil): geom, rig, pose, pixelize, export, anims (walk_dx_matches_stride, transitions_match_endpoints + MICRO eşlemesi, çarpanlar çökmez, geçiş ≥0,8 sn, uyku nefesi) |
| `tools/tray_icon.py` | tepsi simgeleri (64 = `local/snaps/icon-head.png` 2×, 22 = elle harita) |

**`studio/local/` (Git'e girmez):** `onizleme/` (kullanıcıya giden PNG/GIF — panel buradan okur, aynı adla üzerine
yaz), `snaps/` (çalışma görüntüleri), `olcum/` (betikler: `gif.py <ad> [tekrar]`, `gif_chain.py <çıktı> ad...`,
`ust_uste.py`, `kenar.py`, `kafa_karsilastirma.py`, `ref_sil.npy`), `referans-olcumleri.md` (TÜM ölçüler),
`desktop.jpg`, `panel.html`.

**Sunucular:** yönetici **8766**'da `serve.py` çalıştırıyor (kullanıcının canlı paneli `http://127.0.0.1:8766/local/panel.html`)
— **kapatma/yeniden başlatma**. Kendi denemelerin 8765 (`.claude/launch.json` "studio", preview_start). Python:
sistem `python3` (numpy, PIL var); uygulama testleri `/home/cihan/Desktop/claude/projects/Aphrodite/.venv/bin/pytest`.

**Önizleme akışı:** tarayıcıda `location.reload()` → `window.studio.snapAnim('<ad>')` (kareleri `local/snaps/anim-<ad>.png/.json`
yazar) → `python3 studio/local/olcum/gif.py <ad> <tekrar>` → `local/onizleme/anim-<ad>.gif`. Önden model için
`window.studio.state.model='afrodit_front'` yapıp sonra geri al.

## 3. Son durum
- Son iş: `loaf_front` 3. tur (§0). 2. tur (ilk çizim reddedildi: "kafa ayrı, ince boyun belli, oturuyor gibi") poz-a'dan
  ölçülerek yeniden kuruldu (`local/referans-olcumleri.md` "Önden yatış"): çan biçimi alçak gövde, boyun yok, kalça
  tümseği yok, ön kollar yerde; 48×55 → 43×43 px. Ölçü araçları: `local/olcum/onden_ust_uste.py`,
  `local/olcum/onden_karsilastirma.py` (önce `snap('front4', [poz], 4, 1)`). Testler: 24/24 yeşil.
- `app/assets/`'e dışa aktarıldı (`b9b9e2f`, manifest v2, 67 animasyon).

## 4. Yarım iş ve sıradaki adımlar
- `loaf_front` statik onaylı (`b6f5719`), önden 1. grup onaylı (`81a8f7a`), 2. grup onaylı (`2384f82`). 3. grup (knead) onaylı
  (`6891f26`).
- Sıra (yönetici, eki-2; her grup bitince ya da kullanıcının görmesi gereken çizim çıkınca DUR, kısa rapor):
  1. ✅ sleep_curl yeniden (yapıldı). 2. ✅ kulak mikroları (yapıldı, `sit_ear_twitch`).
  3. ✅ önden kukla `loaf_front` statik (onaylı `b6f5719`). ✅ `loaf_front` döngü, `front_blink`, `front_slow_blink`.
  4. ✅ `sleep_front` + `front_to_sleep_front` / `sleep_front_to_front` (onaylı). ✅ `knead` + `knead_loop`,
     `front_to_knead`, `knead_to_front` (onaylı `6891f26`).
     ✅ `sit_corner` + `sit_to_corner` / `corner_to_sit` (onaylı `fee3058`; kullanıcı: "bu oturuşu çok sık yapmasın" →
     sıklık davranış tarafının işi, yönetici Uygulama'ya iletti; çizime dokunulmaz). `loaf_to_front`, `front_to_loaf` sonraya.
     Adım 4 kalan v1 (yönetici 2026-12-09), gruplar: G1 yürüme/ayakta · G2 loaf + uyanma zinciri · G3 gerinme/esneme/yalama
     · G4 mikrolar ve çeşitler · G5 önden loaf geçişleri. Her grup bitince DUR, GIF + kısa rapor.
     ✅ **G1 onaylı** (`db89773`): `stand_idle`, `walk_sniff`, `stand_blink`, `sit_blink`, `stand_to_sit` / `sit_to_stand`.
     **`turn` iki kez reddedildi (2026-12-09):** v1 "kendi ekseninde dönen 3B cisim"; v2 (`94cc36f`, U dönüşü, ortada
     kafa tam önden + gövde ince dikey) "sola dönerken sağa yapıp geri sola yapıyor gibi, ön bacaklar tuhaf".
     **3. tur yöntemi (yönetici):** önce 4–6 ANAHTAR POZ şeridi, kullanıcı onaylamadan GIF/animasyon YOK. Şerit:
     `local/onizleme/turn-anahtar.png` (geçici stüdyo animasyonu `turn_keys`, pozlar `TURN_KEYS` / `turnKey()` —
     `anims_side.js`). K0 ayakta → K1 omzun üstünden geri bakış (kafa `face.flip`, x 64; ONAYLI) → K2 kafa geriye
     (boyun −73°, kafa boyuna bağlı, gövde sağrı çevresinde %66) → K3 aynalı çizim, ön taraf sola dönmüş (boyun −33°,
     göğüs çevresinde %70) → K4 son arka adım (boyun doğal) → K5 aynalı ayakta. K0, K1, K5 onaylı.
     **Kullanıcı (2026-12-09):** ilk şeritte K2 "kafa kopup gidiyor", K3 "kafa vücuttan bağımsız geride", K4 "boyunda
     çıkıntı" → sebep: kafa `headTo` ile elle taşınıyordu (boyundan ayrılıyor, ense ucu açıkta kalıyordu). Ders: kafa
     yalnız BOYUN AÇISIYLA yer değiştirsin (boyun ~11 px; kafa en fazla x≈60'a geri dönebilir), `headTo` kullanma.
     Önden kare yok; kafa yönü tek kez değişir; patiler çaprazlanmaz; K2→K3'te pati x'leri aynı (21/26/52/56).
     ✅ Anahtar şerit onaylandı (`82e9e22`). **3. tur animasyon (2026-12-10, ONAY BEKLİYOR):** `turn` artık
     `TURN_K` tablosundan (her anahtarın t'si + parametreleri) kuruluyor; `turn_keys` silindi. 27/12 sn (28 kare, 12 fps).
     Gövde sayıları her yarıda (aynasız A: K0–K2, aynalı B: K3–K5) tekdüze Hermite eğrisiyle (uçlarda hız 0, aşma yok);
     patiler yalnız kalkıkken yer değiştirir (`TURN_STEPS_A/B`, yerde kayma yok). Kafa yönü t=0,25'te tek kare profil→
     profil (`flip`; önden kare YOK, testli). Ayna geçişi (A→B tek kare) iki **köprü pozuyla** gizlenir (kare 12–13: gövde
     %42–45, kuyruk ortaya alınıp dikleşir [20,25], B köprüsünde kafa x 38'e çekili) → kesimde siluet örtüşmesi 0,52→0,76;
     ardışık karelerin en düşük örtüşmesi 0,63 (kare 15→16, gövde açılırken). K1/K2/K4 karelerinde gövde/kafa onaylı
     anahtarla aynı (test `turn_follows_approved_keys_without_front_frame`; patiler adım ortasında farklı olabilir).
     Önizleme: `local/onizleme/anim-turn.gif`, `turn-zincir.gif` (stand_idle → turn → aynalı stand_idle), `turn-serit.png`.
     Küçük kusur adayları: kare 14'te karın altında küçük beyaz çentik; ayarlanacaksa `TURN_K` köprü satırları.
     ✅ **turn ONAYLANDI** (kullanıcı "Onaylıyorum", `4d634ee`, 2026-12-10). ✅ `stand_to_walk` ONAYLANDI (`c6e2709`). ✅ G2 yapıldı (onay bekliyor).
     Bilinen küçük kusur: aynalı karelerde (K3–K5) sol kenarda bıyık 1–2 sütun kesiliyor (eskiden beri).
     Kaynak-fotoğraflarda dönüş referansı yok (video yatıp tırmalama; Muybridge kedi plakaları yürüme/koşu) → dönüş
     genel kedi hareketinden kuruldu.
     Sırada (yönetici 2026-12-09): `stand_to_walk` (walk ilk karesi stand'den farklı) → G2 → G3 (gerinme, esneme, pati yalama
     mutlaka) → G4 (etrafa bakınma, kuyruk sallama) → G5 (`loaf_to_front`/`front_to_loaf`) → yeni `wall_scratch` (ekran
     kenarında duvara dönük tırnak törpüleme: patiler yukarı uzanır, sırt gerilir, patiler sırayla aşağı tırmalar; giriş/çıkış
     geçişleriyle; kenar tetiklemesi davranış tarafının işi). Her grup bitince DUR, GIF + kısa rapor. Push yok.
  5. Kalan gruplar (her grup bitince önizleme + kısa rapor, onay için DURMA): oturma/loaf çeşitleri (`sit_idle_b`,
     `loaf_idle_b`, `*_look_around`, `*_watch`, `sit_tail_swish`, blink'ler, lick'ler, `sit_yawn`); yürüme/ayakta
     (`walk_sniff`, `stand_idle`, `stand_look_around`, `stand_watch`, `stand_stretch`, `turn`); geçişler ve uyanma zinciri
     (`stand_to_sit`, `sit_to_stand`, `sit_to_loaf`, `loaf_to_sit`, `loaf_to_sleep`, `sleep_to_loaf`, `loaf_stretch`).
     "Bol animasyon": her boşta duruma ≥3–4 mikro + 2 döngü; yeni adları rapora yaz (yönetici sözleşmeye işler).
  6. Hepsi onaylanınca: `app/assets/`'e dışa aktar (`window.studio.exportAll()` modele göre), manifest **v2**
     (`variants`), `tray_icon.png` + `tray_icon_22.png` kopyala, `.venv/bin/pytest tests/test_placeholders.py`, commit.
- Raporda bildirilecek yeni adlar (henüz sözleşmede değilse): `sit_ear_twitch`.

## 5. Tuzaklar ve ölçüler
- **Ölçüler:** `studio/local/referans-olcumleri.md` (ayakta oranlar, arka bacak konturu, ön yarı hattı, kafa/gövde oranları).
- `lerpPose` eksik sayıyı **0** sayar → çarpan alanları (body.sy, breathAmp, thigh, legW, foreW) her pozda tanımlı olmalı
  (`withDefaults`). Test `multipliers_never_collapse_in_transitions` korur.
- Boşta döngünün ilk karesi = temel poz (birebir); `withAngles` sıfır farkı eklemez. Geçiş/mikro uçları buna bağlı (test).
- Yüz damgaları px cinsinden, kafa merkezine göre; `HS` değişirse face.js ofsetleri, bıyıklar, boyun noktaları
  (body.js nokta 3–5), rig `head.x` ve chest.js gölge noktası birlikte ölçeklenmeli.
- 4× snap'te çizim `snaps/*.png`; GIF süreleri 10 ms'ye yuvarlanır → `gif.py` hatayı dağıtır.
- Bash'te `cd ... && ...` sonrası otomatik izin denetimi bazen "aynısını tekrar çalıştır" ister: aynen tekrar et.
- Uygulama tarafı (`app/aphrodite/`, diğer `tests/`) başka oturumun; dokunma. `CLAUDE.md` yol haritasını yönetici günceller.
