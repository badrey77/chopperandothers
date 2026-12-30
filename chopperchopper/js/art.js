// Sprites, drawn with paths. Each faces right with its origin at the unit's centre (or feet, for ground units).
const RESCUE = { body: '#f6ecd4', band: '#e23d1c', dark: '#1a1c22', glass: '#5fc0cf', metal: '#5b6068' };
const HOSTILE = { body: '#454a55', band: '#c81e3a', dark: '#14151a', glass: '#f0a03c', metal: '#2c2f38' };

function poly(c, pts, fill, stroke, lw = 2) {
  c.beginPath(); for (let i = 0; i < pts.length; i += 2) c.lineTo(pts[i], pts[i + 1]); c.closePath();
  if (fill) { c.fillStyle = fill; c.fill(); } if (stroke) { c.strokeStyle = stroke; c.lineWidth = lw; c.lineJoin = 'round'; c.stroke(); }
}
function disc(c, x, y, r, fill) { c.fillStyle = fill; c.beginPath(); c.arc(x, y, r, 0, TAU); c.fill(); }
function rotor(c, x, y, len, spin) {
  c.fillStyle = '#ffffff2e'; c.beginPath(); c.ellipse(x, y, len, 4, 0, 0, TAU); c.fill();
  const r = len * Math.cos(spin); c.strokeStyle = '#15161bcc'; c.lineWidth = 3; c.beginPath(); c.moveTo(x - r, y); c.lineTo(x + r, y); c.stroke();
}

