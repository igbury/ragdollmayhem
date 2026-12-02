# The stealth jet's geometry: metres, +Z up, nose to -Y, +X is its left side, in flight (no gear), the origin in the middle
# of the fuselage. The half x >= 0 is built here; stealth_jet.py mirrors it (the top's texels are of their own on each side).
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector as V

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "comic"))
from kit import (Part, STUD, X, Y, Z, box, cull, cyl, hexc, lathe, loft, obox, outline, prism, select, slate, to_object,  # noqa: E402,F401
                 tris, tube)
from k2pl_model import slab  # noqa: E402
from kit import mix  # noqa: E402

warm = lambda s: mix(hexc(s), slate(s), 0.30)  # noqa: E731  (blue greys go navy under the game's sky: part of the way warm)
MID, DARK_G, PALE, ANTH, OUTLINE = warm("#6E7782"), warm("#434A54"), warm("#B4BDC7"), warm("#20242B"), hexc("#0D1014")
# materials of the airframe, then of the details
CAMO, LIGHT, DARK, STRIPE = range(4)
AIR_COLORS = [MID, PALE, ANTH * 0.75, PALE]
METAL, STEEL, BLACK, SEAT, SCREEN, SAPPHIRE, GLASS, FRAME = range(8)
KIT_COLORS = [warm("#34393F"), warm("#7C848C"), ANTH * 0.8, warm("#4C5158"), hexc("#0E2238"), hexc("#2A2C6E"), hexc("#4B86A8"), warm("#2B3037")]
(T_NONE, T_NOSE, T_BODY, T_WING, T_BOOM, T_VENT, T_STUB, T_NAC, T_DUCT, T_BUMP, T_LIP, T_CAN, T_FIN, T_POD, T_LOUVRE) = range(15)
(K_PETAL, K_RING, K_IN, K_CONE, K_TUB, K_SEAT, K_MFD, K_PANEL, K_HANDLE, K_EOTS, K_PROBE, K_FRAME, K_GLASS, K_HUD) = range(20, 34)
HARD = {T_NOSE, T_BODY, T_WING, T_BOOM, T_VENT, T_STUB, T_CAN, T_FIN, T_LIP, T_DUCT, T_POD, K_EOTS, K_PETAL}  # facets: sharp from 18 degrees

# ---------------------------------------------------------------- layout
LENGTH, SPAN, CAN_SPAN, HEIGHT = 20.4, 13.0, 5.6, 4.4
TOP = 2.68  # fin tips; the ventral fins' tips are HEIGHT lower
CANT, SPLAY = math.radians(27), math.radians(36)
CAN = V((1.40, -2.20, 0.36))  # the canard's pin: it turns about X
RUD = V((2.03, 8.35, 0.43))  # the fin's axis at its base ...
AXIS = V((math.sin(CANT), 0, math.cos(CANT)))  # ... canted outwards
ACROSS = V((math.cos(CANT), 0, -math.sin(CANT)))  # the fin's outer side
HINGE = V((0, -3.80, 1.0))  # the canopy turns about X here, nose up = a negative angle
ENG = V((0.67, 8.45, 0.03))  # the (left) nozzle's base; it runs along +Y
LEDGE = 1.36  # the shoulder's half width between the inlet and the strake
DIHEDRAL = math.tan(math.radians(14))


def curve(rows):
    """Columns through the knots (first column: where), by cubic Hermite pieces."""
    a = np.array(rows, float)
    t, v = a[:, 0], a[:, 1:]
    m = np.gradient(v, t, axis=0)

    def f(y):
        i = min(max(np.searchsorted(t, y) - 1, 0), len(t) - 2)
        h = t[i + 1] - t[i]
        s = (y - t[i]) / h
        return (v[i] * (2 * s ** 3 - 3 * s ** 2 + 1) + h * m[i] * (s ** 3 - 2 * s ** 2 + s) + v[i + 1] * (3 * s ** 2 - 2 * s ** 3) + h * m[i + 1] * (s ** 3 - s ** 2))
    return f


# the forward fuselage: bottom, belly edge, chine, upper crease, top
NOSE = curve([(-10.20, -.200, .012, -.198, .032, -.175, .022, -.158, -.150), (-9.30, -.41, .09, -.40, .30, -.13, .20, .04, .118),
              (-8.05, -.645, .19, -.63, .58, -.07, .41, .22, .378), (-7.10, -.76, .28, -.745, .76, -.01, .57, .33, .478),
              (-6.00, -.85, .38, -.835, .89, .06, .72, .42, .57), (-5.20, -.885, .44, -.87, .94, .10, .78, .46, .61),
              (-4.50, -.90, .48, -.885, .96, .14, .80, .49, .80), (-3.80, -.90, .50, -.885, .96, .17, .81, .51, 1.00),
              (-2.60, -.84, .50, -.82, .95, .20, .80, .54, 1.005), (-0.50, -.70, .45, -.70, .90, .20, .70, .57, .945),
              (2.00, -.60, .40, -.60, .70, .20, .48, .58, .825), (4.30, -.50, .30, -.50, .40, .20, .25, .45, .55)])
