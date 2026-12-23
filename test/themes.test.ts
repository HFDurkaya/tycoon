// Checks that every theme is complete: the files it downloads, the shapes inside
// them, and colours that can be read.
import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import * as THREE from 'three';
import type { Stage, Theme } from '../client/src/themes/theme.ts';

// Theme sounds come with the audio code, which looks up the mute setting at once.
Object.defineProperty(globalThis, 'localStorage', { value: { getItem: () => null }, configurable: true });

const client = new URL('../client/', import.meta.url);
const read = (path: string) => readFileSync(new URL(path, client), 'utf8');
// index.ts itself also loads page styles, which only the bundler understands.
const ids = /THEMES: Theme\[\] = \[(.*)\]/.exec(read('src/themes/index.ts'))![1].split(', ');
const themes: Theme[] = await Promise.all(ids.map(async (id) => (await import(`../client/src/themes/${id}.ts`))[id]));

/** Names of the shapes in a .glb file, with the data each of them has. */
function shapes(path: string): Record<string, string[]> {
  const b = readFileSync(new URL(path, client));
  const file = JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString());
  return Object.fromEntries(file.nodes.map((n: any) => [n.name, Object.keys(file.meshes[n.mesh].primitives[0].attributes)]));
}

/** Width and height of a .webp file. */
function size(path: string): [number, number] {
  const b = readFileSync(new URL(path, client)), kind = b.toString('latin1', 12, 16);
  if (kind === 'VP8 ') return [b.readUInt16LE(26) & 0x3fff, b.readUInt16LE(28) & 0x3fff];
  if (kind === 'VP8X') return [b.readUIntLE(24, 3) + 1, b.readUIntLE(27, 3) + 1];
  const bits = b.readUInt32LE(21);
  return [(bits & 0x3fff) + 1, ((bits >> 14) & 0x3fff) + 1];
}

test('neon is the default, and the picker shows every theme there is', () => {
  assert.equal(ids[0], 'neon');
  assert.deepEqual([...ids].sort(), readdirSync(new URL('assets/', client)).sort());
  themes.forEach((t, i) => assert.equal(t.id, ids[i]));
});

for (const t of themes) {
  test(`${t.id} has everything the game loads`, () => {
    const files = ['thumb.webp', 'table.glb', 'characters.glb', 'cards.webp', 'sky.webp', 'top_base.webp', 'top_glow.webp', 'env_base.webp', 'env_glow.webp', ...(t.extras ?? [])];
    for (const f of files) assert.ok(existsSync(new URL(`assets/${t.id}/${f}`, client)), f);

    // 8 by 7 cards, each at least as tall as a card in the hand on a 4K screen.
    const [w, h] = size(`assets/${t.id}/cards.webp`);
    assert.ok(h / 7 >= 620 && Math.abs(w / 8 / (h / 7) - 1 / 1.4) < 0.001, `cards are ${w / 8} by ${h / 7}`);

    const table = shapes(`assets/${t.id}/table.glb`), people = shapes(`assets/${t.id}/characters.glb`);
    for (const name of ['top', 'env', 'card']) assert.ok(table[name]?.includes('TEXCOORD_0'), name);
    for (const name of ['lampsTable', 'lampsAround', 'gaps']) assert.ok(table[name], name);
    for (const name of ['jack', 'queen', 'king', 'joker']) assert.ok(people[name]?.includes('NORMAL') && people[name].includes('COLOR_0'), name);

    // Whatever the scenery asks for has to be there as well.
    const value = <T>(v: T) => ({ value: v });
    const stage: Stage = {
      near: new THREE.Group(), far: new THREE.Group(), time: value(0), revolt: value(0), tableColor: value(new THREE.Color()), aroundColor: value(new THREE.Color()),
      shape: (name) => { assert.ok(table[name], `shape ${name}`); return new THREE.BoxGeometry(); },
      picture: (f) => { assert.ok(t.extras?.includes(f), `picture ${f}`); return new THREE.Texture(); },
      each: () => {},
    };
    t.scenery(stage);
    assert.ok(stage.near.children.length + stage.far.children.length > 0);
  });

  test(`${t.id} can be read`, () => {
    const css = read('src/style.css') + (existsSync(new URL(`src/themes/${t.id}.css`, client)) ? read(`src/themes/${t.id}.css`) : '');
    const color = (name: string) => [...css.matchAll(new RegExp(`--${name}: (#[0-9a-f]{6})`, 'g'))].at(-1)![1];
    const light = (hex: string) => {
      const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
      return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    };
    const readable = (text: string, on: string, label: string) => {
      const [hi, lo] = [light(text), light(on)].sort((a, b) => b - a), contrast = (hi + 0.05) / (lo + 0.05);
      assert.ok(contrast >= 4.5, `${label}: contrast is only ${contrast.toFixed(1)}`);
    };
    readable(color('ink'), color('solid'), 'text');
    readable(color('dim'), color('solid'), 'small text');
    readable(color('ink'), color('soft'), 'second button');
    readable(color('on-accent'), color('accent'), 'main button');
    readable('#ffffff', color('alarm'), 'revolution notice');
    t.seats.forEach((c, i) => { readable(color('on-seat'), c, `seat ${i}`); readable(c, color('solid'), `seat ${i} on a plate`); });
    assert.equal(new Set(t.seats).size, 4);
  });
}
