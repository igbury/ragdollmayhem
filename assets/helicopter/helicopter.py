# Comic (cel-shaded) light utility helicopter (MD 500 type) for Roblox: 4 MeshParts (fuselage, glass, main rotor,
# tail rotor), one 2048 atlas: urban digital camo (snapped to a 3D world grid, so the blocks stay square whatever the
# UVs do), the "G-DIGZ" registration, ink panel lines, rivets, belly hatching, baked two-tone AO and cel strokes,
# plus a black inverted-hull outline (not on the glass or the cabin interior).
# Reuses the COSMIC bike's builder, unwrap, bake and outline (assets/bike/cosmic_bike.py).
# Headless (does not touch an open Blender session):
#   blender -b --factory-startup -P assets/helicopter/helicopter.py
# Writes next to this file: Helicopter.fbx (texture embedded), Helicopter_Albedo_2048.png, Helicopter_Decal.png
# (the ink layer), helicopter.blend, preview_side.png, preview_34.png, preview_front.png, preview_top.png.
# Axes: metres, +Z up, nose to -Y, skids rest on Z = 0. FBX pre-scaled to 1 stud = 0.28 m. Keep DoubleSided = false.
# Roblox: Glass Transparency 0.5, CanCollide false on both rotors and the glass; MainRotor spins about its local up
# axis, TailRotor about its local X (Blender axes; the importer turns meshes 180 deg about Y, see the import memo).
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
from cosmic_bike import Part, X, Z, bezier, hexc, lin, loft, math_node, mix, feed, tube, SQ2  # noqa: E402

cb.HERE, cb.SIZE, cb.ALBEDO = HERE, 2048, "Helicopter_Albedo_2048.png"

CAMO = [hexc("#E6EBF0"), hexc("#99A3AD"), hexc("#4A525C"), hexc("#1F2429")]  # light to dark
CAMO_CELL = 0.075  # camo pixel (m)
REG, OFFW = hexc("#15181C"), hexc("#E6EBF0")
METAL, METAL_HI = hexc("#22272E"), hexc("#5A6573")
RED, WHITE, INK = hexc("#E02429"), hexc("#F7F9FA"), hexc("#050505")
GLASS = hexc("#18232E")
LINER, FLOOR, SEAT, SEAT_HI = hexc("#2B3038"), hexc("#1A1D22"), hexc("#3A4250"), hexc("#566173")
PANEL, GAUGE = hexc("#101215"), hexc("#C9D1D9")

# ---------------------------------------------------------------- layout (metres)
FUS_PIVOT = V((0, 0.05, 1.30))  # on the main shaft's axis
HUB = V((0, 0.05, 2.60))  # main rotor pivot, shaft along Z
R_ROTOR = 3.9  # 7.8 m disc
TAIL = V((0.27, 4.85, 1.73))  # tail rotor pivot, shaft along X, on the left (+X) side
R_TAIL = 0.62
SKID_X = 0.92
N = 30  # shell segments round
# egg + boom side/plan profile: y, belly z, top z, half width, superellipse exponent (lower = boxier)
TABLE = [(-1.64, 1.00, 1.08, 0.03, 0.9), (-1.60, 0.86, 1.26, 0.28, 0.9), (-1.50, 0.72, 1.46, 0.48, 0.9),
         (-1.32, 0.62, 1.64, 0.63, 0.88), (-1.06, 0.56, 1.80, 0.74, 0.85), (-0.72, 0.54, 1.90, 0.80, 0.82),
         (-0.36, 0.54, 1.95, 0.82, 0.82), (0.00, 0.55, 1.97, 0.82, 0.82), (0.36, 0.58, 1.97, 0.78, 0.82),
         (0.70, 0.68, 1.95, 0.66, 0.85), (1.00, 0.90, 1.91, 0.48, 0.9), (1.25, 1.17, 1.86, 0.32, 0.95),
         (1.45, 1.35, 1.81, 0.25, 1.0), (1.80, 1.40, 1.80, 0.20, 1.0)]
BOOM_END = (5.05, 1.64, 1.84, 0.10, 1.0)  # boom: straight cone from the last TABLE row to here
STATIONS = [-1.64, -1.61, -1.56, -1.49, -1.40, -1.29, -1.16, -1.02, -0.86, -0.68, -0.58, -0.42, -0.24, -0.06, 0.08,
            0.18, 0.30, 0.44, 0.58, 0.70, 0.82, 0.96, 1.10, 1.24, 1.36, 1.48, 1.62, 1.80,
            2.30, 2.80, 3.30, 3.80, 4.30, 4.65, 5.05]
SEATS = [V((-0.34, -0.30, 0.92)), V((0.34, -0.30, 0.92)), V((-0.30, 0.44, 0.98)), V((0.30, 0.44, 0.98))]  # cushion tops


