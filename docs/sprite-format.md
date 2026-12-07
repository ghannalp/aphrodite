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
