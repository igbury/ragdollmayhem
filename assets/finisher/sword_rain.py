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


# Story time and film time. The storyboard below is written in story seconds (v3's 20 s timeline, which
# now starts at -1.0 with a longer walk). WARP maps them onto the ~40 s film (v4, Agor 2026-12-01: "about
# 40 s"): calm beats breathe (slope 2-4), snaps, launches and impacts keep full speed (slope 1), and a hold
# spreads a sliver of story over many frames, so everything freezes (the anime hold before or at contact).
# No slope is below 1, so two story keys never land on one film frame. Vault: "Impact frame'y w anime".
RAIN_HOLD = (12.20, 12.2005)  # the last, hardest rain hit: a 6-frame hit-stop on contact
SLAM_HOLD = (15.685, 15.69)   # the colossus' tip just above the dummy: a hold before contact
TIP_KEYS = [(13.70, 182), (14.20, 182), (14.45, 173), (14.70, 152), (15.10, 105), (15.30, 62), (15.62, 22), (15.75, -10)]
# v5 (Agor on v4): the close-up before T/Y lasts about 1 s (was 3.2); the colossus' gate, its slow way out
# and the plaza's scale shot get 3x (13.7-15.1).
# v7 (the red-orb and fire references): the hold grows to 0.7 s (a ring drawn round the blow, the implosion and
# three empty frames before the black one) and the aftermath by 1 s (a light pillar thinning to a hairline).
WARP = [(-1.0, 0.0), (1.58, 2.58), (2.00, 3.84), (2.77, 4.70), (2.93, 4.86), (6.80, 14.535), (7.20, 15.135),
        (9.90, 19.455), (RAIN_HOLD[0], 22.675), (RAIN_HOLD[1], 22.875), (12.30, 23.0143), (13.70, 25.8143),
        (14.70, 28.8143), (15.10, 30.0143), (15.62, 31.3143), (SLAM_HOLD[0], 31.4118), (SLAM_HOLD[1], 32.1118),
        (15.75, 32.1718), (16.90, 35.4718), (17.60, 36.8718), (17.85, 37.4968), (20.0, 40.7218)]


def W(t):  # story seconds -> film seconds
    if t <= WARP[0][0]:
        return WARP[0][1] + t - WARP[0][0]
    for (a, wa), (b, wb) in zip(WARP, WARP[1:]):
        if t <= b:
            return wa + (wb - wa) * (t - a) / (b - a)
    return WARP[-1][1] + t - WARP[-1][0]


def story(tf):  # film seconds -> story seconds
    if tf <= WARP[0][1]:
        return WARP[0][0] + tf - WARP[0][1]
    for (a, wa), (b, wb) in zip(WARP, WARP[1:]):
        if tf <= wb:
            return a + (b - a) * (tf - wa) / (wb - wa)
    return WARP[-1][0] + tf - WARP[-1][1]


def F(t):  # story seconds -> Blender frame
    return int(round(W(t) * FPS)) + 1


def after(t, frames):  # the story time `frames` film frames after t (before it if negative)
    return story(W(t) + frames / FPS)


def t_of(f):  # Blender frame -> story seconds
    return story((f - 1) / FPS)


C = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))  # Roblox <-> Blender, its own inverse


def to_b(p):
    return C @ Vector(p)


def lin(c):
    return (c / 255) ** 2.2


# Timeline (seconds), storyboard v1 ---------------------------------------------------------------------
MARKS = [
    (-1.00, "Start"), (1.20, "Launch"), (2.77, "TSnap"), (2.93, "Impact1"), (3.10, "Night"), (3.60, "PortalsBloom"),
    (4.20, "PortalWall"), (5.30, "DomeReveal"), (6.40, "WidePoint"), (7.20, "Point"), (7.22, "RainStart"),
    (7.74, "FollowSword"), (8.40, "FirstLanding"), (8.67, "LookUp"), (9.10, "Volley2"), (9.93, "RainHits"), (11.00, "ImpactFrames"), (12.30, "DomeSketch"),
    (12.40, "ColourBack"), (12.70, "SwordField"), (13.00, "Vortex"), (13.70, "Gate"), (14.08, "GateOpens"), (14.47, "TipGlint"),
    (14.70, "ScaleShot"),
    (14.90, "Title"), (15.30, "Sepia1"), (SLAM_HOLD[0], "HoldTip"), (15.75, "Slam"), (15.80, "Zigzag"), (16.20, "Sepia2"),
    (16.90, "Guard"), (17.35, "GemSparks"), (17.30, "PullBack"), (17.85, "Aftermath"), (18.90, "PlayerLand"),
    (19.40, "ToFirstPerson"), (20.00, "End"),
]
NIGHT_T = 3.10
HOVER = Vector((0, 30, 7))
COLOSSUS_AT = Vector((0, 0, 0))  # v8 (Agor: "it hits beside him"): right on the dummy
GATE_AT = COLOSSUS_AT + Vector((0, 178, 0))  # v5: the colossus comes out of a gate in the clouds right above its mark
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


MAT_BY_NAME = {}  # this build's materials by short name: the models' palette maps onto them


def material(name, rgb, emit=0.0, outline=False, rough=0.55, metal=0.0):
    m = bpy.data.materials.new("SR_" + name)
    MAT_BY_NAME[name] = m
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
HERO_INK = material("HeroInk", (10, 10, 14), outline=True)  # the characters' own outline: silhouettes take it
INK["fx_ink"] = HERO_INK["fx_ink"] = HERO_INK["fx_hero"] = 1.0
GOLD = material("Gold", (255, 180, 40), emit=0.35, rough=0.3, metal=0.5)
GOLD_DARK = material("GoldDark", (170, 100, 20), emit=0.15, rough=0.35, metal=0.5)
GOLD["fx_hero"] = GOLD_DARK["fx_hero"] = 1.0  # the swords are the action: black in silhouette cards
GLOW = material("Glow", (255, 205, 90), emit=2.2)
GLOW_WHITE = material("GlowWhite", (255, 246, 220), emit=4.0)
PORTAL_RIM = material("PortalRim", (255, 160, 30), emit=2.2)  # Agor: a bit more glow
PORTAL_IN = material("PortalInner", (255, 196, 80), emit=1.8)
PORTAL_HALO = material("PortalHalo", (255, 170, 50), emit=1.6)
_hn = PORTAL_HALO.node_tree.nodes
_mix, _tr = _hn.new("ShaderNodeMixShader"), _hn.new("ShaderNodeBsdfTransparent")
_out = next(n for n in _hn if n.type == "OUTPUT_MATERIAL")
_bsdf = next(n for n in _hn if n.type == "BSDF_PRINCIPLED")
_mix.inputs[0].default_value = 0.4  # 40 % halo over the night sky
PORTAL_HALO.node_tree.links.new(_tr.outputs[0], _mix.inputs[1])
PORTAL_HALO.node_tree.links.new(_bsdf.outputs[0], _mix.inputs[2])
PORTAL_HALO.node_tree.links.new(_mix.outputs[0], _out.inputs["Surface"])
try:
    PORTAL_HALO.surface_render_method = "BLENDED"
except (AttributeError, TypeError):
    pass
GRIP = material("Grip", (90, 30, 34))
RIBBON = material("Ribbon", (220, 30, 40), emit=0.5)
ROCK = material("Rock", (78, 72, 70))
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


# The models: assets/finisher/models/build_models.py builds every object of the finisher from the brief in
# the vault ("Finisher - deszcz mieczy - brief modeli") into sword_rain_models.blend, in metres with the
# swords' tips at their origins. Here they come in as studs, their palette swapped for this build's comic
# materials by name, assembled into the meshes the animation below moves, each with a black inverted hull.
MODELS_BLEND = os.path.join(REPO, "assets", "finisher", "models", "sword_rain_models.blend")
M2S = 1 / 0.28  # metres -> studs
MODEL = {}  # model object name -> (its mesh in studs, its rest place in its assembly in studs)


def model_material(m):
    short = m.name[5:].split(".")[0]  # SR_M_Gold(.001) -> Gold
    own = MAT_BY_NAME.get(short)
    if own is None:
        own = material(short, tuple(m["rgb"]), emit=m["emit"], rough=m["rough"], metal=m["metal"])
    if m.get("hero"):
        own["fx_hero"] = 1.0
    return own


COL_GOLD = material("ColossusGold", (255, 150, 45), emit=1.1, rough=0.3, metal=0.5)  # glows against the night
COL_GOLD_DARK = material("ColossusGoldDark", (200, 100, 25), emit=0.5, rough=0.35, metal=0.5)
COL_GOLD["fx_hero"] = COL_GOLD_DARK["fx_hero"] = 1.0  # the colossus stands out in silhouettes and the void
with bpy.data.libraries.load(MODELS_BLEND, link=False) as (_src, _dst):
    _dst.objects = [n for n in _src.objects if n.startswith("SR_") and not n.endswith("_Outline")]
for _ob in _dst.objects:
    _me = _ob.data
    _me.transform(Matrix.Scale(M2S, 4))
    for _i, _m in enumerate(_me.materials):
        _me.materials[_i] = model_material(_m)
    MODEL[_ob.name] = (_me, Vector(_ob["rest"]) * M2S)
    bpy.data.objects.remove(_ob)
NO_HULL = ("Glow", "GlowWhite", "Window", "Ink")


def model_mesh(name, parts, M=None, hull=0.0):
    """Model parts (each at its rest place) as one mesh with M applied, plus a hull `hull` studs thick."""
    M = M or Matrix()
    verts, faces, mis, mats, sharp = [], [], [], [], set()
    for part in parts:
        me, rest = MODEL[part]
        base = len(verts)
        remap = []
        for m in me.materials:
            if m not in mats:
                mats.append(m)
            remap.append(mats.index(m))
        verts += [M @ (v.co + rest) for v in me.vertices]
        faces += [tuple(i + base for i in poly.vertices) for poly in me.polygons]
        mis += [remap[poly.material_index] for poly in me.polygons]
        sharp |= {frozenset((e.vertices[0] + base, e.vertices[1] + base)) for e in me.edges if e.use_edge_sharp}

    def make(vs, fs, ms):
        out = bpy.data.meshes.new(name)
        out.from_pydata([tuple(v) for v in vs], [], fs)
        for m in mats:
            out.materials.append(m)
        for poly, mi in zip(out.polygons, ms):
            poly.material_index = mi
            poly.use_smooth = mats[mi] is not INK
        for e in out.edges:
            e.use_edge_sharp = frozenset(e.vertices) in sharp
        return out
    me = make(verts, faces, mis)
    if not hull:
        return me
    if INK not in mats:
        mats.append(INK)
    ink = mats.index(INK)
    bare = {i for i, m in enumerate(mats) if m.name[3:].split(".")[0] in NO_HULL}
    shell_v = [v.co + v.normal * hull for v in me.vertices]
    base = len(verts)
    shell_f = [tuple(reversed([i + base for i in f])) for f, mi in zip(faces, mis) if mi not in bare]
    bpy.data.meshes.remove(me)
    return make(verts + shell_v, faces + shell_f, mis + [ink] * len(shell_f))


def unit_mesh(name, part, hull=0.0, flat_base=False):
    """A model fitted into a unit box round the origin (rubble), or over a 2 x 2 footprint on z=0, 1 high (clouds)."""
    me = MODEL[part][0]
    lo = Vector([min(v.co[k] for v in me.vertices) for k in range(3)])
    hi = Vector([max(v.co[k] for v in me.vertices) for k in range(3)])
    c, ext = (lo + hi) / 2, hi - lo
    if flat_base:
        return model_mesh(name, [part], Matrix.Diagonal((2 / ext.x, 2 / ext.y, 1 / ext.z, 1)) @ Matrix.Translation((-c.x, -c.y, -lo.z)))
    return model_mesh(name, [part], Matrix.Scale(1 / max(ext), 4) @ Matrix.Translation(-c), hull)


