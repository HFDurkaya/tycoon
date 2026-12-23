"""Draws the 54 faces and the back as flat shapes in one orthographic render;
pack.py then adds the card stock and finish. Cell n is column n % 8."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

COLS, ROWS, CW, CH, PX = 8, 7, 1.0, 1.4, 480  # PX: pixels per card width, enough for a 4K screen
theme = load_theme()
s = reset(24, True)
s.cycles.use_denoising = False
s.cycles.transparent_max_bounces = 16
world_color((0, 0, 0, 1), 0)
for n in range(55):
    theme.card(n, (n % COLS + .5) * CW, -(n // COLS + .5) * CH)
camera((COLS * CW / 2, -ROWS * CH / 2, 10), (COLS * CW / 2, -ROWS * CH / 2, 0), ortho=ROWS * CH).rotation_euler = (0, 0, 0)
render(os.path.join(CACHE, 'cards_flat.png'), round(COLS * CW * PX), round(ROWS * CH * PX))
