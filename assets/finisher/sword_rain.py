# The "sword rain" finisher (working name SKY ARSENAL), keyed in Blender from storyboard v1 in
# obsVault/ragdollmayhem/Finishery/Finisher - deszcz mieczy - analiza referencji.md (~20 s at 30 fps).
#
#   live Blender (MCP or the Text editor):
#       exec(open(PATH).read(), {"__name__": "__main__", "REPO": "<repo root>"})
#   headless:
#       Blender -b -P assets/finisher/sword_rain.py -- [--save FILE.blend] [--frames DIR] [--scale 50] [--samples 16]
#
# Space: Roblox studs around the TARGET dummy's feet at the origin. The player walks in from +Z facing
# -Z (yaw 0); the dummy faces +Z (yaw 180). Blender is +Z up: to_b maps Roblox (x, y, z) -> (-x, z, y).
# Blender owns the motion (player, dummy, camera with hard cuts, swords, colossus) and simple stand-ins of
# the effects for the preview. The game owns the real effects (impact frames, shattered glass, particles,
# lighting, title card), fired by the timeline markers (MARKS). Live, it builds into the current scene and
# only replaces objects named SR_*.
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector

FPS = 30
END_T = 20.0
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HEADLESS = bpy.app.background


def opt(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def find_repo():
    r = globals().get("REPO")
    if r:
        return r
    try:
        return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    except NameError:
        return None


REPO = find_repo()
rng = random.Random(7)


def F(t):  # seconds -> Blender frame
    return int(round(t * FPS)) + 1


C = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))  # Roblox <-> Blender, its own inverse


def to_b(p):
    return C @ Vector(p)


def lin(c):
    return (c / 255) ** 2.2


# Timeline (seconds), storyboard v1 ---------------------------------------------------------------------
MARKS = [
    (0.00, "Start"), (1.20, "Launch"), (2.77, "TSnap"), (2.93, "Impact1"), (3.10, "Night"), (3.60, "PortalsBloom"),
    (4.20, "PortalWall"), (5.30, "DomeReveal"), (6.80, "Flash1"), (7.20, "Point"), (7.25, "RainStart"),
    (8.40, "LookUp"), (9.10, "Shatter"), (9.93, "RainHits"), (11.00, "ImpactFrames"), (12.30, "DomeSketch"),
    (12.40, "ColourBack"), (12.70, "SwordField"), (13.00, "Vortex"), (14.00, "Storm"), (14.47, "TipGlint"),
    (14.90, "Title"), (15.30, "Sepia1"), (15.75, "Slam"), (15.80, "Zigzag"), (16.20, "Sepia2"),
    (16.90, "Guard"), (17.35, "GemSparks"), (17.60, "Whiteout"), (17.85, "Aftermath"), (18.90, "PlayerLand"),
    (19.40, "ToFirstPerson"), (20.00, "End"),
]
NIGHT_T = 3.10
HOVER = Vector((0, 30, 7))
COLOSSUS_AT = Vector((-8, 0, -5))
DOME_R = 70.0
RUNE_Y = 68.0

# The R15 rig, measured in Studio (same as assets/menu/play_intro.py) ------------------------------------
ATT = {
    "HumanoidRootPart": {"Root": (0, -1, 0)},
    "LowerTorso": {"Root": (0, -0.328, -0.02), "Waist": (0, 0.072, -0.02), "LeftHip": (-0.5, -0.328, -0.02), "RightHip": (0.5, -0.328, -0.02)},
    "UpperTorso": {"Waist": (0, -0.65, 0.019), "Neck": (0, 0.95, 0.019), "LeftShoulder": (-0.916, 0.603, 0.019), "RightShoulder": (0.916, 0.603, 0.019)},
    "Head": {"Neck": (0, -0.586, 0.001)},
    "LeftUpperArm": {"LeftShoulder": (0.232, 0.339, -0.075), "LeftElbow": (-0.107, -0.239, -0.075)},
    "LeftLowerArm": {"LeftElbow": (0.139, 0.295, 0.001), "LeftWrist": (-0.069, -0.45, -0.204)},
    "LeftHand": {"LeftWrist": (0.044, 0.234, 0.124)},
    "RightUpperArm": {"RightShoulder": (-0.232, 0.339, -0.075), "RightElbow": (0.106, -0.239, -0.075)},
    "RightLowerArm": {"RightElbow": (-0.14, 0.295, 0.001), "RightWrist": (0.068, -0.451, -0.204)},
    "RightHand": {"RightWrist": (-0.044, 0.233, 0.124)},
    "LeftUpperLeg": {"LeftHip": (-0.11, 0.436, -0.01), "LeftKnee": (-0.11, -0.523, -0.01)},
    "LeftLowerLeg": {"LeftKnee": (-0.08, 0.283, -0.01), "LeftAnkle": (-0.08, -0.285, -0.01)},
    "LeftFoot": {"LeftAnkle": (-0.08, 0.061, 0.184)},
    "RightUpperLeg": {"RightHip": (0.11, 0.436, -0.01), "RightKnee": (0.11, -0.523, -0.01)},
    "RightLowerLeg": {"RightKnee": (0.08, 0.284, -0.01), "RightAnkle": (0.08, -0.285, -0.01)},
    "RightFoot": {"RightAnkle": (0.08, 0.061, 0.185)},
}
SIZE = {
    "HumanoidRootPart": (2, 2, 1), "LowerTorso": (1.672, 0.632, 1.037), "UpperTorso": (1.839, 1.901, 1.073), "Head": (1.198, 1.202, 1.199),
    "LeftUpperArm": (0.942, 1.213, 0.759), "LeftLowerArm": (0.812, 1.161, 0.902), "LeftHand": (0.753, 0.891, 0.773),
    "RightUpperArm": (0.943, 1.213, 0.759), "RightLowerArm": (0.812, 1.161, 0.902), "RightHand": (0.753, 0.891, 0.773),
    "LeftUpperLeg": (0.781, 1.742, 0.854), "LeftLowerLeg": (0.721, 1.263, 0.854), "LeftFoot": (0.721, 0.82, 1.243),
    "RightUpperLeg": (0.781, 1.742, 0.854), "RightLowerLeg": (0.721, 1.263, 0.854), "RightFoot": (0.721, 0.82, 1.243),
}
JOINTS = [
    ("UpperTorso", "LowerTorso", "Waist", "waist"), ("Head", "UpperTorso", "Neck", "neck"),
    ("LeftUpperArm", "UpperTorso", "LeftShoulder", "lShoulder"), ("LeftLowerArm", "LeftUpperArm", "LeftElbow", "lElbow"),
    ("LeftHand", "LeftLowerArm", "LeftWrist", "lWrist"), ("RightUpperArm", "UpperTorso", "RightShoulder", "rShoulder"),
    ("RightLowerArm", "RightUpperArm", "RightElbow", "rElbow"), ("RightHand", "RightLowerArm", "RightWrist", "rWrist"),
    ("LeftUpperLeg", "LowerTorso", "LeftHip", "lHip"), ("LeftLowerLeg", "LeftUpperLeg", "LeftKnee", "lKnee"),
    ("LeftFoot", "LeftLowerLeg", "LeftAnkle", "lAnkle"), ("RightUpperLeg", "LowerTorso", "RightHip", "rHip"),
    ("RightLowerLeg", "RightUpperLeg", "RightKnee", "rKnee"), ("RightFoot", "RightLowerLeg", "RightAnkle", "rAnkle"),
]
STAND_Y = 3.0
CENTRE = {"HumanoidRootPart": Vector((0, STAND_Y, 0))}
CENTRE["LowerTorso"] = CENTRE["HumanoidRootPart"] + Vector(ATT["HumanoidRootPart"]["Root"]) - Vector(ATT["LowerTorso"]["Root"])
PIVOT = {"LowerTorso": CENTRE["HumanoidRootPart"] + Vector(ATT["HumanoidRootPart"]["Root"])}
for _part, _parent, _att, _ in JOINTS:
    PIVOT[_part] = CENTRE[_parent] + Vector(ATT[_parent][_att])
    CENTRE[_part] = PIVOT[_part] - Vector(ATT[_part][_att])


# Poses in play_intro's convention: shoulder / hip +X swings the limb forward, elbow +X bends it, knee -X
# bends it, waist -X bends forward; left mirrors y and z. root = (position, (yaw, pitch, roll)).
def pose(base=None, **keys):
    p = dict(base or {})
    for k, val in keys.items():
        if k.startswith("both"):
            name = k[4:]
            p["r" + name] = val
            p["l" + name] = (val[0], -val[1], -val[2])
        else:
            p[k] = val
    return p


def V(x, y=0, z=0):
    return (x, y, z)


def euler(v):
    x, y, z = (math.radians(a) for a in v)
    return Matrix.Rotation(x, 3, "X") @ Matrix.Rotation(y, 3, "Y") @ Matrix.Rotation(z, 3, "Z")


def root_rot(yaw, pitch=0.0, roll=0.0):
    return Matrix.Rotation(math.radians(yaw), 3, "Y") @ Matrix.Rotation(math.radians(pitch), 3, "X") @ Matrix.Rotation(math.radians(roll), 3, "Z")


def blend(a, b, u):  # two poses
    out = {}
    for k in set(a) | set(b):
        va, vb = a.get(k), b.get(k)
        if k == "root":
            (pa, ra), (pb, rb) = va, vb
            out[k] = (tuple(x + (y - x) * u for x, y in zip(pa, pb)), tuple(x + (y - x) * u for x, y in zip(ra, rb)))
        else:
            va, vb = va or (0, 0, 0), vb or (0, 0, 0)
            out[k] = tuple(x + (y - x) * u for x, y in zip(va, vb))
    return out


def moved(p, pos=None, rot=None):
    (op, orot) = p["root"]
    return pose(p, root=(tuple(pos) if pos is not None else op, tuple(rot) if rot is not None else orot))


# Scene set-up -------------------------------------------------------------------------------------------
if HEADLESS:
    bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
for ob in [o for o in bpy.data.objects if o.name.startswith("SR_")]:
    bpy.data.objects.remove(ob, do_unlink=True)
for coll in [c for c in bpy.data.collections if c.name.startswith("SR_")]:
    bpy.data.collections.remove(coll)
bpy.data.orphans_purge(do_local_ids=True, do_recursive=True)
scene.timeline_markers.clear()
ROOT = bpy.data.collections.new("SR_SwordRain")
scene.collection.children.link(ROOT)
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 1, F(END_T)
scene.frame_current = 1


def link(ob):
    ROOT.objects.link(ob)
    return ob


