# DEVİR (2026-12-11, mini oyun: mama / su / kum)
**Güncelleme (kullanıcı isteği):** sahne nasıl kapanırsa kapansın (Esc / dışarı tık / ×) yapılan ilerleme KORUNUR: kap seviyesi, alınan topaklar + kum, dökülen paketin bir kullanımı düşer (`game_done` → `Scene.apply_inventory`); atma yolu yok. Hedefe varınca (kap dolu / su dolu çizgide / topak kalmadı ve kum yeterli) "tamam" ipucu ~1 sn gösterilir, sahne kendiliğinden kapanır; bunun için kabı geri sürükleme adımı kaldırıldı. 154 test.
**Dal** `claude/uygulama-d8677c`. **152 test geçiyor** (testler depo kökünden: `QT_QPA_PLATFORM=offscreen <venv>/python -m pytest tests`; `app/` içinden çalışınca yol hatasıyla 22 test patlar, gerçek hata değil).
- Varlıklar/sözleşme Stüdyo `445d882`'den (`7dc49b6`). `minigame.py`: `load_parts` (manifest `minigame`, paletli şeritler), `Scene` (Qt'siz mantık: press/move/release/tick/draw_list), `Inventory` (açık paketin kalan kullanımı; 0 = sonraki oyunda yeni kapalı paket). `minigamewin.py`: ekranı kaplayan karartma + ortada 3× sahne; Esc / sahne dışı / × = iptal (hiçbir şey değişmez); yalnız panel bölgesi yeniden çizilir, 10 fps, kapanınca zamanlayıcı durur.
- Akış: **mama** kabı tamamen boş olmalı (değilse "bekle" ipucu); kapalı paket basılı tutunca yırtılır (~0,8 sn), sürükle, kabın üstüne gelince otomatik eğilir, ağız ≤ −60° ve kabın üstündeyken akar (~2,5 sn); dolunca kabı sürükle (≥18 px) → tamam. Paket 5 kullanımlık, seviye karesi kalanla değişir. **Su**: sürahi sınırsız, taşmaz. **Kum**: kürekle topağı elemek (0,8 sn) → kovaya (açık kova + dökme animasyonu); her topak kumu 0,1 düşürür (en az 0,2); kum < 0,7 ise kum paketi (4 kullanım) tepsiye dökülür; temiz+dolu tepside "tamam" ipucu ve kendiliğinden kapanır.
- Tepsi menüsü: "Mama koy… / Su koy… / Kum temizle…" = mini oyun; **"Hızlı doldur"** alt menüsü = eski anında dolum (animasyonlu) korunur. Panel düğmeleri hâlâ hızlı. Varlık yüklenmezse mini oyun istenince hızlı doldurmaya düşer.
- Kayıt: `bags` (açık paket kalanı), `litter.sand`. Açılışta deneme: `python -m aphrodite --game food|water|litter` (1,5 sn sonra sahne).
- Ölçüm (gerçek ekran, XWayland): sahne açıkken CPU ≈ %4, RSS 148 MB (tam ekran yeniden çizimde %14 idi → yalnız panel bölgesi çiziliyor); sahne yokken boşta ≈ %2,4, 141 MB (kedi yürüyüşteyken; mini oyun kodu boşta hiçbir şey çalıştırmaz, önceki taban %1,8–3,6).
- Yapılmadı / sonra: sahne dışında kedinin sahneyi izlemesi, ses yok, eğme için fare tekerleği (şimdilik yalnız otomatik eğilme), kumun kedi kullandıkça azalması.
- Çalışma alanı hatası: kullanıcının A/B sonuçları gelmedi; gelince öncelik yine ondadır (aşağıdaki DEVİR).

# DEVİR (2026-12-11, çalışma alanı sorunu: A/B anahtarları eklendi)
**Hata (kullanıcı):** Afrodit ekrandayken 3 parmak kaydırmayla çalışma alanı değişmiyor (GNOME 42 Wayland, uygulama XWayland). **Kök neden henüz bilinmiyor** (jestleri yalnız kullanıcı deneyebilir).
Ölçülen (çalışan pencerelerin `xprop`'u): tüm pencereler `_NET_WM_STATE_ABOVE + SKIP_PAGER + SKIP_TASKBAR + DEMANDS_ATTENTION`, tip UTILITY + `_KDE_NET_WM_WINDOW_TYPE_OVERRIDE`, **`_NET_WM_DESKTOP = 2` (sticky değil: yalnız bir çalışma alanında)**, override-redirect yok, bypass-compositor yok, `WM_HINTS input=False`, transient-for gizli ana pencere. Odak/input şekli (ShapeInput) kullanılıyor; X grab kodu yok (yalnız Qt'nin sürüklerken örtük fare tutuşu).
**A/B:** `APHRODITE_AB=anahtar,anahtar` (`app/aphrodite/winflags.py`): `nostay` `notool` `nofocus` `sticky` `noshape` `nocursor` `noprops`. Varsayılan davranış aynı (test: `test_default_flags_unchanged_and_ab_switches`). 134 test. Sonuç gelince burayı ve KARARLAR'ı güncelle.

# DEVİR (2026-12-11, balon görevi bitti)
**Dal** `claude/uygulama-d8677c`. **133 test geçiyor.** Görev 5 (balonlar) BİTTİ; yarım iş yok.
- `balloons.py`: `load_balloons` (manifest `balloons`), `BalloonPlayer` (intro/loop/outro zamanı, `head_point`: sola bakışta dx ters, önden görünümde ters değil, listede olmayan animasyonda son nokta), `BalloonDirector` (nadir: genel bekleme 90 sn, kullanıcı olayı 6 sn, tür başına 2–15 dk).
- `window.py`: `show_frame(..., balloon=(kare, sol, üst))`: pencere kedi ∪ balon; görünüm şekli ikisi, **tıklama şekli yalnız kedi**; balon kalkınca sıkı kutuya döner. `cat.py`: `balloons`, `on_grab`, `_balloon_arg`, zamanlayıcı balon karesine uyanır; gizlenince balon silinir.
- Tetikler: food/drop (hunger/thirst ≥ 0,60, eylem sınırında %50), zzz (uyku eylemi, %35), heart (av yakalandı / kediye tıklama), angry (ense tutma), exclaim (sinsi yaklaşma başladı), question (av kaçtı).
- Ölçüm (gerçek ekran, XWayland): normal mod CPU ≈ %1,8, RSS 139 MB; aynı sürümün balonsuz tabanı aynı koşuda %3,6 (kedi yürüyüşteyse artıyor; balon etkisi yok). Demo %2, 145 MB. Balonlar gerçek ekranda gözle görülmedi, yalnız testlerde (pencere büyümesi, zaman çizelgesi, yönetmen).

# DEVİR (2026-12-11, yönetici isteğiyle bağlam temizliği öncesi)
**Dal** `claude/uygulama-d8677c`, son kod commit'i `7457418` (+ bu devir notu). **125 test geçiyor.** Yarım iş yok, çalışma ağacı temiz.

Yönetici brief'i (12:02), 4 görev — HEPSİ BİTTİ, yönetici raporu verildi:
1. drag_scruff + scruff_land — `f377068` ✔
2. Kum kabı (açık/kapaklı, tuvalet önceliği) — `185ae13` ✔
3. Hızlı dolum (`prop_refill_*`) — `07ab90b` ✔
4. Panel temaları (retro/anı defteri/kart, tepsi "Panel stili", kayıtlı) — `7457418` ✔ (ayrıntı: bölüm 2h aşağıda)

