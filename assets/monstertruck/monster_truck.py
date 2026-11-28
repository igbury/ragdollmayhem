# Comic (cel-shaded) monster truck with a clean SUV body for Roblox: 11 MeshParts (body, chassis, two axles,
# four wheels, suspension, front and rear lights), one 2048 atlas with baked two-tone AO, ink panel lines,
# hatching under the arches, cel strokes and the beadlock bolts, plus a black inverted-hull outline.
# No graphics, logos or text anywhere: one plain crimson paint job. Reuses the COSMIC bike's builder, unwrap,
# bake and outline (assets/bike/cosmic_bike.py).
# Headless (does not touch an open Blender session):
#   blender -b --factory-startup -P assets/monstertruck/monster_truck.py
# Writes next to this file: MonsterTruck.fbx (texture embedded), MonsterTruck_Albedo_2048.png,
# MonsterTruck_Decal.png (the ink layer), monster_truck.blend, preview_side.png, preview_34.png, preview_front.png.
# Axes: metres, +Z up, faces -Y, tyres rest on Z = 0. FBX pre-scaled to 1 stud = 0.28 m. Keep DoubleSided = false.
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bike"))
import cosmic_bike as cb  # noqa: E402
from cosmic_bike import Part, X, Z, bezier, cyl_x, hexc, line, lin, loft, rho, tube, annulus  # noqa: E402

cb.HERE, cb.SIZE, cb.ALBEDO = HERE, 2048, "MonsterTruck_Albedo_2048.png"

PAINT, PAINT_HI = hexc("#C41624"), hexc("#F24957")
FRAME, EDGE = hexc("#1B1E23"), hexc("#3E4550")
TIRE, TREAD = hexc("#22252A"), hexc("#383D45")
BLUE = hexc("#1A75D1")  # accent, variant A: beadlocks, axles, links
CHROME, CH_HI, CH_SH = hexc("#C5D3E0"), hexc("#FFFFFF"), hexc("#5C6975")
GLASS, SEAT, WELL = hexc("#26323D"), hexc("#2B3038"), hexc("#14161A")
LIGHT, TAIL, WHITE, INK = hexc("#FFF4D6"), hexc("#E01F2B"), hexc("#FFFFFF"), hexc("#050505")

# ---------------------------------------------------------------- layout (metres)
R_OUT = 0.825  # tyre radius to the lug tops: 1.65 m, about an R15 avatar's height
R_TREAD, LUG_IN = 0.77, 0.70  # carcass tread face, where the lugs are buried
TW = 0.5  # tyre half width
TRACK, WB = 1.25, 1.72  # hub x, hub y
HUBS = {"FL": V((-TRACK, -WB, R_OUT)), "FR": V((TRACK, -WB, R_OUT)),
        "RL": V((-TRACK, WB, R_OUT)), "RR": V((TRACK, WB, R_OUT))}
PIVOT = V((0, 0, 1.35))  # body, chassis, suspension and lights: centre, at the frame rails' height
BW = 1.1  # body half width
Z_ROCK, Z_BELT, Z_ROOF = 1.72, 2.45, 3.2
Y_NOSE, Y_TAIL, Y_COWL, Y_BPIL = -2.6, 2.5, -0.9, 0.45
ARCH = 1.3  # wheel-arch radius round the hub: cut high and wide


def arch_z(y, hub_y):
    return R_OUT + math.sqrt(max(ARCH ** 2 - (y - hub_y) ** 2, 0))


# ---------------------------------------------------------------- helpers on top of cosmic_bike.Part
FACES = (((0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1)), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)),
         ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)), ((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1)),
         ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)))


def hexa(P, corner, col, hull=False, col_fn=None, drop=None):
    """A deformed box from corner(i, j, k) -> point; col_fn(normal) recolours a face; drop(normal) leaves it out."""
    pts = {k: corner(*k) for k in ((i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1))}
    mid = sum(pts.values(), V()) / 8
    vs = {k: P.v(p) for k, p in pts.items()}
    for quad in FACES:
        f = P.face([vs[k] for k in quad], col, mid, hull)
        if drop and drop(f.normal):
            P.bm.faces.remove(f)
            continue
        c = col_fn(f.normal) if col_fn else None
        if c:
            for lp in f.loops:
                lp[P.col] = lin(c)
    for v in vs.values():
        if not v.link_faces:
            P.bm.verts.remove(v)


def aabb(P, lo, hi, col, hull=False, col_fn=None):
    hexa(P, lambda i, j, k: V((hi.x if i else lo.x, hi.y if j else lo.y, hi.z if k else lo.z)), col, hull, col_fn)