function drawRescueHeli(c, spin, gun, load) {
  const K = RESCUE;
  c.lineJoin = 'round';
  c.strokeStyle = K.dark; c.lineWidth = 3; c.beginPath(); c.moveTo(-12, 13); c.lineTo(-15, 21); c.moveTo(14, 13); c.lineTo(17, 21); c.moveTo(-26, 21); c.lineTo(27, 21); c.quadraticCurveTo(33, 21, 35, 16); c.stroke();
  poly(c, [-18, -9, -62, -8, -72, -24, -80, -24, -75, 0, -20, 8], K.band, K.dark);
  c.beginPath(); c.moveTo(-26, -8); c.quadraticCurveTo(-20, -19, 4, -19); c.quadraticCurveTo(28, -19, 41, -1); c.quadraticCurveTo(46, 8, 34, 13); c.lineTo(-18, 14); c.quadraticCurveTo(-30, 10, -26, -8); c.closePath();
  c.fillStyle = K.body; c.fill();
  c.save(); c.clip(); c.fillStyle = K.band; c.fillRect(-40, 4, 90, 5); c.restore();
  c.strokeStyle = K.dark; c.lineWidth = 2.4; c.stroke();
  c.beginPath(); c.moveTo(17, -16); c.quadraticCurveTo(31, -13, 39, -1); c.lineTo(17, 0); c.closePath(); c.fillStyle = K.glass; c.fill(); c.lineWidth = 2; c.stroke();
  c.fillStyle = '#ffffffb0'; c.beginPath(); c.moveTo(20, -13); c.lineTo(26, -11); c.lineTo(23, -3); c.lineTo(20, -3); c.fill();
  c.fillStyle = '#2a2d35'; c.fillRect(-14, -11, 24, 14);
  for (let i = 0; i < Math.min(load, 4); i++) disc(c, -11 + i * 6, -3, 2.6, '#ffc93c');
  c.fillStyle = K.metal; c.fillRect(-10, -24, 20, 6); c.fillStyle = K.dark; c.fillRect(-2, -30, 4, 7);
  c.save(); c.translate(24, 13); c.rotate(gun); c.fillStyle = K.dark; c.fillRect(0, -2, 17, 4); c.restore(); disc(c, 24, 13, 4, K.metal);
  rotor(c, 0, -30, 58, spin);
  c.save(); c.translate(-76, -14); c.rotate(spin * 1.7); c.fillStyle = '#15161bcc'; c.fillRect(-11, -1.5, 22, 3); c.restore();
}
function drawGunship(c, spin) {
  const K = HOSTILE;
  poly(c, [-12, -8, -56, -10, -64, -24, -70, -23, -66, -2, -14, 6], K.metal, K.dark);
  poly(c, [-20, -12, 10, -15, 24, -8, 38, 2, 34, 10, 8, 14, -18, 11], K.body, K.dark);
  poly(c, [10, -13, 22, -8, 34, 1, 14, 1], K.glass, K.dark, 1.5);
  c.fillStyle = K.band; c.fillRect(-14, -4, 18, 5);
  c.fillStyle = K.dark; c.fillRect(-10, 11, 26, 6); c.fillRect(24, 10, 16, 3); c.fillRect(-2, -24, 4, 11);
  rotor(c, 0, -24, 48, spin);
  c.save(); c.translate(-67, -13); c.rotate(spin * 1.7); c.fillStyle = '#15161bcc'; c.fillRect(-9, -1, 18, 2.4); c.restore();
}
function drawJet(c) {
  const K = HOSTILE;
  poly(c, [-44, -4, -52, -24, -38, -24, -18, -7, 30, -5, 56, 2, 28, 6, -40, 6], K.body, K.dark);
  poly(c, [10, -6, 22, -11, 34, -4], K.glass, K.dark, 1.5); poly(c, [-20, 1, 14, 1, -26, 13, -36, 13], K.metal, K.dark);
  c.fillStyle = K.band; c.fillRect(-46, -18, 8, 5);
  poly(c, [-44, -3, -44 - rand(18, 34), 1, -44, 5], '#ffb347');
}
function drawDrone(c, spin, t) {
  const K = HOSTILE; c.strokeStyle = K.dark; c.lineWidth = 3; c.beginPath(); c.moveTo(-17, -5); c.lineTo(17, -5); c.stroke();
  poly(c, [-9, -6, 9, -6, 6, 7, -6, 7], K.body, K.dark); disc(c, 0, 1, 3.4, Math.sin(t * 14) > 0 ? '#ff3b4f' : '#7a1524');
  for (const x of [-17, 17]) { const r = 12 * Math.cos(spin); c.beginPath(); c.moveTo(x - r, -9); c.lineTo(x + r, -9); c.stroke(); }
}
function wheels(c, x0, x1, n, r, roll) {
  c.fillStyle = '#14151a'; c.beginPath(); c.roundRect(x0 - r - 2, -r * 2 - 3, x1 - x0 + r * 2 + 4, r * 2 + 4, r); c.fill();
  for (let i = 0; i < n; i++) { const x = lerp(x0, x1, n > 1 ? i / (n - 1) : 0); disc(c, x, -r - 1, r * .72, '#5d626c'); c.save(); c.translate(x, -r - 1); c.rotate(roll / r); c.fillStyle = '#14151a'; c.fillRect(-r * .6, -1, r * 1.2, 2); c.restore(); }
}
function barrel(c, x, y, ang, len, w, fill = '#23262e') { c.save(); c.translate(x, y); c.rotate(ang); c.fillStyle = fill; c.fillRect(0, -w / 2, len, w); c.fillRect(len - 6, -w / 2 - 1.5, 6, w + 3); c.restore(); }
function drawTank(c, e) {
  const K = HOSTILE; barrel(c, 0, -27, e.aim, 34, 5);
  poly(c, [-30, -11, -26, -20, 26, -20, 34, -11], K.body, K.dark); poly(c, [-15, -20, -11, -33, 10, -33, 16, -20], '#565c69', K.dark);
  c.fillStyle = K.band; c.fillRect(-8, -29, 10, 4); wheels(c, -24, 24, 5, 6, e.x);
}
function drawAA(c, e) {
  const K = HOSTILE; barrel(c, 0, -20, e.aim - .05, 32, 4); barrel(c, 0, -15, e.aim + .05, 32, 4);
  poly(c, [-20, 0, -12, -14, 12, -14, 20, 0], K.metal, K.dark); poly(c, [-10, -10, -10, -25, 6, -25, 10, -10], K.body, K.dark); c.fillStyle = K.band; c.fillRect(-7, -21, 7, 4);
}
function drawSam(c, e) {
  const K = HOSTILE; c.save(); c.translate(-10, -20); c.rotate(-.75); c.fillStyle = K.metal; c.fillRect(-6, -7, 42, 14);
  if (e.cool < 1.6) { c.fillStyle = '#e8e2d2'; c.fillRect(0, -5, 34, 4); c.fillRect(0, 1, 34, 4); poly(c, [34, -6, 41, -3, 34, 0], K.band); poly(c, [34, 0, 41, 3, 34, 6], K.band); } c.restore();
  poly(c, [-34, -8, -34, -16, 14, -16, 16, -26, 28, -26, 35, -14, 35, -8], K.body, K.dark); c.fillStyle = K.glass; c.fillRect(20, -23, 8, 7); wheels(c, -25, 25, 3, 6, e.x);
}
function drawBoat(c, e) {
  const K = HOSTILE; barrel(c, 16, -16, e.aim, 24, 4);
  poly(c, [-46, -10, 50, -13, 38, 8, -40, 8], K.body, K.dark); poly(c, [-24, -11, -20, -28, 4, -28, 10, -11], '#565c69', K.dark);
  c.fillStyle = K.glass; c.fillRect(-14, -24, 14, 6); c.fillStyle = K.band; c.fillRect(-42, -4, 82, 3); c.fillStyle = K.dark; c.fillRect(-16, -42, 2, 14); disc(c, 16, -14, 5, K.dark);
}
function drawPerson(c, o) {
  // o: step (walk cycle), wave, color, skin, rifle angle or null
  const s = Math.sin(o.step) * 4; c.lineCap = 'round'; c.strokeStyle = '#1b1c22'; c.lineWidth = 3;
  c.beginPath(); c.moveTo(0, -7); c.lineTo(s, 0); c.moveTo(0, -7); c.lineTo(-s, 0); c.stroke();
  c.strokeStyle = o.color; c.lineWidth = 6; c.beginPath(); c.moveTo(0, -14); c.lineTo(0, -8); c.stroke();
  c.lineWidth = 2.6; c.beginPath();
  if (o.wave) { const w = Math.sin(o.wave) * 3; c.moveTo(0, -15); c.lineTo(-6 + w, -23); c.moveTo(0, -15); c.lineTo(6 + w, -23); }
  else { c.moveTo(0, -14); c.lineTo(5, -10); } c.stroke();
  disc(c, 0, -20, 3.4, o.skin);
  if (o.rifle != null) { c.fillStyle = '#c81e3a'; c.fillRect(-4, -24, 8, 3); c.save(); c.translate(2, -13); c.rotate(o.rifle); c.fillStyle = '#101114'; c.fillRect(-3, -1.2, 15, 2.6); c.restore(); }
}
const CAMP_LOOK = { jungle: ['#8a6a3c', '#c9a14e', '#5c4526'], desert: ['#d9a566', '#f0c888', '#a56c38'], mountain: ['#6f5140', '#f7fbff', '#4c372c'], sea: ['#a8452f', '#c96244', '#73301f'], city: ['#6d6478', '#8f849b', '#433b4d'] };
function drawCamp(c, k, id, t) {
  const [wall, roof, dark] = CAMP_LOOK[id];
  c.fillStyle = wall; c.fillRect(-42, -36, 84, 36);
  c.fillStyle = dark; for (let i = 0; i < 7; i++) c.fillRect(-42 + i * 14, -36, 2, 36);
  if (id === 'jungle' || id === 'mountain') poly(c, [-52, -34, -34, -56, 34, -56, 52, -34], roof, dark); else { c.fillStyle = roof; c.fillRect(-46, -42, 92, 8); }
  c.fillStyle = '#121016'; c.fillRect(-14, -28, 28, 28);
  if (!k.open) {
    for (let i = 0; i < Math.min(4, k.n); i++) disc(c, -9 + i * 6, -14 - (i % 2) * 4, 3, '#ffc93c');
    c.fillStyle = '#a9aeb8'; for (let x = -13; x <= 13; x += 6.4) c.fillRect(x, -28, 2, 28);
  } else { poly(c, [-14, 0, -30, -3, -26, -30, -14, -28], '#7d828c', '#121016', 1.5); c.fillStyle = '#121016aa'; c.beginPath(); c.arc(24, -30, 9, 0, TAU); c.fill(); }
  c.fillStyle = dark; c.fillRect(46, -74, 3, 74);
  const f = Math.sin(t * 5) * 3; poly(c, [49, -73, 74, -70 + f, 49, -58], k.open ? '#f6ecd4' : '#c81e3a');
}
function drawPad(c, home, t) {
  c.fillStyle = '#3a3e47'; c.fillRect(-72, -5, 144, 8); c.fillStyle = '#f6ecd4'; c.fillRect(-72, -5, 144, 2);
  c.fillStyle = '#e23d1c'; for (const x of [-72, 56]) c.fillRect(x, -5, 16, 3);
  for (const x of [-66, 66]) disc(c, x, -8, 3, Math.sin(t * 5) > 0 ? '#8dffb0' : '#2c6b45');
  poly(c, [-168, 0, -168, -30, -138, -48, -108, -30, -108, 0], '#f6ecd4', '#1a1c22'); poly(c, [-172, -29, -138, -52, -104, -29], '#dccfae', '#1a1c22');
  c.fillStyle = '#e23d1c'; c.fillRect(-151, -32, 6, 18); c.fillRect(-157, -26, 18, 6); c.fillStyle = '#1a1c22'; c.fillRect(-130, -20, 14, 20);
  if (home) { c.fillStyle = '#5b6068'; c.fillRect(118, -74, 4, 74); poly(c, [122, -73, 156, -68 + Math.sin(t * 4) * 3, 122, -54], '#e23d1c', '#1a1c22', 1.5); }
  else { c.fillStyle = '#6a5a3a'; c.fillRect(100, -18, 26, 18); c.fillRect(110, -32, 20, 14); }
}
function drawCrate(c, kind) {
  c.strokeStyle = '#f6ecd4'; c.lineWidth = 1.2; c.beginPath(); c.moveTo(-10, -9); c.lineTo(-15, -26); c.moveTo(10, -9); c.lineTo(15, -26); c.stroke();
  c.fillStyle = '#f6ecd4'; c.beginPath(); c.arc(0, -26, 17, Math.PI, 0); c.fill(); c.fillStyle = '#e23d1c'; c.beginPath(); c.moveTo(-6, -26); c.quadraticCurveTo(0, -52, 6, -26); c.fill();
  c.fillStyle = kind === 'repair' ? '#2f9e5b' : '#d99a1e'; c.fillRect(-11, -10, 22, 20); c.strokeStyle = '#1a1c22'; c.lineWidth = 2; c.strokeRect(-11, -10, 22, 20);
  c.fillStyle = '#fff'; if (kind === 'repair') { c.fillRect(-2, -6, 4, 12); c.fillRect(-6, -2, 12, 4); } else { c.fillRect(-6, -5, 3, 10); c.fillRect(-1.5, -5, 3, 10); c.fillRect(3, -5, 3, 10); }
}
function drawMissile(c, col) { poly(c, [-10, -2.5, 6, -2.5, 11, 0, 6, 2.5, -10, 2.5], '#efe9d8', '#1a1c22', 1); poly(c, [-10, -2, -15, -6, -6, -2], col); poly(c, [-10, 2, -15, 6, -6, 2], col); poly(c, [-11, -2, -20 - Math.random() * 9, 0, -11, 2], '#ffb347'); }
function drawBomb(c) { c.fillStyle = '#23262e'; c.beginPath(); c.ellipse(0, 0, 9, 4.5, 0, 0, TAU); c.fill(); poly(c, [-7, 0, -14, -5, -14, 5], '#e23d1c'); }

