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

// Önden (view ≥ 0,75) katlı kulak — poz-a'dan ölçüldü (referans-olcumleri.md "Önden yatış — yüz ayrıntıları"):
// kafanın üst köşesinde ~7 px genişlik, tepeden yalnız ~1 px yukarıda yuvarlak kubbe; kapağın ucu DIŞA-AŞAĞI
// katlanır (sivri/dik değil), alt kenarı (kat çizgisi) alna yatık. Koordinatlar gerçek px, kafa merkezine göre,
// SAĞ kulak; sol kulak aynası. Dönüş/kalkış iç tabandan (alna yapıştığı yer).
const FRONT_EAR = [[5.0, -10.5], [5.9, -12.1], [8.2, -12.9], [10.7, -12.5], [12.2, -11.0], [12.7, -9.0], [12.3, -7.3], [11.0, -7.6], [8.6, -8.9], [6.4, -9.8]];
const FRONT_EAR_RIM = [[5.8, -11.4], [6.3, -12.2], [8.2, -12.9], [10.7, -12.5], [12.2, -11.0], [12.4, -10.0], [10.6, -11.2], [8.2, -11.8], [6.6, -11.2]];
function frontEar(ctx, S, sx, rot, lift) {
  ctx.save();
  ctx.scale(sx / HS, 1 / HS); // ctx kafa yerelinde HS ölçekli; burada gerçek px
  ctx.translate(5.4, -10.2 - lift);
  ctx.rotate((rot * Math.PI) / 180);
  ctx.translate(-5.4, 10.2);
  ctx.beginPath(); pathSmooth(ctx, FRONT_EAR, true, 0.8);
  ctx.fillStyle = C.blue4; ctx.fill();
  // üst kenarda açık tüy (kubbe), kat çizgisine doğru koyu
  ctx.beginPath(); pathSmooth(ctx, FRONT_EAR_RIM, true, 0.8);
  ctx.fillStyle = C.blue2; ctx.fill();
  ctx.beginPath(); pathSmooth(ctx, [[7.2, -9.6], [9.4, -9.4], [11.6, -8.0], [12.2, -7.4], [11.0, -7.6], [8.6, -8.9]], true, 0.8);
  ctx.fillStyle = C.blue5; ctx.fill();
  ctx.restore();
}

export function draw(ctx, S) {
  const a = S.pose.angles || {};
  const v = viewOf(S.pose);
  if (v >= 0.75) {
    inBone(ctx, S, "head", () => {
      ctx.scale(HS * flipOf(S.pose), HS);
      // earN: sol (izleyiciye göre) kulak, earF: sağ; pozitif açı ucu yukarı kaldırır
      frontEar(ctx, S, -1, -(a.earN || 0), a.earLiftN || 0);
      frontEar(ctx, S, 1, -(a.earF || 0), a.earLiftF || 0);
    });
    return;
  }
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
