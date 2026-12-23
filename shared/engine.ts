// Pure Tycoon (Daifugō) rules, Persona 5 Royal flavour. No I/O, no timers.
//
// Card ids: 0..51 = rankIndex * 4 + suit, where rankIndex 0 is a 3 and 12 is a 2.
// Suits: 0 spade, 1 heart, 2 diamond, 3 club. Ids 52 and 53 are the jokers.

export type Card = number;
export const JOKER_RANK = 13;
export const THREE_OF_SPADES: Card = 0;
export const THREE_OF_DIAMONDS: Card = 2;
export const EIGHT_RANK = 5;
export const SEATS = 4;
export const ROUNDS = 3;
export const RANK_LABELS = ['3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A', '2'];
export const TITLES = ['Tycoon', 'Rich', 'Poor', 'Beggar'] as const;
export const POINTS = [30, 20, 10, 0];

export const isJoker = (c: Card) => c >= 52;
export const rankOf = (c: Card) => (isJoker(c) ? JOKER_RANK : c >> 2);
export const suitOf = (c: Card) => (isJoker(c) ? -1 : c & 3);

/** Higher beats lower. Jokers stay on top during a revolution. */
export function strength(rank: number, revolution: boolean): number {
  if (rank === JOKER_RANK) return 100;
  return revolution ? 12 - rank : rank;
}

export interface Pile { seat: number; cards: Card[]; rank: number }

export type Phase = 'exchange' | 'play' | 'roundEnd' | 'gameEnd';

export interface Game {
  phase: Phase;
  round: number; // 1-based
  hands: Card[][];
  pile: Pile | null; // the play to beat
  trick: Pile[]; // every play since the last clear
  turn: number;
  passed: boolean[];
  revolution: boolean;
  /** Seats in the order they went out this round. */
  finished: number[];
  bankrupt: number | null;
  /** Finishing place (0 = Tycoon) from the previous round, null in round 1. */
  prevPlace: number[] | null;
  place: (number | null)[];
  scores: number[];
  /** During 'exchange': how many cards each seat still has to choose. */
  owes: number[];
  received: Card[][];
}

export type GameEvent =
  | { t: 'deal'; round: number }
  | { t: 'exchanged' }
  | { t: 'play'; seat: number; cards: Card[] }
  | { t: 'pass'; seat: number }
  | { t: 'revolution'; on: boolean; seat: number }
  | { t: 'eightStop'; seat: number }
  | { t: 'spadeThree'; seat: number }
  | { t: 'finish'; seat: number; place: number }
  | { t: 'bankrupt'; seat: number }
  | { t: 'clear'; lead: number }
  | { t: 'roundEnd' }
  | { t: 'gameEnd' };

export class RuleError extends Error {}

const byStrength = (a: Card, b: Card) => rankOf(a) - rankOf(b) || a - b;

function shuffledDeck(rand: () => number): Card[] {
  const d = Array.from({ length: 54 }, (_, i) => i);
  for (let i = d.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [d[i], d[j]] = [d[j], d[i]];
  }
  return d;
}

export function newGame(rand: () => number): { game: Game; events: GameEvent[] } {
  const game: Game = {
    phase: 'play', round: 0, hands: [[], [], [], []], pile: null, trick: [], turn: 0,
    passed: [false, false, false, false], revolution: false, finished: [], bankrupt: null,
    prevPlace: null, place: [null, null, null, null], scores: [0, 0, 0, 0],
    owes: [0, 0, 0, 0], received: [[], [], [], []],
  };
  return { game, events: dealRound(game, rand) };
}

