"""Pastel: a quiet terrace of soft clay shapes in front of a very large sun."""
from cardkit import *
from common import *
from math import radians as R

# Card faces are drawn flat, so no portraits are rendered for them.
SUITS, JOKERS = [], []
GLOW = (22, 16)  # power of the table's and the surroundings' lamps in the bake
SEAMS = (.005, 0)  # space around the parts in the bake; pack.py fills it, as pale clay shows every seam
# Base colours of the figures. 'dyed' and 'glow' take the player's colour in the game,
# the second one as a pale tint.
DRAWN = ('ink', 'blush')
PAINT = {'skin': '#fff0e4', 'cream': '#fff8ee', 'butter': '#ffd68a', 'blush': '#f9aaa2', 'ink': '#4b4568', 'hair': '#b79ac6', 'dyed': None, 'glow': None}


# ---- figures: wooden toys with a calm face ---------------------------------

def materials(col):
    return {k: pbr(k, srgb(c or '#ffffff'), .8) for k, c in PAINT.items()}


def on_face(az, el, k=1.0):
    return (.98 * k * cos(el) * sin(az), -.96 * k * cos(el) * cos(az), .92 * k * sin(el) - .1)


def face3d(M, p, happy=False, mouth=.09):
    patch('head', on_face, (0, 2 * pi), (-pi / 2, pi / 2), 40, 24, M['skin'], parent=p)
    ts = [i / 6 - 1 for i in range(13)]
    for s in (-1, 1):
        bend = .075 if happy else -.075
        tube('eye', [on_face(s * .4 + t * .15, .03 + bend * (1 - t * t), 1.005) for t in ts], [.03] * 13, M['ink'], 6, p)
        patch('cheek', lambda u, v: on_face(s * .68 - .14 * v * cos(u), -.2 + .09 * v * sin(u), 1.01), (0, 2 * pi), (.001, 1), 20, 2, M['blush'], parent=p)
    if mouth: tube('mouth', [on_face(t * mouth, -.24 - .05 * (1 - t * t), 1.005) for t in ts], [.022] * 13, M['ink'], 6, p)


def turned(name, corners, m, p=None, seg=64, loc=(0, 0, 0), steps=5):
    """A turned shape from (radius, z, rounding) corners."""
    pts = [Vector(c[:2]) for c in corners]
    out = []
    for i, c in enumerate(corners):
        r = c[2] if len(c) > 2 else 0
        if not r or i in (0, len(corners) - 1):
            out.append(tuple(pts[i]))
            continue
        a, b = pts[i - 1] - pts[i], pts[i + 1] - pts[i]
        a, b = pts[i] + a.normalized() * min(r, a.length / 2), pts[i] + b.normalized() * min(r, b.length / 2)
        for k in range(steps + 1):
            t = k / steps
            q = a * (1 - t) ** 2 + pts[i] * 2 * t * (1 - t) + b * t * t
            out.append(tuple(q))
    return lathe(name, out, seg, m, True, parent=p, loc=loc)