SMALL = dict(L=5.2, W=0.62, T=0.14)
SMALL_LEN = SMALL["L"]
MEDIUM = dict(L=40, W=6.0, T=1.2)
COL = dict(L=90.0, W=12.0, T=2.4)
# Every sword mesh (Blender axes): the tip down -Z at -L, the guard's foot at the origin, the grip up +Z, the
# flats facing +-Y.
small_mesh = model_mesh("SR_SwordMesh", ["SR_Sword_Small"], Matrix.Translation((0, 0, -SMALL_LEN)), hull=0.05)
medium_mesh = model_mesh("SR_MediumMesh", ["SR_Sword_Medium_Blade", "SR_Sword_Medium_Hilt", "SR_Sword_Medium_Runes_Neon"],
                         Matrix.Translation((0, 0, -MEDIUM["L"])), hull=0.28)
COL_DOWN = Matrix.Translation((0, 0, -COL["L"]))
col_blade = model_mesh("SR_ColBlade", ["SR_Colossus_Blade", "SR_Colossus_Runes_Neon"], COL_DOWN, hull=0.5)
col_zig = model_mesh("SR_ColZig", ["SR_Colossus_Edge_Zig"], COL_DOWN, hull=0.5)
col_hilt = model_mesh("SR_ColHilt", ["SR_Colossus_Guard", "SR_Colossus_Grip", "SR_Colossus_Pommel"], COL_DOWN, hull=0.5)
GEM_REST = MODEL["SR_Colossus_Gem"][1]
col_gem = model_mesh("SR_ColGem", ["SR_Colossus_Gem"], Matrix.Translation(-GEM_REST))  # round its own centre
GEM_Z = GEM_REST.z - COL["L"]  # the gem's centre above the guard's foot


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
obj("Plaza", model_mesh("SR_PlazaMesh", ["SR_Plaza"]))
HOUSE_KIT = [model_mesh("SR_House%s" % k, ["SR_House_%s_%s" % (k, part) for part in ("Walls", "Roof", "Windows_Neon")], hull=0.12)
             for k in "ABC"]
HOUSE_W = [3.4 * M2S, 2.9 * M2S, 4.2 * M2S]  # the kit's wall widths in studs
HOUSES = [(math.radians(70 + 230 * i / 9) + rng.uniform(-0.08, 0.08), rng.uniform(30, 46)) for i in range(10)]
HOUSES += [(math.radians(a), rng.uniform(82, 96)) for a in (-40, -15, 10, 35)]  # far off behind the cameras' side
HOUSES += [(math.radians(a), d) for a, d in ((-68, 48), (-50, 51), (-33, 55), (-15, 61), (10, 66), (24, 73), (40, 80), (57, 64))]
# (v8, Agor: "you can see there is nothing behind the houses": the walk-in shot looks this way; sky_fx.land has the rest)
ROAD = [((0.6, 20.5), 5.5), ((1.0, 44.0), 5.0), ((-3.0, 75.0), 5.0), ((-9.0, 112.0), 4.6), ((-4.0, 150.0), 4.2), ((6.0, 205.0), 3.6)]  # Blender x, y; width
CRACK_HOUSE, CRACK_T = -1, 16.66  # v6: the window-crack cutaway is gone (Agor: a shot out of nowhere)
for i, (az, d) in enumerate(HOUSES):  # houses round the plaza, their lit windows facing in; none where a camera stands
    w, h, dep = rng.uniform(9, 15), rng.uniform(7, 12), rng.uniform(8, 12)  # (drawn as before: what follows keeps its luck)
    k = i % 3
    house = obj("House%d" % i, HOUSE_KIT[k])
    s = max(0.85, min(1.2, w / HOUSE_W[k]))
    house.scale = (s, s, s)
    p = Vector((d * math.sin(az), 0, d * math.cos(az)))
    house.location = to_b(p)
    house.rotation_mode = "QUATERNION"
    inward = to_b(-p).normalized()  # local -Y (the window wall) faces the plaza
    house.rotation_quaternion = (-inward).to_track_quat("Y", "Z")
    if i == CRACK_HOUSE:  # its windows on their own, whole and then cracked, for the cutaway after the slam
        house.data = model_mesh("SR_HouseBare", ["SR_House_A_Walls", "SR_House_A_Roof"], hull=0.12)
        win_whole = obj("CrackWindows", model_mesh("SR_CrackWinWhole", ["SR_House_A_Windows_Neon"]), (0, 0, 0), house)
        win_broken = obj("CrackWindowsBroken", model_mesh("SR_CrackWinBroken", ["SR_House_A_Windows_Broken"]), (0, 0, 0), house)
        for _t, _s in ((-1.0, 1.0), (CRACK_T - 1 / FPS, 1.0), (CRACK_T, 0.0)):
            key_scale(win_whole, _t, _s)
        interp(win_whole, "CONSTANT")
        show_between(win_broken, CRACK_T, None)
        _w = Matrix.LocRotScale(house.location, house.rotation_quaternion, house.scale)
        CRACK_TGT = to_b(_w @ Vector((0, -1.4 * M2S, 1.95 * M2S)))  # the middle window upstairs
        CRACK_EYE = to_b(_w @ Vector((0.9, -1.4 * M2S - 7.0, 1.95 * M2S + 0.5)))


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
    mat["fx_hero"] = 1.0  # every part box is a character's: a hero for the comic frame looks
    ob = obj(name, g.mesh("SR_" + name, [mat, HERO_INK]))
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
FACE["fx_hero"] = 1.0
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
        me = g.mesh("SR_Dummy_" + part, [D_SKIN, HERO_INK])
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
for i in range(-30, 37, 3):  # -1.0 .. 1.2 s: a slow, sure stride towards the dummy
    t = i / FPS
    ph = t / STRIDE_T * 2 * math.pi
    a = min(1.0, (t + 1.1) / 0.3)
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
RETREAT = (16, 24, 44)  # out of every upward shot of the vortex and the colossus
PK += [(12.72, pose(POINT, root=((0, 30.2, 7), (0, -12, 0)))), (13.0, pose(CONDUCT, root=(RETREAT, (0, 0, 0)))),
       (15.0, pose(CONDUCT, root=((16, 24.3, 44), (0, 0, 0)))), (17.0, pose(CONDUCT, root=((16, 23.9, 44), (0, 0, 0))))]
LAND = (11.0, STAND_Y, 15.5)
LAND_YAW = 35
HERO = pose(root=((LAND[0], 2.1, LAND[2]), (LAND_YAW, -10, 0)), waist=V(-30), neck=V(10), lHip=V(90, 0, -4), lKnee=V(-90), lAnkle=V(0),
            rHip=V(10, 0, 4), rKnee=V(-100), rAnkle=V(-30), rShoulder=V(30, 0, 18), rElbow=V(10), lShoulder=V(-20, 0, -30), lElbow=V(40))
