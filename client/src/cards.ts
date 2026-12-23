// All 54 cards are one InstancedMesh: a single draw call. Each card eases
// towards a target pose; the game only ever says where cards belong.
import * as THREE from 'three';
import type { World } from './world.ts';
import type { Card } from '../../shared/engine.ts';

type Place = 'deck' | 'hand' | 'seat' | 'pile' | 'gone';

interface Item {
  card: Card | -1;
  place: Place;
  seat: number; // relative seat, for 'seat'
  play: number; // index of the play, for 'pile'
  pos: THREE.Vector3; quat: THREE.Quaternion; scale: number;
  toPos: THREE.Vector3; toQuat: THREE.Quaternion; toScale: number;
  wait: number; speed: number;
  span: number; // distance at launch, used for the flight arc
  glow: number; toGlow: number; shade: number; toShade: number;
}

/** Where each relative seat sits: 0 is you, then clockwise as seen from above. */
export const SEAT_DIR = [[0, 1], [-1, 0], [0, -1], [1, 0]].map(([x, z]) => new THREE.Vector3(x, 0, z));

/** How far from your eyes the hand is held; closer looks bigger. */
const HAND_DIST = 6, HAND_DIST_TALL = 5;
/** Windows this low are phones held sideways. The same number is in phone.css. */
export const PHONE_HEIGHT = 520;
const RAISE = 0.3; // how far a selected card lifts out of the hand
const BACK = 54;
const tmp = { m: new THREE.Matrix4(), p: new THREE.Vector3(), s: new THREE.Vector3(), q: new THREE.Quaternion(), e: new THREE.Euler() };

export class Cards {
  hover: Card | null = null;
  selected = new Set<Card>();
  /** Cards that can take part in a legal play; null leaves all lit. */
  playable: Set<Card> | null = null;
  fresh = new Set<Card>();

  private items: Item[] = [];
  private mesh: THREE.InstancedMesh;
  private cell: THREE.InstancedBufferAttribute;
  private fx: THREE.InstancedBufferAttribute;
  private world: World;
  private hand: Card[] = [];
  private plays = 0;
  private uniforms = {
    uTime: { value: 0 }, uAtlas: { value: null as THREE.Texture | null }, uSide: { value: new THREE.Color() }, uGlow: { value: new THREE.Color() },
    uPaint: { value: 0 }, uRim: { value: new THREE.Vector2() }, uLift: { value: 0 }, uFoil: { value: 0 }, uFade: { value: new THREE.Color() }, uKeep: { value: 0 },
  };

