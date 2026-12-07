# Aphrodite — Uygulama Planı (tüm adımlar)

> **Ajanlar için:** Bu plan adım adım uygulanır. Her adımın başında "Kim yapar" satırı, işin hangi oturuma /
> alt ajana, hangi model ve efor düzeyinde gideceğini söyler. Alt ajan sonucu her zaman yönetici (ana oturum)
> tarafından doğrulanır. Adım içi görevler `- [ ]` ile işaretlenir; ilerleme ayrıca `CLAUDE.md` Yol Haritası'na işlenir.

**Hedef:** Afrodit'i masaüstünde, ekranın alt kenarında kendi kendine yaşayan, ~100 piksel boyunda detaylı piksel
sanat bir kedi olarak yapmak (Ubuntu, Wayland + XWayland).

**Mimari:** İki bağımsız parça, aralarında tek bir sözleşme var:
1. **Stüdyo** (`studio/`, tarayıcıda, saf JS): Afrodit'i kukla parçalarıyla çizer, eklemlerden oynatır, her kareyi
   1:1 piksele indirir, animasyonları **kare dizisi (PNG) + JSON** olarak `app/assets/`'e yazar.
2. **Uygulama** (`app/`, Python + PySide6): kare dizilerini oynatır; davranış beyni ne zaman neyi oynatacağına karar verir.
Sözleşme (`docs/sprite-format.md`, Adım 1) önce yazılır; böylece uygulama yer tutucu karelerle, stüdyo ondan
bağımsız ilerleyebilir.

**Teknoloji:** Python 3.10, PySide6-Essentials 6.8.x (Qt Widgets + QtDBus), pytest · Stüdyo: tek HTML + ES modülleri,
Canvas 2D, derleme aracı yok, saf mantık testleri `node --test` (Node 26 kurulu) · Dışa aktarım için küçük Python
sunucusu (yalnızca standart kütüphane).

**Tasarım belgesi:** `docs/superpowers/specs/2026-12-07-aphrodite-design.md` (bu planı uygulayan herkes onu da okur).

## Genel kısıtlar

- Platform: Ubuntu 22.04.5, GNOME 42.9, Wayland; uygulama XWayland ile çalışır: `QT_QPA_PLATFORM=xcb`.
- Ekran 1920×1080, ölçek 1.0; dock solda. Sol sınır = `QScreen.availableGeometry().left()`; zemin = ekranın alt kenarı.
- Kare tuvali **112×112**; ayakta kedi **~96–100 px** boyunda; ekrana **1:1** basılır (ölçekleme yok).
- Piksel kuralları: sınırlı palet, koyu dış çizgi, **yarı saydamlık yok** (alfa yalnızca 0 veya 255).
- Kare hızı: 12–15 fps civarı; uygulamanın çizim zamanlayıcısı yalnızca kare değişince yeniden çizer.
- Boşta işlemci kullanımı **< %2**.
- **Sakin varsayılan:** simülasyonda zamanın **≥ %85**'i `sleep`/`loaf`/`sit` (ve geçişleri hariç boşta döngüleri);
  yürüme toplamı ≤ %10; hareketli anlar (Adım 11–12: koşma, zıplama, imleçle oyun) ortalama **saatte ≤ 1**.
- **Çevrimdışı:** uygulama ağ kullanmaz; `app/aphrodite/` içinde `socket`, `urllib`, `http`, `requests`, `ssl`
  içe aktarılmaz (test: `test_no_network_imports`). Stüdyo yalnızca `127.0.0.1`'e bağlanır.
- Kedi hiçbir durumda donmaz: her durumda en az bir hareket (nefes, kuyruk ucu, kulak, göz kırpma) sürer.
- Durumlar arası ani atlama yok: geçiş animasyonu araya girer.
- Gizlilik: `kaynak-fotograflar/` ve `.superpowers/` Git'e **girmez**.
- Kod lisansı MIT, sanat (`app/assets/`, `studio/` çizimleri) CC BY 4.0.
- `sudo` gerektiren her komut kullanıcıya açıklanır ve kullanıcı onayıyla çalıştırılır.
- Önizleme/sunucu başlatmadan önce proje klasöründe büyük gereksiz klasör yok mu bakılır (genel bellek kuralı).

## Riskli noktalar (testlerle sabitlenir)

1. **Tıklama geçirme yanlış giderse** kullanıcı masaüstünü kullanamaz → pencere **kedi boyunda** (ekran boyunda
   değil; GNOME 42 sorunu, tasarım belgesi 7. madde), odak almaz, tıklama şekli `xshape.set_input_region` ile
   kedinin o anki karesinden ayarlanır; şekil boşsa (kare boş) pencere hiç tıklama almaz. Test: `test_mask_from_frame_empty_frame_is_empty`.
2. **Eksik ya da bozuk kare dosyası** → uygulama çökmez, o animasyonu atlar ve günlüğe yazar; en az `sit_idle`
   yoksa yer tutucuya düşer. Test: `test_load_library_skips_broken_sheet`.
3. **Geçiş yolu olmayan iki durum** → beyin asla ani atlama yapmaz; graf bağlı olmalı. Test:
   `test_every_state_reachable_from_every_state`.
