// Simulation and in-world drawing. One Game = one mission attempt.
const SEATS = 8, SKID = 22, GRAV = 480;
const FOES = {                              // hp, score, activation range, seconds between attacks
  soldier: { hp: 1, pts: 50, range: 430, cool: 1.7, r: 12, cy: -12 },
  tank: { hp: 14, pts: 300, range: 620, cool: 3.1, r: 30, cy: -18 },
  aa: { hp: 9, pts: 250, range: 640, cool: 2.3, r: 22, cy: -14 },
  sam: { hp: 8, pts: 350, range: 760, cool: 5.2, r: 30, cy: -16 },
  boat: { hp: 13, pts: 300, range: 600, cool: 2.6, r: 40, cy: -12 },
  heli: { hp: 11, pts: 400, range: 900, cool: 2.2, r: 32, cy: 0, air: true },
  jet: { hp: 7, pts: 500, range: 2000, cool: .32, r: 34, cy: 0, air: true },
  drone: { hp: 2, pts: 120, range: 2000, cool: 9, r: 16, cy: 0, air: true },
  boss: { pts: 5000, range: 1100, cool: 2, r: 80, cy: -45 }
};
const BOSS_R = { warhog: [88, -45], scarab: [88, -45], kestrel: [82, 0], leviathan: [150, -40], behemoth: [150, 0] };

class Game {
  constructor(index, diff) {
    this.index = index; this.L = LEVELS[index]; this.diff = DIFFS[diff]; this.w = buildWorld(this.L);
    this.t = 0; this.score = 0; this.kills = 0; this.lives = this.diff.lives; this.saved = 0; this.lost = 0;
    this.foes = []; this.shots = []; this.eshots = []; this.parts = []; this.civs = []; this.crates = []; this.msgs = [];
    this.camps = this.L.camps.map(k => ({ x: k.x, y: this.w.at(k.x), n: k.n, hp: 8, open: false, left: 0 }));
    this.total = this.camps.reduce((s, k) => s + k.n, 0);
    this.pads = this.L.pads.map((x, i) => ({ x, y: this.w.at(x), home: i === 0 }));
    this.p = { x: this.pads[0].x, y: this.pads[0].y - SKID, vx: 0, vy: 0, face: 1, turn: 1, tilt: 0, hull: 100, load: 0, missiles: 8, bombs: 10, gun: 0, gunCool: 0, mCool: 0, bCool: 0, landed: true, safe: 0, dead: 0, spin: 0, unload: 0 };
    this.cam = 0; this.camDx = 0; this.shake = 0; this.wind = 0; this.boss = null; this.airNext = this.L.air.every * .8; this.over = null; this.overT = 0; this.tips = {};
    this.placeFoes();
    this.say(`Free the hostages. Bring at least ${this.L.quota} home.`, 6);
  }

  // ---------- setup ----------
  placeFoes() {
    const R = rng(this.L.seed * 13 + 5), { guards, roam } = this.L;
    for (const k of this.camps) for (const kind in guards) for (let i = 0; i < guards[kind]; i++)
      this.spawn(kind, k.x + (R() < .5 ? -1 : 1) * R.range(70, 165));
    for (const kind in roam) for (let i = 0; i < roam[kind]; i++)
      for (let tries = 0; tries < 60; tries++) {
        const x = this.L.width * (i + R.range(.15, .95)) / roam[kind], [lo, hi] = this.w.span(x, 32);
        if (x < 900 || this.pads.some(p => Math.abs(p.x - x) < 480)) continue;
        if (kind === 'boat' ? lo < WATER - 1 : hi - lo > 22) continue;
        this.spawn(kind, x); break;
      }
  }
  spawn(kind, x, y) {
    const e = { kind, x, y: y ?? this.w.at(x), hp: FOES[kind].hp, cool: rand(1, FOES[kind].cool + 1), aim: Math.PI, face: -1, home: x, dir: Math.random() < .5 ? -1 : 1, t: rand(0, 9), spin: 0, vx: 0, vy: 0, flash: 0 };
    this.foes.push(e); return e;
  }
  say(text, secs = 4) { this.msgs = [{ text, t: secs }]; }
  tip(key, text, secs) { if (!this.tips[key]) { this.tips[key] = 1; this.say(text, secs); } }

  // ---------- main update ----------
  update(dt, inp) {
    this.t += dt;
    const g = Math.sin(this.t * .55) * Math.sin(this.t * .21 + 1);
    this.wind = this.L.gust * g; this.down = (this.L.downdraft || 0) * Math.max(0, Math.sin(this.t * .4 + this.p.x * .004));
    this.updatePlayer(dt, inp);
    this.updateFoes(dt); this.updateShots(dt); this.updateCivs(dt); this.updateParts(dt); this.updateAir(dt); this.updateGoal(dt);
    for (const m of this.msgs) m.t -= dt; this.msgs = this.msgs.filter(m => m.t > 0);
    this.shake = Math.max(0, this.shake - dt * 26);
  }
  follow(V, dt) {
    const p = this.p, want = clamp(p.x - V / 2 + p.face * V * .14 + p.vx * .16, 0, this.L.width - V), old = this.cam;
    this.cam = dt ? lerp(this.cam, want, 1 - Math.exp(-dt * 3.2)) : want; this.camDx = this.cam - old;
  }

