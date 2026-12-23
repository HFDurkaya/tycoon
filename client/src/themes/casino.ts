// Casino: the high table on a balcony above a gilded hall. A revolution is a
// jackpot: the lights turn red and it rains gold coins.
import * as THREE from 'three';
import { hiss, tone } from '../audio.ts';
import type { Stage, Theme } from './theme.ts';

export const casino: Theme = {
  id: 'casino',
  label: 'Casino',
  title: ['GRAND', 'TYCOON'],
  page: '#150b08',
  seats: ['#f4c04a', '#ff6a68', '#6cabff', '#5cd696'],
  idle: '#ffb648',
  around: '#ffb765',
  revolt: '#ff2a16',
  banners: { round: '#8f1019', stop: '#f4c04a', reversal: '#6cabff', counter: '#8f1019' },
  fonts: ['400 20px "DM Serif Display"', '500 20px Jost'],

  drop: 18,
  bloom: { threshold: 0.86, smoothing: 0.14, intensity: 0.62, radius: 0.7 },
  vignette: { offset: 0.3, darkness: 0.55 },
  light: { table: 0.8, around: 0.8, tableLamp: 1.5, aroundLamp: 1.7 },
  card: { side: '#dccfae', glow: '#e8a92c', paint: 1, rim: [0.88, 1], lift: 0.05, foil: 0.015 },

  surface: 'b = mix(b, vec3(dot(b, vec3(0.42, 0.43, 0.15))) * vec3(1.7, 0.26, 0.17), uRevolt * 0.82);',
  sky: /* glsl */ `
    float most = max(c.r, max(c.g, c.b));
    // The machines along the side walls blink one by one. The numbers are where sky() in casino.py puts them.
    vec2 a = vec2(abs(dir.x), dir.y) * 0.01745 + 1e-3;
    float along = 28.76 / tan(a.x) - 5.125, high = tan(a.y) / sin(a.x);
    vec2 machine = vec2(floor(along / 13.8) * 8.0 + floor(mod(along, 13.8) / 1.75), sign(dir.x));
    c *= 1.0 + step(abs(high + 0.504), 0.045) * smoothstep(0.2, 0.6, most) * (hash2(machine + floor(uTime * 2.0 + hash2(machine) * 9.0)) - 0.6) * 0.9;
    // Crystal glitters.
    c *= 1.0 + smoothstep(0.8, 1.0, most) * smoothstep(0.35, 0.7, c.b) * step(2.0, dir.y) * (noise(mat2(4.2, 3.1, -3.1, 4.2) * dir + vec2(uTime * 1.1, -uTime * 0.8)) - 0.5) * 0.35;
    c *= vec3(0.86, 0.8, 0.76);
    c = mix(c, vec3(dot(c, vec3(0.5, 0.4, 0.1))) * vec3(1.5, 0.13, 0.08), uRevolt * 0.85);`,

  figure: {
    height: 0.95, bob: 0, scale: 0.86, farther: 0.6,
    move: /* glsl */ `
      float breath = sin(uTime * 1.25 + uSeat * 1.7);
      p.y += breath * 0.014 * smoothstep(-3.2, -0.5, p.y);
      p.x += sin(uTime * 0.8 + p.y * 1.6 + uSeat) * 0.012 * smoothstep(-1.4, -3.4, p.y);`,
    shade: /* glsl */ `
      if (!gl_FrontFacing) n = -n;
      vec3 up = normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
      vec3 lamp = normalize((viewMatrix * vec4(-0.32, 0.8, 0.5, 0.0)).xyz), hall = normalize((viewMatrix * vec4(0.3, 0.42, -0.86, 0.0)).xyz);
      bool dyed = vC.a > 0.25 && vC.a < 0.75;
      float gold = dyed ? 0.0 : smoothstep(0.45, 0.3, vC.b / max(vC.r, 0.001)) * step(0.08, vC.r);
      float lit = max(0.0, dot(n, lamp)), back = max(0.0, dot(n, hall)), open = 0.5 + 0.5 * dot(n, up);
      float edge = pow(clamp(1.0 - abs(dot(n, v)), 0.0, 1.0), 2.6);
      vec3 paint = dyed ? vC.rgb * uColor * uColor * 0.55 : vC.rgb;
      vec3 c = paint * (vec3(1.75, 1.45, 1.08) * lit + vec3(0.95, 0.6, 0.32) * back + mix(vec3(0.14, 0.09, 0.07), vec3(0.42, 0.31, 0.22), open));
      if (dyed) c += uColor * edge * 0.35 * vC.r; // velvet catches the light at its edges
      else c += vec3(1.0, 0.85, 0.6) * pow(max(0.0, dot(reflect(-lamp, n), v)), 28.0) * 0.22;
      // Gold mirrors a hall it only guesses at: dark floor, warm ceiling, two bright lamps.
      vec3 r = reflect(-v, n);
      vec3 room = mix(vec3(0.13, 0.07, 0.035), vec3(0.85, 0.53, 0.26), smoothstep(-0.3, 0.55, dot(r, up)));
      room += vec3(2.4, 1.9, 1.3) * smoothstep(0.86, 0.96, dot(r, lamp)) + vec3(1.7, 1.15, 0.6) * smoothstep(0.7, 0.98, dot(r, hall));
      c = mix(c, room * vec3(1.0, 0.66, 0.25) * (0.35 + 0.95 * vC.r), gold);
      c *= 0.3 + 0.72 * uLevel;
      c = mix(c, c * vec3(1.35, 0.5, 0.42), uRevolt * 0.7);
      if (vC.a < 0.25) c = uColor * (0.3 + uLevel * 0.95);
      // A bankrupt player loses the gilding and turns to lead.
      float worn = smoothstep(uBroken * 1.3 - 0.25, uBroken * 1.3, noise(vP.xy * 4.0 + vP.z * 3.0) * 0.6 + noise(vP.xy * 17.0 - vP.z * 11.0) * 0.4);
      c = mix(vec3(dot(c, vec3(0.35, 0.45, 0.2))) * vec3(0.52, 0.56, 0.62), c, max(worn, 1.0 - step(0.01, uBroken)));
      gl_FragColor = vec4(c, 1.0);`,
  },
  scenery(stage) {
    motes(stage);
    jackpot(stage);
  },
  sounds: {
    hover: () => tone('sine', 2100, 2000, 0.03, 0.06),
    select: () => chip(2500),
    unselect: () => chip(1900),
    play: (n = 1) => { for (let i = 0; i < n; i++) hiss(1500, 5200, 0.12, 0.34, i * 0.06); tone('sine', 150, 72, 0.14, 0.5, 0.1); },
    pass: () => { for (const at of [0, 0.13]) { tone('sine', 230, 120, 0.07, 0.6, at); hiss(700, 300, 0.03, 0.4, at); } }, // a knock on the table
    turn: () => bell(1319, 0.2),
    tick: () => tone('triangle', 1500, 1400, 0.04, 0.16),
    stop: () => { bell(1568, 0.15); bell(1568, 0.15, 0.16); hiss(4000, 900, 0.3, 0.35); },
    spade: () => [1047, 1319, 1568, 2093, 2637].forEach((f, i) => bell(f, 0.13, i * 0.05)),
    revolution: () => {
      for (let i = 0; i < 16; i++) bell([1047, 1319, 1568, 2093][i % 4], 0.1, i * 0.09);
      for (let i = 0; i < 34; i++) chip(2200 + Math.random() * 2400, 0.45 + Math.random() * 1.7);
      tone('sine', 80, 40, 1.2, 0.6);
    },
    finish: () => [523, 659, 784, 1047, 1319, 1568].forEach((f, i) => bell(f, 0.11, i * 0.07)),
    bankrupt: () => { [311, 294, 277].forEach((f, i) => tone('sawtooth', f, f * 0.985, 0.34, 0.15, i * 0.36)); tone('sawtooth', 262, 233, 1, 0.17, 1.08); },
    win: () => { [523, 523, 523, 698, 880, 784, 1047].forEach((f, i) => tone('sawtooth', f, f, i > 5 ? 0.6 : 0.16, 0.1, [0, 0.13, 0.26, 0.39, 0.56, 0.73, 0.9][i])); for (let i = 0; i < 20; i++) chip(2300 + Math.random() * 2000, 0.9 + Math.random()); },
    emote: () => bell(1760, 0.09),
  },
};

