// Dunes: a stone terrace above an endless desert. In a revolution a sandstorm
// closes in and a giant worm rises out of the sand.
import * as THREE from 'three';
import { hiss, tone } from '../audio.ts';
import type { Stage, Theme } from './theme.ts';

const RAD = Math.PI / 180;

export const dunes: Theme = {
  id: 'dunes',
  label: 'Dunes',
  title: ['SPICE', 'TYCOON'],
  page: '#1c0f08',
  seats: ['#ffc53d', '#ff6a4d', '#5bb8ff', '#8fe08a'],
  idle: '#ff7a1a',
  around: '#ffa24a',
  revolt: '#e02a10',
  banners: { round: '#f0a63c', stop: '#ffc53d', reversal: '#5bb8ff', counter: '#f0a63c' },
  fonts: ['700 20px Syncopate', '400 20px Syncopate', '500 20px Jost'],

  drop: 18,
  bloom: { threshold: 0.86, smoothing: 0.12, intensity: 0.7, radius: 0.74 },
  vignette: { offset: 0.3, darkness: 0.5 },
  light: { table: 0.8, around: 0.7, tableLamp: 1.5, aroundLamp: 1.15 },
  card: { side: '#c9a873', glow: '#ff8a1e', paint: 1, rim: [0.86, 1], lift: 0.1, foil: 0.02 },

  surface: /* glsl */ `
    if (vP.y < -2.75) { // sand streaming over the paving
      vec2 q = vP.xz * vec2(0.42, 1.25);
      float bend = noise(q * 0.9 + 3.0) * 1.6;
      float s = noise(vec2(q.x - uTime * 1.1, q.y + bend) * 1.3) * noise(vec2(q.x * 2.0 - uTime * 3.2, q.y * 2.6 + bend * 2.0));
      b *= 1.0 + smoothstep(0.24, 0.62, s) * (0.7 + 1.1 * uRevolt);
    }
    b = mix(b, vec3(dot(b, vec3(0.45, 0.42, 0.13))) * vec3(1.05, 0.33, 0.17), uRevolt * 0.8);`,
  sky: /* glsl */ `
    float low = 1.0 - smoothstep(0.0, 5.0, abs(dir.y + 0.5));
    at.x += sin(dir.y * 11.0 + uTime * 1.7) * 0.00035 * low; // heat over the dunes
    at.y += sin(dir.x * 5.0 - uTime * 2.1 + dir.y * 7.0) * 0.0005 * low;
    c = texture2D(uMap, at).rgb;
    float dust = noise(vec2(dir.x * 0.11 - uTime * 0.09, dir.y * 0.55)) * noise(vec2(dir.x * 0.32 - uTime * 0.21, dir.y * 1.3 + 7.0));
    c = mix(c, vec3(0.95, 0.56, 0.27), dust * 0.5 * low);
    // The storm: red dust that swallows the horizon.
    float wall = noise(vec2(dir.x * 0.16 - uTime * 0.35, dir.y * 0.22 + 1.0)) * 0.6 + noise(vec2(dir.x * 0.5 - uTime * 0.9, dir.y * 0.7)) * 0.4;
    vec3 storm = vec3(dot(c, vec3(0.5, 0.4, 0.1))) * vec3(0.78, 0.17, 0.065);
    storm = mix(storm, vec3(0.2, 0.045, 0.02), wall * smoothstep(18.0, 1.0, dir.y) * 0.85);
    c = mix(c, storm, uRevolt * 0.94);`,

  figure: {
    height: 0.95, bob: 0.012, scale: 0.86, farther: 0.6,
    move: /* glsl */ `
      float hem = smoothstep(-1.4, -3.4, p.y); // robes stir in the wind
      p.x += (sin(uTime * 1.7 + p.y * 2.3 + p.z * 1.4 + uSeat) * 0.05 + sin(uTime * 4.1 + p.x * 3.0) * 0.018) * hem;
      p.z += sin(uTime * 1.3 + p.x * 2.0 + uSeat * 2.0) * 0.035 * hem;`,
    shade: /* glsl */ `
      if (!gl_FrontFacing) n = -n;
      vec3 sun = normalize((viewMatrix * vec4(-0.522, 0.358, -0.774, 0.0)).xyz), up = normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
      bool dyed = vC.a > 0.25 && vC.a < 0.75;
      vec3 paint = dyed ? vC.rgb * uColor * uColor * 0.62 : vC.rgb;
      float lit = max(0.0, dot(n, sun)), open = 0.5 + 0.5 * dot(n, up);
      vec3 c = paint * (vec3(3.4, 2.05, 1.15) * lit + mix(vec3(0.42, 0.25, 0.17), vec3(1.05, 0.74, 0.55), open));
      float edge = pow(clamp(1.0 - abs(dot(n, v)), 0.0, 1.0), 3.0);
      c += (paint * 1.6 + vec3(0.09, 0.05, 0.025)) * edge * vec3(1.6, 0.95, 0.5) * (0.35 + lit);
      c += vec3(1.0, 0.7, 0.4) * pow(max(0.0, dot(reflect(-sun, n), v)), 22.0) * 0.16;
      c *= 0.3 + 0.72 * uLevel;
      c = mix(c, vec3(dot(c, vec3(0.45, 0.42, 0.13))) * vec3(1.25, 0.4, 0.2), uRevolt * 0.6);
      if (vC.a < 0.25) c = (vC.r > 0.9 && vC.b > 0.9 ? uColor : vC.rgb * 1.6) * (0.35 + uLevel * 1.05);
      // A bankrupt player crumbles into sand.
      float grain = noise(vP.xy * 7.0 + vP.z * 5.0) * 0.6 + noise(vP.xy * 26.0 + vP.z * 19.0) * 0.4;
      float worn = uBroken * 0.52;
      if (grain < worn) discard;
      c = mix(c, vec3(0.62, 0.36, 0.17) * (0.35 + lit), smoothstep(worn + 0.14, worn, grain) * step(0.01, uBroken) + uBroken * 0.35);
      gl_FragColor = vec4(c, 1.0);`,
  },
  extras: ['worm.webp'],
  scenery(stage) {
    sand(stage);
    flyers(stage);
    worm(stage);
  },
  sounds: {
    hover: () => tone('sine', 900, 840, 0.04, 0.09),
    select: () => { tone('sine', 440, 587, 0.12, 0.34); hiss(2600, 1800, 0.04, 0.2); },
    unselect: () => tone('sine', 523, 392, 0.12, 0.3),
    play: (n = 1) => { hiss(700, 2600, 0.2, 0.42); drum(88, 0.55, 0.1); for (let i = 1; i < n; i++) drum(110, 0.35, 0.1 + i * 0.09); },
    pass: () => tone('sine', 165, 110, 0.32, 0.5),
    deal: () => { for (let i = 0; i < 27; i++) hiss(900 + (i % 4) * 250, 2600, 0.07, 0.26, 0.25 + i * 0.06); drum(65, 0.4); drum(65, 0.4, 0.9); },
    turn: () => { tone('sine', 440, 440, 0.2, 0.15); tone('sine', 466, 440, 0.45, 0.15, 0.16); },
    tick: () => tone('triangle', 820, 640, 0.05, 0.24),
    stop: () => { for (const [at, f] of [[0, 120], [0.09, 100], [0.18, 62]]) drum(f, 0.42, at); hiss(3000, 250, 0.5, 0.35); },
    spade: () => { hiss(7000, 1700, 0.4, 0.4); tone('sine', 2350, 2050, 0.6, 0.12); drum(70, 0.45, 0.2); },
    revolution: () => {
      for (let i = 0; i < 5; i++) drum(46, 0.8, i * 0.36); // the thumper calls, the worm answers
      hiss(90, 420, 2.3, 0.9);
      for (const f of [73.4, 110, 147]) tone('sawtooth', f, f * 0.97, 2.1, 0.07, 0.3);
    },
    finish: () => [294, 311, 370, 392, 440, 587].forEach((f, i) => tone('triangle', f, f, 0.36, 0.24, i * 0.09)),
    bankrupt: () => { hiss(3600, 180, 1.5, 0.5); [392, 370, 311, 294].forEach((f, i) => tone('triangle', f, f * 0.97, 0.42, 0.26, i * 0.22)); drum(50, 0.5, 0.95); },
    win: () => { [294, 370, 440, 587, 622, 587, 740].forEach((f, i) => tone('triangle', f, f, 0.34, 0.24, i * 0.15)); for (let i = 0; i < 7; i++) drum(i % 2 ? 110 : 62, 0.35, i * 0.15); },
    error: () => tone('sine', 140, 95, 0.25, 0.5),
    emote: () => tone('sine', 587, 784, 0.16, 0.3),
  },
};

