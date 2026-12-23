"""Helpers shared by the asset scripts. Run them with `npm run assets`.

THEME picks the look: neon.py, dunes.py and so on describe one theme each, and
stage.py, figures.py, cards.py and sky.py turn that into files for the game."""
import bpy, importlib, math, os, sys
from math import cos, pi, sin
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THEME = os.environ.get('THEME', 'neon')
FAST = 'fast' in sys.argv  # rough and quick, for trying things out
OUT = os.path.join(ROOT, 'client', 'assets', THEME)
CACHE = os.path.join(ROOT, '.cache', THEME)
FONTS = os.path.join(ROOT, 'node_modules', '@fontsource')
os.makedirs(OUT, exist_ok=True)
os.makedirs(CACHE, exist_ok=True)

FLOOR = -3.4  # height of the ground around the table, whose top is at 0


def load_theme():
    return importlib.import_module(THEME)


def font(name, weight):
    return bpy.data.fonts.load(os.path.join(FONTS, f'{name}/files/{name}-latin-{weight}-normal.woff'), check_existing=True)


def srgb(hexcol, a=1.0):
    c = [int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (a,)


def reset(samples=64, transparent=False, exposure_view='Standard'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    bpy.ops.preferences.addon_enable(module='cycles')
    prefs = bpy.context.preferences.addons['cycles'].preferences
    s.cycles.device = 'CPU'
    for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL'):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == kind]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == kind
            s.cycles.device = 'GPU'
            s.cycles.denoising_use_gpu = True
            break
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.render.use_persistent_data = True
    s.render.film_transparent = transparent
    s.view_settings.view_transform = exposure_view
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    w = bpy.data.worlds.new('w')
    s.world = w
    return s


def world_color(col, strength):
    w = bpy.context.scene.world
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = col
    bg.inputs[1].default_value = strength


def pbr(name, color, rough=0.4, metal=0.0, emit=None, power=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = color
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = emit
        b.inputs['Emission Strength'].default_value = power
    return m


def emission(name, color, power=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    e = t.nodes.new('ShaderNodeEmission')
    e.inputs[0].default_value = color
    e.inputs[1].default_value = power
    o = t.nodes.new('ShaderNodeOutputMaterial')
    t.links.new(e.outputs[0], o.inputs[0])
    return m


def mesh(name, verts, faces, mat=None, smooth=False, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if mat:
        me.materials.append(mat)
    if smooth:
        me.shade_smooth()
    if parent:
        o.parent = parent
    return o


def patch(name, fn, u, v, nu, nv, mat, thick=0.0, smooth=True, parent=None):
    """Grid surface from fn(u, v) -> (x, y, z), optionally given thickness."""
    vs = [fn(u[0] + (u[1] - u[0]) * i / nu, v[0] + (v[1] - v[0]) * j / nv)
          for j in range(nv + 1) for i in range(nu + 1)]
    fs = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i)
          for j in range(nv) for i in range(nu)]
    o = mesh(name, vs, fs, mat, smooth, parent)
    if thick:
        m = o.modifiers.new('s', 'SOLIDIFY')
        m.thickness = thick
        m.offset = 1
    return o


def lathe(name, profile, seg, mat, smooth=False, rot=0.0, parent=None, loc=(0, 0, 0)):
    """Revolves [(radius, z), ...] around Z."""
    vs, fs = [], []
    for r, z in profile:
        for i in range(seg):
            a = rot + 2 * math.pi * i / seg
            vs.append((loc[0] + r * math.cos(a), loc[1] + r * math.sin(a), loc[2] + z))
    for j in range(len(profile) - 1):
        for i in range(seg):
            k = (i + 1) % seg
            fs.append((j * seg + i, j * seg + k, (j + 1) * seg + k, (j + 1) * seg + i))
    return mesh(name, vs, fs, mat, smooth, parent)


def box(name, size, loc, mat, rot=(0, 0, 0), bevel=0.0, parent=None):
    x, y, z = (s / 2 for s in size)
    vs = [(sx * x, sy * y, sz * z) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
    fs = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    o = mesh(name, vs, fs, mat, parent=parent)
    o.location, o.rotation_euler = loc, rot
    if bevel:
        b = o.modifiers.new('b', 'BEVEL')
        b.width, b.segments = bevel, 2
    return o


def tube(name, pts, radii, mat, seg=8, parent=None):
    """Tapered tube through pts, capped at both ends."""
    pts = [Vector(p) for p in pts]
    vs, fs = [], []
    side = Vector((0, 1, 0))
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = d.cross(side)
        a = a.normalized() if a.length > 1e-4 else Vector((1, 0, 0))
        b = d.cross(a).normalized()
        for k in range(seg):
            t = 2 * math.pi * k / seg
            vs.append(p + (a * math.cos(t) + b * math.sin(t)) * radii[i])
    for i in range(len(pts) - 1):
        for k in range(seg):
            n = (k + 1) % seg
            fs.append((i * seg + k, i * seg + n, (i + 1) * seg + n, (i + 1) * seg + k))
    fs += [tuple(range(seg)), tuple(range((len(pts) - 1) * seg, len(pts) * seg))]
    return mesh(name, vs, fs, mat, True, parent)


def ball(name, loc, r, mat, seg=16, parent=None, scale=(1, 1, 1)):
    def f(u, v):
        return (loc[0] + r * scale[0] * math.cos(v) * math.cos(u),
                loc[1] + r * scale[1] * math.cos(v) * math.sin(u), loc[2] + r * scale[2] * math.sin(v))
    return patch(name, f, (0, 2 * math.pi), (-math.pi / 2, math.pi / 2), seg, seg // 2, mat, parent=parent)


def block(x, y, w, d, z0, z1, lean, m, turn=0.0):
    """Four-sided block whose walls lean inwards."""
    ca, sa, vs = cos(turn), sin(turn), []
    for z, k in ((z0, 0), (z1, lean)):
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            px, py = sx * (w / 2 - k), sy * (d / 2 - k)
            vs.append((x + px * ca - py * sa, y + px * sa + py * ca, z))
    return mesh('block', vs, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], m)


def slab(vs, fs, outline, gap, z0, z1, bevel):
    """Adds a bevelled tile in the shape of outline (counter-clockwise points), shrunk by gap."""
    n = len(outline)
    P = [Vector(p) for p in outline]

    def shrunk(by):
        out = []
        for i in range(n):
            a, b = (P[i] - P[i - 1]).normalized(), (P[(i + 1) % n] - P[i]).normalized()
            na, nb = Vector((-a.y, a.x)), Vector((-b.y, b.x))
            m = na + nb
            k = min(by / max(.12, m.length_squared / 2), by * 7)
            out.append(P[i] + m * k)
        return out
    b = len(vs)
    for shape, z in ((shrunk(gap), z0), (shrunk(gap), z1 - bevel), (shrunk(gap + bevel), z1)):
        vs += [(q.x, q.y, z) for q in shape]
    for l in (0, n):
        fs += [(b + l + k, b + l + (k + 1) % n, b + l + n + (k + 1) % n, b + l + n + k) for k in range(n)]
    fs.append(tuple(b + 2 * n + k for k in range(n)))


def area(loc, target, size, power, color):
    l = bpy.data.lights.new('a', 'AREA')
    l.energy, l.size, l.color = power, size, color[:3]
    o = bpy.data.objects.new('a', l)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def camera(loc, target, lens=50, ortho=None):
    c = bpy.data.cameras.new('c')
    c.lens = lens
    if ortho:
        c.type, c.ortho_scale = 'ORTHO', ortho
    o = bpy.data.objects.new('c', c)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = o
    return o


def render(path, w, h):
    r = bpy.context.scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.filepath = path
    bpy.ops.render.render(write_still=True)


class Nodes:
    """Shorthand for writing shader node trees as expressions."""

    def __init__(self, tree, clear=True):
        self.t = tree
        if clear:
            tree.nodes.clear()

    def node(self, kind, out=0, **props):
        inputs = props.pop('i', {})
        n = self.t.nodes.new('ShaderNode' + kind)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in inputs.items():
            self.put(v, n.inputs[k])
        return n if out is None else n.outputs[out]

    def put(self, v, socket):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, socket)
        elif v is not None:
            socket.default_value = v

    def math(self, op, *args, clamp=False):
        return self.node('Math', operation=op, use_clamp=clamp, i=dict(enumerate(args)))

    def add(self, a, b): return self.math('ADD', a, b)
    def sub(self, a, b): return self.math('SUBTRACT', a, b)
    def mul(self, a, b): return self.math('MULTIPLY', a, b)
    def pow(self, a, b): return self.math('POWER', a, b)

    def step(self, a, b, x):
        """Smooth 0..1 as x goes from a to b."""
        return self.node('MapRange', interpolation_type='SMOOTHSTEP', i={0: x, 1: a, 2: b, 3: 0.0, 4: 1.0})

    def split(self, v):
        n = self.node('SeparateXYZ', None, i={0: v})
        return n.outputs[0], n.outputs[1], n.outputs[2]

    def join(self, x, y, z): return self.node('CombineXYZ', i={0: x, 1: y, 2: z})
    def dot(self, a, b): return self.node('VectorMath', 'Value', operation='DOT_PRODUCT', i={0: a, 1: b})
    def scale(self, v, s): return self.node('VectorMath', operation='SCALE', i={0: v, 'Scale': s})

    def mix(self, f, a, b, mode='MIX'):
        n = self.node('Mix', None, data_type='RGBA', blend_type=mode)
        colors = [s for s in n.inputs if s.type == 'RGBA']
        self.put(f, n.inputs[0])
        self.put(a, colors[0])
        self.put(b, colors[1])
        return next(s for s in n.outputs if s.type == 'RGBA')

    def ramp(self, f, *stops):
        n = self.node('ValToRGB', None, i={0: f})
        e = n.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for el, (p, c) in zip(e, stops):
            el.position, el.color = p, c if not isinstance(c, str) else srgb(c)
        return n.outputs[0]

    def noise(self, v, scale, detail=3.0, rough=.5):
        return self.node('TexNoise', i={'Vector': v, 'Scale': scale, 'Detail': detail, 'Roughness': rough})

    def emit(self, color, power=1.0): return self.node('Emission', i={0: color, 1: power})
    def blend(self, f, a, b): return self.node('MixShader', i={0: f, 1: a, 2: b})
    def surface(self, s): self.put(s, self.node('OutputMaterial', None).inputs[0])


def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, Nodes(m.node_tree)