def material(name, rgb, emit=0.0, outline=False, rough=0.55, metal=0.0):
    m = bpy.data.materials.new("SR_" + name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    col = (lin(rgb[0]), lin(rgb[1]), lin(rgb[2]), 1)
    bsdf.inputs["Base Color"].default_value = col
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit:
        bsdf.inputs["Emission Color"].default_value = col
        bsdf.inputs["Emission Strength"].default_value = emit
    if outline:
        m.use_backface_culling = True
        try:
            m.use_backface_culling_shadow = True
        except AttributeError:
            pass
    m.diffuse_color = col
    return m


INK = material("Ink", (10, 10, 14), outline=True)
GOLD = material("Gold", (255, 180, 40), emit=0.35, rough=0.3, metal=0.5)
GOLD_DARK = material("GoldDark", (170, 100, 20), emit=0.15, rough=0.35, metal=0.5)
GLOW = material("Glow", (255, 205, 90), emit=2.2)
GLOW_WHITE = material("GlowWhite", (255, 246, 220), emit=4.0)
PORTAL_RIM = material("PortalRim", (255, 160, 30), emit=1.5)
PORTAL_IN = material("PortalInner", (255, 196, 80), emit=1.25)
GRIP = material("Grip", (90, 30, 34))
RIBBON = material("Ribbon", (220, 30, 40), emit=0.5)
ROCK = material("Rock", (78, 72, 70))
CLOUD = material("Cloud", (34, 36, 46), rough=1.0)
BOLT = material("Bolt", (200, 220, 255), emit=8.0)
BEAM = material("Beam", (255, 248, 225), emit=4.0)
WAVE = material("Wave", (255, 245, 220), emit=2.5)


# Geometry ---------------------------------------------------------------------------------------------
class Geo:
    """Faces with a material slot each; .mesh() can wrap them in a baked black inverted hull."""

    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def add(self, verts, faces, mi):
        o = len(self.v)
        self.v += [Vector(p) for p in verts]
        self.f += [tuple(i + o for i in fc) for fc in faces]
        self.m += [mi] * len(faces)

    def box(self, centre, size, mi, rot=None):
        c, (sx, sy, sz) = Vector(centre), size
        corners = [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]
        pts = []
        for x, y, z in corners:
            p = Vector((x * sx / 2, y * sy / 2, z * sz / 2))
            pts.append(c + (rot @ p if rot else p))
        self.add(pts, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mi)

    def loft(self, rings, mi, cap_start=True, cap_end=True):
        """Rings of equal point counts joined by quads; a ring of one point is a tip."""
        verts, faces, idx = [], [], []
        for r in rings:
            idx.append(list(range(len(verts), len(verts) + len(r))))
            verts += r
        for a, b in zip(idx, idx[1:]):
            if len(b) == 1:
                faces += [(a[i], a[(i + 1) % len(a)], b[0]) for i in range(len(a))]
            elif len(a) == 1:
                faces += [(a[0], b[(i + 1) % len(b)], b[i]) for i in range(len(b))]
            else:
                n = len(a)
                faces += [(a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]) for i in range(n)]
        if cap_start and len(idx[0]) > 2:
            faces.append(tuple(reversed(idx[0])))
        if cap_end and len(idx[-1]) > 2:
            faces.append(tuple(idx[-1]))
        self.add(verts, faces, mi)

    def annulus(self, r0, r1, n, mi, z=0.0, a0=0.0, a1=2 * math.pi, closed=True):
        steps = n if closed else n + 1
        verts, faces = [], []
        for i in range(steps):
            a = a0 + (a1 - a0) * i / n
            verts += [(r0 * math.cos(a), r0 * math.sin(a), z), (r1 * math.cos(a), r1 * math.sin(a), z)]
        for i in range(n):
            j = (i + 1) % steps
            faces.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
        self.add(verts, faces, mi)

    def disc(self, r, n, mi, z=0.0):
        verts = [(0, 0, z)] + [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z) for i in range(n)]
        self.add(verts, [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)], mi)

    def octa(self, centre, rx, ry, rz, mi):
        c = Vector(centre)
        pts = [c + Vector(d) for d in ((rx, 0, 0), (-rx, 0, 0), (0, ry, 0), (0, -ry, 0), (0, 0, rz), (0, 0, -rz))]
        self.add(pts, [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)], mi)

    def mesh(self, name, mats, hull=0.0, ink_slot=None, no_hull=()):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in self.v], [], self.f)
        me.update()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces])
        bm.to_mesh(me)
        bm.free()
        me.update()
        faces = [tuple(p.vertices) for p in me.polygons]
        mis = list(self.m)
        if hull:
            normals = [v.normal.copy() for v in me.vertices]
            verts = [v.co.copy() for v in me.vertices]
            base = len(verts)
            verts += [verts[i] + normals[i] * hull for i in range(base)]
            shell = [(tuple(reversed([i + base for i in fc])), ink_slot) for fc, mi in zip(faces, self.m) if mi not in no_hull]
            faces += [s for s, _ in shell]
            mis += [m for _, m in shell]
            bpy.data.meshes.remove(me)
            me = bpy.data.meshes.new(name)
            me.from_pydata([tuple(p) for p in verts], [], faces)
            me.update()
        for m in mats:
            me.materials.append(m)
        for poly, mi in zip(me.polygons, mis):
            poly.material_index = mi
        return me


def obj(name, data, loc=(0, 0, 0), parent=None):
    ob = link(bpy.data.objects.new("SR_" + name, data))
    ob.location = loc
    if parent:
        ob.parent = parent
    return ob


def empty(name, loc=(0, 0, 0), parent=None):
    ob = obj(name, None, loc, parent)
    ob.empty_display_size = 1.0
    return ob


# Swords: our own design. Local axes (Blender): the tip down -Z, the guard's centre at the origin, the
# grip up +Z, the blade's flat faces looking along +-Y. A golden blade with a bevelled edge and glowing
# diamond runes down its middle, swept-up guard wings, a white gem in the guard, a wrapped red grip and a
# gem pommel. Slots: 0 gold, 1 dark gold, 2 glow, 3 white glow, 4 grip, 5 ink.
SWORD_MATS = [GOLD, GOLD_DARK, GLOW, GLOW_WHITE, GRIP, INK]


def blade_rings(L, W, T, zig=0.0):
    def ring(z, w, t):
        e = w * 0.18
        dx = zig_x(z) if zig else 0.0
        return [(w / 2 + dx, 0, z), (w / 2 - e + dx, t / 2, z), (-w / 2 + e + dx, t / 2, z),
                (-w / 2 + dx, 0, z), (-w / 2 + e + dx, -t / 2, z), (w / 2 - e + dx, -t / 2, z)]

    def zig_x(z):  # a lightning-bolt bend: a triangle wave down the blade
        u = (-z / L) / 0.23
        tri = 2 * abs(u - math.floor(u + 0.5))
        return zig * (tri * 2 - 1) * W

    steps = 14 if zig else 4
    rings = []
    for i in range(steps + 1):
        u = i / steps
        z = -0.02 * L - u * 0.80 * L
        w = W * (0.9 + 0.1 * min(1, u * 6)) * (1 - 0.12 * u)
        rings.append(ring(z, w, T * (1 - 0.15 * u)))
    tip_dx = zig_x(-L) if zig else 0.0
    rings.append([(tip_dx, 0, -L)])
    return rings


def sword_geo(L, W, T, parts=("blade", "hilt"), zig=0.0):
    g = Geo()
    if "blade" in parts:
        g.loft(blade_rings(L, W, T, zig), 0, cap_start=True)
        # runes: diamonds on both faces, sitting just off the flat
        n = 6
        for k in range(n):
            z = -0.14 * L - k * (0.62 * L / (n - 1))
            h, w = W * 0.32, W * (0.16 if k % 2 else 0.22)
            for side in (1, -1):
                y = side * (T / 2 * (1 - 0.15 * (0.14 + k * 0.124)) + 0.004 * W + 0.002)
                pts = [(0, y, z + h / 2), (w / 2, y, z), (0, y, z - h / 2), (-w / 2, y, z)]
                g.add(pts, [(0, 1, 2, 3)], 2)
    if "hilt" in parts:
        gh = W * 0.26  # guard height
        g.box((0, 0, gh / 2), (W * 1.25, T * 2.4, gh), 0)
        for s in (1, -1):  # swept wings
            rot = Matrix.Rotation(math.radians(-22 * s), 3, "Y")
            g.box((s * W * 0.92, 0, gh * 0.75), (W * 0.75, T * 1.9, gh * 0.7), 1, rot)
            g.octa((s * W * 1.32, 0, gh * 1.25), W * 0.1, T * 0.9, W * 0.22, 0)
        g.octa((0, 0, gh / 2), W * 0.16, T * 1.6, W * 0.2, 3)  # the gem through the guard
        grip = max(1.1, 0.2 * L)
        oct_r = W * 0.13
        ring = [(oct_r * math.cos(math.pi / 4 * i + math.pi / 8), oct_r * math.sin(math.pi / 4 * i + math.pi / 8)) for i in range(8)]
        g.loft([[(x, y, gh) for x, y in ring], [(x, y, gh + grip) for x, y in ring]], 4)
        for k in range(3):
            z0 = gh + grip * (0.2 + 0.3 * k)
            g.loft([[(x * 1.25, y * 1.25, z0) for x, y in ring], [(x * 1.25, y * 1.25, z0 + grip * 0.05) for x, y in ring]], 1)
        g.octa((0, 0, gh + grip + W * 0.18), W * 0.2, W * 0.2, W * 0.24, 0)
        g.octa((0, 0, gh + grip + W * 0.18), W * 0.1, W * 0.22, W * 0.1, 2)
    return g


SMALL = dict(L=5.2, W=0.62, T=0.14)
SMALL_LEN = SMALL["L"]
small_mesh = sword_geo(**SMALL).mesh("SR_SwordMesh", SWORD_MATS, hull=0.05, ink_slot=5, no_hull=(2,))
MEDIUM = dict(L=40, W=6.0, T=1.2)
medium_mesh = sword_geo(**MEDIUM).mesh("SR_MediumMesh", SWORD_MATS, hull=0.28, ink_slot=5, no_hull=(2,))
COL = dict(L=90.0, W=12.0, T=2.4)
COL_GOLD = material("ColossusGold", (255, 150, 45), emit=1.1, rough=0.3, metal=0.5)  # glows against the night
COL_GOLD_DARK = material("ColossusGoldDark", (200, 100, 25), emit=0.5, rough=0.35, metal=0.5)
COL_MATS = [COL_GOLD, COL_GOLD_DARK] + SWORD_MATS[2:]
col_blade = sword_geo(**COL, parts=("blade",)).mesh("SR_ColBlade", COL_MATS, hull=0.5, ink_slot=5, no_hull=(2,))
col_zig = sword_geo(**COL, parts=("blade",), zig=0.55).mesh("SR_ColZig", COL_MATS, hull=0.5, ink_slot=5, no_hull=(2,))
col_hilt = sword_geo(**COL, parts=("hilt",)).mesh("SR_ColHilt", COL_MATS, hull=0.5, ink_slot=5, no_hull=(2,))


