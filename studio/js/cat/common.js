// Parçaların ortak yardımcıları.

/** Kafa ölçeği (kafa/kulak/yüz yerel koordinatları bununla büyür). */
// Ölçü (2026-12-07): yan profilde kafa uzunluğu gövde uzunluğunun ~0,33'ü (referans 0,31; Scottish Fold'un
// yuvarlak kafası için biraz büyük), kafa yüksekliği ~0,28 L; oturan Afrodit'te kafa toplam yüksekliğin %27'si → 0,74.
export const HS = 0.74;
import { apply } from "../geom.js";

/** Bir kemiğin yerel noktasını dünya (kare) koordinatına çevir. */
export const P = (S, bone, p) => apply(S.world.get(bone), p);

/** Kemiğin dönüşümünü tuvale uygula, fn içinde yerel koordinatla çiz. */
export function inBone(ctx, S, bone, fn) {
  const m = S.world.get(bone);
  ctx.save();
  ctx.transform(m[0], m[1], m[2], m[3], m[4], m[5]);
  fn();
  ctx.restore();
}

/** Uzak taraf (far) için renk seti koyulaşır. */
export function tone(C, far) {
  return far
    ? { top: C.cream3, mid: C.cream3, low: C.cream3, paw: C.blue1, pawHi: C.blue1, toe: C.blue3, pad: C.blue3, shadow: C.cream4 }
    : { top: C.cream1, mid: C.cream1, low: C.cream2, paw: C.mist2, pawHi: C.mist1, toe: C.blue2, pad: C.blue2, shadow: C.cream3 };
}
