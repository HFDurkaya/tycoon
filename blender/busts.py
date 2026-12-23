"""Building blocks for the seated figures, and the four classic court characters."""
from common import *
from math import radians as R


def head(az, el, k=1.0, jaw=0.32):
    """Head surface. az 0 looks at the viewer (-Y); el is the elevation."""
    x, y, z = sin(az) * cos(el) * 0.8, -cos(az) * cos(el) * 0.95, sin(el) * 1.12
    if z < 0:
        x *= 1 + jaw * z
        y = y * (1 + 0.12 * z) + 0.1 * z * max(0, cos(az))
    return (x * k, y * k, z * k)


def on_head(k, jaw=0.32):
    return lambda u, v: head(u, v, k, jaw)


def bust(M, p, jaw=0.32, shoulders=1.75):
    patch('head', on_head(1, jaw), (0, 2 * pi), (-pi / 2, pi / 2), 28, 18, M['skin'], parent=p)
    # Nose ridge and brow catch the rim light and make the face read.
    mesh('nose', [(0, -1.0, 0.22), (-0.12, -0.9, -0.2), (0.12, -0.9, -0.2), (0, -1.17, -0.17)],
         [(0, 1, 3), (0, 3, 2), (1, 2, 3)], M['skin'], parent=p)
    lathe('neck', [(0.42, -1.6), (0.36, -1.1), (0.4, -0.7)], 20, M['armor'], True, parent=p)
    for z in (-1.38, -1.2):
        lathe('neckring', [(0.42, z), (0.44, z + 0.02), (0.42, z + 0.04)], 24, M['glow'], parent=p)

    def sh(u, v):
        r = 1 - v
        w = shoulders * (r ** 0.55)
        return (sin(u) * w, -cos(u) * w * 0.48, -1.42 - 0.12 * r - 0.75 * r ** 3)
    patch('shoulders', sh, (0, 2 * pi), (0, 0.8), 32, 8, M['armor'], parent=p)
    for s in (-1, 1):
        tube('trim', [(s * 0.32, -0.42, -1.5), (s * 0.55, -0.62, -1.75), (s * 0.5, -0.78, -2.2)],
             [0.022] * 3, M['glow'], 6, p)


def bare_head(M, p, jaw=.32, neck='dark'):
    patch('head', on_head(1, jaw), (0, 2 * pi), (-pi / 2, pi / 2), 28, 18, M['skin'], parent=p)
    mesh('nose', [(0, -.99, .22), (-.12, -.9, -.2), (.12, -.9, -.2), (0, -1.15, -.17)], [(0, 1, 3), (0, 3, 2), (1, 2, 3)], M['skin'], parent=p)
    lathe('neck', [(.44, -1.6), (.37, -1.1), (.4, -.7)], 20, M[neck], True, parent=p)


def along(stops, t):
    """Smooth interpolation through (position, value) pairs."""
    for (a, x), (b, y) in zip(stops, stops[1:]):
        if t <= b:
            k = max(0, (t - a) / (b - a))
            return x + (y - x) * k * k * (3 - 2 * k)
    return stops[-1][1]


def cloth(width=1.62, depth=.6, folds=9, seed=0.0, top=-1.2, hem=-3.58):
    """Shape of a robe from the neck down to the plinth: f(angle, 0 top .. 1 hem, scale)."""
    def f(u, v, k=1.0):
        w = along([(0, .3), (.09, .8), (.2, 1), (.5, .86), (1, 1.1)], v) * width
        d = along([(0, .45), (.12, .85), (.26, 1), (.55, 1.02), (1, 1.5)], v) * width * depth
        k *= 1 + (.012 + .085 * v) * sin(folds * u + 1.4 * sin(3 * u + seed) + v * 1.5)
        return (sin(u) * w * k, -cos(u) * d * k, top + (hem - top) * v ** .9)
    return f


def robe(m, p, *shape, **named):
    f = cloth(*shape, **named)
    patch('robe', f, (0, 2 * pi), (0, 1), 90, 18, m, parent=p)
    return f


def eye(M, p, s, z=0.12, w=0.26, h=0.07, slant=0.08, k=1.035):
    def f(u, v):
        a = s * (0.2 + u * w * 1.35)
        half = h * (1 - (2 * u - 1) ** 2) ** 0.6 + 0.004
        return head(a, z + slant * u + v * half, k)
    patch('eye', f, (0, 1), (-1, 1), 10, 2, M['glow'], 0.02, parent=p)


