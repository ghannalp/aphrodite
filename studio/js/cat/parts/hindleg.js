// Arka bacak: kalça → diz (öne) → topuk (arkaya) IK, topuktan patiye taban (metatars).
// Şekil tek bir dış hat (kontur): yandan duran kedi referansında ölçülen noktalar, kemik çerçevelerine
// (uyluk / incik / taban) çevrilip burada saklanır; böylece her pozda eklemlerle birlikte esner.
// Ölçümler: studio/local/referans-olcumleri.md. Arka kenar sağrıdan topuğa yumuşak dışbükey, ön kenar
// dizden aşağı hafif içbükey; kas şişkinliği yok.
import { C } from "../../palette.js";
import { fluffOutline, polyPath, linGrad } from "../../draw.js";
import { ik2, deg } from "../../geom.js";
import { LEG } from "../rig_side.js";
import { P, tone } from "../common.js";
import * as paw from "./paw.js";
import { addFill, addLine } from "../../lines.js";

// [kemik, boy oranı (0 = kemik başı, 1 = sonu), dik uzaklık px (− ön/aşağı taraf, + arka taraf)]
// Sıra: karından dize, incik ve taban ön kenarı, topuk/heel, arka kenardan sağrıya, üstten geri.
const CONTOUR = [
  ["thigh", 1.016, -8.56], ["thigh", 1.04, -3.66], ["shin", 0.092, -2.33], ["shin", 0.496, -2.14],
  ["meta", 0.139, -2.68], ["meta", 0.618, -2.36], ["meta", 0.993, -3.01],
  ["meta", 1.033, 1.57], ["meta", 0.535, 2.32], ["meta", 0.037, 3.08],
  ["shin", 1.076, 3.31], ["shin", 0.827, 5.91], ["thigh", 0.569, 9.95], ["thigh", 0.237, 9.17],
  ["thigh", -0.149, 6.83], ["thigh", -0.429, 1.68], ["thigh", -0.206, -6.59],
];
// Scottish Fold: referanstan ~%12 kalın
const WIDTH = 1.12;

export function solve(S, side) {
  const L = S.pose.legs[`h${side}`];
  const hip = P(S, `hip_${side}`, [0, 0]);
  const g = L.paw;
  const a = deg(L.hock ?? 20); // tabanın dikeyle açısı (+ = topuk patinin arkasında)
  const heel = [g[0] - 2.4, g[1] - 2.6];
  const X = S.pose.legX || {};
  const meta = LEG.hind.meta + (X.m || 0);
  const hock = [heel[0] - meta * Math.sin(a), heel[1] - meta * Math.cos(a)];
  const L1 = LEG.hind.L1 + (X.h1 ?? X.h ?? 0), L2 = LEG.hind.L2 + (X.h2 ?? X.h ?? 0);
  const { joint: knee, end } = ik2(hip, hock, L1, L2, -1);
  const d = [end[0] - hock[0], end[1] - hock[1]];
  return { hip, knee, hock: end, heel: [heel[0] + d[0], heel[1] + d[1]], g: [g[0] + d[0], g[1] + d[1]], pa: L.pawAng || 0, state: L.state || "stand" };
}

/** Kontur noktaları (kare pikseli). */
export function contour(L, width = 1) {
  const fr = { thigh: [L.hip, L.knee], shin: [L.knee, L.hock], meta: [L.hock, L.heel] };
  return CONTOUR.map(([f, t, n]) => {
    const [o, e] = fr[f];
    const ux = e[0] - o[0], uy = e[1] - o[1];
    const len = Math.hypot(ux, uy) || 1;
    const nx = -uy / len, ny = ux / len;
    const w = n * WIDTH * width;
    return [o[0] + ux * t + nx * w, o[1] + uy * t + ny * w];
  });
}

export function draw(ctx, S, side) {
  const far = side === "f";
  const t = tone(C, far);
  const L = solve(S, side);
  S[`hind_${side}`] = L;
  const pts = contour(L, S.pose.thigh ?? 1);
  const N = pts.length;
  // uyluğun arkasında hafif yumuşak tüy ("pantolon"); diken yok
  const fl = fluffOutline(pts, [{ from: 11.6 / N, to: 14.4 / N, amp: 0.7, n: 3 }], { steps: 8, seed: far ? 5 : 9 });
  ctx.beginPath();
  polyPath(ctx, fl);
  ctx.fillStyle = linGrad(ctx, L.hip[0], L.hip[1] - 6, L.heel[0], L.heel[1], [[0, t.top], [0.5, t.mid], [0.78, t.low], [1, t.paw]]);
  ctx.fill();
  if (!far) {
    addFill(S.layers, fl);
    // dizin önünde karından ayıran iç çizgi (siluet kenarında kendiliğinden kaybolur)
    addLine(S.layers, [pts[0], pts[1], pts[2], pts[3]], 1);
  }
  paw.draw(ctx, L.g, L.pa, t, L.state, far ? null : S.layers);
}