export function dealRound(g: Game, rand: () => number): GameEvent[] {
  if (g.round > 0) g.prevPlace = g.place.map((p) => p!);
  g.round++;
  // 54 cards do not split evenly: two seats get 14. Later rounds give the extra
  // cards to the Tycoon and the Rich; round 1 picks two seats at random.
  const extra = g.prevPlace
    ? [g.prevPlace.indexOf(0), g.prevPlace.indexOf(1)]
    : (() => { const a = Math.floor(rand() * 4); return [a, (a + 1 + Math.floor(rand() * 3)) % 4]; })();
  const deck = shuffledDeck(rand);
  g.hands = [0, 1, 2, 3].map((s) => deck.splice(0, extra.includes(s) ? 14 : 13).sort(byStrength));
  g.pile = null;
  g.trick = [];
  g.passed = [false, false, false, false];
  g.revolution = false;
  g.finished = [];
  g.bankrupt = null;
  g.place = [null, null, null, null];
  g.received = [[], [], [], []];
  g.owes = [0, 0, 0, 0];
  if (g.prevPlace) {
    const [tycoon, rich, poor, beggar] = [0, 1, 2, 3].map((p) => g.prevPlace!.indexOf(p));
    g.phase = 'exchange';
    // The losers' best cards move at once; the winners then choose what to return.
    moveCards(g, beggar, tycoon, g.hands[beggar].slice(-2));
    moveCards(g, poor, rich, g.hands[poor].slice(-1));
    g.owes[tycoon] = 2;
    g.owes[rich] = 1;
    g.turn = beggar;
  } else {
    g.phase = 'play';
    g.turn = g.hands.findIndex((h) => h.includes(THREE_OF_DIAMONDS));
  }
  return [{ t: 'deal', round: g.round }];
}

function moveCards(g: Game, from: number, to: number, cards: Card[]) {
  g.hands[from] = g.hands[from].filter((c) => !cards.includes(c));
  g.hands[to] = [...g.hands[to], ...cards].sort(byStrength);
  g.received[to] = [...cards];
}

function assertOwned(g: Game, seat: number, cards: Card[]) {
  if (new Set(cards).size !== cards.length || !cards.every((c) => g.hands[seat].includes(c)))
    throw new RuleError('You do not hold those cards.');
}

export function giveCards(g: Game, seat: number, cards: Card[]): GameEvent[] {
  if (g.phase !== 'exchange' || !g.owes[seat]) throw new RuleError('You have nothing to give right now.');
  assertOwned(g, seat, cards);
  if (cards.length !== g.owes[seat]) throw new RuleError(`Choose exactly ${g.owes[seat]}.`);
  moveCards(g, seat, g.prevPlace!.indexOf(3 - g.prevPlace![seat]), cards);
  g.owes[seat] = 0;
  if (g.owes.some(Boolean)) return [];
  g.phase = 'play';
  return [{ t: 'exchanged' }];
}

/** Rank a set of cards plays as, or null when it is not a valid set. */
export function setRank(cards: Card[]): number | null {
  if (cards.length < 1 || cards.length > 4) return null;
  const naturals = cards.filter((c) => !isJoker(c));
  if (!naturals.length) return JOKER_RANK;
  const r = rankOf(naturals[0]);
  return naturals.every((c) => rankOf(c) === r) ? r : null;
}

const isLoneJoker = (p: Pile | null) => !!p && p.cards.length === 1 && p.rank === JOKER_RANK;

/** Returns null when the play is legal, otherwise a message for the player. */
export function whyIllegal(cards: Card[], pile: Pile | null, revolution: boolean): string | null {
  const rank = setRank(cards);
  if (rank === null) return cards.length ? 'Cards must share one rank.' : 'Select some cards.';
  if (!pile) return null;
  if (cards.length !== pile.cards.length) return `You need to play ${pile.cards.length} card${pile.cards.length > 1 ? 's' : ''}.`;
  if (isLoneJoker(pile) && cards[0] === THREE_OF_SPADES) return null;
  return strength(rank, revolution) > strength(pile.rank, revolution) ? null : 'That does not beat the pile.';
}

const isOut = (g: Game, seat: number) => g.place[seat] !== null;

function nextSeat(g: Game, from: number, ok: (s: number) => boolean): number {
  for (let i = 1; i <= SEATS; i++) {
    const s = (from + i) % SEATS;
    if (ok(s)) return s;
  }
  return -1;
}

function clearPile(g: Game, winner: number, ev: GameEvent[]) {
  g.pile = null;
  g.trick = [];
  g.passed = [false, false, false, false];
  g.turn = isOut(g, winner) ? nextSeat(g, winner, (s) => !isOut(g, s)) : winner;
  ev.push({ t: 'clear', lead: g.turn });
}

function advance(g: Game, from: number, ev: GameEvent[]) {
  const owner = g.pile!.seat;
  const next = nextSeat(g, from, (s) => s !== owner && !isOut(g, s) && !g.passed[s]);
  if (next === -1) clearPile(g, owner, ev);
  else g.turn = next;
}

