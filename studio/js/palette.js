// Afrodit paleti (mavi nokta / blue point Scottish Fold).
// Kullanıcı geri bildirimiyle değişir. Çizim kodu renkleri buradan adla alır (C.cream2 gibi);
// piksele indirme aşaması da yalnızca bu listedeki renkleri kullanır.

const hex = (h) => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];

export const C = {
  // krem gövde: açıktan koyuya
  cream0: "#FBF6EE",
  cream1: "#F1E8DB",
  cream2: "#E3D7C6",
  cream3: "#CFC0AC",
  cream4: "#B3A291",
  // krem → mavi geçiş (colorpoint)
  mist1: "#D3CCC9",
  mist2: "#B9B4B8",
  // mavi-gri nokta tonları
  blue1: "#A5A6B4",
  blue2: "#8A8C9E",
  blue3: "#717489",
  blue4: "#5A5D72",
  blue5: "#45485B",
  // göz (bakır / amber)
  eye0: "#F2C46E",
  eye1: "#D99A42",
  eye2: "#A9692E",
  pupil: "#1C1820",
  shine: "#FFFFFF",
  // burun derisi (mavi-gri), ağız içi, dil, pati yastığı
  nose: "#6F6878",
  mouth: "#7A3A4A",
  tongue: "#E59AA3",
  tongue2: "#C87482",
  pad: "#9E8B98",
  // dış çizgi: sıcak (krem kenarlar) ve soğuk (mavi kenarlar)
  lineWarm: "#3B3236",
  lineCool: "#2C2E3E",
};

const FILL_NAMES = Object.keys(C).filter((k) => !k.startsWith("line"));

export const PALETTE = {
  colors: FILL_NAMES.map((k) => hex(C[k])),
  outline: [hex(C.lineWarm), hex(C.lineCool)],
};

export const rgb = (name) => hex(C[name]);