def portal_mesh():  # local +Z is the face; radius 1: concentric gold rings round a white-hot middle
    g = Geo()
    g.annulus(0.9, 1.0, 40, 0)
    g.annulus(0.72, 0.78, 36, 1, z=0.01)
    g.annulus(0.55, 0.58, 32, 0, z=0.02)
    g.disc(0.3, 24, 2, z=0.03)
    return g.mesh("SR_PortalMesh", [PORTAL_RIM, PORTAL_IN, GLOW_WHITE])


def rune_circle_mesh():  # radius 1, our own geometric marks (no real script)
    g = Geo()
    for r0, r1 in ((0.97, 1.0), (0.9, 0.92), (0.62, 0.66), (0.3, 0.33), (0.12, 0.14)):
        g.annulus(r0, r1, 96, 0)
    for i in range(60):  # ticks
        a = 2 * math.pi * i / 60
        g.annulus(0.66, 0.9 if i % 5 == 0 else 0.74, 1, 0, a0=a - 0.006, a1=a + 0.006, closed=False)
    for i in range(24):  # diamond glyphs between the rings
        a = 2 * math.pi * (i + 0.5) / 24
        c = Vector((0.82 * math.cos(a), 0.82 * math.sin(a), 0))
        t, n = Vector((-math.sin(a), math.cos(a), 0)), Vector((math.cos(a), math.sin(a), 0))
        s = 0.035 if i % 2 else 0.05
        g.add([c + n * s * 1.4, c + t * s, c - n * s * 1.4, c - t * s], [(0, 1, 2, 3)], 1)
    for k in range(2):  # a six-pointed star of thin bars inside the middle ring
        for j in range(3):
            a0 = 2 * math.pi * (j / 3) + k * math.pi / 3 + math.pi / 2
            p0 = Vector((0.6 * math.cos(a0), 0.6 * math.sin(a0), 0))
            p1 = Vector((0.6 * math.cos(a0 + 2 * math.pi / 3), 0.6 * math.sin(a0 + 2 * math.pi / 3), 0))
            d = (p1 - p0).normalized()
            nrm = Vector((-d.y, d.x, 0)) * 0.012
            g.add([p0 + nrm, p1 + nrm, p1 - nrm, p0 - nrm], [(0, 1, 2, 3)], 0)
    return g.mesh("SR_RuneMesh", [PORTAL_RIM, GLOW_WHITE])


def cylinder_mesh(name, mat, n=16):  # radius 1, from z=0 to z=1
    g = Geo()
    ring = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
    g.loft([[(x, y, 0) for x, y in ring], [(x, y, 1) for x, y in ring]], 0)
    return g.mesh(name, [mat])


def ring_mesh(name, mat, inner=0.94):  # flat band, outer radius 1
    g = Geo()
    g.annulus(inner, 1.0, 96, 0)
    return g.mesh(name, [mat])


def box_mesh(name, mat, hull=0.0):
    g = Geo()
    g.box((0, 0, 0), (1, 1, 1), 0)
    return g.mesh(name, [mat, INK], hull=hull, ink_slot=1)


def sphere_mesh(name, mat, u=12, v=8):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


# Keying helpers ---------------------------------------------------------------------------------------
def fcurves_of(idb):
    ad = idb.animation_data
    if not ad or not ad.action:
        return []
    out = []
    try:
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
    except AttributeError:
        out = list(ad.action.fcurves)
    return out


def interp(idb, mode, frames=None):
    for fc in fcurves_of(idb):
        for kp in fc.keyframe_points:
            if frames is None or int(round(kp.co.x)) in frames:
                kp.interpolation = mode


def key_scale(ob, t, s):
    ob.scale = (s, s, s) if isinstance(s, (int, float)) else s
    ob.keyframe_insert("scale", frame=F(t))


def show_between(ob, t0, t1, s=1.0):
    """Pops in at t0 and out at t1 (scale 0 outside), with constant steps."""
    key_scale(ob, 0, 0.0)
    key_scale(ob, t0 - 1 / FPS, 0.0)
    key_scale(ob, t0, s)
    if t1 is not None:
        key_scale(ob, t1 - 1 / FPS, s)
        key_scale(ob, t1, 0.0)
    interp(ob, "CONSTANT")


def face_quat(direction_b, up=Vector((0, 0, 1))):  # local +Z along direction (Blender)
    return direction_b.to_track_quat("Z", "Y" if abs(direction_b.normalized().dot(up)) < 0.99 else "X")


# World, light, ground, village ------------------------------------------------------------------------
world = bpy.data.worlds.get("SR_World") or bpy.data.worlds.new("SR_World")
world.use_nodes = True
scene.world = world
wn, wl = world.node_tree.nodes, world.node_tree.links
bg = next(n for n in wn if n.type == "BACKGROUND")
NIGHT_MIX = None
try:  # a gradient by height: sunset (orange horizon, violet zenith) and night (navy to black), switched
    coord = wn.new("ShaderNodeTexCoord")
    sep = wn.new("ShaderNodeSeparateXYZ")
    wl.new(coord.outputs["Generated"], sep.inputs[0])
    ramps = []
    for stops in (((0.0, (90, 60, 70)), (0.5, (255, 150, 80)), (0.56, (235, 120, 110)), (0.75, (120, 80, 140)), (1.0, (40, 40, 90))),
                  ((0.0, (2, 3, 8)), (0.5, (16, 20, 42)), (0.6, (8, 10, 24)), (1.0, (2, 3, 9)))):
        r = wn.new("ShaderNodeValToRGB")
        els = r.color_ramp.elements
        while len(els) > 1:
            els.remove(els[-1])
        els[0].position, els[0].color = stops[0][0], (*[lin(c) for c in stops[0][1]], 1)
        for pos, rgb in stops[1:]:
            e = els.new(pos)
            e.color = (*[lin(c) for c in rgb], 1)
        mr = wn.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -1.0, 1.0
        wl.new(sep.outputs["Z"], mr.inputs["Value"])
        wl.new(mr.outputs["Result"], r.inputs["Fac"])
        ramps.append(r)
    # stars on the night sky (the game has its own: Sky.StarCount): sparse Voronoi points above the horizon
    vor = wn.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 60.0
    wl.new(coord.outputs["Generated"], vor.inputs["Vector"])
    dot = wn.new("ShaderNodeMapRange")
    dot.inputs["From Min"].default_value, dot.inputs["From Max"].default_value = 0.0, 0.11
    dot.inputs["To Min"].default_value, dot.inputs["To Max"].default_value = 1.0, 0.0
    wl.new(vor.outputs["Distance"], dot.inputs["Value"])
    pick = wn.new("ShaderNodeSeparateColor")
    wl.new(vor.outputs["Color"], pick.inputs[0])
    some = wn.new("ShaderNodeMath")
    some.operation = "GREATER_THAN"
    some.inputs[1].default_value = 0.88
    wl.new(pick.outputs[0], some.inputs[0])
    up = wn.new("ShaderNodeMapRange")
    up.inputs["From Min"].default_value, up.inputs["From Max"].default_value = 0.02, 0.2
    wl.new(sep.outputs["Z"], up.inputs["Value"])
    m1, m2 = wn.new("ShaderNodeMath"), wn.new("ShaderNodeMath")
    m1.operation = m2.operation = "MULTIPLY"
    wl.new(dot.outputs["Result"], m1.inputs[0])
    wl.new(some.outputs[0], m1.inputs[1])
    wl.new(m1.outputs[0], m2.inputs[0])
    wl.new(up.outputs["Result"], m2.inputs[1])
    stars = wn.new("ShaderNodeMix")
    stars.data_type, stars.blend_type = "RGBA", "ADD"
    wl.new(m2.outputs[0], stars.inputs[0])
    wl.new(ramps[1].outputs["Color"], stars.inputs[6])
    stars.inputs[7].default_value = (3.0, 3.0, 3.3, 1.0)
    mix = wn.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    wl.new(ramps[0].outputs["Color"], mix.inputs[6])
    wl.new(stars.outputs[2], mix.inputs[7])
    wl.new(mix.outputs[2], bg.inputs[0])
    NIGHT_MIX = mix.inputs[0]
except Exception as exc:  # an older node API: a flat colour instead
    print("sky gradient skipped:", exc)
bg.inputs[1].default_value = 0.8
for t, night in ((0, 0.0), (NIGHT_T - 1 / FPS, 0.0), (NIGHT_T, 1.0), (19.4, 1.0), (20.0, 0.75)):
    if NIGHT_MIX is not None:
        NIGHT_MIX.default_value = night
        NIGHT_MIX.keyframe_insert("default_value", frame=F(t))
for fc in fcurves_of(world.node_tree):
    for kp in fc.keyframe_points:
        kp.interpolation = "CONSTANT" if int(kp.co.x) < F(19.4) else "LINEAR"

sun = obj("Sun", bpy.data.lights.new("SR_Sun", "SUN"))
sun.rotation_mode = "QUATERNION"
sun.rotation_quaternion = to_b((0.25, -0.22, -1)).to_track_quat("-Z", "Y")
for t, rgb, energy in ((0, (255, 190, 140), 4.0), (NIGHT_T - 1 / FPS, (255, 190, 140), 4.0), (NIGHT_T, (130, 150, 255), 0.4)):
    sun.data.color = (lin(rgb[0]), lin(rgb[1]), lin(rgb[2]))
    sun.data.energy = energy
    sun.data.keyframe_insert("color", frame=F(t))
    sun.data.keyframe_insert("energy", frame=F(t))
interp(sun.data, "CONSTANT")
# the dome's golden light, once the portals are open
glow = obj("DomeGlow", bpy.data.lights.new("SR_DomeGlow", "AREA"), to_b((0, RUNE_Y - 4, 0)))
glow.data.shape, glow.data.size = "DISK", 90
glow.data.color = (1.0, 0.72, 0.32)
for t, e in ((0, 0), (3.6, 0), (4.3, 2.5e5), (12.7, 2.5e5), (13.2, 0.0)):
    glow.data.energy = e
    glow.data.keyframe_insert("energy", frame=F(t))
rain_light = obj("RainLight", bpy.data.lights.new("SR_RainLight", "POINT"), to_b((2, 9, 4)))
rain_light.data.color = (1.0, 0.78, 0.4)
for t, e in ((0, 0), (7.2, 0), (9.0, 3e3), (13.0, 3e3), (13.5, 1.5e3)):
    rain_light.data.energy = e
    rain_light.data.keyframe_insert("energy", frame=F(t))