def profile(y):
    """Catmull-Rom through TABLE (egg), straight cone for the boom."""
    if y >= TABLE[-1][0]:
        a, b = np.array(TABLE[-1]), np.array(BOOM_END)
        return tuple(a + (b - a) * (y - a[0]) / (b[0] - a[0]))
    rows = [np.array(r) for r in TABLE]
    dense = []
    for i in range(len(rows) - 1):
        p0, p1, p2, p3 = rows[max(i - 1, 0)], rows[i], rows[i + 1], rows[min(i + 2, len(rows) - 1)]
        for k in range(16):
            t = k / 16
            dense.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                                + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    dense.append(rows[-1])
    d = np.array(dense)
    return tuple(np.interp(y, d[:, 0], d[:, c]) for c in range(5))


def ring(y):
    _, zb, zt, w, p = profile(y)
    zc, h = (zb + zt) / 2, (zt - zb) / 2
    pts = []
    for j in range(N):
        a = 2 * math.pi * j / N
        c, s = math.cos(a), math.sin(a)
        pp = p if s >= 0 else p - 0.12  # flatter belly
        pts.append(V((w * math.copysign(abs(c) ** pp, c), y, zc + h * math.copysign(abs(s) ** pp, s))))
    return pts, V((0, y, zc))


# ---------------------------------------------------------------- helpers
FACES = (((0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1)), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)),
         ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)), ((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1)),
         ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)))


def mark(P, f, alpha):
    """Col alpha tags the bake: 0 = digital camo, 0.5 = glass glints, 1 = flat colour."""
    for lp in f.loops:
        c = lp[P.col]
        lp[P.col] = (c[0], c[1], c[2], alpha)


def hexa(P, corner, col, hull=False, camo=False, col_fn=None):
    pts = {k: corner(*k) for k in ((i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1))}
    mid = sum(pts.values(), V()) / 8
    vs = {k: P.v(p) for k, p in pts.items()}
    for quad in FACES:
        f = P.face([vs[k] for k in quad], col, mid, hull, 9 if camo else 0)
        c = col_fn(f.normal) if col_fn else None
        if c:
            for lp in f.loops:
                lp[P.col] = lin(c)
        if camo:
            mark(P, f, 0.0)


def aabb(P, lo, hi, col, hull=False, col_fn=None):
    hexa(P, lambda i, j, k: V((hi.x if i else lo.x, hi.y if j else lo.y, hi.z if k else lo.z)), col, hull, col_fn=col_fn)


def fin(P, root, tip, t_root, t_tip, hull=3):
    """A camo plate in the YZ plane: root/tip = ((y front, y back), z), thickness across X."""
    def corner(i, j, k):
        (yf, yb), z = tip if j else root
        t = (t_tip if j else t_root) / 2
        return V(((t if i else -t), yb if k else yf, z))
    hexa(P, corner, CAMO[1], hull, camo=True)


def hi_paint(t, n):  # dark metal with a light top edge
    return (METAL_HI, 0) if n.z > 0.55 else None


def pipe(P, pts, r, n=8, caps=(True, True), hull=3):
    tube(P, pts, r, METAL, n=n, caps=caps, hull=hull, paint=hi_paint)


# ---------------------------------------------------------------- parts
def shell(F, G):
    """Egg cabin + boom as one loft; window faces go to the glass part, a dark liner lines the cabin's inside."""
    rings = [ring(y) for y in STATIONS]
    cache = {}

    def vert(P, key, p):
        k = (id(P), key)
        if k not in cache:
            cache[k] = P.v(p)
        return cache[k]

    def kind(c, n):
        if c.y < -0.68 and c.z > 0.82 and not (n.z > 0.85 and c.y > -0.95):
            return "glass"  # windscreen and chin bubble, the roof over the pilots stays solid
        if abs(n.x) > 0.5 and (-0.58 < c.y < 0.18 and 1.0 < c.z < 1.82 or 0.30 < c.y < 0.70 and 1.08 < c.z < 1.75):
            return "glass"  # front and rear door windows
        return "shell"

    for i in range(len(rings) - 1):
        (ra, ca), (rb, cbn) = rings[i], rings[i + 1]
        mid = (ca + cbn) / 2
        for j in range(N):
            j2 = (j + 1) % N
            idx = [(i, j), (i, j2), (i + 1, j2), (i + 1, j)]
            ps = [rings[a][0][b] for a, b in idx]
            c = sum(ps, V()) / 4
            n = (c - mid).normalized()
            if kind(c, n) == "glass":
                f = G.face([vert(G, k, p) for k, p in zip(idx, ps)], GLASS, mid, False)
                mark(G, f, 0.5)
                continue
            f = F.face([vert(F, k, p) for k, p in zip(idx, ps)], CAMO[1], mid, True, 9)
            mark(F, f, 0.0)
            if c.y < 0.82 and c.z > 0.6:  # cabin liner: the same face, 2 cm in, facing the cabin
                cen = [rings[a][1] for a, _ in idx]
                inner = [vert(F, ("in",) + k, p + (q - p).normalized() * 0.02) for k, p, q in zip(idx, ps, cen)]
                F.face(inner, LINER, c + n, False)
    G.face([vert(G, (0, j), p) for j, p in enumerate(rings[0][0])], GLASS, rings[1][1], False)  # nose tip
    last = len(rings) - 1
    F.face([vert(F, (last, j), p) for j, p in enumerate(rings[last][0])], METAL, rings[last - 1][1], True)
    # rear cabin bulkhead behind the back seats
    pts, cen = ring(0.82)
    F.face([F.v(p + (cen - p).normalized() * 0.03) for p in pts], LINER, cen + V((0, 1, 0)), False)
    # windscreen centre post along the canopy's top line
    post = []
    for y in (-1.58, -1.50, -1.40, -1.29, -1.16, -1.02, -0.92):
        pts, cen = ring(y)
        p = pts[round(N / 4)]
        post.append(p + (p - cen).normalized() * 0.012)
    tube(F, post, 0.035 * SQ2, METAL, n=4, caps=(True, True), hull=3, paint=hi_paint)