# the canopy's outline: the sill's half width and height, the glass's height over the middle
SILL = [(-10.2, .012, -.153), (-9.3, .09, .100), (-8.05, .17, .345), (-7.6, .155, .415), (-7.1, .03, .474), (-6.85, .205, .486), (-6.6, .345, .498), (-6.3, .465, .512), (-6.0, .545, .526),
        (-5.6, .60, .543), (-5.2, .61, .562), (-4.85, .585, .586), (-4.5, .53, .618), (-4.15, .45, .662), (-3.8, .36, .72), (-2.6, .38, .80), (-.5, .35, .79), (2.0, .25, .72), (4.3, .12, .50)]
CREST = [(-7.1, .480), (-6.98, .588), (-6.85, .665), (-6.6, .81), (-6.3, .955), (-6.0, 1.06), (-5.6, 1.155), (-5.2, 1.205), (-4.85, 1.205), (-4.5, 1.17), (-4.15, 1.10), (-3.8, 1.0)]
CANOPY = [k[0] for k in CREST]
BOW = -5.50


def sill(y):
    t = np.array(SILL)
    return float(np.interp(y, t[:, 0], t[:, 1])), float(np.interp(y, t[:, 0], t[:, 2]))


def arch(x, z0, z1, a):
    """A point of the canopy's section: 0 at the sill, 90 over the middle."""
    a, k = math.radians(a), 2 / 2.25
    return x * max(math.cos(a), 0) ** k if a < 1.57 else 0.0, z0 + (z1 - z0) * math.sin(a) ** k


def dome(y, a, off=0.0):
    """A point of the canopy's surface, `off` outwards (for the frame)."""
    x, z0 = sill(y)
    z1 = float(np.interp(y, *np.array(CREST).T))
    p, q = arch(x, z0, z1, a)
    n = V((math.cos(math.radians(a)) * (z1 - z0 + .02), 0, math.sin(math.radians(a)) * (x + .02))).normalized()
    return V((max(p + n.x * off, 0) if a < 89.9 else 0, y, q + n.z * off))


def body_half(y):
    v = BODY_AT(y)
    return [(v[k], v[k + 1]) for k in range(0, len(v), 2)]


def nose_half(y):
    zb, x1, z1, x2, z2, x3, z3, top = NOSE(y)
    x4, z4 = sill(y)
    x5, z5 = arch(x4, z4, top, 45)
    return [(0, zb), (x1, z1), (x2, z2), (x3, z3), (x4, z4), (x5, z5), (0, top)]


# the middle and the rear: bottom, belly edge, lower side, shoulder, shelf, hump (outer, inner), top
BODY = [(-2.6, (0, -.91), (.62, -.94), (1.15, -.64), (LEDGE, .34), (.95, .40), (.55, .48), (.30, .50), (0, .50)),
        (-0.95, (0, -.95), (.72, -.955), (1.17, -.63), (LEDGE + .01, .335), (.98, .455), (.62, .58), (.32, .64), (0, .64)),
        (1.60, (0, -.93), (.80, -.935), (1.24, -.58), (1.95, .29), (1.22, .50), (.86, .68), (.45, .76), (0, .74)),
        (4.50, (0, -.80), (.90, -.82), (1.28, -.48), (2.00, .24), (1.32, .52), (1.00, .74), (.52, .80), (0, .64)),
        (7.00, (0, -.42), (.66, -.50), (1.20, -.32), (1.75, .13), (1.32, .33), (.95, .46), (.50, .47), (0, .40)),
        (8.45, (0, -.14), (.60, -.20), (1.10, -.16), (1.40, .04), (1.10, .18), (.80, .22), (.40, .22), (0, .18))]
BODY_AT = curve([[y] + [c for p in pts for c in p] for y, *pts in BODY])
CUT = .045
BODY_YS = [-2.6, -1.8, -.95, -.3, .35, 1.0, 1.6, 2.4, 3.4, 4.5, 5.3, 6.1, 7.0, 7.8, 8.45]
# the inlet's lip, swept forwards and outwards: belly edge, lower corner, upper corner, where it meets the fuselage
LIP_BI, LIP_BO, LIP_TO, LIP_TI = V((.50, -3.66, -.90)), V((1.14, -4.38, -.64)), V((LEDGE, -4.66, .345)), V((.80, -3.70, .415))


# ---------------------------------------------------------------- helpers
def ring(half):
    """The whole section out of its x >= 0 side, bottom to top (points with x = 0 are not doubled)."""
    h = [V(p) for p in half]
    return h + [V((-p.x, p.y, p.z)) for p in h[::-1] if abs(p.x) > 1e-6]


