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
  // 0..1 nefes × genlik (uykuda belirgin: breathAmp 2 → göğüs/sırt 1–2 px)
  const b = (S.pose.breath || 0) * (S.pose.breathAmp ?? 1);
  const fat = S.pose.body?.fat || 0; // loaf/uyku: göbek yanlara yayılır
  const tuck = S.pose.body?.tuck || 0; // ayakta: karın arka bacaklara doğru içeri çekilir
  const fr = S.pose.body?.front || 0;  // ön yarı dolgunluğu: kalın boyun, öne taşan dolgun göğüs (px)
  const pts = [
    Q(S, "hips", [-6, -15.5 - b * 0.3]),            // 0 sağrı üstü
    Q(S, "spine", [14, -16.5 - b * 0.6]),           // 1 sırt ortası
    Q(S, "chest", [-2, -16 - b * 0.4]),             // 2 omuz üstü (cidago)
    Q(S, "neck", [5, -7 - fr * 0.4]),               // 3 ense (kısa, kalın boyun; kafa gerçek oranında)
    Q(S, "neck", [10, -6]),                         // 4 ense (kafanın altında kalır)
    Q(S, "neck", [10, 7.5 + fr]),                   // 5 boğaz (kafanın altında)
    Q(S, "chest", [11 + fr, 4 + fr * 0.8 + b * 0.3]), // 6 göğüs önü
    Q(S, "chest", [6 + fr * 0.6, 15 + b * 0.6 + fat]), // 7 göğüs altı
    Q(S, "spine", [15, 17.5 + b * 1.0 + fat * 1.4]),// 8 karın önü
    Q(S, "spine", [4, 17 + b * 0.8 + fat * 1.2 - tuck]),   // 9 karın arkası
    Q(S, "hips", [-6, 14 + fat - tuck * 1.3]),                   // 10 böğür / uyluk altı
    Q(S, "hips", [-16.5, 3]),                       // 11 sağrı arkası
    Q(S, "hips", [-15, -9]),                        // 12 sağrı arka üstü
  ];
  if (fr > 0) {
    // Ayakta göğüs önü: yandan duran kedi referansında ÖLÇÜLEN boğaz–göğüs–ön kol hattı (studio/local/
    // referans-olcumleri.md). Göğüs çerçevesinde (derinlik çarpanı yok), dolgu kenarı. Çene altından boğaz aşağı ve
    // hafif geri iner; göğsün en önü omuzun ~3 px önünde; oradan hafif kavisle ön bacağın ön kenarına iner.
    // Öne şişkin "yele" yok. fr ile eski noktalardan yumuşakça karışır (geçişlerde sıçrama olmaz).
    const k = Math.min(1, fr / 3);
    const mix = (a, c) => [a[0] + (c[0] - a[0]) * k, a[1] + (c[1] - a[1]) * k];
    const p6 = pts[6], p7 = pts[7];
    const along = (t) => [p6[0] + (p7[0] - p6[0]) * t, p6[1] + (p7[1] - p6[1]) * t];
    const F = (x, y) => P(S, "chest", [x, y + (y > 0 ? b * 0.4 : 0)]);
    pts[5] = mix(pts[5], F(12, -4.5));   // boğaz (çenenin altında)
    pts[6] = mix(p6, F(11.2, -1.5));     // göğsün en önü (ref 271,130)
    const extra = [
      mix(along(0.3), F(10.1, 3)),        // ref 267,146
      mix(along(0.55), F(8.6, 5.8)),      // ref 264,150
      mix(along(0.8), F(6.4, 7.9)),       // ref 259,154
    ];
    pts[7] = mix(p7, F(3.6, 11.5));      // ref 252,162 → ön bacağın ön kenarına bağlanır
    pts.splice(7, 0, ...extra);
  }
  return pts;
}

export function draw(ctx, S) {
  const pts = bodyPoints(S);
  const N = pts.length;
  const ins = N - 13; // dolgun göğüste fazladan yay noktaları var
  const k = Math.min(1, (S.pose.body?.front || 0) / 3);
  const tufts = [
    // göğüs yelesi: dolgun göğüste kenar temiz bir yay kalsın diye tutamlar çok hafif (tüy dokusu içte)
    { from: 5.3 / N, to: (7.6 + ins) / N, amp: 1.0 - 0.92 * k, n: 3 + ins },
    { from: (7.6 + ins) / N, to: (10.2 + ins) / N, amp: 0.8, n: 5 },  // karın tüyü
    { from: (10.4 + ins) / N, to: (12.4 + ins) / N, amp: 0.9, n: 3 }, // "pantolon"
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
