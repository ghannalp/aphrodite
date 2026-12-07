// Yüz ayrıntıları piksel katmanında: gözler, burun, ağız, bıyık yastıkları, çene, bıyıklar, dil.
// 112×112 çıktıya doğrudan piksel basılır; konumlar kafa merkezinden piksel cinsinden (kafa eğilince yalnızca
// parça çapaları döner). Küçük boyutta net ve tutarlı kalsın diye elle tasarlanmıştır.
// Durumlar: face.eyeOpen (1 açık … 0 kapalı), face.mouth (0 … 1 esneme), face.tongue (0/1 dil).
import { rgb } from "../../palette.js";
import { apply } from "../../geom.js";
import { rasterize } from "../../lines.js";

const K = {
  k: rgb("lineCool"), p: rgb("pupil"), a: rgb("eye0"), b: rgb("eye1"), c: rgb("eye2"), w: rgb("shine"),
  n: rgb("nose"), N: rgb("noseD"), m: rgb("mist1"), h: rgb("cream0"), d: rgb("blue3"), D: rgb("blue4"),
  L: rgb("blue3"), M: rgb("mouth"), g: rgb("blue2"), G: rgb("blue3"), q: rgb("blue5"), t: rgb("tongue"), T: rgb("tongue2"),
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
    "...GNNNG...",
    "....GNG....",
    "...gdqdg...",
    "..gdqGqdg..",
    "..gqgggqg..",
    "...gGGGg...",
    "....GGG....",
  ],
  yawn: [
    "...GNNNG...",
    "...gGNGg...",
    "..gqqqqqg..",
    "..qMMMMMq..",
    "..qMtttMq..",
    "...qtttq...",
    "....qqq....",
  ],
  tongue: [
    "...GNNNG...",
    "....GNG....",
    "...gdqdg...",
    "..gdqGqdg..",
    "..gqgttqg..",
    "...gGTTg...",
    "....GGG....",
  ],
};
// Bıyıklar: kafa merkezine göre [başlangıç, orta, bitiş] (uzak taraf sağa-aşağı, yakın taraf sola-aşağı yelpaze)
const WHISKERS = [
  [[8, 3], [14, 3], [20, 4]],
  [[8, 5], [14, 7], [19, 10]],
  [[-7, 3], [-13, 3], [-19, 4]],
  [[-7, 5], [-13, 7], [-18, 10]],
];

// ---- yan profil (varsayılan görünüm): tek göz, öne çıkan burun, geriye kıvrılan ağız, öne-aşağı bıyıklar ----
// Ölçümler (afrodit-profil.jpg): göz burun ucunun ~7 px gerisinde, ~4 px yukarısında; burun ucu yüzün en önü.
// Göz: badem biçimli, bebek öne (sağa) yakın. Sol üst = kafa merkezine göre (10, -4).
const EYE_PROFILE = {
  open: [".kkk.", "kaawk", "kaapk", "kaapk", ".kkk."],
  half: [".....", ".LLL.", "kkkkk", "kaapk", ".kkk."],
  closed: [".....", ".....", ".....", "k...k", ".kkk."],
};
// Burun + ağız (profil). Sol üst = (12, 0): burun ucu x 16..18, y 1..2; ağız burnun altından geriye-aşağı.
const MUZZLE_PROFILE = {
  closed: [
    "....GG.",
    "....NNN",
    "....GNN",
    "....q..",
    "...q...",
    ".qq....",
  ],
  yawn: [
    "....GG.",
    "....NNN",
    "...qGNN",
    "..qMMq.",
    ".qMttq.",
    ".qqqq..",
  ],
  tongue: [
    "....GG.",
    "....NNN",
    "....GNN",
    "....qtt",
    "...q.TT",
    ".qq....",
  ],
};
// bıyıklar ağız-çene çıkıntısının önünden öne-aşağı
const WHISKERS_PROFILE = [
  [[18, 4], [22, 3], [27, 2]],
  [[18, 6], [22, 7], [26, 9]],
  [[16, 9], [19, 12], [22, 16]],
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
  const profile = (f.view ?? 0) < 0.5;
  if (!f.noWhiskers) {
    for (const line of profile ? WHISKERS_PROFILE : WHISKERS) {
      const pts = line.map(([x, y]) => { const [px, py] = at(x, y); return [px + 0.5, py + 0.5]; });
      for (const [px, py] of rasterize(pts)) {
        if (px < 0 || py < 0 || px >= img.width || py >= img.height) continue;
        const i = (py * img.width + px) * 4;
        // koyu üstünde beyaz, açık tüy üstünde gri çizgi (her zeminde seçilsin)
        const lum = img.data[i + 3] ? (img.data[i] * 3 + img.data[i + 1] * 4 + img.data[i + 2]) / 8 : 0;
        put(img, px, py, lum < 185 ? "w" : "g");
      }
    }
  }
  if (profile) {
    const [px, py] = at(12, 0);
    stamp(img, px, py, MUZZLE_PROFILE[mouth]);
    const [ex, ey] = at(10, -4);
    stamp(img, ex, ey, EYE_PROFILE[es]);
    return;
  }
  const [mx, my] = at(-4, 1);
  stamp(img, mx, my, MUZZLE[mouth]);
  const [nx, ny] = at(-9, -5);
  stamp(img, nx, ny, EYE_NEAR[es]);
  const [fx, fy] = at(3, -5);
  stamp(img, fx, fy, EYE_FAR[es]);
}
