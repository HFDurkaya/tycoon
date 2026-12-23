// Public link through a free Cloudflare quick tunnel. Cloudflare hands out the
// address before it works: since December 2026 new names can take 2 to 20 minutes
// to appear (github.com/cloudflare/cloudflared/issues/1835). So a link only counts
// once it has answered from the internet, and the tunnel is never restarted while
// waiting, because a new one gets a new name and the wait starts over.
import { spawn } from 'node:child_process';
import type { ChildProcess } from 'node:child_process';
import https from 'node:https';

/** late: slower than it should be, still trying; missing: cloudflared is not installed or cannot run. */
export type TunnelState = 'off' | 'starting' | 'on' | 'late' | 'missing';

interface Options {
  port: number;
  onState: (state: TunnelState, url: string | null) => void;
  command?: string;
  isLive?: (host: string) => Promise<boolean>;
  pollMs?: number;
  /** When to say that it is taking long, and to check less often. */
  lateMs?: number;
  /** Pause before replacing a tunnel that quit; doubles each time, up to 64 times this. */
  retryMs?: number;
}

/** Closes the tunnel when called. */
export function openTunnel({ port, onState, command = 'cloudflared', isLive = answers, pollMs = 2000, lateMs = 60_000, retryMs = 5000 }: Options): () => void {
  let child: ChildProcess | null = null;
  let timer: NodeJS.Timeout | undefined;
  let closed = false;
  let quits = 0;
  let waitingSince = Date.now();
  let state: TunnelState = 'off';
  const report = (s: TunnelState, url: string | null = null) => { if (s !== state) onState((state = s), url); };

  function start() {
    let host: string | null = null;
    let log = '';
    const me = spawn(command, ['tunnel', '--no-autoupdate', '--url', `http://127.0.0.1:${port}`], { stdio: ['ignore', 'ignore', 'pipe'] });
    child = me;
    const current = () => !closed && child === me;

    me.stderr.on('data', (d) => {
      if (host) return;
      log = (log + d).slice(-8000);
      host = /https:\/\/(?!api\.)([a-z0-9-]+\.trycloudflare\.com)/.exec(log)?.[1] ?? null;
    });
    me.on('error', () => {
      if (!current() || me.pid !== undefined) return;
      child = null;
      clearTimeout(timer);
      report('missing');
    });
    me.on('exit', () => {
      if (!current()) return;
      child = null;
      clearTimeout(timer);
      if (state === 'on') { waitingSince = Date.now(); report('starting'); }
      timer = setTimeout(start, retryMs * 2 ** Math.min(quits++, 6));
    });

    const poll = async () => {
      const live = host !== null && (await isLive(host).catch(() => false));
      if (!current()) return;
      if (live) {
        quits = 0;
        return report('on', `https://${host}`);
      }
      if (Date.now() - waitingSince > lateMs) report('late');
      timer = setTimeout(poll, state === 'late' ? pollMs * 4 : pollMs);
    };
    timer = setTimeout(poll, pollMs);
  }

  report('starting');
  start();
  return () => { closed = true; clearTimeout(timer); child?.kill(); };
}

/**
 * Looks the name up at Cloudflare itself and connects to that address. Asking
 * this computer's own DNS too early would make it remember "no such name".
 */
async function answers(host: string): Promise<boolean> {
  const reply = await fetch(`https://1.1.1.1/dns-query?name=${host}&type=A`, { headers: { accept: 'application/dns-json' }, signal: AbortSignal.timeout(5000) });
  const { Answer = [] } = (await reply.json()) as { Answer?: { type: number; data: string }[] };
  const address = Answer.find((a) => a.type === 1)?.data;
  if (!address) return false;
  return new Promise((resolve) => {
    const req = https.get(`https://${host}/invite`, {
      timeout: 8000,
      lookup: (_name, o, cb) => { if (o.all) cb(null, [{ address, family: 4 }]); else cb(null, address, 4); },
    }, (res) => { res.resume(); resolve(res.statusCode === 200); });
    req.on('timeout', () => req.destroy());
    req.on('error', () => resolve(false));
  });
}
