# The attack helicopter's geometry: metres, +Z up, nose to -Y, +X is its left side, wheels on Z = 0, the mast's axis at
# x = y = 0. Everything symmetric is built on (or cut to) the +X side; attack_heli.py mirrors it after painting. What only
# one side has is in the *_Only parts; blades, hub arm, missile and wheels are built once and copied to their places.
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector as V

sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("megadozer", "comic")]
from kit import (Part, STUD, X, Y, Z, box, cull, cyl, hexc, lathe, loft, obox, outline, prism, select, slate, to_object,  # noqa: E402,F401
                 tris, tube)
from megadozer_model import halve  # noqa: E402

OLIVE, SHADE, GRAPHITE, OUTLINE = hexc("#4E523B"), hexc("#2F3324"), slate("#22262C"), hexc("#0D1014")
# materials and what a face is, for the painter
OLI, GRA, STE, DARK, RUB, LENS, SEAT, SCREEN = range(8)
COLORS = [OLIVE, GRAPHITE, slate("#4A4F52"), slate("#14171B"), slate("#1E2125"), hexc("#12304E"), slate("#5A6066"), hexc("#12301E")]
(T_NONE, T_BODY, T_DOG, T_EFAB, T_DOOR, T_NAC, T_INTAKE, T_EXH, T_SUPP, T_FRAME, T_BOOM, T_FIN, T_STAB, T_LOUVRE, T_TEXT, T_WING,
 T_PYLON, T_POD, T_TUBES, T_MISSILE, T_WHEEL, T_BLADE, T_TBLADE, T_LENS, T_MFD, T_SEAT, T_HUB, T_BARREL, T_SPINE, T_PANE) = range(30)

# ---------------------------------------------------------------- layout
MAST = V((0, 0, 3.60))  # the rotor turns about Z here
TAIL = V((0.60, 9.32, 3.36))  # the tail rotor turns about X here, left of the fin
GUN = V((0, -2.35, 0.70))  # the gun's joint: yaw about Z, pitch about X
TADS = V((0, -4.50, 1.42))  # the sensor head's axis: yaw about Z
R_MAIN, R_TAIL = 7.30, 1.36
# (the wheels stand on a flat facet of their 18 and 14 sides)
WHEEL, WHEEL_R, WHEEL_W = V((1.08, -1.15, 0.36 * math.cos(math.pi / 18))), 0.36, 0.28
TWHEEL, TWHEEL_R = V((0, 9.80, 0.22 * math.cos(math.pi / 14))), 0.22
NAC = V((1.14, 0, 2.38))
PYLONS = (1.62, 2.32)  # x: missile rack, rocket pod
MISSILES = [(PYLONS[0] + s * 0.19, z) for z in (1.10, 0.80) for s in (-1, 1)]
POD = V((PYLONS[1], 0.62, 1.09))
TEXTS = (4.48, 5.86), (6.25, 6.95)  # y: where the stencils are, on both sides of the boom
TAIL_T = math.radians(30)  # the scissor: the two pairs lie 30 degrees over and under the horizontal


def xc(y, z):
    """The canopy's side: one plane, both panes and their frames lie in it."""
    return 0.78 + 0.10 * (y + 1.2) - 0.33 * (z - 1.9)


def ring(half, y):
    """A section at y out of its right half, bottom to top."""
    return [V((x, y, z)) for x, z in half] + [V((-x, y, z)) for x, z in half[::-1]]


def sections(P, rows, mat, **kw):
    loft(P, [ring(h, y) for y, h in rows], mat, **kw)


