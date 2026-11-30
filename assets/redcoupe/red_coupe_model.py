# The red comic coupe's geometry: metres, +Z up, facing -Y, +X is its left side, tyres on Z = 0. Only the left half is
# built (x >= 0); red_coupe.py mirrors it. The shell is one quad grid whose lines ARE the design lines, so that every
# crease, opening and seam lies on an edge:
#   ring   51 columns from the nose's middle round the left side to the tail's middle, 11 rows from the fender's crest down
#   hood, shelf, deck   between the ring's top row and the cabin; gh   the cabin (rows 0-6 across the roof, 6-9 the side)
import math
import os
import sys

import bmesh
import bpy  # noqa: F401
import numpy as np
from mathutils import Matrix, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "k2pl"), os.path.join(HERE, "..", "bike")]
from k2pl_model import STUD, X, Y, Z, Part, box, cyl, hexc, lathe, loft, obox, prism, select, slate, to_object, tris  # noqa: E402,F401

MATS = ["RED", "GRAPH", "DARK", "METAL", "RUBBER", "RIM", "CALIPER", "GLASS", "LENS", "SEAT", "ACCENT", "SCREEN", "DISC", "PANEL"]
(RED, GRAPH, DARK, METAL, RUBBER, RIM, CALIPER, GLASS, LENS, SEAT, ACCENT, SCREEN, DISC, PANEL) = range(len(MATS))
COLORS = [hexc("#D91E24"), slate("#1E2229"), slate("#14171C"), slate("#6E747B"), slate("#17191D"), slate("#343A43"), hexc("#F2B21B"),
          hexc("#0B1626"), hexc("#CFE4EE"), slate("#262B33"), hexc("#C21A20"), hexc("#2FB4D6"), slate("#8F959B"), slate("#191C21")]
T_NONE, T_GRILLE, T_LOUVRE, T_TREAD, T_SIDEWALL, T_SPOKE, T_DISC, T_SEAT, T_DIFF, T_HUB, T_FRAME = range(11)

FA, RA, ZC, R, AR = -1.375, 1.345, 0.347, 0.350, 0.394  # axles, hub height (the 24-gon tyre stands on a flat), wheel and arch radius
TRACK_F, TRACK_R, WHEEL_W, WHEEL_W_R = 0.800, 0.808, 0.27, 0.31
FRONT, BACK = -2.275, 2.275


