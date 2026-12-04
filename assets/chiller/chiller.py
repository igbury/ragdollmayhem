# A comic (cel-shaded) frosted cryo chiller for Roblox: a tall dark cabinet on four rubber feet with a raised, rounded
# bezel round the display, a service recess at the back, angular ice caps and crystals on its corners, a flat screen
# plane for a SurfaceGui (no digits baked) and an ink outline. No logo, no lettering.
#   blender -b --factory-startup -P assets/chiller/chiller.py [-- draft]
# Writes next to this file: CryoChiller_Comic_Roblox.blend (texture packed), CryoChiller.fbx (texture embedded),
# Tex_Chiller.png (1024, body and ice share it), preview_*.png. draft: renders and prints the counts only.
# Same route as assets/press (assets/comic/kit.py), built in metres. Front (the screen) faces -Y, +Z up, the viewer's
# right (seen from the front) is +X. Origin (0, 0, 0) under the middle of the base, except Chiller_ScreenFace: its
# origin is the middle of the screen, its one face looks along -Y (Roblox Front).
# The recess: the bezel stands 0.018 out of the cabinet's front, so the screen's floor is the cabinet face itself and
# the body is 0.698 deep with it (the cabinet alone 0.68).
# The cabinet is hollow (walls, floor, back and the screen's block, each a box): its lower front is a door, hinged on
# the left (seen from the front), Chiller_Door with its own outline, both with their origin on the hinge's foot. Inside
# (INNER) is frosted white. No ice in front of the door's sweep: the door opens to 110 degrees through air.
import math
import os
import random
import sys

HERE_ = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE_, "..", d) for d in ("comic", "firearms", "k2pl")]
import kit  # noqa: E402
from kit import *  # noqa: E402,F403
from firearms_pack import T, on, zfight  # noqa: E402

HERE = HERE_

# ---------------------------------------------------------------- layout (metres)
HW, H, FOOT = 0.34, 1.65, 0.06  # cabinet half width / depth, total height, feet height
BEV = 0.02  # the cabinet's chamfer (the brief's 0.012, thickened for a chunky prop)
FOOT_R, FOOT_AT = (0.032, 0.04), 0.27  # feet: radius at the floor / under the cabinet, centres at (+-, +-)
SX, SZ, R_IN = 0.48, (1.22, 1.46), 0.035  # the screen opening: width, from / to height, corner radius
ZC = sum(SZ) / 2
RIM, PROUD = 0.03, 0.018  # the bezel's width round the opening, how far it stands out (= the recess's depth)
SCREEN = (0.44, 0.21)
SCREEN_Y = -HW - 0.004  # 4 mm in front of the recess floor
SERVICE = (0.14, 0.012)  # back: the recess's margin from the back face's edges, its depth
OUTLINE_T = 0.014
SMOOTH_ICE = 25
WALL = 0.05  # sides and back
INNER = ((-HW + WALL, HW - WALL), (-HW + WALL, HW - WALL), (0.12, 1.14))  # the hollow, x / y / z (the door's back face at y min)
GAP = 0.005  # round the door
HINGE = V((INNER[0][0], -HW, INNER[2][0] + GAP))  # the door's pivot: its front left corner's foot
DOOR_LEN = INNER[0][1] - INNER[0][0] - GAP  # hinge to the free edge
OPEN = 110  # degrees the door swings (it must clear the ice that far)
ICE_CLEAR = 0.315  # at the door's height no ice in front of the cabinet left of this x


def grey(h, k=0.7):
    """The brief's cool grey, mostly as its warm twin: the game's grading turns such greys navy (the press, 2026-12-04)."""
    return mix(hexc(h), slate(h), k)


