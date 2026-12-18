"""WHALE / A07   |   assembly master, seconds @ 24 fps"""

import os
import random
from math import cos, pi, radians, sin
from pathlib import Path

import bmesh
import bpy
from mathutils import Quaternion
from mathutils import Vector as V

root = Path(__file__).resolve().parent
os.chdir(root)
out = root.parent / "交付"
qa = root.parent / "审片"
qa.mkdir(exist_ok=True)
(root / "frames").mkdir(exist_ok=True)
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "WHALE   /   07     •     ASSEMBLY"
sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
use_gpu = False
if os.getenv("ANDROID_DEVICE", "AUTO").upper() != "CPU":
    try:
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type == "OPTIX"
            use_gpu = use_gpu or d.use
    except (TypeError, RuntimeError, ValueError):
        pass
sc.cycles.device = "GPU" if use_gpu else "CPU"
sc.cycles.samples = 8
sc.cycles.use_adaptive_sampling = False
sc.cycles.max_bounces = 3
sc.cycles.diffuse_bounces = 1
sc.cycles.glossy_bounces = 2
sc.cycles.sample_clamp_indirect = 4
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.denoising_use_gpu = use_gpu
sc.cycles.denoising_prefilter = "FAST"
sc.cycles.denoising_quality = "BALANCED"
sc.cycles.use_animated_seed = False
sc.render.use_persistent_data = True
sc.render.film_transparent = True
sc.render.resolution_x = 1920
sc.render.resolution_y = 1080
sc.render.resolution_percentage = 100
sc.render.fps = 24
sc.frame_start = 1
sc.frame_end = 1804
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
sc.render.image_settings.compression = 8
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = 0.05
sc.world = bpy.data.worlds.new("Softbox / 01")
w = sc.world
w.use_nodes = True
nt = w.node_tree
env = nt.nodes.new("ShaderNodeTexEnvironment")
studio = Path(bpy.utils.system_resource("DATAFILES")) / "studiolights/world/studio.exr"
env.image = bpy.data.images.load(str(studio))


def packed_name(image, path):
    # Overwrite the full path buffer before setting the shorter, relative packed name.
    image.filepath_raw = " " * len(image.filepath_raw.encode("utf-8"))
    image.filepath_raw = "//" + path.name


packed_name(env.image, studio)
env.image.pack(data=studio.read_bytes(), data_len=studio.stat().st_size)
nt.links.new(env.outputs[0], nt.nodes.get("Background").inputs[0])
nt.nodes.get("Background").inputs[1].default_value = 0.32


def mat(name, clr, metal=0.0, rough=0.34, wear=0, decal=None, emit=0, coat=0.18):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*clr, 1)
    m.use_nodes = True
    n = m.node_tree.nodes
    l = m.node_tree.links.new
    b = n.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*clr, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.21

    def node(kind, x, y):
        t = n.new("ShaderNode" + kind)
        t.location = (x, y)
        return t

    if emit:
        b.inputs["Emission Color"].default_value = (*clr, 1)
        b.inputs["Emission Strength"].default_value = emit
    col = (*clr, 1)
    if decal:
        img = node("TexImage", -1160, 735)
        img.image = bpy.data.images.load(str(root / (decal + ".png")), check_existing=True)
        decal_path = root / (decal + ".png")
        packed_name(img.image, decal_path)
        img.image.pack(data=decal_path.read_bytes(), data_len=decal_path.stat().st_size)
        img.extension = "CLIP"
        mx = node("MixRGB", -825, 735)
        l(img.outputs["Alpha"], mx.inputs[0])
        mx.inputs[1].default_value = col
        l(img.outputs[0], mx.inputs[2])
        col = mx.outputs[0]
    if wear:
        co = node("TexCoord", -1600, 30)

        def noise(x, y, scale, detail, rough):
            t = node("TexNoise", x, y)
            t.inputs["Scale"].default_value = scale
            t.inputs["Detail"].default_value = detail
            t.inputs["Roughness"].default_value = rough
            l(co.outputs["Object"], t.inputs[0])
            return t.outputs[0]

        tex = noise(-1290, 30, 5.5, 6.7, 0.716)
        roughmap = node("MapRange", -420, 60)
        l(tex, roughmap.inputs[0])
        for i, v in enumerate([0.26, 0.75, max(0.08, rough - 0.105), rough + 0.12], 1):
            roughmap.inputs[i].default_value = v
        l(roughmap.outputs[0], b.inputs["Roughness"])
        micro = noise(-1220, -380, 183, 2, 0.61)
        bump = node("Bump", -230, -210)
        bump.inputs["Strength"].default_value = 0.21
        bump.inputs["Distance"].default_value = 0.0027
        l(micro, bump.inputs["Height"])
        l(bump.outputs[0], b.inputs["Normal"])
        if wear > 1:
            ramp = node("ValToRGB", -895, 307)
            a, z = ramp.color_ramp.elements
            a.position = 0.619
            a.color = (0, 0, 0, 1)
            z.position = 0.639
            z.color = (1, 1, 1, 1)
            l(tex, ramp.inputs[0])
            mx = node("MixRGB", -485, 522)
            l(ramp.outputs[0], mx.inputs[0])
            if type(col) == tuple:
                mx.inputs[1].default_value = col
            else:
                l(col, mx.inputs[1])
            mx.inputs[2].default_value = (0.068, 0.047, 0.033, 1)
            col = mx.outputs[0]
            bm = node("Bump", -63, -476)
            bm.invert = True
            bm.inputs["Strength"].default_value = 0.45
            bm.inputs["Distance"].default_value = 0.002
            l(ramp.outputs[0], bm.inputs["Height"])
            l(bump.outputs[0], bm.inputs["Normal"])
            l(bm.outputs[0], b.inputs["Normal"])
    if type(col) != tuple:
        l(col, b.inputs[0])
    return m


