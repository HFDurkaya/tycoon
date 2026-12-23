import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import http from 'node:http';
import { brotliDecompressSync, gunzipSync } from 'node:zlib';
import WebSocket from 'ws';
import { legalPlays } from '../shared/engine.ts';

const PORT = 18000 + Math.floor(Math.random() * 2000);
const srv = spawn(process.execPath, ['server/index.ts'], { env: { ...process.env, PORT: String(PORT), SPEED: '60' }, stdio: ['ignore', 'pipe', 'inherit'] });
await new Promise((r) => srv.stdout.once('data', r));
test.after(() => { srv.kill(); });

class Client {
  ws = new WebSocket(`ws://localhost:${PORT}/ws`);
  state: any; token = ''; room = ''; errors: any[] = []; log: any[] = [];
  auto = false; gaveIn = 0; waiters: [(c: Client) => any, () => void][] = [];
  constructor() {
    this.ws.on('message', (d) => {
      const m = JSON.parse(String(d));
      if (m.t === 'joined') { this.token = m.token; this.room = m.room; }
      if (m.t === 'error') this.errors.push(m);
      if (m.t === 'state') { this.state = m; this.log.push(m); if (this.auto) this.move(); }
      this.waiters = this.waiters.filter(([f, r]) => (f(this) ? (r(), false) : true));
    });
  }
  open(): Promise<unknown> { return this.ws.readyState === 1 ? Promise.resolve() : new Promise((r) => this.ws.once('open', r)); }
  send(m: any) { this.ws.send(JSON.stringify(m)); }
  until(f: (c: Client) => any): Promise<void> { return f(this) ? Promise.resolve() : new Promise((r) => this.waiters.push([f, r])); }
  move() {
    const s = this.state;
    if (s.phase === 'exchange' && s.seats[s.you].owes && this.gaveIn !== s.round) { this.gaveIn = s.round; this.send({ t: 'give', cards: s.hand.slice(0, s.seats[s.you].owes) }); }
    if (s.phase === 'play' && s.turn === s.you) {
      const p = legalPlays(s.hand, s.pile, s.revolution)[0];
      this.send(p ? { t: 'play', cards: p } : { t: 'pass' });
    }
  }
}
async function pair() {
  const a = new Client(), b = new Client();
  await Promise.all([a.open(), b.open()]);
  a.send({ t: 'create', name: '  Ada\n<b>' });
  await a.until((c) => c.room);
  b.send({ t: 'join', room: a.room.toLowerCase(), name: 'Bob' });
  await b.until((c) => c.state);
  return [a, b];
}

test('twelve rooms of two humans and two bots finish whole games without leaks', { timeout: 15000 }, async () => {
  await Promise.all(Array.from({ length: 12 }, wholeGame));
});
async function wholeGame() {
  const [a, b] = await pair();
  assert.equal(a.state.seats[0].name, 'Ada <b>');
  b.send({ t: 'start' }); // not the host: ignored
  a.auto = b.auto = true;
  a.send({ t: 'start' });
  await Promise.all([a, b].map((c) => c.until((x) => x.state?.phase === 'gameEnd')));
  assert.equal(a.state.seats.reduce((n: number, s: any) => n + s.score, 0), 180);
  assert.deepEqual(a.state.seats.map((s: any) => s.bot), [false, false, true, true]);
  assert.equal(a.state.hand.length, a.state.seats[a.state.you].count);
  for (const s of a.log) assert.ok(!('hands' in s) && s.seats.every((x: any) => !x || !('hand' in x) && !('token' in x)));
  assert.deepEqual([...a.errors, ...b.errors], []);
  a.ws.close(); b.ws.close();
}

test('a flood of messages is ignored, then cut off', { timeout: 6000 }, async () => {
  const [a, b] = await pair();
  const closed = new Promise((r) => a.ws.once('close', r));
  for (let i = 0; i < 60; i++) a.send({ t: 'emote', i: 0 });
  await new Promise((r) => setTimeout(r, 100));
  assert.equal(a.ws.readyState, 1, 'a short burst is forgiven');
  for (let i = 0; i < 2000; i++) a.send({ t: 'emote', i: 0 });
  await closed;
  await b.until((c) => c.state.seats[a.state.you]?.online === false);
  b.ws.close();
});

