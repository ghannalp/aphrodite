// Arka bacak: kalça → diz (öne) → topuk (arkaya) IK, topuktan patiye metatars. Üstte iri, yuvarlak but (uyluk).
import { C } from "../../palette.js";
import { tubeOutline, pathSmooth, fluffOutline, polyPath, linGrad, radGrad } from "../../draw.js";
import { ik2, deg } from "../../geom.js";
import { LEG } from "../rig_side.js";
import { P, tone } from "../common.js";
import * as paw from "./paw.js";
import { addFill, addLine } from "../../lines.js";

export function solve(S, side) {
  const L = S.pose.legs[`h${side}`];
  const hip = P(S, `hip_${side}`, [0, 0]);
  const g = L.paw;
  const a = deg(L.hock ?? 20); // metatarsın dikeyle açısı (+ = topuk patinin arkasında)
  const heel = [g[0] - 2.4, g[1] - 2.6];
  const X = S.pose.legX || {};
  const meta = LEG.hind.meta + (X.m || 0);
  const hock = [heel[0] - meta * Math.sin(a), heel[1] - meta * Math.cos(a)];
  const { joint: knee, end } = ik2(hip, hock, LEG.hind.L1 + (X.h || 0), LEG.hind.L2 + (X.h || 0), -1);
  const d = [end[0] - hock[0], end[1] - hock[1]];
  return { hip, knee, hock: end, heel: [heel[0] + d[0], heel[1] + d[1]], g: [g[0] + d[0], g[1] + d[1]], pa: L.pawAng || 0, state: L.state || "stand" };
}

export function draw(ctx, S, side) {
  const far = side === "f";
  const t = tone(C, far);
  const L = solve(S, side);
  S[`hind_${side}`] = L;
  // alt bacak (diz → topuk → pati)
  const lower = [L.knee, [(L.knee[0] + L.hock[0]) / 2, (L.knee[1] + L.hock[1]) / 2], L.hock, L.heel];
  const lw = S.pose.thigh ?? 1;
  const out = tubeOutline(lower, [4.6 * lw, 3.4 * lw, 2.9 * lw, 2.6 * lw], 6);
  ctx.beginPath();
  pathSmooth(ctx, out, true, 0.8);
  ctx.fillStyle = linGrad(ctx, L.knee[0], L.knee[1], L.heel[0], L.heel[1], [[0, t.mid], [0.5, t.low], [1, t.paw]]);
  ctx.fill();
  if (!far) addFill(S.layers, out);
  paw.draw(ctx, L.g, L.pa, t, L.state, far ? null : S.layers);
  // uyluk: kalça ile diz arasında iri yuvarlak kas; arkasında yumuşak "pantolon" tüyü
  const hx = L.hip, k = L.knee;
  const ax = k[0] - hx[0], ay = k[1] - hx[1];
  const len = Math.hypot(ax, ay) || 1;
  const ux = ax / len, uy = ay / len, nx = -uy, ny = ux;
  const tk = S.pose.thigh ?? 1; // uyluk iriliği (ayakta daha ince)
  const pt = (s, n) => [hx[0] + ux * s + nx * n * tk, hx[1] + uy * s + ny * n * tk];
  const thigh = [pt(-6, -1), pt(-3, -9), pt(5, -9.5), pt(len * 0.8, -5.5), pt(len + 2.5, -1.5), pt(len + 1.5, 3.5), pt(len * 0.6, 7.5), pt(0, 9.5), pt(-6, 6.5)];
  const fl = fluffOutline(thigh, [{ from: 0.62, to: 0.98, amp: 1.0, n: 4 }], { steps: 8, seed: far ? 5 : 9 });
  ctx.beginPath();
  polyPath(ctx, fl);
  ctx.fillStyle = linGrad(ctx, hx[0], hx[1] - 10, k[0], k[1] + 6, [[0, t.top], [0.6, t.top], [1, t.mid]]);
  ctx.fill();
  if (!far) {
    // uyluğun ön kenarında ince gölge: gövdeden ayırır
    addFill(S.layers, fl);
    addLine(S.layers, [pt(0, -8.6), pt(6, -8.9), pt(len * 0.8, -5.1), pt(len + 2.0, -1.2)], 1);
    // uyluğun alt-arka tarafında hacim gölgesi
    ctx.save();
    ctx.beginPath(); polyPath(ctx, fl); ctx.clip();
    const sc = pt(len * 0.4, 7);
    ctx.fillStyle = radGrad(ctx, sc[0], sc[1], 0, 8, [[0, "rgba(198,188,177,0.95)"], [1, "rgba(198,188,177,0)"]]);
    ctx.fillRect(sc[0] - 9, sc[1] - 9, 18, 18);
    ctx.restore();
  }
}
