# Kare sözleşmesi (sprite format) — sürüm 1

Stüdyo (`studio/`) ile uygulama (`app/`) arasındaki tek ortak dil. Stüdyo bu biçimde **yazar**, uygulama bu biçimde
**okur**. Değişirse iki taraf aynı commit'te güncellenir ve `version` artırılır.

Sade anlatım: her hareket (ör. yürüme), yan yana dizilmiş resim karelerinden oluşan tek bir PNG ve bu karelerin
ne kadar süre görüneceğini, kedinin ayaklarının nerede olduğunu söyleyen küçük bir JSON dosyasıdır.

## Dosyalar

Her animasyon `app/assets/` altında iki dosya:

- `<ad>.png` — kareler **soldan sağa tek sıra (yatay şerit)**. Her kare `frame_w × frame_h` (v1: **112×112**).
  RGBA; alfa yalnızca **0 veya 255** (yarı saydamlık yok). PNG genişliği = `frame_w × kare sayısı`.
- `<ad>.json`:

```json
{
  "name": "walk",
  "view": "side",
  "frame_w": 112,
  "frame_h": 112,
  "loop": true,
  "frames": [
    {"ms": 80, "ax": 56, "ay": 108, "dx": 2}
  ]
}
```

| Alan | Anlamı |
|---|---|
| `name` | Dosya adıyla aynı. Yalnızca `a-z`, `0-9`, `_`. |
| `view` | `"side"` (yandan) ya da `"front"` (önden). |
| `loop` | `true`: döngü (bitince başa sarar). `false`: tek seferlik (geçişler, gerinme vb.). |
| `frames[].ms` | Kare süresi, milisaniye, 20–2000 arası tam sayı. |
| `frames[].ax, ay` | **Zemin noktası**: kedinin yere bastığı noktanın kare içindeki konumu (iki ayak arası). `0 ≤ ax < frame_w`, `0 ≤ ay < frame_h`. Uygulama bu noktayı ekranın zeminine ve kedinin `x` konumuna oturtur. |
| `frames[].dx` | Bu kare gösterilirken kedinin ekranda kaç piksel **ileri** kayacağı (yürüme/koşma). Diğerlerinde `0`. |

Yön: yandan çizimler **sağa bakar**. Sola bakış uygulamada yatay aynalanarak elde edilir
(`ax → frame_w - 1 - ax`, `dx → -dx`).

Tıklama alanı JSON'da yoktur; uygulama karenin alfa kanalından hesaplar.

## Manifest

`app/assets/manifest.json`:

```json
{"version": 1, "animations": ["walk", "stand_idle", "..."]}
```

Uygulama yalnızca listede olan animasyonları yükler.

## v1 animasyon adları

| Ad | Döngü | Ne |
|---|---|---|
| `walk` | ✔ | yürüme (`dx` > 0) |
| `turn` | ✘ | yön değiştirme (sağa bakarken sola döner; aynası ters yön) |
| `stand_idle` | ✔ | ayakta boşta (nefes, kuyruk ucu) |
| `sit_idle` | ✔ | oturarak boşta (nefes, kuyruk ucu, kulak kıpırtısı) |
| `loaf_idle` | ✔ | ekmek gibi yatarak (loaf) boşta |
| `sleep` | ✔ | uyku, yavaş nefes |
| `stand_blink`, `sit_blink`, `loaf_blink` | ✘ | göz kırpma (ilk/son kare ilgili boşta döngünün ilk karesiyle aynı) |
| `stand_to_sit`, `sit_to_stand` | ✘ | geçiş |
| `sit_to_loaf`, `loaf_to_sit` | ✘ | geçiş |
| `loaf_to_sleep`, `sleep_to_loaf` | ✘ | uykuya dalma / uyanma |
| `loaf_stretch` | ✘ | yatarken gerinme (uyanma zinciri) |
| `sit_yawn` | ✘ | oturarak esneme |
| `stand_stretch` | ✘ | ayakta öne uzanarak gerinme |
| `sit_lick`, `loaf_lick` | ✘ | pati yalama (oturarak / yatarak) |

Kural: bir geçişin **ilk karesi** kaynak durumun boşta döngüsünün ilk karesiyle, **son karesi** hedef durumun boşta
döngüsünün ilk karesiyle aynı pozdadır (dikiş görünmez). Sonraki adımlarda eklenen adlar bu tabloya yazılır.

---

# Sürüm 2 eki — çeşitlemeler ve bakış yönü (kullanıcı kararı, 2026-12-07)

Kullanıcı: "her hareketin birden fazla animasyonu olsun, kedi canlı hissetmeli"; "yürürken hep öne, hatta hafif
yere bakar, bana bakmaz"; "oturunca da hep beni izlemesin"; "uyurken nefes daha belirgin olsun, bazen pozisyon
değiştirsin".

## Bakış yönü kuralı
- **Varsayılan kafa yönü: yan profil, kedinin baktığı yöne (öne)**; yürürken hafif aşağı/yere.
- Kullanıcıya (izleyiciye) dönük kafa yalnızca kısa `*_watch` tek seferlik animasyonlarında: kafa yavaşça döner,
  birkaç saniye bakar (yavaş göz kırpma olabilir), yavaşça öne döner. Seyrek seçilir.

