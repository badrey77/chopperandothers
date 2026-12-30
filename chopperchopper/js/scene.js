// Landscapes: parallax backdrops, terrain, props and weather.
const PERIOD = 1600;                 // backdrop layers repeat every 1600 units
const PARALLAX = [.1, .26, .5];

// ---------- periodic shapes so layers tile without a seam ----------
function waves(R, base, amps) {
  const ph = amps.map(() => R() * TAU);
  return x => amps.reduce((y, a, k) => y + a * Math.sin(TAU * (k + 1) * x / PERIOD + ph[k]), base);
}
function fillUnder(c, f, color, step = 3) {
  c.fillStyle = color; c.beginPath(); c.moveTo(0, H);
  for (let x = 0; x <= PERIOD; x += step) c.lineTo(x, f(x));
  c.lineTo(PERIOD, H); c.fill();
}
function wrapped(c, x, reach, fn) {        // draw again on the other side if it crosses the seam
  for (const o of [-PERIOD, 0, PERIOD]) if (x + o + reach > 0 && x + o - reach < PERIOD) { c.save(); c.translate(x + o, 0); fn(); c.restore(); }
}
function mist(c, color, top, bottom, alpha) {
  const g = c.createLinearGradient(0, top, 0, bottom);
  g.addColorStop(0, color + '00'); g.addColorStop(1, color + Math.round(alpha * 255).toString(16).padStart(2, '0'));
  c.globalCompositeOperation = 'source-atop'; c.fillStyle = g; c.fillRect(0, top, PERIOD, H - top);
  c.globalCompositeOperation = 'source-over';
}
// Overlapping peaks: lit left face, shaded right face, ragged snow line.
function peaks(c, R, count, hi, lo, foot, lit, shade, snowLit, snowShade) {
  const list = Array.from({ length: count }, (_, i) => ({ x: (i + R.range(.1, .9)) * PERIOD / count, y: R.range(hi, lo), seed: R() * 1e6 })).sort((a, b) => a.y - b.y);
  for (const p of list) wrapped(c, p.x, 420, () => {
    const S = rng(p.seed), h = foot - p.y, wl = h * S.range(.85, 1.2), wr = h * S.range(.85, 1.2), n = 7;
    const edge = w => Array.from({ length: n + 1 }, (_, i) => { const t = i / n; return [w * t + (i && i < n ? S.range(-.05, .05) * h : 0), p.y + h * t]; });
    const left = edge(-wl), right = edge(wr), spine = edge(S.range(-.15, .2) * h);
    const face = (side, col) => poly(c, [...side.flat(), ...[...spine].reverse().flat()], col);
    face(left, lit); face(right, shade);
    const cap = (side, col) => {             // follow the edge down two notches, then zigzag back to the spine
      const k = 3, [ex, ey] = side[k], [sx, sy] = spine[k], pts = side.slice(0, k + 1).flat();
      for (let i = 1; i < 6; i++) pts.push(lerp(ex, sx, i / 6), lerp(ey, sy, i / 6) + (i % 2 ? -.12 : .07) * h * S.range(.7, 1.2));
      poly(c, [...pts, ...spine.slice(0, k + 1).reverse().flat()], col);
    };
    cap(left, snowLit); cap(right, snowShade);
  });
}
function palmShape(c, s, lean) {
  c.lineWidth = 7 * s; c.lineCap = 'round';
  c.beginPath(); c.moveTo(0, 0); c.quadraticCurveTo(lean * .2, -70 * s, lean, -130 * s); c.stroke();
  c.save(); c.translate(lean, -130 * s);
  for (let i = 0; i < 9; i++) {
    const a = -Math.PI + i * Math.PI / 8, r = 62 * s, ex = Math.cos(a) * r, ey = Math.sin(a) * r * .55 + 26 * s;
    c.beginPath(); c.moveTo(0, 0); c.quadraticCurveTo(ex * .6, ey - 34 * s, ex, ey); c.quadraticCurveTo(ex * .5, ey - 16 * s, 0, 5 * s); c.fill();
  }
  c.restore();
}
function pineShape(c, s) {
  c.beginPath(); c.moveTo(0, -78 * s);
  for (let i = 1; i <= 4; i++) { c.lineTo(i * 6.5 * s, (-78 + i * 18) * s); c.lineTo(i * 3.6 * s, (-78 + i * 18) * s); }
  c.lineTo(3 * s, 0); c.lineTo(-3 * s, 0);
  for (let i = 4; i >= 1; i--) { c.lineTo(-i * 3.6 * s, (-78 + i * 18) * s); c.lineTo(-i * 6.5 * s, (-78 + i * 18) * s); }
  c.fill();
}
function rigShape(c, s) {
  c.fillRect(-60 * s, -60 * s, 120 * s, 12 * s);
  for (const x of [-52, -18, 14, 46]) c.fillRect(x * s, -50 * s, 6 * s, 80 * s);
  c.fillRect(-46 * s, -84 * s, 34 * s, 26 * s); c.fillRect(20 * s, -76 * s, 30 * s, 18 * s);
  c.beginPath(); c.moveTo(-8 * s, -60 * s); c.lineTo(3 * s, -138 * s); c.lineTo(14 * s, -60 * s); c.fill();
}

