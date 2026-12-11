// Yüz ayrıntıları piksel katmanında: göz, burun, ağız, bıyıklar, dil. 112×112 çıktıya doğrudan piksel basılır;
// konumlar kafa merkezinden piksel cinsinden (kafa eğilince yalnızca parça çapaları döner). Kafa gerçek oranında
// (HS 0,88; yükseklik ~22 px) olduğu için damgalar küçük ve elle tasarlanmış: göz 4×4 (iris + bebek + parlama),
// burun 2–3 px. Görünüm pose.face.view: < 0,5 yan profil (varsayılan), ≥ 0,5 izleyiciye dönük (*_watch).
// Durumlar: face.eyeOpen (1 açık … 0 kapalı), face.mouth (0 … 1 esneme), face.tongue (0/1 dil).
import { rgb } from "../../palette.js";
import { apply } from "../../geom.js";
import { rasterize } from "../../lines.js";
import { GROUND } from "../rig_side.js";

const K = {
  k: rgb("lineCool"), p: rgb("pupil"), a: rgb("eye0"), b: rgb("eye1"), w: rgb("shine"),
  N: rgb("noseD"), g: rgb("blue2"), G: rgb("blue3"), q: rgb("blue5"), L: rgb("blue3"),
  M: rgb("mouth"), t: rgb("tongue"), T: rgb("tongue2"), m: rgb("mist1"),
};
// Siluet dışına taşabilen karakterler (bıyık, dil)
const FREE = new Set(["w", "t", "T"]);

// ---- yan profil (varsayılan) ----
// Göz: badem 5×4, buz mavisi iris (3 px) belirgin, bebek öne (sağa) yakın, üstte parlama. Sol üst = (7, -3).
// (ölçü: afrodit-profil.jpg — göz burun ucunun ~%23 kafa yüksekliği gerisinde, ~%13 yukarısında)
const EYE_PROFILE = {
  open: [".kkk.", "kwapk", "kaapk", ".kkk."],
  half: [".....", "kkkkk", "kaapk", ".kkk."],
  closed: [".....", ".....", "k...k", ".kkk."],
};
// Burun + ağız. Sol üst = (10, 0): burun ucu x 13..14, ağız burnun altından geriye-aşağı.
const MUZZLE_PROFILE = {
  closed: ["...G.", "...NN", "...qN", "..q..", "qq..."],
  yawn: ["...G.", "...NN", "..qqN", ".qMMq", ".qtq.", "..q.."],
  tongue: ["...G.", "...NN", "...qN", "..qtt", "qq.TT"],
};
// Bıyıklar: ağız-çene çıkıntısının önünden öne-aşağı.
const WHISKERS_PROFILE = [
  [[15, 3], [19, 2], [24, 1]],
  [[15, 5], [19, 6], [23, 8]],
  [[13, 8], [16, 11], [18, 14]],
];

// ---- izleyiciye dönük (yalnız *_watch) ----
const EYE_NEAR = {
  open: [".kkk.", "kwpak", "kapak", ".kkk."],
  half: [".....", "kkkkk", "kapak", ".kkk."],
  closed: [".....", ".....", "k...k", ".kkk."],
};
const EYE_FAR = {
  open: [".kk.", "kwpk", "kapk", ".kk."],
  half: ["....", "kkkk", "kapk", ".kk."],
  closed: ["....", "....", "k..k", ".kk."],
};
// Burun + ağız (dönük). Sol üst = (-2, 1); 5 px genişlik, kafa ekseni (sütun 0) etrafında SİMETRİK.
// Kullanıcı: "burnun altında küçük, okunur ağız" → burun (3 px) → kısa dikey çizgi → iki yana kıvrılan ω.
// Ağız çizgisi en koyu çizgi tonu (k, 4. tur: blue5 maskede kayboluyordu); aradaki ve çevresindeki pikseller açık
// yastık tonu ("m", head.js'deki yastıkla aynı) → koyu/açık zıtlığıyla ω 1:1'de seçilir.
const MUZZLE = {
  closed: [".NNN.", "m.N.m", "kmkmk", "mkmkm"],
  yawn: [".NNN.", "..N..", ".qqq.", "qMMMq", "qtttq", ".qqq."],
  tongue: [".NNN.", "m.N.m", "kmkmk", "mktkm", "..T.."],
};
// Bıyıklar (dönük): SAĞ yarı; sol yarı piksel piksel aynalanır (iki yan tam simetrik). Yastıktan dışa, hafif
// aşağı yelpaze; çizgiler arasında en az 1 px boşluk (bitişik çizgiler 1:1'de kalın beyaz blok oluyordu).
// Yanak hattını 2–4 px aşar. Her yanda 3 ince beyaz çizgi.
const WHISKERS = [
  [[4.5, 1.6], [10, 1.6], [16, 1.0]],
  [[4.5, 3.4], [10, 4.2], [15.5, 5.0]],
  [[4.5, 5.2], [9, 6.4], [13.5, 8.2]],
];

