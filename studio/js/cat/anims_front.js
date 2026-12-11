// Önden (izleyiciye dönük) animasyonlar — eki-2. Temel poz model_front.js'te (loaf_front, kullanıcı onaylı b6f5719).
// Kurallar (yandan grupla aynı): boşta döngü sakin ve ilk karesi temel poz; mikrolar boşta döngünün ilk karesiyle
// başlar ve biter. Önden poz SİMETRİK (pose.front.mirror: sol yarı sağa aynalanır) → tek yanlı hareket (tek kulak,
// kafa eğme) bu pozda görünmez; hareketler simetrik tutulur (nefes, göz, kafa hafif aşağı/yukarı).
// Zemin noktası yandan animasyonlarla ortak (GROUND_POINT): yandan ↔ önden geçişlerde pencere kaymaz.
import { procFrames } from "../anim.js";
import { easeInOut, easeInOutSoft, lerpPose, linear } from "../pose.js";
import { loafFront, sleepFront, sitCorner, sitFrontTuck } from "./model_front.js";
import { anims as sideAnims, LOAF_T, loafToSitPose, sitToLoafPose } from "./anims_side.js";
import { lerp } from "../geom.js";


const TAU = Math.PI * 2;

/** Hızlı göz kırpma eğrisi: t0'da başlar; 0 → 1 (kapalı) → 0, toplam `dur` sn. */
function blinkCurve(t, t0, dur = 0.36) {
  const u = (t - t0) / dur;
  if (u <= 0 || u >= 1) return 0;
  return Math.sin(Math.PI * u);
}

/**
 * Temel pozdan küçük farklar: nefes (0..1), göz kapanma (0..1), kafa aşağı (px). Hepsi 0 iken temel pozun BİREBİR
 * kopyası döner (geçiş/mikro uçları buna bağlı; -0 da yazılmaz).
 */
function frontPose(base, { breath = 0, close = 0, nod = 0, headBreath = 0.55 } = {}) {
  const p = structuredClone(base);
  if (breath > 1e-9) {
    p.breath = breath;
    // nefeste göğüs kalkar, kafa onunla ~0,5 px yükselir (1:1'de 4 sn'de bir 1 px)
    p.shifts.head = [p.shifts.head[0], p.shifts.head[1] - headBreath * breath];
  }
  if (nod) p.shifts.head = [p.shifts.head[0], p.shifts.head[1] + nod];
  if (close) p.face.eyeOpen = (base.face.eyeOpen ?? 1) * (1 - close);
  return p;
}

// Önden yatarak boşta: 12 sn döngü. Nefes 4 sn'de bir (gövde yanları ve kafa 1 px), bir kez göz kırpma (5,2 sn'de).
// Sakin: kullanıcı çalışırken açık durur; gözler çoğunlukla açık, izler.
const LOAF_PERIOD = 4;
function loafFrontPose(t) {
  const breath = 0.5 - 0.5 * Math.cos((TAU * t) / LOAF_PERIOD);
  return frontPose(loafFront, { breath, close: blinkCurve(t, 5.2) });
}

// Önden göz kırpma (mikro, 0,6 sn): hızlı kapanıp açılır.
const frontBlinkPose = (t) => frontPose(loafFront, { close: blinkCurve(t, 0.1, 0.38) });

// Önden YAVAŞ göz kırpma (kedilerde "güveniyorum" işareti, 2,8 sn): gözler yavaşça yarıya iner, kısa bekler, tam
// kapanır ve kapalı kalır, sonra yavaşça açılır; kapalıyken kafa 1 px öne-aşağı eğilir (hafif baş selamı).
function frontSlowBlinkPose(t) {
  // kapanma: 0,2–0,8 yarıya, 0,8–1,1 bekle, 1,1–1,5 tam kapan, 1,5–2,0 kapalı, 2,0–2,6 açıl
  let close = 0;
  if (t > 0.2 && t < 0.8) close = 0.5 * easeInOut((t - 0.2) / 0.6);
  else if (t >= 0.8 && t < 1.1) close = 0.5;
  else if (t >= 1.1 && t < 1.5) close = 0.5 + 0.5 * easeInOut((t - 1.1) / 0.4);
  else if (t >= 1.5 && t < 2.0) close = 1;
  else if (t >= 2.0 && t < 2.6) close = 1 - easeInOut((t - 2.0) / 0.6);
  const nod = t > 0.9 && t < 2.6 ? 1.1 * Math.sin((Math.PI * (t - 0.9)) / 1.7) : 0;
  return frontPose(loafFront, { close, nod });
}

