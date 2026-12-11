import { test } from "node:test";
import assert from "node:assert/strict";
import { anims } from "../js/cat/anims_front.js";
import { loafFront, sleepFront, sitCorner } from "../js/cat/model_front.js";
import { anims as sideAnims } from "../js/cat/anims_side.js";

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
      if (!f.pose.front?.mirror) continue; // köşe oturuşu tek yanlı (aynasız), yandan kareler ayrı model
      assert.equal(f.pose.angles.head, 0, name);
      assert.equal(f.pose.angles.earN, f.pose.angles.earF, name);
      assert.equal(f.pose.shifts.head[0], 0, name);
    }
});


test("sleep_front_loop_starts_at_sleep_pose_eyes_closed", () => {
  const def = anims.sleep_front();
  assert.ok(def.loop);
  assert.equal(def.view, "front");
  assert.deepEqual(def.frames[0].pose, sleepFront, "uyku döngüsünün ilk karesi uyku pozu olmalı");
  const total = def.frames.reduce((s, f) => s + f.ms, 0);
  assert.ok(total >= 8000, "döngü en az 8 sn");
  for (const f of def.frames) assert.ok(f.pose.face.eyeOpen <= 0.25, "uykuda gözler hep kapalı");
  // nefes belirgin: döngüde tam iner-kalkar
  const br = def.frames.map((f) => f.pose.breath || 0);
  assert.ok(Math.max(...br) > 0.9 && Math.min(...br) === 0);
});

test("front_sleep_transitions_connect_loops", () => {
  const loaf0 = anims.loaf_front().frames[0].pose;
  const sleep0 = anims.sleep_front().frames[0].pose;
  for (const [name, a, b] of [["front_to_sleep_front", loaf0, sleep0], ["sleep_front_to_front", sleep0, loaf0]]) {
    const def = anims[name]();
    assert.equal(def.loop, false, name);
    assert.deepEqual(def.frames[0].pose, a, `${name}: ilk kare`);
    assert.deepEqual(def.frames[def.frames.length - 1].pose, b, `${name}: son kare`);
    // kafa tek yönde iner/kalkar (geri sıçrama yok)
    const hy = def.frames.map((f) => f.pose.shifts.head[1]);
    const dir = Math.sign(hy[hy.length - 1] - hy[0]);
    for (let i = 1; i < hy.length; i++) assert.ok(dir * (hy[i] - hy[i - 1]) >= -1e-9, `${name}: kafa monoton`);
  }
});

test("knead_micro_and_transitions_connect_and_alternate", () => {
  const loaf0 = anims.loaf_front().frames[0].pose;
  const loop = anims.knead_loop();
  assert.ok(loop.loop);
  const k0 = loop.frames[0].pose;
  assert.equal(k0.face.eyeOpen, 0.5, "yoğururken gözler yarı kapalı");
  for (const [name, a, b] of [["knead", loaf0, loaf0], ["front_to_knead", loaf0, k0], ["knead_to_front", k0, loaf0]]) {
    const def = anims[name]();
    assert.equal(def.loop, false, name);
    assert.deepEqual(def.frames[0].pose, a, `${name}: ilk kare`);
    assert.deepEqual(def.frames[def.frames.length - 1].pose, b, `${name}: son kare`);
  }
  // knead: patiler SIRAYLA kalkar (aynı anda ikisi havada değil), her biri 2 kez; kalkış ≤ 3 px; kafa kıpırdamaz
  for (const name of ["knead", "knead_loop"]) {
    const fr = anims[name]().frames.map((f) => f.pose);
    let ups = [0, 0], prev = [0, 0];
    for (const p of fr) {
      const l = p.front.paws.map((q) => q.lift || 0);
      assert.ok(!(l[0] > 0.3 && l[1] > 0.3), `${name}: iki pati aynı anda havada`);
      l.forEach((v, i) => { assert.ok(v <= 3.01); if (v > 1 && prev[i] <= 1) ups[i]++; });
      prev = l;
      assert.ok(Math.abs(p.shifts.head[1] - loaf0.shifts.head[1]) <= 0.6, `${name}: kafa sabit (yalnız nefes)`);
    }
    assert.deepEqual(ups, name === "knead" ? [2, 2] : [1, 1], `${name}: vuruş sayısı`);
  }
});

test("sit_corner_loop_and_transitions_connect_to_side_sit", () => {
  const loop = anims.sit_corner();
  assert.ok(loop.loop);
  assert.deepEqual(loop.frames[0].pose, sitCorner, "döngünün ilk karesi köşe oturuşu");
  assert.equal(loop.frames[0].pose.front.mirror, false, "köşe oturuşu aynasız");
  const total = loop.frames.reduce((s, f) => s + f.ms, 0);
  assert.ok(total >= 8000, "döngü en az 8 sn");
  const open = loop.frames.filter((f) => f.pose.face.eyeOpen > 0.66).length;
  assert.ok(open / loop.frames.length > 0.9, "sakin: gözler çoğunlukla açık");
  const sit0 = sideAnims.sit_idle().frames[0].pose;
  for (const [name, a, b] of [["sit_to_corner", sit0, sitCorner], ["corner_to_sit", sitCorner, sit0]]) {
    const def = anims[name]();
    assert.equal(def.loop, false, name);
    assert.deepEqual(def.frames[0].pose, a, `${name}: ilk kare`);
    assert.deepEqual(def.frames[def.frames.length - 1].pose, b, `${name}: son kare`);
    const ms = def.frames.reduce((s, f) => s + f.ms, 0);
    assert.ok(ms >= 3000, `${name}: yavaş (≥ 3 sn)`);
    // yandan kareler bir blok, önden kareler bir blok (tek kesme); Buda açılımı tek yönde
    const kinds = def.frames.map((f) => (f.pose.front ? "F" : "S")).join("");
    assert.match(kinds, name === "sit_to_corner" ? /^S+F+$/ : /^F+S+$/, `${name}: tek kesme`);
    const outs = def.frames.filter((f) => f.pose.front).map((f) => f.pose.front.corner.out);
    const dir = name === "sit_to_corner" ? 1 : -1;
    for (let i = 1; i < outs.length; i++) assert.ok(dir * (outs[i] - outs[i - 1]) >= -1e-9, `${name}: açılım monoton`);
    assert.equal(def.frames[0].ax, loop.frames[0].ax, "zemin noktası ortak");
  }
});

test("loaf_front_transitions_connect_to_side_loaf", () => {
  const loaf0 = sideAnims.loaf_idle().frames[0].pose, front0 = anims.loaf_front().frames[0].pose;
  for (const [name, a, b] of [["loaf_to_front", loaf0, front0], ["front_to_loaf", front0, loaf0]]) {
    const def = anims[name]();
    assert.equal(def.loop, false, name);
    assert.deepEqual(def.frames[0].pose, a, `${name}: ilk kare`);
    assert.deepEqual(def.frames[def.frames.length - 1].pose, b, `${name}: son kare`);
    assert.ok(def.frames.reduce((s, f) => s + f.ms, 0) >= 3000, `${name}: yavaş (≥ 3 sn)`);
    const kinds = def.frames.map((f) => (f.pose.front ? "F" : "S")).join("");
    assert.match(kinds, name === "loaf_to_front" ? /^S+F+$/ : /^F+S+$/, `${name}: tek kesme`);
  }
});