const bell = (f: number, vol: number, at = 0) => { tone('sine', f, f, 0.75, vol, at); tone('sine', f * 2.76, f * 2.76, 0.22, vol * 0.35, at); };
const chip = (f: number, at = 0) => { tone('sine', f, f * 0.93, 0.05, 0.14, at); hiss(5200, 7600, 0.025, 0.3, at); };

/** Dust floating in the light over the table. */
function motes({ near, time, revolt }: Stage) {
  const N = 130, seed = new Float32Array(N * 4);
  for (let i = 0; i < seed.length; i++) seed[i] = Math.random();
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 3), 3));
  g.setAttribute('seed', new THREE.BufferAttribute(seed, 4));
  const dust = new THREE.Points(g, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uTime: time, uRevolt: revolt },
    vertexShader: /* glsl */ `
      attribute vec4 seed; uniform float uTime; varying float vA;
      void main() {
        float a = seed.x * 6.283 + uTime * (0.02 + seed.w * 0.03), r = 1.0 + sqrt(seed.y) * 9.0;
        vec3 p = vec3(cos(a) * r, 0.3 + seed.z * 6.0 + sin(uTime * 0.3 + seed.w * 40.0) * 0.5, sin(a) * r - 2.0);
        vA = (0.35 + 0.65 * sin(uTime * (0.6 + seed.w) + seed.x * 50.0)) * 0.5;
        vec4 mv = viewMatrix * vec4(p, 1.0);
        gl_Position = projectionMatrix * mv;
        gl_PointSize = (18.0 + 26.0 * seed.w) / -mv.z * 2.0;
      }`,
    fragmentShader: /* glsl */ `
      uniform float uRevolt; varying float vA;
      void main() {
        float d = length(gl_PointCoord - 0.5);
        gl_FragColor = vec4(mix(vec3(1.0, 0.72, 0.36), vec3(1.0, 0.25, 0.12), uRevolt) * max(0.0, vA) * (1.0 - smoothstep(0.1, 0.5, d)), 1.0);
      }`,
  }));
  dust.frustumCulled = false;
  near.add(dust);
}

