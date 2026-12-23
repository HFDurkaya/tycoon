import './style.css';
import { World } from './world.ts';
import { Cards, PHONE_HEIGHT } from './cards.ts';
import { Net } from './net.ts';
import { asset } from './assets.ts';
import * as audio from './audio.ts';
import { sfx } from './audio.ts';
import { savedTheme, THEMES } from './themes/index.ts';
import type { Theme } from './themes/theme.ts';
import './phone.css';
import { parseInvite } from '../../shared/invite.ts';
import { EMOTES } from '../../shared/protocol.ts';
import type { ServerMsg, StateMsg } from '../../shared/protocol.ts';
import { isJoker, legalPlays, POINTS, RANK_LABELS, rankOf, suitOf, TITLES, whyIllegal } from '../../shared/engine.ts';
import type { Card, GameEvent } from '../../shared/engine.ts';

const $ = <T extends HTMLElement = HTMLElement>(s: string) => document.querySelector(s) as T;
const el = (tag: string, cls = '', text = '') => { const e = document.createElement(tag); e.className = cls; e.textContent = text; return e; };
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
const cardName = (c: Card) => (isJoker(c) ? 'Joker' : RANK_LABELS[rankOf(c)] + '♠♥♦♣'[suitOf(c)]);

function loadFailed(msg: string) {
  $('#loading b').textContent = msg;
  $('#loading').classList.add('failed');
}

const net = new Net();
/** The phone app, made by `vite build --mode app`: it brings its own files and has no server of its own. */
const inApp = import.meta.env.MODE === 'app';
/** Fingers instead of a mouse: nothing hovers, and a focused field covers half the screen with a keyboard. */
const touch = inApp || matchMedia('(pointer: coarse)').matches || (navigator.maxTouchPoints > 0 && /Android|iPhone|iPad/.test(navigator.userAgent)); // some phones claim to have a mouse
document.documentElement.classList.toggle('touch', touch);
const world = (() => {
  try { return new World($<HTMLCanvasElement>('#gl')); }
  catch (e) {
    loadFailed('This browser cannot show 3D graphics. Turn on hardware acceleration in its settings, or try another browser.');
    throw e;
  }
})();
let cards: Cards;
let theme = savedTheme();
/** The state on screen; it lags the server while events are being shown. */
let view: StateMsg | null = null;
let deadline = 0, clockTotal = 1, lastTick = 0;

const rel = (seat: number) => (seat - view!.you + 4) % 4;
const nameOf = (seat: number) => (seat === view!.you ? 'You' : view!.seats[seat]?.name ?? '');
const myTurn = () => view?.phase === 'play' && view.turn === view.you;
/** Card counts by relative seat. */
const countsOf = (m: StateMsg) => [0, 1, 2, 3].map((r) => m.seats[(m.you + r) % 4]?.count ?? 0);
/** The seat you trade cards with: Tycoon with Beggar, Rich with Poor. */
const partnerOf = (m: StateMsg) => m.seats.findIndex((s) => s!.prevPlace === 3 - m.seats[m.you]!.prevPlace!);
const owing = () => (view?.phase === 'exchange' ? view.seats[view.you]!.owes : 0);
const screen = (s: string) => { document.body.dataset.screen = s; };
const seatColor = (seat: number) => `var(--seat${seat})`;

// ---- small UI pieces ------------------------------------------------------

let toastTimer = 0;
function toast(msg: string, ms = 2600) {
  $('#toast').textContent = msg;
  $('#toast').classList.add('on');
  clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => $('#toast').classList.remove('on'), ms);
}

function banner(text: string, sub: string, color: string, ms: number) {
  const b = el('div', isLight(color) ? 'dark' : '', text);
  if (sub) b.append(el('small', '', sub));
  b.style.setProperty('--c', color);
  b.style.setProperty('--d', `${ms}ms`);
  $('#banner').replaceChildren(b);
  b.onanimationend = () => b.remove();
}

const plates = [0, 1, 2, 3].map((r) => {
  const p = el('div', r === 0 ? 'plate me' : 'plate');
  const n = el('div', 'n'), s = el('div', 's'), clock = el('div', 'clock'), say = el('div', 'say');
  const name = el('span'), score = el('span'), title = el('span', 't'), info = el('span');
  n.append(name, score);
  s.append(title, info);
  p.append(n, s, clock, say);
  $('#plates').append(p);
  return { p, name, score, title, info, clock, say };
});

