# CLAUDE.md — Proje Rehberi (Aphrodite)

Bu dosyayı her oturumun başında oku. Projenin amacı, kararlar ve nasıl çalışacağımız burada.
Önemli bir karar değiştiğinde bu dosyayı güncelle.

---

## 1. Proje nedir?

Kullanıcının eski kedisi **Afrodit**'in masaüstünde kendi kendine yaşayan, küçük (~100 px), detaylı **piksel sanat**
hâli. Ekranın alt kenarında dolaşır, uyur, gerinir, patisini yalar, mama yer, bazen imleçle oynar, bazen dönüp
kullanıcıyı izler. Eğlence ve anı projesi; GitHub'da herkese açık vitrin. Bütçe yok, tarih yok.

- Tasarım belgesi: `docs/superpowers/specs/2026-12-07-aphrodite-design.md`
- Uygulama planı (tüm adımlar, kim yapar, testler): `docs/superpowers/plans/2026-12-07-aphrodite.md`

---

## 2. Kullanıcı hakkında. ÇOK ÖNEMLİ

- Yazılım bilgisi az; iletişim dili **Türkçe**. Sade dil; yeni terimi ilk geçtiğinde tek cümleyle açıkla.
- Kullanıcı çizmez; çizimleri stüdyoda görüp onaylar. "Bu Afrodit" onayı olmadan çizim adımı bitmiş sayılmaz.
- Reels'teki benzer projeye bakılmaz, ondan kopyalanmaz.

### Nasıl çalışacağız

1. İşe başlamadan önce ne yapacağını ve neden yapacağını sade dille anlat.
2. Kullanıcının neye bakarak deneyeceğini söyle.
3. Çalışıyorsa Git'e kaydet (commit) ve ne kaydettiğini söyle.
4. Oturum sonunda **Yol Haritası**'nı ve **Oturum notları**nı güncelle.

### Ajanlar ve oturumlar

- Ana oturum yöneticidir. Hangi adımın hangi oturuma / alt ajana (model + efor) gideceği plan belgesindeki
  "Kim neyi yapar" tablosunda yazar. Alt ajanlar: `kesifci` (Haiku), `uygulayici` (Sonnet), `denetci` (Haiku).
- Çizim (stüdyo) alt ajana verilmez: uzun soluklu ayrı **"Stüdyo"** oturumunda (Opus) yapılır.
- Alt ajan / oturum sonucu yönetici tarafından doğrulanmadan "bitti" denmez.
- **İletişim yönetici üzerinden (kullanıcı kararı, 2026-12-07):** Kullanıcı diğer oturumlarla konuşmaz.
  Oturumlar raporu yöneticiye verir; kullanıcının görmesi/onaylaması gereken şeyi (çizim, deneme) yönetici
  ona getirir (resim gönderir), cevabını oturuma iletir.
- **İki hesap (2026-12-10):** Proje zaman zaman öbür Claude hesabından sürdürülür; oturumlar hesaba bağlıdır, öbür
  hesapta görünmez. Oturum başında önce `handoff.md` oku (yönetici bunu her önemli olaydan sonra günceller); eski
  oturum bulunamazsa aynı çalışma kopyasında yeni oturum aç. Kural: `~/.claude/CLAUDE.md` "İki hesapla çalışma".
- **Görsel tasarrufu (2026-12-10):** Claude resmi sana gönderir ama kendisi okumaz; okuması gerekirse küçük/birleşik/kırpılmış okur, ölçüyü betikle yapar; Stüdyo her animasyon onayından sonra `/handoff` + yeni oturum. Ayrıntı: `KARARLAR.md`.
- Takip paneli (`/takip`) ilerlemeyi aşağıdaki Yol Haritası'ndaki `[ ]` / `[~]` / `[x]` işaretlerinden okur —
  bu biçimi bozma.

---

## 3. Güvenlik kuralları

- `sudo` gerektiren her komuttan önce ne yapacağını açıkla ve kullanıcı onayı al.
- Proje klasörü dışındaki dosyaları silme/değiştirme (uygulamanın kendi `~/.config/aphrodite/` ve
  `~/.config/autostart/aphrodite.desktop` dosyaları hariç).
