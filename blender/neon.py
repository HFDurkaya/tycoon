"""Neon: a rooftop bar above a rainy city at night. The default theme."""
from busts import *
from cardkit import *
import random

SPADE, HEART, DIAMOND, CLUB, JOKER = '#27e0ff', '#ff2f7e', '#ffb02e', '#3dff8f', '#b875ff'
SUITS = [SPADE, HEART, DIAMOND, CLUB]
JOKERS = [JOKER, '#ff3b3b']
FIGURES = CLASSIC
GLOW = (34, 22)  # power of the table's and the surroundings' lamps in the bake
GROUND = -95
# x, y, width, roof height, facade, sign text, letter size, colour
HEROES = [(-49, 106, 36, 8, 0, 'TYCOON', 6.2, '#ff2f7e'), (52, 112, 32, 5, 2, 'NEON', 7.4, '#27e0ff')]


# ---- figures and cards ----------------------------------------------------

def materials(col):
    c = srgb(col)
    return {
        'skin': pbr('skin', (0.055, 0.06, 0.09, 1), 0.32, 0.2),
        'armor': pbr('armor', (0.018, 0.02, 0.035, 1), 0.24, 0.85),
        'mask': pbr('mask', (0.16, 0.16, 0.22, 1), 0.3, 0.1),
        # Just under clipping, so the suit hue survives; the bloom adds the glow.
        'glow': pbr('glow', (0, 0, 0, 1), 0.6, 0, c, 1.0),
    }


def portrait_light(col):
    world_color((0.25, 0.3, 0.5, 1), 0.16)
    c, alt = srgb(col), srgb('#5a4bff' if col != JOKER else '#27e0ff')
    area((4, 3, 2.5), (0, 0, 0), 2.5, 900, c)
    area((-4.5, 2.5, 1.5), (0, 0, 0), 2.5, 800, alt)
    area((-2.2, -5, 3), (0, 0, 0), 3, 170, (0.8, 0.86, 1))
    area((2.5, -4, -2.5), (0, 0, -0.5), 2, 90, c)


def border(x, y, m, w=.016):
    ring(rrect(.455, .655, .065), rrect(.455 - w, .655 - w, .065 - w), x, y, .01, m)


def card(n, x, y):
    F = font('orbitron', 900)
    if n < 54:
        return face(n, x, y, F, SUITS, JOKERS, border)
    a, b = mat('#7a4dff'), mat('#27e0ff')
    border(x, y, a, .02)
    ring(rrect(.41, .61, .04), rrect(.405, .605, .035), x, y, .01, mat('#6b7396', .6))
    for i in range(-6, 7):  # hex mesh
        for j in range(-6, 7):
            hx, hy = i * .105, j * .121 + (i % 2) * .0605
            if abs(hx) > .34 or abs(hy) > .54 or math.hypot(hx, hy) < .24:
                continue
            ring(hexagon(.054), hexagon(.054 * .86), x + hx, y + hy, .01, mat('#7a4dff', .35 if (i * 7 + j * 3) % 5 else 1))
    for r, m, w in ((.235, b, .018), (.195, a, .01)):
        ring(hexagon(r, pi / 6), hexagon(r - w, pi / 6), x, y, .02, m)
    text('T', x, y - .005, .27, b, F)


# ---- rooftop and table ----------------------------------------------------