def disc(P, c, r, sign, col, seg=16):
    """A flat round face across X, facing sign * X."""
    P.face([P.v(c + rho(2 * math.pi * k / seg) * r) for k in range(seg)], col, c - X * sign * 0.1, False)


def ball(P, c, r, col, n=8, rings=5, hull=False):
    lats = [math.pi * (i + 0.5) / rings - math.pi / 2 for i in range(rings)]
    rs = [[P.v(c + V((math.cos(t) * math.cos(a), math.cos(t) * math.sin(a), math.sin(t))) * r)
           for a in (2 * math.pi * k / n for k in range(n))] for t in lats]
    loft(P, rs, [c + Z * math.sin(t) * r for t in lats], col, caps=(True, True), hull=hull)


def edge_paint(t, n):  # dark steel with lighter top edges
    return (EDGE, 0) if n.z > 0.5 else None


def chrome_paint(t, n):  # comic chrome: a hard white stripe on top, shadow underneath
    return (CH_HI, 0) if n.z > 0.45 else (CH_SH, 0) if n.z < -0.3 else None


def chrome_fn(n):
    return CH_HI if n.z > 0.45 else CH_SH if n.z < -0.3 else None


def pipe(P, pts, r, col, n=6, hull=False, paint=edge_paint, caps=(True, True)):
    tube(P, pts, r, col, n=n, caps=caps, hull=hull, paint=paint)


# ---------------------------------------------------------------- parts
def lower_body(P):
    """The slab-sided SUV body below the beltline: its side silhouette with both arches cut out, extruded
    across the width. Arch and underside faces are the dark wheel well; the cabin floor is dark too."""
    half = math.sqrt(ARCH ** 2 - (Z_ROCK - R_OUT) ** 2)
    prof, arch = [], []
    for hub_y, y0, y1 in ((-WB, Y_NOSE, -WB + half), (WB, WB - half, Y_TAIL)):
        for k in range(9):
            y = y0 + (y1 - y0) * k / 8
            prof.append((y, arch_z(y, hub_y)))
            arch.append(True)
    prof += [(Y_TAIL, Z_BELT), (Y_BPIL + 0.07, Z_BELT), (Y_COWL, Z_BELT), (Y_NOSE + 0.15, Z_BELT), (Y_NOSE, 2.3)]
    arch += [False] * 5
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(prof, prof[1:] + prof[:1]))
    if area < 0:
        prof.reverse()
        arch.reverse()
    sides = [[P.v(V((x, y, z))) for y, z in prof] for x in (-BW, BW)]
    for x, ring in zip((-BW, BW), sides):
        P.face(ring, PAINT, V((x, 0, 2.0)) - X * math.copysign(1, x), True)
    m = len(prof)
    for i in range(m):
        i2 = (i + 1) % m
        (y0, z0), (y1, z1) = prof[i], prof[i2]
        n = V((0, z1 - z0, -(y1 - y0))).normalized()  # outward for a counter-clockwise (y, z) outline
        if n.z > 0.7:  # hood, cabin floor (dark, seen through the open windows), rear (under the greenhouse)
            col = WELL if Y_COWL - 0.01 < (y0 + y1) / 2 < Y_BPIL + 0.07 else PAINT
        elif (arch[i] and arch[i2]) or n.z < -0.7:
            col = WELL  # wheel wells and the underside
        else:
            col = PAINT
        vs = [sides[0][i], sides[0][i2], sides[1][i2], sides[1][i]]
        c = sum((v.co for v in vs), V()) / 4
        P.face(vs, col, c - n, True)


