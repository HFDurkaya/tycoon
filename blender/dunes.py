"""Dunes: a stone terrace high above an endless desert, late in the day."""
from busts import *
from cardkit import *
from mathutils import Matrix
import random
import numpy as np

GLOW = (30, 16)  # power of the table's and the surroundings' lamps in the bake
SUN = (-13, 5.4)          # degrees right and up, where the sun hangs in the sky
SUNLIGHT = (-34, 21)      # where its light comes from: further round and higher, for longer relief
GROUND = -120


def heading(az, el):
    a, e = R(az), R(el)
    return Vector((sin(a) * cos(e), cos(a) * cos(e), sin(e)))


# ---- figures --------------------------------------------------------------

SPADE, HEART, DIAMOND, CLUB = '#23407f', '#a3231d', '#b45f06', '#3f6b2f'  # inks that read on parchment
SUITS = [SPADE, HEART, DIAMOND, CLUB]
JOKERS = ['#6b2f73', '#a3231d']
# Base colours of the figures. 'dyed' and 'glow' take the player's colour in the game.
PAINT = {'cloth': '#4a3222', 'wrap': '#b48a5a', 'metal': '#a8763a', 'skin': '#8a5a3c', 'hair': '#241610', 'dark': '#0c0705', 'bone': '#e6d3ae',
         'eyes': '#1f8fff', 'dyed': None, 'glow': None}


def materials(col):
    M = {k: pbr(k, srgb(c or col), .85) for k, c in PAINT.items()}
    b = lambda m: next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs
    b(M['metal'])['Metallic'].default_value, b(M['metal'])['Roughness'].default_value = 1, .38
    b(M['skin'])['Roughness'].default_value = .5
    for k, c, power in (('eyes', '#1f78ff', 1.25), ('glow', col, 1.0)):
        b(M[k])['Emission Color'].default_value, b(M[k])['Emission Strength'].default_value = srgb(c), power
    return M


def hood_at(u, v, k=1.25, drop=1.5):
    """Point on a hood: v runs from the crown to the shoulders."""
    el = pi / 2 - v * R(150)
    x, y, z = head(u, max(el, R(-8)), k, .1)
    front = max(0, cos(u))
    y -= .16 * front * min(1, v * 2.2)
    z += .12 * max(0, -cos(u)) * (1 - v)
    if el < R(-8):
        d = (R(-8) - el) / R(52)
        x, y, z = x * (1 + .62 * d * d), y * (1 + .3 * d * d), z - drop * d
    return (x * (1 + .02 * sin(u * 11 + v * 5) * v), y, z)


def hood(m, trim, p, gap=40, brow=.4, k=1.25, drop=1.35):
    patch('hood', lambda u, v: hood_at(u, v, k, drop), (R(gap), R(360 - gap)), (0, 1), 44, 18, m, .08, parent=p)
    arch = lambda u: brow * (.76 + .24 * (u / R(gap)) ** 2)  # the rim rises over the forehead
    patch('hoodtop', lambda u, v: hood_at(u, v * arch(u), k, drop), (R(-gap), R(gap)), (0, 1), 14, 8, m, .08, parent=p)
    edge = [hood_at(R(gap), 1 - t / 14 * (1 - brow), k, drop) for t in range(15)] + [hood_at(R(gap - gap * 2 * t / 10), arch(R(gap - gap * 2 * t / 10)), k, drop) for t in range(1, 10)] \
        + [hood_at(R(-gap), brow + t / 14 * (1 - brow), k, drop) for t in range(15)]
    tube('hem', [Vector(q) + Vector((0, -.05, 0)) for q in edge], [.075] * len(edge), trim, 8, p)


def scout(M, p):
    """Jack: a guide who knows the deep desert, wrapped up against the wind."""
    bare_head(M, p)
    robe(M['cloth'], p, 1.66, .62, 9, .4)
    hood(M['cloth'], M['dyed'], p)
    blue = {**M, 'glow': M['eyes']}
    for s in (-1, 1):
        eye(blue, p, s, z=.1, w=.27, h=.085, slant=.06)
    wrap = lambda u, v: head(u, v, 1.1 + .022 * sin(v * 21 + u * 2.2) + .05 * max(0, cos(u)) * (1 - abs(v + .45)), .3)
    patch('wrap', wrap, (R(-84), R(84)), (R(-74), R(-7)), 26, 14, M['wrap'], .03, parent=p)
    patch('brow', lambda u, v: head(u, v, 1.09 + .015 * sin(v * 30 + u * 3), .3), (R(-84), R(84)), (R(16), R(52)), 24, 8, M['wrap'], .03, parent=p)
    # Breathing tube from the nose, round the cheek and down into the suit.
    path = [(.09, -1.2, -.2), (.26, -1.24, -.2), (.5, -1.12, -.26), (.72, -.92, -.42), (.8, -.78, -.75), (.66, -.82, -1.15), (.42, -.9, -1.5), (.38, -1.02, -2.0)]
    tube('hose', path, [.045] * len(path), M['dark'], 8, p)
    tube('clip', [(-.12, -1.2, -.2), (.12, -1.24, -.2)], [.06, .06], M['metal'], 8, p)
    for q in path[2:6]:
        ball('joint', q, .068, M['metal'], 8, p)
    # Scarf, strap and a lamp on the chest.
    patch('scarf', lambda u, v: (sin(u) * (.66 + .5 * v), -cos(u) * (.6 + .34 * v) - .06, -1.02 - .52 * v + .06 * sin(u * 5 + v * 4)), (0, 2 * pi), (0, 1), 40, 8, M['dyed'], .06, parent=p)
    patch('tail', lambda u, v: (-.42 + u * .34 + .05 * sin(v * 7), -1.0 - .1 * sin(v * 3), -1.5 - v * 1.35), (0, 1), (0, 1), 4, 12, M['dyed'], .03, parent=p)
    lathe('lampring', [(.17, 0), (.17, .08), (.11, .1), (.11, .04)], 18, M['metal'], parent=p, loc=(0, 0, 0)).matrix_local = Matrix.Translation((.4, -1.05, -2.05)) @ Matrix.Rotation(R(90), 4, 'X')
    ball('lamp', (.4, -1.1, -2.05), .1, M['glow'], 12, p)