  updatePlayer(dt, inp) {
    const p = this.p, w = this.w; p.spin += dt * 34; p.safe -= dt; p.gunCool -= dt; p.mCool -= dt; p.bCool -= dt;
    if (p.dead > 0) {                       // spinning down after being hit
      p.dead -= dt;
      if (!p.crashed) {
        p.vy += 420 * dt; p.x = clamp(p.x + p.vx * dt, 40, this.L.width - 40); p.y += p.vy * dt; p.tilt += dt * 5 * p.face; this.puff(p.x, p.y, '#26242a', 9, .9);
        if (p.y > w.at(p.x) - 14) { p.crashed = true; this.boom(p.x, p.y, 90); }
      }
      if (p.dead <= 0) this.respawn();
      return;
    }
    if (this.over) inp = { x: 0, y: 0 };
    if (!inp.fire && Math.abs(inp.x) > .3) p.face = Math.sign(inp.x);
    p.turn += clamp(p.face - p.turn, -dt * 7, dt * 7);
    if (p.landed) { if (inp.y < -.25) { p.landed = false; p.vy = -60; } else { p.vx = p.vy = 0; p.tilt = lerp(p.tilt, 0, dt * 10); } }
    if (!p.landed) {
      p.vx += (inp.x * 720 + this.wind) * dt; p.vy += (inp.y * 640 + this.down) * dt;
      p.vx *= Math.exp(-dt * 2.15); p.vy *= Math.exp(-dt * 2.5);
      const [, ground] = w.span(p.x, 24), top = this.roof(p.x), gap = top - (p.y + SKID);
      if (p.vy > 0 && gap < 70) p.vy = Math.min(p.vy, 60 + gap * 2.4);
      const nx = clamp(p.x + p.vx * dt, 50, this.L.width - 50), nTop = this.roof(nx);
      if (nTop < p.y + SKID - 11 && nTop < top - 2) {
        const v = Math.abs(p.vx); if (v > 130) { this.hurt((v - 90) * .09); this.sparks(p.x + Math.sign(p.vx) * 34, p.y, 8); }
        p.vx *= -.4;
      } else p.x = nx;
      p.y = Math.max(34, p.y + p.vy * dt);
      const t2 = this.roof(p.x);
      if (p.y + SKID >= t2) {
        if (w.wet(p.x)) { p.y = t2 - SKID; p.vy = -170; this.hurt(9); this.splash(p.x, WATER, 14); }
        else {
          p.y = t2 - SKID; p.vy = Math.min(0, p.vy); const lo = w.span(p.x, 24)[0];
          if (inp.y >= -.1 && Math.abs(p.vx) < 170 && ground - lo < 15) { p.landed = true; p.vx = 0; for (let i = 0; i < 8; i++) this.puff(p.x + rand(-40, 40), t2, '#d8ccb4', 6, .5); }
        }
      }
      p.tilt = lerp(p.tilt, clamp(p.vx / 330 * .34, -.4, .4), 1 - Math.exp(-dt * 7));
    }
    const under = w.at(p.x) - p.y;          // rotor wash
    if (under < 95 && Math.random() < .4) w.wet(p.x) ? this.splash(p.x + rand(-50, 50), WATER, 1) : this.puff(p.x + rand(-60, 60), w.at(p.x), '#d8ccb4', 5, .4);
    if (p.hull < 35 && Math.random() < .3) this.puff(p.x - p.face * 20, p.y - 14, '#2a282e', 6, .8);
    this.playerGuns(dt, inp); this.playerPad(dt);
  }
  roof(x) { return this.w.span(x, 24)[0]; }   // highest ground under the skids

  findTarget() {
    const p = this.p; let best = null, score = 1e9;
    const test = (o, x, y, bias) => {
      const dx = (x - p.x) * p.face, dy = y - p.y, d = Math.hypot(dx, dy); if (d > 540 || dx < -6) return;
      const a = Math.atan2(dy, dx); if (a < -.85 || a > 1.35) return;
      const s = d + Math.abs(a) * 90 + bias; if (s < score) { score = s; best = { o, x, y, a }; }
    };
    for (const e of this.foes) if (e.hp > 0) test(e, e.x, e.y + this.cy(e), 0);
    for (const s of this.eshots) if (s.kind === 'missile') test(s, s.x, s.y, -160);
    for (const k of this.camps) if (!k.open) test(k, k.x, k.y - 20, 120);
    return best;
  }
  cy(e) { return e.kind === 'boss' ? BOSS_R[e.art][1] : FOES[e.kind].cy; }
  radius(e) { return e.kind === 'boss' ? BOSS_R[e.art][0] : FOES[e.kind].r; }

  playerGuns(dt, inp) {
    const p = this.p; if (this.over) { this.target = null; return; }
    const tg = this.target = this.findTarget(), rest = p.tilt * p.face + .06;
    p.gun += (( tg ? tg.a : rest) - p.gun) * (1 - Math.exp(-dt * 16));
    if (inp.fire && p.gunCool <= 0) {
      p.gunCool = .095; const a = p.gun + rand(-.022, .022), x = p.x + p.face * 26, y = p.y + 13;
      this.shots.push({ kind: 'gun', x: x + Math.cos(a) * 16 * p.face, y: y + Math.sin(a) * 16, vx: Math.cos(a) * 980 * p.face, vy: Math.sin(a) * 980, t: .62, dmg: 1 });
      Sound.gun(); this.parts.push({ k: 'flash', x: x + Math.cos(a) * 24 * p.face, y: y + Math.sin(a) * 24, r: 8, t: .05, T: .05, vx: 0, vy: 0 });
    }
    if (inp.missile && p.mCool <= 0) {
      if (p.missiles > 0) { p.missiles--; p.mCool = .5; Sound.rocket(); this.shots.push({ kind: 'missile', x: p.x, y: p.y + 16, vx: p.face * 240 + p.vx * .5, vy: 40, t: 2.6, dmg: 13, lock: tg && tg.o.hp !== undefined ? tg.o : null, ang: p.face > 0 ? .1 : Math.PI - .1 }); }
      else { p.mCool = .6; this.say('No missiles left. Land on a pad to rearm.', 2.5); }
    }
    if (inp.bomb && p.bCool <= 0 && !p.landed) {
      if (p.bombs > 0) { p.bombs--; p.bCool = .38; this.shots.push({ kind: 'bomb', x: p.x, y: p.y + 20, vx: p.vx, vy: Math.max(40, p.vy), t: 6, dmg: 20 }); }
      else { p.bCool = .6; this.say('No bombs left. Land on a pad to rearm.', 2.5); }
    }
  }
  playerPad(dt) {
    const p = this.p, pad = p.landed && this.pads.find(k => Math.abs(k.x - p.x) < 95); this.onPad = !!pad; if (!pad) return;
    p.hull = Math.min(100, p.hull + 24 * dt); p.rearm = (p.rearm || 0) + dt;
    if (p.rearm > .35) { p.rearm = 0; p.missiles = Math.min(8, p.missiles + 1); p.bombs = Math.min(10, p.bombs + 1); }
    if (p.load > 0 && (p.unload -= dt) <= 0) { p.unload = .24; p.load--; this.saved++; this.score += 500; Sound.saved(); this.civs.push({ x: p.x, y: pad.y, st: 'home', to: pad.x - 138, step: 0, skin: pick(SKINS), t: 0 }); this.float(p.x, p.y - 40, '+500'); }
  }
  hurt(n) {
    const p = this.p; if (p.safe > 0 || p.dead > 0 || this.over) return;
    p.hull -= n * this.diff.dmg; this.shake = Math.max(this.shake, 3 + n * .3); this.hurtT = .25; Sound.hit();
    if (p.hull <= 0) {
      p.hull = 0; p.dead = 3; p.crashed = p.landed; p.landed = false; p.vy = -60; this.lives--; this.boom(p.x, p.y, 70);
      if (p.load) { this.lost += p.load; this.say(`Chopper down. ${p.load} hostage${p.load > 1 ? 's' : ''} lost with it.`, 4); p.load = 0; } else this.say('Chopper down.', 3);
    }
  }
  respawn() {
    if (this.over) return;
    if (this.lives <= 0) { this.finish(false, 'You are out of choppers.'); return; }
    const p = this.p, pad = this.pads.reduce((a, b) => Math.abs(a.x - p.x) < Math.abs(b.x - p.x) ? a : b);
    Object.assign(p, { x: pad.x, y: pad.y - SKID, vx: 0, vy: 0, tilt: 0, hull: 100, missiles: 8, bombs: 10, landed: true, crashed: false, dead: 0, safe: 3, face: 1 });
  }

