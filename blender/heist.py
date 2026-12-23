"""Heist: masked thieves on a red night, drawn like a comic in black, white and red.

The table, floor and backdrop store codes instead of colours: which of the three inks
a surface has, times the light on it. The game turns that into ink and printed dots,
and can swap the inks in a revolution."""
from busts import *
from cardkit import *
from mathutils import Matrix
import numpy as np
import random

BLACK, RED, WHITE = '#0d0d10', '#d4101f', '#f6f2ea'
SUITS = [BLACK, RED, RED, BLACK]
JOKERS = [RED, BLACK]
GLOW = (26, 20)  # power of the table's and the surroundings' lamps in the bake
# Base colours of the figures. 'dyed' and 'glow' take the player's colour in the game;
# 'armor' and 'mask' are what the classic joker is made of.
PAINT = {'coat': '#15151b', 'white': '#f2eee6', 'red': '#c80f1e', 'skin': '#efdccb', 'hair': '#1d1d26', 'dark': '#08080a',
         'armor': '#c80f1e', 'mask': '#f2eee6', 'dyed': None, 'glow': None}


# ---- figures --------------------------------------------------------------

def inked(name, col):
    """Flat colour with one step of shade; the edge between them breaks up into dots."""
    m, g = material(name)
    n = g.node('NewGeometry', None).outputs['Normal']
    x, y, _ = g.split(g.node('TexCoord', None).outputs['Window'])
    a, b = g.mul(g.add(g.mul(x, .8), y), 190), g.mul(g.sub(g.mul(x, .8), y), 190)
    dots = g.mul(g.math('SINE', a), g.math('SINE', b))
    d = g.add(g.dot(n, (-.5, -.66, .56)), g.mul(dots, .2))
    lift = .34 if col in (PAINT['coat'], PAINT['hair'], PAINT['dark']) else 0
    shade, bright = mixed(col, '#08060a', .62), mixed(col, '#ffffff', lift)
    c = g.mix(g.math('GREATER_THAN', d, .02), srgb(shade), srgb(col))
    c = g.mix(g.math('GREATER_THAN', d, .74), c, srgb(bright))
    g.surface(g.emit(c))
    return m


def materials(col):
    own = '#f2eee6' if col == BLACK else col  # black trims would vanish on a black coat
    return {k: inked(k, c or own) for k, c in PAINT.items()} | {'glow': emission('glow', srgb('#ffffff' if col == BLACK else '#ff2a3a'))}


def portrait_light(col):
    world_color((0, 0, 0, 1), 0)


def coat(M, p, folds=5, seed=0.0, tie=True):
    """Long coat with sharp lapels over a white shirt."""
    f = robe(M['coat'], p, 1.62, .56, folds, seed)
    patch('shirt', lambda u, v: f((u - .5) * (1.05 - .9 * v), .03 + v * .34, 1.015), (0, 1), (0, 1), 10, 8, M['white'], parent=p)
    for s in (-1, 1):
        patch('lapel', lambda u, v: f(s * (.5 - .42 * v + u * (.42 - .28 * abs(v - .45) * 2) * (1 - .3 * v)), .03 + v * .38, 1.03), (0, 1), (0, 1), 6, 8, M['red'], .03, smooth=False, parent=p)
        patch('button', lambda u, v: f(s * .2 + (u - .5) * .09, .47 + v * .022, 1.012), (0, 1), (0, 1), 3, 2, M['glow'], .02, parent=p)
    if tie:
        patch('tie', lambda u, v: f((u - .5) * (.1 + .2 * min(1, v * 1.6)) * (1 if v < .86 else (1 - v) / .14), .035 + v * .3, 1.045), (0, 1), (0, 1), 4, 12, M['dyed'], .03, smooth=False, parent=p)
        ball('knot', (0, -.6, -1.24), .11, M['dyed'], 8, p, (1, .7, .9))
    for s in (-1, 1):  # collar points standing up around the jaw
        patch('collar', lambda u, v: (s * (.5 + .5 * u + .1 * v), -.52 + .85 * u - .1 * v, -1.35 + v * (.98 - .3 * u) - .12 * u), (0, 1), (0, 1), 6, 4, M['coat'], .06, smooth=False, parent=p)
        tube('piping', [(s * (.6 + .5 * t), -.62 + .85 * t, -.37 - .42 * t) for t in (0, .25, .5, .75, 1)], [.03] * 5, M['dyed'], 6, p)
    return f


