# The mega dozer's geometry: metres, +Z up, facing -Y, +X is its left side, grousers on Z = 0. Everything symmetric is
# built on the +X side (what crosses the middle is built whole and cut at x = 0); megadozer.py mirrors it after painting.
# What only one side has (ladder, exhaust, lettering) is in the *_Only parts.
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", d) for d in ("redcoupe", "k2pl", "bike")]
from k2pl_model import (Part, STUD, X, Y, Z, basis, box, circle, cull, cyl, hexc, hull2d, lathe, loft, obox, outline, prism,  # noqa: E402,F401
                        select, slab, slate, to_object, tris, tube)

YELLOW, OCHRE, GRAPHITE = hexc("#E8A317"), hexc("#A6630C"), slate("#262B32")
SILVER = (hexc("#B4C0CC") + slate("#B4C0CC")) / 2
OUTLINE = hexc("#0E1014")
# materials and what a face is, for the painter
YEL, GRA, SIL, DARK, SEAT, GLASS, SCREEN = range(7)
COLORS = [YELLOW, GRAPHITE, SILVER, slate("#14171B"), slate("#3A3F47"), hexc("#16303F"), hexc("#2FB4D6")]
(T_NONE, T_DOOR, T_PANEL, T_LOUVRE, T_GRILLE, T_FAN, T_HAZARD, T_LABEL, T_GRATE, T_STEP, T_BLADE, T_EDGE, T_WHEEL, T_TOOTH, T_ROD, T_BARREL,
 T_SEAT, T_NICHE, T_HEAT, T_TANK, T_BACK, T_ARM, T_HOOD) = range(23)

# ---------------------------------------------------------------- layout
TRACK_X, TRACK_W = 1.75, 1.10
PLATE, RIB = 0.115, 0.05  # the belt: shoe, and the grouser bar on it
SOLE = PLATE + RIB
FRONT, FRONT_R = (-2.74, 0.865), 0.655
REAR, REAR_R = (2.80, 0.80), 0.615
SPROCKET, SPROCKET_R = (0.65, 2.25), 0.55
ROLLER_R, ROLLER_Z, CARRIER_R = 0.24, SOLE + 0.24, 0.165
ROLLERS = [-1.86 + 3.82 * i / 7 for i in range(8)]
PIVOT = V((0, 0.95, 0.88))  # the push arms' rear joint: the blade turns about X here
LIFT = V((1.20, -3.95, 3.10)), V((1.20, -4.74, 1.45))  # lift cylinder: trunnion on the hood, eye on the blade
TILT = V((2.57, -3.05, 1.36)), V((2.57, -5.27, 2.25))  # tilt cylinder: eye on the push arm, eye on the blade
LADDER = V((0, -4.00, 0.98)), V((0, -1.52, 3.46))  # its line (y, z), between x = 1.74 and 2.24
DECK = 3.50  # the walkways' floor


# ---------------------------------------------------------------- undercarriage
def belt_path():
    """The belt's inner line (y, z), counter-clockwise seen from +X."""
    circles = [(FRONT, FRONT_R), (REAR, REAR_R), (SPROCKET, SPROCKET_R)] + [((y, ROLLER_Z), ROLLER_R) for y in (ROLLERS[0], ROLLERS[-1])]
    raw = hull2d([(round(c[0] + r * math.cos(a), 6), round(c[1] + r * math.sin(a), 6)) for c, r in circles
                  for a in (2 * math.pi * k / 28 for k in range(28))])
    return raw


def slopes():
    """The belt's two long upper straights, as (start, end) pairs: the front one, the rear one."""
    raw = belt_path()
    e = [(V(raw[i - 1]), V(raw[i])) for i in range(len(raw))]
    e = [(a, b) if a.x < b.x else (b, a) for a, b in e if (b - a).length > 1 and min(a.y, b.y) > 0.6]
    return sorted(e, key=lambda p: p[0].x)


# the belt's cross-section: (x, height over the inner line, texture u); the last point closes the loop at u = 1
SECTION = [(-0.55, 0.01, 0.0), (-0.55, 0.085, 0.05), (-0.515, PLATE, 0.09), (0.515, PLATE, 0.61), (0.55, 0.085, 0.65),
           (0.55, 0.01, 0.70), (0.50, 0.0, 0.73), (-0.50, 0.0, 0.97)]


BELT = {}


def megadozer_belt(P, phase=0.0):
    """One closed belt (the left one); phase moves its shoes along by that part of a link."""
    raw = belt_path()
    path = []
    for i, p in enumerate(raw):  # long straights: a ring every ~1.2 m
        q = raw[(i + 1) % len(raw)]
        k = max(1, round(math.dist(p, q) / 1.2))
        path += [V((p[0] + (q[0] - p[0]) * j / k, p[1] + (q[1] - p[1]) * j / k)) for j in range(k)]
    m, nor, s = len(path), [], [0.0]
    for i in range(m):
        a, p, b = path[i - 1], path[i], path[(i + 1) % m]
        n0, n1 = (V((d.y, -d.x)).normalized() for d in (p - a, b - p))
        n = (n0 + n1).normalized()
        nor.append(n / max(n.dot(n0), 0.7))
        s.append(s[-1] + (b - p).length)
    links = 2 * round(s[-1] / 0.36 / 2)  # a texture repeat is two links, a whole number of them, so the belt can scroll
    rings = [[P.bm.verts.new((TRACK_X + x, *(path[i] + nor[i] * h))) for x, h, _ in SECTION] for i in range(m)]
    k = len(SECTION)

    def face(vs, uvs, out):
        f = P.bm.faces.new(vs)
        for lp, uv in zip(f.loops, uvs):
            lp[P.uv].uv = uv
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - out) < 0:
            f.normal_flip()
        f[P.lm] = GRA
    rep = links / 2 / s[-1]
    for i in range(m):
        i2 = (i + 1) % m
        mid = (path[i] + path[i2]) / 2 + (nor[i] + nor[i2]) / 2 * PLATE / 2
        for j in range(k):
            j2 = (j + 1) % k
            u0, u1 = SECTION[j][2], SECTION[j2][2] if j2 else 1.0
            face([rings[i][j], rings[i][j2], rings[i2][j2], rings[i2][j]],
                 [(u0, s[i] * rep - phase / 2), (u1, s[i] * rep - phase / 2), (u1, s[i + 1] * rep - phase / 2), (u0, s[i + 1] * rep - phase / 2)], V((TRACK_X, *mid)))
    pitch = BELT["pitch"] = s[-1] / links
    for j in range(links):  # grouser bars: their texels are the band 0.36..0.64 of a link, where the texture draws them
        c = (j + 0.5 + phase) % links * pitch
        i = max(k for k in range(m) if s[k] <= c)
        f = (c - s[i]) / (s[i + 1] - s[i])
        p = path[i].lerp(path[(i + 1) % m], f)
        n = nor[i].normalized().lerp(nor[(i + 1) % m].normalized(), f).normalized()
        t = V((-n.y, n.x))
        rows = []
        for along, h, x, v in ((-0.075, PLATE - 0.015, 0.505, 0.36), (-0.032, SOLE, 0.490, 0.43), (0.032, SOLE, 0.490, 0.57), (0.075, PLATE - 0.015, 0.505, 0.64)):
            q = p + n * h + t * along
            rows.append(([P.bm.verts.new((TRACK_X + e * x, *q)) for e in (-1, 1)], (j + v) / 2))
        mid = V((TRACK_X, *(p + n * PLATE * 0.8)))
        for (a, v0), (b, v1) in zip(rows, rows[1:]):
            face([a[0], a[1], b[1], b[0]], [(0.10, v0), (0.60, v0), (0.60, v1), (0.10, v1)], mid)
        for e, u in ((0, 0.10), (1, 0.60)):
            face([r[0][e] for r in rows], [(u, r[1]) for r in rows], mid)
    print(f"belt: {m} rings, {s[-1]:.2f} m, {links} links of {pitch:.3f} m")