def unfolded(o, seg=64):
    """Spreads a turned shape over the bake as one disc, so no seam shows on its soft edges."""
    vs = [v.co for v in o.data.vertices]
    far = [0]
    for j in range(len(vs) // seg - 1, 0, -1):  # from the middle outwards, along the surface
        far.append(far[-1] + (vs[j * seg] - vs[(j - 1) * seg]).length)
    far.reverse()
    uv = o.data.uv_layers.new(name='bake')
    for l in o.data.loops:
        j, i = divmod(l.vertex_index, seg)
        uv.data[l.index].uv = (10 + far[j] * cos(2 * pi * i / seg), 10 + far[j] * sin(2 * pi * i / seg))
    return o


def page(M, p):
    """Jack: a round coat, a scarf and a beret."""
    face3d(M, p, True)
    turned('coat', [(1.5, -3.58), (1.5, -3.2, .3), (.98, -1.35, .7), (.3, -.95)], M['dyed'], p)
    turned('hem', [(1.52, -3.58), (1.56, -3.44, .08), (1.5, -3.3)], M['cream'], p)
    patch('scarf', lambda u, v: ((.66 + .2 * cos(v)) * cos(u), (.6 + .2 * cos(v)) * sin(u), -1.12 + .19 * sin(v) + .05 * sin(u)), (0, 2 * pi), (0, 2 * pi), 40, 12, M['cream'], parent=p)
    tube('end', [(.34, -.74, -1.2), (.46, -.95, -1.6), (.42, -1.06, -2.05)], [.13, .15, .17], M['cream'], 10, p)
    for z in (-1.75, -2.25): ball('button', (0, -.93 - (-1.75 - z) * .24, z), .1, M['glow'], 12, p)
    c, s = cos(R(14)), sin(R(14))

    def beret(u, v):
        r, h = [(.8, 0), (1.12, .16), (1.16, .34), (.95, .52), (.5, .62), (.001, .64)][round(v)]
        x, y, z = r * cos(u) + .1, r * sin(u), h
        return (x * c + z * s, y, .42 + z * c - x * s)
    patch('beret', beret, (0, 2 * pi), (0, 5), 44, 5, M['dyed'], parent=p)
    tube('stem', [beret(0, 5), Vector(beret(0, 5)) + Vector((.06, 0, .2))], [.05, .04], M['dyed'], 8, p)


def lady(M, p):
    """Queen: a wide gown, hair in a bun and a small tiara."""
    face3d(M, p, False, .07)
    turned('gown', [(1.95, -3.58), (1.93, -3.4, .15), (1.15, -2.5, .5), (.62, -1.7, .4), (.86, -1.3, .3), (.3, -1.0)], M['dyed'], p)
    turned('hem', [(1.96, -3.58), (2.0, -3.47, .06), (1.94, -3.36)], M['cream'], p)
    turned('sash', [(.66, -1.84), (.74, -1.76, .05), (.66, -1.66)], M['glow'], p)

    def hair(u, v):
        low = R(40) - R(80) * min(1, (1 - cos(u)) * 1.05) ** .8  # parted over the forehead, down to the jaw at the sides
        el = pi / 2 - v * (pi / 2 - low)
        x, y, z = on_face(u, el, 1.1)
        return (x, y + .03, z + .02)
    patch('hair', hair, (0, 2 * pi), (0, 1), 48, 12, M['hair'], .05, parent=p)
    ball('bun', (0, .18, 1.22), .46, M['hair'], 24, p)
    for i in range(16):
        a = 2 * pi * i / 16
        ball('pearl', (.3 * cos(a), .18 + .3 * sin(a), .93), .06, M['butter'], 8, p)
    for i, r in ((-2, .07), (-1, .1), (0, .14), (1, .1), (2, .07)):
        ball('tiara', on_face(i * .26, .62, 1.16), r, M['butter'], 14, p)
    patch('necklace', lambda u, v: ((.5 + .1 * cos(v)) * cos(u), (.5 + .1 * cos(v)) * sin(u), -1.12 + .1 * sin(v)), (0, 2 * pi), (0, 2 * pi), 40, 12, M['cream'], parent=p)


def lord(M, p):
    """King: broad, bearded, under a crown with round points."""
    face3d(M, p, False, 0)
    turned('cloak', [(1.62, -3.58), (1.66, -3.2, .2), (1.6, -1.55, .85), (.3, -1.08)], M['dyed'], p)
    turned('hem', [(1.64, -3.58), (1.72, -3.44, .08), (1.66, -3.28)], M['cream'], p)
    patch('collar', lambda u, v: ((.92 + .27 * cos(v)) * cos(u), (.8 + .27 * cos(v)) * sin(u), -1.3 + .22 * sin(v)), (0, 2 * pi), (0, 2 * pi), 44, 12, M['cream'], parent=p)

    def beard(u, v):
        az = (u - .5) * 2.7
        x, y, z = on_face(az, -.16 - .85 * v, 1.07 + .1 * sin(pi * v))
        return (x, y - .1 * v, z - .5 * v * cos(az / 1.5) ** 2 - .07 * abs(sin(az * 3.5)) * v)
    patch('beard', beard, (0, 1), (0, 1), 40, 10, M['cream'], .06, parent=p)
    for s in (-1, 1):
        tube('moustache', [on_face(s * a, e, 1.13) for a, e in ((.02, -.2), (.2, -.23), (.38, -.17))], [.09, .085, .03], M['cream'], 10, p)
    turned('crown', [(.8, .5), (.84, .48, .02), (.98, 1.0, .03), (.92, 1.0, .03), (.76, .52)], M['butter'], p)
    for i in range(8):
        a = 2 * pi * i / 8 + pi / 8
        ball('point', (.96 * cos(a), .96 * sin(a), 1.1), .16, M['butter'], 14, p)
    ball('cap', (0, 0, .72), .78, M['glow'], 28, p, (1, 1, .62))


def fool(M, p):
    """Joker: a cap with two long horns, one half in each colour."""
    face3d(M, p, True, .2)
    for i in range(8):
        f = lambda u, v: [(1.55 * k * cos(u), 1.55 * k * sin(u), z) for k, z in ((1, -3.58), (1, -3.2), (.86, -2.4), (.62, -1.6), (.25, -1.0))][round(v)]
        patch('coat', f, (2 * pi * i / 8, 2 * pi * (i + 1) / 8), (0, 4), 8, 4, M['dyed' if i % 2 else 'cream'], parent=p)
    for i in range(10):
        a = 2 * pi * i / 10
        ball('ruff', (.62 * cos(a), .58 * sin(a), -1.1), .24, M['glow' if i % 2 else 'dyed'], 16, p)
    for s, m in ((-1, 'dyed'), (1, 'glow')):
        half = (R(90), R(270)) if s < 0 else (R(-90), R(90))

        def cap(u, v):
            el = R(22) + v * R(68)
            x, y, z = .98 * 1.09 * cos(el) * cos(u), .96 * 1.09 * cos(el) * sin(u), .92 * 1.09 * sin(el) - .08
            return (x, y, z)
        patch('cap', cap, half, (0, 1), 24, 8, M[m], .04, parent=p)
        P = [Vector(q) for q in ((s * .3, 0, .72), (s * .75, 0, 1.75), (s * 1.6, 0, 1.75), (s * 1.75, -.05, .85))]
        pts = [(1 - t) ** 3 * P[0] + 3 * (1 - t) ** 2 * t * P[1] + 3 * (1 - t) * t * t * P[2] + t ** 3 * P[3] for t in [i / 16 for i in range(17)]]
        tube('horn', pts, [.52 * (1 - i / 16) ** .75 + .07 for i in range(17)], M[m], 18, p)
        ball('bell', tuple(pts[-1] + Vector((0, 0, -.12))), .21, M['butter'], 18, p)


FIGURES = {'jack': page, 'queen': lady, 'king': lord, 'joker': fool}


# ---- cards: the suit is a landscape, the rank is how high the sun stands ----

# sky, sun, far land, near land, ink
LANDS = [('#e8ebfc', '#ffcdb0', '#bcc5f2', '#929de0', '#39448a'),
         ('#ffebea', '#ffd68c', '#ffc3c5', '#f79ca6', '#bd3854'),
         ('#fff2d9', '#ffa28b', '#ffdb99', '#f8bf68', '#9c5d08'),
         ('#e0f5ec', '#ffe192', '#aee3cf', '#76caac', '#1c6d59')]
NIGHTS = [('#5d5196', '#ffd2ae', '#7a6db4', '#93a0ea', '#453a78'), ('#2f6f7d', '#ffdf9e', '#4a8f9c', '#f49aa6', '#235662')]
SKIN, BUTTER, WHITE = '#fff3e9', '#ffd98f', '#ffffff'
FRAME = rrect(.455, .655, .055)


def disc(r, a0=0, a1=360, n=56, k=1.0):
    return [(r * cos(R(a0 + (a1 - a0) * i / n)), k * r * sin(R(a0 + (a1 - a0) * i / n))) for i in range(n + (a1 - a0 < 360))]


def spun(pts, deg):
    c, s = cos(R(deg)), sin(R(deg))
    return [(a * c - b * s, a * s + b * c) for a, b in pts]


def land(kind, x, y, far, near):
    """Peaks for spades, hills for hearts, steps for diamonds and trees for clubs."""
    xs = [-.49 + .98 * i / 98 for i in range(99)]
    fill = lambda f, m, z: poly([(-.49, -.69), (.49, -.69)] + [(a, f(a)) for a in reversed(xs)], x, y, z, m)
    peak = lambda *tops: lambda a: max(h - abs(a - c) * s for c, h, s in tops)
    if kind == 0:
        poly([(-.49, -.69), (.49, -.69), (.49, -.27), (.27, -.05), (.06, -.26), (-.13, -.13), (-.49, -.49)], x, y, .004, far)
        poly([(-.49, -.69), (.49, -.69), (.49, -.53), (.3, -.4), (.12, -.52), (-.2, -.26), (-.49, -.49)], x, y, .005, near)
    elif kind == 1:
        fill(lambda a: -.25 + .085 * sin(a * 7 + .6), far, .004)
        fill(lambda a: -.41 + .075 * sin(a * 6.2 + 3.4), near, .005)
    elif kind == 2:
        for c, tops, m, z in ((.1, (-.12, -.2, -.28, -.36, -.44), far, .004), (-.18, (-.36, -.43, -.5, -.57), near, .005)):
            for i, h in enumerate(tops):
                l, r = max(-.49, c - .075 - .085 * i), min(.49, c + .075 + .085 * i)
                poly([(l, -.69), (r, -.69), (r, h), (l, h)], x, y, z + i * .0001, m)
        poly([(-.49, -.69), (.49, -.69), (.49, -.6), (-.49, -.6)], x, y, .0055, near)
    else:
        fill(lambda a: -.4 + .03 * sin(a * 5), far, .004)
        for c, h, r in ((-.3, -.2, .1), (.3, -.14, .13), (.05, -.24, .085)):
            poly(disc(r), x + c, y + h, .0045, far)
            poly([(-.012, -.3), (.012, -.3), (.012, 0), (-.012, 0)], x + c, y + h, .0044, far)
        fill(lambda a: -.5 + .03 * sin(a * 6 + 2), near, .005)
        for c, h, r in ((-.16, -.34, .085), (.2, -.37, .07)):
            poly(disc(r), x + c, y + h, .0052, near)
            poly([(-.01, -.22), (.01, -.22), (.01, 0), (-.01, 0)], x + c, y + h, .0051, near)


def calm(x, y, k, ink, happy=False, wide=.05):
    """Closed eyes, cheeks and a small mouth on a face of radius k."""
    f = 1 if happy else -1
    for s in (-1, 1):
        half_arc(x + s * .4 * k, y + (-.03 if happy else .06) * k, .17 * k, .055 * k, f, ink)
        poly(disc(.13 * k, k=.75), x + s * .62 * k, y - .22 * k, .033, mat('#ffbdb4'))
    half_arc(x, y - .26 * k, wide * k * 2.2, .05 * k, -1, ink)


def half_arc(x, y, r, w, up, m):
    n = 16
    vs = [(x + q * cos(pi * i / n), y + up * q * sin(pi * i / n) * .8, .035) for q in (r, r - w) for i in range(n + 1)]
    mesh('arc', vs, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], m)