def seer(M, p):
    """Queen: keeper of prophecies, in a tall headdress and a veil of chains."""
    bare_head(M, p, .42)
    robe(M['cloth'], p, 1.42, .62, 11, 1.2)
    blue = {**M, 'glow': M['eyes']}
    for s in (-1, 1):
        eye(blue, p, s, z=.05, w=.27, h=.08, slant=.12)
        tube('lash', [head(s * .2, .2, 1.05), head(s * .42, .26, 1.06), head(s * .74, .34, 1.05)], [.014, .03, .012], M['hair'], 6, p)

    def crown(u, v):  # flares up and back from the brow
        w = 1.0 + .34 * max(0, v) ** 1.3
        return (sin(u) * .87 * w, -cos(u) * 1.02 * w + .16 + .5 * v, .34 + 1.62 * v + .1 * cos(u) * (1 - v))
    patch('crown', crown, (0, 2 * pi), (0, 1), 40, 10, M['dyed'], parent=p)
    patch('crowntop', lambda u, v: tuple(Vector(crown(u, 1)).lerp(Vector((0, .66, 2.06)), v)), (0, 2 * pi), (0, 1), 40, 3, M['metal'], parent=p)
    for v0, v1, m, k in ((-.02, .13, 'metal', 1.045), (.9, 1.0, 'metal', 1.03), (.47, .51, 'glow', 1.015), (.55, .57, 'metal', 1.02), (.41, .43, 'metal', 1.02)):
        def band(u, v, k=k, v0=v0, v1=v1):
            x, y, z = crown(u, v0 + (v1 - v0) * v)
            c = .16 + .5 * (v0 + (v1 - v0) * v)
            return (x * k, c + (y - c) * k, z)
        patch('band', band, (0, 2 * pi), (0, 1), 40, 2, M[m], parent=p)
    ball('jewel', (0, -.97, .5), .12, M['glow'], 14, p, (.8, .5, 1.3))
    # Sun disc behind the head.
    y = .75
    for r0, r1, m in ((1.5, 1.62, 'metal'), (1.66, 1.7, 'glow')):
        n = 72
        ringv = [(r * sin(2 * pi * i / n), y + dy, .42 + r * cos(2 * pi * i / n)) for r, dy in ((r0, 0), (r0, -.06), (r1, -.06), (r1, 0)) for i in range(n)]
        mesh('halo', ringv, [(j * n + i, j * n + (i + 1) % n, ((j + 1) % 4) * n + (i + 1) % n, ((j + 1) % 4) * n + i) for j in range(4) for i in range(n)], M[m], parent=p)
    for i in range(36):
        a = 2 * pi * i / 36
        if abs(a - pi) < .62: continue  # the shoulders are there
        r1 = 2.16 if i % 2 == 0 else 1.94
        c, t = Vector((sin(a), 0, cos(a))), Vector((cos(a), 0, -sin(a)))
        o = Vector((0, y - .03, .42))
        mesh('ray', [o + c * 1.72 - t * .045, o + c * 1.72 + t * .045, o + c * r1, o + c * 1.74 + Vector((0, -.06, 0))], [(0, 3, 2), (3, 1, 2), (0, 2, 1)], M['metal'], parent=p)
    # Veil: chains hang from a bar across the nose.
    bar = [head(R(a), R(-9), 1.12, .42) for a in range(-66, 67, 11)]
    tube('bar', bar, [.026] * len(bar), M['metal'], 6, p)
    for i in range(17):
        a = R(-64 + i * 8)
        q0, q1, q2 = Vector(head(a, R(-10), 1.13, .42)), Vector(head(a, R(-38), 1.16, .42)), Vector(head(a, R(-62), 1.2, .42))
        low = Vector((q2.x * 1.1, min(q2.y, -.5) - .25, -1.55 - .42 * cos(a * 1.4)))
        tube('chain', [q0, q1, q2, low], [.02, .02, .02, .014], M['metal'], 5, p)
        ball('drop', tuple(low), .042, M['glow'] if i % 4 == 0 else M['metal'], 6, p)
    # Mantle with a stiff collar.
    patch('mantle', lambda u, v: (sin(u) * (.5 + 1.0 * v ** .7), -cos(u) * (.45 + .56 * v), -1.12 - .72 * v ** 1.6 + .03 * sin(u * 14) * v), (0, 2 * pi), (0, 1), 56, 8, M['dyed'], .05, parent=p)
    for i in range(24):
        a = 2 * pi * i / 24
        q = Vector((sin(a) * 1.5, -cos(a) * 1.01, -1.86))
        ball('bead', tuple(q), .05, M['metal'], 6, p)


