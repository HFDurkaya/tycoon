import type { Card, GameEvent, Phase, Pile } from './engine.ts';

export const EMOTES = ['GG', 'NICE!', 'OUCH', 'HURRY UP', 'LOL', 'REVOLUTION?'] as const;
export const MAX_NAME = 14;

export interface SeatView {
  name: string;
  bot: boolean;
  /** False while a human is disconnected and a bot is covering for them. */
  online: boolean;
  count: number;
  passed: boolean;
  place: number | null;
  prevPlace: number | null;
  score: number;
  /** Cards this seat still has to return during the exchange. */
  owes: number;
}

export interface StateMsg {
  t: 'state';
  room: string;
  phase: 'lobby' | Phase;
  you: number;
  host: number;
  round: number;
  seats: (SeatView | null)[];
  hand: Card[];
  /** Cards you were given / gave away in this round's exchange. */
  received: Card[];
  gave: Card[];
  pile: Pile | null;
  trick: Pile[];
  turn: number;
  revolution: boolean;
  bankrupt: number | null;
  /** Time left for whoever must act, in ms; null when nobody is on the clock. */
  timer: { left: number; total: number } | null;
  events: GameEvent[];
}

export type ServerMsg =
  | StateMsg
  | { t: 'joined'; room: string; token: string }
  | { t: 'error'; msg: string; fatal?: boolean }
  | { t: 'emote'; seat: number; i: number };

export type ClientMsg =
  | { t: 'create'; name: string }
  | { t: 'join'; room: string; name: string; token?: string; sameTab?: boolean }
  | { t: 'start' }
  | { t: 'play'; cards: Card[] }
  | { t: 'pass' }
  | { t: 'give'; cards: Card[] }
  | { t: 'next' }
  | { t: 'emote'; i: number }
  | { t: 'leave' };