## Manifest v2
```json
{"version": 2,
 "animations": ["walk", "walk_sniff", "sit_idle", "sit_idle_b", "..."],
 "variants": {"walk": ["walk", "walk_sniff"], "sit_idle": ["sit_idle", "sit_idle_b"], "...": []}}
```
- `variants`: bir **döngü** adının yerine geçebilen eş döngüler. Uygulama o duruma her girişte ve her döngü
  turunun sonunda listeden ağırlıklı rastgele seçer (ilk ad ağırlık 3, diğerleri 1). Listede olmayan ad yalnız kendisidir.
- Kural: aynı listedeki döngülerin **ilk ve son karesi aynı poz** (dikişsiz değişim). Geçişler bu ortak poza bağlanır.
- Tek seferlik "mikro" animasyonlar (göz kırpma, etrafa bakma, izleme, kulak/kuyruk) manifestte ad olarak yer alır;
  hangi durumda oynayacakları uygulamanın `states.MICRO` tablosundadır. Hepsi ilgili boşta döngünün ilk karesiyle
  başlar ve biter.
- Sürüm 1 manifesti (`variants` yok) geçerli kalır.

## v1'e eklenen adlar
| Ad | Döngü | Ne |
|---|---|---|
| `walk_sniff` | ✔ | yürüme çeşidi: kafa daha aşağıda, burun yere yakın, biraz daha yavaş |
| `stand_look_around`, `stand_watch` | ✘ | ayakta: etrafa bakınma / kısa süre izleyiciye bakma |
| `sit_idle_b` | ✔ | oturma çeşidi: kafa hafif eğik, gözler yarı kapalı (uyuşuk) |
| `sit_look_around`, `sit_watch`, `sit_ear_twitch`, `sit_tail_swish` | ✘ | oturma mikroları |
| `loaf_idle_b` | ✔ | loaf çeşidi: gözler yarı kapalı, uyuklama |
| `loaf_look_around`, `loaf_watch` | ✘ | loaf mikroları |
| `sleep_curl` | ✔ | uyku çeşidi **durum**: top gibi kıvrılmış, kuyruk burnunun üstünde |
| `sleep_side` | ✔ | uyku çeşidi **durum**: yan yatmış, bacaklar uzanmış |
| `sleep_to_curl`, `curl_to_sleep`, `sleep_to_side`, `side_to_sleep` | ✘ | uykuda pozisyon değiştirme (yavaş, gözler kapalı) |
| `sleep_twitch`, `sleep_sigh` | ✘ | uyku mikroları: kulak/pati seğirmesi; derin iç çekiş (göğüs belirgin kalkıp iner) |

Uyku nefesi: `sleep`, `sleep_curl`, `sleep_side` döngülerinde nefes **belirgin** (göğüs/sırt 1–2 px, ~3–4 sn döngü).

---

# Sürüm 2 eki-2 — önden pozlar, köşe oturuşu, yön serbestliği (kullanıcı kararı, 2026-12-08)

Kullanıcı: "top gibi uyurken kafasını kuyruğa doğru kıvırsın, kollar bana doğru"; videodaki gibi yatarken patilerle
tırmalama (yoğurma); ekranın sağ/sol köşesindeyken Buda oturuşu (sırtını yaslayıp bacakları öne uzatarak); bana
dönük yatma ve kafasını patilerine sıkıştırarak uyuma; "uyuma ve oturmayı tek yönlü yapma, sağda da solda da iki
yöne bakabilsin"; "bol animasyonlu olsun". Referanslar (Git'e girmez): `kaynak-fotograflar/afrodit/poz-b.jpeg`
(Buda oturuşu), `poz-a.jpeg` (önden yatış), `video-tirmalama.mp4` + `video-kareler/` (yoğurma).

## Yön serbestliği (uygulama)
Yandan durumlarda (`sit`, `loaf`, `sleep*`) kedinin baktığı yön, ekrandaki yerinden bağımsız, iki yön de olabilir.
Uygulama durmadan önce rastgele (%50) `turn` oynatıp yönü değiştirebilir. Ayna ile üretildiği için yeni kare gerekmez.

## Yeni adlar
| Ad | Görünüm | Döngü | Ne |
|---|---|---|---|
| `sleep_curl` (yeniden) | side | ✔ | top gibi kıvrılmış: **kafa kuyruğa doğru kıvrık**, ön patiler izleyiciye doğru (öne) |
| `sit_corner` | front | ✔ | Buda oturuşu: sırt ekran kenarına yaslı, arka bacaklar öne uzanmış, göbek açık, izleyiciye dönük; **yalnızca ekranın sol/sağ kenarına dayanınca** |
| `sit_to_corner`, `corner_to_sit` | front | ✘ | yandan oturuştan köşe oturuşuna ve geri (yavaş) |
| `loaf_front` | front | ✔ | izleyiciye dönük yatış, ön patiler öne uzanmış (poz-a) |
| `loaf_to_front`, `front_to_loaf` | front | ✘ | yandan loaf'tan önden yatışa dönme ve geri |
| `knead` | front | ✘ | `loaf_front` mikrosu: ön patilerle sırayla tırmalama/yoğurma (video) |
| `sleep_front` | front | ✔ | önden yatarken kafasını patilerine sıkıştırarak uyuma |
| `front_to_sleep_front`, `sleep_front_to_front` | front | ✘ | uykuya dalma / uyanma (önden) |
| `front_blink`, `front_slow_blink` | front | ✘ | önden mikrolar |