COLORS = [grey("#262B34"), hexc("#0D1017"), hexc("#ECF8FF"), grey("#1C2026")]
BODY, BEZEL, ICE, FEET = range(len(COLORS))
EDGE, BODY_D = grey("#414959"), grey("#1C2027")
ICE_L, ICE_M, ICE_D, CRACK = hexc("#FFFFFF"), hexc("#7FD6FF"), hexc("#389FE0"), hexc("#1F4E8C")
SCREEN_BG, GLEAM = hexc("#0A0D14"), hexc("#F2F5F8")
kit.INK = hexc("#0D1014")  # the brief's ink, for the painter's strokes too
LIGHT = np.array((0.45, -0.75, 0.5)) / np.linalg.norm((0.45, -0.75, 0.5))

# the ice: lumps (centre, half sizes) hugging the corners, crystals (base, tip, radius) sticking out of them
LUMPS = [
    # top left: a cap over the corner, a drip down the front edge
    ((-0.31, -0.31, 1.65), (0.12, 0.11, 0.07)), ((-0.34, -0.20, 1.63), (0.06, 0.11, 0.05)),
    ((-0.34, -0.34, 1.55), (0.055, 0.055, 0.09)), ((-0.17, -0.34, 1.645), (0.08, 0.05, 0.045)),
    # top right: bigger, spreading over the top and down the edge to the screen's height
    ((0.30, -0.30, 1.655), (0.16, 0.14, 0.09)), ((0.34, -0.13, 1.63), (0.07, 0.15, 0.07)),
    ((0.11, -0.33, 1.65), (0.10, 0.06, 0.05)), ((0.28, -0.06, 1.66), (0.11, 0.09, 0.04)),
    ((0.34, -0.34, 1.49), (0.07, 0.07, 0.12)), ((0.345, -0.33, 1.33), (0.055, 0.055, 0.10)),
    ((0.37, -0.27, 1.14), (0.05, 0.07, 0.10)),  # the crystals' root
    # bottom right: the biggest, climbing up the right corner and side (round the door's sweep), a frosty mound on
    # the strip under the door
    ((0.39, -0.22, 0.12), (0.10, 0.14, 0.14)), ((0.36, -0.08, 0.10), (0.08, 0.14, 0.10)),
    ((0.18, -0.37, 0.035), (0.13, 0.05, 0.06)), ((0.38, -0.30, 0.32), (0.07, 0.07, 0.14)),
    ((0.37, -0.30, 0.49), (0.05, 0.05, 0.10)), ((0.345, 0.02, 0.08), (0.06, 0.12, 0.08)),
    # bottom left: a little frost on the corner, under the door (the reference has some there too)
    ((-0.32, -0.33, 0.04), (0.09, 0.07, 0.06)), ((-0.37, -0.20, 0.06), (0.05, 0.09, 0.05)),
]
SPIKES = [
    # right edge, just under the screen: 3 crystals out and slanting
    ((0.36, -0.28, 1.19), (0.56, -0.33, 1.30), 0.032), ((0.36, -0.25, 1.12), (0.61, -0.28, 1.10), 0.038),
    ((0.36, -0.30, 1.05), (0.52, -0.37, 0.95), 0.028),
    # bottom right: crystals climbing diagonally
    ((0.37, -0.32, 0.24), (0.44, -0.42, 0.48), 0.04), ((0.40, -0.28, 0.38), (0.49, -0.33, 0.58), 0.032),
    ((0.22, -0.38, 0.05), (0.16, -0.52, 0.10), 0.032), ((0.41, -0.12, 0.16), (0.52, -0.12, 0.32), 0.032),
    ((0.38, -0.33, 0.52), (0.44, -0.40, 0.68), 0.024),
    # top caps: short stubby ones
    ((0.24, -0.33, 1.68), (0.30, -0.42, 1.78), 0.03), ((-0.30, -0.33, 1.67), (-0.37, -0.40, 1.75), 0.026),
    ((-0.31, -0.36, 0.05), (-0.37, -0.46, 0.11), 0.024),
]
INTERIOR = hexc("#D9EEF8")  # the frosted inside


