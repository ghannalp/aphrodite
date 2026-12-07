// İskelet (rig): kemikler ve pozdan dünya dönüşümleri.
//
// Kemik: {name, parent, x, y, len, angle}
//   x, y  : eklem noktası, ebeveynin yerel koordinatında (kökte: kök konumuna göre)
//   len   : kemik uzunluğu (yerel +x yönünde)
//   angle : dinlenme açısı (derece)
// Poz: {x, y, rot?, angles: {kemik: derece}, scales?: {kemik: [sx, sy]}, shifts?: {kemik: [dx, dy]}}
//   scales yalnızca kemiğin kendi çizimini etkiler, çocuklarını etkilemez (ör. nefeste gövde şişer,
//   bacaklar yerinde kalır).

import { mul, translate, rotate, scale, deg } from "./geom.js";

export function createRig(bones) {
  const byName = new Map();
  for (const b of bones) {
    if (byName.has(b.name)) throw new Error(`kemik iki kez: ${b.name}`);
    if (b.parent != null && !byName.has(b.parent)) throw new Error(`${b.name}: ebeveyn yok ya da sonra tanımlı: ${b.parent}`);
    byName.set(b.name, { len: 0, angle: 0, x: 0, y: 0, ...b });
  }
  return { bones: [...byName.values()], byName };
}

/**
 * Her kemik için dünya matrisi. Dönen Map: kemikAdı → çizim matrisi (ölçek dahil).
 * `opts.joints` true ise ikinci bir Map (ölçeksiz eklem matrisleri) de döner.
 */
export function worldTransforms(rig, pose, opts = {}) {
  const angles = pose.angles || {};
  const scales = pose.scales || {};
  const shifts = pose.shifts || {};
  const base = mul(translate(pose.x || 0, pose.y || 0), rotate(deg(pose.rot || 0)));
  const joint = new Map();
  const draw = new Map();
  for (const b of rig.bones) {
    const parent = b.parent == null ? base : joint.get(b.parent);
    const sh = shifts[b.name] || [0, 0];
    const local = mul(translate(b.x + sh[0], b.y + sh[1]), rotate(deg(b.angle + (angles[b.name] || 0))));
    const w = mul(parent, local);
    joint.set(b.name, w);
    const s = scales[b.name];
    draw.set(b.name, s ? mul(w, scale(s[0], s[1])) : w);
  }
  return opts.joints ? { draw, joint } : draw;
}