def pchip(xs, ys):
    xs, ys = np.array(xs, float), np.array(ys, float)
    h, n = np.diff(xs), len(xs)
    d = np.diff(ys) / h
    m = np.zeros(n)
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])

    def f(x):
        x = min(max(x, xs[0]), xs[-1])
        i = min(max(int(np.searchsorted(xs, x)) - 1, 0), n - 2)
        t = (x - xs[i]) / h[i]
        return float((1 + 2 * t) * (1 - t) ** 2 * ys[i] + t * (1 - t) ** 2 * h[i] * m[i] + t * t * (3 - 2 * t) * ys[i + 1]
                     + t * t * (t - 1) * h[i] * m[i + 1])
    return f


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = min(max(t, 0), 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- the ring: the side's section along y, rows 0..9 (x, z)
YK = [-1.865, -1.375, -0.90, -0.36, 0.24, 0.62, 0.90, 1.345, 1.66, 1.835]
XR = [[0.705, 0.735, 0.770, 0.800, 0.818, 0.815, 0.795, 0.765, 0.735, 0.715],  # 0 the fender's crest, the belt
      [0.800, 0.856, 0.866, 0.870, 0.872, 0.874, 0.882, 0.893, 0.866, 0.840],  # 1
      [0.872, 0.926, 0.922, 0.910, 0.908, 0.912, 0.926, 0.943, 0.924, 0.900],  # 2 the shoulder's crease
      [0.892, 0.920, 0.894, 0.868, 0.864, 0.874, 0.902, 0.930, 0.918, 0.908],  # 3
      [0.902, 0.915, 0.872, 0.842, 0.838, 0.852, 0.890, 0.930, 0.922, 0.914],  # 4 the door's hollow
      [0.908, 0.915, 0.882, 0.860, 0.860, 0.874, 0.904, 0.930, 0.924, 0.918],  # 5
      [0.910, 0.915, 0.908, 0.904, 0.908, 0.918, 0.930, 0.930, 0.912, 0.900],  # 6 the rocker's crease
      [0.894, 0.900, 0.872, 0.852, 0.856, 0.872, 0.896, 0.910, 0.886, 0.874],  # 7 tucked in
      [0.908, 0.910, 0.914, 0.916, 0.922, 0.932, 0.942, 0.930, 0.890, 0.880],  # 8 the sill's blade
      [0.896, 0.900, 0.902, 0.906, 0.912, 0.922, 0.932, 0.920, 0.880, 0.866]]  # 9 its lower edge
ZR = [[0.790, 0.905, 0.900, 0.888, 0.896, 0.910, 0.938, 0.992, 0.978, 0.962],
      [0.758, 0.880, 0.872, 0.862, 0.874, 0.890, 0.914, 0.962, 0.948, 0.928],
      [0.690, 0.822, 0.808, 0.795, 0.806, 0.822, 0.846, 0.886, 0.872, 0.848],
      [0.625, 0.800, 0.766, 0.752, 0.764, 0.780, 0.804, 0.850, 0.820, 0.780],
      [0.550, 0.700, 0.640, 0.620, 0.620, 0.628, 0.640, 0.700, 0.680, 0.660],
      [0.470, 0.560, 0.490, 0.470, 0.465, 0.468, 0.480, 0.560, 0.540, 0.530],
      [0.380, 0.440, 0.362, 0.345, 0.340, 0.340, 0.348, 0.440, 0.420, 0.415],
      [0.290, 0.340, 0.275, 0.265, 0.260, 0.260, 0.265, 0.340, 0.330, 0.320],
      [0.222, 0.250, 0.208, 0.203, 0.200, 0.200, 0.205, 0.250, 0.240, 0.235],
      [0.157] * 10]
XS, ZS = [pchip(YK, k) for k in XR], [pchip(YK, k) for k in ZR]
# the nose's and the tail's middle, rows 0..9 (y, z)
NOSE = [(-2.085, 0.660), (-2.140, 0.638), (-2.195, 0.598), (-2.230, 0.548), (-2.240, 0.505), (-2.222, 0.420), (-2.212, 0.335), (-2.212, 0.250),
        (-2.232, 0.205), (-2.238, 0.157)]
TAIL = [(2.190, 0.955), (2.212, 0.905), (2.216, 0.838), (2.220, 0.765), (2.256, 0.712), (2.275, 0.618), (2.238, 0.478), (2.205, 0.400),
        (2.165, 0.290), (2.110, 0.190)]
FF = [0, 0.17, 0.34, 0.39, 0.60, 0.77, 0.885, 0.965]  # the nose's columns: how far out (1: the corner)
RF = [0, 0.20, 0.40, 0.55, 0.70, 0.82, 0.91, 0.97]
NF = {3: {2: 0.43, 3: 0.475, 4: 0.500, 5: 0.470, 6: 0.435, 7: 0.395, 8: 0.39}, 4: {4: 0.590, 5: 0.560, 6: 0.525, 7: 0.485},  # slanted struts between the three inlets
      5: {1: 0.74, 2: 0.70, 3: 0.69, 4: 0.680, 5: 0.650, 6: 0.615, 7: 0.580}, 6: {4: 0.84, 5: 0.82, 6: 0.80, 7: 0.78}}
TF = {4: {6: 0.66, 7: 0.68, 8: 0.70, 9: 0.71}, 5: {6: 0.755, 7: 0.790, 8: 0.820, 9: 0.830}}  # the diffuser's opening widens downwards


def A(k): return 8 + k  # noqa: E704  front arch 0..13 (A(0) is the nose's corner)
def D(k): return 21 + k  # noqa: E704  door 1..7
def B(k): return 29 + k  # noqa: E704  rear arch 0..13
def T(k): return 50 - k  # noqa: E704  tail, from its middle; T(8) is B(13)


DOOR_Y = [-0.60, -0.36, -0.16, 0.04, 0.24, 0.43, 0.62]


def x_table(y, z):
    zs = [f(y) for f in ZS]
    for i in range(9):
        if z >= zs[i + 1]:
            t = min(max((zs[i] - z) / max(zs[i] - zs[i + 1], 1e-6), 0), 1)
            return lerp(XS[i](y), XS[i + 1](y), t)
    return XS[9](y)


def arch_column(yc, k, lo, hi):
    """One of an arch's 14 columns: a circle of lip points between two upright ends that run down into the sill."""
    yt = yc + (lo if k < 7 else hi) * (1, 0.93, 0.75, 0.56, 0.39, 0.232, 0.077)[min(k, 13 - k)]
    top = V((yt, ZS[2](yt)))
    out = [V((XS[i](yt), yt, ZS[i](yt))) for i in range(3)]
    if k in (0, 13):
        s = -1 if k == 0 else 1
        for i, dy in zip(range(3, 10), (0.490, 0.480, 0.470, 0.460, 0.450, 0.434, 0.394)):
            y = yc + s * dy
            z = ZS[i](yt)
            out.append(V((x_table(y, z), y, z)))
    else:
        a = math.radians(188 - (k - 1) * 196 / 11)
        e, c = V((math.cos(a), math.sin(a))), V((yc, ZC))
        w = 0.6 if k in (1, 12) else 1
        foot = c + e * (AR + 0.040)
        for u, dx in ((0.84, -0.010), (0.63, -0.011), (0.42, -0.008), (0.22, -0.004), (0, 0.000), (0.030, 0.022), (0.0, 0.024)):
            p = foot.lerp(top, u) if len(out) < 8 else c + e * (AR + u)
            x = lerp(x_table(*p), XS[2](yt) + min(dx, 0.96 - XS[2](yt)), w)
            out.append(V((x, p.x, p.y)))
    out.append(out[9] - X * 0.055)
    return out


def build_ring():
    G = [None] * 51
    for k in range(14):
        G[A(k)] = arch_column(FA, k, -0.49, 0.50)
        G[B(k)] = arch_column(RA, k, -0.50, 0.49)
    a, b = G[A(13)], G[B(0)]
    for k in range(1, 8):
        t = (DOOR_Y[k - 1] - a[2].y) / (b[2].y - a[2].y)
        col = []
        for i in range(10):
            y = lerp(a[i].y, b[i].y, t)
            col.append(V((XS[i](y), y, ZS[i](y))))
        G[D(k)] = col + [col[9] - X * 0.055]
    for prof, fr, cols, n, sgn in ((NOSE, FF, range(8), 2.25, 1), (TAIL, RF, range(8), 2.7, -1)):
        for c in cols:
            col = []
            for i in range(10):
                p8 = G[A(0)][i] if sgn > 0 else G[B(13)][i]
                f = (NF if sgn > 0 else TF).get(c, {}).get(i, fr[c])
                y0, z0 = prof[i]
                e = n + (0.35 if sgn > 0 and i > 2 else 0)
                g = f ** (2.0 if sgn > 0 else 1.8)
                col.append(V((p8.x * f, p8.y - (p8.y - y0) * (1 - f ** e) ** (1 / e), lerp(z0, p8.z, g))))
            inw = (V((0, sgn * -1.45, 0)) - V((col[9].x, col[9].y, 0))).normalized()
            G[c if sgn > 0 else T(c)] = col + [col[9] + inw * 0.06]
    # the side vent narrows to its rear end, at the first door column
    for i, dz in ((3, -0.045), (4, 0.028), (5, 0.080)):
        p = G[D(1)][i]
        G[D(1)][i] = V((x_table(p.y, p.z + dz), p.y, p.z + dz))
    # headlights: the opening's corners (rows 1..3, columns 5..10), a wedge that rises and thins towards the fender
    for c, dz1, dz3 in ((5, -0.022, 0.014), (6, -0.010, 0.006), (7, 0.0, 0.0), (8, -0.004, -0.006), (9, -0.014, -0.006), (10, -0.030, 0.0)):
        G[c][1] = G[c][1] + V((0, 0, dz1))
        G[c][3] = G[c][3] + V((0, 0, dz3))
    return G


# ---------------------------------------------------------------- cabin lines, columns k = 0..17 (ring columns D2..B11)
TQ = [0, 0.20, 0.40, 0.445, 0.68, 0.925, 1.0]
GC = [(-0.600, 0.908), (-0.365, 1.022), (-0.125, 1.126), (0.110, 1.203), (0.310, 1.236), (0.520, 1.2475), (0.720, 1.243), (0.870, 1.229), (1.000, 1.208),
      (1.105, 1.186), (1.210, 1.162), (1.310, 1.137), (1.405, 1.111), (1.500, 1.084), (1.590, 1.058), (1.680, 1.032), (1.765, 1.008), (1.845, 0.986)]
GR = [(0.752, -0.360, 0.902), (0.712, -0.170, 1.000), (0.664, 0.030, 1.093), (0.622, 0.230, 1.158), (0.606, 0.410, 1.184), (0.600, 0.590, 1.191),
      (0.595, 0.770, 1.186), (0.589, 0.900, 1.173), (0.583, 1.010, 1.155), (0.578, 1.095, 1.136), (0.573, 1.175, 1.116), (0.569, 1.250, 1.096),
      (0.566, 1.322, 1.077), (0.564, 1.392, 1.058), (0.563, 1.462, 1.040), (0.563, 1.535, 1.021), (0.564, 1.605, 1.003), (0.566, 1.680, 0.985)]
GB = [(0.752, -0.360, 0.902), (0.782, -0.170, 0.906), (0.794, 0.030, 0.910), (0.800, 0.230, 0.915), (0.800, 0.420, 0.921), (0.795, 0.610, 0.928),
      (0.780, 0.860, 0.940), (0.770, 0.940, 0.945), (0.757, 1.015, 0.950), (0.742, 1.090, 0.955), (0.726, 1.160, 0.960), (0.708, 1.232, 0.965),
      (0.689, 1.305, 0.970), (0.668, 1.378, 0.974), (0.646, 1.452, 0.978), (0.622, 1.528, 0.981), (0.596, 1.605, 0.983), (0.566, 1.680, 0.985)]


def build_top(G):
    gh, shelf = [], []
    for k in range(18):
        (yc, zc), rail, belt = GC[k], V(GR[k]), V(GB[k])
        col = []
        for t in TQ:
            p = V((rail.x * t, lerp(yc, rail.y, t ** 2), lerp(zc, rail.z, t ** 2.3)))
            col.append(p)
        dip = {4: 0.6, 5: 1, 6: 1, 7: 0.7}.get(k, 0) * 0.016  # the channel down the roof's middle
        for j in (0, 1, 2):
            col[j].z -= dip
        ln = max((belt - rail).length, 1e-6)
        for s in (min(0.032 / ln, 0.28), max(1 - 0.026 / ln, 0.76), 1):
            p = rail.lerp(belt, s)
            p.x += 0.05 * ln * 4 * s * (1 - s)
            col.append(p)
        gh.append(col)
        top = G[23 + k][0]
        mid = belt.lerp(top, 0.5) + Z * (0.010 + 0.020 * smooth((k - 7) / 6))
        shelf.append([belt, mid, top])
    hood = [[None] * 9 for _ in range(16)]
    front, side = [G[c][0] for c in range(9)], [G[8 + h][0] for h in range(16)]
    cowl = gh[0][:7] + [shelf[0][1], shelf[0][2]]
    zc = pchip([-2.085, -1.98, -1.80, -1.60, -1.375, -1.0, -0.60], [0.660, 0.700, 0.752, 0.794, 0.828, 0.870, 0.908])
    bump = [0.018, 0.020, 0.020, -0.010, -0.020, -0.026, -0.018, -0.004, 0]
    for h in range(16):
        v = (side[h].y - side[0].y) / (side[15].y - side[0].y)
        yc = lerp(front[0].y, cowl[0].y, v)
        mid = V((0, yc, zc(yc)))
        for q in range(9):
            if h in (0, 15) or q == 8:
                hood[h][q] = front[q] if h == 0 else cowl[q] if h == 15 else side[h]
                continue
            u = lerp(front[q].x / front[8].x, cowl[q].x / cowl[8].x, v)
            p = front[q] * (1 - v) + cowl[q] * v + mid * (1 - u) + side[h] * u
            p -= front[0] * ((1 - u) * (1 - v)) + front[8] * (u * (1 - v)) + cowl[0] * ((1 - u) * v) + cowl[8] * (u * v)
            p.x = max(p.x, 0) if q else 0
            p.z += bump[q] * smooth(v / 0.35) * (1 - 0.75 * smooth((v - 0.72) / 0.28))
            hood[h][q] = p
    deck = [gh[17][:7] + shelf[17][1:], [], [G[T(c)][0] for c in range(9)]]
    for q in range(9):
        p = deck[0][q].lerp(deck[2][q], 0.5) + Z * 0.004
        deck[1].append(G[41][0] if q == 8 else p)
    return hood, shelf, gh, deck


class Shell:
    """The grids, their cells (a face each, until an opening takes it) and bilinear points on them."""

    def __init__(self):
        g = build_ring()
        hood, shelf, gh, deck = build_top(g)
        self.g = {"ring": g, "hood": hood, "gh": gh, "deck": deck, "shelf": shelf}
        self.cells = {}
        for n, p in self.g.items():
            for i in range(len(p) - 1):
                for j in range(len(p[0]) - 1):
                    q = [p[i][j], p[i][j + 1], p[i + 1][j + 1], p[i + 1][j]]
                    self.cells[n, i, j] = q
        self.all = dict(self.cells)
        self.glass, self.hulls = set(), []

    def keys(self, patch, i, j):
        """The cells of patch between lines i = (first, last) and j = (first, last) that are still there."""
        return [k for k in ((patch, a, b) for a in range(*i) for b in range(*j)) if k in self.cells]

    def at(self, patch, i, j, off=0.0):
        """The point at fractional grid coordinates, `off` metres out of the surface."""
        p = self.g[patch]
        a, b = min(max(int(i), 0), len(p) - 2), min(max(int(j), 0), len(p[0]) - 2)
        u, v = i - a, j - b
        q = (p[a][b], p[a + 1][b], p[a + 1][b + 1], p[a][b + 1])
        pt = (q[0] * (1 - u) + q[1] * u) * (1 - v) + (q[3] * (1 - u) + q[2] * u) * v
        if off:
            du, dv = (q[1] - q[0]) * (1 - v) + (q[2] - q[3]) * v, (q[3] - q[0]) * (1 - u) + (q[2] - q[1]) * u
            pt = pt + dv.cross(du).normalized() * off
        return pt

    def line(self, patch, pts, step=0.25):
        """A polyline over the surface through grid coordinates."""
        out = []
        for (a, b), (c, d) in zip(pts, pts[1:]):
            n = max(1, math.ceil(max(abs(c - a), abs(d - b)) / step))
            out += [self.at(patch, lerp(a, c, t / n), lerp(b, d, t / n)) for t in range(n)]
        return out + [self.at(patch, *pts[-1])]

    def recess(self, keys, steps, floor, cover=None):
        """Takes cells out of the shell and sinks them: steps of (width, depth, part, mat, tag) are the walls, floor = (part, mat,
        tag). cover = (part, mat, tag, depth): a pane over the hole."""
        bm = bmesh.new()
        for k in keys:
            q = self.cells.pop(k)
            for s in (1, -1):
                pts = [V((p.x * s, p.y, p.z)) for p in (q if s > 0 else q[::-1])]
                pts = [p for i, p in enumerate(pts) if (p - pts[i - 1]).length > 1e-6]
                bm.faces.new([bm.verts.new(p) for p in pts])
            if cover:
                cover[0].face([self.sink(k, i, -cover[3]) for i in range(4)], *cover[1:3])
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
        bm.normal_update()
        faces = bm.faces[:]

        def emit(fs, part, mat, tag):
            for f in fs:
                if f.calc_center_median().x > 1e-6:
                    part.face([v.co.copy() for v in f.verts], mat, tag)
        for w, d, part, mat, tag in steps:
            r = bmesh.ops.inset_region(bm, faces=faces, thickness=w, depth=-d, use_boundary=True, use_even_offset=True)
            bm.normal_update()
            emit(r["faces"], part, mat, tag)
        emit(faces, *floor)
        out = [(f.calc_center_median(), f.normal.copy()) for f in faces if f.calc_center_median().x > 0]
        bm.free()
        return out

    def sink(self, key, i, off):
        """Corner i of a cell, moved along the shell's smooth normal there."""
        n, a, b = key
        a, b = [(a, b), (a, b + 1), (a + 1, b + 1), (a + 1, b)][i]
        return self.g[n][a][b] + self.normal(n, a, b) * off

    def normal(self, n, a, b):
        p = self.g[n]
        u = p[min(a + 1, len(p) - 1)][b] - p[max(a - 1, 0)][b]
        v = p[a][min(b + 1, len(p[0]) - 1)] - p[a][max(b - 1, 0)]
        d = v.cross(u)
        if p[a][b].x < 1e-6:
            d.x = 0
        return d.normalized()

    def strip(self, part, patch, pts, face, back, mat, tag=0, cap=True):
        """A bar laid on the surface: pts = (i, j0, j1) along it, or (i0, j0, i1, j1) where it is cut askew; its face `face`
        metres out, its sides down to `back`."""
        pts = [p if len(p) == 4 else (p[0], p[1], p[0], p[2]) for p in pts]
        rows = [[self.at(patch, i, j, o) for i, j, o in ((i0, j0, back), (i0, j0, face), (i1, j1, face), (i1, j1, back))] for i0, j0, i1, j1 in pts]
        mid = sum((p for r in rows for p in r), V()) / (4 * len(rows))
        n = (rows[0][2] - rows[0][1]).cross(rows[1][1] - rows[0][1])
        ref = rows[0][1] - rows[0][0]
        flip = n.dot(ref) < 0
        for a, b in zip(rows, rows[1:]):
            for j in range(3):
                q = [a[j], a[j + 1], b[j + 1], b[j]]
                part.face(q[::-1] if flip else q, mat, tag)
        if cap:
            for r in (rows[0], rows[-1]):
                c = sum(r, V()) / 4
                if c.x > 1e-4:
                    part.face(r, mat, tag, out=mid)


# ---------------------------------------------------------------- everything on the shell
def openings(S, P):
    """Cuts the shell's openings and fills them. P: the parts by name."""
    t, g, lf, lr = P["Trim"], P["Glass"], P["Front"], P["Rear"]
    # three inlets in the nose
    for i in ((0, 3), (5, 7)):
        S.recess(S.keys("ring", i, (4, 7)), [(0.016, 0.010, t, GRAPH, T_FRAME), (0.010, 0.085, t, DARK, 0)], (t, DARK, T_GRILLE))
    S.strip(t, "ring", [(5.85, 4.15, 6.85), (6.0, 4.15, 6.85), (6.12, 4.15, 6.85)], -0.030, -0.09, GRAPH)
    # headlights: wedge bucket, two lenses, the double slash, a clear cover
    S.recess(S.keys("ring", (5, 10), (1, 3)), [(0.010, 0.006, t, GRAPH, T_FRAME), (0.008, 0.052, t, DARK, 0)], (t, DARK, 0), (g, LENS, 0, 0.004))
    for c, r, rad in ((7.25, 2.02, 0.034), (6.40, 2.10, 0.028)):
        p, q = S.at("ring", c, r, -0.052), S.at("ring", c, r, -0.02)
        d = (q - p).normalized()
        lathe(t, q - d * 0.004, d, [(rad, 0.0), (rad + 0.010, 0.004), (rad + 0.010, -0.045)], 12, METAL)
        lathe(lf, q - d * 0.004, d, [(0, 0.006), (rad * 0.7, 0.002), (rad, -0.004)], 12, LENS)
    def col(y, j, a=5.0, b=13.0):
        for _ in range(30):
            a, b = ((a + b) / 2, b) if S.at("ring", (a + b) / 2, j).y < y else (a, (a + b) / 2)
        return a
    on = lambda y, j, o=0.0: S.at("ring", col(y, j), j, o)  # noqa: E731
    up, w = on(-1.800, 1.55) - on(-1.836, 2.65), (on(-1.805, 2.1) - on(-1.831, 2.1)) / 2
    n = up.cross(w).normalized()
    n = n if n.x > 0 else -n
    for m in (on(-1.868, 2.1, -0.026), on(-1.815, 2.1, -0.026)):  # the double slash: one shape twice, so parallel from everywhere
        loft(lf, [[m + up * 0.42 * a + w * b - n * d for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1))] for d in (0.008, 0)], LENS, outline=False)
    S.strip(lf, "ring", [(c, 2.70, 2.86) for c in (5.35, 6.0, 7.0, 7.62)], -0.030, -0.05, LENS)
    # hood vents beside the power dome, three slats each
    S.recess(S.keys("hood", (6, 11), (3, 5)), [(0.014, 0.004, t, GRAPH, T_FRAME), (0.006, 0.045, t, DARK, 0)], (t, DARK, 0))
    for h in (7.15, 8.45, 9.75):
        S.strip(t, "hood", [(h - 0.38, 3.2, 4.82), (h + 0.12, 3.2, 4.82), (h + 0.42, 3.2, 4.82)], -0.004, -0.04, GRAPH)
    # double vent behind the front wheel: two slots, a blade between them
    S.recess(S.keys("ring", (A(12), A(13) + 1), (3, 4)) , [(0.010, 0.004, t, GRAPH, T_FRAME), (0.006, 0.05, t, DARK, 0)], (t, DARK, T_GRILLE))
    S.recess(S.keys("ring", (A(12), A(13) + 1), (4, 5)), [(0.010, 0.004, t, GRAPH, T_FRAME), (0.006, 0.05, t, DARK, 0)], (t, DARK, T_GRILLE))
    # slim intake on the rear fender's upper edge
    S.recess(S.keys("shelf", (9, 14), (1, 2)), [(0.008, 0.003, t, GRAPH, T_FRAME), (0.006, 0.03, t, DARK, 0)], (t, DARK, T_GRILLE))
    # tail: one wide black panel with the light bar
    S.recess(S.keys("ring", (B(12), T(0)), (1, 3)), [(0.010, 0.006, t, GRAPH, T_FRAME), (0.006, 0.035, t, DARK, 0)], (t, PANEL, 0))
    S.strip(lr, "ring", [(T(c), 1.74, 2.22) for c in range(7)], -0.016, -0.036, LENS, cap=False)
    for j0, j1, e0, e1 in ((1.62, 1.86, 1.26, 1.50), (2.10, 2.34, 2.50, 2.74)):  # the bar forks at its end
        S.strip(lr, "ring", [(T(6), j0 + 0.12, j1) if j0 < 1.9 else (T(6), j0, j1 - 0.12), (T(7), lerp(j0, e0, 0.6), lerp(j1, e1, 0.6)),
                             (T(8), e0, e1), (T(8.75), e0 + 0.02, e1 - 0.02)], -0.014, -0.036, LENS)
    # a plain pocket in the bumper (no plate, no lettering)
    S.recess(S.keys("ring", (T(2), T(0)), (4, 5)), [(0.010, 0.004, t, GRAPH, T_FRAME), (0.010, 0.024, t, DARK, 0)], (t, DARK, T_GRILLE))
    # a slot behind the rear wheel, a reflector in the bumper's corner
    S.recess(S.keys("ring", (T(8), T(7)), (4, 6)), [(0.014, 0.005, t, GRAPH, T_FRAME), (0.006, 0.03, t, DARK, 0)], (t, DARK, T_GRILLE))
    S.strip(lr, "ring", [(T(c), 5.40, 5.75) for c in (6.6, 6.0, 5.6)], 0.010, -0.004, LENS)
    # glass: windscreen, rear window, door glass; a louvred black panel where the quarter window would be
    frame = lambda w: [(w, 0.004, t, GRAPH, T_FRAME), (0.004, 0.010, t, DARK, 0)]  # noqa: E731
    for keys, w in ((S.keys("gh", (0, 3), (0, 5)), 0.020), (S.keys("gh", (8, 17), (0, 5)), 0.020), (S.keys("gh", (1, 7), (7, 8)), 0.010)):
        S.glass |= set(keys)
        S.recess(keys, frame(w), (g, GLASS, 0))
    k = S.keys("gh", (7, 13), (7, 8))
    S.recess(k, [(0.008, 0.003, t, GRAPH, T_FRAME), (0.004, 0.016, t, DARK, 0)], (t, DARK, 0))
    for i in (7.75, 8.85, 9.95, 11.05):
        S.strip(t, "gh", [(i - 0.30, 7.1, 7.9), (i + 0.22, 7.1, 7.9)], 0.004, -0.018, GRAPH)
    # the diffuser's opening
    for kk in S.keys("ring", (T(5), T(0)), (6, 10)):
        S.cells.pop(kk)


