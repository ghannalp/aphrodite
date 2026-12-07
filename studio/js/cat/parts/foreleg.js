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
  const wrist = [g[0] - 1.6 * Math.cos((pa * Math.PI) / 180) + 2.6 * Math.sin((pa * Math.PI) / 180), g[1] - 3.2];
  const { joint: elbow, end } = ik2(sh, wrist, LEG.front.L1 + (S.pose.legX?.f || 0), LEG.front.L2 + (S.pose.legX?.f || 0), 1);
  return { sh, elbow, wrist: end, g: [g[0] + (end[0] - wrist[0]), g[1] + (end[1] - wrist[1])], pa, state: L.state || "stand" };
}

export function draw(ctx, S, side) {
  const far = side === "f";
  const t = tone(C, far);
  const L = solve(S, side);
  S[`fore_${side}`] = L;
  // omuzdan bileğe tüp: omuzda kalın (göğse karışır), dirsekte orta, bilekte ince
  const mid1 = [(L.sh[0] * 2 + L.elbow[0]) / 3, (L.sh[1] * 2 + L.elbow[1]) / 3];
  const center = [L.sh, mid1, L.elbow, [(L.elbow[0] + L.wrist[0]) / 2, (L.elbow[1] + L.wrist[1]) / 2], L.wrist];
  const lw = S.pose.legW ?? 1; // bacak kalınlığı çarpanı (ayakta biraz kalın)
  const radii = [7, 5.0 * lw, 3.4 * lw, 2.8 * lw, 2.6 * lw];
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
