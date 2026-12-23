// Neon: holograms at a rooftop bar above a rainy city. The default theme.
import * as THREE from 'three';
import type { Stage, Theme } from './theme.ts';

export const neon: Theme = {
  id: 'neon',
  label: 'Neon',
  title: ['NEON', 'TYCOON'],
  page: '#0b0820',
  seats: ['#27e0ff', '#ff2f7e', '#ffb02e', '#3dff8f'],
  idle: '#8a4dff',
  around: '#8a4dff',
  revolt: '#ff1f2f',
  banners: { round: '#8a4dff', stop: '#ffb02e', reversal: '#27e0ff', counter: '#8a4dff' },
  fonts: ['900 20px Orbitron', '600 20px Rajdhani'],

  drop: 15,
  bloom: { threshold: 0.42, smoothing: 0.3, intensity: 0.85, radius: 0.72 },
  vignette: { offset: 0.28, darkness: 0.62 },
  light: { table: 0.75, around: 1, tableLamp: 1.15, aroundLamp: 1.25 },
  card: { side: '#897cc4', glow: '#bce1ff', paint: 0, rim: [0.86, 1], lift: 0.55, foil: 0.1 },

  surface: 'b = mix(b, vec3(dot(b, vec3(0.5))) * vec3(1.25, 0.28, 0.32), uRevolt * 0.75);',
  sky: `c *= 0.8;
    c = mix(c, vec3(dot(c, vec3(0.6, 0.5, 0.5))) * vec3(1.5, 0.16, 0.2), uRevolt * 0.85);`,
  figure: {
    height: 1.45, bob: 0.05, beam: true,
    move: /* glsl */ `
      float band = floor(p.y * 9.0 + uTime * 3.0), beat = floor(uTime * 11.0);
      float glitch = max(uBroken * 0.4, 0.25 * step(0.985, sin(uTime * 0.9 + uSeat * 2.5)));
      float on = step(1.0 - glitch, hash(band * 1.7 + beat * 3.1));
      p.x += on * (hash(band + beat) - 0.5) * 0.55;`,
    shade: /* glsl */ `
      float f = pow(clamp(1.0 - abs(dot(n, v)), 0.0, 1.0), 2.2);
      float key = max(0.0, dot(n, vec3(-0.398, 0.697, 0.597)));
      float scan = 0.86 + 0.14 * sin(vP.y * 95.0 - uTime * 5.0);
      float sweep = (1.0 - smoothstep(0.0, 0.12, abs(fract(vP.y * 0.2 - uTime * 0.13) - 0.5))) * 0.35;
      vec3 c = uColor * (0.05 + key * 0.13 + f * 0.95 + sweep * 0.3) + uColor * vC.r * 1.5;
      float base = smoothstep(-2.25, -1.5, vP.y);
      gl_FragColor = vec4(c * scan * uLevel, (0.62 + 0.38 * max(f, vC.r)) * base);`,
  },
  scenery(stage) {
    rain(stage);
    traffic(stage);
  },
};

function rain({ near, time, revolt }: Stage) {
  const N = 700;
  const seed = new Float32Array(N * 2 * 4);
  for (let i = 0; i < N; i++) {
    const s = [Math.random(), Math.random(), Math.random()];
    for (let k = 0; k < 2; k++) seed.set([...s, k], (i * 2 + k) * 4);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 2 * 3), 3));
  g.setAttribute('seed', new THREE.BufferAttribute(seed, 4));
  const drops = new THREE.LineSegments(g, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uTime: time, uRevolt: revolt },
    vertexShader: /* glsl */ `
      attribute vec4 seed; uniform float uTime; varying float vA;
      void main() {
        float t = fract(seed.y - uTime * (0.75 + seed.z * 0.35));
        vec3 p = vec3((seed.x - 0.5) * 46.0, t * 22.0 - 5.0 + seed.w * 0.85, -9.0 - seed.z * 22.0);
        p.x += p.y * 0.05; vA = seed.w * 0.22;
        gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
      }`,
    fragmentShader: 'uniform float uRevolt; varying float vA; void main() { gl_FragColor = vec4(mix(vec3(0.5, 0.6, 1.0), vec3(1.0, 0.25, 0.25), uRevolt) * vA, 1.0); }',
  }));
  drops.frustumCulled = false;
  near.add(drops);
}

/** Air traffic drifting between the towers. */
function traffic({ near, time }: Stage) {
  const M = 90, lanes = new Float32Array(M * 4), col = new Float32Array(M * 3);
  for (let i = 0; i < M; i++) {
    lanes.set([Math.random(), Math.floor(Math.random() * 6) / 6, Math.random(), Math.random() < 0.5 ? -1 : 1], i * 4);
    new THREE.Color(Math.random() < 0.5 ? '#ffd9a0' : '#ff3355').toArray(col, i * 3);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(M * 3), 3));
  g.setAttribute('lane', new THREE.BufferAttribute(lanes, 4));
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  const cars = new THREE.Points(g, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uTime: time },
    vertexShader: /* glsl */ `
      attribute vec4 lane; attribute vec3 color; uniform float uTime; varying vec3 vC;
      void main() {
        float x = fract(lane.x + lane.w * uTime * (0.008 + lane.z * 0.01));
        vec3 p = vec3((x - 0.5) * 300.0, -42.0 + lane.y * 46.0 + lane.z * 2.0, -95.0 - lane.y * 70.0);
        vC = color * smoothstep(0.0, 0.08, x) * (1.0 - smoothstep(0.92, 1.0, x));
        gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0); gl_PointSize = 5.0;
      }`,
    fragmentShader: 'varying vec3 vC; void main() { float d = length(gl_PointCoord - 0.5); gl_FragColor = vec4(vC * (1.0 - smoothstep(0.05, 0.5, d)) * 1.4, 1.0); }',
  }));
  cars.frustumCulled = false;
  near.add(cars);
}