`sit_ear_twitch` ve diğer kulak mikroları 1:1'de fark edilir olmalı: kulak hareketi abartılı (2–3 px), yanında küçük
kafa eğmesi ya da kulak "çift seğirme" (iki hızlı kıpırtı) ile.

---

# Sürüm 2 eki-3 — Adım 4 sonunda eklenen adlar (stüdyo dışa aktarımı, 2026-12-11)

Adım 4'te (G1–G6, önden gruplar, `wall_scratch`) çizilip onaylanan, yukarıdaki tablolarda olmayan adlar. Tür:
**durum** = boşta döngü (bir durumun `IDLE_ANIM`'i), **geçiş** = iki durumu bağlar (ilk kare kaynak durumun, son kare
hedef durumun döngüsünün ilk karesi), **mikro** = aynı durumda başlayıp biten tek seferlik.

## İsteğe bağlı JSON alanı: `track`
Yalnız yön çizelgesi animasyonlarında (`loaf_head_track`). Kareler zamana göre değil hedef yönüne göre seçilir:
`{"levels": 5, "step": 7, "back": 5}` → kare `taraf × levels + yükseklik`; taraf 0 = hedef önde, 1 = hedef arkada
(`back` = arka tarafın ilk kare indeksi); yükseklik basamağı `step` derece. Kare 0 = ilgili boşta döngünün ilk karesi.
`track` olmayan dosyalarda alan yoktur; eski okuyucular yok sayar.

## Yeni adlar
| Ad | Görünüm | Döngü | Tür | Ne |
|---|---|---|---|---|
| `stand_to_walk` | side | ✘ | geçiş | ayaktan yürümeye yavaş hızlanan kalkış (dx 0 → 2); son kare `walk` ilk karesi |
| `loaf_tail_swish`, `stand_tail_swish` | side | ✘ | mikro | loaf / ayakta kuyruk sallama |
| `wall_scratch` | side | ✘ | mikro (`stand`) | ekran kenarına dönük tırnak törpüleme (9,6 sn): arka ayaklar üstüne kalkar, ön patiler duvarda sırayla aşağı çeker. Duvar çizgisi kare x ≈ 98 (sağa bakarken); uygulama pencereyi kenara buna göre dayar |
| `stand_to_stalk`, `stalk_to_stand` | side | ✘ | geçiş | fark edip sinme / vazgeçme |
| `stalk` | side | ✔ | durum | sinsi yürüyüş (alçak gövde, dx 1) |
| `stalk_to_crouch` | side | ✘ | geçiş | sinsi yürüyüşten çömelmeye |
| `crouch` | side | ✔ | durum | atılmaya hazır çömelme (hızlı nefes, kuyruk ucu seğirir) |
| `crouch_wiggle` | side | ✘ | mikro (`crouch`) | popo sallama (yılan gibi) |
| `pounce` | side | ✘ | geçiş | atılma (dx toplam 36); son kare konma pozu = `pounce_caught` / `pounce_missed` ilk karesi |
| `pounce_caught`, `pounce_missed` | side | ✘ | geçiş | konmadan oturuşa (dx 20); son kare `sit_idle` ilk karesi. Ardından önerilen mikro: `sit_tail_swish` / `sit_look_around`, `sit_lick` |
| `run` | side | ✔ | durum | koşu (dörtnal, dx 4/kare) |
| `run_hop` | side | ✔ | `run` çeşidi | koşarken sıçrama (uzun uçuş) |
| `walk_to_run`, `run_to_walk` | side | ✘ | geçiş | yürümeden koşuya / koşudan yürümeye (dx değişken) |
| `loaf_head_track` | side | ✘ | mikro (`loaf`), `track` | loaf'ta yalnız kafa hedefe (imlece) döner; 10 kare yön çizelgesi |
| `knead_loop` | front | ✔ | durum | sürekli yoğurma (gözler yarı) |
| `front_to_knead`, `knead_to_front` | front | ✘ | geçiş | `loaf_front` ↔ `knead_loop` |

`loaf_to_front` / `front_to_loaf` eki-2'de tanımlı; çizimde kedi kalkıp dönerek önden yatar (6,5 sn).

## Manifest v2 çeşitleri (bu dışa aktarımda)
`"variants": {"walk": ["walk", "walk_sniff"], "run": ["run", "run_hop"]}`.

## Henüz çizilmeyen adlar (manifestte YOK)
`sit_idle_b`, `loaf_idle_b`, `stand_watch`, `sit_watch`, `loaf_watch`. Uygulama bunları bulamazsa atlar
(`load_library` eksikleri düşürür); `MICRO` tablosundaki ağırlıkları yok sayılır.

---

# Sürüm 2 eki-4 — eşyalar (props): mama kabı, su kabı, kum kabı (Adım 9, 2026-12-11; eşyalar ve B grubu ONAYLI, app/assets'te)

Kullanıcı kararı (2026-12-11): mamayı/suyu kullanıcı doldurur, kumu kullanıcı değiştirir; kedi boş kabın / dolu kum
kabının başında bekler. Eşyalar kediden ayrı çizilir; uygulama onları zemine koyar, kedi onların arasına çizilir.