PK += [
    (17.85, pose(CONDUCT, root=(RETREAT, (0, 0, 0)))),
    (18.20, pose(HOVER_P, root=((13.0, 16, 31), (LAND_YAW * 0.5, 0, 0)), bothShoulder=V(0, 0, 60), bothHip=V(40, 0, 4), bothKnee=V(-60))),
    (18.75, pose(HOVER_P, root=((10.8, 5.0, 15.3), (LAND_YAW, 0, 0)), bothShoulder=V(0, 0, 70), bothHip=V(50, 0, 4), bothKnee=V(-80))),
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
for i in range(-3, 29):  # sway -1.0 .. 9.8 s
    t = i * 0.35
    s = 1 if i % 2 else -1
    DK.append((t, pose(STUN, root=((0.08 * s, STAND_Y - 0.15, 0), (180 + 6 * s, -4, 5 * s)), neck=V(-18, 4 * s, 12 - 14 * s))))
HITS = [10.05, 10.30, 10.47, 10.70, 10.85, 11.08, 11.22, 11.45, 11.60, 11.83, 12.00, 12.20]
# v8 (Agor on the game version: "everything hits a little to the right of him"): every one of these goes INTO the
# dummy. Per blow: which part of it, where the sword comes from (degrees round the dummy, 0 = its front, 90 = story +X;
# across the lens or from behind it, so it never stands before the dummy), and whether it stays in (the rest burst into
# light, or the dummy would vanish in a thicket of hilts).
BLOWS = [("UpperTorso", -38, False), ("UpperTorso", 205, True), ("LeftUpperLeg", -62, False), ("UpperTorso", 118, True),
         ("LowerTorso", -28, False), ("RightUpperArm", -100, False), ("UpperTorso", 96, False), ("LowerTorso", 62, False),
         ("UpperTorso", -142, True), ("LeftUpperArm", 100, False), ("LowerTorso", 172, False), ("UpperTorso", -14, True)]


def sph(el, az, r):  # degrees; az 0 = story +Z
    e, a = math.radians(el), math.radians(az)
    return Vector((r * math.cos(e) * math.sin(a), r * math.sin(e), r * math.cos(e) * math.cos(a)))


# The portals (v8, Agor's reference: a circle of thin lines of light the sky shows through, not a disc stuck on it): big
# ones near, small ones far behind, so the dome has depth. The first three are placed: one behind the player as the
# power wakes, one before the lens along the dome's wall, the hero sword's.
PORTAL_SPOTS = []  # (place, radius), story axes, studs
_pr = random.Random(17)


def _spot(u, R, d):
    if all(u.angle(q) > (R / d + R2 / q.length) * 1.12 for q, R2 in PORTAL_SPOTS):
        PORTAL_SPOTS.append((u * d, R))
        return True
    return False


for _el, _az, _R, _d in ((44.4, 180, 10.5, 72), (33, 241, 9.5, 66), (58, 150, 7.5, 70)):
    _spot(sph(_el, _az, 1.0), _R, _d)
for _n, _rad, _dist, _lo, _hi in ((9, (7.5, 10.0), (64, 70), 28, 58), (30, (4.4, 6.0), (70, 78), 20, 62), (52, (2.0, 3.2), (78, 90), 16, 63)):
    _k = 0
    for _ in range(20000):
        _s = _pr.uniform(math.sin(math.radians(_lo)), math.sin(math.radians(_hi)))
        _u = sph(math.degrees(math.asin(_s)), _pr.uniform(0, 360), 1.0)
        if _k < _n and _spot(_u, _pr.uniform(*_rad), _pr.uniform(*_dist)):
            _k += 1
PORTALS = [p for p, _ in PORTAL_SPOTS]
HIGH = [p for p in PORTALS if p.y > p.length * math.sin(math.radians(44))]  # steep falls: swords that stand, not lie
BLOW_FROM = [min(HIGH, key=lambda p, a=az: p.angle(sph(52, a, 1.0))) for _, az, _ in BLOWS]


def ease(u):  # how far along its flight a rain sword is at u (0..1): it leaves fast and keeps gathering speed
    return 0.15 * u + 0.85 * u * u


# v5 (Agor on v4 at 17-19 s: "a weird cut, you can't tell what's happening, the camera jumps about"): one
# clear line from the point to the first landing. Wide: the player small against the dome points down; a cut
# on the gesture to the portals firing; the camera rides down beside one sword until it sticks by the dummy.
HERO_PORTAL = PORTALS[2]
HERO_AIM = Vector((0.1, 3.15, 0.0))  # v8: through the dummy's back, its point in the ground before it
HERO_T = (7.32, 8.40)  # its launch and landing (story)
HERO_D = (HERO_AIM - HERO_PORTAL).normalized()
HERO_LAND = HERO_AIM + HERO_D * (HERO_AIM.y / -HERO_D.y)  # where it would meet the ground
HERO_END = HERO_AIM + HERO_D * (3.3 - SMALL_LEN)  # the guard's place once the blade stands out of its chest
HERO_SIDE = HERO_D.cross(Vector((0, 1, 0))).normalized()
FOLLOW = (7.74, 8.64)  # the ride down: from once the sword is below the dome to just after it sticks


def hero_guard(t):
    u = max(0.0, min(1.0, (t - HERO_T[0]) / (HERO_T[1] - HERO_T[0])))
    return HERO_PORTAL.lerp(HERO_END, ease(u))


def follow_keys():  # the camera beside the hero sword, ahead of it the plaza rushing up; a kick on the landing
    keys, f_land, f_end = [], F(HERO_T[1]), F(FOLLOW[1])
    frames = sorted({f for f in list(range(F(FOLLOW[0]), f_land, 3)) + [f_land, f_land + 1, f_land + 3, f_land + 5, f_end]
                     if f <= f_end})
    for f in frames:
        t = t_of(f)
        g = hero_guard(t)
        eye = g + HERO_SIDE * 4.2 - HERO_D * 6.0 + Vector((0, 1.2, 0))
        eye.y = max(eye.y, 6.5)
        if eye.length > 62:  # never out among the portals (a frame full of their backs)
            eye = eye * (62 / eye.length)
        tgt = g + HERO_D * 9.0
        amp = {1: 1.0, 3: -0.5, 5: 0.2}.get(f - f_land, 0.0)
        jolt = Vector((0.45, 0.3, -0.35)) * amp
        keys.append((t, tuple(eye + jolt), tuple(tgt + jolt * 1.5), 64 + 8 * min(1.0, (t - FOLLOW[0]) / 0.65) - 4 * amp))
    return keys


LAUNCH_EYE = HERO_PORTAL - HERO_PORTAL.normalized() * 18 + HERO_SIDE * 6 + Vector((0, -2, 0))
LAUNCH_TGT = HERO_PORTAL * (68 / 70)
HOLD_EYE, HOLD_TGT = (4.8, 2.4, 13.8), (0.0, 4.9, 0.0)  # low: the dummy on its knees, the tip over its head, the plaza's
# floor below, where the energy crawls to it from every side
POST_EYE, POST_TGT = (12.0, 6.5, 25.0), (0.0, 4.2, 0.0)  # after the slam: drawn back and up over the blow


def fall_keys():  # the camera follows the falling tip from the gate down to the hold, from the plaza
    tip = TIP_KEYS
    def tip_y(t):
        for (a, ya), (b, yb) in zip(tip, tip[1:]):
            if a <= t <= b:
                return ya + (yb - ya) * (t - a) / (b - a)
        return tip[-1][1]
    keys, t = [], 15.10
    e0 = Vector((9.0, 1.6, 21.0))
    while t < SLAM_HOLD[0] - 0.02:
        y = tip_y(t)
        s = max(0.0, min(1.0, (40.0 - y) / 36.5))
        s = s * s * (3 - 2 * s)
        u = (t - 15.10) / (SLAM_HOLD[0] - 15.10)
        eye = e0.lerp(Vector(HOLD_EYE), u * u * (3 - 2 * u))
        tgt = Vector((0.0, max(y - 8.0, HOLD_TGT[1]), 0.0)).lerp(Vector(HOLD_TGT), s)
        keys.append((t, tuple(eye), tuple(tgt), 64 + (46 - 64) * s))
        t += 0.03
    return keys
SHOTS = [  # [(t, eye, target, fov[, roll])]
    [(-1.00, (3.6, 2.7, -6.8), (0, 3.6, 9.5), 38), (1.17, (3.3, 2.7, -6.0), (0, 3.6, 9.3), 36)],
    [(1.20, (10, 1.0, 26), (0, 12.2, 8.5), 64), (1.97, (9.8, 1.0, 25.6), (0, 13, 8.5), 62)],
    [(2.00, (0.35, 31.2, 1.6), (0, 31.3, 7), 46), (2.90, (0.3, 31.3, 2.3), (0, 31.4, 7), 44)],
    [(2.93, (0, 23, 31), (0, 33, 0), 55), (3.60, (0, 22.6, 31.8), (0, 33, 0), 55), (4.17, (0, 22.2, 32.5), (0, 33, 0), 56)],
    [(4.20, (-34, 31, 22), (-52, 47, -28), 62, -6), (5.27, (-32, 32, 17), (-50, 48, -32), 62, -8)],
    [(5.30, (9, 3.5, 30), (0, 52, -6), 72), (6.37, (12.5, 2.9, 41.5), (0, 50, -10.5), 72)],  # the dome from the plaza
    [(6.40, (21, 26, 3), (0, 30.5, 7), 46), (7.19, (19, 26.4, 3.6), (0, 30.4, 7), 44)],  # wide: he points down
    [(7.20, tuple(LAUNCH_EYE), tuple(LAUNCH_TGT), 56), (7.71, tuple(LAUNCH_EYE.lerp(HERO_PORTAL, 0.12)), tuple(LAUNCH_TGT), 54)],
    follow_keys(),  # down beside one sword
    [(8.67, (-1.4, 3.6, -2.6), (2, 62, 9), 76, 0), (9.90, (-1.3, 3.55, -2.4), (2, 62, 9), 72, 14)],
    [(9.93, (11, 1.9, 7.5), (0, 3.0, 0), 50), (10.97, (8.8, 1.8, 6.0), (0, 3.0, 0), 48)],
    [(11.00, (0.6, 2.6, 6.2), (0, 3.4, 0), 46), (11.37, (0.6, 2.6, 5.9), (0, 3.4, 0), 46)],
    [(11.40, (-5.5, 6.5, 6.0), (0, 2.6, 0), 44), (11.87, (-5.2, 6.3, 5.7), (0, 2.6, 0), 44)],
    [(11.90, (-7.5, 2.4, -2), (0, 3.0, 0), 48), (12.27, (-7.2, 2.4, -1.8), (0, 3.0, 0), 48)],
    [(12.30, (26, 7, 42), (0, 30, 0), 72), (12.67, (27, 7.5, 43), (0, 29, 0), 72)],
    [(12.70, (3.2, 1.0, 9.0), (0, 2.2, 0), 62), (12.97, (3.1, 1.0, 8.8), (0, 2.2, 0), 62)],
    [(13.00, (2.2, 1.3, 6.5), (0, 70, -3), 72), (13.67, (2.2, 1.2, 6.5), (0, 85, -3), 72)],
    [(13.70, (125, 12, 110), tuple(GATE_AT), 32), (14.67, (121, 12, 106), tuple(GATE_AT + Vector((0, -22, 0))), 25)],  # the gate
    [(14.70, (120, 2, 320), (0, 96, 0), 42), (15.07, (118, 2, 316), (0, 94, 0), 41)],  # far off: the town tiny below the whole gate
    # v6 (Agor: the cuts after the fall were too many and unmotivated): ONE shot from the plaza. It follows the
    # falling tip down from the gate, stops with it in the hold above the ground, takes the slam and stays for
    # the aftermath, drawing back slowly
    fall_keys() + [(SLAM_HOLD[0], HOLD_EYE, HOLD_TGT, 46), (15.6899, HOLD_EYE, HOLD_TGT, 45),
                   (SLAM_HOLD[1], HOLD_EYE, HOLD_TGT, 45), (16.87, POST_EYE, POST_TGT, 54)],
    # the guard and the gem's sparks, then (Agor on v4: no slide down the blade) a calm pull back from the guard
    # until the whole sword stands over the town
    [(16.90, (-18, 88, 23), (-1, 81, 0), 50), (17.30, (-17.3, 87.7, 22.3), (-1, 81, 0), 48),
     (17.83, (-54, 46, 123), (0, 46, 0), 56)],
    [(17.85, (32, 4.4, 38), (4, 22, 1), 55), (19.37, (29, 4.6, 36), (4, 22, 1), 55)],
    [(19.40, (LAND[0], 4.6, LAND[2]), (0, 22, 0), 70), (20.0, (LAND[0] - 0.1, 4.6, LAND[2]), (0, 23, -1), 70)],
]
LOW_EYES = [Vector((k[1][0], 0, k[1][2])) for shot in SHOTS for k in shot if k[1][1] < 8]  # lenses near the ground
HIT_EYES = [Vector((k[1][0], 0, k[1][2])) for shot in SHOTS for k in shot if 9.9 < k[0] < 13.0 and k[1][1] < 8]


def seg_dist(p, a, b):
    ab = b - a
    u = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (p - (a + ab * u)).length


SPEARED = pose(STUN, root=((0.1, STAND_Y - 0.35, 0.35), (182, -14, -3)), waist=V(-26), neck=V(-30, 8, 10), bothShoulder=V(-8, 0, -4), bothElbow=V(20),
               bothHip=V(16, 0, 3), bothKnee=V(-34), bothAnkle=V(14))  # on its feet only by the blade through it
for k, h in enumerate(HITS):
    d = -BLOW_FROM[k].normalized()
    away = Vector((d.x, 0, d.z)).normalized()  # the blow carries it along
    base = blend(SPEARED, KNEEL, (k + 1) / len(HITS) * 0.6)
    (bx, by, bz), (yaw, pitch, roll) = base["root"]
    hard = 1.5 if k in (3, 7, len(HITS) - 1) else 1.0
    jerk = pose(base, root=((bx + away.x * 0.5 * hard, by - 0.12 * hard, bz + away.z * 0.5 * hard),
                            (yaw + rng.uniform(-14, 14), pitch + 17 * hard * away.z, roll - 17 * hard * away.x)),
                waist=V(rng.uniform(-30, 15), rng.uniform(-25, 25), rng.uniform(-20, 20)), neck=V(rng.uniform(-30, 25), rng.uniform(-30, 30), rng.uniform(-20, 20)),
                rShoulder=V(rng.uniform(-60, 120), 0, rng.uniform(20, 110)), lShoulder=V(rng.uniform(-60, 120), 0, -rng.uniform(20, 110)),
                rElbow=V(rng.uniform(0, 90)), lElbow=V(rng.uniform(0, 90)))
    hk = RAIN_HOLD[1] if k == len(HITS) - 1 else h  # the last blow's jerk comes out of its hit-stop
    DK += [(after(h, -1), base), (after(hk, 1), jerk), (after(hk, 4), blend(jerk, base, 0.6))]
# the hero sword through its back: thrown forward, then it hangs on the blade
DK = [k for k in DK if not (HERO_T[1] - 0.02 < k[0] < 9.85)]
DK += [(after(HERO_T[1], -1), pose(STUN)),
       (after(HERO_T[1], 1), pose(SPEARED, root=((0.15, STAND_Y - 0.4, 0.75), (184, -24, -5)), waist=V(24), neck=V(26), bothShoulder=V(-58, 0, 58), bothElbow=V(12))),
       (after(HERO_T[1], 5), pose(SPEARED, root=((0.12, STAND_Y - 0.4, 0.5), (183, -18, -4)), waist=V(-8), neck=V(-12), bothShoulder=V(-20, 0, 24))),
       (after(HERO_T[1], 11), SPEARED)]
for i in range(26, 29):
    DK.append((i * 0.35, pose(SPEARED, root=((0.1 + (0.05 if i % 2 else -0.05), STAND_Y - 0.35, 0.35), (182, -14, -3 + (2 if i % 2 else -2))))))
DK += [(12.70, KNEEL), (15.70, pose(KNEEL, neck=V(-34, 4, 10)))]
# the throw: up, over and down on its back, tumbling with flailing limbs
LIE = pose(root=((22, 0.6, 14.5), (180 + 30, 90, 0)), waist=V(4), neck=V(10, 20, 0), bothShoulder=V(0, 0, 70), bothElbow=V(20),
           bothHip=V(10, 0, 20), bothKnee=V(-25), bothAnkle=V(10))
FLAIL_A = pose(KNEEL, waist=V(25), neck=V(30), bothShoulder=V(-120, 0, 100), bothElbow=V(10), bothHip=V(-40, 0, 30), bothKnee=V(-10))
FLAIL_B = pose(KNEEL, waist=V(-10, 20), neck=V(-20), rShoulder=V(150, 0, 40), lShoulder=V(-60, 0, -120), rHip=V(70, 0, 10), lHip=V(-30, 0, -40),
               bothKnee=V(-70), bothElbow=V(60))
T0, T1, START, LANDP, PEAK = 15.75, 18.9, Vector((0, 2.15, 0.3)), Vector((22, 0.6, 14.5)), 21.0
steps = 16
for i, u in enumerate([0.0, 0.012, 0.03] + [k / steps for k in range(1, steps + 1)]):
    t = T0 + (T1 - T0) * u
    p = START.lerp(LANDP, u) + Vector((0.6, 0, 3.2)) * min(1.0, u / 0.03) * (1 - u)  # blown out on the lens's side of the blade
    p.y += 4 * PEAK * u * (1 - u)
    fl = FLAIL_A if i % 2 else FLAIL_B
    DK.append((t, pose(fl, root=(tuple(p), (180 + 30 * u, -8 + (540 + 98) * u, 40 * math.sin(math.pi * u))))))
DK += [(19.05, pose(LIE, root=((22.3, 1.1, 14.7), (210, 80, 0)))), (19.2, LIE), (20.0, LIE)]
apply_keys(DUMMY, DK)
# where each part of the dummy is while swords stand in it (world matrices by film frame), before the rest of the scene is there
BODY = {}
for _f in range(F(HERO_T[1]) - 1, F(15.75) + 1):
    scene.frame_set(_f)
    BODY[_f] = {part: DUMMY.matrix_world @ DUMMY.pose.bones[part].matrix for part in ("UpperTorso", "LowerTorso", "LeftUpperLeg", "LeftUpperArm", "RightUpperArm")}
REST = {part: DUMMY.matrix_world @ DUMMY.data.bones[part].matrix_local for part in BODY[F(15.75)]}
scene.frame_set(1)


def on_body(part, f):  # the middle of a part at film frame f, story axes
    return to_b(BODY[f][part] @ REST[part].inverted() @ to_b(CENTRE[part]))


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
for n_shot, shot in enumerate(SHOTS):
    next_f = F(SHOTS[n_shot + 1][0][0]) if n_shot + 1 < len(SHOTS) else None
    for i, k in enumerate(shot):
        t, eye, tgt, fov = k[:4]
        f_key = F(t)
        if i == len(shot) - 1 and next_f is not None:
            f_key = min(f_key, next_f - 1)  # a shot's last key never shares a frame with the next shot's first
        roll = k[4] if len(k) > 4 else 0.0
        e, q = cam_pose(eye, tgt, roll)
        if prev_q is not None and prev_q.dot(q) < 0:
            q.negate()
        prev_q = q
        cam.location, cam.rotation_quaternion = e, q
        cam.data.lens = cam.data.sensor_height / 2 / math.tan(math.radians(fov) / 2)
        cam.keyframe_insert("location", frame=f_key)
        cam.keyframe_insert("rotation_quaternion", frame=f_key)
        cam.data.keyframe_insert("lens", frame=f_key)
    hold_frames.add(f_key)
# the base shot (V-X): a faint tremble through the hold above the ground, then the slam shake, decaying
# over 1.3 s of film; keyed in film frames so the hold and the slow-motion keep their real-time rhythm
shake = random.Random(1575)  # its own generator: the layout of everything after the camera stays put
f_hold, f_hold_end, f_slam = F(SLAM_HOLD[0]), F(SLAM_HOLD[1]), F(15.75)
for f in list(range(f_hold + 2, f_hold_end - 1, 2)) + list(range(f_slam + 2, F(16.85), 2)):
    t = t_of(f)
    if f < f_slam:  # the hold shot trembles, harder towards the contact
        amp = 0.02 + 0.06 * (f - f_hold) / max(1, f_hold_end - f_hold)
        e, q = cam_pose(tuple(Vector(HOLD_EYE) + Vector((shake.uniform(-amp, amp), shake.uniform(-amp, amp), 0))), HOLD_TGT)
    else:
        amp = max(0.0, 0.45 * (1 - (f - f_slam) / (1.3 * FPS)))
        u = min(1.0, (t - SLAM_HOLD[1]) / (16.87 - SLAM_HOLD[1]))
        base_e = Vector(HOLD_EYE).lerp(Vector(POST_EYE), u)
        base_t = Vector(HOLD_TGT).lerp(Vector(POST_TGT), u)
        e, q = cam_pose(tuple(base_e + Vector((shake.uniform(-amp, amp), shake.uniform(-amp, amp), 0))), tuple(base_t))
    if prev_q is not None and prev_q.dot(q) < 0:
        q.negate()
    cam.location, cam.rotation_quaternion = e, q
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_quaternion", frame=f)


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
        t = after(h, df)  # film frames: the kick settles in 6 real frames however slow the story runs
        base = base_at(t)
        if base is None or F(t) >= F(base[4]) or F(t) >= F(nxt):
            break
        eye, tgt, fov, roll, _ = base
        jolt = Vector((kick.uniform(-1, 1), kick.uniform(-0.6, 1), kick.uniform(-1, 1))) * 0.2 * amp
        e, q = cam_pose(tuple(eye + jolt), tuple(tgt + jolt * 1.6), roll + 3.5 * side * amp)
        if Quaternion([fc.evaluate(F(t)) for fc in ROT_FC]).dot(q) < 0:  # same sign as the path it sits on
            q.negate()
        cam.location, cam.rotation_quaternion = e, q
        cam.data.lens = cam.data.sensor_height / 2 / math.tan(math.radians(fov * (1 - 0.07 * amp)) / 2)
        cam.keyframe_insert("location", frame=F(t))
        cam.keyframe_insert("rotation_quaternion", frame=F(t))
        cam.data.keyframe_insert("lens", frame=F(t))
for idb in (cam, cam.data):
    for fc in fcurves_of(idb):
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT" if int(round(kp.co.x)) in hold_frames else "BEZIER"
            kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
        fc.update()


# The sky (v8, Agor: "circles stuck on the sky" and his reference): assets/vfx/sky_fx.py. Its pieces are built further
# down, once it is known which portal lets which sword go, in the effects' collection.
def on_dome(el, az, r=DOME_R):
    return Vector((r * math.cos(el) * math.sin(az), r * math.sin(el), r * math.cos(el) * math.cos(az)))


BLOOM_FROM = PORTALS[0]
ang_max = max(p.angle(BLOOM_FROM) for p in PORTALS)
OPENS = [3.60 + 0.52 * (p.angle(BLOOM_FROM) / ang_max) ** 0.8 + rng.uniform(0, 0.04) for p in PORTALS]
SHUTS = [12.72 + rng.uniform(0, 0.24) for _ in PORTALS]  # the dome shuts before the vortex (the colossus is above it)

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

# The rain (v5, Agor: "sticks falling, no weight"; vault "Ciężar i skala w anime - deszcz broni (Fate)"):
# each sword leaves its portal with a flash, fast, and keeps gathering speed (ease) behind a thick comic
# streak; they come in volleys with breaths between; the near ones land as events (flash, sparks, dust,
# cracks, chips) and every sword stays where it stuck. The first ones fly from the portals round the hero's.
SIGHT = [e for e in LOW_EYES if e.length < 20]  # lenses looking at the dummy: keep a lane open
RAIN_TOP = 170.0  # studs per story second as a sword reaches the ground
EASE_U = (0.0, 0.2, 0.4, 0.6, 0.75, 0.88, 1.0)


def flight(a, b):  # story seconds from portal to ground (ease ends at 1.85x its mean speed)
    return (b - a).length * 1.85 / RAIN_TOP


near_hero = [p for p in HIGH if p.angle(HERO_PORTAL) < math.radians(24)] or HIGH
rain_parent = empty("Rain")
rain = []  # (launch t or None, portal, ground point or None, landing t or None)
LANDINGS = []  # (t, ground point, index): where the comic dust and sparks go
MUZZLE = []  # (t, portal): a flash as each sword leaves
N_FIRST = 40
for k in range(N_FIRST):  # 7.22 .. 8.3 round the hero's portal, sparse then denser
    t = 7.22 + 1.08 * (k / N_FIRST) ** 1.4
    rain.append((t, rng.choice(near_hero), None, None))
for p, h in zip(BLOW_FROM, HITS):
    rain.append((None, p, None, h))
VOLLEYS = [(8.45, 8.90, 50), (9.10, 9.50, 70), (10.00, 10.70, 55), (11.15, 11.95, 55)]  # (from, to, swords)
for v0, v1, n in VOLLEYS:
    for k in range(n):
        rain.append((v0 + (v1 - v0) * (k / n) ** 0.8 + rng.uniform(-0.03, 0.03), rng.choice(HIGH), None, None))
# one sword grows from a glint at the middle of the look-up shot to the whole frame and passes the lens
LENS_EYE, LENS_TGT = Vector((-1.4, 3.6, -2.6)), Vector((2, 62, 9))
lens_view = (LENS_TGT - LENS_EYE).normalized()
lens_portal = min(HIGH, key=lambda q: (q - LENS_EYE).angle(lens_view))
lens_land = LENS_EYE - lens_view * (LENS_EYE.y / lens_view.y) + lens_view.cross(Vector((0, 1, 0))).normalized() * 1.3
LENS_ID = len(rain)
rain.append((None, lens_portal, Vector((lens_land.x, 0, lens_land.z)), 9.05))


def ground_point():
    for _ in range(200):
        r = rng.uniform(3.0, 12.0) if rng.random() < 0.4 else rng.uniform(12, 42)
        a = rng.uniform(0, 2 * math.pi)
        gp = Vector((r * math.cos(a), 0, r * math.sin(a)))
        if (all((gp - e).length > 5.5 for e in LOW_EYES) and all(seg_dist(gp, e, Vector()) > 4.2 for e in SIGHT)  # (hilts lean over their feet)
                and (gp - COLOSSUS_AT).length > 8 and (gp - Vector((LAND[0], 0, LAND[2]))).length > 4
                and seg_dist(gp, Vector((31, 0, 37)), Vector((LAND[0], 0, LAND[2]))) > 3.2):  # (the player's landing is seen)
            return gp
    return gp


g = Geo()  # the streak: two crossed tapering blades of glow, a white core between, 1 stud long down +Z
for k, (w, a) in enumerate(((1.0, 0.0), (0.42, math.pi / 4))):
    for b in (a, a + math.pi / 2):
        c, sn = math.cos(b) * w / 2, math.sin(b) * w / 2
        g.add([(-c, -sn, 0), (c, sn, 0), (0, 0, 1)], [(0, 1, 2)], k)
trail_me = g.mesh("SR_TrailMesh", [GLOW, GLOW_WHITE])


def stand_in(sw, part, f_hit):
    """From film frame f_hit on the sword is fast in a part of the dummy and goes where it goes, until the slam."""
    d = sw.rotation_quaternion.copy()
    held = BODY[f_hit][part].inverted() @ Matrix.LocRotScale(sw.location, d, None)
    prev = d
    last = None
    for f in range(f_hit + 1, F(15.75)):
        m = BODY[f][part] @ held
        q = m.to_quaternion()
        if q.dot(prev) < 0:
            q.negate()
        prev = q
        if last is not None and (m.translation - last[0]).length < 1e-4 and abs(q.dot(last[1])) > 0.9999999 and f != F(15.75) - 1:
            continue
        last = (m.translation.copy(), q.copy())
        sw.location, sw.rotation_quaternion, sw.scale = m.translation, q, (1, 1, 1)
        for path in ("location", "rotation_quaternion", "scale"):
            sw.keyframe_insert(path, frame=f)
    sw.scale = (0, 0, 0)  # gone with the colossus' flash
    sw.keyframe_insert("scale", frame=F(15.75))
    interp(sw, "LINEAR")
    interp(sw, "CONSTANT", {F(0), F(15.75) - 1})


def rain_sword(name, p, end, t, T, parent):
    """A sword from portal p (guard) to end, leaving at t, T story seconds in the air, with its streak."""
    d = (end - p).normalized()
    sw = obj(name, small_mesh, to_b(p), parent)
    sw.rotation_mode = "QUATERNION"
    sw.rotation_quaternion = face_quat(to_b(-d))  # the grip (+Z) back along the flight
    tr = obj(name + "Trail", trail_me, (0, 0, 0.3), sw)
    keys = [(0, p, 0.0, 0.0), (t - 1 / FPS, p, 0.0, 0.0)]
    keys += [(t + u * T, p.lerp(end, ease(u)), 1.0, (end - p).length * (0.15 + 1.7 * u) / T) for u in EASE_U]
    for tt, loc, sc, speed in keys:
        sw.location, sw.scale = to_b(loc), (sc, sc, sc)
        sw.keyframe_insert("location", frame=F(tt))
        sw.keyframe_insert("scale", frame=F(tt))
        tr.scale = (1, 1, 0.08 * speed) if sc else (0, 0, 0)
        tr.keyframe_insert("scale", frame=F(tt))
    tr.scale = (0, 0, 0)
    tr.keyframe_insert("scale", frame=F(after(t + T, 2)))
    interp(sw, "LINEAR")
    interp(sw, "CONSTANT", {F(0), F(t - 1 / FPS)})
    interp(tr, "LINEAR")
    interp(tr, "CONSTANT", {F(0), F(t - 1 / FPS), F(t + T)})
    return sw


STRUCK = {}  # sword index -> (blow number, the point on the dummy it hits, its direction)
for i, (t, p, gp, t_hit) in enumerate(rain):
    n_blow = i - N_FIRST
    if 0 <= n_blow < len(HITS):  # v8: into the dummy
        part, _, stays = BLOWS[n_blow]
        aim = on_body(part, F(t_hit) - 1)
        d = (aim - p).normalized()
        end = aim + d * ((1.9 if stays else 1.2) - SMALL_LEN)
        T = flight(p, end)
        t = t_hit - T
        sw = rain_sword(("Stuck%02d" if stays else "Burst%02d") % n_blow, p, end, t, T, rain_parent)
        STRUCK[i] = (n_blow, aim, d)
        if stays:
            stand_in(sw, part, F(t_hit))
        else:  # it bursts into light on the blow
            for tt, sc in ((after(t_hit, 1), 1.0), (after(t_hit, 2), 0.0)):
                sw.scale = (sc, sc, sc)
                sw.keyframe_insert("scale", frame=F(tt))
            interp(sw, "CONSTANT", {F(after(t_hit, 1))})
        LANDINGS.append((t_hit, Vector((aim.x + d.x * 0.6, 0, aim.z + d.z * 0.6)), i))
        MUZZLE.append((t, p))
        continue
    if gp is None:
        gp = ground_point()
    d = (gp - p).normalized()
    end = gp + d * (1.8 - SMALL_LEN)
    T = flight(p, end)
    if t is None:
        t = t_hit - T
    sw = rain_sword("Sword%03d" % i, p, end, t, T, rain_parent)
    if i == LENS_ID:  # it stuck by the dummy, across the hits' lenses: gone with that cut
        sw.scale = (0, 0, 0)
        sw.keyframe_insert("scale", frame=F(9.93))
        interp(sw, "CONSTANT", {F(t + T)})
    LANDINGS.append((t + T, gp, i))
    MUZZLE.append((t, p))
HERO_ID = len(rain)
hero = rain_sword("StuckHero", HERO_PORTAL, HERO_END, HERO_T[0], HERO_T[1] - HERO_T[0], rain_parent)
stand_in(hero, "UpperTorso", F(HERO_T[1]))
LANDINGS.append((HERO_T[1], Vector((HERO_AIM.x, 0, HERO_AIM.z + 0.4)), HERO_ID))
STRUCK[HERO_ID] = (-1, HERO_AIM, HERO_D)
MUZZLE.append((HERO_T[0], HERO_PORTAL))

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
cloud_kit = [unit_mesh("SR_CloudMesh%s" % k, "SR_Cloud_" + k, flat_base=True) for k in "ABCD"]  # flat underneath
cloud_turn = random.Random(46)
for i in range(46):
    for _ in range(60):  # none before the gate's lens
        a, d = rng.uniform(0, 2 * math.pi), 160 * math.sqrt(rng.random())
        at = Vector((d * math.sin(a), rng.uniform(150, 185), d * math.cos(a)))
        if seg_dist(at, Vector((125, 12, 110)), GATE_AT) > 62 or (at - GATE_AT).dot(Vector((125, 0, 110))) < 0:
            break
    c = obj("Cloud%02d" % i, cloud_kit[i % 4], to_b(at))
    sx, sy, sz = rng.uniform(22, 40), rng.uniform(5, 9), rng.uniform(18, 34)
    c.location.z -= sy  # its flat underside where the old ball's middle was
    c.rotation_euler = (0, 0, cloud_turn.uniform(-0.5, 0.5))
    gate_b = to_b(GATE_AT)
    off = Vector((c.location.x - gate_b.x, c.location.y - gate_b.y, 0))
    if off.length < 110:  # the gate's wave pushes it away (none sits over the gate)
        if off.length < 1e-3:
            off = Vector((1, 0, 0))
        start = gate_b.xy + off.normalized().xy * max(off.length, 48)
        c.location.x, c.location.y = start.x, start.y
        c.keyframe_insert("location", frame=F(14.08))
        c.location.x, c.location.y = gate_b.x + off.normalized().x * (max(off.length, 48) + 70), gate_b.y + off.normalized().y * (max(off.length, 48) + 70)
        c.keyframe_insert("location", frame=F(14.60))
    for t, s in ((0, 0.0), (13.4, 0.0), (13.9, 1.0), (19.4, 1.0), (19.45, 0.0)):
        c.scale = (sx * s, sz * s, 2 * sy * s)
        c.keyframe_insert("scale", frame=F(t))
    interp(c, "CONSTANT", {F(0), F(19.4)})
# v8: a thundercloud stands over the gate: the colossus comes out of it (what is still above the gate is hidden in it)
tower = random.Random(88)
for k in range(26):
    ring, j = divmod(k, 5)
    y, r_at = 184 + ring * 29, 15 - ring * 1.2
    a = 2 * math.pi * (j + 0.5 * (ring % 2)) / 5 + tower.uniform(-0.15, 0.15)
    if k == 25:
        y, r_at = 322, 0.0
    c = obj("CloudTower%02d" % k, cloud_kit[k % 4], to_b(GATE_AT + Vector((r_at * math.sin(a), y - GATE_AT.y, r_at * math.cos(a)))))
    c.rotation_euler = (0, 0, tower.uniform(0, 6.28))
    sxy, sh = tower.uniform(25, 30) * (1.0 - 0.05 * ring), tower.uniform(42, 50)
    for t, s in ((0, 0.0), (13.4, 0.0), (13.72, 1.0), (14.08, 1.0), (14.2, 1.1), (14.6, 1.04), (15.75 - 0.005, 1.04), (15.75, 0.0)):
        c.scale = (sxy * s, sxy * s, sh * (1.0 if s else 0.0))
        c.keyframe_insert("scale", frame=F(t))
    interp(c, "CONSTANT", {F(0), F(15.75 - 0.005)})
bolt_me = box_mesh("SR_BoltMesh", BOLT)
FLASHES = [14.03, 14.27, 14.75, 15.15, 15.60, 16.12, 17.25, 17.50]  # the storm lights the falling blade
for n, ft in enumerate(FLASHES):
    a = rng.uniform(0, 2 * math.pi)
    p = Vector((60 * math.sin(a), 150, 60 * math.cos(a)))
    for j in range(8):
        q = p + Vector((rng.uniform(-9, 9), -rng.uniform(10, 18), rng.uniform(-9, 9)))
        seg = obj("Bolt%d_%d" % (n, j), bolt_me, to_b((p + q) / 2))
        seg.rotation_mode = "QUATERNION"
        seg.rotation_quaternion = face_quat(to_b(q - p))
        ln = (q - p).length
        for t, s in ((0, 0.0), (after(ft, -1), 0.0), (ft, 1.0), (after(ft, 3), 0.0)):
            seg.scale = (0.5 * s, 0.5 * s, ln * s)
            seg.keyframe_insert("scale", frame=F(t))
        interp(seg, "CONSTANT")
        p = q
    flash = obj("Flash%d" % n, bpy.data.lights.new("SR_Flash%d" % n, "POINT"), to_b((p.x, 140, p.z)))
    flash.data.color = (0.8, 0.85, 1.0)
    peak = 1.5e5 if ft < 15 else 6e5  # the telephoto tip shot sees the cloud deck up close: a dimmer flash
    for t, e in ((0, 0), (after(ft, -1), 0), (ft, peak), (after(ft, 3), 0)):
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
TIP = TIP_KEYS


def tip_y(t):
    if t <= TIP[0][0]:
        return TIP[0][1]
    for (ta, ya), (tb, yb) in zip(TIP, TIP[1:]):
        if t <= tb:
            return ya + (yb - ya) * (t - ta) / (tb - ta)
    return TIP[-1][1]


for f in range(F(13.70), F(15.75) + 1):
    t = t_of(f)
    colossus.location = to_b(COLOSSUS_AT + Vector((0, tip_y(t) + COL["L"], 0)))
    colossus.keyframe_insert("location", frame=f)
interp(colossus, "LINEAR")
for t, s in ((0, 0.0), (13.70, 1.0), (15.80 - 1 / FPS, 1.0), (15.80, 0.0), (15.93, 1.0)):
    blade.scale = (s, s, s)
    blade.keyframe_insert("scale", frame=F(t))
interp(blade, "CONSTANT")
for t, s in ((0, 0.0), (15.80 - 1 / FPS, 0.0), (15.80, 1.0), (15.93, 0.0)):
    zig.scale = (s, s, s)
    zig.keyframe_insert("scale", frame=F(t))
interp(zig, "CONSTANT")
gem = obj("ColossusGem", col_gem, (0, 0, GEM_Z), colossus)
for part in (hilt, gem):
    for t, s in ((0, 0.0), (13.70 - 1 / FPS, 0.0), (13.70, 1.0)):
        part.scale = (s, s, s)
        part.keyframe_insert("scale", frame=F(t))
    interp(part, "CONSTANT")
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
# the gate (Agor: "out of a giant portal; a wave tears the clouds"; vault: a seal before the attack, slow big
# things): it opens in the clouds, rings turning their own ways, then the spokes slide back from the core, a
# wave tears the ring of cloud round it, and the blade comes through slowly before it falls
GATE_B = to_b(GATE_AT)
gate = empty("Gate", GATE_B)
G_OPEN, G_WAVE, G_SHUT = 14.05, 14.08, 15.35
gate_parts = {}
for ring in ("Inner", "Mid", "Outer"):
    gate_parts[ring] = obj("Gate" + ring, model_mesh("SR_Gate%sMesh" % ring, ["SR_Gate_%sRing" % ring, "SR_Gate_%sGlyphs_Neon" % ring],
                                                     hull=0.25), (0, 0, 0), gate)
core = obj("GateCore", model_mesh("SR_GateCoreMesh", ["SR_Gate_Core"]), (0, 0, 0), gate)
spokes = [obj("GateSpoke%d" % k, model_mesh("SR_GateSpokeMesh%d" % k, ["SR_Gate_Spoke_%02d" % (k + 1)], hull=0.2), (0, 0, 0), gate)
          for k in range(8)]
for t, sc in ((0, 0.0), (13.70 - 1 / FPS, 0.0), (13.70, 0.45), (13.82, 1.08), (13.92, 1.0), (G_SHUT, 1.0), (G_SHUT + 0.25, 0.0)):
    gate.scale = (sc, sc, sc)
    gate.keyframe_insert("scale", frame=F(t))
interp(gate, "BEZIER")
interp(gate, "CONSTANT", {F(0), F(13.70 - 1 / FPS)})
SPIN = {"Inner": 1.2, "Mid": -0.8, "Outer": 0.45}  # rad per story second, 2.5x once open
for ring, w in SPIN.items():
    ob = gate_parts[ring]
    ob.rotation_mode = "XYZ"
    a, t = 0.0, 13.70
    while t <= G_SHUT + 0.3:
        ob.rotation_euler = (0, 0, a)
        ob.keyframe_insert("rotation_euler", frame=F(t))
        a += w * 0.1 * (2.5 if t >= G_OPEN else 1.0)
        t += 0.1
    interp(ob, "LINEAR")
for k, sp in enumerate(spokes):
    a = 2 * math.pi * k / 8 + 2 * math.pi / 16
    out = Vector((math.cos(a), math.sin(a), 0)) * 4.6 * M2S
    for t, u in ((0, 0.0), (G_OPEN, 0.0), (G_OPEN + 0.12, 0.75), (G_OPEN + 0.25, 1.0)):
        sp.location = out * u
        sp.keyframe_insert("location", frame=F(t))
    interp(sp, "BEZIER")
for t, sc in ((0, 0.0), (14.0 - 1 / FPS, 0.0), (14.0, 1.25), (14.08, 1.0)):
    core.scale = (sc, sc, sc)
    core.keyframe_insert("scale", frame=F(t))
interp(core, "LINEAR")
interp(core, "CONSTANT", {F(0), F(14.0 - 1 / FPS)})
gate_light = obj("GateLight", bpy.data.lights.new("SR_GateLight", "POINT"), GATE_B + Vector((0, 0, -12)))
gate_light.data.color = (1.0, 0.7, 0.3)
for t, e in ((0, 0), (13.70, 0), (13.9, 6e4), (14.0, 3e5), (G_SHUT, 2e5), (G_SHUT + 0.25, 0)):  # lights the clouds
    gate_light.data.energy = e
    gate_light.data.keyframe_insert("energy", frame=F(t))
gate_wave = obj("GateWave", ring_me, GATE_B + Vector((0, 0, -1.5)))
for t, r in ((0, 0.0), (G_WAVE - 1 / FPS, 0.0), (G_WAVE, 20.0), (G_WAVE + 0.4, 240.0), (G_WAVE + 0.42, 0.0)):
    gate_wave.scale = (r, r, 1)
    gate_wave.keyframe_insert("scale", frame=F(t))
interp(gate_wave, "LINEAR")
interp(gate_wave, "CONSTANT", {F(0), F(G_WAVE - 1 / FPS), F(G_WAVE + 0.4)})
cloud_ring = obj("CloudRing", model_mesh("SR_CloudRingMesh", ["SR_CloudRing"]), GATE_B + Vector((0, 0, -6)))
cloud_ring.rotation_mode = "XYZ"
for t, sxy, sz, rot in ((0, 0.0, 0.0, 0.0), (13.4, 0.0, 0.0, 0.0), (13.9, 1.0, 1.0, 0.0), (G_WAVE, 1.0, 1.0, 0.05),
                        (G_WAVE + 0.3, 1.9, 0.5, 0.3), (G_WAVE + 0.55, 2.6, 0.0, 0.45)):
    cloud_ring.scale = (sxy, sxy, sz)
    cloud_ring.rotation_euler = (0, 0, rot)
    cloud_ring.keyframe_insert("scale", frame=F(t))
    cloud_ring.keyframe_insert("rotation_euler", frame=F(t))
interp(cloud_ring, "LINEAR")
embers = obj("Embers", bpy.data.lights.new("SR_Embers", "POINT"), to_b((4, 5, 10)))
embers.data.color = (1.0, 0.6, 0.25)
for t, e in ((0, 0), (15.75, 0), (15.8, 1.2e4), (17.85, 8e3), (20.0, 6e3)):
    embers.data.energy = e
    embers.data.keyframe_insert("energy", frame=F(t))
# the red ribbon at the guard, fluttering from the slam on
CW = COL["W"]  # the colossus' width (W is the story-to-film warp)
for j in range(8):  # eight segments, each pivoting at its top edge
    part = "SR_Colossus_Ribbon_%02d" % (j + 1)
    rest = MODEL[part][1] - Vector((0, 0, COL["L"]))
    seg = obj("Ribbon%d" % j, model_mesh("SR_RibbonMesh%d" % j, [part], Matrix.Translation(-MODEL[part][1]), hull=0.08),
              (0, 0, 0), colossus)
    seg.rotation_mode = "XYZ"
    for f in range(F(13.9), F(END_T) + 1, 2):
        t = t_of(f)
        amp = 0.25 + (1.0 if t > 15.75 else 0.0) * math.exp(-max(0, t - 15.75) * 0.4)
        x = rest.x + j * CW * 0.03 + amp * CW * 0.25 * math.sin(6 * t - j * 0.8) * (j / 7)
        y = amp * CW * 0.35 * math.sin(4.2 * t - j * 0.9) * (j / 7)
        z = rest.z
        seg.location = (x, y, z)
        seg.rotation_euler = (0.4 * amp * math.sin(4.2 * t - j * 0.9), 0.3 * amp * math.sin(6 * t - j * 0.8), 0)
        seg.keyframe_insert("location", frame=f)
        seg.keyframe_insert("rotation_euler", frame=f)
# the gem's spark burst
sparks_parent = empty("GemSparks", (0, 0, GEM_Z), colossus)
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

# the slam: the crater, a ground ring, flung rubble, and two medium swords landing alongside --------------
crater = obj("Crater", model_mesh("SR_CraterMesh", ["SR_Crater"]), to_b(COLOSSUS_AT))
show_between(crater, 15.75, None)
slam = obj("SlamWave", ring_me, to_b(COLOSSUS_AT + Vector((0, 0.3, 0))))
for t, r in ((0, 0.0), (15.75 - 1 / FPS, 0.0), (15.75, 3.0), (16.25, 48.0), (16.3, 0.0)):
    slam.scale = (r, r, 1)
    slam.keyframe_insert("scale", frame=F(t))
interp(slam, "CONSTANT", {F(0), F(15.75 - 1 / FPS), F(16.25)})
rock_kit = [unit_mesh("SR_RockMesh%s" % k, "SR_Rubble_" + k, hull=0.06) for k in "ABCDEF"]
BASE_EYE = Vector((HOLD_EYE[0], 0, HOLD_EYE[2]))  # v6: the slam is seen from the hold camera
for i in range(36):
    rk = obj("Rubble%02d" % i, rock_kit[i % 6], to_b(COLOSSUS_AT))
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
for n, (t_land, base, tilt) in enumerate(((16.30, Vector((-16, 0, 9)), 8), (16.55, Vector((13, 0, -17)), -7))):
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

# Comic effects and frame looks (assets/vfx/comic_fx.py) ---------------------------------------------
# Impacts are series of 4-14 frames of different cards, fades run 5-7 frames, small effects step on twos:
# see the vault note "Referencje VFX Roblox - 3 TikToki".
sys.path.insert(0, os.path.join(REPO, "assets", "vfx"))
import importlib
import comic_fx as cfx
importlib.reload(cfx)
cfx.PREFIX = "SR_FX_"  # rebuilt with the rest of the scene
cfx._MESHES.clear()
FXC = bpy.data.collections.new("SR_ComicFX")
ROOT.children.link(FXC)
fxr = random.Random(2024)  # its own generator: nothing above moves
# v6 (Agor, 2026-12-02: "exactly this style"): the effects in the style of his Roblox reference, in gold
# (assets/vfx/anime_fx.py; vault: Anime/VFX w stylu battlegrounds - refka Haymaker (2026-12-02))
import anime_fx as afx
importlib.reload(afx)
afx.PREFIX = "SR_AFX_"
afx.reset()
AFXC = bpy.data.collections.new("SR_AnimeFX")
ROOT.children.link(AFXC)
import sky_fx as sfx
importlib.reload(sfx)
sfx.reset()
SKYC = bpy.data.collections.new("SR_SkyFX")
ROOT.children.link(SKYC)


def fov_at(t):  # story t -> the field of view of the shot running then (degrees, vertical)
    best = 50.0
    for shot in SHOTS:
        for k in shot:
            if k[0] <= t:
                best = k[3]
    return best


def eye_at(t):  # story t -> the eye (Roblox studs) of the shot running then
    best = (0.0, 0.0, 0.0)
    for shot in SHOTS:
        for k in shot:
            if k[0] <= t:
                best = k[1]
    return best


def bl(p):
    return tuple(to_b(Vector(p)))


# The player's aura (v6, Agor on v5: the flames looked so-so): upright gold crescents cycling round the
# figure on twos, rising ink dots and white stars (anime_fx.aura, the reference's style), gold light from
# below, from the gathering in the close-up to the point.
def aura_level(t):  # story t -> how big the aura burns
    pts = [(2.30, 0.0), (2.40, 0.35), (2.77, 0.7), (2.80, 0.85), (2.93, 0.9), (2.96, 1.45), (3.40, 1.0), (7.15, 1.0),
           (7.22, 1.3), (7.45, 1.0), (8.00, 0.0)]
    if t <= pts[0][0] or t >= pts[-1][0]:
        return 0.0
    for (ta, va), (tb, vb) in zip(pts, pts[1:]):
        if t <= tb:
            return va + (vb - va) * (t - ta) / (tb - ta)
    return 0.0


F_AURA = range(F(2.30), F(8.00) + 2, 2)  # on twos
afx.aura(AFXC, cam, PLAYER, "HumanoidRootPart", F(2.30), F(8.00) + 1, lambda f: aura_level(t_of(f)), n=11, radius=2.2,
         height=3.0, n_motes=22, seed=29)
# v7 (the fire reference, 0-2.8 s): in the close-up the power GATHERS first: grey wind spirals in round him, gold
# motes are drawn to his chest, a white core there swells, and a four-point glint flashes for the last two
# frames before the T -> Y cards (until now the aura only threw crescents out)
afx.gather(AFXC, cam, PLAYER, "HumanoidRootPart", (0, -0.75, 0.1), W(2.03), W(2.93) - 1 / FPS, size=2.6, n_wisps=9,
           n_motes=28, core=0.42, glint_at=(-0.75, -0.6, 2.3), seed=27)
aura_light = obj("AuraLight", bpy.data.lights.new("SR_AuraLight", "POINT"), (0, 0, -3.2))
_c = aura_light.constraints.new("COPY_LOCATION")
_c.target, _c.subtarget, _c.use_offset = PLAYER, "HumanoidRootPart", True
aura_light.data.color = (1.0, 0.74, 0.3)
for f in F_AURA:
    aura_light.data.energy = 1400 * aura_level(t_of(f))
    aura_light.data.keyframe_insert("energy", frame=f)


# Everything below is keyed in FILM seconds (W(story t)): the effects keep their real-time speed in the
# slow beats. When and how big each impact is follows the vault note "Impact frame'y w anime - kiedy i po
# co": cards only on a release of power, a contact or the climax, sized to the blow, showing the action.
# dust, sparks and sparkles where swords land near the dummy; the near misses hit hardest
near_ids = set(range(N_FIRST, N_FIRST + len(HITS))) | {HERO_ID}


def crack_mesh(name, seed):  # ink cracks round a landing, flat on the ground
    r = random.Random(seed)
    g = Geo()
    n = r.randint(5, 7)
    for k in range(n):
        a = 2 * math.pi * k / n + r.uniform(-0.3, 0.3)
        length = r.uniform(1.4, 2.8)
        pts = [Vector((0.3 * math.cos(a), 0.3 * math.sin(a), 0))]
        for j in range(1, 4):
            a += r.uniform(-0.35, 0.35)
            rad = 0.3 + (length - 0.3) * j / 3
            pts.append(Vector((rad * math.cos(a), rad * math.sin(a), 0)))
        for j in range(3):
            p0, p1 = pts[j], pts[j + 1]
            w0, w1 = 0.2 * (1 - j / 3) + 0.02, 0.2 * (1 - (j + 1) / 3) + 0.02
            sd = (p1 - p0).cross(Vector((0, 0, 1))).normalized()
            g.add([p0 - sd * w0 / 2, p1 - sd * w1 / 2, p1 + sd * w1 / 2, p0 + sd * w0 / 2], [(0, 1, 2, 3)], 0)
    return g.mesh(name, [INK])


crack_kit = [crack_mesh("SR_CrackMesh%d" % k, 500 + k) for k in range(4)]


def chips(gp, t_land, n, size, seed):  # bits of the plaza thrown up by a landing, coming to rest
    r = random.Random(seed)
    for k in range(n):
        ch = obj("Chip%d_%d" % (seed, k), rock_kit[(seed + k) % 6], bl(gp))
        ch.rotation_mode = "XYZ"
        a = r.uniform(0, 2 * math.pi)
        v = Vector((math.cos(a) * r.uniform(5, 10), r.uniform(9, 14), math.sin(a) * r.uniform(5, 10))) * size
        spin = Vector((r.uniform(-12, 12), r.uniform(-12, 12), r.uniform(-12, 12)))
        sz = r.uniform(0.3, 0.55) * size
        t_rest = 2 * v.y / 60
        for j in range(0, 13):
            dt = t_rest * j / 12
            q = gp + Vector((v.x * dt, max(sz / 2, 0.3 + v.y * dt - 30 * dt * dt), v.z * dt))
            ch.location, ch.rotation_euler = to_b(q), spin * dt
            ch.scale = (sz, sz, sz)
            ch.keyframe_insert("location", frame=int(round((W(t_land) + dt) * FPS)) + 1)
            ch.keyframe_insert("rotation_euler", frame=int(round((W(t_land) + dt) * FPS)) + 1)
        show_between(ch, t_land, None, sz)
        interp(ch, "LINEAR")
        interp(ch, "CONSTANT", {F(0), F(t_land - 1 / FPS)})


for t_land, gp, i in LANDINGS:
    if t_land > 12.7 or gp.length > 16 or i == LENS_ID:
        continue
    near = i in near_ids
    big = 1.4 if i == HERO_ID else 1.0
    at, tl = Vector(bl(gp)), W(t_land)
    if i in STRUCK:  # v8: the blow is on the body: a flash and crescents round the wound, light out of its far side
        n_b, aim, d = STRUCK[i]
        hit, through = Vector(bl(aim)), Vector(bl(d)).normalized()
        hard = 1.45 if i == HERO_ID or n_b in (3, 7, len(HITS) - 1) else 1.0
        tb = W(RAIN_HOLD[1]) if n_b == len(HITS) - 1 else tl
        lens = Vector(bl(eye_at(t_land + 0.01))) - hit
        sfx.flash(SKYC, cam, hit + lens.normalized() * 1.2, tl, size=1.75 * hard * min(1.0, lens.length / 11), seed=i,
                  hold=int(round((tb - tl) * FPS)))
        afx.swirl(AFXC, hit, tb, size=1.5 * hard, n=5, life_s=0.5, axis=through, tilt=18, lift=0.0, seed=i)
        sfx.spray(SKYC, cam, hit, through, tb, size=1.5 * hard, n=int(12 * hard), seed=i)
        if hard > 1:
            afx.dome(AFXC, hit, tb, size=4.6, dur=0.1, seed=i)
        afx.swirl(AFXC, at + Vector((0, 0, 0.3)), tb, size=2.4 * hard, n=6, life_s=0.8, seed=i + 5000)
        afx.shards(AFXC, at, tb, size=0.4 * hard, n=7, seed=i)
        back = at - Vector(bl(eye_at(t_land + 0.01)))
        back.z = 0
        afx.smoke(AFXC, cam, at + back.normalized() * 2.2, tb + 0.05, size=1.3 * hard, n=3, life_s=1.0, seed=i)
    else:
        afx.swirl(AFXC, at + Vector((0, 0, 0.2)), tl, size=1.6, n=5, life_s=0.6, seed=i)
        if fxr.random() < 0.6:
            afx.shards(AFXC, at, tl, size=0.3, n=4, seed=i)
    ck = obj("Crack%03d" % i, crack_kit[i % 4], bl(gp + Vector((0, 0.06, 0))))
    ck.rotation_euler.z = fxr.uniform(0, 2 * math.pi)  # (under the dummy they pile up, blow by blow)
    show_between(ck, t_land, None, (1.0 if near else 0.7) * big)
    if near or fxr.random() < 0.5:
        chips(gp, t_land, 5 if i == HERO_ID else 3, big, i)
# a flash at the mouth of each portal as its sword leaves (the hero's and the ones round it read in close-up)
for n_m, (t_m, p_m) in enumerate(MUZZLE):
    if (p_m - HERO_PORTAL).length < 40 or fxr.random() < 0.35:  # crescents whirl round the mouth as the sword leaves
        hero_m = p_m is HERO_PORTAL
        afx.swirl(AFXC, Vector(bl(p_m * 0.975)), W(t_m), size=5.5 if hero_m else 3.6, n=6 if hero_m else 4,
                  life_s=0.45, axis=Vector(bl(-p_m)).normalized(), tilt=15, lift=0.0, seed=700 + n_m)
# rain hits, sized to the blow: most get a lit frame (FLCL's shots), two harder ones a silhouette card and a
# spike crown, the last and hardest the full burst inside its hit-stop
MEDIUM_HITS = (3, 7)
LAST = len(HITS) - 1
GOLD_PALETTES = (((255, 200, 40), (0, 0, 0)), ((255, 255, 255), (0, 0, 0)), ((230, 30, 40), (0, 0, 0)),
                 ((80, 230, 255), (20, 20, 60)), ((255, 240, 90), (200, 20, 30)))
for n_h, tt in enumerate([W(HITS[i]) + 1 / FPS for i in MEDIUM_HITS] + [W(RAIN_HOLD[1])]):  # the harder blows
    afx.shards(AFXC, Vector(bl((0, 0.05, 0))), tt, size=0.6, n=14, seed=950 + n_h)
    afx.dome(AFXC, Vector(bl((0, 0.5, 0))), tt, size=6.0, dur=0.1, seed=950 + n_h)
# the slam: a ring of dust round the colossus' foot (none on the base shot's lens), rising through the burst
for k in range(8):
    a = 2 * math.pi * k / 8
    at = COLOSSUS_AT + Vector((9 * math.cos(a), 0, 9 * math.sin(a)))
    if (Vector((at.x, 0, at.z)) - Vector((HOLD_EYE[0], 0, HOLD_EYE[2]))).length < 8:
        continue
    afx.smoke(AFXC, cam, Vector(bl(at)), W(15.75) + 0.1, size=4.5, n=2, life_s=2.0, rise=0.8, seed=100 + k)
# sparkles round the gem
GEM_B = to_b(COLOSSUS_AT + Vector((0, TIP[-1][1] + COL["L"], 0))) + Vector((0, 0, GEM_Z))  # where the slam leaves it
afx.dots(AFXC, cam, GEM_B + Vector((0, 0, 2.0)), W(17.35), size=2.4, n=10, stars=1.0, speed=0.35, seed=200)
# the tip's glint as a four-point sparkle facing the camera (the white octahedron read as a square)
bpy.data.objects.remove(glint)
glint = cfx.impact_star(FXC, cam, (0, 0, 0), W(14.47), spikes=4, inner=(0.12, 0.16), seed=210)
glint.parent, glint.location = colossus, (0, 0, -COL["L"])
glint.animation_data_clear()
for t, s in ((0, 0.0), (after(14.47, -1), 0.0), (14.47, 8.0), (14.6, 12.0), (14.75, 0.0)):
    glint.scale = (s, s, s)
    glint.keyframe_insert("scale", frame=F(t))
interp(glint, "LINEAR")
interp(glint, "CONSTANT", {F(0), F(after(14.47, -1))})
cfx.speed_lines(cam, FXC, "PointLines", [(W(7.20), W(7.42))], (0, 0, 0), fov=math.radians(46), seed=1)

# The sky and the land (v8) -----------------------------------------------------------------------------
# The beam goes up, a violet sky opens and turns round the zenith, and out of it the circles burn through one after the
# other, from behind the player outwards; ribbons and lights run between them.
for k, (p, R) in enumerate(PORTAL_SPOTS):
    sfx.portal(SKYC, cam, bl(p), bl((0, 8, 0)), R, W(OPENS[k]), W(SHUTS[k]), R > 4, 100 + k, [W(t) for t, q in MUZZLE if q is p])
sfx.portal(SKYC, cam, bl((0, RUNE_Y, 0)), bl((0, 8, 0)), 16.0, W(3.9), W(12.95), True, 99)
sfx.nebula(SKYC, W(NIGHT_T), W(3.62), W(15.75) - 1 / FPS, W(15.75), dim=(W(12.75), W(13.0), 0.3))  # (the game dims it in Look.tint)
for k, (tone, rad, h, tilt, start, speed, span, width, at_t) in enumerate((
        ("Gold", 76, 22, (16, 20), 215, 8, 150, 0.1, 3.62), ("Violet", 84, 20, (24, 150), 20, -7, 170, 0.15, 3.72),
        ("Violet", 72, 34, (12, 260), 120, 9, 130, 0.09, 3.9), ("Gold", 86, 26, (30, 80), 320, 6, 160, 0.11, 3.85))):
    sfx.stream(SKYC, tone, 40 + k, W(at_t), W(12.9), rad, h, tilt, start, speed, span, width)
sfx.motes(SKYC, cam, W(3.7), W(12.9), clear=[bl(k[1]) for shot in SHOTS for k in shot if 3.5 < k[0] < 12.9])

# behind the houses: nothing stands on the plaza, in a house, before a lens or between a lens and the plaza
_standing = [o.location.copy() for o in ROOT.objects if o.name.startswith("SR_House")]
_eyes = [Vector(bl(k[1])) for shot in SHOTS for k in shot if k[1][1] < 30]


def land_clear(x, y, margin):
    q = Vector((x, y, 0))
    if q.length < 24 + margin or any((q - h).length < 10 + margin for h in _standing):
        return False
    for e in _eyes:
        e = Vector((e.x, e.y, 0))
        if (q - e).length < 7 + margin or (e.length > 24 and seg_dist(q, e, Vector()) < 5 + margin):
            return False
    return all(seg_dist(q, Vector((*a, 0)), Vector((*b, 0))) > 5 + margin for (a, _), (b, _) in zip(ROAD, ROAD[1:]))


_f = F(14.70)
sfx.land(SKYC, [("Dusk", 1, F(NIGHT_T) - 1, ()), ("Night", F(NIGHT_T), F(3.66), ()), ("Storm", F(3.66) + 1, F(13.0) - 1, ()),
                ("Night", F(13.0), _f - 1, ()), ("Night", _f, F(15.10) - 1, ("RidgesNear",)),  # (that lens stands among its hills)
                ("Night", F(15.10), F(15.75) + 9, ()), ("Plum", F(15.75) + 10, F(END_T), ())],
         land_clear, {"Dusk": (0.25, 1.0, 0.3), "Night": (0, 0, 1), "Storm": (0, 0.1, 1), "Plum": (0, 0, 1)}, road=ROAD)

# frame looks: every material reads the fx_* scene properties; keyed in time order (key_fx keys every prop)
cfx.comicify_all(scene)
afx.keep_colour()  # the effects keep their three tones over the gold grade after the slam
CLIP_Z = to_b(GATE_AT).z + 3.5  # just above the gate's core (0.9 m up its back)


def clip_above(mat, z):
    """Not there above height z (Blender): the colossus has not come through the gate yet. Nothing else in the
    scene goes that high."""
    nt = mat.node_tree
    outn = next(nd for nd in nt.nodes if nd.type == "OUTPUT_MATERIAL" and nd.is_active_output)
    src = outn.inputs["Surface"].links[0].from_socket
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    above = nt.nodes.new("ShaderNodeMath")
    above.operation = "GREATER_THAN"
    above.inputs[1].default_value = z
    nt.links.new(sep.outputs["Z"], above.inputs[0])
    gone = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(above.outputs[0], mix.inputs[0])
    nt.links.new(src, mix.inputs[1])
    nt.links.new(gone.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], outn.inputs["Surface"])


