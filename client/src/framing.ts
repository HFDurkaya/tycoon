// How much of the scene fits in the window. No renderer in here, so the tests can use it.
export const FOV = 46;
/** On tall screens: width of the view in heights of a normal one, and how far up it looks (a slope). */
const TALL_WIDTH = 1.12, TALL_TOP = 0.6;
const HALF = Math.tan((FOV * Math.PI) / 360);

export interface Framing {
  /** Upright phones and tablets: the table fills the upper half, your hand the lower. */
  tall: boolean;
  /** Edges of the resting view, as slopes from the camera: x to either side, y up and down. */
  view: { x: number; up: number; down: number };
}

export function framing(width: number, height: number): Framing {
  const aspect = width / height, tall = aspect < 0.8;
  // Narrow windows widen the lens so the side players stay in view. Tall ones let them stand half outside.
  const x = HALF * (tall ? TALL_WIDTH : Math.max(aspect, 1.6)), y = x / aspect;
  const lower = tall ? Math.max(0, y - TALL_TOP) : 0; // looks further down, as the backdrop ends above
  return { tall, view: { x, up: y - lower, down: y + lower } };
}