def hexes(R, r, gap, z0, z1, m, name, bevel):
    """Hexagonal tiles covering a disc, each a little different in height."""
    vs, fs = [], []
    dx, dy = r * 1.5, r * 3 ** .5
    n = int(R / dx) + 2
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            cx, cy = i * dx, j * dy + (i % 2) * dy / 2
            if math.hypot(cx, cy) > R:
                continue
            b, h = len(vs), z1 - random.random() * .02
            q = r - gap
            tx, ty = random.gauss(0, .018), random.gauss(0, .018)  # tilt catches light
            for rr, z in ((q, z0), (q, h - bevel), (q - bevel, h)):
                vs += [(cx + rr * cos(pi / 3 * k), cy + rr * sin(pi / 3 * k), z + rr * (tx * cos(pi / 3 * k) + ty * sin(pi / 3 * k)) * (z > z0)) for k in range(6)]
            for l in (0, 6):
                fs += [(b + l + k, b + l + (k + 1) % 6, b + l + 6 + (k + 1) % 6, b + l + 6 + k) for k in range(6)]
            fs.append(tuple(b + 12 + k for k in range(6)))
    return mesh(name, vs, fs, m)


def stage():
    random.seed(7)
    metal = pbr('metal', (.05, .055, .08, 1), .3, .9)
    tile = pbr('tile', (.03, .033, .052, 1), .2, .35)
    dark = pbr('dark', (.012, .013, .02, 1), .5, .2)
    floor = pbr('floor', (.035, .037, .055, 1), .17, .2)
    # Every tile gets its own shade and polish.
    t = tile.node_tree
    b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    g = t.nodes.new('ShaderNodeNewGeometry')
    for sock, lo, hi in (('Roughness', .1, .42), ('Base Color', .008, .06)):
        q = t.nodes.new('ShaderNodeMapRange')
        q.inputs[3].default_value, q.inputs[4].default_value = lo, hi
        t.links.new(g.outputs['Random Per Island'], q.inputs[0])
        t.links.new(q.outputs[0], b.inputs[sock])
    # Puddles: noise drives the floor's roughness.
    t = floor.node_tree
    b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    nz, mr = t.nodes.new('ShaderNodeTexNoise'), t.nodes.new('ShaderNodeMapRange')
    nz.inputs['Scale'].default_value = .45
    mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = .42, .6, .05, .5
    t.links.new(nz.outputs[0], mr.inputs[0])
    t.links.new(mr.outputs[0], b.inputs['Roughness'])

    top, env, ntable, nenv = [], [], [], []
    N = emission('neon', (1, 1, 1, 1), 1)

    # Table: glowing under-layer, hex tiles, machined rim with two neon rings.
    top.append(lathe('under', [(5.05, -.1), (.001, -.1)], 96, dark))
    top.append(hexes(4.72, .46, .022, -.09, 0, tile, 'tiles', .02))
    top.append(lathe('rim', [(5.5, -.62), (5.98, -.42), (5.98, -.12), (5.8, .05), (5.72, .09), (5.06, .09), (4.98, .05), (4.98, -.09)], 128, metal))
    # Seen only through the gaps between tiles; the client animates it.
    gaps = lathe('gaps', [(4.95, -.085), (.001, -.085)], 96, N)
    ntable.append(lathe('ring', [(4.86, -.05), (4.9, .03), (4.95, .03), (4.97, -.05)], 128, N))
    ntable.append(lathe('edge', [(5.985, -.23), (6.02, -.26), (5.985, -.29)], 128, N))
    for q in range(4):  # seat consoles on the rim
        a = q * pi / 2
        c = Vector((cos(a), sin(a), 0))
        top.append(box('pad', (.34, 2.6, .07), c * 5.39 + Vector((0, 0, .12)), metal, (0, 0, a), .025))
        ntable.append(box('padline', (.03, 2.2, .02), c * 5.27 + Vector((0, 0, .163)), N, (0, 0, a)))
        for s in (-1, 1):
            a2 = a + s * pi / 4 * .8
            top.append(box('stud', (.3, .12, .05), (5.39 * cos(a2), 5.39 * sin(a2), .1), metal, (0, 0, a2), .015))
    env.append(lathe('leg', [(2.3, FLOOR), (2.3, FLOOR + .2), (1.9, FLOOR + .22), (1.0, -2.6), (1.1, -1.7), (2.2, -1.1), (5.4, -.6)], 48, metal))
    ntable.append(lathe('legring', [(1.02, -2.2), (1.07, -2.15), (1.02, -2.1)], 48, N))
    ntable.append(lathe('footring', [(2.32, FLOOR + .05), (2.37, FLOOR + .08), (2.32, FLOOR + .11)], 64, N))

    # Rooftop floor of bevelled slabs.
    S, H = 2.0, 13
    k = int(H / S)
    for i in range(-k, k + 1):
        for j in range(-k, k + 1):
            if (abs(i) == k and abs(j) == k):
                continue
            env.append(box('slab', (S - .05, S - .05, .2), (i * S, j * S, FLOOR - .1 - random.random() * .012), floor, bevel=.025))
    env.append(box('base', (2 * H + 1, 2 * H + 1, .6), (0, 0, FLOOR - .52), dark))
    # Railing with neon lines, and rooftop clutter behind the far players.
    e = H + .1
    for side in range(4):
        a = side * pi / 2
        c, tn = Vector((cos(a), sin(a), 0)), Vector((-sin(a), cos(a), 0))
        if side == 3:
            continue  # behind the camera
        for i in range(-4, 5):
            env.append(box('post', (.16, .16, 1.5), c * e + tn * i * 3 + Vector((0, 0, FLOOR + .75)), metal, (0, 0, a), .02))
        env.append(box('rail', (.2, 2 * e, .1), c * e + Vector((0, 0, FLOOR + 1.5)), metal, (0, 0, a), .02))
        nenv.append(box('railneon', (.05, 2 * e, .05), c * (e - .12) + Vector((0, 0, FLOOR + 1.42)), N, (0, 0, a)))
        nenv.append(box('floorneon', (.06, 2 * e - 1, .05), c * (e - .4) + Vector((0, 0, FLOOR + .03)), N, (0, 0, a)))
    for x, y, w, d, h in ((-10.6, 10.4, 2.6, 2.2, 2.3), (10.4, 10.8, 3, 1.8, 1.7), (-11.4, 6.6, 1.6, 2, 1.4), (11.5, 7.4, 1.5, 1.7, 2.6), (7.6, 11.6, 1.4, 1.2, 1.1)):
        env.append(box('unit', (w, d, h), (x, y, FLOOR + h / 2), metal, (0, 0, random.uniform(-.1, .1)), .06))
        for i in range(5):
            env.append(box('vent', (w * .8, .06, .07), (x, y - d / 2 - .05, FLOOR + h * (.3 + .13 * i)), dark, bevel=.01))
        nenv.append(box('unitneon', (w * .9, .04, .05), (x, y - d / 2 - .06, FLOOR + h * .93), N))
    # Seat platforms the holograms stand on.
    for x, y in ((-7.6, 0), (7.6, 0), (0, 7.6)):
        env.append(lathe('dais', [(1.25, 0), (1.25, 1.1), (1.1, 1.25), (.95, 1.27), (.001, 1.27)], 40, metal, loc=(x, y, FLOOR)))
        nenv.append(lathe('daisring', [(.98, 1.28), (1.03, 1.3), (1.08, 1.28)], 40, N, loc=(x, y, FLOOR)))
    return top, env, ntable, nenv, gaps