def lerp_rows(rows, y):
    for (y0, a), (y1, b) in zip(rows, rows[1:]):
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0)
            return [(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for p, q in zip(a, b)]


def last(P):
    """The faces of the piece added last."""
    return [f for f in P.bm.faces if f[P.ls] == len(P.solids)]


def drop(P, test):
    """Takes away faces of the last piece that nobody sees or that make room for something."""
    P.bm.normal_update()
    bmesh.ops.delete(P.bm, geom=[f for f in last(P) if test(f)], context="FACES")


def sink(P, f, margin, depth, mat, tag):
    """A shallow well in face f."""
    P.bm.normal_update()
    ring_ = bmesh.ops.inset_individual(P.bm, faces=[f], thickness=margin, depth=0, use_even_offset=True)["faces"]
    wall = bmesh.ops.inset_individual(P.bm, faces=[f], thickness=0.012, depth=-depth, use_even_offset=True)["faces"]
    for g in ring_ + wall:
        g[P.lc] = 0
    f[P.lm], f[P.lt] = mat, tag


def biggest(P, d):
    P.bm.normal_update()
    return max((f for f in last(P) if f.normal.dot(d) > 0.86 and not f[P.lc]), key=lambda f: f.calc_area())


# ---------------------------------------------------------------- fuselage
BODY = [(-3.955, [(.30, 1.06), (.44, 1.24), (.46, 1.46), (.43, 1.74)]),
        (-3.50, [(.42, .92), (.62, 1.18), (.645, 1.46), (xc(-3.5, 1.86), 1.86)]),
        (-1.72, [(.52, .85), (.78, 1.16), (.80, 1.46), (xc(-1.72, 1.86), 1.86)]),
        (-0.55, [(.56, .84), (.86, 1.16), (.88, 1.46), (xc(-.55, 1.86), 1.86)]),
        (1.60, [(.56, .86), (.84, 1.18), (.86, 1.50), (.80, 1.92)]),
        (3.20, [(.44, 1.00), (.64, 1.30), (.66, 1.80), (.46, 2.20)])]
BOOM = [(3.20, BODY[-1][1]), (4.40, [(.34, 1.10), (.53, 1.36), (.53, 1.84), (.30, 2.16)]), (8.60, [(.18, 1.32), (.29, 1.46), (.29, 1.74), (.16, 1.92)]),
        (9.35, [(.12, 1.40), (.20, 1.50), (.20, 1.70), (.12, 1.86)]), (9.56, [(.05, 1.51), (.10, 1.56), (.10, 1.66), (.05, 1.75)])]
DOG = [(-.645, [(.905, 1.80), (.78, 2.20), (.515, 3.02), (.475, 3.07)]), (-.10, [(.93, 1.80), (.82, 2.25), (.56, 3.02), (.42, 3.13)]),
       (.62, [(.91, 1.80), (.80, 2.30), (.54, 2.98), (.38, 3.12)]), (1.80, [(.83, 1.84), (.72, 2.30), (.44, 2.76), (.28, 2.90)]),
       (2.90, [(.66, 1.92), (.52, 2.18), (.32, 2.42), (.18, 2.54)]), (3.70, [(.42, 2.02), (.36, 2.14), (.22, 2.26), (.12, 2.30)])]
EFAB = [(-3.92, [(.30, 1.58), (.42, 1.52), (.42, 1.26), (.30, 1.16)]), (-3.45, [(.52, 1.82), (.88, 1.64), (.91, 1.20), (.46, 1.03)]),
        (-2.00, [(.60, 1.83), (1.10, 1.64), (1.15, 1.16), (.56, .97)]), (.02, [(.66, 1.84), (1.17, 1.66), (1.22, 1.14), (.60, .96)]),
        (.34, [(.66, 1.80), (1.06, 1.64), (1.10, 1.20), (.60, .99)])]
# the canopy, y and z; x is xc()
A, B, C, D, E, F, F0, H, I = ((-3.50, 1.86), (-1.72, 1.86), (-2.00, 2.62), (-2.74, 2.50), (-1.808, 2.10), (-.55, 2.10), (-.55, 1.86),
                              (-.55, 3.03), (-1.60, 2.96))
FACETS = [("W", [A, D]), ("R1", [D, C]), ("R2", [C, I]), ("R3", [I, H])]  # across the middle
SIDES = [("G", [A, B, C, D]), ("P", [E, F, H, I, C]), ("L", [B, F0, F, E])]


def at3(p, s=1):
    return V((s * xc(*p), p[0], p[1]))


def canopy(P, G, GO, inks):
    """The frame (with its inside) goes to P, the panes to G (a side) and GO (across the middle), the outline's part to `inks`."""
    faces = [(k, [at3(a), at3(b), at3(b, -1), at3(a, -1)]) for k, (a, b) in FACETS]
    faces += [(k, [at3(p) for p in ps]) for k, ps in SIDES] + [(k, [at3(p, -1) for p in ps][::-1]) for k, ps in SIDES]
    mid = V((0, -1.6, 2.1))

    def nor(ps):
        n = (ps[1] - ps[0]).cross(ps[2] - ps[0]).normalized()
        return n if n.dot(sum(ps, V()) / len(ps) - mid) > 0 else -n
    key = lambda p: tuple(round(c, 4) for c in p)  # noqa: E731
    planes = {}
    for k, ps in faces:
        for p in ps:
            planes.setdefault(key(p), []).append(nor(ps))

    def moved(p, t):
        N = np.array([n[:] for n in planes[key(p)]])
        return p + V(np.linalg.lstsq(N, np.full(len(N), t), rcond=0.05)[0])

    def put(ps, mat, tag, n):
        f = P.bm.faces.new([P.bm.verts.new(p) for p in ps])
        f.normal_update()
        if f.normal.dot(n) < 0:
            f.normal_flip()
        f[P.lm], f[P.lt] = mat, tag
        return f

    def inset(ps, n, m):
        out = []
        k = len(ps)
        for i in range(k):
            a, b, c = ps[i - 1], ps[i], ps[(i + 1) % k]
            na, nb = (n.cross(v).normalized() for v in (b - a, c - b))
            if na.dot(sum(ps, V()) / k - b) < 0:
                na, nb = -na, -nb
            N = np.array([na[:], nb[:], n[:]])
            out.append(b + V(np.linalg.lstsq(N, np.array([m, m, 0]), rcond=0.02)[0]))
        return out
    for k, ps in faces:
        n, m = nor(ps), len(ps)
        inner = [moved(p, -0.06) for p in ps]
        if k == "L":
            put(ps, OLI, T_BODY, n)
            put(inner, GRA, T_FRAME, -n)
            inks.append(([moved(p, 0.032) for p in ps], n))
            continue
        wide = {"W": 0.085, "R2": 0.06}.get(k, 0.075)
        q, r = inset(ps, n, wide), inset(ps, n, wide + 0.012)
        r = [p - n * 0.05 for p in r]
        o, oi = [moved(p, 0.032) for p in ps], [p - n * 0.004 for p in inset(ps, n, wide - 0.028)]  # (runs into the frame: nothing floats)
        for i in range(m):
            j = (i + 1) % m
            put([ps[i], ps[j], q[j], q[i]], GRA, T_FRAME, n)
            c = (q[i] + q[j]) / 2 - sum(q, V()) / m
            put([q[i], q[j], r[j], r[i]], GRA, T_FRAME, n - c.normalized())
            put([inner[i], inner[j], r[j], r[i]], GRA, T_FRAME, -n)
            inks.append(([o[i], o[j], oi[j], oi[i]], n))
        Q = GO if len(k) == 2 or k == "W" else G
        if Q is GO or ps[0].x > 0:
            f = Q.bm.faces.new([Q.bm.verts.new(p - n * 0.036) for p in inset(ps, n, wide + 0.004)])  # (its rim is in the frame)
            f.normal_update()
            if f.normal.dot(n) < 0:
                f.normal_flip()
            f[Q.lm], f[Q.lt] = LENS, T_PANE


def squircle(c, hw, hh, p, y, n=16):
    out = []
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        x, z = math.cos(a), math.sin(a)
        out.append(V((c.x + hw * math.copysign(abs(x) ** (2 / p), x), y, c.z + hh * math.copysign(abs(z) ** (2 / p), z))))
    return out


def fuselage(P, G, GO, inks):
    sections(P, BODY, OLI, bev=0.03, tag=T_BODY)
    drop(P, lambda f: f.normal.z > 0.9 and -3.45 < f.calc_center_median().y < -0.6 or f.normal.y > 0.95)
    sections(P, BOOM, OLI, bev=0.025, tag=T_BOOM)
    drop(P, lambda f: f.normal.y < -0.95)
    sections(P, [(-4.62, [(.15, .99), (.19, 1.02), (.19, 1.05), (.15, 1.08)]), (-4.25, [(.30, .95), (.34, 1.0), (.34, 1.05), (.30, 1.10)]),
                 (-3.80, [(.38, .93), (.45, 1.02), (.45, 1.08), (.40, 1.12)])], OLI, bev=0.015, tag=T_BODY)  # the lip under the sensors
    cyl(P, (TADS.x, TADS.y, 1.02), (TADS.x, TADS.y, 1.135), 0.27, 12, GRA, outline=False)
    # nose deck cheeks, the side pods (EFAB) with their sunken doors
    loft(P, [[V((x, y, z)) for x, z in h] for y, h in EFAB], OLI, bev=0.035, tag=T_EFAB)
    drop(P, lambda f: f.normal.x < -0.9)
    P.bm.normal_update()
    outer = sorted((f for f in last(P) if f.normal.x > 0.9 and not f[P.lc]), key=lambda f: f.calc_center_median().y)
    for f in outer[-2:]:
        sink(P, f, 0.085, 0.014, OLI, T_DOOR)
    canopy(P, G, GO, inks)
    loft(P, [[V((xc(y, 1.86) + x, y, z)) for x, z in ((-.06, 1.80), (.016, 1.81), (.010, 1.872), (-.06, 1.872))] for y in (-3.52, -.58)], OLI, tag=T_BODY, outline=False)  # the sill
    # the transmission cowl with its grilles, mast collar, engine deck
    sections(P, DOG, OLI, bev=0.035, tag=T_DOG)
    drop(P, lambda f: f.normal.z < -0.9)
    cyl(P, (0, 0, 3.02), (0, 0, 3.21), 0.36, 12, OLI, r1=0.26, tag=T_DOG, bev=0.015)
    box(P, (.12, .36), (.72, 1.42), (2.75, 3.03), OLI, bev=0.025, inset=(X, .035, .02, DARK, T_LOUVRE), tag=T_DOG, outline=False)
    obox(P, V((.725, -.335, 2.50)), (Y, V((-.32, 0, 1)), V((1, 0, .32))), (.20, .22, .06), OLI, bev=0.02, tag=T_DOG,
         inset=(V((1, 0, .32)).normalized(), .04, .025, DARK, T_LOUVRE), outline=False)
    # nacelle: round intake with its dome, then a boxier and wider housing, then the exhaust suppressor
    lathe(P, NAC, -Y, [(0, .14), (.09, .125), (.17, .06), (.20, -.04), (.20, -.15), (.335, -.15), (.345, -.02), (.37, .03), (.41, .04), (.44, .0), (.455, -.10), (.455, -.17)],
          16, [OLI, OLI, OLI, OLI, DARK, DARK, OLI, OLI, OLI, OLI, OLI], [T_INTAKE] * 11)
    loft(P, [squircle(NAC, *a) for a in ((.455, .455, 2, .17), (.48, .47, 2.2, .60), (.50, .46, 3.2, 1.15), (.49, .44, 4, 2.45), (.36, .32, 4, 2.95))],
         OLI, tag=T_NAC)
    drop(P, lambda f: f.normal.y < -0.95)
    b = bmesh.new()  # (feeds the outline only: the lip)
    vs = [b.verts.new(p) for y in (-.04, .20) for p in squircle(NAC, .435, .435, 2, y)]
    P.shells.append(([v.co.copy() for v in vs], [list(range(16))[::-1], list(range(16, 32))] + [[i, (i + 1) % 16, 16 + (i + 1) % 16, 16 + i] for i in range(16)]))
    b.free()
    out, along = V((math.cos(.30), math.sin(.30), 0)), V((-math.sin(.30), math.cos(.30), 0))
    c = V((1.50, 2.10, 2.37))
    loft(P, [[c + along * a * hw + Z * b_ * hh + out * t for a, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for t, hw, hh in ((-.25, .62, .40), (.22, .66, .41), (.34, .62, .37))],
         OLI, bev=0.03, tag=T_SUPP)
    f = biggest(P, out)
    sink(P, f, 0.075, 0.13, DARK, T_EXH)
    for k in range(4):
        z = c.z - .22 + .145 * k
        obox(P, V((*(c + out * .30).xy, z)), (along, out + Z * -.35, Z + out * .35), (.50, .075, .014), GRA, outline=False)
    # fillet between the nacelle and the cowl, over and under the engine
    prism(P, [(.30, 2.20), (.62, 2.66), (2.10, 2.58), (2.55, 2.20), (2.2, 1.98), (.45, 1.98)], "x", .55, 1.0, OLI, tag=T_DOG, outline=False)
    # tail: drive shaft cover, ribs, fin with its gearbox, stabilator
    sections(P, [(3.45, [(.12, 2.18), (.12, 2.33), (.06, 2.38)]), (8.25, [(.07, 1.88), (.07, 2.03), (.03, 2.07)])], OLI, bev=0.012, tag=T_SPINE)
    for y in (4.35, 5.95, 7.55):
        sections(P, [(y + t, [(x + k, z + (k if i > 1 else -k)) for i, (x, z) in enumerate(lerp_rows(BOOM, y + t))])
                     for t, k in ((0, -.004), (.012, .018), (.063, .018), (.075, -.004))], OLI, tag=T_NONE, outline=False)

    def fin(z):
        t = (z - 1.70) / (4.10 - 1.70)
        y0, y1, w = 8.02 + 1.20 * t, 9.28 + .72 * t, 1 - .22 * t
        ch = y1 - y0
        half = [(.05 * w, y0), (.135 * w, y0 + .13), (.125 * w, y0 + .50 * ch), (.03, y1)]
        return [V((x, y, z)) for x, y in half] + [V((-x, y, z)) for x, y in half[::-1]]
    loft(P, [fin(1.70), fin(3.02), fin(3.66), fin(4.10)], OLI, bev=0.018, tag=T_FIN)
    loft(P, [[V((x, p.y + dy, p.z)) for p, dy in ((V((0, 8.40, 1.74)), 0), (V((0, 8.40, 1.82)), 0), (V((0, 8.52, 1.87)), 0), (V((0, 8.85, 1.865)), 0),
                                                   (V((0, 9.46, 1.80)), 0), (V((0, 9.46, 1.77)), 0), (V((0, 8.85, 1.70)), 0), (V((0, 8.52, 1.70)), 0))]
             for x in (-1.70, 1.70)], OLI, bev=0.016, tag=T_STAB)
    box(P, (-.22, .22), (8.46, 9.30), (1.62, 1.95), OLI, bev=0.03, tag=T_BOOM, outline=False)
    # belly: the gun's mount, a long aft fairing, the wing roots
    cyl(P, (0, GUN.y, .79), (0, GUN.y, .94), .34, 12, OLI, bev=0.02)
    sections(P, [(.75, [(.20, .80), (.38, .90)]), (1.0, [(.26, .74), (.42, .92)]), (2.3, [(.22, .84), (.36, 1.0)]), (2.7, [(.14, .98), (.26, 1.06)])],
             OLI, bev=0.02, tag=T_BODY)
    box(P, (.70, .98), (-.02, 1.22), (1.58, 1.92), OLI, bev=0.03, tag=T_DOG, outline=False)


def fuselage_only(P):
    """Left side only: the tail gearbox's fairing and its shaft. Both sides: the stencils."""
    cyl(P, (-.21, TAIL.y, TAIL.z), (.31, TAIL.y, TAIL.z), .33, 12, OLI, r1=.25, bev=0.03, tag=T_FIN)
    cyl(P, (.28, TAIL.y, TAIL.z), (.45, TAIL.y, TAIL.z), .075, 8, STE, outline=False)
    box(P, (-.17, .17), (TAIL.y - .24, TAIL.y + .28), (TAIL.z + .10, TAIL.z + .50), OLI, bev=0.025, tag=T_FIN, outline=False)
    for s in (1, -1):  # they are painted in their own texels, so nothing reads mirrored
        x = lambda y: s * (.53 - .24 * (y - 4.40) / 4.20 + .004)  # noqa: E731, B023
        for y0, y1 in TEXTS:
            P.face([(x(y), y, z) for y, z in ((y0, 1.49), (y1, 1.49), (y1, 1.72), (y0, 1.72))], OLI, T_TEXT, out=V((0, 6, 1.6)))


# ---------------------------------------------------------------- cockpit: a tub with two seats, a bulkhead, consoles
def cockpit(P):
    def put(ps, mat, tag, n):
        f = P.bm.faces.new([P.bm.verts.new(V(p)) for p in ps])
        f.normal_update()
        if f.normal.dot(V(n)) < 0:
            f.normal_flip()
        f[P.lm], f[P.lt] = mat, tag
    w = lambda y, z: xc(y, 1.86) - 0.062 - max(0, 1.86 - z) * 0.22  # noqa: E731
    fl, rl = 1.22, 1.52  # floors
    put([(-w(-3.47, fl), -3.47, fl), (w(-3.47, fl), -3.47, fl), (w(-1.95, fl), -1.95, fl), (-w(-1.95, fl), -1.95, fl)], DARK, T_NONE, Z)
    put([(-w(-1.95, rl), -1.95, rl), (w(-1.95, rl), -1.95, rl), (w(-.60, rl), -.60, rl), (-w(-.60, rl), -.60, rl)], DARK, T_NONE, Z)
    put([(-w(-3.47, fl), -3.47, fl), (w(-3.47, fl), -3.47, fl), (w(-3.47, 1.86), -3.47, 1.86), (-w(-3.47, 1.86), -3.47, 1.86)], GRA, T_NONE, Y)
    put([(w(-3.47, fl), -3.47, fl), (w(-1.95, fl), -1.95, fl), (w(-1.95, 1.86), -1.95, 1.86), (w(-3.47, 1.86), -3.47, 1.86)], GRA, T_NONE, -X)
    put([(w(-1.95, rl), -1.95, rl), (w(-.60, rl), -.60, rl), (w(-.60, 1.86), -.60, 1.86), (w(-1.95, 1.86), -1.95, 1.86)], GRA, T_NONE, -X)
    put([(w(-1.95, fl), -1.95, fl), (w(-1.95, rl), -1.95, rl), (-w(-1.95, rl), -1.95, rl), (-w(-1.95, fl), -1.95, fl)], GRA, T_NONE, -Y)
    x = lambda z: xc(-.60, z) - .062  # noqa: E731
    put([(-x(1.52), -.655, 1.52), (x(1.52), -.655, 1.52), (x(2.98), -.655, 2.98), (-x(2.98), -.655, 2.98)], GRA, T_NONE, -Y)  # behind the pilot
    # armoured bulkhead between the two, leaning back like the frame
    loft(P, [[V((sx * (xc(y, z) - .10), y + dy, z)) for sx, dy in ((-1, -.035), (1, -.035), (1, .035), (-1, .035))] for y, z in ((-1.88, 1.40), (-1.80, 2.20))], GRA)
    for y, z, pit in ((-2.42, 1.42, 0), (-1.12, 1.74, 0)):  # armoured seats: pan, back, head rest, side plates
        box(P, (-.25, .25), (y - .26, y + .26), (z - .18, z), SEAT, bev=0.025, tag=T_SEAT)
        loft(P, [[V((sx * hw, y + yy, zz)) for sx, yy in ((-1, a), (1, a), (1, a + .10), (-1, a + .10))] for hw, a, zz in ((.25, .20, z - .12), (.24, .30, z + .62), (.15, .33, z + .84))],
             SEAT, bev=0.02, tag=T_SEAT)
        box(P, (.25, .31), (y - .20, y + .30), (z - .10, z + .34), GRA)
        tube(P, [(0, y - .42, z - .24), (0, y - .40, z + .10), (0, y - .36, z + .22)], .026, GRA, n=6, caps=(False, True))  # the stick
        prism(P, [(y - .48, z - .10), (y + .10, z - .10), (y + .10, z + .06), (y - .48, z + .10)], "x", .33, w(y - .4, z) - .01, GRA, tag=T_NONE)  # side console
    for y, z, hw, up in ((-3.06, 1.56, .40, fl), (-1.70, 1.92, .46, rl)):  # panels on their stands: two green screens each
        box(P, (-.15, .15), (y - .08, y + .03), (up, z + .10), GRA)
        n = V((0, 1, .28)).normalized()
        obox(P, V((0, y, z + .10)), (X, V((0, -.28, 1)), n), (hw, .20, .05), GRA, bev=0.015)
        for sx in (-1, 1):
            c = V((sx * .19, y - .0084, z + .13)) + n * .054
            u, v = X * .12, V((0, -.28, 1)).normalized() * .10
            put([c - u - v, c + u - v, c + u + v, c - u + v], SCREEN, T_MFD, n)
        prism(P, [(y - .22, z + .255), (y + .12, z + .305), (y + .08, z + .335), (y - .24, z + .295)], "x", -hw + .02, hw - .02, GRA)  # its hood


# ---------------------------------------------------------------- wings, weapons
def airfoil(x, y0, ch, z, th):
    return [V((x, y0 + ch * u, z + th * t)) for u, t in ((0, -.22), (0, .22), (.10, .5), (.55, .5), (1, .14), (1, -.14), (.55, -.5), (.10, -.5))]


def wing_z(x):
    return 1.76 - (x - .70) * .115


def wings(P):
    loft(P, [airfoil(.70, -.16, 1.46, wing_z(.70), .24), airfoil(2.54, .26, .99, wing_z(2.54), .17), airfoil(2.60, .33, .86, wing_z(2.6), .11)], OLI, bev=0.018, tag=T_WING)
    drop(P, lambda f: f.normal.x < -0.95)
    for x, z1, y0, y1 in ((PYLONS[0], 1.30, .10, 1.16), (PYLONS[1], POD.z + .20, .22, 1.16)):
        z0 = wing_z(x)
        prism(P, [(y0, z0), (y1, z0), (y1 + .02, z1 + .05), (y1 - .14, z1 - .03), (y0 + .20, z1 - .03), (y0 + .02, z1 + .08)], "x", x - .085, x + .085, OLI, bev=0.022, tag=T_PYLON, outline=False)


def weapons(P):
    # rocket pod
    lathe(P, POD, -Y, [(0, .865), (.178, .865), (.188, .90), (.205, .88), (.21, .84), (.21, .40), (.224, .385), (.224, .315), (.21, .30), (.21, -.30), (.224, -.315), (.224, -.385),
                       (.21, -.40), (.21, -.82), (.17, -.90), (0, -.90)], 16, [GRA] * 15, [T_TUBES] + [T_POD] * 14)
    # rack: spine, two cross plates, four rails
    x = PYLONS[0]
    box(P, (x - .045, x + .045), (.18, 1.12), (.82, 1.30), GRA, bev=0.015)
    box(P, (x - .27, x + .27), (.22, 1.08), (1.235, 1.285), GRA, bev=0.012)
    for mx, z in MISSILES:
        box(P, (mx - .045, mx + .045), (.02, 1.36), (z + .088, z + .145), GRA, bev=0.012)
    box(P, (x - .22, x + .22), (.40, .52), (.92, .955), GRA)
    box(P, (x - .22, x + .22), (.82, .94), (.92, .955), GRA)


def missile():
    """Along Y, nose to -Y, its middle at the origin."""
    P = Part("w_missile")
    lathe(P, V(), -Y, [(0, .84), (.045, .825), (.075, .78), (.09, .70), (.09, -.78), (.07, -.81), (0, -.81)], 10, [LENS, LENS, GRA, GRA, GRA, DARK],
          [T_LENS, T_LENS, T_MISSILE, T_MISSILE, T_MISSILE, T_NONE])
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        d, s = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a)))
        for y0, y1, r, back in ((-.40, -.24, .15, .06), (.42, .72, .168, .14)):
            q = [(y0, .08), (y1, .08), (y1, r), (y0 + back, r)]
            loft(P, [[d * rr + Y * y + s * t for y, rr in q] for t in (-.009, .009)], GRA, tag=T_MISSILE)
            drop(P, lambda f: f.normal.dot(d) < -0.95)
    return P