def body():
    P = Part("Truck_Body", PIVOT, 0.03)
    lower_body(P)
    # greenhouse: windshield, A-pillars, roof, B-pillar, the closed rear quarter (no rear side windows)
    wb, wt = V((0, Y_COWL, Z_BELT)), V((0, -0.38, 3.1))
    nrm = (wt - wb).cross(X).normalized()
    hexa(P, lambda i, j, k: (wb if not j else wt) + X * (1 if i else -1) * (BW - 0.1 if not j else BW - 0.14)
         + nrm * (0.04 if k else 0.0), GLASS, True)
    for sx in (-1, 1):
        pipe(P, [V((sx * (BW - 0.06), Y_COWL - 0.03, Z_BELT)), V((sx * (BW - 0.08), -0.4, 3.12))], 0.07, PAINT,
             n=4, hull=True, paint=None)
        aabb(P, V((min(sx * BW, sx * (BW - 0.12)), Y_BPIL - 0.07, Z_BELT)), V((max(sx * BW, sx * (BW - 0.12)), Y_BPIL + 0.07, 3.1)),
             PAINT, True)  # B-pillar
        aabb(P, V((min(sx * BW, sx * (BW - 0.1)), Y_COWL, Z_BELT)), V((max(sx * BW, sx * (BW - 0.1)), Y_BPIL, Z_BELT + 0.04)),
             PAINT)  # door top under the open window
        m0 = V((sx * BW, -0.78, 2.5))  # mirror
        aabb(P, V((min(m0.x, m0.x + sx * 0.25), -0.84, 2.48)), V((max(m0.x, m0.x + sx * 0.25), -0.74, 2.68)), FRAME)
    aabb(P, V((-BW + 0.02, -0.42, 3.06)), V((BW - 0.02, Y_TAIL, Z_ROOF)), PAINT, True)  # roof
    aabb(P, V((-BW, Y_BPIL + 0.07, Z_BELT)), V((BW, Y_TAIL, 3.08)), PAINT, True,
         col_fn=lambda n: WELL if n.y < -0.9 else None)  # rear quarter, its cabin-side face dark
    aabb(P, V((-0.8, Y_TAIL, 2.56)), V((0.8, Y_TAIL + 0.03, 3.0)), GLASS)  # rear window
    # front: grille (chrome surround, dark back, three chrome ribs)
    aabb(P, V((-0.62, Y_NOSE - 0.06, 1.92)), V((0.62, Y_NOSE + 0.02, 2.32)), CHROME, col_fn=chrome_fn)
    aabb(P, V((-0.54, Y_NOSE - 0.075, 1.98)), V((0.54, Y_NOSE - 0.05, 2.26)), WELL)
    for z in (2.04, 2.12, 2.2):
        aabb(P, V((-0.54, Y_NOSE - 0.095, z - 0.018)), V((0.54, Y_NOSE - 0.07, z + 0.018)), CHROME, col_fn=chrome_fn)
    # cabin: seat, steering wheel and the black safety cage seen through the open windows
    aabb(P, V((-0.32, -0.05, Z_BELT)), V((0.32, 0.32, 2.6)), SEAT)
    aabb(P, V((-0.32, 0.26, 2.6)), V((0.32, 0.38, 3.0)), SEAT)
    sw = V((0, -0.42, 2.82))
    tube(P, [sw + V((math.cos(a) * 0.17, math.sin(a) * 0.05, math.sin(a) * 0.15)) for a in (2 * math.pi * k / 8 for k in range(8))],
         0.02, FRAME, n=4, closed=True)
    tube(P, [sw, sw + V((0, 0.25, -0.2))], 0.02, FRAME, n=4)
    for sx in (-1, 1):
        x = sx * 0.88
        pipe(P, [V((x, 0.36, Z_BELT)), V((x, 0.36, 3.0))], 0.04, FRAME, paint=None)  # main hoop
        pipe(P, [V((x, -0.72, Z_BELT)), V((sx * 0.84, -0.4, 3.0))], 0.04, FRAME, paint=None)  # A-pillar bars
        pipe(P, [V((sx * 0.84, -0.4, 3.0)), V((x, 0.36, 3.0))], 0.04, FRAME, paint=None)  # roof bars
        pipe(P, [V((sx * 0.98, -0.68, 2.52)), V((sx * 0.98, 0.34, 2.95))], 0.035, FRAME, paint=None)  # door X
        pipe(P, [V((sx * 0.98, -0.6, 2.95)), V((sx * 0.98, 0.34, 2.52))], 0.035, FRAME, paint=None)
    pipe(P, [V((-0.88, 0.36, 3.0)), V((0.88, 0.36, 3.0))], 0.04, FRAME, paint=None)
    pipe(P, [V((-0.88, 0.36, 2.6)), V((0.88, 0.36, 2.95))], 0.035, FRAME, paint=None)  # hoop diagonal
    return P


