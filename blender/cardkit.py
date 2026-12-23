"""Flat drawing tools for card faces, in card units: a card is 1 wide and 1.4 high."""
from common import *

RANKS = ['3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A', '2']
L, M_, R_ = 0.385, 0.5, 0.615
PIPS = {
    '2': [(M_, .27), (M_, .73)], '3': [(M_, .27), (M_, .5), (M_, .73)],
    '4': [(L, .27), (R_, .27), (L, .73), (R_, .73)],
    '5': [(L, .27), (R_, .27), (M_, .5), (L, .73), (R_, .73)],
    '6': [(L, .27), (R_, .27), (L, .5), (R_, .5), (L, .73), (R_, .73)],
    '7': [(L, .27), (R_, .27), (L, .5), (R_, .5), (L, .73), (R_, .73), (M_, .615)],
    '8': [(L, .27), (R_, .27), (L, .5), (R_, .5), (L, .73), (R_, .73), (M_, .615), (M_, .385)],
    '9': [(L, .24), (R_, .24), (L, .413), (R_, .413), (L, .587), (R_, .587), (L, .76), (R_, .76), (M_, .5)],
    '10': [(L, .24), (R_, .24), (L, .413), (R_, .413), (L, .587), (R_, .587), (L, .76), (R_, .76), (M_, .327), (M_, .673)],
}
_mats = {}


def mat(col, p=1.0):
    k = (col, p)
    if k not in _mats:
        _mats[k] = emission(f'{col}{p}', srgb(col), p)
    return _mats[k]


def poly(pts, x, y, z, m, scale=1.0, flip=False):
    f = -1 if flip else 1
    mesh('p', [(x + px * scale * f, y + py * scale * f, z) for px, py in pts], [tuple(range(len(pts)))], m)


def heart(flip=1):
    out = []
    for i in range(48):
        t = 2 * pi * i / 48
        out.append((16 * sin(t) ** 3 / 34, flip * (13 * cos(t) - 5 * cos(2 * t) - 2 * cos(3 * t) - cos(4 * t) + 2.5) / 34))
    return out


STEM = [(-.05, -.12), (.05, -.12), (.17, -.5), (-.17, -.5)]
CIRC = [(.235 * cos(2 * pi * i / 28), .235 * sin(2 * pi * i / 28)) for i in range(28)]
RHOMB = []
for i in range(4):  # slightly pinched diamond
    a = [(0, .54), (.4, 0), (0, -.54), (-.4, 0)]
    (x0, y0), (x1, y1) = a[i], a[(i + 1) % 4]
    for k in range(6):
        t = k / 6
        q = 1 - .13 * sin(pi * t)
        RHOMB.append(((x0 + (x1 - x0) * t) * q, (y0 + (y1 - y0) * t) * q))


def suit(s, x, y, size, m, flip=False, z=.02):
    f = -1 if flip else 1
    if s == 0:
        poly([(a, b + .07) for a, b in heart(-1)], x, y, z, m, size, flip)
        poly(STEM, x, y, z + .001, m, size, flip)
    elif s == 1:
        poly(heart(), x, y, z, m, size, flip)
    elif s == 2:
        poly(RHOMB, x, y, z, m, size, flip)
    else:
        for cx, cy in ((0, .25), (-.24, -.1), (.24, -.1)):
            poly(CIRC, x + cx * size * f, y + cy * size * f, z, m, size, flip)
        poly([(-.12, .1), (.12, .1), (.12, -.15), (-.12, -.15)], x, y, z + .001, m, size, flip)
        poly(STEM, x, y, z + .002, m, size, flip)


def text(s, x, y, size, m, font, flip=False, align='CENTER', sx=1.0, z=.03):
    c = bpy.data.curves.new('t', 'FONT')
    c.body, c.font, c.size, c.align_x, c.align_y = s, font, size, align, 'CENTER'
    c.materials.append(m)
    o = bpy.data.objects.new('t', c)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.scale = (x, y, z), (sx, 1, 1)
    o.rotation_euler = (0, 0, pi if flip else 0)