def sovereign(M, p):
    """King: ruler of the sands, in layered bronze armour and a crown of blades."""
    bare_head(M, p, .12)
    robe(M['cloth'], p, 1.72, .62, 8, 2.1)
    blue = {**M, 'glow': M['eyes']}
    for s in (-1, 1):
        eye(blue, p, s, z=.07, w=.25, h=.07, slant=.05)
        mesh('brow', [head(s * .1, .16, 1.12), head(s * .74, .33, 1.08), head(s * .72, .47, 1.02), head(s * .08, .34, 1.04)], [(0, 1, 2, 3)], M['hair'], parent=p)
        for i in range(4):  # overlapping shoulder plates
            def plate(u, v, i=i, s=s):
                a, r = R(-105 + 210 * u), .74 + .045 * i
                e = R(74 - i * 25 - 34 * v)
                return (s * (1.0 + r * cos(e) * cos(a)), sin(a) * cos(e) * r * 1.12, -1.86 + r * sin(e) * .8)
            patch('plate', plate, (0, 1), (0, 1), 16, 4, M['metal'], .05, parent=p)
            edge = [plate(t / 10, 1) for t in range(11)]
            tube('edge', edge, [.026] * 11, M['glow'] if i == 1 else M['dark'], 6, p)
        tube('moustache', [head(s * .06, -.36, 1.1, .12), head(s * .3, -.44, 1.12, .12), head(s * .5, -.68, 1.13, .12)], [.07, .075, .02], M['hair'], 8, p)
    n = 7
    for i in range(n):  # beard in bound locks
        k = i - (n - 1) / 2
        a = R(k * 17)
        q = [Vector(head(a, R(-34), 1.04, .12)), Vector(head(a, R(-58), 1.12, .12)), Vector(head(a * .7, R(-62), 1.2, .12)) + Vector((0, -.02, -.42 + .05 * abs(k))), Vector((k * .11, -.86, -1.92 + .16 * abs(k)))]
        tube('lock', q, [.17, .18, .14, .035], M['hair'], 8, p)
        lathe('bind', [(.13, -.05), (.155, 0), (.13, .05)], 12, M['metal'], parent=p, loc=tuple(q[2] + (q[3] - q[2]) * .34))
    patch('hair', on_head(1.07, .12), (R(66), R(294)), (R(-44), R(62)), 22, 9, M['hair'], .05, parent=p)
    # High collar and a crown of upright blades.
    patch('collar', lambda u, v: (sin(u) * (.92 + .42 * v), -cos(u) * (.8 + .34 * v) + .1, -1.42 + 1.36 * v * (.62 + .38 * max(0, -cos(u)))), (R(52), R(308)), (0, 1), 36, 7, M['dyed'], .05, parent=p)
    lathe('band', [(.86, .4), (.98, .4), (1.0, .62), (.9, .66)], 32, M['metal'], parent=p)
    for i in range(15):
        k = i - 7
        a = R(-90 + k * 17)
        h = 1.42 - .1 * abs(k)
        c, t = Vector((cos(a), sin(a), 0)), Vector((-sin(a), cos(a), 0))
        lo, hi = c * .95 + Vector((0, 0, .58)), c * (1.2 + .02 * abs(k)) + Vector((0, 0, .58 + h))
        w = .115
        mesh('blade', [lo - t * w, lo + t * w, lo + (hi - lo) * .72 + t * w * .9, hi, lo + (hi - lo) * .72 - t * w * .9, lo + c * .07, lo + (hi - lo) * .72 + c * .05],
             [(0, 5, 6, 4), (5, 1, 2, 6), (4, 6, 3), (6, 2, 3), (0, 4, 3, 2, 1)], M['metal'], parent=p)
        if i % 2: ball('stud', tuple(lo + c * .06 + Vector((0, 0, -.08))), .045, M['glow'], 8, p)
    ball('jewel', (0, -1.02, .52), .12, M['glow'], 14, p, (1, .6, 1))
    # Medallion.
    o = lathe('disc', [(.001, .05), (.3, .05), (.34, .02), (.34, -.03)], 24, M['metal'], parent=p)
    o.matrix_local = Matrix.Translation((0, -1.1, -2.32)) @ Matrix.Rotation(R(82), 4, 'X')
    o = lathe('core', [(.001, .07), (.15, .06), (.17, .04)], 20, M['glow'], parent=p)
    o.matrix_local = Matrix.Translation((0, -1.1, -2.32)) @ Matrix.Rotation(R(82), 4, 'X')


def worming(M, p):
    """Joker: a trickster who wears the mouth of a sandworm for a face."""
    robe(M['cloth'], p, 1.6, .62, 10, 3.0)
    hood(M['wrap'], M['cloth'], p, 46, .34, 1.27)
    ball('void', (0, -.12, -.05), .97, M['dark'], 24, p, (.86, .98, 1.08))
    at = lambda a, r, y: Vector((sin(a) * r * .8, y, cos(a) * r * 1.02 - .05))
    # Rows of teeth around the opening, closing towards the middle.
    for row, (n, r, L, y) in enumerate(((22, .94, .34, -1.16), (18, .8, .3, -1.02), (14, .64, .24, -.94))):
        for i in range(n):
            a = 2 * pi * (i + row * .5) / n
            w = pi / n * .84
            tip = at(a, r - L, y - .1)
            mesh('tooth', [at(a - w, r, y + .05), at(a + w, r, y + .05), tip, at(a, r * .98, y - .12)], [(0, 3, 2), (3, 1, 2), (0, 2, 1)], M['bone'], parent=p)
        gum = [at(2 * pi * i / 28, r + .04, y + .03) for i in range(29)]
        tube('gum', gum, [.05] * 29, M['dyed'], 6, p)
    for s in (-1, 1):  # eyes deep inside
        mesh('eye', [(s * .1, -1.09, -.04), (s * .27, -1.07, .1), (s * .3, -1.07, .02), (s * .18, -1.1, -.06)], [(0, 1, 2, 3)] if s > 0 else [(3, 2, 1, 0)], M['eyes'], parent=p)
    # A jester's cap whose tails are young worms.
    tails = [[(-.55, .05, .85), (-1.05, .05, 1.65), (-1.85, 0, 1.6), (-2.05, -.12, .75)],
             [(.55, .05, .85), (1.05, .05, 1.65), (1.85, 0, 1.6), (2.05, -.12, .75)],
             [(0, .15, 1.0), (-.05, .2, 1.85), (.3, .05, 2.4), (.95, -.12, 2.2)]]
    for h in tails:
        P = [Vector(q) for q in h]
        pts = [(1 - t) ** 3 * P[0] + 3 * (1 - t) ** 2 * t * P[1] + 3 * (1 - t) * t * t * P[2] + t ** 3 * P[3] for t in [i / 26 for i in range(27)]]
        size = lambda i: .44 * (1 - i / 26) ** .7 + .13
        tube('tail', pts, [size(i) * (1.07 if i % 2 else .97) for i in range(27)], M['wrap'], 14, p)
        d = (pts[-1] - pts[-2]).normalized()
        q = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        o = lathe('lips', [(.12, -.06), (.2, .02), (.21, .09), (.14, .1)], 14, M['dyed'], parent=p)
        o.matrix_local = Matrix.Translation(pts[-1]) @ q
        ball('bell', tuple(pts[-1] + d * .02), .11, M['glow'], 10, p)
        for i in range(9):
            a = 2 * pi * i / 9
            o = mesh('fang', [(.17 * cos(a - .25), .17 * sin(a - .25), .08), (.17 * cos(a + .25), .17 * sin(a + .25), .08), (.09 * cos(a), .09 * sin(a), .22)], [(0, 1, 2)], M['bone'], parent=p)
            o.matrix_local = Matrix.Translation(pts[-1]) @ q
    for i in range(14):  # torn ruff
        a = 2 * pi * i / 14
        c, t = Vector((sin(a), -cos(a) * .68, 0)), Vector((cos(a), sin(a) * .68, 0))
        mesh('ruff', [c * .5 - t * .2 + Vector((0, 0, -1.25)), c * .5 + t * .2 + Vector((0, 0, -1.25)), c * 1.42 + Vector((0, 0, -1.86)), c * .66 + Vector((0, 0, -1.12))],
             [(0, 2, 3), (2, 1, 3), (0, 1, 2)], M['dyed'] if i % 2 else M['metal'], parent=p)


