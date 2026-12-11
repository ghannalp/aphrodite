import { test } from "node:test";
import assert from "node:assert/strict";
import { anims, WALK, TURN_KEYS, LITTER } from "../js/cat/anims_side.js";
import { mergeDuplicateFrames } from "../js/anim.js";

const IDLE = { stand: "stand_idle", sit: "sit_idle", loaf: "loaf_idle", sleep: "sleep", curl: "sleep_curl", side: "sleep_side", walk: "walk", stalk: "stalk", crouch: "crouch", run: "run", eat: "eat", drink: "drink", pet: "pet_purr" };
// tek seferlik mikrolar: ilgili boşta döngünün ilk karesiyle başlar ve biter
const MICRO = { sleep_twitch: "sleep", sleep_sigh: "sleep", sit_ear_twitch: "sit_idle",
  sit_yawn: "sit_idle", sit_lick: "sit_idle", loaf_lick: "loaf_idle", stand_stretch: "stand_idle", loaf_stretch: "loaf_idle",
  stand_look_around: "stand_idle", sit_look_around: "sit_idle", loaf_look_around: "loaf_idle",
  sit_tail_swish: "sit_idle", loaf_tail_swish: "loaf_idle", stand_tail_swish: "stand_idle",
  wall_scratch: "stand_idle", crouch_wiggle: "crouch", sit_wait_bowl: "sit_idle", head_rub: "sit_idle" };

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
    const micro = MICRO[name];
    if (!m && !blink && !micro) continue;
    const def = make();
    const first = def.frames[0].pose, last = def.frames[def.frames.length - 1].pose;
    const src = micro || IDLE[m ? m[1] : blink[1]], dst = micro || IDLE[m ? m[2] : blink[1]];
    assert.ok(anims[src] && anims[dst], `${name}: boşta döngü yok (${src}, ${dst})`);
    const from = anims[src]().frames[0].pose;
    const to = anims[dst]().frames[0].pose;
    assert.deepEqual(first, from, `${name}: ilk kare kaynak boşta döngünün ilk karesi değil`);
    assert.deepEqual(last, to, `${name}: son kare hedef boşta döngünün ilk karesi değil`);
    assert.equal(def.loop, false);
  }
});

test("idle_loops_start_at_base_pose_and_are_calm", () => {
  for (const name of ["sit_idle", "loaf_idle", "stand_idle", "sleep", "sleep_curl", "sleep_side"]) {
    const def = anims[name]();
    assert.ok(def.loop, name);
    const total = def.frames.reduce((s, f) => s + f.ms, 0);
    assert.ok(total >= 8000, `${name}: döngü en az 8 sn olmalı (sakin, tekrar fark edilmesin)`);
    for (const f of def.frames) assert.ok((f.pose.breath ?? 0) <= 1 && (f.pose.breath ?? 0) >= 0);
    if (name.startsWith("sleep")) assert.ok(def.frames[0].pose.breathAmp >= 2, `${name}: uyku nefesi belirgin olmalı`);
  }
});

test("multipliers_never_collapse_in_transitions", () => {
  // çarpanlar (derinlik, kalınlık, nefes genliği) hiçbir ara karede 0'a düşmez
  for (const [name, make] of Object.entries(anims)) {
    for (const f of make().frames) {
      const p = f.pose;
      for (const v of [p.body?.sy, p.breathAmp, p.thigh, p.legW, p.tailW, ...(p.foreW || [])])
        assert.ok(v === undefined || v >= 0.5, `${name}: çarpan ${v}`);
    }
  }
});

test("turn_ends_on_mirrored_stand", () => {
  // uygulama dönüşten sonra kareleri zemin noktası çevresinde aynalar (ax → 111 − ax): son kare = aynalı stand_idle
  const def = anims.turn();
  const first = def.frames[0].pose, last = def.frames[def.frames.length - 1].pose;
  const stand0 = anims.stand_idle().frames[0].pose;
  assert.deepEqual(first, stand0);
  const { pixMirror, ...rest } = last;
  assert.equal(pixMirror, 2 * def.frames[0].ax, "ayna ekseni zemin noktası");
  assert.deepEqual(rest, stand0);
  assert.equal(def.loop, false);
});

test("turn_follows_approved_keys_without_front_frame", () => {
  // onaylı anahtar pozlar (82e9e22): K1, K2, K4 karelerinde gövde/kafa/kuyruk aynı (patiler adım ortasında olabilir)
  const f = anims.turn().frames;
  const close = (a, b, path) => {
    if (typeof b === "number") return assert.ok(Math.abs(a - b) < 1e-6, `${path}: ${a} ≠ ${b}`);
    if (b && typeof b === "object") {
      for (const k of Object.keys(b)) if (k !== "legs") close(a?.[k], b[k], `${path}.${k}`);
    } else assert.equal(a, b, path);
  };
  for (const [i, k] of [[6, 1], [10, 2], [21, 4]]) close(f[i].pose, TURN_KEYS[k], `kare ${i} / K${k}`);
  // 2. turdaki önden kare yalpalattı (KARARLAR): dönüşte hiçbir kare izleyiciye dönük değil
  for (const [i, x] of f.entries()) assert.equal(x.pose.face?.view ?? 0, 0, `kare ${i} önden`);
});

