// Pastel: clay toys around a table on a quiet terrace, with a very large sun behind.
// In a revolution the moon slides over the sun, dusk falls and the lanterns light up.
import * as THREE from 'three';
import { hiss, tone } from '../audio.ts';
import type { Stage, Theme } from './theme.ts';

export const pastel: Theme = {
  id: 'pastel',
  label: 'Pastel',
  title: ['PASTEL', 'TYCOON'],
  page: '#f3ecf7',
  seats: ['#3d63c4', '#c03a62', '#96600a', '#237a5b'],
  idle: '#8d86cc',
  around: '#ffdcae',
  revolt: '#e5583f',
  banners: { round: '#5a5bb8', stop: '#b3650b', reversal: '#3d63c4', counter: '#5a5bb8' },
  fonts: ['300 20px Outfit', '500 20px Outfit'],

  drop: 18,
  bloom: { threshold: 1, smoothing: 0.35, intensity: 0.55, radius: 0.7 },
  vignette: { offset: 0.3, darkness: 0.16 },
  light: { table: 0.25, around: 0.35, tableLamp: 1.05, aroundLamp: 1.5, gaps: 1 },
  card: { side: '#e3def0', glow: '#5a5bb8', paint: 1, rim: [0.93, 0.945], lift: 0, foil: 0, fade: { to: '#cfc7e4', keep: 0.28 } },

  // Lamps tint the clay instead of adding to it: by day everything is nearly white already.
  surface: /* glsl */ `
    float near = clamp(g.r * 1.7, 0.0, 1.0);
    b *= mix(vec3(1.0), mix(uTable, vec3(1.0), 0.45) * 1.25, near * 0.4 * (1.0 - uRevolt));
    b = mix(b, mix(vec3(dot(b, vec3(0.3, 0.5, 0.2))), b, 0.75) * vec3(0.23, 0.19, 0.46) + vec3(0.01, 0.007, 0.03), uRevolt);
    g.rg *= 1.0 + uRevolt * vec2(1.6, 3.4);`,
  sky: /* glsl */ `
    float land = texture2D(uMap, at).a, up = dir.y;
    // Day and dusk, from the horizon up.
    vec3 day = mix(vec3(1.0, 0.80, 0.73), vec3(0.93, 0.80, 0.90), smoothstep(-6.0, 5.0, up));
    day = mix(day, vec3(0.66, 0.74, 0.96), smoothstep(2.0, 17.0, up));
    vec3 night = mix(vec3(0.42, 0.13, 0.24), vec3(0.10, 0.06, 0.21), smoothstep(-6.0, 6.0, up));
    night = mix(night, vec3(0.025, 0.022, 0.095), smoothstep(3.0, 18.0, up));
    vec3 air = mix(day, night, uRevolt);
    vec2 cell = floor(dir * 1.4), star = fract(dir * 1.4) - 0.5;
    float lit = step(0.93, hash2(cell)) * (1.0 - smoothstep(0.03, 0.09, length(star))) * (0.55 + 0.45 * sin(uTime * 1.3 + hash2(cell + 7.0) * 40.0));
    air += vec3(0.8, 0.75, 1.0) * lit * smoothstep(0.55, 1.0, uRevolt) * smoothstep(2.0, 9.0, up);
    // The sun behind the far player, and the moon that covers it.
    vec2 s = dir - vec2(0.0, 2.4);
    float r = length(s), w = fwidth(r) * 0.8, sun = 1.0 - smoothstep(9.0 - w, 9.0 + w, r);
    air = mix(air, mix(air, vec3(1.0, 0.86, 0.66), 0.4), (1.0 - smoothstep(9.0, 15.0, r)) * (1.0 - uRevolt));
    air += vec3(1.0, 0.36, 0.22) * uRevolt * exp(-max(0.0, r - 9.0) * 0.32) * 0.75;
    vec3 face = mix(vec3(1.0, 0.80, 0.50), vec3(1.0, 0.62, 0.48), smoothstep(7.0, -7.0, s.y));
    air = mix(air, mix(face, vec3(1.5, 0.92, 0.6), uRevolt), sun);
    float shut = smoothstep(0.0, 1.0, uRevolt), m = length(s - vec2(24.0, 13.0) * (1.0 - shut) - vec2(0.12, 0.16)), mw = fwidth(m) * 0.8;
    float moon = (1.0 - smoothstep(8.55 - mw, 8.55 + mw, m)) * smoothstep(0.02, 0.12, uRevolt);
    air = mix(air, vec3(0.045, 0.03, 0.12), moon * mix(0.35, 1.0, shut));
    // Flat clouds drifting past.
    for (int i = 0; i < 5; i++) {
      float k = float(i), len = 5.0 + 3.0 * hash(k + 3.0), x = mod(k * 37.0 + uTime * (0.22 + 0.1 * hash(k)) + 80.0, 160.0) - 80.0, y = 3.0 + 9.5 * hash(k * 5.3 + 1.0);
      for (int j = 0; j < 2; j++) {
        vec2 p = dir - vec2(x + float(j) * len * 0.55, y - float(j) * 0.95);
        p.x -= clamp(p.x, -len * (1.0 - 0.35 * float(j)), len * (1.0 - 0.35 * float(j)));
        float d = length(p), cw = fwidth(d) * 0.8;
        air = mix(air, mix(vec3(1.0, 0.95, 0.94), vec3(0.17, 0.09, 0.27), uRevolt), (1.0 - smoothstep(0.5 - cw, 0.5 + cw, d)) * 0.72);
      }
    }
    c = mix(c, mix(vec3(dot(c, vec3(0.3, 0.5, 0.2))), c, 0.7) * vec3(0.20, 0.12, 0.34), uRevolt);
    c = mix(air, c, land);`,

  figure: {
    height: 0.95, bob: 0, scale: 0.86, farther: 0.6,
    // They sway like tumblers, hop a little on their turn and slump when bankrupt.
    move: /* glsl */ `
      float high = p.y + 3.58, hop = abs(sin(uTime * 3.2)) * uActive;
      p.y = -3.58 + high * (1.0 + 0.012 * sin(uTime * 1.3 + uSeat * 1.7) + 0.035 * hop - 0.1 * uBroken) + 0.10 * hop;
      p.x += high * high * 0.0045 * sin(uTime * 0.9 + uSeat * 2.0) + high * 0.07 * uBroken;`,
    shade: /* glsl */ `
      if (!gl_FrontFacing) n = -n;
      vec3 sun = normalize((viewMatrix * vec4(-0.55, 0.66, 0.5, 0.0)).xyz), back = normalize((viewMatrix * vec4(0.35, 0.5, -0.8, 0.0)).xyz);
      bool dyed = vC.a > 0.25 && vC.a < 0.75;
      vec3 tint = sqrt(uColor); // from the strong colour of the page to a pastel
      vec3 paint = dyed ? mix(tint, vec3(1.0), 0.22) * vC.r : vC.a < 0.25 ? mix(tint, vec3(1.0), 0.72) : vC.rgb;
      float soft = smoothstep(-0.75, 1.0, dot(n, sun)), edge = pow(clamp(1.0 - abs(dot(n, v)), 0.0, 1.0), 3.0);
      vec3 c = paint * mix(vec3(0.50, 0.45, 0.66), vec3(1.05, 1.0, 0.94), soft);
      c += paint * vec3(0.28, 0.2, 0.16) * max(0.0, dot(n, back)) + vec3(0.10, 0.08, 0.10) * edge;
      vec3 late = mix(vec3(dot(c, vec3(0.3, 0.5, 0.2))), c, 0.8) * vec3(0.30, 0.24, 0.52) + paint * vec3(0.95, 0.30, 0.22) * pow(max(0.0, dot(n, back)), 2.0) * 0.8 + paint * vec3(0.5, 0.2, 0.2) * edge;
      c = mix(c, late, uRevolt * 0.92);
      c = mix(c, vec3(dot(c, vec3(0.3, 0.5, 0.2))) * vec3(0.92, 0.9, 1.0), uBroken * 0.85);
      // Whoever is out of the round fades into the haze.
      vec3 haze = mix(vec3(0.80, 0.74, 0.86), vec3(0.07, 0.045, 0.15), uRevolt);
      gl_FragColor = vec4(mix(haze, c, clamp(0.32 + 0.8 * uLevel, 0.0, 1.0)), 1.0);`,
  },
  scenery(stage) {
    lanterns(stage);
  },
  sounds: {
    hover: () => tone('sine', 1320, 1320, 0.05, 0.04),
    select: () => wood(784, 0.2),
    unselect: () => wood(587, 0.18),
    play: (n = 1) => { for (let i = 0; i < n; i++) hiss(1100, 2600, 0.1, 0.2, i * 0.06); wood(392, 0.3, 0.08); wood(587, 0.2, 0.14); },
    pass: () => { wood(330, 0.22); wood(262, 0.22, 0.1); },
    turn: () => { wood(659, 0.24); wood(988, 0.24, 0.12); },
    tick: () => wood(1175, 0.12),
    stop: () => { [1047, 784, 587, 392].forEach((f, i) => wood(f, 0.24, i * 0.06)); hiss(3000, 500, 0.4, 0.2, 0.1); },
    spade: () => [523, 659, 784, 1047, 1319].forEach((f, i) => wood(f, 0.22, i * 0.06)),
    revolution: () => {
      [784, 740, 659, 587, 494, 440].forEach((f, i) => wood(f, 0.24, i * 0.16));
      [220, 262, 330, 494].forEach((f) => tone('sine', f, f, 2.2, 0.12, 0.95));
      hiss(400, 1600, 1.6, 0.12);
    },
    finish: () => [523, 659, 784, 988, 1175].forEach((f, i) => wood(f, 0.24, i * 0.09)),
    bankrupt: () => [440, 392, 349, 294, 220].forEach((f, i) => wood(f, 0.26, i * 0.2)),
    win: () => { [523, 659, 784, 1047, 988, 784, 1047, 1319].forEach((f, i) => wood(f, 0.24, i * 0.13)); [262, 330, 392, 523].forEach((f) => tone('sine', f, f, 1.4, 0.1, 1.05)); },
    error: () => { wood(233, 0.24); wood(220, 0.24, 0.09); },
    emote: () => { wood(1047, 0.16); wood(1319, 0.16, 0.07); },
  },
};