def cowling(F):
    """Engine fairing round the mast; its flat sides carry the registration and the intakes."""
    rows = [(-0.50, 0.20, 1.98), (-0.30, 0.42, 2.22), (0.75, 0.42, 2.22), (1.05, 0.22, 2.02)]
    rings, cents = [], []
    for y, hw, zt in rows:
        ch = min(0.08, hw / 3)
        prof = [(hw, 1.70), (hw, zt - ch), (hw - ch, zt), (-(hw - ch), zt), (-hw, zt - ch), (-hw, 1.70)]
        rings.append([F.v(V((x, y, z))) for x, z in prof])
        cents.append(V((0, y, 1.95)))
    for i in range(len(rings) - 1):
        mid = (cents[i] + cents[i + 1]) / 2
        for j in range(6):
            j2 = (j + 1) % 6
            f = F.face([rings[i][j], rings[i][j2], rings[i + 1][j2], rings[i + 1][j]], CAMO[1], mid, True, 9)
            mark(F, f, 0.0)
    for k, nb in ((0, 1), (3, 2)):
        f = F.face(rings[k], CAMO[1], cents[nb], True, 9)
        mark(F, f, 0.0)
    tube(F, [V((0, HUB.y, 1.95)), V((0, HUB.y, HUB.z - 0.07))], 0.085, METAL, n=10, paint=hi_paint)  # mast


def tail(F):
    fin(F, ((4.50, 5.05), 1.78), ((4.88, 5.18), 2.50), 0.07, 0.05)  # upper vertical fin
    fin(F, ((4.62, 5.05), 1.66), ((4.92, 5.12), 1.06), 0.07, 0.05)  # lower vertical fin
    pipe(F, bezier(V((0, 4.86, 1.12)), V((0, 4.92, 0.99)), V((0, 5.10, 0.97)), V((0, 5.22, 1.05)), k=4), 0.026, n=6)
    hexa(F, lambda i, j, k: V(((0.64 if i else -0.64), 5.30 if j else 4.98,
                               2.525 if k else 2.475)), CAMO[1], 3, camo=True)  # horizontal stabiliser (T)
    for sx in (-1, 1):  # endplates, canted out at the top
        def corner(i, j, k, sx=sx):
            z = 2.68 if j else 2.30
            xc = sx * (0.63 + (z - 2.30) * 0.12)
            return V((xc + (0.016 if i else -0.016), (5.36 if k else 4.95) + (0.04 if j else 0), z))
        hexa(F, corner, CAMO[1], 3, camo=True)
    cb.box(F, V((0.04, TAIL.y, TAIL.z)), V((TAIL.x - 0.06, TAIL.y, TAIL.z)), 0.05, 0.05, METAL, hull=3)  # gearbox


def landing_gear(F):
    for sx in (-1, 1):
        x = sx * SKID_X
        skid = [V((x, 1.15, 0.052)), V((x, -0.2, 0.052))] + bezier(V((x, -1.30, 0.052)), V((x, -1.55, 0.052)),
                                                                     V((x, -1.70, 0.14)), V((x, -1.74, 0.32)), k=4)
        pipe(F, skid, 0.052)
        for y in (-0.72, 0.62):  # struts, bowed out, buried in the skid and the belly (no hidden caps)
            pipe(F, bezier(V((x, y, 0.06)), V((sx * 0.95, y, 0.32)), V((sx * 0.75, y, 0.60)), V((sx * 0.30, y, 0.78)), k=4),
                 0.05, caps=(False, False))
        aabb(F, V((min(sx * 0.93, sx * 1.07), -0.86, 0.27)), V((max(sx * 0.93, sx * 1.07), -0.58, 0.30)), METAL,
             3, col_fn=lambda n: METAL_HI if n.z > 0.5 else None)  # step
    hexa(F, lambda i, j, k: V(((0.016 if i else -0.016), (0.40 if k else 0.30) - (0 if j else 0.12), 0.38 if j else 0.62)),
         METAL, 3)  # blade antenna under the belly
    pipe(F, [V((0.18, -0.38, 0.62)), V((0.18, -0.26, 0.38))], 0.022, n=6, caps=(False, True))  # rod antenna