- `kaynak-fotograflar/` (Afrodit'in gerçek fotoğrafları, Reels ekran görüntüleri), `.superpowers/` ve
  `studio/local/` **asla Git'e girmez**.
- Önizleme/sunucu başlatmadan önce proje klasöründe büyük gereksiz klasör var mı bak; şüpheli sunucuyu
  bellek sınırıyla dene (`systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 ...`).

---

## 4. Geliştirme ortamı

- Ubuntu 22.04.5, GNOME 42.9, **Wayland**, 1920×1080, ölçek 1.0, dock solda; GTX 1650 Ti.
- Python 3.10.12 (proje sanal ortamı `.venv/`), Node 26 (yalnızca stüdyo testleri için), `gh` kurulu.
- Gerekli sistem paketleri: `python3.10-venv`, `libxcb-cursor0` (kullanıcı `sudo apt` ile kurar).
- Tepsi simgesi için `ubuntu-appindicators` eklentisi açık.

---

## 5. Teknik kararlar

| Konu | Karar |
|---|---|
| Uygulama | Python 3.10 + PySide6-Essentials 6.8.x, **XWayland** üzerinden (`QT_QPA_PLATFORM=xcb`) |
| Çizim | Tarayıcıda stüdyo (`studio/`), **kukla (cut-out)** yöntemi: bezier parçalar, eklemler, her kare 1:1 piksele indirilir |
| Kare biçimi | Şerit PNG + JSON, `docs/sprite-format.md` (iki tarafın ortak sözleşmesi) |
| Boyut | Kare 112×112, kedi ~96–100 px, ekrana 1:1 |
| Testler | `pytest` (uygulama), `node --test studio/test` (stüdyo mantığı) |
| Boşta kalma | GNOME `org.gnome.Mutter.IdleMonitor` (QtDBus) |
| Lisans | Kod MIT, sanat CC BY 4.0 |
| Bağımsızlık | İnternet ve yapay zekâ yok; ağ bağlantısı açılmaz |
| Davranış | **Sakin varsayılan**: zamanın ~%70'i dinlenme (uyku/loaf/oturma/yalanma/gerinme); koşma ve hayali fare saatte 1–2. Avlanma imleç yakın + hareketsizken, enerjiye bağlı (KARARLAR 2026-12-10). Dikkat dağıtmamalı |

---

## 6. Yol Haritası

Durum: `[ ]` yapılmadı · `[~]` devam ediyor · `[x]` bitti

- [x] **Planlama:** beyin fırtınası, tasarım belgesi, uygulama planı (2026-12-07)
- [x] **Adım 0. Hazırlık:** Git, `.gitignore`, alt ajanlar, `sudo apt` paketleri, sanal ortam + PySide6, şeffaf pencere denemesi
- [x] **Adım 1. Kare sözleşmesi:** `docs/sprite-format.md` + yer tutucu kareler
- [x] **Adım 2. Stüdyo altyapısı:** kukla iskeleti, ara kare, piksele indirme, sahte masaüstü önizleme, dışa aktarım
- [x] **Adım 3. Yandan kukla:** Afrodit'in parçaları (kafa, katlanık kulak, gövde, parmaklı pati, kuyruk, yüz durumları) — kullanıcı onayı
- [x] **Adım 4. v1 animasyonları:** yürüme, oturma, yatma, uyku (nefes), göz kırpma, uyanma zinciri, gerinme, pati yalama
- [x] **Adım 5. Uygulama iskeleti:** şeffaf pencere, tıklama geçirme, kare yükleme, oynatıcı (yer tutucularla; 2–4 ile paralel)
- [x] **Adım 6. Davranış beyni:** ihtiyaçlar, durum grafı + geçişler, seçim, mikro hareketler, kullanıcıyla birlikte uyuma
- [x] **Adım 7. v1 birleştirme:** gerçek kareler, tepsi menüsü, kayıt dosyası, oturum açılınca başlat, CPU < %2
- [x] **Adım 8. GitHub'da yayın:** README, GIF, lisanslar, herkese açık depo (ad: kullanıcı seçer)
- [x] **Adım 9. Mama, su, kum + durum paneli:** kaplar, yeme/içme, tuvalet, balonlar, panel
- [x] **Adım 10. Sevme ve sürükleme:** mırlama, kafa sürtme, sarkma, konma
- [ ] **Adım 11. Enerji ve ek hareketler:** koşma, zıplama, yan yatma, uykuda seğirme, yüz yıkama, kuyruk sallama
- [ ] **Adım 12. İmleçle oyun:** pusu, popo sallama, atılma, pati savurma
- [~] **Adım 13. Önden görünüm:** kullanıcıyı izleme, yavaş göz kırpma, önden esneme
- [x] **Adım 14. Ubuntu'da tek tıkla açma:** uygulama menüsünde simge (Afrodit'i aramayla açma) + tek dosyalık paket (PyInstaller/AppImage), kodsuz kurulum
- [ ] **Adım 15. Windows sürümü:** tıklama geçirme, boşta kalma, oturum açılınca başlat, `.exe` paketi; kullanıcı Windows'ta (dual boot) dener — tahmin 1–2 gün
- [ ] **Adım 16. Kapanış:** proje raporu, son README, devir notu