# ---------------------------------------------------------------- landing gear
def wheel(r, w, n, name):
    """One wheel round X, its outer face towards +X, at the origin."""
    P = Part(name)
    h = w / 2
    lathe(P, V(), X, [(0, h + .01), (r * .16, h + .01), (r * .20, h - .02), (r * .30, h - .05), (r * .52, h - .03), (r * .58, h - .005), (r * .80, h), (r * .95, h - .035),
                      (r, h - .075), (r, -h + .075), (r * .95, -h + .035), (r * .80, -h), (r * .58, -h + .005), (r * .50, -h + .04), (0, -h + .03)], n,
          [STE, STE, GRA, OLI, GRA, RUB, RUB, RUB, RUB, RUB, RUB, RUB, GRA, GRA], [T_WHEEL] * 14)
    return P


def gear(P):
    ax = WHEEL.x - WHEEL_W / 2
    tube(P, [(.78, -.42, 1.14), (.90, -1.02, .46), (.90, -1.14, .38)], .082, OLI, n=8, r1=.066)  # the leg, forward and down
    box(P, (.64, .92), (-.62, -.26), (.84, 1.06), OLI, bev=0.025, tag=T_BODY)
    cyl(P, (.80, WHEEL.y, WHEEL.z), (ax + .05, WHEEL.y, WHEEL.z), .085, 8, GRA, bev=0.012)
    tube(P, [(.76, -1.70, 1.02), (.84, -1.36, .70)], .062, OLI, n=8, caps=(False, True))  # shock strut: body and rod
    tube(P, [(.84, -1.36, .70), (.895, -1.11, .46)], .038, STE, n=6)
    box(P, (.66, .86), (-1.80, -1.56), (.86, 1.02), OLI, bev=0.02)
    tube(P, [(.58, -.60, .92), (.86, -1.02, .50)], .034, GRA, n=6)  # side brace
    # tail wheel: a leg bent back, a swivelling fork
    tube(P, [(0, 9.26, 1.46), (0, 9.42, 1.02), (0, 9.60, .72), (0, 9.62, .56)], .075, OLI, n=8, r1=.06)
    tube(P, [(0, 9.40, 1.46), (0, 9.60, .80)], .032, STE, n=6)
    cyl(P, (0, 9.62, .50), (0, 9.62, .64), .085, 8, GRA, bev=0.012)
    box(P, (-.14, .14), (9.56, 9.72), (.46, .52), GRA, bev=0.015)
    prism(P, [(9.57, .505), (9.69, .505), (9.86, .25), (9.84, .16), (9.74, .16)], "x", .105, .145, OLI, bev=0.01)
    cyl(P, (-.15, TWHEEL.y, TWHEEL.z), (.165, TWHEEL.y, TWHEEL.z), .035, 6, STE)