  // ---------- enemies ----------
  updateFoes(dt) {
    const p = this.p, alive = p.dead <= 0;
    for (const e of this.foes) {
      const F = FOES[e.kind]; e.t += dt; e.spin += dt * 32; e.flash -= dt;
      const dx = p.x - e.x, dy = p.y - (e.y + this.cy(e)), d = Math.hypot(dx, dy);
      if (e.kind === 'boss') { this.updateBoss(e, dt, dx, dy, d, alive); continue; }
      if (!F.air) {
        const speed = { soldier: 26, tank: 22, sam: 14, boat: 34, aa: 0 }[e.kind], hold = d < F.range * .6, nx = e.x + e.dir * speed * dt;
        if (speed && !hold && d < 1500) { if (Math.abs(nx - e.home) > 130 || Math.abs(this.w.at(nx + e.dir * 22) - this.w.at(e.x)) > 12) e.dir *= -1; else { e.x = nx; e.moving = true; } } else e.moving = false;
        e.y = e.kind === 'boat' ? WATER + 3 + Math.sin(e.t * 1.7) * 3 : this.w.at(e.x); e.face = hold ? Math.sign(dx) || 1 : e.dir;
      }
      if (e.kind === 'heli') {
        const side = Math.sign(e.x - p.x) || 1, tx = p.x + side * 300, ty = clamp(p.y - 30 + Math.sin(e.t * .9) * 90, 60, this.w.at(e.x) - 70);
        e.vx += clamp(tx - e.x, -220, 220) * 1.5 * dt; e.vy += clamp(ty - e.y, -160, 160) * 1.5 * dt; e.vx *= Math.exp(-dt * 1.3); e.vy *= Math.exp(-dt * 1.6);
        e.x += e.vx * dt; e.y = Math.min(e.y + e.vy * dt, this.w.span(e.x, 40)[0] - 34); e.face = Math.sign(dx) || 1;
      } else if (e.kind === 'jet') {
        e.x += e.face * 560 * dt; if ((e.x - p.x) * e.face > 1300) { e.hp = 0; e.gone = true; }
      } else if (e.kind === 'drone') {
        const a = Math.atan2(dy, dx); e.vx += Math.cos(a) * 330 * dt; e.vy += Math.sin(a) * 330 * dt; e.vx *= Math.exp(-dt * 1.35); e.vy *= Math.exp(-dt * 1.35); e.x += e.vx * dt; e.y = Math.min(e.y + e.vy * dt, this.w.at(e.x) - 14);
        if (alive && d < 34) { e.hp = 0; this.hurt(14); this.kill(e, true); }
      }
      let aim = Math.atan2(dy, dx); if (!F.air) aim = clamp(Math.sin(aim) > .05 ? (dx > 0 ? 0 : -Math.PI) : aim > 0 ? (dx > 0 ? 0 : -Math.PI) : aim, -Math.PI, 0);
      e.aim += angDiff(e.aim, aim) * Math.min(1, dt * 6);
      if (d > F.range || !alive || this.over) continue;
      if ((e.cool -= dt) <= 0) { e.cool = F.cool * rand(.8, 1.25); this.attack(e, dx, dy, d); }
    }
    for (const e of this.foes) if (e.hp <= 0 && !e.done) this.kill(e);
    this.foes = this.foes.filter(e => !e.done);
  }
  attack(e, dx, dy, d) {
    const x = e.x, y = e.y + this.cy(e);
    switch (e.kind) {
      case 'soldier': {
        const c = Math.random() < .3 && this.civs.find(c => (c.st === 'wait' || c.st === 'run') && Math.abs(c.x - x) < 190 && Math.abs(c.y - e.y) < 20);
        c ? this.bullet(x, y, Math.atan2(c.y - 10 - y, c.x - x), 330, 3, true) : this.bullet(x, y, Math.atan2(dy, dx) + rand(-.09, .09), 340, 3); Sound.shot(); break;
      }
      case 'tank': this.lob(x + Math.cos(e.aim) * 34, y - 10, 14); break;
      case 'aa': { const T = clamp(d / 430, .35, 1.4), tx = this.p.x + this.p.vx * T * .8 + rand(-34, 34), ty = this.p.y + this.p.vy * T * .8 + rand(-34, 34); this.eshots.push({ kind: 'flak', x, y, vx: (tx - x) / T, vy: (ty - y) / T, t: T }); Sound.shot(); break; }
      case 'sam': this.eshots.push({ kind: 'missile', x: x - 6 * e.face, y: y - 24, ang: -Math.PI / 2 + e.face * .5, v: 200, t: 4.2, hp: 1 }); Sound.rocket(); this.tip('sam', 'Missile inbound. Shoot it down or outrun it.', 3.5); break;
      case 'boat': for (let i = 0; i < 3; i++) this.bullet(x + 16 * e.face, y - 4, Math.atan2(dy, dx) + (i - 1) * .1, 330, 5); Sound.shot(); break;
      case 'heli': for (let i = 0; i < 3; i++) this.bullet(x + e.face * (30 + i * 16), y + 12, Math.atan2(dy, dx) + rand(-.06, .06), 380, 4); Sound.shot(); break;
      case 'jet': if (Math.abs(dx) < 420) this.eshots.push({ kind: 'bomb', x, y: y + 10, vx: e.face * 230, vy: 20, t: 6 }); break;
    }
  }
  bullet(x, y, a, v, dmg, civ) { this.eshots.push({ kind: 'bullet', x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, t: 2.2, dmg, civ }); }
  lob(x, y, dmg) { const dx = this.p.x + this.p.vx * .4 - x, T = .8 + Math.abs(dx) / 520; this.eshots.push({ kind: 'shell', x, y, vx: dx / T, vy: (this.p.y - y) / T - GRAV * T / 2, t: 5, dmg }); this.puff(x, y, '#cfc6b4', 8, .5); Sound.boom(12); }
  updateBoss(e, dt, dx, dy, d, alive) {
    const B = this.L.boss, p = this.p, side = Math.sign(e.x - p.x) || 1; e.face = Math.sign(dx) || 1;
    const arena = B.arena || [500, this.L.width - 120];
    if (e.art === 'kestrel') {
      const tx = p.x + side * (330 + Math.sin(e.t * .6) * 90), ty = clamp(p.y - 20 + Math.sin(e.t * .8) * 120, 80, this.w.span(e.x, 80)[0] - 60);
      e.vx = lerp(e.vx, clamp((tx - e.x) * .9, -230, 230), dt * 1.8); e.vy = lerp(e.vy, clamp((ty - e.y) * 1.2, -130, 130), dt * 2); e.x += e.vx * dt; e.y = Math.min(e.y + e.vy * dt, this.w.span(e.x, 80)[0] - 40);
    } else if (e.art === 'behemoth') {
      const tx = p.x + Math.sin(e.t * .22) * 420; e.vx = lerp(e.vx, clamp((tx - e.x) * .5, -110, 110), dt); e.x += e.vx * dt; e.y = lerp(e.y, 128 + Math.sin(e.t * .5) * 34, dt); e.face = e.vx < -8 ? -1 : e.vx > 8 ? 1 : e.lastFace || -1; e.lastFace = e.face;
    } else {
      const tx = clamp(p.x + side * 400, arena[0], arena[1]); e.vx = lerp(e.vx, clamp(tx - e.x, -1, 1) * (d > 900 && !B.arena ? 190 : 62), dt * 2); if (Math.abs(tx - e.x) > 6) e.x += e.vx * dt;
      const y = e.art === 'leviathan' ? WATER + 4 + Math.sin(e.t) * 3 : (this.w.at(e.x - 60) + this.w.at(e.x) + this.w.at(e.x + 60)) / 3; e.y = y;
    }
    e.aim += angDiff(e.aim, Math.atan2(dy, dx)) * Math.min(1, dt * 4);
    if (e.hp < B.hp * .4 && Math.random() < .25) this.puff(e.x + rand(-70, 70), e.y + this.cy(e) + rand(-30, 20), '#26242a', 11, 1);
    if (e.queue > 0 && alive && (e.qt -= dt) <= 0) { e.queue--; e.qt = .13; this.bossShot(e, 'round'); }
    if (d > 950 || !alive || this.over) return;
    if ((e.cool -= dt) <= 0) { e.cool = B.pace * (e.hp < B.hp * .4 ? .75 : 1) * rand(.9, 1.2); this.bossShot(e, B.attacks[e.n = ((e.n ?? -1) + 1) % B.attacks.length]); }
  }
  bossShot(e, what) {
    const p = this.p, x = e.x + e.face * 60, y = e.y + this.cy(e), a = Math.atan2(p.y - y, p.x - x);
    if (what === 'burst') { e.queue = 7; e.qt = 0; }
    else if (what === 'round') { this.bullet(x, y, a + rand(-.05, .05), 400, 4); Sound.shot(); }
    else if (what === 'shell') { this.lob(x, y - 20, 17); }
    else if (what === 'fan') { for (let i = -3; i <= 3; i++) this.bullet(x, y, a + i * .17, 290, 5); Sound.shot(); }
    else if (what === 'missile') { for (const o of [-.4, .4]) this.eshots.push({ kind: 'missile', x: e.x, y: y - 20, ang: (e.art === 'behemoth' ? Math.PI / 2 : -Math.PI / 2) + o, v: 180, t: 4.4, hp: 1 }); Sound.rocket(); }
    else if (what === 'bombs') { for (let i = -2; i <= 2; i++) this.eshots.push({ kind: 'bomb', x: e.x + i * 46, y: e.y + 60, vx: e.vx * .5 + i * 16, vy: 10 + Math.abs(i) * 25, t: 6 }); }
    else if (what === 'drones') { if (this.foes.filter(f => f.kind === 'drone').length < 4) for (const o of [-90, 90]) this.spawn('drone', e.x + o, e.y + 50); }
  }
  kill(e, quiet) {
    e.done = true; if (e.gone) return;
    const F = FOES[e.kind], y = e.y + this.cy(e), big = this.radius(e);
    this.kills++; this.score += F.pts;
    if (e.kind === 'soldier') { this.puff(e.x, y, '#8a1f2a', 6, .4); return; }
    this.float(e.x, y - 26, '+' + F.pts);
    if (e.kind === 'boss') { for (let i = 0; i < 14; i++) this.later(i * .13, () => this.boom(e.x + rand(-110, 110), y + rand(-50, 40), rand(50, 120))); this.shake = 16; return; }
    this.boom(e.x, y, big * 1.7);
    if (!quiet && Math.random() < .3) this.crates.push({ x: clamp(e.x, 60, this.L.width - 60), y: y - 12, kind: this.p.hull < 60 ? 'repair' : pick(['repair', 'ammo']), t: 16 });
  }
  later(t, fn) { (this.timers ||= []).push({ t, fn }); }
  updateAir(dt) {
    for (const k of this.timers || []) if ((k.t -= dt) <= 0) k.fn(); if (this.timers) this.timers = this.timers.filter(k => k.t > 0);
    if (this.over || this.p.dead > 0 || this.p.x < 850) return;
    if ((this.airNext -= dt) > 0) return;
    const A = this.L.air, flying = this.foes.filter(e => FOES[e.kind].air).length, max = this.boss ? 1 : A.max; this.airNext = A.every * rand(.75, 1.2); if (flying >= max) return;
    const kind = pick(A.kinds), side = Math.random() < .5 ? -1 : 1, x = this.p.x + side * 950;
    if (kind === 'jet') { this.jetWarn = { t: 1.3, side }; Sound.alarm(); this.later(1.3, () => { const e = this.spawn('jet', this.p.x + side * 950, clamp(this.p.y - 110, 60, 260)); e.face = -side; }); }
    else for (let i = 0; i < (kind === 'drone' ? 2 : 1); i++) this.spawn(kind, x + i * 60, rand(80, 220));
  }