// ---------- backdrop painters: far, middle, near ----------
const BACKDROPS = {
  jungle: [
    (c, R) => {
      const f = waves(R, 330, [28, 34, 16, 12, 6]);
      wrapped(c, 520, 170, () => {        // overgrown temple
        c.fillStyle = '#4a846c';
        for (let i = 0; i < 6; i++) c.fillRect(-120 + i * 20, 330 - i * 22, 240 - i * 40, 60);
        c.fillRect(-22, 186, 44, 40); c.fillStyle = '#86b98c'; c.fillRect(-7, 200, 14, 26); c.fillRect(-9, 226, 18, 104);
      });
      fillUnder(c, f, '#5d977b');
      mist(c, '#a9bd84', 270, 460, .85);
    },
    (c, R) => {
      const f = waves(R, 385, [16, 14, 12, 8]);
      fillUnder(c, f, '#2f6650');
      for (let x = 0; x < PERIOD; x += 17) {
        const y = f(x), r = R.range(16, 34), dy = R.range(-12, 8);
        wrapped(c, x, 40, () => { c.fillStyle = '#2f6650'; c.beginPath(); c.arc(0, y + dy, r, 0, TAU); c.fill(); c.fillStyle = '#417d5c'; c.beginPath(); c.arc(-r * .25, y + dy - r * .3, r * .55, 0, TAU); c.fill(); });
      }
      for (let i = 0; i < 9; i++) { const x = R.range(0, PERIOD), s = R.range(.6, .95), l = R.range(-24, 24); wrapped(c, x, 90, () => { c.translate(0, f(x) + 10); c.fillStyle = c.strokeStyle = '#285a48'; palmShape(c, s, l); }); }
      mist(c, '#8fae7a', 360, 520, .6);
    },
    (c, R) => {
      const f = waves(R, 440, [8, 10, 6, 6]);
      fillUnder(c, f, '#17402f');
      for (let x = 0; x < PERIOD; x += 14) { const y = f(x), r = R.range(12, 28); wrapped(c, x, 30, () => { c.fillStyle = '#17402f'; c.beginPath(); c.arc(0, y, r, 0, TAU); c.fill(); c.fillStyle = '#20533a'; c.beginPath(); c.arc(-4, y - r * .4, r * .45, 0, TAU); c.fill(); }); }
      for (let i = 0; i < 11; i++) { const x = i * 145 + R.range(0, 80), s = R.range(.9, 1.5), l = R.range(-40, 40); wrapped(c, x, 140, () => { c.translate(0, f(x) + 14); c.fillStyle = c.strokeStyle = '#12362a'; palmShape(c, s, l); }); }
    }
  ],
  desert: [
    (c, R) => {
      for (let i = 0; i < 7; i++) {
        const x = i * 228 + R.range(0, 90), w = R.range(50, 130), top = R.range(215, 310);
        wrapped(c, x, 230, () => {
          c.fillStyle = '#d5743f'; c.beginPath(); c.moveTo(-w - 45, 430); c.lineTo(-w, top + 45); c.lineTo(-w * .92, top); c.lineTo(w * .9, top + 4); c.lineTo(w, top + 50); c.lineTo(w + 50, 430); c.fill();
          c.fillStyle = '#c1612f'; c.beginPath(); c.moveTo(w * .25, top + 2); c.lineTo(w * .9, top + 4); c.lineTo(w, top + 50); c.lineTo(w + 50, 430); c.lineTo(w * .4, 430); c.fill();
          c.fillStyle = '#e48f55'; for (let k = 0; k < 3; k++) c.fillRect(-w * .93, top + 14 + k * 17, w * 1.1, 4);
        });
      }
      fillUnder(c, waves(R, 400, [10, 12, 6]), '#e39a58');
      mist(c, '#f6cd8a', 250, 450, .75);
    },
    (c, R) => dunes(c, waves(R, 405, [22, 20, 10]), '#e5a45c', '#c97c3e'),
    (c, R) => {
      const f = waves(R, 440, [14, 18, 9]);
      wrapped(c, 900, 160, () => {        // rock arch
        c.fillStyle = '#9c4a2a'; c.beginPath(); c.moveTo(-130, 470); c.quadraticCurveTo(-120, 300, -20, 290); c.quadraticCurveTo(110, 285, 130, 470); c.lineTo(72, 470); c.quadraticCurveTo(66, 342, -6, 340); c.quadraticCurveTo(-62, 345, -66, 470); c.fill();
        c.fillStyle = '#b75f36'; c.beginPath(); c.moveTo(-130, 470); c.quadraticCurveTo(-120, 300, -20, 290); c.quadraticCurveTo(-92, 320, -98, 470); c.fill();
      });
      dunes(c, f, '#d38c48', '#a9602f');
    }
  ],
  mountain: [
    (c, R) => { peaks(c, R, 9, 165, 290, 480, '#93a6cc', '#7488b4', '#fbfcff', '#c9d6ec'); mist(c, '#d6dcea', 230, 450, .85); },
    (c, R) => { peaks(c, R, 11, 285, 380, 520, '#61779f', '#4a5f88', '#eef3ff', '#afc0dc'); mist(c, '#b9c6de', 320, 500, .6); },
    (c, R) => {
      const f = waves(R, 440, [18, 16, 10, 6]);
      for (let x = 0; x < PERIOD; x += 13) { const s = R.range(.7, 1.4), y = f(x) + 12, tone = pickBy(R, ['#263a56', '#2d4563', '#1f3049']); wrapped(c, x, 40, () => { c.translate(0, y); c.fillStyle = tone; pineShape(c, s); c.fillStyle = '#dfe8f6'; c.beginPath(); c.moveTo(0, -78 * s); c.lineTo(6 * s, -61 * s); c.lineTo(-7 * s, -58 * s); c.fill(); }); }
      fillUnder(c, f, '#e3ebf7');
      mist(c, '#9fb3d2', 430, 540, .6);
    }
  ],
  sea: [
    (c, R) => {
      for (let i = 0; i < 26; i++) { const x = R.range(0, PERIOD), y = R.range(150, 330), r = R.range(50, 130); wrapped(c, x, 140, () => { c.fillStyle = i % 2 ? '#4b6f7655' : '#2f515b66'; c.beginPath(); c.ellipse(0, y, r, r * .28, 0, 0, TAU); c.fill(); }); }
      for (const [x, s] of [[300, .8], [1120, .55]]) wrapped(c, x, 80, () => { c.translate(0, 412); c.fillStyle = '#56797c'; rigShape(c, s); });
      fillUnder(c, () => 420, '#4f7579'); mist(c, '#8fa9a2', 380, 470, .4);
    },
    (c, R) => {
      wrapped(c, 760, 130, () => { c.translate(0, 440); c.fillStyle = '#2b4d56'; rigShape(c, 1.35); c.fillStyle = '#ff9d4a'; c.beginPath(); c.ellipse(4, -196, 6, 14, .2, 0, TAU); c.fill(); });
      swell(c, waves(R, 440, [3, 4, 3, 2, 3, 4, 3]), '#30575f', '#6f979a');
    },
    (c, R) => swell(c, waves(R, 462, [4, 4, 4, 3, 5, 5, 4, 4]), '#224750', '#5b878b')
  ],
  city: [
    (c, R) => { towers(c, R, 40, 230, 370, '#5d2444', '#ff9a5a', .1); mist(c, '#e25a2c', 280, 500, .75); },
    (c, R) => {
      towers(c, R, 26, 250, 410, '#33183a', '#ffb765', .16);
      for (let i = 0; i < 6; i++) { const x = R.range(0, PERIOD); wrapped(c, x, 100, () => { const g = c.createRadialGradient(0, 440, 4, 0, 440, 95); g.addColorStop(0, '#ff8a3ccc'); g.addColorStop(1, '#ff5a2000'); c.fillStyle = g; c.fillRect(-100, 340, 200, 200); }); }
      mist(c, '#a53a30', 370, 530, .55);
    },
    (c, R) => {
      towers(c, R, 17, 330, 440, '#1b1226', '#ffd08a', .1);
      c.strokeStyle = '#120c1b'; c.lineWidth = 2;
      for (let i = 0; i < 4; i++) { c.beginPath(); c.moveTo(i * 400, 372); c.quadraticCurveTo(i * 400 + 200, 418, i * 400 + 400, 372); c.stroke(); c.fillStyle = '#120c1b'; c.fillRect(i * 400 + (i ? -3 : 0), 360, 6, 180); c.fillRect(i * 400 - 18, 368, 36, 4); }
      wrapped(c, 0, 20, () => { c.fillStyle = '#120c1b'; c.fillRect(-3, 360, 6, 180); });
    }
  ]
};
function pickBy(R, list) { return list[Math.floor(R() * list.length)]; }
function dunes(c, f, lit, shade) {
  fillUnder(c, f, lit);
  c.fillStyle = shade;
  for (let x = 0; x < PERIOD; x += 3) { const s = f(x + 4) - f(x); if (s > 0) c.fillRect(x, f(x) + 1, 3.4, 10 + s * 85); }
  c.strokeStyle = '#ffffff30'; c.lineWidth = 2; c.beginPath();
  for (let x = 0; x <= PERIOD; x += 4) c.lineTo(x, f(x)); c.stroke();
}
function swell(c, f, body, crest) {
  fillUnder(c, f, body);
  c.strokeStyle = crest; c.lineWidth = 1.6;
  for (let k = 0; k < 4; k++) { c.globalAlpha = .8 - k * .18; c.setLineDash([30 + k * 14, 26 + k * 20]); c.beginPath(); for (let x = 0; x <= PERIOD; x += 5) c.lineTo(x, f(x + k * 70) + k * 13); c.stroke(); }
  c.setLineDash([]); c.globalAlpha = 1;
}
function towers(c, R, count, hi, lo, wall, glow, lit) {
  const gap = PERIOD / count;
  c.fillStyle = wall; c.fillRect(0, lo + 20, PERIOD, H);
  for (let i = 0; i < count; i++) {
    const x = i * gap, w = gap * R.range(.62, 1.1), y = R.range(hi, lo), broken = R() < .55, seed = R() * 1e6;
    wrapped(c, x, w, () => {
      const S = rng(seed); c.fillStyle = wall; c.beginPath(); c.moveTo(0, H); c.lineTo(0, y);
      if (broken) for (let k = 1; k <= 5; k++) c.lineTo(w * k / 5, y + S.range(-16, 30)); else { c.lineTo(w * .45, y); c.lineTo(w * .45, y - 26); c.lineTo(w * .52, y - 26); c.lineTo(w * .52, y); c.lineTo(w, y); }
      c.lineTo(w, H); c.fill(); c.fillStyle = glow;
      for (let wy = y + 36; wy < 470; wy += 13) for (let wx = 7; wx < w - 9; wx += 11) if (S() < lit) c.fillRect(wx, wy, 4, 6);
    });
  }
}