# ---------------------------------------------------------------- rotors (local to their hubs)
def main_hub():
    P = Part("Hub", MAST)
    lathe(P, MAST, Z, [(0, .50), (.25, .50), (.27, .47), (.24, .40), (.15, .35), (.15, .17), (.36, .13), (.38, .06), (.22, .04), (.22, -.05), (.38, -.07), (.36, -.14), (.14, -.18),
                       (.14, -.33), (.33, -.34), (.36, -.38), (.33, -.43), (.16, -.44), (.16, -.60)], 12, [STE] * 6 + [GRA] * 12, [T_HUB] * 18)
    return P


def main_arm():
    """One arm of the head, along +Y."""
    P = Part("Arm", MAST)
    o = MAST
    sec = lambda y, hw, z0, z1: [o + V((x, y, z)) for x, z in ((-hw, z0), (hw, z0), (hw, z1), (-hw, z1))]  # noqa: E731
    loft(P, [sec(.12, .20, -.12, .11), sec(.60, .13, -.10, .09)], GRA, bev=0.02, tag=T_HUB)
    cyl(P, o + V((0, .66, -.17)), o + V((0, .66, .16)), .135, 8, STE, bev=0.02, tag=T_HUB)
    loft(P, [sec(.70, .13, -.11, .10), sec(1.02, .17, -.10, .08), sec(1.48, .20, -.065, .035)], GRA, bev=0.02, tag=T_HUB)
    for sx in (-1, 1):
        cyl(P, o + V((sx * .21, .30, .0)), o + V((sx * .205, .58, .0)), .06, 8, STE, outline=False, bev=0.012, tag=T_HUB)
        cyl(P, o + V((sx * .205, .56, .0)), o + V((sx * .17, .92, -.01)), .035, 6, GRA)
    box(P, (-.30, -.15), (.80, .92), (o.z - .07, o.z + .01), GRA, bev=0.012)
    tube(P, [o + V((-.25, .22, -.38)), o + V((-.25, .86, -.04))], .028, STE, n=6)
    return P


