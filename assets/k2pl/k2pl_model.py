# The K2PL tank's geometry: metres, +Z up, facing -Y, +X is its left side, tracks on Z = 0. k2pl.py paints and exports it.
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree

STUD = 0.28
SIZE, SS = 1024, 2  # atlas, supersampling
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))


def hexc(s):
    return np.array([int(s[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def slate(s):
    """A blue grey as a warm one: the game's sky light turns it back (left as it is, it comes out navy)."""
    return hexc(s) @ (0.3, 0.59, 0.11) * np.array((1.16, 1.05, 0.88))


OLIVE, BROWN, GRAPHITE = hexc("#4B5B3B"), hexc("#5E4534"), slate("#23272D")
INK, WHITE, OUTLINE = hexc("#0B0D0F"), hexc("#F4F0E4"), hexc("#0D1014")
HEAD, AMBER, TAIL = hexc("#FFF2C4"), hexc("#FF9D1E"), hexc("#E0261E")
MATS = ["CAMO", "RUBBER", "STEEL", "METAL", "RIM", "DARK", "APS", "CANVAS", "GLASS", "FLAG"]
CAMO, RUBBER, STEEL, METAL, RIM, DARK, APS, CANVAS, GLASS, FLAG = range(len(MATS))
COLORS = [OLIVE, slate("#1D2024"), slate("#4A4F4C"), slate("#2C3136"), hexc("#46543A"), slate("#15181B"),
          slate("#3C444C"), hexc("#4A4B38"), hexc("#0E2C42"), hexc("#C0202C")]
# what a face is, for the painter
(T_NONE, T_ERA, T_PANEL, T_LOUVRE, T_TILE, T_APS, T_HATCH, T_GLACIS, T_DECK, T_FLAP, T_WHEEL, T_BARREL, T_JACKET,
 T_BELLOWS, T_BLOWOFF, T_KNOB, T_GREEN, T_EXHAUST, T_SPROCKET, T_ROOF, T_BOX, T_FLAGS) = range(22)

# ---------------------------------------------------------------- layout (metres)
TURRET = V((0, -0.20, 1.62))  # the turret ring's centre: pivot of everything that turns with the turret
GUN = V((0, -1.45, 1.98))  # trunnion axis (elevation about X)
RCWS = V((0, 0.82, 2.40))  # remote weapon station: turns about Z here ...
RCWS_GUN = V((0, 0.82, 2.90))  # ... and the 12.7 elevates about X here
MUZZLE = 7.02  # y of the muzzle is -MUZZLE
TRACK_W, TRACK_T, TRACK_X = 0.63, 0.07, 1.315
WHEELS = [-2.13 + 0.86 * i for i in range(6)]  # road wheels, y
WHEEL_R, WHEEL_Z = 0.33, 0.40
IDLER, IDLER_R = (-3.02, 0.76), 0.28
SPROCKET, SPROCKET_R = (2.90, 0.80), 0.30


# ---------------------------------------------------------------- mesh builder
def point_in(bvh, p):
    """Parity ray cast against one closed solid."""
    d, n, o = V((0.31, 0.52, 0.79)).normalized(), 0, p.copy()
    while n < 60:
        hit, _, _, _ = bvh.ray_cast(o, d)
        if hit is None:
            break
        n += 1
        o = hit + d * 1e-5
    return n % 2 == 1


class Part:
    def __init__(self, name, pivot=V()):
        self.name, self.pivot = name, pivot
        self.bm = bmesh.new()
        L = self.bm.faces.layers.int
        self.lm, self.lt, self.lc, self.ls = L.new("Mat"), L.new("Tag"), L.new("Chamfer"), L.new("Solid")
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.solids = []  # (verts, faces, outlined) of every closed piece, before its bevel
        self.shells = []  # extra closed shapes that only feed the outline

    def add(self, b, mat, bev=0.0, tag=0, outline=True, inset=None, solid=True):
        """Takes over a closed piece. inset = (direction, margin, depth, mat, tag): sinks a panel into that face."""
        bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-5)
        bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
        b.normal_update()
        b.verts.index_update()
        raw = [f.normal.copy() for f in b.faces]
        if solid:
            self.solids.append(([v.co.copy() for v in b.verts], [[v.index for v in f.verts] for f in b.faces], outline))
        sid = len(self.solids) if solid else 0
        if bev:
            es = [e for e in b.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.45]
            bmesh.ops.bevel(b, geom=es, offset=bev, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES",
                            clamp_overlap=True)
            b.normal_update()
        special = {}
        if inset:
            d, margin, depth, m2, t2 = inset
            f = max((f for f in b.faces if f.normal.dot(d) > 0.9), key=lambda f: f.calc_area())
            bmesh.ops.inset_individual(b, faces=[f], thickness=margin, depth=-depth, use_even_offset=True)
            b.normal_update()
            special[f] = (m2, t2)
        copy = {v: self.bm.verts.new(v.co) for v in b.verts}
        for f in b.faces:
            g = self.bm.faces.new([copy[v] for v in f.verts])
            g[self.lm], g[self.lt] = special.get(f, (mat, tag))
            g[self.lc] = int(bool(bev) and f not in special and max(f.normal.dot(n) for n in raw) < 0.99)
            g[self.ls] = sid
        b.free()

    def face(self, pts, mat, tag=0, out=None):
        """A single open face, wound so that it looks away from `out` (or as given)."""
        pts = [V(p) for p in pts]
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        if out is not None and n.dot(sum(pts, V()) / len(pts) - out) < 0:
            pts = pts[::-1]
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
        f[self.lm], f[self.lt] = mat, tag
        return f


def flip(pts, s):
    return [V((p[0] * s, p[1], p[2])) for p in pts]


def loft(P, rings, mat, **kw):
    b = bmesh.new()
    vs = [[b.verts.new(p) for p in r] for r in rings]
    n = len(vs[0])
    for i in range(len(vs) - 1):
        for j in range(n):
            b.faces.new((vs[i][j], vs[i][(j + 1) % n], vs[i + 1][(j + 1) % n], vs[i + 1][j]))
    b.faces.new(vs[0][::-1])
    b.faces.new(vs[-1])
    P.add(b, mat, **kw)


def prism(P, prof, axis, a, b, mat, s=1, **kw):
    at = {"x": lambda p, t: (t, p[0], p[1]), "y": lambda p, t: (p[0], t, p[1]), "z": lambda p, t: (p[0], p[1], t)}[axis]
    loft(P, [flip([at(p, a) for p in prof], s), flip([at(p, b) for p in prof], s)], mat, **kw)


def box(P, x, y, z, mat, s=1, **kw):
    prism(P, [(y[0], z[0]), (y[1], z[0]), (y[1], z[1]), (y[0], z[1])], "x", x[0], x[1], mat, s, **kw)


def obox(P, c, dirs, half, mat, **kw):
    """Oriented box: centre, three axes, half sizes."""
    u, v, w = (V(d).normalized() * h for d, h in zip(dirs, half))
    loft(P, [[c - w + u * i + v * j for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
             [c + w + u * i + v * j for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], mat, **kw)


def basis(d):
    d = V(d).normalized()
    u = (X if abs(d.x) < 0.9 else Z)
    u = (u - d * u.dot(d)).normalized()
    return u, d.cross(u)


def circle(c, d, r, n, phase=0.5):
    u, v = basis(d)
    return [c + (u * math.cos(a) + v * math.sin(a)) * r for a in (2 * math.pi * (k + phase) / n for k in range(n))]


def cyl(P, a, b, r, n, mat, r1=None, **kw):
    a, b = V(a), V(b)
    loft(P, [circle(a, b - a, r, n), circle(b, b - a, r if r1 is None else r1, n)], mat, **kw)


def lathe(P, o, axis, prof, n, mats, tags=0, phase=0.5):
    """Open surface of revolution: prof = (r, t) from the outer end inwards, t along the axis, pointing outwards."""
    u, v = basis(axis)
    d = V(axis).normalized()
    rows = []
    for r, t in prof:
        rows.append([P.bm.verts.new(o + d * t)] if r < 1e-6 else [P.bm.verts.new(p) for p in circle(o + d * t, d, r, n, phase)])
    for i in range(len(rows) - 1):
        (r0, t0), (r1, t1) = prof[i], prof[i + 1]
        m = mats[i] if isinstance(mats, (list, tuple)) else mats
        tg = tags[i] if isinstance(tags, (list, tuple)) else tags
        for j in range(n):
            k = (j + 1) % n
            a, b = rows[i], rows[i + 1]
            vs = [a[0], b[j], b[k]] if len(a) == 1 else [a[j], b[0], a[k]] if len(b) == 1 else [a[j], b[j], b[k], a[k]]
            f = P.bm.faces.new(vs)
            f.normal_update()
            ang = 2 * math.pi * (j + 0.5 + phase) / n
            want = (u * math.cos(ang) + v * math.sin(ang)) * (t0 - t1) + d * (r1 - r0)
            if f.normal.dot(want) < 0:
                f.normal_flip()
            f[P.lm], f[P.lt] = m, tg


def tube(P, pts, r, mat, n=6, caps=(False, False), tag=0, r1=None):
    """Open pipe along a polyline (parallel transport); r1 tapers it."""
    pts = [V(p) for p in pts]
    rings, s = [], None
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        s = s or (X if abs(t.x) < 0.9 else Z)
        s = (s - t * s.dot(t)).normalized()
        w = t.cross(s)
        rr = r if r1 is None else r + (r1 - r) * i / (len(pts) - 1)
        rings.append([P.bm.verts.new(p + (s * math.cos(a) + w * math.sin(a)) * rr)
                      for a in (2 * math.pi * (k + 0.5) / n for k in range(n))])
    new = []
    for i in range(len(rings) - 1):
        for j in range(n):
            new.append(((pts[i] + pts[i + 1]) / 2, [rings[i][j], rings[i][(j + 1) % n], rings[i + 1][(j + 1) % n], rings[i + 1][j]]))
    if caps[0]:
        new.append((pts[1], rings[0]))
    if caps[1]:
        new.append((pts[-2], rings[-1]))
    for mid, vs in new:
        f = P.bm.faces.new(vs)
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - mid) < 0:
            f.normal_flip()
        f[P.lm], f[P.lt] = mat, tag


def bil(q, u, v):
    return (q[0] * (1 - u) + q[1] * u) * (1 - v) + (q[3] * (1 - u) + q[2] * u) * v


def slab(P, q, t, mat, out, gap=0.0, sink=0.012, **kw):
    """A plate of thickness t lying on the quad q (4 points), on the side away from `out`."""
    q = [V(p) for p in q]
    n = (q[1] - q[0]).cross(q[3] - q[0]).normalized()
    if n.dot(sum(q, V()) / 4 - out) < 0:
        n = -n
    gu, gv = gap / (q[1] - q[0]).length, gap / (q[3] - q[0]).length
    p = [bil(q, u, v) for u, v in ((gu, gv), (1 - gu, gv), (1 - gu, 1 - gv), (gu, 1 - gv))]
    if kw.get("inset"):
        kw["inset"] = (n,) + kw["inset"][1:]
    loft(P, [[a - n * sink for a in p], [a + n * t for a in p]], mat, **kw)
    return n


def slabs(P, q, nu, nv, t, mat, out, gap=0.012, rect=(0, 1, 0, 1), **kw):
    q = [V(p) for p in q]
    u0, u1, v0, v1 = rect
    for i in range(nu):
        for j in range(nv):
            c = [bil(q, u0 + (u1 - u0) * a / nu, v0 + (v1 - v0) * b / nv) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            slab(P, c, t, mat, out, gap, **kw)


def pane(L, c, u, v, w, h):
    """A rectangular optic pane: centre, right and up directions; it faces u x v."""
    u, v = V(u).normalized() * w / 2, V(v).normalized() * h / 2
    L.face([c - u - v, c + u - v, c + u + v, c - u + v], GLASS)


# ---------------------------------------------------------------- hull
def hull(H, L):
    """H = K2PL_Hull, L = dict of the light / optic parts."""
    prism(H, [(-3.60, 1.06), (-2.70, 0.46), (2.95, 0.46), (3.30, 0.85), (3.56, 1.18), (3.56, 1.50), (-1.95, 1.585),
              (-3.22, 1.36)], "x", -0.95, 0.95, CAMO, bev=0.03, tag=T_GLACIS)
    prism(H, [(-1.98, 1.28), (-1.98, 1.595), (3.40, 1.60), (3.58, 1.50), (3.58, 1.28)], "x", -1.655, 1.655, CAMO,
          bev=0.03, tag=T_DECK)
    # applique on the glacis, ribs on the lower plate
    q = [V((-0.80, -3.16, 1.372)), V((0.80, -3.16, 1.372)), V((0.80, -2.84, 1.43)), V((-0.80, -2.84, 1.43))]
    slabs(H, q, 2, 1, 0.03, CAMO, V((0, -2.5, 0.5)), gap=0.012, bev=0.012, tag=T_PANEL, outline=False)
    for x in (-0.62, 0, 0.62):
        prism(H, [(-3.50, 0.97), (-2.95, 0.60), (-2.98, 0.52), (-3.56, 0.91)], "x", x - 0.035, x + 0.035, CAMO, bev=0.012)
    # driver: collar, sunken hatch, three periscopes, the camera on the front edge
    oct_ = lambda rx, ry, k=0.6: [(rx, -ry * k), (rx, ry * k), (rx * k, ry), (-rx * k, ry), (-rx, ry * k), (-rx, -ry * k),  # noqa: E731
                                  (-rx * k, -ry), (rx * k, -ry)]
    prism(H, [(x, y - 2.36) for x, y in oct_(0.40, 0.36)], "z", 1.44, 1.60, CAMO, bev=0.018,
          inset=(Z, 0.055, 0.03, DARK, 0))
    prism(H, [(x, y - 2.36) for x, y in oct_(0.29, 0.25)], "z", 1.54, 1.612, CAMO, bev=0.018, tag=T_HATCH, outline=False)
    box(H, (-0.11, 0.11), (-2.10, -2.03), (1.56, 1.64), METAL, outline=False)  # hinge
    for k, a in ((-1, -0.55), (0, 0.0), (1, 0.55)):
        c = V((0.27 * k, -2.70 - 0.06 * (k == 0), 1.545))
        u, f = V((math.cos(a), math.sin(a), 0)), V((math.sin(a), -math.cos(a), 0))
        obox(H, c, (u, f, Z), (0.105, 0.055, 0.075), CAMO, bev=0.014)
        pane(L["hull"], c + f * 0.061 + Z * 0.012, u, Z, 0.15, 0.072)
    box(H, (0.36, 0.48), (-3.14, -2.98), (1.40, 1.50), METAL, bev=0.012)  # driver's camera
    pane(L["hull"], V((0.42, -3.146, 1.455)), X, Z, 0.075, 0.055)
    for s in (1, -1):
        # spray rails on the glacis
        obox(H, V((s * 0.66, -2.62, 1.49)), (V((1, s * 0.75, 0)), V((-s * 0.75, 1, 0)), Z), (0.26, 0.022, 0.05), CAMO)
        # fender with its rubber apron
        prism(H, [(-1.95, 1.60), (-3.24, 1.40), (-3.70, 0.99), (-3.64, 0.93), (-3.24, 1.24), (-1.95, 1.30)], "x", 0.95, 1.655,
              CAMO, s, bev=0.022, tag=T_PANEL)
        prism(H, [(-3.665, 0.99), (-3.61, 0.96), (-3.50, 0.60), (-3.555, 0.585)], "x", 0.97, 1.67, RUBBER, s, bev=0.012, tag=T_FLAP)
        prism(H, [(-2.99, 0.80), (-2.99, 1.37), (-3.22, 1.335), (-3.60, 0.985), (-3.42, 0.93), (-3.18, 1.00)], "x", 1.60, 1.70, CAMO, s,
              bev=0.02, tag=T_PANEL)
        for k in range(4):
            x = 1.06 + 0.17 * k
            prism(H, [(-3.70, 0.94), (-3.66, 0.94), (-3.555, 0.63), (-3.585, 0.62)], "x", x - 0.022, x + 0.022, RUBBER, s, outline=False)
        # armoured headlight niche: hood of three plates round a dark block, two lenses
        side = [(-3.50, 1.11), (-3.52, 1.445), (-3.12, 1.455), (-3.12, 1.15)]
        for x in (0.40, 0.865):
            prism(H, side, "x", x, x + 0.05, CAMO, s, bev=0.014)
        prism(H, [(-3.55, 1.40), (-3.55, 1.45), (-3.12, 1.475), (-3.12, 1.40)], "x", 0.385, 0.93, CAMO, s, bev=0.014)
        box(H, (0.44, 0.87), (-3.40, -3.12), (1.10, 1.42), DARK, s, outline=False)
        for x in (0.553, 0.757):
            c = V((s * x, -3.40, 1.27))
            lathe(H, c, -Y, [(0.072, 0.02), (0.092, 0.06), (0.092, 0.0)], 10, STEEL, T_KNOB)
            lathe(L["head"], c, -Y, [(0, 0.052), (0.074, 0.024)], 10, GLASS)
        # indicator on the fender's outer corner, folding mirror
        c = V((s * 1.56, -3.31, 1.435))
        cyl(H, c + Z * -0.06, c + Z * 0.03, 0.062, 8, METAL, outline=False)
        lathe(L["amber"], c, Z, [(0, 0.095), (0.042, 0.075), (0.052, 0.028)], 8, GLASS)
        tube(H, [(s * 1.58, -3.05, 1.42), (s * 1.66, -3.08, 1.62), (s * 1.66, -3.09, 1.66)], 0.02, METAL)
        box(H, (1.57, 1.75), (-3.12, -3.06), (1.62, 1.80), METAL, s, bev=0.016, outline=False, inset=(Y, 0.02, 0.006, STEEL, 0))
        # tow shackles: front and rear
        for y, z, d in ((-3.30, 0.86, -1), (3.36, 0.94, 1)):
            x = 0.36 if d < 0 else 0.66
            box(H, (x - 0.07, x + 0.07), tuple(sorted((y - d * 0.06, y + d * 0.10))), (z - 0.09, z + 0.09), STEEL, s, bev=0.016)
            tube(H, [(s * x + dx, y + d * dy, z - 0.02 - dz) for dx, dy, dz in (
                (-0.075, 0.07, 0), (-0.085, 0.16, 0.03), (-0.04, 0.23, 0.07), (0.04, 0.23, 0.07), (0.085, 0.16, 0.03), (0.075, 0.07, 0))],
                0.026, STEEL, n=5)
        # heavy ERA modules, then the lighter rear panels
        for k in range(4):
            y0 = -2.96 + 0.86 * k
            pr = [(1.64, 0.76), (1.70, 0.76), (1.765, 0.88), (1.765, 1.36), (1.715, 1.45), (1.64, 1.45)]
            prism(H, pr, "y", y0, y0 + 0.835, CAMO, s, bev=0.02, tag=T_ERA)
            if k in (0, 2):  # crew step under the module
                box(H, (1.68, 1.79), (y0 + 0.28, y0 + 0.55), (0.74, 0.79), METAL, s, outline=False)
        for k in range(3):
            y0 = 0.49 + 0.67 * k
            box(H, (1.64, 1.725), (y0, y0 + 0.645), (0.80, 1.45), CAMO, s, bev=0.02, tag=T_PANEL)
            for dy in (0.12, 0.52):
                box(H, (1.70, 1.75), (y0 + dy - 0.045, y0 + dy + 0.045), (1.36, 1.46), METAL, s, outline=False)
        prism(H, [(1.60, 1.42), (1.735, 1.42), (1.735, 1.47), (1.66, 1.585), (1.60, 1.585)], "y", -1.95, 2.46, CAMO, s,
              bev=0.018, tag=T_PANEL)
        for k in range(3):  # stowage boxes along the deck's edge
            y0 = -1.80 + 0.83 * k
            box(H, (1.30, 1.60), (y0, y0 + 0.80), (1.58, 1.665), CAMO, s, bev=0.018, tag=T_BOX)
        # engine deck grilles
        for y0, y1 in ((1.42, 2.22), (2.30, 3.02)):
            box(H, (0.14, 1.00), (y0, y1), (1.62, 1.685), CAMO, s, bev=0.016, outline=False,
                inset=(Z, 0.06, 0.022, DARK, T_LOUVRE))
        box(H, (1.14, 1.56), (1.50, 2.30), (1.58, 1.665), CAMO, s, bev=0.018, tag=T_BOX)
        cyl(H, (s * 1.36, 2.72, 1.58), (s * 1.36, 2.72, 1.655), 0.19, 10, CAMO, bev=0.014, outline=False, inset=(Z, 0.03, 0.012, CAMO, T_HATCH))
        # rear wall: exhaust, tail light housing, mud flap, exhaust grille on the sponson
        box(H, (0.16, 0.80), (3.46, 3.66), (1.24, 1.48), CAMO, s, bev=0.018, inset=(Y, 0.045, 0.05, DARK, T_EXHAUST))
        box(H, (1.02, 1.34), (3.54, 3.64), (1.32, 1.45), METAL, s, bev=0.014)
        for x, key in ((1.10, "tail"), (1.26, "amber")):
            lathe(L[key], V((s * x, 3.638, 1.385)), Y, [(0, 0.028), (0.046, 0.012), (0.05, 0.0)], 8, GLASS)
        prism(H, [(3.50, 1.34), (3.55, 1.34), (3.47, 0.86), (3.43, 0.87)], "x", 0.98, 1.64, RUBBER, s, tag=T_FLAP)
    # engine cover, centre hinge line, rear tow pintle, centre plate, tow cable
    box(H, (-1.06, 1.06), (1.34, 3.12), (1.58, 1.64), CAMO, bev=0.02, tag=T_PANEL)
    box(H, (-0.05, 0.05), (1.45, 3.00), (1.63, 1.665), METAL, outline=False)
    box(H, (-0.17, 0.17), (3.40, 3.52), (0.94, 1.20), STEEL, bev=0.018)
    cyl(H, (0, 3.50, 1.05), (0, 3.64, 1.05), 0.055, 8, STEEL, bev=0.01)
    box(H, (-0.10, 0.10), (3.54, 3.61), (1.26, 1.46), METAL, bev=0.014)  # crew telephone box
    tube(H, [(1.22, 3.30, 1.60), (1.22, 3.12, 1.625), (1.22, 1.45, 1.62), (1.22, 0.95, 1.63), (1.10, 0.86, 1.63), (0.98, 0.95, 1.63),
             (0.98, 1.20, 1.62)], 0.026, STEEL, n=6, caps=(True, True))
    box(H, (1.15, 1.29), (3.22, 3.40), (1.58, 1.65), STEEL, bev=0.014, outline=False)


def wheel(name, r, kind):
    """One wheel round X, its outer face towards +X, at the origin."""
    P = Part(name)
    rim, rub = RIM, RUBBER
    if kind == "sprocket":
        n, w = 13, 0.11
        R = r - 0.07
        for x0, sides in ((0.175, (0,)), (-0.175 - w, ())):  # two toothed rings; the inner one shows only its teeth
            rows = [[P.bm.verts.new((x, rr * math.cos(a), rr * math.sin(a))) for k in range(n)
                     for rr, a in ((q, 2 * math.pi * (k + da) / n) for da, q in ((0, r - 0.01), (0.38, r + 0.052), (0.62, r + 0.052), (1 - 1e-9, r - 0.01))[:3])]
                    for x in (x0 + w, x0)]
            m = len(rows[0])
            for j in range(m):
                f = P.bm.faces.new((rows[0][j], rows[1][j], rows[1][(j + 1) % m], rows[0][(j + 1) % m]))
                f[P.lm], f[P.lt] = STEEL, T_SPROCKET
            for side in sides:
                inner = [P.bm.verts.new((x0 + w, R * math.cos(a), R * math.sin(a))) for a in (2 * math.pi * k / n for k in range(n))]
                for k in range(n):
                    a, c = inner[k], inner[(k + 1) % n]
                    t = [rows[side][(3 * k + i) % m] for i in range(4)]
                    for vs in ([a, t[0], t[1]], [a, t[1], t[2], c], [c, t[2], t[3]]):
                        f = P.bm.faces.new(vs)
                        f.normal_update()
                        if f.normal.x < 0:
                            f.normal_flip()
                        f[P.lm], f[P.lt] = STEEL, T_SPROCKET
        lathe(P, V(), X, [(0, 0.33), (0.075, 0.33), (0.10, 0.235), (R, 0.285)], n, [METAL, METAL, RIM], T_WHEEL, 0.5)
        cyl(P, (-0.27, 0, 0), (0.2, 0, 0), r - 0.10, 10, METAL, outline=False)
        return P
    n = 18 if kind == "road" else 16
    prof = [(0, 0.325), (0.07, 0.325), (0.098, 0.265), (r - 0.085, 0.245), (r - 0.062, 0.315), (r - 0.014, 0.302), (r, 0.275), (r, 0.055),
            (r - 0.09, 0.035), (r - 0.09, -0.035), (r, -0.055), (r, -0.29)]  # the gap in the middle is for the guide horns
    lathe(P, V(), X, prof, n, [METAL, METAL, RIM, RIM, RUBBER, RUBBER, RUBBER, RUBBER, DARK, RUBBER, RUBBER], [T_WHEEL] * 6 + [0] * 5)
    return P


# ---------------------------------------------------------------- tracks
def hull2d(pts):
    pts = sorted(set(pts))

    def half(seq):
        h = []
        for p in seq:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 1e-9:
                h.pop()
            h.append(p)
        return h[:-1]
    return half(pts) + half(pts[::-1])


def track_path():
    """The belt's inner line (y, z), counter-clockwise seen from +X, evenly broken up on the curves."""
    circles = [(IDLER, IDLER_R), (SPROCKET, SPROCKET_R + 0.01)] + [((y, WHEEL_Z), WHEEL_R) for y in (WHEELS[0], WHEELS[-1])]
    raw = hull2d([(round(c[0] + r * math.cos(a), 6), round(c[1] + r * math.sin(a), 6)) for c, r in circles
                  for a in (2 * math.pi * k / 28 for k in range(28))])
    out = []
    for i, p in enumerate(raw):  # long straights: a ring every ~1.2 m, so the tread's texture stays even
        q = raw[(i + 1) % len(raw)]
        k = max(1, round(math.dist(p, q) / 1.2))
        out += [(p[0] + (q[0] - p[0]) * j / k, p[1] + (q[1] - p[1]) * j / k) for j in range(k)]
    return out


# the belt's cross-section: (x, height over the inner line, texture u); the last point closes the loop at u = 1
SECTION = [(-0.315, 0.012, 0.0), (-0.315, 0.05, 0.06), (-0.292, 0.07, 0.10), (0.292, 0.07, 0.60), (0.315, 0.05, 0.64),
           (0.315, 0.012, 0.70), (0.295, 0.0, 0.73), (-0.295, 0.0, 0.97)]


def track_rings(grow=0.0):
    path = track_path()
    m, rings = len(path), []
    for i in range(m):
        a, p, b = V(path[i - 1]), V(path[i]), V(path[(i + 1) % m])
        n0, n1 = ((V((d.y, -d.x))).normalized() for d in (p - a, b - p))
        n = (n0 + n1).normalized()
        k = 1 / max(n.dot(n0), 0.7)
        rings.append([(p + n * k * (h + (grow if h > 0.03 else -grow)), x + math.copysign(grow, x)) for x, h, _ in SECTION])
    return path, rings


def tracks(P):
    path, rings = track_rings()
    m = len(path)
    s = [0.0]
    for i in range(m):
        s.append(s[-1] + math.dist(path[i], path[(i + 1) % m]))
    tiles = round(s[-1] / 0.36)  # one texture repeat = 0.36 m = two links; a whole number, so the belt can scroll
    for side in (1, -1):
        vs = [[P.bm.verts.new((side * (TRACK_X + x), p.x, p.y)) for p, x in r] for r in rings]
        for i in range(m):
            for j in range(len(SECTION)):
                i2, j2 = (i + 1) % m, (j + 1) % len(SECTION)
                f = P.bm.faces.new((vs[i][j], vs[i][j2], vs[i2][j2], vs[i2][j]))
                u0, u1 = SECTION[j][2], SECTION[j2][2] if j2 else 1.0
                for lp, uv in zip(f.loops, ((u0, s[i]), (u1, s[i]), (u1, s[i + 1]), (u0, s[i + 1]))):
                    lp[P.uv].uv = (uv[0], uv[1] / s[-1] * tiles)
                f.normal_update()
                c = f.calc_center_median()
                mid = sum((V((side * TRACK_X, p.x, p.y)) for k in (i, i2) for p, x in rings[k]), V()) / (2 * len(SECTION))
                if f.normal.dot(c - mid) < 0:
                    f.normal_flip()
                f[P.lm] = STEEL
        step = [k for k in range(m)]
        big = track_rings(0.012)[1]
        # the belt's outline: only its outer loop, as a closed 4-sided ring
        verts, faces = [], []
        for k in step:
            for j in (0, 1, 5, 6):
                p, x = big[k][{0: 7, 1: 2, 5: 3, 6: 6}[j]]
                verts.append(V((side * (TRACK_X + x), p.x, p.y)))
        for i in range(m):
            for j in range(4):
                faces.append([i * 4 + j, i * 4 + (j + 1) % 4, (i + 1) % m * 4 + (j + 1) % 4, (i + 1) % m * 4 + j])
        P.shells.append((verts, faces if side > 0 else [f[::-1] for f in faces]))
    print(f"track: {m} rings, {s[-1]:.2f} m, {tiles} repeats")


# ---------------------------------------------------------------- slat armour (own UVs on Tex_K2PL_SlatAlpha)
LATTICE_M = (2.0, 1.5)  # the lattice region of the texture, metres (u 0..1, v 0.25..1)


def bar(P, a, b, r):
    """A square frame bar; its faces sit on the opaque strip at the bottom of the texture."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    u, w = basis(d)
    a, b = a - d * r, b + d * r
    cs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    ra, rb = ([P.bm.verts.new(p + (u * i + w * j) * r) for i, j in cs] for p in (a, b))
    ln = min((b - a).length / 2.0, 1.0)
    quads = [([ra[j], ra[(j + 1) % 4], rb[(j + 1) % 4], rb[j]], j) for j in range(4)] + [(ra, 4), (rb, 5)]
    for vs, j in quads:
        f = P.bm.faces.new(vs)
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - (a + b) / 2) < 0:
            f.normal_flip()
        for lp in f.loops:
            if j < 4:
                at_b = (lp.vert.co - a).dot(d) > (b - a).length / 2
                lp[P.uv].uv = (0.01 + 0.98 * ln * at_b, 0.02 + 0.2 * (lp.vert in (vs[1], vs[2])))
            else:
                k = vs.index(lp.vert)
                lp[P.uv].uv = (0.01 + 0.04 * (k in (1, 2)), 0.02 + 0.2 * (k in (2, 3)))
        f[P.lm] = STEEL


def lattice(P, q, off=(0.0, 0.0)):
    """One flat alpha quad, mapped in metres onto the lattice region."""
    q = [V(p) for p in q]
    n = (q[1] - q[0]).cross(q[3] - q[0]).normalized()
    u = V((*(q[1] - q[0]).xy, 0)).normalized()  # the bars stay level, whatever the panel's outline
    v = n.cross(u)
    lo = min(p.dot(u) for p in q), min(p.dot(v) for p in q)
    f = P.bm.faces.new([P.bm.verts.new(p) for p in q])
    f[P.lm] = STEEL
    for lp, p in zip(f.loops, q):
        lp[P.uv].uv = ((off[0] + p.dot(u) - lo[0]) / LATTICE_M[0], 0.25 + 0.75 * (off[1] + p.dot(v) - lo[1]) / LATTICE_M[1])


def slat(P):
    for s in (1, -1):
        x, z0, z1, r = 1.771, 0.74, 1.66, 0.025
        a0, a1, b0, b1 = (2.56, z0 + 0.14), (2.50, z1), (3.755, z0 + 0.22), (3.755, z1)
        v = lambda yz, xx=x: V((s * xx, yz[0], yz[1]))  # noqa: E731
        m0, m1 = ((a0[0] + b0[0]) / 2, z0), ((a1[0] + b1[0]) / 2, z1)
        # bars that meet differ in width, so that no two of their faces share a plane
        for p, q, w in ((a0, a1, 0.0215), (a1, b1, r), (a0, m0, r), (m0, b0, 0.0285), (b0, b1, 0.0215), (m0, m1, 0.0215)):
            bar(P, v(p), v(q), w)
        xi = 1.36  # the panel wraps round the rear corner
        bar(P, v(b1), v(b1, xi), 0.0285)
        bar(P, v(b0), v(b0, xi), r)
        bar(P, v(b0, xi), v(b1, xi), 0.0215)
        for (y, z), (y2, z2) in (((2.62, 1.50), (2.62, 1.50)), ((3.40, 1.50), (3.40, 1.50))):  # struts to the hull
            bar(P, V((s * 1.62, y, z)), V((s * (x - 0.035), y2, z2)), 0.018)
        bar(P, V((s * 1.45, 3.52, 1.48)), V((s * 1.45, 3.735, 1.48)), 0.018)
        lattice(P, [v(a0), v(m0), v(m1), v(a1)], (0.1, 0.0))
        lattice(P, [v(m0), v(b0), v(b1), v(m1)], (0.1, 0.0))
        lattice(P, [v(b0), v(b0, xi), v(b1, xi), v(b1)], (0.1, b0[1] - z0))


# ---------------------------------------------------------------- turret
def cheek():
    """Cheek profile at three stations across x; the outer facets are solved to be planar, so plates lie flat on them.
    Each: tip, bottom front, bottom rear, top rear, top front (y, z)."""
    a, b = (-2.26, 1.98), (-2.02, 1.98)  # tips at x = 0.36 and 1.05
    up, lo = (0.96, 0.39), (0.38, -0.25)  # from a tip to the upper / lower edge
    st = {x: [t, (t[0] + lo[0], t[1] + lo[1]), (-0.40, 1.73), (-0.40, 2.37), (t[0] + up[0], t[1] + up[1])] for x, t in ((0.36, a), (1.05, b))}
    t = (-1.36, 2.00)
    st[1.50] = [t, (t[0] + lo[0] * 0.9, t[1] + lo[1] * 0.9), (-0.40, t[1] + lo[1] * 0.9), (-0.40, t[1] + up[1] * 0.74),
                (t[0] + up[0] * 0.74, t[1] + up[1] * 0.74)]
    return st


CHEEK = cheek()


def side_lead(ring, slope, ys):
    """The module's front end: every long edge runs forward from `ring` in the same direction (planar facets)."""
    return [(x + (y - y0) * slope, y, z) for (x, y0, z), y in zip(ring, ys)]


def side_ring(y, xo, dy=(0, 0, 0, 0, 0)):
    return [(x, y + d, z) for (x, z), d in zip([(1.00, 1.78), (xo - 0.13, 1.80), (xo, 2.03), (xo - 0.15, 2.33), (1.00, 2.375)], dy)]


def turret(T, L):
    cyl(T, (0, TURRET.y, 1.60), (0, TURRET.y, 1.79), 1.0, 20, DARK, outline=False)
    prism(T, [(-1.48, 1.755), (-1.48, 2.16), (-1.15, 2.375), (-0.75, 2.40), (1.90, 2.40), (1.90, 1.90), (1.40, 1.755)], "x", -1.02, 1.02,
          CAMO, bev=0.03, tag=T_ROOF)
    prism(T, [(0.80, 1.79), (1.45, 1.79), (1.96, 1.93), (1.99, 2.34), (1.90, 2.385), (0.80, 2.385)], "x", -1.28, 1.28, CAMO, bev=0.03,
          tag=T_ROOF)
    for s in (1, -1):
        inner = V((s * 0.8, -0.9, 1.95))
        st = {x: [V((s * x, y, z)) for y, z in p] for x, p in CHEEK.items()}
        loft(T, [st[0.36], st[1.05], st[1.50]], CAMO, bev=0.03)
        # bolted-on composite blocks on the cheek's facets
        up = [st[0.36][0], st[1.05][0], st[1.05][4], st[0.36][4]]
        slabs(T, up, 2, 2, 0.04, CAMO, inner, gap=0.014, rect=(0.04, 0.97, 0.05, 0.96), bev=0.014, tag=T_TILE, outline=False)
        low = [st[0.36][0], st[1.05][0], st[1.05][1], st[0.36][1]]
        slabs(T, low, 2, 1, 0.035, CAMO, inner, gap=0.014, rect=(0.05, 0.97, 0.08, 0.92), bev=0.014, tag=T_TILE, outline=False)
        out = [st[1.05][0], st[1.50][0], st[1.50][4], st[1.05][4]]
        c, u = bil(out, 0.5, 0.44), (out[1] - out[0]).normalized()  # APS radar, front corner: a rectangle in that facet
        w = (out[3] - out[0] - u * u.dot(out[3] - out[0])).normalized()
        slab(T, [c + u * a * 0.20 + w * b * 0.165 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 0.045, METAL, inner, bev=0.016,
             inset=(None, 0.04, 0.012, APS, T_APS), outline=False)
        low = [st[1.05][0], st[1.50][0], st[1.50][1], st[1.05][1]]
        slabs(T, low, 1, 1, 0.035, CAMO, inner, gap=0.02, rect=(0.06, 0.94, 0.06, 0.9), bev=0.014, tag=T_TILE, outline=False)
        # side modules: two angular blocks, the rear one undercut ahead of the bustle
        end = side_ring(-0.14, 1.64)
        A = [flip(side_lead(end, 0.116, (-1.26, -1.18, -1.26, -1.06, -1.00)), s), flip(end, s)]
        B = [flip(side_ring(-0.10, 1.64), s), flip(side_ring(0.95, 1.64, (-0.32, -0.30, -0.06, 0.0, 0.04)), s)]
        for ring0, ring1 in (A, B):
            loft(T, [ring0, ring1], CAMO, bev=0.026, tag=T_PANEL)
            q = [ring0[2], ring1[2], ring1[3], ring0[3]]
            slabs(T, q, 3, 1, 0.032, CAMO, V((0, 0, 1.9)), gap=0.013, rect=(0.06, 0.95, 0.1, 0.92), bev=0.012, tag=T_TILE, outline=False)
            q = [ring0[1], ring1[1], ring1[2], ring0[2]]
            slabs(T, q, 2, 1, 0.026, CAMO, V((0, 0, 2.4)), gap=0.013, rect=(0.06, 0.95, 0.14, 0.9), bev=0.012, tag=T_TILE, outline=False)
        # rear APS radar on the bustle, tilted back, its frame bolted on
        q = [V((s * 1.275, 1.12, 1.98)), V((s * 1.275, 1.62, 1.98)), V((s * 1.255, 1.62, 2.32)), V((s * 1.255, 1.12, 2.32))]
        slab(T, q, 0.05, METAL, V((0, 1.4, 2.1)), bev=0.016, inset=(None, 0.045, 0.012, APS, T_APS), outline=False)
        box(T, (1.26, 1.37), (1.68, 1.93), (2.00, 2.30), CAMO, s, bev=0.016, tag=T_BOX)  # stowage bin
        # APS launcher: base, drum and two tubes looking outwards
        c = V((s * 1.00, 1.28, 2.40))
        box(T, (0.78, 1.22), (1.06, 1.50), (2.37, 2.46), CAMO, s, bev=0.016)
        cyl(T, c + Z * 0.04, c + Z * 0.15, 0.16, 10, METAL)
        d = V((s * 1, -0.25, 0.32)).normalized()
        side = V((s * 0.25, 1, 0)).normalized()
        obox(T, c + Z * 0.26, (side, d.cross(side), d), (0.17, 0.11, 0.15), CAMO, bev=0.02)
        for k in (-1, 1):
            o = c + Z * 0.26 + side * 0.08 * k + d * 0.14
            lathe(T, o, d, [(0, 0.02), (0.046, 0.02), (0.046, 0.13), (0.064, 0.13), (0.064, 0)], 8, [DARK, DARK, METAL, METAL])
    # bustle rack: hexagonal pipes, the floor is a flat alpha net
    r = 0.023
    y0, y1, x, z0, z1 = 1.93, 3.00, 1.30, 1.84, 2.22
    for z in (z0, (z0 + z1) / 2, z1):
        tube(T, [(-x, y0, z), (-x, y1 - 0.05, z), (-x + 0.05, y1, z), (x - 0.05, y1, z), (x, y1 - 0.05, z), (x, y0, z)], r, METAL, tag=T_GREEN)
    for xx, yy in [(s * x, y) for s in (-1, 1) for y in (2.30, 2.66)] + [(s * (x - 0.03), y1 - 0.03) for s in (-1, 1)] + \
            [(-0.65, y1), (0, y1), (0.65, y1)]:
        tube(T, [(xx, yy, z0), (xx, yy, z1)], r, METAL, tag=T_GREEN)
    for xx in (-0.65, 0, 0.65):
        tube(T, [(xx, y0 - 0.1, z0 - 0.002), (xx, y1, z0 - 0.002)], r * 0.8, METAL, tag=T_GREEN)


def rack_net(P):
    for a, b in ((-1.30, 0.0), (0.0, 1.30)):
        lattice(P, [V((a, 1.94, 1.845)), V((b, 1.94, 1.845)), V((b, 3.0, 1.845)), V((a, 3.0, 1.845))], (0.3, 0.2))


def roof(R, L):
    g = L["turret"]
    # KGPS: tall slanted armoured box at the front right, deep niche, two side doors
    x0, x1 = -0.98, -0.40
    wall = [(-1.24, 2.35), (-1.17, 2.66), (-0.62, 2.735), (-0.48, 2.36)]
    for x in (x0, x1 - 0.07):
        prism(R, wall, "x", x, x + 0.07, CAMO, bev=0.016, outline=False)
    prism(R, [(-1.22, 2.65), (-1.22, 2.71), (-0.62, 2.775), (-0.62, 2.66)], "x", x0 - 0.015, x1 + 0.015, CAMO, bev=0.016)
    prism(R, [(-1.02, 2.35), (-0.98, 2.68), (-0.64, 2.72), (-0.50, 2.36)], "x", x0 + 0.02, x1 - 0.02, CAMO, bev=0.0)
    box(R, (x0 + 0.06, x1 - 0.06), (-1.03, -0.97), (2.36, 2.66), DARK, outline=False)
    box(R, (x0 + 0.06, x1 - 0.06), (-1.20, -0.97), (2.35, 2.41), DARK, outline=False)
    pane(g, V((x0 + 0.205, -1.035, 2.535)), X, Z, 0.23, 0.19)
    pane(g, V((x1 - 0.165, -1.035, 2.535)), X, Z, 0.13, 0.15)
    for x, d in ((x0, -1), (x1, 1)):  # doors, swung open
        u = V((d * 0.75, -0.66, 0)).normalized()
        obox(R, V((x, -1.22, 2.54)) + u * 0.10, (u, Z, u.cross(Z)), (0.115, 0.14, 0.02), CAMO, bev=0.012, outline=False)
    # KCPS: commander's panoramic sight on a low column, at the left
    c = V((0.60, -0.46, 2.40))
    cyl(R, c - Z * 0.03, c + Z * 0.06, 0.27, 12, METAL)
    cyl(R, c + Z * 0.05, c + Z * 0.20, 0.19, 12, CAMO)
    hd = [(-0.20, -0.25), (0.20, -0.25), (0.27, -0.12), (0.27, 0.14), (0.17, 0.25), (-0.17, 0.25), (-0.27, 0.14), (-0.27, -0.12)]
    loft(R, [[c + V((a * 0.9, b * 0.9, 0.18)) for a, b in hd], [c + V((a, b, 0.28)) for a, b in hd],
             [c + V((a, b, 0.48)) for a, b in hd], [c + V((a * 0.8, b * 0.8, 0.56)) for a, b in hd]], CAMO, bev=0.0)
    box(R, (c.x - 0.185, c.x + 0.185), (c.y - 0.275, c.y - 0.20), (c.z + 0.27, c.z + 0.49), DARK, bev=0.012, outline=False)
    prism(R, [(c.y - 0.36, c.z + 0.475), (c.y - 0.36, c.z + 0.505), (c.y - 0.12, c.z + 0.56), (c.y - 0.12, c.z + 0.48)], "x",
          c.x - 0.225, c.x + 0.225, CAMO, bev=0.012, outline=False)  # visor
    for d in (-1, 1):
        box(R, (c.x + d * 0.21 - 0.02, c.x + d * 0.21 + 0.02), (c.y - 0.34, c.y - 0.18), (c.z + 0.25, c.z + 0.49), CAMO, outline=False)
    pane(g, V((c.x - 0.085, c.y - 0.281, c.z + 0.375)), X, Z, 0.15, 0.17)
    pane(g, V((c.x + 0.095, c.y - 0.281, c.z + 0.375)), X, Z, 0.12, 0.12)
    # hatches with hinges, latches and low periscopes round the ring
    for hx, hy in ((-0.58, 0.02), (0.60, 0.20)):
        c = V((hx, hy, 2.40))
        cyl(R, c - Z * 0.03, c + Z * 0.05, 0.36, 12, METAL)
        cyl(R, c + Z * 0.03, c + Z * 0.10, 0.29, 12, CAMO, bev=0.018, tag=T_HATCH)
        for d in (-1, 1):
            box(R, (hx + d * 0.13 - 0.04, hx + d * 0.13 + 0.04), (hy + 0.20, hy + 0.39), (2.40, 2.53), METAL, outline=False)
        tube(R, [(hx - 0.10, hy - 0.14, 2.49), (hx - 0.10, hy - 0.14, 2.555), (hx + 0.10, hy - 0.14, 2.555), (hx + 0.10, hy - 0.14, 2.49)],
             0.016, STEEL, n=6)
        for a in (-150, -90, -30, 30, 150) if hx < 0 else (-150, -30, 30, 150):
            d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
            u = Z.cross(d)
            obox(R, c + d * 0.40 + Z * 0.045, (u, d, Z), (0.085, 0.045, 0.062), METAL, outline=False)
            pane(g, c + d * 0.449 + Z * 0.052, u, Z, 0.125, 0.062)
    # smoke grenade launchers on the upper side edges: 8-sided tubes fanned forwards and outwards
    for s in (1, -1):
        obox(R, V((s * 1.14, -0.46, 2.40)), (V((s * 0.22, 1, 0)), V((1, s * -0.22, 0)), Z), (0.33, 0.10, 0.07), CAMO, bev=0.014)
        for k in range(5):
            a = math.radians(-58 + 17 * k)
            d = V((s * math.cos(a), math.sin(a), 0.40)).normalized()
            o = V((s * (1.12 + 0.028 * k), -0.72 + 0.135 * k, 2.44))
            lathe(R, o, d, [(0, 0.14), (0.036, 0.14), (0.036, 0.22), (0.051, 0.22), (0.051, 0.02)], 8, [DARK, DARK, METAL, METAL])
    # crosswind sensor: post, collar and head
    c = V((-0.92, 1.88, 2.38))
    cyl(R, c, c + Z * 0.08, 0.07, 8, METAL, outline=False)
    tube(R, [c, c + Z * 0.56], 0.028, METAL, n=8)
    cyl(R, c + Z * 0.52, c + Z * 0.56, 0.075, 8, METAL, outline=False)
    cyl(R, c + Z * 0.60, c + Z * 0.64, 0.075, 8, METAL, outline=False)
    tube(R, [c + Z * 0.54, c + Z * 0.72], 0.045, STEEL, n=8, caps=(False, True))
    # two whip antennas on spring bases
    for s, ln in ((1, 1.75), (-1, 1.45)):
        c = V((s * 1.08, 1.72, 2.36))
        cyl(R, c, c + Z * 0.10, 0.07, 8, METAL, outline=False)
        for k in range(3):
            z = 0.10 + 0.05 * k
            cyl(R, c + Z * z, c + Z * (z + 0.035), 0.05 - 0.005 * k, 6, STEEL, outline=False, solid=False)
        tube(R, [c + Z * 0.08, c + Z * ln], 0.026, METAL, n=6, caps=(False, True), r1=0.0125)
    # pennant on the left one: red, yellow, white, waving back; both sides modelled
    a = V((1.08, 1.72, 2.36)) + Z * 1.68
    pts = [(0.0, 0.0, 0.0), (0.20, 0.05, -0.07), (0.40, -0.04, -0.12), (0.62, 0.05, -0.24)]
    for k in range(3):
        rows = [[a + V((dx, dy, dz - 0.30 * (1 - 0.18 * i) * kk / 3)) for kk in (k, k + 1)] for i, (dy, dx, dz) in enumerate(pts)]
        for i in range(3):
            q = [rows[i][0], rows[i + 1][0], rows[i + 1][1], rows[i][1]]
            R.face(q, FLAG, T_FLAGS + k)
            R.face([p + V((0.003, 0, 0)) for p in q[::-1]], FLAG, T_FLAGS + k)
    # blow-off panels over the ammunition, a filler cap, roof rails
    for s in (1, -1):
        box(R, (0.06, 0.70), (1.36, 1.86), (2.38, 2.43), CAMO, s, bev=0.014, tag=T_BLOWOFF, outline=False)
    tube(R, [(1.0, 0.42, 2.38), (1.0, 0.42, 2.48), (1.0, 0.90, 2.48), (1.0, 0.90, 2.38)], 0.018, METAL)
    tube(R, [(-1.0, 0.30, 2.38), (-1.0, 0.30, 2.48), (-1.0, 0.85, 2.48), (-1.0, 0.85, 2.38)], 0.018, METAL)


def main_gun(G):
    y, z = GUN.y, GUN.z
    cyl(G, (-0.347, y, z), (0.347, y, z), 0.25, 12, CAMO, outline=False)
    rings = [(y, 0.335, -0.235, 0.234), (-1.82, 0.325, -0.23, 0.25), (-2.24, 0.21, -0.17, 0.18)]
    loft(G, [[(-w, yy, z + a), (w, yy, z + a), (w, yy, z + b), (-w, yy, z + b)] for yy, w, a, b in rings], CAMO, bev=0.026, tag=T_PANEL)
    prism(G, [(-1.98, 2.20), (-1.90, 2.33), (-1.50, 2.37), (-1.44, 2.18)], "x", -0.24, 0.24, CANVAS, bev=0.03)  # canvas hump
    prof = [(0.12, 2.64), (0.165, 2.62), (0.165, 2.52), (0.142, 2.49), (0.178, 2.46), (0.178, 2.36), (0.152, 2.33), (0.19, 2.30), (0.19, 2.16)]
    lathe(G, V((0, 0, z)), -Y, prof, 14, CANVAS, T_BELLOWS)
    # coaxial 7.62 beside the gun
    lathe(G, V((-0.235, 0, z + 0.10)), -Y, [(0, 2.40), (0.02, 2.40), (0.02, 2.44), (0.036, 2.44), (0.036, 2.02)], 8,
          [DARK, DARK, METAL, METAL])
    box(G, (-0.30, -0.17), (-2.16, -1.90), (z + 0.035, z + 0.17), METAL, bev=0.014, outline=False)
    # L/55 barrel: bore, muzzle collar, thermal sleeve with clamps every ~0.9 m, fume extractor, root
    M = MUZZLE
    prof, tags = [(0, M - 0.40), (0.060, M - 0.40), (0.060, M), (0.099, M), (0.099, M - 0.14), (0.084, M - 0.16)], [DARK, DARK, METAL, METAL, METAL]

    def clamp(t, r):
        nonlocal prof, tags
        prof += [(r, t + 0.045), (r + 0.016, t + 0.035), (r + 0.016, t - 0.035), (r + 0.001, t - 0.045)]
        tags += [CAMO, METAL, METAL, METAL]
    for t, r in ((6.22, 0.086), (5.32, 0.089), (4.40, 0.093)):
        clamp(t, r)
    prof += [(0.096, 3.90), (0.135, 3.84), (0.170, 3.72), (0.170, 3.30), (0.135, 3.14), (0.104, 3.08)]
    tags += [CAMO] * 6
    clamp(2.86, 0.105)
    prof += [(0.112, 2.60)]
    tags += [CAMO]
    lathe(G, V((0, 0, z)), -Y, prof, 18, tags, T_BARREL)
    # the extractor's asymmetry: a saddle on its top
    prism(G, [(-3.68, z + 0.15), (-3.62, z + 0.195), (-3.38, z + 0.195), (-3.32, z + 0.15)], "x", -0.075, 0.075, CAMO, bev=0.012, outline=False)
    # MRS on the muzzle's upper edge: mast, head, round mirror looking back at the turret
    box(G, (-0.038, 0.038), (-M + 0.015, -M + 0.095), (z + 0.08, z + 0.15), METAL, bev=0.01, outline=False)
    box(G, (-0.056, 0.056), (-M + 0.005, -M + 0.105), (z + 0.14, z + 0.245), METAL, bev=0.014, outline=False)
    lathe(G, V((0, -M + 0.105, z + 0.195)), Y, [(0, 0.012), (0.034, 0.012), (0.042, 0.0)], 8, [GLASS, STEEL], T_KNOB)
    for prof in ([(0.105, M + 0.005), (0.105, M - 0.15), (0.094, M - 0.16), (0.108, 3.92), (0.172, 3.72), (0.172, 3.30), (0.112, 3.06), (0.118, 2.60)],
                 [(0.172, 2.64), (0.190, 2.27)]):  # outline shells
        rings = [circle(V((0, -t, z)), -Y, r, 10) for r, t in prof]
        verts = [p for r in rings for p in r]
        n = 10
        faces = [[i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n] for i in range(len(rings) - 1) for j in range(n)]
        faces += [list(range(n)), [len(verts) - n + k for k in range(n)][::-1]]
        G.shells.append((verts, faces))


def rcws(B, W, L):
    c = RCWS
    cyl(B, c - Z * 0.03, c + Z * 0.05, 0.31, 14, METAL)
    cyl(B, c + Z * 0.04, c + Z * 0.13, 0.25, 12, CAMO, bev=0.014)
    box(B, (-0.23, 0.23), (c.y - 0.17, c.y + 0.21), (c.z + 0.11, c.z + 0.22), CAMO, bev=0.016)
    for s in (1, -1):
        prism(B, [(c.y - 0.17, c.z + 0.13), (c.y - 0.12, c.z + 0.60), (c.y + 0.11, c.z + 0.60), (c.y + 0.21, c.z + 0.13)], "x", 0.17, 0.235,
              CAMO, s, bev=0.016)
        cyl(B, (s * 0.23, c.y, RCWS_GUN.z), (s * 0.265, c.y, RCWS_GUN.z), 0.085, 8, METAL, outline=False)
        prism(B, [(c.y - 0.30, c.z + 0.14), (c.y - 0.22, c.z + 0.46), (c.y - 0.17, c.z + 0.46), (c.y - 0.16, c.z + 0.14)], "x", 0.06, 0.25,
              CAMO, s, bev=0.012)  # shield
    y, z = RCWS_GUN.y, RCWS_GUN.z
    box(W, (-0.085, 0.085), (y - 0.30, y + 0.38), (z - 0.10, z + 0.11), METAL, bev=0.016)  # receiver
    box(W, (-0.07, 0.07), (y - 0.16, y + 0.20), (z + 0.10, z + 0.145), METAL, bev=0.01)  # feed cover
    box(W, (-0.05, 0.05), (y + 0.37, y + 0.46), (z - 0.06, z + 0.06), STEEL)  # buffer
    cyl(W, (-0.165, y, z), (0.165, y, z), 0.055, 8, STEEL, outline=False)
    lathe(W, V((0, y, z + 0.02)), -Y, [(0, 1.06), (0.018, 1.06), (0.018, 1.12), (0.034, 1.12), (0.046, 1.06), (0.030, 0.95), (0.030, 0.68)], 8,
          [DARK, DARK, METAL, METAL, METAL, METAL])
    lathe(W, V((0, y, z + 0.02)), -Y, [(0.030, 0.70), (0.056, 0.70), (0.056, 0.29)], 8, METAL, [0, T_JACKET])
    # ammunition box on the left with its feed chute, armoured two-lens sight head on the right
    box(W, (0.285, 0.50), (y - 0.20, y + 0.22), (z - 0.16, z + 0.12), CAMO, bev=0.018, tag=T_BOX)
    box(W, (0.07, 0.30), (y - 0.09, y + 0.09), (z + 0.03, z + 0.09), STEEL)
    prism(W, [(y - 0.24, z - 0.10), (y - 0.20, z + 0.16), (y + 0.16, z + 0.16), (y + 0.20, z - 0.04), (y + 0.12, z - 0.14)], "x", -0.54, -0.28, CAMO,
          bev=0.018)
    box(W, (-0.52, -0.30), (y - 0.255, y - 0.16), (z - 0.07, z + 0.13), DARK, bev=0.01)
    for x, r in ((-0.36, 0.05), (-0.465, 0.04)):
        lathe(W, V((x, y - 0.25, z + 0.035)), -Y, [(r, 0.012), (r + 0.014, 0.03), (r + 0.014, 0)], 8, STEEL, T_KNOB)
        pane(L["rcws"], V((x, y - 0.264, z + 0.035)), X, Z, r * 1.62, r * 1.62)
    box(W, (-0.30, -0.08), (y - 0.04, y + 0.04), (z - 0.04, z + 0.04), METAL)


# ---------------------------------------------------------------- from builder to objects
def cull(groups):
    """Drops faces buried inside another closed piece of the same rigid group."""
    for parts in groups:
        trees = []
        for P in parts:
            for k, (vs, fs, _) in enumerate(P.solids):
                lo, hi = V([min(v[i] for v in vs) for i in range(3)]), V([max(v[i] for v in vs) for i in range(3)])
                trees.append((P, k + 1, lo, hi, BVHTree.FromPolygons(vs, fs)))
        for P in parts:
            P.bm.normal_update()
            gone = []
            for f in P.bm.faces:
                c = f.calc_center_median()
                pts = [c + f.normal * 0.004] + [c.lerp(v.co, 0.86) + f.normal * 0.004 for v in f.verts]
                # ponytail: a face is only dropped when ONE piece swallows all of it
                for Q, k, lo, hi, tree in trees:
                    if (Q is P and k == f[P.ls]) or any(c[i] < lo[i] or c[i] > hi[i] for i in range(3)):
                        continue
                    if all(point_in(tree, p) for p in pts):
                        gone.append(f)
                        break
            bmesh.ops.delete(P.bm, geom=gone, context="FACES")
            bmesh.ops.delete(P.bm, geom=[v for v in P.bm.verts if not v.link_faces], context="VERTS")


def to_object(P, coll, mats):
    bm = P.bm
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], ngon_method="BEAUTY")
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-7], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    me = bpy.data.meshes.new(P.name)
    bm.to_mesh(me)
    me.transform(Matrix.Translation(-P.pivot))
    ob = bpy.data.objects.new(P.name, me)
    ob.location = P.pivot
    coll.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(38))
    for m in mats:
        me.materials.append(m)
    select([ob])
    ob.modifiers.new("WN", "WEIGHTED_NORMAL").keep_sharp = True  # big faces stay flat, only the chamfers turn
    bpy.ops.object.modifier_apply(modifier="WN")
    return ob


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def select(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


def outline(name, parts, pivot, t, mat, coll, floor=0.012):
    """Inverted hull from the unbevelled pieces: pushed out by t, flipped, buried faces dropped."""
    trees = []
    for P in parts:
        for vs, fs, _ in P.solids:
            lo, hi = V([min(v[i] for v in vs) for i in range(3)]), V([max(v[i] for v in vs) for i in range(3)])
            trees.append((lo, hi, BVHTree.FromPolygons(vs, fs)))
    bm = bmesh.new()
    for P in parts:
        for vs, fs in [(v, f) for v, f, o in P.solids if o] + P.shells:
            b = bmesh.new()
            bv = [b.verts.new(v) for v in vs]
            for f in fs:
                b.faces.new([bv[i] for i in f])
            bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
            b.normal_update()
            move = {}
            for v in b.verts:  # the offset that moves every adjacent plane out by t
                N = np.array([f.normal[:] for f in v.link_faces])
                d = V(np.linalg.lstsq(N, np.full(len(N), t), rcond=0.05)[0])
                move[v] = v.co + d * min(1, 1.7 * t / max(d.length, 1e-9))
            for v, p in move.items():
                v.co = p
            b.normal_update()
            keep = []
            for f in b.faces:
                c = f.calc_center_median()
                pts = [c] + [c.lerp(v.co, 0.86) for v in f.verts]
                hid = any(all(lo[i] < c[i] < hi[i] for i in range(3)) and all(point_in(tr, p) for p in pts) for lo, hi, tr in trees)
                if not hid:
                    keep.append(f)
            cp = {v: bm.verts.new(v.co) for f in keep for v in f.verts}
            for f in keep:
                bm.faces.new([cp[v] for v in f.verts[:]][::-1])
            b.free()
    for v in bm.verts:
        v.co.z = max(v.co.z, floor)  # under the belt: a rim just over the ground
    bm.normal_update()  # without it a concave face is triangulated across its dents
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-7], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    me = bpy.data.meshes.new(name)
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for lp in f.loops:
            lp[uv].uv = (0.5, 0.5)
    bm.to_mesh(me)
    bm.free()
    me.transform(Matrix.Translation(-pivot))
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.location = pivot
    coll.objects.link(ob)
    return ob


def build(coll):
    L = {k: Part(f"K2PL_Lights_Optics_{n}", p) for k, n, p in (
        ("head", "Headlights", V()), ("amber", "Amber", V()), ("tail", "Tail", V()), ("hull", "Hull", V()),
        ("turret", "Turret", TURRET), ("rcws", "RCWS", RCWS_GUN))}
    P = {"Hull": Part("K2PL_Hull"), "SlatArmor": Part("K2PL_SlatArmor"), "Tracks": Part("K2PL_Tracks"), "Turret": Part("K2PL_Turret", TURRET),
         "RackNet": Part("K2PL_RackNet", TURRET), "TurretRoof": Part("K2PL_TurretRoof", TURRET), "MainGun": Part("K2PL_MainGun", GUN),
         "RCWS_Base": Part("K2PL_RCWS_Base", RCWS), "RCWS_Weapon": Part("K2PL_RCWS_Weapon", RCWS_GUN)}
    hull(P["Hull"], L)
    tracks(P["Tracks"])
    slat(P["SlatArmor"])
    turret(P["Turret"], L)
    rack_net(P["RackNet"])
    roof(P["TurretRoof"], L)
    main_gun(P["MainGun"])
    rcws(P["RCWS_Base"], P["RCWS_Weapon"], L)
    W = {"road": wheel("w_road", WHEEL_R, "road"), "idler": wheel("w_idler", IDLER_R, "idler"), "sprocket": wheel("w_sprocket", SPROCKET_R, "sprocket")}
    cull([[P["Hull"]], [P["Turret"], P["TurretRoof"]], [P["MainGun"]], [P["RCWS_Base"]], [P["RCWS_Weapon"]], [W["sprocket"]]])
    return P, L, W


def place_wheels(W, coll, mats):
    """K2PL_Wheels: the three painted wheels, copied to every station (the right side is turned, not mirrored)."""
    bm = bmesh.new()
    for kind, (y, z) in [("road", (y, WHEEL_Z)) for y in WHEELS] + [("idler", IDLER), ("sprocket", SPROCKET)]:
        for s in (1, -1):
            me = W[kind].data.copy()
            me.transform(Matrix.Translation((s * TRACK_X, y, z)) @ Matrix.Rotation(0 if s > 0 else math.pi, 4, "Z"))
            bm.from_mesh(me)
            bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new("K2PL_Wheels")
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new("K2PL_Wheels", me)
    coll.objects.link(ob)
    return ob
