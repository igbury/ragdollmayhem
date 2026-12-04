"""SIGNATURE move of the boxing gloves: Blender preview, stage 2 = the approved motion and camera (gloves.py) with the game's own
body and gloves, a map round them, the darkness and the effects.

Run inside the open Blender through MCP, choosing the background:
  exec(compile(open(P).read(), P, "exec"), {"__name__": "__main__", "__file__": P, "DARK": True})    # the map goes dark for the wind-up
  ... "DARK": False                                                                                  # the map stays in view

Where every effect comes from is in the vault (Finishery/Mini finisher - rekawice bokserskie - analiza referencji.md): grey air while the
player weaves and winds up, red trails with a white core and a black edge on the hooks, the full battlegrounds style on the uppercut
(assets/vfx/anime_fx.py in the gloves' red). Story space and film frames are those of gloves.py.
"""
import importlib
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DARK = globals().get("DARK", True)
MOTION = os.path.join(HERE, "gloves.py")
NS = {"__name__": "gloves_motion", "__file__": MOTION, "GLOVE": True}
exec(compile(open(MOTION).read(), MOTION, "exec"), NS)


class Motion:
    def __getattr__(self, k):
        return NS[k]


M = Motion()
V, to_b, lerp, smooth, pchip = M.V, M.to_b, M.lerp, M.smooth, M.pchip
FPS, END, CONTACTS, UPPER, LAUNCH, LANDING = M.FPS, M.END, M.CONTACTS, M.UPPER, M.LAUNCH, M.LANDING

sys.path.insert(0, os.path.join(ROOT, "assets", "vfx"))
import anime_fx as afx  # noqa: E402
import comic_fx as cfx  # noqa: E402
importlib.reload(afx)
importlib.reload(cfx)
afx.PALETTE.update(core=(255, 246, 238), mid=(236, 30, 42), edge=(150, 6, 26), ink=(12, 6, 8), scorch=(44, 14, 18),
                   smoke=(176, 173, 162), smoke_dark=(132, 129, 120), star=(255, 252, 246),
                   acc_core=(255, 250, 226), acc_mid=(255, 160, 36), acc_edge=(226, 62, 16), cream=(255, 240, 224),
                   chrome_lit=(255, 206, 198), chrome=(222, 38, 48), chrome_dark=(112, 8, 26))
cfx.SEPIA_PAPER, cfx.SEPIA_INK = (cfx.lin(214), cfx.lin(16), cfx.lin(30)), (0.004, 0.002, 0.003)  # "sepia" cards = red paper here


def T(f):
    """Film frame -> the seconds the effect libraries count in."""
    return (f - 1) / FPS


# Clean up and shared materials ---------------------------------------------------------------------------------------------
MINE = ("SG_", "AFX_", "FX_", "SRC_")


def clear():
    sc = bpy.context.scene
    for ob in list(bpy.data.objects):
        if ob.name.startswith(MINE) or ob.name in ("Cube", "Light", "Camera"):
            bpy.data.objects.remove(ob, do_unlink=True)
    for pool in (bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights, bpy.data.materials):
        for it in list(pool):
            if it.name.startswith(MINE) or it.users == 0:
                pool.remove(it)
    sc.animation_data_clear()
    for pool in (bpy.data.actions, bpy.data.node_groups):
        for it in list(pool):
            if it.users == 0 or it.name.startswith("FX_ComicLook"):
                pool.remove(it)
    for c in list(bpy.data.collections):
        if c.name.startswith(MINE):
            bpy.data.collections.remove(c)
    M.MATS.clear()
    afx.reset()


def srgb(r, g, b):
    return tuple(cfx.lin(v) for v in (r, g, b))