function say(seat: number, text: string) {
  const s = plates[rel(seat)].say;
  s.textContent = text;
  s.classList.remove('on');
  void s.offsetWidth; // restart the animation
  s.classList.add('on');
}

function placePlates() {
  let floor = 58 + world.safeTop;
  for (const r of [2, 1, 3]) {
    const a = world.plateAnchor(r), w = plates[r].p.offsetWidth || 158, h = plates[r].p.offsetHeight;
    const x = Math.max(12, Math.min(innerWidth - w - 12, a.x - w / 2));
    // Upright there is no room beside the far player, so that plate goes above.
    const above = world.tall && r === 2, y = above ? Math.max(52 + world.safeTop, a.y - h - 8) : Math.max(floor, a.y - 26);
    if (above) floor = y + h + 3;
    plates[r].p.style.transform = `translate(${above ? (innerWidth - w) / 2 : x}px, ${y}px)`;
  }
  const hand = cards.handHeight(), mine = plates[0].p.offsetHeight;
  document.documentElement.style.setProperty('--hand', `${Math.round(hand)}px`);
  // Upright, your cards take the full width, so your plate sits above them.
  plates[0].p.style.transform = world.tall ? `translate(12px, ${innerHeight - hand - 26 - mine}px)` : `translate(${innerHeight <= PHONE_HEIGHT ? 12 : 18}px, ${innerHeight - 18 - mine}px)`;
}

// ---- drawing the state ----------------------------------------------------

function refreshHand() {
  if (!view) return;
  const pile = view.pile;
  cards.playable = null;
  if (myTurn()) {
    const ranks = new Set<number>(), exact = new Set<Card>();
    for (const p of legalPlays(view.hand, pile, view.revolution)) for (const c of p) { ranks.add(rankOf(c)); exact.add(c); }
    // The 3 of spades beating a joker does not make the other threes playable.
    cards.playable = new Set(view.hand.filter((c) => exact.has(c) || (ranks.has(rankOf(c)) && !whyIllegalAlone(c))));
  }
  const sel = [...cards.selected];
  const n = owing();
  const play = $<HTMLButtonElement>('#play'), pass = $<HTMLButtonElement>('#pass');
  $('#actions').classList.toggle('on', myTurn() || n > 0);
  pass.style.display = n || !pile ? 'none' : '';
  pass.classList.toggle('alt', cards.playable?.size !== 0);
  play.style.display = myTurn() && cards.playable!.size === 0 ? 'none' : '';
  play.firstChild!.textContent = n ? 'Give ' : 'Play ';
  play.disabled = n ? sel.length !== n : !!whyIllegal(sel, pile, view.revolution);

  let hint = '';
  if (n) {
    hint = `${nameOf(partnerOf(view))} gave you ${view.received.map(cardName).join(' and ')}. Choose ${n} to give back.`;
  } else if (view.phase === 'exchange') {
    const gave = view.gave.length ? `You gave up ${view.gave.map(cardName).join(' and ')}. ` : '';
    hint = `${gave}Waiting for ${view.seats.flatMap((s, i) => (s!.owes ? [nameOf(i)] : [])).join(' and ')}.`;
  } else if (myTurn()) {
    const need = pile?.cards.length ?? 0;
    hint = !pile ? 'Your lead. Play anything.' : cards.playable!.size === 0 ? 'Nothing in your hand beats this.'
      : `Your turn. Play ${['', 'one card', 'a pair', 'three of a kind', 'four of a kind'][need]}.`;
  }
  $('#hint').textContent = hint;
  cards.layout();
}
const whyIllegalAlone = (c: Card) => view!.pile?.cards.length === 1 && !!whyIllegal([c], view!.pile, view!.revolution);