test("stand_to_walk_accelerates_without_sliding", () => {
  // yavaş hızlanma (dx 0 → 2, hiç geri yok), yerdeki pati ekranda sabit (karede tam dx kadar geri), ≥ 2 pati yerde
  const f = anims.stand_to_walk().frames;
  const dx = f.map((x) => x.dx);
  assert.equal(dx[0], 0);
  for (let i = 1; i < dx.length; i++) assert.ok(dx[i] >= 0 && dx[i] <= 2 && Number.isInteger(dx[i]));
  for (let i = 0; i + 1 < f.length; i++) {
    let grounded = 0;
    for (const leg of ["fn", "ff", "hn", "hf"]) {
      const a = f[i].pose.legs[leg], b = f[i + 1].pose.legs[leg];
      const still = a.onGround !== false && b.onGround !== false && a.paw[1] === b.paw[1];
      if (a.onGround !== false) grounded++;
      if (still) assert.ok(Math.abs(b.paw[0] - a.paw[0] + f[i].dx) < 1e-9, `kare ${i} ${leg}: pati kaydı`);
    }
    assert.ok(grounded >= 2, `kare ${i}: yerde ${grounded} pati`);
  }
});

test("transitions_are_slow", () => {
  for (const [name, make] of Object.entries(anims)) {
    if (!/_to_/.test(name)) continue;
    const ms = make().frames.reduce((s, f) => s + f.ms, 0);
    assert.ok(ms >= 800, `${name}: geçiş en az 0,8 sn olmalı (${ms} ms)`);
  }
});

test("merge_duplicates_sums_ms", () => {
  const img = (v) => ({ data: new Uint8ClampedArray([v, v, v, 255]) });
  const frames = [{ ms: 100, dx: 0 }, { ms: 100, dx: 0 }, { ms: 100, dx: 0 }, { ms: 100, dx: 2 }, { ms: 100, dx: 2 }];
  const r = mergeDuplicateFrames(frames, [img(1), img(1), img(2), img(2), img(2)]);
  assert.deepEqual(r.frames.map((f) => f.ms), [200, 100, 100, 100]);
});

test("hunt_chain_connects_and_paws_hold", () => {
  // avlanma zinciri: crouch → pounce → LAND → (caught | missed) → sit_idle; uçlar birebir
  const pounce = anims.pounce().frames, crouch0 = anims.crouch().frames[0].pose, sit0 = anims.sit_idle().frames[0].pose;
  assert.deepEqual(pounce[0].pose, crouch0);
  for (const name of ["pounce_caught", "pounce_missed"]) {
    const f = anims[name]().frames;
    assert.deepEqual(f[0].pose, pounce.at(-1).pose, `${name}: LAND ile başlamalı`);
    assert.deepEqual(f.at(-1).pose, sit0, `${name}: sit_idle ile bitmeli`);
  }
  // yerdeki pati ekranda sabit: iki karede de aynı yerde basıyorsa karede tam dx kadar geri gider
  for (const name of ["run", "run_hop", "walk_to_run", "run_to_walk", "stalk", "stand_to_stalk", "stalk_to_crouch", "pounce", "pounce_caught", "pounce_missed"]) {
    const def = anims[name](), f = def.frames, n = f.length;
    for (let i = 0; i < n - (def.loop ? 0 : 1); i++) {
      const a = f[i], b = f[(i + 1) % n];
      assert.ok(Number.isInteger(a.dx) && a.dx >= 0, `${name} kare ${i}: dx ${a.dx}`);
      for (const leg of ["fn", "ff", "hn", "hf"]) {
        const pa = a.pose.legs[leg], pb = b.pose.legs[leg];
        if (pa.onGround === false || pb.onGround === false || pa.paw[1] !== pb.paw[1] || pa.paw[1] < 107) continue;
        assert.ok(Math.abs(pb.paw[0] - pa.paw[0] + a.dx) < 1e-6, `${name} kare ${i} ${leg}: pati ${pb.paw[0] - pa.paw[0]} kaydı, dx ${a.dx}`);
      }
    }
  }
  assert.equal(anims.stalk().frames.reduce((s, f) => s + f.dx, 0), 16, "stalk: döngüde 16 px");
});

test("run_gallop_has_flight_and_hop_variant_matches", () => {
  // dörtnal: döngüde 40 px, en az bir karede dört pati havada; run_hop çeşidi run'ın ilk karesiyle başlar
  const run = anims.run().frames, hop = anims.run_hop().frames;
  assert.equal(run.reduce((s, f) => s + f.dx, 0), 40);
  assert.ok(run.some((f) => ["fn", "ff", "hn", "hf"].every((l) => f.pose.legs[l].onGround === false)), "uçuş karesi yok");
  assert.deepEqual(hop[0].pose, run[0].pose);
  assert.ok(Math.min(...hop.map((f) => f.pose.y)) < Math.min(...run.map((f) => f.pose.y)) - 3, "zıplama yüksek değil");
});