def wheels():
    """Every wheel once, round X at the origin, its outer face towards +X."""
    W = {}
    # sprocket: one wide toothed ring, a deep dish, a big hub
    P = W["sprocket"] = Part("w_sprocket")
    n, hw, root, tip, inner = 18, 0.12, 0.535, 0.65, 0.43
    rows = [[P.bm.verts.new((x, r * math.cos(a), r * math.sin(a))) for k in range(n)
             for r, a in ((q, 2 * math.pi * (k + da) / n) for da, q in ((0, root), (0.34, tip), (0.66, tip)))] for x in (hw, -hw)]
    m = len(rows[0])
    for j in range(m):
        f = P.bm.faces.new((rows[0][j], rows[1][j], rows[1][(j + 1) % m], rows[0][(j + 1) % m]))
        f[P.lm], f[P.lt] = SIL, T_TOOTH
    for row, x, sg in ((rows[0], hw, 1), (rows[1], -hw, -1)):
        inn = [P.bm.verts.new((x, inner * math.cos(a), inner * math.sin(a))) for a in (2 * math.pi * k / n for k in range(n))]
        for k in range(n):
            a, c = inn[k], inn[(k + 1) % n]
            t = [row[(3 * k + i) % m] for i in range(4)]
            for vs in ([a, t[0], t[1]], [a, t[1], t[2], c], [c, t[2], t[3]]):
                f = P.bm.faces.new(vs)
                f.normal_update()
                if f.normal.x * sg < 0:
                    f.normal_flip()
                f[P.lm], f[P.lt] = SIL, T_TOOTH
    lathe(P, V(), X, [(0, 0.36), (0.15, 0.36), (0.185, 0.29), (0.31, 0.25), (0.36, 0.06), (inner, 0.12)], n, [GRA, GRA, YEL, YEL, GRA], T_WHEEL, 0)
    lathe(P, V(), -X, [(0.30, 0.06), (inner, hw)], n, [GRA], T_WHEEL, 0)
    for name, r, w in (("idler_f", FRONT_R, 0.27), ("idler_r", REAR_R, 0.26)):
        P = W[name] = Part("w_" + name)
        lathe(P, V(), X, [(0, 0.15), (0.17, 0.15), (0.215, 0.09), (r - 0.20, 0.06), (r - 0.145, 0.22), (r - 0.05, w), (r, w - 0.06), (r, -w),
                          (r - 0.145, -w + 0.02), (0, -0.10)], 18, [GRA, GRA, YEL, GRA, SIL, SIL, GRA, SIL, GRA], T_WHEEL)
    P = W["roller"] = Part("w_roller")
    lathe(P, V(), X, [(0, 0.44), (0.10, 0.44), (0.125, 0.36), (ROLLER_R, 0.31), (ROLLER_R, 0.055), (0.17, 0.0), (ROLLER_R, -0.055), (ROLLER_R, -0.31)], 12,
          [YEL, YEL, GRA, GRA, DARK, DARK, GRA], T_WHEEL)  # a double roller
    P = W["carrier"] = Part("w_carrier")
    lathe(P, V(), X, [(0, 0.28), (0.10, 0.28), (CARRIER_R, 0.22), (CARRIER_R, -0.2)], 12, [YEL, YEL, GRA], T_WHEEL)
    return W


def stations():
    """Where the wheels stand, on the left: (kind, y, z)."""
    out = [("sprocket", *SPROCKET), ("idler_f", *FRONT), ("idler_r", *REAR)] + [("roller", y, ROLLER_Z) for y in ROLLERS]
    for a, b in slopes():
        d = (b - a).normalized()
        n = V((-d.y, d.x))
        for t in ((0.24, 0.64) if a.x < 0 else (0.34, 0.74)):
            out.append(("carrier", *(a.lerp(b, t) - n * CARRIER_R)))
    return out


def frames(P):
    x0, x1 = TRACK_X - 0.275, TRACK_X + 0.275
    prism(P, [(-2.04, 0.74), (2.14, 0.74), (2.14, 1.30), (1.62, 1.56), (-1.30, 1.56), (-2.04, 1.26)], "x", x0, x1, GRA, bev=0.035)
    prism(P, [(-1.95, 0.585), (2.05, 0.585), (2.05, 0.76), (-1.95, 0.76)], "x", TRACK_X - 0.33, TRACK_X + 0.33, GRA, bev=0.025, outline=False)  # rock guard
    for side, s in ((1, 1), (-1, -1)):  # forks that carry the idlers, on both sides of the wheel
        a, b = sorted((TRACK_X + s * 0.285, TRACK_X + s * 0.375))
        for c, e, y in ((FRONT, 0.17, -1), (REAR, 0.16, 1)):
            pr = [(c[0] + y * e, c[1] - e * 0.7), (c[0] + y * e, c[1] + e * 0.7), (c[0] + y * e * 0.5, c[1] + e), (c[0] - y * 0.45, c[1] + 0.22),
                  (c[0] - y * 1.15, 1.22), (c[0] - y * 1.15, 0.70), (c[0] - y * 0.45, c[1] - 0.20), (c[0] + y * e * 0.5, c[1] - e)]
            prism(P, pr, "x", a, b, YEL if side > 0 else GRA, bev=0.02 if side > 0 else 0, outline=side > 0, tag=T_NONE)
            if side > 0:
                cyl(P, (b - 0.01, *c), (b + 0.07, *c), 0.115, 10, GRA, outline=False)
    for k in range(4):  # bolted armour on the outer face
        y0 = -1.80 + 0.93 * k
        box(P, (x1 - 0.02, x1 + 0.045), (y0, y0 + 0.86), (0.86, 1.24), YEL, bev=0.02, tag=T_PANEL, outline=False)
    box(P, (x1 - 0.02, x1 + 0.03), (-1.2, 1.5), (1.32, 1.46), YEL, bev=0.015, outline=False, tag=T_HAZARD)
    # recoil spring cover on top, the tower under the sprocket
    prism(P, [(-1.75, 1.40), (-1.55, 1.70), (-0.55, 1.70), (-0.30, 1.54)], "x", TRACK_X - 0.17, TRACK_X + 0.17, YEL, bev=0.03, tag=T_NONE)
    prism(P, [(-0.45, 1.50), (1.95, 1.50), (1.45, 1.95), (1.12, 2.40), (0.90, 2.62), (0.40, 2.62), (0.18, 2.40), (-0.05, 1.90)], "x",
          TRACK_X - 0.46, TRACK_X - 0.15, YEL, bev=0.03, tag=T_NONE)
    prism(P, [(-0.15, 1.50), (1.62, 1.50), (1.30, 1.64), (0.10, 1.64)], "x", TRACK_X - 0.2, TRACK_X + 0.22, GRA, bev=0.025)
    for kind, y, z in stations():  # arms of the carrier rollers
        if kind == "carrier":
            foot = V((TRACK_X + 0.02, min(max(y * 0.62, -1.5), 1.7), 1.45))
            d = V((TRACK_X + 0.02, y, z - 0.02)) - foot
            obox(P, foot + d / 2, (X, X.cross(d), d), (0.10, 0.075, d.length / 2), GRA, outline=False)
    # trunnion of the push arm
    cyl(P, (x1 - 0.03, *PIVOT.yz), (2.40, *PIVOT.yz), 0.24, 14, GRA)
    cyl(P, (2.36, *PIVOT.yz), (2.90, *PIVOT.yz), 0.15, 14, SIL, bev=0.02, outline=False)