def emit_shell(S, body):
    for (n, i, j), q in S.cells.items():
        pts = [p for a, p in enumerate(q) if (p - q[a - 1]).length > 1e-6]
        if len(pts) > 2:
            body.face(pts, RED, 0)


def lower(S, P):
    """Splitter, skirts, wheel wells, floor, diffuser, exhausts."""
    t = P["Trim"]
    ring = S.g["ring"]

    def out(c):
        a, b = ring[max(c - 1, 0)][9], ring[min(c + 1, 50)][9]
        d = V((b.y - a.y, -(b.x - a.x), 0))
        if ring[c][9].x < 1e-6:
            d.x = 0
        return d.normalized()
    # front splitter
    rows = []
    for c in range(0, 9):
        p, n = ring[c][9], out(c)
        n = n if n.y < 0 or c > 6 else -n
        w = 0.0375 if c < 8 else 0.030
        rows.append([p - n * 0.03 + Z * 0.012, p + n * w - Z * 0.012, p + n * w - Z * 0.036, p - n * 0.16 - Z * 0.036])
    S.hulls.append(strip_quads(t, rows, GRAPH, end=True))
    for c in (6.35, 7.5):  # winglets
        p = S.at("ring", c, 9) + (S.at("ring", c, 9, 0.02) - S.at("ring", c, 9))
        n = V((S.at("ring", c, 8.5, 1) - S.at("ring", c, 8.5)).to_2d().to_3d()).normalized()
        along = V((-n.y, n.x, 0))
        base = V((p.x, p.y, 0.132))
        prof = [(-0.02, 0), (0.026, 0), (0.026, 0.060), (0.018, 0.135), (-0.02, 0.165)]
        loft(t, [[base + n * a + Z * b + along * s for a, b in prof] for s in (-0.011, 0.011)], GRAPH, outline=False)
    # side skirt
    rows = []
    for c in range(A(13), B(0) + 1):
        p = ring[c][9] + V((0, {A(13): -0.005, B(0): 0.005}.get(c, 0), 0))  # its ends stand proud of the arch
        w = 0.016 if A(13) < c < B(0) else 0.004
        rows.append([p + V((-0.02, 0, 0.010)), p + V((w, 0, -0.004)), p + V((w, 0, -0.036)), p + V((-0.10, 0, -0.036))])
    S.hulls.append(strip_quads(t, rows, GRAPH, end=True, start=True))
    # wheel wells
    for first, depth in ((A(0), 0.50), (B(0), 0.50)):
        pts = [ring[first + k][10] for k in range(14)]
        for p, q in zip(pts, pts[1:]):
            t.face([p, q, V((depth, q.y, q.z)), V((depth, p.y, p.z))][::-1], DARK)
        mid = V((depth, sum(p.y for p in pts) / 14, 0.22))
        for p, q in zip(pts, pts[1:]):
            t.face([V((depth, p.y, p.z)), V((depth, q.y, q.z)), mid], DARK, out=V((-9, 0, 0.3)))
    # floor
    for x0, x1, y0, y1 in ((0, 0.505, -2.05, 1.80), (0.505, 0.865, -1.0, 0.97)):
        t.face([(x0, y0, 0.152), (x1, y0, 0.152), (x1, y1, 0.152), (x0, y1, 0.152)], DARK, out=V((0, 0, 9)))
    # diffuser: a ramp under the bumper, side walls, two fins per side
    cols = [T(c) for c in (0, 1, 2, 3, 4, 5)]
    rows = []
    for c in cols:
        p = ring[c][6]
        rows.append([p, V((p.x, p.y - 0.030, p.z - 0.004)), V((p.x * 1.02, p.y - 0.045, 0.395)), V((p.x * 1.05, 2.07, 0.300)), V((p.x * 1.03, 1.70, 0.150))])
    strip_quads(t, rows, DARK, tag=T_DIFF, flip=True)
    c = T(5)
    for j in range(6, 9):
        a, b = ring[c][j], ring[c][j + 1]
        t.face([a, b, V((b.x - 0.02, b.y - 0.30, b.z)), V((a.x - 0.02, a.y - 0.30, a.z))], GRAPH, out=V((5, 2, 0.3)))
    for x in (0.130, 0.350):
        prism(t, [(2.232, 0.445), (2.262, 0.330), (2.262, 0.235), (2.215, 0.128), (1.78, 0.128), (1.78, 0.180), (2.04, 0.295), (2.14, 0.445)], "x",
              x - 0.017, x + 0.017, GRAPH, outline=False)
    for x in (0.478, 0.600):
        lathe(t, V((x, 2.262, 0.345)), Y, [(0, -0.10), (0.041, -0.10), (0.041, -0.006), (0.048, 0), (0.057, -0.006), (0.057, -0.16)], 12,
              [DARK, DARK, METAL, METAL, METAL])