  constructor(world: World) {
    this.world = world;
    const g = world.cardGeometry.clone();
    this.cell = new THREE.InstancedBufferAttribute(new Float32Array(54), 1);
    this.fx = new THREE.InstancedBufferAttribute(new Float32Array(108), 2);
    for (const a of [this.cell, this.fx]) a.setUsage(THREE.DynamicDrawUsage);
    g.setAttribute('aCell', this.cell);
    g.setAttribute('aFx', this.fx);
    const mat = new THREE.ShaderMaterial({
      uniforms: this.uniforms,
      vertexShader: /* glsl */ `
        attribute float aCell; attribute vec2 aFx;
        varying vec2 vUv, vCard, vFx; varying float vSide; varying vec3 vN, vV;
        void main() {
          float c = normal.z > 0.5 ? aCell : ${BACK}.0;
          vec2 q = vec2(normal.z < -0.5 ? 1.0 - uv.x : uv.x, 1.0 - uv.y); // glTF puts v = 0 at the top
          float row = floor(c / 8.0 + 0.001), col = c - row * 8.0;
          vUv = vec2((col + q.x) / 8.0, 1.0 - (row + 1.0 - q.y) / 7.0);
          vCard = q; vFx = aFx; vSide = 1.0 - step(0.5, abs(normal.z));
          vec4 mv = modelViewMatrix * instanceMatrix * vec4(position, 1.0);
          vN = normalize(mat3(modelViewMatrix) * mat3(instanceMatrix) * normal); vV = normalize(-mv.xyz);
          gl_Position = projectionMatrix * mv;
        }`,
      fragmentShader: /* glsl */ `
        uniform sampler2D uAtlas; uniform vec3 uSide, uGlow, uFade; uniform float uTime, uPaint, uLift, uFoil, uKeep; uniform vec2 uRim;
        varying vec2 vUv, vCard, vFx; varying float vSide; varying vec3 vN, vV;
        /** Four sharp samples spread over the pixel, with the contrast that shrinking takes from fine print put back. */
        vec3 print() {
          vec2 a = dFdx(vUv), b = dFdy(vUv), p = a * 0.125 + b * 0.375, q = a * 0.375 - b * 0.125;
          vec3 ink = (texture2D(uAtlas, vUv + p, -1.0).rgb + texture2D(uAtlas, vUv - p, -1.0).rgb + texture2D(uAtlas, vUv + q, -1.0).rgb + texture2D(uAtlas, vUv - q, -1.0).rgb) * 0.25;
          return clamp(ink + (ink - texture2D(uAtlas, vUv, 1.0).rgb) * 0.45, 0.0, 1.0);
        }
        void main() {
          vec3 c = print();
          vec3 n = normalize(vN), v = normalize(vV);
          float sheen = pow(max(0.0, dot(reflect(-v, n), normalize(vec3(0.15, 0.75, 0.55)))), 14.0);
          vec3 foil = 0.5 + 0.5 * cos(6.283 * (vCard.x * 0.7 + vCard.y * 0.5 + n.x * 1.5 + vec3(0.0, 0.33, 0.67)));
          c += foil * sheen * uFoil + 0.012;
          float edge = max(abs(vCard.x - 0.5) * 2.0, abs(vCard.y - 0.5) * 2.0);
          float rim = vFx.x * smoothstep(uRim.x, uRim.y, edge) * (0.45 + 0.15 * sin(uTime * 5.0));
          c = mix(c * (1.0 + vFx.x * uLift) + uGlow * rim * (1.0 - uPaint), uGlow, min(1.0, rim * 2.0) * uPaint);
          c = mix(c, uSide * (1.0 + vFx.x * 2.0), vSide);
          gl_FragColor = vec4(mix(uFade, c, mix(vFx.y, 1.0, uKeep)), 1.0);
        }`,
    });
    this.mesh = new THREE.InstancedMesh(g, mat, 54);
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.frustumCulled = false;
    world.scene.add(this.mesh);
    this.dress();
    for (let i = 0; i < 54; i++) {
      this.items.push({
        card: -1, place: 'gone', seat: 0, play: 0, pos: new THREE.Vector3(0, -1, 0), quat: new THREE.Quaternion(), scale: 0,
        toPos: new THREE.Vector3(0, -1, 0), toQuat: new THREE.Quaternion(), toScale: 0, wait: 0, speed: 10, span: 0,
        glow: 0, toGlow: 0, shade: 1, toShade: 1,
      });
    }
  }

  /** Takes on the look of the current theme. */
  dress() {
    const u = this.uniforms, look = this.world.theme.card;
    u.uAtlas.value = this.world.cardAtlas;
    u.uSide.value.set(look.side);
    u.uGlow.value.set(look.glow);
    u.uPaint.value = look.paint;
    u.uRim.value.fromArray(look.rim);
    u.uLift.value = look.lift;
    u.uFoil.value = look.foil;
    u.uFade.value.set(look.fade?.to ?? '#000000');
    u.uKeep.value = look.fade?.keep ?? 0;
  }

  // ---- moving cards between places --------------------------------------

  private byCard(c: Card) { return this.items.find((i) => i.card === c && i.place !== 'gone'); }
  private take(from: (i: Item) => boolean): Item {
    return this.items.find(from) ?? this.items.find((i) => i.place === 'deck') ?? this.items.find((i) => i.place === 'gone')!;
  }