# ---------------------------------------------------------------- body
def hood_w(y):
    return 0.92 + (y + 3.45) * 0.18 / 2.30


def hood_z(y):
    return 3.60 + (y + 3.45) * 0.22 / 2.30


def hood_side(y0, y1, z0, z1):
    return [V((hood_w(y), y, z)) for y, z in ((y0, z0), (y1, z0), (y1, z1), (y0, z1))]


IN = V((0, 0, 2.5))  # somewhere inside the body: plates lie on the side away from it


def body(B):
    # belly and frame
    prism(B, [(-3.30, 1.30), (-2.85, 0.88), (3.70, 0.88), (4.35, 1.25), (4.35, 1.85), (-3.30, 1.85)], "x", -1.06, 1.06, GRA, bev=0.04)
    box(B, (-1.55, 1.55), (-1.85, -1.40), (0.98, 1.34), GRA, bev=0.04, outline=False)  # equaliser bar
    cyl(B, (-1.55, 0.65, 1.15), (1.55, 0.65, 1.15), 0.21, 12, GRA, outline=False)  # pivot shaft
    cyl(B, (1.0, *SPROCKET), (1.36, *SPROCKET), 0.50, 16, YEL, outline=False)  # final drive
    cyl(B, (1.30, *SPROCKET), (1.72, *SPROCKET), 0.34, 14, GRA, outline=False)
    prism(B, [(-3.52, 1.55), (-3.40, 1.05), (-2.6, 0.95), (-2.6, 1.80), (-3.52, 1.80)], "x", -0.88, 0.88, GRA, bev=0.035)  # nose guard
    # hood
    rings = []
    for y in (-3.45, -1.10):
        w, z = hood_w(y), hood_z(y)
        rings.append([V(p) for p in ((-w, y, 1.70), (w, y, 1.70), (w, y, z - 0.26), (w - 0.24, y, z), (0.24 - w, y, z), (-w, y, z - 0.26))])
    loft(B, rings, YEL, bev=0.04, tag=T_HOOD)
    prism(B, [(-3.30, 3.61), (-3.18, 3.70), (-1.60, 3.86), (-1.48, 3.77)], "x", -0.36, 0.36, YEL, bev=0.025, outline=False, tag=T_NONE)  # ridge
    # radiator: dark core in a heavy frame
    box(B, (-0.72, 0.72), (-3.50, -3.35), (1.98, 3.30), DARK, tag=T_GRILLE, outline=False)
    box(B, (0.70, 0.95), (-3.62, -3.36), (1.62, 3.48), YEL, bev=0.035)
    prism(B, [(-3.62, 3.26), (-3.66, 3.50), (-3.50, 3.66), (-3.30, 3.66), (-3.30, 3.26)], "x", -0.965, 0.965, YEL, bev=0.03)
    prism(B, [(-3.63, 1.60), (-3.63, 2.00), (-3.36, 2.00), (-3.36, 1.60)], "x", -0.80, 0.80, YEL, bev=0.03, tag=T_HAZARD)
    # hood sides: three doors below, the smooth plate for the lettering above
    for k, (y0, y1) in enumerate(((-3.22, -2.60), (-2.54, -1.92), (-1.86, -1.22))):
        slab(B, hood_side(y0, y1, 1.92, 2.66), 0.05, YEL, IN, bev=0.018, tag=T_DOOR, outline=False,
             **({"inset": (X, 0.10, 0.035, DARK, T_LOUVRE)} if k != 1 else {}))
    slab(B, hood_side(-3.22, -1.22, 2.74, 3.34), 0.05, YEL, IN, bev=0.02, tag=T_LABEL, outline=False)
    # cab pedestal
    box(B, (-1.12, 1.12), (-1.14, 0.80), (1.70, 3.74), YEL, bev=0.04, tag=T_NONE)
    # lift cylinders' mounts on the hood
    prism(B, [(-3.50, 2.74), (-3.50, 3.42), (-3.05, 3.42), (-2.85, 3.20), (-2.85, 2.90), (-3.05, 2.74)], "x", 0.86, 1.44, YEL, bev=0.03)
    for a in (0.96, 1.36):
        prism(B, [(-3.40, 2.74), (-3.40, 3.42), (-3.80, 3.38), (-4.04, 3.28), (-4.12, 3.10), (-4.04, 2.93), (-3.80, 2.82)], "x", a, a + 0.08, YEL, bev=0.02, outline=False)
    cyl(B, (0.91, *LIFT[0].yz), (1.49, *LIFT[0].yz), 0.085, 10, GRA, outline=False)
    # sponson over the sprocket, under the front walkway
    box(B, (1.05, 1.72), (-1.05, 0.66), (3.12, 3.44), YEL, bev=0.03)
    box(B, (1.69, 1.765), (-0.95, -0.22), (3.17, 3.39), YEL, bev=0.015, tag=T_DOOR, outline=False)
    box(B, (1.69, 1.765), (-0.16, 0.57), (3.17, 3.39), YEL, bev=0.015, tag=T_DOOR, outline=False)
    # rear: the body, its wide shoulders, the engine deck
    prism(B, [(0.70, 1.70), (4.38, 1.70), (4.38, 3.44), (0.70, 3.44)], "x", -1.10, 1.10, YEL, bev=0.04)
    prism(B, [(0.80, 3.44), (0.80, 3.10), (1.34, 3.06), (1.92, 2.64), (2.34, 2.38), (4.32, 2.38), (4.32, 3.44)], "x", 1.02, 1.96, YEL, bev=0.04)
    for k, (y0, y1) in enumerate(((2.20, 2.86), (2.93, 3.59), (3.66, 4.24))):
        box(B, (1.94, 2.01), (y0, y1), (2.50, 3.34), YEL, bev=0.02, tag=T_DOOR, outline=False, inset=(X, 0.09, 0.045, DARK, (T_LOUVRE, T_NICHE, T_LOUVRE)[k]))
    prism(B, [(0.90, 3.36), (0.90, 3.18), (1.42, 3.14), (1.98, 2.78), (2.11, 2.78), (2.11, 3.36)], "x", 1.94, 2.00, YEL, bev=0.018, tag=T_PANEL, outline=False)
    for k, (y0, y1) in enumerate(((1.95, 2.70), (2.78, 3.46), (3.54, 4.28))):  # lower side, between the tracks
        box(B, (1.08, 1.15), (y0, y1), (1.30, 2.28), YEL, bev=0.02, tag=T_DOOR if k else T_PANEL, outline=False,
            **({"inset": (X, 0.11, 0.04, DARK, T_LOUVRE)} if k == 1 else {}))
    for y in (1.91, 2.74, 3.50, 4.32):
        box(B, (1.06, 1.20), (y - 0.03, y + 0.03), (1.13, 2.36), GRA, outline=False)
    w, z = 1.20, 3.96
    loft(B, [[V(p) for p in ((-w, y, 3.40), (w, y, 3.40), (w, y, z - 0.18), (w - 0.18, y, z), (0.18 - w, y, z), (-w, y, z - 0.18))] for y in (0.78, 4.24)],
         YEL, bev=0.035, tag=T_HOOD)
    box(B, (-0.80, 0.80), (0.98, 2.28), (3.90, 4.10), YEL, bev=0.03, inset=(Z, 0.10, 0.05, DARK, T_GRILLE), tag=T_NONE)
    box(B, (-0.80, 0.80), (2.46, 4.02), (3.90, 4.08), YEL, bev=0.03, tag=T_PANEL)
    cyl(B, (0.40, 2.88, 4.04), (0.40, 2.88, 4.16), 0.33, 12, GRA, outline=False, inset=(Z, 0.05, 0.04, DARK, T_FAN))
    cyl(B, (0.40, 3.60, 4.04), (0.40, 3.60, 4.16), 0.33, 12, GRA, outline=False, inset=(Z, 0.05, 0.04, DARK, T_FAN))
    for k in range(4):  # deck sides: low louvres above the walkway
        y0 = 0.94 + 0.83 * k
        box(B, (1.18, 1.235), (y0, y0 + 0.72), (3.55, 3.74), DARK, tag=T_LOUVRE, outline=False)
    # rear wall and counterweight
    box(B, (-0.98, 0.98), (4.34, 4.46), (2.52, 3.36), YEL, bev=0.025, inset=(Y, 0.12, 0.05, DARK, T_GRILLE), tag=T_DOOR)
    prism(B, [(4.20, 1.10), (4.62, 1.10), (4.90, 1.38), (4.90, 2.16), (4.72, 2.42), (4.20, 2.42)], "x", -1.62, 1.62, YEL, bev=0.05, tag=T_HAZARD)
    prism(B, [(4.24, 0.98), (4.66, 0.98), (4.66, 1.14), (4.24, 1.14)], "x", -0.75, 0.75, GRA, bev=0.02, outline=False)
    for a in (0.10, 0.34):  # towing lugs
        prism(B, [(4.60, 1.02), (4.86, 0.92), (4.98 - 0.08, 1.00), (4.90, 1.28), (4.70, 1.34)], "x", a, a + 0.09, GRA, outline=False)
    cyl(B, (0.04, 4.80, 1.08), (0.49, 4.80, 1.08), 0.05, 8, SIL, outline=False)


