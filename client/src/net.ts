import type { ClientMsg, ServerMsg } from '../../shared/protocol.ts';
import { Room } from '../../shared/room.ts';
import type { Conn } from '../../shared/room.ts';

const tokenKey = (room: string) => `seat:${room}`;

/** The way to the game: a socket that rejoins the same seat by itself after a dropped connection, or a room on this device. */
export class Net {
  /** Address of the game server. The page comes from it; the app learns it from an invite link. */
  server = location.origin;
  unreachable = 'Cannot reach the game server.';
  onMessage: (m: ServerMsg) => void = () => {};
  onStatus: (up: boolean) => void = () => {};
  private ws: WebSocket | null = null;
  private room: string | null = null;
  private name = '';
  private tries = 0;
  private timer = 0;
  private here: Room | null = null;
  private token = '';

  private open(first: ClientMsg) {
    this.ws?.close();
    this.closeHere();
    const ws = new WebSocket(`${this.server.replace(/^http/, 'ws')}/ws`);
    this.ws = ws;
    ws.onopen = () => { ws.send(JSON.stringify(first)); };
    ws.onmessage = (e) => {
      if (this.ws !== ws) return;
      const m = JSON.parse(e.data) as ServerMsg;
      if (m.t === 'joined') {
        this.room = m.room;
        this.tries = 0;
        sessionStorage.setItem(tokenKey(m.room), m.token);
        localStorage.setItem(tokenKey(m.room), m.token);
        this.onStatus(true);
      }
      if (m.t === 'error' && m.fatal) this.stop();
      this.onMessage(m);
    };
    ws.onclose = () => {
      if (this.ws !== ws) return;
      this.ws = null;
      if (!this.room && this.tries === 0) return this.onMessage({ t: 'error', msg: this.unreachable, fatal: true });
      this.onStatus(false);
      const room = this.room!;
      this.timer = window.setTimeout(() => this.join(room, this.name), Math.min(5000, 400 * 2 ** this.tries++));
    };
  }

  create(name: string) { this.name = name; this.open({ t: 'create', name }); }

  join(room: string, name: string) {
    this.name = name;
    const own = sessionStorage.getItem(tokenKey(room));
    this.open({ t: 'join', room, name, token: own ?? localStorage.getItem(tokenKey(room)) ?? undefined, sameTab: !!own });
  }

  // ---- against bots, without a server ------------------------------------

  private seat: Conn = {
    // Copied and sent a moment later, like a message that travelled.
    send: (m) => {
      if (m.t === 'joined') { this.token = m.token; return; }
      if (m.t === 'state' && m.phase === 'lobby') return; // it starts at once
      const copy = structuredClone(m);
      setTimeout(() => { if (this.here) this.onMessage(copy); });
    },
    close: () => {},
  };

  practice(name: string) {
    this.stop();
    this.closeHere();
    this.name = name;
    this.here = new Room('BOTS');
    this.here.join(this.seat, name);
    this.here.handle(this.seat, { t: 'start' });
  }

  get practising() { return !!this.here; }

  /** Freezes a game against bots while nobody looks, and picks it up again. */
  pause(away: boolean) {
    if (!this.here) return;
    if (away) this.here.leave(this.seat, false);
    else this.here.join(this.seat, this.name, this.token, true);
  }

  private closeHere() {
    if (this.here) { this.here.leave(this.seat, true); this.here.dispose(); }
    this.here = null;
  }

  // ------------------------------------------------------------------------

  send(m: ClientMsg) {
    if (this.here) return this.here.handle(this.seat, m);
    if (this.ws?.readyState === WebSocket.OPEN) this.ws.send(JSON.stringify(m));
  }

  private stop() {
    clearTimeout(this.timer);
    const ws = this.ws;
    this.ws = null;
    this.room = null;
    this.tries = 0;
    ws?.close();
  }

  leave() {
    if (this.here) return this.closeHere();
    if (this.room) { sessionStorage.removeItem(tokenKey(this.room)); localStorage.removeItem(tokenKey(this.room)); }
    this.send({ t: 'leave' });
    this.stop();
  }
}