  private send(it: Item, wait = 0, speed = 10) { it.wait = wait; it.speed = speed; it.span = -1; }

  gatherDeck() {
    this.selected.clear();
    this.fresh.clear();
    this.playable = null;
    this.hand = [];
    this.plays = 0;
    this.items.forEach((it, i) => {
      it.card = -1;
      it.place = 'deck';
      it.toPos.set(0, 0.05 + i * 0.016, 0);
      this.euler(it.toQuat, Math.PI / 2, 0, 0.2);
      it.toScale = 1;
      it.toGlow = 0;
      it.toShade = 1;
      it.speed = 14;
      it.wait = 0;
      it.span = 0;
      if (it.scale < 0.01) { it.pos.copy(it.toPos); it.quat.copy(it.toQuat); }
    });
  }

  play(seat: number, cards: Card[]) {
    this.plays++;
    for (const c of cards) {
      const it = this.byCard(c) ?? this.take((i) => i.place === 'seat' && i.seat === seat);
      it.card = c;
      it.place = 'pile';
      it.play = this.plays;
      this.send(it, 0, 9);
      this.selected.delete(c);
    }
    this.hand = this.hand.filter((c) => !cards.includes(c));
    this.layout();
  }

  clearPile() {
    let k = 0;
    for (const it of this.items) if (it.place === 'pile') { it.place = 'gone'; it.card = -1; this.send(it, k++ * 0.018, 8); }
    this.layout();
  }

  /** Makes the table match a server snapshot, animating whatever differs. */
  sync(hand: Card[], counts: number[], trick: { cards: Card[] }[], { deal = false, partner = 0 } = {}) {
    let order = 0;
    const wait = () => (deal ? 0.25 + order++ * 0.03 : 0);
    const mine = new Set(hand);
    const down = new Set(trick.flatMap((t) => t.cards));

    // My cards that left my hand without being played went to another player.
    for (const it of this.items) {
      if (it.place === 'hand' && !mine.has(it.card)) {
        const short = (s: number) => this.items.filter((i) => i.place === 'seat' && i.seat === s).length < counts[s];
        const seat = partner && short(partner) ? partner : [1, 2, 3].find(short);
        it.card = -1;
        if (seat) { it.place = 'seat'; it.seat = seat; } else it.place = 'gone';
        this.send(it, 0, 6);
      }
      if (it.place === 'pile' && !down.has(it.card)) { it.place = 'gone'; it.card = -1; this.send(it); }
    }
    // Deal round the table so the cards fan out evenly.
    const need = [0, 1, 2, 3].map((s) => (s ? counts[s] - this.items.filter((i) => i.place === 'seat' && i.seat === s).length : 0));
    // Seats holding too many cards hand them on; my exchange partner's come to me.
    const spare = (x: Item) => x.place === 'seat' && need[x.seat] < 0;
    const missing = hand.filter((c) => this.byCard(c)?.place !== 'hand');
    for (let i = 0; i < 14; i++) {
      if (missing[i] !== undefined) {
        const c = missing[i];
        const it = this.byCard(c) ?? this.take((x) => spare(x) && (x.seat === partner || !(need[partner] < 0)));
        if (it.place === 'seat') need[it.seat]++;
        it.card = c;
        it.place = 'hand';
        this.send(it, wait(), deal ? 8 : 6);
      }
      for (const s of [1, 2, 3]) {
        if (need[s] <= 0) continue;
        need[s]--;
        const it = this.take((x) => x.place === 'deck' || spare(x));
        if (it.place === 'seat') need[it.seat]++;
        it.card = -1;
        it.place = 'seat';
        it.seat = s;
        this.send(it, wait(), 8);
      }
    }
    for (const s of [1, 2, 3]) {
      for (; need[s] < 0; need[s]++) {
        const it = this.items.find((i) => i.place === 'seat' && i.seat === s)!;
        it.place = 'gone';
        this.send(it, Math.random() * 0.3, 6);
      }
    }
    trick.forEach((t, k) => {
      if (t.cards.every((c) => this.byCard(c)?.place === 'pile')) return;
      for (const c of t.cards) {
        const it = this.byCard(c) ?? this.take((x) => x.place === 'deck');
        it.card = c;
        it.place = 'pile';
        it.play = k + 1;
        this.send(it);
      }
      this.plays = Math.max(this.plays, k + 1);
    });
    for (const it of this.items) if (it.place === 'deck') { it.place = 'gone'; it.card = -1; }
    this.hand = hand.slice();
    for (const c of [...this.selected]) if (!mine.has(c)) this.selected.delete(c);
    this.layout();
  }

