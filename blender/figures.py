"""The seated figures. Rendered in suit colours for the card faces and exported as
characters.glb for the players around the table."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from math import radians as R

theme = load_theme()


def portraits(part=0, parts=1):
    size = (480, 600)
    # Suits may share an ink, and then share the pictures. A theme that draws its courts flat has none.
    jobs = list(dict.fromkeys([(n, s) for n in ('jack', 'queen', 'king') for s in theme.SUITS] + [('joker', c) for c in theme.JOKERS]))
    for name, col in jobs[part::parts]:
        reset(48, True)
        root = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(root)
        theme.FIGURES[name](theme.materials(col), root)
        root.rotation_euler = (0, 0, R(-16))
        theme.portrait_light(col)
        z = {'jack': 0.05, 'queen': 0.12, 'king': -0.05, 'joker': 0.3}[name]
        camera((0, -13, z + 0.4), (0, 0, z - 0.05), 88 if name != 'joker' else 80)
        render(os.path.join(CACHE, f'court_{name}_{col[1:]}.png'), *size)


def paint(ob, names):
    """Vertex colours for the game. Red marks what glows, unless the theme has PAINT:
    then the colour is the material's own, darkened where light hardly reaches, and
    alpha says 1 plain, 0.5 dyed in the player's colour, 0 glowing (white: in the
    player's colour)."""
    # Every part is one material, so a point takes the name of any face it is in.
    me = ob.data
    name_of = {v: name for f, name in zip(me.polygons, names) for v in f.vertices}
    att = me.color_attributes.new('Color', 'BYTE_COLOR', 'POINT')
    if not hasattr(theme, 'PAINT'):
        for v, name in name_of.items():
            att.data[v].color = (1, 1, 1, 1) if name == 'glow' else (0, 0, 0, 1)
        return
    s = bpy.context.scene
    me.materials.append(pbr('bake', (1, 1, 1, 1)))
    me.color_attributes.active_color = att
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    s.world.light_settings.distance = 1.2
    # Thin details drawn on the skin should not cast a shade on it: take them away meanwhile.
    drawn = [v for v, name in name_of.items() if name in getattr(theme, 'DRAWN', ())]
    for v in drawn: me.vertices[v].co.z += 100
    bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
    for v in drawn: me.vertices[v].co.z -= 100
    for v, name in name_of.items():
        glowing = name in ('glow', 'eyes')
        shade = 1 if glowing or name in getattr(theme, 'DRAWN', ()) else .18 + .82 * att.data[v].color[0]
        att.data[v].color = tuple(c * shade for c in srgb(theme.PAINT[name] or '#ffffff')[:3]) + (0 if glowing else .5 if name == 'dyed' else 1,)
    me.materials.clear()


def export():
    """Low-poly figures: one mesh per character."""
    reset(48)
    for name, build in theme.FIGURES.items():
        root = bpy.data.objects.new('root', None)
        bpy.context.scene.collection.objects.link(root)
        M = theme.materials(theme.JOKERS[0] if theme.JOKERS else None)
        before = set(bpy.data.objects)
        build(M, root)
        parts = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        vs, fs, names = [], [], []
        for o in parts:
            e = o.evaluated_get(deps)
            me = e.to_mesh()
            base = len(vs)
            vs += [o.matrix_world @ v.co for v in me.vertices]
            fs += [tuple(base + i for i in f.vertices) for f in me.polygons]
            names += [o.data.materials[0].name.split('.')[0]] * len(me.polygons)
            e.to_mesh_clear()
        for o in parts + [root]:
            bpy.data.objects.remove(o)
        ob = mesh(name, vs, fs, None, True)
        paint(ob, names)
        ob.hide_render = True  # out of the way of the next one's shading
        d = ob.modifiers.new('d', 'EDGE_SPLIT')
        d.split_angle = R(40)
        print(name, 'faces', len(fs))
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'characters.glb'), export_apply=True, export_materials='NONE',
                              export_vertex_color='ACTIVE', export_texcoords=False, export_yup=True)


what = sys.argv[sys.argv.index('--') + 1:]
for k in (0, 1):
    if f'portraits{k}' in what: portraits(k, 2)
if 'export' in what: export()