def droop(y):
    """1 degree at the root to 2 at the tip."""
    t = y - .7
    return -(math.radians(1) * t + math.radians(1) / 2 / (R_MAIN - .7) * t * t)


def main_blade():
    """Along +Y, leading edge to -X (the rotor turns anticlockwise seen from above)."""
    P = Part("Blade", MAST)
    prof = [(-.26, .0), (-.19, .030), (-.04, .035), (.26, .008), (.26, -.008), (-.04, -.035), (-.19, -.030)]
    rows = [(1.22, .70, 0), (1.80, 1.0, 0), (4.30, 1.0, 0), (6.85, 1.0, 0), (R_MAIN - .0046, .55, .115)]
    loft(P, [[MAST + V((x * k + dx, y, droop(y) + z * (1 if k > .9 else .8))) for x, z in prof] for y, k, dx in rows], GRA, tag=T_BLADE)
    return P


def tail_hub():
    P = Part("THub", TAIL)
    lathe(P, TAIL, X, [(0, .25), (.055, .25), (.085, .21), (.085, .12), (.15, .10), (.15, -.10), (.085, -.12), (.085, -.20), (.12, -.21), (.12, -.26), (0, -.26)], 10,
          [STE, STE, STE, GRA, STE, GRA, GRA, GRA, GRA, GRA], [T_HUB] * 10)
    return P


