// Gövde + boyun tek parça: dış hat noktaları kalça / omurga / göğüs / boyun kemiklerine bağlı,
// aralarından tek yumuşak eğri geçer. Böylece boyun "ayrı parça" gibi görünmez, gövde eğildikçe hat esner.
import { C } from "../../palette.js";
import { fluffOutline, polyPath, linGrad, radGrad } from "../../draw.js";
import { P } from "../common.js";
import { addFill } from "../../lines.js";

/** Dış hat noktaları (saat yönü, sırtın arkasından başlar). */
export function bodyPoints(S) {
  const sy = S.pose.body?.sy ?? 1;   // gövde derinliği çarpanı (ayakta: referans oranı)
  const Q = (S2, bone, [x, y]) => P(S2, bone, [x, bone === "neck" ? y : y * sy]);
  const b = S.pose.breath || 0;      // 0..1 nefes
  const fat = S.pose.body?.fat || 0; // loaf/uyku: göbek yanlara yayılır
  const tuck = S.pose.body?.tuck || 0; // ayakta: karın arka bacaklara doğru içeri çekilir
  const fr = S.pose.body?.front || 0;  // ön yarı dolgunluğu: kalın boyun, öne taşan dolgun göğüs (px)
  return [
    Q(S, "hips", [-6, -15.5 - b * 0.3]),            // 0 sağrı üstü
    Q(S, "spine", [14, -16.5 - b * 0.6]),           // 1 sırt ortası
    Q(S, "chest", [-2, -16 - b * 0.4]),             // 2 omuz üstü (cidago)
    Q(S, "neck", [6, -8 - fr * 0.5]),               // 3 ense
    Q(S, "neck", [14, -8]),                         // 4 ense (kafanın altında kalır)
    Q(S, "neck", [13, 9 + fr]),                     // 5 boğaz (kafanın altında)
    Q(S, "chest", [11 + fr, 4 + fr * 0.8 + b * 0.3]), // 6 göğüs önü
    Q(S, "chest", [6 + fr * 0.6, 15 + b * 0.6 + fat]), // 7 göğüs altı
    Q(S, "spine", [15, 17.5 + b * 1.0 + fat * 1.4]),// 8 karın önü
    Q(S, "spine", [4, 17 + b * 0.8 + fat * 1.2 - tuck]),   // 9 karın arkası
    Q(S, "hips", [-6, 14 + fat - tuck * 1.3]),                   // 10 böğür / uyluk altı
    Q(S, "hips", [-16.5, 3]),                       // 11 sağrı arkası
    Q(S, "hips", [-15, -9]),                        // 12 sağrı arka üstü
  ];
}

export function draw(ctx, S) {
  const pts = bodyPoints(S);
  const N = pts.length;
  const tufts = [
    { from: 5.3 / N, to: 7.6 / N, amp: 1.0 + (S.pose.body?.front || 0) * 0.15, n: 3 }, // göğüs yelesi
    { from: 7.6 / N, to: 10.2 / N, amp: 0.8, n: 5 },  // karın tüyü
    { from: 10.4 / N, to: 12.4 / N, amp: 0.9, n: 3 }, // "pantolon"
  ];
  const outline = fluffOutline(pts, tufts, { steps: 10, seed: 3 });
  S.bodyOutline = outline;
  addFill(S.layers, outline);
  ctx.beginPath();
  polyPath(ctx, outline);
  const top = P(S, "spine", [14, -18]), bot = P(S, "spine", [14, 19]);
  ctx.fillStyle = linGrad(ctx, top[0], top[1], bot[0], bot[1], [
    [0, C.mist1], [0.2, C.cream2], [0.38, C.cream1], [0.62, C.cream1], [0.8, C.cream2], [0.92, C.cream3], [1, C.cream4],
  ]);
  ctx.fill();
  // Sırtta hafif gri tül (colorpoint kedilerde sırt hafif koyulaşır) + omuz arkasında yumuşak gölge.
  ctx.save();
  ctx.clip();
  // sağrı arkasında ve göğüs altında hacim gölgesi
  for (const [bone, p, r] of [["hips", [-10, 6], 10], ["chest", [2, 12], 8]]) {
    const q = P(S, bone, p);
    ctx.fillStyle = radGrad(ctx, q[0], q[1], 0, r, [[0, "rgba(198,188,177,0.85)"], [1, "rgba(198,188,177,0)"]]);
    ctx.fillRect(q[0] - r, q[1] - r, 2 * r, 2 * r);
  }
  ctx.restore();
}