FIGURES = {'jack': scout, 'queen': seer, 'king': sovereign, 'joker': worming}


def portrait_light(col):
    world_color(srgb('#8a7462'), .55)
    area((-5, -6, 4.5), (0, 0, 0), 3, 950, (1, .86, .66))
    area((4.5, 3, 3), (0, 0, 0), 2.5, 1000, (1, .72, .42))
    area((-4.5, 3.5, 1.5), (0, 0, 0), 2.5, 500, (.55, .72, 1))


def card(n, x, y):
    F, sepia, paper = font('syncopate', 700), mat('#5b3a1f'), '#e8d0a2'
    if n == 54:  # the back: a ring of teeth around a sun, in gold on dark leather
        poly([(-.5, -.7), (.5, -.7), (.5, .7), (-.5, .7)], x, y, .001, mat('#2a1810'))
        gold, copper, ember = mat('#d9a55a'), mat('#8f5a2c'), mat('#ff9a3c')
        ring(rrect(.455, .655, .065), rrect(.443, .643, .055), x, y, .01, gold)
        ring(rrect(.425, .625, .045), rrect(.42, .62, .04), x, y, .01, copper)
        circle = lambda r, k=64: [(r * cos(2 * pi * i / k), r * sin(2 * pi * i / k)) for i in range(k)]
        for r0, r1, k, m in ((.3, .385, 40, gold), (.205, .285, 28, copper), (.13, .19, 18, gold)):
            for i in range(k):
                a, w = 2 * pi * i / k, pi / k * .8
                poly([(r1 * cos(a - w), r1 * sin(a - w)), (r1 * cos(a + w), r1 * sin(a + w)), (r0 * cos(a + .1), r0 * sin(a + .1))], x, y, .012, m)
            ring(circle(r1 + .012), circle(r1 + .006), x, y, .012, m)
        poly(circle(.085), x, y, .012, ember)
        for sy in (-1, 1):  # dunes above and below
            for k, m in enumerate((copper, gold, copper)):
                pts = [(-.4 + .8 * i / 40, sy * (.6 - k * .045 - .055 * abs(sin(i / 40 * pi * (1.5 + k * .5) + k)))) for i in range(41)]
                for a, b in zip(pts, pts[1:]):
                    line(x + a[0], y + a[1], x + b[0], y + b[1], .006, m)
        return

    def frame(x, y, m):
        ring(rrect(.462, .662, .06), rrect(.452, .652, .05), x, y, .01, sepia)
        ring(rrect(.438, .638, .036), rrect(.434, .634, .032), x, y, .01, sepia)
        for sy in (-1, 1):  # small teeth at top and bottom
            for i in range(-4, 5):
                poly([(i * .035 - .014, sy * .634), (i * .035 + .014, sy * .634), (i * .035, sy * (.634 - .034 + abs(i) * .004))], x, y, .011, sepia)

    def sun(x, y, col):
        disc = [(.33 * cos(2 * pi * i / 72), .33 * sin(2 * pi * i / 72)) for i in range(72)]
        poly(disc, x + .02, y + .1, .005, mat(mixed(paper, col, .3)))
        ring([(u * 1.1, v * 1.1) for u, v in disc], [(u * 1.075, v * 1.075) for u, v in disc], x + .02, y + .1, .005, mat(mixed(paper, col, .5)))
    face(n, x, y, F, SUITS, JOKERS, frame, tag='#5b3a1f', art=(.86, 1.075, .0, -.096), power=1.0, behind=sun, plate=paper, index=.2)


# ---- terrace and table ----------------------------------------------------

def maw(vs, fs, rnd, r0, r1, n, twist, turn):
    """A ring of interlocking curved teeth, half of them pointing at the centre."""
    q = 7
    at = lambda r, a: (r * cos(a), r * sin(a))
    bend = lambda t: twist * t * t
    w = 2 * pi / n
    for i in range(n):
        a = turn + i * w
        side = lambda s0, s1, back: [at(r1 + (r0 - r1) * t, a + s0 * w + (s1 - s0) * w * t + bend(t)) for t in ((k if not back else q - k) / q for k in range(q + 1))]
        # Pointing in: wide at r1, tip at r0. Pointing out: the space between two of those.
        slab(vs, fs, side(1, .5, False)[:-1] + side(0, .5, True)[:-1] + [at(r1, a)] + [at(r1, a + w * k / 4) for k in (1, 2, 3)], .016, -.09, -rnd.random() * .014, .016)
        slab(vs, fs, side(1, .5, True) + side(1, 1.5, False)[1:] + [at(r0, a + w * (.5 + k / 4) + bend(1)) for k in (3, 2, 1)], .016, -.09, -.012 - rnd.random() * .014, .016)


def shades(name, a, b, rough, metal=0.0, bump=0.0, scale=3.0):
    """Stone or metal where every block has its own shade, with some wear."""
    m, g = material(name)
    geo = g.node('NewGeometry', None)
    each, p = geo.outputs['Random Per Island'], geo.outputs['Position']
    wear = g.noise(p, scale, 6.0, .62)
    c = g.mix(g.add(g.mul(each, .6), g.mul(wear, .4)), srgb(a), srgb(b))
    shader = g.node('BsdfPrincipled', None, i={'Base Color': c, 'Metallic': metal, 'Roughness': g.add(g.mul(wear, .3), rough - .15)})
    if bump:
        g.put(g.node('Bump', i={'Strength': bump, 'Distance': .03, 'Height': wear}), shader.inputs['Normal'])
    g.surface(shader.outputs[0])
    return m