/** The four players: their figures and name plates. */
function drawSeats(v: StateMsg) {
  const inGame = v.phase !== 'lobby';
  v.seats.forEach((s, seat) => {
    const r = rel(seat), active = v.phase === 'play' && v.turn === seat;
    world.seatFigure(seat, r, { visible: !!s, active, broken: v.bankrupt === seat, dim: inGame && !!s && (s.passed || s.place !== null) });
    if (!s) return;
    const p = plates[r];
    p.p.style.setProperty('--c', seatColor(seat));
    p.p.classList.toggle('turn', active);
    p.p.classList.toggle('out', s.place !== null);
    p.name.textContent = s.name;
    p.score.textContent = `${s.score}`;
    p.title.textContent = v.bankrupt === seat ? 'Bankrupt' : s.place !== null ? TITLES[s.place] : s.prevPlace !== null ? TITLES[s.prevPlace] : s.bot ? 'Bot' : '';
    p.info.textContent = !s.online ? 'Offline, bot playing' : s.owes ? 'Choosing' : s.place !== null ? 'Out' : s.passed ? 'Passed' : `${s.count} card${s.count === 1 ? '' : 's'}`;
  });
  placePlates();
}

function draw() {
  const v = view!;
  const inGame = v.phase !== 'lobby';
  document.body.classList.toggle('solo', net.practising);
  screen(inGame ? 'game' : 'lobby');
  drawSeats(v);
  world.setTurn(v.phase === 'play' ? v.turn : null);
  world.setRevolution(v.revolution);
  document.body.classList.toggle('rebel', v.revolution);
  $('#round').textContent = `Round ${v.round} of 3`;
  if (!inGame) drawLobby();
  drawScores();
  refreshHand();
}

let invite: { tunnel: string; url: string | null } = { tunnel: 'off', url: null };
/** On the host's own PC the address to share is the tunnel's, which takes a while to come up. */
async function pollInvite() {
  const was = invite.tunnel;
  try { invite = await (await fetch('/invite')).json(); } catch { /* keep the last answer */ }
  if (view?.phase === 'lobby') drawLobby();
  else if (view && was !== 'off' && was !== 'on' && invite.tunnel === 'on') toast('The public link is ready. Press Invite to copy it.', 5000);
  // Keep an eye on a working link too: a tunnel that quits comes back with a new address.
  if (invite.tunnel !== 'off' && invite.tunnel !== 'missing') setTimeout(pollInvite, invite.tunnel === 'on' ? 20_000 : 3000);
}

function inviteLink() {
  const base = invite.url ?? net.server;
  const local = /^https?:\/\/(localhost|127\.)/.test(base);
  return { url: `${base}/?room=${view!.room}`, local, waiting: local && (invite.tunnel === 'starting' || invite.tunnel === 'late') };
}

async function copyInvite() {
  const { url, local, waiting } = inviteLink();
  if (waiting) return toast('The public link is not ready yet. It will be announced here.');
  try { await navigator.clipboard.writeText(url); }
  catch {
    // Plain http on a home network has no clipboard API.
    const t = document.createElement('textarea');
    t.value = url;
    document.body.append(t);
    t.select();
    document.execCommand('copy');
    t.remove();
  }
  toast(local ? 'Link copied. It only works on this computer.' : 'Link copied. Send it to your friends.');
}

function drawLobby() {
  const v = view!;
  $('#room-code').textContent = v.room;
  $('#lobby-seats').replaceChildren(...v.seats.map((s, i) => {
    const li = el('li', s ? '' : 'empty', s ? s.name : 'Open seat');
    li.style.setProperty('--c', seatColor(i));
    li.append(el('small', '', s ? [i === v.you && 'you', i === v.host && 'host', !s.online && 'offline'].filter(Boolean).join(', ') : 'a bot will play'));
    return li;
  }));
  const { url, local, waiting } = inviteLink();
  $<HTMLInputElement>('#invite').value = waiting ? 'Getting a public link…' : url;
  $<HTMLButtonElement>('#copy').disabled = waiting;
  $('#invite-note').textContent = !local ? ''
    : invite.tunnel === 'starting' ? 'You can start with bots now. Friends can still join later.'
    : invite.tunnel === 'late' ? 'Cloudflare is slow to switch new links on today: often 2 to 15 minutes. It will appear here by itself. You can start with bots now, and friends can join later.'
    : 'This link only works on this computer. Start the server with ./play.sh to get one for friends.';
  const humans = v.seats.filter((s) => s?.online).length;
  const start = $<HTMLButtonElement>('#start');
  start.disabled = v.you !== v.host;
  start.textContent = v.you !== v.host ? 'Waiting for the host' : humans === 4 ? 'Start game' : `Start with ${4 - humans} bot${humans === 3 ? '' : 's'}`;
}

