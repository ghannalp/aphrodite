// Kafa: yuvarlak, yanaklar dolgun; yüz izleyiciye 3/4 dönük (iki göz de görünür).
// Mavi-gri maske burun–göz çevresinde yoğun, dışa doğru kreme açılır. Yanak altında yumuşak tüy.
// Gözler/burun/ağız piksel katmanında (face.js) — küçük boyutta net kalsınlar diye.
import { C } from "../../palette.js";
import { fluffOutline, polyPath, radGrad } from "../../draw.js";
import { inBone, HS } from "../common.js";

export const HEAD_PTS = [
  [0, -13.2], [7, -12.2], [11.8, -7.6], [13.6, -1], [13.2, 5], [10, 9.6], [3.5, 12.2], [-4, 12.4], [-10.5, 8.6], [-13.8, 1.5], [-12.6, -6.8], [-7, -12],
];

export function draw(ctx, S) {
  inBone(ctx, S, "head", () => {
    ctx.scale(HS, HS);
    const fl = fluffOutline(HEAD_PTS, [
      { from: 6.2 / 12, to: 9.6 / 12, amp: 1.2, n: 4 }, // yanak/çene altı tüyü
      { from: 9.6 / 12, to: 10.8 / 12, amp: 0.6, n: 2 },
    ], { steps: 10, seed: 17 });
    ctx.beginPath();
    polyPath(ctx, fl);
    ctx.fillStyle = C.cream1;
    ctx.fill();
    ctx.save();
    ctx.clip();
    // alın ve kafa üstü: hafif gri
    ctx.fillStyle = radGrad(ctx, 2, -9, 0, 12, [[0, C.mist1], [1, "rgba(211,204,201,0)"]]);
    ctx.fillRect(-16, -16, 32, 20);
    // maske: burun köprüsü merkezli
    ctx.fillStyle = radGrad(ctx, 10.5, 2, 0, 11, [
      [0, C.blue2], [0.3, C.blue1], [0.55, C.mist2], [0.8, "rgba(211,204,201,0.55)"], [1, "rgba(211,204,201,0)"],
    ]);
    ctx.fillRect(-16, -16, 32, 32);
    // gözlerin arasından alna uzanan mavi bant
    ctx.fillStyle = radGrad(ctx, 5.5, -4, 0, 7, [[0, "rgba(165,166,180,0.8)"], [1, "rgba(165,166,180,0)"]]);
    ctx.fillRect(-2, -12, 16, 14);
    // bıyık yastıkları: burnun altında iki açık tümsek
    ctx.fillStyle = radGrad(ctx, 9.2, 6.6, 0, 3.6, [[0, C.mist1], [1, "rgba(211,204,201,0)"]]);
    ctx.fillRect(4, 2, 10, 9);
    // yakın yanak: açık krem
    ctx.fillStyle = radGrad(ctx, -5, 5, 0, 9, [[0, "rgba(246,239,229,0.9)"], [1, "rgba(246,239,229,0)"]]);
    ctx.fillRect(-16, -6, 22, 20);
    ctx.restore();
  });
}
