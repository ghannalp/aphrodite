// Animasyonu şerit PNG + sözleşme JSON'una çevirir (docs/sprite-format.md, sürüm 1).
// PNG kodlayıcı saf JS'tir (tuvalin renk yönetimi/ön-çarpım sorunları olmasın, Node testlerinde de çalışsın).

export const FRAME_W = 112;
export const FRAME_H = 112;

/** Kareleri soldan sağa tek sıraya dizer. */
export function composeSheet(frames) {
  if (!frames.length) throw new Error("kare yok");
  const fw = frames[0].width, fh = frames[0].height;
  for (const f of frames) if (f.width !== fw || f.height !== fh) throw new Error("kare boyutları farklı");
  const W = fw * frames.length;
  const data = new Uint8ClampedArray(W * fh * 4);
  frames.forEach((f, k) => {
    for (let y = 0; y < fh; y++) data.set(f.data.subarray(y * fw * 4, (y + 1) * fw * 4), (y * W + k * fw) * 4);
  });
  return { width: W, height: fh, data };
}

const isInt = (v) => Number.isInteger(v);

export function validateMeta(meta, nFrames, fw, fh) {
  const err = (m) => { throw new Error(`${meta?.name}: ${m}`); };
  if (!/^[a-z0-9_]+$/.test(meta.name || "")) err("ad yalnızca a-z 0-9 _ olabilir");
  if (!["side", "front"].includes(meta.view)) err("view side/front olmalı");
  if (typeof meta.loop !== "boolean") err("loop true/false olmalı");
  if (!Array.isArray(meta.frames) || meta.frames.length !== nFrames) err(`kare sayısı ${nFrames}, meta ${meta.frames?.length}`);
  for (const f of meta.frames) {
    if (!isInt(f.ms) || f.ms < 20 || f.ms > 2000) err(`ms 20–2000 tam sayı olmalı: ${f.ms}`);
    if (!isInt(f.ax) || f.ax < 0 || f.ax >= fw) err(`ax aralık dışı: ${f.ax}`);
    if (!isInt(f.ay) || f.ay < 0 || f.ay >= fh) err(`ay aralık dışı: ${f.ay}`);
    if (!isInt(f.dx)) err(`dx tam sayı olmalı: ${f.dx}`);
  }
}

export async function buildSheet(frames, meta) {
  if (!frames.length) throw new Error("kare yok");
  const fw = frames[0].width, fh = frames[0].height;
  validateMeta(meta, frames.length, fw, fh);
  const sheet = composeSheet(frames);
  let any = false;
  for (let i = 3; i < sheet.data.length; i += 4) {
    const a = sheet.data[i];
    if (a !== 0 && a !== 255) throw new Error(`${meta.name}: yarı saydam piksel`);
    if (a) any = true;
  }
  if (!any) throw new Error(`${meta.name}: tamamen boş`);
  const json = {
    name: meta.name,
    view: meta.view,
    frame_w: fw,
    frame_h: fh,
    loop: meta.loop,
    frames: meta.frames.map(({ ms, ax, ay, dx }) => ({ ms, ax, ay, dx })),
    ...(meta.track ? { track: meta.track } : {}),
    ...(meta.nape ? { nape: meta.nape } : {}),
    ...(meta.lean ? { lean: meta.lean } : {}),
  };
  const png = await encodePNG(sheet);
  return { png, json, sheet };
}

// ---- PNG ----

const CRC_TABLE = (() => {
  const t = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    t[n] = c >>> 0;
  }
  return t;
})();

function crc32(bytes) {
  let c = 0xffffffff;
  for (let i = 0; i < bytes.length; i++) c = CRC_TABLE[(c ^ bytes[i]) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}

function chunk(type, data) {
  const out = new Uint8Array(12 + data.length);
  const dv = new DataView(out.buffer);
  dv.setUint32(0, data.length);
  for (let i = 0; i < 4; i++) out[4 + i] = type.charCodeAt(i);
  out.set(data, 8);
  dv.setUint32(8 + data.length, crc32(out.subarray(4, 8 + data.length)));
  return out;
}

async function zlib(bytes) {
  const cs = new CompressionStream("deflate");
  const stream = new Blob([bytes]).stream().pipeThrough(cs);
  return new Uint8Array(await new Response(stream).arrayBuffer());
}

/** RGBA görüntü → PNG Blob (8 bit, renk tipi 6, filtre yok). */
export async function encodePNG(img) {
  const { width: w, height: h, data } = img;
  const raw = new Uint8Array((w * 4 + 1) * h);
  for (let y = 0; y < h; y++) {
    raw[y * (w * 4 + 1)] = 0;
    raw.set(data.subarray(y * w * 4, (y + 1) * w * 4), y * (w * 4 + 1) + 1);
  }
  const ihdr = new Uint8Array(13);
  const dv = new DataView(ihdr.buffer);
  dv.setUint32(0, w); dv.setUint32(4, h);
  ihdr[8] = 8; ihdr[9] = 6; ihdr[10] = 0; ihdr[11] = 0; ihdr[12] = 0;
  const sig = new Uint8Array([137, 80, 78, 71, 13, 10, 26, 10]);
  const parts = [sig, chunk("IHDR", ihdr), chunk("IDAT", await zlib(raw)), chunk("IEND", new Uint8Array(0))];
  return new Blob(parts, { type: "image/png" });
}