/** A big hand drum. */
const drum = (f: number, vol: number, at = 0) => { tone('sine', f * 2.1, f, 0.32, vol, at); hiss(420, 140, 0.07, vol * 0.7, at); };

/** Grains carried over the terrace, faster and thicker in the storm. */
function sand({ near, revolt, each }: Stage) {
  const N = 520, seed = new Float32Array(N * 2 * 4);
  for (let i = 0; i < N; i++) {
    const s = [Math.random(), Math.random(), Math.random()];
    for (let k = 0; k < 2; k++) seed.set([...s, k], (i * 2 + k) * 4);
  }
  const g = new THREE.BufferGeometry(), wind = { value: 0 };
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 2 * 3), 3));
  g.setAttribute('seed', new THREE.BufferAttribute(seed, 4));
  const grains = new THREE.LineSegments(g, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uWind: wind, uRevolt: revolt },
    vertexShader: /* glsl */ `
      attribute vec4 seed; uniform float uWind, uRevolt; varying float vA;
      void main() {
        float t = fract(seed.x + uWind * (0.11 + seed.z * 0.09)), low = seed.y * seed.y;
        vec3 p = vec3((t - 0.5) * 44.0 + seed.w * (0.35 + 0.5 * uRevolt), -3.3 + low * (4.5 + 5.0 * uRevolt), 7.0 - seed.z * 24.0);
        p.y += sin(p.x * 0.7 + seed.z * 40.0) * 0.16 * (0.4 + low * 2.0);
        vA = seed.w * (0.16 + 0.3 * uRevolt) * (1.0 - low * 0.6);
        gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
      }`,
    fragmentShader: 'uniform float uRevolt; varying float vA; void main() { gl_FragColor = vec4(mix(vec3(1.0, 0.72, 0.4), vec3(1.0, 0.3, 0.12), uRevolt) * vA, 1.0); }',
  }));
  grains.frustumCulled = false;
  near.add(grains);
  each((_, dt) => { wind.value += dt * (1 + 2.4 * revolt.value); });
}