# ---------------------------------------------------------------- blade
def blade_y(z):
    return -5.0 - 0.42 * ((z - 1.5) / 1.45) ** 2


def wing(x):
    return -0.68 * max(0.0, abs(x) - 1.9)


BLADE_X = (-3.11, -1.9, 1.9, 3.11)


def swept(P, prof, mat, xs=BLADE_X, **kw):
    """A (y, z) profile along the blade, following its wings."""
    loft(P, [[V((x, y + wing(x), z)) for y, z in prof] for x in xs], mat, **kw)


def blade(P):
    zs = [0.40, 0.72, 1.04, 1.36, 1.68, 2.0, 2.32, 2.64, 2.94]
    face = [(blade_y(z), z) for z in zs]
    back = [(blade_y(z) + 0.14, z) for z in (2.94, 2.2, 1.5, 0.8, 0.40)]
    swept(P, face + back, YEL, tag=T_BLADE)
    yb = lambda x, z: blade_y(z) + 0.14 + wing(x)  # noqa: E731
    def rib(x, w, z0, z1, deep):
        root = [(yb(x, z) - 0.02, z) for z in np.linspace(z1, z0, 5)]  # follows the blade's back
        prism(P, [*root, (yb(x, z0 + 0.1) + deep, z0 + 0.12), (yb(x, 1.4) + deep * 0.85, 1.4), (yb(x, z1 - 0.1) + deep * 0.75, z1 - 0.1)], "x", x - w, x + w,
              YEL, outline=False)
    # cutting edge with its end bits
    e = blade_y(0.42)
    swept(P, [(e + 0.05, 0.52), (e - 0.045, 0.52), (e - 0.30, 0.07), (e - 0.27, 0.01), (e - 0.10, 0.01), (e + 0.14, 0.26)], SIL, bev=0.016, tag=T_EDGE)
    for a, b in ((2.68, 3.20),):
        swept(P, [(e + 0.06, 0.66), (e - 0.09, 0.66), (e - 0.395, 0.06), (e - 0.36, 0.0), (e - 0.08, 0.0), (e + 0.16, 0.30)], SIL, (a, b), bev=0.02, tag=T_EDGE)
    # crown
    t = blade_y(2.94)
    swept(P, [(t - 0.07, 2.82), (t - 0.07, 3.02), (t + 0.02, 3.10), (t + 0.34, 3.10), (t + 0.44, 3.00), (t + 0.44, 2.72), (t + 0.10, 2.66)], YEL, bev=0.03, tag=T_NONE)
    # horns over the crown with their pins, ribs below them
    horn = [(-4.96, 1.80), (-4.74, 2.02), (-4.62, 2.50), (-4.62, 2.98), (-4.74, 3.34), (-5.02, 3.58), (-5.38, 3.62), (-5.66, 3.44), (-5.68, 3.26),
            (-5.42, 3.24), (-5.14, 3.00), (-5.0, 2.6)]
    for x in (0.0, 0.62, 1.75):
        prism(P, horn, "x", x - 0.11, x + 0.11, YEL, bev=0.028, tag=T_NONE)
        for s in (-1, 1):  # bosses, the pin sticks out of them
            if x or s > 0:
                lathe(P, V((x + s * 0.11, -5.0, 3.28)), X * s, [(0, 0.115), (0.095, 0.115), (0.10, 0.06), (0.185, 0.06), (0.205, -0.01)], 12, [SIL, SIL, YEL, YEL], T_NONE)
        rib(x, 0.08, 0.50, 2.02, 0.28)
    rib(2.95, 0.06, 0.50, 2.72, 0.22)
    swept(P, [(-5.02, 0.46), (-5.02, 0.98), (-4.84, 0.98), (-4.72, 0.86), (-4.72, 0.58), (-4.84, 0.46)], YEL, (-3.06, -1.9, 1.9, 3.06), bev=0.025, tag=T_BACK)
    swept(P, [(-4.92, 1.98), (-4.92, 2.28), (-4.78, 2.24), (-4.78, 2.02)], YEL, (-3.06, -1.9, 1.9, 3.06), tag=T_BACK, outline=False)
    # cheeks
    d = wing(3.14)
    cheek = [(blade_y(0.42) - 0.06, 0.40), (blade_y(0.9) - 0.12, 0.9), (blade_y(1.5) - 0.14, 1.5), (blade_y(2.2) - 0.14, 2.2), (blade_y(2.94) - 0.13, 2.94),
             (blade_y(2.94) - 0.02, 3.14), (blade_y(2.94) + 0.40, 3.14), (blade_y(2.4) + 0.46, 2.4), (blade_y(1.5) + 0.48, 1.5), (blade_y(0.8) + 0.46, 0.7), (blade_y(0.42) + 0.22, 0.34)]
    prism(P, [(y + d, z) for y, z in cheek], "x", 3.06, 3.20, YEL, bev=0.03, tag=T_NONE, inset=(X, 0.13, 0.05, YEL, T_NICHE))
    # lugs of the lift cylinders
    for a in (1.01, 1.31):
        c = LIFT[1]
        prism(P, [(yb(1, 1.1) - 0.02, 1.10), (c.y + 0.02, 1.26), (c.y + 0.14, 1.36), (c.y + 0.16, 1.48), (c.y + 0.08, 1.60), (yb(1, 1.9) - 0.02, 1.90)],
              "x", a, a + 0.08, YEL, tag=T_NONE, outline=False)
    cyl(P, (0.97, *LIFT[1].yz), (1.43, *LIFT[1].yz), 0.07, 10, SIL, outline=False)
    for a in (2.40, 2.66):  # ... and of the tilt cylinders, on the blade and on the arm
        c = TILT[1]
        prism(P, [(yb(2.5, 1.95) - 0.02, 1.95), (c.y + 0.06, 2.10), (c.y + 0.14, 2.25), (c.y + 0.06, 2.40), (yb(2.5, 2.6) - 0.02, 2.6)], "x", a, a + 0.08,
              YEL, tag=T_NONE, outline=False)
        c = TILT[0]
        prism(P, [(c.y - 0.34, 1.02), (c.y - 0.16, 1.46), (c.y, 1.54), (c.y + 0.16, 1.46), (c.y + 0.34, 1.02)], "x", a, a + 0.08, YEL, outline=False)
    for c in TILT:
        cyl(P, (2.36, *c.yz), (2.78, *c.yz), 0.07, 8, SIL, outline=False)
    # push arms: box beams to the rear joint, the eye, a brace to the blade's middle
    yp, zp = PIVOT.yz
    end = lambda x, z: yb(x, 0.9) - 0.04  # noqa: E731  (against the blade's slanting back)
    loft(P, [[V((x, y, z)) for y, z in ((yp + 0.30, zp - 0.20), (yp + 0.30, zp + 0.20), (yp - 0.10, 1.18), (-2.2, 1.13), (-4.2, 1.20), (end(x, 1.4), 1.42),
                                        (end(x, 0.4), 0.50), (-4.2, 0.46), (-2.2, 0.56), (yp - 0.10, 0.58))] for x in (2.38, 2.76)], YEL, bev=0.035, tag=T_ARM)
    for k, (y0, y1) in enumerate(((-4.0, -2.75), (-2.60, -1.35), (-1.20, 0.35))):
        box(P, (2.74, 2.80), (y0, y1), (0.68, 1.02), YEL, bev=0.018, tag=T_PANEL, outline=False)
    cyl(P, (2.36, *PIVOT.yz), (2.83, *PIVOT.yz), 0.37, 16, YEL, bev=0.03)
    box(P, (2.44, 2.70), (-3.95, -3.45), (1.14, 1.24), GRA, bev=0.015, tag=T_STEP, outline=False)
    box(P, (2.44, 2.70), (-2.55, -1.2), (1.10, 1.17), GRA, bev=0.015, tag=T_STEP, outline=False)
    a, b = V((2.45, -4.15, 0.80)), V((1.10, -4.85, 0.76))
    obox(P, (a + b) / 2, (b - a, (b - a).cross(Z), Z), ((b - a).length / 2, 0.11, 0.15), YEL, bev=0.025, tag=T_NONE, outline=False)