def haze():
    """City haze at the horizon, dark overhead: gives the wet surfaces a gradient."""
    w = bpy.context.scene.world
    w.use_nodes = True
    t = w.node_tree
    bg = next(n for n in t.nodes if n.type == 'BACKGROUND')
    tc, sp, rp = t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeSeparateXYZ'), t.nodes.new('ShaderNodeValToRGB')
    t.links.new(tc.outputs['Generated'], sp.inputs[0])
    t.links.new(sp.outputs[2], rp.inputs[0])
    t.links.new(rp.outputs[0], bg.inputs[0])
    e = rp.color_ramp.elements
    e[0].color, e[1].color, e[1].position = srgb('#c23a9c'), srgb('#0c0c2a'), .75
    m = e.new(.35)
    m.color = srgb('#4a2c9a')


def lights():
    """The theme's own lamps, and a switch for them."""
    haze()
    key = area((0, 1.5, 9), (0, 0, 0), 5, 1, (.75, .82, 1))
    rim = [area((-14, 9, 5), (0, 0, 0), 7, 1, srgb('#ff2f9e')), area((14, 9, 5), (0, 0, 0), 7, 1, srgb('#2f6bff'))]
    bg = next(n for n in bpy.context.scene.world.node_tree.nodes if n.type == 'BACKGROUND')

    def switch(on):
        bg.inputs[1].default_value = 1.1 if on else 0
        key.data.energy = 380 if on else 0
        for x in rim: x.data.energy = 1500 if on else 0
    return switch