  // ---------- projectiles ----------
  updateShots(dt) {
    const p = this.p, w = this.w;
    for (const s of this.shots) {
      s.t -= dt;
      if (s.kind === 'missile') {
        if (s.lock && (s.lock.hp <= 0 || s.lock.open)) s.lock = null;
        if (s.lock) { const o = s.lock, ty = o.kind && FOES[o.kind] ? o.y + this.cy(o) : o.kind ? o.y : o.y - 20; s.ang += clamp(angDiff(s.ang, Math.atan2(ty - s.y, o.x - s.x)), -5 * dt, 5 * dt); }
        const v = Math.min(620, Math.hypot(s.vx, s.vy) + 700 * dt); s.vx = Math.cos(s.ang) * v; s.vy = Math.sin(s.ang) * v; this.puff(s.x, s.y, '#e6e0d4', 4, .45);
      } else if (s.kind === 'bomb') s.vy += GRAV * dt;
      const steps = s.kind === 'gun' ? 2 : 1;
      for (let k = 0; k < steps && !s.dead; k++) {
        s.x += s.vx * dt / steps; s.y += s.vy * dt / steps;
        if (this.shotHits(s)) s.dead = true;
        else if (s.y > w.at(s.x)) { s.dead = true; if (s.kind === 'gun') { w.wet(s.x) ? this.splash(s.x, WATER, 2) : this.sparks(s.x, w.at(s.x), 2); } else this.blast(s, s.kind === 'bomb' ? 88 : 48); }
      }
      if (s.t <= 0) { if (s.kind === 'missile' && !s.dead) this.blast(s, 48); s.dead = true; }
    }
    this.shots = this.shots.filter(s => !s.dead);

    for (const s of this.eshots) {
      s.t -= dt;
      if (s.hp <= 0) { s.dead = true; this.boom(s.x, s.y, 24); this.score += 75; continue; }
      if (s.kind === 'missile') {
        s.v = Math.min(345, s.v + 160 * dt); if (p.dead <= 0) s.ang += clamp(angDiff(s.ang, Math.atan2(p.y - s.y, p.x - s.x)), -2.1 * dt, 2.1 * dt);
        s.vx = Math.cos(s.ang) * s.v; s.vy = Math.sin(s.ang) * s.v; this.puff(s.x, s.y, '#d8d3ca', 4, .6);
      } else if (s.kind === 'shell' || s.kind === 'bomb') s.vy += GRAV * dt;
      s.x += s.vx * dt; s.y += s.vy * dt;
      const near = p.dead <= 0 && Math.abs(s.x - p.x) < 40 && Math.abs(s.y - p.y) < 21;
      if (s.kind === 'flak') { if (s.t <= 0 || near) { s.dead = true; this.boom(s.x, s.y, 30, true); if (Math.hypot(s.x - p.x, s.y - p.y) < 58) this.hurt(8); } continue; }
      if (s.kind === 'bullet') {
        if (near) { s.dead = true; this.hurt(s.dmg); this.sparks(s.x, s.y, 4); }
        else if (s.civ) { const c = this.civs.find(c => (c.st === 'wait' || c.st === 'run') && Math.abs(c.x - s.x) < 7 && Math.abs(c.y - 11 - s.y) < 14); if (c) { this.loseCiv(c); s.dead = true; } }
        if (s.t <= 0 || s.y > w.at(s.x)) s.dead = true; continue;
      }
      if (near || s.y > w.at(s.x) || s.t <= 0) {
        s.dead = true; const r = s.kind === 'bomb' ? 62 : 46; this.boom(s.x, s.y, r);
        if (Math.hypot(s.x - p.x, s.y - p.y) < r + 22) this.hurt(s.kind === 'missile' ? 20 : s.dmg || 16);
        this.hitCivs(s.x, s.y, r * .6);
      }
    }
    this.eshots = this.eshots.filter(s => !s.dead);
    for (const c of this.crates) {
      c.t -= dt; const floor = w.at(c.x) - 12; if (c.y < floor) c.y = Math.min(floor, c.y + 48 * dt);
      if (p.dead <= 0 && Math.abs(c.x - p.x) < 52 && Math.abs(c.y - 10 - p.y) < 44) { c.t = 0; Sound.chime([72, 79]); if (c.kind === 'repair') { p.hull = Math.min(100, p.hull + 30); this.float(c.x, c.y - 30, 'Hull +30'); } else { p.missiles = Math.min(8, p.missiles + 3); p.bombs = Math.min(10, p.bombs + 3); this.float(c.x, c.y - 30, 'Ammo +3'); } }
    }
    this.crates = this.crates.filter(c => c.t > 0);
  }
  shotHits(s) {
    const inFoe = e => { if (e.hp <= 0) return false; const r = this.radius(e), y = e.y + this.cy(e); return Math.abs(s.x - e.x) < r && Math.abs(s.y - y) < (e.kind === 'boss' ? 46 : Math.max(13, r * .62)); };
    const e = this.foes.find(inFoe);
    if (e) { if (s.kind === 'gun') { this.harm(e, 1); this.sparks(s.x, s.y, 2); } else this.blast(s, s.kind === 'bomb' ? 88 : 48, e); return true; }
    const m = this.eshots.find(m => m.kind === 'missile' && Math.hypot(m.x - s.x, m.y - s.y) < 15); if (m) { m.hp -= s.dmg; return true; }
    const k = this.camps.find(k => !k.open && Math.abs(s.x - k.x) < 44 && s.y > k.y - 54 && s.y < k.y);
    if (k) { s.kind === 'gun' ? this.sparks(s.x, s.y, 3) : this.blast(s, 48); this.breach(k, s.dmg); return true; }
    return false;
  }
  harm(e, n) { e.hp -= n; e.flash = .07; }
  blast(s, r, direct) {
    this.boom(s.x, s.y, r); if (direct) this.harm(direct, s.dmg);
    for (const e of this.foes) if (e !== direct && e.hp > 0) { const gap = Math.hypot(e.x - s.x, e.y + this.cy(e) - s.y) - this.radius(e) * .6; if (gap < r) this.harm(e, s.dmg * (gap < r * .5 ? .8 : .45)); }
    for (const k of this.camps) if (!k.open && Math.hypot(k.x - s.x, k.y - 20 - s.y) < r + 20) this.breach(k, s.dmg);
    this.hitCivs(s.x, s.y, r * .55);
  }
  breach(k, n) {
    k.hp -= n; if (k.hp > 0 || k.open) return; k.open = true; this.boom(k.x, k.y - 20, 34); this.score += 200;
    for (let i = 0; i < k.n; i++) this.civs.push({ x: k.x + rand(-6, 6), y: k.y, st: 'wait', to: k.x + (i % 2 ? 1 : -1) * rand(48, 100), step: rand(0, 6), skin: pick(SKINS), t: rand(0, 6), safe: 1.6 });
    this.tip('open', 'They are out. Land beside them and hold still.', 5);
  }