def strip_quads(part, rows, mat, tag=0, start=False, end=False, flip=False):
    """Joins polylines of equal length (open section); returns their points and faces, for the outline."""
    n, fs = len(rows[0]), []
    for a in range(len(rows) - 1):
        for j in range(n - 1):
            f = [a * n + j, a * n + j + 1, (a + 1) * n + j + 1, (a + 1) * n + j]
            fs.append(f[::-1] if flip else f)
    co = [p for r in rows for p in r]
    for f in fs:
        part.face([co[i] for i in f], mat, tag)
    mid = sum(co, V()) / len(co)
    for on, r in ((start, rows[0]), (end, rows[-1])):
        if on:
            part.face(r, mat, tag, out=mid)
    return co, fs


def fittings(S, P):
    """Mirrors, ducktail, handles, side markers, wipers."""
    b, t, m = P["Body"], P["Trim"], P["Marker"]
    # ducktail along the deck's rear edge
    d = S.g["deck"]
    rows = []
    for q in range(9):
        e, f = d[2][q], d[0][q].lerp(d[2][q], lerp(0.42, 0.62, smooth(q / 8)))
        k = 0.06 + 0.94 * (1 - smooth((q - 3) / 4.6))
        n = V((0.45 * smooth(q / 8), 1, 0)).normalized()
        rows.append([e + n * 0.002 - Z * (0.004 + 0.024 * k), e + n * (0.004 + 0.040 * k) + Z * (0.002 + 0.052 * k),
                     e - n * (0.010 - 0.036 * k) + Z * (0.006 + 0.062 * k), f + Z * 0.009, f - Z * 0.02])
    co, fs = strip_quads(b, rows, GRAPH, end=True)
    S.hulls.append((co, fs[:24]))  # its thin ends go without a line
    # mirror: a chunky angular shell on a dark arm
    def ring_(x, y0, y1, z0, z1):
        return [V((x, y0, lerp(z0, z1, 0.40))), V((x, y0 + 0.045, z1)), V((x, y1, z1 - 0.004)), V((x, y1, z0)), V((x, y0 + 0.050, z0))]
    loft(b, [ring_(0.876, -0.315, -0.180, 0.950, 1.030), ring_(0.970, -0.330, -0.172, 0.938, 1.056), ring_(1.036, -0.275, -0.185, 0.962, 1.040)],
         RED, bev=0.006)
    t.face([(0.890, -0.169, 0.962), (0.890, -0.169, 1.020), (0.966, -0.162, 1.042), (0.966, -0.162, 0.952)], METAL, out=V((0.93, -0.3, 1)))
    t.face([(0.966, -0.162, 0.952), (0.966, -0.162, 1.042), (1.022, -0.173, 1.028), (1.022, -0.173, 0.974)], METAL, out=V((0.96, -0.3, 1)))
    loft(t, [[V((x, y, z)) for y, z in s] for x, s in ((0.775, ((-0.31, 0.890), (-0.19, 0.890), (-0.19, 0.955), (-0.28, 0.955))),
                                                     (0.905, ((-0.285, 0.950), (-0.205, 0.950), (-0.205, 0.985), (-0.275, 0.985))))], GRAPH, outline=False)
    # handle, side marker, wiper
    S.strip(t, "ring", [(D(6) - 0.35, 2.30, 2.75), (D(6) + 0.2, 2.25, 2.80), (D(7) - 0.35, 2.30, 2.75)], 0.014, -0.004, GRAPH)
    S.strip(m, "ring", [(A(0) + 0.20, 4.2, 7.2), (A(0) + 0.82, 4.2, 7.2)], 0.014, -0.004, LENS)
    for a, c in (((0.04, -0.560, 0.930), (0.56, -0.420, 0.965)),):
        a, c = V(a), V(c)
        obox(t, (a + c) / 2, (c - a, V((0, -0.4, 1)), (c - a).cross(V((0, -0.4, 1)))), ((c - a).length / 2, 0.008, 0.011), DARK, outline=False)