/** Three flyers cross the sky now and then, wings beating. They stay away during a storm. */
function flyers({ far, time, shape, revolt, each }: Stage) {
  const geometry = shape('flyer');
  const material = new THREE.ShaderMaterial({
    side: THREE.DoubleSide, transparent: true, uniforms: { uTime: time },
    vertexShader: /* glsl */ `
      uniform float uTime; varying float vWing;
      void main() {
        vec3 p = position;
        vWing = smoothstep(0.3, 0.7, abs(p.x));
        p.y += sin(uTime * 34.0 + modelMatrix[3].x * 0.01 + p.z * 2.0) * abs(p.x) * 0.34 * vWing;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
      }`,
    fragmentShader: 'varying float vWing; void main() { gl_FragColor = vec4(mix(vec3(0.13, 0.06, 0.035), vec3(0.3, 0.15, 0.08), vWing), 1.0 - vWing * 0.45); }',
  });
  const flock = [[0, 0, 0], [-7, 1.6, 9], [-9, -1.1, -8]].map(([x, y, z]) => {
    const m = new THREE.Mesh(geometry, material);
    m.scale.setScalar(2.3);
    m.position.set(x, y, z);
    m.rotation.set(0.05, -Math.PI / 2, 0, 'YXZ'); // nose along +x
    return m;
  });
  const group = new THREE.Group();
  group.add(...flock);
  far.add(group);
  const LAP = 44, FLIGHT = 27;
  each((t) => {
    const lap = Math.floor(t / LAP), u = (t - lap * LAP) / FLIGHT, way = lap % 2 ? -1 : 1;
    group.visible = u < 1 && revolt.value < 0.6;
    if (!group.visible) return;
    const az = (u - 0.5) * 118 * way * RAD, el = (6.2 + 2.2 * Math.sin(lap * 2.4) + 1.2 * Math.sin(u * 5)) * RAD, d = 150;
    group.position.set(Math.sin(az) * d, Math.sin(el) * d, -Math.cos(az) * d);
    group.rotation.set(0, (way < 0 ? Math.PI : 0) - az, 0);
    flock.forEach((m, i) => { m.rotation.z = Math.sin(t * 0.9 + i * 2) * 0.13; });
  });
}