# ---------------------------------------------------------------- geometry
def rrect(d, y):
    """The screen opening's rounded rectangle grown by d, at depth y: 4 points per corner (3 segments)."""
    hx, hz, r = SX / 2 - R_IN, (SZ[1] - SZ[0]) / 2 - R_IN, R_IN + d
    pts = []
    for cx, cz, a0 in ((hx, hz, 0), (-hx, hz, 90), (-hx, -hz, 180), (hx, -hz, 270)):
        for k in range(4):
            a = math.radians(a0 + 30 * k)
            pts.append(V((cx + r * math.cos(a), y, ZC + cz + r * math.sin(a))))
    return pts


def bezel(P):
    """A closed ring round the opening: profile (offset out from the opening, y) from the floor over the rim and back."""
    prof = [(0, -HW), (0, -HW - PROUD + 0.006), (0.006, -HW - PROUD), (RIM - 0.006, -HW - PROUD), (RIM, -HW - PROUD + 0.006),
            (RIM, -HW)]
    b = bmesh.new()
    rings = [[b.verts.new(p) for p in rrect(d, y)] for d, y in prof]
    n = len(rings[0])
    for i in range(len(rings)):  # (cyclic: the last ring back to the first is the strip on the cabinet, culled)
        a, c = rings[i], rings[(i + 1) % len(rings)]
        for j in range(n):
            b.faces.new((a[j], a[(j + 1) % n], c[(j + 1) % n], c[j]))
    P.add(b, BEZEL, tag=T("bezel"))


def clear(p):
    """Keeps a point of the ice out of the door's sweep: at its height, nothing in front of the cabinet left of
    ICE_CLEAR (pushed right onto that plane)."""
    if INNER[2][0] - 0.005 < p.z < INNER[2][1] + 0.02 and p.y < -HW + 0.01 and p.x < ICE_CLEAR:
        p.x = ICE_CLEAR
    return p


def lump(P, c, s, rng):
    """An angular blob of ice: an icosahedron, its corners pushed about, squashed to the half sizes s."""
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=1, radius=1.0)
    rot = Matrix.Rotation(rng.uniform(0, math.pi), 3, Z) @ Matrix.Rotation(rng.uniform(-0.4, 0.4), 3, X)
    for v in b.verts:
        p = rot @ (v.co * rng.uniform(0.78, 1.18))
        v.co = clear(V((c[0] + p.x * s[0], c[1] + p.y * s[1], max(c[2] + p.z * s[2], 0.0))))
    P.add(b, ICE, tag=T("ice"))


def spike(P, base, tip, r, rng, n=5):
    """A crystal: a five-sided prism from its (buried) base to a shoulder, then a point."""
    base, tip = V(base), V(tip)
    d = tip - base
    u, v = basis(d)
    ph = rng.uniform(0, 2 * math.pi)
    ring = lambda c, rr: [c + (u * math.cos(ph + 2 * math.pi * k / n) + v * math.sin(ph + 2 * math.pi * k / n)) * rr  # noqa: E731
                          for k in range(n)]
    b = bmesh.new()
    lo, mid = [b.verts.new(p) for p in ring(base, r * 0.8)], [b.verts.new(p) for p in ring(base + d * 0.6, r)]
    t = b.verts.new(tip)
    for v_ in b.verts:
        v_.co = clear(v_.co)
    b.faces.new(lo[::-1])
    for j in range(n):
        k = (j + 1) % n
        b.faces.new((lo[j], lo[k], mid[k], mid[j]))
        b.faces.new((mid[j], mid[k], t))
    P.add(b, ICE, tag=T("spike"))