function drawScores() {
  const v = view!;
  const over = v.phase === 'gameEnd', on = over || v.phase === 'roundEnd';
  $('#scores').classList.toggle('on', on);
  if (!on) return;
  const order = [0, 1, 2, 3].sort((a, b) => over
    ? v.seats[b]!.score - v.seats[a]!.score || v.seats[a]!.place! - v.seats[b]!.place! : v.seats[a]!.place! - v.seats[b]!.place!);
  const top = v.seats[order[0]]!.score;
  const winners = order.filter((s) => v.seats[s]!.score === top);
  $('#scores h2').textContent = !over ? `Round ${v.round} results`
    : winners.length > 1 ? `Tie: ${winners.map(nameOf).join(' and ')}` : winners[0] === v.you ? 'You win the game!' : `${nameOf(winners[0])} wins the game`;
  $('#scores tbody').replaceChildren(...order.map((seat) => {
    const s = v.seats[seat]!, tr = el('tr', seat === v.you ? 'me' : '');
    tr.style.setProperty('--c', seatColor(seat));
    // The final table ranks by total score, so equal totals share a position.
    const position = ['1st', '2nd', '3rd', '4th'][v.seats.filter((x) => x!.score > s.score).length];
    tr.append(el('td', '', over ? position : v.bankrupt === seat ? 'Bankrupt' : TITLES[s.place!]), el('td', '', s.name), el('td', 'gain', `+${POINTS[s.place!]}`), el('td', '', `${s.score}`));
    return tr;
  }));
  const next = $<HTMLButtonElement>('#next');
  next.style.display = v.you === v.host ? '' : 'none';
  next.textContent = over ? 'Play again' : 'Next round';
  $('#next-note').textContent = over ? (v.you === v.host ? '' : 'Waiting for the host to start another game.') : 'The next round starts by itself shortly.';
}

// ---- showing events -------------------------------------------------------

async function show(e: GameEvent, next: StateMsg, quick: boolean) {
  const wait = (ms: number) => (quick ? Promise.resolve() : sleep(ms));
  switch (e.t) {
    case 'deal':
      $('#scores').classList.remove('on');
      screen('game');
      drawSeats({ ...next, turn: -1 }); // new players, or ones who left the last game's table
      $('#round').textContent = `Round ${e.round} of 3`;
      cards.gatherDeck();
      world.setRevolution(false);
      banner(`Round ${e.round}`, ['First to go out becomes Tycoon', 'The Tycoon must defend the crown', 'Last round'][e.round - 1] ?? '', theme.banners.round, 1500);
      sfx.deal();
      await wait(420);
      if (!view) return;
      cards.sync(next.hand, countsOf(next), [], { deal: true });
      await wait(1900);
      return;
    case 'exchanged':
      cards.sync(next.hand, countsOf(next), [], { partner: rel(partnerOf(next)) });
      // The winners already saw what they were given, before choosing what to return.
      if (next.seats[next.you]!.prevPlace! >= 2) {
        cards.fresh = new Set(next.received);
        cards.layout();
        toast(`${nameOf(partnerOf(next))} gave you ${next.received.map(cardName).join(' and ')}.`, 3500);
      }
      sfx.play(2);
      setTimeout(() => { cards.fresh.clear(); cards.layout(); }, 4000);
      return wait(900);
    case 'play':
      cards.play(rel(e.seat), e.cards);
      sfx.play(e.cards.length);
      setTimeout(() => world.pulse(e.cards.length > 2 ? 0.12 : 0), 260);
      return wait(430);
    case 'pass':
      say(e.seat, 'PASS');
      sfx.pass();
      return wait(180);
    case 'eightStop':
      banner('8 Stop', `${nameOf(e.seat)} ${e.seat === view!.you ? 'clear' : 'clears'} the pile`, theme.banners.stop, 1000);
      sfx.stop();
      return wait(750);
    case 'spadeThree':
      banner('Reversal', '3♠ takes down the Joker', theme.banners.reversal, 1200);
      sfx.spade();
      world.pulse(0.2);
      return wait(950);
    case 'revolution':
      banner(e.on ? 'Revolution' : 'Counter-revolution', e.on ? 'Low cards now win' : 'High cards win again', e.on ? theme.revolt : theme.banners.counter, 1900);
      world.setRevolution(e.on);
      world.pulse(0.5);
      sfx.revolution();
      return wait(1500);
    case 'finish':
      say(e.seat, TITLES[e.place].toUpperCase());
      if (e.place === 0 || e.seat === view!.you) {
        banner(TITLES[e.place], `${nameOf(e.seat)} ${e.seat === view!.you ? 'are' : 'is'} out of cards`, theme.seats[e.seat], 1200);
        sfx.finish();
      }
      return wait(850);
    case 'bankrupt':
      banner('Bankrupt', `${nameOf(e.seat)} lost the crown`, theme.revolt, 1800);
      sfx.bankrupt();
      world.pulse(0.3);
      return wait(1500);
    case 'clear':
      await wait(260);
      cards.clearPile();
      world.pulse();
      return wait(220);
    case 'gameEnd':
      sfx.win();
      return;
  }
}

