import { test } from "node:test";
import assert from "node:assert/strict";
import { createRig, worldTransforms } from "../js/rig.js";
import { apply } from "../js/geom.js";

const close = (a, b, eps = 1e-9) => assert.ok(Math.abs(a - b) < eps, `${a} != ${b}`);

const bones = [
  { name: "root", parent: null, x: 0, y: 0, len: 10, angle: 0 },
  { name: "child", parent: "root", x: 10, y: 0, len: 5, angle: 0 },
];

test("child_follows_parent", () => {
  const rig = createRig(bones);
  const rest = worldTransforms(rig, { x: 0, y: 0, angles: {} });
  close(apply(rest.get("child"), [0, 0])[0], 10);
  // Ebeveyn 90° dönünce çocuğun eklem noktası (10,0) → (0,10).
  const w = worldTransforms(rig, { x: 0, y: 0, angles: { root: 90 } });
  const [x, y] = apply(w.get("child"), [0, 0]);
  close(x, 0); close(y, 10);
  // Çocuğun ucu da birlikte döner: (0, 15).
  const [tx, ty] = apply(w.get("child"), [5, 0]);
  close(tx, 0); close(ty, 15);
});

test("root_position_moves_everything", () => {
  const rig = createRig(bones);
  const w = worldTransforms(rig, { x: 3, y: 4, angles: {} });
  const [x, y] = apply(w.get("child"), [0, 0]);
  close(x, 13); close(y, 4);
});

test("unknown_parent_rejected", () => {
  assert.throws(() => createRig([{ name: "a", parent: "nope", x: 0, y: 0, len: 1, angle: 0 }]));
});

test("abs_rotation_ignores_parent", () => {
  const rig = createRig([
    { name: "root", parent: null, x: 0, y: 0, len: 10, angle: 0 },
    { name: "head", parent: "root", x: 10, y: 0, len: 4, angle: 0, absRot: true },
  ]);
  const w = worldTransforms(rig, { x: 0, y: 0, angles: { root: 90 } });
  // Konum ebeveynle döner (0,10) ama yön dönmez: ucu (4,10).
  const [x, y] = apply(w.get("head"), [4, 0]);
  close(x, 4); close(y, 10);
});