# ---------------------------------------------------------------- cabin
def interior(S, I, W):
    """I: mirrored half, W: what only the left side has (wheel, binnacle)."""
    f = I.face
    gh = S.g["gh"]
    f([(0, -0.50, 0.215), (0.76, -0.50, 0.215), (0.76, 0.86, 0.215), (0, 0.86, 0.215)], DARK, out=V((0, 0, 0)))
    prism(I, [(0, 0.21), (0.135, 0.21), (0.115, 0.50), (0, 0.515)], "y", -0.30, 0.84, SEAT)  # tunnel
    box(I, (0, 0.085), (0.30, 0.66), (0.49, 0.555), GRAPH)  # armrest
    box(I, (0, 0.020), (0.07, 0.11), (0.50, 0.60), METAL)  # gear lever
    # dashboard
    prof = [(-0.46, 0.865), (-0.14, 0.850), (-0.06, 0.800), (-0.09, 0.700), (-0.20, 0.585), (-0.46, 0.50)]
    loft(I, [[V((x, y + dy, z)) for y, z in prof] for x, dy in ((0, 0.015), (0.40, 0.0), (0.745, 0.03))], SEAT, bev=0)
    prism(I, [(-0.075, 0.700), (-0.030, 0.845), (-0.055, 0.852), (-0.105, 0.70)], "x", 0, 0.115, GRAPH)  # screen
    f([(0, -0.0665, 0.715), (0.102, -0.0665, 0.715), (0.102, -0.0245, 0.836), (0, -0.0245, 0.836)], SCREEN, out=V((0, -0.3, 0.8)))
    # seat: cushion, backrest with bolsters, headrest
    x = 0.395
    prism(I, [(-0.02, 0.22), (-0.02, 0.36), (0.05, 0.395), (0.50, 0.34), (0.52, 0.22)], "x", x - 0.165, x + 0.165, SEAT, tag=T_SEAT, bev=0.012)
    prism(I, [(0.40, 0.30), (0.60, 0.94), (0.70, 0.96), (0.66, 0.70), (0.58, 0.30)], "x", x - 0.165, x + 0.165, SEAT, tag=T_SEAT, bev=0.012)
    prism(I, [(0.625, 0.955), (0.655, 1.075), (0.715, 1.085), (0.715, 0.955)], "x", x - 0.105, x + 0.105, SEAT, bev=0.012)
    for s in (-1, 1):
        a, b = sorted((x + s * 0.165, x + s * 0.235))
        prism(I, [(0.02, 0.23), (0.04, 0.42), (0.40, 0.44), (0.50, 0.30), (0.50, 0.23)], "x", a, b, ACCENT)
        prism(I, [(0.38, 0.38), (0.50, 0.82), (0.60, 0.93), (0.68, 0.93), (0.64, 0.66), (0.54, 0.38)], "x", a, b, ACCENT)
    # door card, rear bulkhead, parcel shelf, headliner
    pts = [gh[k][9] + V((-0.030, 0, -0.012)) for k in (0, 2, 4, 6)]
    for a, b in zip(pts, pts[1:]):
        lo = [V((0.755, p.y, 0.21)) for p in (a, b)]
        f([a, b, lo[1], lo[0]], SEAT, out=V((5, 0, 0.5)))
    box(I, (0.70, 0.775), (-0.02, 0.62), (0.60, 0.68), ACCENT)
    f([(0, 0.86, 0.21), (0.76, 0.86, 0.21), (0.745, 0.86, 0.925), (0, 0.86, 0.925)], SEAT, out=V((0, 2, 0.5)))
    f([(0, 0.86, 0.925), (0.745, 0.86, 0.925), (0.53, 1.60, 0.955), (0, 1.76, 0.955)], DARK, out=V((0, 1.2, 0)))
    for k in range(3, 8):
        for q in (0, 3, 5):
            r = {0: 3, 3: 5, 5: 6}[q]
            a = [gh[k][q], gh[k][r], gh[k + 1][r], gh[k + 1][q]]
            f([p - Z * 0.030 - X * min(0.02, p.x) for p in a], DARK, out=V((0, 0.6, 2)))
    # steering wheel and binnacle: the left side only
    c, d = V((x, 0.085, 0.725)), V((0, 1, 0.42)).normalized()
    u, v = X, d.cross(X).normalized()
    n, rr, r0 = 12, 0.158, 0.019
    rows = []
    for k in range(n):
        a = 2 * math.pi * k / n
        e = u * math.cos(a) + v * math.sin(a) * 0.92
        rows.append([W.bm.verts.new(c + e * rr + (e * math.cos(b) + d * math.sin(b)) * r0) for b in (math.pi / 4 + k2 * math.pi / 2 for k2 in range(4))])
    for k in range(n):
        p, q = rows[k], rows[(k + 1) % n]
        for j in range(4):
            fc = W.bm.faces.new((p[j], q[j], q[(j + 1) % 4], p[(j + 1) % 4]))
            fc[W.lm] = ACCENT if k == n // 4 else GRAPH
    obox(W, c, (u, v, d), (0.052, 0.045, 0.022), GRAPH)
    for e, h in ((u, 0.05), (-u, 0.05)):
        obox(W, c + e * 0.10, (e, e.cross(d), d), (0.055, 0.020, 0.010), METAL)
    obox(W, c - v * 0.09 * (1 if v.z > 0 else -1), (v, u, d), (0.055, 0.020, 0.010), METAL)
    obox(W, c - d * 0.13, (d, u, v), (0.11, 0.028, 0.028), GRAPH)
    prism(W, [(-0.20, 0.82), (-0.16, 0.905), (-0.05, 0.895), (-0.055, 0.80)], "x", x - 0.15, x + 0.15, GRAPH)


