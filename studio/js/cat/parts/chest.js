// Göğüs yelesi: göğüs önünde, gövdeden biraz açık renkli yumuşak tüy kümesi (boyun–göğüs geçişini örter).
import { C } from "../../palette.js";
import { fluffOutline, polyPath } from "../../draw.js";
import { P } from "../common.js";
import { addFill } from "../../lines.js";
import { radGrad } from "../../draw.js";

export function draw(ctx, S) {
  // ayakta (body.front): yele göğüs hattının içinde kalır, öne taşmaz
  const k = Math.min(1, (S.pose.body?.front || 0) / 3);
  const pts = [
    P(S, "neck", [12, 2]),
    P(S, "neck", [15, 6.5]),
    P(S, "chest", [9 - 1.5 * k, 3]),
    P(S, "chest", [6 - 2.5 * k, 9 - 1.5 * k]),
    P(S, "chest", [1, 8]),
    P(S, "chest", [1, 0]),
    P(S, "neck", [7, 0]),
  ];
  const fl = fluffOutline(pts, [{ from: 0.15, to: 0.62, amp: 0.8, n: 4 }], { steps: 8, seed: 11 });
  ctx.beginPath();
  polyPath(ctx, fl);
  ctx.fillStyle = C.cream1;
  ctx.globalAlpha = 0.9;
  ctx.fill();
  ctx.globalAlpha = 1;
  addFill(S.layers, fl);
  // kafanın altına düşen gölge (boyun)
  const h = P(S, "head", [0, 13]);
  ctx.save();
  ctx.beginPath(); polyPath(ctx, S.bodyOutline); ctx.clip();
  ctx.fillStyle = radGrad(ctx, h[0], h[1], 0, 9, [[0, "rgba(198,188,177,0.95)"], [0.6, "rgba(220,211,200,0.6)"], [1, "rgba(220,211,200,0)"]]);
  ctx.fillRect(h[0] - 10, h[1] - 10, 20, 20);
  ctx.restore();
}