def tail_blade():
    """Along +Y, leading edge up."""
    P = Part("TBlade", TAIL)
    o = TAIL
    loft(P, [[o + V((x, y, z)) for x, z in ((-.035, -h), (.035, -h), (.035, h), (-.035, h))] for y, h in ((.06, .075), (.30, .06))], STE, bev=0.01, tag=T_HUB)
    prof = [(0, .13), (.027, .07), (.027, -.02), (.007, -.13), (-.007, -.13), (-.027, -.02), (-.027, .07)]
    rows = [(.22, .55), (.38, 1.0), (1.24, 1.0), (R_TAIL, .80)]
    loft(P, [[o + V((x, y, z * k)) for x, z in prof] for y, k in rows], GRA, tag=T_TBLADE)
    return P


# ---------------------------------------------------------------- the gun under the chin, the sensor head
def gun(P, O):
    y, z = GUN.y, GUN.z
    cyl(P, (0, y, .60), (0, y, .83), .25, 10, OLI, bev=0.02)
    box(P, (.15, .25), (y - .20, y + .22), (.38, .66), OLI, bev=0.02)
    cyl(P, (.14, y, .50), (.285, y, .50), .075, 8, STE, bev=0.012)
    prism(P, [(y - .34, .42), (y - .34, .58), (y + .10, .61), (y + .40, .56), (y + .50, .50), (y + .50, .42), (y + .28, .38)], "x", -.13, .13, GRA, bev=0.018)
    box(P, (.12, .25), (y + .20, y + .46), (.40, .58), GRA, bev=0.018)  # feeders, one on each side
    box(P, (.13, .19), (y - .30, y - .20), (.44, .56), STE, bev=0.01)
    tube(P, [(.075, y - .30, .55), (.075, y - .74, .55)], .034, STE, n=6, caps=(False, True))
    cyl(P, (0, y - .30, .50), (0, y - .52, .50), .098, 8, GRA, r1=.075)
    lathe(P, V((0, y - .34, .50)), -Y, [(0, 1.40), (.034, 1.40), (.034, 1.46), (.062, 1.46), (.080, 1.42), (.080, 1.16), (.055, 1.10), (.055, .48), (.068, .46), (.068, .34), (.055, .32), (.058, .05)], 8,
          [DARK, DARK, GRA, GRA, GRA, GRA, GRA, STE, STE, STE, GRA], [T_NONE, T_NONE] + [T_BARREL] * 9)
    tube(O, [(.22, y + .38, .49), (.34, y + .34, .50), (.36, y + .18, .55), (.24, y + .06, .60)], .062, GRA, n=6, caps=(True, True))  # ammunition chute