  // ---- layout -----------------------------------------------------------

  private euler(q: THREE.Quaternion, x: number, y: number, z: number) { return q.setFromEuler(tmp.e.set(x, y, z, 'YXZ')); }

  /** Where the cards of your hand rest, seen from the camera. */
  private spots(): { x: number; y: number; z: number; tilt: number }[] {
    const { view, tall } = this.world, n = this.hand.length, d = tall ? HAND_DIST_TALL : HAND_DIST;
    const floor = -view.down * d + (tall ? (this.world.safeBottom / innerHeight) * (view.up + view.down) * d : 0);
    // A wide window leaves room for your name plate and the quick-chat column; phones fold the chat away.
    const low = !tall && innerHeight <= PHONE_HEIGHT;
    const share = tall ? 0.96 : low ? 0.73 : Math.min(0.74, 1 - 390 / innerWidth);
    const aside = low ? 0.05 * view.x * d : 0; // your plate is wider than the chat button
    const back = tall && n > 7 ? Math.floor(n / 2) : 0; // cards in the upper row, weakest first
    return this.hand.map((_, i) => {
      const row = i < back ? back : n - back, u = (i < back ? i : i - back) - (row - 1) / 2;
      const step = Math.min(tall ? 0.8 : 0.66, (2 * view.x * d * share - 1) / Math.max(1, (tall && back ? n - back : row) - 1));
      return { x: u * step + aside, y: floor + (tall ? 0.82 + (i < back ? 0.98 : 0) : 0.62) - u * u * (tall ? 0.003 : 0.0045), z: -d + i * 0.017, tilt: -u * (tall ? 0.008 : 0.014) };
    });
  }

  /** Height of the space your hand takes at the bottom of the window, in pixels. */
  handHeight() {
    const { view, tall } = this.world, d = tall ? HAND_DIST_TALL : HAND_DIST;
    const top = tall ? 0.82 + 0.98 + 0.7 : 0.62 + 0.7;
    return (top / ((view.up + view.down) * d)) * innerHeight + (tall ? this.world.safeBottom : 0);
  }

