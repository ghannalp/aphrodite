// Afrodit ÖNDEN model (eki-2): izleyiciye dönük yatış (loaf_front), önden uyku, yoğurma, köşe oturuşu.
// Kafa = onaylı izleyiciye dönük kafa (head.js/ears.js/face.js, face.view 1). Gövde önden yeni çizim.
//
// poz-a.jpeg'den ÖLÇÜLEREK kuruldu (studio/local/referans-olcumleri.md "Önden yatış"; birim kafa genişliği
// Wh ≈ 25 px). İlk deneme reddedildi ("kafa ayrı, ince boyun belli, oturuyor gibi"); bu sürümde:
//  - gövde ALÇAK ve GENİŞ (çan biçimi): çene zeminden ~18 px (oturmada ~30), yanaktan aşağı kenar önce dik
//    iner, omuzdan dirseğe açılır (taban ~36 px, kafa 25 px) → boyun yok, kafanın altı yele tüyüyle göğse kaynaşır;
//  - yanlarda omuz→dirsek koyu (colorpoint üst kol), yere yayılmış kollar okunsun;
//  - kalça tümsekleri YOK (önden yatan kedide arka gövde görünmez; tümsekler oturan kedi gibi okutuyordu);
//  - ön kollar YERDE: dirsek yanda zemine yakın, ön kol yatay kalın bant halinde öne/içe patiye iner; patiler
//    açık renkli, iri, önde. (Fotoğraftaki asimetri — sol pati dışa açık — pose.front ile verilebilir.)
// Koordinatlar px, (cx, gy) = (pose.x, pose.y) zemin ortası; y yukarı negatif.
import { createRig } from "../rig.js";
import { C, rgb } from "../palette.js";
import { pathSmooth, fluffOutline, polyPath, linGrad, radGrad, xf } from "../draw.js";
import { mul, scale } from "../geom.js";
import { HS } from "./common.js";
import { newLayers, applyLayers, addFill, addLine } from "../lines.js";
import { GROUND } from "./rig_side.js";
import * as head from "./parts/head.js";
import * as ears from "./parts/ears.js";
import * as face from "./parts/face.js";
import { drawCorner, cornerPads } from "./corner.js";
import { model as sideModel } from "./model_side.js";

// kafa merkezi zeminden 29 px (çene ~18 px, tepe ~41 px; yandan loaf 45 px yüksekliğinde). Kafa göğse oturur:
// onaylı kafa fotoğraftakinden ~5 px uzun olduğu için çene fotoğraftan (22,8) biraz aşağıda tutuldu → toplam boy düşük.
export const rig = createRig([
  { name: "root", parent: null, x: 0, y: 0, len: 0, angle: 0 },
  { name: "head", parent: "root", x: 0, y: -29, len: 0, angle: 0, absRot: true },
]);

const G = GROUND - 0.5;

/** Ön pati (önden, yerde öne uzanmış): iri, yuvarlak, tabanı zemine basık; önde 3 parmak çizgisi (4 parmak, poz-a).
 *  Renk yan modelle aynı (tone(): pati mist1 üst → mist2 alt, parmak çizgisi blue2). Kendi kontur çizgisiyle koldan
 *  ve göğüsten ayrılır → iki ayrı pati okunur. (cx, alt kenar gy) */