def hidden(f):
    """Faces nobody can see, dropped before unwrapping."""
    n, c = f.normal, f.calc_center_median()
    return n.z < -.9 or c.z < FLOOR - .3 or (n.y > .9 and c.y > 5) or (c.z < FLOOR - .02 and abs(n.z) < .1)


# ---- city -----------------------------------------------------------------

def fogged(t, color_socket, strength=1.0):
    """Emission that fades into haze with distance from the camera."""
    n, L = t.nodes.new, t.links.new
    cam, geo, sep = n('ShaderNodeCameraData'), n('ShaderNodeNewGeometry'), n('ShaderNodeSeparateXYZ')
    f = n('ShaderNodeMath'); f.operation = 'MULTIPLY'; f.inputs[1].default_value = -1 / 260
    L(cam.outputs['View Distance'], f.inputs[0])
    ex = n('ShaderNodeMath'); ex.operation = 'EXPONENT'; L(f.outputs[0], ex.inputs[0])
    L(geo.outputs['Position'], sep.inputs[0])
    mr = n('ShaderNodeMapRange'); mr.inputs[1].default_value, mr.inputs[2].default_value = GROUND, 70
    L(sep.outputs[2], mr.inputs[0])
    ramp = n('ShaderNodeValToRGB')
    e = ramp.color_ramp.elements
    e[0].color, e[1].color = srgb('#a02a7c'), srgb('#1a1446')
    m = e.new(.5); m.color = srgb('#4b2182')
    L(mr.outputs[0], ramp.inputs[0])
    haze, glow, mix, out = n('ShaderNodeEmission'), n('ShaderNodeEmission'), n('ShaderNodeMixShader'), n('ShaderNodeOutputMaterial')
    haze.inputs[1].default_value = .5
    glow.inputs[1].default_value = strength
    L(ramp.outputs[0], haze.inputs[0])
    if color_socket: L(color_socket, glow.inputs[0])
    L(ex.outputs[0], mix.inputs[0]); L(haze.outputs[0], mix.inputs[1]); L(glow.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs[0])
    return glow