def stage():
    rnd = random.Random(11)
    basalt, bronze = shades('basalt', '#1c120d', '#4a3022', .34, 0, .12), shades('bronze', '#6b4322', '#a87238', .36, 1, .05)
    stone, dark = shades('stone', '#8a5a37', '#b98654', .8, 0, .5, 1.6), pbr('dark', srgb('#160d08'), .7)
    N = emission('glow', (1, 1, 1, 1), 1)
    top, env, ntable, nenv = [], [], [], []

    # Table: teeth of dark stone and bronze closing in on the centre, over a glow.
    top.append(lathe('under', [(5.05, -.1), (.001, -.1)], 96, dark))
    for k, (r0, r1, n, twist) in enumerate(((.62, 1.72, 13, .5), (1.72, 3.14, 21, .34), (3.14, 4.84, 34, .22))):
        vs, fs = [], []
        maw(vs, fs, rnd, r0, r1, n, twist, k * .37)
        o = mesh('teeth', vs, fs, basalt)
        o.data.materials.append(bronze)
        for f in o.data.polygons:  # the inward teeth are bronze
            f.material_index = 1 if (f.index // (2 * (4 * 7 + 4) + 1)) % 2 == 0 else 0
        top.append(o)
    top.append(lathe('eye', [(.58, -.09), (.58, -.02), (.55, 0), (.34, .012), (.3, -.02), (.001, -.02)], 64, bronze, True))
    ntable.append(lathe('pupil', [(.27, -.012), (.24, .012), (.001, .02)], 48, N, True))
    gaps = lathe('gaps', [(4.95, -.085), (.001, -.085)], 96, N)
    top.append(lathe('rim', [(5.3, -.95), (5.86, -.5), (5.98, -.42), (5.98, -.1), (5.9, .05), (5.78, .1), (5.06, .1), (4.98, .05), (4.98, -.09)], 128, basalt))
    top.append(lathe('band', [(5.99, -.36), (6.03, -.34), (6.03, -.2), (5.99, -.18)], 128, bronze))
    ntable.append(lathe('ring', [(4.86, -.05), (4.9, .03), (4.95, .03), (4.97, -.05)], 128, N))
    for i in range(96):  # a ring of cut bronze points on the rim
        a = 2 * pi * (i + .5) / 96
        if min(abs((a + pi / 4) % (pi / 2) - pi / 4), 9) < .27: continue
        c, t = Vector((cos(a), sin(a), 0)), Vector((-sin(a), cos(a), 0))
        z = Vector((0, 0, .102))
        top.append(mesh('point', [c * 5.2 + z, c * 5.62 + t * .12 + z, c * 5.7 + z, c * 5.62 - t * .12 + z, c * 5.56 + z * 1.35], [(1, 0, 4), (2, 1, 4), (3, 2, 4), (0, 3, 4)], bronze))
    for q in range(4):  # seat plates
        a = q * pi / 2
        c = Vector((cos(a), sin(a), 0))
        top.append(box('plate', (.5, 2.7, .05), c * 5.42 + Vector((0, 0, .115)), bronze, (0, 0, a), .02))
        ntable.append(box('plateline', (.03, 2.3, .02), c * 5.27 + Vector((0, 0, .143)), N, (0, 0, a)))
    env.append(lathe('drum', [(3.0, FLOOR), (3.0, FLOOR + .3), (2.6, FLOOR + .36), (2.2, -2.5), (2.35, -1.9), (3.2, -1.35), (5.25, -.94)], 64, stone))
    ntable.append(lathe('footring', [(3.02, FLOOR + .1), (3.07, FLOOR + .13), (3.02, FLOOR + .16)], 64, N))

    # Terrace: rings of worn paving with an inlaid circle, and a low lip at the drop.
    vs, fs = [], []
    r = 2.4
    while r < 10.3:
        w = 1.14 + .12 * (rnd.random() - .5)
        n = round(2 * pi * (r + w / 2) / 1.75)
        turn = rnd.random()
        for i in range(n):
            a0, a1 = turn + 2 * pi * i / n, turn + 2 * pi * (i + 1) / n
            arc = lambda rr, x0, x1: [(rr * cos(x0 + (x1 - x0) * k / 3), rr * sin(x0 + (x1 - x0) * k / 3)) for k in range(4)]
            slab(vs, fs, arc(r + w, a0, a1) + arc(r, a1, a0), .022, FLOOR - .2, FLOOR - rnd.random() ** 2 * .05, .03)
        r += w
    edge = r
    env.append(mesh('paving', vs, fs, stone))
    env.append(lathe('bed', [(edge + .1, FLOOR - .09), (.001, FLOOR - .09)], 64, dark))
    for r0, r1 in ((8.86, 8.93), (9.2, 9.27)):
        env.append(lathe('inlay', [(r1, FLOOR + .004), (r0, FLOOR + .004)], 160, bronze))
    env.append(lathe('lip', [(edge + .75, FLOOR - .8), (edge + .7, FLOOR + .26), (edge + .62, FLOOR + .32), (edge + .1, FLOOR + .32), (edge, FLOOR + .24), (edge, FLOOR - .1)], 96, stone))
    nenv.append(lathe('lipline', [(edge + .4, FLOOR + .325), (edge + .33, FLOOR + .335)], 160, N))
    for s in (-1, 1):
        # Monoliths frame the view and throw long shadows.
        a = R(74)
        x, y = s * (edge + .2) * sin(a), (edge + .2) * cos(a)
        m = block(x, y, 1.5, 1.9, FLOOR - .3, 7.5, .3, stone, -s * R(16))
        env.append(m)
        env.append(block(x - s * .1, y - .75, .5, 1.0, FLOOR + .7, 5.6, .04, dark, -s * R(16)))
        nenv.append(block(x - s * .1, y - 1.27, .1, .06, FLOOR + 1.0, 5.2, .01, N, -s * R(16)))
        for ang, dist in ((27, 9.75), (50, 9.75)):  # lamps on low stands along the edge
            lx, ly = s * dist * sin(R(ang)), dist * cos(R(ang))
            env.append(lathe('stand', [(.42, 0), (.42, .16), (.2, .3), (.13, .9), (.34, 1.2), (.36, 1.27), (.26, 1.2)], 10, bronze, loc=(lx, ly, FLOOR)))
            nenv.append(ball('lamp', (lx, ly, FLOOR + 1.52), .27, N, 18))
    for x, y in ((-7.6, 0), (7.6, 0), (0, 7.6)):  # plinths for the players
        env.append(lathe('plinth', [(2.0, -.1), (2.0, .42), (1.94, .48), (1.72, .48), (1.72, 1.2), (1.66, 1.27), (.001, 1.27)], 8, stone, rot=pi / 8, loc=(x, y, FLOOR)))
        nenv.append(lathe('plinthline', [(1.735, .86), (1.76, .88), (1.735, .9)], 8, N, rot=pi / 8, loc=(x, y, FLOOR)))

    # Sand blown in from the desert, piled against whatever stops it.
    sand, g = material('drift')
    p = g.node('NewGeometry', None).outputs['Position']
    x, y, _ = g.split(p)
    ripple = g.node('TexWave', 1, wave_type='BANDS', i={'Vector': p, 'Scale': 1.7, 'Distortion': 3.2, 'Detail': 2.0, 'Detail Scale': .6})
    g.surface(g.node('BsdfPrincipled', i={'Base Color': srgb('#cf9355'), 'Roughness': .95, 'Specular IOR Level': .1,
                                          'Normal': g.node('Bump', i={'Strength': .35, 'Distance': .03, 'Height': ripple})}))
    n = 170
    xs = np.linspace(-edge, edge, n)
    X, Y = np.meshgrid(xs, xs)
    D = np.hypot(X, Y)
    pile = (fbm(X / 3.3 + 7, Y / 3.3, 4, 2) - .56) * 1.5 + .5 * ease(8.6, 10.6, D) - .3 * ease(6.5, 3, D)
    for px, py, pr in ((-7.6, 0, 2.0), (7.6, 0, 2.0), (0, 7.6, 2.0), (-9.9, 3.0, 1.1), (9.9, 3.0, 1.1)):
        pile += .42 * np.exp(-np.clip(np.hypot(X - px, Y - py) - pr, 0, 9) * 1.5)
    Z = FLOOR + np.clip(pile, -.07, .55)
    vs = np.stack([X, Y, Z], -1).reshape(-1, 3)
    fs = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)
          if D[j, i] < edge - .06 and max(Z[j, i], Z[j + 1, i], Z[j, i + 1], Z[j + 1, i + 1]) > FLOOR - .055]
    env.append(mesh('drifts', vs, fs, sand, True))
    return top, env, ntable, nenv, gaps


