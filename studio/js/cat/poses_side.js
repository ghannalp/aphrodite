// Temel pozlar (yandan, sağa bakar). Birim: kare pikseli; zemin y = 109.
// x, y   : kalça ekleminin konumu
// angles : spine (omurga eğimi), chest (göğüs düzeltmesi), neck, head (mutlak), tail0 (mutlak) + tail1..5 (kıvrım),
//          earN / earF (kulak kıpırtısı)
// legs   : fn/ff (ön yakın/uzak), hn/hf (arka yakın/uzak): paw = patinin yere değdiği nokta, hock = topuk açısı,
//          state = pati durumu, pawAng = pati eğimi
// face   : eyeOpen 0..1, mouth 0..1, tongue 0..1 · breath 0..1 · body.fat (loaf'ta göbek yayılması)
// tailFront: kuyruk bacakların önünde mi (oturuşta/loaf'ta patilerin önüne dolanır)
import { GROUND } from "./rig_side.js";

const G = GROUND - 0.5; // patiler zemine tam bassın

// Ayakta (A): gerçekçi rahat duruş — ön bacaklar omzun altında dik, arka bacakta "Z" (diz önde, topuk geride),
// sırt düz, karın hafif sarkık, kafa omuz hizasının biraz üstünde, kuyruk aşağı sarkıp ucu hafif kıvrık.
// legX: bu pozda bacak uzunluğuna eklenen pay (f ön, h arka, m arka taban).
export const standA = {
  x: 42, y: 74, rot: 0,
  angles: { spine: -2, chest: 2, neck: -4, head: 0, tail0: 128, tail1: -8, tail2: -10, tail3: -4, tail4: 30, tail5: 36, earN: 0, earF: 0 },
  legs: {
    fn: { paw: [70, G], state: "stand" },
    ff: { paw: [63, G - 1], state: "stand" },
    hn: { paw: [45, G], hock: 32, state: "stand" },
    hf: { paw: [51, G - 1], hock: 32, state: "stand" },
  },
  legX: { f: 2, h: 1.5, m: 1.5 },
  face: { eyeOpen: 1, mouth: 0, tongue: 0 },
  breath: 0, body: { fat: 0.6, tuck: 3 }, tailFront: false,
};
// B: A + kafa hafif aşağı eğik, merakla bakan
export const standB = { ...structuredClone(standA), angles: { ...standA.angles, neck: 12, head: 14 } };
// C: A + kuyruk yatay, "yürümeye hazır"
export const standC = {
  ...structuredClone(standA),
  x: 49,
  legs: {
    fn: { paw: [77, G], state: "stand" }, ff: { paw: [70, G - 1], state: "stand" },
    hn: { paw: [52, G], hock: 32, state: "stand" }, hf: { paw: [58, G - 1], hock: 32, state: "stand" },
  },
  angles: { ...standA.angles, tail0: 160, tail1: 4, tail2: 6, tail3: 4, tail4: 8, tail5: 10 },
};
export const stand = standA;

export const sit = {
  x: 42, y: 95, rot: 0,
  angles: { hips: -25, spine: -25, chest: 40, neck: 8, head: 0, tail0: 4, tail1: 0, tail2: 0, tail3: -4, tail4: -16, tail5: -22, earN: 0, earF: 0 },
  legs: {
    fn: { paw: [64, G], state: "sit" },
    ff: { paw: [59, G - 1], state: "sit" },
    hn: { paw: [55, G], hock: 84, state: "sit" },
    hf: { paw: [58, G - 1], hock: 84, state: "sit" },
  },
  face: { eyeOpen: 1, mouth: 0, tongue: 0 },
  breath: 0, body: { fat: 0 }, tailFront: true, shifts: { tail0: [0, 8], shoulder_n: [0, 6], shoulder_f: [0, 5] },
};

export const loaf = {
  x: 40, y: 95, rot: 0,
  angles: { hips: 6, spine: -10, chest: 4, neck: 25, head: 0, tail0: 95, tail1: -30, tail2: -55, tail3: -10, tail4: -8, tail5: -14, earN: 0, earF: 0 },
  legs: {
    fn: { paw: [74, G], state: "curl" },
    ff: { paw: [70, G - 1], state: "curl" },
    hn: { paw: [50, G], hock: 86, state: "sit" },
    hf: { paw: [54, G - 1], hock: 86, state: "sit" },
  },
  face: { eyeOpen: 1, mouth: 0, tongue: 0 },
  breath: 0, body: { fat: 2 }, tailFront: true, shifts: { tail0: [1, 7] },
};

export const sleep = {
  ...structuredClone(loaf),
  legs: { ...structuredClone(loaf.legs), fn: { paw: [86, G], state: "curl", pawAng: 10 }, ff: { paw: [80, G - 1], state: "curl" } },
  angles: { ...loaf.angles, neck: 45, head: 14, earN: 4, earF: 4 },
  face: { eyeOpen: 0, mouth: 0, tongue: 0 },
  y: 97,
};

export const POSES = { ayakta: stand, "ayakta-B": standB, "ayakta-C": standC, oturma: sit, loaf, uyku: sleep };

// İnceleme için yüz ve pati durumları (oturma pozundan türetilir).
const withFace = (face) => ({ ...structuredClone(sit), face: { ...sit.face, ...face } });
const lift = structuredClone(sit);
lift.legs.fn = { paw: [76, 88], state: "lift", pawAng: -70 };
lift.angles.neck = 14;
const curl = structuredClone(loaf);

export const REVIEW = {
  "yuz-acik": withFace({ eyeOpen: 1 }),
  "yuz-yarim": withFace({ eyeOpen: 0.5 }),
  "yuz-kapali": withFace({ eyeOpen: 0 }),
  "yuz-esneme": { ...withFace({ eyeOpen: 0.4, mouth: 1 }), angles: { ...sit.angles, head: -14 } },
  "yuz-dil": withFace({ eyeOpen: 0.5, tongue: 1 }),
  "pati-kalkik": lift,
  "pati-kivrik-loaf": curl,
};