# ---------------------------------------------------------------- wheels, calipers
def wheel():
    """One wheel round X, its outer face towards +X, at the origin; front width (the rear one is stretched inwards)."""
    P = Part("w_wheel")
    n, w = 24, WHEEL_W / 2
    tyre = [(0.270, w - 0.014), (0.306, w), (0.334, w - 0.012), (R, w - 0.040), (R, -w + 0.040), (0.334, -w + 0.012), (0.306, -w), (0.258, -w + 0.015)]
    lathe(P, V(), X, tyre, n, RUBBER, [T_SIDEWALL, T_SIDEWALL, T_SIDEWALL, T_TREAD, T_SIDEWALL, T_SIDEWALL, T_SIDEWALL])
    lathe(P, V(), X, [(0.246, w - 0.044), (0.255, w - 0.008), (0.272, w - 0.008)], n, RIM, T_SPOKE)
    # barrel (seen from inside), closed at its back
    barrel = [(0.246, w - 0.044), (0.240, -w + 0.030)]
    rows = []
    for r, t in barrel:
        rows.append([P.bm.verts.new((t, r * math.cos(a), r * math.sin(a))) for a in (2 * math.pi * (k + 0.5) / n for k in range(n))])
    for k in range(n):
        f = P.bm.faces.new((rows[0][k], rows[0][(k + 1) % n], rows[1][(k + 1) % n], rows[1][k]))
        f.normal_update()
        c = f.calc_center_median()
        if f.normal.dot(V((0, c.y, c.z))) > 0:
            f.normal_flip()
        f[P.lm] = DARK
    lathe(P, V(), X, [(0, -w + 0.030), (0.240, -w + 0.030)], n, DARK)
    # brake disc
    lathe(P, V(), X, [(0.060, -0.004), (0.200, -0.004), (0.200, -0.026)], n, DISC, [T_DISC, 0])
    # hub and cap: smooth, no badge
    lathe(P, V(), X, [(0, 0.072), (0.026, 0.070), (0.040, 0.060), (0.062, 0.052), (0.066, -0.004)], 10, [METAL, METAL, RIM, RIM], T_HUB)
    # five Y spokes, concave: deep at the hub, out at the rim
    for k in range(5):
        a = 2 * math.pi * k / 5 + math.pi / 2
        e, s = V((0, math.cos(a), math.sin(a))), V((0, -math.sin(a), math.cos(a)))

        def sec(r, off, half, face, back):
            c = e * r + s * off
            return [c - s * half + X * back, c + s * half + X * back, c + s * half * 0.72 + X * face, c - s * half * 0.72 + X * face]

        def beam(a0, b0, caps):
            vs = [[P.bm.verts.new(p) for p in r_] for r_ in (a0, b0)]
            m0 = sum((a0 + b0), V()) / 8
            for j in (1, 2, 3):
                f = P.bm.faces.new((vs[0][j], vs[0][(j + 1) % 4], vs[1][(j + 1) % 4], vs[1][j]))
                f.normal_update()
                if f.normal.dot(f.calc_center_median() - m0) < 0:
                    f.normal_flip()
                f[P.lm], f[P.lt] = RIM, T_SPOKE
        hub, fork = sec(0.045, 0, 0.027, 0.048, 0.016), sec(0.132, 0, 0.032, 0.060, 0.026)
        beam(hub, fork, False)
        for d in (1, -1):
            beam(sec(0.124, d * 0.016, 0.021, 0.0612, 0.026), sec(0.246, d * 0.074, 0.019, w - 0.016, w - 0.066), False)
    return P