def cut_corners(pts, idx, d):
    """The corners `idx` of a chain of points, cut: each becomes two points, d away along its sides."""
    pts, out = [V(p) for p in pts], []
    for i, p in enumerate(pts):
        if i in idx:
            out += [p + (pts[k] - p).normalized() * min(d, (pts[k] - p).length * .3) for k in (i - 1, i + 1)]
        else:
            out.append(p)
    return out


def cuts(P, n, js):
    """The strips j of the loft added last (n points round) are chamfers."""
    for k, f in enumerate(last(P)):
        if k % n in js and len(f.verts) == 4:
            f[P.lc] = 1


def last(P):
    return [f for f in P.bm.faces if f[P.ls] == len(P.solids)]


def retag(P, test, mat=None, tag=None):
    P.bm.normal_update()
    for f in last(P):
        if test(f):
            f[P.lm] = f[P.lm] if mat is None else mat
            f[P.lt] = f[P.lt] if tag is None else tag


def drop(P, test):
    P.bm.normal_update()
    bmesh.ops.delete(P.bm, geom=[f for f in last(P) if test(f)], context="FACES")


def put(P, pts, mat, tag, n):
    """One face, looking towards n."""
    f = P.bm.faces.new([P.bm.verts.new(V(p)) for p in pts])
    f.normal_update()
    if f.normal.dot(V(n)) < 0:
        f.normal_flip()
    f[P.lm], f[P.lt] = mat, tag
    return f


def halve(P):
    bmesh.ops.bisect_plane(P.bm, geom=P.bm.verts[:] + P.bm.edges[:] + P.bm.faces[:], dist=1e-5, plane_co=(0, 0, 0), plane_no=(-1, 0, 0), clear_outer=True)


under = lambda f: f.normal.z < -0.04  # noqa: E731


def foil(at, y0, y1, up, t, le, te=.05, nose=.34):
    """A wing's section at the point `at` (its y is replaced): from y0 to y1, thickness t along `up`; `le`: the leading facet's width."""
    c = y1 - y0
    pts = [(0, -nose * .5), (0, nose * .5), (le / c, .5), (.55, .46), (1, .5 * te / t), (1, -.5 * te / t), (.55, -.40), (le / c, -.44)]
    return [V((at.x, y0 + c * u, at.z)) + up * (w * t) for u, w in pts]


def stripe(P):
    """The leading facets of a foil (and its blunt edge) are the light stripe; underneath is light."""
    P.bm.normal_update()
    for f in last(P):
        if under(f):
            f[P.lm] = LIGHT


# ---------------------------------------------------------------- airframe
WING_LE = ((1.95, 1.50), (6.30, 6.02), (6.50, 6.50))  # x, y in plan
WING_TE = ((1.95, 8.46), (4.30, 8.14), (6.50, 7.76))
CAN_LE = ((1.43, -3.52), (2.62, -1.58), (CAN_SPAN / 2, -1.10))
CAN_TE = ((1.43, -0.98), (CAN_SPAN / 2, -0.36))
FIN_S = (TOP - 0.4244 - 0.035 * math.sin(CANT)) / math.cos(CANT)  # the fin's length along its axis
FIN_LE, FIN_TE = ((0.03, 7.25), (2.02, 8.92), (FIN_S, 9.36)), ((0.03, 9.40), (FIN_S, 10.2035))  # along the axis, y
VEN_S = 1.82
VEN_LE, VEN_TE = ((0.0, 7.45), (VEN_S, 9.0)), ((0.0, 9.40), (VEN_S, 9.80))
line = lambda pts, x: float(np.interp(x, *np.array(pts).T))  # noqa: E731


def wing_z(x):
    return 0.245 - 0.034 * (x - 1.95)


def wing_le(x):
    (x0, y0), (x1, y1) = WING_LE[:2]
    return line(WING_LE, x) if x > x1 else y0 + (x - x0) * (y1 - y0) / (x1 - x0)


WING_SECS = ((1.10, .36, .40), (1.95, .33, .36), (4.30, .24, .34), (6.30, .13, .30), (6.50, .09, .26))  # x, thickness, leading facet


def wing_pt(x, u, up):
    """On the wing's upper (up = 1) or lower surface, behind the middle of the chord."""
    t = line([q[:2] for q in WING_SECS], x)
    y0, y1 = wing_le(x), line(WING_TE, x)
    a = .46 if up > 0 else .40
    return V((x, y0 + (y1 - y0) * u, wing_z(x) + up * t * (a + (.5 * .05 / t - a) * (u - .55) / .45)))


def fin_at(s):
    return RUD + AXIS * s


def ventral_at(s):
    return V((1.96, 0, TOP - HEIGHT - 0.008 + 0.03 * math.sin(SPLAY) + VEN_S * math.cos(SPLAY) - s * math.cos(SPLAY))) + X * s * math.sin(SPLAY)


