// Katlanık kulaklar (Scottish Fold): tepenin iki köşesinde, öne-aşağı katlanmış küçük koyu kapaklar;
// üst kenarda açık tüy şeridi (fotoğraflardaki gibi). pose.angles.earN / earF ile hafif kıpırdar.
import { C } from "../../palette.js";
import { pathSmooth } from "../../draw.js";
import { inBone, HS } from "../common.js";
import { lerp } from "../../geom.js";
import { viewOf, flipOf } from "./head.js";

function ear(ctx, cx, cy, s, rot, flip, side = false) {
  ctx.save();
  ctx.translate(cx, cy);
  ctx.rotate((rot * Math.PI) / 180);
  ctx.scale(s * flip, s);
  // kapak: dışta yüksek, içe/aşağı doğru katlanan uç
  ctx.beginPath();
  pathSmooth(ctx, [[-4.4, 1.8], [-4.2, -1.6], [-1.6, -3.6], [2.0, -3.4], [4.2, -1.2], [4.0, 2.0], [1.2, 2.4]], true, 0.9);
  ctx.fillStyle = C.blue4;
  ctx.fill();
  // içte koyu kat gölgesi (yalnız dönük görünümde; profilde kafa üstündeki kapakta iç çizgi yok)
  if (!side) {
  ctx.beginPath();
  pathSmooth(ctx, [[-1.4, 0.4], [1.6, -0.6], [3.4, 0.8], [2.2, 2.2], [-0.6, 1.8]], true, 0.9);
  ctx.fillStyle = C.blue5;
  ctx.fill();
  }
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
    ctx.scale(HS * flipOf(S.pose), HS);
    // uzak kulak önce: profilde yakın kulağın arkasında saklanır, dönükte sağ üst köşeye açılır
    // kulaklar %30 büyük (kullanıcı: "belirginliği açısından biraz daha büyük")
    // earLiftN/F: kulak kıpırtısında kapak yukarı kalkar (açıyla birlikte 1:1'de 2–3 px fark edilir hareket, eki-2)
    ear(ctx, L(2.6, 9.6), L(-11.8, -9.8) - (a.earLiftF || 0), L(0.65, 0.73), L(16, 30) - (a.earF || 0), -1, v < 0.5);
    // yakın kulak — dönükte sol üst köşe;
    // profil: kafanın TEPESİNDE, gözün üstünün biraz gerisinde; öne-aşağı katlı küçük kapak, siluetten ~1 px taşar
    ear(ctx, L(1.2, -9.0), L(-11.6, -10.0) - (a.earLiftN || 0), L(0.94, 0.8), L(16, -30) + (a.earN || 0), 1, v < 0.5);
  });
}
