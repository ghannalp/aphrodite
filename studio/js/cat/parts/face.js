// Yüz ayrıntıları piksel katmanında: gözler, burun, ağız, dil. 112×112 çıktıya doğrudan piksel basılır,
// konumları kafa kemiğinden hesaplanıp tam piksele yuvarlanır (küçük boyutta net ve tutarlı kalsın).
// Durumlar: face.eyeOpen (1 açık … 0 kapalı), face.mouth (0 kapalı … 1 esneme), face.tongue (0/1 dil dışarıda).
import { rgb } from "../../palette.js";
import { apply } from "../../geom.js";
import { HS } from "../common.js";

const K = {
  k: rgb("lineCool"), p: rgb("pupil"), a: rgb("eye0"), b: rgb("eye1"), c: rgb("eye2"), w: rgb("shine"),
  n: rgb("nose"), m: rgb("mouth"), t: rgb("tongue"), T: rgb("tongue2"), L: rgb("blue3"), l: rgb("blue2"), q: rgb("blue4"),
};

// Göz damgaları (sol üst köşe = damga konumu). "." = dokunma.
const EYE_NEAR = {
  open: [
    ".kkkk.",
    "kcwpck",
    "kbppbk",
    "kappak",
    "kaaaak",
    ".kkkk.",
  ],
  half: [
    "......",
    ".LLLL.",
    "kkkkkk",
    "kappak",
    "kaaaak",
    ".kkkk.",
  ],
  closed: [
    "......",
    "......",
    "......",
    "k....k",
    ".kkkk.",
    "......",
  ],
};
const EYE_FAR = {
  open: [
    ".kk.",
    "kwpk",
    "kbpk",
    "kapk",
    "kaak",
    ".kk.",
  ],
  half: [
    "....",
    ".LL.",
    "kkkk",
    "kapk",
    "kaak",
    ".kk.",
  ],
  closed: [
    "....",
    "....",
    "....",
    "k..k",
    ".kk.",
    "....",
  ],
};
const NOSE = [
  "nn",
  ".k",
];
const MOUTH = {
  closed: [
    "k.k",
    ".k.",
  ],
  yawn: [
    ".kkkk",
    "kmmmk",
    "kmmmk",
    "kTttk",
    ".kkk.",
  ],
  tongue: [
    "k.k",
    ".tt",
    ".TT",
  ],
};

function stamp(img, x0, y0, rows) {
  for (let y = 0; y < rows.length; y++)
    for (let x = 0; x < rows[y].length; x++) {
      const ch = rows[y][x];
      if (ch === ".") continue;
      const px = x0 + x, py = y0 + y;
      if (px < 0 || py < 0 || px >= img.width || py >= img.height) continue;
      const i = (py * img.width + px) * 4;
      if (img.data[i + 3] === 0 && ch !== "t" && ch !== "T") continue; // siluet dışına taşma (dil hariç)
      const c = K[ch];
      img.data[i] = c[0]; img.data[i + 1] = c[1]; img.data[i + 2] = c[2]; img.data[i + 3] = 255;
    }
}

export function overlay(img, S) {
  const f = S.pose.face || {};
  const m = S.world.get("head");
  const at = (lx, ly) => { const p = apply(m, [lx * HS, ly * HS]); return [Math.round(p[0]), Math.round(p[1])]; };
  const eo = f.eyeOpen ?? 1;
  const es = eo > 0.66 ? "open" : eo > 0.25 ? "half" : "closed";
  const [nx, ny] = at(0.8, -3.6);
  stamp(img, nx - 3, ny - 3, EYE_NEAR[es]);
  const [fx, fy] = at(10.2, -3.6);
  stamp(img, fx - 2, fy - 3, EYE_FAR[es]);
  const [ox, oy] = at(12.2, 2.4);
  stamp(img, ox - 1, oy, NOSE);
  const mouth = (f.mouth ?? 0) > 0.5 ? "yawn" : (f.tongue ?? 0) > 0.5 ? "tongue" : "closed";
  if (mouth === "yawn") stamp(img, ox - 4, oy + 1, MOUTH.yawn);
  else stamp(img, ox - 1, oy + 2, MOUTH[mouth]);
}
