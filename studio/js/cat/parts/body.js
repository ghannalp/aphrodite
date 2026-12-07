// Gövde + boyun tek parça: dış hat noktaları kalça / omurga / göğüs / boyun kemiklerine bağlı,
// aralarından tek yumuşak eğri geçer. Böylece boyun "ayrı parça" gibi görünmez, gövde eğildikçe hat esner.
import { C } from "../../palette.js";
import { fluffOutline, polyPath, linGrad, radGrad } from "../../draw.js";
import { P } from "../common.js";
import { addFill } from "../../lines.js";

/** Dış hat noktaları (saat yönü, sırtın arkasından başlar). */
export function bodyPoints(S) {
  const b = S.pose.breath || 0;      // 0..1 nefes
  const fat = S.pose.body?.fat || 0; // loaf/uyku: göbek yanlara yayılır
  const tuck = S.pose.body?.tuck || 0; // ayakta: karın arka bacaklara doğru içeri çekilir
  return [
    P(S, "hips", [-6, -15.5 - b * 0.3]),            // 0 sağrı üstü
    P(S, "spine", [14, -16.5 - b * 0.6]),           // 1 sırt ortası
    P(S, "chest", [-2, -16 - b * 0.4]),             // 2 omuz üstü (cidago)
    P(S, "neck", [6, -8]),                          // 3 ense
    P(S, "neck", [14, -8]),                         // 4 ense (kafanın altında kalır)
    P(S, "neck", [13, 9]),                          // 5 boğaz (kafanın altında)
    P(S, "chest", [11, 4 + b * 0.3]),               // 6 göğüs önü
    P(S, "chest", [6, 15 + b * 0.6 + fat]),         // 7 göğüs altı
    P(S, "spine", [15, 17.5 + b * 1.0 + fat * 1.4]),// 8 karın önü
    P(S, "spine", [4, 17 + b * 0.8 + fat * 1.2 - tuck]),   // 9 karın arkası
    P(S, "hips", [-6, 14 + fat - tuck * 1.3]),                   // 10 böğür / uyluk altı
    P(S, "hips", [-16.5, 3]),                       // 11 sağrı arkası
    P(S, "hips", [-15, -9]),                        // 12 sağrı arka üstü
  ];
}

export function draw(ctx, S) {
  const pts = bodyPoints(S);
  const N = pts.length;
  const tufts = [
    { from: 5.3 / N, to: 7.6 / N, amp: 1.0, n: 3 },   // göğüs yelesi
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
  const sh = P(S, "chest", [-6, 4]);
  ctx.fillStyle = radGrad(ctx, sh[0], sh[1], 0, 9, [[0, "rgba(207,192,172,0.9)"], [1, "rgba(207,192,172,0)"]]);
  ctx.fillRect(sh[0] - 10, sh[1] - 10, 20, 20);
  // sağrı arkasında ve göğüs altında hacim gölgesi
  for (const [bone, p, r] of [["hips", [-10, 6], 10], ["chest", [2, 12], 8]]) {
    const q = P(S, bone, p);
    ctx.fillStyle = radGrad(ctx, q[0], q[1], 0, r, [[0, "rgba(198,188,177,0.85)"], [1, "rgba(198,188,177,0)"]]);
    ctx.fillRect(q[0] - r, q[1] - r, 2 * r, 2 * r);
  }
  ctx.restore();
}
