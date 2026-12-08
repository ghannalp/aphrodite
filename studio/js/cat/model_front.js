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
import { C } from "../palette.js";
import { pathSmooth, tubeOutline, fluffOutline, polyPath, linGrad, radGrad } from "../draw.js";
import { newLayers, applyLayers, addFill, addLine } from "../lines.js";
import { GROUND } from "./rig_side.js";
import * as head from "./parts/head.js";
import * as ears from "./parts/ears.js";
import * as face from "./parts/face.js";

// kafa merkezi zeminden 29 px (çene ~18 px, tepe ~41 px; yandan loaf 45 px yüksekliğinde). Kafa göğse oturur:
// onaylı kafa fotoğraftakinden ~5 px uzun olduğu için çene fotoğraftan (22,8) biraz aşağıda tutuldu → toplam boy düşük.
export const rig = createRig([
  { name: "root", parent: null, x: 0, y: 0, len: 0, angle: 0 },
  { name: "head", parent: "root", x: 0, y: -29, len: 0, angle: 0, absRot: true },
]);

const G = GROUND - 0.5;

/** Ön pati (önden, yerde öne uzanmış): geniş-alçak yuvarlak, önde parmak tümsekleri. (cx, alt kenar gy)
 *  Pati arkasındaki koldan açık renkli ve üst kenar çizgisiyle ayrılır (poz-a: patiler kollardan açık). */