def fuselage(P):
    ys = [-10.2, -10.0, -9.75, -9.5, -9.2, -8.85, -8.45, -8.05, -7.7, -7.4] + CANOPY + [-3.2, -2.6, -1.9, -1.2, -.4, .4, 1.3, 2.2, 3.2, 4.3]
    loft(P, [ring(cut_corners([(x, y, z) for x, z in nose_half(y)], (2,), .03)) for y in ys], CAMO, tag=T_NOSE)
    retag(P, under, LIGHT)
    cuts(P, 14, (2, 11))
    retag(P, lambda f: f[P.lc], LIGHT)  # the chine is one light line
    deck = [f for f in last(P) if f.normal.z > 0.1 and CANOPY[0] < f.calc_center_median().y < CANOPY[-1]
            and all(abs(v.co.x) <= sill(v.co.y)[0] + 1e-4 for v in f.verts)]
    bmesh.ops.delete(P.bm, geom=deck, context="FACES")
    lip = [V((0, -3.2, -.80)), LIP_BI, LIP_BO, LIP_TO, LIP_TI, V((.45, -3.5, .20)), V((.25, -3.4, .20)), V((0, -3.3, .20))]
    loft(P, [ring(cut_corners(h, (1, 2, 3), CUT)) for h in [lip] + [[(max(x, 0), y, z) for x, z in body_half(y)] for y in BODY_YS]], CAMO, tag=T_BODY)
    cuts(P, 20, (1, 3, 5, 14, 16, 18))
    retag(P, under, LIGHT)
    # diverterless inlet: the bump on the fuselage's side
    d, n = V((.426, 0, .905)), V((.905, 0, -.426))
    rows = []
    for y, a, b in ((-5.30, .03, .10), (-4.95, .22, .21), (-4.50, .37, .31), (-3.95, .42, .37), (-3.2, .36, .34)):
        zb, x1, z1, x2, z2 = NOSE(y)[:5]
        c = V(((x1 + x2) / 2, y, (z1 + z2) / 2 - .02)) - n * .11
        rows.append([c + d * (a * math.cos(t)) + n * (b * math.sin(t)) for t in (2 * math.pi * (k + .5) / 12 for k in range(12))])
    loft(P, rows, LIGHT, tag=T_BUMP)
    # engine housings, round
    rows = [[V((ENG.x + r * math.cos(t), y, z + r * math.sin(t))) for t in (2 * math.pi * (k + .5) / 16 for k in range(16))]
            for y, r, z in ((5.1, .46, .12), (6.5, .60, .05), (8.10, .635, .03), (8.52, .61, .03))]
    loft(P, rows, CAMO, tag=T_NAC)
    retag(P, under, LIGHT)
    for c, n, a, b in ((V((.30, 3.05, .775)), V((.02, .02, 1)), .17, .42), (V((.62, -.05, .655)), V((.30, .0, 1)), .10, .36), (V((.68, 7.15, .662)), V((0, .03, 1)), .15, .22)):
        u = X - n * (X.dot(n) / n.length_squared)  # louvred boxes on the back
        obox(P, c, (u, n.cross(u), n), (a, b, .05), CAMO, bev=.018, tag=T_POD, outline=False, inset=(n.normalized(), .03, .016, DARK, T_LOUVRE))
    # wings
    secs = []
    for x, t, le in WING_SECS:
        y1 = line(WING_TE, x)
        secs.append(foil(V((x, 0, wing_z(x))), wing_le(x), y1, Z, t, le))
    loft(P, secs, CAMO, tag=T_WING, bev=.012)
    stripe(P)
    for up in (1, -1):  # flaperons, two on each side: thin plates on the wing
        for x0, x1 in ((2.62, 4.20), (4.40, 6.12)):
            slab(P, [wing_pt(x, u, up) for x, u in ((x0, .80), (x1, .74), (x1, .985), (x0, .985))], .016, CAMO if up > 0 else LIGHT, V((4, 7, -9 * up)), bev=.008, tag=T_WING, outline=False)
    for x in (3.05, 4.75):  # the flaps' actuators under the wing
        z, y1 = wing_z(x), line(WING_TE, x)
        loft(P, [[V((x + a * w, y, z - h + b * h)) for a, b in ((-1, 0), (-.6, -.75), (.6, -.75), (1, 0), (.7, .6), (-.7, .6))] for y, w, h in
                 ((y1 - 2.1, .02, .05), (y1 - 1.55, .10, .14), (y1 - .55, .10, .13), (y1 + .10, .035, .035))], LIGHT, tag=T_POD)
    z = wing_z(6.34)
    loft(P, [[V((6.36 + a * w, y, z + b * h)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for y, w, h in ((6.44, .02, .035), (6.62, .09, .075), (7.02, .09, .075), (7.50, .02, .03))],
         STRIPE, tag=T_POD)  # (the wing tip's light sits in it)
    # beams beside the engines: they carry the fins
    loft(P, [[V((x, y, z)) for x, z in pts] for y, pts in (
        (5.00, ((1.20, -.10), (1.80, -.06), (2.02, .12), (1.98, .18), (1.60, .30), (1.20, .30))),
        (7.20, ((1.15, -.24), (1.98, -.27), (2.40, .06), (2.33, .15), (1.62, .505), (1.15, .44))),
        (9.20, ((1.42, -.16), (1.98, -.20), (2.30, .04), (2.24, .12), (1.66, .415), (1.42, .34))),
        (10.12, ((1.60, .05), (1.98, .01), (2.16, .06), (2.12, .10), (1.72, .215), (1.60, .17))))], CAMO, tag=T_BOOM, bev=.02)
    retag(P, under, LIGHT)
    # the fin's fixed root
    rows = []
    for y, w, top, low in ((6.35, .02, -.10, -.30), (7.05, .125, 0, -.30), (8.60, .135, 0, -.30), (9.62, .04, -.02, -.30)):
        c = V((RUD.x, y, RUD.z))
        rows.append([c + ACROSS * a + AXIS * s for a, s in ((-w * 1.7, low), (w * 1.7, low), (w, top), (-w, top))])
    loft(P, rows, CAMO, tag=T_STUB, bev=.012)
    # ventral fins
    up = V((math.cos(SPLAY), 0, math.sin(SPLAY)))
    secs = []
    for s, t in ((0.0, .16), (VEN_S - .28, .09), (VEN_S, .06)):
        y0, y1 = line(VEN_LE, s) + (.18 if s == VEN_S else 0), line(VEN_TE, s)
        secs.append(foil(ventral_at(s), y0, y1, up, t, .20, te=.04))
    loft(P, secs, LIGHT, tag=T_VENT, bev=.010)


def duct(P):
    """The inlet's inside, after the buried faces have gone: lips, dark walls, a dead end."""
    P.bm.normal_update()
    gone = [f for f in P.bm.faces if f[P.lt] == T_BODY and all(v.co.y < -3.0 for v in f.verts)]
    bmesh.ops.delete(P.bm, geom=gone, context="FACES")
    prev = V((0, -3.2, -.80))  # (the lip's corners are cut as the outer loft's are)
    corners = lambda first, pts: cut_corners([first] + [V(p) for p in pts], (1, 2, 3), CUT)[1:]  # noqa: E731
    out = corners(prev, (LIP_BI, LIP_BO, LIP_TO, LIP_TI))
    in1 = corners(V((0, -3.1, -.72)), ((.54, -3.62, -.805), (1.055, -4.28, -.545), (1.255, -4.53, .250), (.82, -3.63, .320)))
    in2 = corners(V((0, -2.35, -.62)), ((.62, -2.35, -.62), (1.00, -2.35, -.48), (1.16, -2.35, .16), (.86, -2.35, .20)))
    mid = sum(in2, V()) / len(in2)
    for i in range(len(out) - 1):
        j = i + 1
        put(P, [out[i], out[j], in1[j], in1[i]], STRIPE, T_LIP, V((0, -1, 0)) + ((in1[i] + in1[j]) / 2 - (out[i] + out[j]) / 2))
        put(P, [in1[i], in1[j], in2[j], in2[i]], DARK, T_DUCT, mid - (in2[i] + in2[j]) / 2)
    put(P, [in1[-1], in1[0], in2[0], in2[-1]], DARK, T_DUCT, X)
    put(P, in2, DARK, T_DUCT, -Y)


def canard(P):
    secs = []
    for x, t, le in ((CAN_LE[0][0], .17, .24), (CAN_LE[1][0], .10, .22), (CAN_LE[2][0], .07, .18)):
        secs.append(foil(V((x, 0, CAN.z + .03 + (x - CAN.x) * DIHEDRAL)), line(CAN_LE, x), line(CAN_TE, x), Z, t, le, te=.04))
    loft(P, secs, CAMO, tag=T_CAN, bev=.010)
    stripe(P)
    cyl(P, (1.16, CAN.y, CAN.z), (1.56, CAN.y, CAN.z), .062, 10, DARK, tag=T_NONE, outline=False)


def rudder(P):
    secs = []
    for s, t, le in ((.03, .16, .24), (.16, .155, .24), (2.02, .10, .22), (FIN_S, .07, .17)):  # (cut off in front at the base: room to turn)
        secs.append(foil(fin_at(s), line(FIN_LE, s) if s > .1 else 7.82, line(FIN_TE, s), ACROSS, t, le, te=.04))
    loft(P, secs, CAMO, tag=T_FIN, bev=.010)
    cyl(P, RUD - AXIS * .12, RUD + AXIS * .10, .055, 8, DARK, tag=T_NONE, outline=False)


# ---------------------------------------------------------------- engines: one sixteenth round Y, at the origin
N = 16
ST = math.pi / N


def polar(a, r, y):
    return V((r * math.cos(a), y, r * math.sin(a)))


def strip(P, rows, mat, tag):
    """A sector of a surface of revolution: rows of (angle, r, y); it looks outwards where they run along +Y."""
    for a, b in zip(rows, rows[1:]):
        for i in range(len(a) - 1):
            ps = [polar(*q) for q in (b[i], b[i + 1], a[i + 1], a[i])]
            ps = [p for k, p in enumerate(ps) if (p - ps[k - 1]).length > 1e-6]
            f = P.bm.faces.new([P.bm.verts.new(p) for p in ps])
            f[P.lm], f[P.lt] = mat, tag


def nozzle(P):
    """The convergent-divergent nozzle: a collar, two rows of chunky petals with chamfered sides, the toothed rim, its inside."""
    e, g = ST, ST * .74
    full = lambda r, y: [(-e, r, y), (e, r, y)]  # noqa: E731
    pet = lambda r, y, dip, dy=0.0: [(-e, r - dip, y - dy), (-g, r, y), (g, r, y), (e, r - dip, y - dy)]  # noqa: E731
    strip(P, [full(.585, .02), full(.645, .05), full(.645, .16), full(.60, .18), full(.555, .18)], STEEL, K_RING)
    strip(P, [pet(.575, .16, .02), pet(.60, .22, .035), pet(.59, .56, .035), pet(.555, .58, .0)], METAL, K_PETAL)
    strip(P, [pet(.545, .55, .0), pet(.575, .59, .035), pet(.545, .92, .035), pet(.475, 1.25, .035, .10), pet(.43, 1.265, .015, .10)], METAL, K_PETAL)
    chord = .371 * math.cos(e) / math.cos(g)
    strip(P, [pet(.43, 1.265, .015, .10), [(-e, .371, .80), (-g, chord, .80), (g, chord, .80), (e, .371, .80)]], BLACK, K_IN)
    strip(P, [full(.371, .80), full(.335, .56), full(.43, .16), full(.43, .02), full(.20, .02)], BLACK, K_IN)
    strip(P, [full(.20, .02), full(.185, .10), full(.10, .34), [(0, 0, .44), (0, 0, .44)]], STEEL, K_CONE)
    tube(P, [(.29, .20, 0), (.428, .20, 0)], .016, STEEL, n=4, caps=(False, False), tag=K_CONE)  # holds the flame holder's ring


def neon_rings(P):
    """The glow at the bottom, the flame holder's ring, a ring in the throat and one near the exit: whole, at the origin."""
    def spin(prof):
        strip_ = [[(2 * ST * k, r, y) for k in range(N + 1)] for r, y in prof]
        strip(P, strip_, 0, 0)
    spin([(.415, .055), (.215, .055)])
    spin([(.345, .20), (.31, .245), (.275, .20), (.31, .155), (.345, .20)])
    spin([(.358, .705), (.340, .705), (.330, .670), (.346, .650)])
    spin([(.400, 1.005), (.386, 1.005), (.376, .970), (.385, .940)])


# ---------------------------------------------------------------- canopy
ARCS = [11.25 * k for k in range(9)]
RIM = 18  # the rim's height on the dome, degrees


def canopy(F, G):
    """F: the frame (rim, bow, rear arch), both faces of every band; G: the glass between them."""
    def band(rows, mat=FRAME, tag=K_FRAME, close=False):
        """rows of 4-point sections (outer a, outer b, inner b, inner a): a closed strip, capped at its ends unless told not to."""
        mid = [sum(r, V()) / 4 for r in rows]
        for i in range(len(rows) - 1):
            for k in range(4):
                a, b = rows[i], rows[i + 1]
                ps = [a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]]
                put(F, ps, mat, tag, sum(ps, V()) / 4 - (mid[i] + mid[i + 1]) / 2)
    ys = CANOPY
    up, low, inn = .014, -.004, -.032
    rim = []
    for y in ys:
        a = RIM if y > CANOPY[0] + .01 else 40
        rim.append([dome(y, 0, up) + Z * low, dome(y, a, up), dome(y, a, inn), dome(y, 0, inn) + Z * low])
    rim[-1] = [p + Y * -.004 for p in rim[-1]]
    front = rim[0]
    tip = V((0, CANOPY[0] - .10, front[0].z + .004))
    rim.insert(0, [V((0, tip.y, tip.z - .012)), V((0, tip.y + .02, tip.z + .014)), V((0, tip.y + .09, tip.z + .006)), V((0, tip.y + .09, tip.z - .02))])
    band(rim)
    for yc, w, a0 in ((BOW, .085, RIM - 4), (CANOPY[-1] - .075, .070, RIM - 4)):
        rows = []
        for a in [a0] + [x for x in ARCS if x > RIM]:
            A, B = dome(yc - w, a, up + .006), dome(yc + w, a, up + .006)
            C, D = dome(yc + w, a, inn), dome(yc - w, a, inn)
            rows.append([A, B, C, D])
        band(rows)
    P = G
    grid = [[dome(y, a) for a in [RIM - 3] + [x for x in ARCS if x > RIM]] for y in ys]
    for r, q in zip(grid, grid[1:]):
        for k in range(len(r) - 1):
            ps = [r[k], r[k + 1], q[k + 1], q[k]]
            f = put(P, ps, GLASS, K_GLASS, sum(ps, V()) / 4 - V((0, -5.2, .3)))
            del f


def cockpit(P, H):
    """A tub under the canopy: floor, seat, one wide screen under its hood, consoles, side stick (right = -X), throttle."""
    floor = lambda y: (-.02 if y < -6.65 else -.46 if y < -4.40 else .50)  # noqa: E731
    ys = CANOPY
    for y0, y1 in zip(ys, ys[1:]):
        zf = floor((y0 + y1) / 2)
        a, b = (V((sill(y)[0], y, sill(y)[1] - .004)) for y in (y0, y1))
        c, d = (V((min(p.x * .86, .47), p.y, zf)) for p in (a, b))
        for s in (1, -1):
            m = lambda p: V((p.x * s, p.y, p.z))  # noqa: E731, B023
            put(P, [m(a), m(b), m(d), m(c)], FRAME, K_TUB, V((-s, 0, .2)))
        put(P, [c, d, V((-d.x, d.y, d.z)), V((-c.x, c.y, c.z))], BLACK, K_TUB, Z)
    for y, z0, z1, n in ((-6.60, -.46, .0, Y), (-4.50, -.46, .50, -Y)):
        x0, x1 = min(sill(y)[0] * .86, .47), min(sill(y)[0] * .86, .47)
        put(P, [(-x0, y, z0), (x0, y, z0), (x1, y, z1), (-x1, y, z1)], FRAME, K_TUB, n)
    x, z = sill(-3.82)
    pts = [arch(x - .005, z, .99, a) for a in (0, 45, 90)]
    put(P, [(-pts[0][0], -3.83, .48), (pts[0][0], -3.83, .48), (pts[0][0], -3.83, pts[0][1]), (pts[1][0], -3.83, pts[1][1]), (0, -3.83, .99), (-pts[1][0], -3.83, pts[1][1]), (-pts[0][0], -3.83, pts[0][1])],
        FRAME, K_TUB, -Y)
    # hood and the panoramic screen, facing the pilot and up
    loft(P, [[V((sx * w, y, z)) for sx, z in ((-1, z0), (1, z0), (.86, z1), (-.86, z1))] for y, w, z0, z1 in ((-6.78, .20, .40, .56), (-6.45, .37, .40, .66), (-5.98, .50, .50, .68))],
         BLACK, bev=.015, tag=K_PANEL)
    n, u = V((0, .94, .34)), V((0, -.34, .94))
    c = V((0, -6.06, .30))
    obox(P, c, (X, u, n), (.47, .24, .05), FRAME, bev=.014, tag=K_PANEL)
    put(P, [c + n * .054 + X * (a * .42) + u * (b * .185) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], SCREEN, K_MFD, n)
    obox(P, V((0, -6.02, -.06)), (X, u, n), (.15, .16, .05), FRAME, bev=.012, tag=K_PANEL)
    # head-up display: a post and its glass (the glass is H)
    box(P, (-.10, .10), (-6.42, -6.10), (.64, .72), FRAME, tag=K_PANEL)
    for sx in (-1, 1):
        box(P, (sx * .125 - .012, sx * .125 + .012), (-6.27, -6.20), (.66, .90), FRAME)
    put(H, [(-.113, -6.22, .70), (.113, -6.22, .70), (.113, -6.28, .91), (-.113, -6.28, .91)], GLASS, K_HUD, Y)
    # the empty ejection seat, leaning back
    box(P, (-.25, .25), (-5.48, -4.92), (-.22, -.06), SEAT, bev=.03, tag=K_SEAT)
    loft(P, [[V((sx * w, y + dy, z)) for sx, dy in ((-1, 0), (1, 0), (1, .13), (-1, .13))] for w, y, z in ((.25, -4.98, -.16), (.25, -4.72, .52), (.19, -4.66, .66))], SEAT, bev=.025, tag=K_SEAT)
    loft(P, [[V((sx * w, y + dy, z)) for sx, dy in ((-1, 0), (1, 0), (1, .21), (-1, .21))] for w, y, z in ((.205, -4.73, .62), (.18, -4.70, .80), (.12, -4.66, .90))], SEAT, bev=.025, tag=K_SEAT)
    for sx in (-1, 1):
        prism(P, [(-5.40, -.20), (-4.90, -.20), (-4.60, .58), (-4.74, .58), (-5.02, .12), (-5.40, .04)], "x", sx * .292 - .052, sx * .292 + .052, FRAME, tag=K_PANEL)
        prism(P, [(-5.86, -.20), (-4.76, -.20), (-4.76, .20), (-5.60, .20), (-5.86, .12)], "x", *sorted((sx * .335, sx * .50)), FRAME, tag=K_PANEL)
    tube(P, [(-.055, -5.46, -.14), (-.05, -5.52, .02), (.05, -5.52, .02), (.055, -5.46, -.14)], .016, SEAT, n=4, tag=K_HANDLE)
    tube(P, [(-.415, -5.50, .19), (-.415, -5.52, .28), (-.41, -5.56, .38)], .030, BLACK, n=6, caps=(False, True), tag=K_PANEL)  # the stick, right
    box(P, (.36, .47), (-5.46, -5.28), (.19, .30), BLACK, bev=.018, tag=K_PANEL)  # throttle, left


# ---------------------------------------------------------------- details, lights
def details(P, L):
    rows = []
    zb = lambda y: NOSE(y)[0]  # noqa: E731
    for k, (w, h, z) in enumerate(((.30, .56, zb(-7.3) + .12), (.275, .52, zb(-7.3) - .01), (.20, .36, zb(-7.3) - .16), (.10, .18, zb(-7.3) - .20))):
        rows.append([V((w * x, -7.32 + h * y + k * .025, z)) for x, y in ((0, -1), (.62, -.80), (1, -.30), (1, .34), (.62, .82), (0, 1), (-.62, .82), (-1, .34), (-1, -.30), (-.62, -.80))])
    loft(P, rows, SAPPHIRE, tag=K_EOTS)
    for y, z, w in ((-7.55, .12, .13), (-7.35, -.34, .12)):  # warning sensors: small facets with a pane, above and below the chine
        h = nose_half(y)[1:4]
        x = float(np.interp(z, [q[1] for q in h], [q[0] for q in h]))
        a, b = (V((q[0], 0, q[1])) for q in (h[1:3] if z > 0 else h[0:2]))
        u = (b - a).normalized()
        n = V((u.z, 0, -u.x))
        c = V((x, y, z))
        loft(P, [[c + Y * (i * w * k * 1.5) + u * (j * w * k) + n * t for i, j in ((-1, 0), (0, -1), (1, 0), (0, 1))] for k, t in ((1, -.05), (1, .012), (.62, .034))], SAPPHIRE, tag=K_EOTS, outline=False)
    for y, z in ((-8.55, .06), (-8.20, -.22)):  # pitot tubes on the nose, two on each side
        h = nose_half(y)[:4]
        x = float(np.interp(z, [q[1] for q in h], [q[0] for q in h]))
        tube(P, [(x - .06, y + .10, z), (x + .07, y + .02, z), (x + .09, y - .04, z), (x + .09, y - .34, z)], .022, STEEL, n=6, caps=(False, True), tag=K_PROBE, r1=.014)
    low = lambda y: float(min(q[1] for q in body_half(y)))  # noqa: E731
    for y, z, h, sg in ((1.05, .84, .24, 1), (-3.30, low(-3.1), .20, -1), (3.95, low(4.1), .16, -1)):  # blade antennas
        prism(P, [(y, z - sg * .06), (y + .34, z - sg * .06), (y + .36, z + sg * h), (y + .20, z + sg * h)], "x", -.020, .020, FRAME, tag=K_PROBE)
    lamp = lambda Q, c, d, r: lathe(Q, V(c), d, [(0, r * .9), (r * .62, r * .70), (r, 0)], 8, 0)  # noqa: E731
    for s, k in ((1, "Red"), (-1, "Green")):
        lamp(L[k], (s * 6.36, 6.82, wing_z(6.34) + .072), Z, .070)
    for s in (1, -1):
        lamp(L["White"], (s * 1.88, 10.11, .11), Y, .038)
    lamp(L["White"], (0, 3.55, low(3.55) + .004), -Z, .065)


def build():
    P = {k: Part(k, p) for k, p in (("Body", V()), ("Canard", V()), ("Rudder", V()), ("Cockpit", V()), ("HUD", V()), ("Frame", HINGE), ("Glass", HINGE), ("Petal", V()), ("Neon", V()), ("Details", V()))}
    L = {k: Part("L_" + k) for k in ("Red", "Green", "White")}
    fuselage(P["Body"])
    cull([[P["Body"]]])
    duct(P["Body"])
    canard(P["Canard"])
    rudder(P["Rudder"])
    cull([[P["Canard"]], [P["Rudder"]]])
    canopy(P["Frame"], P["Glass"])
    cockpit(P["Cockpit"], P["HUD"])
    cull([[P["Cockpit"]]])
    nozzle(P["Petal"])
    neon_rings(P["Neon"])
    details(P["Details"], L)
    halve(P["Body"])
    halve(P["Details"])
    return P, L
