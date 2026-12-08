// Önden (izleyiciye dönük) animasyonlar — eki-2. Temel poz model_front.js'te (loaf_front, kullanıcı onaylı b6f5719).
// Kurallar (yandan grupla aynı): boşta döngü sakin ve ilk karesi temel poz; mikrolar boşta döngünün ilk karesiyle
// başlar ve biter. Önden poz SİMETRİK (pose.front.mirror: sol yarı sağa aynalanır) → tek yanlı hareket (tek kulak,
// kafa eğme) bu pozda görünmez; hareketler simetrik tutulur (nefes, göz, kafa hafif aşağı/yukarı).
// Zemin noktası yandan animasyonlarla ortak (GROUND_POINT): yandan ↔ önden geçişlerde pencere kaymaz.
import { procFrames } from "../anim.js";
import { easeInOut, easeInOutSoft, lerpPose, linear } from "../pose.js";
import { loafFront, sleepFront } from "./model_front.js";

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
  if (breath) {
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

export const anims = {
  loaf_front: () => procFrames({ name: "loaf_front", view: "front", loop: true, duration: 12, fps: 8, fn: loafFrontPose }),
  front_blink: () => procFrames({ name: "front_blink", view: "front", loop: false, duration: 0.6, fps: 12, fn: frontBlinkPose }),
  front_slow_blink: () => procFrames({ name: "front_slow_blink", view: "front", loop: false, duration: 2.8, fps: 10, fn: frontSlowBlinkPose }),
  sleep_front: () => procFrames({ name: "sleep_front", view: "front", loop: true, duration: SLEEP_PERIOD * 3, fps: 8, fn: sleepFrontPose }),
  front_to_sleep_front: () => procFrames({ name: "front_to_sleep_front", view: "front", loop: false, duration: 3.4, fps: 10, fn: toSleepPose }),
  sleep_front_to_front: () => procFrames({ name: "sleep_front_to_front", view: "front", loop: false, duration: 3.6, fps: 10, fn: wakePose }),
};
