import { test } from "node:test";
import assert from "node:assert/strict";
import { buildSheet, composeSheet, encodePNG } from "../js/export.js";

function frame(w, h, fill) {
  const d = new Uint8ClampedArray(w * h * 4);
  for (let i = 0; i < d.length; i += 4) { d[i] = fill; d[i + 1] = fill; d[i + 2] = fill; d[i + 3] = 255; }
  return { width: w, height: h, data: d };
}

const meta = {
  name: "test_tail", view: "side", loop: true,
  frames: [{ ms: 80, ax: 56, ay: 108, dx: 0 }, { ms: 80, ax: 56, ay: 108, dx: 0 }, { ms: 80, ax: 56, ay: 108, dx: 0 }],
};

test("sheet_width_matches_frames", async () => {
  const frames = [frame(112, 112, 10), frame(112, 112, 20), frame(112, 112, 30)];
  const { png, json, sheet } = await buildSheet(frames, meta);
  assert.equal(sheet.width, 112 * 3);
  assert.equal(sheet.height, 112);
  // Kareler soldan sağa sırayla.
  assert.equal(sheet.data[0], 10);
  assert.equal(sheet.data[112 * 4], 20);
  assert.equal(sheet.data[224 * 4], 30);
  // JSON sözleşme alanları.
  assert.equal(json.name, "test_tail");
  assert.equal(json.frame_w, 112); assert.equal(json.frame_h, 112);
  assert.equal(json.frames.length, 3);
  // PNG başlığı (IHDR) doğru genişlik/yükseklik.
  const bytes = new Uint8Array(await png.arrayBuffer());
  assert.deepEqual([...bytes.slice(0, 8)], [137, 80, 78, 71, 13, 10, 26, 10]);
  const dv = new DataView(bytes.buffer);
  assert.equal(dv.getUint32(16), 336); assert.equal(dv.getUint32(20), 112);
});

test("contract_rules_enforced", async () => {
  const f = [frame(112, 112, 1)];
  await assert.rejects(buildSheet(f, { ...meta, name: "Bad-Name", frames: [meta.frames[0]] }));
  await assert.rejects(buildSheet(f, { ...meta, frames: [{ ms: 5, ax: 0, ay: 0, dx: 0 }] }));
  await assert.rejects(buildSheet(f, { ...meta, frames: [{ ms: 80, ax: 112, ay: 0, dx: 0 }] }));
  await assert.rejects(buildSheet(f, { ...meta, frames: [{ ms: 80, ax: 1, ay: 1, dx: 0.5 }] }));
  await assert.rejects(buildSheet(f, meta)); // kare sayısı ≠ meta kare sayısı
  const half = frame(112, 112, 1); half.data[3] = 128;
  await assert.rejects(buildSheet([half], { ...meta, frames: [meta.frames[0]] })); // yarı saydam
});

test("composeSheet_rejects_mixed_sizes", () => {
  assert.throws(() => composeSheet([frame(112, 112, 0), frame(100, 112, 0)]));
});

test("encodePNG_roundtrip_header", async () => {
  const png = await encodePNG(frame(3, 2, 7));
  const b = new Uint8Array(await png.arrayBuffer());
  assert.equal(String.fromCharCode(...b.slice(12, 16)), "IHDR");
});