/** Gold coins raining around the table while a revolution lasts. */
function jackpot({ near, time, revolt, each }: Stage) {
  const N = 150, seed = new Float32Array(N * 4), coin = new THREE.CylinderGeometry(0.17, 0.17, 0.035, 20);
  for (let i = 0; i < seed.length; i++) seed[i] = Math.random();
  const g = new THREE.InstancedBufferGeometry();
  g.index = coin.index;
  g.attributes = { ...coin.attributes };
  g.setAttribute('seed', new THREE.InstancedBufferAttribute(seed, 4));
  g.instanceCount = N;
  const rain = new THREE.Mesh(g, new THREE.ShaderMaterial({
    uniforms: { uTime: time, uRevolt: revolt },
    vertexShader: /* glsl */ `
      attribute vec4 seed; uniform float uTime, uRevolt; varying vec3 vN, vV; varying float vRim;
      vec3 turn(vec3 q, float a, float b) {
        q = vec3(q.x, q.y * cos(a) - q.z * sin(a), q.y * sin(a) + q.z * cos(a));
        return vec3(q.x * cos(b) + q.z * sin(b), q.y, q.z * cos(b) - q.x * sin(b));
      }
      void main() {
        float fall = fract(seed.y + uTime * (0.3 + seed.z * 0.22)), a = uTime * (5.0 + seed.w * 6.0) + seed.x * 40.0, b = seed.z * 40.0 + uTime * 1.5;
        // Behind the table anywhere, beside it only at the sides: never over your cards.
        float side = seed.x < 0.5 ? -1.0 : 1.0, depth = seed.w * 17.0 - 14.0;
        float x = side * (mix(0.0, 7.2, smoothstep(-8.0, -5.0, depth)) + abs(seed.x - 0.5) * 2.0 * 9.0);
        vec3 p = turn(position * step(seed.y * 0.9 + 0.05, uRevolt), a, b) + vec3(x, 11.0 - fall * 14.6, depth);
        vec4 mv = viewMatrix * vec4(p, 1.0);
        vN = (viewMatrix * vec4(turn(normal, a, b), 0.0)).xyz; vV = -mv.xyz; vRim = length(position.xz) / 0.17;
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: /* glsl */ `
      varying vec3 vN, vV; varying float vRim;
      void main() {
        vec3 n = normalize(vN), v = normalize(vV), r = reflect(-v, n);
        float shine = smoothstep(-0.4, 0.8, r.y) + 2.2 * smoothstep(0.8, 0.97, dot(r, normalize(vec3(-0.3, 0.75, 0.6))));
        gl_FragColor = vec4(vec3(1.0, 0.62, 0.18) * (0.28 + 0.8 * shine) * (0.72 + 0.28 * step(0.82, vRim)), 1.0);
      }`,
  }));
  rain.frustumCulled = false;
  near.add(rain);
  each(() => { rain.visible = revolt.value > 0.06; });
}