def stare(M, p, z=.1, slant=.12):
    """Dark eye holes with a glint of the player's colour inside."""
    for s in (-1, 1):
        eye({**M, 'glow': M['dark']}, p, s, z=z, w=.31, h=.15, slant=slant, k=1.115)
        eye(M, p, s, z=z + .015, w=.24, h=.06, slant=slant, k=1.14)


def rascal(M, p):
    """Jack: a pickpocket with wild hair and a winged mask."""
    bare_head(M, p)
    coat(M, p, 5, .4)
    patch('scalp', on_head(1.05), (R(62), R(298)), (R(-38), R(62)), 22, 9, M['hair'], .05, parent=p)
    patch('crown', on_head(1.06), (0, 2 * pi), (R(48), R(90)), 28, 6, M['hair'], .05, parent=p)
    rnd = random.Random(5)
    for el, n, L in ((-14, 15, .5), (14, 16, .66), (38, 15, .8), (62, 10, .82), (84, 4, .8)):
        for i in range(n):
            az = (360 * i / n + rnd.uniform(-9, 9) + 180) % 360 - 180
            if el < 45 and abs(az) < (66 if el > 0 else 84): continue
            b = Vector(head(R(az), R(el), 1.0))
            out = b.normalized()
            sweep = Vector((rnd.uniform(-.2, .2) + .12, .1, .2 if el > 30 else -.2))
            L2 = L * rnd.uniform(.75, 1.25)
            tube('spike', [b * .9, b + out * L2 * .5 + sweep * .25, b + out * L2 + sweep], [.27, .18, .012], M['hair'], 6, p)
    for az, reach in ((-56, 62), (-38, 74), (-20, 58), (-3, 72), (15, 56), (33, 70), (52, 60)):  # fringe
        tube('fringe', [head(R(az - 6), R(66), 1.05), head(R(az), R(46), 1.24), head(R(az + 9), R(66 - reach * .78), 1.22)], [.22, .17, .012], M['hair'], 6, p)

    def mask(u, v):  # u -1..1 across, v 0 bottom .. 1 top
        w = abs(u)
        lo = -9 + 7 * w + 7 * math.exp(-(u / .13) ** 2)
        hi = 20 + 16 * w ** 2.2 - 5 * math.exp(-(u / .2) ** 2)
        x, y, z = head(u * R(70), R(lo + (hi - lo) * v), 1.085)
        flare = max(0, w - .72) / .28
        return (x * (1 + .32 * flare ** 1.6), y, z + .3 * flare ** 1.6 * v)
    patch('mask', mask, (-1, 1), (0, 1), 34, 6, M['white'], .03, smooth=False, parent=p)
    stare(M, p)
    tube('smirk', [head(R(-14), R(-36), 1.03), head(R(2), R(-39), 1.05), head(R(18), R(-34), 1.03), head(R(25), R(-28), 1.01)], [.01, .026, .022, .006], M['dark'], 6, p)
    ball('stud', head(R(92), R(-14), 1.1), .07, M['glow'], 8, p)