for _m in {COL_GOLD, COL_GOLD_DARK, MAT_BY_NAME["ColossusEdge"], GRIP, RIBBON, MAT_BY_NAME["RibbonDark"], GLOW, GLOW_WHITE, INK}:
    clip_above(_m, CLIP_Z)
cfx.clear_fx(scene)
cfx.key_fx(scene, 0.0, fx_level=0.6)  # night scene: lit ground sits near 0.45, which speckles the threshold
BLACK, WHITE, LIT = dict(fx_flash=1, fx_inv=1), dict(fx_flash=1), dict(fx_flash=0.35)
SIL, SIL_W = dict(fx_sil=1), dict(fx_sil=1, fx_inv=1)
NEG, THR, THR_W = dict(fx_neg=1), dict(fx_thresh=1), dict(fx_thresh=1, fx_inv=1)
SKETCH = dict(fx_sketch=1)


def series(t, cards):  # story time -> a burst of cards from that film frame
    return cfx.impact_series(scene, W(t), cards)


series(2.93, [(1, BLACK), (2, SIL), (1, NEG)])        # T -> Y: the power wakes; the same shot, burnt through
# v7 (the fire reference): four cuts are made through the effect, with streaks along the motion (Agor on v5:
# cuts often had no visible reason). The gesture's white frame becomes the first.
for _t, _ang, _sd in ((7.20, -62, 71), (9.93, -80, 72), (13.00, 24, 73), (16.90, 76, 74)):
    afx.wipe(AFXC, cam, W(_t), max(fov_at(_t - 0.02), fov_at(_t)), angle=_ang, seed=_sd)
