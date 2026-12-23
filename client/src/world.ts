// The 3D scene around the cards: renderer, camera, and the loading and swapping of
// themes. All lighting is baked in Blender, so every material is a cheap unlit shader.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { BloomEffect, EffectComposer, EffectPass, RenderPass, VignetteEffect } from 'postprocessing';
import { asset } from './assets.ts';
import { SEAT_DIR } from './cards.ts';
import { FOV, framing } from './framing.ts';
import type { Stage, Theme } from './themes/theme.ts';

const CHARACTERS = ['jack', 'queen', 'king', 'joker'];
const CAM_POS = new THREE.Vector3(0, 7, 11.6);
const CAM_TARGET = new THREE.Vector3(0, 0.1, -0.6);
const SEAT_DIST = 7.6;
const RAD = Math.PI / 180;

export interface FigureState { active: boolean; dim: boolean; broken: boolean; visible: boolean }

interface Figure { group: THREE.Group; body: THREE.Group; uniforms: Record<string, THREE.IUniform>; level: number; yaw: number }

/** Everything one theme put on screen, so it can be taken away again. */
interface Set { theme: Theme; root: THREE.Group; textures: THREE.Texture[]; atlas: THREE.Texture; card: THREE.BufferGeometry; figures: Figure[]; each: ((t: number, dt: number) => void)[] }

/** Small helpers every shader below can use. */
const COMMON = /* glsl */ `
  float hash(float n) { return fract(sin(n) * 43758.5453); }
  float hash2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash2(i), hash2(i + vec2(1, 0)), f.x), mix(hash2(i + vec2(0, 1)), hash2(i + vec2(1, 1)), f.x), f.y);
  }`;
/** Fragment shaders get these too. */
const COMMON_FRAGMENT = /* glsl */ `${COMMON}
  /** Printed dots, one per unit of p, that cover the share v of the paper. */
  float halftone(vec2 p, float v) {
    p = mat2(0.7071, -0.7071, 0.7071, 0.7071) * p * 6.2832;
    float t = 0.5 + 0.25 * (cos(p.x) + cos(p.y)), w = fwidth(t) * 0.75;
    return smoothstep(t - w, t + w, v * (1.0 + 2.0 * w) - w);
  }`;
const PLAIN = 'void main() { gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }';

export class World {
  renderer: THREE.WebGLRenderer;
  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(FOV, 1, 0.5, 600);
  /** Camera pose without the mouse sway; the hand is laid out against this. */
  rest = new THREE.PerspectiveCamera(FOV, 1, 0.5, 600);
  onResize: () => void = () => {};
  tall = false;
  view = { x: 1, up: 1, down: 1 };
  /** Pixels at the edges that belong to the phone: its camera, its own bar. */
  safeTop = 0;
  safeBottom = 0;

  private set!: Set;
  private composer: EffectComposer;
  private bloom: BloomEffect;
  private vignette: VignetteEffect;
  private time = { value: 0 };
  private tableColor = { value: new THREE.Color() };
  private aroundColor = { value: new THREE.Color() };
  private ripple = { value: 99 };
  private revolt = { value: 0 };
  private revoltGoal = 0;
  private turn: number | null = null;
  private seats = CHARACTERS.map((_, rel) => ({ rel, state: { active: false, dim: false, broken: false, visible: false } }));
  private pointer = new THREE.Vector2();
  private sway = new THREE.Vector2();
  private shake = 0;
  private ratio = Math.min(devicePixelRatio, 2);
  private frames = 0;
  private elapsed = 0;
  private before: { avg: number; ratio: number } | null = null;
  private slow = 0;
  private settled = false;

  constructor(canvas: HTMLCanvasElement) {
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', stencil: false, depth: false });
    this.scene.background = new THREE.Color();
    this.composer = new EffectComposer(this.renderer, { frameBufferType: THREE.HalfFloatType, multisampling: 4 });
    this.composer.addPass(new RenderPass(this.scene, this.camera));
    this.bloom = new BloomEffect({ mipmapBlur: true });
    this.vignette = new VignetteEffect();
    const finish = new EffectPass(this.camera, this.bloom, this.vignette);
    finish.dithering = true; // keeps smooth skies free of bands
    this.composer.addPass(finish);
    addEventListener('resize', () => this.resize());
    addEventListener('pointermove', (e) => e.pointerType !== 'touch' && this.pointer.set((e.clientX / innerWidth) * 2 - 1, (e.clientY / innerHeight) * 2 - 1));
    this.resize();
  }

