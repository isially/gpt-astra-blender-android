"""Cycles studio, camera interpolation and scene export."""

import json
import time
from math import cos, radians, sin

import bpy
from chassis import Z, coll, key, obj, parts, qa, root, sc
from mathutils import Quaternion
from mathutils import Vector as V
from shots import register

coll("10     //     Studio")


def softbox(n, p, tgt, color, power, w, h):
    data = bpy.data.lights.new(n, "AREA")
    data.shape = "RECTANGLE"
    data.color = color
    data.energy = power
    data.size = w
    data.size_y = h
    o = obj(n, data)
    o.location = p
    o.rotation_euler = (V(tgt) - V(p)).to_track_quat("-Z", "Y").to_euler()
    return data


keylight = softbox("Silk   /   key", (-4.5, -5.4, 10), (0, 0, 4), (1, 0.872, 0.728), 1070, 4.5, 5.6)
rim = softbox("Arctic   /   edge", (3.65, 1.64, 7.6), (0, 0, 4), (0.378, 0.696, 1), 1410, 1.7, 5.3)
warm = softbox(
    "Amber   /   strip", (-2.82, 3.3, 5.06), (0, 0, 4), (1, 0.385, 0.106), 925, 0.87, 6.9
)
fill = softbox(
    "Long   /   fill", (4.24, -5.78, 5.1), (0, -1, 4.5), (0.681, 0.863, 1), 520, 1.2, 5.3
)
low = softbox("Floor   /   bounce", (-4, -2.4, 0.23), (0, 0, 3), (0.471, 0.68, 1), 218, 4, 0.93)
top = softbox("Overhead", (0, 1.1, 10.57), (0, 0, 3.5), (0.835, 0.923, 1), 905, 5, 1.6)
for t, power, col in [
    (0, 1650, (1, 0.36, 0.106)),
    (3.959, 1650, (1, 0.36, 0.106)),
    (4, 925, (1, 0.385, 0.106)),
    (63.6, 925, (1, 0.385, 0.106)),
    (65.25, 2650, (1, 0.43, 0.123)),
    (66.26, 1610, (1, 0.395, 0.106)),
    (75.125, 1960, (1, 0.42, 0.115)),
]:
    key(warm, "energy", t, power)
    key(warm, "color", t, col)
camdata = bpy.data.cameras.new("Variable macro   /   85")
cam = obj("CAM   /   Assembly", camdata)
sc.camera = cam
cam.rotation_mode = "QUATERNION"
camdata.dof.use_dof = True
camdata.dof.aperture_blades = 9
camdata.clip_start = 0.028
for area in bpy.context.screen.areas if bpy.context.screen else []:
    if area.type == "VIEW_3D":
        area.spaces.active.region_3d.view_perspective = "CAMERA"
        area.spaces.active.overlay.show_overlays = False


def camera(target, angle, alt, width, lens=70, focus=0, shift=0, roll=0, ap=1.2):
    a = radians(angle)
    e = radians(alt)
    dr = V((-sin(a) * cos(e), -cos(a) * cos(e), sin(e)))
    dist = width * lens / 36
    cam.location = V(target) + dr * dist
    cam.rotation_quaternion = (-dr).to_track_quat("-Z", "Y") @ Quaternion(Z, radians(roll))
    camdata.lens = lens
    camdata.shift_x = shift
    camdata.dof.focus_distance = dist + focus
    camdata.dof.aperture_fstop = ap


def shot(t, n, *points):
    sc.timeline_markers.new(n, frame=round(t * 24) + 1)
    shots.append((t, n, points))


shots = []
register(shot)


def pose(f):
    t = (f - 1) / 24
    ix = max(i for i, ss in enumerate(shots) if ss[0] <= t + 0.000001)
    t0, _, poses = shots[ix]
    t1 = shots[ix + 1][0] if ix + 1 < len(shots) else 75.166667

    def extend(p):
        return [*p[0], *p[1:], *[70, 0, 0, 0, 1.2][len(p) - 4 :]]

    def point(i):
        return extend(poses[min(len(poses) - 1, max(0, i))])

    x = min(1, max(0, (t - t0) / (t1 - t0)))
    x = (x * 0.66 + 0.34 * (3 * x * x - 2 * x * x * x)) * (len(poses) - 1)
    i = int(x)
    s = x - i

    def interp(a, b, c, d):
        return b + 0.5 * s * (
            (c - a) + s * ((2 * a - 5 * b + 4 * c - d) + s * (3 * b - a - 3 * c + d))
        )

    args = [interp(*y) for y in zip(*[point(j) for j in range(i - 1, i + 3)])]
    camera(args[:3], *args[3:])


def bake():
    q = None
    for f in range(1, 1805):
        pose(f)
        if q and cam.rotation_quaternion.dot(q) < 0:
            cam.rotation_quaternion.negate()
        q = cam.rotation_quaternion.copy()
        for o, ks in (
            (cam, ["location", "rotation_quaternion"]),
            (camdata, ["lens", "shift_x"]),
            (camdata.dof, ["focus_distance", "aperture_fstop"]),
        ):
            for k in ks:
                o.keyframe_insert(data_path=k, frame=f)


def render(f, p):
    sc.frame_set(f)
    pose(f)
    sc.render.filepath = str(p)
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    print("FRAME", f, round(time.perf_counter() - t, 3), flush=True)


def run(args):
    print("Mesh", len(parts), sum(p[3] for p in parts), "verts", flush=True)
    if not args or args[0] not in ("save", "seq", "test"):
        raise ValueError(
            "Use -- save, -- test <scale %> <samples> <seconds...>, or -- seq <samples> <scale %> <first> <last>"
        )
    if args[0] == "save":
        bake()
        sc.frame_end = 1176
        sc.frame_set(571)
        sc.render.filepath = "//frames/"
        sc.cycles.samples = 8
        bpy.context.preferences.filepaths.save_version = 0
        # The default Shading workspace can retain a workstation's Documents folder.
        for screen in bpy.data.screens:
            for area in screen.areas:
                for space in area.spaces:
                    if space.type == "FILE_BROWSER" and space.params:
                        space.params.directory = b" " * max(128, len(space.params.directory))
                        space.params.directory = b"//"
        bpy.ops.wm.save_as_mainfile(
            filepath=str(root / "assembly-study.blend"), compress=True, relative_remap=False
        )
        (root / "parts.json").write_text(json.dumps(parts, indent=1))
        (root / "cuts.json").write_text(json.dumps([(t, n) for t, n, p in shots], indent=1))
    elif args[0] == "test":
        sc.render.resolution_percentage = int(args[1])
        sc.cycles.samples = int(args[2])
        for t in args[3:]:
            render(round(float(t) * 24) + 1, qa / ("p" + t + ".png"))
    elif args[0] == "seq":
        sc.cycles.samples = int(args[1])
        sc.render.resolution_percentage = int(args[2])
        for f in range(int(args[3]), int(args[4]) + 1):
            p = root / "frames" / ("%04d.png" % f)
            if not p.exists():
                render(f, p)