def chassis():
    P = Part("Truck_Chassis", PIVOT, 0.025)
    for sx in (-1, 1):
        cb.box(P, V((sx * 0.55, -2.35, 1.35)), V((sx * 0.55, 2.35, 1.35)), 0.08, 0.1, FRAME, hull=True)  # main rails
        pipe(P, line(V((sx * 0.6, -2.2, 1.66)), V((sx * 0.6, 2.2, 1.66))), 0.045, FRAME, hull=True)  # upper rails
        for y in (-2.2, -1.0, 0.9, 2.2):
            pipe(P, [V((sx * 0.56, y, 1.42)), V((sx * 0.6, y, 1.66))], 0.04, FRAME)
        for y0, y1 in ((-2.2, -1.0), (-1.0, 0.9), (0.9, 2.2)):
            pipe(P, [V((sx * 0.57, y0, 1.42)), V((sx * 0.6, y1, 1.64))], 0.035, FRAME)
        # side plate with the X cut-out: a frame and the two diagonals
        x, y0, y1, z0, z1 = sx * 0.7, -0.35, 0.75, 1.05, 1.6
        c = [V((x, y0, z0)), V((x, y1, z0)), V((x, y1, z1)), V((x, y0, z1))]
        for a, b in zip(c, c[1:] + c[:1]):
            cb.box(P, a, b, 0.03, 0.06, FRAME, hull=True)
        cb.box(P, c[0], c[2], 0.03, 0.06, FRAME)
        cb.box(P, c[1], c[3], 0.03, 0.06, FRAME)
        pipe(P, [V((sx * 0.55, y0, 1.3)), V((x, y0, 1.3))], 0.04, FRAME)
        pipe(P, [V((sx * 0.55, y1, 1.3)), V((x, y1, 1.3))], 0.04, FRAME)
        # headers: two thick bent pipes per side, out of the block and down behind the front axle
        for k, y in enumerate((-1.25, -0.85)):
            p0 = V((sx * 0.4, y, 1.58))
            pts = bezier(p0, p0 + V((sx * 0.32, 0.0, 0.0)), V((sx * (0.82 - 0.06 * k), y + 0.25, 1.25)),
                         V((sx * (0.78 - 0.06 * k), y + 1.0 + 0.15 * k, 0.95)), k=8)
            pipe(P, pts, 0.06, FRAME, hull=True)
    for y in (-2.3, -1.0, 0.9, 2.3):
        pipe(P, [V((-0.55, y, 1.35)), V((0.55, y, 1.35))], 0.05, FRAME)
    aabb(P, V((-0.38, -1.5, 1.22)), V((0.38, -0.4, 1.74)), EDGE, True)  # engine block (blockout)
    for sx in (-1, 1):
        aabb(P, V((sx * 0.12, -1.45, 1.74)), V((sx * 0.34, -0.45, 1.82)), FRAME,
             col_fn=lambda n: EDGE if n.z > 0.5 else None)  # valve covers
    return P


def axle(name, hub_y):
    P = Part(name, V((0, hub_y, R_OUT)), 0.03)
    c = V((0, hub_y, R_OUT))
    tube(P, line(c - X * 0.78, c + X * 0.78, 2), 0.1, BLUE, n=8, hull=True)
    ball(P, c, 0.27, BLUE, hull=True)  # differential
    to_mid = 1 if hub_y < 0 else -1
    cyl = [c, c + V((0, to_mid * 0.45, 0.03))]
    tube(P, cyl, 0.12, BLUE, n=8, caps=(False, True), hull=True)  # pinion snout, toward the middle
    for sx in (-1, 1):
        cyl_x(P, c, sx * 0.6, sx * 0.76, 0.2, FRAME, n=10)  # hubs
        aabb(P, c + V((sx * 0.45, -0.06, -0.2)), c + V((sx * 0.55, 0.06, 0.16)), BLUE)  # link / shock brackets
    return P