  get theme() { return this.set.theme; }
  get cardAtlas() { return this.set.atlas; }
  get cardGeometry() { return this.set.card; }

  // ---- themes -----------------------------------------------------------

  /** Downloads a theme and builds it out of sight. The returned function puts it on stage. */
  async prepare(theme: Theme, progress: (f: number) => void = () => {}): Promise<() => void> {
    const files = ['cards.webp', 'sky.webp', 'top_base.webp', 'top_glow.webp', 'env_base.webp', 'env_glow.webp', ...(theme.extras ?? [])];
    const jobs = files.length + 2;
    let done = 0;
    const step = <T>(p: Promise<T>) => p.then((v) => { progress(++done / jobs); return v; });
    const gltf = new GLTFLoader(), images = new THREE.TextureLoader();
    const [table, people, ...textures] = await Promise.all([
      step(gltf.loadAsync(asset(theme.id, 'table.glb'))), step(gltf.loadAsync(asset(theme.id, 'characters.glb'))),
      ...files.map((f) => step(images.loadAsync(asset(theme.id, f)))),
      ...theme.fonts.map((f) => document.fonts.load(f)),
    ]) as [{ scene: THREE.Group }, { scene: THREE.Group }, ...THREE.Texture[]];
    textures.length = files.length;
    for (const t of textures) {
      t.colorSpace = THREE.SRGBColorSpace;
      t.anisotropy = Math.min(8, this.renderer.capabilities.getMaxAnisotropy());
    }
    const picture = (f: string) => textures[files.indexOf(f)];
    const find = (from: { scene: THREE.Group }, name: string) => (from.scene.getObjectByName(name) as THREE.Mesh).geometry;
    const shape = (name: string) => find(table, name).rotateX(-Math.PI / 2);

    const near = new THREE.Group(), far = new THREE.Group(), root = new THREE.Group();
    root.add(far, near);
    far.position.copy(CAM_POS);
    far.rotation.x = -theme.drop * RAD;
    const card = find(table, 'card').toNonIndexed(); // the files leave normals out; only cards need them
    card.computeVertexNormals();
    const set: Set = { theme, root, textures, atlas: picture('cards.webp'), card, figures: [], each: [] };
    this.buildTable(near, theme, shape, picture);
    this.buildSky(far, theme, picture('sky.webp'));
    set.figures = CHARACTERS.map((name, seat) => this.buildFigure(near, theme, seat, find(people, name)));
    theme.scenery({
      near, far, shape, picture, time: this.time, revolt: this.revolt, tableColor: this.tableColor, aroundColor: this.aroundColor,
      each: (fn) => set.each.push(fn),
    });

    // Upload and compile now, so nothing stutters when the theme appears.
    for (const t of textures) this.renderer.initTexture(t);
    await this.renderer.compileAsync(root, this.camera, this.scene);
    return () => this.use(set);
  }

  private use(set: Set) {
    const old = this.set;
    this.set = set;
    const { theme } = set;
    this.scene.add(set.root);
    (this.scene.background as THREE.Color).set(theme.page);
    this.bloom.luminanceMaterial.threshold = theme.bloom.threshold;
    this.bloom.luminanceMaterial.smoothing = theme.bloom.smoothing;
    this.bloom.intensity = theme.bloom.intensity;
    this.bloom.mipmapBlurPass.radius = theme.bloom.radius;
    this.vignette.offset = theme.vignette.offset;
    this.vignette.darkness = theme.vignette.darkness;
    this.tableColor.value.set(theme.idle);
    this.seats.forEach((s, seat) => this.seatFigure(seat, s.rel, s.state));
    // A lighter or heavier theme gets a fresh chance at full resolution.
    this.ratio = Math.min(devicePixelRatio, 2);
    this.before = null;
    this.settled = false;
    this.frames = this.elapsed = this.slow = 0;
    this.resize();
    if (!old) return;
    this.scene.remove(old.root);
    old.root.traverse((o) => {
      const m = o as THREE.Mesh;
      m.geometry?.dispose();
      (m.material as THREE.Material | undefined)?.dispose();
    });
    for (const t of old.textures) t.dispose();
  }

  // ---- scene building ---------------------------------------------------

  private still(parent: THREE.Group, geometry: THREE.BufferGeometry, material: THREE.ShaderMaterialParameters) {
    const m = new THREE.Mesh(geometry, new THREE.ShaderMaterial(material));
    m.matrixAutoUpdate = false;
    parent.add(m);
    return m;
  }

