// 2B dönüşüm matrisleri ve bezier yardımcıları.
// Matris biçimi tuvalin setTransform sırasıdır: [a, b, c, d, e, f]
//   x' = a·x + c·y + e,   y' = b·x + d·y + f
// Tuval koordinatı: y aşağı, pozitif açı saat yönü.

export const IDENTITY = Object.freeze([1, 0, 0, 1, 0, 0]);

export const deg = (d) => (d * Math.PI) / 180;
export const lerp = (a, b, t) => a + (b - a) * t;
export const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

/** m1·m2 — önce m2, sonra m1 uygulanır. */
export function mul(m1, m2) {
  const [a1, b1, c1, d1, e1, f1] = m1;
  const [a2, b2, c2, d2, e2, f2] = m2;
  return [
    a1 * a2 + c1 * b2,
    b1 * a2 + d1 * b2,
    a1 * c2 + c1 * d2,
    b1 * c2 + d1 * d2,
    a1 * e2 + c1 * f2 + e1,
    b1 * e2 + d1 * f2 + f1,
  ];
}

export const translate = (x, y) => [1, 0, 0, 1, x, y];
export function rotate(rad) {
  const c = Math.cos(rad), s = Math.sin(rad);
  return [c, s, -s, c, 0, 0];
}
export const scale = (sx, sy = sx) => [sx, 0, 0, sy, 0, 0];
export const rotateAbout = (rad, x, y) => mul(translate(x, y), mul(rotate(rad), translate(-x, -y)));

export function apply(m, [x, y]) {
  return [m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]];
}

export function invert(m) {
  const [a, b, c, d, e, f] = m;
  const det = a * d - b * c;
  return [d / det, -b / det, -c / det, a / det, (c * f - d * e) / det, (b * e - a * f) / det];
}

/** Matrisin dönme açısı (radyan). */
export const angleOf = (m) => Math.atan2(m[1], m[0]);

export function cubicPoint(p0, p1, p2, p3, t) {
  const u = 1 - t;
  const w0 = u * u * u, w1 = 3 * u * u * t, w2 = 3 * u * t * t, w3 = t * t * t;
  return [
    w0 * p0[0] + w1 * p1[0] + w2 * p2[0] + w3 * p3[0],
    w0 * p0[1] + w1 * p1[1] + w2 * p2[1] + w3 * p3[1],
  ];
}

export function quadPoint(p0, p1, p2, t) {
  const u = 1 - t;
  return [u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0], u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]];
}

/**
 * Noktalardan geçen yumuşak eğri (Catmull-Rom → kübik bezier).
 * Dönüş: [{from, c1, c2, to}] parçaları. `closed` ise son nokta ilkine bağlanır.
 * `tension` 0..1: 1 = normal Catmull-Rom, küçüldükçe köşeler sertleşir.
 */
export function smoothSegments(pts, closed = true, tension = 1) {
  const n = pts.length;
  const segs = [];
  const get = (i) => (closed ? pts[(i + n) % n] : pts[clamp(i, 0, n - 1)]);
  const last = closed ? n : n - 1;
  const k = tension / 6;
  for (let i = 0; i < last; i++) {
    const p0 = get(i - 1), p1 = get(i), p2 = get(i + 1), p3 = get(i + 2);
    segs.push({
      from: p1,
      c1: [p1[0] + (p2[0] - p0[0]) * k, p1[1] + (p2[1] - p0[1]) * k],
      c2: [p2[0] - (p3[0] - p1[0]) * k, p2[1] - (p3[1] - p1[1]) * k],
      to: p2,
    });
  }
  return segs;
}

/** Bezier parçalarını örnekleyip çokgen nokta listesine çevirir (testler ve isabet hesabı için). */
export function sampleSegments(segs, steps = 8) {
  const out = [];
  for (const s of segs) for (let i = 0; i < steps; i++) out.push(cubicPoint(s.from, s.c1, s.c2, s.to, i / steps));
  return out;
}

/**
 * İki kemikli ters kinematik (IK): kök `a`, hedef `t`, kemik boyları L1, L2.
 * `bend` (+1/-1) dirseğin/dizin hangi yana kırılacağını seçer. Hedef erişilemezse uzuv düz uzanır.
 * Dönüş: {joint, end}
 */
export function ik2(a, t, L1, L2, bend = 1) {
  const dx = t[0] - a[0], dy = t[1] - a[1];
  let d = Math.hypot(dx, dy) || 1e-9;
  const ux = dx / d, uy = dy / d;
  const dc = clamp(d, Math.abs(L1 - L2) + 1e-6, L1 + L2 - 1e-9);
  const along = (L1 * L1 - L2 * L2 + dc * dc) / (2 * dc);
  const h = Math.sqrt(Math.max(0, L1 * L1 - along * along));
  const joint = [a[0] + ux * along - uy * h * bend, a[1] + uy * along + ux * h * bend];
  const end = d > L1 + L2 ? [a[0] + ux * (L1 + L2), a[1] + uy * (L1 + L2)] : [t[0], t[1]];
  return { joint, end };
}