const queue: { m: StateMsg; at: number }[] = [];
let busy = false;
async function pump() {
  if (busy) return;
  busy = true;
  try { while (queue.length) await present(queue.shift()!); }
  finally { busy = false; }
}

async function present({ m, at }: { m: StateMsg; at: number }) {
  // Catch up at once after a hidden tab or a stall instead of replaying slowly.
  const quick = document.hidden || queue.length > 3;
  const wasMine = myTurn();
  if (!view || view.room !== m.room) view = { ...m };
  if (m.events.length) { $('#actions').classList.remove('on'); $('#hint').textContent = ''; }
  // Leaving the room empties the view, and can happen in the middle of an animation.
  for (const e of m.events) if (view) await show(e, m, quick);
  if (!view) return;
  view = m;
  deadline = m.timer ? at + m.timer.left : 0;
  clockTotal = m.timer?.total ?? 1;
  if (m.phase === 'lobby') cards.gatherDeck();
  cards.sync(m.hand, countsOf(m), m.trick);
  if (owing()) cards.fresh = new Set(m.received);
  draw();
  if (myTurn() && (!wasMine || m.events.length)) sfx.turn();
}

net.onStatus = (up) => document.body.classList.toggle('offline', !up);
net.onMessage = (m: ServerMsg) => {
  if (m.t === 'state') { queue.push({ m, at: performance.now() }); void pump(); }
  else if (m.t === 'joined') history.replaceState(null, '', `?room=${m.room}`);
  else if (m.t === 'emote') { if (view) { say(m.seat, EMOTES[m.i]); sfx.emote(); } }
  else if (m.fatal) { toMenu(); $('#menu-error').textContent = m.msg; }
  else { toast(m.msg); sfx.error(); refreshHand(); }
};

// ---- themes ---------------------------------------------------------------

const isLight = (hex: string) => { const n = parseInt(hex.slice(1), 16); return (n >> 16) * 0.299 + ((n >> 8) & 255) * 0.587 + (n & 255) * 0.114 > 140; };
const themeButtons: HTMLButtonElement[] = [];

/** Colours, fonts, title and sounds of the page. The 3D scene has its own part in world.prepare(). */
function dress(t: Theme) {
  theme = t;
  const root = document.documentElement;
  root.dataset.theme = t.id;
  t.seats.forEach((c, i) => root.style.setProperty(`--seat${i}`, c));
  document.title = t.title.map((w) => w[0] + w.slice(1).toLowerCase()).join(' ');
  $('meta[name=theme-color]').setAttribute('content', t.page);
  $('#loading b').textContent = t.title.join(' ');
  const heading = $('#menu h1');
  heading.ariaLabel = document.title;
  heading.replaceChildren(...t.title.map((w) => { const s = el('span'); s.append(...[...w].map((ch) => el('i', '', ch))); return s; }));
  for (const b of themeButtons) b.ariaPressed = `${b.dataset.id === t.id}`;
  audio.setSounds(t.sounds);
}