def body():
    """The hollow cabinet: two sides, the back (the service recess in it), the floor, the screen's block on top."""
    B = Part("Chiller_Body")
    (x0, x1), (_, y1), (z0, z1) = INNER
    for s in (1, -1):
        box(B, (x1, HW), (-HW, HW), (FOOT, H), BODY, s=s, bev=0.015, tag=T("cabinet"))
    box(B, (x0, x1), (y1, HW), (FOOT, H), BODY, bev=0.008, tag=T("cabinet"), inset=(Y, SERVICE[0], SERVICE[1], BODY, T("service")))
    box(B, (x0, x1), (-HW, y1), (FOOT, z0), BODY, bev=0.008, tag=T("cabinet"))
    box(B, (x0, x1), (-HW, y1), (z1, H), BODY, bev=0.008, tag=T("cabinet"))
    for sx in (1, -1):
        for sy in (1, -1):
            c = V((sx * FOOT_AT, sy * FOOT_AT, 0))
            cyl(B, c, c + V((0, 0, FOOT + 0.01)), FOOT_R[0], 12, FEET, r1=FOOT_R[1], tag=T("foot"), outline=False)
    bezel(B)
    return B


def door():
    """The door in the lower front, flush with it, a vertical handle on its free (right) side; pivot on the hinge."""
    D = Part("Chiller_Door", HINGE)
    (x0, x1), (y0, _), (z0, z1) = INNER
    box(D, (x0 + GAP, x1 - GAP), (-HW, y0), (z0 + GAP, z1 - GAP), BODY, bev=0.012, tag=T("door"))
    box(D, (0.205, 0.235), (-HW - 0.045, -HW - 0.02), (0.45, 0.85), BODY, bev=0.006, tag=T("handle"))
    for z in (0.47, 0.80):
        box(D, (0.211, 0.229), (-HW - 0.025, -HW + 0.005), (z, z + 0.03), BODY, tag=T("handle"))
    return D


def ice():
    I, rng = Part("Chiller_IceFrost"), random.Random(7)
    for c, s in LUMPS:
        lump(I, c, s, rng)
    for b, t, r in SPIKES:
        spike(I, b, t, r, rng)
    return I


def screen(coll):
    w, h = SCREEN[0] / 2, SCREEN[1] / 2
    me = bpy.data.meshes.new("Chiller_ScreenFace")
    me.from_pydata([(-w, 0, -h), (w, 0, -h), (w, 0, h), (-w, 0, h)], [], [(0, 1, 2, 3)])  # wound to face -Y
    uv = me.uv_layers.new(name="UVMap")
    for lp, p in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lp.uv = p
    me.materials.append(material("Mat_Chiller_Screen", col=SCREEN_BG))
    ob = bpy.data.objects.new("Chiller_ScreenFace", me)
    ob.location = (0, SCREEN_Y, ZC)
    coll.objects.link(ob)
    return ob


def drop_faces(P, test):
    P.bm.normal_update()
    bmesh.ops.delete(P.bm, geom=[f for f in P.bm.faces if test(f.calc_center_median(), f.normal)], context="FACES")
    bmesh.ops.delete(P.bm, geom=[v for v in P.bm.verts if not v.link_faces], context="VERTS")


def in_recess(c, pad=0.004):
    return abs(c.x) < SX / 2 + pad and SZ[0] - pad < c.z < SZ[1] + pad and c.y < -HW + 0.006


def trim(ol):
    """Outline faces nobody sees or that would cover the screen: in the recess, under the cabinet and the ice."""
    bm = bmesh.new()
    bm.from_mesh(ol.data)
    bm.normal_update()
    gone = [f for f in bm.faces if in_recess(f.calc_center_median()) or (f.normal.z < -0.9 and f.calc_center_median().z < FOOT + 0.01)]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(ol.data)
    bm.free()


def resmooth(o, deg):
    clean(o.data)
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.set_sharp_from_angle(angle=math.radians(deg))
    select([o])
    o.modifiers.new("WN", "WEIGHTED_NORMAL").keep_sharp = True
    bpy.ops.object.modifier_apply(modifier="WN")


