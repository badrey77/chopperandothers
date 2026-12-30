// Input, main loop, menus and saved progress.
{
  const $ = id => document.getElementById(id);
  const cv = $('screen'), ctx = cv.getContext('2d');
  let mode = 'menu', game = null, demo = null, chosen = 0, V = 960, scale = 1, last = 0, acc = 0;

  // ---------- saved progress (per browser) ----------
  let save = { open: 1, best: {}, diff: 1, muted: false };
  try { save = { ...save, ...JSON.parse(localStorage.getItem('chopper-save') || '{}') }; } catch { /* storage unavailable */ }
  const store = () => { try { localStorage.setItem('chopper-save', JSON.stringify(save)); } catch { /* storage unavailable */ } };

  // ---------- canvas sizing: 540 units tall, width follows the window ----------
  function resize() {
    const w = innerWidth, h = innerHeight, aspect = clamp(w / h, 1.45, 2.3), dpr = Math.min(devicePixelRatio || 1, 2);
    const ch = Math.min(h, w / aspect), cw = ch * aspect; V = Math.round(H * aspect); scale = ch * dpr / H;
    cv.width = Math.round(cw * dpr); cv.height = Math.round(ch * dpr); cv.style.width = cw + 'px'; cv.style.height = ch + 'px';
  }
  addEventListener('resize', resize); resize();

  // ---------- input ----------
  const keys = new Set(), touch = { x: 0, y: 0, fire: false, missile: false, bomb: false };
  const MAP = { ArrowLeft: 'l', KeyA: 'l', ArrowRight: 'r', KeyD: 'r', ArrowUp: 'u', KeyW: 'u', ArrowDown: 'd', KeyS: 'd', Space: 'fire', KeyJ: 'fire', KeyX: 'missile', KeyK: 'missile', KeyC: 'bomb', KeyL: 'bomb' };
  addEventListener('keydown', e => {
    if (e.code === 'KeyM' && !e.repeat) toggleMute();
    if ((e.code === 'Escape' || e.code === 'KeyP') && !e.repeat) { if (mode === 'play') pause(); else if (mode === 'pause') resume(); }
    if (mode === 'play' && MAP[e.code]) { keys.add(MAP[e.code]); e.preventDefault(); }
  });
  addEventListener('keyup', e => keys.delete(MAP[e.code]));
  addEventListener('blur', () => { keys.clear(); if (mode === 'play') pause(); });
  document.addEventListener('visibilitychange', () => { if (document.hidden && mode === 'play') pause(); });

  let padStart = false;
  function readInput() {
    const i = { x: (keys.has('r') ? 1 : 0) - (keys.has('l') ? 1 : 0) + touch.x, y: (keys.has('d') ? 1 : 0) - (keys.has('u') ? 1 : 0) + touch.y, fire: keys.has('fire') || touch.fire, missile: keys.has('missile') || touch.missile, bomb: keys.has('bomb') || touch.bomb };
    let gp = null; try { gp = [...(navigator.getGamepads?.() || [])].find(Boolean); } catch { /* blocked in this frame */ }
    if (gp) { const b = n => gp.buttons[n]?.pressed, dz = v => Math.abs(v) > .18 ? v : 0; i.x += dz(gp.axes[0] || 0) + (b(15) ? 1 : 0) - (b(14) ? 1 : 0); i.y += dz(gp.axes[1] || 0) + (b(13) ? 1 : 0) - (b(12) ? 1 : 0); i.fire ||= b(0) || b(7); i.missile ||= b(2) || b(5); i.bomb ||= b(1) || b(4); if (b(9) && !padStart) pause(); padStart = b(9); }
    i.x = clamp(i.x, -1, 1); i.y = clamp(i.y, -1, 1); return i;
  }
  // touch: drag anywhere on the left half to steer
  const stick = $('stick'); let sid = null, sx = 0, sy = 0;
  addEventListener('pointerdown', e => { if (e.pointerType === 'mouse') return; document.body.classList.add('touch'); if (mode !== 'play' || e.target.closest('button') || e.clientX > innerWidth * .55) return; sid = e.pointerId; sx = e.clientX; sy = e.clientY; stick.style.cssText = `display:block;left:${sx}px;top:${sy}px`; });
  addEventListener('pointermove', e => { if (e.pointerId !== sid) return; const dx = e.clientX - sx, dy = e.clientY - sy, d = Math.hypot(dx, dy) || 1, k = Math.min(1, d / 48); touch.x = dx / d * k; touch.y = dy / d * k; stick.firstElementChild.style.transform = `translate(${touch.x * 40}px,${touch.y * 40}px)`; });
  const drop = e => { if (e.pointerId === sid) { sid = null; touch.x = touch.y = 0; stick.style.display = 'none'; stick.firstElementChild.style.transform = ''; } };
  addEventListener('pointerup', drop); addEventListener('pointercancel', drop);
  for (const b of document.querySelectorAll('[data-hold]')) { const k = b.dataset.hold; b.addEventListener('pointerdown', e => { e.preventDefault(); touch[k] = true; }); for (const n of ['pointerup', 'pointercancel', 'pointerleave']) b.addEventListener(n, () => { touch[k] = false; }); }
  cv.addEventListener('contextmenu', e => e.preventDefault());

  // ---------- screens ----------
  function show(m) { mode = m; document.body.dataset.mode = m; keys.clear(); Object.assign(touch, { x: 0, y: 0, fire: false, missile: false, bomb: false }); acc = 0; }
  function pause() { show('pause'); $('resume').focus(); }
  function resume() { show('play'); }
  function start(i) {
    Sound.start(); Sound.root = LEVELS[i].root; Sound.playing = true; Sound.step = 0; chosen = i;
    game = new Game(i, save.diff); game.follow(V, 0); show('play'); document.activeElement?.blur();
  }
  function menu() { game = null; Sound.playing = false; Sound.rotor(false, 0); select(chosen); show('menu'); }
  function debrief() {
    const g = game, won = g.over.won, L = g.L, best = save.best[L.id] || 0, all = g.saved === g.total, record = won && g.score > best;
    if (won) { save.open = Math.max(save.open, Math.min(LEVELS.length, g.index + 2)); if (record) save.best[L.id] = g.score; store(); }
    $('d-title').textContent = won ? (g.index === LEVELS.length - 1 ? 'Campaign complete' : 'Mission complete') : 'Mission failed';
    $('d-why').textContent = g.over.why + (won && all ? ' Everyone came home.' : '');
    const mm = Math.floor(g.t / 60), ss = String(Math.floor(g.t % 60)).padStart(2, '0');
    $('d-stats').innerHTML = [['Rescued', `${g.saved} of ${g.total}`], ['Lost', g.lost], ['Enemies destroyed', g.kills], ['Time', `${mm}:${ss}`], [record ? 'Score, new best' : 'Score', g.score.toLocaleString('en-US')]].map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join('');
    const more = won && g.index < LEVELS.length - 1; $('next').hidden = !more; $('again').textContent = won ? 'Play again' : 'Try again';
    Sound.playing = false; Sound.rotor(false, 0); show('debrief'); (more ? $('next') : $('again')).focus();
  }
  function select(i) {
    chosen = i; const L = LEVELS[i], locked = i >= save.open;
    demo = new Game(i, 1); demo.p.landed = false; demo.p.x = 700 + V / 2; demo.p.y = 235; demo.msgs = []; demo.follow(V, 0);
    $('m-name').textContent = L.name; $('m-brief').textContent = L.brief; $('m-goal').textContent = locked ? `Finish ${LEVELS[i - 1].name} to unlock this mission.` : `Rescue ${L.quota} hostages, then destroy the ${L.boss.name}.${save.best[L.id] ? ` Best score ${save.best[L.id].toLocaleString('en-US')}.` : ''}`;
    $('fly').disabled = locked;
    document.querySelectorAll('#missions button').forEach((b, k) => { b.setAttribute('aria-pressed', k === i); b.classList.toggle('locked', k >= save.open); b.querySelector('small').textContent = k >= save.open ? 'Locked' : LEVELS[k].place; });
  }
  function toggleMute() { save.muted = !save.muted; store(); Sound.setMuted(save.muted); drawMute(); }
  function drawMute() { for (const b of document.querySelectorAll('.mute')) b.textContent = save.muted ? 'Sound off' : 'Sound on'; }
  function drawDiff() { document.querySelectorAll('#diff button').forEach((b, i) => b.setAttribute('aria-pressed', i === save.diff)); }

  // mission posters are painted by the same code as the levels
  function poster(canvas, L) {
    const c = canvas.getContext('2d'); c.scale(canvas.height / H, canvas.height / H); const w = canvas.width / canvas.height * H;
    drawSky(c, L, w); getLayers(L).forEach((l, i) => c.drawImage(l, -[330, 420, 300][i], 0, PERIOD, H));
    c.save(); c.translate(w * .5, 215); c.rotate(.12); c.scale(2.3, 2.3); drawRescueHeli(c, .3, .2, 3); c.restore();
  }
  $('missions').innerHTML = LEVELS.map(L => `<button type="button"><canvas width="360" height="200"></canvas><span><b>${L.name}</b><small></small></span></button>`).join('');
  document.querySelectorAll('#missions button').forEach((b, i) => { b.addEventListener('click', () => select(i)); b.addEventListener('dblclick', () => { if (i < save.open) start(i); }); });
  $('diff').innerHTML = DIFFS.map(d => `<button type="button">${d.name}</button>`).join('');
  document.querySelectorAll('#diff button').forEach((b, i) => b.addEventListener('click', () => { save.diff = i; store(); drawDiff(); }));
  $('fly').addEventListener('click', () => start(chosen)); $('resume').addEventListener('click', resume); $('restart').addEventListener('click', () => start(game.index));
  $('quit').addEventListener('click', menu); $('back').addEventListener('click', menu); $('again').addEventListener('click', () => start(game.index)); $('next').addEventListener('click', () => start(game.index + 1)); $('hold').addEventListener('click', pause);
  document.querySelectorAll('.mute').forEach(b => b.addEventListener('click', toggleMute));

  // ---------- loop ----------
  const DT = 1 / 60;
  function frame(now) {
    const dt = Math.min(.1, (now - last) / 1000 || 0); last = now;
    ctx.setTransform(scale, 0, 0, scale, 0, 0);
    if (mode === 'menu') {
      const d = demo, p = d.p, dx = REDUCED ? 0 : 70 * dt; d.t += dt; p.spin += dt * 34; d.wind = 0;
      p.x += dx; if (p.x > d.L.width - V) p.x = 700 + V / 2; p.y = 215 + Math.sin(d.t * .8) * 16; p.tilt = .13; d.cam = p.x - V * .7;
      d.foes = []; Weather.update(dt, d.L, V, dx, 0); d.draw(ctx, V);
    } else if (game) {
      if (mode === 'play') {
        acc += dt; const inp = readInput(); let n = 0;
        while (acc >= DT && n++ < 6) { acc -= DT; game.update(DT, inp); }
        game.follow(V, dt); Weather.update(dt, game.L, V, game.camDx, game.wind);
        Sound.rotor(game.p.dead <= 0, Math.min(1, Math.hypot(game.p.vx, game.p.vy) / 300)); Sound.music(!!game.boss);
        if (game.over && game.overT > (game.over.won ? 3.4 : 2)) debrief();
      } else Sound.rotor(false, 0);
      game.draw(ctx, V); if (mode !== 'debrief') drawHud(ctx, game, V);
    }
    requestAnimationFrame(frame);
  }
  Sound.muted = save.muted; drawMute(); drawDiff(); select(Math.min(save.open, LEVELS.length) - 1); show('menu');
  requestAnimationFrame(frame);
  document.querySelectorAll('#missions canvas').forEach((k, i) => setTimeout(() => poster(k, LEVELS[i]), 30 + i * 60));
  window.Chopper = { get game() { return game; }, start };   // handy in the console
}