**5. görev (SIRADA, başlanmadı): balon bağlama.** Kullanıcı balonları onayladı. Varlıklar stüdyo commit'inde `ee5233e`; al:
`git checkout ee5233e -- app/assets docs/sprite-format.md studio/tools/check_assets.py` (sözleşme: eki-5). Yapılacaklar:
- Manifest `balloons.head_top` (döngü başına) ile kafanın üstünde doğru balonu göster; intro/loop/outro 90/450/90 ms; ASLA aynalanmaz; çapa = kuyruk ucu; `gap` 2.
- Kedi penceresi balonu sığdırmak için büyür (~20 px kafanın üstü, ~17 px yan) ve tıklama-geçirme şekli doğru kalır (`xshape.py`, `CatWindow`).
- Tetikler: food=aç, drop=susamış, zzz=uykulu/uyuyor, heart=sevilince, angry=bozulunca/ense tutma, exclaim=ürkünce, question=meraklanınca. Nadir ve sakin olsun.
- Bitince yöneticiye tek raporda: pytest sayısı, boşta CPU/RSS (<%2), demo komutu (`cd app && XDG_CONFIG_HOME=/tmp/aphro-test QT_QPA_PLATFORM=xcb <venv>/bin/python -m aphrodite --demo --seconds 60`). Venv: `/home/cihan/Desktop/claude/projects/Aphrodite/.venv`.

Bilinen: demo sırasında CPU ≈ %3 (kedi hareketli, panel kapalı), boşta ölçülmedi (önceki ~%0,5–1). Panel temaları gerçek ekranda kullanıcı tarafından denenmedi. Sonraya: kap/kum mini oyunu (yakın plan) + mama çuvalı envanteri (anında dolum yedek kalır; spec ana depoda `docs/fikirler/mini-oyunlar.md`).

---

# HANDOFF — "Uygulama" oturumu (dal `claude/uygulama-d8677c`)

Yeni oturum bunu okuyarak devam eder. Proje genel kuralları: kökteki `CLAUDE.md`; plan:
`docs/superpowers/plans/2026-12-07-aphrodite.md`; kare sözleşmesi: `docs/sprite-format.md` (v1 + "Sürüm 2 eki" + "eki-2").

## 1. Hedef ve kullanıcı kararları
- Afrodit ekranın alt kenarında kendi kendine yaşar; Python 3.10 + PySide6, XWayland (`QT_QPA_PLATFORM=xcb`).
- **Sakin varsayılan:** zamanın ~%70'i uyku/loaf/oturma (önden ve köşe durumları da sakin sayılır; ~%74–77 ölçüldü, test aralığı 0,62–0,85), yürüme ≤ %25.
  Kullanıcı çalışırken açık durur, dikkat dağıtmamalı.
- **Çevrimdışı:** `app/aphrodite/` içinde `socket/urllib/http/requests/ssl` yok (`test_no_network_imports`).
- **Pencere:** ekran boyunda değil, kedi boyunda; odak almaz (`WindowDoesNotAcceptFocus`, `WA_X11DoNotAcceptFocus`,
  `NoFocus`, `Tool`, üstte). Tıklama şekli `setMask` + `xshape.set_input_region` (X ShapeInput).
- **Sıkı pencere:** pencere her karede opak piksellerin sınır kutusu kadar (`setGeometry` tek çağrı); kare/maske bu
  kutuya göre kaydırılır. Fare bırakılınca input şekli yeniden uygulanır. Kullanıcı denemesinde geçti.
- **Sürükle-bırak (basit):** imleci izler, bırakınca ~300 ms'de zemine düşer, x bırakılan yerde kalır. Sevme Adım 10.
- **Çeşitlemeler (manifest v2 `variants`):** döngü çeşidi girişte ve her tur sonunda ağırlıklı (ilk 3, diğerleri 1).
  Yeni mikrolar; `*_watch` seyrek (≤ %10). Uykuda 3–10 dk'da bir poz değişimi (`sleep ↔ sleep_curl/sleep_side`),
  uyku bölünmez.
- **Yön serbestliği:** ayakta/yürürken boşta duruma geçmeden %50 `turn`.
- **Köşe oturuşu `sit_corner`:** yalnızca kenara ≤ 4 px; kenara yürür, sırtı kenara gelecek yöne döner.
- **Önden durumlar:** `loaf ↔ loaf_front ↔ sleep_front` (+ `knead`, `front_blink`, `front_slow_blink`); `view: front`
  aynalanmaz. Uykunun %30'u önden.
- Eksik kare adı → o durum/mikro devre dışı (çökme yok). Yer tutucu kareler (`app/assets/`) Stüdyo'nundur, dokunma.

## 2. Modül haritası (`app/aphrodite/`)
| Dosya | Ne |
|---|---|
| `sprites.py` | `Frame`, `Animation`, `Library(dict)` + `.variants`, `load_library`, `mirrored`, `mask_from_frame`, `frame_bbox`, `choose_variant` |
| `animator.py` | `Animator.play(anim, on_done, on_loop)`, `tick(ms)->bool`, `consumed_dx()`, `ms_to_next()` |
| `world.py` | `World(floor_y,left,right)`, `clamp_x` (kare sol kenarı), `clamp_anchor` (zemin noktası), `from_screen` |
| `window.py` | `CatWindow.show_frame(frame, x, floor_y)`; sinyaller `clicked, drag_started, dragged, dropped, entered, left` |
| `cat.py` | `Cat`: politika → animasyon → konum → pencere; zamanlayıcı yalnızca kare değişince; sürükle/düşüş; `pause/resume` |
| `states.py` | `STATES`, `SLEEP_STATES`, `SIDE_SLEEP`, `FRONT_STATES`, `GRAPH` (kenar = geçiş adı, `""` = animasyonsuz), `IDLE_ANIM`, `MICRO`, `ANIM_STATES`, `transition_of`, `path` (BFS) |
| `brain.py` | `Action(anim, duration_s, move_to_x, facing_left)`; `Brain(rng, needs, bounds, x, state, available)`; `next_action(now_s)`, `interrupt_pending`, `user_idle`, `user_returned`, `set_manual_sleep` |
| `needs.py` | `Needs` (0..1, 1 = ihtiyaç çok), `tick(needs, dt_s, activity)`; oran sabitleri başta |
| `idle.py` | `IdleWatcher` (Mutter IdleMonitor, 5 sn), `idle_changed(float)` |
| `persist.py` | `load_state`/`save_state` (`~/.config/aphrodite/state.json`, atomik; bozuk → `.bak`) |
| `autostart.py` | `enable/disable/is_enabled` (`~/.config/autostart/aphrodite.desktop`) |
| `tray.py` | `Tray`: Gizle/Göster, Uyut/Uyandır, Oturum açılınca başlat, Çıkış; yer tutucu simge (yoksa `tray_icon.png`) |
| `app.py` | normal çalışma: hepsini bağlar, 60 sn'de bir kaydeder, tek kopya kilidi |
| `__main__.py` | `--demo` (beyin + teşhis kaydı `/tmp/aphrodite-demo.log`), `--pace` (Adım 5 yürüme), `--seconds N` |
Kök `run.sh`: depodaki `.venv` ile başlatır (depoda henüz `.venv` yok).

