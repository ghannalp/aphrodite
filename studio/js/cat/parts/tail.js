// Kuyruk: kalın, kabarık; dipte krem, uca doğru mavi-gri koyulaşır. Kenarında yumuşak tutamlar.
import { C } from "../../palette.js";
import { tubeOutline, fluffOutline, polyPath } from "../../draw.js";
import { TAIL_N, TAIL_SEG } from "../rig_side.js";
import { P } from "../common.js";
import { addFill, addLine } from "../../lines.js";

export function draw(ctx, S) {
  const center = [];
  for (let i = 0; i < TAIL_N; i++) center.push(P(S, `tail${i}`, [0, 0]));
  center.push(P(S, `tail${TAIL_N - 1}`, [TAIL_SEG, 0]));
  // ara noktalar: daha yumuşak tüp
  const dense = [];
  for (let i = 0; i < center.length - 1; i++) {
    dense.push(center[i]);
    dense.push([(center[i][0] + center[i + 1][0]) / 2, (center[i][1] + center[i + 1][1]) / 2]);
  }
  dense.push(center[center.length - 1]);
  const n = dense.length;
  const tw = S.pose.tailW ?? 1; // kalınlık çarpanı (dönüşte yatay sıkışmayı telafi eder)
  const radii = dense.map((_, i) => {
    const u = i / (n - 1);
    return tw * (4.4 + 2.0 * Math.sin(Math.min(1, u * 1.5) * Math.PI * 0.5) - (u > 0.85 ? (u - 0.85) * 10 : 0));
  });
  const out = tubeOutline(dense, radii, 8);
  const fl = fluffOutline(out, [{ from: 0.02, to: 0.98, amp: 0.95, n: 18 }], { steps: 2, seed: 21 });
  addFill(S.layers, fl);
  if (S.pose.tailFront) addLine(S.layers, fl, 1);
  ctx.beginPath();
  polyPath(ctx, fl);
  // Uzunluk boyunca kesintisiz renk: merkez çizgisi boyunca sık, üst üste binen dairelerle boya.
  ctx.save();
  ctx.clip();
  const stops = [[0, C.cream1], [0.35, C.mist1], [0.6, C.blue1], [0.82, C.blue2], [1, C.blue3]];
  const steps = 48;
  for (let k = 0; k <= steps; k++) {
    const u = k / steps;
    const f = u * (n - 1), i = Math.min(n - 2, Math.floor(f)), t = f - i;
    const x = dense[i][0] + (dense[i + 1][0] - dense[i][0]) * t;
    const y = dense[i][1] + (dense[i + 1][1] - dense[i][1]) * t;
    const r = radii[i] + (radii[i + 1] - radii[i]) * t;
    ctx.beginPath();
    ctx.arc(x, y, r + 2.4, 0, Math.PI * 2);
    ctx.fillStyle = mixStops(stops, u);
    ctx.fill();
  }
  ctx.restore();
}

function mixStops(stops, u) {
  let j = 0;
  while (j < stops.length - 2 && u > stops[j + 1][0]) j++;
  const [u0, c0] = stops[j], [u1, c1] = stops[j + 1];
  const t = Math.max(0, Math.min(1, (u - u0) / (u1 - u0)));
  const h = (c) => [1, 3, 5].map((o) => parseInt(c.slice(o, o + 2), 16));
  const a = h(c0), b = h(c1);
  return `rgb(${a.map((v, k) => Math.round(v + (b[k] - v) * t)).join(",")})`;
}