def cat(M, p):
    """Queen: a burglar with a cat's mask and a fur collar."""
    bare_head(M, p, .42)
    coat(M, p, 7, 1.6, tie=False)

    def hair(u, v):
        el = pi / 2 - v * R(152)
        x, y, z = head(u, max(el, R(-8)), 1.16)
        if el < R(-8):
            d = (R(-8) - el) / R(54)
            x, y, z = x * (1 + .28 * d), y * (1 + .1 * d) + .1 * d, z - 1.25 * d - .3 * max(0, 1 - abs(abs(((u + pi) % (2 * pi)) - pi) - .9)) * d
        return (x, y, z)
    patch('hair', hair, (R(48), R(312)), (0, 1), 36, 16, M['hair'], .09, smooth=False, parent=p)
    patch('bangs', lambda u, v: head(u, pi / 2 - v * R(57 + 4 * sin(u * 14)), 1.17), (R(-49), R(49)), (0, 1), 18, 6, M['hair'], .09, smooth=False, parent=p)
    for a in (-54, 54, -68, 68):
        tube('streak', [Vector(hair(R(a), t / 10)) * 1.02 for t in range(2, 11)], [.05] * 9, M['dyed'], 6, p)
    for s in (-1, 1):  # ears
        o, t = Vector((s * .52, .08, .98)), Vector((s * .82, -.02, 1.92))
        q = [o + Vector((-.33, .0, .04)), o + Vector((.33, .0, -.12 * s)), o + Vector((0, .26, 0))]
        mesh('ear', q + [t], [(0, 1, 3), (1, 2, 3), (2, 0, 3)], M['hair'], parent=p)
        c = (q[0] + q[1] + t) / 3
        mesh('earin', [c + (v - c) * .62 + Vector((0, -.05, 0)) for v in (q[0], q[1], t)], [(0, 1, 2)], M['dyed'], parent=p)

    def mask(u, v):
        w = abs(u)
        lo = -14 + 16 * w ** 1.5 - 6 * math.exp(-(u / .16) ** 2)
        hi = 24 + 9 * w ** 2
        x, y, z = head(u * R(66), R(lo + (hi - lo) * v), 1.09)
        flare = max(0, w - .75) / .25
        return (x * (1 + .2 * flare ** 1.5), y, z + .24 * flare ** 1.5 * v)
    patch('mask', mask, (-1, 1), (0, 1), 34, 6, M['red'], .03, smooth=False, parent=p)
    edge = [mask(-1 + 2 * t / 30, 1) for t in range(31)]
    tube('trim', [Vector(q) * 1.02 for q in edge], [.03] * 31, M['white'], 6, p)
    stare(M, p, .08, .16)
    ball('nose', head(0, R(-15), 1.21, .42), .07, M['dark'], 8, p, (1.2, .8, .7))
    for s in (-1, 1):
        for k in range(3):
            q = Vector(head(s * R(24), R(-17 - k * 6), 1.09, .42))
            tube('whisker', [q, q + Vector((s * .75, -.06, .16 - k * .16))], [.018, .004], M['white'], 5, p)
    patch('lips', lambda u, v: head((u - .5) * .4, -.64 + v * .07 * (1 - (2 * u - 1) ** 2) ** .5, 1.045), (0, 1), (-1, 1), 8, 2, M['red'], .03, parent=p)
    lathe('choker', [(.42, -1.12), (.47, -1.1), (.47, -.98), (.42, -.96)], 24, M['dyed'], parent=p)
    ball('bell', (0, -.52, -1.14), .12, M['glow'], 12, p)
    rnd = random.Random(2)
    for ring, (r, z, L) in enumerate(((.78, -1.42, .46), (.98, -1.62, .5))):  # fur
        n = 26
        for i in range(n):
            a = 2 * pi * (i + ring * .5) / n
            c = Vector((sin(a), -cos(a) * .72, 0))
            o = c * r + Vector((0, 0, z))
            k = L * rnd.uniform(.8, 1.25)
            tube('fur', [o * .96, o + c * k * .55 + Vector((0, 0, .1)), o + c * k + Vector((rnd.uniform(-.08, .08), 0, -.14))], [.17, .12, .01], M['white'], 5, p)