function frontPaw(ctx, L, cx, gy, w, h, lift) {
  const y = gy - lift;
  // iri yuvarlak pati: üstte kubbe, önde üç parmak tümseği, tabanı zemine basık
  const pts = [[cx - w / 2 + 0.2, y - 0.3], [cx - w / 2 - 0.2, y - h * 0.45], [cx - w * 0.36, y - h * 0.9], [cx, y - h], [cx + w * 0.36, y - h * 0.9],
    [cx + w / 2 + 0.2, y - h * 0.45], [cx + w / 2 - 0.2, y - 0.3], [cx + w * 0.3, y + 0.5], [cx, y + 0.4], [cx - w * 0.3, y + 0.5]];
  ctx.beginPath();
  pathSmooth(ctx, pts, true, 0.9);
  ctx.fillStyle = linGrad(ctx, cx, y - h, cx, y, [[0, C.cream1], [0.4, C.cream1], [0.75, C.cream2], [1, C.mist1]]);
  ctx.fill();
  // zemine değen alt kenar: hafif temas gölgesi
  ctx.save(); ctx.beginPath(); pathSmooth(ctx, pts, true, 0.9); ctx.clip();
  ctx.fillStyle = linGrad(ctx, 0, y - 2.2, 0, y + 0.5, [[0, "rgba(184,181,186,0)"], [1, C.mist2]]);
  ctx.fillRect(cx - w, y - 2.2, 2 * w, 3);
  ctx.restore();
  if (L) {
    addFill(L, pts);
    // patinin kendi hattı (yanlar + kubbe): göğüsten ve koldan ayrı, iki ayrı yuvarlak pati okunsun
    addLine(L, [[cx - w / 2 + 0.3, y - 0.6], [cx - w / 2 - 0.1, y - h * 0.45], [cx - w * 0.36, y - h * 0.9 + 0.4], [cx, y - h + 0.4],
      [cx + w * 0.36, y - h * 0.9 + 0.4], [cx + w / 2 + 0.1, y - h * 0.45], [cx + w / 2 - 0.3, y - 0.6]], 2);
    // parmaklar: önde iki kısa çizgi (üç tümsek)
    addLine(L, [[cx - w / 6, y - h * 0.42], [cx - w / 6, y + 0.2]], 2);
    addLine(L, [[cx + w / 6, y - h * 0.42], [cx + w / 6, y + 0.2]], 2);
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

  // 1) gövde (göğüs + omuzlar): yanaktan dik iner, omuzdan dirseğe yuvarlakça açılır, dirsekte zemine kıvrılır.
  //    SİMETRİK (kafa ekseni = pose.x). Üstü kafanın arkasında kalır. Nefeste yanlar hafif genişler, göğüs kalkar.
  const sw = (1 + 0.03 * b) * (F.width ?? 1);
  const half = [[0, 35 + b], [8, 34 + b], [12.0, 30], [12.4, 25], [12.9, 20], [13.8, 15], [15.0, 11], [15.9, 7.6], [16.1, 4.8], [15.4, 2.2], [13.6, 0.5], [10, 0]];
  const bodyPts = [...half, ...half.slice(1).reverse().map(([x, h]) => [-x, h])].map(([x, h]) => [X(x * sw), Y(h)]);
  const N = bodyPts.length;
  // yanaktan göğse inen yele tüyleri (kafa–gövde birleşimini kaynaştırır)
  const bodyFl = fluffOutline(bodyPts, [
    { from: 3 / N, to: 7 / N, amp: 0.7, n: 4 },
    { from: (N - 7) / N, to: (N - 3) / N, amp: 0.7, n: 4 },
  ], { steps: 8, seed: 41 });
  ctx.beginPath(); polyPath(ctx, bodyFl);
  ctx.fillStyle = linGrad(ctx, X(-16), 0, X(16), 0, [[0, C.cream3], [0.2, C.cream2], [0.5, C.cream1], [0.8, C.cream2], [1, C.cream3]]);
  ctx.fill();
  ctx.save(); ctx.clip();
  // göğüs önlüğü: çenenin altında açık yele
  ctx.fillStyle = radGrad(ctx, X(0), Y(16), 0, 9.5, [[0, C.cream0], [0.55, "rgba(248,246,243,0.75)"], [1, "rgba(248,246,243,0)"]]);
  ctx.fillRect(X(-14), Y(30), 28, 26);
  // omuz → dirsek: yanlarda üst kol (colorpoint gri), dirsekte koyu ve yuvarlak
  for (const sx of [-1, 1]) {
    ctx.fillStyle = radGrad(ctx, X(sx * 16.5), Y(4.5), 0, 9, [[0, C.blue2], [0.45, "rgba(164,166,179,0.85)"], [1, "rgba(184,181,186,0)"]]);
    ctx.fillRect(X(sx > 0 ? 6 : -19), Y(16), 13, 16);
  }
  // patilerin arasında göğüs zemine değer: altta hafif temas gölgesi
  ctx.fillStyle = linGrad(ctx, 0, Y(3.5), 0, Y(0), [[0, "rgba(201,196,190,0)"], [1, C.mist2]]);
  ctx.fillRect(X(-17), Y(3.5), 34, 4);
  ctx.restore();
  addFill(S.layers, bodyFl);

  // 2) ön kollar YERDE: dirsekten (yanda) patiye öne-içe uzanır; çoğu patinin arkasında, dış yanda gri görünür.
  //    Sonra iri yuvarlak patiler (koldan açık, aralarında göğüs).
  const PW = F.pawW ?? 9.6, PH = F.pawH ?? 7.2;
  const paws = F.paws || [{ x: -6.4 }, { x: 6.4 }];
  const elbows = F.elbows || [{ x: -14.6, h: 4.6 }, { x: 14.6, h: 4.6 }];
  paws.forEach((p, i) => {
    const sx = i === 0 ? -1 : 1, ly = p.lift || 0, e = elbows[i];
    const E = [X(e.x), Y(e.h)], Wr = [X(p.x + sx * 2.2), Y(3.9 + ly)];
    const M = [(E[0] + Wr[0]) / 2, (E[1] + Wr[1]) / 2 - 0.3];
    const out = tubeOutline([Wr, M, E], [3.3, 3.8, 4.2], 6);
    ctx.beginPath(); pathSmooth(ctx, out, true, 0.8);
    ctx.fillStyle = linGrad(ctx, 0, Y(9), 0, Y(0.3), [[0, C.mist2], [0.5, C.blue1], [1, C.blue2]]);
    ctx.fill();
    addFill(S.layers, out);
    // üst hattı: göğüsten ayrı, dirsekten patiye inen kol okunsun
    addLine(S.layers, [[Wr[0], Wr[1] - 3.1], [M[0], M[1] - 3.5], [E[0] + sx * 1.0, E[1] - 3.8]], 1);
  });
  paws.forEach((p) => frontPaw(ctx, S.layers, X(p.x), G, PW, PH, p.lift || 0));

  // 3) kafa (izleyiciye dönük), kulaklar — doğrudan göğsün üstünde
  head.draw(ctx, S);
  ears.draw(ctx, S);
  ctx.restore();
  return S.layers;
}

function overlay(img, w, pose, layers) {
  if (layers) applyLayers(img, layers);
  face.overlay(img, { world: w.draw, pose });
}

export const model = { rig, draw, overlay };

// ---- pozlar ----
export const loafFront = {
  // x 55,45: yüz damgalarının ekseni (round(x) sütunu) ile kafa/gövde siluetinin ekseni çakışsın → tam simetri
  x: 55.45, y: GROUND, rot: 0,
  angles: { head: 0, earN: 0, earF: 0 },
  shifts: { head: [0, 0] },
  face: { view: 1, eyeOpen: 1, mouth: 0, tongue: 0 },
  breath: 0, breathAmp: 1.5,
  front: { paws: [{ x: -6.4, lift: 0 }, { x: 6.4, lift: 0 }], elbows: [{ x: -14.6, h: 4.6 }, { x: 14.6, h: 4.6 }] },
};