g = Geo()
g.add([(-400, -400, 0), (400, -400, 0), (400, 400, 0), (-400, 400, 0)], [(0, 1, 2, 3)], 0)
obj("Ground", g.mesh("SR_Ground", [material("Grass", (58, 92, 52), rough=0.9)]))
g = Geo()
g.disc(20, 48, 0, z=0.03)
obj("Plaza", g.mesh("SR_Plaza", [material("Stone", (96, 92, 86), rough=0.9)]))
WALL = [material("Wall1", (196, 170, 130)), material("Wall2", (160, 150, 140)), material("Wall3", (190, 130, 100))]
ROOF = material("Roof", (120, 60, 46))
WINDOW = material("Window", (255, 200, 110), emit=1.5)
HOUSES = [(math.radians(70 + 230 * i / 9) + rng.uniform(-0.08, 0.08), rng.uniform(30, 46)) for i in range(10)]
HOUSES += [(math.radians(a), rng.uniform(82, 96)) for a in (-40, -15, 10, 35)]  # far off behind the cameras' side
for i, (az, d) in enumerate(HOUSES):  # houses round the plaza, their lit windows facing in; none where a camera stands
    w, h, dep = rng.uniform(9, 15), rng.uniform(7, 12), rng.uniform(8, 12)
    g = Geo()
    g.box((0, 0, h / 2), (w, dep, h), 0)
    g.loft([[(-w / 2 - 0.6, -dep / 2 - 0.6, h), (w / 2 + 0.6, -dep / 2 - 0.6, h), (w / 2 + 0.6, dep / 2 + 0.6, h), (-w / 2 - 0.6, dep / 2 + 0.6, h)],
            [(-w / 2, 0, h + w * 0.35), (w / 2, 0, h + w * 0.35), (w / 2, 0, h + w * 0.35), (-w / 2, 0, h + w * 0.35)]], 1)
    for k in range(3):
        for row in (0.35, 0.7):
            g.box(((k - 1) * w * 0.3, -dep / 2 - 0.05, h * row), (w * 0.12, 0.1, h * 0.14), 2)
    house = obj("House%d" % i, g.mesh("SR_House%d" % i, [WALL[i % 3], ROOF, WINDOW, INK], hull=0.12, ink_slot=3, no_hull=(2,)))
    p = Vector((d * math.sin(az), 0, d * math.cos(az)))
    house.location = to_b(p)
    house.rotation_mode = "QUATERNION"
    inward = to_b(-p).normalized()  # local -Y (the window wall) faces the plaza
    house.rotation_quaternion = (-inward).to_track_quat("Y", "Z")


# Characters -------------------------------------------------------------------------------------------
def build_rig(name):
    arm = bpy.data.armatures.new("SR_" + name)
    rig = link(bpy.data.objects.new("SR_" + name, arm))
    scene.view_layers[0].objects.active = rig
    win = bpy.context.window or (bpy.context.window_manager.windows[0] if bpy.context.window_manager.windows else None)

    def make():
        eb = arm.edit_bones
        root = eb.new("HumanoidRootPart")
        root.head, root.tail = to_b(CENTRE["HumanoidRootPart"]), to_b(CENTRE["HumanoidRootPart"]) + Vector((0, 0, 0.5))
        lower = eb.new("LowerTorso")
        lower.head, lower.tail, lower.parent = to_b(PIVOT["LowerTorso"]), to_b(PIVOT["LowerTorso"]) + Vector((0, 0, 0.3)), root
        for part, parent, _, _ in JOINTS:
            b = eb.new(part)
            b.head, b.tail, b.parent = to_b(PIVOT[part]), to_b(PIVOT[part]) + Vector((0, 0, 0.3)), eb[parent]
            b.roll = 0

    if win and not HEADLESS:
        with bpy.context.temp_override(window=win, active_object=rig, object=rig, selected_objects=[rig]):
            bpy.ops.object.mode_set(mode="EDIT")
            make()
            bpy.ops.object.mode_set(mode="OBJECT")
    else:
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode="EDIT")
        make()
        bpy.ops.object.mode_set(mode="OBJECT")
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
    arm.display_type = "STICK"
    rig.show_in_front = False
    return rig


def bone_child(ob, rig, bone):
    b = rig.data.bones[bone]
    ob.parent, ob.parent_type, ob.parent_bone = rig, "BONE", bone
    ob.matrix_parent_inverse = (rig.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()


def outline(ob, thickness=0.06):
    sol = ob.modifiers.new("Outline", "SOLIDIFY")
    sol.thickness, sol.offset, sol.use_flip_normals, sol.material_offset = thickness, 1, True, 1


def part_box(name, size_r, centre_r, mat, rig, bone, bevel=0.08):
    g = Geo()
    g.box(to_b(centre_r), (size_r[0], size_r[2], size_r[1]), 0)
    ob = obj(name, g.mesh("SR_" + name, [mat, INK]))
    if bevel:
        bv = ob.modifiers.new("Bevel", "BEVEL")
        bv.width, bv.segments = bevel, 2
    outline(ob)
    bone_child(ob, rig, bone)
    return ob


PLAYER = build_rig("Player")
P_LOOK = {"Head": (255, 214, 170), "LeftHand": (255, 214, 170), "RightHand": (255, 214, 170), "UpperTorso": (40, 160, 170),
          "LeftUpperArm": (40, 160, 170), "RightUpperArm": (40, 160, 170), "LeftLowerArm": (40, 160, 170), "RightLowerArm": (40, 160, 170),
          "LowerTorso": (40, 50, 80), "LeftUpperLeg": (40, 50, 80), "RightUpperLeg": (40, 50, 80), "LeftLowerLeg": (40, 50, 80),
          "RightLowerLeg": (40, 50, 80), "LeftFoot": (245, 245, 245), "RightFoot": (245, 245, 245)}
P_MATS = {}
for part, rgb in P_LOOK.items():
    m = P_MATS.setdefault(rgb, material("Player%d" % len(P_MATS), rgb))
    part_box("Player_" + part, SIZE[part], CENTRE[part], m, PLAYER, part)
FACE = material("Face", (20, 20, 24))
for sx in (-0.22, 0.22):
    part_box("Player_Eye", (0.14, 0.22, 0.04), CENTRE["Head"] + Vector((sx, 0.12, -0.6)), FACE, PLAYER, "Head", bevel=0)
part_box("Player_Grin", (0.42, 0.08, 0.04), CENTRE["Head"] + Vector((0, -0.22, -0.6)), FACE, PLAYER, "Head", bevel=0)

# the dummy: the game's own body meshes (assets/army/dummy_body.obj, Roblox part space, studs)
DUMMY = build_rig("Dummy")
D_SKIN = material("DummySkin", (232, 206, 172))


def load_dummy_parts(path):
    parts, cur = {}, None
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("o "):
                cur = line.split()[1]
                parts[cur] = ([], [])
            elif line.startswith("v ") and cur:
                parts[cur][0].append(tuple(float(x) for x in line.split()[1:4]))
            elif line.startswith("f ") and cur:
                parts[cur][1].append(tuple(int(x.split("/")[0]) - 1 for x in line.split()[1:]))
    return parts


obj_path = os.path.join(REPO, "assets", "army", "dummy_body.obj") if REPO else None
if obj_path and os.path.exists(obj_path):
    for part, (verts, faces) in load_dummy_parts(obj_path).items():
        g = Geo()
        g.add([to_b(CENTRE[part] + Vector(v)) for v in verts], faces, 0)
        me = g.mesh("SR_Dummy_" + part, [D_SKIN, INK])
        for poly in me.polygons:
            poly.use_smooth = True
        ob = obj("Dummy_" + part, me)
        outline(ob, 0.05)
        bone_child(ob, DUMMY, part)
else:
    for part in P_LOOK:
        part_box("Dummy_" + part, SIZE[part], CENTRE[part], D_SKIN, DUMMY, part)
head = part_box("Dummy_Head", (1.25, 1.2, 1.2), CENTRE["Head"], D_SKIN, DUMMY, "Head", bevel=0.32)
head.modifiers["Bevel"].segments = 4
for sx in (-0.22, 0.22):
    part_box("Dummy_Eye", (0.16, 0.16, 0.04), CENTRE["Head"] + Vector((sx, 0.1, -0.6)), FACE, DUMMY, "Head", bevel=0)


def apply_keys(rig, keys):
    previous = {}
    for t, p in sorted(keys, key=lambda k: k[0]):
        f = F(t)
        pos, (yaw, pitch, roll) = p["root"]
        rb = rig.pose.bones["HumanoidRootPart"]
        rest = rb.bone.matrix_local
        rb.location = rest.to_3x3().transposed() @ (to_b(pos) - rest.translation)
        targets = {"HumanoidRootPart": root_rot(yaw, pitch, roll)}
        for part, _, _, k in JOINTS:
            targets[part] = euler(p.get(k, V(0)))
        for part, rot in targets.items():
            pb = rig.pose.bones[part]
            r = pb.bone.matrix_local.to_3x3()
            q = (r.transposed() @ C @ rot @ C @ r).to_quaternion()
            if part in previous and previous[part].dot(q) < 0:
                q.negate()
            previous[part] = q
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=f)
        rb.keyframe_insert("location", frame=f)
    for fc in fcurves_of(rig):
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
        fc.update()


# Player: five readable poses (stride, crouch and launch, loose hover, the T / Y snap, pointing down) ---
STAND = pose(root=((0, STAND_Y, 13.0), (0, 0, 0)), waist=V(-3), neck=V(2), bothHip=V(8, 0, 3), bothKnee=V(-14), bothAnkle=V(6),
             bothShoulder=V(6, 0, -6), bothElbow=V(15), bothWrist=V(0))
PK = []
WALK_SPEED, STRIDE_T = 2.9, 0.8
for i in range(0, 37, 3):  # 0 .. 1.2 s: a slow, sure stride towards the dummy
    t = i / FPS
    ph = t / STRIDE_T * 2 * math.pi
    a = min(1.0, (t + 0.1) / 0.3)
    s = math.sin(ph)
    PK.append((t, pose(root=((0, STAND_Y - 0.05 + 0.08 * abs(math.cos(ph)) * a, 13.0 - WALK_SPEED * t), (0, 0, 0)),
                       waist=V(-2 * a, 6 * s * a), neck=V(2, -4 * s * a),
                       rHip=V(28 * s * a, 0, 3), lHip=V(-28 * s * a, 0, -3),
                       rKnee=V(-(max(0, math.sin(ph + 1.3)) * 50 + 6) * a), lKnee=V(-(max(0, math.sin(ph + 1.3 + math.pi)) * 50 + 6) * a),
                       rAnkle=V(10 * math.cos(ph) * a), lAnkle=V(-10 * math.cos(ph) * a),
                       rShoulder=V(-24 * s * a, 0, 8), lShoulder=V(24 * s * a, 0, -8),
                       rElbow=V(22 + 10 * max(0, s) * a), lElbow=V(22 + 10 * max(0, -s) * a), bothWrist=V(0))))
Z0 = 13.0 - WALK_SPEED * 1.2
CROUCH = pose(root=((0, STAND_Y - 0.95, Z0 - 0.1), (0, -6, 0)), waist=V(-28), neck=V(12), bothHip=V(72, 0, 6), bothKnee=V(-108),
              bothAnkle=V(30), bothShoulder=V(-55, 0, -18), bothElbow=V(20), bothWrist=V(0))
LAUNCH = pose(root=((0, 5.5, Z0 - 0.3), (0, 4, 0)), waist=V(8), neck=V(12), bothHip=V(-5, 0, 3), bothKnee=V(-5), bothAnkle=V(-40),
              bothShoulder=V(170, 0, 8), bothElbow=V(5), bothWrist=V(0))
