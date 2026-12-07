// Anahtar pozlardan kare listesi üretme.
import { sampleAnimation } from "./pose.js";

/**
 * spec: {
 *   name, loop, view="side",
 *   keys: [{t, pose, ease?}]   (saniye)
 *   fps=12,                    // kare hızı
 *   ground=[56, 109],          // zemin noktası (ax, ay)
 *   dx?: (i, n) => int,        // kare başına ileri kayma
 *   hold?: {first?: ms, last?: ms}   // ilk/son kareyi uzat (örn. tek seferlik geçişlerin sonu)
 * }
 * Döngülerde son anahtar ilk anahtarla aynı pozdur ve tekrarlanmaz (t ∈ [0, T)).
 * Tek seferliklerde ilk ve son kare tam olarak ilk/son anahtar pozudur.
 */
export function sampleFrames(spec) {
  const { keys, loop, fps = 12 } = spec;
  const T = keys[keys.length - 1].t - keys[0].t;
  const t0 = keys[0].t;
  const ms = Math.round(1000 / fps);
  const frames = [];
  if (loop) {
    const n = Math.max(1, Math.round(T * fps));
    for (let i = 0; i < n; i++) frames.push({ pose: sampleAnimation(keys, t0 + (i / n) * T), ms });
  } else {
    const n = Math.max(2, Math.round(T * fps) + 1);
    for (let i = 0; i < n; i++) frames.push({ pose: sampleAnimation(keys, t0 + (i / (n - 1)) * T), ms });
  }
  const [ax, ay] = spec.ground || [56, 109];
  frames.forEach((f, i) => {
    f.ax = ax; f.ay = ay;
    f.dx = spec.dx ? spec.dx(i, frames.length) : 0;
  });
  if (spec.hold?.first) frames[0].ms = spec.hold.first;
  if (spec.hold?.last) frames[frames.length - 1].ms = spec.hold.last;
  return { name: spec.name, view: spec.view || "side", loop: !!loop, frames };
}

/** Sözleşme meta'sı (export için). */
export function metaOf(def) {
  return {
    name: def.name,
    view: def.view,
    loop: def.loop,
    frames: def.frames.map((f) => ({ ms: Math.max(20, Math.min(2000, Math.round(f.ms))), ax: f.ax, ay: f.ay, dx: f.dx })),
  };
}