def wheel():
    """The front-left wheel; the others are copies of it (the right ones turned round) sharing its UVs."""
    hub = HUBS["FL"]
    P = Part("Truck_Wheel_FL", hub, 0.04)
    seg = 24
    prof = [(0.47, 0.47), (0.6, 0.5), (0.72, 0.47), (R_TREAD, 0.36), (R_TREAD, -0.36), (0.72, -0.47), (0.6, -0.5), (0.47, -0.47)]
    rings, cents = [], []
    for k in range(seg):
        d = rho(2 * math.pi * k / seg)
        rings.append([P.v(hub + d * r + X * x) for r, x in prof])
        cents.append(hub + d * 0.62)
    # the open profile: lofted face by face so the hidden inner band can be left out
    for k in range(seg):
        k2 = (k + 1) % seg
        mid = (cents[k] + cents[k2]) / 2
        for j in range(len(prof) - 1):
            P.face([rings[k][j], rings[k][j + 1], rings[k2][j + 1], rings[k2][j]], TIRE, mid, True)
    # chevron lugs: 16 pairs, one pair centred on the ground
    pitch, wa, sl = 2 * math.pi / 16, 0.12, 0.16

    def lug(a0, side):
        def corner(i, j, k):
            x = side * (0.05 if not j else 0.5)
            a = a0 + (sl * j) + (wa / 2 if i else -wa / 2)
            r = R_OUT / math.cos(wa / 2) if k else LUG_IN
            return hub + rho(a) * r + X * x
        hexa(P, corner, TREAD, col_fn=lambda n: TIRE if n.dot((corner(0, 0, 1) + corner(1, 1, 1)) / 2 - hub) > 0 and
             abs(n.x) < 0.5 and n.dot(rho(a0 + sl / 2)) > 0.8 else None,
             drop=lambda n: n.dot(rho(a0 + sl / 2)) < -0.8)
    for k in range(16):
        a0 = -math.pi / 2 - sl / 2 + pitch * k
        lug(a0, -1)
        lug(a0, 1)
    # rim: blue beadlock ring (its bolts are on the ink layer), deep dark barrel, dish and hub; inner side shut
    annulus(P, hub, 0.38, 0.49, -0.49, -0.44, BLUE, seg=seg, paint=lambda t, n: (BLUE, 3) if n.x < -0.7 else None)
    annulus(P, hub, 0.355, 0.38, -0.44, -0.2, FRAME, seg=16)
    disc(P, hub - X * 0.2, 0.36, -1, FRAME)
    cyl_x(P, hub, -0.2, -0.32, 0.13, EDGE, n=10)
    disc(P, hub + X * 0.47, 0.475, 1, FRAME)
    return P


def suspension():
    P = Part("Truck_Suspension_Visual", PIVOT, 0)
    for hub in HUBS.values():
        sx, inward = math.copysign(1, hub.x), -math.copysign(1, hub.y)
        for dy in (-0.24, 0.24):  # two tall shocks per wheel: black body up top, silver shaft below
            lo = V((sx * 0.62, hub.y + dy, 0.98))
            hi = V((sx * 0.8, hub.y + dy * 1.15, 2.05))
            mid = lo.lerp(hi, 0.42)
            tube(P, [lo, mid.lerp(hi, 0.15)], 0.042, CHROME, n=6, paint=chrome_paint)
            tube(P, [mid, hi], 0.1, FRAME, n=8, caps=(True, True), paint=edge_paint)
        a = V((sx * 0.5, hub.y, R_OUT))  # 4-link: two long lower links and an upper one per side
        tube(P, [a + V((0, 0, -0.12)), V((sx * 0.55, hub.y + inward * 1.3, 1.2))], 0.055, BLUE, n=6, caps=(True, True))
        tube(P, [V((sx * 0.22, hub.y, 1.08)), V((sx * 0.32, hub.y + inward * 1.05, 1.5))], 0.05, BLUE, n=6, caps=(True, True))
    return P


def lights(name, front):
    P = Part(name, PIVOT, 0)
    for sx in (-1, 1):
        if front:  # big square headlights either side of the grille
            aabb(P, V((min(sx * 0.66, sx * 1.02), Y_NOSE - 0.045, 2.0)), V((max(sx * 0.66, sx * 1.02), Y_NOSE + 0.02, 2.28)), LIGHT)
        else:  # tall tail lights on the rear corners
            aabb(P, V((min(sx * 0.9, sx * 1.08), Y_TAIL - 0.02, 2.0)), V((max(sx * 0.9, sx * 1.08), Y_TAIL + 0.04, 2.95)), TAIL)
    return P


# ---------------------------------------------------------------- the ink layer (decal), drawn in world units
Q = {1: ((0, 0), (-2.7, 2.7), (1.5, 3.25)),   # body sides: (y, z)
     2: ((1, 0), (-1.2, 1.2), (-2.7, 2.7)),   # top: (x, y)
     3: ((0, 1), (-0.5, 0.5), (-0.5, 0.5)),   # beadlock face: (y, z) from the hub
     4: ((1, 1), (-1.2, 1.2), (1.5, 3.25))}   # front, back and glass: (x, z)


def decal_coords(k, p, pivot):
    (qu, qv), (a0, a1), (b0, b1) = Q[k]
    a, b = {1: (p.y, p.z), 2: (p.x, p.y), 3: (p.y - pivot.y, p.z - pivot.z), 4: (p.x, p.z)}[k]
    return 0.5 * (qu + (a - a0) / (a1 - a0)), 0.5 * (qv + (b - b0) / (b1 - b0))