4. **Bozuk/eski `state.json`** → varsayılanlarla açılır, dosyayı yedekleyip üstüne yazar. Test:
   `test_load_state_corrupt_file_returns_defaults`.
5. **Ekran çözünürlüğü/dock değişirse ya da kedi ekran dışında kalırsa** → konum her açılışta ve ekran değişince
   `[sol_sınır, sağ_kenar - kare_genişliği]` aralığına sıkıştırılır. Test: `test_clamp_x_after_screen_shrinks`.

---

## Kim neyi yapar (özet)

| Adım | Kim yapar | Model / efor |
|---|---|---|
| 0 Hazırlık | Ana oturum (+ kullanıcı `sudo apt`) | — |
| 1 Kare sözleşmesi + yer tutucular | Ana oturum | — |
| 2 Stüdyo altyapısı | Ayrı oturum "Stüdyo" | Opus / high |
| 3 Yandan kukla (çizim) | Aynı "Stüdyo" oturumu | Opus / high |
| 4 v1 animasyonları | Aynı "Stüdyo" oturumu | Opus / high |
| 5 Uygulama iskeleti | Ayrı oturum "Uygulama" (2–4 ile **paralel**) | Sonnet / medium |
| 6 Davranış beyni | Aynı "Uygulama" oturumu | Sonnet / high |
| 7 Birleştirme (v1) | Ana oturum + `uygulayici` (Sonnet) + `denetci` (Haiku, CPU ölçümü) | — |
| 8 GitHub'da yayın | Ana oturum (kullanıcı onayıyla) | — |
| 9 Mama ve su | "Stüdyo" (çizim, Opus) + `uygulayici` (Sonnet) | |
| 10 Sevme ve sürükleme | aynı düzen | |
| 11 Enerji + ek yandan hareketler | aynı düzen | |
| 12 İmleçle oyun | aynı düzen | |
| 13 Önden görünüm | "Stüdyo" (Opus / high) + `uygulayici` | |
| 14 Kapanış | Ana oturum | — |

