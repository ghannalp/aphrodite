// Katlanık kulaklar (Scottish Fold): kafaya yapışık, öne-aşağı katlanmış küçük yuvarlak kapaklar.
// Koyu mavi-gri; katın altında daha koyu bir gölge. pose.angles.earN / earF ile hafif kıpırdar.
import { C } from "../../palette.js";
import { pathSmooth } from "../../draw.js";
import { inBone, HS } from "../common.js";

function ear(ctx, cx, cy, s, rot, far) {
  ctx.save();
  ctx.translate(cx, cy);
  ctx.rotate((rot * Math.PI) / 180);
  ctx.scale(s, s);
  // kulak kapağı (kat yeri arkada, ucu önde-aşağıda)
  ctx.beginPath();
  pathSmooth(ctx, [[-3.8, 1.2], [-3.4, -2.0], [-0.6, -3.3], [2.6, -2.4], [4.6, 0.4], [3.8, 1.6], [1, 1.3]], true, 0.9);
  ctx.fillStyle = far ? C.blue3 : C.blue2;
  ctx.fill();
  // üst kenarda ışık
  ctx.beginPath();
  pathSmooth(ctx, [[-2.6, -1.6], [-0.4, -2.9], [2.2, -2.0], [0, -1.4]], true, 0.9);
  ctx.fillStyle = far ? C.blue2 : C.blue1;
  ctx.fill();
  // katın altı: koyu gölge çizgisi
  ctx.beginPath();
  ctx.moveTo(-2.4, 1.2); ctx.quadraticCurveTo(1, 2.0, 4.0, 0.9);
  ctx.strokeStyle = C.blue4; ctx.lineWidth = 1.0; ctx.stroke();
  ctx.restore();
}

export function draw(ctx, S) {
  const a = S.pose.angles || {};
  inBone(ctx, S, "head", () => {
    ctx.scale(HS, HS);
    ear(ctx, 7.4, -11.2, 0.72, 24 + (a.earF || 0), true);   // uzak kulak
    ear(ctx, -4.2, -11.4, 0.9, 6 + (a.earN || 0), false);   // yakın kulak
  });
}