def new_mat(name):
    m = bpy.data.materials.new("SG_" + name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    m.node_tree.nodes.clear()
    return m, m.node_tree, m.node_tree.nodes.new("ShaderNodeOutputMaterial")


def scene_attr(nt, name):
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_type, a.attribute_name = "VIEW_LAYER", name
    return a.outputs["Fac"]


def night(nt):
    """The reference's darkness (its frames 264 and 284): olive haze at the top of the picture, black from the middle down."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Window"], sep.inputs[0])
    stops = [(0.0, (7, 7, 8)), (0.34, (9, 9, 9)), (0.46, (19, 20, 16)), (0.58, (37, 36, 26)), (0.78, (66, 65, 43)), (0.92, (90, 88, 61)), (1.0, (106, 105, 76))]
    ramp = afx._ramp(nt, sep.outputs[1], [(p, (*srgb(*c), 1.0)) for p, c in stops], "LINEAR")
    return ramp.outputs["Color"]


def scenery(name, rgb, rough=0.85, spot=False):
    """A lit map colour that goes over to the darkness with the scene's sg_dark; spot keeps a faint pool of light on the floor."""
    m, nt, out = new_mat(name)
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Color"].default_value = (*rgb, 1)
    b.inputs["Emission Strength"].default_value = 0.12
    e = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(night(nt), e.inputs["Color"])
    mix = nt.nodes.new("ShaderNodeMixShader")
    fac = scene_attr(nt, "sg_dark")
    if spot:
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        ln = nt.nodes.new("ShaderNodeVectorMath")
        ln.operation = "DISTANCE"
        nt.links.new(geo.outputs["Position"], ln.inputs[0])
        ln.inputs[1].default_value = to_b(V(0, 0, 1.4))
        near = nt.nodes.new("ShaderNodeMapRange")
        near.interpolation_type = "SMOOTHSTEP"
        nt.links.new(ln.outputs["Value"], near.inputs["Value"])
        for k, v in (("From Min", 1.2), ("From Max", 7.5), ("To Min", 0.80), ("To Max", 1.0)):
            near.inputs[k].default_value = v
        fac = afx._math(nt, "MULTIPLY", fac, near.outputs["Result"])
    nt.links.new(fac, mix.inputs[0])
    nt.links.new(b.outputs[0], mix.inputs[1])
    nt.links.new(e.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    return m


def figure_mat(name, rgb=None, col=None, emit=0.2, rough=0.5):
    """col: the colour attribute of a game mesh, with the shade of its folds (assets/weapons/glove.py: Tone)."""
    m, nt, out = new_mat(name)
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    if col:
        a = nt.nodes.new("ShaderNodeAttribute")
        a.attribute_name = col
        t, p, mul = nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeVectorMath")
        t.attribute_name, p.operation, p.inputs[1].default_value, mul.operation = "Tone", "POWER", 2.2, "MULTIPLY"  # (the game shades the sRGB colour)
        nt.links.new(t.outputs["Fac"], p.inputs[0])
        nt.links.new(a.outputs["Color"], mul.inputs[0])
        nt.links.new(p.outputs[0], mul.inputs[1])
        nt.links.new(mul.outputs[0], b.inputs["Base Color"])
        nt.links.new(mul.outputs[0], b.inputs["Emission Color"])
        m.use_backface_culling = m.use_backface_culling_shadow = True
    else:
        b.inputs["Base Color"].default_value = b.inputs["Emission Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Strength"].default_value = emit
    nt.links.new(b.outputs[0], out.inputs[0])
    m["fx_hero"] = 1.0
    return m


def ink_mat(name, hero):
    m, nt, out = new_mat(name)
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = (*srgb(10, 9, 12), 1)
    if not hero:  # the map's own outlines go into the dark with it
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        nt.links.new(scene_attr(nt, "sg_dark"), mx.inputs["Factor"])
        mx.inputs[6].default_value = (*srgb(10, 9, 12), 1)
        nt.links.new(night(nt), mx.inputs[7])
        nt.links.new(mx.outputs[2], e.inputs[0])
    nt.links.new(e.outputs[0], out.inputs[0])
    m.use_backface_culling = m.use_backface_culling_shadow = True
    m["fx_ink"] = 1.0
    m["fx_hero"] = float(hero)
    return m


def air_mat(name, alpha, light, dark, strength=1.0, streak=0.66):
    """The reference's moving air: a flat see-through grey with a few darker streaks along it, crisp edges, torn ends."""
    m, nt, out = afx._new_mat(name)
    u, v, d, a = afx._ribbon_alpha(nt, noise_scale=(2.2, 5.0, 1.0), edge_bias=0.5)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = afx._noise(nt, afx._vmul(nt, tc.outputs["UV"], (1.3, 4.2, 1.0)), 1.0, 1.0, afx._math(nt, "ADD", afx._attr(nt, "afx_seed"), 4.4))
    col = afx._ramp(nt, nz, [(0.0, (*srgb(*light), 1)), (streak, (*srgb(*dark), 1))])
    return afx._finish(m, nt, out, col.outputs["Color"], afx._math(nt, "MULTIPLY", strength, afx._attr(nt, "afx_glow")), afx._math(nt, "MULTIPLY", a, alpha))


def cfx_negative(n, l, colour_socket):
    """The reference's opening negative (its frames 2, 4, 6 and 9): not posterised, every colour pulled to a cold blue-white."""
    bw = n.new("ShaderNodeRGBToBW")
    l.new(colour_socket, bw.inputs[0])
    r = n.new("ShaderNodeValToRGB")
    els = r.color_ramp.elements
    while len(els) > 1:
        els.remove(els[-1])
    stops = [(0.0, (240, 243, 250)), (0.06, (196, 198, 220)), (0.22, (128, 136, 176)), (0.5, (48, 74, 118)), (1.0, (10, 22, 52))]
    els[0].position, els[0].color = stops[0][0], (*srgb(*stops[0][1]), 1)
    for p, c in stops[1:]:
        els.new(p).color = (*srgb(*c), 1)
    l.new(bw.outputs[0], r.inputs["Fac"])
    return r.outputs["Color"]


cfx._negative = cfx_negative


# Figures -------------------------------------------------------------------------------------------------------------------
SKIN = srgb(255, 205, 160)
P_LOOK = {"Head": SKIN, "UpperTorso": srgb(34, 150, 164), "UpperArm": SKIN, "LowerArm": SKIN, "LowerTorso": srgb(52, 66, 118),
          "UpperLeg": srgb(52, 66, 118), "LowerLeg": srgb(52, 66, 118), "Foot": srgb(240, 240, 238)}
D_LOOK = srgb(232, 206, 172)


def load_obj(path):
    parts, cur = {}, None
    for line in open(path, encoding="utf-8"):
        w = line.split()
        if line.startswith("o "):
            cur = parts[w[1]] = ([], [])
        elif line.startswith("v "):
            cur[0].append(Vector(map(float, w[1:4])))
        elif line.startswith("f "):
            cur[1].append(tuple(int(x.split("/")[0]) - 1 for x in w[1:]))
    return parts


def solid(name, coll, verts, faces, mats, thick=0.05, smooth_=True, bevel=0.0):
    me = bpy.data.meshes.new("SG_" + name)
    me.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0015)  # the game's meshes are split along their edges: the ink shell would tear
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = smooth_
    ob = bpy.data.objects.new("SG_" + name, me)
    coll.objects.link(ob)
    if bevel:
        bv = ob.modifiers.new("Bevel", "BEVEL")
        bv.width, bv.segments = bevel, 5
    if thick:
        so = ob.modifiers.new("Outline", "SOLIDIFY")
        so.thickness, so.offset, so.use_flip_normals, so.material_offset = thick, 1, True, 1
    ob.rotation_mode = "QUATERNION"
    return ob


BOX_F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def box_v(c, s):
    return [to_b(Vector(c) + V(a * s[0] / 2, b * s[1] / 2, d * s[2] / 2)) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]


def figures(colls, ink):
    body = load_obj(os.path.join(ROOT, "assets", "army", "dummy_body.obj"))
    with bpy.data.libraries.load(os.path.join(ROOT, "assets", "weapons", "weapons.blend"), link=False) as (src, dst):
        dst.meshes = ["BoxingGloves", "BoxingGloveLeft"]
    gloves = {1: dst.meshes[0], -1: dst.meshes[1]}
    glove_mat = figure_mat("Glove", col="Col", emit=0.22, rough=0.32)
    eye = figure_mat("Eye", srgb(16, 16, 20), emit=0.0)
    cache = {}

    def skin(rgb):
        if rgb not in cache:
            cache[rgb] = figure_mat("Skin%d" % len(cache), rgb)
        return cache[rgb]
    for who, data in (("Player", M.PLAYER), ("Dummy", M.DUMMY)):
        coll = colls[who]
        for part in M.PARTS:
            off, k = M.CENTRE[part] - M.PIVOT[part], M.kind(part)
            if who == "Player" and k == "Hand":
                s = 1 if part.startswith("Right") else -1
                me = gloves[s]
                me.name = "SG_Glove%+d" % s
                for v in me.vertices:
                    p = M.C @ v.co + V(-0.09 * s, -0.42, 0.35)
                    v.co = to_b(off + V(0, -0.15, 0) + V(p.x, p.z, -p.y))  # the hand's grip points the glove down the arm
                me.materials.clear()
                me.materials.append(glove_mat)
                ob = bpy.data.objects.new("SG_Player" + part, me)
                coll.objects.link(ob)
                ob.rotation_mode = "QUATERNION"
            elif part == "Head":
                ob = solid(who + part, coll, box_v(off, (1.22, 1.2, 1.2)), BOX_F, [skin(P_LOOK["Head"] if who == "Player" else D_LOOK), ink], bevel=0.34)
                for dx, dy, w, h in ((-0.23, 0.10, 0.15, 0.25), (0.23, 0.10, 0.15, 0.25), (0, -0.25, 0.36, 0.07)):
                    e = solid(who + "Face", coll, box_v(off + V(dx, dy, -0.585), (w, h, 0.05)), BOX_F, [eye], thick=0, smooth_=False)
                    e.parent = ob
            else:
                vs, fs = body[part]
                ob = solid(who + part, coll, [to_b(off + v) for v in vs], fs, [skin(P_LOOK[k] if who == "Player" else D_LOOK), ink])
            if who == "Player" and k == "Hand":  # turned about the glove's own middle line, where the fist's path runs (M.FIST_REST)
                s, line = 1 if part.startswith("Right") else -1, M.FIST_REST[1 if part.startswith("Right") else -1] - M.PIVOT[part]
                turned = {}
                for f, pose_ in data.items():
                    pos, rot = pose_[part]
                    r = Matrix.Rotation(math.radians(M.ROLL[s][f]), 3, V(0, -1, 0))
                    turned[f] = {part: (pos + rot @ (line - r @ line), rot @ r)}
                M.animate(ob, part, turned)
                continue
            M.animate(ob, part, data)
    for ob in colls["Dummy"].objects:  # the wind-up and the lunge belong to the player alone
        for f, hide in ((1, False), (83, True), (128, False)):
            ob.hide_render = ob.hide_viewport = hide
            ob.keyframe_insert("hide_render", frame=f)
            ob.keyframe_insert("hide_viewport", frame=f)


# The map -------------------------------------------------------------------------------------------------------------------
def city(coll, ink):
    """A stand-in for a map of the game: a pale square, coloured blocks with windows and ink edges, a blue sky."""
    def add(name, items, mats, thick=0.0):
        vs, fs = [], []
        for c, s in items:
            n = len(vs)
            vs += box_v(c, s)
            fs += [tuple(i + n for i in f) for f in BOX_F]
        return solid(name, coll, vs, fs, mats, thick=thick, smooth_=False)
    add("floor", [((0, -0.5, 0), (500, 1, 500))], [scenery("Floor", srgb(176, 178, 184), spot=True)])
    line = scenery("Line", srgb(128, 131, 142), spot=True)
    add("grid", [((i * 4, 0.01, 0), (0.07, 0.02, 120)) for i in range(-15, 16)] + [((0, 0.01, i * 4), (120, 0.02, 0.07)) for i in range(-15, 16)], [line])
    r = random.Random(5)
    cols = [srgb(206, 92, 66), srgb(232, 176, 72), srgb(84, 148, 178), srgb(196, 190, 176), srgb(118, 168, 120), srgb(150, 112, 170)]
    blocks, panes, kerbs = [[] for _ in cols], [], []
    for i in range(26):
        a = i / 26 * 2 * math.pi + r.uniform(-0.05, 0.05)
        d, h, w, dp = r.uniform(42, 60), r.uniform(10, 30), r.uniform(9, 14), r.uniform(9, 14)
        x, z = round(d * math.cos(a)), round(d * math.sin(a))
        blocks[i % len(cols)].append(((x, h / 2, z), (w, h, dp)))
        kerbs.append(((x, h + 0.3, z), (w + 0.8, 0.8, dp + 0.8)))
        for side in range(4):
            wide = w if side % 2 == 0 else dp
            n = int(wide // 2.6)
            for fl in range(int((h - 3) // 3.4)):
                for k in range(n):
                    o, y = (k - (n - 1) / 2) * 2.6, 3.2 + fl * 3.4
                    if side % 2 == 0:
                        panes.append(((x + o, y, z + (dp / 2) * (1 if side else -1)), (1.4, 1.9, 0.16)))
                    else:
                        panes.append(((x + (w / 2) * (1 if side == 1 else -1), y, z + o), (0.16, 1.9, 1.4)))
    for i, b in enumerate(blocks):
        add("block%d" % i, b, [scenery("Block%d" % i, cols[i]), ink], thick=0.16)
    add("panes", panes, [scenery("Pane", srgb(44, 62, 92), rough=0.3)])
    add("roofs", kerbs, [scenery("Roof", srgb(236, 232, 220)), ink], thick=0.12)


def sky(sc):
    world = sc.world or bpy.data.worlds.new("World")
    sc.world = world
    if "fx_done" in world:
        del world["fx_done"]
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    blue = afx._ramp(nt, sep.outputs[2], [(0.0, (*srgb(206, 232, 246), 1)), (0.12, (*srgb(150, 206, 240), 1)), (0.5, (*srgb(62, 140, 214), 1))], "LINEAR")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    mp = afx._vmul(nt, tc.outputs["Generated"], (1.0, 1.0, 3.2))
    nt.links.new(mp, nz.inputs["Vector"])
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 2.6, 3.0
    cloud = afx._ramp(nt, nz.outputs[0], [(0.0, (0, 0, 0, 1)), (0.57, (1, 1, 1, 1))])
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    nt.links.new(cloud.outputs["Color"], mx.inputs["Factor"])
    nt.links.new(blue.outputs["Color"], mx.inputs[6])
    mx.inputs[7].default_value = (*srgb(248, 250, 252), 1)
    dk = nt.nodes.new("ShaderNodeMix")
    dk.data_type = "RGBA"
    nt.links.new(scene_attr(nt, "sg_dark"), dk.inputs["Factor"])
    nt.links.new(mx.outputs[2], dk.inputs[6])
    nt.links.new(night(nt), dk.inputs[7])
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(dk.outputs[2], bg.inputs["Color"])
    amb = nt.nodes.new("ShaderNodeBackground")  # what lights the figures: the sky's blue-white, less of it in the dark
    amb.inputs["Color"].default_value = (*srgb(206, 214, 226), 1)
    nt.links.new(afx._math(nt, "SUBTRACT", 0.50, afx._math(nt, "MULTIPLY", scene_attr(nt, "sg_dark"), 0.34)), amb.inputs["Strength"])
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix["sg_cam"] = 1
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(amb.outputs[0], mix.inputs[1])
    nt.links.new(bg.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return bg


# Paths and places ------------------------------------------------------------------------------------------------------------
_POSE = {}


def pose(f):
    f = round(min(max(f, 1), END) * 8) / 8
    if f not in _POSE:
        _POSE[f] = M.player_pose(f)
    return _POSE[f]


def fist(s, f):
    return M.at(pose(f), M.SIDE[s] + "Hand", M.FIST_REST[s])


def head(f, up=0.0):
    return M.at(pose(f), "Head", M.CENTRE["Head"] + V(0, up, 0))


def dummy(part, f, off=V(0, 0, 0)):
    f = min(max(f, 1), END)
    a, b = int(math.floor(f)), min(END, int(math.floor(f)) + 1)
    return M.at(M.DUMMY[a], part, M.CENTRE[part] + off).lerp(M.at(M.DUMMY[b], part, M.CENTRE[part] + off), f - a)


def eye_of(f):
    return M.camera(min(max(int(f), 1), END))[0]


def on_screen(p, f):
    """A story point on the picture of frame f: x and y in half heights from the middle."""
    e, t, fov, roll = M.camera(int(f))
    q = (to_b(t) - to_b(e)).to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), math.radians(roll))
    d = q.inverted() @ (to_b(p) - to_b(e))
    k = math.tan(math.radians(fov) / 2)
    return d.x / -d.z / k, d.y / -d.z / k


def blow(f, hand):
    """Where a hook lands on the dummy's head and which way it drives (story)."""
    return dummy("Head", f).lerp(fist(hand, f), 0.45), V(-hand, 0, -0.15).normalized()


# Pieces built for this film --------------------------------------------------------------------------------------------------
def ribbon_object(col, name, pts, sides, widths, mat, seed):
    me = afx._strip(name, pts, sides, widths)
    return afx._obj(col, name, me, mat=mat, seed=seed)


def trail(col, path, f0, f1, width, mat, seed, face=None, tail=6, fade=8, steps=4, lag=0.0, alpha=1.0, tip=None, shift=V(0, 0, 0), start=0.12, glow=1.4, until=END):
    """A ribbon laid along path(frame) (story points) from f0 to f1: drawn as the fist passes, eaten from its tail `tail` frames later,
    torn to rags over the last `fade` frames. face: the eye it turns its flat side to; without it the ribbon stands upright."""
    n = max(8, int((f1 - f0) * steps))
    fs = [f0 + (f1 - f0) * i / n for i in range(n + 1)]
    pts = [to_b(path(f) + shift) for f in fs]
    for _ in range(2):  # take the corners out, keep the ends
        pts = [pts[0]] + [(a + b * 2 + c) / 4 for a, b, c in zip(pts, pts[1:], pts[2:])] + [pts[-1]]
    sides, prev = [], None
    for i, p in enumerate(pts):
        t = pts[min(i + 1, n)] - pts[max(i - 1, 0)]
        ref = (to_b(face) - p) if face is not None else None
        s = t.cross(ref) if ref is not None else Vector((0, 0, 1)) - t * (t.z / max(t.length_squared, 1e-9))
        s = s.normalized() if s.length > 1e-6 else (prev or Vector((0, 0, 1)))
        if prev is not None:
            if s.dot(prev) < 0:
                s.negate()
            s = (prev * 0.55 + s * 0.45).normalized()
        prev = s
        sides.append(s)
    run = [0.0]
    for p, q in zip(pts, pts[1:]):
        run.append(run[-1] + (q - p).length)
    run = [x / max(run[-1], 1e-6) for x in run]  # how far along, in distance: a fist that slows down at the blow still ends in a point
    ws = [width * (start + (1 - start) * x ** 0.8) * min(1.0, x / 0.10 + 0.05, 1.0 if tip is None else tip + (1 - x) / 0.30) for x in run]
    ob = ribbon_object(col, "Trail", pts, sides, ws, mat, seed)
    a, b = math.ceil(f0), math.ceil(f1)
    for f in range(a, b + 1):
        afx.key(ob, "afx_reveal", f, min(1.0, max(0.02, (f - lag - f0) / (f1 - f0)) + (0.08 if f >= f1 else 0)))
    last = b + tail + fade
    afx.keys(ob, "afx_erase", [(a, 0.0), (a + tail, 0.0), (last, 1.05)])
    afx.keys(ob, "afx_dissolve", [(a, 0.0), (b + 1, 0.0), (last, 0.95)])
    afx.keys(ob, "afx_glow", [(a, glow), (b + 2, 1.0)])
    afx.keys(ob, "afx_alpha", [(a, alpha)])
    afx.life(ob, a, min(last, until))
    afx.interp(ob, "LINEAR", ('["',))
    return ob


def swept(col, path, f0, f1, width, mat, seed, live=7, steps=4, face=None, alpha=1.0, back=0.8):
    """The air behind something that keeps moving (the weave): a ribbon along its whole path, of which only the last `live` frames show."""
    n = int((f1 - f0) * steps)
    pts = [to_b(path(f0 + (f1 - f0) * i / n)) for i in range(n + 1)]
    pts = [p + (p - to_b(face(f0 + (f1 - f0) * i / n))).normalized() * back for i, p in enumerate(pts)]  # behind the body, never over the face
    sides, prev = [], None
    for i, p in enumerate(pts):
        t = pts[min(i + 1, n)] - pts[max(i - 1, 0)]
        s = t.cross(to_b(face(f0 + (f1 - f0) * i / n)) - p)
        s = s.normalized() if s.length > 1e-6 else (prev or Vector((0, 0, 1)))
        if prev is not None and s.dot(prev) < 0:
            s.negate()
        prev = s if prev is None else (prev * 0.6 + s * 0.4).normalized()
        sides.append(prev)
    ob = ribbon_object(col, "Swept", pts, sides, [width * (0.75 + 0.25 * math.sin(i * 0.21 + seed)) for i in range(n + 1)], mat, seed)
    L = f1 - f0
    afx.keys(ob, "afx_reveal", [(f0, 0.0), (f1, 1.0)])
    afx.keys(ob, "afx_erase", [(f0, -live / L), (f1, 1.0 - live / L)])
    afx.keys(ob, "afx_alpha", [(f0, 0.0), (f0 + 4, alpha), (f1 - 1, alpha), (f1, alpha)])
    afx.life(ob, f0, f1)
    afx.interp(ob, "LINEAR", ('["',))
    return ob


def drawing(col, name, f, polys, mat, hold=1, seed=0, parent=None):
    """One hand-drawn frame: flat polygons [(points)] shown from f for `hold` frames."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new()
    for pts in polys:
        face = bm.faces.new([bm.verts.new(p) for p in pts])
        n = len(pts)
        for i, loop in enumerate(face.loops):
            loop[uv].uv = ((0.0, 0.5), (0.5, 0.0), (1.0, 0.5), (0.5, 1.0))[i] if n == 4 else (0.5, 0.5)
    me = bpy.data.meshes.new(afx.PREFIX + name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = afx._obj(col, name, me, seed=seed, parent=parent)
    afx.life(ob, f, f + hold - 1)
    return ob


def glint(col, at, f, size, out=0.8):
    """A thin four-point star of light on a glove, for one frame."""
    x, y, z = frame_axes(f)
    c, polys = to_b(at) + z * out, []
    for d, s, L in ((x, y, 1.5), (-x, y, 1.5), (y, x, 1.0), (-y, x, 1.0), ((x + y).normalized(), (x - y).normalized(), 0.3), ((x - y).normalized(), (x + y).normalized(), 0.3),
                    ((-x + y).normalized(), (x + y).normalized(), 0.3), ((-x - y).normalized(), (x - y).normalized(), 0.3)):
        w = size * 0.075
        polys.append([c - s * w, c + d * size * L * 0.16 - s * w * 0.55, c + d * size * L, c + d * size * L * 0.16 + s * w * 0.55, c + s * w])
    drawing(col, "Glint", f, polys, afx.mat_flat("GlintLight", "star", 5.0))


def flat(name, rgb, strength=1.0):
    return afx.mat_flat(name, (*srgb(*rgb), 1.0), strength)


def frame_axes(f):
    e, t, fov, roll = M.camera(min(max(int(f), 1), END))
    q = (to_b(t) - to_b(e)).to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), math.radians(roll))
    return q @ Vector((1, 0, 0)), q @ Vector((0, 1, 0)), q @ Vector((0, 0, 1))


def wedge(c, d, nrm, r0, r1, w0, w1):
    side = nrm.cross(d).normalized()
    m = r0 + (r1 - r0) * 0.35
    return [c + d * r0, c + d * m - side * (w0 + w1) / 2, c + d * r1, c + d * m + side * (w0 + w1) / 2]


def hit_lines(col, at, f, mats, frames=4, n=13, size=1.0, seed=0, lean=None):
    """The reference's blow (its frames 329-333 and 348-350): thin light lines out of the point of contact, dealt again every frame,
    longer and thinner each time. lean: a story direction in which they run longer."""
    r = random.Random(seed)
    for j in range(frames):
        x, y, z = frame_axes(f + j)
        c = to_b(at) + z * 0.45
        ln = None
        if lean is not None:
            lb = to_b(lean)
            ln = Vector((lb.dot(x), lb.dot(y)))
        for k, (m, share, wide) in enumerate(mats):
            polys = []
            for i in range(int(n * share)):
                a = r.uniform(0, 2 * math.pi)
                d2 = Vector((math.cos(a), math.sin(a)))
                far = 1.0 + (0.9 * max(0.0, ln.dot(d2)) if ln is not None else 0)
                r0 = size * (0.35 + 0.42 * j) * r.uniform(0.8, 1.5)
                r1 = r0 + size * r.uniform(0.9, 2.3) * far * (1.0 + 0.25 * j)
                w = size * wide * r.uniform(0.5, 1.4) * (1.0 - 0.2 * j)
                polys.append(wedge(c + z * 0.01 * k, x * d2.x + y * d2.y, z, r0, r1, w, w))
            drawing(col, "HitLines", f + j, polys, m, seed=seed + j)


def star(col, at, f, size, layers, seed=0, spikes=(11, 15), frames=1, grow=1.25, out=0.7):
    """A comic star of the contact: black, then red, then white, each a little smaller, dealt again every frame."""
    r = random.Random(seed)
    for j in range(frames):
        x, y, z = frame_axes(f + j)
        c, n, a0 = to_b(at) + z * out, r.randint(*spikes), r.uniform(0, 6.28)
        rad = []
        for i in range(n):
            rad += [r.uniform(0.34, 0.46), r.uniform(0.75, 1.2)]
        for k, (m, s) in enumerate(layers):
            polys = []
            for i in range(2 * n):
                p = [(a0 + math.pi * q / n, size * s * rad[q % (2 * n)] * grow ** j) for q in (i, i + 1)]
                polys.append([c + z * 0.02 * k] + [c + z * 0.02 * k + (x * math.cos(a) + y * math.sin(a)) * q for a, q in p])
            drawing(col, "Star", f + j, polys, m, seed=seed)


def specks(col, at, f, drive, mats, n=26, reach=2.6, life=12, size=0.055, seed=0, fall=0.0, spread=0.75):
    """Drops thrown by a blow: streaks for two frames, then they hang in the air, drift and go (the reference's frames 331-335)."""
    r = random.Random(seed)
    db, at = to_b(drive).normalized(), to_b(at)
    bits = []
    z0 = frame_axes(f)[2]
    for i in range(n):
        d = (db * r.uniform(0.0, 1.0) + Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0.15, 1))).normalized() * spread).normalized()
        d = (d - z0 * d.dot(z0) * 0.85).normalized()
        bits.append((d, reach * r.uniform(0.5, 1.25), size * r.uniform(0.45, 1.5), r.randrange(len(mats)), r.uniform(0.65, 1.0) * life))
    for j in range(life):
        x, y, z = frame_axes(f + j)
        polys = [[] for _ in mats]

        def where(d, R, t):
            return at + d * R * (1 - math.exp(-t / 1.7)) + Vector((0, 0, -fall * (t / FPS) ** 2 * 8 - 0.006 * t))
        for d, R, s, k, L in bits:
            if j >= L:
                continue
            p, q = where(d, R, j + 0.6), where(d, R, j - 0.1)
            run = p - q
            run2 = x * run.dot(x) + y * run.dot(y)
            ax = run2.normalized() if run2.length > 1e-4 else y
            long_ = max(s, run2.length * 0.5)
            w = s * min(1.0, (L - j) / 4)
            sd = z.cross(ax)
            polys[k].append([p + ax * long_, p + sd * w * 0.6, p - ax * long_, p - sd * w * 0.6])
        for k, m in enumerate(mats):
            if polys[k]:
                drawing(col, "Specks", f + j, polys[k], m, seed=seed)


def hatch(col, where, f0, f1, mats, n=34, near=1.3, far=4.2, seed=0, step=2, strength=1.0):
    """Quick strokes on the ground round moving feet (the reference's mat, frames 72-169), drawn again every two frames."""
    r = random.Random(seed)
    up = Vector((0, 0, 1))
    for f in range(f0, f1, step):
        c = to_b(where(f))
        c.z = 0.05
        for k, m in enumerate(mats):
            polys = []
            for i in range(int(n * strength)):
                a, r0 = r.uniform(0, 2 * math.pi), r.uniform(near, far)
                w = r.uniform(0.012, 0.034)
                polys.append(wedge(c + up * 0.004 * k, Vector((math.cos(a), math.sin(a), 0)), up, r0, r0 + r.uniform(0.4, 1.7), w, w))
            drawing(col, "Hatch", f, polys, m, hold=min(step, f1 - f), seed=seed)


def over_face(pts, frames, margin=0.95):
    """How many points of a ribbon lie between the lens and the player's head at any of these frames."""
    bad = 0
    for f in frames:
        e, hd = to_b(eye_of(f)), to_b(head(f))
        ax = (hd - e).normalized()
        dist = (hd - e).length
        for p in pts:
            t = (p - e).dot(ax)
            if 0.1 < t < dist + 0.4 and ((p - e) - ax * t).length < margin * t / dist:
                bad += 1
    return bad


def spiral_pts(cb, seed, r0, r1, turns, a0, tilt, rise, squash, n=56):
    q = Quaternion((1, 0, 0), math.radians(tilt[0])) @ Quaternion((0, 1, 0), math.radians(tilt[1]))
    pts = []
    for i in range(n + 1):
        u = i / n
        a, rad = a0 + turns * 2 * math.pi * u ** 0.85, r1 + (r0 - r1) * (1 - u) ** 1.25
        wob = 0.10 * rad * math.sin(5 * u * math.pi + seed)
        pts.append(cb + q @ Vector((rad * math.cos(a), rad * squash * math.sin(a), rise * (1 - u) + wob)))
    return pts


def wound(col, r, centre, f0, draw, hold, mat, seed, r0, width, turns, tilt, rise, end, r1=0.15):
    """A spiral() with random turns and tilt, dealt again until it keeps off the player's face."""
    frames = range(f0, min(end, f0 + draw + hold) + 1, 3)
    best = None
    for _ in range(80):
        k = dict(r0=r0 * r.uniform(0.9, 1.1), r1=r1, turns=r.uniform(*turns), a0=r.uniform(0, 6.28), tilt=(r.uniform(-tilt, tilt), r.uniform(-tilt, tilt)),
                 rise=r.uniform(*rise), squash=r.uniform(0.6, 1.0))
        bad = over_face(spiral_pts(to_b(centre), seed, **k), frames, 0.75 + width * 0.5)
        if best is None or bad < best[0]:
            best = (bad, k)
        if bad == 0:
            break
    if best[0] > 0:
        print("  spiral", seed, "still crosses the face at", best[0], "points")
    return spiral(col, centre, f0, draw, hold, mat, seed, width=width, end=end, **best[1])


def spiral(col, centre, f0, draw, hold, mat, seed, r0=5.0, r1=0.3, turns=1.3, a0=0.0, tilt=(0, 0), width=0.5, rise=0.0, alpha=1.0, squash=1.0, end=None):
    """Air wound into a point: a ribbon along a closing spiral round `centre` (story), drawn from the outside in during `draw` frames and
    eaten behind itself `hold` frames later."""
    n = 56
    pts, sides, ws = spiral_pts(to_b(centre), seed, r0, r1, turns, a0, tilt, rise, squash, n), [], []
    for i in range(n + 1):
        u = i / n
        t = (pts[min(i + 1, n)] - pts[max(i - 1, 0)]).normalized()
        e = to_b(eye_of(f0 + draw // 2)) - pts[i]
        s = t.cross(e)
        s = s.normalized() if s.length > 1e-5 else Vector((0, 0, 1))
        if sides and s.dot(sides[-1]) < 0:
            s.negate()
        sides.append(s if not sides else (sides[-1] * 0.7 + s * 0.3).normalized())
        ws.append(width * math.sin(math.pi * min(1, u * 1.05)) ** 0.75 * (1.0 - 0.45 * u))
    ob = ribbon_object(col, "Spiral", pts, sides, ws, mat, seed)
    fe = f0 + draw + hold
    if end is not None:
        fe = min(fe, end)
    afx.keys(ob, "afx_reveal", [(f0, 0.0), (f0 + draw, 1.05)])
    afx.keys(ob, "afx_erase", [(f0, 0.0), (f0 + hold, 0.0), (fe, 1.05)])
    afx.keys(ob, "afx_alpha", [(f0, alpha)])
    afx.life(ob, f0, fe)
    afx.interp(ob, "LINEAR", ('["',))
    return ob


def lens_root(col, cam, f, depth=None):
    """A root for things drawn on the lens at frame f: children are laid out in half heights of the picture."""
    root, h, w = afx._card_root(col, cam, M.camera(f)[2], depth)
    return root, h


def lens_lines(col, cam, f0, f1, centre, mats, n=34, inner=(0.75, 1.1), outer=2.4, width=0.014, seed=0, face=False):
    """Lines drawn on the lens towards `centre(frame)` (half heights), dealt again every frame: the rush of a lunge or a launch."""
    r = random.Random(seed)
    for f in range(f0, f1 + 1):
        root, h = lens_root(col, cam, f)
        cx, cy = centre(f)
        c, z = Vector((cx * h, cy * h, 0)), Vector((0, 0, 1))
        hx, hy = on_screen(head(f), f)
        big = 0.95 / max(0.3, (eye_of(f) - head(f)).length * math.tan(math.radians(M.camera(f)[2]) / 2))  # the head's radius on the picture
        a_head, gap = math.atan2(hy - cy, hx - cx), math.atan2(big, math.hypot(hx - cx, hy - cy))
        for k, (m, share) in enumerate(mats):
            polys = []
            for i in range(int(n * share)):
                a = r.uniform(0, 2 * math.pi)
                if face and abs((a - a_head + math.pi) % (2 * math.pi) - math.pi) < gap:
                    continue
                r0 = r.uniform(*inner) * h
                polys.append(wedge(c + z * 0.0004 * k, Vector((math.cos(a), math.sin(a), 0)), z, r0, r0 + r.uniform(0.5, 1.0) * outer * h, 0, r.uniform(0.4, 1.6) * width * h * 2))
            drawing(col, "LensLines", f, polys, m, seed=seed, parent=root)


def puffs(col, cam, at, f, size, n, life, spread, rise, seed):
    afx.smoke(col, cam, to_b(at), T(f), size=size, n=n, life_s=life, spread=spread, rise=rise, seed=seed)


def dust(col, cam, at, f, size, n, life, seed):
    """Dust squeezed out from under a fall: puffs that shoot outwards in three frames, slow down and tear."""
    r = random.Random(seed)
    for k in range(n):
        a = 2 * math.pi * k / n + r.uniform(-0.2, 0.2)
        d = Vector((math.cos(a), math.sin(a), 0))
        ob = afx._obj(col, "Dust", afx.puff_mesh(k % 5), to_b(at), mat=afx.mat_smoke(), seed=seed + k)
        afx.billboard(ob, cam)
        L, far, s = int(life * r.uniform(0.75, 1.1)), size * r.uniform(0.7, 1.35), size * r.uniform(0.2, 0.36)
        for j in range(L + 1):
            t = 1 - math.exp(-j / 2.6)
            afx.key_tf(ob, f + j, loc=to_b(at) + d * far * t + Vector((0, 0, s * 0.7 + 0.045 * j)), scale=s * (0.5 + 0.7 * t))
        afx.keys(ob, "afx_dissolve", [(f, 0.0), (f + L // 3, 0.05), (f + L, 1.0)])
        afx.life(ob, f, f + L)
        afx.interp(ob, "LINEAR")


def ring(col, at, f, size, width, mat, seed, axis=V(0, 1, 0), life=9, grow=2.4, alpha=0.9):
    """A thin ring of pushed air round an axis (story), opening fast and tearing."""
    ob = afx._obj(col, "AirRing", afx.ring_mesh(width), to_b(at), mat=mat, seed=seed)
    q = afx._quat_z_to(to_b(axis)) @ Quaternion((0, 0, 1), seed * 1.7)
    for j in range(life + 1):
        s = size * (0.3 + 0.7 * afx.ease_out(j / life, grow))
        afx.key_tf(ob, f + j, rot=q, scale=(s, s, s))
    afx.keys(ob, "afx_dissolve", [(f, 0.0), (f + life // 3, 0.05), (f + life, 0.97)])
    afx.keys(ob, "afx_alpha", [(f, alpha)])
    afx.keys(ob, "afx_glow", [(f, 1.6), (f + 3, 1.0)])
    afx.life(ob, f, f + life - 1)
    afx.interp(ob, "LINEAR")
    return ob


def flight(f):
    """The middle of the dummy's body on its way up and down, smooth between frames; before the launch it comes up from the ground."""
    if f < LAUNCH:
        return V(0, lerp(0.1, 2.0, smooth(LAUNCH - 2.5, LAUNCH, f)), lerp(0.6, 0.0, smooth(LAUNCH - 2.5, LAUNCH, f)))
    return M.dummy_world(min(f, LANDING)) @ V(0, 2, 0)


def helix(col, f0, f1, radius, turns, a0, width, mat, seed, tail=10, alpha=1.0, lead=0.0):
    """A ribbon that climbs round the dummy's flight, keeping up with the dummy."""
    n = 160
    pts, sides, ws = [], [], []
    g0 = LAUNCH - 2.5
    for i in range(n + 1):
        u = i / n
        c = flight(g0 + (f1 + lead - g0) * u)
        a = a0 + turns * 2 * math.pi * u
        rad = radius * (0.45 + 0.75 * math.sin(math.pi * min(1, u * 1.05 + 0.12))) * (1 - 0.45 * u)
        pts.append(to_b(c + V(math.cos(a) * rad, 0, math.sin(a) * rad)))
        ws.append(width * math.sin(math.pi * (0.06 + 0.9 * u)) ** 0.7 * (1 - 0.35 * u))
    for i in range(n + 1):
        t = (pts[min(i + 1, n)] - pts[max(i - 1, 0)]).normalized()
        s = Vector((0, 0, 1)) - t * t.z
        sides.append((s.normalized() if s.length > 0.05 else Vector((0, 0, 1))))
    ob = ribbon_object(col, "Helix", pts, sides, ws, mat, seed)
    last = f1 + tail + 4
    for f in range(f0, f1 + 1):
        afx.key(ob, "afx_reveal", f, (f + 1 - f0) / (f1 - f0))
    afx.keys(ob, "afx_erase", [(f0, 0.0), (f0 + tail, 0.0), (last, 1.05)])
    afx.keys(ob, "afx_dissolve", [(f0, 0.0), (f0 + tail, 0.0), (last, 0.9)])
    afx.keys(ob, "afx_glow", [(f0, 1.8), (f0 + 5, 1.0)])
    afx.keys(ob, "afx_alpha", [(f0, alpha)])
    afx.life(ob, f0, last)
    afx.interp(ob, "LINEAR", ('["',))


def cracks(col, at, f, size, mat, seed, n=9, until=END):
    """Ink cracks in the ground, there for good."""
    r = random.Random(seed)
    up, c, polys = Vector((0, 0, 1)), to_b(at), []
    c.z = 0.06
    for i in range(n):
        a, p, w = 2 * math.pi * i / n + r.uniform(-0.25, 0.25), c.copy(), size * 0.06
        for k in range(r.randint(3, 5)):
            a += r.uniform(-0.5, 0.5)
            q = p + Vector((math.cos(a), math.sin(a), 0)) * size * r.uniform(0.16, 0.34)
            sd = up.cross((q - p).normalized())
            w2 = w * 0.62
            polys.append([p - sd * w / 2, q - sd * w2 / 2, q + sd * w2 / 2, p + sd * w / 2])
            p, w = q, w2
    ob = drawing(col, "Cracks", f, polys, mat, hold=until - f + 1, seed=seed)
    for j in range(4):
        s = (0.45, 0.8, 0.95, 1.0)[j]
        afx.key_tf(ob, f + j, loc=c * (1 - s), scale=s)
    return ob


# The film's effects, shot by shot ---------------------------------------------------------------------------------------------
def effects(sc, cam, col):
    air = air_mat("Air", 0.50, (206, 203, 189), (172, 168, 154))
    air_thin = air_mat("AirThin", 0.34, (226, 224, 212), (198, 195, 182))
    day = air_mat("AirDay", 0.62, (246, 246, 242), (212, 212, 206))
    strand = air_mat("Strand", 0.85, (240, 237, 222), (214, 210, 196))
    if not DARK:  # against the coloured map grey air is lost: nearly white and thicker
        air = air_mat("AirMap", 0.80, (252, 252, 250), (224, 225, 226))
        air_thin = air_mat("AirThinMap", 0.52, (252, 252, 250), (228, 229, 230))
        strand = air_mat("StrandMap", 1.0, (255, 255, 253), (240, 240, 240))
    red, inkr = afx.mat_energy(), afx.mat_ink()
    white, pale, dark = flat("HitWhite", (255, 250, 240), 2.8), flat("Pale", (236, 232, 216), 1.0), flat("InkFlat", (12, 8, 10), 1.0)
    redf, deep = flat("RedFlat", (232, 26, 38), 1.1), flat("DeepRed", (140, 6, 22), 1.0)
    hat_l, hat_d = flat("HatchLight", (232, 230, 220), 0.9), flat("HatchDark", (64, 62, 60), 1.0)
    lines = [(white, 1.0, 0.030), (redf, 0.45, 0.022)]
    star_layers = [(dark, 1.16), (redf, 1.0), (white, 0.62)]

    # A: the opening hook -------------------------------------------------------------------------
    c, h = CONTACTS[0]
    at, drive = blow(c, h)
    trail(col, lambda f: fist(h, f), 1, c + 4, 0.85, red, 11, face=eye_of(c), tail=3, fade=5)
    star(col, at, c, 0.95, star_layers, seed=2)
    hit_lines(col, at, c, lines, frames=4, size=0.62, seed=3, lean=drive)
    specks(col, at, c, drive, [pale, white], n=24, reach=1.7, life=13, size=0.034, seed=4)

    # B and C: the weave, in grey air ----------------------------------------------------------------
    feet = lambda f: V(pose(f)["LowerTorso"][0].x, 0, pose(f)["LowerTorso"][0].z)
    for (a, b, wd, al, live) in ((15, 52, 0.8, 0.55, 6), (53, 82, 1.0, 1.0, 7)):
        face = eye_of
        swept(col, lambda f: head(f, 0.45), a, b, 0.5 * wd, day, 21, live=live, face=face, alpha=al)
        swept(col, lambda f: head(f, -0.25), a, b, 0.85 * wd, air_thin, 22, live=live + 1, face=face, alpha=al)
        for s in (1, -1):
            swept(col, lambda f, s=s: fist(s, f), a, b, 0.42 * wd, day, 23 + s, live=live - 1, face=face, alpha=al)
            swept(col, lambda f, s=s: M.at(pose(f), "UpperTorso", M.PIVOT[M.SIDE[s] + "UpperArm"] + V(0, 0.35, 0)), a, b, 0.06, strand, 26 + s, live=live + 2, face=face, alpha=al)
    hatch(col, feet, 22, 53, [hat_d, hat_l], n=20, near=1.2, far=3.4, seed=5, strength=0.8)
    hatch(col, feet, 53, 83, [hat_d, hat_l], n=34, near=1.1, far=4.2, seed=6)

    # D: the wind-up held in the dark, the air is drawn into the cocked glove ----------------------------
    r = random.Random(40)
    cocked = fist(-1, 112)
    plan = [(84, 5.2, 0.55), (87, 4.4, 0.42), (90, 6.0, 0.70), (93, 4.8, 0.50), (95, 5.6, 0.62), (97, 4.2, 0.40), (99, 6.2, 0.75), (101, 5.0, 0.55), (103, 4.4, 0.45), (104, 5.8, 0.66),
            (106, 5.2, 0.60), (107, 4.0, 0.45)]
    for i, (f, rad, wd) in enumerate(plan):
        wound(col, r, cocked, f, 11 if f < 100 else 9, 9 if f < 100 else 6, air, 41 + i, rad, wd, (0.75, 1.25), 34, (-1.0, 1.2), 118)
    for i in range(16):
        wound(col, r, cocked, 86 + int(i * 1.5), 8, 6, strand, 61 + i, r.uniform(3.2, 6.8), r.uniform(0.05, 0.11), (0.7, 1.5), 38, (-1.4, 1.4), 118)
    hatch(col, lambda f: V(0, 0, 3.2), 86, 118, [hat_l], n=16, near=1.6, far=4.0, seed=7, step=3, strength=0.8)
    for f, size in ((112, 0.5), (113, 1.0), (114, 1.9), (115, 0.9)):  # the last signal before he goes: a glint on the glove
        glint(col, fist(-1, f) + V(0.1, 0.25, 0), f, size)

    # E: the lunge, the glove fills the picture ---------------------------------------------------------
    trail(col, lambda f: fist(-1, f), 116, 127, 0.95, air, 81, face=eye_of(121), tail=8, fade=4, start=0.3, until=125)
    trail(col, lambda f: fist(-1, f), 117, 127, 0.45, red, 82, face=eye_of(121), tail=6, fade=4, start=0.2, shift=V(0, 0.1, 0.1), until=125)
    for i in range(6):
        o = V(r.uniform(-0.6, 0.6), r.uniform(-0.6, 0.6), r.uniform(-0.2, 0.5))
        trail(col, lambda f, o=o: fist(-1, f) + o * 1.3, 116 + i % 3, 127, 0.06, strand, 83 + i, face=eye_of(121), tail=6, fade=4, start=0.3, until=125)
    lens_lines(col, cam, 118, 125, lambda f: on_screen(fist(-1, f), f), [(pale, 1.0), (dark, 0.5)], n=26, inner=(0.8, 1.25), width=0.006, seed=8, face=True)
    glove_card(col, cam, 126, 2)

    # F: the hooks ----------------------------------------------------------------------------------------
    for i, (c, h) in enumerate(CONTACTS[1:]):
        hook(col, cam, c, h, 100 + 20 * i, red, inkr, air_thin, strand, lines, star_layers, [pale, white], feet)
    hatch(col, lambda f: V(0, 0, 1.6), 128, 176, [hat_l], n=14, near=1.8, far=4.4, seed=9, step=3)

    # G: the lowest point, quiet: what is left in the air is drawn into the loaded glove, then nothing
    low = fist(1, 182)
    for i in range(8):
        wound(col, r, low, 176 + i % 3, 5, 3, air if i % 2 else strand, 201 + i, r.uniform(2.0, 3.4), 0.36 if i % 2 else 0.08, (0.5, 1.0), 50, (-0.6, 1.0), 183)

    for f, size in ((181, 0.5), (182, 1.5), (183, 0.7)):
        glint(col, fist(1, f) + V(0, 0.2, 0), f, size)

    uppercut(sc, cam, col, air, air_thin, strand, red, inkr, white, pale, dark, redf, deep, lines, star_layers, hat_l, hat_d)


CUT_F = 128  # shot F begins


def hook(col, cam, c, h, seed, red, inkr, thin, strand, lines, star_layers, drops, feet):
    """One hook: the glove's red band over a wider one of air, the star and lines of the contact, drops that hang, wind passing behind."""
    r = random.Random(seed)
    at, drive = blow(c, h)
    eye = eye_of(c)
    cut = CUT_F
    p = lambda f: fist(h, max(f, cut))  # nothing before the cut: there the fist is still where the last shot left it
    a, b = max(c - 3.6, cut + 0.1), c + 0.3
    trail(col, p, max(cut, a - 0.5), b, 1.8, thin, seed + 1, face=eye, tail=4, fade=1, start=0.05, tip=0.0, alpha=0.9, until=175)
    trail(col, p, a, b, 1.15, red, seed + 2, face=eye, tail=3, fade=0, start=0.08, tip=0.0, glow=1.25, until=c + 1)  # gone with the blow: what would linger on the head reads as a wound
    for k in range(3):
        o = V(r.uniform(-0.2, 0.2), (0.42, -0.60, 0.26)[k], r.uniform(-0.2, 0.2))
        trail(col, p, max(cut, a - r.uniform(0, 1)), c - 0.6, (0.08, 0.06, 0.05)[k], strand if k < 2 else red, seed + 3 + k, face=eye, tail=3, fade=1, shift=o, start=0.4, tip=0.0, until=175)
    # the follow-through, over the far hip: only air, the wide grey bar of the reference's frames 331-333 and 348-352
    trail(col, p, c + (1.5 if h > 0 else 0.6), c + 4.4, 0.95, thin, seed + 7, face=eye, tail=2, fade=2, start=0.3, tip=0.0, alpha=0.85, until=175)  # a right hook passes before the dummy's head: not over it
    trail(col, lambda f: p(f) + V(0, 0.4, 0), c + (1.5 if h > 0 else 0.6), c + 4.2, 0.08, strand, seed + 8, face=eye, tail=3, fade=3, start=0.5, tip=0.0, until=175)
    star(col, at, c, 1.3, star_layers, seed=seed, out=0.8 if h > 0 else 1.75)  # a left hook lands on the far side: its star is drawn over the head
    hit_lines(col, at, c, lines, frames=3, n=15, size=1.0, seed=seed + 1, lean=drive)
    specks(col, at, c, drive, drops, n=34, reach=2.9, life=15, size=0.05, seed=seed + 2)
    for k in range(6):  # wind behind them, thrown the way of the blow: long thin arcs
        e = to_b(eye)
        x, y, z = frame_axes(c)
        ob = afx._obj(col, "Wind", afx.crescent_mesh(int(r.uniform(7, 12)) * 10, 0.02), to_b(V(-5 - 1.5 * k, 3.0, 1.0)), mat=strand if k % 2 else thin, seed=seed + 10 + k)
        q = Matrix((x, y, z)).transposed().to_quaternion()
        rad, a0 = r.uniform(4.5, 9.5), r.uniform(0.1, 2.2)
        for j in range(0, 9):
            ob_q = q @ Quaternion((0, 0, 1), a0 - h * 0.16 * j) @ Quaternion((1, 0, 0), 0.0 if h > 0 else math.pi)
            afx.key_tf(ob, c - 1 + j, rot=ob_q, scale=(rad, rad * 0.62, rad))
        afx.keys(ob, "afx_reveal", [(c - 1, 0.1), (c + 2, 1.0)])
        afx.keys(ob, "afx_erase", [(c - 1, 0.0), (c + 2, 0.05), (c + 7, 1.0)])
        afx.keys(ob, "afx_alpha", [(c - 1, 0.5)])
        afx.life(ob, c - 1, c + 7)
        afx.interp(ob, "LINEAR", ('["',))


def glove_card(col, cam, f, n):
    """The cut through the glove (the reference's frames 323-324): the whole picture is its smeared red leather with cream highlights."""
    m, nt, out = afx._new_mat("GloveSmear")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(-58))
    mp.inputs["Scale"].default_value = (0.6, 2.6, 1.0)
    sd = afx._attr(nt, "afx_seed")
    big = afx._noise(nt, mp.outputs[0], 1.15, 1.2, sd)
    hair = afx._noise(nt, afx._vmul(nt, mp.outputs[0], (1.0, 16.0, 1.0)), 1.0, 2.0, afx._math(nt, "ADD", sd, 9.0))
    v = afx._math(nt, "ADD", big, afx._math(nt, "MULTIPLY", afx._math(nt, "SUBTRACT", hair, 0.5), 0.16))
    ramp = afx._ramp(nt, v, [(0.0, (*srgb(58, 2, 12), 1)), (0.28, (*srgb(112, 4, 20), 1)), (0.46, (*srgb(170, 12, 28), 1)), (0.70, (*srgb(210, 44, 46), 1)),
                             (0.755, (*srgb(238, 212, 190), 1)), (1.0, (*srgb(250, 238, 218), 1))], "LINEAR")
    afx._finish(m, nt, out, ramp.outputs["Color"], 1.0, 1.0)
    m["fx_done"] = cfx.LOOK_VERSION
    root, h = lens_root(col, cam, f)
    for j in range(n):
        q = drawing(col, "GloveCard", f + j, [[Vector((a * 2.4 * h, b * 1.5 * h, 0)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], m, seed=0, parent=root)
        q["afx_seed"] = 3.0 + 0.55 * j
        uv = q.data.uv_layers[0]
        for loop, c in zip(uv.data, ((0, 0), (1.6, 0), (1.6, 1), (0, 1))):
            loop.uv = (c[0] - 0.12 * j, c[1] - 0.07 * j)


def uppercut(sc, cam, col, air, thin, strand, red, inkr, white, pale, dark, redf, deep, lines, star_layers, hat_l, hat_d):
    """G to H: the only blow with cards, then the whole battlegrounds kit in the gloves' red, following the dummy up."""
    r = random.Random(300)
    up = V(0, 1, 0)
    chin = dummy("Head", UPPER, V(0, -0.45, 0)).lerp(fist(1, UPPER), 0.5)
    foot = V(0, 0.0, 0.9)
    eye = eye_of(LAUNCH + 2)
    # the fist comes up out of the ground
    trail(col, lambda f: fist(1, f), 185.5, 199, 1.15, inkr, 301, face=eye_of(189), tail=9, fade=7, shift=V(0, -0.1, 0.12), alpha=0.9)
    trail(col, lambda f: fist(1, f), 185.5, 199, 0.95, red, 302, face=eye_of(189), tail=9, fade=7, glow=1.4)
    for k in range(7):
        o = V(r.uniform(-0.5, 0.5), r.uniform(-0.3, 0.3), r.uniform(-0.6, 0.6))
        trail(col, lambda f, o=o: fist(1, f) + o, 185.5 + r.uniform(0, 1.5), 198, r.uniform(0.05, 0.1), strand if k % 2 else red, 303 + k, face=eye_of(189), tail=8, fade=6, start=0.4)
    puffs(col, cam, V(0.4, 0, 2.6), 186, 0.9, 4, 0.7, 1.0, 0.3, 311)
    ring(col, V(0.2, 0.15, 2.4), 186, 2.6, 0.06, strand, 312, life=8)
    # contact
    star(col, chin, UPPER, 1.7, star_layers, seed=313)
    hit_lines(col, chin, UPPER, lines, frames=1, n=22, size=1.5, seed=314, lean=up)
    impact(sc, col, chin, UPPER + 1, white, dark, redf, deep, pale)

    # the launch, in colour and on the map. The picture's lower edge cuts the player at the waist, so what matters stands upright
    F = LAUNCH
    b = to_b
    trail(col, flight, F - 2.5, F + 17, 2.5, red, 320, face=eye_of(F + 5), tail=6, fade=9, start=0.55, glow=1.5, steps=6)
    trail(col, flight, F - 2.5, F + 17, 3.7, thin, 319, face=eye_of(F + 5), tail=8, fade=10, start=0.6, steps=6)
    afx.swirl(col, b(foot + V(0, 0.35, 0)), T(F), size=3.3, n=12, life_s=0.8, width=1.15, tilt=16, seed=321)
    afx.swirl(col, b(foot + V(0, 0.45, 0)), T(F) + 0.1, size=3.8, n=4, life_s=0.75, width=1.3, tilt=20, seed=323, mat=inkr)
    for k, (y, s, t) in enumerate(((2.2, 2.2, 0.0), (4.6, 2.0, 0.05), (7.4, 1.8, 0.14))):
        afx.swirl(col, b(V(0, y, 0.2 - 0.35 * k)), T(F) + t, size=s, n=6, life_s=0.55, width=1.5, tilt=20, lift=0.5, seed=324 + k)
        afx.swirl(col, b(V(0, y + 0.4, 0.2 - 0.35 * k)), T(F) + t, size=s * 1.1, n=1, life_s=0.5, width=1.4, tilt=20, lift=0.5, seed=328 + k, mat=afx.mat_accent())
    afx.shards(col, b(V(-0.8, 0, -0.9)), T(F), size=0.62, n=26, life_s=1.0, cone=40, speed=1.25, seed=331)  # beyond the player, never across his face
    afx.dome(col, b(foot + V(0, 0.4, 0)), T(F), size=3.6, dur=0.07, seed=333)
    a_eye = math.atan2(b(eye).y - b(foot).y, b(eye).x - b(foot).x)
    for k, d in enumerate((180, 168, 192)):  # away from the lens only: from the side its crest is a lump
        afx.wave(col, b(foot), T(F) + 0.04 * k + 0.02, size=3.4 - 0.2 * k, direction=a_eye + math.radians(d), life_s=0.6, height=1.15, seed=334 + k)
    puffs(col, cam, foot, F + 1, 2.2, 9, 1.0, 1.7, 0.5, 340)
    afx.dots(col, cam, b(V(-0.8, 2.0, -0.9)), T(F) + 0.1, size=0.85, n=30, life_s=1.0, stars=0.45, seed=341)
    cracks(col, foot, UPPER + 1, 3.4, dark, 342)
    # what follows the dummy up: ribbons round its path, rings of air it goes through
    helix(col, F, F + 18, 2.0, 2.4, 0.4, 0.75, red, 351)
    helix(col, F, F + 18, 2.1, 2.4, 0.4 + math.pi, 0.55, red, 352)
    helix(col, F, F + 18, 2.3, 2.1, 1.9, 0.5, inkr, 353)
    helix(col, F + 1, F + 18, 1.7, 2.8, 4.2, 0.26, afx.mat_accent(), 354)
    helix(col, F, F + 18, 2.7, 1.7, 2.8, 0.08, strand, 355, tail=13)
    helix(col, F, F + 18, 2.8, 1.5, 5.4, 0.07, strand, 356, tail=13)
    for k, (f, s) in enumerate(((F + 2, 3.2), (F + 4, 3.4), (F + 7, 3.0), (F + 11, 2.4))):
        ring(col, flight(f) - V(0, 0.8, 0), f, s, 0.085, strand if k % 2 else red, 361 + k, axis=flight(f + 0.5) - flight(f - 0.5), life=9)
    lens_lines(col, cam, F, F + 4, lambda f: on_screen(flight(f), f), [(white, 0.5), (redf, 0.6), (dark, 0.7)], n=24, inner=(1.0, 1.5), width=0.008, seed=372)

    # the landing: weight, not power, so dust and grey air and nothing red
    L = LANDING
    fall = dummy("LowerTorso", L)
    g = V(fall.x, 0, fall.z)
    trail(col, flight, L - 12, L - 0.5, 1.3, thin, 381, face=eye_of(L - 5), tail=4, fade=-1, start=0.2, tip=0.15)
    for k in range(4):
        o = V(r.uniform(-0.9, 0.9), r.uniform(-0.5, 0.5), r.uniform(-0.9, 0.9))
        trail(col, lambda f, o=o: flight(f) + o, L - 11, L, 0.07, strand, 382 + k, face=eye_of(L - 5), tail=3, fade=2, start=0.2)
    dust(col, cam, g, L, 3.1, 20, 15, 391)
    ring(col, g + V(0, 0.2, 0), L, 5.2, 0.07, strand, 392, life=12)
    ring(col, g + V(0, 0.35, 0), L + 1, 3.6, 0.05, strand, 393, life=10)
    afx.shards(col, b(g), T(L), size=0.40, n=6, life_s=0.45, cone=70, speed=1.0, seed=394)
    afx.dots(col, cam, b(g), T(L), size=0.6, n=6, life_s=0.4, stars=0.0, seed=395)
    cracks(col, g, L, 3.8, dark, 396, n=9)
    hit_lines(col, g + V(0, 0.4, 0), L, [(pale, 1.0, 0.03), (dark, 0.5, 0.02)], frames=3, n=16, size=1.4, seed=397, lean=up)


def impact(sc, col, chin, f, white, dark, redf, deep, pale):
    """Four cards of the same picture, burnt through, inside the hit-stop: black figures on white, again, white on black, black on red."""
    r = random.Random(400)
    S = dict(fx_sil=1)
    cfx.impact_series(sc, T(f), [(2, S), (1, dict(fx_sil=1, fx_inv=1)), (1, dict(fx_sil=1, fx_sepia=1))])
    paper = {k: card_mat(k, c) for k, c in (("White", (255, 253, 248)), ("Ink", (8, 5, 7)), ("Red", (222, 18, 32)), ("Deep", (126, 4, 18)), ("Cream", (255, 236, 214)))}
    looks = [([("Ink", 34, 0.15, 0.055), ("Red", 12, 0.12, 0.05)], 1.0), ([("Ink", 28, 0.5, 0.05), ("Red", 16, 0.3, 0.07)], 1.25),
             ([("White", 26, 0.25, 0.05), ("Red", 16, 0.2, 0.08)], 1.0), ([("Ink", 20, 0.6, 0.06), ("Cream", 22, 0.25, 0.045), ("Deep", 18, 0.1, 0.10)], 1.1)]
    for j, (sets, reach) in enumerate(looks):
        x, y, z = frame_axes(f + j)
        e = to_b(eye_of(f + j))
        away = (to_b(chin) - e).normalized()
        c = to_b(chin) + away * 7.0  # behind both figures, so that the rays come out from behind them
        k = ((c - e).length / (to_b(chin) - e).length)
        for n, (name, cnt, r0, w) in enumerate(sets):
            polys = []
            for i in range(cnt):
                a = r.uniform(0, 2 * math.pi)
                tall = 1.0 + 0.8 * abs(math.sin(a)) ** 3  # the blow goes up: its rays are longest up and down
                rr = k * (0.9 + r0 * r.uniform(0.3, 3.0)) * reach
                polys.append(ray(c - away * 0.02 * n, x * math.cos(a) + y * math.sin(a), z, rr, rr + k * 9.0 * tall, k * w * r.uniform(0.4, 2.2) * 7))
            drawing(col, "CardRays", f + j, polys, paper[name], seed=j)
        if j in (0, 2):  # the contact itself, in front of the figures
            star(col, chin, f + j, 2.0, [(paper["Red"], 1.14), (paper["White" if j == 0 else "Ink"], 0.98)], seed=410 + j, spikes=(9, 12))
        if j in (1, 3):  # bands of print dots
            polys = []
            for row in range(7):
                for q in range(22):
                    s = k * 0.20 * (1 - row / 8) * (1.0 if j == 1 else 1.2)
                    for side in (1, -1):
                        p = c + away * 0.05 + x * k * (q - 10.5 + 0.5 * (row % 2)) * 0.62 + y * side * k * (4.3 - row * 0.5)
                        polys.append([p + x * s * math.cos(t) + y * s * math.sin(t) for t in [2 * math.pi * i / 10 for i in range(10)]])
            drawing(col, "CardDots", f + j, polys, paper["Red" if j == 1 else "Ink"], seed=j)


def ray(c, d, nrm, r0, r1, w):
    s = nrm.cross(d).normalized()
    return [c + d * r0, c + d * r1 - s * w / 2, c + d * r1 + s * w / 2]


def card_mat(name, rgb):
    m, nt, out = new_mat("Card" + name)
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = (*srgb(*rgb), 1)
    nt.links.new(e.outputs[0], out.inputs[0])
    m["fx_done"] = cfx.LOOK_VERSION  # drawn for the cards: the looks leave it alone
    return m


# Darkness, light, camera ---------------------------------------------------------------------------------------------------------
def dark_at(f):
    """How dark the map is: it drains while the weave speeds up, is gone for the wind-up and the hooks, and is back on the launch."""
    if not DARK or f >= UPPER + 1:
        return 0.0
    return pchip([(56, 0.0), (82, 0.62), (83, 0.8), (94, 1.0), (UPPER, 1.0)], f)


def rim_at(f):
    return (pchip([(56, 0.0), (83, 0.7), (94, 1.0), (UPPER, 1.0)], f) if DARK and f <= UPPER else 0.0)


def build():
    clear()
    sc = bpy.context.scene
    sc.name = "SIGNATURE gloves fx"
    sc.frame_set(1)
    cfx.ensure_props(sc)
    sc["sg_dark"] = 0.0
    ink, hero_ink = ink_mat("Ink", 0), ink_mat("HeroInk", 1)
    M.animate.__globals__["INK"] = hero_ink
    colls = {}
    for n in ("Player", "Dummy", "Map", "Effects"):
        colls[n] = bpy.data.collections.new("SG_" + n)
        sc.collection.children.link(colls[n])
    city(colls["Map"], ink)
    figures(colls, hero_ink)
    bg = sky(sc)

    cam = bpy.data.objects.new("SG_Camera", bpy.data.cameras.new("SG_Camera"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.sensor_fit, cam.data.sensor_height = "VERTICAL", 24
    cam.data.clip_start, cam.data.clip_end = 0.05, 1000
    cam.rotation_mode = "QUATERNION"
    prev = None
    for f in range(1, END + 1):
        eye, tgt, fov, roll = M.camera(f)
        q = (to_b(tgt) - to_b(eye)).to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), math.radians(roll))
        if prev and prev.dot(q) < 0:
            q.negate()
        prev = q
        cam.location, cam.rotation_quaternion = to_b(eye), q
        cam.data.lens = 12 / math.tan(math.radians(fov) / 2)
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
    M.finish(cam)
    M.finish(cam.data)

    sun = bpy.data.objects.new("SG_Sun", bpy.data.lights.new("SG_Sun", "SUN"))
    sun.data.angle, sun.data.color = 0.05, srgb(255, 244, 226)
    sun.rotation_euler = (math.radians(38), math.radians(-28), math.radians(20))
    sc.collection.objects.link(sun)
    rim = bpy.data.objects.new("SG_Rim", bpy.data.lights.new("SG_Rim", "SUN"))  # from above and behind whatever the camera looks at
    rim.data.angle, rim.data.color = 0.02, srgb(255, 240, 206)
    rim.parent = cam
    rim.rotation_euler = (math.radians(-128), math.radians(14), 0)
    sc.collection.objects.link(rim)
    key = bpy.data.objects.new("SG_Key", bpy.data.lights.new("SG_Key", "SUN"))  # in the dark the figures are lit for the lens, not by the map's sun
    key.data.angle, key.data.color = 0.04, srgb(255, 238, 208)
    key.data.use_shadow = False
    key.parent = cam
    key.rotation_euler = (math.radians(-42), math.radians(-34), 0)
    sc.collection.objects.link(key)

    effects(sc, cam, colls["Effects"])

    cfx.key_fx(sc, 0, at_frame=1, fx_neg=0.0)
    for f in (5, 7, 10):  # the opening blow: the picture turns to its negative, as in the reference's frames 2, 4, 6 and 9
        cfx.key_fx(sc, 0, at_frame=f, fx_neg=1.0)
        cfx.key_fx(sc, 0, at_frame=f + 1, fx_neg=0.0)
    for f in range(1, END + 1):
        sc["sg_dark"] = dark_at(f)
        sc.keyframe_insert('["sg_dark"]', frame=f)
        sun.data.energy = 2.2 - 1.7 * dark_at(f)
        key.data.energy = 2.1 * rim_at(f)
        key.data.keyframe_insert("energy", frame=f)
        sun.data.keyframe_insert("energy", frame=f)
        rim.data.energy = 4.0 * rim_at(f)
        rim.data.keyframe_insert("energy", frame=f)
    for idb in (sc, sun.data, rim.data, key.data):
        for fc in cfx._fcurves(idb):
            if "sg_dark" in fc.data_path or fc.data_path == "energy":
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"
    for m in bpy.data.materials:
        if m.name.startswith(("SG_", "AFX_")):
            cfx.comicify(m)
    # the sky takes the looks too: comicify_world wraps the camera's half of the mix
    world_looks(sc.world, bg)

    sc.timeline_markers.clear()
    for f, n in M.SHOTS:
        sc.timeline_markers.new(n, frame=f)
    sc.frame_start, sc.frame_end, sc.render.fps = 1, END, FPS
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 50
    sc.render.image_settings.file_format = "PNG"
    sc.eevee.taa_render_samples = 16
    sc.view_settings.view_transform = "Standard"
    sc.render.use_motion_blur, sc.render.motion_blur_shutter, sc.render.motion_blur_position = True, 0.45, "START"
    afx.bloom(sc, threshold=1.6, strength=0.55, size=0.42)
    sc.frame_set(1)
    print("built:", len(bpy.data.objects), "objects", len(bpy.data.materials), "materials, dark:", DARK)


def world_looks(world, bg):
    """comic_fx's looks on the sky, for the camera only, so that a card does not change the light on the figures."""
    nt = world.node_tree
    n, l = nt.nodes, nt.links
    colour = bg.inputs["Color"].links[0].from_socket
    paper, ink = cfx._palette(n, l)
    c = cfx._mix_rgb(n, l, cfx._attr(n, "fx_neg"), colour, cfx._negative(n, l, colour))
    c = cfx._mix_rgb(n, l, cfx._attr(n, "fx_sil"), c, paper)
    c = cfx._mix_rgb(n, l, cfx._attr(n, "fx_flash"), c, paper)
    l.new(c, bg.inputs["Color"])


if __name__ == "__main__":
    build()
    M.report()