def interior(F):
    aabb(F, V((-0.48, -1.10, 0.66)), V((0.48, 0.62, 0.70)), FLOOR)
    aabb(F, V((-0.42, -1.16, 0.72)), V((0.42, -0.94, 1.02)), PANEL)  # console
    for k in range(4):
        x = -0.30 + 0.20 * k
        aabb(F, V((x - 0.06, -0.945, 0.88)), V((x + 0.06, -0.93, 0.98)), GAUGE)
    for s in SEATS:
        hw, z0 = (0.21, 0.70) if s.y < 0 else (0.19, 0.78)  # back seats sit on a step over the rising belly
        aabb(F, V((s.x - hw, s.y - 0.17, z0)), V((s.x + hw, s.y + 0.16, s.z)), SEAT,
             col_fn=lambda n: SEAT_HI if n.z > 0.5 else None)
        aabb(F, V((s.x - hw, s.y + 0.16, z0)), V((s.x + hw, s.y + 0.25, s.z + 0.62)), SEAT)
    for x in (-0.34, 0.34):  # cyclic sticks
        tube(F, [V((x, -0.62, 0.70)), V((x, -0.66, 1.04))], 0.02, METAL, n=4, caps=(False, True))


def fuselage():
    F = Part("Heli_Fuselage", FUS_PIVOT, 0.026)
    G = Part("Heli_Glass", FUS_PIVOT, 0)
    shell(F, G)
    cowling(F)
    tail(F)
    landing_gear(F)
    interior(F)
    return F, G


def main_rotor():
    P = Part("Heli_MainRotor", HUB, 0.012)
    tube(P, [HUB - Z * 0.08, HUB + Z * 0.08], 0.16, METAL, n=12, caps=(True, True), hull=True, paint=hi_paint)
    tube(P, [HUB + Z * 0.08, HUB + Z * 0.14], 0.07, METAL, n=8, caps=(False, True), hull=True, paint=hi_paint)
    for b in range(5):
        a = 2 * math.pi * b / 5 + math.pi / 10
        d = V((math.cos(a), math.sin(a), 0))
        c = Z.cross(d)  # leading edge side (counter-clockwise seen from above)
        cb.box(P, HUB + d * 0.12, HUB + d * 0.46, 0.05, 0.05, METAL, hull=True)  # grip
        rings, cents = [], []
        for r, ch in ((0.40, 0.17), (0.70, 0.21), (2.0, 0.21), (3.3, 0.20), (3.6, 0.20), (R_ROTOR, 0.19)):
            o, th = HUB + d * r, 0.036
            sec = [(-0.5, 0), (-0.3, 0.5), (0.3, 0.5), (0.5, 0), (0.3, -0.5), (-0.3, -0.5)]
            rings.append([P.v(o + c * u * ch + Z * w * th) for u, w in sec])
            cents.append(o)

        def paint(t, n, c=c):
            if t > 0.8 and n.z > 0.3:
                return (WHITE, 0)  # tip warning band on top
            return (METAL_HI, 0) if n.dot(c) > 0.3 and n.z > 0.2 else None
        loft(P, rings, cents, METAL, caps=(True, True), hull=True, paint=paint)
    return P


def tail_rotor():
    P = Part("Heli_TailRotor", TAIL, 0.011)
    cb.cyl_x(P, TAIL, -0.06, 0.07, 0.06, METAL, n=8, hull=True)
    for sgn in (-1, 1):
        d = V((0, math.cos(math.radians(60)), math.sin(math.radians(60)))) * sgn
        pts = [TAIL + d * (0.05 + (R_TAIL - 0.05) * k / 4) for k in range(5)]
        tube(P, pts, 0.015 * SQ2, WHITE, n=4, caps=(True, True), hull=True, ry=0.065 * SQ2,
             paint=lambda t, n: (RED if int(t * 4) % 2 else WHITE, 0))  # red tip, white, red, white
    return P


# ---------------------------------------------------------------- ink layer (decal), drawn in world units
S, H = 4096, 2048
Q = {1: ((0, 0), (-1.8, 5.5), (0.3, 2.8)),   # +X side: (y, z)
     2: ((1, 0), (-5.5, 1.8), (0.3, 2.8)),   # -X side: (-y, z), so text reads front to back on both sides
     3: ((0, 1), (-0.9, 0.9), (-1.8, 5.5)),  # top: (x, y)
     4: ((1, 1), (-0.9, 0.9), (-1.8, 5.5))}  # belly: (x, y)


def decal_coords(k, p):
    (qu, qv), (a0, a1), (b0, b1) = Q[k]
    a, b = {1: (p.y, p.z), 2: (-p.y, p.z), 3: (p.x, p.y), 4: (p.x, p.y)}[k]
    return 0.5 * (qu + (a - a0) / (a1 - a0)), 0.5 * (qv + (b - b0) / (b1 - b0))