function endRound(g: Game, ev: GameEvent[]) {
  for (let s = 0; s < SEATS; s++) g.scores[s] += POINTS[g.place[s]!];
  g.phase = g.round >= ROUNDS ? 'gameEnd' : 'roundEnd';
  ev.push({ t: 'roundEnd' });
  if (g.phase === 'gameEnd') ev.push({ t: 'gameEnd' });
}

/** Places are given out from the top; a bankrupt Tycoon already took the last one. */
function goOut(g: Game, seat: number, ev: GameEvent[]): boolean {
  const place = g.finished.length;
  g.finished.push(seat);
  g.place[seat] = place;
  ev.push({ t: 'finish', seat, place });
  if (place === 0 && g.prevPlace) {
    const old = g.prevPlace.indexOf(0);
    if (old !== seat) {
      g.bankrupt = old;
      g.place[old] = 3;
      g.hands[old] = [];
      ev.push({ t: 'bankrupt', seat: old });
    }
  }
  const left = [0, 1, 2, 3].filter((s) => !isOut(g, s));
  if (left.length > 1) return false;
  g.place[left[0]] = g.finished.length;
  g.finished.push(left[0]);
  endRound(g, ev);
  return true;
}

function assertTurn(g: Game, seat: number) {
  if (g.phase !== 'play') throw new RuleError('Cards are not in play yet.');
  if (g.turn !== seat) throw new RuleError('It is not your turn.');
}

export function playCards(g: Game, seat: number, cards: Card[]): GameEvent[] {
  assertTurn(g, seat);
  assertOwned(g, seat, cards);
  const why = whyIllegal(cards, g.pile, g.revolution);
  if (why) throw new RuleError(why);

  const ev: GameEvent[] = [{ t: 'play', seat, cards }];
  const beatJoker = isLoneJoker(g.pile) && cards[0] === THREE_OF_SPADES;
  const rank = setRank(cards)!;
  g.hands[seat] = g.hands[seat].filter((c) => !cards.includes(c));
  g.pile = { seat, cards, rank };
  g.trick.push(g.pile);

  if (cards.length === 4) {
    g.revolution = !g.revolution;
    ev.push({ t: 'revolution', on: g.revolution, seat });
  }
  if (g.hands[seat].length === 0 && goOut(g, seat, ev)) return ev;

  if (rank === EIGHT_RANK) {
    ev.push({ t: 'eightStop', seat });
    clearPile(g, seat, ev);
  } else if (beatJoker) {
    ev.push({ t: 'spadeThree', seat });
    clearPile(g, seat, ev);
  } else {
    advance(g, seat, ev);
  }
  return ev;
}

export function pass(g: Game, seat: number): GameEvent[] {
  assertTurn(g, seat);
  if (!g.pile) throw new RuleError('You lead, so you have to play something.');
  g.passed[seat] = true;
  const ev: GameEvent[] = [{ t: 'pass', seat }];
  advance(g, seat, ev);
  return ev;
}

/** Every distinct legal play, using jokers only where naturals run short. */
export function legalPlays(hand: Card[], pile: Pile | null, revolution: boolean): Card[][] {
  const jokers = hand.filter(isJoker);
  const out: Card[][] = [];
  const sizes = pile ? [pile.cards.length] : [1, 2, 3, 4];
  for (const n of sizes) {
    for (let r = 0; r < 13; r++) {
      const have = hand.filter((c) => rankOf(c) === r);
      if (!have.length) continue;
      for (let j = Math.max(0, n - have.length); j <= jokers.length && j < n; j++) {
        // Spend the 3 of spades last: it is worth more than the other threes.
        const play = [...have.slice().reverse().slice(0, n - j), ...jokers.slice(0, j)];
        if (!whyIllegal(play, pile, revolution)) out.push(play);
      }
    }
    if (n <= jokers.length && !whyIllegal(jokers.slice(0, n), pile, revolution)) out.push(jokers.slice(0, n));
  }
  if (isLoneJoker(pile) && hand.includes(THREE_OF_SPADES) && !out.some((p) => p[0] === THREE_OF_SPADES))
    out.push([THREE_OF_SPADES]);
  return out;
}