// ---------- world ----------
function buildWorld(L) {
  const R = rng(L.seed * 977), n = Math.ceil(L.width / STEP) + 2, h = new Float32Array(n), blocks = [];
  const sites = [
    ...L.pads.map(x => ({ x, r: 190, y: L.id === 'sea' ? 410 : L.id === 'mountain' ? 440 : null })),
    ...L.camps.map(k => ({ x: k.x, r: 190, y: k.y || null }))
  ];
  const hard = L.id === 'sea' || L.id === 'city';
  if (hard) {
    h.fill(L.id === 'sea' ? WATER : 478);
    for (const s of sites) if (s.y) blocks.push({ x0: s.x - s.r, x1: s.x + s.r, y: s.y, site: true, seed: R() * 1e6 });
    if (L.id === 'city') for (let x = 640; x < L.width - 200;) {
      const w = R.range(110, 210);
      if (sites.every(s => x + w < s.x - s.r - 70 || x > s.x + s.r + 70)) blocks.push({ x0: x, x1: x + w, y: R.range(300, 440), seed: R() * 1e6 });
      x += w + R.range(130, 270);
    }
    for (const b of blocks) for (let i = Math.ceil(b.x0 / STEP); i <= b.x1 / STEP; i++) h[i] = b.y;
  } else {
    const a = R() * 9, b = R() * 9, d = R() * 9;
    for (let i = 0; i < n; i++) {
      const x = i * STEP;
      if (L.id === 'mountain') h[i] = 385 + 70 * Math.sin(x * .0058 + a) + 42 * Math.sin(x * .0131 + b) + 9 * Math.sin(x * .05 + d) + 5 * Math.sin(x * .11);
      else if (L.id === 'desert') h[i] = 452 + 24 * Math.sin(x * .0062 + a) + 12 * Math.sin(x * .0143 + b);
      else h[i] = 458 + 13 * Math.sin(x * .008 + a) + 8 * Math.sin(x * .021 + b) + 3 * Math.sin(x * .06 + d);
      h[i] = clamp(h[i], 225, 484);
    }
    for (const s of sites) {
      const y = s.y || h[Math.round(s.x / STEP)], ramp = L.id === 'mountain' ? 150 : 90;
      for (let i = 0; i < n; i++) { const off = Math.abs(i * STEP - s.x) - s.r; if (off < 0) h[i] = y; else if (off < ramp) { const t = off / ramp; h[i] = lerp(y, h[i], t * t * (3 - 2 * t)); } }
    }
  }
  const w = {
    L, h, blocks, sites, width: L.width,
    at(x) { const p = clamp(x / STEP, 0, n - 1.001), i = p | 0; return lerp(h[i], h[i + 1], p - i); },
    span(x, r) { let lo = H, hi = 0; for (let k = -r; k <= r; k += STEP) { const y = this.at(x + k); if (y < lo) lo = y; if (y > hi) hi = y; } return [lo, hi]; },
    wet(x) { return L.id === 'sea' && this.at(x) >= WATER - 1; },
    props: []
  };
  const kinds = { jungle: ['palm', 'palm', 'fern', 'fern', 'fern'], desert: ['cactus', 'rock', 'bones', 'rock'], mountain: ['pine', 'pine', 'pine', 'rock'], city: ['lamp', 'car', 'rubble'], sea: [] }[L.id];
  if (kinds.length) for (let x = 40; x < L.width; x += R.range(26, L.id === 'jungle' ? 70 : 130)) {
    const near = sites.some(s => Math.abs(s.x - x) < s.r + 12), [lo, hi] = w.span(x, 16);
    if (!near && hi - lo < 26) w.props.push({ x, y: w.at(x), kind: pickBy(R, kinds), s: R.range(.75, 1.25), lean: R.range(-26, 26), flip: R() < .5 ? -1 : 1 });
  }
  return w;
}