series(HERO_T[1], [(1, SIL)])                          # the hero sword goes into the dummy
afx.impact_card(AFXC, cam, W(HERO_T[1]) + 1 / FPS, fov_at(HERO_T[1] - 0.01), frames=2, centre=(0.0, -0.15), seed=8)
_hl = Vector(bl((0, 0, 0.4)))
afx.ground_lines(AFXC, [_hl + Vector((16 * math.cos(a), 16 * math.sin(a), 0)) for a in (0.4, 2.3, 4.1)], _hl,
                 W(HERO_T[1]) - 0.45, W(HERO_T[1]), width=1.6, burn_at=W(HERO_T[1]) + 0.9, fade_len=2.0, seed=32)
series(9.10, [(1, WHITE), (2, THR), (1, NEG)])         # the second volley: the whole dome lets go
for n, h in enumerate(HITS):
    if n == LAST:
        series(h, [(1, WHITE), (2, SIL), (2, THR), (1, NEG)])  # the hardest blow, inside its 6-frame hit-stop
    elif n == MEDIUM_HITS[0]:                          # v7 (the red-orb reference): a black spiky burst, in colour
        afx.black_burst(AFXC, cam, Vector(bl((0, 3.0, 0))) + (Vector(bl(eye_at(h))) - Vector(bl((0, 3.0, 0)))).normalized() * 1.5,
                        W(h), size=3.6, seed=80 + n)
    elif n in MEDIUM_HITS:
        series(h, [(1, SIL)])                          # the swords and the dummy, black on white
    else:
        series(h, [(1, LIT)])                          # a lit frame on the blow