HOVER_P = pose(root=(tuple(HOVER), (0, 0, 0)), waist=V(2), neck=V(-3), bothShoulder=V(0, 0, 24), bothElbow=V(22), bothWrist=V(0),
               lHip=V(-4, 0, -4), rHip=V(6, 0, 4), lKnee=V(-14), rKnee=V(-32), bothAnkle=V(-35))
T_POSE = pose(HOVER_P, root=((0, 30.1, 7), (0, 0, 0)), waist=V(6), neck=V(6), bothShoulder=V(0, 0, 90), bothElbow=V(0), rKnee=V(-14))
Y_POSE = pose(T_POSE, root=((0, 30.2, 7), (0, 0, 0)), waist=V(10), neck=V(14), bothShoulder=V(0, 0, 140), bothHip=V(0, 0, 2),
              bothKnee=V(-6), bothAnkle=V(-40))
CONDUCT = pose(Y_POSE, root=((0, 30.3, 7), (0, 0, 0)), waist=V(4), neck=V(2), bothShoulder=V(0, 0, 110), bothElbow=V(25))
WIND = pose(CONDUCT, root=((0, 30.45, 7), (0, 6, 0)), waist=V(10), neck=V(10), rShoulder=V(175, 0, 15), rElbow=V(10),
            lShoulder=V(-15, 0, -45))
POINT = pose(WIND, root=((0, 30.25, 7), (0, -4, 0)), waist=V(-6), neck=V(-12), rShoulder=V(70, 0, 6), rElbow=V(0), rWrist=V(-10),
             lShoulder=V(-10, 0, -12), lElbow=V(10), rHip=V(6, 0, 3), rKnee=V(-10), lHip=V(-4, 0, -3), lKnee=V(-6), bothAnkle=V(-25))
PK += [
    (1.20, pose(STAND, root=((0, STAND_Y - 0.3, Z0), (0, 0, 0)), waist=V(-15), bothHip=V(35, 0, 4), bothKnee=V(-55), bothAnkle=V(20),
                bothShoulder=V(-20, 0, -10), bothElbow=V(25))),
    (1.29, CROUCH), (1.34, LAUNCH), (1.45, moved(LAUNCH, (0, 24, 8.0))),
    (1.58, pose(moved(LAUNCH, (0, 31.0, 7.2)), bothShoulder=V(120, 0, 15), bothKnee=V(-20))),
    (2.00, HOVER_P), (2.40, moved(HOVER_P, (0, 30.15, 7))), (2.77, moved(HOVER_P, (0, 30.05, 7))),
    (2.90, T_POSE), (2.93, Y_POSE), (3.60, pose(moved(Y_POSE, (0, 30.35, 7)), bothShoulder=V(0, 0, 145))),
    (4.30, moved(Y_POSE, (0, 30.3, 7))), (5.30, pose(moved(Y_POSE, (0, 30.4, 7)), bothShoulder=V(0, 0, 125))),
    (6.80, CONDUCT), (6.95, WIND), (7.20, POINT),
    (7.26, pose(POINT, rShoulder=V(58, 0, 6), waist=V(-10), root=((0, 30.2, 7), (0, -6, 0)))), (7.45, POINT),
]
for i, t in enumerate((9.5, 11.0, 12.5)):  # breathing while the rain falls
    PK.append((t, pose(POINT, root=((0, 30.25 + (0.12 if i % 2 else -0.1), 7), (0, -4, 0)), waist=V(-6 + (2 if i % 2 else -2)))))
RETREAT = (0, 26, 26)  # out of every upward shot of the vortex and the colossus
PK += [(12.72, pose(POINT, root=((0, 30.2, 7), (0, -12, 0)))), (13.0, pose(CONDUCT, root=(RETREAT, (0, 0, 0)))),
       (15.0, pose(CONDUCT, root=((0, 26.3, 26), (0, 0, 0)))), (17.0, pose(CONDUCT, root=((0, 25.9, 26), (0, 0, 0))))]
LAND = (3.0, STAND_Y, 10.5)
LAND_YAW = 35
HERO = pose(root=((LAND[0], 2.1, LAND[2]), (LAND_YAW, -10, 0)), waist=V(-30), neck=V(10), lHip=V(90, 0, -4), lKnee=V(-90), lAnkle=V(0),
            rHip=V(10, 0, 4), rKnee=V(-100), rAnkle=V(-30), rShoulder=V(30, 0, 18), rElbow=V(10), lShoulder=V(-20, 0, -30), lElbow=V(40))
PK += [
    (17.85, pose(CONDUCT, root=(RETREAT, (0, 0, 0)))),
    (18.20, pose(HOVER_P, root=((1.5, 17, 19), (LAND_YAW * 0.5, 0, 0)), bothShoulder=V(0, 0, 60), bothHip=V(40, 0, 4), bothKnee=V(-60))),
    (18.75, pose(HOVER_P, root=((2.8, 5.0, 10.3), (LAND_YAW, 0, 0)), bothShoulder=V(0, 0, 70), bothHip=V(50, 0, 4), bothKnee=V(-80))),
    (18.90, HERO), (19.25, pose(HERO, root=((LAND[0], 2.6, LAND[2]), (LAND_YAW, -6, 0)))),
    (19.60, moved(STAND, LAND, (LAND_YAW, 0, 0))), (20.0, moved(STAND, LAND, (LAND_YAW, 0, 0))),
]
apply_keys(PLAYER, PK)
for ob in [o for o in ROOT.objects if o.parent is PLAYER]:  # first person from 19.4: the body goes, as in the game
    for t, hidden in ((0, False), (19.4, True)):
        ob.hide_render = ob.hide_viewport = hidden
        ob.keyframe_insert("hide_render", frame=F(t))
        ob.keyframe_insert("hide_viewport", frame=F(t))

# Dummy: dazed, shaken by the near misses, slumps to its knees, thrown by the colossus ----------------
STUN = pose(root=((0, STAND_Y - 0.15, 0), (180, -4, 0)), waist=V(-14), neck=V(-18, 0, 12), bothShoulder=V(4, 0, -2), rShoulder=V(10, 0, 0),
            bothElbow=V(12), bothHip=V(6, 0, 2), bothKnee=V(-16), bothAnkle=V(8), bothWrist=V(0))
KNEEL = pose(root=((0, 2.15, 0.3), (180, -8, 0)), waist=V(-35), neck=V(-30, 10, 8), bothHip=V(-5, 0, 6), bothKnee=V(-95), bothAnkle=V(-20),
             bothShoulder=V(25, 0, -4), bothElbow=V(10), bothWrist=V(0))
DK = []
for i in range(0, 29):  # sway 0 .. 9.8 s
    t = i * 0.35
    s = 1 if i % 2 else -1
    DK.append((t, pose(STUN, root=((0.08 * s, STAND_Y - 0.15, 0), (180 + 6 * s, -4, 5 * s)), neck=V(-18, 4 * s, 12 - 14 * s))))
HITS = [10.05, 10.30, 10.47, 10.70, 10.85, 11.08, 11.22, 11.45, 11.60, 11.83, 12.00, 12.20]
SHOTS = [  # [(t, eye, target, fov[, roll])]
    [(0.00, (3.6, 2.7, -6.8), (0, 3.6, 9.5), 38), (1.17, (3.3, 2.7, -6.0), (0, 3.6, 9.3), 36)],
    [(1.20, (10, 1.0, 26), (0, 12.2, 8.5), 64), (1.97, (9.8, 1.0, 25.6), (0, 13, 8.5), 62)],
    [(2.00, (0.35, 31.2, 1.6), (0, 31.3, 7), 46), (2.90, (0.3, 31.3, 2.3), (0, 31.4, 7), 44)],
    [(2.93, (0, 23, 31), (0, 33, 0), 55), (3.60, (0, 22.6, 31.8), (0, 33, 0), 55), (4.17, (0, 22.2, 32.5), (0, 33, 0), 56)],
    [(4.20, (-34, 31, 22), (-52, 47, -28), 62, -6), (5.27, (-32, 32, 17), (-50, 48, -32), 62, -8)],
    [(5.30, (9, 3.5, 30), (0, 52, -6), 72), (6.20, (12, 3.0, 40), (0, 50, -10), 72), (6.45, (12, 3.0, 40), (0, 48, -10), 72),
     (6.77, (5, 7, 15), (0, 2.5, 0), 60)],
    [(6.80, (14, 27.5, 10), (-6, 35, 1), 46), (8.37, (13.3, 27.7, 9.6), (-6, 35, 1), 45)],
    [(8.40, (-1.4, 3.6, -2.6), (2, 62, 9), 76, 0), (9.90, (-1.3, 3.55, -2.4), (2, 62, 9), 72, 14)],
    [(9.93, (11, 1.9, 7.5), (0, 3.0, 0), 50), (10.97, (8.8, 1.8, 6.0), (0, 3.0, 0), 48)],
    [(11.00, (0.6, 2.6, 6.2), (0, 3.4, 0), 46), (11.37, (0.6, 2.6, 5.9), (0, 3.4, 0), 46)],
    [(11.40, (-5.5, 6.5, 6.0), (0, 2.6, 0), 44), (11.87, (-5.2, 6.3, 5.7), (0, 2.6, 0), 44)],
    [(11.90, (-7.5, 2.4, -2), (0, 3.0, 0), 48), (12.27, (-7.2, 2.4, -1.8), (0, 3.0, 0), 48)],
    [(12.30, (26, 7, 42), (0, 30, 0), 72), (12.67, (27, 7.5, 43), (0, 29, 0), 72)],
    [(12.70, (3.2, 1.0, 9.0), (0, 2.2, 0), 62), (12.97, (3.1, 1.0, 8.8), (0, 2.2, 0), 62)],
    [(13.00, (2.2, 1.3, 6.5), (0, 70, -3), 72), (13.97, (2.2, 1.2, 6.5), (0, 90, -3), 72)],
    [(14.00, (-5.5, 2.0, -1.0), (-8, 160, -5.6), 22), (14.87, (-5.5, 2.0, -1.0), (-8, 160, -5.6), 16)],
    [(14.90, (-3, 5.5, 14), (-8, 70, -5), 55), (15.27, (-3, 5.6, 13.5), (-8, 70, -5), 54)],
    [(15.30, (-4.5, 1.6, 3.5), (-8, 70, -5), 60), (15.53, (-4.5, 1.6, 3.4), (-8, 70, -5), 60)],
    [(15.55, (-1.0, 1.3, 5.5), (-8, 40, -5), 68), (16.87, (-0.6, 1.3, 6.2), (-8, 40, -5), 68)],
    [(16.90, (-26, 88, 18), (-9, 81, -5), 50), (17.57, (-24.5, 87.4, 16.5), (-9, 81, -5), 48)],
    [(17.60, (-3.5, 76, 0), (-8, 40, -5), 60), (17.83, (-3.5, 30, 0), (-8, 0, -5), 60)],
    [(17.85, (24, 2.6, 33), (-4, 22, -4), 55), (19.37, (21, 2.8, 31), (-4, 22, -4), 55)],
    [(19.40, (LAND[0], 4.6, LAND[2]), (-8, 22, -5), 70), (20.0, (LAND[0] - 0.1, 4.6, LAND[2]), (-8, 23, -6), 70)],
]
LOW_EYES = [Vector((k[1][0], 0, k[1][2])) for shot in SHOTS for k in shot if k[1][1] < 8]  # lenses near the ground
HIT_EYES = [Vector((k[1][0], 0, k[1][2])) for shot in SHOTS for k in shot if 9.9 < k[0] < 13.0 and k[1][1] < 8]


