// One table: seats, clock and bots. The server runs one for each room, and the phone
// app runs one by itself to play against bots, so nothing here may need Node.
import * as E from './engine.ts';
import { chooseBotGive, chooseBotPlay } from './bot.ts';
import { EMOTES } from './protocol.ts';
import type { ClientMsg, ServerMsg, StateMsg } from './protocol.ts';

export interface Conn { send(msg: ServerMsg): void; close(): void }

interface Seat {
  name: string;
  token: string | null; // null = bot
  conn: Conn | null;
  leftAt: number;
  timeouts: number;
}

// SPEED > 1 shortens every delay; the tests use it.
export const SPEED = Number((globalThis as { process?: { env: Record<string, string | undefined> } }).process?.env.SPEED ?? 1);
const TURN_MS = 30_000;
const AFK_TURN_MS = 6_000;
const EXCHANGE_MS = 40_000;
const NEXT_ROUND_MS = 20_000;
const SEAT_HOLD_MS = 60_000;
const LOBBY_HOLD_MS = 15_000;
const BOT_NAMES = ['VIPER', 'NYX', 'GLITCH', 'ROOK', 'ECHO', 'ONYX', 'HEX', 'KIRA'];

/** How long clients need to show an event before play continues. */
const EVENT_MS: Partial<Record<E.GameEvent['t'], number>> = {
  deal: 2600, exchanged: 1300, revolution: 1900, eightStop: 900, spadeThree: 1100,
  finish: 1000, bankrupt: 1900, clear: 650, roundEnd: 600,
};

const rand = () => crypto.getRandomValues(new Uint32Array(1))[0] / 2 ** 32;
const randomInt = (below: number) => Math.floor(rand() * below);
const newToken = () => Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, '0')).join('');

export class Room {
  seats: (Seat | null)[] = [null, null, null, null];
  game: E.Game | null = null;
  emptySince = Date.now();
  readonly code: string;
  private timer: ReturnType<typeof setTimeout> | null = null;
  private clock: { until: number; total: number } | null = null;

  constructor(code: string) { this.code = code; }

  private get host() {
    return this.seats.findIndex((s) => s?.conn);
  }
  get humansOnline() {
    return this.seats.filter((s) => s?.conn).length;
  }

  // ---- membership -------------------------------------------------------

  /** Returns the seat index, or null when the room is full. */
  join(conn: Conn, name: string, token?: string, sameTab?: boolean): number | null {
    let i = token ? this.seats.findIndex((s) => s?.token === token) : -1;
    // A second tab that shares storage with a live one is a new player.
    if (i >= 0 && this.seats[i]!.conn && !sameTab) i = -1;
    if (i >= 0) {
      const s = this.seats[i]!;
      const old = s.conn;
      s.conn = conn;
      s.name = name;
      s.timeouts = 0;
      if (old) { old.send({ t: 'error', msg: 'This seat was opened in another tab.', fatal: true }); old.close(); }
    } else {
      i = this.seats.findIndex((s) => !s);
      if (i < 0) i = this.seats.findIndex((s) => !s!.token);
      if (i < 0) i = this.seats.findIndex((s) => !s!.conn && Date.now() - s!.leftAt > SEAT_HOLD_MS);
      if (i < 0) return null;
      this.seats[i] = { name, token: newToken(), conn, leftAt: 0, timeouts: 0 };
    }
    conn.send({ t: 'joined', room: this.code, token: this.seats[i]!.token! });
    this.broadcast([]);
    this.schedule(0);
    return i;
  }

  /** `gone` means the player chose to leave, so the seat is not held for them. */
  leave(conn: Conn, gone: boolean) {
    const i = this.seats.findIndex((s) => s?.conn === conn);
    if (i < 0) return;
    const s = this.seats[i]!;
    s.conn = null;
    s.leftAt = Date.now();
    if (!this.humansOnline) this.emptySince = Date.now();
    if (gone) this.vacate(i);
    else if (!this.game) {
      const hold: { unref?: () => void } | number = setTimeout(() => {
        if (this.seats[i] === s && !s.conn && !this.game) { this.vacate(i); this.broadcast([]); }
      }, LOBBY_HOLD_MS / SPEED);
      if (typeof hold === 'object') hold.unref?.(); // Node: do not keep the server alive for this
    }
    this.broadcast([]);
    this.schedule(0);
  }

  private vacate(i: number) {
    this.seats[i] = this.game ? this.makeBot() : null;
  }

  private makeBot(): Seat {
    const used = this.seats.map((s) => s?.name);
    const free = BOT_NAMES.filter((n) => !used.includes(n));
    return { name: free[randomInt(free.length)], token: null, conn: null, leftAt: 0, timeouts: 0 };
  }

  // ---- messages ---------------------------------------------------------

