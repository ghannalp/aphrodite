// Yüz ayrıntıları piksel katmanında: gözler, burun, ağız, bıyık yastıkları, çene, bıyıklar, dil.
// 112×112 çıktıya doğrudan piksel basılır; konumlar kafa merkezinden piksel cinsinden (kafa eğilince yalnızca
// parça çapaları döner). Küçük boyutta net ve tutarlı kalsın diye elle tasarlanmıştır.
// Durumlar: face.eyeOpen (1 açık … 0 kapalı), face.mouth (0 … 1 esneme), face.tongue (0/1 dil).
import { rgb } from "../../palette.js";
import { apply } from "../../geom.js";

const K = {
  k: rgb("lineCool"), p: rgb("pupil"), a: rgb("eye0"), b: rgb("eye1"), c: rgb("eye2"), w: rgb("shine"),
  n: rgb("nose"), N: rgb("noseD"), m: rgb("mist1"), h: rgb("cream0"), d: rgb("blue3"), D: rgb("blue4"),
  L: rgb("blue3"), M: rgb("mouth"), t: rgb("tongue"), T: rgb("tongue2"),
};
// Siluet dışına taşabilen karakterler (bıyık, dil)
const FREE = new Set(["w", "t", "T"]);

const EYE_NEAR = {
  open: [".kkkk.", "kbpwbk", "kappak", "kappak", "kaaaak", ".kkkk."],
  half: ["......", ".LLLL.", "kkkkkk", "kappak", "kaaaak", ".kkkk."],
  closed: ["......", "......", "......", "k....k", ".kkkk.", "......"],
};
const EYE_FAR = {
  open: [".kkk.", "kpwbk", "kppak", "kppak", "kaaak", ".kkk."],
  half: [".....", ".LLL.", "kkkkk", "kppak", "kaaak", ".kkk."],
  closed: [".....", ".....", ".....", "k...k", ".kkk.", "....."],
};
// Burun + ağız + bıyık yastıkları + çene. Sol üst = kafa merkezine göre (-4, +1). Burun x 0..2.
const MUZZLE = {
  closed: [
    "...dNnNd...",
    "....dNd....",
    "..mhhDhhm..",
    ".mhdDhDdhm.",
    "..mhhmhhm..",
    "...mhhhm...",
    "....mmm....",
  ],
  yawn: [
    "...dNnNd...",
    "..mhdNdhm..",
    ".mhDDDDDhm.",
    ".mhDMMMDhm.",
    "..hDMtMDh..",
    "...DtttD...",
    "....DDD....",
  ],
  tongue: [
    "...dNnNd...",
    "....dNd....",
    "..mhhDhhm..",
    ".mhdDhDdhm.",
    "..mhhttm...",
    "...mhTTm...",
    "....mmm....",
  ],
};
// Bıyıklar: kafa merkezine göre piksel listeleri (uzak taraf sağa, yakın taraf sola)
const WHISKERS = [
  [[6, 3], [8, 2], [10, 2], [12, 1], [14, 1], [15, 0], [16, 0], [17, 0], [18, -1]],
  [[6, 4], [8, 4], [10, 4], [12, 4], [14, 4], [15, 5], [16, 5], [17, 5], [18, 5], [19, 6]],
  [[6, 5], [8, 6], [10, 7], [12, 7], [13, 8], [14, 8], [15, 9], [16, 9]],
  [[-5, 3], [-8, 2], [-11, 2], [-14, 1], [-15, 1], [-16, 0], [-17, 0], [-18, 0]],
  [[-5, 4], [-8, 4], [-11, 4], [-14, 5], [-15, 5], [-16, 5], [-17, 6], [-18, 6]],
];

function put(img, x, y, ch) {
  if (x < 0 || y < 0 || x >= img.width || y >= img.height) return;
  const i = (y * img.width + x) * 4;
  if (img.data[i + 3] === 0 && !FREE.has(ch)) return;
  const c = K[ch];
  img.data[i] = c[0]; img.data[i + 1] = c[1]; img.data[i + 2] = c[2]; img.data[i + 3] = 255;
}

function stamp(img, x0, y0, rows) {
  for (let y = 0; y < rows.length; y++)
    for (let x = 0; x < rows[y].length; x++) if (rows[y][x] !== ".") put(img, x0 + x, y0 + y, rows[y][x]);
}

export function overlay(img, S) {
  const f = S.pose.face || {};
  const m = S.world.get("head");
  const c = apply(m, [0, 0]);
  const cx = Math.round(c[0]), cy = Math.round(c[1]);
  const ang = Math.atan2(m[1], m[0]);
  const cs = Math.cos(ang), sn = Math.sin(ang);
  // kafa eğikse parça çapasını döndür
  const at = (dx, dy) => [cx + Math.round(dx * cs - dy * sn), cy + Math.round(dx * sn + dy * cs)];
  const eo = f.eyeOpen ?? 1;
  const es = eo > 0.66 ? "open" : eo > 0.25 ? "half" : "closed";
  const mouth = (f.mouth ?? 0) > 0.5 ? "yawn" : (f.tongue ?? 0) > 0.5 ? "tongue" : "closed";
  if (!f.noWhiskers) {
    for (const line of WHISKERS) {
      const [ax, ay] = at(line[0][0], line[0][1]);
      const pts = [];
      for (let k = 0; k < line.length; k++) {
        pts.push(line[k]);
        const nx2 = line[k + 1];
        if (nx2) for (let x = line[k][0] + Math.sign(nx2[0] - line[k][0]); x !== nx2[0]; x += Math.sign(nx2[0] - line[k][0])) pts.push([x, line[k][1]]);
      }
      for (const [x, y] of pts) {
        // yalnızca siluetin dışına taşan uçlar (yüzün üstünde beyaz şerit olmasın)
        const px = ax + (x - line[0][0]), py = ay + (y - line[0][1]);
        if (px < 0 || py < 0 || px >= img.width || py >= img.height) continue;
        const i = (py * img.width + px) * 4;
        const outline = img.data[i + 3] && img.data[i] < 70 && img.data[i + 1] < 70;
        if (!img.data[i + 3] || outline) put(img, px, py, "w");
      }
    }
  }
  const [mx, my] = at(-4, 1);
  stamp(img, mx, my, MUZZLE[mouth]);
  const [nx, ny] = at(-9, -5);
  stamp(img, nx, ny, EYE_NEAR[es]);
  const [fx, fy] = at(3, -5);
  stamp(img, fx, fy, EYE_FAR[es]);
}
