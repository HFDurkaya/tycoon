// Heuristic player: estimates how hard a hand is to get rid of, and picks the
// play that improves that estimate the most. Sees only what a human would see.
import { EIGHT_RANK, isJoker, legalPlays, rankOf, setRank, strength, JOKER_RANK, THREE_OF_SPADES } from './engine.ts';
import type { Card, Pile } from './engine.ts';

export interface BotView {
  hand: Card[];
  pile: Pile | null;
  revolution: boolean;
  /** Card counts of the opponents still playing. */
  opponents: number[];
}

/** Rough chance that a play is not beaten. */
function control(rank: number, size: number, rev: boolean): number {
  if (rank === JOKER_RANK) return size === 1 ? 0.93 : 1;
  if (rank === EIGHT_RANK) return 1;
  const s = strength(rank, rev) / 12;
  return Math.min(0.97, Math.pow(s, 4 / size) * (size === 1 ? 0.8 : 0.95));
}

/** Expected number of turns needed to empty the hand; lower is better. */
export function handCost(hand: Card[], rev: boolean): number {
  const counts = new Array(13).fill(0);
  let jokers = 0;
  for (const c of hand) isJoker(c) ? jokers++ : counts[rankOf(c)]++;
  let cost = 0;
  for (let r = 0; r < 13; r++) if (counts[r]) cost += 1.15 - control(r, counts[r], rev);
  return cost - jokers * 0.55;
}

export function chooseBotPlay(v: BotView): Card[] | null {
  const plays = legalPlays(v.hand, v.pile, v.revolution);
  if (!plays.length) return null;
  const now = handCost(v.hand, v.revolution);
  const danger = Math.min(...v.opponents) <= 2 ? 0.45 : Math.min(...v.opponents) <= 4 ? 0.15 : 0;
  let best: Card[] | null = null;
  let bestScore = v.pile ? 0 : -Infinity; // passing is worth 0
  for (const p of plays) {
    const rest = v.hand.filter((c) => !p.includes(c));
    if (!rest.length) return p;
    const rank = setRank(p)!;
    const rev = p.length === 4 ? !v.revolution : v.revolution;
    const beatsJoker = p[0] === THREE_OF_SPADES && v.pile?.rank === JOKER_RANK;
    const ctrl = beatsJoker ? 1 : control(rank, p.length, rev);
    let score = now - handCost(rest, rev) + ctrl * (0.35 + danger);
    // When one opponent is nearly out, never hand them an easy low single.
    if (!v.pile && p.length === 1 && Math.min(...v.opponents) === 1) score -= (1 - ctrl) * 1.2;
    if (score > bestScore) { bestScore = score; best = p; }
  }
  return best;
}

/** Cards a Tycoon or Rich bot returns: the ones whose loss helps the hand most. */
export function chooseBotGive(hand: Card[], n: number): Card[] {
  const given: Card[] = [];
  let rest = hand.slice();
  while (given.length < n) {
    const options = rest.filter((c) => !isJoker(c) && c !== THREE_OF_SPADES);
    let pick = options[0] ?? rest[0];
    let cost = Infinity;
    for (const c of options) {
      const k = handCost(rest.filter((x) => x !== c), false);
      if (k < cost) { cost = k; pick = c; }
    }
    given.push(pick);
    rest = rest.filter((c) => c !== pick);
  }
  return given;
}