def ringmaster(M, p):
    """King: the one with the plan, in a top hat and half a mask."""
    bare_head(M, p, .12)
    coat(M, p, 6, 2.4, tie=False)
    patch('hair', on_head(1.05, .12), (R(66), R(294)), (R(-36), R(60)), 22, 9, M['hair'], .05, parent=p)
    patch('mask', lambda u, v: head(u, v, 1.08, .12), (R(3), R(84)), (R(-50), R(46)), 16, 14, M['white'], .03, smooth=False, parent=p)
    stare(M, p, .08, .07)
    o = lathe('monocle', [(.27, -.03), (.32, -.03), (.32, .03), (.27, .03)], 24, M['dyed'], parent=p)
    q = Vector(head(R(-25), R(6), 1.2, .12))
    o.matrix_local = Matrix.Translation(q) @ q.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    tube('chain', [q + Vector((-.3, .05, -.1)), q + Vector((-.42, .1, -.6)), q + Vector((-.3, .1, -1.15))], [.016] * 3, M['dyed'], 5, p)
    for s in (-1, 1):
        curl = [head(s * .04, -.4, 1.13, .12), head(s * .3, -.42, 1.17, .12), head(s * .62, -.3, 1.2, .12)]
        e = Vector(curl[-1])
        curl += [e + Vector((s * .16 * sin(t) + s * .04, 0, .14 - .14 * cos(t))) for t in (.8, 1.7, 2.6, 3.5)]
        tube('moustache', curl, [.05, .095, .075, .055, .04, .03, .012], M['hair'], 8, p)
        mesh('bow', [(s * .05, -.72, -1.27), (s * .42, -.8, -1.08), (s * .46, -.8, -1.5), (s * .2, -.9, -1.28)], [(0, 1, 3), (1, 2, 3), (2, 0, 3)], M['dyed'], parent=p)
        patch('cape', lambda u, v: (s * (.75 + .85 * u + .2 * v), .1 + .4 * u, -1.75 + v * (1.95 - .75 * u)), (0, 1), (0, 1), 6, 5, M['red'], .06, smooth=False, parent=p)
    ball('knot', (0, -.8, -1.28), .1, M['dyed'], 8, p)
    tube('goatee', [head(0, -.78, 1.05, .12), head(0, -.98, 1.18, .12), (0, -.95, -1.42)], [.1, .11, .01], M['hair'], 7, p)
    # The hat sits at an angle, with a card in its band.
    T = Matrix.Translation((.05, .02, .52)) @ Matrix.Rotation(R(-11), 4, 'Y') @ Matrix.Rotation(R(-7), 4, 'X')
    for name, prof, m in (('brim', [(.9, .02), (1.5, .1), (1.56, .16), (1.5, .17), (.9, .1)], 'coat'), ('crown', [(.93, .05), (.95, .4), (1.12, 1.62), (1.1, 1.68), (.001, 1.7)], 'coat'),
                          ('band', [(.96, .1), (.985, .1), (1.02, .46), (.98, .46)], 'dyed')):
        lathe(name, prof, 36, M[m], parent=p).matrix_local = T
    for m, k, z in (('white', 1, 0), ('red', .45, -.012)):
        w, h = .27 * k, .38 * k
        shape = [(-w, -h), (w, -h), (w, h), (-w, h)] if k == 1 else [(0, -h), (w, 0), (0, h), (-w, 0)]
        o = mesh('ticket', [(x, z, y) for x, y in shape], [(0, 1, 2, 3)], M[m], parent=p)
        o.matrix_local = T @ Matrix.Translation((-.55, -.96, .62)) @ Matrix.Rotation(R(-32), 4, 'Z') @ Matrix.Rotation(R(16), 4, 'Y')


def trickster(M, p):
    """Joker: the classic jester, in red with a striped gown."""
    joker(M, p)
    f = cloth(1.5, .7, 7, 1.0, top=-1.32)
    for i in range(14):
        patch('gore', f, (2 * pi * i / 14, 2 * pi * (i + 1) / 14), (0, 1), 7, 14, M['white' if i % 2 else 'coat'], parent=p)


FIGURES = {'jack': rascal, 'queen': cat, 'king': ringmaster, 'joker': trickster}


# ---- cards ----------------------------------------------------------------

def rays(x, y, w, h, n, turn, z, *inks):
    """A sunburst filling a rectangle, in alternating inks."""
    edge = lambda a: min(w / max(1e-6, abs(cos(a))), h / max(1e-6, abs(sin(a))))
    corners = [math.atan2(sy * h, sx * w) for sx in (-1, 1) for sy in (-1, 1)]
    for i in range(n):
        a0, a1 = turn + 2 * pi * i / n, turn + 2 * pi * (i + 1) / n
        inside = sorted(a0 + (c - a0) % (2 * pi) for c in corners if (c - a0) % (2 * pi) < a1 - a0)
        poly([(0, 0)] + [(cos(a) * edge(a), sin(a) * edge(a)) for a in [a0, *inside, a1]], x, y, z, inks[i % len(inks)])


def dots(x, y, w, h, step, size, z, m):
    """Printed dots over a rectangle; size(u, v) is 0..1 across it."""
    vs, fs = [], []
    for j in range(int(-2 * h / step) - 1, int(2 * h / step) + 2):
        for i in range(int(-w / step) - 1, int(w / step) + 2):
            px, py = (i + j % 2 * .5) * step, j * step * .5
            if abs(px) > w or abs(py) > h: continue
            r = step * .5 * max(0, min(1, size(px / w, py / h)))
            if r < step * .06: continue
            b = len(vs)
            vs += [(x + max(-w, min(w, px + r * cos(pi * k / 6))), y + max(-h, min(h, py + r * sin(pi * k / 6))), z) for k in range(12)]
            fs.append(tuple(range(b, b + 12)))
    mesh('dots', vs, fs, m)


def star(n, r0, r1, turn=pi / 2):
    return [((r1 if k % 2 == 0 else r0) * cos(turn + pi * k / n), (r1 if k % 2 == 0 else r0) * sin(turn + pi * k / n)) for k in range(2 * n)]