function frontPaw(ctx, L, cx, gy, w0, h, lift, spread = 0, pads = 0) {
  // yoğurma (knead): pati kalkar (lift px) ve basarken parmaklar açılır (spread 0..1: pati ~%9 genişler, parmak
  // çizgileri alta doğru yelpaze olur — video: basınçta parmaklar ayrışır)
  const y = gy - lift, w = w0 * (1 + 0.09 * spread);
  const pts = [[cx - w / 2 + 0.3, y], [cx - w / 2 - 0.1, y - h * 0.5], [cx - w * 0.34, y - h * 0.92], [cx, y - h], [cx + w * 0.34, y - h * 0.92],
    [cx + w / 2 + 0.1, y - h * 0.5], [cx + w / 2 - 0.3, y], [cx, y + 0.6]];
  ctx.beginPath();
  pathSmooth(ctx, pts, true, 0.85);
  ctx.fillStyle = linGrad(ctx, cx, y - h, cx, y, [[0, C.mist1], [0.75, C.mist1], [1, C.mist2]]);
  ctx.fill();
  // kubbe ışığı: üst-ortada küçük açık leke → yuvarlak pati
  ctx.save(); ctx.clip();
  ctx.fillStyle = radGrad(ctx, cx - w * 0.06, y - h * 0.7, 0, w * 0.32, [[0, C.cream2], [0.6, "rgba(222,218,212,0.7)"], [1, "rgba(222,218,212,0)"]]);
  ctx.fillRect(cx - w / 2, y - h, w, h);
  ctx.restore();
  if (L) {
    addFill(L, pts);
    // patinin kubbe hattı (yanlar + üst): koldan/göğüsten ayrı yuvarlak pati
    addLine(L, [[cx - w / 2 + 0.4, y - 1.2], [cx - w / 2 + 0.1, y - h * 0.5], [cx - w * 0.33, y - h * 0.92 + 0.5], [cx, y - h + 0.5],
      [cx + w * 0.33, y - h * 0.92 + 0.5], [cx + w / 2 - 0.1, y - h * 0.5], [cx + w / 2 - 0.4, y - 1.2]], 2);
    // parmaklar: önde üç kısa çizgi (dört tümsek)
    // (pati alttan görünürken — pads — parmak çizgileri yerine yastıkçık damgası basılır, overlay)
    if (pads < 0.5) for (const k of [-1, 0, 1]) addLine(L, [[cx + k * w * 0.25, y - h * 0.42], [cx + k * (w * 0.25 + 0.9 * spread), y + 0.2]], 2);
  }
}