def tads(P):
    ox, oy, oz = TADS
    right = [(-.035, -.46), (-.40, -.46), (-.50, -.34), (-.50, .06), (-.40, .30), (-.22, .42), (-.035, .44)]
    left = [(.05, -.46), (.38, -.46), (.47, -.38), (.47, .06), (.38, .28), (.22, .40), (.05, .42)]
    for poly, z0, z1 in ((right, -.30, .30), (left, -.25, .27)):
        m = V((sum(p[0] for p in poly) / 7, sum(p[1] for p in poly) / 7))
        loft(P, [[V((ox + m.x + (x - m.x) * k, oy + m.y + (y_ - m.y) * k, oz + z)) for x, y_ in poly] for z, k in ((z0, .84), (z0 + .07, 1), (z1 - .07, 1), (z1, .84))], OLI, bev=0.02, tag=T_BODY)
    box(P, (-.06, .07), (oy - .38, oy + .34), (oz - .22, oz + .24), DARK)
    cyl(P, (0, oy, 1.10), (0, oy, 1.20), .22, 12, GRA)
    # one big round lens on the right, two upright panes on the left
    lathe(P, V((-.225, oy - .46, oz)), -Y, [(0, .012), (.10, .004), (.150, -.004), (.160, .038), (.19, .04), (.205, .02), (.21, .0), (.21, -.07)], 14, [LENS, LENS, DARK] + [GRA] * 4, [T_LENS, T_LENS] + [T_NONE] * 5)
    for x in (.138, .298):
        box(P, (x - .072, x + .072), (oy - .50, oy - .44), (oz - .165, oz + .185), GRA, bev=0.012, inset=(-Y, .02, .018, LENS, T_LENS))
    # the sides' caps
    cyl(P, (-.49, oy - .12, oz), (-.512, oy - .12, oz), .17, 10, OLI, bev=0.012)
    cyl(P, (.46, oy - .12, oz), (.50, oy - .12, oz), .15, 10, OLI, bev=0.012)
    # the night sight on top
    cyl(P, (-.03, oy + .02, oz + .22), (-.03, oy + .02, oz + .37), .15, 10, GRA)
    lathe(P, V((-.03, oy + .02, oz)), Z, [(0, .64), (.12, .625), (.19, .57), (.215, .50), (.215, .42), (.17, .36), (0, .36)], 12, [OLI] * 6, [T_BODY] * 6)
    box(P, (-.15, .09), (oy - .27, oy - .05), (oz + .385, oz + .585), OLI, bev=0.022, inset=(-Y, .028, .02, LENS, T_LENS))


