// Ön bacak: omuz → dirsek → bilek (IK), sonra parmaklı pati. Üst kısım göğüsle kaynaşır.
import { C } from "../../palette.js";
import { tubeOutline, pathSmooth, linGrad } from "../../draw.js";
import { ik2 } from "../../geom.js";
import { LEG } from "../rig_side.js";
import { P, tone } from "../common.js";
import * as paw from "./paw.js";
import { addFill, addLine } from "../../lines.js";

export function solve(S, side) {
  const L = S.pose.legs[`f${side}`];
  const sh = P(S, `shoulder_${side}`, [0, 0]);
  const g = L.paw;                               // patinin yere değdiği nokta
  const pa = L.pawAng || 0;
  // patinin üstü (taban ile bilek arası kısa "pastern" buradan başlar)
  const pawTop = [g[0] - 1.6 * Math.cos((pa * Math.PI) / 180) + 2.6 * Math.sin((pa * Math.PI) / 180), g[1] - 3.2];
  // wristAt verilirse bilek patiden yukarıda (ayakta: ölçülen pastern), yoksa bilek = patinin üstü
  const wrist = L.wristAt ? [g[0] + L.wristAt[0], g[1] + L.wristAt[1]] : pawTop;
  const X = S.pose.legX || {};
  const L1 = LEG.front.L1 + (X.f1 ?? X.f ?? 0), L2 = LEG.front.L2 + (X.f2 ?? X.f ?? 0);
  const { joint: elbow, end } = ik2(sh, wrist, L1, L2, 1);
  const d = [end[0] - wrist[0], end[1] - wrist[1]];
  return { sh, elbow, wrist: end, pawTop: L.wristAt ? [pawTop[0] + d[0], pawTop[1] + d[1]] : null, g: [g[0] + d[0], g[1] + d[1]], pa, state: L.state || "stand" };
}

export function draw(ctx, S, side) {
  const far = side === "f";
  const t = tone(C, far);
  const L = solve(S, side);
  S[`fore_${side}`] = L;
  // omuzdan bileğe tüp: omuzda kalın (göğse karışır), dirsekte orta, bilekte ince
  const mid1 = [(L.sh[0] * 2 + L.elbow[0]) / 3, (L.sh[1] * 2 + L.elbow[1]) / 3];
  const center = [L.sh, mid1, L.elbow, [(L.elbow[0] + L.wrist[0]) / 2, (L.elbow[1] + L.wrist[1]) / 2], L.wrist];
  // kalınlık: referans ölçüsü × 1,12 (Scottish Fold); legW ek çarpan
  const lw = S.pose.legW ?? 1;
  // foreW: üst kısım kalınlık çarpanları [omuz–kol, dirsek, önkol] (ayakta: arka uyluğu dengeleyecek kadar dolgun)
  const [wa, wb, wc] = S.pose.foreW || [1, 1, 1];
  const radii = [7 * wa, 5.4 * lw * wa, 4.0 * lw * wb, 3.6 * lw * wc, 3.0 * lw];
  if (L.pawTop) { center.push(L.pawTop); radii.push(2.8 * lw); }
  // foreBack: borunun merkezini gövdeye doğru (geri) kaydır [px, nokta başına]. Kalınlık aynı kalır ama hacim
  // öne değil gövdeye verilir; ön kenar referansta ölçülen göğüs–ön kol hattına oturur (ayakta).
  const fb = S.pose.foreBack;
  if (fb) {
    const nrm = center.map((c, i) => {
      const a2 = center[Math.max(0, i - 1)], b2 = center[Math.min(center.length - 1, i + 1)];
      const tx = b2[0] - a2[0], ty = b2[1] - a2[1], l = Math.hypot(tx, ty) || 1;
      return [-ty / l, tx / l];
    });
    for (let i = 0; i < center.length; i++) {
      const d = fb[i] || 0;
      center[i] = [center[i][0] + nrm[i][0] * d, center[i][1] + nrm[i][1] * d];
    }
  }
  const out = tubeOutline(center, radii, 7);
  ctx.beginPath();
  pathSmooth(ctx, out, true, 0.8);
  ctx.fillStyle = linGrad(ctx, L.sh[0], L.sh[1], L.wrist[0], L.wrist[1], [[0, t.top], [0.45, t.mid], [0.8, t.low], [1, t.paw]]);
  ctx.fill();
  if (!far) {
    addFill(S.layers, out);
    // bacağın arka kenarı boyunca iç çizgi: bacağı gövdeden ayırır
    const back = center.map((c, i) => {
      const a2 = center[Math.max(0, i - 1)], b2 = center[Math.min(center.length - 1, i + 1)];
      let tx = b2[0] - a2[0], ty = b2[1] - a2[1];
      const l = Math.hypot(tx, ty) || 1;
      return [c[0] - (ty / l) * radii[i] * 0.85, c[1] + (tx / l) * radii[i] * 0.85];
    });
    addLine(S.layers, back.slice(1), 1);
    // gövdeyle birleştiği yerde yumuşak gölge
    ctx.save();
    ctx.beginPath();
    pathSmooth(ctx, out, true, 0.8);
    ctx.clip();
    ctx.fillStyle = linGrad(ctx, back[1][0], back[1][1], center[1][0] + 3, center[1][1], [[0, "rgba(198,188,177,0.9)"], [1, "rgba(198,188,177,0)"]]);
    ctx.fillRect(L.sh[0] - 12, L.sh[1] - 12, 24, 40);
    ctx.restore();
  }
  paw.draw(ctx, L.g, L.pa, t, L.state, far ? null : S.layers);
}

/** Yalnızca pati (kafanın da önünde görünmesi gereken pozlar için, ör. kıvrık uykuda izleyiciye doğru patiler). */
export function drawPaw(ctx, S, side) {
  const far = side === "f";
  const L = solve(S, side);
  paw.draw(ctx, L.g, L.pa, tone(C, far), L.state, far ? null : S.layers);
}
