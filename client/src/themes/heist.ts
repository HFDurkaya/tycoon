// Heist: masked thieves on a red night, printed like a comic in three inks. Blender
// delivers codes for the inks (see blender/heist.py), so a revolution can swap the
// black and the red, spreading as dots.
import * as THREE from 'three';
import { hiss, tone } from '../audio.ts';
import type { Stage, Theme } from './theme.ts';

export const heist: Theme = {
  id: 'heist',
  label: 'Heist',
  title: ['PHANTOM', 'TYCOON'],
  page: '#0c0b0f',
  seats: ['#ffd21f', '#ff4257', '#3dbbff', '#5fe083'],
  idle: '#ffffff',
  around: '#fff3e6',
  revolt: '#fff3e6',
  banners: { round: '#d4101f', stop: '#ffd21f', reversal: '#3dbbff', counter: '#d4101f' },
  fonts: ['400 20px Anton', '600 20px "Barlow Condensed"'],

  drop: 18,
  bloom: { threshold: 0.98, smoothing: 0.1, intensity: 0.45, radius: 0.55 },
  vignette: { offset: 0.35, darkness: 0.4 },
  light: { table: 1, around: 1, tableLamp: 1.2, aroundLamp: 1 },
  card: { side: '#17171c', glow: '#ffd21f', paint: 1, rim: [0.93, 0.935], lift: 0.04, foil: 0 },

  surface: /* glsl */ `
    vec3 e = (viewMatrix * vec4(vP, 1.0)).xyz;
    vec2 s = e.xy / e.z * 105.0; // the dots belong to the page, not to the things on it
    float light = b.r + b.g + b.b;
    vec3 ink = light > 0.004 ? b / light : vec3(0.0, 0.0, 1.0); // white, red, black
    if (abs(vP.y + 3.4) < 0.02) { // the chequered roof
      vec2 q = sin(mat2(0.94, 0.342, -0.342, 0.94) * vP.xz * 1.62);
      float k = q.x * q.y, w = fwidth(k), white = smoothstep(-w, w, k);
      ink = mix(ink, vec3(white, 0.0, 1.0 - white), step(0.5, ink.r));
    }
    ink = mix(ink, ink.xzy, halftone(s * 0.22, uRevolt * 1.04));
    float lit = halftone(s, (light - 0.12) / 0.62);
    b = ink.r * mix(vec3(0.13, 0.10, 0.12), vec3(0.86, 0.82, 0.76), lit)
      + ink.g * mix(vec3(0.12, 0.001, 0.004), vec3(0.66, 0.006, 0.015), lit)
      + ink.b * mix(vec3(0.0016, 0.0014, 0.002), vec3(0.013, 0.012, 0.017), lit);
    g *= ink.r * 0.8 + ink.g * 0.4 + ink.b * 0.16;
    g.rg *= 0.3 + 0.7 * vec2(halftone(s + 0.5, g.r * 5.0), halftone(s, g.g * 4.0));`,
  sky: /* glsl */ `
    float ink = c.r, white = c.g;
    vec2 s = dir * 1.75, o = dir - vec2(-14.2, 5.0); // from the moon
    float flip = halftone(dir * 0.42, uRevolt * 1.04);
    float ray = sin(atan(o.y, o.x) * 15.0 + uTime * 0.12), w = fwidth(ray);
    ray = smoothstep(-w, w, ray);
    float beam = 0.0;
    for (int i = 0; i < 2; i++) { // searchlights
      float side = float(i) * 2.0 - 1.0;
      vec2 p = dir - vec2(side * 33.0 + 1.0, -9.0);
      float off = abs(atan(p.x, p.y) + side * 0.3 - sin(uTime * (0.31 + 0.07 * side) + side) * 0.5);
      beam = max(beam, (1.0 - smoothstep(0.05, 0.054, off)) * step(0.0, p.y));
    }
    float high = halftone(s, 0.05 + dir.y * 0.035 + (1.0 - ray) * 0.1);
    vec3 red = mix(vec3(0.66, 0.006, 0.015), vec3(0.47, 0.003, 0.01), 1.0 - ray);
    vec3 calm = mix(mix(red, vec3(0.16, 0.001, 0.005), high), vec3(0.95, 0.2, 0.17), beam * 0.55);
    vec3 night = mix(mix(vec3(0.035, 0.002, 0.005), vec3(0.008, 0.007, 0.01), ray), vec3(0.62, 0.008, 0.018), high * 0.5);
    c = mix(calm, mix(night, vec3(0.9, 0.86, 0.8), beam * 0.4), flip);
    c = mix(c, mix(vec3(0.2, 0.002, 0.006), vec3(0.1, 0.001, 0.004), flip), smoothstep(0.04, 0.2, ink));
    c = mix(c, mix(vec3(0.055, 0.001, 0.003), vec3(0.27, 0.002, 0.007), flip), smoothstep(0.24, 0.48, ink));
    c = mix(c, mix(vec3(0.004, 0.0035, 0.005), vec3(0.62, 0.006, 0.014), flip), smoothstep(0.55, 0.95, ink));
    if (length(o) < 4.74) white = mix(white, halftone(dir * 2.6, white), step(white, 0.985));
    c = mix(c, vec3(0.9, 0.86, 0.79), white);`,

  figure: {
    height: 0.95, bob: 0, scale: 0.86, farther: 0.6, outline: '#f4efe6',
    // Moves on a slow count, as if every drawing were held for a moment.
    move: /* glsl */ `
      float beat = floor(uTime * 7.0) / 7.0, hem = smoothstep(-1.4, -3.4, p.y);
      p.x += sin(beat * 2.1 + p.y * 2.3 + p.z * 1.4 + uSeat) * 0.06 * hem;
      p.z += sin(beat * 1.6 + p.x * 2.0 + uSeat * 2.0) * 0.04 * hem;
      float breath = sin(beat * 1.9 + uSeat * 1.7);
      p.y += breath * 0.022 * smoothstep(-3.0, 0.0, p.y);
      p.x += uBroken * (hash(floor(p.y * 5.0) + beat * 13.0) - 0.5) * 0.12;`,
    shade: /* glsl */ `
      if (!gl_FrontFacing) n = -n;
      vec2 s = vV.xy / max(vV.z, 0.1) * 105.0;
      vec3 key = normalize((viewMatrix * vec4(-0.5, 0.6, 0.62, 0.0)).xyz);
      bool dyed = vC.a > 0.25 && vC.a < 0.75;
      float most = max(vC.r, max(vC.g, vC.b));
      float black = dyed ? 0.0 : 1.0 - smoothstep(0.02, 0.05, most), red = dyed ? 0.0 : smoothstep(0.5, 0.7, (vC.r - vC.g) / max(vC.r, 0.001));
      float flip = halftone(s * 0.22, uRevolt * 1.04);
      vec3 paint = dyed ? uColor * (0.35 + 0.65 * vC.r) : vC.rgb;
      paint = mix(paint, vec3(0.5, 0.005, 0.012) * (0.4 + most * 70.0), black * flip * 0.9);
      paint = mix(paint, vec3(0.008, 0.007, 0.01), red * flip);
      black = mix(black, red, flip);
      float tone = dot(n, key) * 0.5 + 0.5;
      vec3 low = paint * vec3(0.2, 0.15, 0.22) + black * 0.002, high = paint + black * vec3(0.05, 0.05, 0.065);
      vec3 c = mix(low, high, halftone(s, (tone - 0.4) / 0.26));
      c = mix(c, vec3(0.004) + vec3(0.42, 0.004, 0.01) * halftone(s, 0.5 - vP.y * 0.15), uBroken);
      c *= 0.22 + 0.72 * min(uLevel, 1.12);
      if (vC.a < 0.25) c = mix(uColor * (0.5 + 0.7 * uLevel), vec3(0.01), uBroken);
      gl_FragColor = vec4(c, 1.0);`,
  },
  scenery(stage) {
    paper(stage);
  },
  sounds: {
    hover: () => hiss(4200, 5200, 0.02, 0.16),
    select: () => snap(),
    unselect: () => tone('square', 415, 311, 0.06, 0.1),
    play: (n = 1) => { for (let i = 0; i < n; i++) hiss(2400, 700, 0.09, 0.6, i * 0.07); bass(82, 0.26, 0.08); },
    pass: () => { bass(110, 0.12); bass(78, 0.15, 0.1); },
    turn: () => { bass(110, 0.13); bass(165, 0.13, 0.13); snap(0.26); },
    tick: () => snap(),
    stop: () => { stab([220, 277, 330, 392], 0.4); hiss(6000, 400, 0.35, 0.55); },
    spade: () => { hiss(9000, 800, 0.22, 0.75); stab([330, 392, 494, 587], 0.45, 0.16); },
    revolution: () => {
      [[0, 1], [0.21, 1.19], [0.42, 1.33], [0.7, 1.5], [0.84, 1.5]].forEach(([at, k]) => stab([110 * k, 220 * k, 262 * k, 330 * k], at > 0.8 ? 0.9 : 0.16, at));
      for (let i = 0; i < 8; i++) snap(i * 0.21);
      hiss(300, 8000, 0.8, 0.3);
      hiss(8000, 2500, 1, 0.4, 0.84);
    },
    finish: () => { [440, 523, 587, 622, 659, 880].forEach((f, i) => tone('sawtooth', f, f, 0.15, 0.13, i * 0.075)); stab([220, 277, 330, 440], 0.4, 0.47); },
    bankrupt: () => { [330, 311, 294, 262, 220].forEach((f, i) => tone('sawtooth', f, f * 0.98, 0.17, 0.15, i * 0.13)); stab([82, 110, 131, 156], 0.8, 0.68); },
    win: () => { [440, 440, 523, 587, 0, 622, 587, 523, 659, 880].forEach((f, i) => { if (f) tone('sawtooth', f, f, 0.15, 0.12, i * 0.13); bass([110, 131, 147, 165, 110][Math.floor(i / 2)], 0.16, i * 0.13); }); stab([220, 277, 330, 440], 0.7, 1.32); },
    emote: () => { snap(); tone('square', 659, 784, 0.1, 0.09, 0.05); },
  },
};