def courtier(who, x, y, c):
    sky, sun, far, near, deep = (mat(q) for q in c)
    skin, white, gold = mat(SKIN), mat(WHITE), mat(BUTTER)
    at = lambda pts, dx, dy, z, m: poly(pts, x + dx, y + dy, z, m)
    if who == 'J':
        at(rrect(.235, .24, .17, 14), 0, -.45, .020, deep)
        at(rrect(.115, .045, .045), 0, -.19, .024, white)
        at(spun(rrect(.036, .1, .036), 10), .075, -.29, .023, white)
        at(disc(.15), 0, -.03, .026, skin)
        at(spun(disc(.2, k=.5), -10), .025, .1, .030, near)
        at(spun(disc(.155, 180, 360, k=.28), -10), .012, .045, .0305, deep)
        at(rrect(.012, .03, .01), .045, .205, .029, near)
        for dy in (-.4, -.5): at(disc(.018), 0, dy, .025, white)
        calm(x, y - .045, .15, deep, True)
    elif who == 'Q':
        at([(-.05, -.16), (.05, -.16), (.085, -.3), (.33, -.69), (-.33, -.69), (-.085, -.3)], 0, 0, .020, deep)
        at([(-.09, -.3), (.09, -.3), (.1, -.33), (-.1, -.33)], 0, 0, .021, white)
        at(disc(.185), 0, .0, .019, near)
        at(disc(.092), 0, .225, .018, near)
        at(disc(.145), 0, -.03, .026, skin)
        at(disc(.147, 28, 152), 0, -.026, .027, near)
        for i, r in ((-2, .014), (-1, .02), (0, .03), (1, .02), (2, .014)): at(disc(r), i * .052, .095 - .012 * i * i, .031, gold)
        for i in range(-2, 3): at(disc(.012), i * .032, -.185 - .012 * (4 - i * i) / 4, .03, white)
        calm(x, y - .05, .145, deep)
    else:
        at(rrect(.245, .24, .13, 14), 0, -.45, .020, deep)
        at(rrect(.17, .05, .05), 0, -.215, .022, white)
        at(disc(.15), 0, -.03, .026, skin)
        at([(q[0], q[1] * 1.45) for q in disc(.155, 180, 360)], 0, -.065, .028, white)
        at(disc(.05, k=.6), -.042, -.068, .029, white)
        at(disc(.05, k=.6), .042, -.068, .029, white)
        at([(-.135, .065), (.135, .065), (.165, .21), (.0825, .135), (0, .21), (-.0825, .135), (-.165, .21)], 0, 0, .030, deep)
        for dx in (-.165, 0, .165): at(disc(.026), dx, .22, .031, near)
        calm(x, y + .02, .15, deep, wide=.0)