// ---- önden uyku (sleep_front) ----
// Döngü 11,4 sn: nefes 3,8 sn'de bir ve uykuda belirgin (pozda breathAmp 2,4 → omuz kamburu ve yanlar 1–2 px);
// kafa patilere dayalı olduğu için nefesle yalnız ~0,3 px kalkar. Gözler hep kapalı.
const SLEEP_PERIOD = 3.8;
function sleepFrontPose(t) {
  const breath = 0.5 - 0.5 * Math.cos((TAU * t) / SLEEP_PERIOD);
  return frontPose(sleepFront, { breath, headBreath: 0.3 });
}

const clamp01 = (x) => Math.max(0, Math.min(1, x));

// Uykuya dalma (3,4 sn): gözler önce ağırlaşır (yarıya iner, kısa bekler), sonra kafa yavaşça patilerin üstüne iner,
// patiler hafif açılır, omuzlar gevşer; kafa inerken gözler tamamen kapanır. İlk kare loaf_front, son kare
// sleep_front (birebir).
function toSleepPose(t) {
  const u = easeInOutSoft(clamp01((t - 0.7) / 2.5));
  const p = lerpPose(loafFront, sleepFront, u, linear);
  let open = 1;
  if (t > 0.15 && t < 0.7) open = 1 - 0.5 * easeInOut((t - 0.15) / 0.55);
  else if (t >= 0.7 && t < 1.2) open = 0.5;
  else if (t >= 1.2 && t < 2.0) open = 0.5 - 0.5 * easeInOut((t - 1.2) / 0.8);
  else if (t >= 2.0) open = 0;
  p.face.eyeOpen = open;
  return p;
}

// Uyanma (3,6 sn): kafa gözler kapalıyken patilerden kalkar; kısa bir esneme (ağız açılır, gözler sıkılı); sonra
// gözler yarıya, ardından tam açılır. İlk kare sleep_front, son kare loaf_front (birebir).
function wakePose(t) {
  const u = easeInOutSoft(clamp01(t / 1.5));
  const p = lerpPose(sleepFront, loafFront, u, linear);
  let open = 0;
  if (t >= 2.5 && t < 2.9) open = 0.5 * easeInOut((t - 2.5) / 0.4);
  else if (t >= 2.9 && t < 3.1) open = 0.5;
  else if (t >= 3.1 && t < 3.5) open = 0.5 + 0.5 * easeInOut((t - 3.1) / 0.4);
  else if (t >= 3.5) open = 1;
  p.face.eyeOpen = open;
  p.face.mouth = t > 1.6 && t < 2.4 ? 1 : 0;
  return p;
}

// ---- önden yoğurma (knead) — video-tirmalama.mp4'den ölçüldü (29,93 fps, burun + iki pati şablonla izlendi) ----
// Ölçü: patiler sırayla (zıt evre) basar; bir patinin vuruşu ~1,7 sn arayla gelir (sol+sağ tam tur ~3,5 sn). Pati
// kalkışı kafa genişliğine (25 px) oranla 2–4,5 px (bir kısmı kameraya doğru perspektif) → 1:1'de 3 px kalkış
// (2 px önizlemede zor seçiliyordu).
// Kalkan pati izleyiciye bükülür: alttan yastıkçıklar görünür; basarken parmaklar açılır. Kafa kıpırdamaz, gözler
// yarı kapalı (keyif kısıklığı).
const STROKE_GAP = 1.7, LIFT = 3;
/** Tek pati vuruşu, vuruş başından s sn sonra: {lift, spread, pads}. 0–0,4 kalkar, 0,4–0,6 basar (parmaklar açılır),
 *  0,6–1,0 basılı bekler, 1,0–1,3 parmaklar toplanır. Vuruş dışında hepsi 0. */
