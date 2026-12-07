// Yüz ayrıntıları piksel katmanında: göz, burun, ağız, bıyıklar, dil. 112×112 çıktıya doğrudan piksel basılır;
// konumlar kafa merkezinden piksel cinsinden (kafa eğilince yalnızca parça çapaları döner). Kafa gerçek oranında
// (HS 0,74; yükseklik ~19 px) olduğu için damgalar küçük ve elle tasarlanmış: göz 4×4 (iris + bebek + parlama),
// burun 2–3 px. Görünüm pose.face.view: < 0,5 yan profil (varsayılan), ≥ 0,5 izleyiciye dönük (*_watch).
// Durumlar: face.eyeOpen (1 açık … 0 kapalı), face.mouth (0 … 1 esneme), face.tongue (0/1 dil).
import { rgb } from "../../palette.js";
import { apply } from "../../geom.js";
import { rasterize } from "../../lines.js";

const K = {
  k: rgb("lineCool"), p: rgb("pupil"), a: rgb("eye0"), b: rgb("eye1"), w: rgb("shine"),
  N: rgb("noseD"), g: rgb("blue2"), G: rgb("blue3"), q: rgb("blue5"), L: rgb("blue3"),
  M: rgb("mouth"), t: rgb("tongue"), T: rgb("tongue2"),
};
// Siluet dışına taşabilen karakterler (bıyık, dil)
const FREE = new Set(["w", "t", "T"]);

// ---- yan profil (varsayılan) ----
// Göz: badem, bebek öne (sağa) yakın, üstte parlama. Sol üst = kafa merkezine göre (6, -3).
// (ölçü: afrodit-profil.jpg — göz burun ucunun ~%23 kafa yüksekliği gerisinde, ~%13 yukarısında)
const EYE_PROFILE = {
  open: [".kk.", "kwpk", "kapk", ".kk."],
  half: ["....", "kkkk", "kapk", ".kk."],
  closed: ["....", "....", "k..k", ".kk."],
};
// Burun + ağız. Sol üst = (8, 0): burun ucu x 11..12, ağız burnun altından geriye-aşağı.
const MUZZLE_PROFILE = {
  closed: ["...G.", "...NN", "...qN", "..q..", "qq..."],
  yawn: ["...G.", "...NN", "..qqN", ".qMMq", ".qtq.", "..q.."],
  tongue: ["...G.", "...NN", "...qN", "..qtt", "qq.TT"],
};
// Bıyıklar: ağız-çene çıkıntısının önünden öne-aşağı.
const WHISKERS_PROFILE = [
  [[13, 3], [17, 2], [21, 1]],
  [[13, 5], [17, 6], [20, 8]],
  [[11, 7], [14, 10], [16, 13]],
];

// ---- izleyiciye dönük (yalnız *_watch) ----
const EYE_NEAR = {
  open: [".kk.", "kwpk", "kapk", ".kk."],
  half: ["....", "kkkk", "kapk", ".kk."],
  closed: ["....", "....", "k..k", ".kk."],
};
const EYE_FAR = {
  open: [".k.", "kpk", "kak", ".k."],
  half: ["...", "kkk", "kak", ".k."],
  closed: ["...", "...", "k.k", ".k."],
};
// Burun + ağız (dönük). Sol üst = (-1, 1).
const MUZZLE = {
  closed: [".NN.", "..q.", ".q.q"],
  yawn: [".NN.", ".qq.", "qMMq", "qttq", ".qq."],
  tongue: [".NN.", "..q.", ".qtq", "..T."],
};
const WHISKERS = [
  [[4, 3], [9, 2], [13, 2]],
  [[4, 4], [9, 5], [12, 7]],
  [[-3, 3], [-8, 2], [-12, 2]],
  [[-3, 4], [-8, 5], [-11, 7]],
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
    const [px, py] = at(8, 0);
    stamp(img, px, py, MUZZLE_PROFILE[mouth]);
    const [ex, ey] = at(6, -3);
    stamp(img, ex, ey, EYE_PROFILE[es]);
    return;
  }
  const [mx, my] = at(-1, 1);
  stamp(img, mx, my, MUZZLE[mouth]);
  const [nx, ny] = at(-5, -4);
  stamp(img, nx, ny, EYE_NEAR[es]);
  const [fx, fy] = at(2, -4);
  stamp(img, fx, fy, EYE_FAR[es]);
}