def seg_dist(p, a, b):
    ab = b - a
    u = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (p - (a + ab * u)).length


hit_points = []
for k, h in enumerate(HITS):
    for _ in range(100):  # a near miss beside it, never through it, nor between it and the lenses of the hits
        a = rng.uniform(0, 2 * math.pi)
        hp = Vector((2.7 * math.cos(a), 0, 2.7 * math.sin(a)))
        if all(hp.angle(e) > math.radians(35) for e in HIT_EYES) and all((hp - e).length > 4.0 for e in LOW_EYES):
            break
    hit_points.append(hp)
    away = -hp.normalized()
    base = blend(STUN, KNEEL, (k + 1) / len(HITS) * 0.6)
    (bx, by, bz), (yaw, pitch, roll) = base["root"]
    jerk = pose(base, root=((bx + away.x * 0.35, by, bz + away.z * 0.35), (yaw + rng.uniform(-14, 14), pitch + 14 * away.z, roll - 14 * away.x)),
                waist=V(rng.uniform(-30, 15), rng.uniform(-25, 25), rng.uniform(-20, 20)), neck=V(rng.uniform(-30, 25), rng.uniform(-30, 30), rng.uniform(-20, 20)),
                rShoulder=V(rng.uniform(-60, 120), 0, rng.uniform(20, 110)), lShoulder=V(rng.uniform(-60, 120), 0, -rng.uniform(20, 110)),
                rElbow=V(rng.uniform(0, 90)), lElbow=V(rng.uniform(0, 90)))
    DK += [(h - 1 / FPS, base), (h + 1 / FPS, jerk), (h + 4 / FPS, blend(jerk, base, 0.6))]
DK += [(12.70, KNEEL), (15.70, pose(KNEEL, neck=V(-34, 4, 10)))]
# the throw: up, over and down on its back, tumbling with flailing limbs
LIE = pose(root=((14, 0.6, 9.5), (180 + 30, 90, 0)), waist=V(4), neck=V(10, 20, 0), bothShoulder=V(0, 0, 70), bothElbow=V(20),
           bothHip=V(10, 0, 20), bothKnee=V(-25), bothAnkle=V(10))
FLAIL_A = pose(KNEEL, waist=V(25), neck=V(30), bothShoulder=V(-120, 0, 100), bothElbow=V(10), bothHip=V(-40, 0, 30), bothKnee=V(-10))
FLAIL_B = pose(KNEEL, waist=V(-10, 20), neck=V(-20), rShoulder=V(150, 0, 40), lShoulder=V(-60, 0, -120), rHip=V(70, 0, 10), lHip=V(-30, 0, -40),
               bothKnee=V(-70), bothElbow=V(60))
T0, T1, START, LANDP, PEAK = 15.75, 18.9, Vector((0, 2.15, 0.3)), Vector((14, 0.6, 9.5)), 21.0
steps = 16
for i in range(steps + 1):
    u = i / steps
    t = T0 + (T1 - T0) * u
    p = START.lerp(LANDP, u)
    p.y += 4 * PEAK * u * (1 - u)
    fl = FLAIL_A if i % 2 else FLAIL_B
    DK.append((t, pose(fl, root=(tuple(p), (180 + 30 * u, -8 + (540 + 98) * u, 40 * math.sin(math.pi * u))))))
DK += [(19.05, pose(LIE, root=((14.3, 1.1, 9.7), (210, 80, 0)))), (19.2, LIE), (20.0, LIE)]
apply_keys(DUMMY, DK)


# Camera: shots with hard cuts (each shot's last key holds until the next shot's first) -----------------
def cam_pose(eye, tgt, roll=0.0):
    e, t = to_b(eye), to_b(tgt)
    q = (t - e).to_track_quat("-Z", "Y")
    if roll:
        q = q @ Quaternion((0, 0, 1), math.radians(roll))
    return e, q


cam = obj("Camera", bpy.data.cameras.new("SR_Camera"))
scene.camera = cam
cam.data.sensor_fit = "VERTICAL"
cam.data.sensor_height = 24
cam.data.clip_start, cam.data.clip_end = 0.1, 2000
cam.rotation_mode = "QUATERNION"
prev_q = None
hold_frames = set()
for shot in SHOTS:
    for i, k in enumerate(shot):
        t, eye, tgt, fov = k[:4]
        roll = k[4] if len(k) > 4 else 0.0
        e, q = cam_pose(eye, tgt, roll)
        if prev_q is not None and prev_q.dot(q) < 0:
            q.negate()
        prev_q = q
        cam.location, cam.rotation_quaternion = e, q
        cam.data.lens = cam.data.sensor_height / 2 / math.tan(math.radians(fov) / 2)
        cam.keyframe_insert("location", frame=F(t))
        cam.keyframe_insert("rotation_quaternion", frame=F(t))
        cam.data.keyframe_insert("lens", frame=F(t))
    hold_frames.add(F(shot[-1][0]))
# a slam shake on the base shot (V-X), decaying
for i in range(1, 20):
    t = 15.75 + i * 2 / FPS
    if t >= 16.87:
        break
    amp = 0.45 * (1 - (t - 15.75) / 0.7) if t < 16.45 else 0.0
    e, q = cam_pose((-1.0 + 0.4 * (t - 15.55) + rng.uniform(-amp, amp), 1.3 + rng.uniform(-amp, amp), 5.5 + 0.5 * (t - 15.55)), (-8, 40, -5))
    if prev_q is not None and prev_q.dot(q) < 0:
        q.negate()
    cam.location, cam.rotation_quaternion = e, q
    cam.keyframe_insert("location", frame=F(t))
    cam.keyframe_insert("rotation_quaternion", frame=F(t))


# the hits (9.9-12.3 s): the camera takes every blow - a zoom kick, a jolt and a roll that settle in 6 frames
def base_at(t):  # the shot's own path at t, between its keys
    for shot in SHOTS:
        for a, b in zip(shot, shot[1:]):
            if a[0] <= t <= b[0]:
                u = (t - a[0]) / (b[0] - a[0])
                ra, rb = (a[4] if len(a) > 4 else 0.0), (b[4] if len(b) > 4 else 0.0)
                return (Vector(a[1]).lerp(Vector(b[1]), u), Vector(a[2]).lerp(Vector(b[2]), u), a[3] + (b[3] - a[3]) * u,
                        ra + (rb - ra) * u, shot[-1][0])
    return None


kick = random.Random(1210)  # its own generator: the dome and the rain keep their layout
ROT_FC = sorted((fc for fc in fcurves_of(cam) if fc.data_path == "rotation_quaternion"), key=lambda fc: fc.array_index)
for n, h in enumerate(HITS):
    nxt = HITS[n + 1] if n + 1 < len(HITS) else 99.0
    side = kick.choice((-1, 1))
    for df, amp in ((0, 1.0), (2, -0.55), (4, 0.25), (6, 0.0)):
        t = h + df / FPS
        base = base_at(t)
        if base is None or t >= base[4] - 0.5 / FPS or t >= nxt - 0.5 / FPS:
            break
        eye, tgt, fov, roll, _ = base
        jolt = Vector((kick.uniform(-1, 1), kick.uniform(-0.6, 1), kick.uniform(-1, 1))) * 0.3 * amp
        e, q = cam_pose(tuple(eye + jolt), tuple(tgt + jolt * 1.6), roll + 5 * side * amp)
        if Quaternion([fc.evaluate(F(t)) for fc in ROT_FC]).dot(q) < 0:  # same sign as the path it sits on
            q.negate()
        cam.location, cam.rotation_quaternion = e, q
        cam.data.lens = cam.data.sensor_height / 2 / math.tan(math.radians(fov * (1 - 0.1 * amp)) / 2)
        cam.keyframe_insert("location", frame=F(t))
        cam.keyframe_insert("rotation_quaternion", frame=F(t))
        cam.data.keyframe_insert("lens", frame=F(t))
for idb in (cam, cam.data):
    for fc in fcurves_of(idb):
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT" if int(round(kp.co.x)) in hold_frames else "BEZIER"
            kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
        fc.update()


# The dome: portals blooming from behind the player, a rim, a rune circle at the zenith and its rays -----
def on_dome(el, az, r=DOME_R):
    return Vector((r * math.cos(el) * math.sin(az), r * math.sin(el), r * math.cos(el) * math.cos(az)))


def ray_sphere(o, d, r=DOME_R):
    b = o.dot(d)
    c = o.dot(o) - r * r
    return o + d * (-b + math.sqrt(b * b - c))


BLOOM_FROM = ray_sphere(Vector((0, 23, 31)), (HOVER + Vector((0, 1, 0)) - Vector((0, 23, 31))).normalized())
portal_me = portal_mesh()
PORTALS = []
N_PORTALS = 470
s_lo, s_hi = math.sin(math.radians(20)), math.sin(math.radians(86))
golden = math.pi * (3 - math.sqrt(5))
for i in range(N_PORTALS):
    s = s_lo + (s_hi - s_lo) * (i + 0.5) / N_PORTALS
    el = math.asin(s) + rng.uniform(-0.01, 0.01)
    az = i * golden + rng.uniform(-0.04, 0.04)
    p = on_dome(el, az, DOME_R + rng.uniform(-1.5, 1.5))
    PORTALS.append(p)
ang_max = max(p.angle(BLOOM_FROM) for p in PORTALS)
portal_parent = empty("Portals")
for i, p in enumerate(PORTALS):
    ob = obj("Portal%03d" % i, portal_me, to_b(p), portal_parent)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = face_quat(to_b(Vector((0, 8, 0)) - p)) @ Quaternion((0, 0, 1), rng.uniform(0, 6.28))
    size = rng.uniform(2.7, 3.7)
    t_open = 3.60 + 0.52 * (p.angle(BLOOM_FROM) / ang_max) ** 0.8 + rng.uniform(0, 0.04)
    key_scale(ob, 0, 0.0)
    key_scale(ob, t_open - 1 / FPS, 0.0)
    key_scale(ob, t_open + 3 / FPS, size * 1.18)
    key_scale(ob, t_open + 6 / FPS, size)
    t_close = 12.72 + rng.uniform(0, 0.24)  # the dome shuts before the vortex (the colossus is above it)
    key_scale(ob, t_close - 3 / FPS, size)
    key_scale(ob, t_close, 0.0)
    interp(ob, "BEZIER")
    interp(ob, "CONSTANT", {F(0), F(t_open - 1 / FPS)})