series(G_WAVE, [(1, WHITE), (1, NEG)])                # the gate opens: a release
afx.swirl(AFXC, Vector(GATE_B), W(G_WAVE) + 2 / FPS, size=48, n=14, life_s=1.2, tilt=10, lift=0.0, seed=61)
afx.swirl(AFXC, Vector(GATE_B), W(G_WAVE) + 3 / FPS, size=46, n=3, life_s=1.1, tilt=10, lift=0.0, seed=62, mat=afx.mat_accent())
afx.dome(AFXC, Vector(GATE_B), W(G_WAVE) + 2 / FPS, size=60, dur=0.15, squash=0.35, seed=61)
afx.halfrings(AFXC, Vector(GATE_B), W(G_WAVE) + 0.2, size=40, n=2, face=Vector(bl((125, 12, 110))), seed=61)
for ft in FLASHES:
    if ft < 15.10:                                     # v6: no cards inside the one-shot fall, only the bolts
        series(ft, [(1, SIL)])                         # lightning shows the falling blade as a black shape
# the climax: one black frame right before contact, then the longest burst, from the slam itself
# the climax (v6, the reference's impact frame): black before contact, white, then three frames of the
# halftone card over the shot in colour, a negative and a silhouette, then the whole blow in colour
slam_c = W(15.75)
card_t = cfx.impact_series(scene, slam_c - 1 / FPS, [(1, BLACK), (1, WHITE)])
afx.impact_card(AFXC, cam, card_t, fov_at(15.70), frames=3, centre=(0.0, -0.3), seed=7)
# v7: then the fire reference's card series of ragged four-point stars, dying out in specks (6 frames)
afx.star_card(AFXC, cam, card_t + 3 / FPS, fov_at(15.70), seed=9)
slam_end = card_t + 9 / FPS
cfx.key_fx(scene, slam_end, fx_grade=1.0)              # colour comes back gold: the world has changed
SB, SE = Vector(bl(COLOSSUS_AT)), Vector(bl(HOLD_EYE))
a_eye = math.atan2(SE.y - SB.y, SE.x - SB.x)
# energy tracks crawl over the plaza to the point under the hovering tip, flare on contact, burn to scorch;
# v6: they cross the plaza in view of the hold camera, from both sides and from behind the tip (the reference's
# tracks run across the frame), so the whole crawl is on screen
# v7 (the red-orb reference): a gold ring is traced round the point under the tip while the tracks arrive; both
# flare, then everything is sucked into that point in 4 frames, three empty frames, and only then the black one
H0 = W(SLAM_HOLD[0])
IMPLODE = slam_c - 1 / FPS - 7 / FPS
afx.ground_lines(AFXC, [SB + Vector((r * math.cos(a_eye + math.radians(d)), r * math.sin(a_eye + math.radians(d)), 0))
                        for d, r in ((-78, 15), (-112, 17), (74, 15), (106, 17), (180, 22))], SB, H0 - 0.08, H0 + 0.33, width=4.0,
                 bend=0.06, ease=1.0, implode_at=IMPLODE, seed=31)
