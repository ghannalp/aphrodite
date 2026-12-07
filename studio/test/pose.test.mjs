import { test } from "node:test";
import assert from "node:assert/strict";
import { lerpPose, sampleAnimation, easeInOut } from "../js/pose.js";

const close = (a, b, eps = 1e-6) => assert.ok(Math.abs(a - b) < eps, `${a} != ${b}`);

const a = { x: 0, y: 10, angles: { head: 0, tail: -20 }, face: { eyeOpen: 1 } };
const b = { x: 8, y: 2, angles: { head: 30, tail: 40 }, face: { eyeOpen: 0 } };

test("lerp_endpoints", () => {
  assert.deepEqual(lerpPose(a, b, 0, easeInOut), a);
  assert.deepEqual(lerpPose(a, b, 1, easeInOut), b);
  // Yavaş başla / yavaş bitir: eğri 0'da ve 1'de eğimi sıfır.
  const h = 1e-4;
  assert.ok(easeInOut(h) / h < 0.01, "başlangıç eğimi sıfır değil");
  assert.ok((1 - easeInOut(1 - h)) / h < 0.01, "bitiş eğimi sıfır değil");
  close(easeInOut(0.5), 0.5);
});

test("lerp_missing_angle_counts_as_zero", () => {
  const p = lerpPose({ x: 0, y: 0, angles: {} }, { x: 0, y: 0, angles: { ear: 10 } }, 0.5, (t) => t);
  close(p.angles.ear, 5);
});

test("sample_animation_hits_keys", () => {
  const keys = [{ t: 0, pose: a }, { t: 1, pose: b }, { t: 2, pose: a }];
  assert.deepEqual(sampleAnimation(keys, 0), a);
  assert.deepEqual(sampleAnimation(keys, 1), b);
  assert.deepEqual(sampleAnimation(keys, 2), a);
  close(sampleAnimation(keys, 0.5).x, 4);
});
