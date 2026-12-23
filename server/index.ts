import http from 'node:http';
import { randomInt } from 'node:crypto';
import { readFile, stat } from 'node:fs/promises';
import { networkInterfaces } from 'node:os';
import path from 'node:path';
import { promisify } from 'node:util';
import { brotliCompress, constants, gzip } from 'node:zlib';
import { WebSocketServer } from 'ws';
import type { WebSocket } from 'ws';
import { Room, SPEED } from '../shared/room.ts';
import type { Conn } from '../shared/room.ts';
import { openTunnel } from './tunnel.ts';
import type { TunnelState } from './tunnel.ts';
import { MAX_NAME } from '../shared/protocol.ts';
import type { ClientMsg, ServerMsg } from '../shared/protocol.ts';

const PORT = Number(process.env.PORT ?? 8080);
// Local only: friends come in through the tunnel. HOST=0.0.0.0 opens it to your network.
const HOST = process.env.HOST ?? '127.0.0.1';
const DIST = path.resolve(import.meta.dirname, '../dist');
const MAX_ROOMS = 200;
const ROOM_TTL_MS = 10 * 60_000;
let invite: { tunnel: TunnelState; url: string | null } = { tunnel: 'off', url: null };

// ---- static files ---------------------------------------------------------

const TYPES: Record<string, string> = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml',
  '.webp': 'image/webp', '.png': 'image/png', '.glb': 'model/gltf-binary', '.woff2': 'font/woff2', '.woff': 'font/woff',
};
const COMPRESS = new Set(['.html', '.js', '.css', '.svg', '.glb']);
// Browsers here take brotli, but Cloudflare's tunnel only asks for gzip.
const ENCODERS = {
  br: (raw: Buffer) => promisify(brotliCompress)(raw, { params: { [constants.BROTLI_PARAM_QUALITY]: 9 } }),
  gzip: (raw: Buffer) => promisify(gzip)(raw, { level: 9 }),
};
type Encoding = keyof typeof ENCODERS;
interface Stored { mtime: number; raw: Buffer; packed: Partial<Record<Encoding, Promise<Buffer>>> }
const cache = new Map<string, Stored>();

async function load(file: string) {
  const info = await stat(file);
  if (!info.isFile()) throw new Error('not a file');
  const hit = cache.get(file);
  if (hit?.mtime === info.mtimeMs) return hit;
  const entry: Stored = { mtime: info.mtimeMs, raw: await readFile(file), packed: {} };
  cache.set(file, entry);
  return entry;
}

const server = http.createServer(async (req, res) => {
  try {
    if (req.method !== 'GET' && req.method !== 'HEAD') { res.writeHead(405).end(); return; }
    const url = new URL(req.url ?? '/', 'http://x');
    if (url.pathname === '/invite') {
      res.writeHead(200, { 'content-type': 'application/json', 'cache-control': 'no-store' }).end(JSON.stringify(invite));
      return;
    }
    const file = path.join(DIST, url.pathname === '/' ? 'index.html' : path.normalize(decodeURIComponent(url.pathname)));
    if (!file.startsWith(DIST + path.sep)) { res.writeHead(403).end(); return; }
    const f = await load(file);
    const accepted = String(req.headers['accept-encoding'] ?? '').split(/[\s,;]+/);
    const encoding = COMPRESS.has(path.extname(file)) && (['br', 'gzip'] as const).find((e) => accepted.includes(e));
    const body = encoding ? await (f.packed[encoding] ??= ENCODERS[encoding](f.raw)) : f.raw;
    res.writeHead(200, {
      'content-type': TYPES[path.extname(file)] ?? 'application/octet-stream',
      'content-length': body.length,
      'x-content-type-options': 'nosniff',
      vary: 'accept-encoding',
      // Vite puts a content hash in /build/ names, so those never go stale.
      'cache-control': url.pathname.startsWith('/build/') ? 'public, max-age=31536000, immutable' : 'no-cache',
      ...(encoding ? { 'content-encoding': encoding } : {}),
    });
    res.end(req.method === 'HEAD' ? undefined : body);
  } catch {
    res.writeHead(404, { 'content-type': 'text/plain' }).end('Not found');
  }
});

// ---- rooms ----------------------------------------------------------------

const rooms = new Map<string, Room>();
const LETTERS = 'ABCDEFGHJKLMNPQRSTUVWXYZ';

function createRoom(): Room | null {
  if (rooms.size >= MAX_ROOMS) return null;
  let code: string;
  do code = Array.from({ length: 5 }, () => LETTERS[randomInt(LETTERS.length)]).join(''); while (rooms.has(code));
  const room = new Room(code);
  rooms.set(code, room);
  return room;
}

