// All sound is synthesised: no audio files to load.
const Sound = {
  ctx: null, muted: false, root: 40, playing: false, step: 0, nextAt: 0,

  start() {
    if (this.ctx) { this.ctx.resume(); return; }
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    const a = this.ctx = new AC();
    this.master = a.createGain();
    this.master.gain.value = this.muted ? 0 : .5;
    const comp = a.createDynamicsCompressor();
    this.master.connect(comp); comp.connect(a.destination);
    this.noise = a.createBuffer(1, a.sampleRate, a.sampleRate);
    const d = this.noise.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;

    // Rotor: band-passed noise chopped at blade frequency.
    const src = a.createBufferSource(); src.buffer = this.noise; src.loop = true;
    this.rotorTone = a.createBiquadFilter(); this.rotorTone.type = 'bandpass'; this.rotorTone.frequency.value = 170;
    const chop = a.createGain(); chop.gain.value = .5;
    this.blade = a.createOscillator(); this.blade.type = 'sawtooth'; this.blade.frequency.value = 12;
    const depth = a.createGain(); depth.gain.value = .5;
    this.blade.connect(depth); depth.connect(chop.gain);
    this.rotorGain = a.createGain(); this.rotorGain.gain.value = 0;
    src.connect(this.rotorTone); this.rotorTone.connect(chop); chop.connect(this.rotorGain); this.rotorGain.connect(this.master);
    src.start(); this.blade.start();
  },
  setMuted(m) {
    this.muted = m;
    if (this.ctx) this.master.gain.setTargetAtTime(m ? 0 : .5, this.ctx.currentTime, .03);
  },
  rotor(on, effort) {
    if (!this.ctx) return;
    const t = this.ctx.currentTime;
    this.rotorGain.gain.setTargetAtTime(on ? .34 + effort * .16 : 0, t, .15);
    this.blade.frequency.setTargetAtTime(11 + effort * 4, t, .2);
  },
  burst(freq, dur, vol, type = 'lowpass', when = 0) {
    if (!this.ctx || this.muted) return;
    const a = this.ctx, t = Math.max(a.currentTime, when), s = a.createBufferSource(), f = a.createBiquadFilter(), g = a.createGain();
    s.buffer = this.noise; f.type = type;
    f.frequency.setValueAtTime(freq, t);
    if (type === 'lowpass') f.frequency.exponentialRampToValueAtTime(50, t + dur);
    g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(.001, t + dur);
    s.connect(f); f.connect(g); g.connect(this.master);
    s.start(t, Math.random() * .5); s.stop(t + dur);
  },
  tone(f0, f1, dur, vol, type = 'square', when = 0) {
    if (!this.ctx || this.muted) return;
    const a = this.ctx, t = Math.max(a.currentTime, when), o = a.createOscillator(), g = a.createGain();
    o.type = type; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + dur);
    g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(.001, t + dur);
    o.connect(g); g.connect(this.master); o.start(t); o.stop(t + dur);
  },
  gun() { this.burst(2600, .07, .22); },
  shot() { this.burst(1500, .09, .1); },
  boom(size) { this.burst(500 + size * 5, .35 + size * .008, clamp(.25 + size * .006, 0, .8)); },
  rocket() { this.burst(1800, .5, .25, 'bandpass'); },
  hit() { this.tone(180, 60, .12, .2); },
  board() { this.tone(520, 780, .12, .14, 'triangle'); },
  saved() { this.tone(660, 1320, .18, .16, 'triangle'); },
  alarm() { this.tone(880, 660, .22, .12); },
  chime(notes) {
    if (!this.ctx) return;
    notes.forEach((n, i) => { const f = 440 * 2 ** ((n - 69) / 12); this.tone(f, f, .4, .16, 'triangle', this.ctx.currentTime + i * .13); });
  },
  // A sparse driving bass line, scheduled slightly ahead of time.
  music(tense) {
    if (!this.ctx || !this.playing) return;
    const t = this.ctx.currentTime, beat = tense ? .115 : .14;
    if (this.nextAt < t) this.nextAt = t + .05;
    const line = [0, null, 0, 0, null, 3, null, 0, 0, null, 0, 0, null, 7, 5, 3];
    while (this.nextAt < t + .12) {
      const s = this.step % 16, bar = Math.floor(this.step / 16) % 4, shift = [0, 0, -4, -2][bar], n = line[s];
      if (n !== null) { const f = 440 * 2 ** ((this.root + shift + n - 69) / 12); this.tone(f, f * .99, beat * 1.7, .13, 'sawtooth', this.nextAt); }
      if (s % 8 === 0) this.tone(120, 38, .16, .4, 'sine', this.nextAt);
      if (s % 8 === 4) this.burst(1900, .1, .1, 'bandpass', this.nextAt);
      if (s % 2 === 0) this.burst(7000, .03, .045, 'highpass', this.nextAt);
      this.nextAt += beat; this.step++;
    }
  }
};