// ---------- bosses ----------
const BOSS_ART = {
  warhog(c, e) {
    const K = HOSTILE; barrel(c, 6, -78, e.aim, 82, 12); barrel(c, 34, -48, e.aim, 38, 6);
    poly(c, [-96, -24, -86, -52, 70, -52, 100, -24], K.body, K.dark, 3); poly(c, [-54, -52, -44, -94, 26, -94, 42, -52], '#5a606d', K.dark, 3);
    c.fillStyle = K.band; c.fillRect(-36, -82, 30, 9); poly(c, [70, -50, 98, -26, 112, -30, 84, -56], K.metal, K.dark);
    for (let i = 0; i < 4; i++) disc(c, -72 + i * 18, -38, 4, K.dark); c.fillStyle = K.metal; c.fillRect(-88, -76, 8, 26); wheels(c, -78, 78, 8, 11, e.x);
  },
  scarab(c, e) {
    const K = { ...HOSTILE, body: '#7a5238' };
    for (let i = 0; i < 4; i++) { const x = -66 + i * 44, s = Math.sin(e.x * .06 + i * 1.6) * 9; c.strokeStyle = K.dark; c.lineWidth = 9; c.beginPath(); c.moveTo(x, -42); c.lineTo(x + 18 + s, -28); c.lineTo(x + 10 + s, 0); c.stroke(); }
    c.save(); c.translate(-22, -78); c.rotate(-.55); c.fillStyle = K.metal; c.fillRect(-32, -16, 78, 32); for (let i = 0; i < 6; i++) disc(c, 46, -11 + (i % 3) * 11, 4.2, i % 2 ? '#e8e2d2' : K.band); c.restore();
    c.beginPath(); c.moveTo(-96, -34); c.quadraticCurveTo(-70, -84, 12, -80); c.quadraticCurveTo(80, -76, 104, -36); c.closePath(); c.fillStyle = K.body; c.fill(); c.strokeStyle = K.dark; c.lineWidth = 3; c.stroke();
    c.beginPath(); c.moveTo(-40, -74); c.quadraticCurveTo(-20, -50, -30, -35); c.moveTo(24, -79); c.quadraticCurveTo(40, -56, 34, -35); c.stroke();
    c.fillStyle = K.band; c.fillRect(-88, -42, 180, 5); disc(c, 82, -50, 7, K.glass); barrel(c, 72, -40, e.aim, 44, 7);
  },
  kestrel(c, e) {
    const K = HOSTILE; poly(c, [-92, -14, -80, -34, -58, -34, -46, -20, 44, -24, 78, -12, 98, 6, 84, 20, -70, 22, -92, 8], K.body, K.dark, 3);
    poly(c, [54, -21, 76, -12, 92, 3, 58, 3], K.glass, K.dark); c.fillStyle = K.band; c.fillRect(-64, -6, 96, 8);
    for (let i = 0; i < 4; i++) disc(c, -46 + i * 24, 11, 5, K.dark); poly(c, [-24, 16, 26, 16, 34, 34, -32, 34], K.metal, K.dark); for (const x of [-20, 0, 20]) disc(c, x, 28, 4, '#e8e2d2');
    c.fillStyle = K.dark; c.fillRect(-74, -50, 6, 18); c.fillRect(42, -44, 6, 22); rotor(c, -71, -50, 72, e.spin); rotor(c, 45, -44, 72, e.spin + 1); barrel(c, 74, 20, e.aim, 34, 6);
  },
  leviathan(c, e) {
    const K = { ...HOSTILE, body: '#4d5964' }; barrel(c, -112, -48, e.aim, 46, 8); barrel(c, 104, -44, e.aim, 50, 9);
    poly(c, [-176, -36, 188, -44, 156, 14, -164, 14], K.body, K.dark, 3); c.fillStyle = K.band; c.fillRect(-164, -8, 322, 7);
    poly(c, [-74, -38, -66, -76, 38, -76, 52, -41], '#5f6c78', K.dark, 3); poly(c, [-36, -76, -30, -106, 14, -106, 22, -76], K.body, K.dark, 3);
    c.fillStyle = K.glass; for (let i = 0; i < 5; i++) c.fillRect(-26 + i * 9, -98, 6, 7);
    c.fillStyle = K.dark; c.fillRect(-10, -146, 5, 40); c.fillRect(-26, -134, 36, 4); c.fillRect(-56, -96, 16, 22); poly(c, [-126, -38, -120, -56, -98, -56, -92, -38], K.metal, K.dark); poly(c, [88, -42, 94, -58, 118, -58, 124, -42], K.metal, K.dark);
    disc(c, -8, -150, 4, Math.sin(e.t * 8) > 0 ? '#ff3b4f' : '#7a1524');
  },
  behemoth(c, e) {
    const K = HOSTILE; poly(c, [-150, -26, -196, -66, -176, -4, -196, 48, -150, 20], K.metal, K.dark, 3);
    c.beginPath(); c.ellipse(0, -8, 172, 54, 0, 0, TAU); c.fillStyle = '#3a3546'; c.fill(); c.save(); c.clip(); c.fillStyle = '#4c4659'; c.beginPath(); c.ellipse(0, -36, 170, 44, 0, 0, TAU); c.fill(); c.fillStyle = K.band; c.fillRect(-180, -4, 360, 9);
    c.strokeStyle = '#1b1822'; c.lineWidth = 2; for (let i = -3; i <= 3; i++) { c.beginPath(); c.ellipse(0, -8, Math.abs(i) * 48 + 1, 54, 0, i < 0 ? Math.PI / 2 : -Math.PI / 2, i < 0 ? Math.PI * 1.5 : Math.PI / 2); c.stroke(); } c.restore();
    c.strokeStyle = K.dark; c.lineWidth = 3; c.beginPath(); c.ellipse(0, -8, 172, 54, 0, 0, TAU); c.stroke();
    poly(c, [-72, 42, 80, 42, 62, 68, -56, 68], K.body, K.dark, 3); c.fillStyle = K.glass; for (let i = 0; i < 7; i++) c.fillRect(-48 + i * 16, 49, 9, 7);
    for (const x of [-104, 108]) { c.fillStyle = K.metal; c.fillRect(x - 16, 34, 32, 12); const r = 20 * Math.cos(e.spin); c.strokeStyle = K.dark; c.lineWidth = 4; c.beginPath(); c.moveTo(x - 20, 40 - r); c.lineTo(x - 20, 40 + r); c.stroke(); }
    barrel(c, 34, 68, e.aim, 36, 7);
  }
};
