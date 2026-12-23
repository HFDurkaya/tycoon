"""Casino: the high table on a marble balcony above a gilded hall."""
from busts import *
from cardkit import *
from mathutils import Matrix
import random

BLACK, RED = '#1b171c', '#b0141d'
SUITS = [BLACK, RED, RED, BLACK]
JOKERS = [RED, BLACK]
GLOW = (20, 11)  # power of the table's and the surroundings' lamps in the bake
FOCUS = (14, .42)  # the hall behind is out of focus: distance and f-stop
GOLD = '#d7a03c'
# Base colours of the figures. 'dyed' and 'glow' take the player's colour in the game,
# which also makes everything in gold shine.
PAINT = {'gold': GOLD, 'marble': '#efe2cd', 'lacquer': '#17110f', 'hair': '#4a2a17', 'dyed': None, 'glow': None}


# ---- figures --------------------------------------------------------------

def materials(col):
    cloth_col = {BLACK: '#1b3576', RED: '#980f1a'}[col]
    M = {'gold': pbr('gold', srgb(GOLD), .24, 1), 'marble': pbr('marble', srgb('#f0e4d0'), .3), 'lacquer': pbr('lacquer', srgb('#17110f'), .3),
         'hair': pbr('hair', srgb('#4a2a17'), .5), 'dyed': pbr('dyed', srgb(cloth_col), .75), 'glow': pbr('glow', srgb(cloth_col), .1, 0, srgb(mixed(cloth_col, '#ffffff', .15)), .8)}
    return M


def portrait_light(col):
    world_color(srgb('#c9b8a0'), .55)
    area((-4.5, -6, 4.5), (0, 0, 0), 3, 900, (1, .93, .82))
    area((5, 2.5, 3), (0, 0, 0), 2.5, 800, (1, .8, .5))
    area((-5, 3, 1.5), (0, 0, 0), 2.5, 400, (.8, .88, 1))


def gown(M, p, folds=8, seed=0.0, width=1.5, depth=.68, top=-1.32, panel='lacquer'):
    """Velvet down to the floor, open in front over a darker panel, edged in gold."""
    f = cloth(width, depth, folds, seed, top=top)
    patch('gown', f, (0, 2 * pi), (0, 1), 80, 16, M['dyed'], parent=p)
    gap = lambda v: .2 + .2 * v
    patch('panel', lambda u, v: f((u - .5) * 2 * gap(v), v, 1.02), (0, 1), (.04, 1), 12, 18, M[panel], parent=p)
    steps = [.04 + .96 * t / 12 for t in range(13)]
    for s in (-1, 1):
        tube('edging', [f(s * gap(v), v, 1.03) for v in steps], [.05] * 13, M['gold'], 6, p)
    tube('hem', [f(2 * pi * t / 64, .985, 1.012) for t in range(65)], [.06] * 65, M['gold'], 5, p)
    for v in (.3, .44, .58):
        ball('clasp', f(0, v, 1.05), .075, M['gold'], 8, p)


