// Tuval çizim yardımcıları. Koordinatlar "kare pikseli" birimindedir (0..112); büyük tuval bunu SCALE ile büyütür.
import { smoothSegments, cubicPoint, apply } from "./geom.js";

/** Noktalardan geçen yumuşak kapalı/açık yol. */
export function pathSmooth(ctx, pts, closed = true, tension = 1) {
  const segs = smoothSegments(pts, closed, tension);
  ctx.moveTo(pts[0][0], pts[0][1]);
  for (const s of segs) ctx.bezierCurveTo(s.c1[0], s.c1[1], s.c2[0], s.c2[1], s.to[0], s.to[1]);
  if (closed) ctx.closePath();
}

/** Kapalı yumuşak yolu yoğun örnekler (her parça `steps` nokta). */
export function sampleClosed(pts, steps = 10, tension = 1) {
  const out = [];
  for (const s of smoothSegments(pts, true, tension))
    for (let i = 0; i < steps; i++) out.push(cubicPoint(s.from, s.c1, s.c2, s.to, i / steps));
  return out;
}

// Küçük, tekrarlanabilir gürültü (tohumlu).
export function rng(seed) {
  let s = seed >>> 0 || 1;
  return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
}

/**
 * Tüylü kenar: yumuşak eğri boyunca dışa doğru küçük, yuvarlak tutamlar (diken değil).
 * `tufts` dizisi [{from, to, amp, n}] — örneklenen noktaların hangi aralığına (0..1) kaç tutam ekleneceği.
 * Dönüş: yeni nokta listesi (kapalı).
 */
export function fluffOutline(pts, tufts, { steps = 10, seed = 1 } = {}) {
  const P = sampleClosed(pts, steps);
  const N = P.length;
  // Yön: çokgenin işaretli alanı (saat yönü mü?)
  let area = 0;
  for (let i = 0; i < N; i++) { const a = P[i], b = P[(i + 1) % N]; area += a[0] * b[1] - b[0] * a[1]; }
  const outward = area > 0 ? -1 : 1;
  const off = new Float64Array(N);
  const r = rng(seed);
  for (const t of tufts) {
    const i0 = Math.round(t.from * N), i1 = Math.round(t.to * N);
    const len = (i1 - i0 + N) % N || N;
    const n = t.n;
    for (let k = 0; k < len; k++) {
      const u = k / len;
      // Yuvarlak tutam: |sin| profili, tutam boyları biraz düzensiz.
      const phase = u * n;
      const idx = Math.floor(phase);
      const local = phase - idx;
      const jitter = 0.7 + 0.6 * ((Math.sin(idx * 12.9898 + seed * 78.233) * 43758.5453) % 1 + 1) % 1;
      const env = Math.sin(Math.PI * u); // uçlarda sönsün
      off[(i0 + k) % N] += t.amp * jitter * Math.pow(Math.sin(Math.PI * local), 0.8) * (0.35 + 0.65 * env);
    }
  }
  void r;
  const out = [];
  for (let i = 0; i < N; i++) {
    const a = P[(i - 1 + N) % N], b = P[(i + 1) % N];
    let nx = b[1] - a[1], ny = -(b[0] - a[0]);
    const l = Math.hypot(nx, ny) || 1;
    nx = (nx / l) * outward; ny = (ny / l) * outward;
    out.push([P[i][0] + nx * off[i], P[i][1] + ny * off[i]]);
  }
  return out;
}

export function polyPath(ctx, pts) {
  ctx.moveTo(pts[0][0], pts[0][1]);
  for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
  ctx.closePath();
}

/**
 * Tüp: merkez çizgisi noktaları ve her noktadaki yarıçap → kapalı dış hat (bacak, kuyruk).
 * Uçlar yuvarlak kapanır.
 */
export function tubeOutline(center, radii, capSteps = 6) {
  const n = center.length;
  const left = [], right = [];
  for (let i = 0; i < n; i++) {
    const a = center[Math.max(0, i - 1)], b = center[Math.min(n - 1, i + 1)];
    let tx = b[0] - a[0], ty = b[1] - a[1];
    const l = Math.hypot(tx, ty) || 1;
    tx /= l; ty /= l;
    const nx = -ty, ny = tx, r = radii[i];
    left.push([center[i][0] + nx * r, center[i][1] + ny * r]);
    right.push([center[i][0] - nx * r, center[i][1] - ny * r]);
  }
  const cap = (c, from, r, dir) => {
    const pts = [];
    const a0 = Math.atan2(from[1] - c[1], from[0] - c[0]);
    for (let k = 1; k < capSteps; k++) {
      const a = a0 + dir * (Math.PI * k) / capSteps;
      pts.push([c[0] + Math.cos(a) * r, c[1] + Math.sin(a) * r]);
    }
    return pts;
  };
  const endDir = (() => {
    // uç kapağının dönme yönü: sol taraftan sağ tarafa dışarıdan dolaş
    const c = center[n - 1], p = center[n - 2] || center[n - 1];
    const tx = c[0] - p[0], ty = c[1] - p[1];
    const L = left[n - 1];
    const cross = (L[0] - c[0]) * ty - (L[1] - c[1]) * tx;
    return cross > 0 ? 1 : -1;
  })();
  return [
    ...left,
    ...cap(center[n - 1], left[n - 1], radii[n - 1], endDir),
    ...right.reverse(),
    ...cap(center[0], right[right.length - 1], radii[0], endDir),
  ];
}

/** Matrisle dönüştürülmüş nokta listesi. */
export const xf = (m, pts) => pts.map((p) => apply(m, p));

/** Belirli bir dikdörtgende doğrusal degrade. */
export function linGrad(ctx, x0, y0, x1, y1, stops) {
  const g = ctx.createLinearGradient(x0, y0, x1, y1);
  for (const [t, c] of stops) g.addColorStop(t, c);
  return g;
}

export function radGrad(ctx, x, y, r0, r1, stops, fx = x, fy = y) {
  const g = ctx.createRadialGradient(fx, fy, r0, x, y, r1);
  for (const [t, c] of stops) g.addColorStop(t, c);
  return g;
}