def sweep(do, dol, io, step=5):
    """How many door angles (0..OPEN, every `step` degrees) put the door or its outline into the ice."""
    from mathutils.bvhtree import BVHTree
    ice_tree = BVHTree.FromPolygons([io.matrix_world @ v.co for v in io.data.vertices], [p.vertices for p in io.data.polygons])
    bad = 0
    for a in range(0, OPEN + 1, step):
        turn = Matrix.Translation(HINGE) @ Matrix.Rotation(-math.radians(a), 4, Z)
        for o in (do, dol):
            tr = BVHTree.FromPolygons([turn @ v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons])
            bad += bool(tr.overlap(ice_tree))
    return bad


def volume(o):
    return sum(p.normal.dot(p.center) * p.area for p in o.data.polygons) / 3


# ---------------------------------------------------------------- painting
def frost_field(P):
    """0 at a lump's centre, 1 on its surface, more further out (the nearest lump, in its own half sizes)."""
    d = np.full(len(P), 9.0)
    for c, s in LUMPS:
        d = np.minimum(d, np.linalg.norm((P - np.array(c)) / np.array(s), axis=1))
    for b, t, r in SPIKES:
        b, t = np.array(b), np.array(t)
        k = np.clip(((P - b) @ (t - b)) / ((t - b) @ (t - b)), 0, 1)
        d = np.minimum(d, np.linalg.norm(P - b - k[:, None] * (t - b), axis=1) / (r * 2.2) + 0.15)
    return d


def cracks(P, sel):
    """Straight crack lines: the borders between every other cell of a few random points scattered through each lump."""
    rng = np.random.default_rng(11)
    seeds = np.concatenate([np.array(c) + np.array(s) * rng.uniform(-1, 1, (5, 3)) for c, s in LUMPS]).astype(np.float32)
    k = np.flatnonzero(sel)
    out = np.zeros(len(P), bool)
    for a in range(0, len(k), 50000):
        i = k[a:a + 50000]
        d = np.linalg.norm(P[i, None, :].astype(np.float32) - seeds[None], axis=2)
        o = np.argsort(d, axis=1)[:, :2]
        d1, d2 = np.take_along_axis(d, o, 1).T
        out[i] = (d2 - d1 < 0.007) & ((o[:, 0] + o[:, 1]) % 3 == 0)
    return out