const snap = (at = 0) => { hiss(2300, 3200, 0.05, 0.75, at); tone('sine', 1500, 900, 0.03, 0.16, at); };
const bass = (f: number, vol: number, at = 0) => { tone('sawtooth', f, f * 0.98, 0.15, vol, at); tone('sine', f, f, 0.18, vol, at); };
/** A brass hit: a chord with a hard start. */
const stab = (chord: number[], len: number, at = 0) => { for (const f of chord) tone('sawtooth', f * 0.985, f, len, 0.09, at); hiss(1800, 900, 0.05, 0.3, at); };

/** Scraps of paper tumbling over the rooftops, also drawn on a slow count. */
function paper({ near, time, revolt }: Stage) {
  const N = 64, seed = new Float32Array(N * 4);
  for (let i = 0; i < seed.length; i++) seed[i] = Math.random();
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute([-0.13, -0.17, 0, 0.12, -0.19, 0, 0.14, 0.16, 0, -0.1, 0.2, 0], 3));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  g.setAttribute('seed', new THREE.InstancedBufferAttribute(seed, 4));
  g.instanceCount = N;
  const scraps = new THREE.Mesh(g, new THREE.ShaderMaterial({
    side: THREE.DoubleSide, uniforms: { uTime: time, uRevolt: revolt },
    vertexShader: /* glsl */ `
      attribute vec4 seed; uniform float uTime; varying float vKind;
      void main() {
        float t = floor(uTime * 12.0) / 12.0, fall = fract(seed.y - t * (0.022 + seed.z * 0.02));
        float a = t * (1.2 + seed.w * 2.0) + seed.x * 40.0, b = t * (0.9 + seed.z * 1.6) + seed.y * 40.0;
        vec3 p = position * (0.7 + seed.w * 0.8);
        p = vec3(p.x * cos(a) - p.y * sin(a), p.x * sin(a) + p.y * cos(a), 0.0);
        p = vec3(p.x, p.y * cos(b), p.y * sin(b));
        p += vec3((seed.x - 0.5) * 40.0 + sin(t * 0.7 + seed.w * 30.0) * 1.2, fall * 17.0 - 4.0, -6.5 - seed.z * 16.0);
        vKind = seed.w;
        gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      uniform float uRevolt; varying float vKind;
      void main() {
        vec3 odd = mix(vec3(0.008), vec3(0.66, 0.006, 0.015), step(0.5, uRevolt));
        gl_FragColor = vec4(vKind < 0.55 ? vec3(0.88, 0.84, 0.77) : odd, 1.0);
      }`,
  }));
  scraps.frustumCulled = false;
  near.add(scraps);
}
