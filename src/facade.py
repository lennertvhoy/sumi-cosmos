# Blender (headless) -> render passes of a Sagrada Familia Nativity-style facade.
# usage: blender -b -P src/facade.py -- [OUTDIR] [SCALE]   (SCALE=1 -> 1152x2048, 0.5 -> 576x1024)
import argparse
import math
import os
import random
import sys


def parse_args():
    raw = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser(
        description='Render Sagrada Familia Nativity-style facade passes in headless Blender.'
    )
    parser.add_argument(
        'outdir',
        nargs='?',
        default='./output/passes',
        help='Output directory for 16-bit RGBA render passes. Default: ./output/passes',
    )
    parser.add_argument(
        'scale',
        nargs='?',
        type=float,
        default=1.0,
        help='Resolution scale factor (1.0 -> 1152x2048, 2.0 -> 2304x4096). Default: 1.0',
    )
    return parser.parse_args(raw)


_args = parse_args()

import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

OUT = _args.outdir
SC = _args.scale
os.makedirs(OUT, exist_ok=True)
W, H = int(1152 * SC), int(2048 * SC)
random.seed(7)
np.random.seed(7)


def X(px): return (px - 576) / 100.0
def Z(py): return (1024 - py) / 100.0


# ---- layout (image pixels, y down) ------------------------------------------------
TIP = {'c': 660, 'i': 840, 'o': 960}     # tower tips (balance points of the solids)
BASE_TOWER = 1380                         # towers grow out of the facade top
FAC_TOP, FAC_BOT = 1380, 1900
FAC_HALF = 288                            # central half of the width

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def clear_scene_objects():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def mesh_obj(name, verts, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    return ob


def profile(s):
    # parabolic, spindle-shaped: slight belly low down, parabola up to a needle tip
    return (1 - s) * (1 + 1.5 * s) / 1.0417


def make_tower(name, x, y, zb, zt, rmax, rows, per_row, slot_s, slot_a, s0=0.10, s1=0.78, thick=0.035):
    nth, ns = 144, 300
    s = np.linspace(-0.16, 1, ns + 1)     # shell continues below the base so it stays hidden inside the facade
    th = np.linspace(0, 2 * math.pi, nth, endpoint=False)
    r = np.maximum(rmax * profile(np.maximum(s, 0)), 0.004)
    verts = []
    for i in range(ns + 1):
        for j in range(nth):
            verts.append((x + r[i] * math.sin(th[j]), y - r[i] * math.cos(th[j]), zb + (zt - zb) * s[i]))
    # spiral rows of slots: row k at s_k; slots offset by half-pitch each row, twisted
    row_s = np.linspace(s0, s1, rows)
    pitch = 2 * math.pi / per_row
    faces = []
    for i in range(ns):
        sc = (s[i] + s[i + 1]) / 2
        # nearest row
        k = int(np.argmin(np.abs(row_s - sc)))
        hs = slot_s * (1.0 - 0.45 * (row_s[k] - s0) / (s1 - s0))
        in_row = abs(sc - row_s[k]) < hs
        for j in range(nth):
            thc = th[j] + (th[1] - th[0]) / 2
            hole = False
            if in_row:
                ph = (thc - k * pitch * 0.22) % pitch
                d = min(ph, pitch - ph)
                # slot half width in angle shrinks with height
                if d < slot_a * pitch * (1.0 - 0.3 * (row_s[k] - s0) / (s1 - s0)):
                    hole = True
            if not hole:
                a = i * nth + j
                b = i * nth + (j + 1) % nth
                faces.append((a, b, b + nth, a + nth))
    ob = mesh_obj(name, verts, faces)
    mod = ob.modifiers.new('solid', 'SOLIDIFY')
    mod.thickness = thick
    mod.offset = -1
    return ob


def arch_pts(cx, zb, w, h, n=40):
    pts = []
    for k in range(n + 1):
        u = -1 + 2 * k / n
        pts.append((cx + u * w / 2, zb + h * (1 - u * u)))
    return pts


def prism_from_poly(name, pts_xz, y0, y1):
    bm = bmesh.new()
    vs = [bm.verts.new((px, y0, pz)) for px, pz in pts_xz]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    ve = [v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=ve, vec=(0, y1 - y0, 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    return ob


def boolean_cut(target, cutter):
    m = target.modifiers.new('cut', 'BOOLEAN')
    m.operation = 'DIFFERENCE'
    m.object = cutter
    m.solver = 'EXACT'
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def drip_cloud(name, anchors, lo=0.10, hi=0.42, rad=0.045):
    """melted-candle drips: tapered elongated blobs hanging from anchor points (x,y,z)."""
    bm = bmesh.new()
    for (ax, ay, az) in anchors:
        L = random.uniform(lo, hi)
        r = rad * random.uniform(0.7, 1.4)
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        vs = [v for v in res['verts']]
        for v in vs:
            v.co.x *= r
            v.co.y *= r
            # teardrop: stretch downward, pinch the lower end
            z = v.co.z
            if z < 0:
                k = 1 - 0.65 * (-z)
                v.co.x *= max(k, 0.2)
                v.co.y *= max(k, 0.2)
                v.co.z = z * L / r * 1.0 * r
            else:
                v.co.z = z * r
            v.co += Vector((ax, ay, az))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    return ob


def smooth(ob):
    for p in ob.data.polygons:
        p.use_smooth = True


# ---- build ----------------------------------------------------------------------------
clear_scene_objects()

def vnoise(shape, cells_y, cells_x, seed):
    rng = np.random.default_rng(seed)
    g = rng.random((cells_y + 2, cells_x + 2))
    ys = np.linspace(0, cells_y, shape[0], endpoint=False)
    xs = np.linspace(0, cells_x, shape[1], endpoint=False)
    y0 = np.floor(ys).astype(int); x0 = np.floor(xs).astype(int)
    fy = ys - y0; fx = xs - x0
    fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    a = g[np.ix_(y0, x0)]; b = g[np.ix_(y0, x0 + 1)]
    c = g[np.ix_(y0 + 1, x0)]; d = g[np.ix_(y0 + 1, x0 + 1)]
    top = a + (b - a) * fx[None, :]; bot = c + (d - c) * fx[None, :]
    return top + (bot - top) * fy[:, None]

def fbm(shape, cy, cx, octaves, seed):
    out = np.zeros(shape); amp = 1.0; tot = 0
    for o in range(octaves):
        out += amp * vnoise(shape, cy * 2 ** o, cx * 2 ** o, seed + o); tot += amp; amp *= 0.5
    return out / tot

def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

# towers: outer, inner, centre (Tower of Jesus, behind)
TB = {'o': 1440, 'i': 1330, 'c': 1260}
tower_x = {'o': 232, 'i': 104}
for key, rm, rows, per in (('o', 0.40, 16, 14), ('i', 0.44, 17, 14)):
    for sgn in (-1, 1):
        make_tower('tower_%s%+d' % (key, sgn), X(576 + sgn * tower_x[key]), 0.0,
                   Z(TB[key]), Z(TIP[key]), rm, rows, per, slot_s=0.0155, slot_a=0.40)
make_tower('tower_c', X(576), 1.6, Z(TB['c']), Z(TIP['c']), 0.52, 20, 16, slot_s=0.0145, slot_a=0.40)

# facade: relief heightfield with a stepped parabolic silhouette
res = 0.01
xs = np.arange(-2.92, 2.92, res); zs = np.arange(Z(1905), Z(1240), res)
XX, ZZ = np.meshgrid(xs, zs)
U = XX * 100.0; V = 1024 - ZZ * 100.0
nz = fbm(U.shape, 9, 9, 3, 11)
au = np.abs(U)
top_c = 1440 - 230 * (1 - np.minimum(au / 150.0, 1) ** 2)
top_s = 1470 - 75 * (1 - np.minimum(np.abs(au - 219) / 70.0, 1) ** 2)
top = np.where(au < 150, top_c, top_s) + (nz - 0.5) * 26
mask = (V > top) & (au < 289) & (V < 1900)

depth = np.zeros_like(U)
portals = [(0, 150, 330), (-196, 90, 170), (196, 90, 170)]
rim = np.zeros_like(U)
for (cx, w, h) in portals:
    for k in range(4):
        wk = w - k * 24; hk = h - k * 30
        vt = 1640 - hk * (1 - np.clip((U - cx) / (wk / 2.0), -1, 1) ** 2)
        inside = (np.abs(U - cx) < wk / 2.0) * (V > vt)
        dist = np.where(inside, np.minimum((V - vt), (wk / 2.0 - np.abs(U - cx)) * 1.6), 0)
        depth += 0.26 * sstep(0, 9, dist) * inside
        rim += np.exp(-((V - vt) / 3.2) ** 2) * (np.abs(U - cx) < wk / 2.0) * 0.045
# melted-wax flow: anisotropic noise, strongest below ledges
flow = fbm(U.shape, 3, 30, 2, 31)
flow = sstep(0.42, 0.80, flow)
ledge = sstep(0, 1, 1.0 - np.clip((V - top) / 380.0, 0, 1))
depth -= 0.06 * flow * (0.35 + 0.65 * ledge) * (1 - 0.8 * (depth > 0.05))
depth -= rim
depth += 0.008 * (fbm(U.shape, 40, 40, 2, 51) - 0.5)
depth += 0.04 * (nz - 0.5)

nzv, nxv = U.shape
idx = -np.ones(U.shape, dtype=np.int64)
idx[mask] = np.arange(mask.sum())
vx = XX[mask]; vz = ZZ[mask]; vy = -0.30 - depth[mask] * -1.0   # depth>0 recesses -> larger y (away)
vy = -0.55 + depth[mask]
co = np.stack([vx, vy, vz], axis=1)
f = []
q00 = idx[:-1, :-1]; q01 = idx[:-1, 1:]; q11 = idx[1:, 1:]; q10 = idx[1:, :-1]
ok = (q00 >= 0) & (q01 >= 0) & (q11 >= 0) & (q10 >= 0)
quads = np.stack([q00[ok], q01[ok], q11[ok], q10[ok]], axis=1)
me = bpy.data.meshes.new('facade')
me.vertices.add(len(co)); me.vertices.foreach_set('co', co.ravel())
me.loops.add(len(quads) * 4); me.polygons.add(len(quads))
me.polygons.foreach_set('loop_start', np.arange(0, len(quads) * 4, 4))
me.polygons.foreach_set('loop_total', np.full(len(quads), 4))
me.loops.foreach_set('vertex_index', quads.ravel())
me.update(calc_edges=True)
fac = bpy.data.objects.new('facade', me); scene.collection.objects.link(fac)
sol = fac.modifiers.new('solid', 'SOLIDIFY'); sol.thickness = 0.6; sol.offset = 1

# drips: along portal rims and the silhouette top (teardrop blobs)
anchors = []
for (cx, w, h) in portals:
    for k in range(4):
        wk = w - k * 24; hk = h - k * 30
        for t in np.linspace(-0.92, 0.92, 9):
            u = cx + t * wk / 2.0
            v = 1640 - hk * (1 - t * t)
            anchors.append((X(576 + u) + random.uniform(-0.02, 0.02), -0.55 + 0.14 * (k + 1) - 0.06, Z(v) + 0.02))
for t in np.linspace(-284, 284, 46):
    au_ = abs(t)
    tp = (1440 - 230 * (1 - min(au_ / 150.0, 1) ** 2)) if au_ < 150 else (1470 - 75 * (1 - min(abs(au_ - 219) / 70.0, 1) ** 2))
    anchors.append((X(576 + t) + random.uniform(-0.03, 0.03), -0.58, Z(tp + 16) + 0.0))
drips = drip_cloud('drips', anchors, lo=0.10, hi=0.34, rad=0.028)

# Tree-of-Life cypress above the centre portal
bm = bmesh.new()
for k in range(70):
    t = k / 69.0
    zc = Z(1215) + 1.3 * t - 0.0
    rr = 0.30 * (1 - t) ** 0.8 + 0.02
    for m in range(6):
        a = random.uniform(0, 2 * math.pi)
        r_ = rr * random.uniform(0.2, 1.0)
        rs = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=random.uniform(0.06, 0.13) * (1 - 0.6 * t))
        bmesh.ops.translate(bm, verts=rs['verts'], vec=(r_ * math.cos(a), -0.7 + r_ * math.sin(a) * 0.3, zc))
me2 = bpy.data.meshes.new('cypress'); bm.to_mesh(me2); bm.free()
cyp = bpy.data.objects.new('cypress', me2); scene.collection.objects.link(cyp)

for ob in scene.objects:
    if ob.type == 'MESH':
        smooth(ob)

# ---- camera + render settings ------------------------------------------------------------
cam = bpy.data.cameras.new('cam')
cam.type = 'ORTHO'; cam.ortho_scale = 20.48
cam.clip_start = 1; cam.clip_end = 100
camo = bpy.data.objects.new('cam', cam)
scene.collection.objects.link(camo)
camo.location = (0, -30, 0); camo.rotation_euler = (math.pi / 2, 0, 0)
scene.camera = camo

scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 40
scene.cycles.use_denoising = False
scene.render.resolution_x, scene.render.resolution_y = W, H
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.view_settings.view_transform = 'Raw'
scene.view_settings.look = 'None'
scene.display_settings.display_device = 'sRGB'
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_depth = '16'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.threads_mode = 'AUTO'

# lights/world
world = bpy.data.worlds.new('w'); scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs[0].default_value = (0.30, 0.30, 0.30, 1); bg.inputs[1].default_value = 0.5
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 1.15; sun.angle = 0.2
sunob = bpy.data.objects.new('sun', sun); scene.collection.objects.link(sunob)
sunob.rotation_euler = (math.radians(55), math.radians(12), math.radians(-35))


def override(kind):
    m = bpy.data.materials.new('ov_' + kind); m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    if kind == 'light':
        sh = nt.nodes.new('ShaderNodeBsdfDiffuse'); sh.inputs[0].default_value = (0.8, 0.8, 0.8, 1)
        nt.links.new(sh.outputs[0], out.inputs[0]); return m
    em = nt.nodes.new('ShaderNodeEmission')
    if kind == 'normal':
        g = nt.nodes.new('ShaderNodeNewGeometry')
        vm = nt.nodes.new('ShaderNodeVectorMath'); vm.operation = 'MULTIPLY_ADD'
        vm.inputs[1].default_value = (0.5, 0.5, 0.5); vm.inputs[2].default_value = (0.5, 0.5, 0.5)
        nt.links.new(g.outputs['Normal'], vm.inputs[0]); nt.links.new(vm.outputs[0], em.inputs[0])
    elif kind == 'depth':
        c = nt.nodes.new('ShaderNodeCameraData')
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs[1].default_value = 27.0; mr.inputs[2].default_value = 35.0
        nt.links.new(c.outputs['View Z Depth'], mr.inputs[0])
        cmb = nt.nodes.new('ShaderNodeCombineColor')
        for i in range(3): nt.links.new(mr.outputs[0], cmb.inputs[i])
        nt.links.new(cmb.outputs[0], em.inputs[0])
    elif kind == 'ao':
        ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.7
        ao.samples = 16
        nt.links.new(ao.outputs['Color'], em.inputs[0])
    elif kind == 'id':
        oi = nt.nodes.new('ShaderNodeObjectInfo')
        nt.links.new(oi.outputs['Random'], em.inputs[0])
    elif kind == 'oid':
        oi = nt.nodes.new('ShaderNodeObjectInfo')
        mt = nt.nodes.new('ShaderNodeMath'); mt.operation = 'DIVIDE'; mt.inputs[1].default_value = 8.0
        nt.links.new(oi.outputs['Object Index'], mt.inputs[0])
        cmb = nt.nodes.new('ShaderNodeCombineColor')
        for i in range(3): nt.links.new(mt.outputs[0], cmb.inputs[i])
        nt.links.new(cmb.outputs[0], em.inputs[0])
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


for ob in scene.objects:
    if ob.type == 'MESH':
        ob.pass_index = 1 if ob.name.startswith('tower') else (2 if ob.name == 'facade' else (3 if ob.name == 'drips' else 4))
vl = bpy.context.view_layer
for kind in ('light', 'normal', 'depth', 'ao', 'id', 'oid'):
    vl.material_override = override(kind)
    scene.render.filepath = os.path.join(OUT, kind + '.png')
    scene.cycles.samples = 48 if kind in ('light', 'ao') else 6
    bpy.ops.render.render(write_still=True)
    print('RENDERED', kind)
