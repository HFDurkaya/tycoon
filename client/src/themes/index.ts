import '@fontsource/orbitron/900.css';
import '@fontsource/rajdhani/600.css';
import '@fontsource/syncopate/400.css';
import '@fontsource/syncopate/700.css';
import '@fontsource/jost/500.css';
import '@fontsource/anton/400.css';
import '@fontsource/barlow-condensed/600.css';
import '@fontsource/dm-serif-display/400.css';
import '@fontsource/outfit/300.css';
import '@fontsource/outfit/500.css';
import './casino.css';
import './dunes.css';
import './heist.css';
import './pastel.css';
import { casino } from './casino.ts';
import { dunes } from './dunes.ts';
import { heist } from './heist.ts';
import { neon } from './neon.ts';
import { pastel } from './pastel.ts';
import type { Theme } from './theme.ts';

/** In the order the picker shows them. The first is the default. */
export const THEMES: Theme[] = [neon, dunes, heist, casino, pastel];

export const savedTheme = () => THEMES.find((t) => t.id === localStorage.getItem('theme')) ?? THEMES[0];
