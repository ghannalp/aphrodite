// İskelet (rig): kemikler ve pozdan dünya dönüşümleri.
//
// Kemik: {name, parent, x, y, len, angle, absRot?}
//   absRot: yön ebeveynden miras alınmaz (açı mutlak)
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
    const rot = rotate(deg(b.angle + (angles[b.name] || 0)));
    let w;
    if (b.absRot) {
      // Konum ebeveynden gelir, yön gelmez (ör. kafa gövde eğilse de dik kalır). Yön yalnızca pose.rot'a bağlı.
      const p = parent;
      const px = p[0] * (b.x + sh[0]) + p[2] * (b.y + sh[1]) + p[4];
      const py = p[1] * (b.x + sh[0]) + p[3] * (b.y + sh[1]) + p[5];
      w = mul(translate(px, py), rot);
    } else {
      w = mul(parent, mul(translate(b.x + sh[0], b.y + sh[1]), rot));
    }
    joint.set(b.name, w);
    const s = scales[b.name];
    draw.set(b.name, s ? mul(w, scale(s[0], s[1])) : w);
  }
  return opts.joints ? { draw, joint } : draw;
}