def lights():
    sun, on = sunlight(6.0, 1.0), heavens(.62)

    def switch(lit):
        sun.data.energy = 6.0 if lit else 0
        on.default_value = 1 if lit else 0
    return switch


def hidden(f):
    n, c = f.normal, f.calc_center_median()
    return n.z < -.9 or c.z < FLOOR - .15 or c.z > 5.4 or (n.y > .9 and c.y > 5)


# ---- desert ---------------------------------------------------------------

def value_noise(x, y, seed=0):
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)

    def h(i, j):
        n = (i * 374761393 + j * 668265263 + seed * 1274126177) & 0xffffffff
        n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
        return ((n ^ (n >> 16)) & 0xffff) / 65535.0
    return ((h(xi, yi) * (1 - fx) + h(xi + 1, yi) * fx) * (1 - fy) + (h(xi, yi + 1) * (1 - fx) + h(xi + 1, yi + 1) * fx) * fy)


def fbm(x, y, octaves=4, seed=0):
    return sum(value_noise(x * 2 ** k, y * 2 ** k, seed + k) * .5 ** (k + 1) for k in range(octaves)) / (1 - .5 ** octaves)


def dunes(x, y, length, turn, wander, seed, crest=.7):
    """Rows of dunes 0..1 high: a long windward slope up to a sharp crest, then a steep drop."""
    a = R(turn)
    w = (fbm(x / (length * 2.6), y / (length * 2.6), 3, seed) - .5) * wander
    f = ((x * cos(a) + y * sin(a)) / length + w) % 1.0
    up, down = np.clip(f / crest, 0, 1), np.clip((1 - f) / (1 - crest), 0, 1)
    rise = up * up * (3 - 2 * up) * .35 + up ** 1.5 * .65
    fall = down ** 1.15
    size = np.clip(fbm(x / (length * 1.7), y / (length * 1.7), 3, seed + 9) * 2.1 - .45, 0, 1)
    return np.minimum(rise, fall) * size