const layerCache = new Map();
function getLayers(L) {
  if (!layerCache.has(L.id)) {
    const q = 1.5;
    layerCache.set(L.id, BACKDROPS[L.id].map((paint, i) => {
      const cv = document.createElement('canvas'); cv.width = PERIOD * q; cv.height = H * q;
      const c = cv.getContext('2d'); c.scale(q, q); paint(c, rng(L.seed * 31 + i)); return cv;
    }));
  }
  return layerCache.get(L.id);
}

function drawSky(c, L, V) {
  const g = c.createLinearGradient(0, 0, 0, 440);
  g.addColorStop(0, L.sky[0]); g.addColorStop(.52, L.sky[1]); g.addColorStop(1, L.sky[2]);
  c.fillStyle = g; c.fillRect(0, 0, V, H);
  const [col, fx, y, r] = L.sun, x = V * fx, s = c.createRadialGradient(x, y, r * .5, x, y, r * 6);
  s.addColorStop(0, col + '99'); s.addColorStop(1, col + '00');
  c.fillStyle = s; c.fillRect(0, 0, V, H);
  c.fillStyle = col; c.beginPath(); c.arc(x, y, r, 0, TAU); c.fill();
}
function drawBackdrop(c, L, cam, V, t) {
  drawSky(c, L, V);
  if (L.id === 'city') {                    // searchlights sweeping the smoke
    c.globalCompositeOperation = 'lighter';
    for (let i = 0; i < 4; i++) {
      const x = ((i * 420 - cam * .15) % 1680 + 1680) % 1680 - 200, a = -Math.PI / 2 + Math.sin(t * .35 + i * 2) * .5;
      const g = c.createLinearGradient(x, 430, x + Math.cos(a) * 460, 430 + Math.sin(a) * 460); g.addColorStop(0, '#ffd9b050'); g.addColorStop(1, '#ffd9b000');
      c.fillStyle = g; c.beginPath(); c.moveTo(x, 430); c.lineTo(x + Math.cos(a - .06) * 480, 430 + Math.sin(a - .06) * 480); c.lineTo(x + Math.cos(a + .06) * 480, 430 + Math.sin(a + .06) * 480); c.fill();
    }
    c.globalCompositeOperation = 'source-over';
  }
  getLayers(L).forEach((cv, i) => {
    const drift = L.id === 'sea' && i ? t * 6 * i : 0;
    let x = -(((cam * PARALLAX[i] + drift) % PERIOD) + PERIOD) % PERIOD;
    for (; x < V; x += PERIOD) c.drawImage(cv, x, 0, PERIOD + .6, H);
  });
}

