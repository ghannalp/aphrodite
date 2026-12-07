// Kafa: çok yuvarlak ve geniş (Scottish Fold). İki görünüm ve aralarında yumuşak geçiş (pose.face.view):
//   view 0 = yan profil, kedinin baktığı yöne (VARSAYILAN; sözleşme v2 "bakış yönü kuralı")
//   view 1 = izleyiciye dönük (yalnız seyrek *_watch mikrolarında)
// Maske: göz çevresi, burun köprüsü, ağız ve çene koyu mavi-gri; yanaklar ve kafa arkası açık.
// Göz/burun/ağız/bıyık piksel katmanında (face.js).
import { C } from "../../palette.js";
import { fluffOutline, polyPath, radGrad, xf } from "../../draw.js";
import { inBone, HS } from "../common.js";
import { addFill } from "../../lines.js";
import { mul, scale, lerp } from "../../geom.js";

// izleyiciye dönük (onaylı yüz, 2026-12-07)
export const HEAD_PTS = [
  [0, -13.4], [6.6, -12.2], [11.6, -7.6], [13.8, -1], [13.4, 5], [10, 9.8], [4, 12.2], [-3, 12.4], [-9.4, 10], [-13.2, 5], [-14, -1], [-11.8, -7.6], [-6.6, -12.2],
];
// yan profil (sağa bakar): yuvarlak kafatası, kısa burun köprüsü, öne çıkan küçük burun, kısa ağız, yuvarlak çene
export const PROFILE_PTS = [
  [-1, -13.2], [6.2, -11.8], [11.2, -7.4], [13.6, -2.8], [15.2, 1.0], [14.2, 4.4], [10.8, 8.0], [4.6, 11.0], [-3, 12.0], [-9.6, 9.8], [-13.4, 4.0], [-13.6, -3.0], [-9.6, -10.4],
];

export const viewOf = (pose) => Math.max(0, Math.min(1, pose.face?.view ?? 0));

export function outline(view = 0) {
  const pts = PROFILE_PTS.map((p, i) => [lerp(p[0], HEAD_PTS[i][0], view), lerp(p[1], HEAD_PTS[i][1], view)]);
  return fluffOutline(pts, [
    { from: 5.6 / 13, to: 10.4 / 13, amp: 1.1, n: 5 }, // çene altı / yanak tüyü
  ], { steps: 10, seed: 17 });
}

export function draw(ctx, S) {
  const v = viewOf(S.pose);
  const L = (a, b) => lerp(a, b, v); // a: profil, b: dönük
  const fl = outline(v);
  addFill(S.layers, xf(mul(S.world.get("head"), scale(HS)), fl));
  inBone(ctx, S, "head", () => {
    ctx.scale(HS, HS);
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
    ctx.fillStyle = radGrad(ctx, L(6, 1.5), L(-6.5, -6), 0, 9, [[0, C.mist2], [0.6, "rgba(184,181,186,0.5)"], [1, "rgba(184,181,186,0)"]]);
    ctx.fillRect(-14, -15, 30, 20);
    // maske: göz çevresi, burun köprüsü, ağız ve çene (profilde yüzün ön yarısında, ağız-çeneye inen koyu oval)
    ctx.save();
    ctx.translate(L(9.6, 1.4), L(1.8, 2.2));
    ctx.rotate(L(-0.25, 0));
    ctx.scale(L(0.86, 0.88), L(1.12, 1.08));
    ctx.fillStyle = radGrad(ctx, 0, 0, 0, L(9.6, 10.4), [
      [0, C.blue3], [0.45, C.blue3], [0.7, C.blue2], [0.86, C.blue1], [0.95, "rgba(164,166,179,0.5)"], [1, "rgba(164,166,179,0)"],
    ]);
    ctx.fillRect(-16, -16, 32, 32);
    ctx.restore();
    // burun köprüsü ve ağız çevresi biraz daha koyu
    ctx.fillStyle = radGrad(ctx, L(12.6, 1.6), L(2.2, 3), 0, L(4.6, 5), [[0, C.blue4], [1, "rgba(88,91,110,0)"]]);
    ctx.fillRect(-4 + L(9, 0), -4, 14, 13);
    // yanak (profilde kafanın arka-alt yarısı): açık, dolgun
    ctx.fillStyle = radGrad(ctx, L(-5.5, -9.5), L(4.5, 6), 0, L(8, 6), [[0, "rgba(236,229,220,0.9)"], [1, "rgba(236,229,220,0)"]]);
    ctx.fillRect(-16, -4, 22, 18);
    ctx.restore();
  });
}
