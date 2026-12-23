// What the phone app makes of a pasted or opened invite.
import test from 'node:test';
import assert from 'node:assert/strict';
import { parseInvite } from '../shared/invite.ts';

const LINK = 'https://four-made-up-words.trycloudflare.com/?room=QWERT';
const HOME = { server: 'https://four-made-up-words.trycloudflare.com', room: 'QWERT' };

test('an invite is found in the link, a message around it, or the app\'s own link', () => {
  for (const text of [LINK, `  ${LINK}\n`, `come play! ${LINK} hurry`, LINK.slice(8), LINK.replace('QWERT', 'qwert'),
    `${LINK}#no-app`, `tycoon://join?link=${encodeURIComponent(LINK)}`, `tycoon://join/?link=${encodeURIComponent(LINK)}`])
    assert.deepEqual(parseInvite(text), HOME, text);
});

test('an address without a room, or on the home network, still names a server', () => {
  assert.deepEqual(parseInvite('https://four-made-up-words.trycloudflare.com'), { ...HOME, room: null });
  assert.deepEqual(parseInvite('http://192.168.1.20:8080/?room=QWERT'), { server: 'http://192.168.1.20:8080', room: 'QWERT' });
  assert.equal(parseInvite('https://a.example/?room=TOOLONG')!.room, null);
});

test('anything else is not an invite', () => {
  for (const text of ['', 'QWERT', 'hello there', 'tycoon://join?link=%E0%A4%A', 'tycoon://join', 'javascript:alert(1)', 'https://'])
    assert.equal(parseInvite(text), null, text);
});
