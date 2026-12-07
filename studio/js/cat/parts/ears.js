// Katlanık kulaklar (Scottish Fold): tepenin iki köşesinde, öne-aşağı katlanmış küçük koyu kapaklar;
// üst kenarda açık tüy şeridi (fotoğraflardaki gibi). pose.angles.earN / earF ile hafif kıpırdar.
import { C } from "../../palette.js";
import { pathSmooth } from "../../draw.js";
import { inBone, HS } from "../common.js";
import { lerp } from "../../geom.js";
import { viewOf } from "./head.js";

function ear(ctx, cx, cy, s, rot, flip, side = false) {
  ctx.save();
  ctx.translate(cx, cy);
  ctx.rotate((rot * Math.PI) / 180);
  ctx.scale(s * flip, s);
  // kapak: dışta yüksek, içe/aşağı doğru katlanan uç
  ctx.beginPath();
  pathSmooth(ctx, [[-4.4, 1.8], [-4.2, -1.6], [-1.6, -3.6], [2.0, -3.4], [4.2, -1.2], [4.0, 2.0], [1.2, 2.4]], true, 0.9);
  ctx.fillStyle = side ? C.blue3 : C.blue4; // profilde kafanın yanına yatık kulak bir ton açık (fotoğraf)
  ctx.fill();
  // içte koyu kat gölgesi
  ctx.beginPath();
  pathSmooth(ctx, [[-1.4, 0.4], [1.6, -0.6], [3.4, 0.8], [2.2, 2.2], [-0.6, 1.8]], true, 0.9);
  ctx.fillStyle = side ? C.blue4 : C.blue5;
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
  const v = viewOf(S.pose);
  const L = (p, f) => lerp(p, f, v); // p: profil, f: izleyiciye dönük
  inBone(ctx, S, "head", () => {
    ctx.scale(HS, HS);
    // uzak kulak önce: profilde yakın kulağın arkasında saklanır, dönükte sağ üst köşeye açılır
    ear(ctx, L(-2.4, 9.2), L(-5.0, -9.4), L(0.5, 0.56), L(18, 30) - (a.earF || 0), -1, v < 0.5);
    // yakın kulak: profilde kafanın üst-arka yanına yatık, ucu öne-aşağı katlı kapak (silüeti yükseltmez,
    // profil fotoğrafındaki gibi); dönükte sol üst köşe
    // (ölçü: kulak ortası gözün kafa yüksekliğinin ~%53'ü kadar gerisinde, ~%12'si kadar yukarısında)
    ear(ctx, L(-3.2, -8.6), L(-5.4, -9.6), L(0.82, 0.62), L(22, -30) + (a.earN || 0), 1, v < 0.5);
  });
}
