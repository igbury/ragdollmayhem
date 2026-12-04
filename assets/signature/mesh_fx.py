"""SIGNATURE move of the boxing gloves in the game, its effects, step 3 of 3: the shapes of trace_fx.py into meshes for the game.

Run in the open Blender through MCP with gloves_fx.blend in it (for the lens's angle in every frame; nothing of the scene is changed):
  exec(compile(open(P).read(), P, "exec"), {"__name__": "__main__", "__file__": P, "DATA": the .npz})

Writes
  - upload/SignatureGlovesFx.fbx for Studio's 3D Importer: the drawings side by side in rows, GAP studs apart, as many in a mesh as Roblox takes, each as it
    stands before the lens (camera space: looking along -Z), all faces towards it. The game wants it as ReplicatedStorage.SignatureGlovesFx
  - src/client/SignatureGloves/Drawings.luau: each mesh's box, and for every frame its drawings' mesh and place in it
Colours: the Neon curve of assets/finisher/bake_fx.py.
"""
import math
import os

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
NAME = "SignatureGlovesFx"
GAP, ROW = 70.0, 8  # studs between two drawings of a mesh, and how many of them lie in a row (Roblox takes no mesh over 2048 studs)
MOST = 19800  # triangles in a mesh
NEON = [(0, 0), (0.0715, 1.5), (0.107, 5), (0.143, 14), (0.179, 27), (0.214, 43), (0.25, 58), (0.286, 75), (0.321, 93),
        (0.357, 117), (0.393, 143), (0.429, 171), (0.464, 203), (0.5, 234), (0.53, 255)]  # part colour -> screen, 0-255
PALETTE = [(10, 6, 8), (64, 62, 60), (108, 2, 18), (162, 10, 28), (240, 28, 42), (255, 160, 36), (134, 131, 122), (176, 173, 162),
           (252, 206, 196), (236, 232, 216), (253, 252, 247)]  # trace_fx.py's
DAY, DARK = (250, 250, 247), (216, 212, 199)  # the air on the map, and on the dark stage
DARK_FROM, DARK_TO = 83, 194


def neon(rgb):
    out = []
    for c in rgb:
        for (i0, o0), (i1, o1) in zip(NEON, NEON[1:]):
            if c <= o1:
                out.append(i0 + (i1 - i0) * (c - o0) / (o1 - o0))
                break
    return out


def pack(data):
    """[name, corners, triangles, colours (one a triangle)] of every mesh, and {kind: {frame: (mesh, place)}}."""
    sc = bpy.context.scene
    was = sc.frame_current
    meshes, index = [], {"solid": {}, "air": {}}
    for kind, letters in (("solid", "sc"), ("air", "a")):
        cur = None
        for f in range(sc.frame_start, sc.frame_end + 1):
            key = next(("%04d_%s" % (f, w) for w in letters if "%04d_%s_v" % (f, w) in data), None)
            if not key:
                continue
            v, t, c = (data[key + "_" + k] for k in "vtc")
            sc.frame_set(f)
            k = sc.camera.data.sensor_height / 2 / sc.camera.data.lens
            p = np.stack([v[:, 0] * v[:, 2] * k, v[:, 1] * v[:, 2] * k, -v[:, 2]], 1)
            a, b, q = (p[t[:, i], :2] for i in range(3))
            away = (b[:, 0] - a[:, 0]) * (q[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (q[:, 0] - a[:, 0]) < 0
            t[away] = t[away][:, ::-1]  # they all face the lens
            if cur is None or cur["n"] + len(t) > MOST:
                cur = dict(kind=kind, n=0, at=0, place=0, v=[], t=[], c=[])
                meshes.append(cur)
            p[:, 0] += cur["place"] % ROW * GAP
            p[:, 1] += cur["place"] // ROW * GAP
            cur["v"].append(p)
            cur["t"].append(t + cur["at"])
            if kind == "air":
                cur["c"].append(np.tile(neon(DARK if DARK_FROM <= f <= DARK_TO else DAY), (len(t), 1)))
            else:
                cur["c"].append(np.array([neon(x) for x in PALETTE])[c])
            index[kind][f] = (len(meshes), cur["place"])
            cur["at"] += len(v)
            cur["n"] += len(t)
            cur["place"] += 1
    sc.frame_set(was)
    for i, m in enumerate(meshes):
        m["name"] = "%s%02d" % ("Solid" if m["kind"] == "solid" else "Air", i + 1)
        m["v"], m["t"], m["c"] = np.concatenate(m["v"]), np.concatenate(m["t"]), np.concatenate(m["c"])
    return meshes, index


def export(meshes):
    made = []
    for m in meshes:
        me = bpy.data.meshes.new(m["name"])
        me.from_pydata([(x, -z, y) for x, y, z in m["v"].tolist()], [], m["t"].tolist())  # Blender's Z is up
        col = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        col.data.foreach_set("color_srgb", np.repeat(np.concatenate([m["c"], np.ones((len(m["c"]), 1))], 1), 3, 0).astype(np.float32).ravel())
        ob = bpy.data.objects.new(m["name"], me)
        assert ob.name == m["name"], m["name"] + " is taken in this scene"
        bpy.context.scene.collection.objects.link(ob)
        made.append(ob)
    vl = bpy.context.view_layer
    was = [o for o in vl.objects if o.select_get()], vl.objects.active
    for o in was[0]:
        o.select_set(False)
    for o in made:
        o.select_set(True)
    vl.objects.active = made[0]
    os.makedirs(os.path.join(HERE, "upload"), exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(HERE, "upload", NAME + ".fbx"), use_selection=True, object_types={"MESH"}, use_mesh_modifiers=False,
                             mesh_smooth_type="OFF", use_triangles=True, add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y",
                             global_scale=0.01, colors_type="SRGB")
    for o in made:
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    for o in was[0]:
        o.select_set(True)
    vl.objects.active = was[1]


def main(path):
    meshes, index = pack(np.load(path))
    export(meshes)
    n = lambda x: ("%.4f" % x).rstrip("0").rstrip(".")
    vec = lambda v: "Vector3.new(%s)" % ", ".join(n(x) for x in v)
    rows = []
    for m in meshes:
        lo, hi = m["v"].min(0), m["v"].max(0)
        rows.append('\t\t{ name = "%s", air = %s, centre = %s, size = %s },' % (m["name"], str(m["kind"] == "air").lower(), vec((lo + hi) / 2), vec(hi - lo)))
    frames = lambda d: " ".join("[%d] = { %d, %d }," % (f, a, b) for f, (a, b) in sorted(d.items()))
    with open(os.path.join(ROOT, "src", "client", "SignatureGloves", "Drawings.luau"), "w") as fh:
        fh.write("-- GENERATED by assets/signature/mesh_fx.py (Blender MCP) from the approved preview: do not edit.\n"
                 "-- The effects, a drawing a frame (every second one from the launch on), imported in Studio from assets/signature/upload/" + NAME + ".fbx.\n"
                 "-- meshes: their boxes (studs, before a lens that looks along -Z; Roblox recentres an imported mesh on its box); solid, air: frame = { mesh, the\n"
                 "-- drawing's place in it }, the places `gap` studs apart, `row` of them along X, then the next row up Y.\n"
                 "return {\n\tgap = %s,\n\trow = %d,\n\tmeshes = {\n%s\n\t},\n\tsolid = { %s },\n\tair = { %s },\n}\n" % (n(GAP), ROW, "\n".join(rows), frames(index["solid"]), frames(index["air"])))
    return meshes, index


if __name__ == "__main__":
    RESULT = main(globals()["DATA"])