def ease(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def terrain(x, y):
    """Height of the ground, and how much of it is bare rock."""
    d, az = np.hypot(x, y), np.degrees(np.arctan2(x, y))
    big = dunes(x, y, 950, 28, 1.5, 3) * 185
    mid = dunes(x, y, 330, 12, 1.4, 17, .72) * 56
    small = dunes(x, y, 88, 40, 1.2, 31, .75) * 8 * np.clip(1.6 - d / 1800, 0, 1) * ease(.9, .3, big / 185)
    swell = (fbm(x / 3800, y / 3800, 3, 5) - .5) * 150
    sand = swell + big + mid * (1 - .35 * np.clip(big / 120, 0, 1)) + small
    # Mesas at the edges of the view: flat tops, stepped cliffs, crumbling sides.
    where = np.maximum(ease(-19, -30, az), ease(26, 35, az)) * ease(2300, 3300, d) * (1 - ease(6500, 9000, d))
    n = fbm(x / 1500, y / 1500, 5, 51) + (fbm(x / 170, y / 170, 4, 61) - .5) * .1 + where * .16 - .1
    steps = ease(.50, .525, n) * 150 + ease(.56, .58, n) * 120 + ease(.63, .645, n) * 90
    crumble = (fbm(x / 45, y / 45, 3, 71) - .5) * 34 * ease(.5, .53, n)
    rock = (steps + crumble) * where
    return GROUND + np.maximum(sand, rock + swell * .4), ease(0, 14, rock + swell * .4 - sand)


def air(g, d):
    """Colour of the dusty air in direction d. Shared by the sky and everything far away."""
    up = g.split(d)[2]
    c = g.ramp(g.node('MapRange', i={0: up, 1: -.12, 2: .42}), (0, '#c98d5e'), (.2, '#eec08a'), (.34, '#e0a06a'), (.55, '#a96f55'), (1, '#5d4549'))
    near = g.math('MAXIMUM', g.dot(d, tuple(heading(*SUN))), 0.0)
    for power, amount, col in ((5, .16, '#ffb066'), (40, .3, '#ffc98a'), (420, .5, '#ffe6bd')):
        c = g.mix(g.mul(g.pow(near, power), amount), c, srgb(col), 'ADD')
    return c


def disc(g, d, az, el, radius, soft):
    """1 inside a disc on the sky, 0 outside."""
    a = g.math('ARCCOSINE', g.math('MINIMUM', g.dot(d, tuple(heading(az, el))), 1.0))
    return g.sub(1.0, g.step(R(radius - soft), R(radius + soft), a))


def heavens(fill=.5):
    w = bpy.context.scene.world
    w.use_nodes = True
    g = Nodes(w.node_tree)
    d = g.node('TexCoord', None).outputs['Generated']
    c = air(g, d)
    # Two moons, pale through the dust and lit from the sun's side.
    for az, el, r in ((15.5, 8.4, 1.25), (20.6, 9.9, .62)):
        lit = g.sub(1.0, disc(g, d, az + r * .52, el + r * .1, r * .98, r * .3))
        c = g.mix(g.mul(g.mul(disc(g, d, az, el, r, .04), g.add(g.mul(lit, .85), .07)), .5), c, srgb('#ffeccd'))
    # Thin streaks of high dust.
    x, y, z = g.split(d)
    streak = g.noise(g.join(g.mul(g.math('ARCTAN2', x, y), 3.0), 0.0, g.mul(z, 34.0)), 1.6, 5.0, .6)
    c = g.mix(g.mul(g.step(.45, .8, streak), .22), c, srgb('#ffdcaa'))
    c = g.mix(disc(g, d, *SUN, 2.1, .1), c, (1.0, .93, .78, 1))
    # Dimmer as a light source than it looks, for deeper shadows.
    seen = g.node('LightPath', None).outputs['Is Camera Ray']
    on = g.node('Value', None)
    on.outputs[0].default_value = 1
    g.put(g.node('Background', i={0: c, 1: g.mul(g.add(g.mul(seen, 1 - fill), fill), on.outputs[0])}), g.node('OutputWorld', None).inputs[0])
    return on.outputs[0]


def dusty(name, base, reach=3600, power=1.0, rough=.95):
    """A lit surface that fades into the air with distance, sooner in the hollows."""
    m, g = material(name)
    cam = g.node('CameraData', None).outputs['View Distance']
    geo = g.node('NewGeometry', None)
    z = g.split(geo.outputs['Position'])[2]
    low = g.math('EXPONENT', g.mul(g.sub(z, GROUND + 40), -1 / 70))
    fog = g.sub(1.0, g.math('EXPONENT', g.mul(g.mul(cam, -1 / reach), g.add(.75, g.mul(low, .5)))))
    d = g.scale(geo.outputs['Incoming'], -1.0)
    x, y, _ = g.split(d)
    bsdf = g.node('BsdfPrincipled', i={'Base Color': base(g, geo) if callable(base) else srgb(base), 'Roughness': rough, 'Specular IOR Level': .15})
    g.surface(g.blend(fog, bsdf, g.emit(air(g, g.node('VectorMath', operation='NORMALIZE', i={0: g.join(x, y, .035)})), power)))
    return m


def ground_color(g, geo):
    p = geo.outputs['Position']
    sand = g.mix(g.noise(p, .012, 4.0), srgb('#b06a34'), srgb('#d8965a'))
    x, y, z = g.split(p)
    strata = g.noise(g.join(g.mul(x, .002), g.mul(y, .002), g.mul(z, .06)), 1.0, 5.0, .7)
    return g.mix(g.node('Attribute', 'Fac', attribute_name='rock'), sand, g.mix(strata, srgb('#4d2a1c'), srgb('#a5683f')))


def fortress(az, dist):
    """A stepped palace of leaning walls, half as old as the rock it stands on."""
    stone, dark = dusty('stone', '#8a5536', 5200), dusty('recess', '#2a160d', 5200)
    lamp, g = material('window')
    g.surface(g.emit(srgb('#ffb45e'), 1.3))
    turn = -R(az) + R(24)
    c, s = cos(turn), sin(turn)
    o = heading(az, 0) * dist
    at = lambda x, y: (o.x + x * c - y * s, o.y + x * s + y * c)
    rnd = random.Random(4)
    foot = GROUND - 40
    # x, y, width, depth, roof, lean, tall recesses
    for x, y, w, d, top, lean, slots in (
            (0, 0, 700, 330, -28, 60, 0), (-20, 40, 460, 240, 58, 40, 7), (-64, 60, 250, 180, 132, 26, 0), (-88, 70, 104, 110, 206, 13, 3),
            (208, 60, 150, 170, 96, 24, 0), (224, 66, 52, 70, 176, 7, 0), (-300, 30, 120, 190, 8, 22, 3), (372, 0, 130, 190, -30, 22, 0)):
        block(*at(x, y), w, d, foot, top, lean, stone, turn)
        block(*at(x, y), w - 2 * lean - 14, d - 2 * lean - 14, top, top + 6, 2, stone, turn)
        face = lambda z: y - d / 2 + lean * (z - foot) / (top - foot)
        half = lambda z: w / 2 - lean * (z - foot) / (top - foot)
        for k in range(slots):
            z0, z1 = max(-34, foot + 60), top - 16
            block(*at(x + (k - (slots - 1) / 2) * (2 * half(z1) - 30) / slots, face(z1) + 4), 13, 12, z0, z1, 0, dark, turn)
        for row in range(3 if top > 0 else 1):  # small lights give the scale away
            z = top - 13 - row * 17
            for k in range(int(half(z) / 7)):
                px = (k * 14 + 7) - half(z) + 4
                if rnd.random() < .2 and not (slots and row): block(*at(x + px, face(z)), 2.6, 3, z - 2.2, z + 2.2, 0, lamp, turn)


def sunlight(power, size):
    l = bpy.data.lights.new('sun', 'SUN')
    l.energy, l.angle, l.color = power, R(size), (1, .72, .44)
    o = bpy.data.objects.new('sun', l)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = (-heading(*SUNLIGHT)).to_track_quat('-Z', 'Y').to_euler()
    return o


def sky():
    """The desert at the edge of evening."""
    reset(24 if FAST else 128)
    heavens()
    sunlight(6.5, .8)
    fortress(20.5, 1750)

    # Ground: a fan of points, denser close by.
    na, nr = (900, 700) if FAST else (2400, 1700)
    az = np.radians(np.linspace(-86, 86, na))
    r = 70 * (15000 / 70) ** np.linspace(0, 1, nr)
    A, D = np.meshgrid(az, r)
    X, Y = np.sin(A) * D, np.cos(A) * D
    me = bpy.data.meshes.new('ground')
    Z, bare = terrain(X, Y)
    vs = np.stack([X, Y, Z], -1).reshape(-1, 3).astype(np.float32)
    i, j = np.meshgrid(np.arange(na - 1), np.arange(nr - 1))
    q = (j * na + i).ravel()
    fs = np.stack([q, q + 1, q + na + 1, q + na], -1).astype(np.int32)
    me.vertices.add(len(vs))
    me.vertices.foreach_set('co', vs.ravel())
    me.loops.add(fs.size)
    me.loops.foreach_set('vertex_index', fs.ravel())
    me.polygons.add(len(fs))
    me.polygons.foreach_set('loop_start', np.arange(0, fs.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.shade_smooth()
    me.attributes.new('rock', 'FLOAT', 'POINT').data.foreach_set('value', bare.ravel().astype(np.float32))
    me.materials.append(dusty('ground', ground_color))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new('ground', me))


# ---- things that move in the distance -------------------------------------

def extras():
    """The great worm that rises during a revolution, cut out on its own."""
    reset(24 if FAST else 96, True)
    w = bpy.context.scene.world
    w.use_nodes = True
    g = Nodes(w.node_tree)
    g.put(g.node('Background', i={0: srgb('#c9835a'), 1: .28}), g.node('OutputWorld', None).inputs[0])
    sunlight(7, 2)
    # Light bounced off the dunes in front picks out the rings.
    o = sunlight(2.6, 12)
    o.rotation_euler = Vector((.75, .62, -.5)).to_track_quat('-Z', 'Y').to_euler()

    def hide(name, a, b, fog=.14):
        m, g = material(name)
        geo = g.node('NewGeometry', None)
        p = geo.outputs['Position']
        wear = g.noise(p, 1.5, 7.0, .68)
        z = g.split(p)[2]
        dust = g.sub(1.0, g.step(-1.5, 5.0, z))  # sand hangs thickest near the ground
        lit = g.node('BsdfPrincipled', i={'Base Color': g.mix(wear, srgb(a), srgb(b)), 'Emission Color': srgb(b), 'Emission Strength': .1, 'Roughness': .7, 'Normal': g.node('Bump', i={'Strength': .8, 'Distance': .12, 'Height': wear})})
        g.surface(g.blend(g.add(g.mul(dust, .5), fog), lit, g.emit(srgb('#eab07c'))))
        return m
    skin, gum, bone, throat = hide('skin', '#3a2216', '#b07c4e'), hide('gum', '#45170f', '#93432e', .08), hide('bone', '#cdb083', '#fff3d6', .05), hide('throat', '#070202', '#200a05', .02)

    P = [Vector(q) for q in ((-1.5, 0, -3.5), (-3.4, 1.0, 9.5), (-.6, 1.0, 14.2), (3.6, -4.2, 10.4))]
    path = lambda t: (1 - t) ** 3 * P[0] + 3 * (1 - t) ** 2 * t * P[1] + 3 * (1 - t) * t * t * P[2] + t ** 3 * P[3]
    nu, nv, segments = 140, 560, 17
    vs = []
    side = Vector((0, 1, 0))
    for j in range(nv + 1):
        t = j / nv
        c, d = path(t), (path(min(1, t + .002)) - path(max(0, t - .002))).normalized()
        a = d.cross(side).normalized()
        b = d.cross(a).normalized()
        f = (t * segments) % 1
        plate = .88 + .13 * min(1, f / .1) ** .5 * (1 - .6 * f)  # each ring overlaps the next
        r = 2.35 * plate * (1 - .12 * t) * (1 + .16 * max(0, (t - .92) / .08))
        for i in range(nu):
            u = 2 * pi * i / nu
            k = r * (1 + .02 * sin(u * 17 + int(t * segments) * 1.3) + .012 * sin(u * 41) + .02 * f * sin(u * 9 + int(t * segments) * 2.1))
            vs.append(c + (a * cos(u) + b * sin(u)) * k)
    fs = [(j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i) for j in range(nv) for i in range(nu)]
    mesh('body', vs, fs, skin, True)

    # The mouth: a heavy lip, and rings of needles around a dark throat.
    end, d = path(1), (path(1) - path(.996)).normalized()
    M = Matrix.Translation(end) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    o = lathe('lip', [(2.2, -.5), (2.55, 0), (2.48, .3), (2.16, .4), (1.95, .16), (1.85, -.4)], 80, gum, True)
    o.matrix_world = M
    o = lathe('throat', [(2.05, .05), (1.7, -1.7), (1.1, -3.4), (.001, -3.8)], 48, throat, True)
    o.matrix_world = M
    rnd = random.Random(3)
    for n, r, z, long in ((60, 2.1, .26, 1.0), (52, 1.9, -.2, 1.02), (42, 1.7, -.8, .9), (34, 1.42, -1.5, .75)):
        for i in range(n):
            a = 2 * pi * (i + rnd.random() * .4) / n
            L = long * rnd.uniform(.75, 1.1)
            q = [Vector((cos(a) * rr, sin(a) * rr, zz)) for rr, zz in ((r, z), (r - L * .5, z + L * .34), (r - L, z + L * .3))]
            tube('tooth', [M @ v for v in q], [.085, .06, .006], bone, 6)

    c = camera((.6, -46, 6.4), (.6, 0, 5.6), ortho=17.6)
    c.data.clip_end = 200
    render(os.path.join(CACHE, 'x_worm.png'), 900, 1100)


def props():
    """A flyer with beating wings, like a great dragonfly. The client moves it."""
    parts = [lathe('flyer', [(.001, -1.0), (.16, -.86), (.27, -.5), (.3, -.1), (.2, .35), (.09, .9), (.05, 1.7), (.001, 1.75)], 10, None)]
    parts[0].rotation_euler = (R(90), 0, 0)
    for s in (-1, 1):
        for k in range(4):  # blades sweep from forward to backward
            a = R(-24 + k * 17)
            tip, w = Vector((s * 3.1 * cos(a), -3.1 * sin(a), .14)), Vector((s * sin(a), cos(a), 0)) * .11
            root = Vector((s * .16, .3 - k * .16, .2))
            parts.append(mesh('wing', [root - w * .4, root + w * .4, root.lerp(tip, .6) + w * 1.25, tip, root.lerp(tip, .6) - w * .9], [(0, 1, 2, 3, 4)]))
        parts.append(mesh('leg', [(s * .12, .3, -.2), (s * .16, .1, -.2), (s * .42, .1, -.72), (s * .4, .2, -.72)], [(0, 1, 2, 3)]))
    parts.append(mesh('fin', [(0, -1.35, .02), (0, -1.75, .02), (0, -1.95, .5), (0, -1.7, .5)], [(0, 1, 2, 3)]))
    return [('flyer', parts)]
