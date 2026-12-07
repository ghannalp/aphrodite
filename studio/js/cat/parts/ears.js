// Katlanık kulaklar (Scottish Fold): tepenin iki köşesinde, öne-aşağı katlanmış küçük koyu kapaklar;
// üst kenarda açık tüy şeridi (fotoğraflardaki gibi). pose.angles.earN / earF ile hafif kıpırdar.
import { C } from "../../palette.js";
import { pathSmooth } from "../../draw.js";
import { inBone, HS } from "../common.js";

function ear(ctx, cx, cy, s, rot, flip) {
  ctx.save();
  ctx.translate(cx, cy);
  ctx.rotate((rot * Math.PI) / 180);
  ctx.scale(s * flip, s);
  // kapak: dışta yüksek, içe/aşağı doğru katlanan uç
  ctx.beginPath();
  pathSmooth(ctx, [[-4.4, 1.8], [-4.2, -1.6], [-1.6, -3.6], [2.0, -3.4], [4.2, -1.2], [4.0, 2.0], [1.2, 2.4]], true, 0.9);
  ctx.fillStyle = C.blue4;
  ctx.fill();
  // içte koyu kat gölgesi
  ctx.beginPath();
  pathSmooth(ctx, [[-1.4, 0.4], [1.6, -0.6], [3.4, 0.8], [2.2, 2.2], [-0.6, 1.8]], true, 0.9);
  ctx.fillStyle = C.blue5;
  ctx.fill();
  // üst kenarda açık tüy
  ctx.beginPath();
  pathSmooth(ctx, [[-3.8, -1.4], [-1.4, -3.3], [2.0, -3.1], [3.6, -1.6], [1.6, -2.2], [-1.4, -2.2]], true, 0.9);
  ctx.fillStyle = C.blue1;
  ctx.fill();
  ctx.restore();
}

export function draw(ctx, S) {
  const a = S.pose.angles || {};
  inBone(ctx, S, "head", () => {
    ctx.scale(HS, HS);
    ear(ctx, -8.6, -9.6, 0.62, -30 + (a.earN || 0), 1);  // yakın kulak (sol üst)
    ear(ctx, 9.2, -9.4, 0.56, 30 - (a.earF || 0), -1);   // uzak kulak (sağ üst)
  });
}