def cavalier(M, p):
    """Jack: a musketeer who bets too high."""
    bare_head(M, p, .3, 'gold')
    for s in (-1, 1): eye(M, p, s, z=.1, w=.26, h=.07, slant=.07)
    patch('hairback', on_head(1.1, .3), (R(62), R(298)), (R(-30), R(80)), 24, 9, M['hair'], .06, parent=p)
    for s in (-1, 1):  # ringlets down to the shoulders
        for k, a in enumerate((66, 92, 120)):
            o = Vector(head(s * R(a), R(-4), 1.1, .3))
            pts = [o + Vector((s * (.1 + .16 * t) + .1 * sin(t * 17 + k), .1 * cos(t * 17 + k) - .1 * t, -1.35 * t)) for t in [i / 22 for i in range(23)]]
            tube('ringlet', pts, [.17 * min(1, .5 + 3 * i / 22) * min(1, .25 + (22 - i) / 5) for i in range(23)], M['hair'], 7, p)
        curl = [head(s * .03, -.4, 1.13, .3), head(s * .26, -.44, 1.17, .3), head(s * .5, -.36, 1.19, .3)]
        e = Vector(curl[-1])
        curl += [e + Vector((s * .1 * sin(t), 0, .1 - .1 * cos(t))) for t in (.9, 1.9, 2.9)]
        tube('moustache', curl, [.03, .06, .045, .032, .022, .008], M['hair'], 7, p)
    tube('goatee', [head(0, -.72, 1.04, .3), head(0, -.95, 1.12, .3), (0, -.86, -1.36)], [.05, .075, .008], M['hair'], 7, p)
    gown(M, p, 7, .6)
    for i in range(18):  # lace collar
        a0, a1 = 2 * pi * i / 18, 2 * pi * (i + 1) / 18
        q = lambda a, r, z: (sin(a) * r, -cos(a) * r * .74, z)
        patch('lace', lambda u, v: q(a0 + (a1 - a0) * u, .46 + v * (.7 + .1 * sin(pi * u)), -1.06 - .42 * v ** 1.3 - .05 * sin(pi * u) * v), (0, 1), (0, 1), 4, 3, M['marble'], .02, parent=p)
    # A wide hat, one side of the brim pinned up, and a plume in the player's colour.
    T = Matrix.Translation((0, .02, .5)) @ Matrix.Rotation(R(8), 4, 'Y') @ Matrix.Rotation(R(-9), 4, 'X')

    def brim(u, v):
        r = .88 + v * (.98 + .08 * sin(2 * u))
        up = max(0, sin(u - .35)) ** 3
        return (sin(u) * r * (1 - .33 * up * v), -cos(u) * r * .97, .06 + (.95 * up + .1 * cos(2 * u) - .1) * v ** 1.6)
    parts = [patch('brim', brim, (0, 2 * pi), (0, 1), 48, 6, M['lacquer'], .05, parent=p),
             tube('piping', [brim(2 * pi * t / 48, 1) for t in range(49)], [.045] * 49, M['gold'], 6, p),
             lathe('crown', [(.93, .02), (.95, .25), (.88, .62), (.72, .82), (.001, .86)], 32, M['lacquer'], True, parent=p),
             lathe('band', [(.955, .06), (.985, .08), (.985, .27), (.955, .29)], 32, M['dyed'], parent=p), ball('pin', (.86, -.5, .22), .12, M['glow'], 10, p)]
    rib = [Vector(q) for q in ((.8, -.52, .2), (1.35, -.35, 1.35), (.2, .35, 1.9), (-1.15, .75, 1.0))]
    along_rib = lambda t: (1 - t) ** 3 * rib[0] + 3 * (1 - t) ** 2 * t * rib[1] + 3 * (1 - t) * t * t * rib[2] + t ** 3 * rib[3]

    def plume(u, v):
        t = u
        w = .42 * (sin(pi * min(1, t * 1.02)) ** .6) * (1 + .16 * sin(t * 60 * (1 if v > 0 else 1.07))) + .02
        c, d = along_rib(t), (along_rib(min(1, t + .01)) - along_rib(max(0, t - .01))).normalized()
        side = d.cross(Vector((0, -1, .35))).normalized()
        return tuple(c + side * w * v + Vector((0, -.12, 0)) * (1 - v * v))
    parts.append(patch('plume', plume, (0, 1), (-1, 1), 64, 6, M['dyed'], .02, parent=p))
    parts.append(tube('quill', [along_rib(t / 16) + Vector((0, -.15, 0)) for t in range(17)], [.035 - .0018 * t for t in range(17)], M['gold'], 5, p))
    for o in parts: o.matrix_local = T


def empress(M, p):
    queen({**M, 'armor': M['gold'], 'skin': M['marble']}, p)
    gown(M, p, 9, 1.4, 1.42, .72)


def emperor(M, p):
    king({**M, 'armor': M['gold'], 'skin': M['marble']}, p)
    gown(M, p, 6, 2.2, 1.72, .62, -1.5, 'marble')
    fur = lathe('ermine', [(.42, -1.2), (.62, -1.1), (.9, -1.2), (1.08, -1.42), (1.02, -1.62), (.8, -1.66)], 40, M['marble'], True, parent=p)
    fur.scale = (1, .74, 1)
    for i in range(22):
        a, r, z = 2 * pi * i / 22, (.8, 1.0)[i % 2], (-1.13, -1.33)[i % 2]
        tube('tail', [(sin(a) * r, -cos(a) * r * .76, z), (sin(a) * (r + .1), -cos(a) * (r + .1) * .78, z - .16)], [.035, .008], M['lacquer'], 5, p)


def harlequin(M, p):
    """Joker: a Venetian mask under a velvet cap."""
    joker({**M, 'armor': M['dyed'], 'skin': M['marble'], 'mask': M['marble'], 'glow': M['gold']}, p)
    f = cloth(1.5, .7, 7, 1.0, top=-1.32)
    for i in range(14):
        patch('gore', f, (2 * pi * i / 14, 2 * pi * (i + 1) / 14), (0, 1), 7, 14, M['lacquer' if i % 2 else 'dyed'], parent=p)
    tube('hem', [f(2 * pi * t / 64, .985, 1.012) for t in range(65)], [.06] * 65, M['gold'], 5, p)
    for s in (-1, 1): eye(M, p, s, z=.15, w=.17, h=.05, slant=.16, k=1.12)


FIGURES = {'jack': cavalier, 'queen': empress, 'king': emperor, 'joker': harlequin}
_bare = bare_head


def bare_head(M, p, jaw, neck):
    _bare({**M, 'skin': M['marble']}, p, jaw, neck)


# ---- cards ----------------------------------------------------------------