afx.ring_draw(AFXC, cam, SB + Vector((0, 0, 0.22)), H0 + 0.02, H0 + 0.42, radius=9.0, width=0.11,
              start_angle=a_eye + math.radians(70), flare_at=IMPLODE - 0.05, implode_at=IMPLODE, seed=33)
afx.converge(AFXC, cam, SB + Vector((0, 0, 1.0)), IMPLODE, size=10.0, n=30, seed=34)
afx.swirl(AFXC, SB + Vector((0, 0, 1.0)), slam_end, size=15, n=22, life_s=1.8, width=1.3, tilt=40, seed=41)
afx.swirl(AFXC, SB + Vector((0, 0, 2.0)), slam_end + 0.5, size=11, n=12, life_s=1.2, tilt=40, seed=42)
afx.swirl(AFXC, SB + Vector((0, 0, 6.0)), slam_end, size=9, n=10, life_s=0.8, upright=True, width=1.4, seed=43)
afx.swirl(AFXC, SB + Vector((0, 0, 10.0)), slam_end + 0.3, size=12, n=8, life_s=0.9, upright=True, width=1.4, seed=44)
afx.shards(AFXC, SB, slam_end, size=1.6, n=26, life_s=1.2, seed=41)
afx.shards(AFXC, SB, slam_end + 0.6, size=1.2, n=14, seed=42)
afx.dome(AFXC, SB, slam_end + 0.1, size=17, dur=0.12, seed=41)
afx.dome(AFXC, SB, slam_end + 0.9, size=13, dur=0.1, seed=42)
for k, d in enumerate((180, 100, -100)):  # the chrome walls go out away from the lens
    afx.wave(AFXC, SB, slam_end + 0.9 + 0.04 * k, size=15 - 2 * k, direction=a_eye + math.radians(d), life_s=0.65, seed=41 + k)