function drawGround(c, w, cam, V, t) {
  const L = w.L, x0 = Math.max(0, Math.floor((cam - 20) / STEP) * STEP), x1 = cam + V + 20;
  if (L.id === 'sea') { for (const b of w.blocks) if (b.x1 > cam - 40 && b.x0 < x1) drawRig(c, b); return; }
  if (L.id === 'city') {
    for (const b of w.blocks) if (b.x1 > cam - 20 && b.x0 < x1) drawBuilding(c, b);
    c.fillStyle = '#17121f'; c.fillRect(cam - 20, 478, V + 40, 70);
    c.fillStyle = '#5b4d63'; c.fillRect(cam - 20, 478, V + 40, 4);
    c.fillStyle = '#c99a4a'; for (let x = Math.floor(cam / 70) * 70; x < x1; x += 70) c.fillRect(x, 508, 34, 3);
    return;
  }
  const line = off => { c.beginPath(); for (let x = x0; x <= x1; x += STEP) c.lineTo(x, w.at(x) + off); };
  const g = c.createLinearGradient(0, L.id === 'mountain' ? 250 : 430, 0, H);
  g.addColorStop(0, L.ground[0]); g.addColorStop(1, L.ground[1]);
  c.fillStyle = g; line(0); c.lineTo(x1, H + 4); c.lineTo(x0, H + 4); c.fill();
  c.lineJoin = 'round';
  if (L.id === 'mountain') {                // faceted rock with a snow cap
    for (let x = Math.floor((cam - 60) / 46) * 46; x < x1; x += 46) {
      const y = w.at(x), k = (x * 7919 % 53) / 53; c.fillStyle = k > .5 ? '#ffffff10' : '#00000026';
      c.beginPath(); c.moveTo(x, y); c.lineTo(x + 46, w.at(x + 46)); c.lineTo(x + 26 + k * 40, y + 90 + k * 90); c.fill();
    }
    c.strokeStyle = '#b9c9e2'; c.lineWidth = 18; line(8); c.stroke();
    c.strokeStyle = L.turf; c.lineWidth = 12; line(4); c.stroke();
  } else if (L.id === 'desert') {
    c.strokeStyle = L.turf; c.lineWidth = 6; line(2); c.stroke();
    c.strokeStyle = '#8d4d2650'; c.lineWidth = 2; for (const o of [18, 34, 54]) { line(o); c.stroke(); }
  } else {
    c.strokeStyle = '#1e3519'; c.lineWidth = 16; line(8); c.stroke();
    c.strokeStyle = L.turf; c.lineWidth = 6; line(2); c.stroke();
    c.lineWidth = 2; c.beginPath();
    for (let x = Math.floor(cam / 11) * 11; x < x1; x += 11) { const y = w.at(x), k = x * 31 % 7; c.moveTo(x, y); c.lineTo(x + k - 3, y - 5 - k); }
    c.stroke();
  }
}
// The sea is drawn in front of ships and rig legs.
function drawSea(c, w, cam, V, t) {
  const L = w.L, x1 = cam + V + 20, f = (x, k) => WATER + 2 + k * 14 + Math.sin(x * .021 + t * 1.6 + k * 2) * 4 + Math.sin(x * .047 - t * 1.1 + k) * 3;
  const g = c.createLinearGradient(0, WATER - 5, 0, H); g.addColorStop(0, '#2b616ce6'); g.addColorStop(1, '#081a22');
  c.fillStyle = g; c.beginPath(); for (let x = cam - 20; x <= x1; x += 10) c.lineTo(x, f(x, 0)); c.lineTo(x1, H); c.lineTo(cam - 20, H); c.fill();
  c.lineWidth = 2;
  for (let k = 0; k < 3; k++) { c.strokeStyle = ['#cfeae0', '#6fa3a4', '#3f7079'][k]; c.beginPath(); for (let x = cam - 20; x <= x1; x += 10) c.lineTo(x, f(x, k)); c.stroke(); }
}
function drawRig(c, b) {
  const w = b.x1 - b.x0;
  c.strokeStyle = '#1b2b31'; c.lineWidth = 9;
  for (let x = b.x0 + 22; x <= b.x1 - 20; x += (w - 44) / 3) { c.beginPath(); c.moveTo(x, b.y); c.lineTo(x, H); c.stroke(); }
  c.lineWidth = 3; c.strokeStyle = '#2b3f46';
  for (let i = 0; i < 3; i++) { const a = b.x0 + 22 + i * (w - 44) / 3, e = a + (w - 44) / 3; c.beginPath(); c.moveTo(a, b.y + 14); c.lineTo(e, WATER + 10); c.moveTo(e, b.y + 14); c.lineTo(a, WATER + 10); c.stroke(); }
  c.fillStyle = '#2a3a40'; c.fillRect(b.x0, b.y, w, 18);
  c.fillStyle = '#e0a52e'; c.fillRect(b.x0, b.y, w, 5);
  c.fillStyle = '#1b2b31'; for (let x = b.x0; x < b.x1; x += 24) c.fillRect(x, b.y, 12, 5);
}
function drawBuilding(c, b) {
  const w = b.x1 - b.x0, S = rng(b.seed);
  const g = c.createLinearGradient(0, b.y, 0, 480); g.addColorStop(0, '#4a3d57'); g.addColorStop(1, '#221a2d');
  c.fillStyle = g; c.fillRect(b.x0, b.y, w, 480 - b.y);
  c.fillStyle = '#ff7a3a30'; c.fillRect(b.x1 - 7, b.y, 7, 480 - b.y);
  for (let y = b.y + 22; y < 462; y += 26) for (let x = b.x0 + 14; x < b.x1 - 18; x += 24) {
    const k = S(); c.fillStyle = k < .1 ? '#ffc56e' : k < .16 ? '#ff7a35' : '#15101d'; c.fillRect(x, y, 12, 15);
  }
  c.fillStyle = '#8c7a94'; c.fillRect(b.x0 - 4, b.y, w + 8, 6); c.fillStyle = '#2c2338'; c.fillRect(b.x0 - 4, b.y + 6, w + 8, 4);
}
function drawProp(c, p, L) {
  c.save(); c.translate(p.x, p.y + 3); c.scale(p.flip, 1); const s = p.s;
  switch (p.kind) {
    case 'palm': c.fillStyle = '#4c8434'; c.strokeStyle = '#5a4630'; palmShape(c, s * .72, p.lean); c.fillStyle = '#6faa3f'; c.translate(p.lean, -130 * s * .72); for (let i = 0; i < 4; i++) { const a = -2.7 + i * .7; c.beginPath(); c.moveTo(0, 0); c.quadraticCurveTo(Math.cos(a) * 26, Math.sin(a) * 30 - 8, Math.cos(a) * 40, Math.sin(a) * 18 + 8); c.quadraticCurveTo(Math.cos(a) * 20, Math.sin(a) * 18, 0, 3); c.fill(); } break;
    case 'fern': c.strokeStyle = '#4f8a35'; c.lineWidth = 3; c.lineCap = 'round'; for (let i = 0; i < 7; i++) { const a = -2.8 + i * .42; c.beginPath(); c.moveTo(0, 0); c.quadraticCurveTo(Math.cos(a) * 12 * s, Math.sin(a) * 24 * s, Math.cos(a) * 27 * s, Math.sin(a) * 19 * s); c.stroke(); } break;
    case 'cactus': c.strokeStyle = '#5b7a45'; c.lineCap = 'round'; c.lineWidth = 9 * s; c.beginPath(); c.moveTo(0, 0); c.lineTo(0, -46 * s); c.stroke(); c.lineWidth = 6 * s; c.beginPath(); c.moveTo(0, -18 * s); c.lineTo(-13 * s, -18 * s); c.lineTo(-13 * s, -32 * s); c.moveTo(0, -25 * s); c.lineTo(12 * s, -25 * s); c.lineTo(12 * s, -40 * s); c.stroke(); break;
    case 'rock': c.fillStyle = L.id === 'mountain' ? '#4b5a75' : '#a55a33'; c.beginPath(); c.moveTo(-20 * s, 0); c.lineTo(-13 * s, -15 * s); c.lineTo(3 * s, -21 * s); c.lineTo(17 * s, -9 * s); c.lineTo(22 * s, 0); c.fill(); c.fillStyle = L.id === 'mountain' ? '#f7fbff' : '#cf8450'; c.beginPath(); c.moveTo(-13 * s, -15 * s); c.lineTo(3 * s, -21 * s); c.lineTo(8 * s, -16 * s); c.lineTo(-8 * s, -9 * s); c.fill(); break;
    case 'bones': c.strokeStyle = '#fbeccb'; c.lineWidth = 3; for (let i = 0; i < 5; i++) { c.beginPath(); c.arc(i * 7 - 14, 0, 9 - Math.abs(i - 2), Math.PI, Math.PI * 1.75); c.stroke(); } break;
    case 'pine': c.fillStyle = '#23394f'; pineShape(c, s); c.fillStyle = '#edf4ff'; for (let i = 1; i < 4; i++) { c.beginPath(); c.moveTo(-i * 5 * s, (-78 + i * 18) * s); c.lineTo(-1 * s, (-86 + i * 18) * s); c.lineTo(i * 3 * s, (-79 + i * 18) * s); c.fill(); } break;
    case 'lamp': c.fillStyle = '#3d3347'; c.fillRect(-2, -58, 4, 58); c.fillRect(-2, -58, 20, 3); c.fillStyle = '#ffd38a'; c.fillRect(11, -55, 8, 3); c.fillStyle = '#ffd38a22'; c.beginPath(); c.moveTo(11, -52); c.lineTo(19, -52); c.lineTo(34, 0); c.lineTo(-4, 0); c.fill(); break;
    case 'car': c.fillStyle = '#39293a'; c.fillRect(-22, -13, 44, 9); c.fillRect(-12, -21, 22, 9); c.fillStyle = '#100b16'; c.beginPath(); c.arc(-13, -4, 5, 0, TAU); c.arc(13, -4, 5, 0, TAU); c.fill(); break;
    case 'rubble': c.fillStyle = '#3f3349'; for (let i = 0; i < 6; i++) c.fillRect(i * 8 - 24, -5 - (i * 5 % 9), 9, 16); break;
  }
  c.restore();
}