function draw(ctx, w, pose) {
  const S = { world: w.draw, joint: w.joint, pose, layers: newLayers() };
  const cx = pose.x, gy = pose.y;
  const b = (pose.breath || 0) * (pose.breathAmp ?? 1);
  const F = pose.front || {};
  const X = (x) => cx + x, Y = (h) => gy - h; // h: zeminden yükseklik
  ctx.save();
  ctx.beginPath(); ctx.rect(0, 0, 112, GROUND); ctx.clip();
  // köşe (Buda) oturuşu: ayrı çizim (corner.js), aynasız
  if (F.corner) { drawCorner(ctx, S, X, Y); ctx.restore(); return S.layers; }

  // 1) gövde: yanaktan dik iner, dirseklerde yuvarlak şişer, altta YUVARLAK kıvrılır (kutu/kaide değil). Zemine
  //    yalnız patiler değer; gövdenin altı (patiler arası, dirsek altı) zeminden ~1 px yukarıda → iki pati ayrı
  //    okunur. SİMETRİK (kafa ekseni = pose.x). Nefeste yanlar hafif genişler, göğüs kalkar.
  const sw = (1 + 0.03 * b) * (F.width ?? 1);
  //    Yanaktan aşağı ÇAN gibi açılır, dirsekte en geniş (±16,4; poz-a h 7,2'de iki yan ortalaması ±16,1), alt köşe
  //    zeminden ~3–5 px yukarıda yuvarlanır. Patiler izleyiciye yakın olduğu için daha aşağıda (zeminde) → dirsek
  //    ile pati arasında çentik: "yuvarlak gövde + önünde iki pati" (eskiden yan kenar zemine dik inip kutu gibiydi).
  //    F.top (<1, önden uyku): kafa patilere inince omuz-sırt kamburu kafanın arkasında görünür; gevşemiş kedide
  //    alçak → h 18'in üstü bu oranla basılır (alt gövde, dirsek ve patiler aynı kalır).
  const top = F.top ?? 1;
  const hs = (h) => (h > 18 ? 18 + (h - 18) * top : h);
  const half = [[0, 35 + b], [8, 34 + b], [12, 30], [12.5, 25], [13.2, 20], [14.2, 16], [15.4, 12.5], [16.1, 10], [16.2, 8.2],
    [15.6, 6.6], [14.2, 5.4], [12.2, 4.6], [9, 3.4], [5, 2.6], [2, 2.2], [0, 2.1]].map(([x, h]) => [x, hs(h)]);
  const bodyPts = [...half, ...half.slice(1, -1).reverse().map(([x, h]) => [-x, h])].map(([x, h]) => [X(x * sw), Y(h)]);
  const N = bodyPts.length;
  // yanaktan göğse inen yele tüyleri (kafa–gövde birleşimini kaynaştırır)
  const bodyFl = fluffOutline(bodyPts, [
    { from: 3 / N, to: 7 / N, amp: 0.7, n: 4 },
    { from: (N - 7) / N, to: (N - 3) / N, amp: 0.7, n: 4 },
  ], { steps: 8, seed: 41 });
  ctx.beginPath(); polyPath(ctx, bodyFl);
  // yuvarlak hacim: göğüs üstü açık, dirseklere ve alt köşelere doğru koyulaşır (dikey şerit gölge gövdeyi sütun gibi
  // gösteriyordu)
  ctx.fillStyle = radGrad(ctx, X(0), Y(17), 0, 19, [[0, C.cream1], [0.55, C.cream1], [0.8, C.cream2], [1, C.cream3]]);
  ctx.fill();
  ctx.save(); ctx.clip();
  // göğüs önlüğü: çenenin altında açık yele
  ctx.fillStyle = radGrad(ctx, X(0), Y(15), 0, 9.5, [[0, C.cream0], [0.55, "rgba(248,246,243,0.75)"], [1, "rgba(248,246,243,0)"]]);
  ctx.fillRect(X(-14), Y(30), 28, 26);
  // patilerin arasında göğüs zemine iner: altta gölge (zemin gölgesi; alfa 0/255 olduğu için siluetin içinde)
  ctx.fillStyle = linGrad(ctx, 0, Y(5), 0, Y(1), [[0, "rgba(201,196,190,0)"], [0.5, C.cream3], [1, C.mist2]]);
  ctx.fillRect(X(-16), Y(5), 32, 5);
  // çene/omuz ayrımı YALNIZ gölgeyle (kullanıcı, 4. tur: dış hat ve oranlar aynı): kafanın alt hattı aşağı kaydırılıp
  // gövdeye gölge olarak basılır; kafa üstüne çizilince yanaktan çeneye 1–2 px'lik yumuşak hilal kalır
  const hp = xf(mul(S.world.get("head"), scale(HS, HS)), head.outline(1));
  for (const [dy, col] of [[2.6, C.cream2], [1.3, C.cream3]]) {
    ctx.beginPath(); polyPath(ctx, hp.map(([x, y]) => [x, y + dy]));
    ctx.fillStyle = col; ctx.fill();
  }
  ctx.restore();
  addFill(S.layers, bodyFl);

  // 2) ön kollar YERDE (poz-a): dirsekten öne-içe patiye inen kalın, açık bant; üst hattı göğüsten bir çizgiyle
  //    ayrılır (fotoğrafta h ≈ 10). Önce kollar, sonra iri yuvarlak patiler (kolun ön-altında).
  const PW = F.pawW ?? 10.6, PH = F.pawH ?? 7.4;
  const paws = F.paws || [{ x: -7.4 }, { x: 7.4 }];
  paws.forEach((p, i) => {
    const sx = i === 0 ? -1 : 1, ly = p.lift || 0, px = Math.abs(p.x);
    // sağ kol yarım hattı (x dışa pozitif), sx ile aynalanır; iç uç patinin iç kenarında
    const arm = [[px - 4.4, 3.6], [px - 3.9, 7.8 + ly], [px - 1.6, 9.6 + ly], [px + 1.8, 10.4 + ly], [px + 5.0, 9.8], [px + 7.0, 8.4],
      [px + 7.8, 6.4], [px + 7.0, 4.6], [px + 5.2, 3.6], [px, 3.0]].map(([x, h]) => [X(sx * x), Y(h)]);
    ctx.beginPath(); pathSmooth(ctx, arm, true, 0.85);
    // kol: patinin üstünde açık, dirseğe doğru gövde tonuna (cream2–3) iner
    ctx.fillStyle = radGrad(ctx, X(sx * px), Y(7.5), 0, 8.5, [[0, C.cream1], [0.6, C.cream2], [1, C.cream3]]);
    ctx.fill();
    addFill(S.layers, arm);
    // kolun İÇ hattı (göğüsle birleştiği yer): iki kol arasında "Λ" — uzun yatay üst hat raf gibi okunuyordu
    addLine(S.layers, [[X(sx * (px - 4.3)), Y(6.6 + ly)], [X(sx * (px - 3.2)), Y(8.8 + ly)], [X(sx * (px - 1.2)), Y(10.0 + ly)]], 1);
  });
  paws.forEach((p) => frontPaw(ctx, S.layers, X(p.x), G, PW, PH, p.lift || 0, p.spread || 0, p.pads || 0));

  // 3) kafa (izleyiciye dönük), kulaklar — doğrudan göğsün üstünde
  head.draw(ctx, S);
  // önden uykuda kafa kolların/patilerin üstüne oturur: yanaktan çeneye ince iç çizgi (1 ton koyu), yoksa açık kafa
  // açık kollarla kaynaşıyor. Dış hattın alt yarısı (kafa yerelinde y > 1).
  if (F.chinLine) {
    const lo = head.outline(1).filter(([, y]) => y > 1);
    addLine(S.layers, xf(mul(S.world.get("head"), scale(HS, HS)), lo), 1);
  }
  ears.draw(ctx, S);
  ctx.restore();
  return S.layers;
}