def card(n, x, y):
    F, white = font('outfit', 500), mat(WHITE)
    edge = lambda: ring(rrect(.5, .7, .001), FRAME, x, y, .05, white)
    if n == 54:  # the back: two sunrises, one for each side of the table
        poly(rrect(.5, .7, .001), x, y, .001, mat('#a7b1ec'))
        for f in (False, True):
            for r, c in ((.36, '#c6cdf6'), (.29, '#ffc9bd'), (.22, '#ffe0a6'), (.15, '#fff7ea')):
                poly(disc(r, 0, 180), x, y + (-.012 if f else .012), .01 + (.4 - r) * .01, mat(c), flip=f)
        return edge()
    joker = n >= 52
    c = NIGHTS[n - 52] if joker else LANDS[n % 4]
    sky, sun, far, near, ink = (mat(q) for q in c)
    poly(rrect(.499, .699, .001), x, y, .001, sky)
    written = white if joker else ink
    if joker:  # an eclipse
        for a, b, r in ((-.3, .2, .008), (.33, .42, .011), (-.12, .54, .008), (.16, .55, .006), (.38, .1, .007), (-.36, -.1, .006)): poly(disc(r, n=12), x + a, y + b, .002, white)
        poly(disc(.29), x, y + .08, .002, sun)
        poly(disc(.265), x + .014, y + .092, .003, mat(c[4]))
        poly(rrect(.24, .24, .17, 14), x, y - .47, .020, near)
        poly([(0, -.71), (0, -.23)][::-1] + [q for q in reversed([(a, b - .47) for a, b in rrect(.24, .24, .17, 14)]) if q[0] > 0], x, y, .021, white)
        for i in range(5): poly(disc(.05), x + (i - 2) * .072, y - .225 - .01 * abs(i - 2), .023, mat(BUTTER) if i % 2 else far)
        poly(disc(.15), x, y - .05, .026, mat(SKIN))
        for s, m in ((-1, near), (1, white)):
            horn = [(0, .02), (.0, .19), (.1, .27), (.2, .26), (.275, .16), (.28, .06), (.2, .115), (.155, .06), (.15, -.015)]
            P = [Vector((s * a, b)) for a, b in horn]
            smooth = [((P[i - 1] * (1 - t) ** 2 + P[i] * (2 * t * (1 - t) + 1) + P[(i + 1) % 9] * t * t) / 2) for i in range(1, 8) for t in (0, .25, .5, .75)]
            poly([(s * -.001, .02), (s * -.001, .19)] + [tuple(q) for q in smooth] + [(s * .15, -.015)], x, y, .030 + .0005 * (s > 0), m)
            poly(disc(.032), x + s * .285, y + .045, .032, mat(BUTTER))
        calm(x, y - .06, .15, mat(c[4]), True, .1)
    else:
        rank = RANKS[n // 4]
        cy = -.27 + n // 4 * .5 / 12
        r = .235
        if rank in 'A2':
            poly(disc(r + .09), x, y + min(cy, .33), .0015, mat(mixed(c[0], c[1], .35)))
        poly(disc(r), x, y + cy, .002, sun)
        land(n % 4, x, y, far, near)
        if rank in 'JQK': courtier(rank, x, y, c)
        elif rank in 'A2': suit(n % 4, x, y + cy, .26, ink, z=.01)
    for f in (False, True):
        sgn = -1 if f else 1
        if joker:
            for i, ch in enumerate('JOKER'): text(ch, x - .385 * sgn, y + (.575 - i * .098) * sgn, .115, written, F, f, z=.04)
            continue
        text(rank, x - .33 * sgn, y + .515 * sgn, .27, written, F, f, sx=.8 if rank == '10' else 1, z=.04)
        suit(n % 4, x - .33 * sgn, y + .33 * sgn, .135, written, f, z=.038)
    note = {'8': '8 STOP'}.get('' if joker else rank) or ('REVERSAL' if n == 0 else None)
    if note:
        poly(rrect(.05 + .021 * len(note), .038, .038), x, y - .57, .036, white)
        text(note, x, y - .572, .058, ink, F, z=.04)
    edge()


# ---- terrace and table ------------------------------------------------------

def clay(name, col, rough=.85):
    return pbr(name, srgb(col), rough)


def arch(x, y, w, h, thick, deep, turn, m, z=FLOOR):
    """A doorway of half-width w whose round top starts at height h."""
    n, pts = 64, lambda r: [(r, 0)] + [(r * cos(pi * i / n), h + r * sin(pi * i / n)) for i in range(n + 1)] + [(-r, 0)]
    inner, outer = pts(w), pts(w + thick)
    c, s = cos(turn), sin(turn)
    vs = [(x + a * c - d * s, y + a * s + d * c, z + b) for d in (-deep / 2, deep / 2) for q in (inner, outer) for a, b in q]
    k = len(inner)
    fs = []
    for i in range(k - 1):
        fs += [(i, i + 1, k + i + 1, k + i)[::-1], (2 * k + i, 2 * k + i + 1, 3 * k + i + 1, 3 * k + i), (i, 2 * k + i, 2 * k + i + 1, i + 1)[::-1], (k + i, k + i + 1, 3 * k + i + 1, 3 * k + i)[::-1]]
    return mesh('arch', vs, fs, m)


def stage():
    white, pale, lilac, rose, mint, butter, sky_blue = (clay(*a) for a in (('white', '#fbf6f4'), ('pale', '#efe9f6'), ('lilac', '#cfc6ee'), ('rose', '#f8c6c6'), ('mint', '#bfe6d6'), ('butter', '#fde2ab'), ('sky', '#bfd2f4')))
    N = emission('glow', (1, 1, 1, 1), 1)
    top, env, ntable, nenv = [], [], [], []

    # Table: rings stepping down to a sun in the middle, inside a thick white rim.
    rings = [(5.18, 3.95, 0, '#d3d7f8'), (3.9, 2.95, -.07, '#e0d2f5'), (2.9, 1.95, -.14, '#f8cfdc'), (1.9, .001, -.21, '#ffe0b8')]
    groove = []
    for i, (r1, r0, z, col) in enumerate(rings):
        m = clay('ring', col, .7)
        top.append(turned('ring', [(r1, z), (r0, z, .04), (r0 - .05, z - .07)] if r0 > .01 else [(r1, z), (r0, z)], m, seg=128))
        if i: groove.append(lathe('gap', [(r1 + .004, z + .006), (r1 - .04, z + .006)], 128, None))
    gaps = groove[0]
    bpy.ops.object.select_all(action='DESELECT')
    for o in groove: o.select_set(True)
    bpy.context.view_layer.objects.active = gaps
    bpy.ops.object.join()
    ntable.append(lathe('light', [(4.96, .004), (4.99, .03), (5.1, .03), (5.13, .004)], 128, N))
    top.append(turned('rim', [(5.4, -.8), (6.12, -.62, .4), (6.12, .2, .3), (5.46, .2, .12), (5.17, .0)], white, seg=128, steps=8))
    env.append(turned('foot', [(3.1, FLOOR), (3.1, FLOOR + .3, .18), (1.7, FLOOR + .42, .5), (1.5, -1.6, .8), (5.4, -.78)], white, steps=8))

    # A round floor with a wide step, and round stools for the players.
    floor = turned('floor', [(11.2, FLOOR - .7), (11.2, FLOOR, .25), (9.55, FLOOR), (9.35, FLOOR), (.001, FLOOR)], pale, seg=128, steps=3)
    floor.data.materials.append(white)  # a thin ring to walk along
    for f in floor.data.polygons: f.material_index = int(9.35 < f.center.xy.length < 9.55)
    env.append(unfolded(floor, 128))
    for (x, y), m in (((-7.6, 0), rose), ((7.6, 0), mint), ((0, 7.6), butter)):
        env.append(unfolded(turned('stool', [(2.4, 0), (2.4, .45, .2), (1.98, .45), (1.98, 1.27, .25), (.001, 1.27)], m, loc=(x, y, FLOOR))))
        nenv.append(lathe('seam', [(2.07, .46), (1.985, .475)], 72, N, loc=(x, y, FLOOR)))

    # Arches that frame the view, and a few loose shapes.
    ring_at = lambda deg, r=10.3: (r * sin(R(deg)), r * cos(R(deg)))
    for deg, w, h, m in ((-62, 1.25, 4.3, lilac), (-40, 1.0, 3.1, white), (62, 1.25, 4.3, rose), (40, 1.0, 3.1, white)):
        x, y = ring_at(deg)
        env.append(arch(x, y, w, h, .42, .9, -R(deg), m))
    for deg, w, h, m in ((-62, .001, 4.3, None), (62, .001, 4.3, None)):
        x, y = ring_at(deg)
        nenv.append(ball('lantern', (x, y, FLOOR + 4.55), .34, N, 20))
        env.append(tube('string', [(x, y, FLOOR + 4.86), (x, y, FLOOR + 5.6)], [.018, .018], white, 6))
    for deg, r, rad, m in ((-24, 9.9, .62, sky_blue), (-19.5, 10.4, .34, butter), (22, 10.0, .5, rose), (-51, 9.0, .42, mint), (51, 8.9, .36, lilac)):
        x, y = ring_at(deg, r)
        env.append(ball('ball', (x, y, FLOOR + rad), rad, m, 32))
    x, y = ring_at(27.5, 10.3)
    env.append(turned('cone', [(.72, 0), (.72, .05, .04), (.04, 1.9, .05), (.001, 1.92)], sky_blue, loc=(x, y, FLOOR), seg=48))
    return top, env, ntable, nenv, gaps


def daylight():
    """A pale sky all round and a low sun behind the terrace."""
    w = bpy.context.scene.world
    w.use_nodes = True
    g = Nodes(w.node_tree)
    x, y, z = g.split(g.node('TexCoord', None).outputs['Generated'])
    dome = g.ramp(g.add(g.mul(z, .5), .5), (.3, '#e9d7ec'), (.5, '#ffe6da'), (.62, '#f0e6fb'), (1, '#dbe5ff'))
    on = g.node('Value', None)
    g.put(g.node('Background', i={0: dome, 1: on.outputs[0]}), g.node('OutputWorld', None).inputs[0])
    l = bpy.data.lights.new('sun', 'SUN')
    l.angle, l.color = R(9), (1, .9, .78)
    o = bpy.data.objects.new('sun', l)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = (-Vector((-15, 21, 19))).to_track_quat('-Z', 'Y').to_euler()

    def switch(lit):
        l.energy = 1.95 if lit else 0
        on.outputs[0].default_value = .7 if lit else 0
    return switch


lights = daylight


def hidden(f):
    n, c = f.normal, f.calc_center_median()
    return n.z < -.9 or c.z < FLOOR - .75 or (n.y > .8 and c.y > 5)


# ---- the land beyond: only what stands on it; the game paints the sky -------

def sky():
    s = reset(24 if FAST else 160, True)
    daylight()(True)

    def hazy(name, col):
        """Fades into the sky with the distance."""
        m, g = material(name)
        far = g.step(30, 330, g.node('CameraData', None).outputs['View Distance'])
        body = g.node('BsdfPrincipled', i={'Base Color': srgb(col), 'Roughness': .9})
        g.surface(g.blend(g.mul(far, .8), body, g.emit(srgb('#fbe3e2'))))
        return m
    C = {k: hazy(k, c) for k, c in {'white': '#fbf6f4', 'lilac': '#c9c1ee', 'rose': '#f7c0c2', 'mint': '#b5e2d0', 'butter': '#fde0a6', 'blue': '#b9cdf3', 'peach': '#fccfb4'}.items()}
    LOW = -26

    def hill(x, y, w, d, h, m):
        """A smooth mound."""
        f = lambda u, v: (x + w * v * cos(u), y + d * v * sin(u), LOW - .5 + h * (.5 + .5 * cos(pi * min(1, v))))
        patch('hill', f, (0, 2 * pi), (.001, 1), 72, 24, C[m])
        return lambda a, b: LOW - .5 + h * (.5 + .5 * cos(pi * min(1, math.hypot((a - x) / w, (b - y) / d))))
    mesh('plain', [(-900, 20, LOW), (900, 20, LOW), (900, 900, LOW), (-900, 900, LOW)], [(0, 1, 2, 3)], C['peach'])
    for a in ((-330, 420, 190, 90, 62, 'blue'), (-130, 460, 170, 90, 40, 'lilac'), (120, 480, 200, 90, 46, 'blue'), (340, 430, 200, 90, 66, 'lilac'), (0, 520, 300, 80, 30, 'rose'),
              (-210, 270, 130, 60, 36, 'rose'), (220, 280, 140, 60, 38, 'mint'), (60, 300, 120, 50, 15, 'butter'), (-70, 290, 110, 50, 17, 'mint')): hill(*a)
    left, right = hill(-120, 150, 85, 45, 23, 'lilac'), hill(128, 155, 90, 45, 25, 'rose')
    hill(-20, 175, 95, 40, 9, 'butter')
    # Small places on the hills.
    for x, y, k, m in ((-98, 128, 1, 'white'), (106, 130, 1.1, 'white')):
        z = (left if x < 0 else right)(x, y) - 1
        for i, (dx, w, h) in enumerate(((-9.5, 2.2, 6), (0, 3.4, 10), (9.5, 2.2, 6))):
            arch(x + dx * k, y, w * k, h * k, 1.5 * k, 5, 0, C[m if i == 1 else ('rose' if x < 0 else 'lilac')], z)
        for i in range(7): box('stair', (9 * k, 2, 1.2 * k), (x + (16 + i * 1.6) * k * (1 if x < 0 else -1), y - 2, z + (7 - i) * 1.2 * k - .8), C['white'])
    for x, y, r, m in ((-150, 138, 7, 'butter'), (74, 140, 4.6, 'blue'), (160, 140, 8, 'mint'), (-66, 142, 3.4, 'rose')):
        ground = (left if x < 0 else right)(x, y)
        patch('dome', lambda u, v: (x + r * cos(v) * cos(u), y + r * cos(v) * sin(u), ground + r * sin(v)), (0, 2 * pi), (-.6, pi / 2), 48, 16, C[m])
    for i, (x, y) in enumerate(((-122, 126), (-128, 131), (-116, 131), (136, 128), (143, 133), (130, 134), (-174, 150), (-181, 154), (184, 152), (-44, 168), (-38, 172), (36, 170), (43, 174))):
        ground = left(x, y) if x < -60 else right(x, y) if x > 60 else LOW + 5
        k = 1 + .3 * sin(i * 2.4)
        lathe('tree', [(2.6 * k, 0), (2.4 * k, .5), (.05, 9.5 * k)], 32, C[('mint', 'blue', 'mint')[i % 3]], True, loc=(x, y, ground))
