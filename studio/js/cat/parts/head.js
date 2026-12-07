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
    // maske: göz çevresi + burun köprüsü (geniş, yumuşak)
    ctx.fillStyle = radGrad(ctx, 1.5, -1, 0, 13, [
      [0, C.blue2], [0.35, C.blue1], [0.62, C.mist2], [0.85, "rgba(210,205,203,0.5)"], [1, "rgba(210,205,203,0)"],
    ]);
    ctx.fillRect(-16, -16, 32, 32);
    // burun köprüsünde koyu dikey bant (fotoğraftaki gibi)
    ctx.fillStyle = radGrad(ctx, 1.6, 0, 0, 4.5, [[0, C.blue3], [1, "rgba(111,114,134,0)"]]);
    ctx.fillRect(-4, -6, 11, 10);
    // bıyık yastıkları ve ağız çevresi: açık
    ctx.fillStyle = radGrad(ctx, 1.4, 6.2, 0, 5.5, [[0, C.cream1], [0.6, "rgba(236,229,220,0.8)"], [1, "rgba(236,229,220,0)"]]);
    ctx.fillRect(-6, 1, 15, 11);
    // yanaklar: açık, dolgun
    for (const cx of [-9.5, 10.5]) {
      ctx.fillStyle = radGrad(ctx, cx, 6, 0, 6, [[0, "rgba(236,229,220,0.9)"], [1, "rgba(236,229,220,0)"]]);
      ctx.fillRect(cx - 7, -1, 14, 14);
    }
    ctx.restore();
  });
}