def paint(c):
    x, y, z = c.P.T
    nz, l = c.N[:, 2], c.N @ LIGHT
    cab, bz, ic, ft = c.mat == BODY, c.mat == BEZEL, c.mat == ICE, c.mat == FEET
    # the cabinet: flat two-tone, the shadow tone on the sides away from the light; steel grey chamfers
    c.put(cab & (l < -0.05), BODY_D)
    c.put(cab & (c.ch == 1), EDGE)
    front = cab & (c.N[:, 1] < -0.9)  # two upright gloss stripes down the front's left side
    c.put(front & (x > -0.27) & (x < -0.215), EDGE, 0.45)
    c.put(front & (x > -0.19) & (x < -0.175), EDGE, 0.3)
    c.put(ft & (l < 0), BODY_D * 0.85)
    c.put(on(c, "handle"), EDGE)
    c.put(on(c, "handle") & (l > 0.3), GLEAM, 0.35)
    # inside: frosted white, a frost crust along its floor and in its corners
    (x0, x1), (y0, y1), (z0, z1) = INNER
    e = 0.002
    inside = cab & ~on(c, "door", "handle") & (x > x0 - e) & (x < x1 + e) & (y > -HW - e) & (y < y1 + e) & (z > z0 - e) & (z < z1 + e)
    c.put(inside, INTERIOR)
    crust = np.minimum.reduce([z - z0, x - x0, x1 - x, y1 - y]) + 0.03 * noise3(c.P * 14, 21)
    c.put(inside & (crust < 0.03), COLORS[ICE])
    c.put(inside & (crust >= 0.03) & (crust < 0.036), ICE_M)
    # the recess floor: the screen's dark back colour, a hair larger than the screen
    floor = cab & (np.abs(x) < SX / 2 + 0.002) & (z > SZ[0] - 0.002) & (z < SZ[1] + 0.002) & (y < -HW + 0.001)
    c.put(floor, COLORS[BEZEL])
    # the bezel: glossy, a gleam on its rim's top and lit corner
    c.put(bz & (nz > 0.6), GLEAM, 0.22)
    c.put(bz & (c.N[:, 1] < -0.9) & (z > ZC + 0.06) & (x < -0.05), GLEAM, 0.12)
    # back: vent slots in the service recess's upper part, a socket in its lower part
    srv = on(c, "service")
    xs, zs = x[srv], z[srv]  # an ink frame round the recess's floor
    c.put(srv & ((np.abs(x - xs.min()) < 0.007) | (np.abs(x - xs.max()) < 0.007) | (np.abs(z - zs.min()) < 0.007) | (np.abs(z - zs.max()) < 0.007)), kit.INK)
    c.put(srv & (np.abs(x) < 0.12) & (z > 1.02) & (z < 1.42) & (np.mod(z - 1.02, 0.05) < 0.02), kit.INK)
    c.put(srv & (np.abs(x) < 0.12) & (z > 1.02) & (z < 1.42) & (np.mod(z - 1.02, 0.05) >= 0.02) & (np.mod(z - 1.02, 0.05) < 0.026), EDGE)
    sock = srv & (np.abs(x) < 0.06) & (np.abs(z - 0.42) < 0.045)
    c.put(sock, kit.INK)
    c.put(sock & (np.abs(x) < 0.048) & (np.abs(z - 0.42) < 0.033), EDGE)
    c.put(srv & (np.hypot(np.abs(x) - 0.02, z - 0.42) < 0.009), kit.INK)
    # frost on the cabinet round every lump: ragged white, a blue rim, cold specks further out
    fr = frost_field(c.P) + 0.35 * noise3(c.P * 9, 3)
    metal = cab & ~floor & ~inside
    c.put(metal & (fr < 2.0) & (noise3(c.P * 55, 5) > 0.42), ICE_M, 0.8)
    c.put(metal & (fr < 1.55), ICE_D)
    c.put(metal & (fr < 1.42), ICE_M)
    c.put(metal & (fr < 1.28), COLORS[ICE])
    # the ice: crisp facets, white where lit, cyan on the sides, blue away from the light; dark blue cracks
    c.put(ic & (l < 0.2), ICE_M)
    c.put(ic & ((l < -0.75) | (nz < -0.5)), ICE_D)
    c.put(ic & (nz > 0.55), COLORS[ICE])  # tops stay snow white from every side
    c.put(ic & (l > 0.7) & (nz > 0.3), ICE_L, 0.8)
    c.put(cracks(c.P, ic), CRACK)
    c.base = c.rgb.copy()