test("loaf_head_track_only_moves_head", () => {
  // yön çizelgesi: kare 0 = loaf_idle'ın ilk karesi; gövde/bacak/kuyruk hiçbir karede değişmez
  const f = anims.loaf_head_track().frames, loaf0 = anims.loaf_idle().frames[0].pose;
  assert.equal(f.length, 10);
  assert.deepEqual(f[0].pose, loaf0);
  for (const [i, { pose, dx }] of f.entries()) {
    assert.equal(dx, 0);
    assert.deepEqual(pose.legs, loaf0.legs, `kare ${i}: bacaklar`);
    assert.equal(pose.x, loaf0.x); assert.equal(pose.y, loaf0.y);
    for (const k of Object.keys(loaf0.angles)) if (!["head", "neck", "earN", "earF"].includes(k)) assert.equal(pose.angles[k], loaf0.angles[k], `kare ${i}: ${k}`);
    assert.equal(!!pose.face?.flip, i >= 5);
  }
});

test("hunt_tail_root_sits_inside_croup", () => {
  // sarkan kuyrukta kök sağrının içinde (ayaktaki yükseltilmiş kök sağrıda yumru bırakıyordu)
  for (const [n, i] of [["stalk", 0], ["crouch", 0], ["pounce", 0], ["pounce_missed", 0], ["pounce_caught", 0]])
    assert.ok(anims[n]().frames[i].pose.shifts.tail0[1] >= 0, `${n}[${i}]`);
});

test("drag_scruff_lean_blocks_and_land_seams", () => {
  // ense tutma: 5 düzey × 12 kare, yerinde (dx 0); her bloğun kare 0'ı aynı salınma anı; iniş asılı pozdan stand_idle'a
  const d = anims.drag_scruff(), L = d.lean;
  assert.equal(d.frames.length, L.order.length * L.loop);
  assert.deepEqual(d.nape, [45, 21]);
  assert.ok(d.frames.every((f) => f.dx === 0 && f.ax === 48 && f.ay === 109));
  for (let b = 0; b < L.order.length; b++) {
    const r = d.frames[b * L.loop].pose.rot - d.frames[0].pose.rot;
    assert.ok(Math.abs(r - L.order[b] * L.step) < 1e-9, `blok ${b}`);
  }
  const land = anims.scruff_land().frames;
  assert.deepEqual(land[0].pose, d.frames[0].pose);
  assert.deepEqual(land.at(-1).pose, anims.stand_idle().frames[0].pose);
  assert.equal(land.reduce((s, f) => s + f.dx, 0), 24);
});

test("litter_chain_seams_dx_and_paws_hold", () => {
  // kum kabı zinciri: stand_idle → litter_in → litter_squat (döngü) → litter_cover → litter_out → stand_idle
  const stand0 = anims.stand_idle().frames[0].pose;
  const lin = anims.litter_in(), sq = anims.litter_squat(), cov = anims.litter_cover(), out = anims.litter_out();
  assert.deepEqual(lin.frames[0].pose, stand0);
  assert.deepEqual(lin.frames.at(-1).pose, sq.frames[0].pose, "litter_in → litter_squat");
  assert.ok(sq.loop && sq.frames.every((f) => f.dx === 0));
  assert.deepEqual(cov.frames[0].pose, sq.frames[0].pose, "litter_squat → litter_cover");
  assert.deepEqual(cov.frames.at(-1).pose, out.frames[0].pose, "litter_cover → litter_out");
  assert.deepEqual(out.frames.at(-1).pose, stand0, "litter_out → stand_idle");
  assert.ok(cov.frames.every((f) => f.dx === 0));
  assert.equal(lin.frames.reduce((s, f) => s + f.dx, 0), LITTER.IN);
  assert.equal(out.frames.reduce((s, f) => s + f.dx, 0), LITTER.OUT);
  assert.equal(LITTER.DX, LITTER.IN, "kap çapası = kedinin kumdaki zemin noktası");
  // basan pati ekranda sabit (zeminde ya da kumda): karede tam dx kadar geri gider
  for (const def of [lin, out]) {
    const f = def.frames;
    for (let i = 0; i < f.length - 1; i++) {
      assert.ok(Number.isInteger(f[i].dx) && f[i].dx >= 0);
      for (const leg of ["fn", "ff", "hn", "hf"]) {
        const pa = f[i].pose.legs[leg], pb = f[i + 1].pose.legs[leg];
        if (pa.onGround !== true || pb.onGround !== true) continue;
        assert.ok(Math.abs(pb.paw[0] - pa.paw[0] + f[i].dx) < 1e-6 && Math.abs(pb.paw[1] - pa.paw[1]) < 1e-6, `${def.name} kare ${i} ${leg} kaydı`);
      }
    }
  }
});