## Dosyalar ve paletler (renk değiştirme)
Kullanıcı kararı (2026-12-11): eşya renkleri **özelleştirilebilir**; kullanıcı tepsi menüsünden palet seçer.
Biçim: **palet başına ayrı PNG**, geometri ortak tek JSON. Uygulama palet değişince yalnızca o eşyanın PNG'sini yeniden
yükler (renk tablosu/yeniden boyama yok; kare indeksleri, durumlar, ofsetler bütün paletlerde aynı).

- Görüntü: `app/assets/prop_<ad>_<palet>.png` (kareler soldan sağa tek sıra, alfa 0/255, kedi paletiyle aynı dış çizgi).
- Bilgi: `app/assets/prop_<ad>.json` (palete bağlı değil).
- Manifeste isteğe bağlı yeni anahtar (eski okuyucular yok sayar, `version` 2 kalır):
```json
{"version": 2, "animations": ["..."], "variants": {},
 "props": {"names": ["prop_food_bowl", "prop_water_bowl", "prop_litter_box"],
           "default": "mercan",
           "palettes": [{"id": "mercan", "name": "Mercan"}, {"id": "hardal", "name": "Hardal ve kobalt"},
                        {"id": "pastel", "name": "Pastel"}, {"id": "klasik", "name": "Klasik beyaz-gri"},
                        {"id": "koyu", "name": "Koyu"}, {"id": "lila", "name": "Pembe-lila"},
                        {"id": "ahsap", "name": "Doğal ahşap"}]}}
```
`id` dosya adına girer (a–z), `name` menüde görünür, liste sırası = menü sırası. Her eşya için her palette PNG vardır;
uygulama paleti eşya başına da seçebilir (ör. mama kabı `koyu`, kum kabı `klasik`). Bilinmeyen/eksik palet → `default`.

## JSON
```json
{"name": "prop_food_bowl", "kind": "prop", "frame_w": 32, "frame_h": 16, "ax": 16, "ay": 15,
 "states": {"empty": {"back": [0], "front": [1]}, "half": {"back": [2], "front": [3]}, "full": {"back": [4], "front": [5]}},
 "mouth": [16, 5]}
```
| Alan | Anlamı |
|---|---|
| `kind` | her zaman `"prop"` |
| `ax, ay` | eşyanın zemin noktası (alt kenarın ortası; `ay` = en alt dolu satır). Uygulama bunu ekranın zemin çizgisine oturtur — kedinin `ay`'si ile aynı çizgi |
| `states` | durum → katmanlar. Her katman kare indeksleri listesi; birden çok kare varsa `ms` aralıkla döngü (su parıltısı) |
| `back` | kedinin **arkasına** çizilir (kabın içi, mama/su yüzeyi, kum yüzeyi, arka kenar) |
| `front` | kedinin **önüne** çizilir (kabın ön duvarı): kedinin ağzı/patileri kabın içine girmiş görünür |
| `ms` | isteğe bağlı; çok kareli katman döngüsünün kare süresi |
| `mouth` | kaplarda: ağız elipsinin merkezi (kare koordinatı) — yeme/içme animasyonunda burun buraya iner |
| `floor_y`, `rim_y` | kum kabında: kum yüzeyinin ve ön duvarın üst satırı (kare koordinatı) |

Çizim sırası: `back` → kedi → `front`. Yandan çizilen eşyalar simetriktir; kedi sola bakarken aynalamak gerekmez
(aynalanırsa `ax → frame_w - 1 - ax`).

## Eşyalar
| Ad | Kare | Durumlar | Not |
|---|---|---|---|
| `prop_food_bowl` | 32×16 | `empty`, `half`, `full` | ağız 26 px (≈13 cm), yükseklik 11 px; dolu: mama tümseği ağzın 3 px üstüne taşar |
| `prop_water_bowl` | 32×16 | `empty`, `half`, `full` | aynı biçim, başka renk; `half`/`full` 2 kare parıltı (`ms` 700) |
| `prop_litter_box` | 88×26 | `clean`, `used` | dış 78 px uzun, ön duvar 14 px (kedi adım atarak girer); `used`: topaklar + kaba saçılmış birkaç tane |

Kediye göre yer: kedi kabın **sağa bakarken solunda** durur; kabın `ax`'ı kedinin zemin noktasından **+44 px**
sağda, aynı zemin satırında (`BOWL_DX` = 44; kedi sola bakarken −44). Mama ve su kabı aynı yerde. Uygulama
kediyi kabın 44 px soluna yürütür, durdurur, sonra yeme/içme zincirini oynatır.
Kum kabında kedi kabın ortasında çömelir; kumdayken patiler zeminden 13 px yukarıda çizilir (aşağıdaki C grubu).

## Kap animasyonları (B grubu, onaylı, app/assets'te)
| Ad | Döngü | Başlar / biter | Not |
|---|---|---|---|
| `stand_to_eat` | hayır | `stand_idle` → `eat` | 1,9 sn: kafa önce kaba bakar, kalça çömelir, kuyruk öne dolanır |
| `eat` | evet | — | 3,2 sn: 2 lokma, her birinde 3 çiğneme (ağız, kulaklar); kap `full` ya da `half` |
| `eat_to_stand` | hayır | `eat` → `stand_idle` | `stand_to_eat`'in tersi |
| `stand_to_drink` | hayır | `stand_idle` → `drink` | aynı iniş, gözler yarı kapalı |
| `drink` | evet | — | 2 sn: 8 dil vuruşu (dil + hafif kafa sallanması) |
| `drink_to_stand` | hayır | `drink` → `stand_idle` | tersi |
| `sit_wait_bowl` | hayır | `sit_idle` → `sit_idle` | 6,7 sn: boş kaba bakar, izleyiciye döner, "miyav", yine kaba bakar |