def paint(d=None):
    return mat(
        "Ceramic / " + (d or "tangerine"), (0.94, 0.153, 0.009), 0.29, 0.316, 2, d, coat=0.34
    )


O = paint()
Chest, Num, Crown, Paul, Stripe = [
    paint(x) for x in ("chest", "number", "crown", "pauldron", "stripe")
]
D = mat("Graphite • satin", (0.058, 0.071, 0.092), 0.79, 0.31, 1)
B = mat("Obsidian • anodized", (0.012, 0.018, 0.027), 0.56, 0.32, 1)
K = mat("Elastomer", (0.006, 0.009, 0.014), 0.10, 0.50, 0, coat=0.01)
S = mat("Titanium • brushed", (0.36, 0.374, 0.39), 0.88, 0.264, 1)
A = mat("Aluminum • champagne", (0.62, 0.56, 0.47), 0.80, 0.295, 1)
Art = mat("Arm • hydraulics", (0.62, 0.56, 0.47), 0.80, 0.295, 1, "arm")
Case = mat("Slide • lettering", (0.06, 0.076, 0.098), 0.75, 0.31, 1, "case")
C = mat("Chrome", (0.59, 0.63, 0.66), 0.94, 0.148)
G = mat("Copper • machined", (0.61, 0.265, 0.065), 0.88, 0.266, 1)
I = mat("Bone enamel", (0.77, 0.759, 0.67), 0.37, 0.32, 1)
L = mat("Optic • ion", (0.032, 0.73, 1), 0.19, 0.18, emit=6)
Hot = mat("Optic • core", (0.73, 0.975, 1), 0.05, 0.14, emit=9)
Y = mat("Live • amber", (1, 0.179, 0.01), 0.12, 0.26, emit=4.8)
Glass = mat("Visor • iridium", (0.006, 0.016, 0.028), 0.64, 0.122, 0, coat=0.59)
Wire = mat("Topology • ice", (0.31, 0.803, 1), 0.0, 0.31, emit=2.4)
Wire2 = mat("Topology • gold", (1, 0.555, 0.152), 0.0, 0.31, emit=2.9)
for m in (Wire, Wire2, L, Hot, Y):
    m.cycles.emission_sampling = "NONE"
X = V((1, 0, 0))
U = V((0, 1, 0))
Z = V((0, 0, 1))
zero = V((0, 0, 0))


def coll(n):
    global layer
    layer = bpy.data.collections.new(n)
    sc.collection.children.link(layer)


def obj(name, data=None):
    o = bpy.data.objects.new(name, data)
    layer.objects.link(o)
    return o


def key(o, k, t, val):
    setattr(o, k, val)
    o.keyframe_insert(data_path=k, frame=round(t * 24) + 1)


def tr(o, t, p=None, s=None, q=None):
    if p != None:
        key(o, "location", t, p)
    if s != None:
        key(o, "scale", t, (s, s, s))
    if q != None:
        key(o, "rotation_quaternion", t, q)


def rig(n, p, parent=None):
    o = obj(n)
    o.location = V(p)
    if parent:
        o.parent = parent
        o.location -= V(parent["base"])
    o["base"] = list(p)
    return o


