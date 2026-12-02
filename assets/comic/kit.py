# What the small comic models share (assets/ufo, nailgun, boxingring), on top of the K2PL tank's builder and painter:
# unwrapping, the cel-shaded coat with its ink and edge strokes, the checks every brief has, previews, the FBX and its check.
# 1 stud = 0.28 m; Blender's (x, y, z) is (-x, z, y) in Roblox.
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", d) for d in ("redcoupe", "k2pl", "bike")]
from k2pl_model import (Part, STUD, X, Y, Z, basis, box, circle, cull, cyl, hexc, lathe, loft, obox, outline, prism,  # noqa: E402,F401
                        select, slate, to_object, tris, tube)
from k2pl_paint import Canvas, bake_ao, lift, material, noise3, save_image, uv_islands  # noqa: E402,F401
from k2pl import bounds, check_zfight, joined, tree, world  # noqa: E402,F401
from red_coupe import clean, finish, placed  # noqa: E402,F401

INK = hexc("#0B0D0F")


def mix(a, b, t):
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


def unwrap(objs, scale=lambda o, faces: 1.0, margin=0.0022, shape="CONCAVE"):
    """Smart projection at one texel density, islands grown or shrunk by `scale`, packed."""
    bpy.context.scene.tool_settings.use_uv_select_sync = True
    select(objs)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, scale_to_bounds=False)
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        uv = bm.loops.layers.uv["UVMap"]
        for isl in uv_islands(bm, uv):
            k = scale(o, isl)
            loops = [lp for f in isl for lp in f.loops]
            c = sum((lp[uv].uv for lp in loops), V((0, 0))) / len(loops)
            for lp in loops:
                lp[uv].uv = c + (lp[uv].uv - c) * k
        bm.to_mesh(o.data)
        bm.free()
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=margin, shape_method=shape)
    bpy.ops.object.mode_set(mode="OBJECT")


class Paint(Canvas):
    """colors by material; cut(a, b): an edge between these two points is none (a seam of copies); plain: tags left alone."""

    def __init__(self, objs, ao, colors, cut=lambda a, b: False, plain=()):
        super().__init__(objs, ao)
        self.colors, self.cut, self.plain = colors, cut, plain
        self.calm = np.isin(self.tag, list(plain))

    def flat(self, *tags):
        """These faces are toned by their own normals, not by the smoothed ones."""
        fn = np.array([o.data.polygons[i].normal[:] for o, i in self.faces])
        m = np.isin(self.tag, tags)
        self.N[m] = fn[self.fid[m]]

    def coat(self, up=1.24, down=0.64, top=0.55, low=-0.30):
        self.rgb = np.array(self.colors)[self.mat]
        z = self.N[:, 2]
        self.rgb *= np.where(self.calm, 1.0, np.where(z > top, up, np.where(z < low, down, 1.0)))[:, None]
        self.rgb = np.clip(self.rgb, 0, 1)
        self.base = self.rgb.copy()

    def put(self, k, col, a=1.0):
        k = np.flatnonzero(k) if np.asarray(k).dtype == bool else k
        col = lift(self.base[k], col) if np.isscalar(col) else np.asarray(col)
        self.rgb[k] += (col - self.rgb[k]) * a

    def rivet(self, sel, at, r, up=1.6):
        """A bolt head at a 3D point, on the texels `sel`."""
        k = np.flatnonzero(sel)
        d = np.linalg.norm(self.P[k] - np.asarray(at), axis=1)
        self.rgb[k[d < r]] = INK
        g = k[np.linalg.norm(self.P[k] - np.asarray(at) - np.array((0.2, 0.2, 0.3)) * r, axis=1) < r * 0.55]
        self.rgb[g] = np.clip(self.base[g] * up + 0.06, 0, 1)

    def edges(self, ink=0.02, pale=0.016, rough=2.2, glint=1.6, skip=(), chamfer=0.8):
        """Light strokes on convex edges (broken up, as if by hand), ink where a plate stands on another one or ends."""
        dash = noise3(self.P * rough, 31) > -0.40
        up = np.clip(self.base * glint + 0.09, 0, 1)
        k = np.flatnonzero((self.ch == 1) & dash & (self.N[:, 2] > -0.6) & ~self.calm)
        self.rgb[k] += (up[k] - self.rgb[k]) * chamfer
        fi = 0
        for o in dict.fromkeys(f[0] for f in self.faces):
            bm = bmesh.new()
            bm.from_mesh(o.data)
            lc = bm.faces.layers.int["Chamfer"]
            off = o.location
            for f in bm.faces:
                t, tag, ch = self.of(fi), self.ftag[fi], self.fch[fi]
                fi += 1
                if not len(t) or tag in self.plain or tag in skip:
                    continue
                P = self.P[t]
                for e in f.edges:
                    a, b = (np.array(v.co + off) for v in e.verts)
                    if self.cut(a, b):
                        continue
                    d = b - a
                    s = np.clip(((P - a) @ d) / max(d @ d, 1e-12), 0, 1)
                    dist = np.linalg.norm(P - a - s[:, None] * d, axis=1)
                    turn = e.calc_face_angle_signed(0) if len(e.link_faces) == 2 else -9
                    if turn < -0.5 and (turn != -9 or not ch):
                        self.rgb[t[dist < (ink if turn != -9 else ink * 0.8)]] = INK
                    elif turn > 0.5 and not ch and not any(g[lc] for g in e.link_faces):
                        m = t[(dist < pale) & dash[t] & (self.N[t, 2] > -0.6)]
                        self.rgb[m] += (up[m] - self.rgb[m]) * 0.7
            bm.free()

    def shade(self, far=0.52, dark=0.72, pitch=0.11, deep=0.25, near=0.33):
        """Hard ambient shadow, hatched where it is deep; ink in the creases."""
        m = ~self.calm & (self.far < far) & (self.N[:, 2] > -0.25)
        self.rgb[m] *= dark
        if pitch:
            hatch = np.mod(self.P @ np.array([1.0, 1.0, 1.25]), pitch) < pitch * 0.3
            self.rgb[~self.calm & (self.far < far - deep) & hatch] *= 0.55
        self.rgb[~self.calm & (self.near < near)] = INK

    def image_alpha(self, alpha):
        img, keep = self.image(), self.rgb
        self.rgb = np.repeat(alpha[:, None], 3, 1)
        img[..., 3] = self.image()[..., 0]
        self.rgb = keep
        return img