Yeme/içme süresince kabın durumu uygulamanın işidir (ör. `eat` her N döngüde `full` → `half` → `empty`).

## Sürükleme: ense tutma (onaylı, app/assets'te)
Kullanıcı kediyi sürüklerken kedi **ensesinden tutulmuş** gibi sarkar: bacaklar ve kuyruk aşağı salınır, gövde
sürükleme yönünün tersine yatar.

| Ad | Döngü | Başlar / biter | Not |
|---|---|---|---|
| `drag_scruff` | evet (blok içinde) | — | 60 kare = 5 yatma düzeyi × 12 karelik salınma döngüsü (10 fps), `nape` + `lean` alanları |
| `scruff_land` | hayır | `drag_scruff` kare 0 → `stand_idle` | 1,5 sn: arka ayaklar yere değer, gövde öne devrilip ön patilere iner, silkinip durur; dx toplam 24 |

İsteğe bağlı JSON alanları (yalnız `drag_scruff`'ta):
- `nape: [45, 21]` — ensenin kare içindeki noktası (imlecin tuttuğu yer). Uygulama pencereyi, imleç bu noktada
  kalacak şekilde taşır. Kedi sola bakarken `x` aynalanır: `frame_w - 1 - x`.
- `lean: {"loop": 12, "step": 9, "order": [0, 1, 2, -1, -2]}` — kareler blok blok: blok `b` = kare `b·loop …
  b·loop + loop − 1`, yatma düzeyi `order[b]`, her düzey `step` derece. **Pozitif düzey = kedi baktığı yöne doğru
  sürükleniyor** (gövde arkada kalır); negatif = ters yöne. Düzey 0 = durgun asılı. Uygulama sürükleme hızını
  (bakış yönüne göre işaretli) −2…2'ye yuvarlar, o bloğun döngüsünü oynatır; düzey değişince aynı karenin
  (`i mod loop`) yeni bloktaki karşılığına geçer. Her bloğun kare 0'ları aynı salınma anıdır.
- `ax, ay = [48, 109]` her karede: zemin çizgisi (diğer animasyonlarla aynı). Kare içinde kedi asılı olduğu için
  pati uçları zeminin üstündedir.

Akış: tutunca doğrudan `drag_scruff` kare 0 (geçiş yok; kedi o an hangi pozdaysa ense noktası imlece gelir).
Bırakınca uygulama pencereyi `ay` zemine değene kadar düşürür (kare 0'da kalır), sonra `scruff_land` → `stand_idle`.

## Kum kabı (C grubu, onaylı, app/assets'te)
| Ad | Döngü | Başlar / biter | Not |
|---|---|---|---|
| `litter_in` | hayır | `stand_idle` → `litter_squat` | 3,6 sn: kaba bakar, ön patiler duvarı aşıp kuma basar, arka patiler izler, kumda durup çömelir; dx toplam **69** |
| `litter_squat` | evet | — | 2,4 sn: iki kez ıkınma (kalça 1 px iner, kulaklar geri), kuyruk ucu titrer; dx 0 |
| `litter_cover` | hayır | `litter_squat` kare 0 → `litter_out` kare 0 | 4,6 sn: kalkar, kuma eğilir, ön patilerle 3 kez kumu geriye çeker, koklar, doğrulur; dx 0 |
| `litter_out` | hayır | kumda ayakta → `stand_idle` | 3,2 sn: duvarı aşıp sağa iner; dx toplam **70** |

Yer (`LITTER_DX` = 69): kedi sağa bakarken zemin noktası kabın `ax`'ının **69 px solunda**, aynı zemin satırında
durur (sola bakarken +69, kareler aynalı). `litter_in` bitince kedinin zemin noktası tam kabın `ax`'ındadır (kabın
ortası); `litter_out` bitince kabın 70 px sağındadır. Kumdayken patiler zeminden 13 px yukarıda (kumun üstü).

Katmanlar: dört animasyon boyunca **kabın `back` katmanı kedinin altında, `front` katmanı kedinin üstünde**
çizilir (kedi duvarın arkasından geçer, kumdaki ayakları ön duvarla örtülür). Kap kedi penceresinden geniştir;
uygulama kabı ayrı (arka + ön) pencerelerle gösterir.

Akış: yürüme → `stand_idle` (kaptan 69 px solda) → `litter_in` → `litter_squat` × N → `litter_cover` → `litter_out` →
`stand_idle`. Uygulama kabı **`litter_cover` başlarken `used`** durumuna geçirir (temizlik: kullanıcı ya da süre).

## Kum kabı tipleri ve kum kabı paletleri (C2, onaylı, app/assets'te)
Kullanıcı isteği (2026-12-11): kum kabı **iki tipte** seçilebilir; her tipin kendi basit paletleri vardır (kap
paletlerinden bağımsız).

| Tip `id` | Menü adı | Eşya | Kedi animasyonları |
|---|---|---|---|
| `open` | Açık | `prop_litter_box` (88×26) | C grubu (`litter_in/squat/cover/out`) |
| `hooded` | Kapaklı | `prop_litter_hooded` (100×88, ax 44, ay 87) | `litter_hooded_in`, `litter_hooded_out` |

Kum kabı paletleri (ikisinde de aynı üç palet): `gri` "Açık gri", `bej` "Bej", `nane` "Nane (pastel)".
Dosyalar: `prop_litter_box_<palet>.png`, `prop_litter_hooded_<palet>.png` (+ ortak `prop_<ad>.json`). Bu eklenince
`prop_litter_box` kum kabı paletleriyle de dışa aktarılır. Eski `prop_litter_box_<kap paleti>` dosyaları (uygulama
hâlâ onları okuyor) **silinmez**; uygulama `props.litter`'a geçince yönetici onayıyla sonradan temizlenir. Manifest
(`props.names` mama ve su kabı için kalır):
```json
"props": {"names": ["prop_food_bowl", "prop_water_bowl"], "default": "mercan", "palettes": ["..."],
          "litter": {"types": [{"id": "open", "name": "Açık", "prop": "prop_litter_box"},
                               {"id": "hooded", "name": "Kapaklı", "prop": "prop_litter_hooded"}],
                     "palettes": [{"id": "gri", "name": "Açık gri"}, {"id": "bej", "name": "Bej"},
                                  {"id": "nane", "name": "Nane (pastel)"}],
                     "default_type": "open", "default_palette": "gri"}}
```

`prop_litter_hooded` durumları: `clean`, `used` (kabın önüne saçılmış birkaç tane), `wobble` (4 kare, kapak
tepeden ±1–2 px yana yatar, tepsi kıpırdamaz; JSON'da `"state_ms": {"wobble": 160}`). Bütün çizim `back`
katmanındadır, `front` boş karedir (kedi kabın önünden geçmez). Kapı kabın **sol ucunda**: koyu kemerli açıklık,
zeminden 73 px yükseğe kadar; kapı düzlemi = sol dış duvar (kap x 5, ekranda `ax − 39`). JSON'da `"door": [5, 14]`
(düzlem sütunu, kemerin tepe satırı).

Kapaklı kap animasyonları (kedinin kapıdan geçen kısmı **karede zaten silinmiştir**; uygulama sadece kabı kedinin
arkasına çizer):

| Ad | Döngü | Başlar / biter | Not |
|---|---|---|---|
| `litter_hooded_in` | hayır | `stand_idle` → boş kare | 3,4 sn: kaba bakar, bir adım, duvarı aşar, kapıdan girer; son kareler boş; dx toplam **95** |
| `litter_hooded_out` | hayır | boş kare → `stand_idle` | 5 sn: kapıdan çıkar, duvardan iner, kuyruk en son kalkar; kare 0–8 boş; dx toplam **130** |

Yer: `litter_hooded_in` kare 0'da kedinin zemin noktası kabın `ax`'ının **92 px solunda** (kedi sağa bakar).
Çıkışta kedi **ters yöne** bakar ve aynı kapıdan çıkar. Kanonik (sağa bakan) karede kap aynalı düşünülür (kapı
sağda): kare 0 zemin x = kap `ax` − 33. Uygulamada kareler sola bakış için aynalanır: kare 0'ın zemin noktası kabın
`ax`'ının **33 px sağında**, kedi sonra 130 px sola yürür. (Kedi sağdan geliyorsa her şey, kap dâhil, aynalanır.)

Akış: yürüme → `stand_idle` (kaptan 92 px solda) → `litter_hooded_in` → kedi gizli: kap `wobble` 2–3 sn → kap `used`
→ `litter_hooded_out` (ters yöne) → `stand_idle`.

## Hızlı dolum (onaylı, app/assets'te)
Kap boşalınca kullanıcı menüden doldurur: kabın üstünde eşya belirir, yana yatar, iki sallamayla döker, doğrulur,
kaybolur. **Yalnız eşya** (el ve kedi yok), nötr renkler (kap paletinden bağımsız, tek dosya).

| Ad | Kare | `ax`, `ay` | Hedef kap | Eşya |
|---|---|---|---|---|
| `prop_refill_food` | 56×56 | 28, 55 | `prop_food_bowl` | kraft mama torbası, etikette mama tanesi; 2×2 taneler |
| `prop_refill_water` | 56×56 | 28, 55 | `prop_water_bowl` | beyaz plastik sürahi (mavi kapak); içindeki su hep yatay, döktükçe azalır; su sütunu + sıçrama |
| `prop_refill_litter` | 64×64 | 32, 63 | `prop_litter_box` (açık tip) | gri-mavi kum torbası, etikette pati izi; 1×1 kum taneleri |

- `ax`/`ay` hedef kabın `ax`/`ay`'ı ile **aynı ekran noktasına** konur (zemin noktaları çakışır). Kare kabın üstüne
  taşar; yalnız yukarı uzar.
- 19 kare, `ms` 83 (≈ 1,6 sn): beliriş 3 (küçükten büyüğe) · yatma 3 · döküm 8 (iki sallama) · doğrulma 3 · kayboluş 2.
- Hepsi **en üstte** çizilir (kap ve kediden sonra). JSON: tek durum `play` (`back` boş, `front` = 0…18),
  `"state_ms": {"play": 83}`, ek alanlar `"fill_at": 10` ve `"target": [x, y]` (karede dökümün düştüğü nokta).
- Dosyalar paletsiz: `prop_refill_<tür>.png` + `prop_refill_<tür>.json`. Manifest:
  `"props": {..., "refill": {"food": "prop_refill_food", "water": "prop_refill_water", "litter": "prop_refill_litter"}}`.
- Uygulama kabı **`fill_at` karesinde** boştan doluya (kum kabında `used` → `clean`) çevirir; anim bitince kare
  kaldırılır. Döngü değildir.
- Kapaklı kum kabında (`hooded`) dolum için çizim yok: uygulama kabı yalnız `used` → `clean` yapar (yönetici, 2026-12-11).

## Eki-5: Balonlar (D grubu, onaylı, app/assets'te)
Kedinin başının üstünde kısa süre beliren küçük piksel simgeler (KARARLAR 2026-12-11: küçük, nadir, kısa).
Paletsiz, tek dosya: `balloon_<ad>.png` (şerit) + `balloon_<ad>.json`. Uygulama balonu **aynalamaz** (sola bakan
kedide de simge okunur kalır).

| Ad | Ne zaman (öneri) | Görünüş |
|---|---|---|
| `balloon_angry` | kum kabı dolu | kırmızı sinir işareti |
| `balloon_heart` | oyun / yakalama / sevme (1–2 kez) | kırmızı kalp |
| `balloon_drop` | su kabı boş | mavi damla |
| `balloon_food` | mama kabı boş | turuncu balık |
| `balloon_zzz` | uykuda (nadir) | baloncuksuz, beyaz dış çizgili üç Z yukarı süzülür |
| `balloon_exclaim` | imleci fark etti | turuncu ünlem |
| `balloon_question` | av kaçtı | mor soru işareti |

- Kare 21×20. Beyaz baloncuk (kedinin dış çizgi rengi `#3B3236`), alt satırlar hafif gölgeli, kuyruk sol altta.
  `ax`, `ay` = **kuyruğun uç pikseli** (4, 18).
- JSON: `{"name", "kind": "balloon", "frame_w", "frame_h", "ax", "ay", "frames": 3, "intro": [0], "loop": [1, 2],
  "outro": [0], "ms": {"intro": 90, "loop": 450, "outro": 90}}`. Kare 0 küçük boş baloncuk (beliriş/kayboluş),
  1–2 simgeli baloncuk (simge 1 px aşağı-yukarı). `balloon_zzz`: 4 kare, `intro`/`outro` boş, `loop` [0,1,2,3],
  `ms.loop` 500.
- Öneri süre: intro → loop 2–4 sn → outro (zzz uyku boyunca değil, ara ara 4–6 sn).
- **Baş noktası:** manifest `"balloons": {"names": [...], "head_top": {<döngü>: [dx, dy]}, "gap": 2}`. `head_top`
  kedinin o döngüdeki kulak ucunun, **kare-0 zemin noktasına** göre yeri (sağa bakarken; sola bakınca dx ters
  işaretli), döngü boyunca en yüksek değer. Balonun çapası (kuyruk ucu) `zemin + (dx·yön, dy − gap)` noktasına konur.
  Mikrolar ve `sit_wait_bowl` kendi döngüsünün noktasını kullanır; listede olmayan anda balon gösterilmez (ya da
  son nokta kullanılır). Ölçüm: 19 döngünün hiçbir karesinde balon kediyle çakışmıyor.
- Not: uygulama penceresi kedinin opak sınır kutusu kadar; balon görünürken pencere balonu da kapsamalı (balon
  kedinin üstüne ~20 px, sağa ~17 px taşar).


# Sürüm 2 eki-6 — mini oyun yakın plan parçaları (Adım 9, 2026-12-11; ONAYLI, app/assets/minigame/'de)

Tepsiden "Mama koy / Su koy / Kum temizle" seçilince ekranın ortasında açılan yakın plan (KARARLAR 2026-12-11: arka
plan karartılmış, krem duvar + ahşap zemin, 3/4 üst açı, paket yalnız yırtılır). Çizim **parça parça** verilir;
sahneyi, sürükle/eğ fiziğini, seviyeleri uygulama kurar. Üreten: `python3 studio/tools/minigame_anim.py export`.

## Dosyalar ve manifest
- Klasör `app/assets/minigame/`. Her parça: `mg_<ad>.png` (yatay şerit, kareler soldan sağa, alfa yalnız 0/255) +
  `mg_<ad>.json`. Paletli parçalarda şerit palet başına: `mg_<ad>_<palet>.png`, JSON ortak.
- Manifest: `"minigame": {"dir": "minigame", "panel": [120, 86], "scale": 3, "fps": 10, "names": [...],
  "palette_parts": {"bowl_food": "props.palettes", "bowl_water": "props.palettes", "tray": "props.litter.palettes"},
  "hooded_uses": "tray"}`. Paletli parça, kullanıcının seçtiği kap paletini (`props.palettes`) / kum paletini
  (`props.litter.palettes`) kullanır. Kapaklı kum kabında da yakın planda açık tepsi (`tray`) gösterilir (kullanıcı onayı).
- Ortak JSON alanları: `name` (`mg_<ad>`), `kind: "minigame"`, `frame_w`, `frame_h`, `frames`, `pivot` [x, y]
  (karenin içinde; parçanın konumu bu noktayla verilir). Küçük kareler hücrenin ortasına konmuştur.
- Panel 120×86 doğal piksel, ekrana **3×** en yakın komşu büyütme (360×258). Tüm koordinatlar doğal piksel.

## Parçalar
| Ad | Kareler | Önemli alanlar |
|---|---|---|
| `panel` | 1 | arka plan + çerçeve; `close_box` [x, y, w, h] = sağ üst × |
| `bowl_food_<palet>` | 11 | `levels` 0,0.1…1; `surface_y[i]` = o seviyede yüzeyin kare y'si (akış buraya kadar) |
| `bowl_water_<palet>` | 20 | `levels` 10 adım (0…`full_level` 0.85); seviye başına 2 parıltı karesi (`order` level-major) |
| `tray_<gri/bej/nane>` | 5 | `levels` 0.2…1.0, topaksız; `clump_area` = topak merkezleri için pivot'a göre alan |
| `clump` | 6 | 3 boy × [kumda (alt gölgeli, çizgisiz), gevşek (dış çizgili, küreğe/kovaya)] |
| `food_bag` | 77 | 0 kapalı; `tear` [1,10] yırtılma (6) + kopma (3) + açık (1), `tear_fps` 12; `opened_start` 11'den itibaren açık paket `lefts` × `angles` (left-major); `mouth[i]` = açıdaki ağız noktası (pivot'a göre); `uses_per_bag` 5 |
| `litter_bag` | 66 | aynı düzen, `lefts` 5 adım, `uses_per_bag` 4 |
| `jug` | 7 | `angles` 0…−90 (15°); `spout[i]` = döküm ağzı (pivot'a göre). Sınırsız, seviye sabit |
| `pour_kibble`, `pour_sand`, `pour_water` | 6 | dökülme akışı döngüsü; `tile_y` 48: dikey döşe, ağızdan `surface_y`'ye kırp; karenin x ortası = ağız x |
| `splash_water`, `splash_sand` | 4 | yüzeye çarpma döngüsü; `pivot` (9, 8) = yüzey noktası |
| `scoop` | 9 | 0 boş, 1 topaklı, `sift` [2,5] eleme döngüsü (kum yarıklardan düşer), `tip` [6,8] kovaya boşaltma (−15/−35/−55°) |
| `bin` | 2 | 0 kapalı, 1 açık; `mouth` = ağız (pivot'a göre), topak buraya düşer |
| `hint` | 7 | `names`: drag, tilt, tear, hold, wait (önce bitsin), full (tamam/dolu), bin (kovaya at); 13×13 |

- Açılar derece, **ekranda saat yönünün tersi negatif** (paket/sürahi sola, ağız aşağı döner). Uygulama en yakın
  açı karesini seçer; kare arası döndürme yapılmaz (piksel sanat bozulur).
- Paket kalan miktarı (`lefts`) penceredeki seviyedir; uygulama gerçek kalanı en yakın adıma yuvarlar.
- Akış (`pour_*`) karesi `fps` ile döner; yüzeye `splash_*` konur (mama için sıçrama yok, seviye karesi yeter).
- Önerilen süreler: yırtılma ~0,8 sn; dolum 2–3 sn; eleme döngüsü 4 kare × 100 ms, 1–2 tur.
- Denetim: `check_assets.py` mini oyun bölümü (dosyalar, boyut, alfa, boş kare, palet listeleri, açı/ağız sayıları).

# Sürüm 2 eki-7 — sevme (Adım 10, 2026-12-12; ONAYLI, app/assets'te)

Kullanıcı kediye tıklayınca kedi sevilir. Yalnız yandan; önden çizim yok. Hepsi 112×112, zemin noktası (48, 109),
`dx` 0, `view` "side". Sağ kenarda uygulama yatay aynalar (yandan kural).

| Ad | Döngü | Kare | Süre | Başlar / biter | Not |
|---|---|---|---|---|---|
| `sit_to_pet` | hayır | 13 × 67 ms (15 fps) | 0,87 sn | `sit_idle` kare 0 → `pet_purr` kare 0 | kafa ele kalkar, gözler kısılır, kulaklar gevşer |
| `pet_purr` | evet | 48 × 67 ms (15 fps) | 3,2 sn | — | okşama 1,6 sn'de bir (kafa iner-kalkar), mırlama = göğüste kare aşırı 1 px titreşim, kuyruk ucu salınır, döngüde bir yavaş göz kırpma |
| `pet_to_sit` | hayır | 13 × 67 ms (15 fps) | 0,87 sn | `pet_purr` kare 0 → `sit_idle` kare 0 | `sit_to_pet`'in tersi |
| `head_rub` | hayır | 39 kare (12 fps; birleşik kareler 166/249 ms) | 3,65 sn | `sit_idle` kare 0 → `sit_idle` kare 0 | mikro: öne uzanır, kafasını/yanağını iki kez sürter (gözler kapalı), oturuşa döner |

Geçişler: `sit_idle` → `sit_to_pet` → `pet_purr` (sevme sürdükçe döngü) → `pet_to_sit` → `sit_idle`. `head_rub`
`sit_idle`'ın mikrosu (imleç kedinin önünde, yakınken). Kedi oturmuyorsa uygulama önce oturtur (`stand_to_sit` vb.).
Dikişler `check_assets.py` EDGES'te (piksel piksel). `pet_purr` her kare değişir (mırlama), birleşik kare yoktur.