def facade(name, tint, lit, wx, wz):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    n, L = t.nodes.new, t.links.new

    def math_(op, a, b=None):
        q = n('ShaderNodeMath'); q.operation = op
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: L(v, q.inputs[i])
        return q.outputs[0]
    geo, sep, nor = n('ShaderNodeNewGeometry'), n('ShaderNodeSeparateXYZ'), n('ShaderNodeSeparateXYZ')
    L(geo.outputs['Position'], sep.inputs[0]); L(geo.outputs['Normal'], nor.inputs[0])
    # x + y runs along either wall direction of an axis-aligned tower.
    u, v = math_('DIVIDE', math_('ADD', sep.outputs[0], sep.outputs[1]), wx), math_('DIVIDE', sep.outputs[2], wz)
    cell = n('ShaderNodeCombineXYZ')
    L(math_('FLOOR', u), cell.inputs[0]); L(math_('FLOOR', v), cell.inputs[1]); L(geo.outputs['Random Per Island'], cell.inputs[2])
    rnd = n('ShaderNodeTexWhiteNoise'); L(cell.outputs[0], rnd.inputs[0])
    on = math_('LESS_THAN', rnd.outputs[0], lit)
    fu, fv = math_('FRACT', u), math_('FRACT', v)
    inside = math_('MULTIPLY', math_('MULTIPLY', math_('GREATER_THAN', fu, .22), math_('LESS_THAN', fu, .8)),
                   math_('MULTIPLY', math_('GREATER_THAN', fv, .3), math_('LESS_THAN', fv, .78)))
    wall = math_('LESS_THAN', math_('ABSOLUTE', nor.outputs[2]), .5)
    k = math_('MULTIPLY', math_('MULTIPLY', on, inside), wall)
    ramp = n('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
    e = ramp.color_ramp.elements
    e[0].color, e[1].color = srgb(tint), srgb('#ffd9a0')
    e[1].position = .55
    for p, c in ((.75, '#9fd8ff'), (.92, '#ff5fa8')):
        x = e.new(p); x.color = srgb(c)
    rs = n('ShaderNodeSeparateXYZ'); L(rnd.outputs[1], rs.inputs[0]); L(rs.outputs[1], ramp.inputs[0])
    dim = math_('ADD', math_('MULTIPLY', rs.outputs[2], .8), .25)
    mix = n('ShaderNodeMix'); mix.data_type = 'RGBA'
    A, B = [i for i in mix.inputs if i.type == 'RGBA'][:2]
    A.default_value = (.006, .006, .016, 1)
    L(math_('MULTIPLY', k, dim), mix.inputs[0]); L(ramp.outputs[0], B)
    fogged(t, [o for o in mix.outputs if o.type == 'RGBA'][0], 1.0)
    return m


def sign(col, p=1.6):
    m = bpy.data.materials.new('sign')
    m.use_nodes = True
    m.node_tree.nodes.clear()
    g = fogged(m.node_tree, None, p)
    g.inputs[0].default_value = srgb(col)
    return m


def sky():
    """Night skyline."""
    random.seed(21)
    s = reset(32 if FAST else 96)
    world_color(srgb('#130f33'), 1)
    # Sky: haze at the horizon fading to deep indigo.
    t = s.world.node_tree
    bg = next(n for n in t.nodes if n.type == 'BACKGROUND')
    tc, sp, rp = t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeSeparateXYZ'), t.nodes.new('ShaderNodeValToRGB')
    t.links.new(tc.outputs['Generated'], sp.inputs[0]); t.links.new(sp.outputs[2], rp.inputs[0]); t.links.new(rp.outputs[0], bg.inputs[0])
    e = rp.color_ramp.elements
    e[0].color, e[1].color, e[1].position = srgb('#5a2a8c'), srgb('#0a0a22'), .4
    F = font('orbitron', 900)

    mats = [facade('f0', '#27e0ff', .32, 2.2, 3.2), facade('f1', '#ffb86b', .42, 1.7, 2.8), facade('f2', '#c06bff', .26, 3.2, 2.4), facade('f3', '#ff7ab8', .36, 1.4, 3.6)]
    cols = ['#27e0ff', '#ff2f7e', '#b875ff', '#ffb02e', '#3dff8f']
    signs = {c: sign(c) for c in cols}
    towers = [([], []) for _ in mats]

    def tower(k, x, y, w, d, z0, z1):
        vs, fs = towers[k]
        b = len(vs)
        vs += [(x + sx * w / 2, y + sy * d / 2, z) for z in (z0, z1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        fs += [(b, b + 1, b + 5, b + 4), (b + 1, b + 2, b + 6, b + 5), (b + 2, b + 3, b + 7, b + 6), (b + 3, b, b + 4, b + 7), (b + 4, b + 5, b + 6, b + 7)]

    words = ['NEON', 'TYCOON', 'RAMEN', 'SYNTH', 'VOLT', 'KAIRO', 'HOTEL', 'ZERO', 'ARCADE', 'NOVA', '24H', 'REVOLT']
    for i in range(-16, 17):
        for j in range(1, 24):
            x, y = i * 26 + random.uniform(-3, 3), j * 26 + random.uniform(-3, 3)
            if j < 2 and abs(i) < 2: continue
            k, w, d = random.randrange(4), random.uniform(11, 19), random.uniform(11, 19)
            far = min(1, y / 420)
            top = GROUND + random.uniform(30, 78) + (random.random() ** 5) * 95 + far * 22
            if j < 3: top = min(top, -50 + random.uniform(-14, 8))  # anything this close would loom
            elif any(abs(x - hx) < 34 and y < hy + 12 for hx, hy, *_ in HEROES): top = min(top, -30 + random.uniform(-8, 4))
            tower(k, x, y, w, d, GROUND, top)
            if random.random() < .5: tower(k, x + random.uniform(-2, 2), y, w * .6, d * .6, top, top + random.uniform(4, 16))
            if random.random() < .3:
                c = random.choice(cols)
                box('mast', (.4, .4, 14), (x, y, top + 7), signs['#ff2f7e'])
            if y < 330 and random.random() < .5:
                c = random.choice(cols)
                fy = y - d / 2 - .4
                r = random.random()
                if r < .35:  # vertical strips up the facade
                    for q in (-.42, .42): box('strip', (.5, .3, (top - GROUND) * .5), (x + q * w, fy, top - (top - GROUND) * .27), signs[c])
                elif r < .6:
                    box('crown', (w + .8, d + .8, .8), (x, y, top - 1.5), signs[c])
                else:
                    cu = bpy.data.curves.new('t', 'FONT')
                    cu.body, cu.font, cu.align_x, cu.align_y = random.choice(words), F, 'CENTER', 'CENTER'
                    cu.size = min(5.5, w * 1.15 / len(cu.body) * 1.1)
                    cu.materials.append(signs[c])
                    o = bpy.data.objects.new('t', cu)
                    s.collection.objects.link(o)
                    o.location, o.rotation_euler = (x, fy, top - random.uniform(5, 16)), (math.pi / 2, 0, 0)
    for hx, hy, w, top, k, word, size, c in HEROES:
        tower(k, hx, hy, w, 18, GROUND, top)
        fy = hy - 9.5
        for z in (top - .5, top - 10.5): box('frame', (w + .6, .5, .5), (hx, fy, z), signs[c])
        for q in (-.5, .5): box('frame', (.5, .5, 60), (hx + q * w, fy, top - 30), signs[c])
        cu = bpy.data.curves.new('t', 'FONT')
        cu.body, cu.font, cu.align_x, cu.align_y, cu.size = word, F, 'CENTER', 'CENTER', size
        cu.materials.append(sign(c, 2.2))
        o = bpy.data.objects.new('t', cu)
        s.collection.objects.link(o)
        o.location, o.rotation_euler = (hx, fy - .3, top - 5.5), (math.pi / 2, 0, 0)
    for (vs, fs), m in zip(towers, mats):
        mesh('towers', vs, fs, m)
    # Streets: streams of traffic between the blocks.
    mesh('ground', [(-500, -50, GROUND), (500, -50, GROUND), (500, 700, GROUND), (-500, 700, GROUND)], [(0, 1, 2, 3)], sign('#1a0f2c', 1))
    for i in range(-16, 17):
        for q, c in ((-1.6, '#ffb02e'), (1.6, '#ff2f7e')):
            box('road', (.9, 640, .3), (i * 26 + 13 + q, 330, GROUND + 1), signs[c])
    for j in range(0, 24):
        for q, c in ((-1.6, '#27e0ff'), (1.6, '#ffb02e')):
            box('road', (900, .9, .3), (0, j * 26 + 13 + q, GROUND + 1), signs[c])