def decal_uv(P):
    P.bm.loops.layers.uv.new("UVMap")  # first, so it is the FBX's UV0
    uv = P.bm.loops.layers.uv.new("Decal")
    for f in P.bm.faces:
        k = 0
        if f[P.dec]:
            n = f.normal
            ax_, ay, az = abs(n.x), abs(n.y), abs(n.z)
            k = (1 if n.x > 0 else 2) if ax_ >= max(ay, az) else (3 if n.z > 0 else 4) if az >= ay else 0
        for lp in f.loops:
            lp[uv].uv = decal_coords(k, lp.vert.co) if k else (-5, -5)


FONT = {  # 5x7 block letters, top row first: crisp, technical, on the digital theme
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"]}


class Quad:
    def __init__(self, img, k):
        (qu, qv), (a0, a1), (b0, b1) = Q[k]
        self.f = -1 if k == 2 else 1  # world y -> quadrant a
        self.sub = img[qv * H:(qv + 1) * H, qu * H:(qu + 1) * H]
        t = (np.arange(H) + 0.5) / H
        self.A, self.B = np.meshgrid(a0 + t * (a1 - a0), b0 + t * (b1 - b0))

    def put(self, mask, c):
        self.sub[mask] = (*c, 1.0)

    def seg(self, p0, p1, w, c=INK):
        p0, p1 = (p0[0] * self.f, p0[1]), (p1[0] * self.f, p1[1])
        pa, pb = self.A - p0[0], self.B - p0[1]
        da, db = p1[0] - p0[0], p1[1] - p0[1]
        t = np.clip((pa * da + pb * db) / max(da * da + db * db, 1e-9), 0, 1)
        self.put((pa - t * da) ** 2 + (pb - t * db) ** 2 < (w / 2) ** 2, c)

    def poly(self, pts, w, closed=True):
        for a, b in zip(pts, pts[1:] + (pts[:1] if closed else [])):
            self.seg(a, b, w)

    def rect(self, a0, a1, b0, b1, c=INK):
        if self.f < 0:
            a0, a1 = -a1, -a0
        self.put((self.A >= a0) & (self.A <= a1) & (self.B >= b0) & (self.B <= b1), c)

    def dot(self, a, b, r, c=INK):
        self.put((self.A - a * self.f) ** 2 + (self.B - b) ** 2 < r * r, c)

    def text(self, s, a0, b0, h, c, outline):
        """Block letters reading along +a from (a0, b0) in quadrant units (not mirrored on the -X side)."""
        cell = h / 7
        for pad, col in ((outline, WHITE), (0, c)):
            for gi, ch in enumerate(s):
                for row, line_ in enumerate(FONT[ch]):
                    for colm, bit in enumerate(line_):
                        if bit == "#":
                            a, b = a0 + (gi * 6 + colm) * cell, b0 + (6 - row) * cell
                            self.put((self.A >= a - pad) & (self.A <= a + cell + pad) &
                                     (self.B >= b - pad) & (self.B <= b + cell + pad), col)


def boom_zr(y):
    _, zb, zt, _, _ = profile(y)
    return (zb + zt) / 2, (zt - zb) / 2


def make_decal():
    img = np.zeros((S, S, 4), np.float32)
    w = 0.022
    for k in (1, 2):  # ---- sides
        s = Quad(img, k)
        s.poly([(-0.62, 0.70), (-0.62, 1.88), (0.24, 1.88), (0.24, 0.70)], w)  # front door
        s.poly([(0.30, 0.78), (0.30, 1.82), (0.86, 1.78), (0.86, 0.85)], w)  # rear door
        for y0 in (0.08, 0.70):  # handles
            s.rect(y0, y0 + 0.11, 1.0, 1.045)
            s.rect(y0 + 0.015, y0 + 0.095, 1.03, 1.037, METAL_HI)
        for z in (0.95, 1.55):  # hinges
            s.rect(-0.67, -0.58, z - 0.035, z + 0.035)
        for y in np.arange(-1.0, 0.95, 0.09):  # rivet row along the lower cabin
            s.dot(y, 0.80, 0.009)
        # registration on a light patch, then the intake behind it (cowling side)
        h = 0.15
        span = 35 * h / 7  # world y -0.22 .. 0.53; on -X the reading direction is -y, so it starts at y = 0.53
        s.rect(-0.29, 0.60, 1.915, 2.145, OFFW)
        s.text("G-DIGZ", -0.22 if k == 1 else -(-0.22 + span), 1.955, h, REG, 0.008)
        s.poly([(0.64, 1.95), (0.64, 2.12), (0.74, 2.12), (0.74, 1.95)], w * 0.8)
        for y in (0.665, 0.69, 0.715):
            s.seg((y, 1.97), (y, 2.10), 0.01)
        for y in (2.15, 3.05, 3.95):  # boom segments + rivets either side of each joint
            zc, r = boom_zr(y)
            s.seg((y, zc - r - 0.05), (y, zc + r + 0.05), w)
            for dy in (-0.04, 0.04):
                for dz in np.linspace(-r * 0.7, r * 0.7, 4):
                    s.dot(y + dy, zc + dz, 0.008)
        for y in np.arange(1.9, 4.5, 0.1):
            s.dot(y, boom_zr(y)[0], 0.008)
        s.seg((4.62, 1.82), (4.95, 2.44), w * 0.8)  # rudder line
        s.seg((4.76, 1.62), (4.98, 1.12), w * 0.8)
    t = Quad(img, 3)  # ---- top
    t.poly([(-0.28, -0.20), (0.28, -0.20), (0.28, 0.70), (-0.28, 0.70)], w)  # cowling access panel
    for x in (-0.22, 0.22):
        for y in np.arange(-0.15, 0.68, 0.09):
            t.dot(x, y, 0.009)
    t.rect(-0.30, 0.30, -0.90, -0.82, METAL_HI)  # cel light on the roof's front edge
    for y in (2.15, 3.05, 3.95):
        t.seg((-0.3, y), (0.3, y), w)
    for y in np.arange(1.9, 4.5, 0.1):
        t.dot(0, y, 0.008)
    t.seg((-0.64, 5.20), (0.64, 5.20), w * 0.8)  # elevator line
    b = Quad(img, 4)  # ---- belly: sparse ink hatching, under the cabin and under the T-tail
    hatch = (np.mod((b.A * 0.8 + b.B) / 0.08, 1) < 0.17)
    b.put(hatch & (b.B > -1.2) & (b.B < 1.3), INK)
    b.put(hatch & (b.B > 4.9), INK)
    for y in (2.15, 3.05, 3.95):
        b.seg((-0.3, y), (0.3, y), w)
    im = bpy.data.images.new("Helicopter_Decal", S, S, alpha=True)
    im.pixels.foreach_set(img.ravel())
    im.filepath_raw = os.path.join(HERE, "Helicopter_Decal.png")
    im.file_format = "PNG"
    im.save()
    return im


# ---------------------------------------------------------------- bake: camo + glints + decal, then the bike's cel pass
def bake_material(decal, target):
    mat = bpy.data.materials.new("HeliBake")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "Col"
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    # digital camo: smooth blobs sampled on a 3D grid of CAMO_CELL cubes, a little per-cell jitter, 4 hard bands
    snap = nt.nodes.new("ShaderNodeVectorMath")
    snap.operation = "SNAP"
    nt.links.new(geo.outputs["Position"], snap.inputs[0])
    snap.inputs[1].default_value = (CAMO_CELL,) * 3
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.noise_dimensions = "3D"
    noise.inputs["Scale"].default_value = 1.3
    noise.inputs["Detail"].default_value = 1.5
    nt.links.new(snap.outputs["Vector"], noise.inputs["Vector"])
    wn = nt.nodes.new("ShaderNodeTexWhiteNoise")
    wn.noise_dimensions = "3D"
    nt.links.new(snap.outputs["Vector"], wn.inputs["Vector"])
    v = math_node(nt, "ADD", noise.outputs["Fac"], math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", wn.outputs["Value"], 0.5), 0.14))
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "CONSTANT"
    cr.elements[0].position, cr.elements[0].color = 0.0, lin(CAMO[3])
    cr.elements[1].position, cr.elements[1].color = 0.43, lin(CAMO[2])
    for pos, c in ((0.51, CAMO[1]), (0.60, CAMO[0])):
        e = cr.elements.new(pos)
        e.color = lin(c)
    nt.links.new(v, ramp.inputs["Fac"])
    alpha = attr.outputs["Alpha"]
    camo_f = math_node(nt, "LESS_THAN", alpha, 0.25)
    glass_f = math_node(nt, "MULTIPLY", math_node(nt, "GREATER_THAN", alpha, 0.25), math_node(nt, "LESS_THAN", alpha, 0.75))
    base = mix(nt, camo_f, attr.outputs["Color"], ramp.outputs["Color"])
    # glass: two hard diagonal glints repeating every 1.6 m
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    m = math_node(nt, "FLOORED_MODULO", math_node(nt, "ADD", sep.outputs["Y"], math_node(nt, "MULTIPLY", sep.outputs["Z"], 0.9)), 1.6)
    band = math_node(nt, "ADD", math_node(nt, "LESS_THAN", m, 0.07),
                     math_node(nt, "MULTIPLY", math_node(nt, "GREATER_THAN", m, 0.13), math_node(nt, "LESS_THAN", m, 0.155)))
    base = mix(nt, math_node(nt, "MULTIPLY", glass_f, band), base, lin(WHITE))
    uvd = nt.nodes.new("ShaderNodeUVMap")
    uvd.uv_map = "Decal"
    img = nt.nodes.new("ShaderNodeTexImage")
    img.image, img.extension = decal, "CLIP"
    nt.links.new(uvd.outputs[0], img.inputs[0])
    base = mix(nt, img.outputs["Alpha"], base, img.outputs["Color"])
    # cel pass (as cosmic_bike.bake_material): hard AO step, crease hatching, light band, white stroke
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local = 16, False
    ao.inputs["Distance"].default_value = 0.35
    lit = math_node(nt, "GREATER_THAN", ao.outputs["AO"], 0.55)
    not_glass = math_node(nt, "SUBTRACT", 1.0, glass_f)  # glass keeps only its glints, no cel band blob
    crease = math_node(nt, "LESS_THAN", ao.outputs["AO"], 0.3)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type, wave.bands_direction = "BANDS", "DIAGONAL"
    wave.inputs["Scale"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    hatch = math_node(nt, "MULTIPLY", crease, math_node(nt, "GREATER_THAN", wave.outputs["Fac"], 0.8))
    shade = mix(nt, lit, mix(nt, 1.0, base, (0.58, 0.58, 0.58, 1), "MULTIPLY"), base)
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Normal"], dot.inputs[0])
    dot.inputs[1].default_value = V((0.25, -0.35, 0.9)).normalized()
    facing = dot.outputs["Value"]
    band = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", lit, not_glass), math_node(nt, "GREATER_THAN", facing, 0.85))
    stroke = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", lit, not_glass), math_node(nt, "GREATER_THAN", facing, 0.97))
    c = mix(nt, band, shade, mix(nt, 1.0, base, (1.25, 1.25, 1.25, 1), "MULTIPLY"))
    c = mix(nt, math_node(nt, "MULTIPLY", stroke, 0.6), c, lin(WHITE))
    c = mix(nt, hatch, c, lin(INK))
    em = nt.nodes.new("ShaderNodeEmission")
    feed(nt, em.inputs["Color"], c)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    tgt = nt.nodes.new("ShaderNodeTexImage")
    tgt.image = target
    nt.nodes.active = tgt
    return mat


def smooth(me):
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(40))


cb.smooth = smooth
cb.bake_material = bake_material


def add_hull(ob):
    """cosmic_bike.add_hull with two widths: Hull 1 = full (shell, cowling), Hull 3 = 45 % (skids, fins, posts)."""
    t = ob["hull"]
    if not t:
        return
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    hl, uv = bm.faces.layers.int["Hull"], bm.loops.layers.uv["UVMap"]
    src = [f for f in bm.faces if f[hl] in (1, 3)]
    bm.normal_update()
    acc, thick = {}, set()
    key = lambda co: tuple(round(c, 4) for c in co)  # noqa: E731
    for f in src:
        for v in f.verts:
            acc[key(v.co)] = acc.get(key(v.co), V()) + v.normal
            if f[hl] == 1:
                thick.add(key(v.co))
    geom = bmesh.ops.duplicate(bm, geom=list({v for f in src for v in f.verts}) + list({e for f in src for e in f.edges}) + src)["geom"]
    faces = [g for g in geom if isinstance(g, bmesh.types.BMFace)]
    for g in geom:
        if isinstance(g, bmesh.types.BMVert):
            k = key(g.co)
            g.co += acc[k].normalized() * (t if k in thick else t * 0.45)
    bmesh.ops.reverse_faces(bm, faces=faces)
    ink = (cb.INK_TILE + 1) / 2
    for f in faces:
        f[hl] = 2
        for lp in f.loops:
            lp[uv].uv = (ink, ink)
    bm.to_mesh(ob.data)
    bm.free()
    smooth(ob.data)


# ---------------------------------------------------------------- checks, preview, export
def world(o):
    return [o.matrix_world @ v.co for v in o.data.vertices]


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
        print(f"{o.name:16} base {n - h:5}  outline {h:5}")
        assert n < 10000, (o.name, n)
        assert tuple(o.rotation_euler) == (0, 0, 0) and tuple(o.scale) == (1, 1, 1), o.name
        assert not [p for p in me.polygons if len(p.vertices) > 4], (o.name, "n-gons")
    print(f"base tris {base}  outline tris {hull}  total {base + hull}")
    if "Heli_Glass" in [o.name for o in objs]:
        g = bpy.data.objects["Heli_Glass"].data
        assert all(a.value != 2 for a in g.attributes["Hull"].data), "glass has an outline"
    fus = [p for o in objs if o.name in ("Heli_Fuselage", "Heli_Glass") for p in world(o)]
    mr, tr = bpy.data.objects["Heli_MainRotor"], bpy.data.objects["Heli_TailRotor"]
    h = mr.location
    bl = [p for p in world(mr) if (p.xy - h.xy).length > 0.3]
    zlo, zhi = min(p.z for p in bl) - 0.05, max(p.z for p in bl) + 0.05
    rr = max((p.xy - h.xy).length for p in bl) + 0.05
    bad = [p for p in fus if 0.3 < (p.xy - h.xy).length < rr and zlo < p.z < zhi]
    assert not bad, ("main rotor disc hits the fuselage", bad[:3])
    print(f"main rotor disc: r {rr:.2f}, z {zlo:.2f}..{zhi:.2f}, clear; nearest fuselage top under it "
          f"{max(p.z for p in fus if 0.3 < (p.xy - h.xy).length < rr):.2f}")
    t = tr.location
    tb = [p for p in world(tr) if (p.yz - t.yz).length > 0.1]
    xlo, xhi = min(p.x for p in tb) - 0.03, max(p.x for p in tb) + 0.03
    rt = max((p.yz - t.yz).length for p in tb) + 0.03
    bad = [p for p in fus if xlo < p.x < xhi and 0.1 < (p.yz - t.yz).length < rt]
    assert not bad, ("tail rotor disc hits the tail", bad[:3])
    print(f"tail rotor disc: r {rt:.2f}, x {xlo:.2f}..{xhi:.2f}, clear")
    lo, hi = V((1e9,) * 3), V((-1e9,) * 3)
    for o in objs:
        for p in world(o):
            lo, hi = V(list(map(min, lo, p))), V(list(map(max, hi, p)))
    for i, a in enumerate("xyz"):
        print(f"{a}: {lo[i]:.3f} .. {hi[i]:.3f}  = {hi[i] - lo[i]:.3f} m  ({(hi[i] - lo[i]) / 0.28:.1f} studs)")
    fy = [p.y for p in world(bpy.data.objects["Heli_Fuselage"])]
    print(f"fuselage + boom + tail length {max(fy) - min(fy):.2f} m; skids bottom z {lo.z:.3f}")
    for o in objs:
        print(f"pivot {o.name:16} {tuple(round(c, 3) for c in o.location)}")
    print("seat cushion tops (world m):", [tuple(round(c, 2) for c in s) for s in SEATS])


def preview():
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_backface_culling, sh.show_object_outline = "FLAT", "TEXTURE", True, False
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    sc.world = sc.world or bpy.data.worlds.new("W")
    sc.world.color = (0.55, 0.7, 0.88)
    me = bpy.data.meshes.new("R15")  # a 1.7 m stand-in for an avatar, for scale (preview only)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, 0, 0.5)) @ Matrix.Diagonal((0.55, 0.3, 1.0, 1)))
    bm.to_mesh(me)
    me.transform(Matrix.Diagonal((1, 1, 1.7, 1)))
    mat = bpy.data.materials.new("R15")
    mat.diffuse_color = (0.85, 0.6, 0.3, 1)
    me.materials.append(mat)
    dummy = bpy.data.objects.new("R15_scale", me)
    dummy.location = (1.9, 1.4, 0)
    sc.collection.objects.link(dummy)
    cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    for name, pos, target, ortho in (("side", V((14, 1.7, 1.4)), V((0, 1.7, 1.4)), 8.6),
                                     ("34", V((9.5, -8.0, 4.6)), V((0, 1.0, 1.3)), 0),
                                     ("front", V((0, -14, 1.4)), V((0, 0, 1.4)), 8.4),
                                     ("top", V((0, 1.0, 16)), V((0, 1.0, 0)), 10.5)):
        cam.location = pos
        cam.rotation_euler = (target - pos).to_track_quat("-Z", "Y").to_euler()
        cam.data.type = "ORTHO" if ortho else "PERSP"
        cam.data.ortho_scale, cam.data.lens = ortho or 1, 38
        sc.render.filepath = os.path.join(HERE, f"preview_{name}.png")
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    bpy.data.objects.remove(dummy)


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    coll = bpy.data.collections.new("Helicopter")
    bpy.context.scene.collection.children.link(coll)
    F, G = fuselage()
    parts = [F, G, main_rotor(), tail_rotor()]
    for P in parts:  # no n-gons: caps and the bulkhead become triangles
        bmesh.ops.triangulate(P.bm, faces=[f for f in P.bm.faces if len(f.verts) > 4], ngon_method="BEAUTY")
        P.bm.normal_update()
        decal_uv(P)
    objs = [cb.to_object(P, coll) for P in parts]
    cb.unwrap(objs)
    bpy.context.scene.render.engine = "CYCLES"
    bpy.context.scene.cycles.filter_width = 0.01  # one sample point per texel: camo block edges stay pixel-sharp
    img = cb.bake(objs, make_decal())
    img.name = "Helicopter_Albedo"
    mat = cb.final_material(img)
    mat.name = "Helicopter_Toon"
    for o in objs:
        add_hull(o)
        me = o.data
        me.uv_layers.remove(me.uv_layers["Decal"])
        me.color_attributes.remove(me.color_attributes["Col"])
        me.materials.clear()
        me.materials.append(mat)
    check(objs)
    preview()
    cb.select(objs)
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(HERE, "Helicopter.fbx"), use_selection=True, object_types={"MESH"},
        use_mesh_modifiers=True, mesh_smooth_type="OFF", use_triangles=True, path_mode="COPY",
        embed_textures=True, add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y",
        global_scale=1 / 28)  # Roblox reads this FBX as cm (1 m = 100 studs); 1/28 gives 1 stud = 0.28 m
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "helicopter.blend"))


if __name__ == "__main__":
    main()
