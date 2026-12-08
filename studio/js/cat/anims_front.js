// Önden (izleyiciye dönük) animasyonlar — eki-2. Temel poz model_front.js'te (loaf_front, kullanıcı onaylı b6f5719).
// Kurallar (yandan grupla aynı): boşta döngü sakin ve ilk karesi temel poz; mikrolar boşta döngünün ilk karesiyle
// başlar ve biter. Önden poz SİMETRİK (pose.front.mirror: sol yarı sağa aynalanır) → tek yanlı hareket (tek kulak,
// kafa eğme) bu pozda görünmez; hareketler simetrik tutulur (nefes, göz, kafa hafif aşağı/yukarı).
// Zemin noktası yandan animasyonlarla ortak (GROUND_POINT): yandan ↔ önden geçişlerde pencere kaymaz.
import { procFrames } from "../anim.js";
import { easeInOut } from "../pose.js";
import { loafFront } from "./model_front.js";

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
function frontPose(base, { breath = 0, close = 0, nod = 0 } = {}) {
  const p = structuredClone(base);
  if (breath) {
    p.breath = breath;
    // nefeste göğüs kalkar, kafa onunla ~0,5 px yükselir (1:1'de 4 sn'de bir 1 px)
    p.shifts.head = [p.shifts.head[0], p.shifts.head[1] - 0.55 * breath];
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

export const anims = {
  loaf_front: () => procFrames({ name: "loaf_front", view: "front", loop: true, duration: 12, fps: 8, fn: loafFrontPose }),
  front_blink: () => procFrames({ name: "front_blink", view: "front", loop: false, duration: 0.6, fps: 12, fn: frontBlinkPose }),
  front_slow_blink: () => procFrames({ name: "front_slow_blink", view: "front", loop: false, duration: 2.8, fps: 10, fn: frontSlowBlinkPose }),
};
