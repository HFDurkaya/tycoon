// Runs whole games through the client's card layer and checks that the cards on
// the table always match the game: the same events and snapshots, no renderer.
import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import * as E from '../shared/engine.ts';
import { chooseBotGive, chooseBotPlay } from '../shared/bot.ts';
import { Cards } from '../client/src/cards.ts';
import { neon } from '../client/src/themes/neon.ts';
import { framing } from '../client/src/framing.ts';
import type { World } from '../client/src/world.ts';

Object.assign(globalThis, { innerWidth: 1600, innerHeight: 900 });

function rng(seed: number) {
  return () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

function makeCards() {
  const rest = new THREE.PerspectiveCamera(46, 16 / 9, 0.5, 600);
  rest.position.set(0, 7, 11.6);
  rest.lookAt(0, 0.1, -0.6);
  rest.updateMatrixWorld();
  return new Cards({ rest, safeTop: 0, safeBottom: 0, ...framing(innerWidth, innerHeight), scene: new THREE.Scene(), cardGeometry: new THREE.BoxGeometry(), cardAtlas: new THREE.Texture(), theme: neon } as unknown as World);
}

function check(cards: Cards, g: E.Game, you: number, label: string) {
  const items = (cards as any).items as { card: number; place: string; seat: number; toPos: THREE.Vector3; toScale: number }[];
  const at = (p: string, s?: number) => items.filter((i) => i.place === p && (s === undefined || i.seat === s));
  const sorted = (a: number[]) => a.slice().sort((x, y) => x - y);
  assert.deepEqual(sorted(at('hand').map((i) => i.card)), sorted(g.hands[you]), `${label}: hand`);
  for (const r of [1, 2, 3]) {
    assert.equal(at('seat', r).length, g.hands[(you + r) % 4].length, `${label}: seat ${r}`);
    assert.ok(at('seat', r).every((i) => i.card === -1), `${label}: opponents' cards stay face down`);
  }
  assert.deepEqual(sorted(at('pile').map((i) => i.card)), sorted(g.trick.flatMap((t) => t.cards)), `${label}: pile`);
  assert.equal(at('deck').length, 0);
  for (const i of items) {
    assert.ok([i.toPos.x, i.toPos.y, i.toPos.z, i.toScale].every(Number.isFinite));
    assert.equal(i.toScale === 0, i.place === 'gone', `${label}: only cards out of play vanish`);
  }
}

test('cards on the table match the game through 60 full games', () => {
  let swaps = 0;
  for (let seed = 0; seed < 60; seed++) {
    const r = rng(seed), you = seed % 4, cards = makeCards();
    const { game: g, events } = E.newGame(r);
    const counts = () => [0, 1, 2, 3].map((k) => g.hands[(you + k) % 4].length);
    // Mirrors show() and pump() in main.ts.
    const apply = (ev: E.GameEvent[], label: string) => {
      const partner = g.prevPlace ? (g.prevPlace.indexOf(3 - g.prevPlace[you]) - you + 4) % 4 : 0;
      for (const e of ev) {
        if (e.t === 'deal') { cards.gatherDeck(); cards.sync(g.hands[you], counts(), [], { deal: true }); }
        if (e.t === 'exchanged') {
          const items = (cards as any).items as { place: string; seat: number }[];
          const before = items.map((i) => `${i.place}${i.seat}`);
          cards.sync(g.hands[you], counts(), [], { partner });
          // Every card that moved went straight between trading partners.
          items.forEach((i, k) => {
            const from = before[k] === 'hand0' || before[k].startsWith('hand') ? 0 : before[k].startsWith('seat') ? Number(before[k].slice(4)) : -1;
            const to = i.place === 'hand' ? 0 : i.place === 'seat' ? i.seat : -1;
            if (from === to) return;
            swaps++;
            const place = (s: number) => g.prevPlace![(you + s) % 4];
            assert.ok(from >= 0 && to >= 0 && place(from) === 3 - place(to), `${label}: exchange went ${from} to ${to}`);
          });
        }
        if (e.t === 'play') cards.play((e.seat - you + 4) % 4, e.cards);
        if (e.t === 'clear') cards.clearPile();
      }
      cards.sync(g.hands[you], counts(), g.trick);
      cards.update(0.4);
      check(cards, g, you, label);
    };
    apply(events, `game ${seed} deal`);
    for (let step = 0; g.phase !== 'gameEnd'; step++) {
      const label = `game ${seed} step ${step}`;
      if (g.phase === 'roundEnd') apply(E.dealRound(g, r), label);
      else if (g.phase === 'exchange') {
        const s = g.owes.findIndex(Boolean);
        const ev = E.giveCards(g, s, chooseBotGive(g.hands[s], g.owes[s]));
        if (ev.length) apply(ev, label);
      } else {
        const s = g.turn;
        const p = chooseBotPlay({ hand: g.hands[s], pile: g.pile, revolution: g.revolution, opponents: g.hands.filter((_, i) => i !== s && g.place[i] === null).map((h) => h.length) });
        apply(p ? E.playCards(g, s, p) : E.pass(g, s), label);
      }
      // Now and then, rebuild from a bare snapshot, as after a reconnect.
      if (step % 17 === 9 && g.phase === 'play') {
        const again = makeCards();
        again.sync(g.hands[you], counts(), g.trick);
        check(again, g, you, `${label} rejoin`);
      }
    }
  }
  assert.ok(swaps > 300);
});

test('clicking finds the card under the pointer, topmost first', () => {
  const cards = makeCards();
  const hand = [0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 51, 52, 53];
  cards.sync(hand, [14, 13, 13, 14], []);
  const seen = new Set<number>();
  let last = -1;
  for (let x = 0; x < 1600; x += 4) {
    const c = cards.pick(x, 830);
    if (c === null) continue;
    assert.ok(hand.indexOf(c) >= last, 'left to right order');
    last = hand.indexOf(c);
    seen.add(c);
  }
  assert.equal(seen.size, 14, 'every card can be reached');
  assert.equal(cards.pick(800, 300), null);
});

test('on phones every card shows enough of itself to tap', () => {
  const desktop = { innerWidth, innerHeight };
  const deck = [0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 51, 52, 53];
  try {
    for (const [w, h] of [[360, 640], [390, 844], [412, 915], [768, 1024], [640, 360], [844, 390], [915, 412]]) {
      Object.assign(globalThis, { innerWidth: w, innerHeight: h });
      for (const n of [1, 5, 7, 8, 13, 14]) {
        const cards = makeCards(), hand = deck.slice(0, n), area = new Map<number, number>();
        cards.sync(hand, [n, 13, 13, 13], []);
        for (let y = 2; y < h; y += 4) for (let x = 2; x < w; x += 4) {
          const c = cards.pick(x, y);
          if (c !== null) area.set(c, (area.get(c) ?? 0) + 16);
        }
        // Google and Apple ask for about 44 by 44 pixels. Cards are narrower than that but much taller.
        for (const c of hand) assert.ok((area.get(c) ?? 0) >= 1900, `${w}x${h}, ${n} cards: card ${hand.indexOf(c)} has ${area.get(c) ?? 0} square pixels`);
        assert.ok(cards.handHeight() < h * 0.45, `${w}x${h}: the hand leaves room for the table`);
      }
    }
  } finally { Object.assign(globalThis, desktop); }
});