rim = obj("DomeRim", ring_mesh("SR_RimMesh", PORTAL_RIM, inner=0.985), to_b((0, DOME_R * math.sin(math.radians(19)), 0)))
rim_r = DOME_R * math.cos(math.radians(19))
key_scale(rim, 0, 0.0)
key_scale(rim, 3.25, (rim_r * 0.9, rim_r * 0.9, 1))
key_scale(rim, 3.55, (rim_r, rim_r, 1))
key_scale(rim, 13.0, (rim_r, rim_r, 1))
key_scale(rim, 13.05, 0.0)
interp(rim, "CONSTANT", {F(0), F(13.0)})
rune = obj("RuneCircle", rune_circle_mesh(), to_b((0, RUNE_Y, 0)))
rune.rotation_mode = "XYZ"
rune.rotation_euler = (math.pi, 0, 0)  # face down
key_scale(rune, 0, 0.0)
key_scale(rune, 3.9 - 1 / FPS, 0.0)
key_scale(rune, 4.15, 19.5)
key_scale(rune, 4.4, 18.0)
key_scale(rune, 12.85, 18.0)
key_scale(rune, 13.05, 0.0)
interp(rune, "CONSTANT", {F(0), F(3.9 - 1 / FPS)})
for t, a in ((3.9, 0.0), (20.0, math.radians(170))):
    rune.rotation_euler = (math.pi, 0, a)
    rune.keyframe_insert("rotation_euler", frame=F(t))
interp(rune, "LINEAR", {F(3.9), F(20.0)})
ray_me = box_mesh("SR_RayMesh", PORTAL_RIM)
for k in range(16):  # rays from the circle down the dome to the rim, in arcs of short bars
    az = 2 * math.pi * k / 16
    pts = []
    for j in range(9):
        el = math.radians(76 - j * (56 / 8))
        pts.append(on_dome(el, az, DOME_R - 1.2) if j else Vector((18 * math.sin(az), RUNE_Y - 0.3, 18 * math.cos(az))))
    for j in range(8):
        a, b = to_b(pts[j]), to_b(pts[j + 1])
        bar = obj("Ray%02d_%d" % (k, j), ray_me, (a + b) / 2)
        bar.rotation_mode = "QUATERNION"
        bar.rotation_quaternion = face_quat(b - a)
        for t, s in ((0, 0.0), (4.40 + j * 0.03 - 1 / FPS, 0.0), (4.40 + j * 0.03, 1.0), (12.95 - 1 / FPS, 1.0), (12.95, 0.0)):
            bar.scale = (0.28 * s, 0.28 * s, (b - a).length * s)
            bar.keyframe_insert("scale", frame=F(t))
        interp(bar, "CONSTANT")

# beams and waves --------------------------------------------------------------------------------------
cyl = cylinder_mesh("SR_CylMesh", BEAM)
launch_beam = obj("LaunchBeam", cyl, to_b((0, 0, Z0 - 0.2)))
for t, r, h in ((0, 0, 0), (1.32, 0, 0), (1.34, 1.4, 31), (1.5, 1.1, 31), (1.75, 0.0, 31)):
    launch_beam.scale = (r, r, h)
    launch_beam.keyframe_insert("scale", frame=F(t))
interp(launch_beam, "CONSTANT", {F(0), F(1.32)})
pillar = obj("Pillar", cyl, to_b(HOVER + Vector((0, 1, 0))))
for t, r in ((0, 0.0), (NIGHT_T - 1 / FPS, 0.0), (NIGHT_T, 1.1), (3.6, 0.9), (4.0, 0.0)):
    pillar.scale = (r, r, 320)
    pillar.keyframe_insert("scale", frame=F(t))
interp(pillar, "CONSTANT", {F(0), F(NIGHT_T - 1 / FPS)})
ring_me = ring_mesh("SR_WaveMesh", WAVE, inner=0.97)
horizon = obj("HorizonWave", ring_me, to_b(HOVER + Vector((0, 1, 0))))
for t, r in ((0, 0.0), (2.97, 0.0), (3.0, 5.0), (3.4, 250.0), (3.45, 0.0)):
    horizon.scale = (r, r, 1)
    horizon.keyframe_insert("scale", frame=F(t))
interp(horizon, "CONSTANT", {F(0), F(2.97), F(3.4)})

# The rain: swords leave the portals and stick in the ground; the first ones from portals the pointing
# shot can see, a dozen near misses round the dummy on its jerks, the rest over the whole plaza ---------
E8, L8 = Vector((14, 27.5, 10)), Vector((-6, 35, 1))
view8 = (L8 - E8).normalized()
HIGH = [p for p in PORTALS if p.y > DOME_R * math.sin(math.radians(48))]  # steep falls: swords that stand, not lie
visible8 = [p for p in HIGH if (p - E8).normalized().angle(view8) < math.radians(26)]
SIGHT = [e for e in LOW_EYES if e.length < 16]  # lenses looking at the dummy: keep a lane open
RAIN_SPEED = 160.0
rain_parent = empty("Rain")
rain = []  # (launch t, portal, ground point)
for k in range(40):  # 7.25 .. 8.4, sparse then denser
    t = 7.25 + 1.15 * (k / 40) ** 1.4
    rain.append((t, rng.choice(visible8 or HIGH), None))
for hp, h in zip(hit_points, HITS):
    p = rng.choice(HIGH)
    rain.append((h - (p - hp).length / RAIN_SPEED, p, hp))
N_RAIN = 230
for k in range(N_RAIN):
    t = 8.4 + 3.9 * (k / N_RAIN) ** 0.85 + rng.uniform(-0.05, 0.05)
    rain.append((t, rng.choice(HIGH), None))


def ground_point():
    for _ in range(200):
        r = rng.uniform(3.0, 12.0) if rng.random() < 0.4 else rng.uniform(12, 42)
        a = rng.uniform(0, 2 * math.pi)
        gp = Vector((r * math.cos(a), 0, r * math.sin(a)))
        if (all((gp - e).length > 4.5 for e in LOW_EYES) and all(seg_dist(gp, e, Vector()) > 2.6 for e in SIGHT)
                and (gp - COLOSSUS_AT).length > 8):
            return gp
    return gp


for i, (t, p, gp) in enumerate(rain):
    if gp is None:
        gp = ground_point()
    d = (gp - p).normalized()
    tip = gp + d * 1.8
    start, end = p, tip - d * SMALL_LEN
    t_land = t + (end - start).length / RAIN_SPEED
    sw = obj("Sword%03d" % i, small_mesh, to_b(start), rain_parent)
    sw.rotation_mode = "QUATERNION"
    sw.rotation_quaternion = face_quat(to_b(-d))  # the grip (+Z) back along the flight
    for tt, loc, s in ((0, start, 0.0), (t - 1 / FPS, start, 0.0), (t, start, 1.0), (t_land, end, 1.0)):
        sw.location, sw.scale = to_b(loc), (s, s, s)
        sw.keyframe_insert("location", frame=F(tt))
        sw.keyframe_insert("scale", frame=F(tt))
    interp(sw, "LINEAR")
    interp(sw, "CONSTANT", {F(0), F(t - 1 / FPS)})

# the vortex: streaks curl up round the dummy into a ring that rises away into the clouds ---------------
streak_me = box_mesh("SR_StreakMesh", GLOW)
vortex_parent = empty("Vortex")
for i in range(130):
    th0, r0, y0 = rng.uniform(0, 2 * math.pi), rng.uniform(6, 30), rng.uniform(2, 20)
    st = obj("Streak%02d" % i, streak_me, (0, 0, 0), vortex_parent)
    st.rotation_mode = "QUATERNION"
    prev = None
    for j in range(16):
        u = j / 15
        t = 13.0 + u
        th = th0 + 7.5 * u + 2.0 * u * u
        r = r0 * (1 - u) ** 1.5 + 2 + 4 * u
        p = Vector((r * math.sin(th), y0 + 115 * u * u, r * math.cos(th)))
        st.location = to_b(p)
        if prev is not None:
            st.rotation_quaternion = face_quat(to_b(p - prev))
        s = 0.0 if j in (0, 15) else (1.0 if u < 0.85 else 1 - (u - 0.85) / 0.15)
        st.scale = (0.32 * s, 0.32 * s, 6.0 * s)
        for path in ("location", "rotation_quaternion", "scale"):
            st.keyframe_insert(path, frame=F(t))
        prev = p
    interp(st, "LINEAR")

# storm: a cloud deck over everything, and bolts on the flashes ----------------------------------------
cloud_me = sphere_mesh("SR_CloudMesh", CLOUD, 24, 12)
for _poly in cloud_me.polygons:
    _poly.use_smooth = True
for i in range(46):
    a, d = rng.uniform(0, 2 * math.pi), 160 * math.sqrt(rng.random())
    c = obj("Cloud%02d" % i, cloud_me, to_b((d * math.sin(a), rng.uniform(150, 185), d * math.cos(a))))
    sx, sy, sz = rng.uniform(22, 40), rng.uniform(5, 9), rng.uniform(18, 34)
    for t, s in ((0, 0.0), (13.4, 0.0), (13.9, 1.0), (19.4, 1.0), (19.45, 0.0)):
        c.scale = (sx * s, sz * s, sy * s)
        c.keyframe_insert("scale", frame=F(t))
    interp(c, "CONSTANT", {F(0), F(19.4)})
bolt_me = box_mesh("SR_BoltMesh", BOLT)
FLASHES = [14.03, 14.27, 15.60, 16.12, 17.25, 17.50]
for n, ft in enumerate(FLASHES):
    a = rng.uniform(0, 2 * math.pi)
    p = Vector((60 * math.sin(a), 150, 60 * math.cos(a)))
    for j in range(8):
        q = p + Vector((rng.uniform(-9, 9), -rng.uniform(10, 18), rng.uniform(-9, 9)))
        seg = obj("Bolt%d_%d" % (n, j), bolt_me, to_b((p + q) / 2))
        seg.rotation_mode = "QUATERNION"
        seg.rotation_quaternion = face_quat(to_b(q - p))
        ln = (q - p).length
        for t, s in ((0, 0.0), (ft - 1 / FPS, 0.0), (ft, 1.0), (ft + 3 / FPS, 0.0)):
            seg.scale = (0.5 * s, 0.5 * s, ln * s)
            seg.keyframe_insert("scale", frame=F(t))
        interp(seg, "CONSTANT")
        p = q
    flash = obj("Flash%d" % n, bpy.data.lights.new("SR_Flash%d" % n, "POINT"), to_b((p.x, 140, p.z)))
    flash.data.color = (0.8, 0.85, 1.0)
    peak = 1.5e5 if ft < 15 else 6e5  # the telephoto tip shot sees the cloud deck up close: a dimmer flash
    for t, e in ((0, 0), (ft - 1 / FPS, 0), (ft, peak), (ft + 3 / FPS, 0)):
        flash.data.energy = e
        flash.data.keyframe_insert("energy", frame=F(t))
    interp(flash.data, "CONSTANT")