// ---------- weather (screen space) ----------
const Weather = {
  bits: [], flash: 0, next: 5,
  update(dt, L, V, camDx, wind) {
    const want = { rain: 130, dust: 90, snow: 130, embers: 60 }[L.weather];
    while (this.bits.length < want) this.bits.push({ x: rand(0, V), y: rand(0, H), z: rand(.4, 1), p: rand(0, TAU) });
    this.bits.length = want;
    for (const b of this.bits) {
      b.x -= camDx * b.z;
      if (L.weather === 'rain') { b.x += (-120 + wind) * b.z * dt; b.y += 900 * b.z * dt; }
      else if (L.weather === 'dust') { b.x += (-260 + wind * 3) * b.z * dt; b.y += Math.sin(b.p += dt * 2) * 14 * dt; }
      else if (L.weather === 'snow') { b.x += (-40 + wind + Math.sin(b.p += dt * 2) * 26) * b.z * dt; b.y += 85 * b.z * dt; }
      else { b.x += Math.sin(b.p += dt * 3) * 30 * dt; b.y -= 55 * b.z * dt; }
      if (b.y > H) b.y -= H + 20; if (b.y < -20) b.y += H + 20;
      b.x = ((b.x + 20) % (V + 40) + V + 40) % (V + 40) - 20;
    }
    this.flash = Math.max(0, this.flash - dt * 2.4);
    if (L.storm && (this.next -= dt) < 0) { this.next = rand(7, 16); if (!REDUCED) this.flash = .55; Sound.boom(60); }
  },
  draw(c, L, V, wind) {
    if (L.weather === 'rain') {
      c.strokeStyle = '#dff0ea66'; c.lineWidth = 1.2; c.beginPath();
      for (const b of this.bits) { c.moveTo(b.x, b.y); c.lineTo(b.x + (-120 + wind) * .022 * b.z, b.y + 20 * b.z); } c.stroke();
    } else if (L.weather === 'dust') {
      c.fillStyle = `rgba(240,180,100,${.06 + Math.min(.26, Math.abs(wind) * .0011)})`; c.fillRect(0, 0, V, H);
      c.strokeStyle = '#ffe9bd70'; c.lineWidth = 1.5; c.beginPath(); for (const b of this.bits) { c.moveTo(b.x, b.y); c.lineTo(b.x + clamp((-260 + wind * 3) * .06, -60, 60) * b.z, b.y); } c.stroke();
    } else if (L.weather === 'snow') {
      c.fillStyle = '#ffffffd0'; for (const b of this.bits) { c.beginPath(); c.arc(b.x, b.y, 2.4 * b.z, 0, TAU); c.fill(); }
    } else { c.fillStyle = '#ffab55'; for (const b of this.bits) { c.globalAlpha = .4 + .5 * Math.abs(Math.sin(b.p)); c.fillRect(b.x, b.y, 2.4 * b.z, 2.4 * b.z); } c.globalAlpha = 1; }
    if (this.flash > 0) { c.fillStyle = `rgba(235,245,255,${this.flash})`; c.fillRect(0, 0, V, H); }
  }
};
