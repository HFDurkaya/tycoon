// Sound effects synthesised on the fly, so there is nothing to download. Themes
// replace the ones that should sound different.
const VOLUME = 1;
let ctx: AudioContext | null = null;
let out: GainNode;
let noise: AudioBuffer;
export let muted = localStorage.getItem('muted') === '1';

export function setMuted(m: boolean) {
  muted = m;
  localStorage.setItem('muted', m ? '1' : '0');
  if (ctx) out.gain.value = m ? 0 : VOLUME;
}

/** Silence while the app is in the background. */
export function hush(on: boolean) { if (ctx) void (on ? ctx.suspend() : ctx.resume()); }

/** Browsers only allow audio after a click or key press. */
export function unlock() {
  if (ctx) { void ctx.resume(); return; }
  ctx = new AudioContext();
  out = ctx.createGain();
  out.gain.value = muted ? 0 : VOLUME;
  const comp = ctx.createDynamicsCompressor();
  out.connect(comp).connect(ctx.destination);
  noise = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
  const d = noise.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
}

export function tone(type: OscillatorType, f0: number, f1: number, len: number, vol: number, at = 0) {
  if (!ctx) return;
  const t = ctx.currentTime + at, o = ctx.createOscillator(), g = ctx.createGain();
  o.type = type;
  o.frequency.setValueAtTime(f0, t);
  o.frequency.exponentialRampToValueAtTime(f1, t + len);
  g.gain.setValueAtTime(0.0001, t);
  g.gain.exponentialRampToValueAtTime(vol, t + 0.008);
  g.gain.exponentialRampToValueAtTime(0.0001, t + len);
  o.connect(g).connect(out);
  o.start(t);
  o.stop(t + len + 0.05);
}

export function hiss(f0: number, f1: number, len: number, vol: number, at = 0) {
  if (!ctx) return;
  const t = ctx.currentTime + at, s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
  s.buffer = noise;
  s.loop = true;
  f.type = 'bandpass';
  f.Q.value = 1.2;
  f.frequency.setValueAtTime(f0, t);
  f.frequency.exponentialRampToValueAtTime(f1, t + len);
  g.gain.setValueAtTime(vol, t);
  g.gain.exponentialRampToValueAtTime(0.0001, t + len);
  s.connect(f).connect(g).connect(out);
  s.start(t, Math.random() * 0.5);
  s.stop(t + len + 0.05);
}

const standard = {
  hover: () => tone('sine', 1500, 1700, 0.04, 0.07),
  select: () => tone('triangle', 620, 980, 0.08, 0.32),
  unselect: () => tone('triangle', 780, 480, 0.08, 0.26),
  play: (n = 1) => { hiss(900, 3600, 0.16, 0.4); tone('sine', 190, 70, 0.16, 0.5, 0.1); for (let i = 1; i < n; i++) hiss(1200, 4000, 0.1, 0.25, i * 0.05); },
  pass: () => tone('sine', 260, 150, 0.18, 0.45),
  deal: () => { for (let i = 0; i < 27; i++) hiss(1500 + (i % 5) * 300, 4200, 0.06, 0.24, 0.25 + i * 0.06); },
  turn: () => { tone('triangle', 660, 660, 0.12, 0.2); tone('triangle', 990, 990, 0.2, 0.2, 0.1); },
  tick: () => tone('square', 1100, 1000, 0.05, 0.13),
  stop: () => { tone('sawtooth', 900, 90, 0.35, 0.4); hiss(5000, 300, 0.4, 0.6); },
  spade: () => { tone('sawtooth', 300, 1800, 0.18, 0.28); tone('square', 1800, 200, 0.35, 0.2, 0.18); },
  revolution: () => { for (let i = 0; i < 3; i++) tone('sawtooth', 220, 880, 0.4, 0.18, i * 0.42); tone('sine', 70, 35, 1.4, 0.7); hiss(200, 5000, 1.2, 0.3); },
  finish: () => [523, 659, 784, 1047].forEach((f, i) => tone('triangle', f, f, 0.32, 0.22, i * 0.08)),
  bankrupt: () => { [440, 415, 349, 233].forEach((f, i) => tone('sawtooth', f, f * 0.97, 0.3, 0.14, i * 0.2)); hiss(3000, 100, 1, 0.3, 0.5); },
  win: () => [523, 659, 784, 1047, 784, 1047, 1319].forEach((f, i) => tone('square', f, f, 0.26, 0.15, i * 0.12)),
  error: () => tone('square', 170, 130, 0.18, 0.26),
  emote: () => tone('sine', 880, 1320, 0.14, 0.3),
};
export type Sounds = Partial<typeof standard>;

export let sfx = standard;
export function setSounds(own: Sounds = {}) { sfx = { ...standard, ...own }; }