function stroke(s) {
  if (s <= 0 || s >= 1.3) return { lift: 0, spread: 0, pads: 0 };
  let lift = 0, spread = 0;
  if (s < 0.4) lift = LIFT * easeInOut(s / 0.4);
  else if (s < 0.6) { const u = (s - 0.4) / 0.2; lift = LIFT * (1 - u * u); spread = u; }
  else if (s < 1.0) spread = 1;
  else spread = 1 - easeInOut((s - 1.0) / 0.3);
  return { lift, spread, pads: lift > 1.2 ? 1 : 0 };
}
/** Pozun patilerine vuruş durumu yazar; 0 olan anahtar yazılmaz (uçlar temel pozun birebir kopyası kalsın). */
function setPaws(p, states) {
  states.forEach((st, i) => {
    for (const k of ["lift", "spread", "pads"]) if (st[k]) p.front.paws[i][k] = st[k];
  });
  return p;
}
const strokesAt = (t, starts) => [0, 1].map((side) => {
  const s0 = starts.filter(([sd]) => sd === side).map(([, t0]) => t - t0).find((s) => s > 0 && s < 1.3);
  return stroke(s0 ?? 0);
});

// Yoğurma boşta pozu: temel loaf_front, gözler yarı kapalı (döngünün ilk karesi; geçişlerin ucu).
const KNEAD_CLOSE = 0.5;
const kneadBase = frontPose(loafFront, { close: KNEAD_CLOSE });

// knead (sözleşme: loaf_front mikrosu, 8 sn): gözler yarıya iner → sol, sağ, sol, sağ vuruş (1,7 sn arayla) → gözler
// açılır. Nefes 4 sn'de bir sürer (loaf_front ile aynı; 8 sn = 2 nefes, uçlar nefes 0).
const KNEAD_STARTS = [[0, 0.7], [1, 0.7 + STROKE_GAP], [0, 0.7 + 2 * STROKE_GAP], [1, 0.7 + 3 * STROKE_GAP]];
function kneadPose(t) {
  let close = 0;
  if (t > 0.1 && t < 0.6) close = KNEAD_CLOSE * easeInOut((t - 0.1) / 0.5);
  else if (t >= 0.6 && t < 7.3) close = KNEAD_CLOSE;
  else if (t >= 7.3 && t < 7.8) close = KNEAD_CLOSE * (1 - easeInOut((t - 7.3) / 0.5));
  const breath = 0.5 - 0.5 * Math.cos((TAU * t) / LOAF_PERIOD);
  return setPaws(frontPose(loafFront, { breath, close }), strokesAt(t, KNEAD_STARTS));
}

// knead_loop (döngü, 3,4 sn = bir sol + bir sağ vuruş): uzun yoğurma için; ilk karesi kneadBase. Nefes döngüye
// sığsın diye 3,4 sn'de bir.
const KNEAD_LOOP = 2 * STROKE_GAP;
const kneadLoopPose = (t) => {
  const breath = 0.5 - 0.5 * Math.cos((TAU * t) / KNEAD_LOOP);
  return setPaws(frontPose(loafFront, { breath, close: KNEAD_CLOSE }), strokesAt(t, [[0, 0.05], [1, 0.05 + STROKE_GAP]]));
};
// Geçişler (0,6 sn): loaf_front → yoğurma (gözler yarıya iner) ve geri (gözler açılır).
const toKneadPose = (t) => frontPose(loafFront, { close: KNEAD_CLOSE * easeInOut(clamp01((t - 0.05) / 0.5)) });
const kneadToFrontPose = (t) => frontPose(loafFront, { close: KNEAD_CLOSE * (1 - easeInOut(clamp01((t - 0.05) / 0.5))) });