function put(img, x, y, ch) {
  if (x < 0 || y < 0 || x >= img.width || y >= img.height) return;
  const i = (y * img.width + x) * 4;
  if (img.data[i + 3] === 0 && !FREE.has(ch)) return;
  const c = K[ch];
  img.data[i] = c[0]; img.data[i + 1] = c[1]; img.data[i + 2] = c[2]; img.data[i + 3] = 255;
}

// fx = -1: aynalı (kafa geriye bakarken damga yatay ters çevrilir, çapa aynalı noktadan)
function stamp(img, x0, y0, rows, fx = 1) {
  for (let y = 0; y < rows.length; y++)
    for (let x = 0; x < rows[y].length; x++) if (rows[y][x] !== ".") put(img, x0 + fx * x, y0 + y, rows[y][x]);
}

export function overlay(img, S) {
  const f = S.pose.face || {};
  const m = S.world.get("head");
  const c = apply(m, [0, 0]);
  const cx = Math.round(c[0]), cy = Math.round(c[1]);
  const ang = Math.atan2(m[1], m[0]);
  const cs = Math.cos(ang), sn = Math.sin(ang);
  // kafa eğikse parça çapasını döndür
  const fx = f.flip ? -1 : 1;
  const at = (dx0, dy) => { const dx = dx0 * fx; return [cx + Math.round(dx * cs - dy * sn), cy + Math.round(dx * sn + dy * cs)]; };
  const eo = f.eyeOpen ?? 1;
  const es = eo > 0.66 ? "open" : eo > 0.25 ? "half" : "closed";
  const mouth = (f.mouth ?? 0) > 0.5 ? "yawn" : (f.tongue ?? 0) > 0.5 ? "tongue" : "closed";
  const profile = (f.view ?? 0) < 0.5;
  if (!f.noWhiskers && !profile) {
    // yerel piksel ofsetleri bir kez hesaplanır, (dx, dy) ve (-dx, dy) olarak basılır → tam simetri
    const seen = new Set();
    for (const line of WHISKERS)
      for (const [dx, dy] of rasterize(line.map(([x, y]) => [x + 0.5, y + 0.5])))
        for (const sx of dx === 0 ? [1] : [1, -1]) {
          const [px, py] = at(sx * dx, dy);
          const k = px + "," + py;
          if (seen.has(k)) continue;
          seen.add(k);
          put(img, px, py, "w");
        }
  }
  if (!f.noWhiskers && profile) {
    for (const line of WHISKERS_PROFILE) {
      const pts = line.map(([x, y]) => { const [px, py] = at(x, y); return [px + 0.5, py + 0.5]; });
      for (const [px, py] of rasterize(pts)) {
        if (px < 0 || py < 0 || px >= img.width || py >= img.height || (f.clipGround && py > GROUND)) continue; // kapta: zemin altına inmez
        const i = (py * img.width + px) * 4;
        // koyu üstünde beyaz, açık tüy üstünde gri çizgi (her zeminde seçilsin)
        const lum = img.data[i + 3] ? (img.data[i] * 3 + img.data[i + 1] * 4 + img.data[i + 2]) / 8 : 0;
        put(img, px, py, lum < 185 ? "w" : "g");
      }
    }
  }
  if (profile) {
    const [px, py] = at(10, 0);
    stamp(img, px, py, MUZZLE_PROFILE[mouth], fx);
    const [ex, ey] = at(7, -3);
    stamp(img, ex, ey, EYE_PROFILE[es], fx);
    return;
  }
  const [mx, my] = at(-2, 1);
  stamp(img, mx, my, MUZZLE[mouth], fx);
  const [nx, ny] = at(-7, -4);
  stamp(img, nx, ny, EYE_NEAR[es], fx);
  // tam karşıdan (view 1, önden model) iki göz aynı boyda ve simetrik; dönerken (0,5–1) uzak göz küçük (3/4 hissi)
  const [qx, qy] = at(3, -4);
  stamp(img, qx, qy, (f.view ?? 0) >= 0.99 ? EYE_NEAR[es] : EYE_FAR[es], fx);
}