afx.halfrings(AFXC, SB, slam_end + 1.0, size=13, n=2, face=SE, seed=41)
afx.fountains(AFXC, SB - (SE - SB).normalized() * 4, slam_end + 1.25, size=18, n=8, face=SE, spread=0.8, seed=41)
afx.smoke(AFXC, cam, SB, slam_end + 0.9, size=7, n=6, spread=1.8, life_s=2.0, seed=41)
afx.dots(AFXC, cam, SB + Vector((0, 0, 4)), slam_end + 1.3, size=4, n=30, seed=41)
# v7: a sparse hot accent and black ribbons inside the gold (the fire reference's pink and black bands)
afx.swirl(AFXC, SB + Vector((0, 0, 1.5)), slam_end + 0.06, size=14, n=4, life_s=1.5, width=1.4, tilt=40, seed=45, mat=afx.mat_accent())
afx.swirl(AFXC, SB + Vector((0, 0, 1.5)), slam_end + 0.1, size=13, n=4, life_s=1.3, width=1.5, tilt=40, seed=46, mat=afx.mat_ink())
# v7 (the fire reference's long tail): a column of light up the blade that, as the dust settles, thins to a
# hairline and goes, a beat before the cut to the guard
_to_eye = (Vector(bl(POST_EYE)) - SB)
_to_eye.z = 0
afx.pillar(AFXC, cam, SB + _to_eye.normalized() * 3.0, slam_end + 1.3, W(16.90) - 1.25, W(16.90) - 0.3, height=75.0, width=12.0, seed=47)


# Markers, render ---------------------------------------------------------------------------------------
for t, name in MARKS:
    scene.timeline_markers.new(name, frame=F(t))
try:
    scene.render.engine = "BLENDER_EEVEE"
except TypeError:
    pass
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
afx.bloom(scene)  # the style's glow: only the effects' white cores (emission 3.5) pass the 2.6 threshold; at 0.95
# the hundreds of portals (<= 2.2) summed into a brown haze over the whole night sky (v6 review)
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
print("sword rain built:", len(ROOT.objects), "objects,", F(END_T), "frames (%.1f s);" % W(END_T), len(rain), "rain swords,", len(PORTALS), "portals")

save_path, frames_dir = opt("--save"), opt("--frames")
if save_path:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save_path))
if frames_dir:
    os.makedirs(frames_dir, exist_ok=True)
    if opt("--from"):  # render only a stretch of the film: --from 20 --to 26 (film seconds)
        to_f = lambda x: int(round(float(x) * FPS)) + 1
        scene.frame_start, scene.frame_end = to_f(opt("--from")), min(scene.frame_end, to_f(opt("--to", "999")))
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.join(os.path.abspath(frames_dir), "")
    bpy.ops.render.render(animation=True)