def jack(M, p):
    bust(M, p)
    patch('helmet', on_head(1.13), (R(-180), R(180)), (R(24), R(90)), 32, 10, M['armor'], 0.05, parent=p)
    patch('helmback', on_head(1.13), (R(68), R(292)), (R(-38), R(24)), 24, 8, M['armor'], 0.05, parent=p)
    patch('visor', on_head(1.12), (R(-72), R(72)), (R(-4), R(17)), 28, 4, M['glow'], 0.04, parent=p)
    patch('visorframe', on_head(1.1), (R(-80), R(80)), (R(-9), R(22)), 28, 4, M['armor'], 0.04, parent=p)
    patch('mask', lambda u, v: head(u, v, 1.07 + 0.05 * cos(u)), (R(-60), R(60)), (R(-62), R(-16)), 14, 6, M['armor'], 0.04, smooth=False, parent=p)
    for i in (-1, 0, 1):
        a = R(i * 17)
        tube('vent', [head(a, R(-48), 1.2), head(a, R(-30), 1.19)], [0.022, 0.022], M['glow'], 6, p)
    for i in range(6):  # mohawk of blades
        e0 = R(38 + i * 21)
        def f(e, k):
            y, z = -cos(e) * 0.95 * k, sin(e) * 1.12 * k
            return y, z
        (y0, z0), (y1, z1), (y2, z2) = f(e0, 1.15), f(e0 + R(17), 1.15), f(e0 + R(19), 1.62 - 0.05 * abs(i - 2))
        t = 0.06
        mesh('blade', [(-t, y0, z0), (t, y0, z0), (-t, y1, z1), (t, y1, z1), (0, y2, z2)],
             [(0, 1, 4), (1, 3, 4), (3, 2, 4), (2, 0, 4)], M['glow'] if i % 2 == 0 else M['armor'], parent=p)
    for s in (-1, 1):
        for r, d, m in ((0.34, 0.16, 'armor'), (0.24, 0.2, 'glow'), (0.17, 0.23, 'armor')):
            o = lathe('ear', [(0.001, 0), (r, 0), (r, d), (0.001, d)], 20, M[m], parent=p)
            o.rotation_euler, o.location = (0, s * pi / 2, 0), (s * 0.86, 0, 0.02)
        tube('antenna', [(s * 1.0, 0.05, 0.2), (s * 1.12, 0.15, 0.95), (s * 1.16, 0.2, 1.4)], [0.035, 0.02, 0.012], M['glow'], 6, p)


def queen(M, p):
    bust(M, p, jaw=0.42, shoulders=1.5)
    for s in (-1, 1):
        eye(M, p, s, z=0.06, w=0.27, h=0.075, slant=0.12)
        tube('lash', [head(s * 0.22, 0.2, 1.05), head(s * 0.4, 0.27, 1.06), head(s * 0.68, 0.36, 1.05)], [0.012, 0.028, 0.01], M['armor'], 6, p)
        tube('mark', [head(s * 0.42, -0.06, 1.03), head(s * 0.44, -0.3, 1.03)], [0.018, 0.006], M['glow'], 6, p)
        ball('earring', (s * 0.8, -0.35, -0.75), 0.1, M['glow'], 12, p, (0.7, 0.7, 1.5))
    patch('lips', lambda u, v: head((u - 0.5) * 0.42, -0.62 + v * 0.06 * (1 - (2 * u - 1) ** 2) ** 0.5, 1.045), (0, 1), (-1, 1), 8, 2, M['glow'], 0.02, parent=p)

    def hair(u, v):  # v: 0 crown -> 1 tips
        el = pi / 2 - v * R(150)
        x, y, z = head(u, max(el, R(-8)), 1.17)
        if el < R(-8):
            d = (R(-8) - el) / R(52)
            x, y, z = x * (1 + 0.16 * d), y * (1 + 0.05 * d), z - 0.95 * d - 0.16 * max(0, 1 - abs(abs(u) - 0.95)) * d
        return (x, y, z)
    patch('hair', hair, (R(46), R(314)), (0, 1), 36, 16, M['armor'], 0.09, smooth=False, parent=p)
    patch('bangs', lambda u, v: head(u, pi / 2 - v * (R(58) + 0.05 * sin(u * 9)), 1.17), (R(-47), R(47)), (0, 1), 14, 6, M['armor'], 0.09, smooth=False, parent=p)
    for a in (-46, 46):
        tube('streak', [hair(R(a), t / 8) for t in range(3, 9)], [0.03] * 6, M['glow'], 6, p)
    lathe('band', [(0.86, 0.72), (0.9, 0.72), (0.9, 0.84), (0.86, 0.84)], 28, M['glow'], parent=p)
    for i in range(9):  # tall open crown
        a = R(-90 + (i - 4) * 22)
        h = 1.0 - 0.13 * abs(i - 4)
        c = Vector((cos(a), sin(a), 0))
        t = Vector((-sin(a), cos(a), 0)) * 0.1
        b, top = c * 0.9 + Vector((0, 0, 0.82)), c * 1.08 + Vector((0, 0, 0.84 + h))
        mesh('spike', [b - t, b + t, top, b + c * 0.09], [(0, 1, 2), (1, 3, 2), (3, 0, 2)], M['armor'], parent=p)
        ball('gem', tuple(top), 0.055 if i % 2 else 0.08, M['glow'], 10, p)
    for s in (-1, 1):  # fan collar
        patch('collar', lambda u, v: (s * (0.45 + 0.95 * u * (0.55 + 0.45 * v)), 0.42 - 0.35 * u, -1.6 + v * (1.35 - 0.75 * u)), (0, 1), (0, 1), 6, 4, M['armor'], 0.04, smooth=False, parent=p)
        tube('collartrim', [(s * (0.45 + 0.95 * u), 0.42 - 0.35 * u, -0.25 - 0.75 * u) for u in (0, .25, .5, .75, 1)], [0.028] * 5, M['glow'], 6, p)