  layout() {
    const rest = this.world.rest;
    const spots = this.spots();
    for (const it of this.items) {
      if (it.place !== 'hand') continue;
      const s = spots[this.hand.indexOf(it.card)];
      const on = this.selected.has(it.card), hov = this.hover === it.card;
      it.toPos.set(s.x, s.y + (on ? RAISE : 0) + (hov ? 0.1 : 0), s.z).applyMatrix4(rest.matrixWorld);
      it.toQuat.copy(rest.quaternion).multiply(this.euler(tmp.q, 0, 0, s.tilt));
      it.toScale = hov ? 1.04 : 1;
      const lit = !this.playable || this.playable.has(it.card);
      it.toShade = lit ? 1 : 0.3;
      it.toGlow = on ? 1 : hov ? 0.5 : this.fresh.has(it.card) ? 0.7 : 0;
    }
    for (const s of [1, 2, 3]) {
      const mine = this.items.filter((i) => i.place === 'seat' && i.seat === s);
      const d = SEAT_DIR[s];
      const side = tmp.p.set(d.z, 0, -d.x).clone();
      const yaw = Math.atan2(d.x, d.z);
      mine.forEach((it, i) => {
        const u = i - (mine.length - 1) / 2;
        it.toPos.copy(d).multiplyScalar(5.35 + i * 0.012).addScaledVector(side, u * 0.21).setY(0.83 - u * u * 0.006);
        this.euler(it.toQuat, -0.22, yaw, -u * 0.045);
        it.toScale = 0.92;
        it.toShade = 0.85;
        it.toGlow = 0;
      });
    }
    const pile = this.items.filter((i) => i.place === 'pile');
    const newest = Math.max(0, ...pile.map((i) => i.play));
    for (const it of pile) {
      const set = pile.filter((i) => i.play === it.play);
      const u = set.indexOf(it) - (set.length - 1) / 2;
      const age = newest - it.play;
      if (age === 0) {
        // The play to beat floats and leans towards you.
        const big = this.world.tall ? 1.4 : 1;
        it.toPos.set(u * 1.12 * big, 1.3, 0.4 + set.indexOf(it) * 0.012);
        this.euler(it.toQuat, -0.72, 0, -u * 0.03);
        it.toScale = 1.4 * big;
        it.toShade = 1;
        it.toGlow = 0.12;
      } else {
        const a = it.play * 2.4;
        it.toPos.set(Math.cos(a) * 1.9 + u * 0.5, 0.05 + it.play * 0.022 + set.indexOf(it) * 0.016, Math.sin(a) * 1.3 - 0.9);
        this.euler(it.toQuat, -Math.PI / 2, 0, Math.sin(it.play * 5.1) * 0.7);
        it.toScale = 1;
        it.toShade = 0.5;
        it.toGlow = 0;
      }
    }
    for (const it of this.items) {
      if (it.place !== 'gone') continue;
      it.toPos.set(0, 0.4, -0.3);
      this.euler(it.toQuat, -Math.PI / 2, 0, 2.5);
      it.toScale = 0;
    }
  }

  /** Card under the pointer. Uses resting positions, so raised cards do not flicker. */
  pick(px: number, py: number): Card | null {
    const { view, tall } = this.world, d = tall ? HAND_DIST_TALL : HAND_DIST, spots = this.spots();
    const x = (px / innerWidth - 0.5) * 2 * view.x * d, y = (view.up - (py / innerHeight) * (view.up + view.down)) * d;
    for (let i = spots.length - 1; i >= 0; i--) {
      const s = spots[i], up = this.selected.has(this.hand[i]) ? RAISE : 0;
      if (Math.abs(x - s.x) < 0.5 && y < s.y + 0.7 + up && y > s.y - 0.8) return this.hand[i];
    }
    return null;
  }

  update(dt: number) {
    // The easing is stable at any step: coming back to a hidden tab finds the cards in place.
    this.uniforms.uTime.value += dt;
    for (let i = 0; i < 54; i++) {
      const it = this.items[i];
      if (it.wait > 0) it.wait -= dt;
      else {
        if (it.span < 0) it.span = it.pos.distanceTo(it.toPos);
        const k = 1 - Math.exp(-it.speed * dt);
        it.pos.lerp(it.toPos, k);
        it.quat.slerp(it.toQuat, k);
        it.scale += (it.toScale - it.scale) * k;
        it.glow += (it.toGlow - it.glow) * k;
        it.shade += (it.toShade - it.shade) * k;
      }
      const left = it.pos.distanceTo(it.toPos);
      const t = it.span > 1 && it.wait <= 0 ? Math.min(1, left / it.span) : 0;
      tmp.p.copy(it.pos);
      tmp.p.y += 4 * t * (1 - t) * Math.min(1.1, it.span * 0.12);
      this.mesh.setMatrixAt(i, tmp.m.compose(tmp.p, it.quat, tmp.s.setScalar(Math.max(it.scale, 1e-4))));
      this.cell.setX(i, it.card < 0 ? BACK : it.card);
      this.fx.setXY(i, it.glow, it.shade);
    }
    this.mesh.instanceMatrix.needsUpdate = this.cell.needsUpdate = this.fx.needsUpdate = true;
  }
}