  private buildTable(near: THREE.Group, theme: Theme, shape: (n: string) => THREE.BufferGeometry, picture: (f: string) => THREE.Texture) {
    const { light } = theme;
    for (const part of ['top', 'env']) {
      const base = picture(`${part}_base.webp`), glow = picture(`${part}_glow.webp`);
      base.flipY = glow.flipY = false; // glTF UV convention
      this.still(near, shape(part), {
        uniforms: { uBase: { value: base }, uGlow: { value: glow }, uTable: this.tableColor, uAround: this.aroundColor, uRevolt: this.revolt, uTime: this.time },
        vertexShader: `varying vec2 vUv; varying vec3 vP; void main() { vUv = uv; vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
        fragmentShader: /* glsl */ `
          uniform sampler2D uBase, uGlow; uniform vec3 uTable, uAround; uniform float uRevolt, uTime; varying vec2 vUv; varying vec3 vP;
          ${COMMON_FRAGMENT}
          void main() {
            vec3 b = texture2D(uBase, vUv).rgb, g = texture2D(uGlow, vUv).rgb;
            ${theme.surface}
            gl_FragColor = vec4(b + g.r * uTable * ${light.table.toFixed(3)} + g.g * uAround * ${light.around.toFixed(3)}, 1.0);
          }`,
      });
    }
    const lamp = (name: string, color: { value: THREE.Color }, power: number) => this.still(near, shape(name), {
      side: THREE.DoubleSide, uniforms: { uColor: color }, vertexShader: PLAIN,
      fragmentShader: `uniform vec3 uColor; void main() { gl_FragColor = vec4(mix(uColor, vec3(1.0), 0.18) * ${power.toFixed(3)}, 1.0); }`,
    });
    lamp('lampsTable', this.tableColor, light.tableLamp);
    lamp('lampsAround', this.aroundColor, light.aroundLamp);
    // Seen through the gaps between the table's tiles; a ring runs outwards when a card lands.
    this.still(near, shape('gaps'), {
      side: THREE.DoubleSide, uniforms: { uColor: this.tableColor, uTime: this.time, uRipple: this.ripple },
      vertexShader: 'varying vec2 vP; void main() { vP = position.xz; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: /* glsl */ `
        uniform vec3 uColor; uniform float uTime, uRipple; varying vec2 vP;
        void main() {
          float r = length(vP), a = atan(vP.y, vP.x);
          float idle = 0.22 + 0.13 * sin(r * 2.2 - uTime * 1.6) + 0.08 * sin(a * 6.0 + uTime * 0.7);
          float d = (r - uRipple * 9.0) * 1.5; // squared by hand: pow() of a negative is NaN on some GPUs
          float wave = exp(-d * d) * 2.6 * (1.0 - smoothstep(0.0, 1.0, uRipple));
          gl_FragColor = vec4(mix(uColor * (idle + wave), mix(uColor, vec3(1.0), 0.72 - 0.5 * min(1.0, wave)), ${(light.gaps ?? 0).toFixed(3)}), 1.0);
        }`,
    });
  }

  private buildSky(far: THREE.Group, theme: Theme, map: THREE.Texture) {
    // The strip Blender rendered: 160 degrees across, -55..+20 degrees up.
    const R = 300, g = new THREE.PlaneGeometry(1, 1, 48, 24);
    const pos = g.attributes.position, uv = g.attributes.uv;
    for (let i = 0; i < pos.count; i++) {
      const lon = (uv.getX(i) - 0.5) * 160 * RAD, lat = (-55 + uv.getY(i) * 75) * RAD;
      pos.setXYZ(i, Math.sin(lon) * Math.cos(lat) * R, Math.sin(lat) * R, -Math.cos(lon) * Math.cos(lat) * R);
    }
    const m = this.still(far, g, {
      depthWrite: false, uniforms: { uMap: { value: map }, uRevolt: this.revolt, uTime: this.time },
      vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: /* glsl */ `
        uniform sampler2D uMap; uniform float uRevolt, uTime; varying vec2 vUv;
        ${COMMON_FRAGMENT}
        void main() {
          vec2 dir = vec2(vUv.x * 160.0 - 80.0, vUv.y * 75.0 - 55.0); // degrees right and up
          vec2 at = vUv;
          vec3 c = texture2D(uMap, at).rgb;
          ${theme.sky}
          gl_FragColor = vec4(c, 1.0);
        }`,
    });
    m.renderOrder = -1;
    m.frustumCulled = false;
  }

  private buildFigure(near: THREE.Group, theme: Theme, seat: number, geometry: THREE.BufferGeometry): Figure {
    const { figure } = theme;
    const uniforms = {
      uTime: this.time, uRevolt: this.revolt, uColor: { value: new THREE.Color(theme.seats[seat]) },
      uSeat: { value: seat }, uLevel: { value: 1 }, uActive: { value: 0 }, uBroken: { value: 0 },
    };
    const vertex = (extra = '') => /* glsl */ `
      attribute vec4 color; uniform float uTime, uSeat, uActive, uBroken;
      centroid varying vec3 vN, vV, vP; centroid varying vec4 vC;
      ${COMMON}
      void main() {
        vec3 p = position;
        ${figure.move}
        ${extra}
        vec4 mv = modelViewMatrix * vec4(p, 1.0);
        vN = normalMatrix * normal; vV = -mv.xyz; vC = color; vP = position;
        gl_Position = projectionMatrix * mv;
      }`;
    const body = new THREE.Group();
    body.add(new THREE.Mesh(geometry, new THREE.ShaderMaterial({
      transparent: true, side: THREE.DoubleSide, uniforms, vertexShader: vertex(),
      fragmentShader: /* glsl */ `
        uniform vec3 uColor; uniform float uTime, uSeat, uLevel, uActive, uBroken, uRevolt;
        centroid varying vec3 vN, vV, vP; centroid varying vec4 vC;
        ${COMMON_FRAGMENT}
        void main() {
          // Clamped throughout: one NaN here would be smeared over the screen by the bloom.
          vec3 n = vN / max(length(vN), 1e-4), v = vV / max(length(vV), 1e-4);
          ${figure.shade}
        }`,
    })));
    if (figure.outline) {
      body.add(new THREE.Mesh(geometry, new THREE.ShaderMaterial({
        side: THREE.BackSide, uniforms: { ...uniforms, uLine: { value: new THREE.Color(figure.outline) } }, vertexShader: vertex('p += normal * 0.035;'),
        fragmentShader: 'uniform vec3 uLine; uniform float uLevel; void main() { gl_FragColor = vec4(uLine * uLevel, 1.0); }',
      })));
    }
    body.scale.setScalar(figure.scale ?? 1);
    const group = new THREE.Group();
    group.add(body);
    if (figure.beam) {
      const cone = new THREE.Mesh(new THREE.CylinderGeometry(1.5, 0.95, 2.1, 40, 1, true), new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms,
        vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
        fragmentShader: `uniform vec3 uColor; uniform float uTime, uLevel; varying vec2 vUv;
          void main() { float a = pow(clamp(1.0 - vUv.y, 0.0, 1.0), 1.6) * (0.75 + 0.25 * sin(vUv.x * 90.0 + uTime)); gl_FragColor = vec4(uColor * a * 0.34 * uLevel, 1.0); }`,
      }));
      cone.position.y = -1.05;
      group.add(cone);
    }
    group.visible = false;
    near.add(group);
    return { group, body, uniforms, level: 1, yaw: 0 };
  }

  // ---- controls used by the game ----------------------------------------

  seatFigure(seat: number, rel: number, state: FigureState) {
    this.seats[seat] = { rel, state };
    const { group } = this.set.figures[seat];
    group.visible = state.visible && rel !== 0;
    group.position.copy(SEAT_DIR[rel]).multiplyScalar(SEAT_DIST).setY(rel === 2 ? this.theme.figure.farther ?? 0 : 0);
  }

  /** Screen position (CSS px) of the name plate for a relative seat. */
  plateAnchor(rel: number): { x: number; y: number } {
    // The far player's plate goes beside the head: there is no room above it.
    const p = SEAT_DIR[rel].clone().multiplyScalar(SEAT_DIST).add(rel === 2 ? this.tall ? new THREE.Vector3(0, 5.4, 0) : new THREE.Vector3(3.1, 2.7, 0) : new THREE.Vector3(0, 4.3, 0)).project(this.rest);
    return { x: ((p.x + 1) / 2) * innerWidth, y: ((1 - p.y) / 2) * innerHeight };
  }

  setTurn(seat: number | null) { this.turn = seat; }
  setRevolution(on: boolean) { this.revoltGoal = on ? 1 : 0; }
  pulse(shake = 0) { this.ripple.value = 0; this.shake = Math.max(this.shake, shake); }

  // ---- frame ------------------------------------------------------------

  private resize() {
    const aspect = innerWidth / innerHeight;
    Object.assign(this, framing(innerWidth, innerHeight));
    const { up, down } = this.view, y = (up + down) / 2, lower = (down - up) / 2;
    const page = getComputedStyle(document.documentElement);
    this.safeTop = parseFloat(page.getPropertyValue('--safe-top')) || 0;
    this.safeBottom = parseFloat(page.getPropertyValue('--safe-bottom')) || 0;
    for (const c of [this.camera, this.rest]) {
      c.aspect = aspect;
      c.fov = 2 * Math.atan(y) * (180 / Math.PI);
      if (lower) c.setViewOffset(innerWidth, innerHeight, 0, (lower / (2 * y)) * innerHeight, innerWidth, innerHeight);
      else c.clearViewOffset();
      c.position.copy(CAM_POS);
      c.lookAt(CAM_TARGET);
      c.updateProjectionMatrix();
      c.updateMatrixWorld();
    }
    this.renderer.setPixelRatio(this.ratio);
    this.composer.setSize(innerWidth, innerHeight);
    this.onResize();
  }

  /**
   * Trades resolution for frame rate, judged over 1.5 s windows. It takes two slow
   * ones in a row, as a single hiccup should not blur the rest of the game. A drop that
   * does not help (a capped display, a throttled tab) is undone and not tried again.
   */
  private adapt(dt: number) {
    if (dt > 0.25 || document.hidden) { this.frames = this.elapsed = this.slow = 0; return; }
    this.frames++;
    this.elapsed += dt;
    if (this.elapsed < 1.5) return;
    const avg = this.elapsed / this.frames;
    this.frames = this.elapsed = 0;
    if (this.settled) return;
    this.slow = avg > 1 / 45 ? this.slow + 1 : 0;
    let next = this.ratio;
    if (this.before && avg > this.before.avg * 0.92) { next = this.before.ratio; this.settled = true; }
    else if (this.slow > 1 && this.ratio > 0.65) { this.before = { avg, ratio: this.ratio }; next = this.ratio * 0.82; }
    else this.before = null;
    if (next !== this.ratio) { this.ratio = next; this.resize(); }
  }

  render(dt: number) {
    this.adapt(dt);
    dt = Math.min(dt, 0.2);
    const { theme, figures, each } = this.set;
    const t = (this.time.value += dt);
    this.ripple.value += dt * 1.1;
    const ease = (k: number) => 1 - Math.exp(-k * dt);
    this.revolt.value += (this.revoltGoal - this.revolt.value) * ease(3);
    this.tableColor.value.lerp(tmpColor.set(this.turn === null ? theme.idle : theme.seats[this.turn]), ease(5));
    this.aroundColor.value.set(theme.around).lerp(tmpColor.set(theme.revolt), this.revolt.value);

    this.sway.lerp(this.pointer, ease(2.5));
    this.shake *= Math.exp(-5 * dt);
    const j = () => (Math.random() - 0.5) * this.shake;
    this.camera.position.set(CAM_POS.x + this.sway.x * 0.45 + j(), CAM_POS.y - this.sway.y * 0.22 + j(), CAM_POS.z);
    this.camera.lookAt(CAM_TARGET);

    figures.forEach((f, seat) => {
      if (!f.group.visible) return;
      const { rel, state: s } = this.seats[seat], u = f.uniforms;
      const goal = s.broken ? 0.45 : s.active ? 1.25 : s.dim ? 0.4 : 0.85;
      u.uLevel.value = f.level += (goal - f.level) * ease(6);
      u.uActive.value += ((s.active ? 1 : 0) - u.uActive.value) * ease(6);
      u.uBroken.value += ((s.broken ? 1 : 0) - u.uBroken.value) * ease(2);
      // Face the table, turned a little towards you so profiles stay readable.
      const face = rel === 1 ? 0.95 : rel === 3 ? -0.95 : 0;
      f.yaw += (face + Math.sin(t * 0.5 + rel) * 0.1 - f.yaw) * ease(4);
      f.body.rotation.y = f.yaw;
      f.body.position.y = theme.figure.height + Math.sin(t * 1.1 + rel * 2) * theme.figure.bob + (s.active && theme.figure.beam ? 0.12 : 0);
    });
    for (const fn of each) fn(t, dt);
    this.composer.render(dt);
  }
}
const tmpColor = new THREE.Color();
