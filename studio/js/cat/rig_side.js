// Afrodit yandan iskelet (sağa bakar). Birim: kare pikseli. Zemin y = 109.
// Kök "hips" = kalça eklemi; pose.x/y onun dünya konumu.
import { createRig } from "../rig.js";

export const GROUND = 109;
export const TAIL_N = 6;
export const TAIL_SEG = 5.2;

// Bacak ölçüleri (IK)
export const LEG = {
  front: { L1: 11.5, L2: 11.5 },             // omuz→dirsek→bilek
  hind: { L1: 10.5, L2: 10.5, meta: 7.5 },      // kalça→diz→topuk, topuk→pati (metatars)
};

const bones = [
  { name: "hips", parent: null, x: 0, y: 0, len: 0, angle: 0 },
  { name: "spine", parent: "hips", x: 0, y: 0, len: 26, angle: 0 },
  { name: "chest", parent: "spine", x: 26, y: 0, len: 6, angle: 0 },
  { name: "neck", parent: "chest", x: 2, y: -6, len: 10, angle: -70 },
  { name: "head", parent: "neck", x: 11.5, y: 0, len: 0, angle: 0, absRot: true },
  { name: "shoulder_n", parent: "chest", x: 0, y: 5, len: 0, angle: 0 },
  { name: "shoulder_f", parent: "chest", x: -2, y: 3, len: 0, angle: 0 },
  { name: "hip_n", parent: "hips", x: -2, y: 2, len: 0, angle: 0 },
  { name: "hip_f", parent: "hips", x: 0, y: 0, len: 0, angle: 0 },
  { name: "tail0", parent: "hips", x: -14, y: -6, len: TAIL_SEG, angle: 0, absRot: true },
];
for (let i = 1; i < TAIL_N; i++) bones.push({ name: `tail${i}`, parent: `tail${i - 1}`, x: TAIL_SEG, y: 0, len: TAIL_SEG, angle: 0 });

export const rig = createRig(bones);
