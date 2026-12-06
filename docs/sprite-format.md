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