/** A soft mallet on wood. */
const wood = (f: number, vol: number, at = 0) => { tone('sine', f, f, 0.42, vol, at); tone('sine', f * 3.98, f * 3.98, 0.07, vol * 0.3, at); };

/** Paper balloons around the table: plain clay colours by day, lanterns at dusk. */
function lanterns({ near, time, revolt }: Stage) {
  const spots: [number, number, number, number, string][] = [
    [-8.6, 1.3, -11.5, 0.62, '#f9b9b4'], [-13.6, 2.3, -15, 0.85, '#fbdc9f'], [9.6, 2.3, -12.5, 0.8, '#d0c3f0'], [7.3, 0.7, -13.5, 0.42, '#b4e2cf'], [14.2, 1.1, -14.5, 0.6, '#fbdc9f'],
  ];
  const ball = new THREE.SphereGeometry(1, 40, 28), g = new THREE.InstancedBufferGeometry();
  g.index = ball.index;
  g.attributes = { ...ball.attributes };
  g.setAttribute('spot', new THREE.InstancedBufferAttribute(new Float32Array(spots.flatMap(([x, y, z, r]) => [x, y, z, r])), 4));
  g.setAttribute('tint', new THREE.InstancedBufferAttribute(new Float32Array(spots.flatMap((s) => new THREE.Color(s[4]).toArray())), 3));
  g.instanceCount = spots.length;
  const balloons = new THREE.Mesh(g, new THREE.ShaderMaterial({
    uniforms: { uTime: time, uRevolt: revolt },
    vertexShader: /* glsl */ `
      attribute vec4 spot; attribute vec3 tint; uniform float uTime; varying vec3 vN, vV, vT; varying float vRib;
      void main() {
        float a = atan(position.z, position.x), own = spot.x * 3.0 + spot.z;
        vec3 p = position * (1.0 - 0.035 * abs(sin(a * 7.0)) * (1.0 - position.y * position.y)) * spot.w;
        p.y *= 0.94;
        vec4 mv = viewMatrix * vec4(p + spot.xyz + vec3(0.25 * sin(uTime * 0.31 + own), 0.32 * sin(uTime * 0.47 + own * 1.7), 0.0), 1.0);
        vN = (viewMatrix * vec4(normal, 0.0)).xyz; vV = -mv.xyz; vT = tint; vRib = abs(sin(a * 7.0));
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: /* glsl */ `
      uniform float uRevolt; varying vec3 vN, vV, vT; varying float vRib;
      void main() {
        vec3 n = normalize(vN), v = normalize(vV), sun = normalize((viewMatrix * vec4(-0.55, 0.66, 0.5, 0.0)).xyz);
        vec3 day = vT * mix(vec3(0.62, 0.56, 0.76), vec3(1.05, 1.0, 0.95), smoothstep(-0.75, 1.0, dot(n, sun))) * (0.94 + 0.06 * vRib);
        float core = pow(max(0.0, dot(n, v)), 1.4);
        vec3 lamp = mix(vec3(1.0, 0.30, 0.20), vec3(1.65, 0.95, 0.5), core) * (0.85 + 0.15 * vRib);
        gl_FragColor = vec4(mix(day, lamp, smoothstep(0.35, 0.95, uRevolt)), 1.0);
      }`,
  }));
  balloons.frustumCulled = false;
  near.add(balloons);
}