Proje alt ajanları (`.claude/agents/`, Adım 0'da yazılır):
- `kesifci` — Haiku, salt-okur arama.
- `uygulayici` — Sonnet, tek küçük işi kodlar + `pytest` çalıştırır, commit atmaz.
- `denetci` — Haiku, kontrol: testleri çalıştırır, CPU/bellek ölçer, `.gitignore` sızıntısı arar, rapor döner.

Stüdyo çizimi alt ajana **verilmez**: kullanıcı geri bildirim döngüsü gerektiği için ayrı, uzun soluklu bir
oturumda (Opus) yapılır.

---

## Adım 0. Hazırlık

**Kim yapar:** Ana oturum. Kullanıcı tek bir `sudo apt` komutu çalıştırır.

**Dosyalar:** `.gitignore`, `CLAUDE.md`, `LICENSE` (MIT), `LICENSE-ART.md` (CC BY 4.0 notu),
`.claude/agents/{kesifci,uygulayici,denetci}.md`, `app/requirements.txt`, `app/requirements-dev.txt`,
`tools/smoke_window.py`.

- [ ] `git init`, dal adı `main`. `.gitignore`: `kaynak-fotograflar/`, `.superpowers/`, `.venv/`, `__pycache__/`,
      `*.pyc`, `.pytest_cache/`, `handoff.md` (kullanıcı aksini demedikçe).
- [ ] `CLAUDE.md`: privatecut biçiminde (proje nedir, kullanıcı hakkında, güvenlik, ortam, teknik kararlar,
      **Yol Haritası** `[ ]/[~]/[x]` — bu plandaki 15 adım, oturum notları).
- [ ] Alt ajan dosyaları (yukarıdaki üç ajan).
- [ ] Kullanıcıdan onay alıp çalıştırması istenir:
      `sudo apt install python3.10-venv libxcb-cursor0`
      (venv: projeye özel Python kutusu; libxcb-cursor0: Qt'nin XWayland'de açılması için gereken küçük kütüphane).
- [ ] `python3 -m venv .venv` ve `.venv/bin/pip install -r app/requirements-dev.txt`
      (`requirements.txt`: `PySide6-Essentials==6.8.*`; `-dev`: `-r requirements.txt` + `pytest`).
- [x] **Pencere denemesi** `tools/smoke_window.py`: 112×112 şeffaf, çerçevesiz, her zaman üstte, odak almayan,
      görev çubuğunda görünmeyen pencere; tıklama şekli `app/aphrodite/xshape.py` ile (ShapeInput).
      Çalıştır: `QT_QPA_PLATFORM=xcb .venv/bin/python tools/smoke_window.py`.
      Beklenen: kare görünür, karenin dışına tıklayınca alttaki pencere tıklanır, kareyi tıklayınca konsola
      "tık" yazar, Esc ile kapanır. Kullanıcıyla birlikte denenir.
- [ ] Commit: `chore: proje iskeleti, kurallar, pencere denemesi`.

**Bitti ölçüsü:** pencere denemesi kullanıcının ekranında tıklama geçiriyor; Yol Haritası takip panelinde görünüyor.

---

## Adım 1. Kare sözleşmesi + yer tutucu kareler

**Kim yapar:** Ana oturum (küçük, ama iki tarafın ortak dili olduğu için yönetici yazar).

**Dosyalar:** `docs/sprite-format.md`, `tools/make_placeholders.py`, `app/assets/` (yer tutucular),
`tests/test_placeholders.py`.

**Sözleşme (sabit; değişirse iki taraf birlikte güncellenir):**
- Her animasyon iki dosya: `app/assets/<ad>.png` (kareler **yatay şerit**, her kare 112×112, RGBA, alfa 0/255)
  ve `app/assets/<ad>.json`.
- JSON:
  ```json
  {"name": "walk", "view": "side", "frame_w": 112, "frame_h": 112, "loop": true,
   "frames": [{"ms": 80, "ax": 56, "ay": 108, "dx": 2}]}
  ```
  `ms` kare süresi; `ax, ay` zemin noktası (iki ayak arası, karenin içinde); `dx` bu karede gövdenin ileri
  kayması (yalnızca yürüme/koşma; yoksa 0). Yandan çizimler **sağa bakar**; sola bakış uygulamada aynalanır.
  `view`: `"side"` | `"front"`.
- `app/assets/manifest.json`: `{"version": 1, "animations": ["walk", "sit_idle", ...]}`.
- Animasyon adları (v1): `walk`, `stand_idle`, `sit_idle`, `stand_to_sit`, `sit_to_stand`, `sit_to_loaf`,
  `loaf_to_sit`, `loaf_idle`, `loaf_to_sleep`, `sleep`, `sleep_to_loaf`, `loaf_stretch`, `sit_yawn`,
  `stand_stretch`, `sit_lick`, `loaf_lick`, `turn` ve mikro katmanlar yerine ayrı kısa döngüler:
  `sit_blink`, `loaf_blink`, `stand_blink`. (Sonraki adımların adları kendi adımlarında eklenir.)
- Tıklama alanı JSON'da tutulmaz: uygulama karenin alfasından hesaplar.

- [ ] Test `tests/test_placeholders.py::test_every_manifest_entry_has_valid_sheet`: her ad için PNG genişliği
      `= frame_w × len(frames)`, yükseklik `= frame_h`, tüm alfa değerleri {0,255}, her `ax,ay` kare içinde.
- [ ] `tools/make_placeholders.py` (Pillow kullanmadan, PySide6 `QImage` ile): v1 adlarının her biri için 4–8
      karelik basit bir silüet (krem gövde + koyu çizgi; uyku nefesinde boy 1 px oynar) üretir.
- [ ] Test geçer, commit: `feat: kare sözleşmesi ve yer tutucu kareler`.

**Arayüz (sonraki adımlar kullanır):** dosya biçimi yukarıdaki gibi; başka kod arayüzü yok.

---

## Adım 2. Çizim stüdyosu altyapısı

**Kim yapar:** Ayrı oturum **"Stüdyo"**, Opus / high. (Adım 3 ve 4 de bu oturumda sürer.)

**Dosyalar:**
- `studio/index.html` — stüdyo sayfası.
- `studio/js/geom.js` — 2B dönüşüm matrisleri, bezier yardımcıları.
- `studio/js/rig.js` — iskelet: kemikler (ad, ebeveyn, eklem noktası, uzunluk), pozdan dünya dönüşümü.
- `studio/js/pose.js` — poz = `{kemikAdı: açı}` + kök konumu; ara kare hesaplama (yumuşak geçiş eğrileri).
- `studio/js/pixelize.js` — büyük tuvalde çizileni 112×112'ye indirme: alan ortalaması → palete en yakın renk →
  alfa eşiği (0/255) → koyu dış çizgi ekleme; isteğe bağlı sıralı dither.
- `studio/js/palette.js` — Afrodit paleti (krem gövde tonları, mavi-gri nokta tonları, bakır göz, pembe burun/dil,
  koyu çizgi); son değerler kullanıcı geri bildirimiyle değişir.
- `studio/js/export.js` — animasyonu şerit PNG + sözleşme JSON'una çevirir.
- `studio/serve.py` — `python3 studio/serve.py` → `http://localhost:8765`; statik dosya + `POST /export/<ad>`
  (PNG ve JSON'u `app/assets/`'e yazar, manifesti günceller). Yalnızca `127.0.0.1`'e bağlanır.
- `studio/test/*.test.mjs` — `node --test studio/test`.

**Arayüzler:**
- `rig.js`: `createRig(bones: Bone[]) -> Rig`, `worldTransforms(rig, pose) -> Map<boneName, Matrix>`.
- `pose.js`: `lerpPose(a, b, t, ease) -> Pose`, `sampleAnimation(keys: {t, pose}[], t) -> Pose`.
- `pixelize.js`: `pixelize(srcCanvas, palette, {w:112, h:112, outline:true, dither:bool}) -> ImageData`.
- `export.js`: `buildSheet(frames: ImageData[], meta) -> {png: Blob, json: object}`.

- [ ] Testler (yaz → kırmızı → yap → yeşil):
  - `geom.test.mjs::compose_rotation_about_joint` — 90° dönen kemiğin ucu beklenen noktada.
  - `rig.test.mjs::child_follows_parent` — ebeveyn dönünce çocuğun eklem noktası onunla döner.
  - `pose.test.mjs::lerp_endpoints` — t=0 ve t=1'de pozlar a ve b'ye eşit; `ease` 0'da ve 1'de eğimi sıfır (yavaş başla/bitir).
  - `pixelize.test.mjs::alpha_is_binary` ve `::colors_subset_of_palette` ve `::outline_closes_shape`.
  - `export.test.mjs::sheet_width_matches_frames` — sözleşmedeki kurallar (Adım 1 testinin JS karşılığı).
- [ ] Stüdyo sayfası görünümleri: (a) parça/poz **büyük** (8×) ve **1:1** yan yana, (b) animasyonu **sahte
      masaüstü** (kullanıcının ekran görüntüsü, `.superpowers/.../masaustu.jpg` yerine `studio/local/desktop.jpg`,
      Git'e girmez) üzerinde gerçek boyutta oynatma, (c) kare kare ilerletme, (d) "Dışa aktar" düğmesi.
- [ ] Sınama parçası: tek bir test kemiği zinciri (ör. kuyruk taslağı) çizilip oynatılır, dışa aktarılır;
      `.venv/bin/pytest tests/test_placeholders.py` dışa aktarılan dosyayı da geçer.
- [ ] Commit: `feat(studio): kukla, piksel indirme ve dışa aktarım altyapısı`.

**Bitti ölçüsü:** `node --test studio/test` yeşil; tarayıcıda deneme kuyruğu 1:1 ve büyük oynuyor; dışa aktarım
sözleşmeye uyuyor.

---

## Adım 3. Yandan kukla: Afrodit'in parçaları

**Kim yapar:** "Stüdyo" oturumu, Opus / high. **Kullanıcı onayı şart** (en büyük risk).

**Dosyalar:** `studio/js/cat/parts/*.js` (her parça bir dosya: `head.js`, `ears.js`, `face.js`, `body.js`,
`chest.js`, `foreleg.js`, `hindleg.js`, `paw.js`, `tail.js`), `studio/js/cat/rig_side.js` (kemik listesi),
`studio/js/cat/poses_side.js` (temel pozlar).

- Parça arayüzü: her parça `draw(ctx, state)` verir; `state` yüz/pati durumunu taşır
  (`eyes: "open"|"half"|"closed"`, `mouth: "closed"|"yawn"|"tongue"`, `paw: "stand"|"sit"|"lift"|"curl"`).
- Çizim ilkeleri (tasarım belgesi 6.1): bezier hatlar, yumuşak tüy tutamları (diken yok), kenarda hafif düzensiz
  siluet, içte tonlama + dither, parmaklı patiler (oval değil), yuvarlak kafa, katlanık kulak, colorpoint geçişi,
  bakır gözler, kalın kabarık kuyruk (uca doğru koyulaşan). Gövde ile ense **tek parça gibi** görünmeli
  (eski denemelerdeki "ayrı ense" sorunu: eklem bölgelerinde parçalar örtüşür, ortak dolgu katmanı kullanılır).

- [ ] Kaba çizim → kullanıcıya 3 temel poz (ayakta, oturma, loaf) büyük + 1:1 + sahte masaüstü gösterilir.
- [ ] Geri bildirim döngüsü: her turda kullanıcının yorumu maddelenir, düzeltilir, yeniden gösterilir.
      Turlar oturum notlarına 1 satırla yazılır.
- [ ] Ayrıca: yüz durumları (göz açık/yarım/kapalı, esneme, dil) ve pati durumları büyük boyutta onaylanır.
- [ ] Kullanıcı "bu Afrodit" der → commit: `feat(studio): Afrodit yandan kukla parçaları`.

**Bitti ölçüsü:** kullanıcının açık onayı (oturum notuna tarihle yazılır).

---

## Adım 4. v1 animasyonları ve dışa aktarım

**Kim yapar:** "Stüdyo" oturumu, Opus / high.

**Dosyalar:** `studio/js/cat/anims_side.js` (her animasyon: anahtar pozlar + süreler + `dx`), `app/assets/*`.

Animasyonlar (Adım 1'deki v1 adları): yürüme; ayakta/oturma/loaf boşta döngüleri (nefes + kuyruk ucu + kulak
kıpırtısı içerir, **asla durağan değil**); göz kırpma döngüleri; geçişler (`stand_to_sit`, `sit_to_stand`,
`sit_to_loaf`, `loaf_to_sit`, `loaf_to_sleep`, `sleep_to_loaf`); uyku (yavaş nefes, ~3–4 sn döngü); uyanma
zinciri parçaları (`loaf_stretch` yatarken gerinme, `sit_yawn`); `stand_stretch` (öne uzanma); `sit_lick` ve
`loaf_lick`; `turn` (yön değiştirme).

- [ ] Geçişler **yavaş**: her geçiş en az ~0,8 sn; yumuşak başla/bitir eğrisi. (Eski denemenin "fala" sorunu.)
- [ ] Her geçişin ilk karesi kaynak döngünün, son karesi hedef döngünün pozuyla aynı (dikiş görünmez).
      Test `anims.test.mjs::transitions_match_endpoints`: geçişin ilk/son pozu, ilgili boşta döngünün 0. pozuna eşit.
- [ ] Yürüme: ayak kaymasın — `dx` toplamı adım uzunluğuna eşit. Test `anims.test.mjs::walk_dx_matches_stride`.
- [ ] Kullanıcı sahte masaüstünde hepsini izler ve onaylar.
- [ ] Dışa aktar; `.venv/bin/pytest tests/test_placeholders.py` gerçek dosyalarla yeşil (yer tutucuların üstüne yazılır).
- [ ] Commit: `feat(art): v1 animasyonları`.

**Bitti ölçüsü:** kullanıcı onayı + sözleşme testi yeşil.

---

## Adım 5. Uygulama iskeleti (yer tutucu karelerle)

**Kim yapar:** Ayrı oturum **"Uygulama"**, Sonnet / medium. Adım 1 bitince başlar, **Adım 2–4 ile paralel**
(farklı klasörler: yalnızca `app/` ve `tests/`; `studio/` ve `app/assets/`'e dokunmaz).

**Dosyalar:**
- `app/aphrodite/__init__.py`, `app/aphrodite/__main__.py` (başlatıcı; `QT_QPA_PLATFORM` yoksa `xcb` yapar).
- `app/aphrodite/sprites.py` — kare kütüphanesi.
- `app/aphrodite/animator.py` — animasyon oynatıcı.
- `app/aphrodite/world.py` — ekran geometrisi, zemin, sınırlar, kedi konumu.
- `app/aphrodite/window.py` — şeffaf pencere, çizim, tıklama şekli.
- `tests/test_sprites.py`, `tests/test_animator.py`, `tests/test_world.py`, `tests/conftest.py`
  (`QT_QPA_PLATFORM=offscreen` ile `QGuiApplication` kurar).

**Arayüzler:**
- `sprites.py`:
  - `@dataclass Frame: image: QImage; ms: int; ax: int; ay: int; dx: int`
  - `@dataclass Animation: name: str; view: str; loop: bool; frames: list[Frame]`
  - `load_library(assets_dir: Path) -> dict[str, Animation]` — bozuk/eksik dosyayı atlar, `logging.warning`.
  - `mirrored(anim: Animation) -> Animation` — yatay ayna; `ax` → `frame_w - 1 - ax`, `dx` → `-dx`; önbellekli.
  - `mask_from_frame(img: QImage) -> QRegion` — alfa 255 olan pikseller.
- `animator.py`:
  - `class Animator: play(anim: Animation, on_done: Callable[[], None] | None = None)`,
    `tick(ms: int) -> bool` (kare değiştiyse True), `current_frame -> Frame`, `consumed_dx() -> int`
    (son tick'te geçen karelerin `dx` toplamı). Döngüsüz animasyon bitince `on_done` bir kez çağrılır ve son
    karede kalır (beyin hemen yenisini verir).
- `world.py`:
  - `class World(floor_y: int, left: int, right: int)`, `clamp_x(x: int, frame_w: int) -> int`,
    `from_screen(screen: QScreen) -> World` (sol = `availableGeometry().left()`, zemin = `geometry().bottom()+1`;
    ölçüm: sol = 52, zemin = 1080; 112 px pencere y=968'e GNOME tarafından itilmeden konuyor).
- `window.py`:
  - `class CatWindow(QWidget)`: **kare boyunda (112×112)** pencere; bayraklar `FramelessWindowHint |
    WindowStaysOnTopHint | Tool | WindowDoesNotAcceptFocus`, öznitelikler `WA_TranslucentBackground`,
    `WA_ShowWithoutActivating`, `WA_X11DoNotAcceptFocus`, `NoFocus` (çalışan örnek: `tools/smoke_window.py`).
    `show_frame(frame, x, facing_left)`: pencereyi `move(x - ax, floor_y - 1 - ay)` ile taşır (zemin noktası zemine
    oturur), kareyi çizer, maske değiştiyse `setMask(mask)` **ve** `xshape.set_input_region(winId, mask)` çağırır
    (maske, kare için önbelleklenir).
    Sinyaller: `clicked`, `drag_started`, `dragged(QPoint)`, `dropped(QPoint)`.

- [ ] Testler önce (kırmızı), sonra kod (yeşil):
  - `test_load_library_reads_placeholders` — tüm v1 adları yüklenir, kare sayıları JSON'la aynı.
  - `test_load_library_skips_broken_sheet` — PNG genişliği tutmayan bir kopya atlanır, diğerleri yüklenir.
  - `test_mirrored_flips_anchor_and_dx`.
  - `test_mask_from_frame_empty_frame_is_empty` ve `test_mask_from_frame_counts_opaque_pixels`.
  - `test_animator_loops_and_reports_change`, `test_animator_one_shot_calls_on_done_once`,
    `test_animator_consumed_dx_sums_passed_frames`.
  - `test_clamp_x_after_screen_shrinks` — `World(left=70, right=1280)` için `clamp_x(1900, 112) == 1168`.
- [ ] Geçici demo: `python -m aphrodite --demo` yer tutucu `walk` ile ekranın altında sağa-sola yürür, kenarda
      `turn` oynar. Kullanıcıyla denenir (tıklama geçiriyor mu, titreme var mı).
- [ ] Commit: `feat(app): pencere, kare kütüphanesi, oynatıcı`.

---

## Adım 6. Davranış beyni

**Kim yapar:** "Uygulama" oturumu, Sonnet / high.

**Dosyalar:** `app/aphrodite/needs.py`, `app/aphrodite/states.py`, `app/aphrodite/brain.py`,
`app/aphrodite/idle.py`, `tests/test_needs.py`, `tests/test_states.py`, `tests/test_brain.py`.

**Arayüzler:**
- `needs.py`: `@dataclass Needs: energy, hunger, thirst, play, attention` (hepsi 0..1, 1 = ihtiyaç çok).
  `tick(needs, dt_s: float, activity: str) -> Needs` — uyurken `energy` azalır, uyanıkken yavaş artar; diğerleri
  zamanla artar, ilgili eylemde azalır. Oranlar `needs.py` başında sabitler (ince ayar kullanıcıyla).
- `states.py`: durumlar `walk, stand, sit, loaf, sleep` (+ sonraki adımlarda eklenenler). Kenarlar geçiş
  animasyonu adını taşır: `GRAPH: dict[str, dict[str, str]]` (ör. `GRAPH["sit"]["loaf"] == "sit_to_loaf"`).
  `path(src: str, dst: str) -> list[str]` — en kısa geçiş animasyonları dizisi (BFS).
  Döngüler: `IDLE_ANIM: dict[str, str]` (`sit → sit_idle` …), mikro: `MICRO: dict[str, list[tuple[str, float]]]`
  (durum → (kısa animasyon, ağırlık)); her durumda en az bir mikro (`*_blink`) ve döngüde nefes vardır.
- `brain.py`:
  - `class Brain(rng: random.Random, needs: Needs)`, `next_action(now_s: float) -> Action`.
  - `@dataclass Action: anim: str; duration_s: float | None; move_to_x: int | None` — `duration_s` döngüler için;
    tek seferlik animasyonda `None`.
  - Seçim: her hedef durum için puan = ihtiyaç uyumu × kişilik ağırlığı × rastgele (0.7–1.3). Hedefe
    `states.path` ile gidilir. Süreler: uyku 4–20 dk, loaf 1–6 dk, oturma 30 sn–4 dk, yürüme 3–15 sn.
  - Uyanma zinciri sabit sıra: `sleep_to_loaf → loaf_stretch → (loaf_lick %50) → loaf_to_sit → sit_yawn → …`.
  - Kişilik: **sakin varsayılan** (Genel kısıtlar); "enerji patlaması" nadir (Adım 11'de koşma/zıplama bağlanır).
  - `user_idle(seconds: float)` — 10 dk'dan uzun boşta → hedef uyku; `user_returned()` → yavaş uyanma zinciri.
- `idle.py`: `class IdleWatcher(QObject)` — QtDBus ile `org.gnome.Mutter.IdleMonitor`
  (`/org/gnome/Mutter/IdleMonitor/Core`, `GetIdletime`), 5 sn'de bir sorar; `idle_changed(float)` sinyali.
  DBus yoksa sessizce hiç sinyal vermez.

- [ ] Testler önce:
  - `test_every_state_reachable_from_every_state` — her çift için `path` boş değil (aynı durum hariç).
  - `test_path_sleep_to_walk_goes_through_loaf_and_sit`.
  - `test_needs_energy_recovers_while_sleeping` / `test_needs_stay_in_unit_range` (10.000 rastgele tick).
  - `test_brain_never_jumps_without_transition` — 10.000 adımlık simülasyonda ardışık iki animasyonun durumları
    ya aynı ya da grafta komşu.
  - `test_brain_never_idles_without_animation` — her `Action.anim` kütüphanedeki bir ad.
  - `test_wake_chain_order` — uykudan çıkışta sıra yukarıdaki gibi.
  - `test_user_idle_leads_to_sleep_within_two_actions`.
  - `test_sleep_duration_in_range` — tohumlu rng ile süre 240–1200 sn.
  - `test_calm_time_budget` — tohumlu rng, 8 saatlik simülasyon: sakin durumlarda geçen süre ≥ %85, yürüme ≤ %10.
  - `test_no_network_imports` — `app/aphrodite/*.py` kaynaklarında yasaklı ağ modülleri içe aktarılmıyor.
- [ ] `python -m aphrodite --demo` beyinle çalışır (yer tutucu karelerle); 10 dk izlenir, ani atlama yok.
- [ ] Commit: `feat(app): davranış beyni ve boşta kalma izleyicisi`.

---

## Adım 7. Birleştirme — v1

**Kim yapar:** Ana oturum yönetir; tepsi/kayıt/otomatik başlatma `uygulayici` (Sonnet); CPU ölçümü `denetci` (Haiku).
Adım 4 ve 6 bitmiş olmalı.

**Dosyalar:** `app/aphrodite/app.py` (her şeyi bağlar), `app/aphrodite/persist.py`, `app/aphrodite/tray.py`,
`app/aphrodite/autostart.py`, `app/aphrodite/tray_icon.png` (stüdyodan küçük kafa), `tests/test_persist.py`,
`tests/test_autostart.py`, `run.sh` (venv + `QT_QPA_PLATFORM=xcb` ile başlatır).

**Arayüzler:**
- `persist.py`: `load_state(path: Path) -> dict`, `save_state(path: Path, state: dict) -> None` (geçici dosyaya yaz +
  yeniden adlandır). Yol: `~/.config/aphrodite/state.json`. İçerik: `needs`, `x`, `facing`, (Adım 9'da `bowls`).
- `autostart.py`: `enable(exec_path: Path)`, `disable()`, `is_enabled() -> bool` —
  `~/.config/autostart/aphrodite.desktop`.
- `tray.py`: menü: Göster/Gizle, Uyut/Uyandır, "Oturum açılınca başlat" (onay kutusu), Çıkış.

- [ ] Testler: `test_load_state_missing_file_returns_defaults`, `test_load_state_corrupt_file_returns_defaults`
      (bozuk dosya `state.json.bak` olarak saklanır), `test_save_then_load_roundtrip`,
      `test_autostart_enable_disable` (geçici `XDG_CONFIG_HOME` ile).
- [ ] Gerçek karelerle çalıştır: `./run.sh`. Kullanıcı en az bir gün kullanır; geri bildirimler (süreler, ihtiyaç
      oranları) `needs.py`/`brain.py` sabitlerinde ayarlanır.
- [ ] `denetci`: 5 dk boşta `pidstat`/`ps` ile ortalama CPU < %2 ve bellek ölçümü raporlar. Aşarsa yönetici düzeltir
      (yalnızca kare değişince çiz, maskeyi yalnızca değişince güncelle).
- [ ] Commit: `feat: v1 — Afrodit masaüstünde`.

**Bitti ölçüsü:** kullanıcı "canlı ve Afrodit" diyor; CPU hedefi tutuyor; tüm `pytest` yeşil.

---

## Adım 8. GitHub'da yayın

**Kim yapar:** Ana oturum. **Kullanıcı kararları:** depo adı, herkese açık yapma onayı.

- [ ] `README.md` (Türkçe + kısa İngilizce): Afrodit'in hikâyesi (kullanıcının kendi sözleriyle), ekran kaydı GIF
      (stüdyodan dışa aktarılan kareler birleştirilerek; ekran kaydı Wayland'de engelli olabilir), kurulum
      (`sudo apt install python3.10-venv libxcb-cursor0`, venv, `./run.sh`), Wayland notu (imleç sınırı).
- [ ] `denetci`: depoya girecek dosyalar arasında fotoğraf, `.superpowers/`, `studio/local/`, kişisel yol yok.
- [ ] Kullanıcı onayıyla `gh repo create <ad> --public --source . --push`.

---

## Adım 9. Mama ve su

**Kim yapar:** çizim "Stüdyo" (Opus / high); kod `uygulayici` (Sonnet).

- Çizim: `bowl_food`, `bowl_water` (dolu/yarım/boş kareleri, ayrı küçük dosyalar, aynı sözleşme), kedi
  animasyonları `stand_to_eat`, `eat`, `eat_to_stand`, `drink` (geçişleriyle).
- Kod: `app/aphrodite/bowls.py` — `class Bowl(kind, x, level)`, `tick(dt)`, `refill()`; ayrı küçük pencere
  (`BowlWindow`), sağ alt köşe varsayılan, sürüklenebilir, konum `state.json`'a yazılır; tıklayınca dolar.
  Beyin: açlık/susuzluk yüksek ve kap doluysa kaba yürü → ye/iç; kap boşsa yanına oturup bekle (ilgi artar).
- Testler: `test_bowl_level_decreases_and_refills`, `test_brain_walks_to_bowl_when_hungry`,
  `test_brain_does_not_eat_from_empty_bowl`, `test_bowl_position_persisted`.

## Adım 10. Sevme ve sürükleme

**Kim yapar:** aynı düzen.

- Çizim: `pet_purr` (gözler kısılır, mırlama titreşimi), `head_rub`, `drag_hang` (sarkma), `drop_land` (konma).
- Kod: tıklama = sevme (ilgi ihtiyacı düşer; uykudaysa önce yavaş uyanma zinciri — ani uyanma yok); sürükleme:
  `drag_hang` oynar, bırakınca zemine kadar düşer, `drop_land`.
- Testler: `test_click_while_sleeping_starts_wake_chain`, `test_drop_returns_to_floor`, `test_pet_lowers_attention`.

## Adım 11. Enerji ve ek yandan hareketler

- Çizim: `run`, `jump` (yerinde aşağı-yukarı), `side_sleep` (yan yatma), uykuda `sleep_twitch` (kulak/pati
  seğirmesi), `face_wash`, `sit_tail_swish`.
- Kod: "enerji patlaması" (nadir: ortalama saatte ≤ 1, ardından uzun dinlenme), koşma hızı yürümenin ~2,5 katı.
  `test_calm_time_budget` yeni durumlarla yeniden yeşil olmalı.
- Testler: `test_burst_is_rare_and_followed_by_rest` (tohumlu simülasyon, oran aralığı), grafa eklenen her durum için
  `test_every_state_reachable_from_every_state` yeniden yeşil.

## Adım 12. İmleçle oyun

- Çizim: `crouch` (pusu), `butt_wiggle`, `pounce`, `paw_swipe`.
- Kod: `app/aphrodite/cursor.py` — `class CursorWatcher`: `QCursor.pos()`'u 100 ms'de bir okur; değer bir süredir
  değişmiyorsa "bilinmiyor" sayar (yerel Wayland pencerelerinin üstü). Beyin: yalnızca uyumuyor/yemiyor/izlemiyor,
  `play` yüksek ve imleç ≤ 250 px uzaktaysa; bazen umursamaz. İmleç bilinmiyorsa hiç tetiklenmez.
- Testler: `test_no_play_when_cursor_unknown`, `test_no_play_while_sleeping`, `test_play_sometimes_ignored`.

## Adım 13. Önden görünüm

**Kim yapar:** "Stüdyo" (Opus / high) + `uygulayici`.

- Çizim: ayrı önden kukla (`studio/js/cat/front/*`): önden kafa, gövde, ön patiler; animasyonlar `front_sit_idle`
  (nefes, kafa eğme), `front_blink`, `front_slow_blink` (kedi sevgisi), `front_yawn`; dönüş geçişleri
  `sit_to_front`, `front_to_sit`. Kullanıcı onayı.
- Kod: `states.py`'ye `front` durumu; beyin: `attention` yüksekken oturup öne döner, birkaç dk izler.
- Testler: `test_front_only_entered_from_sit`, grafın bağlılık testi.

## Adım 14. Kapanış

**Kim yapar:** Ana oturum.

- [ ] README GIF'i güncellenir, yol haritası tamamlanır.
- [ ] `PROJE_RAPORU.md` (`../Claude ile Proje Çalışma Rehberi.pdf` içindeki rapor biçiminde).
- [ ] `handoff.md` son hâli.

---

## Paralel çalışma

- Adım 0 ve 1 sırayla, ana oturumda.
- Sonra **iki oturum aynı anda**: "Stüdyo" (Adım 2→3→4, `studio/` + `app/assets/`) ve "Uygulama"
  (Adım 5→6, `app/aphrodite/` + `tests/`). Dosyaları çakışmaz. Her oturum kendi çalışma kopyasında (worktree),
  kendi dalında çalışır; yönetici dalları sırayla `main`'e birleştirir.
- Adım 7'den sonra her adım (9–13) önce çizim, sonra kod; ikisi aynı anda değil.

---

## Ek (2026-12-07): canlılık çeşitlemeleri — kullanıcı kararı

Ayrıntı: `docs/sprite-format.md` "Sürüm 2 eki". Etkilenen adımlar:
- **Adım 4 (Stüdyo):** yan profil kafa (öne/hafif aşağı bakan) çizilir ve kullanıcıya onaylatılır; `walk` ve tüm boşta
  döngüler bu kafayla yeniden yapılır; ekteki yeni adlar çizilir. İzleyiciye dönük kafa (onaylı 3. tur yüzü)
  yalnızca `*_watch` ile kullanılır.
- **Adım 6/7 (Uygulama):** `sprites.load_library` manifest v2'yi okur (`variants`); `Animator`/beyin döngü
  çeşidini ağırlıklı rastgele seçer; `states.MICRO` yeni mikroları içerir (izleme seyrek: durum başına ağırlığın
  ≤ %10'u); uyku grafı `sleep ↔ sleep_curl`, `sleep ↔ sleep_side` (uykuda ara sıra pozisyon değişir, uyku süresi
  bölünmez). Testler: `test_load_library_reads_variants`, `test_variant_choice_weighted`,
  `test_watch_is_rare`, `test_sleep_position_changes_stay_asleep`, graf bağlılığı ve `test_calm_time_budget`
  (uyku çeşitleri sakin sayılır) yeşil.

## Ek-2 (2026-12-08): önden pozlar öne alındı

Kullanıcı isteğiyle Adım 13'ün önden kuklası **Adım 4 içinde** yapılır (`docs/sprite-format.md` "eki-2"). Stüdyo:
önden kukla (önden kafa = onaylı izleyiciye dönük kafa; önden gövde, ön patiler, uzanan arka bacaklar) → `loaf_front`,
`sleep_front`, `knead`, `sit_corner` ve geçişleri. Uygulama: yön serbestliği; `sit_corner` yalnızca kedi ekran kenarına
(sol sınır ya da sağ kenar) ≤ 4 px yakınken seçilebilir; `front` durumları grafa eklenir (`loaf ↔ loaf_front ↔
sleep_front`, `sit ↔ sit_corner`). Testler: `test_corner_only_at_edges`, `test_facing_random_for_idle_states`,
graf bağlılığı, `test_calm_time_budget` (önden durumlar sakin sayılır).