def caliper():
    """Over the disc's rear, in the wheel's own frame (outer face +X)."""
    P = Part("w_caliper")
    n, lo, hi = 5, math.radians(-38), math.radians(38)
    rows = []
    for k in range(n + 1):
        a = lerp(lo, hi, k / n)
        e = V((0, math.cos(a), math.sin(a)))
        rows.append([e * r + X * t for r, t in ((0.130, 0.004), (0.138, 0.012), (0.212, 0.012), (0.226, 0.000), (0.226, -0.056), (0.130, -0.056))])
    loft(P, rows, CALIPER, bev=0.0)
    return P


# ---------------------------------------------------------------- outline
def hull(S, body, t=0.019):
    """The inverted hull's left half: the uncut shell without its windows, pushed out along its smooth normals, inside out."""
    bm = bmesh.new()
    skip = {k for k in S.glass if not (k[1] in (2, 8, 9) and k[2] < 6)}  # the roof's front and rear edges keep their line
    hold = bm.faces.layers.int.new("hold")  # 1: its open edges stay on the surface, 2: they dip under the glass
    for k, q in S.all.items():
        if k[0] == "ring" and k[2] in (6, 7) and (A(0) <= k[1] < A(13) or B(0) <= k[1] < B(13)):  # over the arch's flange in one face
            if k[2] == 7:
                continue
            g = S.g["ring"]
            q = [q[0], g[k[1]][8], g[k[1] + 1][8], q[3]]
        if k in skip or (k[0] == "ring" and k not in S.cells and k[2] >= 6 and k[1] >= T(5)):
            continue
        for s in (1, -1):
            pts = [V((p.x * s, p.y, p.z)) for p in (q if s > 0 else q[::-1])]
            pts = [p for i, p in enumerate(pts) if (p - pts[i - 1]).length > 1e-6]
            if len(pts) > 2:
                f = bm.faces.new([bm.verts.new(p) for p in pts])
                f[hold] = 2 if k in S.glass else int(k[0] == "ring" and k[2] == 9)
    for co, fs in S.hulls + [(v, f) for v, f, _ in body.solids]:
        for s in (1, -1):
            vs = [bm.verts.new((p.x * s, p.y, p.z)) for p in co]
            for f in fs:
                bm.faces.new([vs[i] for i in (f if s > 0 else f[::-1])])[hold] = 1
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bm.normal_update()
    move = {}
    for v in bm.verts:
        N = np.array([f.normal[:] for f in v.link_faces])
        d = V(np.linalg.lstsq(N, np.full(len(N), t), rcond=0.2)[0])
        move[v] = d * min(1, 1.3 * t / max(d.length, 1e-9))
        ends = [e.link_faces[0][hold] for e in v.link_edges if e.is_boundary]
        if ends and all(h == 2 for h in ends):
            move[v] = move[v] * -1.2
        elif 1 in ends:
            move[v] = V()
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()
    for _ in range(12):
        for f in bm.faces:
            a, b, c = (v.co + move[v] for v in f.verts)
            n = (b - a).cross(c - a)
            if n.dot(f.normal) < 0.35 * n.length:
                for v in f.verts:
                    move[v] = move[v] * 0.7
    for v, d in move.items():
        v.co += d
        v.co.z = max(v.co.z, 0.075)
    bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-7], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for lp in f.loops:
            lp[uv].uv = (0.5, 0.5)
    return bm