  // ---------- hostages ----------
  hitCivs(x, y, r) { for (const c of this.civs) if ((c.st === 'wait' || c.st === 'run') && c.safe <= 0 && Math.hypot(c.x - x, c.y - 10 - y) < r) this.loseCiv(c); }
  loseCiv(c) { c.st = 'gone'; this.lost++; this.puff(c.x, c.y - 10, '#f2e3c0', 6, .5); this.say('Hostage hit. Keep fire away from them.', 3); }
  updateCivs(dt) {
    const p = this.p;
    for (const c of this.civs) {
      c.t += dt; c.safe -= dt; let to = c.to, speed = 46;
      if (c.st === 'wait' || c.st === 'run') {
        const call = p.landed && p.dead <= 0 && p.load < SEATS && !this.over && Math.abs(p.x - c.x) < 340 && Math.abs(p.y + SKID - c.y) < 60;
        c.st = call ? 'run' : 'wait'; if (call) { to = p.x; speed = 92; if (Math.abs(p.x - c.x) < 15) { c.st = 'gone'; p.load++; Sound.board(); if (p.load === SEATS) this.say('Cabin full. Fly them to a pad.', 3.5); else this.tip('load', 'Bring them to a pad with the red cross tent.', 4.5); continue; } }
      } else if (c.st === 'home') speed = 80;
      const dx = to - c.x; c.moving = Math.abs(dx) > 4;
      if (c.moving) { const nx = c.x + Math.sign(dx) * Math.min(Math.abs(dx), speed * dt); if (Math.abs(this.w.at(nx) - c.y) < 14) { c.x = nx; c.y = this.w.at(nx); c.step += dt * speed * .22; } else c.moving = false; }
      else if (c.st === 'home') c.st = 'gone';
    }
    this.civs = this.civs.filter(c => c.st !== 'gone');
  }
  updateGoal(dt) {
    if (this.hurtT > 0) this.hurtT -= dt; if (this.jetWarn && (this.jetWarn.t -= dt) <= 0) this.jetWarn = null;
    if (this.over) { this.overT += dt; return; }
    const quota = this.L.quota, held = this.camps.reduce((s, k) => s + (k.open ? 0 : k.n), 0), out = this.civs.filter(c => c.st !== 'home').length;
    if (this.saved + this.p.load + held + out < quota) { this.finish(false, 'Too many hostages were lost.'); return; }
    if (this.saved >= quota && !this.boss) {
      const B = this.L.boss, x = B.arena ? (B.arena[0] + B.arena[1]) / 2 : Math.min(this.L.width - 150, this.p.x + 1050), b = this.boss = this.spawn('boss', x, B.kind === 'kestrel' || B.kind === 'behemoth' ? 120 : undefined);
      b.art = B.kind; b.hp = B.hp; b.cool = 2.5; this.say(`Quota met. ${B.name} incoming: destroy it to finish the mission.`, 7); Sound.alarm();
    }
    if (this.boss && this.boss.hp <= 0) this.finish(true, `The ${this.L.boss.name} is down.`);
  }
  finish(won, why) {
    if (this.over) return; this.over = { won, why }; this.overT = 0;
    if (won) { this.score += Math.round(this.p.hull) * 10 + this.lives * 1000 + (this.saved === this.total ? 5000 : 0); this.p.safe = 99; Sound.chime([64, 67, 71, 76, 79]); } else Sound.chime([60, 56, 53, 48]);
  }

