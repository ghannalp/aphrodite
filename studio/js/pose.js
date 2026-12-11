// Pozlar ve ara kareler.
// Poz düz bir nesnedir; sayısal alanlar (iç içe dahil) yumuşakça karıştırılır, sayı olmayanlar (ör. "open")
// yarı yolda değişir. Bir pozda olmayan sayısal alan 0 sayılır.

export const linear = (t) => t;
/** Yavaş başla, yavaş bitir (0'da ve 1'de eğim sıfır). */
export const easeInOut = (t) => 0.5 - 0.5 * Math.cos(Math.PI * t);
export const easeIn = (t) => 1 - Math.cos((Math.PI * t) / 2);
export const easeOut = (t) => Math.sin((Math.PI * t) / 2);
/** Daha da yumuşak: başta ve sonda uzun süre yavaş (geçişler için). */
export const easeInOutSoft = (t) => t * t * t * (t * (t * 6 - 15) + 10);

export const EASES = { linear, inOut: easeInOut, in: easeIn, out: easeOut, soft: easeInOutSoft };

const resolveEase = (e) => (typeof e === "function" ? e : EASES[e] || easeInOut);

export function clonePose(p) {
  return structuredClone(p);
}

function mix(a, b, u) {
  if (typeof a === "number" || typeof b === "number") {
    const x = typeof a === "number" ? a : 0;
    const y = typeof b === "number" ? b : 0;
    return x + (y - x) * u;
  }
  if (Array.isArray(a) || Array.isArray(b)) {
    const A = a || [], B = b || [];
    const n = Math.max(A.length, B.length);
    const out = [];
    for (let i = 0; i < n; i++) out.push(mix(A[i], B[i], u));
    return out;
  }
  if ((a && typeof a === "object") || (b && typeof b === "object")) {
    const out = {};
    for (const k of new Set([...Object.keys(a || {}), ...Object.keys(b || {})])) out[k] = mix(a?.[k], b?.[k], u);
    return out;
  }
  return u < 0.5 ? (a ?? b) : (b ?? a);
}

export function lerpPose(a, b, t, ease = easeInOut) {
  const u = resolveEase(ease)(t);
  if (u <= 0) return clonePose(a);
  if (u >= 1) return clonePose(b);
  return mix(a, b, u);
}

/** keys: [{t, pose, ease?}] (t artan). Bir segmentin eğrisi, segmentin bittiği anahtarın `ease`'idir. */
export function sampleAnimation(keys, t) {
  if (!keys.length) throw new Error("anahtar yok");
  if (t <= keys[0].t) return clonePose(keys[0].pose);
  const last = keys[keys.length - 1];
  if (t >= last.t) return clonePose(last.pose);
  let i = 0;
  while (keys[i + 1].t <= t) i++;
  const k0 = keys[i], k1 = keys[i + 1];
  const u = (t - k0.t) / (k1.t - k0.t);
  return lerpPose(k0.pose, k1.pose, u, k1.ease ?? easeInOut);
}

/** Pozu derin birleştir: `over` içindeki alanlar `base`in üstüne yazılır. */
export function mergePose(base, over) {
  const out = clonePose(base);
  for (const [k, v] of Object.entries(over || {})) {
    if (v && typeof v === "object" && !Array.isArray(v) && out[k] && typeof out[k] === "object") out[k] = mergePose(out[k], v);
    else out[k] = structuredClone(v);
  }
  return out;
}

/** Sayısal alanları topla (katman ekleme: nefes, kuyruk salınımı vb.). */
export function addPose(base, delta) {
  const out = clonePose(base);
  const rec = (o, d) => {
    for (const [k, v] of Object.entries(d || {})) {
      if (typeof v === "number") o[k] = (typeof o[k] === "number" ? o[k] : 0) + v;
      else if (Array.isArray(v)) {
        o[k] = Array.isArray(o[k]) ? o[k].slice() : [];
        v.forEach((x, i) => (o[k][i] = (o[k][i] ?? (k === "scales" ? 1 : 0)) + x));
      } else if (v && typeof v === "object") { o[k] = o[k] && typeof o[k] === "object" ? o[k] : {}; rec(o[k], v); }
    }
  };
  rec(out, delta);
  return out;
}