def make_decal():
    S, H = 2048, 1024
    img = np.zeros((S, S, 4), np.float32)

    class Q_:
        def __init__(self, k):
            (qu, qv), (a0, a1), (b0, b1) = Q[k]
            self.sub = img[qv * H:(qv + 1) * H, qu * H:(qu + 1) * H]
            t = (np.arange(H) + 0.5) / H
            self.A, self.B = np.meshgrid(a0 + t * (a1 - a0), b0 + t * (b1 - b0))

        def put(self, mask, c, alpha=1.0):
            self.sub[mask] = (*c, alpha)

        def seg(self, p0, p1, w, c):
            pa, pb = self.A - p0[0], self.B - p0[1]
            da, db = p1[0] - p0[0], p1[1] - p0[1]
            t = np.clip((pa * da + pb * db) / max(da * da + db * db, 1e-9), 0, 1)
            self.put((pa - t * da) ** 2 + (pb - t * db) ** 2 < (w / 2) ** 2, c)

        def rect(self, a0, a1, b0, b1, c):
            self.put((self.A >= a0) & (self.A <= a1) & (self.B >= b0) & (self.B <= b1), c)

        def ring(self, ca, cb_, r, w, c):
            self.put(np.abs(np.hypot(self.A - ca, self.B - cb_) - r) < w / 2, c)

        def hexagon(self, ca, cb_, r, c):
            a, b = self.A - ca, self.B - cb_
            m = np.ones_like(a, bool)
            for ang in (0, 60, 120):
                t = math.radians(ang)
                m &= np.abs(a * math.cos(t) + b * math.sin(t)) <= r * 0.866
            self.put(m, c)

    w = 0.028  # ink line width (m)
    s = Q_(1)  # ---- sides
    for hub_y in (-WB, WB):  # hatching just under each arch lip, then the lip's ink line
        r = np.hypot(s.A - hub_y, s.B - R_OUT)
        band = (r > ARCH) & (r < ARCH + 0.16) & (s.B > R_OUT + 0.5)
        s.put(band & (np.mod((s.A + s.B) / 0.07, 1) < 0.22), INK)
        s.ring(hub_y, R_OUT, ARCH + 0.012, 0.035, INK)
    s.rect(-2.55, 2.45, 2.235, 2.285, PAINT_HI)  # cel light band above the body crease
    s.seg((-2.55, 2.2), (2.45, 2.2), w, INK)  # body crease
    s.seg((-2.55, 2.405), (Y_COWL, 2.405), w, INK)  # hood edge
    s.seg((Y_COWL + 0.05, Z_ROCK), (Y_COWL + 0.05, Z_BELT), w, INK)  # front door, front edge
    s.seg((Y_BPIL - 0.03, Z_ROCK), (Y_BPIL - 0.03, Z_BELT), w, INK)  # door gap at the B-pillar
    s.seg((1.45, arch_z(1.45, WB)), (1.45, 3.05), w, INK)  # rear door, back edge
    s.seg((Y_BPIL + 0.07, 3.05), (1.45, 3.05), w, INK)  # rear door top
    s.seg((-0.75, 1.82), (0.75, 1.82), w * 0.8, INK)  # rocker crease
    for y in (0.1, 1.12):  # door handles
        s.rect(y, y + 0.22, 2.3, 2.365, INK)
        s.rect(y + 0.02, y + 0.2, 2.345, 2.355, EDGE)
    s.ring(2.0, 2.35, 0.09, 0.02, INK)  # fuel door
    for y0 in (-2.3, -2.16):  # cel strokes on the front fender and the rear quarter
        s.seg((y0, 2.3), (y0 + 0.22, 2.4), 0.03, WHITE)
        s.seg((y0 + 4.05, 2.62), (y0 + 4.25, 2.85), 0.03, PAINT_HI)
    t = Q_(2)  # ---- top: hood and roof
    t.seg((-1.05, Y_COWL + 0.04), (1.05, Y_COWL + 0.04), w, INK)  # cowl
    for sx in (-1, 1):
        t.seg((sx * 0.98, -2.45), (sx * 0.98, Y_COWL), w, INK)  # hood seams
        t.seg((sx * 0.36, -2.25), (sx * 0.36, -1.05), w * 0.8, INK)  # power dome
        t.rect(min(sx * 0.9, sx * 1.0), max(sx * 0.9, sx * 1.0), -0.3, 2.4, PAINT_HI)  # roof edge light
        t.seg((sx * 0.8, -0.2), (sx * 0.8, 2.2), 0.025, WHITE)
    t.seg((-0.36, -2.25), (0.36, -2.25), w * 0.8, INK)
    t.seg((-0.36, -1.05), (0.36, -1.05), w * 0.8, INK)
    t.seg((0.2, -2.1), (0.2, -1.3), 0.03, WHITE)
    t.rect(-1.05, 1.05, -2.45, -2.38, PAINT_HI)  # hood front edge light
    for y in (0.2, 1.3):  # roof seams
        t.seg((-1.0, y), (1.0, y), w * 0.7, INK)
    wh = Q_(3)  # ---- beadlock: edge lines and 24 bolts
    wh.ring(0, 0, 0.385, 0.01, INK)
    wh.ring(0, 0, 0.485, 0.01, INK)
    for k in range(24):
        a = 2 * math.pi * k / 24
        ca, cb_ = math.cos(a) * 0.435, math.sin(a) * 0.435
        wh.hexagon(ca, cb_, 0.024, INK)
        wh.hexagon(ca, cb_, 0.015, WHITE)
    f = Q_(4)  # ---- front / back / glass
    f.seg((-1.05, 2.37), (1.05, 2.37), w, INK)  # hood front edge on the nose
    f.seg((-0.62, 2.62), (-0.2, 3.02), 0.06, WHITE)  # glass glints
    f.seg((-0.42, 2.6), (-0.16, 2.85), 0.03, WHITE)
    for sx in (-1, 1):
        f.seg((sx * 0.92, 2.5), (sx * 0.92, 3.05), w, INK)  # tailgate seams (above the nose)
    f.seg((-0.92, 2.5), (0.92, 2.5), w, INK)
    im = bpy.data.images.new("MonsterTruck_Decal", S, S, alpha=True)
    im.pixels.foreach_set(img.ravel())
    im.filepath_raw = os.path.join(HERE, "MonsterTruck_Decal.png")
    im.file_format = "PNG"
    im.save()
    return im