  // ---------- effects ----------
  add(o) { if (this.parts.length < 520) { o.T = o.t; this.parts.push(o); } }
  puff(x, y, col, r, t) { this.add({ k: 'smoke', x, y, vx: rand(-14, 14) + this.wind * .1, vy: rand(-34, -8), r, t: t * rand(.7, 1.2), col }); }
  sparks(x, y, n) { for (let i = 0; i < n; i++) this.add({ k: 'spark', x, y, vx: rand(-190, 190), vy: rand(-220, 40), r: 2, t: rand(.12, .35), col: '#ffd45e' }); }
  splash(x, y, n) { for (let i = 0; i < n; i++) this.add({ k: 'drop', x, y, vx: rand(-60, 60), vy: rand(-190, -50), r: rand(1.5, 3.5), t: rand(.4, .8), col: '#d8efe8' }); }
  float(x, y, text) { this.add({ k: 'text', x, y, vx: 0, vy: -34, t: 1.1, text }); }
  boom(x, y, r, soft) {
    if (this.w.wet(x) && y > WATER - 16) this.splash(x, WATER, 16);
    this.add({ k: 'ring', x, y, vx: 0, vy: 0, r, t: .28 });
    for (let i = 0; i < 5 + r / 9; i++) { const a = rand(0, TAU), v = rand(0, r * 1.5); this.add({ k: 'fire', x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 16, r: rand(.2, .42) * r, t: rand(.25, .6) }); }
    for (let i = 0; i < 3 + r / 16; i++) this.puff(x + rand(-r, r) * .4, y + rand(-r, r) * .3, '#2b282d', r * rand(.18, .34), 1.3);
    if (!soft) for (let i = 0; i < r / 10; i++) this.add({ k: 'chunk', x, y, vx: rand(-220, 220), vy: rand(-320, -60), r: rand(2, 5), t: rand(.6, 1.2), col: '#1c1b21' });
    const near = Math.abs(x - this.p.x); if (near < 800) { Sound.boom(soft ? r * .5 : r); if (!soft) this.shake = Math.min(14, Math.max(this.shake, r * .11 * (1 - near / 900))); }
  }
  updateParts(dt) {
    for (const q of this.parts) { q.t -= dt; q.x += q.vx * dt; q.y += q.vy * dt; if (q.k === 'spark' || q.k === 'drop' || q.k === 'chunk') { q.vy += 520 * dt; if (q.k === 'chunk' && q.y > this.w.at(q.x)) { q.vy *= -.4; q.vx *= .6; q.y = this.w.at(q.x); } } }
    this.parts = this.parts.filter(q => q.t > 0);
  }

