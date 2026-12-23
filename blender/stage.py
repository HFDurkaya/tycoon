"""Table, surroundings and card meshes. Lighting is baked from the in-game camera in
three passes so the client can recolour the glow live at no lighting cost:
base light, light from the table's lamps, light from the surroundings' lamps."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import bmesh

RES, SAMPLES = (1024, 32) if FAST else (2048, 160)
EYE = Vector((0, -11.6, 7.0))  # the camera in the game


def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.convert(target='MESH')
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.name = o.data.name = name
    return o


def bake_images(o, passes):
    s = bpy.context.scene
    img = bpy.data.images.new(o.name, RES, RES, float_buffer=True)
    for m in o.data.materials:
        n = m.node_tree.nodes.new('ShaderNodeTexImage')
        n.image = img
        m.node_tree.nodes.active = n
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    for name, setup in passes:
        setup()
        bpy.ops.object.bake(type='COMBINED')
        # Clamp and store as sRGB PNG; pack.py turns these into webp.
        out = bpy.data.images.new('o', RES, RES)
        import numpy as np
        px = np.empty(RES * RES * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        px = np.clip(px, 0, 1)
        rgb = px.reshape(-1, 4)
        rgb[:, :3] = np.where(rgb[:, :3] <= .0031308, rgb[:, :3] * 12.92, 1.055 * np.maximum(rgb[:, :3], 1e-6) ** (1 / 2.4) - .055)
        rgb[:, 3] = 1
        out.colorspace_settings.name = 'Non-Color'
        out.pixels.foreach_set(rgb.ravel())
        out.filepath_raw = os.path.join(CACHE, f'bake_{o.name}_{name}.png')
        out.file_format = 'PNG'
        out.save()
        print('baked', o.name, name)


def card():
    """Rounded card facing +Z with UVs spanning one atlas cell."""
    w, h, r, d, n = .5, .7, .075, .007, 5
    ring = []
    for cx, cy, a0 in ((w - r, h - r, 0), (-w + r, h - r, 90), (-w + r, -h + r, 180), (w - r, -h + r, 270)):
        ring += [(cx + r * cos(math.radians(a0 + 90 * k / n)), cy + r * sin(math.radians(a0 + 90 * k / n))) for k in range(n + 1)]
    N = len(ring)
    vs = [(x, y, d) for x, y in ring] + [(x, y, -d) for x, y in ring]
    fs = [tuple(range(N)), tuple(range(2 * N - 1, N - 1, -1))] + [(i, N + i, N + (i + 1) % N, (i + 1) % N) for i in range(N)]
    o = mesh('card', vs, fs)
    uv = o.data.uv_layers.new()
    for l in o.data.loops:
        x, y, _ = o.data.vertices[l.vertex_index].co
        uv.data[l.index].uv = (x + .5, (y + .7) / 1.4)
    return o


def strip(o, unwanted):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if unwanted(f)], context='FACES')
    bm.to_mesh(o.data)
    bm.free()


def part_with_unseen(o):
    """Moves the faces turned away from the camera, which hardly moves, to an object of
    their own. They still cast shadows in the bake, but the game never downloads them."""
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_mode(type='FACE')
    bm = bmesh.from_edit_mesh(o.data)
    for f in bm.faces:
        f.select_set(f.normal.dot((EYE - f.calc_center_median()).normalized()) < -.15)
    bm.select_flush_mode()
    bmesh.update_edit_mesh(o.data)
    if any(f.select for f in bm.faces):
        bpy.ops.mesh.separate(type='SELECTED')
    bpy.ops.object.mode_set(mode='OBJECT')


def main():
    theme = load_theme()
    reset(SAMPLES)
    top, env, ntable, nenv, gaps = theme.stage()
    top, env = join(top, 'top'), join(env, 'env')
    for objs, name in ((ntable, 'lampsTable'), (nenv, 'lampsAround')):
        for o in objs:
            o.data.materials.clear()
            o.data.materials.append(bpy.data.materials.get(name) or emission(name, (1, 1, 1, 1), 1))
    gaps.data.materials.clear()
    gaps.data.materials.append(emission('gaps', (1, 1, 1, 1), 1))
    gaps.name = gaps.data.name = 'gaps'
    ntable, nenv = join(ntable, 'lampsTable'), join(nenv, 'lampsAround')

    # The table is seen from above, so a planar map spends its texels well.
    uv = top.data.uv_layers.new(name='bake')
    for l in top.data.loops:
        x, y, z = top.data.vertices[l.vertex_index].co
        k = 1 + max(0, -.1 - z) * .06  # fold the underside outwards
        uv.data[l.index].uv = (.5 + x * k / 12.6, .5 + y * k / 12.6)
    strip(env, theme.hidden)
    for o in (top, env):
        part_with_unseen(o)
    bpy.ops.object.select_all(action='DESELECT')
    env.select_set(True)
    bpy.context.view_layer.objects.active = env
    bpy.ops.object.mode_set(mode='EDIT')
    spacing, margin = getattr(theme, 'SEAMS', (.0015, 6))
    bm = bmesh.from_edit_mesh(env.data)
    layer = bm.loops.layers.uv.active
    ready = [layer is not None and any(l[layer].uv.length > 0 for l in f.loops) for f in bm.faces]  # laid out by the theme
    for f, done in zip(bm.faces, ready):
        f.select_set(not done)
    bm.select_flush_mode()
    bmesh.update_edit_mesh(env.data)
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=spacing)
    if any(ready):
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.average_islands_scale()
        bpy.ops.uv.pack_islands(margin=spacing)
    bpy.ops.object.mode_set(mode='OBJECT')

    camera(EYE, (0, .6, .1))
    b = bpy.context.scene.render.bake
    b.view_from = 'ACTIVE_CAMERA'
    b.margin = margin
    power = lambda o: next(n for n in o.data.materials[0].node_tree.nodes if n.type == 'EMISSION').inputs[1]
    own, table, around, under = theme.lights(), power(ntable), power(nenv), power(gaps)

    def only(on, t, e):
        def go():
            own(on)
            table.default_value, around.default_value, under.default_value = t, e, t * .12
        return go
    passes = [('base', only(True, 0, 0)), ('table', only(False, theme.GLOW[0], 0)), ('env', only(False, 0, theme.GLOW[1]))]
    bake_images(top, passes)
    bake_images(env, passes)
    strip(top, lambda f: top.data.materials[f.material_index].name.startswith('print'))  # flat, and in the texture now

    meshes = [top, env, ntable, nenv, gaps, card()]
    if hasattr(theme, 'props'):
        meshes += [join(parts, name) for name, parts in theme.props()]
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:
        o.data.materials.clear()
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'table.glb'), use_selection=True, export_apply=True,
                              export_materials='NONE', export_normals=False, export_yup=False)


main()