// ---------------------------------------------------------------------------------------------
// KÖŞE (Buda) oturuşu (eki-2: sit_corner, sit_to_corner, corner_to_sit). Çizim SOL kenara yaslı (yandan oturan
// kedinin sırtı solda); sağ kenarda uygulama yatay aynalar. Sakin: döngü 12 sn, nefes 4 sn'de bir (göbek ~1 px
// genişler), bir göz kırpma.
const CORNER_PERIOD = 4;
function sitCornerPose(t) {
  const breath = 0.5 - 0.5 * Math.cos((TAU * t) / CORNER_PERIOD);
  return frontPose(sitCorner, { breath, close: blinkCurve(t, 6.6) });
}

// toplu önden oturuş (u 0) → Buda oturuşu (u 1): arka bacaklar öne kayar, gövde geriye (kenara) yaslanır ve dikleşir,
// kafa yükselir ve hafif yatar. Uçlarda pozların BİREBİR kopyası (geçiş uçları döngülere bağlı).
function cornerMorph(u) {
  if (u <= 0) return structuredClone(sitFrontTuck);
  if (u >= 1) return structuredClone(sitCorner);
  const p = structuredClone(sitCorner), a = sitFrontTuck, b = sitCorner;
  p.x = lerp(a.x, b.x, u);
  p.angles.head = lerp(a.angles.head, b.angles.head, u);
  p.shifts.head = [lerp(a.shifts.head[0], b.shifts.head[0], u), lerp(a.shifts.head[1], b.shifts.head[1], u)];
  p.front.corner.out = u;
  return p;
}

// sit_to_corner (3,6 sn, yavaş): yandan oturuşta kafa izleyiciye döner (0–0,8), bekler; 1,0'da önden toplu
// oturuşa geçer (kesme: kafa ~4 px kayar, gövde döner); 1,3–3,4 arka bacaklar kayarak öne uzanır, gövde kenara
// yaslanır; 3,4–3,6 Buda oturuşunda bekler. İlk kare sit_idle'ın ilk karesi, son kare sit_corner'ın ilk karesi.
const CORNER_T = 3.6;
let SIT0 = null;
const sit0 = () => (SIT0 ??= sideAnims.sit_idle().frames[0].pose);
function sitToCornerPose(t) {
  if (t < 1.0) {
    const p = structuredClone(sit0());
    const v = easeInOut(Math.min(1, t / 0.8));
    if (v > 0) p.face = { ...p.face, view: v };
    return p;
  }
  if (t < 1.3) return cornerMorph(0);
  return cornerMorph(easeInOutSoft(Math.min(1, (t - 1.3) / 2.1)));
}
// corner_to_sit: tersi (aynı yavaşlıkta)
const cornerToSitPose = (t) => sitToCornerPose(CORNER_T - t);


