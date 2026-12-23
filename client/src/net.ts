import type { ClientMsg, ServerMsg } from '../../shared/protocol.ts';

const tokenKey = (room: string) => `seat:${room}`;

/** Socket that rejoins the same seat by itself after a dropped connection. */
export class Net {
  onMessage: (m: ServerMsg) => void = () => {};
  onStatus: (up: boolean) => void = () => {};
  private ws: WebSocket | null = null;
  private room: string | null = null;
  private name = '';
  private tries = 0;
  private timer = 0;

  private open(first: ClientMsg) {
    this.ws?.close();
    const ws = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws`);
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
      if (!this.room && this.tries === 0) return this.onMessage({ t: 'error', msg: 'Cannot reach the game server.', fatal: true });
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

  send(m: ClientMsg) { if (this.ws?.readyState === WebSocket.OPEN) this.ws.send(JSON.stringify(m)); }

  private stop() {
    clearTimeout(this.timer);
    const ws = this.ws;
    this.ws = null;
    this.room = null;
    this.tries = 0;
    ws?.close();
  }

  leave() {
    if (this.room) { sessionStorage.removeItem(tokenKey(this.room)); localStorage.removeItem(tokenKey(this.room)); }
    this.send({ t: 'leave' });
    this.stop();
  }
}