/** A sprite of the worm, bent and pushed up out of the dunes, with dust at its foot. */
function worm({ far, time, revolt, picture, each }: Stage) {
  const W = 52, H = W * (1100 / 900), rise = { value: 0 };
  const group = new THREE.Group(), az = -20 * RAD, d = 250;
  group.position.set(Math.sin(az) * d, -5 * RAD * d, -Math.cos(az) * d);
  group.rotation.y = -az;
  const body = new THREE.Mesh(new THREE.PlaneGeometry(W, H, 12, 28).translate(0, H / 2, 0), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: { uMap: { value: picture('worm.webp') }, uTime: time, uRise: rise },
    vertexShader: /* glsl */ `
      uniform float uTime, uRise; varying vec2 vUv; varying vec3 vP;
      void main() {
        vUv = uv; vec3 p = position; float k = uv.y * uv.y;
        p.y -= (1.0 - uRise) * ${(H * 1.04).toFixed(2)};
        p.x += (sin(uTime * 0.7) * 3.2 + sin(uTime * 1.9 + uv.y * 4.0) * 0.8 * uRise) * k;
        p.y += sin(uTime * 0.9 + 1.0) * 1.1 * k;
        vP = p; gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      uniform sampler2D uMap; varying vec2 vUv; varying vec3 vP;
      void main() {
        vec4 t = texture2D(uMap, vUv);
        float a = t.a * smoothstep(0.0, 6.0, vP.y);
        if (a < 0.004) discard;
        gl_FragColor = vec4(t.rgb * vec3(0.62, 0.27, 0.16), a);
      }`,
  }));
  const cloud = new THREE.Mesh(new THREE.PlaneGeometry(96, 40).translate(-6, 10, 0.5), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: { uTime: time, uRise: rise },
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: /* glsl */ `
      uniform float uTime, uRise; varying vec2 vUv;
      float hash2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
        return mix(mix(hash2(i), hash2(i + vec2(1, 0)), f.x), mix(hash2(i + vec2(0, 1)), hash2(i + vec2(1, 1)), f.x), f.y); }
      void main() {
        vec2 q = vec2((vUv.x - 0.5) * 2.0, vUv.y);
        float body = (1.0 - smoothstep(0.1, 1.0, abs(q.x))) * (1.0 - smoothstep(0.1, 0.95, q.y + q.x * q.x * 0.6)) * smoothstep(0.0, 0.16, q.y);
        vec2 p = vec2(q.x * 3.0 - uTime * 0.3, q.y * 2.4 - uTime * 0.7);
        float n = noise(p) * 0.55 + noise(p * 2.3) * 0.3 + noise(p * 5.1) * 0.15;
        float a = smoothstep(0.22, 0.7, body * (0.45 + n)) * smoothstep(0.0, 0.25, uRise) * 0.95;
        gl_FragColor = vec4(mix(vec3(0.2, 0.05, 0.02), vec3(0.62, 0.2, 0.075), n * 0.7 + q.y * 0.4), a);
      }`,
  }));
  body.renderOrder = 1;
  cloud.renderOrder = 2;
  group.add(body, cloud);
  far.add(group);
  each((_, dt) => {
    rise.value += ((revolt.value > 0.5 ? 1 : 0) - rise.value) * (1 - Math.exp(-1.3 * dt));
    group.visible = rise.value > 0.01;
  });
}
