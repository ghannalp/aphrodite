// Kafa: çok yuvarlak ve geniş (Scottish Fold). İki görünüm ve aralarında yumuşak geçiş (pose.face.view):
//   view 0 = yan profil, kedinin baktığı yöne (VARSAYILAN; sözleşme v2 "bakış yönü kuralı")
//   view 1 = izleyiciye dönük (yalnız seyrek *_watch mikrolarında)
// Maske: göz çevresi, burun köprüsü, ağız ve çene koyu mavi-gri; yanaklar ve kafa arkası açık.
// Göz/burun/ağız/bıyık piksel katmanında (face.js).
import { C } from "../../palette.js";
import { fluffOutline, polyPath, radGrad, xf } from "../../draw.js";
import { inBone, HS } from "../common.js";
import { addFill, addLine } from "../../lines.js";
import { mul, scale, lerp } from "../../geom.js";

// izleyiciye dönük (onaylı yüz, 2026-12-07)
export const HEAD_PTS = [
  [0, -13.4], [6.6, -12.2], [11.6, -7.6], [13.2, -4.4], [13.8, -1], [13.4, 5], [10, 9.8], [4, 12.2], [-3, 12.4], [-9.4, 10], [-13.2, 5], [-14, -1], [-11.8, -7.6], [-6.6, -12.2],
];
// Alın: kulağın önünden gözün üstüne dolgun, hafif dışbükey kubbe; gözün önünde kısa ve yumuşak girinti (stop),
// sonra burun köprüsü (kullanıcı: "kulaktan buruna düz rampa, darbe almış gibi" → düzeltildi).
// yan profil (sağa bakar) — Afrodit'in profil fotoğrafından ÖLÇÜLEREK (afrodit-profil.jpg; kafa yüksekliği 270 px
// = 25,8 birim, okşanırken ~13° öne eğik duruş düzeltildi): alçak ve düz kafa tepesi; alından burna geriye eğimli
// hat (alın ~45°, burun köprüsü ~30° dikeyden); burun ucu yüzün en önü; altında dik ağız-çene çıkıntısı;
// çeneden boğaza kavis. Kulak silüeti yükseltmez (kafanın yanına yatık, ears.js).
export const PROFILE_PTS = [
  [-2, -13.0], [4.2, -12.8], [9.4, -10.6], [12.6, -7.0], [13.6, -3.8], [15.4, -0.9], [16.6, 2.0], [16.0, 5.6], [14.0, 9.4], [6.5, 12.2], [-3, 12.4], [-9.6, 9.8], [-13.6, 2.5], [-11.2, -9.6],
];

export const viewOf = (pose) => Math.max(0, Math.min(1, pose.face?.view ?? 0));
/** face.flip: kafa aynalı (yüz geriye bakar; ör. kıvrık uykuda kuyruğa doğru). Dönüş: x çarpanı (1 / -1). */
export const flipOf = (pose) => (pose.face?.flip ? -1 : 1);

export function outline(view = 0) {
  const pts = PROFILE_PTS.map((p, i) => [lerp(p[0], HEAD_PTS[i][0], view), lerp(p[1], HEAD_PTS[i][1], view)]);
  // çene altı / yanak tüyü; profilde ağız-çene önü pürüzsüz kalsın (tutamlar çeneden geriye)
  const N = pts.length;
  return fluffOutline(pts, [
    { from: lerp(8.6, 6.6, view) / N, to: 11.4 / N, amp: 1.1, n: 5 },
  ], { steps: 10, seed: 17 });
}

export function draw(ctx, S) {
  const v = viewOf(S.pose);
  const L = (a, b) => lerp(a, b, v); // a: profil, b: dönük
  const fl = outline(v);
  const fx = flipOf(S.pose);
  const toWorld = mul(S.world.get("head"), scale(HS * fx, HS));
  addFill(S.layers, xf(toWorld, fl));
  // profil: çeneden yanağın arkasına iç çizgi — kafa boyundan ayrışsın (fotoğraftaki çene–yanak hattı)
  if (v < 0.5) addLine(S.layers, xf(toWorld, [[11.5, 9.6], [6, 11.2], [-1, 11.4], [-7, 9.4]]), 1);
  inBone(ctx, S, "head", () => {
    ctx.scale(HS * fx, HS);
    ctx.beginPath();
    polyPath(ctx, fl);
    // taban: yukarıdan ışık, alt kenara doğru hafif koyulaşma
    const g = ctx.createLinearGradient(0, -13, 0, 13);
    g.addColorStop(0, C.mist1); g.addColorStop(0.35, C.cream1); g.addColorStop(0.8, C.cream1); g.addColorStop(1, C.cream2);
    ctx.fillStyle = g;
    ctx.fill();
    ctx.save();
    ctx.clip();
    // alın: yukarı doğru yumuşakça açılan gri (profilde alnın önünde)
    ctx.fillStyle = radGrad(ctx, L(7, 1.5), L(-8, -6), 0, 9, [[0, C.mist2], [0.6, "rgba(184,181,186,0.5)"], [1, "rgba(184,181,186,0)"]]);
    ctx.fillRect(-14, -15, 30, 20);
    // maske: göz çevresi, burun köprüsü, ağız ve çene (profilde yüzün ön yarısında, ağız-çeneye inen koyu oval)
    ctx.save();
    // dönükte maske kafa ekseninde (önden model simetrik: bıyık/ağız iki yanda eş; eskiden 1,4 sağa kaymıştı)
    ctx.translate(L(12.6, 0), L(1.6, 2.2));
    ctx.rotate(L(-0.3, 0));
    ctx.scale(L(0.95, 0.88), L(1.05, 1.08));
    // profil: sert sınır yok — ağız/burunda koyu, göz çevresinde orta, yanak ve alına doğru 4 tonla açılır
    ctx.fillStyle = radGrad(ctx, 0, 0, 0, L(12, 10.4), v < 0.5 ? [
      [0, C.blue4], [0.2, C.blue3], [0.42, C.blue2], [0.62, C.blue1], [0.8, "rgba(184,181,186,0.75)"], [1, "rgba(184,181,186,0)"],
    ] : [
      [0, C.blue3], [0.45, C.blue3], [0.7, C.blue2], [0.86, C.blue1], [0.95, "rgba(164,166,179,0.5)"], [1, "rgba(164,166,179,0)"],
    ]);
    ctx.fillRect(-16, -16, 32, 32);
    ctx.restore();
    // burun köprüsü ve ağız çevresi biraz daha koyu
    if (v >= 0.5) {
      // burun köprüsü koyu; altında iki açık bıyık yastığı → koyu ağız çizgisi (ω) 1:1'de seçilsin
      ctx.fillStyle = radGrad(ctx, 0, 0.6, 0, 4.2, [[0, C.blue4], [1, "rgba(88,91,110,0)"]]);
      ctx.fillRect(-6, -5, 12, 11);
      for (const sx of [-1, 1]) {
        ctx.fillStyle = radGrad(ctx, sx * 3.0, 4.4, 0, 3.0, [[0, C.mist1], [0.55, "rgba(210,205,203,0.9)"], [1, "rgba(210,205,203,0)"]]);
        ctx.fillRect(sx * 3.0 - 4, 0, 8, 9);
      }
    }
    // yanak (profilde kafanın arka-alt yarısı): açık, dolgun
    ctx.fillStyle = radGrad(ctx, L(-5.5, -9.5), L(4.5, 6), 0, L(8, 6), [[0, "rgba(236,229,220,0.9)"], [1, "rgba(236,229,220,0)"]]);
    ctx.fillRect(-16, -4, 22, 18);
    ctx.restore();
  });
}
