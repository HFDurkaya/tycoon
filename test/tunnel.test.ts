import test from 'node:test';
import assert from 'node:assert/strict';
import { chmodSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { openTunnel } from '../server/tunnel.ts';

// Stands in for cloudflared: prints a new address on every start, then stays up.
const dir = mkdtempSync(path.join(tmpdir(), 'tunnel-'));
test.after(() => rmSync(dir, { recursive: true }));
function fake(name: string, body: string) {
  const file = path.join(dir, name), runs = path.join(dir, `${name}.runs`);
  writeFileSync(runs, '');
  writeFileSync(file, `#!/bin/sh\necho x >> ${runs}\nn=$(wc -l < ${runs})\necho "see https://api.trycloudflare.com and https://demo-$n.trycloudflare.com |" >&2\n${body}\n`);
  chmodSync(file, 0o755);
  return { command: file, runs: () => readFileSync(runs, 'utf8').length / 2 };
}
function run(command: string, isLive: (h: string) => Promise<boolean>, lateMs = 4000) {
  const seen: string[] = [];
  let wake = () => {};
  const close = openTunnel({ port: 1, command, isLive, pollMs: 10, lateMs, retryMs: 10, onState: (s, url) => { seen.push(url ? `${s} ${url}` : s); wake(); } });
  const until = async (s: string) => { while (!seen.some((x) => x.startsWith(s))) await new Promise<void>((r) => (wake = r)); };
  return { seen, close, until };
}

test('the link is only announced once it answers', { timeout: 5000 }, async () => {
  let asked = 0;
  const f = fake('slow', 'exec sleep 20');
  const t = run(f.command, async () => { if (++asked < 3) throw new Error('lookup failed'); return asked > 4; });
  await t.until('on');
  t.close();
  assert.deepEqual(t.seen, ['starting', 'on https://demo-1.trycloudflare.com']);
  assert.equal(asked, 5);
});

test('a slow address is waited for, never swapped for a new one', { timeout: 5000 }, async () => {
  let up = false;
  const f = fake('late', 'exec sleep 20');
  const t = run(f.command, async () => up, 60);
  await t.until('late');
  await new Promise((r) => setTimeout(r, 300));
  up = true;
  await t.until('on');
  t.close();
  assert.deepEqual(t.seen, ['starting', 'late', 'on https://demo-1.trycloudflare.com']);
  assert.equal(f.runs(), 1);
});

test('a tunnel that quits is reopened with a new link', { timeout: 5000 }, async () => {
  const f = fake('crash', '[ $n = 1 ] && { sleep 0.1; exit 1; }\nexec sleep 20');
  const t = run(f.command, async () => true);
  await t.until('on https://demo-2');
  t.close();
  assert.deepEqual(t.seen, ['starting', 'on https://demo-1.trycloudflare.com', 'starting', 'on https://demo-2.trycloudflare.com']);
});

test('a tunnel that cannot start is retried less and less often', { timeout: 5000 }, async () => {
  const f = fake('refused', 'exit 1');
  const t = run(f.command, async () => false);
  await new Promise((r) => setTimeout(r, 700));
  t.close();
  assert.ok(f.runs() >= 3 && f.runs() <= 7, `ran ${f.runs()} times`);
});

test('a missing or broken cloudflared is reported', { timeout: 5000 }, async () => {
  writeFileSync(path.join(dir, 'not-executable'), '');
  for (const name of ['nope', 'not-executable']) {
    const t = run(path.join(dir, name), async () => true);
    await t.until('missing');
    t.close();
    assert.deepEqual(t.seen, ['starting', 'missing']);
  }
});