def spikes(n, r0, r1, seed, wild=.6):
    """Points of a jagged burst, no two spikes alike."""
    rnd, out = random.Random(seed), []
    for i in range(n):
        for r, a in ((r1 - (r1 - r0) * wild * rnd.random(), i + rnd.uniform(-.16, .16)), (r0 + (r1 - r0) * .15 * rnd.random(), i + .5 + rnd.uniform(-.1, .1))):
            out.append((r * cos(2 * pi * a / n), r * sin(2 * pi * a / n)))
    return out


def card(n, x, y):
    F, black, red, white = font('anton', 400), mat(BLACK), mat(RED), mat(WHITE)
    if n == 54:  # the back: a mask on a burst
        poly(rrect(.5, .7, .0), x, y, .001, black)
        rays(x, y, .44, .64, 28, .06, .004, mat('#8e0a15'), red)
        dots(x, y, .44, .64, .05, lambda u, v: math.hypot(u, v) * 1.05 - .35, .006, black)
        for r0, r1, m, z in ((.3, .43, black, .01), (.275, .385, white, .011), (.255, .34, black, .012)):
            poly(spikes(17, r0, r1, 3), x, y, z, m)
        for f in (1, -1):
            half = [(0, -.035), (.05, -.085), (.12, -.095), (.19, -.045), (.255, .075), (.16, .045), (.07, .05), (0, .025)]
            poly([(a * f, b) for a, b in half], x, y, .014, white)
            poly([(a * f, b) for a, b in ((.045, -.03), (.1, -.052), (.155, -.01), (.165, .022), (.1, .012))], x, y, .016, red)
        ring(rrect(.44, .64, .0), rrect(.425, .625, .0), x, y, .018, white)
        return
    joker = n >= 52
    rank = '' if joker else RANKS[n // 4]
    dark = joker and n == 53 or not joker and SUITS[n % 4] == BLACK

    def frame(x, y, m):
        # Labels cut at an angle, like letters from a ransom note.
        q = [(-.5, .7), (-.235, .7), (-.275, .04), (-.5, .01)] if joker else [(-.5, .7), (-.195, .7), (-.245, .225), (-.5, .19)]
        for s in (1, -1):
            poly([(a * s, b * s) for a, b in q], x, y, .022, m)
            if not joker:
                poly([(a * s, b * s) for a, b in ((-.195, .7), (-.175, .7), (-.228, .21), (-.5, .172), (-.5, .19), (-.245, .225))], x, y, .022, mat(RED if dark else BLACK))
        if rank == 'A':
            poly(spikes(18, .3, .45, 9), x, y, .004, mat(RED if dark else BLACK))
            poly(spikes(18, .27, .39, 9), x, y, .006, white)
        if rank == '8' or n == 0:
            poly([(-.235, -.645), (.17, -.63), (.2, -.525), (-.205, -.51)], x, y, .024, m)

    def behind(x, y, col):
        a, b, c = ('#17171d', '#2a2a33', RED) if joker and not dark else ('#efe9de', '#d5cec2', '#8d8780') if dark else (RED, '#a90d19', BLACK)
        rays(x, y, .5, .7, 26, .05, .003, mat(a), mat(b))
        dots(x, y, .5, .7, .062, lambda u, v: .5 - (v + 1) * .42 + abs(u) * .1, .006, mat(c))
    face(n, x, y, F, SUITS, JOKERS, frame, tag=WHITE, art=(.92, 1.15, .02, -.125), power=1.0, behind=behind, plate=None, index=.27, label=WHITE, small=.082)


# ---- rooftop and table ----------------------------------------------------

def ink(name, channel):
    """White, red or black, as a code in red, green or blue."""
    m, g = material(name)
    g.surface(g.node('BsdfDiffuse', i={'Color': tuple(float(k == channel) for k in range(3)) + (1,)}))
    return m


def cut(outline, z0, z1, m, name='cut'):
    """A shape cut from thick card, lying flat."""
    vs, fs = [], []
    slab(vs, fs, outline, 0, z0, z1, .012)
    return mesh(name, vs, fs, m)


def band(outline, w, z, m):
    """A line of light along an outline around the origin."""
    k = [1 + w / math.hypot(*p) for p in outline]
    n = len(outline)
    vs = [(a, b, z) for a, b in outline] + [(a * s, b * s, z) for (a, b), s in zip(outline, k)]
    return mesh('band', vs, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m)


def moved(outline, x, y):
    return [(a + x, b + y) for a, b in outline]


def stage():
    rnd = random.Random(8)
    paper, blood, night = ink('paper', 0), ink('blood', 1), ink('night', 2)
    N = emission('glow', (1, 1, 1, 1), 1)
    top, env, ntable, nenv = [], [], [], []
    polar = lambda r, a: (r * cos(a), r * sin(a))

    # Table: a sunburst cut from black and red card, on a white one that outlines it.
    n = 26
    tips = [rnd.uniform(5.55, 5.98) for _ in range(n)]
    lean = [rnd.uniform(-.2, .2) for _ in range(n)]
    at = lambda i: 2 * pi * i / n
    # Lowest first: what comes later wins where they share a spot on the texture.
    under = [p for i in range(n) for p in (polar(5.42, at(i)), polar(tips[i] + .34, at(i + .5 + lean[i])))]
    top.append(cut(under, -.34, -.17, paper))
    for i in range(n):
        shape = [polar(1.02, at(i)), polar(5.2, at(i)), polar(tips[i], at(i + .5 + lean[i])), polar(5.2, at(i + 1)), polar(1.02, at(i + 1))]
        vs, fs = [], []
        slab(vs, fs, shape, .026, -.16, 0, .014)
        top.append(mesh('ray', vs, fs, blood if i % 2 else night))
    gaps = lathe('gaps', [(5.0, -.13), (.001, -.13)], 96, N)
    top.append(cut(spikes(15, .78, 1.12, 4), -.1, .004, paper))
    top.append(cut(spikes(15, .66, .94, 4), 0, .012, night))
    top.append(cut([(a * .62, b * .62) for a, b in star(5, .42, 1)], .012, .018, blood))
    ntable.append(band([p for i in range(n) for p in (polar(4.32, at(i)), polar(4.32 + (tips[i] - 5.2) * .75, at(i + .5 + lean[i])))], .075, .012, N))
    env.append(lathe('foot', [(2.6, FLOOR), (2.45, FLOOR + .35), (1.15, -2.55), (1.0, -1.7), (2.2, -.75), (5.1, -.36)], 9, night))
    ntable.append(band(spikes(18, 2.7, 3.15, 6), .07, FLOOR + .02, N))

    # Rooftop: a burst too. The game paints the chequers.
    edge = spikes(38, 10.5, 11.9, 12)
    env.append(cut(edge, FLOOR - .3, FLOOR, paper, 'roof'))
    nenv.append(band([(a * .985, b * .985) for a, b in edge], .09, FLOOR + .015, N))
    for a, b in edge[::2]:  # a crown of shards, low where the city shows
        r, ang = math.hypot(a, b), math.atan2(a, b)
        if abs(ang) > 1.75: continue
        tall = .5 + 2.7 * min(1, abs(ang) / 1.15) ** 2 + rnd.uniform(-.3, .5)
        c, t = Vector((a, b, 0)) / r, Vector((b, -a, 0)) / r
        foot, tip = c * (r - .55), c * (r + tall * .3) + t * rnd.uniform(-.4, .4) + Vector((0, 0, FLOOR + tall))
        for k, w, m in ((0, .5, night), (.09, .64, paper)):
            q = [foot - t * w + c * k + Vector((0, 0, FLOOR - .1)), foot + t * w + c * k + Vector((0, 0, FLOOR - .1)), tip + c * k + Vector((0, 0, k * 2.4)), foot + c * (.3 + k) + Vector((0, 0, FLOOR - .1))]
            env.append(mesh('shard', q, [(1, 0, 2), (0, 3, 2), (3, 1, 2)], m))
    for i, (x, y) in enumerate(((-7.6, 0), (7.6, 0), (0, 7.6))):  # where the players stand
        env.append(cut(moved(spikes(15, 2.02, 2.5, 20 + i), x, y), FLOOR, FLOOR + .3, paper))
        env.append(cut(moved(spikes(15, 1.7, 2.12, 20 + i), x, y), FLOOR + .3, FLOOR + 1.27, night))
        o = band(spikes(15, 1.82, 2.24, 20 + i), .06, FLOOR + .32, N)
        o.location = (x, y, 0)
        nenv.append(o)
    return top, env, ntable, nenv, gaps


def lights():
    """The moon behind the players throws hard shadows towards us."""
    w = bpy.context.scene.world
    w.use_nodes = True
    g = Nodes(w.node_tree)
    on = g.node('Value', None)
    g.put(g.node('Background', i={0: (1, 1, 1, 1), 1: on.outputs[0]}), g.node('OutputWorld', None).inputs[0])
    l = bpy.data.lights.new('moon', 'SUN')
    l.angle = R(1.5)
    o = bpy.data.objects.new('moon', l)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = Vector((.42, -.62, -.72)).to_track_quat('-Z', 'Y').to_euler()

    def switch(lit):
        l.energy = 3.0 if lit else 0
        on.outputs[0].default_value = .3 if lit else 0
    return switch


def hidden(f):
    n, c = f.normal, f.calc_center_median()
    return n.z < -.9 or c.z < FLOOR - .1 or (n.y > .5 and c.y > 5)


# ---- city -----------------------------------------------------------------

FAR, MID, NEAR = '#800000', '#bc0000', '#ff0000'  # how near a shape is: more ink
LIT = '#00ff00'


def skyline(z, m, step, low, high, seed, windows=0.0, clear=()):
    """A row of crooked towers, higher away from the middle. clear lists (where, how wide,
    how high at most) for the gaps that keep the moon and the museum in view."""
    rnd, x, lamp = random.Random(seed), -86.0, mat(LIT)
    while x < 86:
        w = step * rnd.uniform(.6, 1.3)
        mid = x + w / 2
        h = low + (high - low) * (rnd.random() ** 1.3 * .62 + .38 * min(1, abs(mid) / 46))
        kept = min([most for cx, half, most in clear if abs(mid - cx) < half] or [99])
        kind = rnd.random() if h < kept else 1
        h = min(h, kept + rnd.uniform(-.6, 0))
        tilt = mid / 46 * rnd.uniform(.05, .13) + rnd.uniform(-.02, .02)  # walls lean out, more so at the sides
        slope = rnd.uniform(-.13, .13) * w
        at = lambda u, up: (x + w * u + tilt * max(0, up + 12), up + slope * (u - .5))
        part = lambda u0, u1, y0, y1: poly([at(u0, y0), at(u1, y0), at(u1, y1), at(u0, y1)], 0, 0, z, m)
        part(-.03, 1.03, -56, h)
        if kind < .3:  # set back twice, with a mast
            a, b = rnd.uniform(.12, .22), w * rnd.uniform(.25, .5)
            part(a, 1 - a, h - .5, h + b)
            part(a * 2, 1 - a * 2, h, h + b * 1.7)
            part(.485, .515, h, h + b * 3.4)
        elif kind < .45:  # one steep slope
            poly([at(-.03, h - .5), at(1.03, h - .5), at(1.03, h + w * .55)], 0, 0, z, m)
        elif kind < .6:  # water tank on legs
            u, s = rnd.uniform(.3, .7), min(.9, w * .2)
            (bx, by) = at(u, h)
            poly([(bx - s, by + s * .7), (bx + s, by + s * .7), (bx + s, by + s * 2.4), (bx, by + s * 3.1), (bx - s, by + s * 2.4)], 0, 0, z, m)
            for q in (-.8, .8): line(bx + q * s, by - .3, bx + q * s, by + s, s * .18, m, z)
        elif kind < .8:  # aerials
            for u in (.2, .34):
                part(u, u + .02, h - .5, h + w * rnd.uniform(.3, .9))
        lit = windows * rnd.uniform(.3, 2.2)
        cols, tall = max(2, round(w / rnd.uniform(.8, 1.2))), rnd.choice((.62, .62, 1.0))
        for j in range(int((h + 34) / (tall + .62)) if windows else 0):
            up = h - 1.1 - j * (tall + .62)
            row = lit * rnd.choice((.4, 1, 1, 2))
            for i in range(cols):
                if rnd.random() < row:
                    u = (i + .3) / cols
                    poly([at(u, up - tall), at(u + .42 / cols, up - tall), at(u + .42 / cols, up), at(u, up)], 0, 0, z + .01, lamp)
        x += w * rnd.uniform(.9, 1.05)


def sky():
    """Flat shapes, one unit to a degree. Red is how near a thing is, green how white;
    the game adds the rays, the dots and the searchlights."""
    s = reset(24)
    s.cycles.use_denoising = False
    s.render.dither_intensity = 0  # noise would triple the size of the file
    world_color((0, 0, 0, 1), 0)
    camera((0, -17.5, 50), (0, -17.5, 0), ortho=160).rotation_euler = (0, 0, 0)

    # The moon knows something.
    mx, my, r = -14.2, 5.0, 4.7
    g_moon, g = material('moon')
    px, py, _ = g.split(g.node('NewGeometry', None).outputs['Position'])
    d = g.math('SQRT', g.add(g.pow(g.sub(px, mx - 1.3), 2), g.pow(g.sub(py, my + 1.2), 2)))
    g.surface(g.emit(g.join(0.0, g.sub(1.12, g.mul(g.step(r * .62, r * 1.36, d), .8)), 0.0)))
    poly([(r * cos(2 * pi * i / 160), r * sin(2 * pi * i / 160)) for i in range(160)], mx, my, 1, g_moon)
    face_ink = mat(NEAR)
    turn = lambda q, a=R(-9): [(u * cos(a) - v * sin(a), u * sin(a) + v * cos(a)) for u, v in q]
    grin = [(u, -1.75 - .55 * (1 - (u / 3.3) ** 2) - 0 + 1.15 * (abs(u) / 3.3) ** 2.2) for u in np.linspace(-3.35, 3.35, 25)]
    jaw = [(u, v - 1.35 * (1 - (abs(u) / 3.35) ** 2.4)) for u, v in reversed(grin)]
    poly(turn(grin + jaw[1:-1]), mx, my, 2, face_ink)
    for i in range(12):  # teeth, biting from both sides
        u0, u1 = -2.75 + i * .46, -2.75 + (i + 1) * .46
        f = lambda u: np.interp(u, [q[0] for q in grin], [q[1] for q in grin])
        b = lambda u: f(u) - 1.35 * (1 - (abs(u) / 3.35) ** 2.4)
        m = (u0 + u1) / 2
        poly(turn([(u0, f(u0) - .1), (m, f(m) - .1 - .72 * (f(m) - b(m))), (u1, f(u1) - .1)]), mx, my, 2.1, mat(LIT))
    poly(turn([(-2.9, 1.75), (-.75, .55), (-1.05, .12), (-1.9, .2), (-2.7, .85)]), mx, my, 2, face_ink)
    poly(turn([(2.9, 1.75), (.75, .55), (1.05, .12), (1.9, .2), (2.7, .85)]), mx, my, 2, face_ink)

    rnd = random.Random(21)
    for _ in range(46):  # stars
        a, e, k = rnd.uniform(-70, 70), rnd.uniform(4, 19), rnd.uniform(.12, .42) * rnd.choice((.6, .8, 1))
        if math.hypot(a - mx, e - my) > 6.5: poly(star(4, k * .26, k), a, e, 1, mat(LIT))

    skyline(4, mat(FAR), 3.6, -1, 9, 5, clear=((mx, 6.5, -.4), (21, 7, 4)))
    skyline(5, mat(MID), 4.6, -4, 6, 9, .05, clear=((mx, 7, -2.6), (21, 11, -1)))

    # Tonight's target: a palace of a museum.
    tx, base = 21, -5.0
    near, lamp = mat(NEAR), mat(LIT)
    shape = lambda q, z=6, m=near: poly(q, tx, base, z, m)
    rect = lambda x0, y0, x1, y1, z=6, m=near: shape([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z, m)
    rect(-9.2, -20, 9.2, 4.4)
    rect(-9.8, 4.4, 9.8, 5.1)
    shape([(-5.1, 5.1), (5.1, 5.1), (0, 7.7)])
    rect(-3.2, 5.1, 3.2, 8.6)
    shape([(3.3 * cos(pi * k / 24), 8.6 + 3.5 * sin(pi * k / 24)) for k in range(25)])
    rect(-.55, 11.8, .55, 13.0)
    rect(-.05, 12.9, .05, 15.6)
    shape([(.05, 15.5), (1.9, 15.0), (.05, 14.3)])
    for s in (-1, 1):
        rect(s * 8.4 - .9, 5.1, s * 8.4 + .9, 6.4)
        shape([(s * 8.4 - 1.1, 6.4), (s * 8.4 + 1.1, 6.4), (s * 8.4, 8.4)])
    for k in range(9):  # light between the columns
        c = -7.4 + k * 1.85
        rect(c - .42, .2, c + .42, 3.7, 6.1, lamp)
    for k in range(7):
        c = -2.4 + k * .8
        rect(c - .16, 6.0 + max(0, 2.0 - abs(c)) * .55, c + .16, 8.1, 6.1, lamp)
    poly(star(5, .26, .62), tx, base + 6.05, 6.2, lamp)
    skyline(7, near, 5.6, -9, 1.5, 14, .15, clear=((mx, 8, -6), (21, 13, -6.5), (0, 9, -6)))
    return True