/** The game goes on while the files arrive; then the scene fades over. */
async function changeTheme(t: Theme) {
  if (t === theme) return;
  const mine = themeButtons.filter((b) => b.dataset.id === t.id);
  const progress = (f: number) => { for (const b of mine) b.style.setProperty('--loaded', `${f}`); };
  progress(0);
  for (const b of themeButtons) b.disabled = true;
  try {
    const show = await world.prepare(t, progress);
    document.body.classList.add('curtain');
    await sleep(260);
    show();
    cards.dress();
    dress(t);
    if (view) placePlates();
    localStorage.setItem('theme', t.id);
  } catch (e) {
    console.error(e);
    toast('Could not load that theme. Please try again.');
  }
  for (const b of themeButtons) { b.disabled = false; b.style.removeProperty('--loaded'); }
  document.body.classList.remove('curtain');
}

document.querySelectorAll('.themes').forEach((box) => box.append(...THEMES.map((t) => {
  const b = el('button', 'theme') as HTMLButtonElement, img = new Image();
  b.type = 'button';
  b.dataset.id = t.id;
  img.src = asset(t.id, 'thumb.webp');
  img.alt = '';
  b.append(img, el('span', '', t.label));
  b.onclick = () => void changeTheme(t);
  themeButtons.push(b);
  return b;
})));
dress(theme);

function toMenu() {
  queue.length = 0;
  view = null;
  document.body.classList.remove('offline', 'rebel');
  $('#scores').classList.remove('on');
  for (let s = 0; s < 4; s++) world.seatFigure(s, s, { visible: true, active: false, dim: false, broken: false });
  world.setTurn(null);
  world.setRevolution(false);
  cards?.sync([], [0, 0, 0, 0], []);
  history.replaceState(null, '', location.pathname);
  screen('menu');
}

// ---- input ----------------------------------------------------------------

function toggle(c: Card) {
  const v = view!, sel = cards.selected;
  if (sel.has(c)) { sel.delete(c); sfx.unselect(); return refreshHand(); }
  const n = owing();
  if (n) {
    if (sel.size >= n) sel.delete(sel.values().next().value!);
  } else {
    const max = v.pile?.cards.length ?? 4;
    // A new rank starts a new selection; jokers fit with anything.
    if ([...sel].some((x) => !isJoker(x) && !isJoker(c) && rankOf(x) !== rankOf(c)) || sel.size >= max) sel.clear();
    if (!sel.size && v.pile && max > 1 && !isJoker(c)) {
      // Following a pair or more: pick up the matching cards in one click.
      for (const x of v.hand) if (x !== c && rankOf(x) === rankOf(c) && sel.size < max - 1) sel.add(x);
    }
  }
  sel.add(c);
  sfx.select();
  refreshHand();
}

function submit() {
  if (!view || $<HTMLButtonElement>('#play').disabled || !$('#actions').classList.contains('on')) return;
  const chosen = [...cards.selected];
  if (owing()) { net.send({ t: 'give', cards: chosen }); cards.selected.clear(); }
  else if (myTurn()) net.send({ t: 'play', cards: chosen });
  $('#actions').classList.remove('on');
}
function pass() {
  if (!myTurn() || !view!.pile || !$('#actions').classList.contains('on')) return;
  net.send({ t: 'pass' });
  cards.selected.clear();
  $('#actions').classList.remove('on');
}