test('a dropped player is covered by a bot and gets the seat back', { timeout: 6000 }, async () => {
  const [a, b] = await pair();
  a.auto = true;
  a.send({ t: 'start' });
  await b.until((c) => c.state.phase === 'play');
  const seat = b.state.you;
  b.ws.terminate();
  await a.until((c) => c.state.seats[seat].online === false);
  const b2 = new Client();
  await b2.open();
  b2.send({ t: 'join', room: a.room, name: 'Bob', token: b.token });
  await b2.until((c) => c.state);
  assert.equal(b2.state.you, seat);
  assert.equal(b2.state.seats[seat].online, true);
  assert.equal(b2.state.hand.length, b2.state.seats[seat].count);
  a.ws.close(); b2.ws.close();
});

test('bad input is rejected and never crashes the server', { timeout: 6000 }, async () => {
  const [a, b] = await pair();
  // These once crashed the server: turning such a value into text throws.
  const evil = { toString: 1, valueOf: 1 };
  for (const m of [{ t: 'create', name: evil }, { t: 'join', room: evil, name: 'x' }]) {
    const c = new Client(); await c.open(); c.send(m);
    await c.until((x) => x.state || x.errors.length);
    c.ws.close();
  }
  for (const junk of ['nope', 'null', '[]', '{"t":"play"}', '{"t":"play","cards":[99]}', '{"t":"play","cards":"x"}', '{"t":"emote","i":1e9}']) a.ws.send(junk);
  a.send({ t: 'start' });
  await a.until((c) => c.state.phase === 'play');
  // Whoever's turn it is, playing a card from outside your own hand must fail.
  const foreign = Array.from({ length: 54 }, (_, i) => i).find((x) => !a.state.hand.includes(x));
  a.send({ t: 'play', cards: [foreign] });
  await a.until((c) => c.errors.length);
  assert.match(a.errors[0].msg, /turn|hold/);
  const x = new Client(); await x.open();
  x.send({ t: 'join', room: 'ZZZZZ', name: 'x' });
  await x.until((c) => c.errors.length);
  assert.equal(x.errors[0].fatal, true);
  a.ws.close(); b.ws.close(); x.ws.close();
});

test('four humans fill a room, a fifth is turned away', { timeout: 6000 }, async () => {
  const [a, b] = await pair();
  const more = [new Client(), new Client(), new Client()];
  for (const c of more) { await c.open(); c.send({ t: 'join', room: a.room, name: 'N' }); await c.until((x) => x.state || x.errors.length); }
  assert.match(more[2].errors[0].msg, /full/);
  for (const c of [a, b, ...more]) c.ws.close();
});

const built = existsSync(new URL('../dist/index.html', import.meta.url));
test('files are sent packed, and only from the game folder', { skip: !built && 'run npm run build first' }, async () => {
  const get = (path: string, accept: string) => new Promise<{ status?: number; encoding?: string; body: Buffer }>((resolve, reject) => {
    http.get({ host: '127.0.0.1', port: PORT, path, headers: { 'accept-encoding': accept } }, async (res) => {
      const parts: Buffer[] = [];
      for await (const p of res) parts.push(p);
      resolve({ status: res.statusCode, encoding: res.headers['content-encoding'], body: Buffer.concat(parts) });
    }).on('error', reject);
  });
  const plain = await get('/', ''), br = await get('/', 'gzip, deflate, br, zstd'), gz = await get('/', 'gzip');
  assert.match(plain.body.toString(), /<title>Tycoon<\/title>/);
  assert.deepEqual([plain.encoding, br.encoding, gz.encoding], [undefined, 'br', 'gzip']);
  assert.deepEqual(brotliDecompressSync(br.body), plain.body);
  assert.deepEqual(gunzipSync(gz.body), plain.body);
  // Raw paths, because fetch would tidy the dots away before sending.
  for (const p of ['/../package.json', '/%2e%2e/package.json', '/..%2fpackage.json', '/build/../../server/index.ts', '/%00', '/%E0%A4%A'])
    assert.equal((await get(p, '')).status, 404, p);
});

test('a second copy explains that the port is taken', { timeout: 5000 }, async () => {
  const twin = spawn(process.execPath, ['server/index.ts'], { env: { ...process.env, PORT: String(PORT) }, stdio: ['ignore', 'ignore', 'pipe'] });
  let err = '';
  twin.stderr.on('data', (d) => { err += d; });
  assert.equal(await new Promise((r) => twin.on('close', r)), 1);
  assert.match(err, /^Port \d+ is in use\./);
});