def decal_uv(P):
    P.bm.loops.layers.uv.new("UVMap")  # first, so it is the FBX's UV0
    uv = P.bm.loops.layers.uv.new("Decal")
    paint, glass = lin(PAINT), lin(GLASS)
    for f in P.bm.faces:
        k = f[P.dec]
        if not k and P.name == "Truck_Body":
            c = tuple(f.loops[0][P.col])
            if max(abs(a - b) for a, b in zip(c, paint)) < 1e-4 or max(abs(a - b) for a, b in zip(c, glass)) < 1e-4:
                n = f.normal
                k = 1 if abs(n.x) > 0.7 else 2 if n.z > 0.7 else 4 if abs(n.y) > 0.6 else 0
                f[P.dec] = k
        for lp in f.loops:
            lp[uv].uv = decal_coords(k, lp.vert.co, P.pivot) if k else (-5, -5)


# ---------------------------------------------------------------- bake tuned for a 5 m truck, outputs
def smooth(me):
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(40))


cb.smooth = smooth
_bake_material = cb.bake_material


def bake_material(decal, target):
    mat = _bake_material(decal, target)
    for n in mat.node_tree.nodes:
        if n.type == "AMBIENT_OCCLUSION":
            n.inputs["Distance"].default_value = 0.45
        elif n.type == "TEX_WAVE":
            n.inputs["Scale"].default_value = 1.6
    return mat


cb.bake_material = bake_material


def copy_part(src, name, loc, turn):
    me = src.data.copy()
    me.name = name
    if turn:  # the right-hand copies face the other way: the beadlock / pinion stays outboard / inboard
        me.transform(Matrix.Rotation(math.pi, 4, "Z"))
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob["hull"] = src["hull"]
    for c in src.users_collection:
        c.objects.link(ob)
    return ob


def copies(master_wheel, master_axle):
    return [copy_part(master_axle, "Truck_Axle_Rear", V((0, WB, R_OUT)), True),
            copy_part(master_wheel, "Truck_Wheel_FR", HUBS["FR"], True),
            copy_part(master_wheel, "Truck_Wheel_RL", HUBS["RL"], False),
            copy_part(master_wheel, "Truck_Wheel_RR", HUBS["RR"], True)]


