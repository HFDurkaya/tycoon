// The phone app's game against bots: a room on the device, no server and no Node in it.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import type { StateMsg } from '../shared/protocol.ts';

process.env.SPEED = '200';
const store = { getItem: () => null, setItem: () => {}, removeItem: () => {} };
Object.assign(globalThis, { location: { origin: 'https://localhost' }, localStorage: store, sessionStorage: store });
const { Net } = await import('../client/src/net.ts');
const { legalPlays } = await import('../shared/engine.ts');

const until = async (ok: () => boolean, what: string) => {
  for (let i = 0; i < 2000; i++) { if (ok()) return; await new Promise((r) => setTimeout(r, 5)); }
  assert.fail(`never happened: ${what}`);
};

test('a whole game runs without a server, freezes in the background and picks up again', async () => {
  const net = new Net();
  let v: StateMsg | null = null, states = 0, paused = false, pauses = 0;
  net.onMessage = (m) => {
    assert.notEqual(m.t, 'error');
    if (m.t !== 'state') return;
    assert.ok(!paused, 'nothing moves while the app is in the background');
    v = m; states++;
    if (m.phase === 'play' && m.turn === m.you) {
      const best = legalPlays(m.hand, m.pile, m.revolution)[0];
      net.send(best ? { t: 'play', cards: best } : { t: 'pass' });
    } else if (m.phase === 'exchange' && m.seats[m.you]!.owes) net.send({ t: 'give', cards: m.hand.slice(0, m.seats[m.you]!.owes) });
    else if (m.phase === 'roundEnd') net.send({ t: 'next' });
  };
  net.practice('ME');
  assert.ok(net.practising);
  await until(() => v !== null, 'the first deal');
  assert.equal(v!.seats.filter((s) => s!.bot).length, 3);
  while (v!.phase !== 'gameEnd' && pauses < 5) {
    const before = states;
    await until(() => states > before + 4 || v!.phase === 'gameEnd', 'progress');
    net.pause(true);
    await new Promise((r) => setTimeout(r, 1)); // what was already on its way arrives
    paused = true;
    const { hand, you, seats }: StateMsg = v!;
    await new Promise((r) => setTimeout(r, 60));
    paused = false; pauses++;
    net.pause(false);
    const at = states;
    await until(() => states > at || v!.phase === 'gameEnd', 'the return');
    assert.equal(v!.you, you, 'the same seat');
    assert.equal(v!.seats[you]!.name, seats[you]!.name);
    assert.ok(v!.hand.length <= hand.length || v!.phase !== 'play');
  }
  await until(() => v!.phase === 'gameEnd', 'the end of the game');
  assert.equal(v!.seats.reduce((n, s) => n + s!.score, 0) % 10, 0);
  net.leave();
  assert.ok(!net.practising);
});

test('nothing the app shares with the server needs Node', () => {
  for (const f of ['room', 'engine', 'bot', 'protocol', 'invite'])
    assert.doesNotMatch(readFileSync(new URL(`../shared/${f}.ts`, import.meta.url), 'utf8'), /from 'node:|\bBuffer\b/, f);
});