# The colossus: falls through the clouds, glints, slams in beside the dummy ----------------------------
colossus = empty("Colossus")
colossus.rotation_mode = "QUATERNION"
colossus.rotation_quaternion = Quaternion()
blade = obj("ColossusBlade", col_blade, (0, 0, 0), colossus)
zig = obj("ColossusZig", col_zig, (0, 0, 0), colossus)
hilt = obj("ColossusHilt", col_hilt, (0, 0, 0), colossus)
TIP = [(14.00, 175), (14.47, 152), (14.90, 112), (15.30, 62), (15.62, 15), (15.75, -10)]


def tip_y(t):
    if t <= TIP[0][0]:
        return TIP[0][1]
    for (ta, ya), (tb, yb) in zip(TIP, TIP[1:]):
        if t <= tb:
            return ya + (yb - ya) * (t - ta) / (tb - ta)
    return TIP[-1][1]


for f in range(F(13.9), F(15.75) + 1):
    t = (f - 1) / FPS
    colossus.location = to_b(COLOSSUS_AT + Vector((0, tip_y(t) + COL["L"], 0)))
    colossus.keyframe_insert("location", frame=f)
interp(colossus, "LINEAR")
for t, s in ((0, 0.0), (13.9, 1.0), (15.80 - 1 / FPS, 1.0), (15.80, 0.0), (15.93, 1.0)):
    blade.scale = (s, s, s)
    blade.keyframe_insert("scale", frame=F(t))
interp(blade, "CONSTANT")
for t, s in ((0, 0.0), (15.80 - 1 / FPS, 0.0), (15.80, 1.0), (15.93, 0.0)):
    zig.scale = (s, s, s)
    zig.keyframe_insert("scale", frame=F(t))
interp(zig, "CONSTANT")
for t, s in ((0, 0.0), (13.9 - 1 / FPS, 0.0), (13.9, 1.0)):
    hilt.scale = (s, s, s)
    hilt.keyframe_insert("scale", frame=F(t))
interp(hilt, "CONSTANT")
# the tip's white diamond and its ring wave, then rings round the falling blade
glint = obj("TipGlint", sphere_mesh("SR_GlintMesh", GLOW_WHITE, 4, 2), (0, 0, -COL["L"]), colossus)
for t, s in ((0, 0.0), (14.47 - 1 / FPS, 0.0), (14.47, 3.5), (14.6, 5.0), (14.75, 0.0)):
    glint.scale = (s, s, s * 1.6)
    glint.keyframe_insert("scale", frame=F(t))
interp(glint, "LINEAR")
interp(glint, "CONSTANT", {F(0), F(14.47 - 1 / FPS)})
for n, (t0, r1) in enumerate(((14.47, 40.0), (14.80, 26.0), (15.0, 22.0), (15.2, 18.0))):
    w = obj("TipWave%d" % n, ring_me, (0, 0, -COL["L"] + 4 + 3 * n), colossus)
    for t, r in ((0, 0.0), (t0 - 1 / FPS, 0.0), (t0, 4.0), (t0 + 0.3, r1), (t0 + 0.33, 0.0)):
        w.scale = (r, r, 1)
        w.keyframe_insert("scale", frame=F(t))
    interp(w, "CONSTANT", {F(0), F(t0 - 1 / FPS), F(t0 + 0.3)})
# its own orange light, so the tip lights the clouds it falls through and the plaza after the slam
tip_light = obj("TipLight", bpy.data.lights.new("SR_TipLight", "POINT"), (0, 0, -COL["L"] + 8), colossus)
tip_light.data.color = (1.0, 0.55, 0.2)
for t, e in ((0, 0), (13.9, 0), (14.3, 4e4), (15.75, 4e4), (15.8, 0)):
    tip_light.data.energy = e
    tip_light.data.keyframe_insert("energy", frame=F(t))
embers = obj("Embers", bpy.data.lights.new("SR_Embers", "POINT"), to_b((4, 5, 10)))
embers.data.color = (1.0, 0.6, 0.25)
for t, e in ((0, 0), (15.75, 0), (15.8, 1.2e4), (17.85, 8e3), (20.0, 6e3)):
    embers.data.energy = e
    embers.data.keyframe_insert("energy", frame=F(t))
# the red ribbon at the guard, fluttering from the slam on
ribbon_me = box_mesh("SR_RibbonMesh", RIBBON, hull=0.08)
W = COL["W"]
for j in range(8):
    seg = obj("Ribbon%d" % j, ribbon_me, (0, 0, 0), colossus)
    seg.rotation_mode = "XYZ"
    seg.scale = (W * 0.26, 0.15, W * 0.36)
    for f in range(F(13.9), F(END_T) + 1, 2):
        t = (f - 1) / FPS
        amp = 0.25 + (1.0 if t > 15.75 else 0.0) * math.exp(-max(0, t - 15.75) * 0.4)
        x = W * 0.78 + j * W * 0.06 + amp * W * 0.25 * math.sin(6 * t - j * 0.8) * (j / 7)
        y = amp * W * 0.35 * math.sin(4.2 * t - j * 0.9) * (j / 7)
        z = W * 0.12 - j * W * 0.33
        seg.location = (x, y, z)
        seg.rotation_euler = (0.4 * amp * math.sin(4.2 * t - j * 0.9), 0.3 * amp * math.sin(6 * t - j * 0.8), 0)
        seg.keyframe_insert("location", frame=f)
        seg.keyframe_insert("rotation_euler", frame=f)
# the gem's spark burst
sparks_parent = empty("GemSparks", (0, 0, W * 0.13), colossus)
for i in range(40):
    sp = obj("Spark%02d" % i, streak_me, (0, 0, 0), sparks_parent)
    sp.rotation_mode = "QUATERNION"
    d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized()
    d.y = abs(d.y) + 0.4
    d.normalize()
    sp.rotation_quaternion = face_quat(d)
    for t, dist, s in ((0, 0, 0.0), (17.35 - 1 / FPS, 0, 0.0), (17.35, 1.0, 1.0), (17.6, rng.uniform(10, 18), 0.6), (17.62, 18, 0.0)):
        sp.location = d * dist
        sp.scale = (0.25 * s, 0.25 * s, 2.5 * s)
        sp.keyframe_insert("location", frame=F(t))
        sp.keyframe_insert("scale", frame=F(t))
    interp(sp, "LINEAR")
    interp(sp, "CONSTANT", {F(0), F(17.35 - 1 / FPS)})

# the slam: a ground ring, flung rubble, and two medium swords landing alongside -------------------------
slam = obj("SlamWave", ring_me, to_b(COLOSSUS_AT + Vector((0, 0.3, 0))))
for t, r in ((0, 0.0), (15.75 - 1 / FPS, 0.0), (15.75, 3.0), (16.25, 48.0), (16.3, 0.0)):
    slam.scale = (r, r, 1)
    slam.keyframe_insert("scale", frame=F(t))
interp(slam, "CONSTANT", {F(0), F(15.75 - 1 / FPS), F(16.25)})
rock_me = box_mesh("SR_RockMesh", ROCK, hull=0.06)
BASE_EYE = Vector((-0.8, 0, 5.8))
for i in range(36):
    rk = obj("Rubble%02d" % i, rock_me, to_b(COLOSSUS_AT))
    rk.rotation_mode = "XYZ"
    size = rng.uniform(0.8, 2.2)
    for _ in range(100):  # never across the base shot's lens (a rock landing on it blacked a frame out)
        a = rng.uniform(0, 2 * math.pi)
        v = Vector((math.cos(a) * rng.uniform(8, 22), rng.uniform(18, 36), math.sin(a) * rng.uniform(8, 22)))
        path = [COLOSSUS_AT + Vector((v.x, 0, v.z)) * (j / 15) for j in range(31)]
        if all((Vector((q.x, 0, q.z)) - BASE_EYE).length > 6 for q in path):
            break
    spin = Vector((rng.uniform(-9, 9), rng.uniform(-9, 9), rng.uniform(-9, 9)))
    for j in range(0, 26):
        t = 15.75 + j / FPS * 2
        dt = t - 15.75
        p = COLOSSUS_AT + Vector((v.x * dt, max(size / 2, 1 + v.y * dt - 0.5 * 60 * dt * dt), v.z * dt))
        rk.location = to_b(p)
        rk.rotation_euler = spin * dt
        rk.scale = (size, size, size) if j else (0, 0, 0)
        for path in ("location", "rotation_euler", "scale"):
            rk.keyframe_insert(path, frame=F(t))
    rk.scale = (0, 0, 0)
    rk.keyframe_insert("scale", frame=F(0))
    interp(rk, "LINEAR")
    interp(rk, "CONSTANT", {F(0)})
for n, (t_land, base, tilt) in enumerate(((16.30, Vector((-24, 0, 4)), 8), (16.55, Vector((5, 0, -22)), -7))):
    ms = obj("Medium%d" % n, medium_mesh)
    ms.rotation_mode = "QUATERNION"
    ms.rotation_quaternion = Quaternion((0, 1, 0), math.radians(tilt))
    for t, y in ((0, 220), (t_land - 0.36, 220), (t_land, MEDIUM["L"] - 6)):
        ms.location = to_b(base + Vector((0, y, 0)))
        ms.scale = (0, 0, 0) if t < t_land - 0.36 else (1, 1, 1)
        ms.keyframe_insert("location", frame=F(t))
        ms.keyframe_insert("scale", frame=F(t))
    interp(ms, "LINEAR")
    interp(ms, "CONSTANT", {F(0)})

# Markers, render ---------------------------------------------------------------------------------------
for t, name in MARKS:
    scene.timeline_markers.new(name, frame=F(t))
try:
    scene.render.engine = "BLENDER_EEVEE"
except TypeError:
    pass
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.resolution_percentage = int(opt("--scale", "50"))
try:
    scene.eevee.taa_render_samples = int(opt("--samples", "16"))
except AttributeError:
    pass
try:
    scene.view_settings.view_transform = "Standard"
except TypeError:
    pass
try:
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.5
    scene.render.motion_blur_position = "START"  # a shutter centred on a cut frame would ghost the shot before it
except AttributeError:
    pass
scene.frame_set(1)
print("sword rain built:", len(ROOT.objects), "objects,", F(END_T), "frames;", len(rain), "rain swords,", N_PORTALS, "portals")

save_path, frames_dir = opt("--save"), opt("--frames")
if save_path:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save_path))
if frames_dir:
    os.makedirs(frames_dir, exist_ok=True)
    if opt("--from"):  # render only a stretch: --from 8.4 --to 12.3 (seconds)
        scene.frame_start, scene.frame_end = F(float(opt("--from"))), F(float(opt("--to", str(END_T))))
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.join(os.path.abspath(frames_dir), "")
    bpy.ops.render.render(animation=True)