// ---------------------------------------------------------------------------------------------
// G5 (2. tur): yandan loaf ↔ önden loaf. 1. tur (yatarken gövde sıkışıp dönüyordu) REDDEDİLDİ; kullanıcı: "kalksın,
// sonra önüne dönüp yatsın". Önden ayakta poz yok → kalkış OTURARAK: onaylı parçalar art arda:
//   loaf_to_sit (yandan, 2,4 sn) → sit_to_corner'ın ilk 1,3 sn'si (kafa izleyiciye döner, önden toplu oturuşa kesme)
//   → YENİ çökme (2,0 sn): önden toplu oturuştan önden yatışa (corner.sink 0 → 1: boy kısalır, kafa 22 px iner, gövde
//   eksenine kayar) → önden loaf'a kesme, kafa 1 px yerleşir.
// front_to_loaf tam tersi sırayla (kalkış → yana dönüş → sit_to_loaf). Uçlar loaf_idle / loaf_front ilk kareleri.
const LF_SIT = LOAF_T, LF_TURN = LF_SIT + 1.3, LF_SINK = 2.0, LF_CUT = LF_TURN + LF_SINK;
const LFRONT_T = LF_CUT + 0.7;
function sinkPose(u) { // u 0 = sitFrontTuck (önden toplu oturuş), u 1 = loafFront'a kesmeden önceki son çökme
  const p = structuredClone(sitFrontTuck), a = sitFrontTuck, b = loafFront;
  if (u <= 0) return p;
  p.x = lerp(a.x, b.x, u);
  p.shifts.head = [lerp(a.shifts.head[0], b.shifts.head[0], u), lerp(a.shifts.head[1], b.shifts.head[1], u)];
  p.front.corner.sink = u;
  return p;
}
const settlePose = (s) => (s > 0 ? frontPose(loafFront, { nod: Math.sin((Math.PI / 2) * s) }) : loafFrontPose(0));
function loafToFrontPose(t) {
  if (t < LF_SIT) return loafToSitPose(t);
  if (t < LF_TURN) return sitToCornerPose(t - LF_SIT);
  if (t < LF_CUT) return sinkPose(easeInOutSoft(clamp01((t - LF_TURN) / LF_SINK)));
  return settlePose(clamp01((t - LF_CUT) / 0.25) * (1 - clamp01((t - LF_CUT - 0.3) / 0.35)));
}
// tersi: yerleşme (kafa 1 px kalkar) → doğrulma (sink 1 → 0) → yana dönüş (önden toplu oturuştan yandan oturuşa kesme,
// kafa yana döner) → sit_to_loaf
function frontToLoafPose(t) {
  const r = LFRONT_T - t; // loaf_to_front zamanında karşılığı
  if (r >= LF_TURN) return loafToFrontPose(r);
  if (t < LFRONT_T - LF_SIT) return sitToCornerPose(r - LF_SIT);
  return sitToLoafPose(t - (LFRONT_T - LF_SIT));
}

export const anims = {
  loaf_front: () => procFrames({ name: "loaf_front", view: "front", loop: true, duration: 12, fps: 8, fn: loafFrontPose }),
  front_blink: () => procFrames({ name: "front_blink", view: "front", loop: false, duration: 0.6, fps: 12, fn: frontBlinkPose }),
  front_slow_blink: () => procFrames({ name: "front_slow_blink", view: "front", loop: false, duration: 2.8, fps: 10, fn: frontSlowBlinkPose }),
  sleep_front: () => procFrames({ name: "sleep_front", view: "front", loop: true, duration: SLEEP_PERIOD * 3, fps: 8, fn: sleepFrontPose }),
  front_to_sleep_front: () => procFrames({ name: "front_to_sleep_front", view: "front", loop: false, duration: 3.4, fps: 10, fn: toSleepPose }),
  sleep_front_to_front: () => procFrames({ name: "sleep_front_to_front", view: "front", loop: false, duration: 3.6, fps: 10, fn: wakePose }),
  knead: () => procFrames({ name: "knead", view: "front", loop: false, duration: 8.0, fps: 10, fn: kneadPose }),
  knead_loop: () => procFrames({ name: "knead_loop", view: "front", loop: true, duration: KNEAD_LOOP, fps: 10, fn: kneadLoopPose }),
  front_to_knead: () => procFrames({ name: "front_to_knead", view: "front", loop: false, duration: 0.6, fps: 10, fn: toKneadPose }),
  knead_to_front: () => procFrames({ name: "knead_to_front", view: "front", loop: false, duration: 0.6, fps: 10, fn: kneadToFrontPose }),
  sit_corner: () => procFrames({ name: "sit_corner", view: "front", loop: true, duration: 12, fps: 8, fn: sitCornerPose }),
  sit_to_corner: () => procFrames({ name: "sit_to_corner", view: "front", loop: false, duration: CORNER_T, fps: 10, fn: sitToCornerPose }),
  corner_to_sit: () => procFrames({ name: "corner_to_sit", view: "front", loop: false, duration: CORNER_T, fps: 10, fn: cornerToSitPose }),
  loaf_to_front: () => procFrames({ name: "loaf_to_front", view: "front", loop: false, duration: LFRONT_T, fps: 10, fn: loafToFrontPose }),
  front_to_loaf: () => procFrames({ name: "front_to_loaf", view: "front", loop: false, duration: LFRONT_T, fps: 10, fn: frontToLoafPose }),
};