def king(M, p):
    bust(M, p, jaw=0.12, shoulders=2.05)
    for s in (-1, 1):
        eye(M, p, s, z=0.08, w=0.25, h=0.055, slant=0.06)
        mesh('brow', [head(s * 0.12, 0.17, 1.12), head(s * 0.72, 0.36, 1.08), head(s * 0.7, 0.5, 1.02), head(s * 0.1, 0.36, 1.04)],
             [(0, 1, 2, 3)], M['armor'], parent=p)
        for i in range(3):  # stacked pauldrons
            box('pauldron', (0.95 - i * 0.16, 0.9 - i * 0.12, 0.16), (s * (1.42 + i * 0.05), 0, -1.72 + i * 0.2), M['armor'], (0, s * R(16), 0), 0.03, p)
            box('pline', (0.8 - i * 0.16, 0.02, 0.035), (s * (1.42 + i * 0.05), -0.47 + i * 0.06, -1.72 + i * 0.2), M['glow'], (0, s * R(16), 0), 0, p)
    n = 9
    for i in range(n):  # beard of angular plates
        a = R((i - (n - 1) / 2) * 16)
        L = 0.95 - 0.13 * abs(i - (n - 1) / 2)
        t0, t1 = head(a - R(8), R(-24), 1.1, 0.12), head(a + R(8), R(-24), 1.1, 0.12)
        tip = Vector(head(a * 0.55, R(-58), 1.2, 0.12)) + Vector((0, -0.12, -L * 0.62))
        mid = Vector(head(a, R(-34), 1.25, 0.12))
        mesh('beard', [t0, t1, tip, mid], [(0, 3, 2), (3, 1, 2), (0, 1, 3)], M['armor'], parent=p)
        if i % 2 == 0:
            tube('beardline', [mid + Vector((0, -0.02, 0)), tip], [0.02, 0.006], M['glow'], 6, p)
    patch('hairback', on_head(1.1, 0.12), (R(70), R(290)), (R(-40), R(60)), 20, 8, M['armor'], 0.06, smooth=False, parent=p)
    lathe('crownbase', [(0.84, 0.5), (0.96, 0.5), (0.98, 0.82), (0.86, 0.82)], 24, M['armor'], parent=p)
    for z in (0.53, 0.77):
        lathe('crownline', [(0.975, z), (1.0, z + 0.02), (0.98, z + 0.04)], 24, M['glow'], parent=p)
    for i in range(8):
        a = R(-90 + i * 45)
        c, t = Vector((cos(a), sin(a), 0)), Vector((-sin(a), cos(a), 0))
        lo, hi = c * 0.93 + Vector((0, 0, 0.8)), c * 1.12 + Vector((0, 0, 1.22))
        top = c * 1.1 + Vector((0, 0, 1.55))
        mesh('point', [lo - t * 0.16, lo + t * 0.16, hi + t * 0.25, top, hi - t * 0.25, lo + c * 0.12, hi + c * 0.08],
             [(0, 5, 6, 4), (5, 1, 2, 6), (4, 6, 3), (6, 2, 3), (0, 4, 3, 2, 1)], M['armor'], parent=p)
        ball('jewel', tuple(c * 1.02 + Vector((0, 0, 0.66))), 0.075, M['glow'], 10, p)
        ball('tip', tuple(top), 0.065, M['glow'], 10, p)


