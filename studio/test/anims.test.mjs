import { test } from "node:test";
import assert from "node:assert/strict";
import { anims, WALK } from "../js/cat/anims_side.js";
import { mergeDuplicateFrames } from "../js/anim.js";

const IDLE = { stand: "stand_idle", sit: "sit_idle", loaf: "loaf_idle", sleep: "sleep" };

test("walk_dx_matches_stride", () => {
  const def = anims.walk();
  const sum = def.frames.reduce((s, f) => s + f.dx, 0);
  assert.equal(sum, WALK.stride, "bir döngüdeki dx toplamı adım uzunluğu olmalı");
  assert.ok(def.loop);
  // Ayak kaymaz: yerdeki pati, karede tam dx kadar geri gider (pencere dx kadar ileri gittiği için ekranda sabit).
  const n = def.frames.length;
  let checked = 0;
  for (let i = 0; i < n; i++) {
    const a = def.frames[i], b = def.frames[(i + 1) % n];
    for (const leg of ["fn", "ff", "hn", "hf"]) {
      if (a.pose.legs[leg].onGround && b.pose.legs[leg].onGround) {
        const moved = b.pose.legs[leg].paw[0] - a.pose.legs[leg].paw[0];
        assert.ok(Math.abs(moved + a.dx) < 1e-9, `${leg} kare ${i}: pati ${moved} kaydı, dx ${a.dx}`);
        assert.equal(b.pose.legs[leg].paw[1], a.pose.legs[leg].paw[1]);
        checked++;
      }
    }
  }
  assert.ok(checked >= n * 2, "her karede en az iki pati yerde olmalı");
  // Her an en az iki pati yerde (yürüyüş, koşu değil)
  for (const f of def.frames) assert.ok(["fn", "ff", "hn", "hf"].filter((l) => f.pose.legs[l].onGround).length >= 2);
});

test("transitions_match_endpoints", () => {
  for (const [name, make] of Object.entries(anims)) {
    const m = name.match(/^([a-z]+)_to_([a-z]+)$/);
    const blink = name.match(/^([a-z]+)_blink$/);
    if (!m && !blink) continue;
    const def = make();
    const first = def.frames[0].pose, last = def.frames[def.frames.length - 1].pose;
    const from = anims[IDLE[m ? m[1] : blink[1]]]().frames[0].pose;
    const to = anims[IDLE[m ? m[2] : blink[1]]]().frames[0].pose;
    assert.deepEqual(first, from, `${name}: ilk kare kaynak boşta döngünün ilk karesi değil`);
    assert.deepEqual(last, to, `${name}: son kare hedef boşta döngünün ilk karesi değil`);
    assert.equal(def.loop, false);
  }
});

test("idle_loops_start_at_base_pose_and_are_calm", () => {
  for (const name of ["sit_idle", "sleep"]) {
    const def = anims[name]();
    assert.ok(def.loop, name);
    const total = def.frames.reduce((s, f) => s + f.ms, 0);
    assert.ok(total >= 8000, `${name}: döngü en az 8 sn olmalı (sakin, tekrar fark edilmesin)`);
    for (const f of def.frames) assert.ok((f.pose.breath ?? 0) <= 1 && (f.pose.breath ?? 0) >= 0);
  }
});

test("merge_duplicates_sums_ms", () => {
  const img = (v) => ({ data: new Uint8ClampedArray([v, v, v, 255]) });
  const frames = [{ ms: 100, dx: 0 }, { ms: 100, dx: 0 }, { ms: 100, dx: 0 }, { ms: 100, dx: 2 }, { ms: 100, dx: 2 }];
  const r = mergeDuplicateFrames(frames, [img(1), img(1), img(2), img(2), img(2)]);
  assert.deepEqual(r.frames.map((f) => f.ms), [200, 100, 100, 100]);
});