## 2b. Adım 7 evre 1 (2026-12-11): gerçek kareler
- Stüdyo dalından (`b9b9e2f`) `app/assets`, `docs/sprite-format.md`, `studio/tools/check_assets.py`, `tests/test_placeholders.py` alındı (birleştirme yok): 67 anim, manifest v2.
- `states.py`: yeni durumlar `run`, `stalk`, `crouch`, `pounced` (yalnız av planı), `kneading` (= `knead_loop`); `stand→walk` artık `stand_to_walk`;
  `turn` = ayaktan ayakta (brain dönmeden önce `stand`'e geçer); `front_blink` sit_corner'dan çıkarıldı; `wall_scratch` yalnız kenarda (`_plan_scratch`).
- `sprites.py`: `Animation.track` (loaf_head_track). Tepsi simgesi `app/assets/tray_icon.png`.
- Eksik geçiş adı `Brain._transition_actions`'ta atlanır (anında geçiş sayılır): eksik kütüphanede de çökme yok.
- Hunt/run/loaf_head_track davranışı evre 2'de.

## 3. Son durum
- Son iş commit'i `e99276d`; `pytest` 64 test yeşil. Dal `main`'e birleştirilmedi, push yok.
- Boşta CPU %0,55 (5 dk, `/proc/<pid>/stat` farkı), bellek 89 MB (yer tutucularla).
- Kullanıcı denemeleri geçti: tıklama geçirme, sürükle-bırak, tepsi menüsü. Yeni v2/eki-2 adları ekranda görülmedi
  (yer tutucuda yok), yalnız testlerde.

## 4. Sıradaki adımlar
1. Gerçek karelerle Adım 7 birleştirme: Stüdyo kareleri `app/assets/`'e gelince `--demo` ile kullanıcı denemesi;
   süre/oran ince ayarı `needs.py`/`brain.py` sabitlerinde; CPU yeniden ölçülür.
2. Adım 9 mama/su (kaplar, `eat`/`drink` etkinlikleri `needs.tick`'te hazır), Adım 10 sevme (`clicked` sinyali hazır),
   Adım 11 ek hareketler, Adım 12 imleçle oyun.

## 5. Bilinen tuzaklar
- **GNOME 42 tıklama sorunu:** büyük pencerede bir kez tıklanınca input şekli yok sayılıyor → pencere hep sıkı kalmalı.
  Mutter pencereyi ekran altından taşırmaz (`show_frame` alt sınırı korur).
- **Yön dikişi:** `sit_to_corner`, `corner_to_sit`, `loaf_to_front`, `front_to_loaf` yandan bir pozla bağlanıyor ama
  `front` olduğu için aynalanmıyor → sola bakarken dikiş görünebilir. Karar bekliyor (aynalamak tek satır, `cat.py` `_play`).
- **Deneme yaparken** `XDG_CONFIG_HOME=/tmp/...` ver; yoksa gerçek `~/.config/aphrodite/state.json` ve autostart değişir.
- **İkinci kopya kilidi:** `aphrodite.lock` (kayıt klasöründe); normal çalışma ikinci kez açılmaz. `--demo` kilit kullanmaz.
- `pytest` kökten çalıştırılır: `/home/cihan/Desktop/claude/projects/Aphrodite/.venv/bin/pytest -q`.
- İletişim yönetici oturumu üzerinden; kullanıcıya doğrudan soru sorulmaz.

## 2c. Adım 7 evre 2–3 (2026-12-11): imleç avı, koşu, dinlenme %70, ihtiyaç modeli
- `app/aphrodite/hunt.py`: `CursorTracker` (yakın ≤300 px + 2 sn hareketsiz + "silahlı"), `is_caught`, `track_index/track_step` (loaf_head_track yön çizelgesi). İmleç verisi eski/değişmezse (QCursor yalnız XWayland üstünde güncel) av tetiklenmez: imlecin başlangıçtan ≥40 px oynayıp yeniden durması gerekir; her av/izlemeden sonra yine yeniden silahlanma gerekir.
- `Animator.play_track/set_track_target/release`: kafa takibi her 100 ms komşu kareye; taraf değişiminde önce yükseklik 0.
- `Brain.on_cursor` (Cat her tick'te `QCursor.pos()` verir) → av: ayakta/oturma/yürüme enerji ≥ %40 ise av; yatarken (`loaf`) her zaman kafa takibi, sonra olasılık = enerji (≥ %40) ile kalkıp avlanır. Av: yaklaş → dön → stand_to_stalk → stalk (16 px'lik parçalar, imleç her parçada okunur) → crouch (1–1,6 sn) → crouch_wiggle %70 → pounce → pounce_caught/missed. İmleç 430 px'ten uzağa giderse (stalk/yaklaşma sırasında) vazgeçer; çömelmişken vazgeçmez, ıskalar. Av enerji 0,05–0,06 harcar, keyif +0,08/+0,03. `brain.stats` sayaçları (hunts/caught/missed/runs).
- Koşu: uyanık ~30–60 dk'da bir (enerji ≥ %0,6): walk_to_run → run 5–15 sn → run_to_walk, %50 hayalî fareye atılma (ıska). Yürüyüşe %12 kısa hızlanma (brisk).
- Dinlenme ≈ %70: puanlar/süreler ayarlandı (stand 20–90 sn, walk 10–40 sn); 24 sa simülasyonda ~%74–77 (imleç yokken; imleç avları ekler). `test_calm_time_budget` 0,62–0,85 aralığı.
- `needs.py` yeniden yazıldı: hunger/thirst/toilet (1 = acil), energy (1 = dinç), mood (1 = keyifli); düzeyler hafif ≥0,35 / orta ≥0,60 / acil ≥0,85; üst sınır 0,95 (hasta olmaz); öncelik tuvalet > su > yemek > uyku; enerji < %10 → olduğu yerde uyur. `FEATURES = {bowls: False, litter: False}`: kap/kum çizimleri gelene kadar kedi bu ihtiyaçlar için özel bir şey yapmaz. `catch_up(needs, elapsed)` açılışta kapalıyken geçen süreyi işler (kayıtta `saved_at`, `needs_version`=2; eski kayıtlar sıfırlanır, konum/yön korunur).
- Ölçüm (gerçek ekran, 25 sn): boşta CPU ≈ %1,1; bellek ≈ 200 MB (önceki 89 MB: 67 animasyon + aynalar) — bellek izlenmeli.
- Testler: 83 geçti (`tests/test_hunt.py`, `tests/test_needs.py` yeni).
- Bilinen: yakalama y-toleransı 110 px (imleç zeminden daha yüksekse ıska); `wall_scratch` ~6 px boşluk; imleç verisi yalnız XWayland pencereleri üstündeyken.

## 2d. Düzeltmeler + tırnak ihtiyacı (2026-12-11)
- **Demo'da loaf'ta takılma:** hata kenar eksikliği değildi; loaf beklemesi 1–6 dk, demo 2,5 dk sürdüğü için hiç çıkamadı (ayrıca
  `Needs(energy=0.05)` yeni anlamda "bitkin" demek). Çözüm: `Brain.dwell_scale` (demo 0,1) + demo ihtiyaçları `energy=0.8, claws=0.5`,
  tırnak demo'da 120× hızlı. Test: `test_leaves_loaf_within_demo_actions`.
- **İniş y'si:** `step_lift` geri çağrıyı render'dan önce çağırıyordu → günlük eski pencere konumunu (964) yazıyordu; gerçek konum doğruydu.
  Artık önce `_render()`. Test: `test_landing_callback_sees_final_window_position`.
- **6. ihtiyaç `claws`:** ~6 sa'da "orta"ya çıkar; orta/acil olunca kedi en yakın kenara yürür, `wall_scratch` oynar (sıfırlar). Öncelik:
  tuvalet > su > yemek > uyku > tırnak. Kayıtta `claws` var (eski kayıtta yoksa varsayılan 0,1). Rastgele nadir törpüleme duruyor.
- **Sürükleme kancası:** `Cat.drag_pose(vx)` boş; `drag_scruff` çizimi gelince eğim seviyesi buradan seçilir.
- Testler her zaman repo kökünden: `.venv/bin/python -m pytest tests` (87 geçiyor).
- **Bellek (2026-12-11):** kareler görünen piksel kutusuna kırpılıyor (`Frame.ox/oy/fw/fh`; `ax/ay` tam kare koordinatında kalır; pencere ve ayna buna göre) + yüklemeden sonra `malloc_trim`. Gerçek uygulama `--demo` RSS: ~200 MB → ~120 MB (yalnız birkaç ayna yüklüyken). Tüm animasyonların aynası yüklenirse +~40 MB (en kötü ~160 MB; ayna isteğe bağlı üretilir).

## 2e. Yumuşak hareket + diğer uygulamalarda girdi donması (2026-12-11)
- **Düşük yenileme:** neden = yürüme/koşma x'i karenin ms'sine (83/67 ms) bağlı tick'te, kare başına dx (2/4 px) sıçramasıyla
  ilerliyordu (~11–15 Hz). Çözüm: `Animator.smooth_dx()` karenin dx'ini süresine yayar, `Cat._x_rem` kesri biriktirir, hareket
  ederken tick `MOVE_TICK_MS=33` (~30 Hz, `Qt.PreciseTimer`). Ölçüm (ekransız): yürüme 10,7 → 23 x-değişimi/sn (24 px/sn ile uyumlu),
  koşu 14,7 → 34. Sürekli yürüme işlemcisi %2,9, `--demo` ~%1,5, duran kedi yavaş tick (değişmedi). 16 ms denendi: %5 → tutmadı.
- **Girdi donması (kanıtlanmadı):** Claude uygulaması yerel Wayland istemcisi, kedi XWayland penceresi. Şüphe: imleç duruyorken pencere
  imlecin altında/yanında geometri+giriş bölgesi değiştirince Mutter imleç odağını kedi yüzeyinde tutuyor. Denetimler: `grabMouse`
  hiçbir yerde yok; X giriş şekli (XShapeGetRectangles) demo boyunca örneklendi: dikdörtgenler hep pencerenin içinde (~3400 px² opak alan).
  Önlem: av/koşu (`Brain.passive`) sırasında giriş bölgesi boş (`CatWindow.set_click_through`). Donma yeniden üretilemedi → kullanıcı denemeli.
- **Günlük:** varsayılan seviye WARNING; `--verbose` INFO. `--demo` yalnız dosyaya yazar (terminal akışı yok).

## 2f. Mama/su kapları, yeme-içme, tepsi, durum paneli (2026-12-11)
- **Varlıklar:** stüdyo dalından `app/assets` (kaplar 7 palet, eat/drink/wait animasyonları) alındı; birleştirme yok.
- **Kap modeli** `props.py` (`Bowls`: konum, mama/su doluluğu 0..1, palet; `state()` empty/half/full; `stand_spot()`): mama kabı `x`, su kabı `x+48`;
  kedi mamaya sağa bakarak `x-44`'te, suya sola bakarak `x+92`'de durur. Varsayılan konum ekranın sağına yakın (`world.right-170`), kayıtta `bowls`.
- **Pencereler** `propwin.py` (`BowlViews`): her kap için arka + ön katman, küçük tıklama geçiren XWayland penceresi. Sıra: arka → kedi → ön
  (`views.show(); cat.start(); views.show_front()`; `xwininfo -root -tree` ile doğrulandı). Su parıltısı 700 ms zamanlayıcıyla, yalnız çok kareli durumda.
- **Davranış** (`Brain._plan_meal/_meal_step`): su/mama "orta"+ ise (öncelik su > mama) kaba yürür → `stand_to_eat|drink` → `eat|drink` döngüleri
  (her döngü ≤6 sn, kabı ve ihtiyacı düşürür; ihtiyaç ≤0,10 ya da kap boş olunca `*_to_stand`). Kap boşsa oturup `sit_wait_bowl`/`sit_idle`
  (3 tur), sonra 15–25 dk vazgeçer; `Brain.on_refill(kind)` vazgeçmeyi siler ve kesinti ister → hemen gider. `FEATURES["bowls"]=True`, litter False.
- **Tepsi:** Durum · Mama koy · Su koy · Kap rengi (7 palet, radyo; seçim kayıtlı). **Durum paneli** `panel.py`: 6 çubuk, Türkçe etkinlik, günün avları,
  "N. gündür birlikte" (`journal.py`, kayıtta `first_run`/`daily`), ruh hâline göre yüz kırpığı (loaf_front/front_slow_blink/sleep_front), düğmeler.
  Yalnız açıkken 1 sn'de bir güncellenir.
- Ölçüm (gerçek çalışma, panel kapalı): işlemci ~%1, bellek ~125 MB. 102 test geçiyor.
- Bilinen: kum kabı (litter) yok → "Kumu değiştir" pasif. Kap sürükleme yapılmadı (kolay değildi: konum şimdilik yalnız kayıt dosyasından).

## 2g — Katman sırası, seviye çubuğu, sürükle-bırak, ayar
- Katman: kedi her zaman tüm kap pencerelerinin üstünde (`apply_layers` in `app.py`); yalnız kapta eat/drink animasyonlarında sandviç (arka < kedi < ön, `BowlViews.raise_front`).
- Bırakma: tutulunca `Brain.on_grabbed()` zinciri/avı/öğünü iptal eder; inince `on_dropped(x)` beyin x'ini bırakılan yere alır, taze eylem seçilir (`tests/test_drop.py`). `drag_scruff` gelince tutma her durumda (yerken de) onu oynatır.
- Seviye çubuğu: `propwin._Bar` (20×3 px + çerçeve, palet rengi = kabın en sık opak pikseli). Kedi yerken/içerken ya da imleç kabın üstündeyken görünür. Hover için arka katmanın girdi bölgesi yalnız kabın opak pikselleri (tıklamayı arkadaki pencerelere geçirmez; yalnız enter/leave kullanılır).
- Ayar: HUNGER_RISE 1/10 sa, THIRST_RISE 1/7 sa; EAT_FALL 1/10, DRINK_FALL 1/8 (yeme ≤ ~8,5 sn, içme ≤ ~6,8 sn); kap tüketimi 1/30 ve 1/25 sn⁻¹.

## 2h — Ense tutma, kum kabı, hızlı dolum, panel temaları (2026-12-11)
- **drag_scruff / scruff_land** (`f377068`): tutma her durumda ense çapasıyla oynar; hıza göre yatma düzeyi; iniş → `stand_idle` → beyin.
- **Kum kabı** (`185ae13`, `props.py` `Litter`, `propwin.LitterView`): iki tip (açık `prop_litter_box`, kapaklı `prop_litter_hooded`), 3 palet (gri/bej/nane), tepsi "Kum kabı" + "Kum temizle", kayıtta `litter`.
  Tuvalet önceliği: uyku > tuvalet > su > mama > tırnak. Açık: ±69 px'ten `litter_in → litter_squat → litter_cover → litter_out`; kapaklı: ±92 px'ten `litter_hooded_in → wait (2–3 sn, kap `wobble`) → litter_hooded_out`
  (çıkışta `Action.teleport_x` + yön çevirme, 130 px yürür; kap sağdan gelince aynalanır). Kullanılmış kap temizlenene kadar yeniden kullanılmaz. `litter_hooded_wait` sentetik (`load_library`).
- **Hızlı dolum** (`07ab90b`, `propwin.RefillViews`): "Mama koy/Su koy/Kum temizle" → `prop_refill_*` en üst katmanda oynar, kap `fill_at` karesinde dolar; kapaklı kutuda animasyon yok, doğrudan temiz. Mini oyun + mama çuvalı envanteri sonraya (anında dolum yedek kalacak).
- **Panel temaları** (`7457418`): `panelthemes.py` — veri (`PanelData`, `build_data`, `diary_lines`, `card_badges`) çizimden ayrı; üç görünüm `retro` / `diary` / `card` (yalnız `PanelData` okur).
  `StatusPanel.set_theme`, tepsi "Panel stili", kayıtta `panel_theme`. `Journal` günlük `meals/drinks/litter` sayar. Yeni tema = `ThemeView` alt sınıfı + `VIEWS`/`THEMES` kaydı.
- Test: 125 geçiyor. Ölçüm: demo sırasında (kedi hareketli, panel kapalı) işlemci ≈ %3, bellek ≈ 141 MB; panel zamanlayıcısı yalnız açıkken çalışır. Boşta (uyuyan kedi) ölçümü yapılmadı; önceki ölçüm ~%0,5–1.

## Çalışma alanı hatası: zamana bağlı engel (2026-12-11)
A+noshape ve A+noprops: geçiş başta engelli, sonra çalışıyor. Teşhis bayrakları eklendi: `freeze` (kedi penceresi ilk karede donar), `noraise` (raise_ atlanır), `count` (saniyelik çağrı sayaçları stderr'e). Ölçüm (`count`): ilk ~6 sn setGeometry 3–10/sn, raise 1–2/sn, prop.setGeometry/input_region birkaç kez; sonra setGeometry/raise ≈ 0 ama mask+ShapeInput her saniye 6–10 (animasyon kareleri, uyurken de).
Sonuç (freeze/noraise/freeze,noshape hepsi aynı: ~3 sn engel sonra serbest) → hareket/raise/şekil sebep DEĞİL, başlangıca özgü. xprop: tüm pencerelerde DEMANDS_ATTENTION açılışta konuyor ve hiç temizlenmiyordu (startup id yok). Yapılan: `make_sticky` artık varsayılan (kedi, kap, dolum, panel: _NET_WM_DESKTOP=0xFFFFFFFF) ve DEMANDS_ATTENTION'ı 0,3/0,8/1,5/3 sn'de temizler; anahtarlar `nosticky`, `keepattn`. xprop: t+1 sn'de hâlâ dikkat, t+4 sn'de temiz+STICKY. Doğrulama kullanıcıda: engel hâlâ ~3 sn sürüyorsa sebep başka (Mutter yeni pencere odak işleme).

## Katman sırası: kedi kapların arkasından geçer (2026-12-11)
Varsayılan kip "behind": kedi en altta, kap/kum kabı pencereleri (arka sonra ön, sonra seviye çubukları) üstünde. Yeme/içme (`EAT_KIND`) ve kum kabı kullanımı (`litter_*`, `litter_hooded_wait` hariç) "sandviç": arka < kedi < ön. `app.layer_mode_for(anim)` bunu seçer (test: tests/test_layers.py); kip değişmedikçe yeniden dizme yok. Önemli bulgu: GNOME 42/XWayland Qt `raise_()`'i bu pencerelerde YOK SAYIYOR (yığın sırası hep oluşturma sırası kalıyordu; sandviç de bu yüzden tesadüfen vardı). Çözüm: `winflags.x_raise` = EWMH `_NET_RESTACK_WINDOW` (kaynak=pager), kalıcı X bağlantısı, odak çalmaz. Pencereler eşlendikten sonra sıra 0,5 ve 1,5 sn'de yeniden kurulur (açılışta/gösterimde). Doğrulama: `_NET_CLIENT_LIST_STACKING` ile (behind: kedi ilk; yeme/litter: kedi ortada).
Demo: cd app && QT_QPA_PLATFORM=xcb ../../../Desktop/claude/projects/Aphrodite/.venv/bin/python -m aphrodite --demo

## main'e birleşti (2026-12-11)
Kullanıcı hepsini denedi ve onayladı. Stüdyo (7906938) ve bu dal `main`'e birleştirildi (68c706b, çakışma yok; 160 pytest, 42 node, check_assets TAMAM). Bir sonraki görevden önce `git merge main`.

## Kırmızı ihtiyaçta kaba koşma (2026-12-11)
- Açlık/susuzluk kırmızıyken (`needs.level == 3`) o kap doldurulunca kedi **koşarak** gider (`brain._run_to`, `_plan_meal`);
  kırmızı değilse yürür. Hızlı dolum, mini oyun ve kapta bekleyip dolunca gitme aynı yolu (`_plan_meal`) kullanır.
- Kırmızıyken dolum sesinde kısa "!" balonu (`brain.on_alert` → `director.trigger("exclaim")`, `app.py`).
- Kenar durumlar: uyurken önce uyanma zinciri sonra koşu; kabın yanındaysa koşu yok; mesafe < ~170 px ise yürür
  (`RUN_*` sabitleri, geçiş animasyonlarının kat ettiği yol hesaba katılır → kabın önünde tam durur, aşmaz); boş kapta koşu yok.
- Testler: `tests/test_run_to_bowl.py` (10). Toplam 170 yeşil.
- Deneme: `cd app && ../.venv/bin/python -m aphrodite --demo` → mama kabı boş başlar, açlık ~1 dk'da kırmızıya çıkar;
  kedi kapta oturup beklerken tepsiden **Mama** (hızlı) ya da **Mama koy…** → kedi koşarak gelir, "!" balonu çıkar.

## Av: "değdi ama ıska" hatası (2026-12-11)
- Kök neden: sonuç (yakaladı/ıskaladı) atılış BAŞLAMADAN, o an örneklenen imleç konumu + tahmini konma noktasıyla
  belirleniyordu; atılış ~yarım sn sürerken imleç azıcık kıpırdasa ya da pati aralığı (22–68 px) darsa, ekranda patinin
  değdiği imleç "ıska" sayılıyordu.
- Düzeltme (`brain._hunt_step`): "pounce" yalnız atılışı kuyruğa koyar; sonuç atılış BİTİNCE (kedi gerçekten konduğunda,
  imlecin o anki yeriyle) verilir. Aralık genişletildi: `CATCH_NEAR=6`, `CATCH_FAR=76`, `CATCH_MAX_HEIGHT=120` (`hunt.py`).
- Testler: `tests/test_hunt.py` sonuna 5 test (iki yön, atılışta kayan imleç, uzak, arkada). Toplam 175 yeşil.
- Deneme: `cd app && ../.venv/bin/python -m aphrodite --demo`, kedi ayaktayken/otururken imleci kediden ~200 px
  ileri götürüp 2 sn kıpırdatma; kedi sinsileyip atılır. Patinin değdiği yere imleci tutunca `pounce_caught`
  (panel/günlükte "yakaladı") gelmeli.

## Koşma eşikleri değişti (yönetici, a293e51, 2026-12-11)
- Kullanıcı raporu: panel 0,60'ta kırmızı gösteriyor ama koşma düzey 3'ü (0,85) bekliyordu.
- Yeni kural: kap doldurulunca ihtiyaç ≥ 0,40 ise (`RUN_NEED_AT`) "acele" (`_rush`, `_plan_meal`'de tüketilir): "!" + koşu,
  yemek eşiği 0,60'ın altında bile. Zaten dolu kaba kendiliğinden gidişte ihtiyaç ≥ 0,80 (`RUN_FULL_BOWL_AT`) ise koşar, değilse yürür.
- 180 test yeşil.

## Acele düzeltmeleri + ekranda doğrulandı (yönetici, f47d4e8 + 6f9eca3, 2026-12-11)
- Kullanıcı kaba koşmayı gerçek ekranda doğruladı.
- `f47d4e8`: acele varken `on_refill`, boş kaba yürümekte olan kediyi keser.
- `6f9eca3`: acele edilen kap `_choose`'da ilk planlanır (kum ve öbür kaptan önce); mevcut öğün öbür türdense `on_refill` yine keser.
  Demoda görülen kök neden: tuvalet 0,7 olduğu için kedi önce kum kabına yürüyordu.
- 182 test yeşil.

## Adım 7 kapanışı: varlık temizliği ve performans (2026-12-11)
- Silindi (kum kabı için kullanılmayan kap paleti PNG'leri): `prop_litter_box_{ahsap,hardal,klasik,koyu,lila,mercan,pastel}.png`.
  Kalan: gri, bej, nane + `prop_litter_box.json`. `propwin.py` kum kabında kendi varsayılanını (`default_palette`=gri) verdiği için
  eksik palet yedeği (props.py `load_prop`) hâlâ dosya buluyor.
- Tamlık: manifestteki 82 animasyonun hepsinin PNG+JSON'u var; `tools/make_placeholders.py` çıktısıyla bayt bayt aynı olan
  dosya yok (yer tutucu kalmadı); manifestte geçmeyen yetim yalnız `tray_icon(.png/_22.png)` (gerçek simge, kullanılıyor).
- Performans (gerçek uygulama, `--demo` değil; XDG ayrı, 60 sn örnek, /proc CPU tikleri; 1 çekirdeğin yüzdesi):
  uyuyan kedi %1,4–1,6 (ilk pencere %2,2, uykuya yatarken) · varsayılan açılış (kedi yürüyüp dinleniyor) %2,4–4,6 ·
  `--demo` (koşu, yeme, kaplar, balonlar) %4,4–7,9. RSS 144–150 MB.
- Profil (30 sn, varsayılan açılış, cProfile): ~20 Hz zamanlayıcı; en büyük Python kalemleri `xshape.set_input_region`
  (298 çağrı, %39 cat tick'i), `QCursor.pos` (619 çağrı, 0,4 ms/çağrı X turu), `_apply_mask`, `_alpha_bbox`.
  Yürürken/koşarken ~30 Hz kare akışı bütçeyi aşıyor; uyku/dinlenme hedefin (<%2) altında.
  Öneri (davranışı değiştirmez, yapılmadı): set_input_region'ı yalnız şekil/konum değişince çağır (şu an her karede),
  QCursor.pos'u yürürken 10 Hz'e seyrelt (av/izleme dışında).

## Performans düzeltmesi (2026-12-11)
- `xshape.set_input_region`: aynı şekil tekrar gelirse X'e gitmez (`_last`; `force=True` ile zorlanır, `window._apply_mask`
  force yolunda kullanır). `cat._feed_cursor`: av/izleme/sürükleme yokken imleç `QCursor.pos` ~10 Hz (`CURSOR_IDLE_S`).
- Ölçüm (önce → sonra, %1 çekirdek, 10 sn pencereler): uyku 1,4–1,6 → 1,5–1,9 (fark yok) · varsayılan: dinlenirken 1,7,
  yürürken 5,6 (öncekinde 2,4–4,6 karışık; etkinliğe göre değişiyor, kıyas gürültülü) · demo 4,4–7,9 → 4,4–7,2.
  Sonuç: kazanç ölçülebilir değil; asıl maliyet Python dışı (Qt çizim + X yazma, yürürken ~30 Hz kare).
  Daha fazla kazanç için yürürken kare hızını düşürmek gerekir (görünür davranış değişikliği: kullanıcı kararı).

## `--move-hz N` (2026-12-11)
- Yürürken/koşarken zamanlayıcı ve pencere taşıma hızı CLI bayrağıyla ayarlanır: `python -m aphrodite --move-hz 20`
  (varsayılan 0 = `MOVE_TICK_MS` = 40 ms = 25 Hz; kullanıcı 20 Hz kesik, 25 Hz akıcı buldu). `Cat.move_tick_ms`; px/sn aynı kalır (`smooth_dx` süreye yayar), yalnız adımlar
  büyür. Dinlenme/uyku davranışına dokunulmaz. Alt sınır 10 ms.
- Ölçüm (sürekli yürüyen kedi, 5×16 sn, %1 çekirdek): varsayılan 5,56 · 20 Hz 3,94 · 15 Hz 4,16 (20 ile 15 arası fark gürültü içinde).

## Seviye çubuğu yerken gizlenir (2026-12-11)
- `BowlViews._update_bars`: çubuk artık yalnız imleç kabın üstündeyken görünür; kedi o kapta yiyor/içiyorsa
  (`active`: stand_to_eat/eat/eat_to_stand ve su karşılıkları) o kabın çubuğu gizlenir, kedi gidince (imleç hâlâ üstündeyse) geri gelir.
  Eskiden `active` çubuğu GÖSTERİYORDU ve yüzü kapatıyordu. Başka hiçbir şey değişmedi. Test: `test_bar_color_and_hover_region`.
- 25 Hz varsayılan ölçümü (sürekli yürüyen kedi, 5×16 sn): %5,18 (aynı yöntemle 30 Hz %5,56, 20 Hz %3,94, 15 Hz %4,16; ölçüm gürültüsü ~±0,7).

## Durum paneli hızlı doldurunca kapanmasın (2026-12-11)
- Koddaki hiçbir yol paneli gizlemiyor (düğmeler yalnız `feed_requested`/`litter_requested` yayar; çevrimdışı ortamda tıklama sonrası panel açık kalıyor).
  Kapanma büyük olasılıkla pencere yöneticisi kaynaklı (spontan gizleme). `StatusPanel.hideEvent`: olay `spontaneous()` ise panel 1 sn'de en fazla
  bir kez kendiliğinden yeniden açılır; `hide()`/tepsi ile kapatma spontan olmadığı için kalıcı. Üç tarz (A/B/C) aynı `StatusPanel` sınıfını kullanır.
  GERÇEK ekranda doğrulanmadı: kullanıcı denemeli. Hâlâ kapanırsa `APHRODITE_AB` ile ya da stderr'e hideEvent izi basarak nedene bakılmalı.

## Durum paneli sürüklenir (2026-12-11)
- `StatusPanel`: boş yerinden sol tıkla sürüklenir (`mousePress/Move/Release`), ekrana sığdırılır (`_clamp`), bırakınca `moved` → `save()`;
  konum `state.json` içinde `panel_pos: [x, y]` (yoksa varsayılan sağ alt: sağdan 24, alttan 140). Yüklemede ekran dışıysa `target_pos()` sığdırır.
  `show_panel()` kayıtlı konuma açar (app'teki `show_status` onu kullanır). Test: `test_panel_drag_clamps_and_remembers_position`.

## Minimal kip (2026-12-11)
- Tepsi: "Panel: kenara gizle (minimal)" (işaretli kutu; kayıtta `panel_minimal`). Açıkken panel gizlenir, sağ ekran kenarında 6×56 px'lik
  şerit (`_Tab`, panelin tarz rengi: retro #9be8ff / diary #b9a67f / card #a493d1, odak almaz, tüm çalışma alanlarında) kalır; y = panelin
  kayıtlı y'si + 16. İmleç şeride değince (`enterEvent`, kutulama yok) panel kenara yapışık açılır (`WA_ShowWithoutActivating`: odak çalmaz);
  imleç panelden çıkınca 600 ms sonra kapanır (panel `leaveEvent` → tek atımlık zamanlayıcı; fare düğmesi basılıyken/sürüklerken/imleç hâlâ
  içindeyken kapanmaz, yeniden dener; imleç hiç girmezse 1,2 sn). Kenarda sürükleme yalnız dikey; bırakınca şerit de oradaki y'ye taşınır, `panel_pos` kaydedilir.
  Tepsi "Durum" öğesi minimal kipte de paneli açar/kapatır. Sorgulama/boşta CPU: yalnız olay + tek atımlık zamanlayıcı (sürekli yoklama yok).
  Spontan-gizleme korumasından (hızlı doldur) minimal kip muaf. Test: `test_minimal_mode_tab_open_hide_and_vertical_drag` (3 tarz).
  Gerçek ekranda denenmedi.

## "Hepsini doldur" + spontan-gizleme korumasının geri alınması (2026-12-11)
- Yönetici düzeltmesi: kapanan şey durum paneli değil, TEPSİ menüsüydü (GNOME AppIndicator menüyü DBusMenu ile kabuk çiziyor, açık tutulamaz).
  `StatusPanel.hideEvent` yeniden-açma koruması KALDIRILDI (çalışma alanı değişimi/küçültmede spontan gizlemeyi bozabilirdi). 25 Hz varsayılan kaldı.
- Tepsi → Hızlı doldur → en üstte "Hepsini doldur" (`fill_all_requested`): mama hemen, su 0,9 sn, kum temizliği 1,8 sn sonra (her biri kendi
  animasyon/sesiyle, `feed`/`clean_litter` yolu; koşarak gitme `on_refill` ile her zamanki gibi). Test: `test_tray_fill_all_item_is_first_in_quick_menu`.
  Not: önceki "Panel hızlı doldurunca kapanmasın" HANDOFF notu geçersiz (panel sorunu yoktu).

## Minimal kip: kapanma yoklamayla (2026-12-11)
- Gerçek ekranda leaveEvent XWayland'de gelmiyordu → panel açık kalıyordu. `enterEvent/leaveEvent` mantığı kaldırıldı; yerine panel AÇIKKEN
  200 ms'lik zamanlayıcı (`_hide_timer`, `_poll`): imleç (`QCursor.pos`) panelin 12 px payıyla dışında ≥600 ms ve fare düğmesi basılı/sürükleme yoksa
  `hide()` (log: "panel: minimal kip, imleç dışarıda -> gizlendi"). İmleç hiç içeri girmediyse (tepsiden açıldı) 3 sn süre tanır.
  Kapanınca (`hideEvent`) zamanlayıcı durur; kapalıyken sıfır maliyet. Testte imleç `_cursor_pos` ile taklit edilir.

## Minimal kip: melez kapanma (2026-12-11)
- Gerçek ekranda `QCursor.pos()` imleç XWayland penceresinin dışına çıkınca donuyor (hunt.py notu) → yalnız geometri yoklaması yetmedi.
  `_poll` (200 ms, yalnız panel açıkken) şimdi üç yoldan kapatır, INFO log "panel: minimal kip, gizlendi (<yol>)":
  `leave` = `QWindow` düzeyindeki Leave olayı (panel `eventFilter`, `showEvent`'te `windowHandle()`'a kurulur) + 600 ms (Enter iptal eder);
  `frozen` = `QCursor.pos` ≥2,5 sn değişmedi (sabit duran imleç de kapatır; hareket sayacı sıfırlar);
  `outside` = imleç panelin +12 px dışında ≥600 ms. Düğme basılı/sürükleme varken hiçbiri kapatmaz; tepsiden açılışta imlece 3 sn süre.
  Testler: `test_minimal_closes_on_window_leave_and_enter_cancels`, `test_minimal_closes_when_cursor_frozen_but_not_while_dragging`.

## UI metinleri İngilizce (2026-12-11)
Depo herkese açık olduğu için kullanıcıya görünen bütün metinler İngilizceye çevrildi: tepsi menüsü, panel (3 tarz), etkinlik cümleleri, defter cümleleri, rozetler, kap/kum kabı adları (`manifest.json` + `studio/tools/props.py`), autostart `.desktop`, argparse `help=`, çalışan-zaten uyarısı, `run.sh` mesajı. Kod yorumları ve log mesajları Türkçe kaldı. Kedinin adı "Afrodit" olarak korundu (README ile aynı). Yeni commit mesajları İngilizce.

## Draggable bowls (Step 9 closing, 2026-12-12)

- Food, water and litter windows can be dragged horizontally with the left mouse button (y stays on the floor). A drag starts after 4 px (`DRAG_PX`), a short click behaves as before.
- Model: `Bowls.x` (food) + `water_dx` (water offset, default `WATER_GAP`=48), so old saves still load. `props.clamp_drag` clamps to the usable area and keeps order-preserving spacing (bowls `BOWL_GAP`=48, litter `LITTER_GAP`=130). `layout_ok` validates a saved layout; invalid/off-screen -> defaults.
- Persistence: `bowls.to_dict()` (incl. `water_dx`) and `litter.to_dict()` saved to state.json on drag release.
- Brain: `on_prop_moved(kind)` drops the current queue via a stand transition and sets `_replan`; when the queue drains `_plan_meal`/`_plan_litter` runs again toward the new spot. Litter drag is ignored while the cat is in a litter state.
- Tests: `tests/test_prop_drag.py` (10). Total 199 passed.
- Idle CPU (isolated run, settled): about 1.6-1.7%, same as before.

### Drag fix: bowls may pass each other (2026-12-12)

- While dragging, `clamp_drag` only clamps to the usable area; the item follows the cursor freely over/behind others.
- On release `snap_free` keeps the spot if free, else snaps to the nearest free x (the side closer to the drop point; other side if no room; start x if nothing fits). Any order of food/water/litter is reachable (negative `water_dx` = water left of food; `stand_spot` already handles the sides).
- New test flag: `python -m aphrodite --hungry` (works with or without `--demo`): very hungry + energetic, bowls full, cat starts at the left edge, so she walks to the food bowl immediately. Use it to test "move the bowl while she walks to it".
- Tests: 13 in `tests/test_prop_drag.py`, 202 total.

## Showcase mode (2026-12-12)

- Tray: "Show all animations" / "Stop showcase". `app/aphrodite/showcase.py`: `build_order` (groups: walking/running, sitting, lying/sleeping, grooming, front view, eating/litter, hunting, petting, then "other"; every manifest animation exactly once, tracked ones skipped), `ShowcasePolicy` (Cat's policy; inserts state-graph transitions between poses; loops play 3 s; calls `on_finished` at the end), `Showcase` (start/stop: swaps `cat.policy`, `cat.pinned`, re-syncs the brain on stop).
- Cat stays in place: `Cat.pinned` zeroes the walk displacement (treadmill). Needs frozen (`on_tick` guard), journal not fed, brain untouched. Current name: tray tooltip + log + status panel.
- Ends on: cat click, grab, tray item, hide/sleep, or after the last animation.
- Tests: `tests/test_showcase.py` (6).

## Step 10 petting (2026-12-12)

- States: new `pet` state; `sit -> pet` = `sit_to_pet`, `pet -> sit` = `pet_to_sit`, loop `pet_purr` (`IDLE_ANIM["pet"]`); `head_rub` is a special sit micro (`SPECIAL_MICROS`). `pending_step10` skip removed from `tests/test_states.py`.
- Brain: `on_pet(now_s)` (called from `on_cat_clicked` in app.py, not during showcase; heart balloon unchanged). Standing/walking/sitting/loaf/corner -> `_plan_pet`: path to sit + `sit_to_pet`, then `pet_purr` for 4-8 s, then `_choose` queues `pet_to_sit`. Repeated clicks add 2-4 s, capped at 20 s total. Sleeping -> normal slow wake chain (no instant pet). eat/drink/litter/run/hunt/ambush -> ignored. Grab cancels. Activity `pet` raises mood (needs.tick); panel says "being petted".
- `head_rub`: while sitting with the cursor resting within 140 px for 3 s; cooldown 3-7 min, 50 % chance -> a few times an hour at most. Checked before the hunt trigger.
- Tests: `tests/test_petting.py` (12). Total 220 passed. Idle CPU (isolated offscreen --demo, settled): ~1.0 %.

## Status panel: minimize button + stay-open fix (2026-12-12)

- Tray click now opens only the full panel (`show_status`: if the edge strip exists it is removed first; click again closes). Two small buttons in the panel's top-right corner (themed with `view.btn_css`): `-` minimize (panel hides, strip appears; `minimal_changed` syncs the tray checkbox + state.json) and `x` close (`close_panel`: no panel, no strip, minimal off). When the panel is slid out from the strip the first button shows `[]` = restore (strip removed, panel stays). Tray menu item "Panel: tuck into edge" still works.
- Slide-out collapse bug: the "frozen cursor" rule (QCursor.pos unchanged 2.5 s) closed the panel while the cursor merely rested on it. Now `_hover` (window Enter/Leave, plus `underMouse()`) keeps it open, and a frozen position inside the panel's own geometry never counts; the panel closes ~0.6 s after the real Leave event (or when the cursor is outside / frozen outside).
- Tests: 3 new + 1 adjusted in `tests/test_panel.py`; 223 total.

## Language switch (TR / EN)
- `app/aphrodite/i18n.py`: `STRINGS["en"|"tr"]`, `tr(key, **fmt)`, `trn` (plural), `upper` (Turkish-aware), `set_lang/get_lang`. English is default and fallback; missing key → key itself.
- Two 16x11 pixel flags (`app/aphrodite/flags.py`, drawn in code) at the top-right of the panel header, left of `-`/`x`; active one framed, other dimmed. 4x preview: `docs/flags-preview-4x.png`.
- Switching: `StatusPanel.language_requested` → `app.change_language` → `tray.retranslate()` + `panel.retranslate()` + save (`lang` in state.json). Theme names/FIELDS/THEMES hold i18n keys now.
- Not translated (data from manifest / ids): bowl colors, litter box names, showcase animation names, tray tooltip "Afrodit".
- Tests: `tests/test_i18n.py` (key parity, tray switch, panel switch, persistence). Suite: 229 passing.

## Minimal panel not collapsing (fix)
- Root cause: `_poll` returned early whenever `_hover` (set by window Enter) or `underMouse()` was true. If Enter arrived but Leave never did (XWayland / widget swap under the cursor), the flag stayed stuck and the panel never closed.
- Fix: if the flag says hovered but `QCursor.pos()` is outside `frameGeometry()`, the flag is cleared and the 600 ms leave timer starts. A frozen cursor (stuck *inside* the geometry) still counts as hovering, so the panel stays open while the cursor really is over it. Test: `test_minimal_closes_when_enter_seen_but_leave_never_delivered`.

## Snappy minimal-panel collapse
- Timings: window Leave → collapse after `HIDE_DELAY_MS`=150 ms (cancelled by Enter); outside-geometry rule 150 ms; frozen-cursor rule `FROZEN_S`=0.8 s but only when the frozen position is outside `frameGeometry()` (resting on the panel keeps it open); poll interval 100 ms (worst case ≈ 250 ms after Leave).
- Leave events from child widgets (buttons/flags) are ignored: the filter only reacts to the panel's own QWindow. Test: `test_minimal_snappy_timings_and_child_leave_ignored`.

## Minimal panel: underMouse removed + debug log
- Hypothesis fixed: on Wayland the pointer leaves onto a native surface, `QCursor.pos` freezes on the panel edge (inside `frameGeometry`) and `underMouse()` stays sticky, so the keep-open check never failed. Now keep-open = no Leave since last Enter AND (`_hover` or pos strictly inside). `underMouse()` is no longer used. Window Leave sets `_hover=False, _left=True` and starts the 150 ms timer even if pos is frozen inside; moving the cursor inside the panel afterwards clears `_left`.
- Debug: `APHRODITE_DEBUG_PANEL=1` writes every poll and window/widget Enter/Leave to `~/.config/aphrodite/panel-debug.log` (off by default; `panel.dbg`).
- Tests: Leave with frozen-inside pos collapses; sticky underMouse doesn't keep open; debug log on/off.

## Minimal panel: edge-freeze heuristic + tuck button
- Debug log showed: on GNOME Wayland/XWayland leaving the panel without a button held sends NO window Leave and `QCursor.pos` freezes inside the panel near the crossed edge. So no event fix exists.
- Heuristic (xcb only, `edge_heuristic_enabled()`): cursor unchanged ≥ `EDGE_FREEZE_S`=0.4 s and strictly inside the panel within `EDGE_BAND`=40 px of its left/top/bottom edge → collapse (`why=edge-freeze`). Frozen deeper inside = keep open; moving = keep open. Leave path (button held) unchanged. Skipped while a button is held / grace.
- `btn_tuck` (`-`, header, only in minimal mode, left of `[]`): `tuck()` hides the panel back to the strip immediately. In normal mode `-` still minimizes. Header layout is in `_layout_header()`.
- Debug log (`APHRODITE_DEBUG_PANEL=1`) kept.