  handle(conn: Conn, m: ClientMsg) {
    const i = this.seats.findIndex((s) => s?.conn === conn);
    if (i < 0) return;
    const g = this.game;
    switch (m.t) {
      case 'start':
        if (i !== this.host || (g && g.phase !== 'gameEnd')) return;
        for (let k = 0; k < 4; k++) {
          const s = this.seats[k];
          if (!s || (s.token && !s.conn)) this.seats[k] = this.makeBot();
        }
        {
          const { game, events } = E.newGame(rand);
          this.game = game;
          this.commit(events);
        }
        return;
      case 'next':
        if (g?.phase === 'roundEnd' && i === this.host) this.commit(E.dealRound(g, rand));
        return;
      case 'play': if (g) this.act(i, () => E.playCards(g, i, m.cards)); return;
      case 'pass': if (g) this.act(i, () => E.pass(g, i)); return;
      case 'give': if (g) this.act(i, () => E.giveCards(g, i, m.cards)); return;
      case 'emote':
        if (Number.isInteger(m.i) && m.i >= 0 && m.i < EMOTES.length)
          for (const s of this.seats) s?.conn?.send({ t: 'emote', seat: i, i: m.i });
        return;
    }
  }

  private act(seat: number, fn: () => E.GameEvent[]) {
    try {
      const events = fn();
      this.seats[seat]!.timeouts = 0;
      this.commit(events);
    } catch (e) {
      if (!(e instanceof E.RuleError)) throw e;
      this.seats[seat]?.conn?.send({ t: 'error', msg: e.message });
    }
  }

  // ---- clock and bots ---------------------------------------------------

  private commit(events: E.GameEvent[]) {
    const pause = events.reduce((n, e) => n + (EVENT_MS[e.t] ?? 0), 0);
    // No events means others are still choosing: their clock keeps running.
    if (events.length) this.clock = null;
    this.schedule(pause);
    this.broadcast(events);
  }

  /**
   * Arms the single timer that moves the room forward. Re-arming keeps the
   * running clock, so a reconnect does not give anyone extra time.
   */
  private schedule(pause: number) {
    if (this.timer) clearTimeout(this.timer);
    this.timer = null;
    const g = this.game;
    // Nobody watching: freeze until someone returns.
    if (!g || g.phase === 'gameEnd' || !this.humansOnline) { this.clock = null; return; }

    const arm = (ms: number, fn: () => void) => { this.timer = setTimeout(fn, ms / SPEED); };
    const human = (s: number) => !!this.seats[s]?.conn;

    if (g.phase === 'roundEnd') {
      this.clock ??= { until: Date.now() + (pause + NEXT_ROUND_MS) / SPEED, total: NEXT_ROUND_MS };
      return arm((this.clock.until - Date.now()) * SPEED, () => this.commit(E.dealRound(g, rand)));
    }

    const waiting = g.phase === 'exchange' ? [0, 1, 2, 3].filter((s) => g.owes[s]) : [g.turn];
    const bot = waiting.find((s) => !human(s));
    const total = g.phase === 'exchange' ? EXCHANGE_MS : (this.seats[g.turn]?.timeouts ?? 0) >= 2 ? AFK_TURN_MS : TURN_MS;
    if (waiting.some(human)) this.clock ??= { until: Date.now() + (pause + total) / SPEED, total };
    else this.clock = null;

    if (bot !== undefined) return arm(pause + 750 + randomInt(850), () => this.auto(bot));
    arm(Math.max(0, this.clock!.until - Date.now()) * SPEED, () => {
      for (const s of waiting) { this.seats[s]!.timeouts++; this.auto(s, g.phase === 'play' && !!g.pile); }
    });
  }

  /** Acts for a bot, an absent player, or one whose time ran out. */
  private auto(seat: number, justPass = false) {
    const g = this.game!;
    if (g.phase === 'exchange') return this.commit(E.giveCards(g, seat, chooseBotGive(g.hands[seat], g.owes[seat])));
    const play = justPass ? null : chooseBotPlay({
      hand: g.hands[seat], pile: g.pile, revolution: g.revolution,
      opponents: g.hands.filter((_, i) => i !== seat && g.place[i] === null).map((h) => h.length),
    });
    this.commit(play ? E.playCards(g, seat, play) : E.pass(g, seat));
  }

  dispose() { if (this.timer) clearTimeout(this.timer); }

  // ---- views ------------------------------------------------------------

  private broadcast(events: E.GameEvent[]) {
    this.seats.forEach((s, i) => s?.conn?.send(this.view(i, events)));
  }

  /** What one player may see: their own hand, and only counts for the rest. */
  private view(you: number, events: E.GameEvent[]): StateMsg {
    const g = this.game;
    const partner = g?.prevPlace ? g.prevPlace.indexOf(3 - g.prevPlace[you]) : -1;
    return {
      t: 'state', room: this.code, you, host: this.host, phase: g?.phase ?? 'lobby', round: g?.round ?? 0,
      seats: this.seats.map((s, i) => s && {
        name: s.name, bot: !s.token, online: !s.token || !!s.conn,
        count: g?.hands[i].length ?? 0, passed: g?.passed[i] ?? false, place: g?.place[i] ?? null,
        prevPlace: g?.prevPlace?.[i] ?? null, score: g?.scores[i] ?? 0, owes: g?.owes[i] ?? 0,
      }),
      hand: g?.hands[you] ?? [],
      received: g?.received[you] ?? [],
      gave: partner >= 0 ? g!.received[partner] : [],
      pile: g?.pile ?? null, trick: g?.trick ?? [], turn: g?.turn ?? -1,
      revolution: g?.revolution ?? false, bankrupt: g?.bankrupt ?? null,
      timer: this.clock && { left: Math.max(0, this.clock.until - Date.now()), total: this.clock.total },
      events,
    };
  }
}