# ---------------------------------------------------------------- scene
def scene(name):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = "METRIC", 1.0
    coll, work = bpy.data.collections.new(name), bpy.data.collections.new("Work")  # (what is painted, before it is copied)
    sc.collection.children.link(coll)
    sc.collection.children.link(work)
    return coll, work


def drop(work):
    for o in list(work.objects):
        bpy.data.objects.remove(o)
    bpy.data.collections.remove(work)
    bpy.context.view_layer.update()


def neon(name, col):
    return material(name, col=hexc(col), emit=1.0)


def check(ob, outlines, body, total, pivots=None, biggest=10000, zfight=True):
    """What every brief's checklist has. body and total: the allowed numbers of triangles."""
    print("---- checks")
    bpy.context.view_layer.update()
    pivots = pivots or {}
    count = {n: tris(o) for n, o in ob.items()}
    for n, o in ob.items():
        print(f"{n:30} {count[n]:5}  pivot {tuple(round(c, 4) for c in o.location)}")
        assert count[n] < biggest, n
        assert (o.location - V(pivots.get(n, (0, 0, 0)))).length < 1e-6 and o.scale == V((1, 1, 1)) and tuple(o.rotation_euler) == (0, 0, 0), (n, "transform")
        assert not o.modifiers and len(o.data.materials) == 1, n
        bm = bmesh.new()
        bm.from_mesh(o.data)
        assert all(len(f.verts) <= 4 for f in bm.faces), (n, "n-gon")
        assert all(f.calc_area() > 1e-9 for f in bm.faces), (n, "sliver")
        assert all(v.link_faces for v in bm.verts), (n, "loose vertex")
        k = len(bm.verts)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-5)
        assert n in outlines or len(bm.verts) == k, (n, "double vertices", k - len(bm.verts))
        bm.free()
    b = sum(k for n, k in count.items() if n not in outlines)
    print("without outline", b, "with", sum(count.values()))
    assert body[0] <= b <= body[1] and sum(count.values()) <= total, "budget"
    lo, hi = bounds([o for n, o in ob.items() if n not in outlines])
    print("size", [round(c, 3) for c in hi - lo], "from", [round(c, 3) for c in lo], "to", [round(c, 3) for c in hi],
          "studs", [round(c / STUD, 2) for c in hi - lo])
    if zfight:
        check_zfight([o for n, o in ob.items() if n not in outlines])
    return lo, hi


