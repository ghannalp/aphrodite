// İç çizgi katmanı: parçalar çizim sırasında "dolgu" çokgenlerini ve iç çizgileri sırayla kaydeder.
// Piksele indirmeden sonra çizgiler 1 piksel kalınlığında, piksel piksel (Bresenham) basılır: altındaki rengin
// bir ya da iki ton koyusu olur. Kendinden sonra çizilen bir parçanın altında kalan çizgi pikselleri atlanır.
import { C, DARKER, nameOf, rgb } from "./palette.js";

export function newLayers() {
  return [];
}
/** Dolgu (örtücü) çokgen kaydı. */
export const addFill = (L, poly) => L.push({ fill: poly });
/** İç çizgi kaydı: pts yumuşak eğri noktaları (kare pikseli), kind 1 = bir ton koyu, 2 = iki ton koyu. */
export const addLine = (L, pts, kind = 1) => L.push({ line: pts, kind });

function inside(poly, x, y) {
  let c = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c;
  }
  return c;
}

export function rasterize(pts) {
  const out = [];
  const seen = new Set();
  const push = (x, y) => { const k = x + "," + y; if (!seen.has(k)) { seen.add(k); out.push([x, y]); } };
  for (let i = 0; i < pts.length; i++) {
    const x1 = Math.floor(pts[i][0]), y1 = Math.floor(pts[i][1]);
    if (i === 0) { push(x1, y1); continue; }
    let x0 = Math.floor(pts[i - 1][0]), y0 = Math.floor(pts[i - 1][1]);
    const dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1;
    let err = dx + dy;
    for (let guard = 0; guard < 400; guard++) {
      push(x0, y0);
      if (x0 === x1 && y0 === y1) break;
      const e2 = 2 * err;
      if (e2 >= dy) { err += dy; x0 += sx; }
      if (e2 <= dx) { err += dx; y0 += sy; }
    }
  }
  // "L köşelerini" temizle: çapraz geçişte fazladan pikseli at (piksel sanatı çizgi kuralı)
  const keep = out.filter((p, i) => {
    if (i === 0 || i === out.length - 1) return true;
    const a = out[i - 1], b = out[i + 1];
    return !(Math.abs(a[0] - b[0]) === 1 && Math.abs(a[1] - b[1]) === 1);
  });
  return keep;
}

const OUTLINE = new Set([rgb("lineWarm").join(","), rgb("lineCool").join(",")]);

export function applyLayers(img, L) {
  const W = img.width, d = img.data;
  L.forEach((item, idx) => {
    if (!item.line) return;
    const later = L.slice(idx + 1).filter((it) => it.fill);
    for (const [x, y] of rasterize(item.line)) {
      if (x < 0 || y < 0 || x >= W || y >= img.height) continue;
      const i = (y * W + x) * 4;
      if (!d[i + 3]) continue;
      if (OUTLINE.has(`${d[i]},${d[i + 1]},${d[i + 2]}`)) continue;
      if (later.some((f) => inside(f.fill, x + 0.5, y + 0.5))) continue;
      // iç çizgi siluet kenarına değmez (dış çizgiyi kalınlaştırmasın)
      let edge = false;
      for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const xx = x + dx, yy = y + dy;
        if (xx < 0 || yy < 0 || xx >= W || yy >= img.height) { edge = true; break; }
        const j = (yy * W + xx) * 4;
        if (!d[j + 3] || OUTLINE.has(`${d[j]},${d[j + 1]},${d[j + 2]}`)) { edge = true; break; }
      }
      if (edge) continue;
      let name = nameOf(d[i], d[i + 1], d[i + 2]);
      if (!name) continue;
      for (let k = 0; k < item.kind; k++) name = DARKER[name] || name;
      const c = rgb(name);
      d[i] = c[0]; d[i + 1] = c[1]; d[i + 2] = c[2];
    }
  });
}
void C;