  // ---------- drawing ----------
  draw(c, V) {
    const { L, w, p, t } = this, cam = this.cam, seen = (x, m) => x > cam - m && x < cam + V + m;
    const sx = REDUCED ? 0 : rand(-1, 1) * this.shake, sy = REDUCED ? 0 : rand(-1, 1) * this.shake;
    c.save(); drawBackdrop(c, L, cam, V, t); c.translate(-cam + sx, sy);
    for (const q of w.props) if (seen(q.x, 120) && q.kind !== 'fern') drawProp(c, q, L);
    drawGround(c, w, cam, V, t);
    for (const q of w.props) if (seen(q.x, 60) && q.kind === 'fern') drawProp(c, q, L);
    const at = (x, y, sx, rot, fn) => { c.save(); c.translate(x, y); if (rot) c.rotate(rot); if (sx !== 1) c.scale(sx, 1); fn(); c.restore(); };
    for (const k of this.pads) if (seen(k.x, 200)) at(k.x, k.y, 1, 0, () => drawPad(c, k.home, t));
    for (const k of this.camps) if (seen(k.x, 100)) at(k.x, k.y, 1, 0, () => drawCamp(c, k, L.id, t));
    for (const k of this.crates) if (k.t > 4 || Math.sin(t * 18) > 0) at(k.x, k.y, 1, 0, () => drawCrate(c, k.kind));
    for (const e of this.foes) if (seen(e.x, 230)) this.drawFoe(c, e, at);
    for (const o of this.civs) if (seen(o.x, 20)) at(o.x, o.y, 1, 0, () => drawPerson(c, { step: o.moving ? o.step : 0, wave: o.st === 'wait' && !o.moving ? o.t * 9 : 0, color: '#ffc93c', skin: o.skin }));
    if (p.dead <= 0 && L.night) this.spotlight(c);
    if (!p.crashed && !(p.safe > 0 && p.safe < 90 && Math.sin(t * 26) > .3)) { const s = Math.abs(p.turn) < .2 ? .2 * (p.turn < 0 ? -1 : 1) : p.turn; at(p.x, p.y + (p.landed ? 0 : Math.sin(t * 3) * 1.6), s, p.tilt, () => drawRescueHeli(c, p.spin, p.gun - p.tilt * p.face, p.load)); }
    this.drawShots(c, at);
    if (L.id === 'sea') drawSea(c, w, cam, V, t);
    this.drawParts(c, cam, V);
    if (this.target && p.dead <= 0) { const { x, y } = this.target, r = 17 + Math.sin(t * 9) * 2; c.strokeStyle = '#fff'; c.lineWidth = 2; for (let i = 0; i < 4; i++) { c.beginPath(); c.arc(x, y, r, i * Math.PI / 2 + .35, i * Math.PI / 2 + 1.2); c.stroke(); } }
    c.restore();
    Weather.draw(c, L, V, this.wind);
    if (this.hurtT > 0) { const g = c.createRadialGradient(V / 2, H / 2, H * .4, V / 2, H / 2, V * .62); g.addColorStop(0, '#e2261c00'); g.addColorStop(1, '#e2261c99'); c.fillStyle = g; c.fillRect(0, 0, V, H); }
  }
  spotlight(c) {
    const p = this.p, a = Math.PI / 2 - p.face * .75, x = p.x + p.face * 30, y = p.y + 14, len = 330, g = c.createLinearGradient(x, y, x + Math.cos(a) * len, y + Math.sin(a) * len);
    g.addColorStop(0, '#fff2c870'); g.addColorStop(1, '#fff2c800'); c.globalCompositeOperation = 'lighter'; c.fillStyle = g;
    c.beginPath(); c.moveTo(x, y); c.lineTo(x + Math.cos(a - .2) * len, y + Math.sin(a - .2) * len); c.lineTo(x + Math.cos(a + .2) * len, y + Math.sin(a + .2) * len); c.fill(); c.globalCompositeOperation = 'source-over';
  }
  drawFoe(c, e, at) {
    const slope = e.kind === 'tank' || e.kind === 'sam' ? Math.atan2(this.w.at(e.x + 20) - this.w.at(e.x - 20), 40) : 0;
    const m = { ...e, aim: e.face < 0 ? Math.PI - e.aim : e.aim, x: e.x * e.face }, tilt = FOES[e.kind].air && e.kind !== 'jet' ? clamp(e.vx / 900, -.3, .3) : slope;
    if (e.flash > 0) c.filter = e.kind === 'boss' ? 'brightness(1.25)' : 'brightness(2.2)';
    at(e.x, e.y, e.face || 1, tilt, () => {
      if (e.kind === 'boss') BOSS_ART[e.art](c, m);
      else if (e.kind === 'soldier') drawPerson(c, { step: e.moving ? e.t * 9 : 0, color: '#3a3f4a', skin: '#c99a78', rifle: m.aim });
      else if (e.kind === 'tank') drawTank(c, m); else if (e.kind === 'aa') drawAA(c, m); else if (e.kind === 'sam') drawSam(c, m); else if (e.kind === 'boat') drawBoat(c, m);
      else if (e.kind === 'heli') drawGunship(c, e.spin); else if (e.kind === 'jet') drawJet(c); else drawDrone(c, e.spin, e.t);
    });
    c.filter = 'none';
  }
  drawShots(c, at) {
    c.lineCap = 'round';
    for (const s of this.shots) {
      if (s.kind === 'gun') { c.strokeStyle = '#fff0a8'; c.lineWidth = 3; c.beginPath(); c.moveTo(s.x, s.y); c.lineTo(s.x - s.vx * .022, s.y - s.vy * .022); c.stroke(); }
      else at(s.x, s.y, 1, Math.atan2(s.vy, s.vx), () => s.kind === 'missile' ? drawMissile(c, '#e23d1c') : drawBomb(c));
    }
    for (const s of this.eshots) {
      if (s.kind === 'bullet') { disc(c, s.x, s.y, 5, '#e0203c'); disc(c, s.x, s.y, 2.6, '#ffe0d0'); }
      else if (s.kind === 'flak') { disc(c, s.x, s.y, 5, '#1a1c22'); disc(c, s.x, s.y, 2.5, '#ff9a3c'); }
      else if (s.kind === 'shell') { disc(c, s.x, s.y, 7, '#e0203c'); disc(c, s.x, s.y, 4, '#ffd9a0'); }
      else at(s.x, s.y, 1, Math.atan2(s.vy, s.vx), () => s.kind === 'missile' ? drawMissile(c, '#c81e3a') : drawBomb(c));
    }
  }
  drawParts(c, cam, V) {
    for (const q of this.parts) {
      if (q.x < cam - 90 || q.x > cam + V + 90) continue; const k = q.t / q.T;
      if (q.k === 'smoke') { c.globalAlpha = k * .55; disc(c, q.x, q.y, q.r * (1.9 - k), q.col); }
      else if (q.k === 'fire') { c.globalAlpha = Math.min(1, k * 1.6); disc(c, q.x, q.y, q.r * (.5 + k * .6), k > .66 ? '#fff3c4' : k > .33 ? '#ffb02e' : '#e2491c'); }
      else if (q.k === 'ring') { c.globalAlpha = k; c.strokeStyle = '#fff6dc'; c.lineWidth = 5 * k; c.beginPath(); c.arc(q.x, q.y, q.r * (1.2 - k), 0, TAU); c.stroke(); }
      else if (q.k === 'flash') { c.globalAlpha = 1; disc(c, q.x, q.y, q.r, '#fff0a8'); }
      else if (q.k === 'text') { c.globalAlpha = Math.min(1, k * 2); c.font = `700 18px ${FONT}`; c.textAlign = 'center'; c.lineWidth = 4; c.strokeStyle = L_INK; c.strokeText(q.text, q.x, q.y); c.fillStyle = '#fff'; c.fillText(q.text, q.x, q.y); }
      else { c.globalAlpha = Math.min(1, k * 2); c.fillStyle = q.col; c.fillRect(q.x - q.r / 2, q.y - q.r / 2, q.r, q.r); }
    }
    c.globalAlpha = 1;
  }
}
const SKINS = ['#f0c8a0', '#c68e62', '#8d5a3a', '#e2b48a'];
const L_INK = '#14151a';
const FONT = '"Saira Semi Condensed", "Arial Narrow", sans-serif';

