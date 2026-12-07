// Kafa: çok yuvarlak ve geniş (Scottish Fold), yüz izleyiciye büyük ölçüde dönük (fotoğraflardaki gibi iki göz,
// ortada kısa burun). Maske: göz çevresi ve burun köprüsü mavi-gri; bıyık yastıkları ve çene açık.
// Göz/burun/ağız/bıyık piksel katmanında (face.js).
import { C } from "../../palette.js";
import { fluffOutline, polyPath, radGrad, xf } from "../../draw.js";
import { inBone, HS } from "../common.js";
import { addFill } from "../../lines.js";
import { mul, scale } from "../../geom.js";

export const HEAD_PTS = [
  [0, -13.4], [6.6, -12.2], [11.6, -7.6], [13.8, -1], [13.4, 5], [10, 9.8], [4, 12.2], [-3, 12.4], [-9.4, 10], [-13.2, 5], [-14, -1], [-11.8, -7.6], [-6.6, -12.2],
];

export function outline() {
  return fluffOutline(HEAD_PTS, [
    { from: 5.6 / 13, to: 10.4 / 13, amp: 1.1, n: 5 }, // çene altı / yanak tüyü
  ], { steps: 10, seed: 17 });
}

export function draw(ctx, S) {
  const fl = outline();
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
    // alın: ortada yukarı doğru yumuşakça açılan gri
    ctx.fillStyle = radGrad(ctx, 1.5, -6, 0, 9, [[0, C.mist2], [0.6, "rgba(184,181,186,0.5)"], [1, "rgba(184,181,186,0)"]]);
    ctx.fillRect(-12, -15, 26, 18);
    // maske: gözleri, burun köprüsünü, ağız ve çeneyi kaplayan koyu oval
    ctx.save();
    ctx.translate(1.4, 2.2);
    ctx.scale(0.88, 1.08);
    ctx.fillStyle = radGrad(ctx, 0, 0, 0, 10.4, [
      [0, C.blue3], [0.45, C.blue3], [0.7, C.blue2], [0.86, C.blue1], [0.95, "rgba(164,166,179,0.5)"], [1, "rgba(164,166,179,0)"],
    ]);
    ctx.fillRect(-14, -14, 28, 28);
    ctx.restore();
    // burun köprüsü ve ağız çevresi biraz daha koyu
    ctx.fillStyle = radGrad(ctx, 1.6, 3, 0, 5, [[0, C.blue4], [1, "rgba(88,91,110,0)"]]);
    ctx.fillRect(-4, -3, 11, 12);
    ctx.restore();
  });
}