coll("00     //     Controls")
body = rig("01  •  Upper chassis", (0, 0, 2.48))
head = rig("02  •  Gimbal", (0, -0.21, 5.71), body)
grip = rig("03  •  Grasp", (-0.12, -4, 4.64), body)
support = rig("04  •  Support", (0.118, -4.145, 4.111), body)
for t, a, p, r in [
    (0, -15, 5, 0),
    (3.96, -5, 1, -1),
    (4, 0, 0, 0),
    (53, 0, 0, 0),
    (59, -4, 4, 0),
    (61.8, -6, 9, -1),
    (62.7, -12, 4, -1),
    (64.5, -16, 0, 1),
    (66, -15, 0, 1),
    (67.7, 2, 4, 0.4),
    (69, 3, 4, 0),
    (71, -4, 1, 1),
    (73.9, -15, 2, 0),
    (75.125, -16, 2, 0),
]:
    key(head, "rotation_euler", t, (radians(p), radians(r), radians(a)))
for t, a in [
    (0, -7),
    (3.96, 0),
    (4, 0),
    (64.6, 0),
    (66.4, -4),
    (69, 4),
    (70, 4),
    (73.7, -8),
    (75.125, -9),
]:
    key(body, "rotation_euler", t, (0, 0, radians(a)))
for r, p, t0, t1, sweep in [
    (grip, (-0.32, 0.10, 0.98), 42, 47.55, 145),
    (support, (0.04, -0.09, 0.42), 30.85, 34.85, -58),
]:
    base = V(r.location)
    key(r, "location", t0, base + V(p))
    key(r, "location", t1 - 0.8, base + V(p) * 0.82)
    key(r, "location", t1, base)
    key(r, "rotation_euler", t0, (0, radians(-58 if r == support else 0), radians(sweep)))
    key(r, "rotation_euler", t1 - 0.84, (0, radians(-58 if r == support else 0), 0))
parts = []


def group(n, tm, p, offset=(0, 0, 0), dur=0.86, parent=body, spin=0):
    global verts, faces, mats, smooth, uvs, paths, active
    verts = []
    faces = []
    mats = []
    smooth = []
    uvs = []
    paths = []
    active = (n, tm, V(p), V(offset), dur, parent, spin)


def done():
    n, tm, p, offset, dur, parent, spin = active
    m = bpy.data.meshes.new(n)
    m.from_pydata([tuple(v - p) for v in verts], [], faces)
    ml = list(dict.fromkeys(mats))
    for a in ml:
        m.materials.append(a)
    m.polygons.foreach_set("material_index", [ml.index(a) for a in mats])
    m.polygons.foreach_set("use_smooth", smooth)
    if any(uvs):
        layeruv = m.uv_layers.new()
        layeruv.data.foreach_set(
            "uv",
            [v for f, uv in zip(faces, uvs) for pair in (uv or [(0, 0)] * len(f)) for v in pair],
        )
    bm = bmesh.new()
    bm.from_mesh(m)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(m)
    bm.free()
    m.update()
    o = obj(n, m)
    o.parent = parent
    o.rotation_mode = "QUATERNION"
    q = Quaternion(Z, radians(spin))
    ident = Quaternion()
    loc = p - (V(parent["base"]) if parent else zero)
    tr(o, 0, loc, 1, ident)
    tr(o, 3.96, loc, 1, ident)
    start = tm + dur * (0.325 if paths else 0)
    tr(o, 4, loc + offset, 0, q)
    tr(o, start, loc + offset, 0, q)
    tr(o, start + dur * 0.28, loc + offset * 0.64, 1, Quaternion(Z, radians(spin * 0.36)))
    tr(o, tm + dur, loc, 1, ident)
    if paths:
        c = bpy.data.curves.new("Cage   " + n, "CURVE")
        c.dimensions = "3D"
        c.bevel_depth = 0.0042 if tm < 31 or tm > 49 else 0.00325
        c.bevel_resolution = 0
        c.resolution_u = 1
        c.materials.append(Wire if tm not in (4, 58.5, 21.45) else Wire2)
        for path in paths:
            spl = c.splines.new("POLY")
            spl.points.add(len(path) - 1)
            spl.points.foreach_set("co", [a for v in path for a in (*((v - p) * 1.009), 1)])
        u = obj("∿   " + n, c)
        u.parent = parent
        u.rotation_mode = "QUATERNION"
        u.visible_shadow = False
        u.visible_glossy = False
        u.visible_diffuse = False
        tr(u, 0, loc + offset, 0, q)
        tr(u, tm, loc + offset, 0, q)
        tr(u, tm + 0.09, loc + offset, 1, q)
        tr(u, tm + dur * 0.57, loc + offset * 0.64, 1, Quaternion(Z, radians(spin * 0.36)))
        tr(u, tm + dur * 0.86, loc + offset * 0.09, 1, ident)
        tr(u, tm + dur * 0.91, loc, 0, ident)
        key(c, "bevel_factor_end", tm, 0)
        key(c, "bevel_factor_end", tm + dur * 0.43, 1)
        key(c, "bevel_factor_start", tm + dur * 0.5, 0)
        key(c, "bevel_factor_start", tm + dur * 0.895, 1)
    parts.append([n, tm, tm + dur, len(verts), len(paths)])
    return o


