// Katlanık kulaklar (Scottish Fold): tepenin iki köşesinde, öne-aşağı katlanmış küçük koyu kapaklar;
// üst kenarda açık tüy şeridi (fotoğraflardaki gibi). pose.angles.earN / earF ile hafif kıpırdar.
import { C } from "../../palette.js";
import { pathSmooth, linGrad, sampleClosed } from "../../draw.js";
import { addLine, addFill } from "../../lines.js";
import { SCALE } from "../../render.js";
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
// kafanın üst köşesinde ~6,5 px genişlik (iç kenar ±6,2, dış ±13); üstü (kat yeri) YUVARLAK kubbe, tepeden ~1 px yukarıda; kapağın ucu
// DIŞA-AŞAĞI sarkar ve yanak hattını ~2 px aşar → ucun altında küçük bir boşluk (çentik) kalır: kulak kafa
// köşesini kare doldurmaz, köşeye yatmış kapak okunur. Alt kenar (kapağın kenarı) içten-yukarıdan dışa-aşağıya
// çapraz iner, altında alında gölge; kat yeri (kubbenin üstü) ışık alır.
// Koordinatlar gerçek px, kafa merkezine göre, SAĞ kulak; sol kulak aynası. Dönüş/kalkış iç tabandan.
const FRONT_EAR = [[6.2, -10.8], [7.2, -12.1], [8.8, -12.7], [10.6, -12.4], [12.0, -11.4], [12.8, -9.8], [13.1, -7.8],
  [12.9, -5.8], [12.2, -6.3], [11.0, -7.6], [9.4, -9.1], [7.6, -10.3]];
// kapağın altında alına düşen gölge (iç çizgi, alt kenarın hemen altı)
const FRONT_EAR_SHADOW = [[7.6, -9.5], [9.4, -8.3], [11.0, -6.8], [12.0, -5.4]];
// kat yeri: kubbenin hemen içinde açık şerit
const FRONT_EAR_CREASE = [[7.4, -11.4], [8.8, -11.9], [10.6, -11.6], [11.9, -10.6], [12.4, -9.2]];
function frontEar(ctx, S, sx, rot, lift) {
  ctx.save();
  ctx.scale(sx / HS, 1 / HS); // ctx kafa yerelinde HS ölçekli; burada gerçek px
  ctx.translate(5.4, -10.2 - lift);
  ctx.rotate((rot * Math.PI) / 180);
  ctx.translate(-5.4, 10.2);
  const tf = ctx.getTransform();
  ctx.beginPath(); pathSmooth(ctx, FRONT_EAR, true, 0.8);
  // kat yeri (üst) ışık alır, sarkan uç koyu
  ctx.fillStyle = linGrad(ctx, 8.5, -12.4, 12.4, -6, [[0, C.blue3], [0.45, C.blue4], [1, C.blue5]]);
  ctx.fill();
  ctx.save(); ctx.clip();
  ctx.beginPath(); pathSmooth(ctx, FRONT_EAR_CREASE, false, 0.8);
  ctx.strokeStyle = C.blue2; ctx.lineWidth = 1.1; ctx.lineCap = "round";
  ctx.stroke();
  ctx.restore();
  ctx.restore();
  if (S.layers) {
    // ctx dönüşümü 8× tuval pikselinde; iç çizgi katmanı 112'lik pikselde → SCALE'e böl
    const toPx = (p) => { const q = tf.transformPoint({ x: p[0], y: p[1] }); return [q.x / SCALE, q.y / SCALE]; };
    addLine(S.layers, FRONT_EAR_SHADOW.map(toPx), 1);
    addFill(S.layers, sampleClosed(FRONT_EAR, 4, 0.8).map(toPx));
  }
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