/** Simetrik pozlarda (pose.front.mirror) sol yarıyı sağa piksel piksel aynalar: vektör tüy tutamları, yanak
 *  gölgesi ve yuvarlama küsuratları iki yanı 1 px oynatıyordu. Eksen sütunu round(pose.x) (x = n + 0,45 → n).
 *  Yüz damgaları (göz parlaması dahil) aynalamadan SONRA basılır. Tek yanlı hareketlerde (pati kaldırma, tek
 *  kulak) mirror kapatılır. */
function mirrorLeft(img, axis) {
  const W = img.width, d = img.data;
  for (let y = 0; y < img.height; y++)
    for (let k = 1; axis - k >= 0 && axis + k < W; k++) {
      const s = (y * W + axis - k) * 4, t = (y * W + axis + k) * 4;
      d[t] = d[s]; d[t + 1] = d[s + 1]; d[t + 2] = d[s + 2]; d[t + 3] = d[s + 3];
    }
}

// Pati tabanı (yoğurma, video): pati kalkıp izleyiciye doğru büküldüğünde alttan pembe-gri yastıkçıklar görünür.
// 1:1 damga, patinin alt-ortasında: üstte üç parmak yastığı, altta ana yastık. (pad tonu yalnız damgada kullanılır)
const PADS = ["p.p.p", ".ppp."];
const PAD_RGB = rgb("pad");
function stampPads(img, pose) {
  const list = [];
  for (const p of pose.front?.paws || []) {
    if ((p.pads ?? 0) < 0.5) continue;
    list.push([Math.round(pose.x + p.x) - 2, Math.round(G - (p.lift || 0)) - 3, PADS]);
  }
  if (pose.front?.corner) list.push(...cornerPads(pose));
  for (const [x0, y0, rows] of list)
    rows.forEach((row, dy) => [...row].forEach((ch, dx) => {
      if (ch === ".") return;
      const x = x0 + dx, y = y0 + dy, i = (y * img.width + x) * 4;
      if (x < 0 || y < 0 || x >= img.width || y >= img.height || img.data[i + 3] === 0) return;
      img.data[i] = PAD_RGB[0]; img.data[i + 1] = PAD_RGB[1]; img.data[i + 2] = PAD_RGB[2];
    }));
}

function overlay(img, w, pose, layers) {
  if (layers) applyLayers(img, layers);
  if (pose.front?.mirror) mirrorLeft(img, Math.round(pose.x));
  stampPads(img, pose);
  face.overlay(img, { world: w.draw, pose });
}

/** Aynalı pozda iki pati farklıysa (yoğurma) iki simetrik poz: sol yarı sol patinin, sağ yarı sağ patinin
 *  durumuyla çizilir (render.js renderFrame birleştirir). Patiler aynıysa null (tek çizim). */