class Normals:
    """The uncut shell's corner normals. An opening must not bend the shading round it: whatever was cut takes these over."""

    def __init__(self, S):
        P = Part("uncut")
        for q in S.all.values():
            for s in (1, -1):
                pts = [V((p.x * s, p.y, p.z)) for p in (q if s > 0 else q[::-1])]
                pts = [p for i, p in enumerate(pts) if (p - pts[i - 1]).length > 1e-6]
                if len(pts) > 2:
                    P.face(pts, RED)
        o = to_object(P, bpy.context.scene.collection, [])
        me = o.data
        me.attributes.remove(me.attributes["custom_normal"])
        key = lambda p: (round(abs(p.x), 3), round(p.y, 3), round(p.z, 3))  # noqa: E731
        bm = bmesh.new()
        bm.from_mesh(me)
        ang = {frozenset(key(v.co) for v in e.verts): math.degrees(e.calc_face_angle(0)) for e in bm.edges}
        lines = {}
        for (n, i, j), q in S.all.items():
            for a, b, r in ((q[0], q[3], j), (q[1], q[2], j + 1)):
                if n == "ring" and r in (7, 8) and not A(0) <= i < B(13):
                    continue  # the bumpers are round there
                lines.setdefault((n, r), set()).add(frozenset((key(a), key(b))))
        crease = set()
        for (n, r), es in lines.items():
            if r in (1, 2, 6, 7, 8, 9) if n == "ring" else max(ang.get(e, 0) for e in es) > 38 and (n, r) != ("shelf", 2):
                crease |= es
        for e in bm.edges:
            k = frozenset(key(v.co) for v in e.verts)
            e.smooth = not (k in crease or ang[k] > 50)
        bm.to_mesh(me)
        bm.free()
        select([o])
        o.modifiers.new("WN", "WEIGHTED_NORMAL").keep_sharp = True
        bpy.ops.object.modifier_apply(modifier="WN")
        self.at = {}
        for p in o.data.polygons:
            for i in p.loop_indices:
                co = o.data.vertices[o.data.loops[i].vertex_index].co
                self.at.setdefault(tuple(round(c, 3) for c in co), []).append((p.normal.copy(), o.data.corner_normals[i].vector.copy()))
        bpy.data.objects.remove(o)

    def give(self, me):
        out = [c.vector.copy() for c in me.corner_normals]
        for p in me.polygons:
            for i in p.loop_indices:
                co = me.vertices[me.loops[i].vertex_index].co
                for n, c in self.at.get(tuple(round(v, 3) for v in co), ()):
                    if n.dot(p.normal) > 0.9999:
                        out[i] = c
                        break
        me.normals_split_custom_set(out)


def build():
    S = Shell()
    P = {"Body": Part("Car_Body"), "Trim": Part("Car_Trim_Vents"), "Glass": Part("Car_Glass"), "Front": Part("Car_Lights_Front"),
         "Rear": Part("Car_Lights_Rear"), "Marker": Part("Car_SideMarkers"), "Interior": Part("Car_Interior_Simple"), "Steer": Part("w_steer")}
    openings(S, P)
    emit_shell(S, P["Body"])
    lower(S, P)
    fittings(S, P)
    interior(S, P["Interior"], P["Steer"])
    return S, P, wheel(), caliper()
