// Ön bacak: omuz → dirsek → bilek (IK), sonra parmaklı pati. Üst kısım göğüsle kaynaşır.
import { C } from "../../palette.js";
import { tubeOutline, pathSmooth, linGrad } from "../../draw.js";
import { ik2 } from "../../geom.js";
import { LEG } from "../rig_side.js";
import { P, tone } from "../common.js";
import * as paw from "./paw.js";

export function solve(S, side) {
  const L = S.pose.legs[`f${side}`];
  const sh = P(S, `shoulder_${side}`, [0, 0]);
  const g = L.paw;                               // patinin yere değdiği nokta
  const pa = L.pawAng || 0;
  const wrist = [g[0] - 1.6 * Math.cos((pa * Math.PI) / 180) + 2.6 * Math.sin((pa * Math.PI) / 180), g[1] - 3.2];
  const { joint: elbow, end } = ik2(sh, wrist, LEG.front.L1, LEG.front.L2, 1);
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
  const radii = [7.5, 6, 4.2, 3.3, 2.9];
  const out = tubeOutline(center, radii, 7);
  ctx.beginPath();
  pathSmooth(ctx, out, true, 0.8);
  ctx.fillStyle = linGrad(ctx, L.sh[0], L.sh[1], L.wrist[0], L.wrist[1], [[0, t.top], [0.45, t.mid], [0.8, t.low], [1, t.paw]]);
  ctx.fill();
  if (!far) {
    // dirseğin arkasında ince gölge: bacağı gövdeden ayırır
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(mid1[0] - 5, mid1[1] + 2);
    ctx.quadraticCurveTo(L.elbow[0] - 4.2, L.elbow[1], L.wrist[0] - 2.9, L.wrist[1] - 1);
    ctx.strokeStyle = t.shadow; ctx.lineWidth = 1.1; ctx.globalAlpha = 0.9; ctx.stroke();
    ctx.restore();
  }
  paw.draw(ctx, L.g, L.pa, t, L.state);
}