def rrect(w, h, r, n=8):
    out = []
    for cx, cy, a0 in ((w - r, h - r, 0), (-w + r, h - r, 90), (-w + r, -h + r, 180), (w - r, -h + r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            out.append((cx + r * cos(a), cy + r * sin(a)))
    return out


def ring(outer, inner, x, y, z, m):
    n = len(outer)
    mesh('r', [(x + a, y + b, z) for a, b in outer + inner], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m)


def line(x0, y0, x1, y1, w, m, z=.01):
    d = Vector((x1 - x0, y1 - y0)).normalized()
    nx, ny = -d.y * w / 2, d.x * w / 2
    mesh('l', [(x0 + nx, y0 + ny, z), (x1 + nx, y1 + ny, z), (x1 - nx, y1 - ny, z), (x0 - nx, y0 - ny, z)], [(0, 1, 2, 3)], m)


def picture(path, x, y, w, h, z=.012, power=1.25, keep=1.0, flip=False):
    """Shows an image, or only the upper part of it, standing on the point (x, y) if flipped."""
    img = bpy.data.images.load(path)
    m = bpy.data.materials.new('pic')
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    n = t.nodes.new
    tex, em, tr, mix, out = n('ShaderNodeTexImage'), n('ShaderNodeEmission'), n('ShaderNodeBsdfTransparent'), n('ShaderNodeMixShader'), n('ShaderNodeOutputMaterial')
    tex.image = img
    tex.extension = 'EXTEND'  # or the bottom row would show as a line along the top
    em.inputs[1].default_value = power
    t.links.new(tex.outputs[0], em.inputs[0])
    t.links.new(tex.outputs[1], mix.inputs[0])
    t.links.new(tr.outputs[0], mix.inputs[1])
    t.links.new(em.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], out.inputs[0])
    low, f = h / 2 - h * keep, -1 if flip else 1
    o = mesh('pic', [(x + f * a, y + f * b, z) for a, b in ((-w / 2, low), (w / 2, low), (w / 2, h / 2), (-w / 2, h / 2))], [(0, 1, 2, 3)], m)
    uv = o.data.uv_layers.new()
    for l, c in zip(uv.data, ((0, 1 - keep), (1, 1 - keep), (1, 1), (0, 1))):
        l.uv = c


def hexagon(r, turn=0.0):
    return [(r * cos(pi / 3 * k + turn), r * sin(pi / 3 * k + turn)) for k in range(6)]


def mixed(a, b, k):
    """The colour k of the way from a to b, as hex."""
    ch = lambda c, i: int(c[i:i + 2], 16)
    return '#' + ''.join(f'{round(ch(a, i) + (ch(b, i) - ch(a, i)) * k):02x}' for i in (1, 3, 5))


def face(n, x, y, F, suits, jokers, frame, tag='#ffffff', art=(.84, 1.05, .03, -.03), power=1.25, behind=None, plate=None, index=.25, label=None, small=.06, double=None, corner=None):
    """A standard face: corner indices, pips or a court picture, and a note on the
    cards with a special rule. frame(x, y, material) draws the border, behind(x, y,
    colour) what is behind a figure; plate is the colour under indices that cross it,
    label the colour of the indices themselves if they are written on a label. double =
    (width, height, paper, line) shows a figure twice, upright and upside down; corner =
    (x, y, x, y, size) places the rank and the suit."""
    joker = n >= 52
    rank, st = ('', 0) if joker else (RANKS[n // 4], n % 4)
    col = jokers[n - 52] if joker else suits[st]
    m = mat(col)
    written = mat(label) if label else m
    frame(x, y, m)
    who = 'joker' if joker else {'J': 'jack', 'Q': 'queen', 'K': 'king'}.get(rank)
    if who:
        if behind:
            behind(x, y, col)
        k = .95 if joker else 1
        path = os.path.join(CACHE, f'court_{who}_{col[1:]}.png')
        if double:
            w, h, paper, rule = double
            poly([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], x, y, .004, paper)
            for f in (False, True):  # each half ends at the middle of the card
                tall, reach = w * 1.25, h / 2 + (.02 if joker else .045)  # pictures have some air at the top
                picture(path, x, y + (-1 if f else 1) * (reach - tall / 2), w, tall, power=power, keep=reach / tall, flip=f)
            line(x - w / 2, y, x + w / 2, y, .008, rule, .014)
        else:
            picture(path, x + art[2], y + art[3] - (.04 if joker else 0) * (plate is None), art[0] * k, art[1] * k, power=power)
    elif rank == 'A':
        suit(st, x, y, .56, m)
    else:
        size = .175 if len(PIPS[rank]) < 7 else .15
        for u, v in PIPS[rank]:
            suit(st, x + u - .5, y + (v - .5) * 1.4, size, m, flip=v < .5)
    for f in (False, True):
        sgn = -1 if f else 1
        if joker:
            for i, ch in enumerate('JOKER'):
                text(ch, x - .37 * sgn, y + (.55 - i * .115) * sgn, .12 * index / .25, written, F, f)
            continue
        if who and plate and f:
            poly(rrect(.105, .19, .03), x + .32, y - .43, .02, mat(plate))
        rx, ry, sx, sy, pip = corner or ((.35, .515, .355, .31, .125) if label else (.31, .5, .33, .315, .125))
        text(rank, x - rx * sgn, y + ry * sgn, index, written, F, f, sx=.72 if rank == '10' else 1)
        suit(st, x - sx * sgn, y + sy * sgn, pip, written, f, z=.025)
    note = {'8': '8 STOP'}.get(rank) or ('REVERSAL' if n == 0 else None)
    if note:
        text(note, x, y - .575, small, mat(tag), F)
