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

// Ayakta: tam yan profil (bacak/duruş referansı: yandan duran kedi; renk/yüz Afrodit'in).
// Gövde uzun ve yatay, sırt düz; ön bacaklar omzun altında dik sütun; arka bacak sağrının altında,
// topuk yukarıda ve yumuşak, topuktan aşağısı neredeyse dik; bacak boyu ≈ gövde derinliği; aralarında geniş boşluk.
// Kuyruk kökten dik, ucu hafif öne kıvrık (afrodit-ayakta.jpg).
// legX: bu pozda bacak uzunluğuna eklenen pay (f ön, h arka, m arka taban); thigh: uyluk iriliği.
export const stand = {
  x: 30, y: 66, rot: 0,
  angles: { spine: -1, chest: 1, neck: 10, head: 0, tail0: -96, tail1: 2, tail2: 2, tail3: 5, tail4: 12, tail5: 20, earN: 0, earF: 0 },
  shifts: { chest: [12, 0], hip_n: [-12, 3], hip_f: [-10, 2] },
  legs: {
    fn: { paw: [71, G], state: "stand" },
    ff: { paw: [65, G - 1], state: "stand" },
    hn: { paw: [10, G], hock: 8, state: "stand" },
    hf: { paw: [17, G - 1], hock: 8, state: "stand" },
  },
  legX: { f: 5.9, h: 4, m: 4.5 },
  thigh: 1.15,
  legW: 1.3,
  face: { eyeOpen: 1, mouth: 0, tongue: 0 },
  breath: 0, body: { fat: -3, tuck: 1 }, tailFront: false,
};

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

export const POSES = { ayakta: stand, oturma: sit, loaf, uyku: sleep };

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