def hydraulics(P):
    def ram(a, b, r, barrel, back, eye_a, w):
        """Barrel from `back` behind a to `barrel` along a -> b, rod to the eye at b."""
        d = (b - a).normalized()
        p, q = a - d * back, a + d * barrel
        L = barrel + back
        lathe(P, q, d, [(r * 0.55, 0.0), (r * 1.14, 0.0), (r * 1.14, -0.13), (r, -0.14), (r, -L + 0.12), (r * 1.12, -L + 0.11), (r * 1.12, -L), (0, -L)], 14,
              [GRA, GRA, GRA, YEL, GRA, GRA, GRA], [0, 0, 0, T_BARREL, 0, 0, 0])
        tube(P, [q - d * 0.02, b - d * 0.06], r * 0.56, SIL, n=14, tag=T_ROD)
        for c, on in ((b, True), (a, eye_a)):
            if on:
                cyl(P, c - X * w, c + X * w, r * 0.95, 12, GRA)
        return p
    ram(*LIFT, 0.155, 0.58, 0.68, False, 0.11)
    cyl(P, LIFT[0] - X * 0.17, LIFT[0] + X * 0.17, 0.10, 10, GRA)
    ram(*TILT, 0.135, 1.36, -0.08, True, 0.085)
    # hose along the lift barrel, its elbow on the hood
    a = LIFT[0]
    d = (LIFT[1] - a).normalized()
    up = X.cross(d).normalized()
    up = up if up.y > 0 else -up
    tube(P, [a + d * 0.42 + up * 0.15, a + d * 0.36 + up * 0.22, a - d * 0.45 + up * 0.22, a - d * 0.60 + up * 0.32, V((1.10, -3.30, 3.40))], 0.03, GRA, n=5)