setInterval(() => {
  for (const [code, r] of rooms)
    if (!r.humansOnline && Date.now() - r.emptySince > ROOM_TTL_MS) { r.dispose(); rooms.delete(code); }
}, 30_000).unref();

const text = (v: unknown) => (typeof v === 'string' ? v : '');
const cleanName = (n: unknown) =>
  text(n).replace(/[\p{C}\s]+/gu, ' ').trim().slice(0, MAX_NAME) || 'PLAYER';
const isCards = (c: unknown) =>
  Array.isArray(c) && c.length <= 4 && c.every((x) => Number.isInteger(x) && x >= 0 && x < 54);

const wss = new WebSocketServer({ server, path: '/ws', maxPayload: 2048 });

wss.on('connection', (ws: WebSocket) => {
  let room: Room | null = null;
  let alive = true;
  let budget = 40;
  const conn: Conn = {
    send: (m: ServerMsg) => { if (ws.readyState === ws.OPEN) ws.send(JSON.stringify(m)); },
    close: () => ws.close(),
  };

  // Keeps the tunnel from closing idle sockets and notices dead ones.
  const beat = setInterval(() => {
    if (!alive) return ws.terminate();
    alive = false;
    ws.ping();
  }, 15_000);
  const refill = setInterval(() => { budget = Math.min(40, budget + 10); }, 1000 / SPEED);

  ws.on('pong', () => { alive = true; });
  ws.on('error', () => ws.terminate());
  ws.on('close', () => { clearInterval(beat); clearInterval(refill); room?.leave(conn, false); room = null; });
  ws.on('message', (data) => {
    // Nobody plays 10 moves a second: ignore a burst, drop whoever keeps flooding.
    if (--budget < 0) { if (budget < -200) ws.terminate(); return; }
    let m: ClientMsg;
    try { m = JSON.parse(String(data)); } catch { return; }
    if (!m || typeof m !== 'object') return;
    if ((m.t === 'play' || m.t === 'give') && !isCards(m.cards)) return;

    if (m.t === 'create' || m.t === 'join') {
      if (room) return;
      const target = m.t === 'create' ? createRoom() : rooms.get(text(m.room).toUpperCase());
      if (!target)
        return conn.send({ t: 'error', fatal: true, msg: m.t === 'create' ? 'The server is full.' : 'That room does not exist any more.' });
      const seat = m.t === 'create' ? target.join(conn, cleanName(m.name))
        : target.join(conn, cleanName(m.name), typeof m.token === 'string' ? m.token : undefined, m.sameTab === true);
      if (seat === null) return conn.send({ t: 'error', fatal: true, msg: 'That room is full.' });
      room = target;
    } else if (m.t === 'leave') {
      room?.leave(conn, true);
      room = null;
    } else {
      room?.handle(conn, m);
    }
  });
});

// ws passes the web server's errors on to itself, so this is where they surface.
wss.on('error', (e: NodeJS.ErrnoException) => {
  console.error(e.code === 'EADDRINUSE' ? `Port ${PORT} is in use. Is the game already running? Try PORT=8081 ./play.sh` : e);
  process.exit(1);
});

server.listen(PORT, HOST, () => {
  console.log(`Tycoon on http://localhost:${PORT}`);
  if (HOST === '0.0.0.0') {
    const lan = Object.entries(networkInterfaces())
      .filter(([name]) => !/^(docker|br-|veth|virbr)/.test(name)) // other computers cannot reach these
      .flatMap(([, addresses]) => addresses ?? [])
      .filter((a) => a.family === 'IPv4' && !a.internal)
      .map((a) => `http://${a.address}:${PORT}`);
    for (const url of lan) console.log(`On your network: ${url}`);
    invite.url = lan[0] ?? null;
  }
  if (process.argv.includes('--tunnel')) share();
});

// ---- share link -----------------------------------------------------------

function share() {
  const close = openTunnel({
    port: PORT,
    onState: (state, url) => {
      invite = { tunnel: state, url };
      console.log({
        off: '',
        starting: '\nGetting a public link for your friends...',
        on: `\n  Send this link to your friends:\n\n      ${url}\n\n  Keep this window open while you play. Ctrl+C stops the game.\n`,
        late: '\nStill waiting. Cloudflare is slow to switch new links on at the moment: often 2 to 15\n'
          + 'minutes. The link will appear here by itself. Do not restart, or the wait starts over.\n'
          + `You can already play on this computer: http://localhost:${PORT}\n`,
        missing: '\ncloudflared could not be started, so there is no public link. Is it installed? See README.md.\n',
      }[state]);
    },
  });
  for (const signal of ['SIGINT', 'SIGTERM', 'SIGHUP'] as const) process.on(signal, () => { close(); process.exit(0); });
}