def face(f, m, sm=True, uv=None):
    faces.append(f)
    mats.append(m)
    smooth.append(sm)
    uvs.append(uv)


def basis(axis, hint=None):
    z = V(axis).normalized()
    a = V(hint) if hint != None else X if abs(z.x) < 0.92 else U
    v = z.cross(a).normalized()
    u = v.cross(z)
    return u, v, z


def hull(rows, m, wire=0, caps=True, sm=True):
    a = len(verts)
    n = len(rows[0])
    for row in rows:
        verts.extend(row)
    for j in range(len(rows) - 1):
        for i in range(n):
            k = a + j * n + i
            b = a + j * n + (i + 1) % n
            face([k, b, b + n, k + n], m, sm)
    if caps:
        face(list(range(a + n - 1, a - 1, -1)), m, False)
        a += n * (len(rows) - 1)
        face(list(range(a, a + n)), m, False)
    if wire:
        for row in rows[:: max(1, len(rows) // 8)]:
            paths.append(row + [row[0]])
        for i in range(0, n, max(1, n // wire)):
            paths.append([row[i] for row in rows])


def lathe(p, axis, profile, m, n=48, wire=0, hint=None, ratio=1):
    u, v, z = basis(axis, hint)
    p = V(p)
    dirs = [u * cos(i * 2 * pi / n) + v * abs(ratio) * sin(i * 2 * pi / n) for i in range(n)]
    hull(
        [[p + z * d + dr * r for dr in dirs] for d, r in profile], m, wire, caps=ratio > 0, sm=n > 9
    )


def cyl(p, axis, r, h, m, b=None, n=40, wire=0):
    if b == None:
        b = min(0.012, h * 0.19, r * 0.13)
    b = min(b, h * 0.49, r * 0.49)
    t = h / 2
    if b > 0:
        profile = [
            (-t, r - b),
            (-t + b * 0.29, r - b * 0.29),
            (-t + b, r),
            (t - b, r),
            (t - b * 0.29, r - b * 0.29),
            (t, r - b),
        ]
    else:
        profile = [(-t, r), (t, r)]
    lathe(p, axis, profile, m, n, wire)


def rod(a, b, r, m, n=28, wire=0):
    a = V(a)
    b = V(b)
    cyl((a + b) / 2, b - a, r, (b - a).length, m, None, n, wire)


def sphere(p, r, m, wire=0, n=36):
    p = V(p)
    r = V((r, r, r) if type(r) in (int, float) else r)
    hull(
        [
            [
                p
                + V(
                    (
                        cos(i * 2 * pi / n) * cos(t) * r.x,
                        sin(i * 2 * pi / n) * cos(t) * r.y,
                        sin(t) * r.z,
                    )
                )
                for i in range(n)
            ]
            for t in [-1.569 + j * 3.138 / (n // 2) for j in range(n // 2 + 1)]
        ],
        m,
        wire,
    )


def rndrect(w, h, b, n=5):
    b = min(w * 0.499, h * 0.499, b)
    return [
        (
            sx * (w * 0.5 - b) + cos((i + j / n) * pi * 0.5) * b,
            sy * (h * 0.5 - b) + sin((i + j / n) * pi * 0.5) * b,
        )
        for i, (sx, sy) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)])
        for j in range(n + 1)
    ]


def block(p, dims, m, b=0.025, axis=Z, hint=None, wire=0, edge=None):
    p = V(p)
    u, v, z = basis(axis, hint)
    w, h, d = dims
    t = d / 2
    b = min(w * 0.48, h * 0.48, b)
    k = min(b * 0.76, t * 0.8, 0.035) if edge == None else min(b * 0.98, t * 0.91, edge)
    hull(
        [
            [p + z * dz + u * x + v * y for x, y in rndrect(w - 2 * e, h - 2 * e, b - e, 4)]
            for dz, e in [
                (-t, k),
                (-t + 0.293 * k, 0.293 * k),
                (-t + k, 0),
                (t - k, 0),
                (t - 0.293 * k, 0.293 * k),
                (t, k),
            ]
        ],
        m,
        wire,
    )


def tube(points, r, m, n=12, wire=False):
    points = [V(a) for a in points]
    rows = []
    hint = None
    for i, p in enumerate(points):
        u, v, z = basis(points[min(i + 1, len(points) - 1)] - points[max(0, i - 1)], hint)
        hint = u
        rows.append([p + (u * cos(2 * pi * j / n) + v * sin(2 * pi * j / n)) * r for j in range(n)])
    hull(rows, m)
    if wire:
        paths.append(points)


def cable(a, b, c, d, r, m=K, wire=False):
    a, b, c, d = map(V, (a, b, c, d))
    tube(
        [
            a * (1 - t) ** 3 + b * (3 * (1 - t) ** 2 * t) + c * (3 * (1 - t) * t * t) + d * t**3
            for t in (i / 24 for i in range(25))
        ],
        r,
        m,
        16,
        wire,
    )


def ring(p, axis, r, w, m, n=56):
    u, v, z = basis(axis)
    p = V(p)
    lathe(
        p, z, [(w * sin(i * pi / 5), r + w * cos(i * pi / 5)) for i in range(11)], m, n, 0, ratio=-1
    )


def bolt(p, axis, r=0.036):
    p = V(p)
    z = V(axis).normalized()
    cyl(p, z, r * 1.22, 0.018, B, 0.003, 18)
    cyl(p + z * 0.01, z, r, 0.012, S, 0.002, 20)
    cyl(p + z * 0.0165, z, r * 0.52, 0.003, K, 0, 6)


def grid(fn, nu, nv, m, th=0.0, wire=0):
    rows = [[V(fn(i / nu, j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
    for s in range(2 if th else 1):
        start = len(verts)
        for j, row in enumerate(rows):
            for i, p in enumerate(row):
                if s:
                    normal = (
                        (row[min(nu, i + 1)] - row[max(0, i - 1)])
                        .cross(rows[min(nv, j + 1)][i] - rows[max(0, j - 1)][i])
                        .normalized()
                    )
                    p = p - normal * th
                verts.append(p)
        for j in range(nv):
            for i in range(nu):
                k = start + j * (nu + 1) + i
                face(
                    [k, k + 1, k + nu + 2, k + nu + 1],
                    m if not s else D,
                    True,
                    [
                        (i / nu, j / nv),
                        ((i + 1) / nu, j / nv),
                        ((i + 1) / nu, (j + 1) / nv),
                        (i / nu, (j + 1) / nv),
                    ],
                )
        if s:
            size = (nu + 1) * (nv + 1)
            rim = (
                [start + i for i in range(nu)]
                + [start + j * (nu + 1) + nu for j in range(nv)]
                + [start + size - 1 - i for i in range(nu)]
                + [start + (nv - j) * (nu + 1) for j in range(nv)]
            )
            for a, b in zip(rim, rim[1:] + rim[:1]):
                face([a, b, b - size, a - size], D, False)
    if wire:
        for j in range(0, nv + 1, max(1, nv // wire)):
            paths.append(rows[j])
        for i in range(0, nu + 1, max(1, nu // wire)):
            paths.append([row[i] for row in rows])


def trim(fn, w, m, edges=(0, 1, 2, 3)):
    for e in edges:
        tube([fn(*[(t, 0), (1, t), (t, 1), (0, t)][e]) for t in (j / 48 for j in range(49))], w, m)


def tickring(p, z, r, count, length, w, h, m, skip=0):
    u, v, z = basis(z)
    for i in range(count):
        if skip and i % skip == 0:
            continue
        a = i * 2 * pi / count
        d = u * cos(a) + v * sin(a)
        block(p + d * r, (length, w, h), m, min(w * 0.35, 0.008), z, d)


def joint(p, z, r, lit=True, wire=0):
    p = V(p)
    z = V(z).normalized()
    u, v, _ = basis(z)
    for q, t, h, m in [
        (1, -0.165, 0.35, B),
        (0.978, 0.02, 0.066, S),
        (0.918, 0.061, 0.04, D),
        (0.815, 0.082, 0.043, G),
        (0.778, 0.106, 0.055, K),
        (0.705, 0.125, 0.055, S),
        (0.657, 0.156, 0.033, D),
        (0.52, 0.17, 0.027, B),
        (0.46, 0.19, 0.038, A),
        (0.37, 0.218, 0.04, K),
        (0.322, 0.235, 0.035, D),
    ]:
        cyl(p + z * (t * r), z, q * r, h * r, m, 0.018 * r, 56, wire if q == 1 else 0)
    ring(p + z * (0.186 * r), z, 0.518 * r, 0.013 * r, L if lit else G)
    ring(p + z * (0.256 * r), z, 0.263 * r, 0.009 * r, S)
    for i in range(8):
        a = i * pi / 4
        bolt(p + z * (0.08 * r) + (u * cos(a) + v * sin(a)) * (r * 0.875), z, 0.047 * r)
    tickring(p + z * (0.177 * r), z, 0.597 * r, 24, 0.077 * r, 0.024 * r, 0.014 * r, A, 3)
    if lit:
        cyl(p + z * 0.255 * r, z, 0.112 * r, 0.029 * r, L, 0.002, 32)


def piston(a, b, r, wire=0):
    a = V(a)
    b = V(b)
    z = (b - a).normalized()
    v, u, _ = basis(z)
    q = b - a
    for p in [a, b]:
        sphere(p, r * 1.12, D, n=22)
        cyl(p, v, r * 0.72, r * 2.2, G, n=24)
        for s in [-1, 1]:
            bolt(p + v * s * r * 1.098, v * s, r * 0.38)
    rod(a, b, 0.516 * r, C, 28, wire)
    for i, j, rad, m in [
        (0.27, 0.73, 0.895, B),
        (0.237, 0.292, 1.02, S),
        (0.309, 0.325, 1, G),
        (0.35, 0.61, 0.95, D),
        (0.63, 0.665, 0.96, G),
        (0.698, 0.753, 1, S),
        (0.762, 0.79, 0.791, B),
    ]:
        rod(a + q * i, a + q * j, rad * r, m, 28)
    for i in range(5):
        ring(a + q * (0.37 + 0.042 * i), z, r * 0.944, 0.046 * r, K, 28)


coll("01     //     Reactor & spine")
group("Pressure vessel", 4, (0, 0, 3.84), (0, 0, 0), 1.66, spin=32)
prof = [
    (2.57, 0.57),
    (2.6, 0.70),
    (2.71, 0.812),
    (3.03, 0.96),
    (3.45, 1.11),
    (3.98, 1.226),
    (4.35, 1.21),
    (4.56, 1.12),
    (4.79, 0.904),
    (4.9, 0.71),
    (4.94, 0.50),
]
lathe(zero, Z, prof, B, 72, 14, X, 0.72)
done()
group("Cervical mount", 5.24, (0, 0, 4.98), (0, 0, 0.55), 0.9)
for z, r, h, m in [
    (4.9, 0.72, 0.12, D),
    (4.956, 0.683, 0.087, A),
    (5, 0.58, 0.08, B),
    (5.048, 0.5, 0.035, G),
    (5.08, 0.42, 0.07, K),
]:
    cyl(Z * z, Z, r, h, m, n=64, wire=10 if m == D else 0)
for i in range(14):
    d = X * cos(i * pi / 7) + U * sin(i * pi / 7)
    bolt(Z * 4.998 + d * 0.633, Z, 0.026)
done()
for s in [-1, 1]:
    group("Scapular frame", 5.7 + s * 0.13, (s * 1.02, 0, 4.1), (s * 0.7, 0, 0), 1.18)
    cyl((s * 1.06, 0, 4.43), X, 0.458, 0.64, D, 0.052, 56, 10)
    for a, r, m in [(1.21, 0.48, K), (1.26, 0.45, S), (1.32, 0.406, G), (1.39, 0.37, D)]:
        cyl((s * a, 0, 4.43), X, r, 0.074, m)
    sphere((s * 1.008, 0.04, 3.8), (0.295, 0.581, 0.56), D)
    for j in range(3):
        block((s * 1.286, 0.055, 3.8 - 0.104 * j), (0.48, 0.053, 0.036), B, 0.021, s * X, U)
    for j in range(2):
        cable(
            (s * 1.195, 0.24 + j * 0.147, 4.11),
            (s * 1.28, 0.7 + j * 0.25, 3.75),
            (s * 1.12, 0.79 + j * 0.25, 2.505),
            (s * 0.534, 0.54, 2.73),
            0.049 if not j else 0.034,
            K,
            True,
        )
    done()
group("Heat exchanger", 6.31, (0, 0.85, 3.91), (0, 0.78, 0.035), 1.27)
block((0, 0.68, 3.876), (1.69, 1.84, 0.545), D, 0.378, U, X, 8, 0.10)
block((0, 0.934, 3.886), (1.52, 1.56, 0.226), S, 0.273, U, X)
block((0, 1.008, 3.886), (1.437, 1.49, 0.163), B, 0.235, U, X)
for s in [-1, 1]:
    for j in [0, 1]:
        bolt((s * 0.596, 1.1, 3.33 + j * 1.13), U, 0.045)
done()
for j in range(8):
    p = V((0, 1.124, 3.344 + 0.151 * j))
    group("Louvre   %02d" % j, 7.15 + j * 0.149, p, (0, 0.41, 0.06), 0.58)
    for s in [-1, 1]:
        block(
            p + X * (s * 0.342),
            (0.519, 0.136, 0.073),
            G if j in [2, 6] else D,
            0.024,
            Z,
            X,
            4 if j in [0, 7] else 0,
        )
        block(p + X * (s * 0.342) + U * 0.064 + Z * 0.027, (0.513, 0.029, 0.026), A, 0.01)
    done()
group("Bus   /   central", 7.94, (0, 1.18, 3.971), (0, 0.46, 0.07))
block((0, 1.179, 3.942), (0.175, 1.567, 0.117), B, 0.081, U, X)
for j in range(6):
    block((0, 1.241, 4.462 - j * 0.051), (0.087, 0.021, 0.013), Y if j < 3 else S, 0.005, U, X)
for s in [-1, 1]:
    cable(
        (s * 0.88, 0.52, 4.5),
        (s * 1.221, 1.06, 4.16),
        (s * 1.093, 0.93, 3.08),
        (s * 0.5, 0.42, 2.636),
        0.055,
        G,
        True,
    )
done()
group("Lower flange", 8.55, (0, 0, 2.61), (0, 0, -0.53), 1.1)
for h, r, z, m in [
    (0.13, 0.881, 2.737, D),
    (0.069, 0.86, 2.65, A),
    (0.054, 0.809, 2.595, B),
    (0.103, 0.593, 2.51, G),
]:
    cyl(Z * z, Z, r, h, m, n=64, wire=12 if m == D else 0)
tickring(Z * 2.557, Z, 0.728, 18, 0.126, 0.085, 0.048, S)
done()
coll("02     //     Vertebral drive")
group("Bellows", 9.39, (0, 0, 1.995), (0, 0, -0.302), 1.61)
lathe(
    zero,
    Z,
    [(1.45, 0.31), (1.57, 0.394), (1.68, 0.417), (2.35, 0.41), (2.39, 0.55), (2.55, 0.55)],
    K,
    48,
    12,
)
for i in range(10):
    cyl(Z * (1.6 + i * 0.083), Z, 0.459, 0.058, B, 0.023)
for z, r, m in [(2.39, 0.522, D), (2.33, 0.487, G), (1.55, 0.448, S), (1.482, 0.499, G)]:
    cyl(Z * z, Z, r, 0.067, m)
done()
group("Sacral bearing", 10.58, (0, 0, 1.299), (0, 0, -0.58), 1.04, spin=36)
sphere(Z * 1.35, 0.483, D, 10)
for z, r, h, m in [
    (1.18, 0.581, 0.161, B),
    (1.235, 0.615, 0.072, S),
    (1.111, 0.545, 0.075, G),
    (1.073, 0.498, 0.068, K),
]:
    cyl(Z * z, Z, r, h, m)
done()
for j in range(9):
    a = pi * 0.77 - 2 * pi * j / 9
    d = V((sin(a), -cos(a), 0))
    t = Z.cross(d)
    p = d * 0.595 - t * 0.103 + Z * 1.353
    q = d * 0.797 + t * 0.094 + Z * 2.469
    group(
        "Floating actuator  %02d" % (j + 1),
        11.17 + j * 0.465,
        (p + q) * 0.5,
        d * 0.73,
        1.05,
        spin=-13,
    )
    for y in (p, q):
        block(y - d * 0.083, (0.27, 0.20, 0.218), D, 0.047, Z, t)
        bolt(y + d * 0.05, d, 0.041)
    piston(p, q, 0.104, 8)
    done()
for s in [-1, 1]:
    group("Umbilical", 14.83 + s * 0.153, (s * 0.383, 0.827, 1.94), (s * 0.28, 0.5, 0), 1.16)
    for j in range(3):
        cable(
            (s * (0.32 + j * 0.09), 0.56, 1.29),
            (s * (0.353 + j * 0.12), 1.32, 1.3),
            (s * (0.328 + j * 0.174), 1.166, 2.59),
            (s * (0.33 + j * 0.1), 0.62, 2.73),
            0.043,
            K if j != 1 else G,
            True,
        )
    done()
coll("03     //     Pelvic assembly")
group("Pelvis", 15.98, (0, 0, 0.602), (0, 0, -0.98), 1.37, spin=31)
lathe(
    zero,
    Z,
    [(-0.204, 0.401), (-0.172, 0.556), (0.107, 0.751), (0.88, 0.82), (1, 0.746), (1.061, 0.567)],
    D,
    56,
    12,
    X,
    0.81,
)
block((0, -0.51, 0.531), (1.19, 1.088, 0.316), S, 0.203, -U, X, 8, 0.071)
block((0, -0.648, 0.53), (1.044, 0.961, 0.159), B, 0.193, -U, X)
for j in range(5):
    block((0, -0.735, 0.269 + 0.094 * j), (0.46 + j * 0.065, 0.036, 0.056), D, 0.015)
for s in [-1, 1]:
    for j in range(2):
        bolt((s * 0.414, -0.728, 0.229 + j * 0.614), -U, 0.033)
done()
for s in [1, -1]:
    group("Hip coupling", 17.02 - s * 0.208, (s * 0.818, 0, 0.55), (s * 0.73, 0, -0.12), 1.15)
    cyl((s * 0.825, 0, 0.52), X, 0.536, 0.405, B, 0.053, 56, 10)
    joint(V((s * 0.993, 0, 0.52)), X * s, 0.471, False)
    rod((s * 0.84, 0, 0.45), (s * 0.871, -0.051, -0.86), 0.295, B)
    for z in [-0.05, -0.12, -0.27, -0.42]:
        cyl((s * 0.863, -0.05, z), Z, 0.337, 0.042, S)
    done()
    group("Hip   /   saddle", 18.29 - s * 0.196, (s * 1.05, 0, 0.51), (s * 0.742, 0, 0.063), 1.324)

    def hip(u, v):
        a = (u - 0.5) * 2.12 * s
        b = (v - 0.5) * 2.1
        return V(
            (
                s * (0.862 + 0.498 * cos(a) * cos(b)),
                0.624 * sin(a) * cos(b * 0.64),
                0.546 + 0.678 * sin(b),
            )
        )

    grid(hip, 40, 28, Stripe if s == 1 else O, 0.047, 8)
    trim(hip, 0.012, D)
    for u in [0.11, 0.89]:
        for v in [0.14, 0.86]:
            bolt(hip(u, v), s * X, 0.031)
    done()
coll("04     //     Clamshell")
group("Sternum", 20.09, (0, -0.817, 3.805), (0, -0.589, 0.034), 1.03)
block((0, -0.744, 3.838), (0.58, 1.942, 0.289), B, 0.142, -U, X, 6)
for j in range(12):
    z = 2.999 + j * 0.149
    block((0, -0.902, z), (0.44, 0.083, 0.086), A if j in [0, 10] else D, 0.023, -U, X)
    if j > 8:
        block((0, -0.947, z), (0.167, 0.021, 0.016), L, 0.005, -U, X)
done()
for s in [-1, 1]:
    group(
        "Carapace   /   WHALE" if s == -1 else "Carapace   /   07",
        21.45 if s == -1 else 20.9,
        (s * 0.63, -0.82, 3.88),
        (s * 0.51, -0.915, 0.107),
        1.865,
        spin=s * 13,
    )

    def breast(u, v):
        f = u if s == 1 else 1 - u
        a = (v - 0.5) * pi
        arc = sin(pi * v) ** 0.52
        width = 0.628 + 0.465 * arc + 0.152 * (v - 0.4)
        x = 0.083 + 0.179 * (1 - arc) + f * width
        z = 2.854 + 2.041 * v + (0.17 - 0.41 * v) * f**2 + 0.125 * sin(pi * f) * (2 * v - 1)
        y = (
            -0.734
            - 0.352 * arc
            - 0.085 * sin(f * pi)
            + (0.537 + 0.101 * (1 - v)) * f**2
            + 0.119 * (1 - arc)
        )
        return V((s * x, y, z))

    grid(breast, 48, 48, Chest if s == -1 else Num, 0.061, 8)
    trim(breast, 0.016, D)
    for u, v in [(0.079, 0.16), (0.926, 0.215), (0.094, 0.827), (0.882, 0.851), (0.47, 0.057)]:
        p = breast(u, v)
        n = (breast(u + 0.003, v) - p).cross(breast(u, v + 0.003) - p).normalized()
        bolt(p, n, 0.029)
    for u in [0.027, 0.963]:
        tube([breast(u, 0.08 + i * 0.014) for i in range(61)], 0.006, B)
    done()
