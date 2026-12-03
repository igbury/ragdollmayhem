"""Comic jetpack for Ragdoll Mayhem: built only from closed boxes (12 tris each) so the game's destruction can cut
every detail into cubes.

Run in the live Blender (MCP: exec this file, then build()) or headless:
  blender -b --factory-startup -P assets/jetpack/jetpack.py [-- noexport]
Stages: 1 scene/materials/R15 ref, 2 backplate + core + lower mech, 3 fuel tank, 4 thrusters, 5 hoses + cable,
6 micro details (inside 2-5), 7 audit + BodyBackAttachment + previews + .blend + FBX.

Units: layout numbers are studs, meshes are metres (1 stud = 0.28 m, vault rule). GRID = 0.05 stud: every box built in a
frame has its faces on that frame's grid, so neighbours touch flush. Rotated pieces (hoses, cable) are off grid and the
audit's exact box-box (SAT) test proves nothing interpenetrates.
Axes: front of the pack -Y, up +Z, the wearer's back at Y = 0 (the pack sits in Y < 0), BodyBackAttachment at the origin
(centre of the back plate's rear face). Seen from the front, +X is the viewer's right.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = r"C:\Users\nxmvk\Documents\ragdollmayhem\assets\jetpack"

STUD = 0.28
GRID = 0.05
C0, C1, C2, C3, C4, C5, C6 = COLLS = ("00_ScaleRef_R15", "01_JP_Core_And_Backplate", "02_JP_FuelTank_Top",
                                      "03_JP_Thruster_Left", "04_JP_Thruster_Right", "05_JP_Hoses_And_Cables",
                                      "06_JP_LowerMech_And_Details")
PREFIX = {k: f"DESTR_JP_{k}_" for k in ("Metal", "Tank", "Neon", "Hose", "Mech")}

# name: (base colour, roughness, metallic, emission strength). No pure white/black bases (vault rule).
MATS = {
    "Steel_Light": ("#D3CEC6", 0.55, 0.6, 0),
    "Gunmetal_Dark": ("#3B424B", 0.6, 0.6, 0),
    "Tank_Red": ("#E3232B", 0.45, 0.1, 0),
    "Hazard_Yellow": ("#F8C71C", 0.6, 0.0, 0),
    "Hose_Black": ("#1D1F24", 0.85, 0.0, 0),
    "Copper_Coil": ("#C9763A", 0.35, 0.9, 0),
    "Exhaust_BlueSteel": ("#6E8FAB", 0.45, 0.7, 0),
    "Decal_White": ("#F0EEE6", 0.7, 0.0, 0),
    "Neon_Cyan": ("#4CF2FF", 0.4, 0.0, 6),
    "Neon_White": ("#E6FCFF", 0.4, 0.0, 6),
    "Neon_Orange": ("#FF9A1E", 0.4, 0.0, 6),   # 12th material: the gauge needs orange and red steps
    "Neon_RedOrange": ("#FF3F1A", 0.4, 0.0, 6),
}


def lin(h):
    c = [int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


def snap(v):
    s = round(v / GRID) * GRID
    assert abs(s - v) < 1e-6, f"off grid: {v}"
    return s


# ------------------------------------------------------------------ stage 1
def stage1():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for blocks in (bpy.data.meshes, bpy.data.materials, bpy.data.collections, bpy.data.cameras, bpy.data.lights):
        for b in list(blocks):
            blocks.remove(b)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = "METRIC", 1.0
    for n in COLLS:
        sc.collection.children.link(bpy.data.collections.new(n))
    for name, (hexc, rough, metal, glow) in MATS.items():
        m = bpy.data.materials.new("MAT_JP_" + name)
        m.use_nodes = True
        p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        p.inputs["Base Color"].default_value = (*lin(hexc), 1)
        p.inputs["Roughness"].default_value = rough
        p.inputs["Metallic"].default_value = metal
        if glow:
            p.inputs["Emission Color"].default_value = (*lin(hexc), 1)
            p.inputs["Emission Strength"].default_value = glow
        m.diffuse_color = (*lin(hexc), 1)
    # R15 torso stand-in, 2 x 1 x 2 studs, its front face touching the pack's back at Y = 0
    ref = make_box("REF_R15_Torso", Vector((0, 0.5, 0)), Matrix.Identity(3), Vector((2, 1, 2)), "Gunmetal_Dark", C0, None)
    ref.display_type = "WIRE"


# ------------------------------------------------------------------ the box
SIGNS = ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))
FACES = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (3, 0, 4, 7), (1, 2, 6, 5))
_N = [0]


def make_box(name, centre, R, dims, mat, coll, kind):
    """One closed box: 8 verts, 6 outward quads (12 tris), origin at its centre, scale 1, rotation in the object."""
    assert min(dims) >= GRID - 1e-6, (name, tuple(dims))  # no flat plates
    h = dims / 2
    _N[0] += 1
    full = name if kind is None else f"{PREFIX[kind]}{name}_{_N[0]:03d}"
    me = bpy.data.meshes.new(full)
    me.from_pydata([(sx * h.x * STUD, sy * h.y * STUD, sz * h.z * STUD) for sx, sy, sz in SIGNS], [], FACES)
    me.materials.append(bpy.data.materials["MAT_JP_" + mat])
    ob = bpy.data.objects.new(full, me)
    ob.matrix_world = Matrix.Translation(centre * STUD) @ R.to_4x4()
    if kind is not None:
        ob["kind"], ob["half"] = kind, list(h)
    bpy.data.collections[coll].objects.link(ob)
    return ob


class Frame:
    """A grid frame: origin (studs) + rotation. box() takes lo/hi corners in frame studs, snapped to GRID."""

    def __init__(self, origin=(0, 0, 0), R=None, coll=C1):
        self.o, self.R, self.coll = Vector(origin), (R or Matrix.Identity(3)), coll

    def box(self, name, x0, x1, y0, y1, z0, z1, mat, kind="Metal"):
        lo = Vector([snap(min(a, b)) for a, b in ((x0, x1), (y0, y1), (z0, z1))])
        hi = Vector([snap(max(a, b)) for a, b in ((x0, x1), (y0, y1), (z0, z1))])
        return make_box(name, self.o + self.R @ ((lo + hi) / 2), self.R, hi - lo, mat, self.coll, kind)

    def at(self, x, y, z):
        return self.o + self.R @ Vector((x, y, z))


def seg_box(name, a, b, thick, mat, coll, kind, up=Vector((0, 1, 0))):
    """A box from point a to point b (studs), square section `thick`."""
    t = (b - a).normalized()
    u = up.cross(t).normalized()
    R = Matrix((u, t.cross(u), t)).transposed()
    return make_box(name, (a + b) / 2, R, Vector((thick, thick, (b - a).length)), mat, coll, kind)


def chain(name, pts, thicks, mat, end_gaps):
    """Links along a polyline (hose, cable). Each joint is opened just enough that the inner corners of two links
    bent by angle a never meet: gap >= thick/2 * tan(a/2) on both sides."""
    dirs = [(b - a).normalized() for a, b in zip(pts, pts[1:])]
    gaps = [end_gaps[0]]
    for i in range(1, len(dirs)):
        a = math.acos(max(-1.0, min(1.0, dirs[i - 1].dot(dirs[i]))))
        gaps.append(max(thicks[i - 1], thicks[i]) / 2 * math.tan(a / 2) + 0.003)
    gaps.append(end_gaps[1])
    for i, t in enumerate(dirs):
        seg_box(name, pts[i] + t * gaps[i], pts[i + 1] - t * gaps[i + 1], thicks[i], mat, C5, "Hose")


# ------------------------------------------------------------------ stage 2: back plate, core drum, lower mech
CORE_Z, CORE_R = 0.2, 0.7          # drum centre height and radius; rows 0.2 high
ROWS = [(CORE_Z + k * 0.2 - 0.1, CORE_Z + k * 0.2 + 0.1) for k in range(-3, 4)]
ARCS = (90, 220, 320)              # neon arcs (top, lower left, lower right), +-36 deg: two groove pieces each


def half_width(r, zc):
    rel = zc - CORE_Z
    return 0.0 if abs(rel) >= r else round(math.sqrt(r * r - rel * rel) / GRID) * GRID


def stage2():
    F = Frame(coll=C1)
    # back plate: four panels, side wings behind the thrusters, magnetic pad and harness straps on the back face
    for x0, x1 in ((-0.7, 0), (0, 0.7)):
        for z0, z1 in ((-1.45, 0), (0, 1.45)):
            F.box("Backplate", x0, x1, -0.25, -0.05, z0, z1, "Gunmetal_Dark")
    for s in (-1, 1):
        F.box("BackWing", s * 0.7, s * 1.2, -0.25, -0.05, -1.0, 1.0, "Gunmetal_Dark")
        F.box("Harness", s * 0.4, s * 0.55, -0.05, 0, -1.2, 1.2, "Hose_Black", "Mech")
        F.box("ShoulderHook", s * 0.4, s * 0.55, -0.25, 0.0, 1.45, 1.6, "Gunmetal_Dark")
    F.box("MagPad", -0.3, 0.3, -0.05, 0, -0.35, 0.35, "Steel_Light", "Mech")

    # drum: stepped disc rows (body), then the face: outer ring, groove (dark or neon arcs), split cover, bulge
    for z0, z1 in ROWS:
        zc = (z0 + z1) / 2
        wo, wg, wc = half_width(CORE_R, zc), half_width(0.55, zc), half_width(0.42, zc)
        F.box("CoreDrum", -wo, wo, -1.15, -0.25, z0, z1, "Gunmetal_Dark")
        for s in (-1, 1):
            spans = []
            if wg == 0:          # top/bottom rows: ring only, split in the middle
                spans.append(("ring", 0, wo))
            else:
                if wc > 0:
                    spans.append(("cover", 0.05, wc))
                spans.append(("groove", wc, wg))
                spans.append(("ring", wg, wo))
            for part, a, b in spans:
                if b - a < GRID - 1e-6:
                    continue
                x0, x1 = sorted((s * a, s * b))
                ang = math.degrees(math.atan2(zc - CORE_Z, s * (a + b) / 2)) % 360
                if part == "ring":
                    F.box("CoreRing", x0, x1, -1.35, -1.15, z0, z1, "Gunmetal_Dark")
                elif part == "cover":
                    F.box("CoreCover", x0, x1, -1.3, -1.15, z0, z1, "Steel_Light")
                    if abs(zc - CORE_Z) < 0.25:
                        bx = min(b, 0.3)
                        F.box("CoreBulge", *sorted((s * a, s * bx)), -1.4, -1.3, z0, z1, "Steel_Light")
                elif any(abs((ang - c + 180) % 360 - 180) <= 36 for c in ARCS):
                    F.box("CoreArc", x0, x1, -1.25, -1.15, z0, z1, "Neon_Cyan", "Neon")
                else:
                    F.box("CoreGroove", x0, x1, -1.2, -1.15, z0, z1, "Hose_Black", "Mech")
        if wc > 0:
            F.box("CoreSplit", -0.05, 0.05, -1.2, -1.15, z0, z1, "Hose_Black", "Mech")

    # lower mech: housing, rocker switch, copper coil between two holders
    L = Frame(coll=C6)
    L.box("Housing", -0.7, -0.25, -1.0, -0.25, -0.9, -0.5, "Gunmetal_Dark")
    L.box("Housing", -0.25, 0.25, -0.95, -0.25, -0.9, -0.5, "Gunmetal_Dark")
    L.box("Housing", 0.25, 0.7, -1.0, -0.25, -0.9, -0.5, "Gunmetal_Dark")
    L.box("SwitchFrame", -0.6, -0.35, -1.05, -1.0, -0.85, -0.6, "Hose_Black", "Mech")
    L.box("Switch", -0.55, -0.4, -1.1, -1.05, -0.8, -0.65, "Neon_RedOrange", "Neon")
    L.box("Switch", -0.55, -0.4, -1.15, -1.1, -0.75, -0.65, "Neon_RedOrange", "Neon")
    x = -0.5
    for i in range(7):
        L.box("Coil", x, x + 0.1, -0.8, -0.5, -1.2, -0.9, "Copper_Coil", "Mech")
        x += 0.1
        if i < 6:
            L.box("CoilGroove", x, x + 0.05, -0.75, -0.55, -1.15, -0.95, "Hose_Black", "Mech")
            x += 0.05
    for s in (-1, 1):
        L.box("CoilHolder", s * 0.5, s * 0.6, -0.85, -0.45, -1.25, -0.9, "Gunmetal_Dark")


# ------------------------------------------------------------------ stage 3: fuel tank
def stage3():
    T = Frame(coll=C2)
    prof = ((0.9, 1.0, -0.85, -0.35), (1.0, 1.45, -0.95, -0.25), (1.45, 1.55, -0.85, -0.35))  # z0 z1 y0 y1
    for s in (-1, 1):
        for a, b in ((0.1, 0.35), (0.35, 0.6)):
            for z0, z1, y0, y1 in prof:
                T.box("Tank", s * a, s * b, y0, y1, z0, z1, "Tank_Red", "Tank")
        T.box("TankEnd", s * 0.6, s * 0.75, -0.9, -0.4, 0.95, 1.5, "Tank_Red", "Tank")
        T.box("TankCollar", s * 0.75, s * 0.85, -0.8, -0.5, 1.1, 1.35, "Gunmetal_Dark")
    T.box("Clamp", -0.1, 0.1, -0.9, -0.3, 0.9, 1.0, "Gunmetal_Dark")
    T.box("Clamp", -0.1, 0.1, -1.0, -0.25, 1.0, 1.45, "Gunmetal_Dark")
    T.box("Clamp", -0.1, 0.1, -0.9, -0.3, 1.45, 1.6, "Gunmetal_Dark")
    T.box("Dome", -0.1, 0.1, -0.8, -0.4, 1.6, 1.7, "Steel_Light")
    T.box("Dome", -0.05, 0.05, -0.7, -0.5, 1.7, 1.75, "Steel_Light")
    # filler valve (right)
    T.box("Valve", 0.15, 0.3, -0.7, -0.5, 1.55, 1.6, "Hose_Black", "Mech")
    T.box("Valve", 0.2, 0.25, -0.65, -0.55, 1.6, 1.7, "Hose_Black", "Mech")
    T.box("Valve", 0.15, 0.3, -0.65, -0.55, 1.7, 1.75, "Hose_Black", "Mech")
    # hazard sticker (left): dark plate, stepped white triangle, red flame (a "!" read as the letter A)
    T.box("DecalPlate", -0.6, -0.2, -1.0, -0.95, 1.05, 1.4, "Hose_Black", "Mech")
    for (z0, z1), w in zip(((1.1, 1.15), (1.15, 1.2), (1.2, 1.25), (1.25, 1.3), (1.3, 1.35)), (0.15, 0.15, 0.1, 0.1, 0.05)):
        T.box("DecalTri", -0.4 - w, -0.4 + w, -1.05, -1.0, z0, z1, "Decal_White", "Mech")
    T.box("DecalFlame", -0.45, -0.35, -1.1, -1.05, 1.1, 1.2, "Tank_Red", "Mech")
    T.box("DecalFlame", -0.45, -0.4, -1.1, -1.05, 1.2, 1.25, "Tank_Red", "Mech")


# ------------------------------------------------------------------ stage 4: thrusters
TX, TY, TZ, TILT = 1.12, -0.65, -0.5, 4.0   # centre x, y, z of local w = 0; splay (bottom out), degrees


def thruster_frame(s):
    a = math.radians(-s * TILT)
    R = Matrix(((math.cos(a), 0, math.sin(a)), (0, 1, 0), (-math.sin(a), 0, math.cos(a))))
    return Frame((s * TX, TY, TZ), R, C4 if s > 0 else C3)


def thruster(s):
    """Local u across (mirrored by s for the asymmetric paint), v depth (-v = front), w up. Mirror = new frame, never -1 scale."""
    F = thruster_frame(s)
    side = "R" if s > 0 else "L"

    def B(part, u0, u1, *rest, **kw):
        return F.box(f"Thruster{side}_{part}", s * u0, s * u1, *rest, **kw)

    # top: hose socket, stepped tip
    B("Socket", -0.15, 0.15, -0.15, 0.15, 1.45, 1.65, "Gunmetal_Dark")
    B("Tip", -0.3, 0.3, -0.3, 0.3, 1.3, 1.45, "Steel_Light")
    # upper body: core block + front skin around the gauge window
    B("Upper", -0.35, 0.35, -0.3, 0.4, 0.25, 1.3, "Steel_Light")
    B("Skin", -0.35, -0.15, -0.4, -0.3, 0.25, 1.3, "Steel_Light")
    B("Skin", 0.15, 0.35, -0.4, -0.3, 0.25, 1.3, "Steel_Light")
    B("Skin", -0.15, 0.15, -0.4, -0.3, 1.15, 1.3, "Steel_Light")
    B("Skin", -0.15, 0.15, -0.4, -0.3, 0.25, 0.4, "Steel_Light")
    # gauge: dark frame, 4 recessed neon steps (cyan, white, orange, red) with dark separators
    B("GaugeFrame", -0.15, -0.1, -0.4, -0.3, 0.4, 1.15, "Hose_Black", kind="Mech")
    B("GaugeFrame", 0.1, 0.15, -0.4, -0.3, 0.4, 1.15, "Hose_Black", kind="Mech")
    w = 1.15
    for i, m in enumerate(("Neon_Cyan", "Neon_White", "Neon_Orange", "Neon_RedOrange")):
        B("Gauge", -0.1, 0.1, -0.35, -0.3, w - 0.15, w, m, kind="Neon")
        w -= 0.15
        if i < 3:
            B("GaugeSep", -0.1, 0.1, -0.4, -0.3, w - 0.05, w, "Hose_Black", kind="Mech")
            w -= 0.05
    # rivets down both sides of the skin
    for u in (-0.25, 0.25):
        for wz in (0.5, 0.75, 1.0):
            B("Rivet", u - 0.05, u + 0.05, -0.45, -0.4, wz - 0.05, wz + 0.05, "Gunmetal_Dark", kind="Mech")
    # hazard band with ragged yellow paint on the front and the outer side
    B("Band", -0.35, 0.35, -0.4, 0.4, 0.0, 0.25, "Steel_Light")
    for u0, u1, w0, w1 in ((-0.35, -0.15, 0.0, 0.2), (-0.15, 0.05, 0.05, 0.25), (0.05, 0.2, 0.0, 0.15),
                           (0.2, 0.35, 0.05, 0.25), (-0.3, -0.2, 0.25, 0.35), (0.25, 0.35, -0.1, 0.0)):
        B("Hazard", u0, u1, -0.45, -0.4, w0, w1, "Hazard_Yellow")
    for v0, v1, w0, w1 in ((-0.4, -0.1, 0.0, 0.2), (-0.1, 0.2, 0.05, 0.25), (0.2, 0.4, 0.0, 0.15)):
        B("Hazard", 0.35, 0.4, v0, v1, w0, w1, "Hazard_Yellow")
    # lower sleeve: core + vent fins (dark slots recessed), reinforcing band, taper
    B("Lower", -0.35, 0.35, -0.3, 0.4, -0.35, 0.0, "Gunmetal_Dark")
    B("VentFrame", -0.35, -0.25, -0.4, -0.3, -0.35, 0.0, "Gunmetal_Dark")
    B("VentFrame", 0.25, 0.35, -0.4, -0.3, -0.35, 0.0, "Gunmetal_Dark")
    for i in range(5):
        u = -0.25 + 0.1 * i
        if i % 2 == 0:
            B("Vent", u, u + 0.1, -0.35, -0.3, -0.35, 0.0, "Hose_Black", kind="Mech")
        else:
            B("VentFin", u, u + 0.1, -0.4, -0.3, -0.35, 0.0, "Gunmetal_Dark")
    B("RingBand", -0.35, 0.35, -0.4, 0.4, -0.45, -0.35, "Steel_Light")
    B("Taper", -0.3, 0.3, -0.3, 0.3, -0.65, -0.45, "Gunmetal_Dark")
    # stepped exhaust cone and the blast shield behind it
    for w0, r in ((-0.75, 0.25), (-0.85, 0.2), (-0.95, 0.15)):
        B("Nozzle", -r, r, -r, r, w0, w0 + 0.1, "Exhaust_BlueSteel")
    B("BlastShield", -0.3, 0.3, 0.25, 0.35, -1.15, -0.65, "Steel_Light")
    for u in (-0.2, 0.1):
        B("ShieldRib", u, u + 0.1, 0.2, 0.25, -1.15, -0.9, "Gunmetal_Dark")
    for u0, u1 in ((-0.35, -0.3), (0.3, 0.35)):
        B("ShieldMount", u0, u1, 0.2, 0.4, -0.8, -0.65, "Gunmetal_Dark")


def stage4():
    thruster(-1)
    thruster(1)


# ------------------------------------------------------------------ stage 5: hoses and cable
def bezier(p0, p1, p2, p3, n=400):
    t = np.linspace(0, 1, n)[:, None]
    P = np.array([p0, p1, p2, p3])
    return (1 - t) ** 3 * P[0] + 3 * (1 - t) ** 2 * t * P[1] + 3 * (1 - t) * t ** 2 * P[2] + t ** 3 * P[3]


def stage5():
    for s in (-1, 1):
        F = thruster_frame(s)
        # up out of the tank top near its end, a semicircle outward, then straight down into the thruster socket.
        # The semicircle's radius (~0.25) is the tightest bend a 0.21-thick link chain takes without the links'
        # inner corners meeting (see chain); a flatter arc fails the build.
        p0 = Vector((s * 0.5, -0.6, 1.55))
        p3 = F.at(0, 0, 1.65 + 0.005)
        top = p0.z
        a, c = (p3.x - p0.x) / 2, (p3.x + p0.x) / 2
        arc = [Vector((c - a * math.cos(t), -0.6 - 0.05 * (1 - math.cos(t)) / 2, top + abs(a) * math.sin(t)))
               for t in np.linspace(0, math.pi, 200)]
        drop = [p3.lerp(Vector((p3.x, p3.y, top)), 1 - t) for t in np.linspace(0, 1, 100)[1:]]
        pts = np.array(arc + drop)
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        n = 10
        knots = [Vector(pts[min(np.searchsorted(d, i * d[-1] / n), len(pts) - 1)]) for i in range(n + 1)]
        chain(f"Hose{'R' if s > 0 else 'L'}", knots, [0.21 if i % 2 == 0 else 0.16 for i in range(n)],
              "Hose_Black", (0.03, 0.01))  # first link leans outward: wider gap over the tank
    # thin yellow cable from the tank's front round the right of the drum into the housing
    F = Frame(coll=C5)
    F.box("CableElbow", 0.4, 0.5, -1.3, -0.95, 1.0, 1.1, "Hazard_Yellow", "Hose")
    F.box("CableElbow", 0.35, 0.45, -1.3, -1.0, -0.75, -0.65, "Hazard_Yellow", "Hose")
    y = -1.27
    path = [Vector((0.45, y, 1.0))]
    path += [Vector((0.8 * math.cos(math.radians(a)), y, CORE_Z + 0.8 * math.sin(math.radians(a))))
             for a in (60, 36, 12, -12, -36, -60)]
    path += [Vector((0.4, y, -0.65))]
    chain("Cable", path, [0.06] * (len(path) - 1), "Hazard_Yellow", (0.02, 0.02))


# ------------------------------------------------------------------ stage 7: audit, attachment, previews, export
def boxes():
    return [o for o in bpy.data.objects if o.name.startswith("DESTR_JP_")]


def obb(o):
    M = o.matrix_world
    R = np.array(M.to_3x3().normalized())
    return np.array(M.translation) / STUD, R, np.array(o["half"])


def sat_gap(A, B):
    """Largest separation between two boxes over the 15 SAT axes (< 0: they interpenetrate by that much)."""
    ca, Ra, ha = A
    cb, Rb, hb = B
    d = cb - ca
    axes = [Ra[:, i] for i in range(3)] + [Rb[:, i] for i in range(3)]
    axes += [np.cross(Ra[:, i], Rb[:, j]) for i in range(3) for j in range(3)]
    best = -1e9
    for ax in axes:
        n = np.linalg.norm(ax)
        if n < 1e-6:
            continue
        ax = ax / n
        ra = np.sum(ha * np.abs(Ra.T @ ax))
        rb = np.sum(hb * np.abs(Rb.T @ ax))
        best = max(best, abs(d @ ax) - ra - rb)
    return best


def audit():
    obs = boxes()
    bad = {k: [] for k in ("faces", "manifold", "scale", "origin", "normals", "thin")}
    for o in obs:
        me = o.data
        if len(me.vertices) != 8 or len(me.polygons) != 6 or sum(len(p.vertices) - 2 for p in me.polygons) != 12:
            bad["faces"].append(o.name)
        edges = {}
        for p in me.polygons:
            for k in p.edge_keys:
                edges[k] = edges.get(k, 0) + 1
        if len(edges) != 12 or any(c != 2 for c in edges.values()):
            bad["manifold"].append(o.name)
        if any(abs(v - 1) > 1e-6 for v in o.scale):
            bad["scale"].append(o.name)
        co = np.array([v.co[:] for v in me.vertices])
        if np.abs(co.mean(0)).max() > 1e-6:
            bad["origin"].append(o.name)
        if any(p.normal.dot(p.center) <= 0 for p in me.polygons):
            bad["normals"].append(o.name)
        if min(o["half"]) * 2 < GRID - 1e-6:
            bad["thin"].append(o.name)
    B = [obb(o) for o in obs]
    C = np.array([b[0] for b in B])
    rad = np.array([np.linalg.norm(b[2]) for b in B])
    overlaps, adj = [], {i: set() for i in range(len(obs))}
    for i in range(len(obs)):
        near = np.flatnonzero(np.linalg.norm(C[i + 1:] - C[i], axis=1) < rad[i] + rad[i + 1:] + 0.07) + i + 1
        for j in near:
            g = sat_gap(B[i], B[j])
            if g < -1e-3:
                overlaps.append((obs[i].name, obs[j].name, round(g, 3)))
            if g < 0.06:
                adj[i].add(j)
                adj[j].add(i)
    seen, stack = {0}, [0]
    while stack:
        for j in adj[stack.pop()] - seen:
            seen.add(j)
            stack.append(j)
    loose = [obs[i].name for i in range(len(obs)) if i not in seen]
    pts = np.array([np.array(o.matrix_world @ v.co) for o in obs for v in o.data.vertices]) / STUD
    size = pts.max(0) - pts.min(0)
    per = {c: len([o for o in bpy.data.collections[c].objects if o.name.startswith("DESTR_")]) for c in COLLS[1:]}
    kinds = {k: len([o for o in obs if o["kind"] == k]) for k in PREFIX}
    mats = {m.name for o in obs for m in o.data.materials}
    return dict(boxes=len(obs), tris=12 * len(obs), materials=len(mats), per_collection=per, kinds=kinds,
                size_studs=[round(float(v), 2) for v in size], size_m=[round(float(v) * STUD, 3) for v in size],
                back_y=round(float(pts[:, 1].max()), 4), overlaps=overlaps[:20], n_overlaps=len(overlaps),
                loose=loose[:20], **{k: len(v) for k, v in bad.items()}, bad={k: v[:5] for k, v in bad.items() if v})


def attachment():
    e = bpy.data.objects.new("BodyBackAttachment", None)
    e.empty_display_type, e.empty_display_size = "ARROWS", 0.15
    e.location = (0, 0, 0)  # centre of the back plate's rear face (mag pad), torso mid-height
    bpy.data.collections[C1].objects.link(e)


def previews():
    sc = bpy.context.scene
    out = os.path.join(HERE, "previews")
    os.makedirs(out, exist_ok=True)
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = eng
            break
        except TypeError:
            pass
    sc.render.resolution_x = sc.render.resolution_y = 900
    sc.render.film_transparent = False
    if sc.world is None:
        sc.world = bpy.data.worlds.new("World")
    sc.world.use_nodes = True
    bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.32, 0.36, 0.42, 1)
    bg.inputs[1].default_value = 0.9
    sun = bpy.data.objects.new("PREV_Sun", bpy.data.lights.new("PREV_Sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), math.radians(-20), math.radians(-35))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("PREV_Cam", bpy.data.cameras.new("PREV_Cam"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", 4.6 * STUD
    sc.collection.objects.link(cam)
    sc.camera = cam
    bpy.data.collections[C0].hide_render = True
    tgt = Vector((0, -0.6, 0)) * STUD
    for name, d in (("front", (0, -1, 0.05)), ("side", (1, 0, 0.05)), ("back", (0, 1, 0.1)), ("three_quarter", (0.8, -1, 0.45))):
        dv = Vector(d).normalized()
        cam.location = tgt + dv * 3
        cam.rotation_euler = (-dv).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(out, f"jetpack_{name}.png")
        bpy.ops.render.render(write_still=True)
    for o in (sun, cam):
        bpy.data.objects.remove(o)


def export():
    sc = bpy.context.scene
    for o in bpy.context.view_layer.objects:
        o.select_set(o.name.startswith("DESTR_JP_"))
    sc.unit_settings.scale_length = 0.01  # 1 FBX unit = 1 stud (the project's proven route, times_square.export_fbx)
    path = os.path.join(HERE, "Jetpack_Comic_Roblox.fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, global_scale=1 / STUD,
                             apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True, mesh_smooth_type="FACE",
                             use_triangles=True, use_custom_props=True, add_leaf_bones=False, bake_anim=False,
                             axis_forward="-Z", axis_up="Y")
    sc.unit_settings.scale_length = 1.0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "Jetpack_Comic.blend"))
    return path


GAME_DATA = os.path.normpath(os.path.join(HERE, "..", "..", "src", "shared", "JetpackData.luau"))
TO_RBX = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))  # pack space: Blender (x, y, z) -> Roblox (x, z, -y), a turn


def roblox_data(path=GAME_DATA):
    """Every box as a Roblox Part in pack space (studs): origin = BodyBackAttachment, +Z = away from the wearer's
    back, +Y up, +X the wearer's right. server/Jetpack welds them on, client/WeaponBar draws the icon."""
    def num(v):
        s = f"{v:.4f}".rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s

    rows = []
    for o in sorted(boxes(), key=lambda o: o.name):
        M = o.matrix_world
        R = TO_RBX @ M.to_3x3().normalized()
        p = TO_RBX @ (M.translation / STUD)
        dims = [2 * v for v in o["half"]]
        short = o.name[len(PREFIX[o["kind"]]):].rsplit("_", 1)[0]
        nums = [*p, *(R[i][j] for i in range(3) for j in range(3)), *dims]
        rows.append(f'\t{{ "{o["kind"]}", "{short}", "{o.data.materials[0].name[7:]}", {", ".join(num(v) for v in nums)} }},')
    mats = [f'\t{k} = {{ "{v[0]}", {"true" if v[3] else "false"} }},' for k, v in MATS.items()]
    nozzles = []
    for s in (-1, 1):
        q = TO_RBX @ thruster_frame(s).at(0, 0, -0.95)
        nozzles.append("{ " + ", ".join(num(v) for v in q) + " }")
    tank = TO_RBX @ Vector((0, -0.6, 1.225))
    text = "\n".join([
        "-- GENERATED by assets/jetpack/jetpack.py (roblox_data), never edit by hand: change the model there and rerun.",
        "-- The comic jetpack as Parts in pack space, studs: origin = the back plate's rear centre (the wearer's",
        "-- BodyBackAttachment), +Z away from the back, +Y up, +X the wearer's right.",
        "-- BOXES: { kind, part, material, x, y, z, R00..R22 (CFrame.new order), size x, y, z }",
        "-- MATS: [material] = { hex colour, neon }. NOZZLES: the bottom of each exhaust cone (left, right). TANK: its middle.",
        "return {",
        "MATS = {", *mats, "},",
        f"NOZZLES = {{ {', '.join(nozzles)} }},",
        f"TANK = {{ {', '.join(num(v) for v in tank)} }},",
        "BOXES = {", *rows, "},",
        "}", ""])
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return path


def stage7(do_export=True):
    rep = audit()
    W, D, H = rep["size_studs"]
    # the brief's checklist: the script stops here when the model breaks it
    assert 160 <= rep["boxes"] <= 320 and rep["materials"] <= 12, (rep["boxes"], rep["materials"])
    assert 2.8 <= W <= 3.2 and 3.2 <= H <= 3.6 and 1.4 <= D <= 1.8, rep["size_studs"]
    assert abs(rep["back_y"]) < 1e-4, rep["back_y"]
    assert rep["n_overlaps"] == 0, rep["overlaps"]
    assert not rep["loose"], rep["loose"]
    assert not any(rep[k] for k in ("faces", "manifold", "scale", "origin", "normals", "thin")), rep["bad"]
    attachment()
    if do_export:
        previews()
        rep["fbx"] = export()
    rep["game_data"] = roblox_data()
    return rep


def build(do_export=True):
    _N[0] = 0
    stage1()
    stage2()
    stage3()
    stage4()
    stage5()
    return stage7(do_export)


if __name__ == "__main__" and bpy.app.background:
    print("JETPACK", build("noexport" not in sys.argv))