const canvas = $('#gl');
addEventListener('pointermove', (e) => {
  if (!cards || !view || view.phase === 'lobby' || e.pointerType === 'touch') return;
  const h = e.target === canvas ? cards.pick(e.clientX, e.clientY) : null;
  if (h === cards.hover) return;
  cards.hover = h;
  canvas.style.cursor = h === null ? '' : 'pointer';
  if (h !== null) sfx.hover();
  cards.layout();
});
canvas.addEventListener('pointerdown', (e) => {
  if (!view || view.phase === 'lobby' || e.button !== 0) return;
  const c = cards.pick(e.clientX, e.clientY);
  if (c !== null) toggle(c);
});
canvas.addEventListener('dblclick', (e) => {
  const c = cards?.pick(e.clientX, e.clientY);
  if (c === null || c === undefined || !view || owing()) return;
  if (!cards.selected.has(c)) toggle(c);
  submit();
});
addEventListener('keydown', (e) => {
  if (document.body.dataset.screen !== 'game' || document.querySelector('dialog[open]') || e.repeat) return;
  if (e.target instanceof HTMLButtonElement && (e.key === 'Enter' || e.key === ' ')) return;
  if (e.key === 'Enter') submit();
  else if (e.key === ' ') { e.preventDefault(); pass(); }
  else if (e.key === 'Escape') { cards.selected.clear(); refreshHand(); }
});
addEventListener('pointerdown', audio.unlock);
addEventListener('pointerup', audio.unlock); // the first touch only counts once the finger lifts
addEventListener('keydown', audio.unlock);

const drawMute = () => { $('#mute').textContent = audio.muted ? 'Sound off' : 'Sound on'; };
$('#mute').onclick = () => { audio.setMuted(!audio.muted); drawMute(); };
drawMute();
$('#play').onclick = (e) => { submit(); (e.currentTarget as HTMLElement).blur(); };
$('#pass').onclick = (e) => { pass(); (e.currentTarget as HTMLElement).blur(); };
$('#start').onclick = () => net.send({ t: 'start' });
$('#next').onclick = () => net.send({ t: view?.phase === 'gameEnd' ? 'start' : 'next' });
$('#copy').onclick = $('#invite-now').onclick = () => void copyInvite();
document.querySelectorAll<HTMLElement>('.help-open').forEach((b) => { b.onclick = () => {
  const help = $<HTMLDialogElement>('#help');
  help.showModal();
  help.scrollTop = 0; // opening focuses the button at the bottom
}; });
$('#theme-open').onclick = () => $<HTMLDialogElement>('#themes').showModal();
document.querySelectorAll<HTMLElement>('.leave').forEach((b) => { b.onclick = () => { net.leave(); toMenu(); }; });
EMOTES.forEach((t, i) => {
  const b = el('button', '', t);
  b.onclick = () => { net.send({ t: 'emote', i }); b.blur(); };
  $('#emotes').append(b);
});

const nameInput = $<HTMLInputElement>('#name'), codeInput = $<HTMLInputElement>('#code');
nameInput.value = localStorage.getItem('name') ?? '';
const myName = () => { const n = nameInput.value.trim() || 'PLAYER'; localStorage.setItem('name', n); $('#menu-error').textContent = ''; return n; };
$('#create').onclick = () => (inApp ? net.practice(myName()) : net.create(myName()));
$('#join-form').onsubmit = (e) => {
  e.preventDefault();
  if (inApp) return joinByLink();
  const code = codeInput.value.trim().toUpperCase();
  if (code.length === 5) net.join(code, myName());
  else $('#menu-error').textContent = 'Room codes have 5 letters.';
};

// ---- phones ---------------------------------------------------------------

/** Buttons that unfold the tools and the quick chat on small screens. Any tap outside folds them again. */
for (const [button, open] of [['#more', 'tools-open'], ['#chat', 'chat-open']]) {
  const b = $(button);
  addEventListener('click', (e) => {
    const on = b.contains(e.target as Node) && !document.body.classList.contains(open);
    document.body.classList.toggle(open, on);
    b.ariaExpanded = `${on}`;
  });
}

/** Phones switch the screen off while you wait for the others, so ask them not to during a game. */
let awake: WakeLockSentinel | null = null;
async function keepAwake() {
  const wanted = document.body.dataset.screen !== 'menu' && !document.hidden;
  if (!wanted) { void awake?.release(); awake = null; }
  else if (!awake || awake.released) awake = await navigator.wakeLock?.request('screen').catch(() => null) ?? null;
}
if (touch) {
  new MutationObserver(keepAwake).observe(document.body, { attributeFilter: ['data-screen'] });
  document.addEventListener('visibilitychange', keepAwake);
}