def joker(M, p):
    bust(M, p, jaw=0.45)
    patch('mask', on_head(1.05, 0.45), (R(-78), R(78)), (R(-80), R(50)), 24, 16, M['mask'], 0.03, parent=p)
    for s in (-1, 1):  # sharp triangular eyes
        tri = [head(s * 0.16, 0.0, 1.11, .45), head(s * 0.66, 0.36, 1.1, .45), head(s * 0.62, 0.04, 1.11, .45), head(s * 0.42, -0.08, 1.12, .45)]
        mesh('eye', tri, [(0, 1, 2, 3)] if s > 0 else [(3, 2, 1, 0)], M['glow'], parent=p)
        mesh('tear', [head(s * 0.36, -0.14, 1.1, .45), head(s * 0.44, -0.24, 1.1, .45), head(s * 0.38, -0.52, 1.1, .45), head(s * 0.31, -0.24, 1.1, .45)],
             [(0, 1, 2, 3)] if s > 0 else [(3, 2, 1, 0)], M['glow'], parent=p)
    n = 11
    for i in range(n):  # zig-zag grin
        u0, u1 = (i / n - 0.5) * 1.5, ((i + 1) / n - 0.5) * 1.5
        y = lambda u: -0.68 + 0.42 * (abs(u) / 0.75) ** 2
        w = 0.11 * (1 - (abs((u0 + u1) / 2) / 0.8) ** 2)
        mesh('tooth', [head(u0, y(u0) + w, 1.11, .45), head(u1, y(u1) + w, 1.11, .45), head((u0 + u1) / 2, y((u0 + u1) / 2) - w, 1.12, .45)], [(0, 2, 1)], M['glow'], parent=p)
    patch('cap', on_head(1.12), (0, 2 * pi), (R(34), R(90)), 28, 8, M['armor'], 0.05, parent=p)
    patch('capback', on_head(1.12), (R(80), R(280)), (R(-40), R(34)), 20, 8, M['armor'], 0.05, parent=p)
    lathe('rim', [(0.76, 0.6), (0.81, 0.62), (0.76, 0.66)], 28, M['glow'], parent=p)
    horns = [[(-0.45, 0, 0.75), (-1.0, 0, 1.45), (-1.7, -0.05, 1.45), (-2.0, -0.1, 0.8)],
             [(0.45, 0, 0.75), (1.0, 0, 1.45), (1.7, -0.05, 1.45), (2.0, -0.1, 0.8)],
             [(0, 0.05, 0.9), (0.05, 0.05, 1.7), (0.35, -0.02, 2.2), (0.85, -0.1, 2.15)]]
    for h in horns:
        P = [Vector(q) for q in h]
        pts = [(1 - t) ** 3 * P[0] + 3 * (1 - t) ** 2 * t * P[1] + 3 * (1 - t) * t * t * P[2] + t ** 3 * P[3] for t in [i / 12 for i in range(13)]]
        tube('horn', pts, [0.42 * (1 - i / 12) ** 0.8 + 0.05 for i in range(13)], M['armor'], 14, p)
        for i in (3, 6, 9):
            q, d = pts[i], (pts[i + 1] - pts[i - 1]).normalized()
            r = 0.42 * (1 - i / 12) ** 0.8 + 0.065
            o = lathe('stripe', [(r, -0.03), (r + 0.015, 0), (r, 0.03)], 16, M['glow'], parent=p)
            o.location, o.rotation_euler = q, d.to_track_quat('Z', 'Y').to_euler()
        ball('bell', tuple(pts[-1]), 0.15, M['glow'], 14, p)
    for i in range(16):  # ruff
        a = 2 * pi * i / 16
        c, t = Vector((cos(a), sin(a) * 0.7, 0)), Vector((-sin(a), cos(a) * 0.7, 0))
        mesh('ruff', [c * 0.4 + t * -0.16 + Vector((0, 0, -1.3)), c * 0.4 + t * 0.16 + Vector((0, 0, -1.3)), c * 1.15 + Vector((0, 0, -1.62)), c * 0.5 + Vector((0, 0, -1.12))],
             [(0, 2, 3), (2, 1, 3), (0, 1, 2)], M['glow'] if i % 2 else M['armor'], parent=p)


CLASSIC = {'jack': jack, 'queen': queen, 'king': king, 'joker': joker}