def main():
    draft = "draft" in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for cl in list(bpy.data.collections):
        bpy.data.collections.remove(cl)
    coll, work = scene("CryoChiller_Comic_Roblox")
    B, I, D = body(), ice(), door()
    cull([[B, I], [D]])
    # nobody sees under the cabinet or under the feet; ice pressed onto the ground: no bottom either
    drop_faces(B, lambda c, n: n.z < -0.99 and c.z < FOOT + 1e-3)
    drop_faces(I, lambda c, n: n.z < -0.99 and c.z < 1e-3)
    olmat = material("Mat_Chiller_Outline", col=kit.INK)
    ol = outline("Chiller_Outline", [B, I], V(), OUTLINE_T, olmat, coll, floor=0.0)
    trim(ol)
    dol = outline("Chiller_Door_Outline", [D], HINGE, OUTLINE_T, olmat, coll, floor=-99)
    bo, io, do = to_object(B, work, []), to_object(I, work, []), to_object(D, work, [])
    resmooth(io, SMOOTH_ICE)  # every facet of the ice turns more than this: flat, crystalline
    sf = screen(coll)
    bpy.context.view_layer.update()
    # texels where they show: less under things and behind, more on the bezel and the crystals
    grow = {T("bezel"): 1.6, T("spike"): 1.3, T("ice"): 1.15, T("foot"): 0.6, T("service"): 1.2, T("handle"): 1.5}

    def scale(o, isl):
        tag = o.data.attributes["Tag"].data[isl[0].index].value
        return grow.get(tag, 1.0) * (0.4 if all(f.normal.z < -0.7 for f in isl) else 1.0)

    unwrap([bo, do, io], scale=scale, margin=0.003)
    c = Paint([bo, do, io], bake_ao([bo, do, io], [], "AO_Chiller", (0.02, 0.22)), COLORS)
    c.flat(T("ice"), T("spike"))
    c.coat(up=1.0, down=1.0)
    paint(c)
    c.edges(ink=0.006, pale=0.005, rough=8, glint=1.5, chamfer=0.6)
    c.shade(far=0.45, dark=0.82, pitch=0, near=0.28)
    px = c.image()
    px[-12:, -12:, :3] = kit.INK  # (nothing is unwrapped there) the outline's corner, for a game copy that joins it in
    mat = material("Mat_Chiller", img=save_image(os.path.join(HERE, "Tex_Chiller.png"), px))
    for o in (bo, do, io):
        for a in ("Mat", "Tag", "Chamfer", "Solid"):
            if a in o.data.attributes:
                o.data.attributes.remove(o.data.attributes[a])
        o.data.materials.clear()
        o.data.materials.append(mat)
        work.objects.unlink(o)
        coll.objects.link(o)
    drop(work)
    for o in (ol, dol):
        for p in o.data.uv_layers[0].data:
            p.uv = (0.993, 0.993)
    ob = {o.name: o for o in (bo, do, io, sf, ol, dol)}
    assert set(ob) == {"Chiller_Body", "Chiller_Door", "Chiller_IceFrost", "Chiller_ScreenFace", "Chiller_Outline",
                       "Chiller_Door_Outline"}, sorted(ob)
    bpy.context.view_layer.update()

    c0 = V((0, 0, 0.85))
    views = [("front", V((0, -3.4, 0.95)), c0, 50), ("34", V((1.9, -2.5, 1.5)), c0, 50), ("left34", V((-1.9, -2.4, 1.3)), c0, 50),
             ("back", V((-1.7, 2.6, 1.4)), c0, 50), ("side", V((3.3, -0.2, 0.9)), c0, 50), ("top", V((0.4, -1.0, 3.2)), V((0, 0, 1.3)), 50),
             ("screen", V((0.45, -1.8, 1.6)), V((0, -0.34, ZC)), 50), ("ice", V((1.3, -1.3, 0.75)), V((0.34, -0.3, 0.55)), 45)]
    preview(HERE, [(f"Chiller_{n}", a, b, f) for n, a, b, f in views], res=(1000, 1200))
    for o in (do, dol):  # the door open, the frosted inside
        o.rotation_euler.z = -math.radians(OPEN)
    preview(HERE, [("Chiller_open", V((1.2, -2.9, 1.3)), c0, 50)], res=(1000, 1200))
    for o in (do, dol):
        o.rotation_euler.z = 0
    preview(HERE, [("Chiller_scale", V((0.6, -4.6, 1.1)), V((0.6, 0, 0.85)), 45)], res=(1200, 1000), stand=V((1.1, 0, 0)))
    outlines = [ol.name, dol.name]
    body_t = sum(tris(o) for n, o in ob.items() if n not in outlines)
    print("TRIS", {n: tris(o) for n, o in ob.items()}, "body", body_t, "with outlines", body_t + tris(ol) + tris(dol))
    print("DOOR SWEEP", sweep(do, dol, io))
    if draft:
        print("ZFIGHT", zfight([bo, do, io, sf]))
        return
    piv = {sf.name: (0, SCREEN_Y, ZC), do.name: HINGE, dol.name: HINGE}
    # (the brief's 700-1600 / 2500 was for a solid cabinet; the hollow one with a door costs more)
    lo, hi = check(ob, outlines, (700, 2200), 3400, pivots=piv, zfight=False)
    assert zfight([bo, do, io, sf]) == 0, "z-fights"
    assert sweep(do, dol, io) == 0, "the door hits the ice as it swings"
    # the cabinet: 0.68 x 0.68 (+ the bezel's 0.018 in front) x 1.65, its base's middle on the origin
    lb, hb = bounds([bo])
    for want, got in ((2 * HW, hb.x - lb.x), (2 * HW + PROUD, hb.y - lb.y), (H, hb.z - lb.z)):
        assert abs(got - want) < 1e-4, ("size", want, got)
    assert abs(lb.z) < 1e-5 and abs(lb.x + hb.x) < 1e-5 and abs(hb.y - HW) < 1e-5, ("origin: middle of the base", lb, hb)
    assert lo.z > -1e-5, "under the ground"
    # the screen: 4 vertices, one flat rectangle 0.44 x 0.21 looking along -Y, 4 mm off the floor, inside the opening
    me = sf.data
    assert len(me.vertices) == 4 and tris(sf) == 2 and len(me.polygons) == 1, "screen: not one quad"
    assert (me.polygons[0].normal - V((0, -1, 0))).length < 1e-6, "screen: not facing -Y"
    assert all(abs(v.co.y) < 1e-9 for v in me.vertices), "screen: not flat"
    sw, sh = (max(v.co[i] for v in me.vertices) - min(v.co[i] for v in me.vertices) for i in (0, 2))
    assert abs(sw - SCREEN[0]) < 1e-6 and abs(sh - SCREEN[1]) < 1e-6, ("screen size", sw, sh)
    assert abs(sum((v.co for v in me.vertices), V()).length) < 1e-9, "screen: origin not in its middle"
    hx, hz = SX / 2 - R_IN, (SZ[1] - SZ[0]) / 2 - R_IN
    assert math.hypot(SCREEN[0] / 2 - hx, SCREEN[1] / 2 - hz) < R_IN, "screen: corners poke past the rounded opening"
    # nothing visible in front of the screen: rays from it straight out meet no face turned towards a viewer there
    # (the outline's copy of the cabinet front lies in front of it, but faces away: back-face culled)
    from mathutils.bvhtree import BVHTree
    for o in (bo, io, ol):
        tr = BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons])
        for i in range(9):
            for j in range(5):
                p = V(((i / 8 - 0.5) * SCREEN[0] * 0.98, SCREEN_Y - 1e-4, ZC + (j / 4 - 0.5) * SCREEN[1] * 0.98))
                while True:
                    hit, n, _, _ = tr.ray_cast(p, V((0, -1, 0)), 5.0)
                    if hit is None:
                        break
                    assert n.y > 0, (o.name, "covers the screen", p)
                    p = hit + V((0, -1e-4, 0))
    for o in (bo, do, io):
        assert volume(o) > 0, (o.name, "normals in")
    assert volume(ol) < 0 and volume(dol) < 0, "outline not inverted"
    path = os.path.join(HERE, "CryoChiller.fbx")
    export(path, list(ob.values()))
    check_fbx(path, ob, 1, pivots=piv)
    for o, parent in ((ol, bo), (dol, do)):
        o.parent = parent
        o.matrix_parent_inverse = parent.matrix_world.inverted()
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    for im in bpy.data.images:
        if im.filepath:
            im.name = bpy.path.display_name_from_filepath(im.filepath)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "CryoChiller_Comic_Roblox.blend"), compress=True)
    print("DONE")


if __name__ == "__main__":
    main()