/** Android browsers can hand the invite over to the app. */
if (!inApp && /Android/.test(navigator.userAgent)) {
  const a = $<HTMLAnchorElement>('#open-app');
  const here = location.href.split('#')[0];
  a.href = `intent://join?link=${encodeURIComponent(here)}#Intent;scheme=tycoon;package=io.github.hfdurkaya.tycoon;S.browser_fallback_url=${encodeURIComponent(`${here}#no-app`)};end`;
  a.hidden = false;
  const missing = () => { if (location.hash === '#no-app') toast('The app is not on this phone. You can play right here.', 4000); };
  addEventListener('hashchange', missing);
  missing();
}

/** In the app: play here against bots, or join the server an invite link names. */
function joinByLink() {
  const name = myName(), found = parseInvite(codeInput.value);
  if (!found) { $('#menu-error').textContent = 'Paste the invite link a friend sent you.'; return; }
  net.server = found.server;
  codeInput.value = found.room ? `${found.server}/?room=${found.room}` : found.server;
  localStorage.setItem('invite', codeInput.value);
  if (found.room) net.join(found.room, name);
  else net.create(name); // the bare address of a game: open a room there
}

async function startApp() {
  const { onBack, onLink } = await import('./app.ts');
  await onLink((link) => {
    const to = parseInvite(link);
    if (net.practising) { net.leave(); toMenu(); }
    if (view && to?.server === net.server && to.room === view.room) return; // already there
    if (view) return toast('Leave this game first, then open the link again.', 4000);
    codeInput.value = link;
    if (nameInput.value) joinByLink(); else nameInput.focus();
  });
  onBack(() => {
    const dialog = document.querySelector<HTMLDialogElement>('dialog[open]');
    if (dialog) { dialog.close(); return true; }
    if (!document.body.matches('.tools-open, .chat-open')) return false;
    document.body.classList.remove('tools-open', 'chat-open');
    return true;
  });
}
if (inApp) {
  $('#create').textContent = 'Play against bots';
  $('#join-form .or').textContent = 'or join your friends';
  codeInput.maxLength = 2000;
  codeInput.placeholder = 'Paste the invite link';
  codeInput.ariaLabel = 'Invite link';
  codeInput.inputMode = 'url';
  codeInput.classList.add('link-field');
  codeInput.value = localStorage.getItem('invite') ?? '';
  net.unreachable = 'Cannot reach that game. Its link changes at every start, so ask for the newest one.';
  document.addEventListener('visibilitychange', () => { net.pause(document.hidden); audio.hush(document.hidden); });
}

// ---- start ----------------------------------------------------------------

function frame(now: number) {
  const dt = (now - last) / 1000;
  last = now;
  if (view && deadline) {
    const left = Math.max(0, deadline - now), f = Math.min(1, left / clockTotal);
    const acting = view.phase === 'exchange' ? view.seats.flatMap((s, i) => (s?.owes ? [i] : [])) : view.phase === 'play' ? [view.turn] : [];
    plates.forEach((p, r) => { p.clock.style.transform = `scaleX(${acting.includes((view!.you + r) % 4) ? f : 0})`; });
    const sec = Math.ceil(left / 1000);
    if (sec <= 5 && sec > 0 && sec !== lastTick && (myTurn() || owing())) { lastTick = sec; sfx.tick(); }
  } else if (view) for (const p of plates) p.clock.style.transform = 'scaleX(0)';
  cards.update(dt);
  world.render(dt);
  requestAnimationFrame(frame);
}
let last = performance.now();

world.prepare(theme, (f) => { $('#bar').style.transform = `scaleX(${f})`; }).then((show) => {
  show();
  cards = new Cards(world);
  world.onResize = () => { cards.layout(); if (view) placePlates(); };
  toMenu();
  requestAnimationFrame((t) => { last = t; frame(t); });
  const room = startRoom?.toUpperCase();
  if (room && !inApp) {
    codeInput.value = room;
    // A reload during a game goes straight back to the same seat.
    if (sessionStorage.getItem(`seat:${room}`)) net.join(room, myName());
  }
  if (!touch) (nameInput.value && room ? $('#join') : nameInput).focus();
  if (inApp) void startApp();
  else void pollInvite();
}).catch((e) => { console.error(e); loadFailed('Could not load the game. Please reload the page.'); });
const startRoom = new URLSearchParams(location.search).get('room');
