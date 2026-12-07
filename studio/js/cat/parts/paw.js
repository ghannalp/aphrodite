// Pati: düz oval değil — taban düz, önde yuvarlak parmak tümsekleri, aralarında ince parmak çizgileri.
// Durumlar: "stand" (yere basar), "sit" (oturuşta, biraz daha toplu), "lift" (kalkık: yastıklar görünür),
// "curl" (içe kıvrık, loaf'ta göğüs altında).
import { C } from "../../palette.js";
import { pathSmooth } from "../../draw.js";
import { addFill, addLine } from "../../lines.js";

/**
 * g: zemine değen nokta (taban ortası), ang: pati eğimi (derece, 0 = düz, + = burun aşağı),
 * t: renk seti (common.tone), state: durum.
 */
export function draw(ctx, g, ang, t, state = "stand", L = null) {
  const a = (ang * Math.PI) / 180, ca = Math.cos(a), sa = Math.sin(a);
  const W = (pts) => pts.map(([x, y]) => [g[0] + x * ca - y * sa, g[1] + x * sa + y * ca]);
  if (L) {
    if (state === "curl") {
      addFill(L, W([[-3, 0], [-3.4, -3.2], [0, -4.6], [3.4, -3.6], [4.2, -1.2], [2.4, 0.4]]));
      addLine(L, W([[1.2, -4.4], [1.6, -1.2]]), 2);
      addLine(L, W([[3.0, -3.8], [3.2, -1.0]]), 2);
    } else {
      addFill(L, W([[-3.2, 0.2], [-3.6, -3.4], [-1, -4.4], [1.6, -4.5], [4.8, -3.4], [6.4, -1.6], [6.6, -0.2], [2, 0.4]]));
      addLine(L, W([[2.9, -4.2], [3.1, -1.4]]), 2);
      addLine(L, W([[4.9, -3.4], [5.0, -1.2]]), 2);
    }
  }
  ctx.save();
  ctx.translate(g[0], g[1]);
  ctx.rotate((ang * Math.PI) / 180);
  if (state === "curl") {
    // kıvrık: yuvarlak topuz, parmaklar aşağı katlı
    ctx.beginPath();
    pathSmooth(ctx, [[-3, 0], [-3.4, -3.2], [0, -4.6], [3.4, -3.6], [4.2, -1.2], [2.4, 0.4]]);
    ctx.fillStyle = t.paw; ctx.fill();
    ctx.beginPath();
    ctx.ellipse(0.4, -3, 2.6, 1.2, 0, 0, Math.PI * 2);
    ctx.fillStyle = t.pawHi; ctx.fill();
    ctx.restore();
    return;
  }
  const len = state === "sit" ? 7.4 : 8;
  // taban + parmaklar (önde üç tümsek)
  ctx.beginPath();
  pathSmooth(ctx, [
    [-3.2, 0.2], [-3.6, -3.4], [-1, -4.4],
    [1.6, -4.5], [2.6, -3.9], [3.6, -4.2], [4.8, -3.4], [5.6, -2.6], [len - 1.6, -1.6], [len - 1.4, -0.2], [2, 0.4],
  ], true, 0.9);
  ctx.fillStyle = t.paw; ctx.fill();
  // üstte açık ton (ışık)
  ctx.beginPath();
  ctx.ellipse(1.4, -3.4, 3.2, 1.1, -0.1, 0, Math.PI * 2);
  ctx.fillStyle = t.pawHi; ctx.fill();
  // parmak ayrımı: iki kısa koyu çizgi
  ctx.strokeStyle = t.toe; ctx.lineWidth = 0.75; ctx.lineCap = "round";
  ctx.beginPath();
  ctx.moveTo(3.1, -4.0); ctx.lineTo(3.3, -2.2);
  ctx.moveTo(5.0, -3.1); ctx.lineTo(5.0, -1.6);
  ctx.stroke();
  if (state === "lift") {
    // tabandaki yastık
    ctx.beginPath(); ctx.ellipse(1.5, -0.4, 2.6, 1.0, 0, 0, Math.PI * 2);
    ctx.fillStyle = t.pad; ctx.fill();
  }
  ctx.restore();
}