const PAW_KEYS = ["lift", "spread", "pads"];
function splitPose(pose) {
  const ps = pose.front?.paws;
  if (!pose.front?.mirror || !ps || ps.length !== 2) return null;
  if (PAW_KEYS.every((k) => (ps[0][k] ?? 0) === (ps[1][k] ?? 0))) return null;
  const both = (src) => {
    const p = structuredClone(pose);
    p.front.paws = [{ ...src, x: -Math.abs(src.x) }, { ...src, x: Math.abs(src.x) }];
    return p;
  };
  return { left: both(ps[0]), right: both(ps[1]), axis: Math.round(pose.x) };
}

/** Yandan→önden geçişlerde (sit_to_corner) ilk kareler yandan modelle çizilir: pose.front yoksa yandan poz. */
const delegate = (pose) => (pose.front ? null : sideModel);

export const model = { rig, draw, overlay, splitPose, delegate };

// ---- pozlar ----
export const loafFront = {
  // x 55,45: yüz damgalarının ekseni (round(x) sütunu) ile kafa/gövde siluetinin ekseni çakışsın → tam simetri
  x: 55.45, y: GROUND, rot: 0,
  angles: { head: 0, earN: 0, earF: 0 },
  shifts: { head: [0, 0] },
  face: { view: 1, eyeOpen: 1, mouth: 0, tongue: 0 },
  breath: 0, breathAmp: 1.5,
  // top: 1 açıkça yazılı (çizimi değiştirmez): lerpPose eksik sayıyı 0 sayar, uykuya geçişte 0 → 0,8 olmasın
  front: { mirror: true, top: 1, paws: [{ x: -7.4, lift: 0 }, { x: 7.4, lift: 0 }] },
};

// Önden UYKU (sleep_front; eki-2 "bana dönük yatıp kafasını patilerine sıkıştırarak uyuma"). Afrodit'in bu pozda
// fotoğrafı yok → onaylı loaf_front (poz-a ölçüleri) korunarak türetildi: kafa 11 px iner, çene patilerin üstüne
// (pati üstü zeminden 7,4; çene ~7) oturur ve patilerin üst kenarını örter; patiler biraz dışa açılır (±8,6) ki
// yanakların altından iki yanda görünsün; omuz-sırt kamburu kafanın arkasında alçak bir kubbe (top 0,62; kulaklar kamburun 1–2 px üstünde, siluet kutu olmasın);
// kafanın alt hattında ince iç çizgi (chinLine) → kafa kollardan ayrışır; gözler
// kapalı; nefes uykuda belirgin (breathAmp 2,4). Simetrik (mirror).
export const sleepFront = {
  ...structuredClone(loafFront),
  shifts: { head: [0, 11] },
  face: { view: 1, eyeOpen: 0, mouth: 0, tongue: 0 },
  breath: 0, breathAmp: 2.4,
  front: { mirror: true, top: 0.62, chinLine: true, paws: [{ x: -8.6, lift: 0 }, { x: 8.6, lift: 0 }] },
};

// KÖŞE (Buda) oturuşu (sit_corner; eki-2). poz-b.jpeg'den ölçüldü, yatay aynalı (corner.js başı): sırt SOL ekran
// kenarına yaslı, arka bacaklar sağa uzanmış, tabanları izleyiciye dönük, göbek açık, kafa ~4° yatık. AYNASIZ.
// Sağ kenar için uygulama yatay aynalar. corner.out 0 = toplu önden oturuş (geçişin ortası).
export const sitCorner = {
  ...structuredClone(loafFront),
  angles: { head: 4, earN: 0, earF: 0 },
  shifts: { head: [-0.3, -37.3] },
  face: { view: 1, eyeOpen: 1, mouth: 0, tongue: 0 },
  breath: 0, breathAmp: 1.2,
  front: { mirror: false, corner: { out: 1 } },
};
// toplu önden oturuş (corner.out 0): sit_to_corner'ın yandan oturuştan sonra geçtiği ara poz. Kafa merkezi
// yandan oturuştaki gibi zeminden 51 px; gövde x'i yandan oturan kedinin kafasına yakın (kesmede kafa ~4 px kayar)
export const sitFrontTuck = {
  ...structuredClone(sitCorner),
  x: 59.45,
  angles: { head: 0, earN: 0, earF: 0 },
  shifts: { head: [0, -22] },
  front: { mirror: false, corner: { out: 0 } },
};