def card(n, x, y):
    F, gold, deep = font('dm-serif-display', 400), mat('#b98a35'), mat('#5a0d17')
    if n == 54:  # the back: a lattice with a medallion
        poly(rrect(.5, .7, .0), x, y, .001, mat('#f5ecd9'))
        poly(rrect(.45, .65, .045), x, y, .002, deep)
        bright = mat('#d9ab52')
        for w, k in (((.435, .635, .034), .006), ((.415, .615, .024), .003)):
            ring(rrect(*w), rrect(w[0] - k, w[1] - k, w[2] - k), x, y, .012, bright)
        step = .082
        for i in range(-6, 7):
            for j in range(-10, 11):
                px, py = (i + j % 2 * .5) * step, j * step * .72
                if abs(px) > .38 or abs(py) > .58 or (px / .26) ** 2 + (py / .37) ** 2 < 1.12: continue
                ring([(0, .05), (.034, 0), (0, -.05), (-.034, 0)], [(0, .042), (.028, 0), (0, -.042), (-.028, 0)], x + px, y + py, .006, bright)
                poly([(0, .014), (.01, 0), (0, -.014), (-.01, 0)], x + px, y + py, .006, bright)
        oval = lambda a, b, k=72: [(a * cos(2 * pi * i / k), b * sin(2 * pi * i / k)) for i in range(k)]
        ring(oval(.262, .372), oval(.252, .362), x, y, .012, bright)
        ring(oval(.238, .345), oval(.234, .341), x, y, .012, bright)
        for k in range(24):
            a = 2 * pi * k / 24
            poly([(.225 * cos(a - .05), .33 * sin(a - .05)), (.225 * cos(a + .05), .33 * sin(a + .05)), (.13 * cos(a), .235 * sin(a))], x, y, .012, bright)
        for f in (False, True):
            crown = [(-.1, .03), (.1, .03), (.125, .15), (.06, .095), (0, .175), (-.06, .095), (-.125, .15)]
            poly(crown, x, y, .013, bright, flip=f)
            poly([(-.1, .012), (.1, .012), (.1, .022), (-.1, .022)], x, y, .013, bright, flip=f)
        return

    joker = n >= 52
    court = joker or RANKS[n // 4] in 'JQK'
    col = JOKERS[n - 52] if joker else SUITS[n % 4]

    def frame(x, y, m):
        ring(rrect(.47, .67, .055), rrect(.466, .666, .051), x, y, .01, gold)
        if not court: return
        w, h = (.325, .585)
        for k, t in ((0, .006), (.014, .0025)):
            q = rrect(w - k, h - k, .012, 3)
            ring(q, rrect(w - k - t, h - k - t, .01, 3), x, y, .016, gold if k else m)
    face(n, x, y, F, SUITS, JOKERS, frame, tag='#8a6626', index=.235, power=1.05, double=(.64, 1.16, mat('#fbf4e4'), gold) if court else None, corner=(.392, .55, .392, .388, .118), small=.055)


# ---- balcony and table ----------------------------------------------------

def veined(name, base, vein, rough=.14, scale=.55, amount=.8):
    m, g = material(name)
    p = g.node('NewGeometry', None).outputs['Position']
    n = g.noise(p, scale, 9.0, .62)
    line = g.sub(1.0, g.step(0, .045, g.math('ABSOLUTE', g.sub(n, .5))))
    cloud = g.noise(p, scale * 2.2, 5.0, .6)
    c = g.mix(g.mul(line, amount), g.mix(cloud, srgb(mixed(base, '#000000', .16)), srgb(base)), srgb(vein))
    g.surface(g.node('BsdfPrincipled', i={'Base Color': c, 'Roughness': rough}))
    return m


def floor_marble():
    """Diamonds that grow with the distance from the table, between plain rings."""
    m, g = material('floor')
    p = g.node('NewGeometry', None).outputs['Position']
    x, y, _ = g.split(p)
    r = g.math('SQRT', g.add(g.mul(x, x), g.mul(y, y)))
    N = 36
    u, v = g.mul(g.math('ARCTAN2', y, x), N / (2 * pi)), g.mul(g.math('LOGARITHM', r, math.e), N / (2 * pi))
    odd = lambda q: g.math('FLOORED_MODULO', g.math('FLOOR', q), 2.0)
    check = g.math('ABSOLUTE', g.sub(odd(g.add(u, v)), odd(g.sub(u, v))))
    cloud = g.noise(p, .7, 8.0, .62)
    vein = g.sub(1.0, g.step(0, .04, g.math('ABSOLUTE', g.sub(cloud, .5))))
    light = g.mix(g.mul(vein, .6), srgb('#e9dcc4'), srgb('#a98d66'))
    dark = g.mix(g.mul(vein, .5), srgb('#1a1412'), srgb('#7a5a30'))
    plain = g.mix(g.mul(vein, .5), srgb('#4d0f17'), srgb('#a9553f'))
    inside = g.mul(g.math('GREATER_THAN', r, 3.9), g.math('LESS_THAN', r, 8.6))
    g.surface(g.node('BsdfPrincipled', i={'Base Color': g.mix(inside, plain, g.mix(check, dark, light)), 'Roughness': .13}))
    return m


def bent(s, r, size, m, turn, z):
    """Text printed around the table, to be read from outside it."""
    c = bpy.data.curves.new('t', 'FONT')
    c.body, c.font, c.size, c.align_x, c.align_y, c.space_character = s, font('dm-serif-display', 400), size, 'CENTER', 'CENTER', 1.12
    o = bpy.data.objects.new('t', c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    vs = []
    for v in me.vertices:
        a, q = v.co.x / r + turn, r - v.co.y
        vs.append((q * sin(a), -q * cos(a), z))
    fs = [tuple(f.vertices) for f in me.polygons]
    out = mesh('print', vs, fs, m)
    bpy.data.objects.remove(o)
    return out


def chips(out, x, y, count, tint, mats, rnd):
    """A stack of chips. Only the top one needs a face."""
    seg, r, h = 24, .2, .052
    white, ink = mats['white'], mats[tint]
    for k in range(count):
        cx, cy, turn, z = x + rnd.uniform(-.008, .008), y + rnd.uniform(-.008, .008), rnd.random(), .002 + k * h
        ringed = lambda rr, zz: [(cx + rr * cos(turn + 2 * pi * i / seg), cy + rr * sin(turn + 2 * pi * i / seg), zz) for i in range(seg)]
        rings = [ringed(r - .008, z), ringed(r, z + .01), ringed(r, z + h - .01), ringed(r - .008, z + h)]
        if k == count - 1: rings += [ringed(r * .72, z + h), ringed(r * .66, z + h), ringed(.001, z + h)]
        vs = [v for q in rings for v in q]
        fs = [(j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i) for j in range(len(rings) - 1) for i in range(seg)]
        o = mesh('chip', vs, fs, ink)
        o.data.materials.append(white)
        for f in o.data.polygons:
            j, i = divmod(f.index, seg)
            f.material_index = int((i % 4 == 0 and j < 4) or j == 4)
        out.append(o)


def sweep(profile, a0, a1, n, m, name='sweep'):
    """Part of a turned shape, angles in degrees from straight ahead, seen from the middle."""
    def f(u, v):
        r, z = profile[round(v)]
        return (r * sin(u), r * cos(u), z)
    o = patch(name, f, (R(a0), R(a1)), (0, len(profile) - 1), n, len(profile) - 1, m, smooth=False)
    eye_at = Vector((0, -11.6, 7.0))
    for q in o.data.polygons:
        if (eye_at - q.center).dot(q.normal) < 0: q.flip()
    return o


def stage():
    rnd = random.Random(5)
    brass = pbr('brass', srgb('#e0aa48'), .22, 1)
    cream, green = veined('cream', '#efe4d0', '#c4aa80', amount=.45), veined('green', '#12382b', '#c2a25c', .12, .8, .5)
    N = emission('glow', (1, 1, 1, 1), 1)
    top, env, ntable, nenv = [], [], [], []

    felt, g = material('felt')
    p = g.node('NewGeometry', None).outputs['Position']
    nap = g.noise(p, 60, 4.0, .7)
    g.surface(g.node('BsdfPrincipled', i={'Base Color': g.mix(nap, srgb('#07402a'), srgb('#0f6b46')), 'Roughness': 1.0, 'Specular IOR Level': .1,
                                          'Sheen Weight': .35, 'Normal': g.node('Bump', i={'Strength': .25, 'Distance': .01, 'Height': nap})}))
    leather, g = material('leather')
    p = g.node('NewGeometry', None).outputs['Position']
    grain = g.node('TexVoronoi', i={'Vector': p, 'Scale': 22.0})
    g.surface(g.node('BsdfPrincipled', i={'Base Color': g.mix(g.noise(p, 1.5), srgb('#3a0d12'), srgb('#5e161c')), 'Roughness': .36, 'Normal': g.node('Bump', i={'Strength': .25, 'Distance': .015, 'Height': grain})}))
    wood, g = material('wood')
    p = g.node('NewGeometry', None).outputs['Position']
    x, y, z = g.split(p)
    fibre = g.noise(g.join(g.mul(g.math('ARCTAN2', y, x), 3.0), g.mul(g.math('SQRT', g.add(g.mul(x, x), g.mul(y, y))), 9.0), z), 2.4, 6.0, .65)
    g.surface(g.node('BsdfPrincipled', i={'Base Color': g.ramp(fibre, (.3, '#260e07'), (.55, '#5a2912'), (.75, '#7d4220')), 'Roughness': .3, 'Coat Weight': .8, 'Coat Roughness': .06}))

    # Table: green felt with gold thread, a wooden track, padded leather with studs.
    top.append(lathe('felt', [(4.92, 0), (.001, 0)], 96, felt))
    gold_ink = pbr('print', srgb('#c9a04a'), .6)
    for q in range(4):
        top.append(bent('FOUR OF A KIND TURNS THE TABLES', 3.42, .27, gold_ink, q * pi / 2, .003))
        top.append(bent('8 STOPS THE PILE', 3.02, .19, gold_ink, q * pi / 2, .003))
    thread = []

    def loop(pts, w=.022):
        n = len(pts)
        P = [Vector((a, b)) for a, b in pts]
        vs = []
        for i in range(n):
            d = (P[(i + 1) % n] - P[i - 1]).normalized()
            vs += [(P[i].x - d.y * w, P[i].y + d.x * w, .004), (P[i].x + d.y * w, P[i].y - d.x * w, .004)]
        thread.append(mesh('thread', vs, [(2 * i, 2 * i + 1, 2 * ((i + 1) % n) + 1, 2 * ((i + 1) % n)) for i in range(n)], None))
    circle = lambda r, k=120: [(r * cos(2 * pi * i / k), r * sin(2 * pi * i / k)) for i in range(k)]
    for r in (4.62, 4.12): loop(circle(r))
    for s in (0, 1):  # two waves woven around the edge
        loop([((4.37 + .19 * sin(24 * a + s * pi)) * cos(a), (4.37 + .19 * sin(24 * a + s * pi)) * sin(a)) for a in [2 * pi * i / 480 for i in range(480)]], .014)
    loop(circle(2.42))
    for s in range(3):  # a rosette in the middle
        loop([((1.62 + .72 * sin(8 * a + s * 2 * pi / 3)) * cos(a), (1.62 + .72 * sin(8 * a + s * 2 * pi / 3)) * sin(a)) for a in [2 * pi * i / 400 for i in range(400)]], .013)
    loop(circle(.84))
    gaps = thread[0]
    bpy.ops.object.select_all(action='DESELECT')
    for o in thread: o.select_set(True)
    bpy.context.view_layer.objects.active = gaps
    bpy.ops.object.join()
    top.append(lathe('inlay', [(4.99, -.02), (4.99, .035), (4.9, .035), (4.88, 0)], 128, brass))
    ntable.append(lathe('ring', [(4.99, .03), (5.0, .05), (5.05, .05), (5.06, .03)], 128, N))
    top.append(lathe('track', [(5.4, .02), (5.38, .085), (5.1, .085), (5.06, .06), (5.06, 0)], 128, wood))
    top.append(lathe('pad', [(5.55, -.62), (5.86, -.46), (6.05, -.2), (6.1, 0), (6.03, .15), (5.86, .235), (5.66, .235), (5.49, .17), (5.41, .06), (5.4, .02)], 128, leather, True))
    for i in range(120):
        a = 2 * pi * i / 120
        top.append(ball('stud', (5.445 * cos(a), 5.445 * sin(a), .125), .034, brass, 6))
    mats = {k: pbr(k, srgb(c), .42) for k, c in {'white': '#f2ead9', 'red': '#a5151d', 'blue': '#1c3f8c', 'black': '#1a1719', 'plum': '#5c2470'}.items()}
    for q, base in enumerate((pi / 2, pi, 0)):  # what the others have to lose
        for side in (-1, 1):
            for k, (da, r, count, tint) in enumerate(((.36, 4.38, 9, 'red'), (.46, 4.3, 6, 'blue'), (.41, 3.93, 4, 'black'), (.315, 3.98, rnd.randint(2, 7), 'plum'))):
                if (k + q + side) % 5 == 0: continue
                a = base + side * da
                chips(top, r * cos(a), r * sin(a), max(1, count + rnd.randint(-2, 3)), tint, mats, rnd)
    env.append(lathe('leg', [(2.7, FLOOR), (2.7, FLOOR + .22), (2.45, FLOOR + .34), (1.5, FLOOR + .5), (.95, -2.35), (.8, -1.9), (1.05, -1.5), (1.9, -1.15), (4.2, -.78), (5.6, -.6)], 48, wood, True))
    env.append(lathe('legring', [(2.73, FLOOR + .06), (2.77, FLOOR + .1), (2.73, FLOOR + .16)], 64, brass))
    ntable.append(lathe('footring', [(2.95, FLOOR + .01), (2.86, FLOOR + .04), (2.8, FLOOR + .01)], 64, N))

    # Balcony: polished marble, a balustrade, columns and curtains at the sides.
    edge = 10.4
    env.append(lathe('floor', [(edge + .5, FLOOR), (.001, FLOOR)], 96, floor_marble()))
    for r0, r1 in ((3.84, 3.96), (8.54, 8.66), (9.3, 9.35)):
        env.append(lathe('inlay', [(r1, FLOOR + .006), (r0, FLOOR + .006)], 160, brass))
    posts = (-68, -50, -27, 27, 50, 68)
    env.append(sweep([(edge + .02, FLOOR), (edge + .02, FLOOR + .16), (edge + .1, FLOOR + .22), (edge + .6, FLOOR + .22)], -104, 104, 104, cream))
    env.append(sweep([(edge + .6, FLOOR + 1.16), (edge + .08, FLOOR + 1.16), (edge + .02, FLOOR + 1.24), (edge + .02, FLOOR + 1.34), (edge + .1, FLOOR + 1.42), (edge + .6, FLOOR + 1.42)], -104, 104, 104, cream))
    env.append(sweep([(edge + .2, FLOOR + 1.42), (edge + .16, FLOOR + 1.5), (edge + .24, FLOOR + 1.58), (edge + .38, FLOOR + 1.58), (edge + .46, FLOOR + 1.42)], -104, 104, 104, brass))
    at = lambda deg, r=edge + .33: (r * sin(R(deg)), r * cos(R(deg)))
    for k in range(-26, 27):
        deg = k * 3.9
        if min(abs(deg - q) for q in posts) < 2.4: continue
        env.append(lathe('baluster', [(.17, .22), (.17, .3), (.08, .36), (.19, .58), (.15, .74), (.075, .96), (.13, 1.06), (.13, 1.16)], 10, cream, True, loc=(*at(deg), FLOOR)))
    for deg in posts:
        x, y = at(deg)
        env.append(block(x, y, .74, .74, FLOOR, FLOOR + 1.62, 0, cream, -R(deg)))
        env.append(lathe('stand', [(.2, 1.62), (.2, 1.7), (.07, 1.78), (.05, 2.3), (.13, 2.42), (.04, 2.46)], 10, brass, True, loc=(x, y, FLOOR)))
        for k in range(3):
            a = 2 * pi * k / 3 + R(deg)
            bx, by = x + .3 * sin(a), y + .3 * cos(a)
            env.append(tube('arm', [(x, y, FLOOR + 2.26), (x + .18 * sin(a), y + .18 * cos(a), FLOOR + 2.18), (bx, by, FLOOR + 2.34)], [.022] * 3, brass, 5))
            nenv.append(ball('bulb', (bx, by, FLOOR + 2.5), .13, N, 12))
        nenv.append(ball('bulb', (x, y, FLOOR + 2.68), .15, N, 12))
    for s in (-1, 1):
        x, y = s * 10.3 * sin(R(77)), 10.3 * cos(R(77))
        flute = lambda u, v: (x + (.78 - .045 * abs(sin(9 * u)) - .02 * v) * cos(u), y + (.78 - .045 * abs(sin(9 * u)) - .02 * v) * sin(u), FLOOR + .5 + v * 10)
        env.append(patch('column', flute, (0, 2 * pi), (0, 1), 108, 3, cream))
        env.append(lathe('base', [(1.12, 0), (1.12, .22), (1.0, .28), (1.02, .4), (.86, .52), (.8, .54)], 40, cream, True, loc=(x, y, FLOOR)))
        env.append(lathe('basering', [(.84, .53), (.9, .57), (.84, .63)], 40, brass, True, loc=(x, y, FLOOR)))
        nenv.append(lathe('uplight', [(1.24, .02), (1.18, .05), (1.13, .02)], 40, N, loc=(x, y, FLOOR)))
    for x, y in ((-7.6, 0), (7.6, 0), (0, 7.6)):  # plinths for the players
        env.append(lathe('plinth', [(2.05, 0), (2.05, .2), (1.93, .3), (1.8, .36), (1.8, .95), (1.86, 1.02), (1.95, 1.1), (1.95, 1.2), (1.88, 1.27), (.001, 1.27)], 56, green, loc=(x, y, FLOOR)))
        env.append(lathe('band', [(1.82, .4), (1.86, .43), (1.86, .47), (1.82, .5)], 56, brass, loc=(x, y, FLOOR)))
        env.append(lathe('rimline', [(1.965, 1.11), (1.985, 1.15), (1.965, 1.19)], 56, brass, loc=(x, y, FLOOR)))
        nenv.append(lathe('underlight', [(2.16, .01), (2.1, .035), (2.06, .01)], 56, N, loc=(x, y, FLOOR)))
    return top, env, ntable, nenv, gaps


def lights():
    w = bpy.context.scene.world
    w.use_nodes = True
    g = Nodes(w.node_tree)
    x, y, z = g.split(g.node('TexCoord', None).outputs['Generated'])
    hall = g.ramp(g.add(g.mul(z, .5), .5), (.42, '#120a07'), (.52, '#7a4f2a'), (.62, '#c08b4e'), (.8, '#5a3a22'), (1, '#8a6238'))
    on = g.node('Value', None)
    g.put(g.node('Background', i={0: hall, 1: on.outputs[0]}), g.node('OutputWorld', None).inputs[0])
    warm = (1, .84, .62)
    lamps = [area((0, -1.0, 8.5), (0, 0, 0), 2.6, 1500, (1, .9, .74)), area((-9, 13, 9), (0, 2, FLOOR), 3, 2200, warm), area((9, 13, 9), (0, 2, FLOOR), 3, 2200, warm)]
    powers = [o.data.energy for o in lamps]

    def switch(lit):
        for o, p in zip(lamps, powers): o.data.energy = p if lit else 0
        on.outputs[0].default_value = .55 if lit else 0
    return switch


def hidden(f):
    n, c = f.normal, f.calc_center_median()
    return n.z < -.9 or c.z < FLOOR - .02 or c.z > 6.4 or (n.y > .75 and c.y > 5)


# ---- hall -----------------------------------------------------------------

def glowing(name, col, power):
    """Shines at the camera but does not light the room, which keeps the picture clean."""
    m, g = material(name)
    ray = g.node('LightPath', None).outputs
    g.surface(g.emit(srgb(col), g.mul(power, g.math('MAXIMUM', ray['Is Camera Ray'], ray['Is Glossy Ray']))))
    return m


def chandelier(x, y, z, k, gold, bulb, glass):
    for r, n, up in ((4.2, 40, 0), (3.0, 28, 1.5), (1.7, 16, 2.7)):
        r, up = r * k, up * k
        lathe('hoop', [(r - .1 * k, 0), (r + .1 * k, 0), (r + .1 * k, .22 * k), (r - .1 * k, .22 * k), (r - .1 * k, 0)], 48, gold, loc=(x, y, z + up))
        for i in range(n):
            a = 2 * pi * i / n
            ball('bulb', (x + r * cos(a), y + r * sin(a), z + up + .55 * k), .15 * k, bulb, 8, scale=(1, 1, 1.5))
        lathe('strands', [(r - .12 * k, 0), (r * .55, -.75 * k), (.02, -1.15 * k)], 48, glass, loc=(x, y, z + up))
    lathe('fall', [(1.6 * k, 2.8 * k), (.5 * k, 4.6 * k), (.16 * k, 6.4 * k)], 32, glass, loc=(x, y, z))
    lathe('chain', [(.09 * k, 6.2 * k), (.09 * k, 30)], 8, gold, loc=(x, y, z))
    ball('drop', (x, y, z - 1.4 * k), .4 * k, glass, 12)
    l = bpy.data.lights.new('l', 'POINT')
    l.energy, l.shadow_soft_size, l.color = 3600 * k * k, 2.6 * k, (1, .78, .5)
    o = bpy.data.objects.new('l', l)
    o.location = (x, y, z - 2.4 * k)
    bpy.context.scene.collection.objects.link(o)


def sky():
    """A long vaulted hall with games going on below."""
    reset(32 if FAST else 220)
    world_color(srgb('#6a4326'), .05)
    rnd = random.Random(12)
    plaster, gold = pbr('plaster', srgb('#d9bd92'), .6), pbr('gold', srgb('#d9a03c'), .28, 1)
    stone, red = pbr('stone', srgb('#e6d3b3'), .35), pbr('red', srgb('#6a1019'), .8)
    warm, bulb, glass = glowing('warm', '#ffb45c', 3.0), glowing('bulb', '#ffc987', 40), pbr('glass', srgb('#e8c79a'), .2, 0, srgb('#ffb866'), .35)
    W, LOW, SPRING, END = 32, -17, 9, 128
    # Floor: carpet with a pale marble aisle.
    mesh('floor', [(-W - 9, -10, LOW), (W + 9, -10, LOW), (W + 9, END, LOW), (-W - 9, END, LOW)], [(0, 1, 2, 3)], red)
    for x0, x1 in ((-5, 5), (-24, -21), (21, 24)):
        mesh('aisle', [(x0, -10, LOW + .05), (x1, -10, LOW + .05), (x1, END, LOW + .05), (x0, END, LOW + .05)], [(0, 1, 2, 3)], pbr('aisle', srgb('#d8c3a0'), .12))
    # Vault with gilded ribs.
    vault = lambda a, y, k=1.0: (-W * cos(a) * k, y, SPRING + 11.5 * sin(a) * k)
    patch('vault', lambda u, v: vault(u, v), (0, pi), (-10, END), 40, 2, plaster)
    bay = 13.8
    ys = [4 + i * bay for i in range(10)]
    for y in ys:
        patch('rib', lambda u, v: vault(u, y + v, .985), (0, pi), (-.8, .8), 40, 1, gold)
    for i in range(1, 12):
        a = pi * i / 12
        patch('purlin', lambda u, v: vault(a + u, v, .988), (-.012, .012), (-10, END), 1, 1, gold)
    # Arcades: columns, a gallery above, and lit rooms behind.
    for s in (-1, 1):
        for y in ys:
            lathe('column', [(1.5, LOW), (1.5, LOW + 1), (1.15, LOW + 1.6), (1.05, -3.4), (1.5, -2.6), (1.7, -1.9)], 20, stone, True, loc=(s * W, y, 0))
            lathe('capital', [(1.18, -3.7), (1.6, -2.7), (1.75, -2.2)], 20, gold, True, loc=(s * W, y, 0))
            lathe('pilaster', [(.8, 1.4), (.7, 7.6), (1.0, 8.6)], 14, stone, True, loc=(s * W, y, 0))
            for k in (-.5, .5):
                ball('sconce', (s * (W - 1.5), y, -4.6), .42, warm, 10, scale=(1, 1, 1.4))
        box('beam', (2.6, END + 10, 1.9), (s * W, END / 2 - 5, -1.0), stone)
        box('gilt', (2.9, END + 10, .35), (s * W, END / 2 - 5, .1), gold)
        box('rail', (.5, END + 10, .3), (s * (W - .9), END / 2 - 5, 2.1), gold)
        for i in range(int((END + 6) / 1.5)):
            box('stick', (.16, .16, 1.9), (s * (W - .9), -6 + i * 1.5, 1.15), gold)
        box('cornice', (2.4, END + 10, 1.0), (s * W, END / 2 - 5, SPRING - .1), gold)
        for z0, z1, col, power in ((LOW, -2, '#b8682e', .16), (.4, SPRING + 3, '#ffab55', .3)):
            mesh('room', [(s * (W + 7), -10, z0), (s * (W + 7), END, z0), (s * (W + 7), END, z1), (s * (W + 7), -10, z1)], [(0, 1, 2, 3)], glowing('room', col, power))
        for y in ys:  # lit doorways, and tall windows upstairs
            for z0, tall, wide, col, power in ((LOW, 8.5, 2.6, '#ffb45e', .75), (1.5, 5.2, 1.9, '#ffc274', .8)):
                arch = [(-wide, 0), (wide, 0)] + [(wide * cos(pi * k / 12), tall + wide * sin(pi * k / 12)) for k in range(13)]
                mesh('door', [(s * (W + 6.8), y + bay / 2 + a, z0 + b) for a, b in arch], [tuple(range(len(arch)))], glowing('door', col, power))
        for y in ys:  # machines along the walls, all blinking at once
            for k in range(6):
                yy = y + 2 + k * 1.75
                box('machine', (1.6, 1.3, 3.8), (s * (W - 2.4), yy, LOW + 1.9), pbr('m', srgb('#2a1512'), .3))
                box('screen', (.1, 1.0, 1.5), (s * (W - 3.24), yy, LOW + 2.5), glowing('s', rnd.choice(('#ff5a3c', '#ffc23c', '#42b8ff', '#ff4a9a', '#ffe08a')), 3.5))
    # Far end: a sunburst over the stairs.
    mesh('end', [(-W - 8, END - 1, LOW), (W + 8, END - 1, LOW), (W + 8, END - 1, 26), (-W - 8, END - 1, 26)], [(0, 1, 2, 3)], plaster)
    y = END - 2
    disc = lambda r, z, k=48: [(r * cos(pi * i / k), y, z + r * sin(pi * i / k)) for i in range(k + 1)]
    mesh('dawn', disc(13, -2), [tuple(range(48, -1, -1))], glowing('dawn', '#ff8f34', .8))
    for i in range(17):
        a = pi * (i + .5) / 17
        t = Vector((-sin(a), 0, cos(a))) * (.55 if i % 2 else .9)
        c = Vector((cos(a), 0, sin(a)))
        o = Vector((0, y - .5, -2))
        mesh('ray', [o + c * 4.4 - t * .3, o + c * (12.6 if i % 2 else 11) - t, o + c * (12.6 if i % 2 else 11) + t, o + c * 4.4 + t * .3], [(0, 1, 2, 3)], gold)
    mesh('sun', [(q[0], y - .8, q[2]) for q in disc(4.2, -2)], [tuple(range(48, -1, -1))], glowing('sun', '#ffd79a', 2.2))
    patch('arch', lambda u, v: ((13 + v) * cos(u), y - .9, -2 + (13 + v) * sin(u)), (0, pi), (0, 1.5), 48, 1, gold)
    box('sill', (32, 3, 1.4), (0, y - 1, -2.6), gold)
    for i in range(13):
        box('stair', (24 - i * .7, 1.3, 1.0), (0, y - 14 + i * 1.05, LOW + .5 + i * 1.0), stone)
        box('runner', (7, 1.32, 1.02), (0, y - 14.02 + i * 1.05, LOW + .52 + i * 1.0), red)
    for s in (-1, 1):
        for x in (15.5, 25): lathe('column', [(1.5, LOW), (1.2, LOW + 2), (1.1, 6), (1.8, 8)], 20, stone, True, loc=(s * x, y - 1.5, 0))
        for k in range(3): ball('lamp', (s * 20.3, y - 1.5, -9 + k * 6), .75, warm, 12)
    # Tables under low lamps, and people around them.
    felt, suitcol = pbr('felt', srgb('#0f7a4c'), .9), [pbr('p', srgb(c), .7) for c in ('#17141a', '#2a2430', '#5c1420', '#1c2c4a', '#e6dccb', '#3a2a1c')]
    skin = [pbr('k', srgb(c), .6) for c in ('#c98f6b', '#8a5a3e', '#e0b592', '#5e3b28')]
    for tx, ty in ((-13, 60), (12, 66), (-14, 80), (14, 86), (-12, 101), (13, 105), (-24, 70), (25, 92), (-25, 96), (25, 60)):
        lathe('table', [(1.2, LOW), (1, LOW + 2), (3.3, LOW + 2.4), (3.5, LOW + 2.8), (3.1, LOW + 2.85)], 28, gold, loc=(tx, ty, 0))
        lathe('felt', [(3.1, LOW + 2.8), (.001, LOW + 2.8)], 28, felt, loc=(tx, ty, 0))
        area((tx, ty, LOW + 10), (tx, ty, LOW), 1.6, 420, (1, .82, .55))
        lathe('shade', [(1.7, LOW + 9.6), (.4, LOW + 10.8)], 20, warm, loc=(tx, ty, 0))
        for k in range(rnd.randint(4, 7)):
            a = rnd.uniform(0, 2 * pi)
            px, py, h = tx + 4.4 * cos(a), ty + 4.4 * sin(a), rnd.uniform(3.4, 4.0)
            lathe('person', [(.45, LOW), (.55, LOW + h * .45), (.75, LOW + h * .78), (.3, LOW + h * .86), (.001, LOW + h * .88)], 12, rnd.choice(suitcol), True, loc=(px, py, 0))
            ball('head', (px, py, LOW + h), .42, rnd.choice(skin), 10, scale=(.85, .95, 1.15))
    for x, y, z, k in ((-12.8, 48, 4.6, 1.0), (12.8, 48, 4.6, 1.0), (-11.5, 80, 5.6, 1.0), (11.5, 80, 5.6, 1.0), (-13, 22, 7.6, .8), (13, 22, 7.6, .8), (0, 108, 8.6, 1.0)):
        chandelier(x, y, z, k, gold, bulb, glass)
