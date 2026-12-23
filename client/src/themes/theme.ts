// What a theme is made of. For each theme there is a .ts and, except for neon, a .css
// here, a script in blender/ and a folder of files in client/assets.
import type * as THREE from 'three';
import type { Sounds } from '../audio.ts';

interface Value<T> { value: T }

/** What a theme builds its scenery with. Everything added is thrown away with the theme. */
export interface Stage {
  /** Scenery around the table, in world units. */
  near: THREE.Group;
  /** Scenery in the distance. Shares the backdrop's centre and tilt; -z is straight ahead. */
  far: THREE.Group;
  time: Value<number>;
  /** Eases from 0 to 1 while a revolution is on. */
  revolt: Value<number>;
  /** Colour of the table's lights (whose turn it is) and of the surroundings' lights. */
  tableColor: Value<THREE.Color>;
  aroundColor: Value<THREE.Color>;
  /** A mesh from the theme's table.glb, standing upright. */
  shape(name: string): THREE.BufferGeometry;
  /** One of the theme's extra textures. */
  picture(file: string): THREE.Texture;
  /** Runs on every frame. */
  each(fn: (time: number, dt: number) => void): void;
}

export interface Theme {
  id: string;
  label: string;
  title: [string, string];
  /** Page background, also behind the 3D scene. */
  page: string;
  /** One colour per seat. It has to be readable on the page's panels, and --on-seat on it. */
  seats: [string, string, string, string];
  /** Table lights between turns, and the surroundings' lights in calm and in a revolution. */
  idle: string;
  around: string;
  revolt: string;
  banners: { round: string; stop: string; reversal: string; counter: string };
  /** Fonts to have ready before the theme appears, as CSS font shorthands. */
  fonts: string[];

  /** Degrees the backdrop is lowered, so its horizon shows above the far player. */
  drop: number;
  bloom: { threshold: number; smoothing: number; intensity: number; radius: number };
  vignette: { offset: number; darkness: number };
  /** How strongly the table's and the surroundings' lights show on surfaces, and how bright they are themselves. */
  light: {
    table: number; around: number; tableLamp: number; aroundLamp: number;
    /** 1 draws the lines between the table's tiles pale instead of dark. */
    gaps?: number;
  };
  card: {
    /** Colour of the card's edge, and of the glow around selected cards. */
    side: string; glow: string;
    /** 1 paints the glow over the edge (light cards), 0 adds it on top (dark cards). */
    paint: number;
    /** Where the glow starts and is full: 0 is the middle of the card, 1 its edge. */
    rim: [number, number];
    /** How much a glowing card brightens, and the strength of the rainbow sheen. */
    lift: number; foil: number;
    /** What cards out of play fade to, and how much of their own look always stays. Darker, down to black, if left out. */
    fade?: { to: string; keep: number };
  };

  // GLSL. See world.ts for the variables each piece can use.
  /** Changes `b`, the baked colour of the table and floor. */
  surface: string;
  /** Changes `c`, the backdrop's colour. */
  sky: string;
  figure: {
    /** Moves the vertex `p`. */
    move: string;
    /** Sets gl_FragColor. */
    shade: string;
    /** Height of the figure's origin, and how far it bobs. */
    height: number; bob: number;
    scale?: number;
    /** Extra height for the far player, whose cards would hide the face. */
    farther?: number;
    /** Cone of light under a hologram. */
    beam?: boolean;
    /** Colour of a drawn outline, if any. */
    outline?: string;
  };

  /** Extra textures scenery() asks for with picture(). */
  extras?: string[];
  scenery(stage: Stage): void;
  sounds?: Sounds;
}