// ---------- heads-up display ----------
function drawHud(c, g, V) {
  const p = g.p, L = g.L;
  const text = (s, x, y, size, align = 'left', col = '#fff', w = 700) => { c.font = `${w} ${size}px ${FONT}`; c.textAlign = align; c.textBaseline = 'alphabetic'; c.lineJoin = 'round'; c.lineWidth = size * .24; c.strokeStyle = L_INK + 'dd'; c.strokeText(s, x, y); c.fillStyle = col; c.fillText(s, x, y); };
  // hull and spare choppers
  c.fillStyle = L_INK + 'cc'; c.beginPath(); c.roundRect(16, 16, 196, 20, 5); c.fill();
  c.fillStyle = p.hull > 55 ? '#f6ecd4' : p.hull > 28 ? '#ffb02e' : '#ff3d2e'; c.beginPath(); c.roundRect(19, 19, Math.max(0, 190 * p.hull / 100), 14, 3); c.fill();
  text(`Hull ${Math.ceil(p.hull)}`, 24, 31, 13, 'left', '#fff');
  for (let i = 0; i < g.lives; i++) { c.save(); c.translate(32 + i * 32, 56); c.scale(.28, .28); drawRescueHeli(c, 0, 0, 0); c.restore(); }
  // weapons
  for (const [i, n, max, fn] of [[0, p.missiles, 8, () => drawMissileIcon(c)], [1, p.bombs, 10, () => drawBomb(c)]]) { c.save(); c.translate(34, 86 + i * 26); fn(); c.restore(); text(`${n}`, 56, 92 + i * 26, 18, 'left', n ? '#fff' : '#ff6a55'); text(`/ ${max}`, 80, 92 + i * 26, 13, 'left', '#ffffffc0', 500); }
  // rescue tally and score
  text(`${g.saved} of ${L.quota} rescued`, V - 18, 36, 24, 'right', g.saved >= L.quota ? '#9dffba' : '#ffc93c');
  text(g.score.toLocaleString('en-US'), V - 18, 60, 17, 'right');
  for (let i = 0; i < SEATS; i++) { const x = V - 25 - (SEATS - 1 - i) * 15, on = i < p.load; c.globalAlpha = on ? 1 : .55; disc(c, x, 76, 3.6, on ? '#ffc93c' : L_INK); c.fillStyle = on ? '#ffc93c' : L_INK; c.beginPath(); c.roundRect(x - 4.5, 81, 9, 11, 3); c.fill(); } c.globalAlpha = 1;
  // map strip
  const mw = Math.min(300, V - 520), mx = V / 2 - mw / 2, m = x => mx + x / L.width * mw;
  if (mw > 120) {
    c.fillStyle = L_INK + 'cc'; c.beginPath(); c.roundRect(mx - 8, 16, mw + 16, 22, 5); c.fill(); c.fillStyle = '#ffffff40'; c.fillRect(mx, 30, mw, 2);
    c.fillStyle = '#ffffff2c'; c.fillRect(m(g.cam), 18, V / L.width * mw, 18);
    for (const k of g.pads) { c.fillStyle = '#f6ecd4'; c.fillRect(m(k.x) - 5, 28, 10, 4); }
    for (const k of g.camps) { const wait = g.civs.some(o => o.st !== 'home' && Math.abs(o.x - k.x) < 400); if (!k.open || wait) { c.fillStyle = '#ffc93c'; c.fillRect(m(k.x) - 3, k.open ? 24 : 22, 6, k.open ? 6 : 9); } }
    if (g.boss && g.boss.hp > 0) disc(c, m(g.boss.x), 26, 5, '#ff3d2e');
    poly(c, [m(p.x) - 5 * p.face, 21, m(p.x) + 7 * p.face, 26, m(p.x) - 5 * p.face, 31], '#fff');
  }
  if (g.boss && g.boss.hp > 0) { const w = Math.min(460, V * .5), x = V / 2 - w / 2; c.fillStyle = L_INK + 'cc'; c.beginPath(); c.roundRect(x, 50, w, 12, 4); c.fill(); c.fillStyle = '#ff3d2e'; c.fillRect(x + 2, 52, (w - 4) * g.boss.hp / L.boss.hp, 8); text(L.boss.name, V / 2, 80, 16, 'center'); }
  if (g.boss && g.boss.hp > 0 && (g.boss.x < g.cam || g.boss.x > g.cam + V)) edge(c, V, g.boss.x > g.cam ? 1 : -1, 250, '#ff3d2e');
  if (g.jetWarn && Math.sin(g.t * 20) > -.3) { edge(c, V, g.jetWarn.side, 180, '#ffb02e'); text('Jet', g.jetWarn.side > 0 ? V - 60 : 60, 186, 18, g.jetWarn.side > 0 ? 'right' : 'left', '#ffb02e'); }
  if (g.msgs[0]) { c.globalAlpha = Math.min(1, g.msgs[0].t * 2); text(g.msgs[0].text, V / 2, 118, 21, 'center', '#fff', 600); c.globalAlpha = 1; }
  if (g.onPad && (p.hull < 100 || p.missiles < 8 || p.bombs < 10 || p.load)) text(p.load ? 'Unloading' : 'Repairing and rearming', p.x - g.cam, p.y - 52, 15, 'center', '#9dffba');
}
function drawMissileIcon(c) { poly(c, [-12, -3, 6, -3, 12, 0, 6, 3, -12, 3], '#efe9d8', '#1a1c22', 1); poly(c, [-12, -3, -16, -7, -7, -3], '#e23d1c'); poly(c, [-12, 3, -16, 7, -7, 3], '#e23d1c'); }
function edge(c, V, side, y, col) { const x = side > 0 ? V - 18 : 18; poly(c, [x, y, x - side * 26, y - 15, x - side * 26, y + 15], col, '#14151a', 2); }