# ---------------------------------------------------------------- details and lights
def details(P, O, L):
    prism(P, [(-.74, 3.03), (-.645, 3.31), (-.585, 3.325), (-.55, 3.25), (-.47, 3.06)], "x", -.038, .038, GRA, bev=0.01)  # wire cutters
    prism(P, [(-4.50, 1.0), (-4.38, .68), (-4.30, .62), (-4.22, .66), (-4.12, .98)], "x", -.03, .03, GRA, bev=0.01)
    # air data probes on the nacelles
    tube(P, [(NAC.x, 2.42, 2.76), (NAC.x, 2.44, 3.02), (NAC.x + .06, 2.56, 3.13), (NAC.x + .20, 2.92, 3.17)], .034, GRA, n=6)
    cyl(P, (NAC.x + .20, 2.92, 3.06), (NAC.x + .20, 2.92, 3.28), .045, 6, GRA, bev=0.01)
    cyl(P, (NAC.x, 2.42, 2.78), (NAC.x, 2.42, 2.86), .07, 8, GRA)
    # crew grips and steps
    for a, b, d in ((V((.99, -1.60, 1.70)), V((.99, -1.16, 1.70)), V((.02, 0, .10))), (V((xc(-1.25, 1.95), -1.50, 1.95)), V((xc(-1.25, 1.95) + .01, -1.06, 1.95)), V((.075, 0, .0))),
                    (V((.70, -.46, 2.74)), V((.70, -.20, 2.76)), V((.06, 0, .05))), (V((.44, 1.05, 2.98)), V((.44, 1.40, 2.92)), V((.06, 0, .05))),
                    (V((.49, 4.90, 1.86)), V((.45, 5.20, 1.85)), V((.06, 0, .03))), (V((.40, 6.30, 1.84)), V((.37, 6.60, 1.83)), V((.06, 0, .03)))):
        tube(P, [a - d * .4, a + d, b + d, b - d * .4], .020, GRA, n=4)
    box(P, (1.08, 1.28), (-1.55, -1.25), (1.135, 1.175), GRA, bev=0.01)
    # whip antenna, blade antennas, chaff box
    cyl(P, (0, 9.62, 4.02), (0, 9.62, 4.18), .045, 6, GRA)
    cyl(P, (0, 9.62, 4.15), (0, 9.80, 5.45), .024, 6, GRA, r1=.012)
    prism(P, [(5.45, 1.16), (5.95, 1.19), (5.98, .86), (5.80, .84)], "x", -.022, .022, OLI, bev=0.008)
    prism(P, [(2.95, 2.50), (3.30, 2.40), (3.28, 2.72), (3.14, 2.76)], "x", -.022, .022, GRA, bev=0.008)
    box(O, (.28, .40), (7.83, 8.17), (1.47, 1.71), GRA, bev=0.015)  # (left) and the right side's sensor window
    cyl(O, (-.70, 2.55, 2.02), (-.80, 2.55, 2.03), .10, 8, GRA, bev=0.012)
    # lights
    lamp = lambda Q, c, d, r: lathe(Q, V(c), d, [(0, r * .95), (r * .62, r * .72), (r, 0)], 8, OLI)  # noqa: E731
    for s, k in ((1, "red"), (-1, "green")):
        lamp(L[k], (s * 2.50, .42, wing_z(2.5) + .070), Z, .055)
    lathe(L["white"], V((0, 9.595, 2.72)), Y, [(0, .08), (.053, .061), (.085, 0), (0, -.015)], 8, OLI)
    lamp(L["red"], (0, 1.62, 2.925), Z, .08)
    lamp(L["red"], (0, .55, .845), -Z, .08)


def build():
    P = {k: Part(k, p) for k, p in (("Fuselage", V()), ("Glass", V()), ("Cockpit", V()), ("Wings", V()), ("Weapons", V()), ("Gear", V()), ("Gun", GUN), ("Details", V()))}
    O = {k: Part(k + "_Only", p) for k, p in (("Fuselage", V()), ("Glass", V()), ("Gun", GUN), ("TADS", TADS), ("Details", V()))}
    L = {k: Part("L_" + k) for k in ("red", "green", "white")}
    inks = []
    fuselage(P["Fuselage"], P["Glass"], O["Glass"], inks)
    fuselage_only(O["Fuselage"])
    cockpit(P["Cockpit"])
    wings(P["Wings"])
    weapons(P["Weapons"])
    gear(P["Gear"])
    gun(P["Gun"], O["Gun"])
    tads(O["TADS"])
    details(P["Details"], O["Details"], L)
    U = {"Hub": main_hub(), "Arm": main_arm(), "Blade": main_blade(), "THub": tail_hub(), "TBlade": tail_blade(), "w_missile": missile(),
         "w_wheel": wheel(WHEEL_R, WHEEL_W, 18, "w_wheel"), "w_tail": wheel(TWHEEL_R, .18, 14, "w_tail")}
    static = [P[k] for k in ("Fuselage", "Wings", "Weapons", "Gear", "Details")] + [O["Fuselage"], O["Details"]]
    cull([static, [P["Cockpit"]], [P["Gun"], O["Gun"]], [O["TADS"]], [U["Hub"], U["Arm"]], [U["TBlade"]]])
    for p in P.values():
        halve(p)
    return P, O, L, U, inks
