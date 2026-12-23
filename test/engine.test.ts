import test from 'node:test';
import assert from 'node:assert/strict';
import * as E from '../shared/engine.ts';
import { chooseBotGive, chooseBotPlay } from '../shared/bot.ts';

const S = 0, H = 1, D = 2, C = 3;
const c = (label: string, suit: number) => E.RANK_LABELS.indexOf(label) * 4 + suit;
const JK1 = 52, JK2 = 53;

function rng(seed: number) {
  return () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
function table(hands: number[][], over: Partial<E.Game> = {}): E.Game {
  const { game } = E.newGame(rng(1));
  return Object.assign(game, { hands, turn: 0, ...over });
}
const types = (ev: E.GameEvent[]) => ev.map((e) => e.t);

test('deal: 54 unique cards, 13/14 each, holder of 3♦ leads', () => {
  for (let i = 0; i < 50; i++) {
    const { game } = E.newGame(rng(i));
    assert.equal(new Set(game.hands.flat()).size, 54);
    assert.deepEqual(game.hands.map((h) => h.length).sort(), [13, 13, 14, 14]);
    assert.ok(game.hands[game.turn].includes(E.THREE_OF_DIAMONDS));
  }
});

test('higher rank and same count required', () => {
  const g = table([[c('5', S), c('9', S)], [c('4', S), c('6', S), c('6', H), c('5', H)], [0], [1]]);
  E.playCards(g, 0, [c('5', S)]);
  assert.throws(() => E.playCards(g, 1, [c('4', S)]), /beat/);
  assert.throws(() => E.playCards(g, 1, [c('5', H)]), /beat/);
  assert.throws(() => E.playCards(g, 1, [c('6', S), c('6', H)]), /need to play 1/);
  assert.throws(() => E.playCards(g, 2, [0]), /not your turn/);
  assert.throws(() => E.playCards(g, 1, [c('K', S)]), /do not hold/);
  E.playCards(g, 1, [c('6', S)]);
  assert.equal(g.turn, 2);
});

test('2 beats ace, joker beats 2, mixed ranks rejected, joker is wild', () => {
  assert.equal(E.whyIllegal([c('2', S)], { seat: 0, cards: [c('A', S)], rank: 11 }, false), null);
  assert.equal(E.whyIllegal([JK1], { seat: 0, cards: [c('2', S)], rank: 12 }, false), null);
  assert.equal(E.setRank([c('9', S), c('10', S)]), null);
  assert.equal(E.setRank([c('9', S), JK1, JK2]), 6);
  assert.equal(E.setRank([JK1, JK2]), E.JOKER_RANK);
});

test('a pass locks the player out until the pile clears', () => {
  const g = table([[c('4', S), c('7', S), c('3', H)], [c('5', S), c('9', S)], [c('6', S), c('K', H)], [c('K', S), c('Q', H)]]);
  E.playCards(g, 0, [c('4', S)]);
  E.pass(g, 1);
  E.playCards(g, 2, [c('6', S)]);
  E.pass(g, 3);
  E.playCards(g, 0, [c('7', S)]);
  assert.equal(g.turn, 2, 'seat 1 stays skipped');
  assert.deepEqual(types(E.pass(g, 2)), ['pass', 'clear']);
  assert.equal(g.turn, 0);
  assert.deepEqual(g.passed, [false, false, false, false]);
  assert.throws(() => E.pass(g, 0), /lead/);
});

test('8 stop clears the pile and keeps the lead', () => {
  const g = table([[c('8', S), c('3', H)], [4], [5], [6]]);
  assert.deepEqual(types(E.playCards(g, 0, [c('8', S)])), ['play', 'eightStop', 'clear']);
  assert.equal(g.turn, 0);
  assert.equal(g.pile, null);
});

test('going out on an 8 hands the lead clockwise', () => {
  const g = table([[c('8', S)], [4], [5], [6]]);
  E.playCards(g, 0, [c('8', S)]);
  assert.equal(g.place[0], 0);
  assert.equal(g.turn, 1);
});

test('3♠ beats a lone joker, other threes and joker pairs do not lose to it', () => {
  const g = table([[JK1, 20], [E.THREE_OF_SPADES, 21, c('3', H)], [22], [23]]);
  E.playCards(g, 0, [JK1]);
  assert.throws(() => E.playCards(g, 1, [c('3', H)]), /beat/);
  assert.deepEqual(types(E.playCards(g, 1, [E.THREE_OF_SPADES])), ['play', 'spadeThree', 'clear']);
  assert.equal(g.turn, 1);
  assert.ok(E.whyIllegal([0, 1], { seat: 0, cards: [JK1, JK2], rank: 13 }, false));
});

test('four of a kind flips the order, a second flips it back, jokers stay on top', () => {
  const fives = [S, H, D, C].map((s) => c('5', s));
  const fours = [S, H, D].map((s) => c('4', s));
  const g = table([[...fives, 30], [...fours, JK1, 31], [32], [33]]);
  E.playCards(g, 0, fives);
  assert.equal(g.revolution, true);
  assert.equal(E.whyIllegal([c('3', H)], { seat: 0, cards: [c('4', S)], rank: 1 }, true), null);
  assert.ok(E.whyIllegal([c('2', H)], { seat: 0, cards: [c('4', S)], rank: 1 }, true));
  assert.equal(E.whyIllegal([JK1], { seat: 0, cards: [c('3', H)], rank: 0 }, true), null);
  E.playCards(g, 1, [...fours, JK1]); // 4s beat 5s under revolution
  assert.equal(g.revolution, false);
});

test('winner already out: next player clockwise leads', () => {
  const g = table([[c('2', S)], [4, 5], [6, 7], [8, 9]]);
  E.playCards(g, 0, [c('2', S)]);
  E.pass(g, 1); E.pass(g, 2);
  assert.deepEqual(types(E.pass(g, 3)), ['pass', 'clear']);
  assert.equal(g.turn, 1);
});

test('bankruptcy: dethroned Tycoon drops to Beggar, the other two play on', () => {
  const g = table([[4, 5], [c('2', S)], [10, 11], [14, 15]], { prevPlace: [0, 1, 2, 3], round: 2, turn: 1 });
  assert.deepEqual(types(E.playCards(g, 1, [c('2', S)])), ['play', 'finish', 'bankrupt']);
  assert.deepEqual(g.place, [3, 0, null, null]);
  assert.equal(g.turn, 2);
  E.pass(g, 2); E.pass(g, 3);
  E.playCards(g, 2, [10, 11]);
  assert.equal(g.phase, 'roundEnd');
  assert.deepEqual(g.place, [3, 0, 1, 2]);
  assert.deepEqual(g.scores, [0, 30, 20, 10]);
});

test('exchange: best cards go up, chosen cards come back, Beggar leads', () => {
  const g = table([[], [], [], []], { place: [3, 0, 2, 1], round: 1 });
  E.dealRound(g, rng(7));
  assert.equal(g.phase, 'exchange');
  assert.deepEqual(g.owes, [0, 2, 0, 1]);
  assert.throws(() => E.giveCards(g, 1, [g.hands[1][0]]), /exactly 2/);
  assert.throws(() => E.playCards(g, 0, [g.hands[0][0]]), /not in play/);
  const gift = g.hands[1].slice(0, 2);
  E.giveCards(g, 1, gift);
  assert.deepEqual(types(E.giveCards(g, 3, g.hands[3].slice(0, 1))), ['exchanged']);
  assert.ok(gift.every((x) => g.hands[0].includes(x)));
  assert.equal(new Set(g.hands.flat()).size, 54);
  assert.equal(g.turn, 0);
  assert.deepEqual(g.hands.map((h) => h.length), [13, 14, 13, 14]);
});

test('2000 full bot games finish with consistent scores; bots beat random players', () => {
  const total = [0, 0];
  for (let seed = 0; seed < 2000; seed++) {
    const r = rng(seed);
    const { game: g } = E.newGame(r);
    let steps = 0;
    while (g.phase !== 'gameEnd') {
      assert.ok(++steps < 2000, 'game must terminate');
      if (g.phase === 'roundEnd') E.dealRound(g, r);
      else if (g.phase === 'exchange') {
        const s = g.owes.findIndex(Boolean);
        E.giveCards(g, s, chooseBotGive(g.hands[s], g.owes[s]));
      } else {
        const s = g.turn;
        assert.ok(g.hands[s].length > 0);
        let play: number[] | null;
        if (s % 2 === 0) {
          play = chooseBotPlay({ hand: g.hands[s], pile: g.pile, revolution: g.revolution,
            opponents: g.hands.filter((h, i) => i !== s && g.place[i] === null).map((h) => h.length) });
        } else {
          const opts = E.legalPlays(g.hands[s], g.pile, g.revolution);
          play = opts.length ? opts[Math.floor(r() * opts.length)] : null;
        }
        play ? E.playCards(g, s, play) : E.pass(g, s);
      }
      if (g.place.every((p) => p !== null)) assert.deepEqual([...g.place].sort(), [0, 1, 2, 3]);
    }
    assert.equal(g.scores.reduce((a, b) => a + b), 180);
    total[0] += g.scores[0] + g.scores[2]; total[1] += g.scores[1] + g.scores[3];
  }
  console.log(`bot avg ${(total[0] / 4000).toFixed(1)} vs random ${(total[1] / 4000).toFixed(1)} of 90`);
  assert.ok(total[0] > total[1] * 1.8);
});