# ---------------------------------------------------------------- cab
def cab(P):
    # lower walls, flaring upwards
    def ring(z, w, y0, y1):
        return [V((-w, y0, z)), V((w, y0, z)), V((w, y1, z)), V((-w, y1, z))]
    loft(P, [ring(3.70, 0.98, -1.02, 0.66), ring(4.14, 1.02, -1.09, 0.68)], YEL, bev=0.03, tag=T_NONE)
    lo, hi = 4.10, 5.34
    f = lambda z: (z - lo) / (hi - lo)  # noqa: E731
    wx = lambda z: 1.00 + 0.13 * f(z)  # noqa: E731
    yf = lambda z: -1.07 - 0.14 * f(z)  # noqa: E731
    yr = lambda z: 0.66 + 0.06 * f(z)  # noqa: E731

    def post(pts, h):
        (x0, y0), (x1, y1) = pts
        loft(P, [[V((x0 + i * h[0], y0 + j * h[1], lo)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                 [V((x1 + i * h[0], y1 + j * h[1], hi)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], GRA, bev=0.018)
    post(((wx(lo) - 0.07, yf(lo) + 0.07), (wx(hi) - 0.07, yf(hi) + 0.07)), (0.075, 0.075))
    post(((wx(lo) - 0.07, yr(lo) - 0.08), (wx(hi) - 0.07, yr(hi) - 0.08)), (0.075, 0.09))
    post(((wx(lo) - 0.05, -0.28), (wx(hi) - 0.05, -0.28)), (0.055, 0.06))
    box(P, (-wx(hi) - 0.02, wx(hi) + 0.02), (yf(hi) - 0.02, yr(hi) + 0.02), (5.26, 5.40), GRA, bev=0.02, outline=False)
    prism(P, [(-1.44, 5.36), (-1.47, 5.48), (-1.36, 5.58), (0.80, 5.60), (0.90, 5.52), (0.90, 5.36)], "x", -1.32, 1.32, YEL, bev=0.035, tag=T_NONE)
    box(P, (-0.86, 0.86), (-1.00, 0.10), (5.57, 5.635), YEL, bev=0.02, outline=False, tag=T_PANEL)
    # roll-over posts behind
    prism(P, [(0.60, 3.60), (0.92, 3.60), (0.94, 5.40), (0.68, 5.40)], "x", 0.98, 1.22, GRA, bev=0.03)
    # door: lower panel, sill
    box(P, (0.99, 1.05), (-0.98, -0.32), (3.80, 4.08), YEL, bev=0.015, tag=T_DOOR, outline=False)
    box(P, (0.99, 1.05), (-0.24, 0.50), (3.80, 4.08), YEL, bev=0.015, tag=T_LOUVRE, outline=False)
    box(P, (-0.80, 0.80), (-1.12, -1.05), (3.82, 4.02), GRA, bev=0.015, tag=T_NONE, outline=False)
    # interior
    k = dict(outline=False, solid=False)
    box(P, (-0.92, 0.92), (-0.95, 0.60), (4.12, 4.16), DARK, **k)
    prism(P, [(-0.99, 4.14), (-0.99, 4.46), (-0.90, 4.56), (-0.66, 4.46), (-0.72, 4.14)], "x", -0.80, 0.80, SEAT, tag=T_NONE, **k)  # dashboard
    prism(P, [(-0.78, 4.48), (-0.80, 4.70), (-0.75, 4.71), (-0.72, 4.49)], "x", -0.62, -0.22, DARK, **k)
    prism(P, [(-0.78, 4.48), (-0.80, 4.70), (-0.75, 4.71), (-0.72, 4.49)], "x", 0.22, 0.62, DARK, **k)
    box(P, (-0.20, 0.20), (-0.12, 0.28), (4.14, 4.34), DARK, **k)
    box(P, (-0.29, 0.29), (-0.22, 0.34), (4.34, 4.48), SEAT, bev=0.03, tag=T_SEAT, **k)
    prism(P, [(0.24, 4.44), (0.42, 4.44), (0.54, 5.00), (0.40, 5.00)], "x", -0.28, 0.28, SEAT, bev=0.03, tag=T_SEAT, **k)
    prism(P, [(0.42, 5.00), (0.53, 5.00), (0.56, 5.16), (0.45, 5.16)], "x", -0.14, 0.14, SEAT, tag=T_SEAT, **k)
    box(P, (0.34, 0.52), (-0.30, 0.30), (4.16, 4.58), GRA, **k)
    cyl(P, (0.43, -0.20, 4.57), (0.43, -0.27, 4.80), 0.022, 5, SIL, **k)
    cyl(P, (0.43, -0.262, 4.77), (0.43, -0.285, 4.86), 0.042, 6, DARK, **k)


def glass(G):
    """Panes set back into their frames; whole, so that the streaks run one way."""
    lo, hi = 4.14, 5.28
    f = lambda z: (z - 4.10) / 1.24  # noqa: E731
    wx = lambda z: 1.00 + 0.13 * f(z) - 0.045  # noqa: E731
    yf = lambda z: -1.07 - 0.14 * f(z) + 0.045  # noqa: E731
    yr = lambda z: 0.66 + 0.06 * f(z) - 0.05  # noqa: E731
    c = V((0, -0.2, 4.6))
    G.face([(-wx(lo) + .03, yf(lo), lo), (wx(lo) - .03, yf(lo), lo), (wx(hi) - .03, yf(hi), hi), (-wx(hi) + .03, yf(hi), hi)], GLASS, 0, c)
    G.face([(-wx(lo) + .03, yr(lo), lo), (wx(lo) - .03, yr(lo), lo), (wx(hi) - .03, yr(hi), hi), (-wx(hi) + .03, yr(hi), hi)], GLASS, 0, c)
    for s in (1, -1):
        for a, b in ((None, -0.28), (-0.28, None)):
            p = [(s * wx(z), (a if a is not None else yf(z) + 0.03) if e == 0 else (b if b is not None else yr(z) - 0.03), z)
                 for e, z in ((0, lo), (1, lo), (1, hi), (0, hi))]
            G.face(p, GLASS, 0, c)


# ---------------------------------------------------------------- walkways, rails, ladder
R = 0.034  # rail radius: fat on purpose


def walkways(P, O):
    """P: both sides; O: only the left (ladder) or only the right (its closed front rail)."""
    k = dict(outline=False)
    box(P, (1.09, 2.14), (-1.56, 0.86), (DECK - 0.08, DECK), GRA, tag=T_GRATE, **k)
    box(P, (1.18, 2.14), (0.83, 4.40), (DECK - 0.07, DECK + 0.006), GRA, tag=T_GRATE, **k)
    box(P, (-2.14, 2.14), (4.28, 4.80), (DECK - 0.09, DECK - 0.006), GRA, tag=T_GRATE, **k)
    # kerbs
    box(P, (2.10, 2.17), (-1.58, 4.83), (DECK - 0.10, DECK + 0.11), YEL, **k)
    box(P, (-2.10, 2.10), (4.77, 4.83), (DECK - 0.10, DECK + 0.11), YEL, **k)
    box(P, (1.06, 1.72), (-1.60, -1.54), (DECK - 0.10, DECK + 0.11), YEL, **k)
    for y in (-1.35, -0.5, 0.30):  # brackets
        prism(P, [(1.10, DECK - 0.07), (2.08, DECK - 0.07), (2.08, DECK - 0.16), (1.50, 3.10), (1.10, 3.05)], "y", y - 0.035, y + 0.035, YEL, **k)
    for y in (1.2, 2.2, 3.2, 4.1):
        prism(P, [(1.90, DECK - 0.06), (2.11, DECK - 0.06), (2.11, DECK - 0.14), (1.95, 3.18), (1.90, 3.18)], "y", y - 0.035, y + 0.035, YEL, **k)
    # rails: posts, top and middle
    x, yb, top, mid = 2.135, 4.80, DECK + 1.02, DECK + 0.56
    for y in (-1.53, -0.62, 0.28, 1.18, 2.08, 2.98, 3.88):
        tube(P, [(x, y, DECK - 0.02), (x, y, top)], R, GRA, n=5)
    for px in (0.72, 1.42, x):
        tube(P, [(px, yb, DECK - 0.02), (px, yb, top)], R, GRA, n=5)
    for z in (top, mid):
        tube(P, [(x, -1.57, z), (x, yb - 0.05, z), (x - 0.05, yb, z), (0, yb, z)], R + (0.004 if z == top else -0.004), GRA, n=6, caps=(True, False))
    # right side: the front is closed
    for z in (top, mid):
        tube(O, [(-x, -1.53, z), (-1.18, -1.53, z)], R, GRA, n=6)
    tube(O, [(-1.18, -1.53, DECK - 0.02), (-1.18, -1.53, top + 0.02)], R, GRA, n=6, caps=(False, True))
    # left side: the ladder
    a, b = LADDER
    d = (b - a).normalized()
    n = V((0, -d.z, d.y))
    for xs in (1.77, 2.21):
        obox(O, V((xs, 0, 0)) + (a + b) / 2 + d * 0.02, (X, n, d), (0.032, 0.085, (b - a).length / 2 + 0.06), YEL, bev=0.012, outline=False)
    steps = 10
    for i in range(steps):
        c = a.lerp(b, (i + 0.45) / steps)
        box(O, (1.79, 2.19), (c.y - 0.12, c.y + 0.12), (c.z - 0.025, c.z + 0.025), GRA, tag=T_STEP, outline=False)
    for xs in (1.75, 2.23):
        at = lambda t: V((xs, 0, 0)) + a.lerp(b, t)  # noqa: E731, B023
        h = Z * 0.82
        top_end = V((xs, b.y + 0.12, top + 0.02 if xs > 2 else DECK + 0.95))
        tube(O, [at(0.20) + n * 0.02, at(0.20) + h * 0.86, at(0.24) + h, at(0.97) + h, top_end], R, GRA, n=6)
        for t in (0.47, 0.73):
            tube(O, [at(t), at(t) + h], R - 0.004, GRA, n=5)
        tube(O, [at(0.20) + h * 0.5, at(0.99) + h * 0.5], R - 0.010, GRA, n=5)
    tube(O, [(1.75, b.y + 0.12, DECK - 0.02), (1.75, b.y + 0.12, DECK + 0.95)], R, GRA, n=5)
    box(O, (1.80, 2.18), (-4.06, -3.96), (0.80, 0.88), GRA, tag=T_STEP, outline=False)  # a hanging first step
    for xs in (1.82, 2.16):
        tube(O, [(xs, -4.01, 0.86), (xs, -3.98, 1.02)], 0.02, GRA, n=4)


# ---------------------------------------------------------------- details, lights
def lamp(P, L, c, d, w=0.30, h=0.22, depth=0.18, leg=0.10):
    """A chunky angular work lamp at c, shining along d: housing with a lip, the lens in it, a foot."""
    d = V(d).normalized()
    u = d.cross(Z).normalized() if abs(d.z) < 0.9 else X
    v = u.cross(d)
    if v.z < 0:
        v = -v
    q = lambda k, e: [c + d * e + u * (w / 2 * k * i) + v * (h / 2 * k * j) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]  # noqa: E731
    loft(P, [q(0.62, -depth / 2), q(1.0, -depth * 0.05), q(1.0, depth / 2)], GRA, outline=False, inset=(d, 0.028, 0.02, DARK, T_NONE))
    loft(L, [q(0.74, depth / 2 - 0.028), q(0.68, depth / 2 + 0.004)], SIL, outline=False, solid=False)
    if leg:
        box(P, (c.x - 0.04, c.x + 0.04), (c.y - 0.04, c.y + 0.04), (c.z - h / 2 - leg, c.z - h / 2 + 0.02), GRA, outline=False)


def details(P, O, L, A):
    """P both sides, O one side only, L white lenses, A amber domes."""
    k = dict(outline=False)
    zr = 5.60
    for x in (0.34, 0.98):
        lamp(P, L, V((x, -1.34, zr + 0.145)), (0, -1, -0.12), leg=0.06)
    lamp(P, L, V((1.22, -0.40, zr + 0.135)), (1, 0, -0.12), leg=0.06)
    lamp(P, L, V((0.62, 0.80, zr + 0.135)), (0, 1, -0.12), leg=0.06)
    lamp(P, L, V((0.55, -3.62, 3.80)), (0, -1, -0.10), w=0.34, h=0.24, depth=0.2, leg=0.06)
    lamp(P, L, V((1.75, 4.86, 3.28)), (0, 1, -0.1), w=0.28, h=0.2, leg=0)
    # beacons on the roof
    c = V((1.12, 0.42, zr))
    cyl(P, c - Z * 0.03, c + Z * 0.07, 0.13, 10, GRA, **k)
    lathe(A, c, Z, [(0, 0.25), (0.06, 0.245), (0.095, 0.20), (0.105, 0.06)], 10, SIL)
    # air conditioning, antennas
    box(P, (-0.52, 0.52), (0.12, 0.66), (zr - 0.02, zr + 0.20), GRA, bev=0.03, inset=(Y, 0.05, 0.02, DARK, T_LOUVRE), **k)
    tube(P, [(1.16, 0.74, zr - 0.02), (1.16, 0.76, zr + 0.10)], 0.034, DARK, n=6, caps=(False, True))
    tube(P, [(1.16, 0.76, zr + 0.08), (1.16, 0.86, zr + 0.62)], 0.022, DARK, n=5, caps=(False, True), r1=0.014)
    # radiator bars
    for z in np.arange(2.10, 3.24, 0.17):
        box(P, (-0.71, 0.71), (-3.575, -3.49), (z - 0.028, z + 0.028), GRA, **k)
    box(P, (-0.055, 0.055), (-3.605, -3.50), (1.99, 3.28), GRA, **k)
    # door handles, hood grab rail
    for y in (-2.68, -1.96, -1.30):
        p = V((hood_w(y) + 0.05, y, 2.44))
        tube(P, [p, p + X * 0.07, p + X * 0.07 - Z * 0.24, p - Z * 0.24], 0.022, GRA, n=4)
    q = [V((hood_w(y) + 0.02, y, hood_z(y) - 0.17)) for y in (-3.05, -1.70)]
    tube(P, [q[0], q[0] + X * 0.10 + Y * 0.04, q[1] + X * 0.10 - Y * 0.04, q[1]], R, GRA, n=5)
    for y in (2.80, 3.53, 4.18):
        tube(P, [(2.0, y, 3.04), (2.07, y, 3.04), (2.07, y, 2.80), (2.0, y, 2.80)], 0.022, GRA, n=4)
    tube(P, [(1.04, -0.42, 4.02), (1.12, -0.42, 4.02), (1.17, -0.42, 4.60), (1.12, -0.42, 4.60)], 0.026, SIL, n=5)  # cab door
    tube(P, [(1.06, -1.02, 4.0), (1.16, -1.10, 4.06), (1.24, -1.18, 5.0), (1.14, -1.14, 5.1)], 0.026, GRA, n=5)
    # mirrors
    tube(P, [(2.135, -1.50, DECK + 0.9), (2.20, -1.66, DECK + 1.15), (2.20, -1.66, DECK + 1.50)], 0.026, GRA, n=4)
    box(P, (2.08, 2.34), (-1.70, -1.62), (DECK + 1.12, DECK + 1.52), GRA, bev=0.02, **k)
    # fuel caps, massive bolts on the counterweight
    cyl(P, (1.66, 2.0, DECK), (1.66, 2.0, DECK + 0.09), 0.12, 10, GRA, **k)
    for x, z in ((0.80, 1.62), (0.80, 2.0), (1.40, 1.62), (1.40, 2.0)):
        lathe(P, V((x, 4.90, z)), Y, [(0, 0.05), (0.075, 0.05), (0.08, -0.01)], 6, GRA)
    # wipers
    tube(P, [(0.30, -1.135, 4.16), (0.42, -1.20, 4.62)], 0.018, DARK, n=4, caps=(False, True))
    # left front: the exhaust stack with its heat shield and the slanted mouth under a flap
    e = V((0.50, -1.80, 0))
    zb = hood_z(-1.8)
    cyl(O, e + Z * (zb - 0.08), e + Z * (zb + 0.14), 0.24, 12, GRA, **k)
    cyl(O, e + Z * (zb + 0.30), e + Z * (zb + 0.98), 0.205, 12, GRA, bev=0.02, tag=T_HEAT, **k)
    r = 0.145
    slant = lambda p: V((p.x, p.y, zb + 1.30 + (p.y - e.y) * 0.75))  # noqa: E731
    base = circle(e + Z * (zb + 0.1), Z, r, 12)
    mouth = [slant(p) for p in base]
    inner = [slant(e + (p - e) * 0.80) for p in base]
    deep = [p - Z * 0.22 for p in inner]
    for a, b, m in ((base, mouth, GRA), (mouth, inner, SIL), (inner, deep, DARK)):
        av, bv = [O.bm.verts.new(p) for p in a], [O.bm.verts.new(p) for p in b]
        for i in range(12):
            f = O.bm.faces.new((av[i], av[(i + 1) % 12], bv[(i + 1) % 12], bv[i]))
            f.normal_update()
            mid = f.calc_center_median() - V((e.x, e.y, 0))
            want = V((mid.x, mid.y, 0)) if a is base else Z if a is mouth else -V((mid.x, mid.y, 0))
            if f.normal.dot(want) < 0:
                f.normal_flip()
            f[O.lm] = m
    f = O.bm.faces.new([O.bm.verts.new(p) for p in deep])
    f.normal_update()
    if f.normal.z < 0:
        f.normal_flip()
    f[O.lm] = DARK
    hinge = V((e.x, e.y + r + 0.01, zb + 1.30 + r * 0.75))
    fd = V((0, -0.62, 0.78)).normalized()
    obox(O, hinge + fd * 0.17, (X, fd, X.cross(fd)), (0.135, 0.18, 0.018), GRA, bev=0.008, **k)
    box(O, (e.x - 0.06, e.x + 0.06), (hinge.y - 0.03, hinge.y + 0.04), (hinge.z - 0.12, hinge.z + 0.03), GRA, **k)
    # right front: the air cleaner
    c = V((-0.50, -1.85, 0))
    zb = hood_z(-1.85)
    cyl(O, c + Z * (zb - 0.08), c + Z * (zb + 0.42), 0.17, 12, GRA, **k)
    cyl(O, c + Z * (zb + 0.38), c + Z * (zb + 0.66), 0.27, 12, YEL, bev=0.03, **k)
    cyl(O, c + Z * (zb + 0.63), c + Z * (zb + 0.76), 0.24, 12, GRA, r1=0.11, **k)


def label(O):
    """The lettered plates, one on each side with its own texels."""
    for s in (1, -1):
        q = [V((s * (p.x + 0.052), p.y, p.z)) for p in hood_side(-3.14, -1.30, 2.80, 3.28)]
        slab(O, q, 0.02, YEL, IN, sink=0.0, tag=T_LABEL, outline=False)


def halve(P):
    """Keeps x >= 0."""
    bmesh.ops.bisect_plane(P.bm, geom=P.bm.verts[:] + P.bm.edges[:] + P.bm.faces[:], dist=1e-5, plane_co=(0, 0, 0), plane_no=(-1, 0, 0), clear_outer=True)


def build():
    P = {k: Part(k, PIVOT if k == "Blade" else V()) for k in (
        "Body", "Frames", "Cab", "Blade", "Hydraulics", "Walk", "Details", "Lights", "Beacon", "Tracks")}
    O = {k: Part(k + "_Only") for k in ("Body", "Walk", "Details", "Glass")}
    body(P["Body"])
    frames(P["Frames"])
    cab(P["Cab"])
    blade(P["Blade"])
    hydraulics(P["Hydraulics"])
    walkways(P["Walk"], O["Walk"])
    details(P["Details"], O["Details"], P["Lights"], P["Beacon"])
    label(O["Body"])
    glass(O["Glass"])
    megadozer_belt(P["Tracks"])
    cull([[P[k] for k in ("Body", "Frames", "Cab", "Walk", "Details")] + [O["Walk"], O["Details"], O["Body"]], [P["Blade"]], [P["Hydraulics"]]])
    for k, p in P.items():
        halve(p)
    return P, O, wheels()