def check(objs):
    print("---- checks")
    base = hull = 0
    for o in objs:
        me = o.data
        me.calc_loop_triangles()
        hl = me.attributes["Hull"].data
        h = sum(1 for t in me.loop_triangles if hl[t.polygon_index].value == 2)
        n = len(me.loop_triangles)
        base, hull = base + n - h, hull + h
        assert n < 10000, (o.name, n)
        assert tuple(o.rotation_euler) == (0, 0, 0) and tuple(o.scale) == (1, 1, 1), o.name
        bad = [p for p in me.polygons if len(p.vertices) > 4]
        assert not bad, (o.name, "n-gons", len(bad))
    print(f"base tris {base}  outline tris {hull}  total {base + hull}")
    dims = {}
    for o in objs:
        for v in o.data.vertices:
            p = o.location + v.co
            for i, a in enumerate("xyz"):
                lo, hi = dims.get(a, (1e9, -1e9))
                dims[a] = (min(lo, p[i]), max(hi, p[i]))
    for a, (lo, hi) in dims.items():
        print(f"{a}: {lo:.3f} .. {hi:.3f}  = {hi - lo:.3f} m  ({(hi - lo) / 0.28:.1f} studs)")


def preview():
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_backface_culling, sh.show_object_outline = "FLAT", "TEXTURE", True, False
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    sc.world = sc.world or bpy.data.worlds.new("W")
    sc.world.color = (0.75, 0.78, 0.82)
    me = bpy.data.meshes.new("R15")  # a 1.7 m stand-in for a Roblox avatar, for scale (preview only)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, 0, 0.5)) @ Matrix.Diagonal((0.55, 0.3, 1.0, 1)))
    bm.to_mesh(me)
    mat = bpy.data.materials.new("R15")
    mat.diffuse_color = (0.55, 0.6, 0.65, 1)
    me.materials.append(mat)
    me.transform(Matrix.Diagonal((1, 1, 1.7, 1)))
    dummy = bpy.data.objects.new("R15_scale", me)
    dummy.location = (2.6, -3.0, 0)
    sc.collection.objects.link(dummy)
    cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    target = V((0, 0, 1.55))
    for name, pos, ortho in (("side", V((-12, 0, 1.6)), 6.8), ("34", V((-7.5, -8.5, 4.2)), 0), ("front", V((0, -12, 1.6)), 7.2)):
        cam.location = pos
        cam.rotation_euler = (target - pos).to_track_quat("-Z", "Y").to_euler()
        cam.data.type = "ORTHO" if ortho else "PERSP"
        cam.data.ortho_scale, cam.data.lens = ortho or 1, 50
        sc.render.filepath = os.path.join(HERE, f"preview_{name}.png")
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    bpy.data.objects.remove(dummy)


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    coll = bpy.data.collections.new("MonsterTruck")
    bpy.context.scene.collection.children.link(coll)
    parts = [body(), chassis(), axle("Truck_Axle_Front", -WB), wheel(), suspension(),
             lights("Truck_Lights_Front", True), lights("Truck_Lights_Rear", False)]
    for P in parts:  # no n-gons: caps and the body sides become triangles
        bmesh.ops.triangulate(P.bm, faces=[f for f in P.bm.faces if len(f.verts) > 4], ngon_method="BEAUTY")
        P.bm.normal_update()
        decal_uv(P)
    objs = [cb.to_object(P, coll) for P in parts]
    cb.unwrap(objs)
    occluders = copies(objs[3], objs[2])  # the other wheels and the rear axle shade the bake, not baked themselves
    img = cb.bake(objs, make_decal())
    img.name = "MonsterTruck_Albedo"
    for o in occluders:
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    mat = cb.final_material(img)
    mat.name = "MonsterTruck_Toon"
    for o in objs:
        cb.add_hull(o)
        me = o.data
        me.uv_layers.remove(me.uv_layers["Decal"])
        me.color_attributes.remove(me.color_attributes["Col"])
        me.materials.clear()
        me.materials.append(mat)
    objs += copies(objs[3], objs[2])
    order = ["Truck_Body", "Truck_Chassis", "Truck_Axle_Front", "Truck_Axle_Rear", "Truck_Wheel_FL", "Truck_Wheel_FR",
             "Truck_Wheel_RL", "Truck_Wheel_RR", "Truck_Suspension_Visual", "Truck_Lights_Front", "Truck_Lights_Rear"]
    objs = [bpy.data.objects[n] for n in order]
    cb.report(objs)
    check(objs)
    preview()
    cb.select(objs)
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(HERE, "MonsterTruck.fbx"), use_selection=True, object_types={"MESH"},
        use_mesh_modifiers=True, mesh_smooth_type="OFF", use_triangles=True, path_mode="COPY",
        embed_textures=True, add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y",
        global_scale=1 / 28)  # Roblox reads this FBX as cm (1 m = 100 studs); 1/28 gives 1 stud = 0.28 m
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "monster_truck.blend"))


main()
