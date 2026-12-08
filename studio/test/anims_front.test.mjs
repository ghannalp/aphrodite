import { test } from "node:test";
import assert from "node:assert/strict";
import { anims } from "../js/cat/anims_front.js";
import { loafFront } from "../js/cat/model_front.js";

test("front_idle_loop_starts_at_base_pose_and_is_calm", () => {
  const def = anims.loaf_front();
  assert.ok(def.loop);
  assert.equal(def.view, "front");
  assert.deepEqual(def.frames[0].pose, loafFront, "döngünün ilk karesi temel poz olmalı");
  const total = def.frames.reduce((s, f) => s + f.ms, 0);
  assert.ok(total >= 8000, "döngü en az 8 sn");
  for (const f of def.frames) assert.ok(f.pose.breath >= 0 && f.pose.breath <= 1);
  // gözler zamanın büyük kısmında açık (sakin, izler)
  const open = def.frames.filter((f) => f.pose.face.eyeOpen > 0.66).length;
  assert.ok(open / def.frames.length > 0.9);
});

test("front_micros_start_and_end_at_idle_first_frame", () => {
  const base = anims.loaf_front().frames[0].pose;
  for (const name of ["front_blink", "front_slow_blink"]) {
    const def = anims[name]();
    assert.equal(def.loop, false, name);
    assert.deepEqual(def.frames[0].pose, base, `${name}: ilk kare`);
    assert.deepEqual(def.frames[def.frames.length - 1].pose, base, `${name}: son kare`);
    assert.ok(def.frames.some((f) => f.pose.face.eyeOpen <= 0.25), `${name}: gözler bir an tam kapanmalı`);
  }
});

test("front_poses_stay_symmetric", () => {
  // aynalı pozda tek yanlı fark (kafa açısı, tek kulak) görünmez → hiç kullanılmamalı
  for (const [name, make] of Object.entries(anims))
    for (const f of make().frames) {
      assert.equal(f.pose.angles.head, 0, name);
      assert.equal(f.pose.angles.earN, f.pose.angles.earF, name);
      assert.equal(f.pose.shifts.head[0], 0, name);
    }
});