# ---------------------------------------------------------------- previews, export
def preview(here, views, only=(), ground=None, clip=0.01, stand=None, res=(1600, 1000)):
    """views: (name, camera, looks at, focal length). stand: where a 1.7 m block stands, for scale."""
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = res
    w = bpy.data.worlds.new("Preview")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.62, 0.74, 0.88, 1), 0.95
    coll = bpy.data.collections.new("Preview")
    sc.collection.children.link(coll)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.rotation_euler = 2.2, (math.radians(38), 0, math.radians(38))
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.clip_start, cam.data.clip_end = clip, 300
    extra = [sun, cam]
    if ground is not None:
        gm = bpy.data.meshes.new("Ground")
        gm.from_pydata([(-99, -99, ground), (99, -99, ground), (99, 99, ground), (-99, 99, ground)], [], [(0, 1, 2, 3)])
        gm.materials.append(material("Mat_Preview_Ground", col=hexc("#A9AD97")))
        extra.append(bpy.data.objects.new("Ground", gm))
    if stand:
        rm = bpy.data.meshes.new("R15")  # a 1.7 m stand-in for an avatar (preview only)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, 0, 0.85)) @ Matrix.Diagonal((0.55, 0.3, 1.7, 1)))
        bm.to_mesh(rm)
        bm.free()
        rm.materials.append(material("Mat_Preview_R15", col=hexc("#4C86C8")))
        r15 = bpy.data.objects.new("R15", rm)
        r15.location = stand
        extra.append(r15)
    for o in extra:
        coll.objects.link(o)
    sc.camera = cam
    for name, loc, at, lens in views:
        if only and name not in only:
            continue
        cam.location, cam.data.lens = loc, lens
        cam.rotation_euler = (V(at) - V(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(here, f"preview_{name}.png")
        bpy.ops.render.render(write_still=True)
    for o in list(coll.objects):
        bpy.data.objects.remove(o)
    bpy.data.collections.remove(coll)


def export(path, objs):
    sc = bpy.context.scene
    select(objs)
    # "FBX Units Scale" with the file's unit at 1 cm: whether or not a reader applies the unit, 1 unit = 1 stud
    sc.unit_settings.scale_length = 0.01
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"MESH"}, global_scale=1 / STUD,
        apply_scale_options="FBX_SCALE_UNITS", bake_space_transform=True, mesh_smooth_type="FACE", use_triangles=True,
        path_mode="COPY", embed_textures=True, add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")
    sc.unit_settings.scale_length = 1.0


def check_fbx(path, ob, textures, pivots=None):
    pivots = pivots or {}
    old, before = bpy.context.scene, set(bpy.data.objects)
    tmp = bpy.data.scenes.new("FbxCheck")
    tmp.unit_settings.scale_length = 0.01
    if bpy.context.window:
        bpy.context.window.scene = tmp
    with bpy.context.temp_override(scene=tmp, view_layer=tmp.view_layers[0]):
        bpy.ops.import_scene.fbx(filepath=path)
    tmp.view_layers[0].update()
    new = {o.name.split(".")[0]: o for o in bpy.data.objects if o not in before}
    assert set(new) == set(ob), sorted(new)
    for n, o in new.items():
        assert tris(o) == tris(ob[n]), n
        assert all(len(p.vertices) == 3 for p in o.data.polygons), (n, "not triangulated")
        assert (o.matrix_world.translation - V(pivots.get(n, (0, 0, 0))) / STUD).length < 0.01, (n, "pivot", o.matrix_world.translation)
        a = sum(p.normal.dot(p.center) * p.area for p in o.data.polygons)
        b = sum(p.normal.dot(p.center) * p.area for p in ob[n].data.polygons)
        assert (a > 0) == (b > 0), (n, "flipped")
    co = [o.matrix_world @ v.co for o in new.values() for v in o.data.vertices]
    want = [p for o in ob.values() for p in world(o)]
    for i in range(3):
        assert abs(max(c[i] for c in co) - max(c[i] for c in want) / STUD) < 0.02 and abs(min(c[i] for c in co) - min(c[i] for c in want) / STUD) < 0.02, "size"
    raw = open(path, "rb").read()
    assert raw.count(b"\x89PNG\r\n\x1a\n") == textures, ("embedded textures", raw.count(b"\x89PNG\r\n\x1a\n"))
    print("FBX ok:", len(new), "meshes,", sum(tris(o) for o in new.values()), "tris,", textures, "textures embedded")
    if bpy.context.window:
        bpy.context.window.scene = old
    for o in new.values():
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    bpy.data.scenes.remove(tmp)