---

## 7. Oturum notları

Her oturum sonunda 1–2 satır: tarih, ne yapıldı, sıradaki iş.

- 2026-12-07: Tasarım belgesi kullanıcı tarafından onaylandı; tüm adımların uygulama planı yazıldı. Sıradaki: plan onayı, sonra Adım 0.
- 2026-12-07: Adım 0 — Git, alt ajanlar, `.venv` (PySide6 6.8.3, pytest). Kullanılabilir alan x=52'den başlıyor.
- 2026-12-07: Adım 1 bitti — `docs/sprite-format.md` (sözleşme v1, 20 animasyon adı), `tools/make_placeholders.py` ile yer tutucu kareler `app/assets/`'te, `tests/test_placeholders.py` yeşil. Sıradaki: iki paralel oturum: "Stüdyo" (Adım 2–4, Opus) ve "Uygulama" (Adım 5–6, Sonnet).
- 2026-12-07: Adım 0 bitti — pencere denemesi kullanıcının ekranında geçti. Bulgu: ekran boyunda pencerede kediye bir kez tıklanınca GNOME 42 tıklamaları alttaki pencerelere vermiyordu → **pencere kedi boyunda (112×112), kediyle birlikte taşınır**, odak almaz, tıklama şekli `app/aphrodite/xshape.py` (ShapeInput) ile. Tasarım belgesi 6.4/7.7 ve plan Adım 5 güncellendi. Sıradaki: "Stüdyo" (Adım 2–4) ve "Uygulama" (Adım 5–6) oturumları.
- 2026-12-07: Paralel oturumlar. Stüdyo (dal `claude/studyo-4b9dd0`): Adım 2 bitti; Adım 3 çizim turu 3'te (kullanıcı geri bildirimi: yüz/bıyık/ağız belirgin, gözler **buz mavisi** — `kaynak-fotograflar/afrodit-goz/`, ayakta poz kambur olmasın). Uygulama (dal `claude/uygulama-d8677c`, `997d947`, 42 test): Adım 5–6 bitti; kullanıcı denemesi geçti (pencere her karede kedinin opak sınır kutusu kadar, sürükle-bırak var). Dallar henüz `main`'e birleştirilmedi. Sıradaki: Uygulama → Adım 7'nin çizimden bağımsız kısmı (kayıt, tepsi, otomatik başlatma).
- 2026-12-07: Adım 3 onaylandı (Stüdyo `7e708b1`). Ders: tahminle düzeltme turları yerine **referans fotoğraftan ölçerek** kurmak işe yaradı (ayakta poz: `kaynak-fotograflar/referans/`, `studio/local/referans-olcumleri.md`). Gözler buz mavisi. Uygulama Adım 7 çizimsiz kısmı bitti (`233726e`, 49 test, boşta CPU %0,55, 89 MB; tepsi menüsü kullanıcıda çalıştı). Sıradaki: Adım 4 (önce walk/sit_idle/sleep, GIF önizleme).
- 2026-12-08: Yan profil kafa onaylandı (kulaklar %30 büyük), uyku grubu beğenildi. Canlı önizleme paneli: tarayıcı bölmesi `http://127.0.0.1:8766/local/panel.html` (`.claude/launch.json` "studio", Stüdyo çalışma kopyasından). Yeni kullanıcı istekleri → sözleşme eki-2 (`2ce3345`): önden yatış/uyku, yoğurma (video), köşe (Buda) oturuşu, yön serbestliği, belirgin kulak, bol animasyon. Önden kukla (Adım 13) Adım 4 içine alındı.
- 2026-12-08: loaf_front onaylandı (`b6f5719`, katlanık kulak, gölgeyle çene, belirgin ω ağız); önden 1. grup (loaf döngüsü, front_blink, front_slow_blink) onaylandı (`81a8f7a`). Efor: Stüdyo high, Uygulama medium. Sıradaki: sleep_front → knead → sit_corner → kalan v1 → `app/assets/`. **Çizimler bitince kullanıcıyla fikir tartışması yapılacak (kullanıcı isteği), Adım 7'ye ondan sonra geçilir.**
- 2026-12-10: Hesap değişimi — eski Stüdyo oturumu görünmedi (oturumlar hesaba bağlı); aynı kopyada yeni Stüdyo (Opus · high) açıldı, `turn` animasyonu üzerinde. İki hesap kuralı genel CLAUDE.md'ye eklendi. Sıradaki: turn onayı → stand_to_walk → kalan v1.
- 2026-12-10: G3, G4, G5 (2. tur), wall_scratch, G6 (av, koşu, loaf baş takibi, yılan gibi popo sallama) onaylandı — v1 çizimleri bitti. Hareket kararları KARARLAR'da (enerjiye bağlı av, %70, durum paneli fikri). Sıradaki: manifest v2 dışa aktarımı (yeni Stüdyo oturumu), sonra fikir tartışması ve Adım 7.
- 2026-12-11: Adım 9 çizimleri ilerledi — kaplar+renkler, yeme/içme, ense tutuşu, açık/kapaklı kum kabı + kum renkleri, hızlı doldurma, balonlar onaylandı ve dışa aktarıldı (Stüdyo `ee5233e`). Panel 3 tarz (A/B/C), mini oyun ortada + hızlı doldurma ikisi birden. Uygulama `f377068` (ense tutuşu bağlı). Tüm oturumlar handoff + clear. Sıradaki: mini oyun çizimleri (Stüdyo), Uygulama 5 iş raporu.
- 2026-12-11 (2): Mini oyun çizimleri + dışa aktarım (Stüdyo `445d882`) ve kodu (Uygulama `0c9e724`), balonlar (`24e09fe`) onaylandı. Ekran değiştirme hatası çözüldü (`cd5b08d`: her çalışma alanında, dikkat işareti temizlenir), kedi kapların arkasından geçer (`3c9aee0`, 160 test). Kullanıcı denemesi geçti. Sıradaki: dalları main'e birleştirme (onayla), eski prop_litter_box temizliği, Adım 7 kapanışı → Adım 8.
- 2026-12-11 (3): Kullanıcı geri bildirimi düzeltildi ve ekranda geçti — kaba koşma (boş kap doldurulunca ≥%40, dolu kaba ≥%80; doldurma sesi tuvaletin önünde; Uygulama `6f9eca3`) ve av yakalama sonucu (`f7f592b`). 182 test. Sıradaki: Uygulama dalını main'e birleştirme (onayla), Adım 7 kapanışı.
- 2026-12-11 (4): Adım 7 bitti, main'e birleştirildi — eski kum kabı PNG'leri silindi, 82 animasyon gerçek, boşta CPU ~%1,5 (yürürken 25 Hz, ~%5), doluluk çubuğu yüzü kapatmıyor, tepside "Hepsini doldur", panel sürüklenir + minimal kip (sağ kenar şeridi). 189 test. Sıradaki: Adım 8 (GitHub yayını, depo adı kullanıcıdan).
- 2026-12-11 (5): Adım 8 bitti — geçmişteki e-posta noreply ile değiştirildi (196 commit), README İngilizce + tanıtım GIF'i (`tools/make_readme_gif.py`), depo herkese açık: https://github.com/ghannalp/aphrodite (yalnız main). Kural: GitHub'a çıkan her şey İngilizce. Sıradaki: Adım 9 kalanı (durum paneli) ya da Adım 10.
- 2026-12-11 (6): Arayüz İngilizce (kullanıcı doğruladı), yol haritasına Adım 14 (Ubuntu paketi) ve 15 (Windows) eklendi. Sıradaki: kapları sürüklenebilir yapıp Adım 9'u kapatmak, Adım 10 çizimleri (mırlama, kafa sürtme).
- 2026-12-12: Adım 9 bitti — kaplar yatay sürüklenir, birbirinin üstünden geçer, konum kayıtlı (kullanıcıda GEÇTİ). Adım 10 çizimleri onaylandı. İkisi main'de (`29d1658`), README'ye "şimdilik yalnız Ubuntu" kutusu + rakam tablosu. deskloaf karşılaştırması yerel (`docs/fikirler/karsilastirma-deskloaf.md`, git dışı); önerilerin hepsi onaylandı. Sıradaki: Uygulama → tanıtım kipi + sevme kodu; Paketleme oturumu → Adım 14 (sonra 15); README'ye masaüstü ekran görüntüsü.
- 2026-12-12 (2): Ekran görüntüleri README'de (`aac2f2a`). Uygulama dalı main'e birleştirildi (`27f107a`): vitrin kipi, sevme (Adım 10 bitti), panel küçült/kapat + kenar kuralı (Wayland'de tuşsuz çıkışta Leave gelmiyor), TR/EN bayraklar. 238 test, kullanıcıda GEÇTİ. Sıradaki: Paketleme (`30ea280`) doğrulama → Adım 14, sonra 15.
- 2026-12-12 (3): Adım 14 bitti — Paketleme dalı main'de: `tools/build_linux.sh` → `dist/aphrodite` (55 MB tek dosya), `--install` menüye ekler; kullanıcıda çift tıklama + menü araması GEÇTİ. Sıradaki: GitHub sürümü (onayla), Adım 15 Windows.
