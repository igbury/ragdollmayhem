# Comic (cel-shaded) steel aircraft hangar with an empty interior for Roblox. Atlas, geometry and paint helpers come
# from assets/helipad/helipad.py.
#   blender -b --factory-startup -P assets/hangar/hangar.py            (-- norender: skip the previews)
# Writes next to this file: Hangar.fbx (textures embedded), Tex_Hangar_Panels/_Floor/_Trim.png, hangar.blend,
# preview_*.png. Asserts the whole checklist, on the scene and on the re-imported FBX.
# Axes: metres, +Z up, gate to -Y, floor at Z = 0, its middle at the origin. FBX is written in studs (1 stud = 0.28 m).
# What blocks (floor, walls, pillars, header, roof halves) is one convex solid per object; the rest only shows.
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "helipad"))
import helipad as H  # noqa: E402
from helipad import STUD, dots, hexc, over, tris  # noqa: E402

H.HERE = HERE
H.INK = INK = hexc("#111418")


def tone(s):
    """The game's grading turns blue greys navy: half of the colour goes, the brightness stays (helipad.py slate)."""
    c = hexc(s)
    return c + (c @ (0.3, 0.59, 0.11) - c) * 0.5


PANEL, PANEL_LO, PANEL_HI, PANEL_RIB = hexc("#E4E9EE"), hexc("#B9C4CF"), hexc("#F3F6F9"), hexc("#CDD5DD")
STEEL, STEEL_LO, STEEL_HI = tone("#6F7B87"), tone("#4E5964"), tone("#9CA8B3")
GRAPH, GRAPH_LO, GRAPH_HI = tone("#2A3038"), tone("#1D2228"), tone("#56616D")
GATE, GATE_LO, GATE_HI = tone("#87929D"), tone("#646F7A"), tone("#B0BAC4")
FLOOR, FLOOR_LO, FLOOR_HI, FLOOR_LINE = hexc("#B8C0C8"), hexc("#939DA8"), hexc("#C6CDD4"), hexc("#707A85")
RED, RED_LO, RED_HI = hexc("#D23A2C"), hexc("#9C2820"), hexc("#F0715F")
NEON = hexc("#FFF1CC")
S3, G3, D3, R3 = (STEEL, STEEL_LO, STEEL_HI), (GRAPH, GRAPH_LO, GRAPH_HI), (GATE, GATE_LO, GATE_HI), (RED, RED_LO, RED_HI)

# ---------------------------------------------------------------- layout (metres)
HX, HY, EAVE, RIDGE = 12.0, 13.0, 7.6, 9.4  # half width, half depth, the walls' height at the eaves and at the ridge
THICK, SLAB, ROOF, OVER = 0.35, 0.15, 0.30, 0.20
SLOPE = (RIDGE - EAVE) / HX
ROOF_V = ROOF * math.hypot(1, SLOPE)  # the roof's thickness measured vertically
IX, IY = HX - THICK, HY - THICK  # inner faces
GATE_X, GATE_Z = 10.5, 6.4
TILE, FTILE, STRIP = 4.2, 6.0, 6.4  # metres one texture covers: wall panels (four), floor (2 x 2 slabs), trim strips
FRAMES = [-11.9 + 4.76 * i for i in range(6)]
BRACED = (0, 3)  # the first bay and the last but one
GIRTS = (2.6, 4.4, 6.2)
PURLINS = (2.0, 4.0, 6.0, 8.0, 10.0)
PURLIN_H, RAFTER = 0.17, 0.45
KNEE_X, KNEE_D, BASE_D, HAUNCH_X = 10.95, 0.85, 0.42, 8.0
POSTS = (-7.2, -2.4, 2.4, 7.2)
LAMPS = [(x, y) for x in (-6.0, 0.0, 6.0) for y in (-9.3, -3.1, 3.1, 9.3)]
LAMP_N = 10
DOOR_L, DOOR_B = -10.35, 9.25  # y on the left wall, x on the back wall
DOOR_W, DOOR_H = 1.1, 2.25
LEAVES = 6
INK_W = 0.06
PPM = 1.0
SMOOTH = 40


def line(x):
    """The underside of the roof: what the walls and gables reach up to."""
    return RIDGE - SLOPE * abs(x)


def rtop(x):  # the rafters' top: the purlins lie between it and the roof
    return line(x) - PURLIN_H


# ---------------------------------------------------------------- textures
N = 1024
Y, X = np.mgrid[0:N, 0:N] + 0.5  # row 0 is the bottom


def cell(n):
    """Halftone cell (px) that repeats seamlessly over the texture's width."""
    return N / math.sqrt(2) / n


def wrap(d, period):
    return np.abs((d + period / 2) % period - period / 2)


def panels_texture():
    """Four sandwich panels across (seamless). Bottom quarter: the shade at the ground, top quarter: under the roof."""
    p = N / 4
    img = np.ones((N, N, 3)) * PANEL
    d = (X + p / 2) % p - p / 2  # px from the nearest seam, to its right positive
    img = over(img, PANEL_RIB, 0.5 + 13 - np.abs(d + 13))  # the groove's shaded lip, left of the seam
    img = over(img, PANEL_HI, 0.5 + 4 - np.abs(d - 7))
    for k in (1, 2, 3):  # shallow ribs
        e = (X - k * p / 4) % p
        e = np.minimum(e, p - e)
        img = over(img, PANEL_RIB, 1.6 - e + 0.5)
    c = cell(64)
    for h, full, end in ((Y, 104, 244), (N - Y, 84, 236)):
        g = np.clip(1 - (h - full) / (end - full), 0, 1)
        img = over(img, PANEL_LO, (dots(X, Y, c, 0.60 * g) * c + 0.5) * (g > 0))
        img = over(img, PANEL_LO, full - h + 0.5)
    sway = 1 + 0.16 * np.sin(Y / N * 2 * math.pi * 3 + np.round(X / p) * 1.7)
    return over(img, INK * 2.2, 2.9 * sway - np.abs(d) + 0.5)


def floor_texture():
    """2 x 2 slabs of 3 m: sharp joints, flat diagonal glints, a little hand drawn wear. Seamless both ways."""
    img = np.ones((N, N, 3)) * FLOOR
    half = N / 2
    sx, sy = X % half, Y % half  # px inside a slab
    k = (X // half + 2 * (Y // half)).astype(int)
    edge = np.minimum(np.minimum(sx, half - sx), np.minimum(sy, half - sy))
    u = (sx + 0.8 * sy)  # across the glints
    for slab, lo, hi in ((0, 300, 372), (0, 392, 410), (1, 470, 500), (2, 560, 650), (2, 668, 684), (3, 330, 352)):
        band = np.minimum(u - lo, hi - u)
        img = over(img, FLOOR_HI, np.minimum(np.minimum(band, edge - 26), (k == slab) * 9.0 - 4))
    c = cell(80)  # shade in each slab's lower right corner
    g = np.clip(1 - (np.hypot(half - sx, sy)) / 120, 0, 1)
    img = over(img, FLOOR_LO + (FLOOR - FLOOR_LO) * 0.45, (dots(X, Y, c, 0.5 * g) * c + 0.5) * (g > 0))
    rng = np.random.default_rng(7)
    for _ in range(26):  # scuffs: short tapering strokes
        cx, cy, a, ln = rng.uniform(0, N), rng.uniform(0, N), rng.uniform(-0.5, 0.5), rng.uniform(14, 46)
        dx, dy = (X - cx + half) % N - half, (Y - cy + half) % N - half
        al, ac = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
        img = over(img, FLOOR_LO, 1.5 * (1 - np.abs(al) / ln) - np.abs(ac) + 0.4)
    for _ in range(60):
        cx, cy, r = rng.uniform(0, N), rng.uniform(0, N), rng.uniform(1.0, 2.2)
        img = over(img, FLOOR_LO, r - np.hypot((X - cx + half) % N - half, (Y - cy + half) % N - half) + 0.5)
    img = over(img, FLOOR_HI, np.minimum(1.6 - np.abs(np.minimum(sx, sy) - 6.5) + 0.5, 1))
    jx, jy = wrap(X, half), wrap(Y, half)
    return over(img, FLOOR_LINE, 3.2 - np.minimum(jx, jy) + 0.5)


class Atlas(H.Atlas):
    """Two passes: the first notes every tile's size, then they are packed tallest first, the second paints them."""
    spots = None

    def plan(self):
        self.spots = {}
        for key, (w, h) in sorted(self.tiles.items(), key=lambda t: -t[1][1]):
            self.spots[key] = self.room(w, h)
        self.tiles = {}

    def tile(self, key, size, paint, ppm=80, pad=3):
        w, h = (max(4, math.ceil(s * ppm)) + 2 * pad for s in size)
        if self.spots is None:
            self.tiles[key] = (w, h)
            return 0, 0, ppm
        if key not in self.tiles:
            x0, y0 = self.spots[key]
            xs, ys = np.meshgrid((np.arange(w) - pad + 0.5) / ppm, (np.arange(h) - pad + 0.5) / ppm)
            self.rgb[y0:y0 + h, x0:x0 + w] = paint(xs, ys, ppm)
            self.tiles[key] = (x0 + pad, y0 + pad, ppm)
        return self.tiles[key]


H.ATLAS = Atlas()
STRIPS = {}  # name -> (v of the lower edge, v of the upper edge)
PAD = 3


def strips():
    """The trim sheet's lower part: bands that run (and repeat) along u, each face of a beam is mapped onto one."""
    top = [0]
    rgb = H.ATLAS.rgb

    def strip(name, h, cols, shade=0.36, ink=2.6, light=True, bolts=0, rows=(0.5,), marks=0, grooves=(), ao=False):
        col, lo, hi = cols
        y0, y1 = top[0], top[0] + h + 2 * PAD
        yy, xx = np.mgrid[y0:y1, 0:N] + 0.5
        yy = yy - y0 - PAD
        c = cell(96)
        img = np.ones(xx.shape + (3,)) * col
        if ao:  # the floor along a wall: flat shade at the wall (top), dots thinning out to the bare floor
            g = np.clip((yy - 4) / (h * 0.55), 0, 1)
            img = over(img, lo, dots(xx, yy, c, 0.66 * g) * c + 0.5)
            img = over(img, lo, yy - h * 0.58 + 0.5)
        else:
            img = over(img, lo, shade * h - yy + 0.5)
            if h > 34 and shade:
                g = np.clip(1 - (yy - shade * h) / (0.26 * h), 0, 1) * (yy >= shade * h)
                img = over(img, lo, dots(xx, yy, c, 0.48 * g) * c + 0.5 * (g > 0))
        if light:
            img = over(img, hi, 1.7 - np.abs(yy - (h - ink - 2.4)) + 0.5)
        for g in grooves:
            img = over(img, lo * 0.8, 1.6 - np.abs(yy - g * h) + 0.5)
            img = over(img, hi, 1.0 - np.abs(yy - g * h + 3) + 0.5)
        if marks:
            d = wrap(xx - marks / 2, marks)
            img = over(img, lo, 7 - d + 0.5)
            img = over(img, hi, 1.4 - np.abs(d - 6) + 0.5)
            img = over(img, INK, 1.6 - np.abs(d - 9) + 0.5)
        for r in rows if bolts else ():
            d = np.hypot(wrap(xx - bolts / 2, bolts), yy - r * h)
            img = over(img, INK, 5.4 - d + 0.5)
            img = over(img, hi, 3.4 - d + 0.5)
        if ink:
            img = over(img, INK, ink - np.minimum(yy, h - yy) + 0.5)
        rgb[y0:y1] = img
        STRIPS[name] = ((y0 + PAD) / N, (y0 + PAD + h) / N)
        top[0] = y1

    strip("s_web", 74, S3, bolts=512, rows=(0.2, 0.8), marks=256)
    strip("s_face", 46, S3, shade=0.22, bolts=128, rows=(0.5,))
    strip("s_bar", 34, S3, shade=0.4)
    strip("s_dark", 22, (STEEL_LO * 0.82, STEEL_LO * 0.7, STEEL_LO), light=False, ink=2.0)
    strip("s_light", 14, (STEEL_HI, STEEL_HI, STEEL_HI), light=False, ink=1.2, shade=0)
    strip("s_edge", 16, S3, shade=0.3, light=False, ink=2.0)
    strip("g_face", 60, G3, shade=0.3, bolts=256, rows=(0.5,))
    strip("g_bar", 30, G3, shade=0.4)
    strip("g_dark", 20, (GRAPH_LO, GRAPH_LO * 0.8, GRAPH), light=False, ink=0, shade=0)
    strip("g_light", 12, (GRAPH_HI, GRAPH_HI, GRAPH_HI), light=False, ink=1.2, shade=0)
    strip("d_face", 80, D3, shade=0, grooves=(0.25, 0.5, 0.75), bolts=512, rows=(0.12, 0.88))
    strip("d_edge", 20, (GATE_LO, GATE_LO * 0.8, GATE), shade=0.4, ink=2.4)
    strip("ao", 66, (FLOOR, hexc("#8490A0"), FLOOR), light=False, ink=0, ao=True)
    H.ATLAS.bins = [[0, top[0], N, N, 0, top[0], 0]]
    return top[0]


# ---------------------------------------------------------------- geometry
class Part(H.Part):
    def loft(self, rings, kinds, caps=(None, None), u0=0.0):
        """Rings of matching points swept into bands; kinds[i] is the strip of edge i -> i + 1 (None: never seen).
        A kind ending with > or < says which way the strip's bottom to top runs, else its top is the higher side."""
        rings = [[V(p) for p in r] for r in rings]
        mids = [sum(r, V()) / len(r) for r in rings]
        n = len(rings[0])
        area = sum((rings[0][i].cross(rings[0][(i + 1) % n]) for i in range(n)), V())
        ccw = area.dot(mids[-1] - mids[0]) > 0
        u = u0
        for a, b, ma, mb in zip(rings, rings[1:], mids, mids[1:]):
            u1 = u + (mb - ma).length / STRIP
            for i, kind in enumerate(kinds):
                if kind is None:
                    continue
                j = (i + 1) % n
                way = kind[-1] if kind[-1] in "<>" else (">" if a[j].z >= a[i].z else "<")
                lo, hi = STRIPS[kind.rstrip("<>")]
                vi, vj = (lo, hi) if way == ">" else (hi, lo)
                pts = [a[i], a[j], b[j], b[i]]
                uv = [(u, vi), (u, vj), (u1, vj), (u1, vi)]
                if not ccw:
                    pts, uv = pts[::-1], uv[::-1]
                self.poly(pts, uv)
            u = u1
        for ring, col, sign in ((rings[0], caps[0], -1), (rings[-1], caps[1], 1)):
            if col is not None:
                pts = ring if ccw == (sign > 0) else ring[::-1]
                x0, y0, _ = H.ATLAS.tile("flat_%02x%02x%02x" % tuple(int(c * 255) for c in col), (0.04, 0.04),
                                         lambda x, y, ppm: np.ones(x.shape + (3,)) * col, 100)
                self.poly(pts, [((x0 + 2) / N, (y0 + 2) / N)] * len(pts))

    def face(self, pts, mid, key, *cols, ppm=80, **kw):
        """Thinner ink on small plates, else they come out black."""
        short = min((V(a) - V(b)).length for a, b in zip(pts, list(pts[1:]) + [pts[0]])) * ppm
        kw.setdefault("width", min(2.4, max(0.7, 0.09 * short)))
        return super().face(pts, mid, key, *cols, ppm=ppm, **kw)

    def poly(self, pts, uv):
        f = self.bm.faces.new([self.bm.verts.new(self.M @ p) for p in pts])
        for lp, t in zip(f.loops, uv):
            lp[self.uv].uv = t

    def sweep(self, prof, kinds, frames, caps=(None, None)):
        """The same profile (a, b) at each end: frames are functions (a, b) -> point."""
        self.loft([[f(a, b) for a, b in prof] for f in frames], kinds, caps)

    def block(self, key, lo, hi, cols, axis="z", caps=(1, 1), skip=(), chamfer=0.03, ppm=100, up=(0, 0, 1)):
        """A chamfered box. Sides along the axis: 0 first low, 1 second high, 2 first high... of the two other axes:
        0 = b low, 1 = a high, 2 = b high, 3 = a low."""
        ia, ib, it = {"z": (0, 1, 2), "y": (0, 2, 1), "x": (1, 2, 0)}[axis]

        def frame(a, b, t):
            p = [0, 0, 0]
            p[ia], p[ib], p[it] = a, b, t
            return V(p)
        rect = [(lo[ia], lo[ib]), (hi[ia], lo[ib]), (hi[ia], hi[ib]), (lo[ia], hi[ib])]
        self.prism(key, rect, frame, lo[it], hi[it], cols, chamfer, caps, skip, ppm * PPM, up)

    def lathe(self, rows, cols, n=LAMP_N, cap=True, at=(0, 0)):
        """Bands round the z axis, cel shaded by facet: light to the front left. rows: (r, z) from the top down."""
        for (r0, z0), (r1, z1), (col, lo, hi) in zip(rows, rows[1:], cols):
            for j in range(n):
                a, b = 2 * math.pi * j / n, 2 * math.pi * (j + 1) / n
                m = math.degrees((a + b) / 2)
                c = hi if abs((m - 235 + 180) % 360 - 180) < 40 else lo if abs((m - 55 + 180) % 360 - 180) < 85 else col
                p = [V((at[0] + r * math.cos(t), at[1] + r * math.sin(t), z)) for t, r, z in
                     ((a, r0, z0), (b, r0, z0), (b, r1, z1), (a, r1, z1))]
                out = V((math.cos(math.radians(m)) * (z0 - z1), math.sin(math.radians(m)) * (z0 - z1), r1 - r0))
                self.flat(p, sum(p, V()) / 4 - out.normalized(), c)
        if cap:
            r, z = rows[0]
            p = [V((at[0] + r * math.cos(2 * math.pi * j / n), at[1] + r * math.sin(2 * math.pi * j / n), z)) for j in range(n)]
            self.flat(p, sum(p, V()) / n - V((0, 0, 1)), cols[0][2])


def wall_frame(at, out):
    """Local X to the viewer's left, Y out of the wall towards the viewer, Z up."""
    out = V(out)
    x = out.cross(V((0, 0, 1)))
    m = Matrix.Identity(4)
    for i in range(3):
        m[i][0], m[i][1], m[i][2], m[i][3] = x[i], out[i], (0, 0, 1)[i], at[i]
    return m


# ---------------------------------------------------------------- solids: floor, walls, front, roof
def sheet(P, cols, rows, at, out, u):
    """Panel sheeting. rows(c) -> [(z, v)...] at the column c; quads between neighbouring columns and rows."""
    for a, b in zip(cols, cols[1:]):
        ra, rb = rows(a), rows(b)
        for (za, va), (zb, vb), (zc, vc), (zd, vd) in zip(ra, rb, rb[1:], ra[1:]):
            pts = [at(a, za), at(b, zb), at(b, zc), at(a, zd)]
            P.quad(pts, sum(pts, V()) / 4 - V(out), [(u(a), va), (u(b), vb), (u(b), vc), (u(a), vd)])


def rows_full(top):
    return lambda c: [(0.0, 0.0), (TILE / 4, 0.25), (top(c) - TILE / 4, 0.75), (top(c), 1.0)]


def solids():
    out = {}

    def ux(c):
        return (c - GATE_X) / TILE  # a seam falls on the gate's corners

    def uy(c):
        return (c + HY) / TILE
    for side, name in ((-1, "Left"), (1, "Right")):
        P = out["Wall_" + name] = Part()
        for x, y, way in ((HX, HY, 1), (IX, IY, -1)):
            sheet(P, (-y, y), rows_full(lambda c, x=x: line(x)), lambda c, z, x=x: V((side * x, c, z)), (side * way, 0, 0), uy)
    P = out["Wall_Back"] = Part()
    for x, y, way in ((HX, HY, 1), (IX, IY, -1)):
        sheet(P, (-x, 0, x), rows_full(line), lambda c, z, y=y: V((c, y, z)), (0, way, 0), ux)
    P = out["Front_Header"] = Part()
    for y, way in ((HY, -1), (IY, 1)):
        sheet(P, (-GATE_X, 0, GATE_X), lambda c: [(GATE_Z, 0.25), (line(c) - TILE / 4, 0.75), (line(c), 1.0)],
              lambda c, z, y=y: V((c, -y, z)), (0, way, 0), ux)
    for side, name in ((-1, "Left"), (1, "Right")):
        P = out["Front_Pillar_" + name] = Part()
        for x, y, way in ((HX, HY, -1), (IX, IY, 1)):
            sheet(P, (side * GATE_X, side * x), rows_full(line), lambda c, z, y=y: V((c, -y, z)), (0, way, 0), ux)
    for side, name in ((-1, "Left"), (1, "Right")):
        P = out["Roof_" + name] = Part()
        e, y = HX + OVER, HY + OVER
        for dz, way in ((ROOF_V, 1), (0, -1)):
            pts = [V((x, c, line(x) + dz)) for x, c in ((0, -y), (side * e, -y), (side * e, y), (0, y))]
            P.quad(pts, sum(pts, V()) / 4 - V((0, 0, way)), [(uy(p.y), 0.70 - 0.4 * abs(p.x) / e) for p in pts])
    P = out["Floor"] = Part()
    for axis in range(3):
        for s in (-1, 1):
            c = [V((sx * HX, sy * HY, -SLAB if sz < 0 else 0)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)
                 if (sx, sy, sz)[axis] == s]
            c = [c[0], c[1], c[3], c[2]]
            out_n = V([s if i == axis else 0 for i in range(3)])
            P.quad(c, sum(c, V()) / 4 - out_n, [(p.x / FTILE, (p.y + HY) / FTILE) if axis == 2 else
                                               ((p.x + p.y) / FTILE, 0.1 + p.z / FTILE) for p in c])
    return out


# ---------------------------------------------------------------- the steel frame
def isec(W, D, t=0.06, tw=0.045, c=0.025):
    """An I section, (across, from the wall or roof inwards)."""
    return [(-W, 0), (W, 0), (W, t), (tw, t), (tw, D - t), (W, D - t), (W, D - c), (W - c, D), (-W + c, D), (-W, D - c),
            (-W, D - t), (-tw, D - t), (-tw, t), (-W, t)]


ISEC = [None, "s_edge", "s_dark", "s_web", "s_dark", "s_edge", "s_light", "s_face", "s_light", "s_edge", "s_dark",
        "s_web", "s_dark", "s_edge"]


def girt(d, h, c=0.03):
    """A rail on a wall: (out, up) round its middle, closed at the wall by an unseen edge."""
    return ([(0, -h), (d - c, -h), (d, -h + c), (d, h - c), (d - c, h), (0, h)],
            ["s_dark", "s_edge", "s_bar", "s_light", "s_light", None])


def steel():
    P = Part()
    W = 0.15
    for y in FRAMES:
        for s in (-1, 1):  # columns, deeper towards the knee
            def col(D, z):
                return [V((s * (IX - b), y + a, z(IX - b))) for a, b in isec(W, D)]
            D1 = IX - KNEE_X
            P.loft([col(BASE_D, lambda x: 0.05), col((BASE_D + D1) / 2, lambda x: 3.7), col(D1, rtop)], ISEC)
            x0, x1 = sorted((s * (IX - BASE_D - 0.10), s * (IX - 0.02)))
            P.block("base", (x0, y - 0.25, 0.0), (x1, y + 0.25, 0.07), S3, caps=(0, 1), ppm=70)
            x0, x1 = sorted((s * (KNEE_X - 0.07), s * (KNEE_X + 0.11)))
            z0, z1 = rtop(KNEE_X) - KNEE_D - 0.10, rtop(KNEE_X) + 0.02
            P.block("knee", (x0, y - 0.20, z0), (x1, y + 0.20, z1), S3, axis="x", ppm=100, skip=(2,))
            for sy in (-1, 1):  # the column's web stiffener, level with the rafter's lower flange
                zz = z0 + 0.12
                x0, x1 = sorted((s * (KNEE_X + 0.12), s * (IX - 0.07)))
                q0, q1 = sorted((y + sy * 0.04, y + sy * 0.14))
                P.block("stiff", (x0, q0, zz), (x1, q1, zz + 0.06), S3, axis="y", ppm=70, chamfer=0.012,
                        caps=(0, 1) if sy > 0 else (1, 0))

        def raft(x, D):
            return [V((x, y + a, rtop(x) - b)) for a, b in isec(W, D)]
        P.loft([raft(x, D) for x, D in ((-KNEE_X, KNEE_D), (-HAUNCH_X, RAFTER), (0, RAFTER), (HAUNCH_X, RAFTER), (KNEE_X, KNEE_D))], ISEC)
        P.block("ridge", (-0.07, y - 0.20, rtop(0) - RAFTER - 0.12), (0.07, y + 0.20, rtop(0) - 0.02), S3, axis="x",
                ppm=100, skip=(2,))
        for x in (-5.0, 5.0):  # splices of the rafters
            P.block("splice", (x - 0.05, y - 0.19, rtop(x) - RAFTER - 0.06), (x + 0.05, y + 0.19, rtop(x) + 0.012), S3,
                    axis="x", ppm=100, skip=(2,), chamfer=0.02)

    # side walls: girts and eave struts right through; back wall: girts and posts
    for s in (-1, 1):
        for z in GIRTS:
            prof, kinds = girt(0.15, 0.10)
            P.sweep(prof, kinds, [lambda a, b, y=y: V((s * (IX - a), y, z + b)) for y in (-IY, IY)])
        prof, kinds = girt(0.22, 0.14)
        P.sweep(prof, kinds, [lambda a, b, y=y: V((s * (IX - a), y, line(IX) - 0.22 + b)) for y in (-IY, IY)])
    for z in GIRTS:
        prof, kinds = girt(0.15, 0.10)
        P.sweep(prof, kinds, [lambda a, b, x=x: V((x, IY - a, z + 0.004 + b)) for x in (-IX + 0.05, IX - 0.05)])
    for x in POSTS:
        prof = isec(0.14, 0.34)
        P.loft([[V((x + a, IY - b, z)) for a, b in prof] for z in (0.05, 3.6)] +
               [[V((x + a, IY - b, line(x + a) - PURLIN_H - 0.01)) for a, b in prof]], ISEC)
        P.block("foot", (x - 0.22, IY - 0.42, 0), (x + 0.22, IY - 0.02, 0.07), S3, caps=(0, 1), ppm=70)
        for z in GIRTS:  # cleats
            P.block("cleat", (x - 0.20, IY - 0.20, z - 0.14), (x + 0.20, IY - 0.12, z + 0.14), S3, axis="y", ppm=90,
                    caps=(1, 0), chamfer=0.02)
    for s in (-1, 1):
        for y in FRAMES:
            for z in GIRTS:
                x0, x1 = sorted((s * (IX - 0.12), s * (IX - 0.20)))
                P.block("cleat", (x0, y - 0.20, z - 0.14), (x1, y + 0.20, z + 0.14), S3, axis="x", ppm=90,
                        caps=(1, 0) if s > 0 else (0, 1), chamfer=0.02)

    # purlins and the ridge beam, front to back
    for x in [s * p for p in PURLINS for s in (-1, 1)] + [0.0]:
        w, c = 0.07 if x else 0.10, 0.025
        prof = [(-w, None), (-w, -PURLIN_H + c), (-w + c, -PURLIN_H), (w - c, -PURLIN_H), (w, -PURLIN_H + c), (w, None)]
        P.sweep(prof, ["s_bar", "s_edge", "s_dark", "s_edge", "s_bar", None],
                [lambda a, b, y=y: V((x + a, y, line(x + a) if b is None else line(x) + b)) for y in (-IY, IY)])
    # roof braces: X between purlin lines, under them
    def rod(p, q, r=0.036):
        P.tube([p, q], r, S3, n=4, caps=False)

    def cross(a, b, c, d, off):
        """Two rods a-c and b-d that pass each other (`off` apart), and the plate where they meet."""
        rod(a, c)
        rod(V(b) + V(off), V(d) + V(off))
    for bay in BRACED:
        y0, y1 = FRAMES[bay] + 0.04, FRAMES[bay + 1] - 0.04
        for s in (-1, 1):
            for xa, xb in ((0.35, 5.0), (5.0, 10.4)):
                za, zb = line(xa) - PURLIN_H - 0.14, line(xb) - PURLIN_H - 0.14
                cross((s * xa, y0, za), (s * xb, y0, zb), (s * xb, y1, zb), (s * xa, y1, za), (0, 0, -0.06))
            x = s * (IX - 0.24)
            for z0, z1 in ((0.25, GIRTS[0] - 0.22), (GIRTS[0] + 0.22, 6.95)):
                if z0 < 1 and s < 0 and bay == 0:
                    continue  # the door
                cross((x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1), (-s * 0.06, 0, 0))
                m = wall_frame((x - s * 0.03, (y0 + y1) / 2, (z0 + z1) / 2), (-s, 0, 0))
                P.M = m @ Matrix.Rotation(math.radians(45), 4, "Y")
                P.block("node", (-0.17, -0.05, -0.17), (0.17, 0.085, 0.17), S3, axis="y", caps=(0, 1), ppm=110, chamfer=0.03)
                P.M = Matrix()
                for y, t in ((y0, 1), (y1, -1)):  # gusset plates at the ends
                    for z, u in ((z0, 1), (z1, -1)):
                        q = sorted((y - t * 0.02, y + t * 0.26))
                        w = sorted((z - u * 0.14, z + u * 0.16))
                        xs = sorted((x - s * 0.005, x - s * 0.055 - s * 0.045))
                        P.block("gusset", (xs[0], q[0], w[0]), (xs[1], q[1], w[1]), S3, axis="x", ppm=90, chamfer=0.02,
                                caps=(1, 0) if s > 0 else (0, 1))
    return P


# ---------------------------------------------------------------- details
def frame_ring(P, w, h, bar, d, kinds=("g_face", "g_light", "g_bar"), sides="LTRB", back=0.0):
    """A chunky frame round an opening w x h standing on local z = 0, sticking out d (local y), mitred."""
    hw = w / 2
    c = 0.03
    corners = {"L": ((hw, 0), (hw, h)), "T": ((hw, h), (-hw, h)), "R": ((-hw, h), (-hw, 0)), "B": ((-hw, 0), (hw, 0))}
    prof = [(0, back), (0, d - c), (c, d), (bar - c, d), (bar, d - c), (bar, back)]  # (from the opening outwards, out)
    mitre = {"L": (("B" in sides), 1), "T": (1, 1), "R": (1, ("B" in sides)), "B": (1, 1)}
    for side in sides:
        p, q = (V((a, 0, b)) for a, b in corners[side])
        e = (q - p).normalized()
        n = {"L": V((1, 0, 0)), "T": V((0, 0, 1)), "R": V((-1, 0, 0)), "B": V((0, 0, -1))}[side]
        m0, m1 = mitre[side]
        P.loft([[p + n * a - e * (a * m0) + V((0, b, 0)) for a, b in prof],
                [q + n * a + e * (a * m1) + V((0, b, 0)) for a, b in prof]],
               [kinds[2], kinds[1], kinds[0], kinds[1], kinds[2], None])


def door(P, at, out):
    P.M = wall_frame(at, out)
    frame_ring(P, DOOR_W, DOOR_H, 0.16, 0.20, kinds=("g_bar", "g_light", "g_bar"), sides="LTR")
    hw = DOOR_W / 2

    def extra(img, x, y, ppm):
        for cy, hy in ((DOOR_H * 0.70, 0.46), (DOOR_H * 0.26, 0.40)):  # pressed fields
            d = np.maximum(abs(x - hw) - 0.36, abs(y - cy) - hy) * ppm
            img = over(img, STEEL_LO, 5 - abs(d - 1) + 0.5)
            img = over(img, STEEL_HI, np.minimum(1.6 - abs(d + 5), ((x - hw) - (y - cy) * 0.2 < -0.1) * 9.0 - 4))
            img = over(img, INK, 1.7 - abs(d) + 0.5)
        s = np.abs(np.mod(x + y, 0.09) - 0.045) * ppm  # hatching in a corner
        img = over(img, STEEL_LO, np.minimum(1.2 - s, (x - y - 0.62) * ppm) + 0.5)
        return img
    P.face([(hw, 0.10, 0.05), (-hw, 0.10, 0.05), (-hw, 0.10, DOOR_H), (hw, 0.10, DOOR_H)], (0, -1, 1), "door",
           STEEL, STEEL_LO, STEEL_HI, ppm=110, shade=0.16, extra=extra, up=(0, 0, 1))
    P.block("sill", (-hw - 0.14, 0.02, 0.0), (hw + 0.14, 0.30, 0.07), G3, axis="x", ppm=60, skip=(0,), chamfer=0.02)
    # handle: plate and lever
    P.block("lockplate", (-hw + 0.06, 0.09, 0.98), (-hw + 0.17, 0.13, 1.26), G3, axis="y", caps=(0, 1), ppm=140, chamfer=0.012)
    P.block("lever", (-hw + 0.09, 0.12, 1.10), (-hw + 0.32, 0.19, 1.16), (GATE_HI, GATE, GATE_HI), axis="x", ppm=140, chamfer=0.012)
    for z in (0.35, 1.85):  # hinges
        P.block("hinge", (hw - 0.03, 0.09, z), (hw + 0.05, 0.225, z + 0.22), G3, axis="z", ppm=110, skip=(0,), chamfer=0.015)
    P.M = Matrix()


def flashings(P):
    e = HX + 0.50
    yv = HY + OVER + 0.08
    for s in (-1, 1):  # gables: s = -1 front
        prof = [(HY - 0.01, -0.03), (yv - 0.03, -0.03), (yv, 0.0), (yv, 0.33), (yv - 0.05, 0.38), (HY, 0.38), (HY, 0.28)]
        P.loft([[V((x, s * a, line(x) + b)) for a, b in prof] for x in (-e, 0, e)],
               ["g_dark", "g_light", "g_face", "g_light", "g_bar", "g_dark", None], caps=(GRAPH_LO, GRAPH_LO))
        prof = [(HY - 0.01, -0.21), (HY + 0.04, -0.21), (HY + 0.07, -0.18), (HY + 0.07, -0.02), (HY - 0.01, -0.02)]
        P.loft([[V((x, s * a, line(x) + b)) for a, b in prof] for x in (-HX, 0, HX)],
               ["s_dark", "s_edge", "s_bar", None, None])
    for s in (-1, 1):  # gutters
        z = line(HX + OVER)
        prof = [(12.08, z - 0.09), (12.40, z - 0.09), (12.46, z - 0.03), (12.46, z + 0.27), (12.43, z + 0.30), (12.36, z + 0.30),
                (12.36, z + 0.16), (12.17, z + 0.16), (12.17, z + 0.36), (12.12, z + 0.38), (12.02, z + 0.375), (12.02, z + 0.2)]
        P.sweep(prof, ["g_dark", "g_light", "g_face", "g_light", "g_bar", "g_dark", "g_dark", "g_dark", "g_light", "g_bar", None, None],
                [lambda a, b, y=y: V((s * a, y, b)) for y in (-yv + 0.03, yv - 0.03)])
    # ridge cap
    prof = [(-0.5, 0.0), (-0.5, 0.05), (0, 0.06), (0.5, 0.05), (0.5, 0.0)]
    P.sweep(prof, ["g_dark", "g_face", "g_face", "g_dark", None],
            [lambda a, b, y=y: V((a, y, line(a) + ROOF_V + b)) for y in (-HY - 0.02, HY + 0.02)])
    # corners
    for sx in (-1, 1):
        for sy in (-1, 1):
            o, w, c = 0.06, 0.24, 0.03
            prof = [(HX - w, HY), (HX - w, HY + o), (HX + o - c, HY + o), (HX + o, HY + o - c), (HX + o, HY - w), (HX, HY - w), (HX, HY)]
            P.loft([[V((sx * a, sy * b, z)) for a, b in prof] for z in (0.0, line(HX) - 0.04)],
                   ["g_dark", "g_face", "g_light", "g_face", "g_dark", None, None])
    # plinths: outside of the walls and pillars, inside of the walls
    prof, kinds = [(0, 0.34), (0.05, 0.30), (0.05, 0.0), (0, 0.0)], ["g_light", "g_face", None, None]
    for s in (-1, 1):
        P.sweep(prof, kinds, [lambda a, b, y=y: V((s * (HX + a), y, b)) for y in (-HY + 0.1, HY - 0.1)])
        P.sweep(prof, kinds, [lambda a, b, x=x: V((s * x, -HY - a, b)) for x in (GATE_X + 0.1, HX - 0.1)])
    P.sweep(prof, kinds, [lambda a, b, x=x: V((x, HY + a, b)) for x in (-HX + 0.1, HX - 0.1)])
    prof, kinds = [(0, 0.28), (0.05, 0.24), (0.05, 0.0), (0, 0.0)], ["s_light", "s_bar", None, None]
    for s in (-1, 1):
        P.sweep(prof, kinds, [lambda a, b, t=t: V((s * (IX - a), (IY - a) if t else -IY, b)) for t in (0, 1)])
    P.sweep(prof, kinds, [lambda a, b, f=f: V((f * (IX - a), IY - a, b)) for f in (-1, 1)])
    # the floor's shade along the walls: a low strip, mitred in the corners
    prof, kinds = [(0.02, 0.028), (1.25, 0.028), (1.28, 0.0), (0.02, 0.0)], ["ao<", None, None, None]
    for s in (-1, 1):
        P.sweep(prof, kinds, [lambda a, b, t=t: V((s * (IX - a), (IY - a) if t else -IY + 0.02, b)) for t in (0, 1)])
    P.sweep(prof, kinds, [lambda a, b, f=f: V((f * (IX - a), IY - a, b)) for f in (-1, 1)])
    # gate: jambs, lintel and the rail behind it
    for s in (-1, 1):
        g = GATE_X
        prof = [(g + 0.24, -HY), (g + 0.24, -HY - 0.07), (g - 0.02, -HY - 0.07), (g - 0.06, -HY - 0.03),
                (g - 0.06, -IY + 0.03), (g + 0.20, -IY + 0.03), (g + 0.20, -IY)]
        P.loft([[V((s * a, b, z)) for a, b in prof] for z in (0.0, GATE_Z + 0.02)],
               ["g_dark", "g_face", "g_light", "g_face", "g_bar", "g_dark", None])
    z = GATE_Z
    prof = [(-HY, z + 0.32), (-HY - 0.06, z + 0.32), (-HY - 0.09, z + 0.29), (-HY - 0.09, z), (-HY - 0.05, z - 0.04),
            (-IY + 0.03, z - 0.04), (-IY + 0.03, z + 0.1), (-IY, z + 0.1)]
    P.loft([[V((x, a, b)) for a, b in prof] for x in (-GATE_X - 0.24, GATE_X + 0.24)],
           ["g_light", "g_light", "g_face", "g_light", "g_dark", None, None, None], caps=(GRAPH_LO, GRAPH_LO))
    y = -IY
    prof = [(y + 0.02, z - 0.10), (y + 0.13, z - 0.10), (y + 0.13, z + 0.06), (y + 0.21, z + 0.06), (y + 0.21, z - 0.10),
            (y + 0.32, z - 0.10), (y + 0.36, z - 0.06), (y + 0.36, z + 0.26), (y + 0.02, z + 0.30)]
    P.loft([[V((x, a, b)) for a, b in prof] for x in (-GATE_X - 0.30, GATE_X + 0.30)],
           ["g_light", "g_dark", "g_dark", "g_dark", "g_light", "g_light", "g_face", "g_light", "g_bar"],
           caps=(GRAPH_LO, GRAPH_LO))
    for i in range(9):  # the rail's hangers on the header
        x = -10.0 + 2.5 * i
        P.block("hanger", (x - 0.09, -IY - 0.02, z + 0.20), (x + 0.09, -IY + 0.40, z + 0.62), S3, axis="x", ppm=70,
                skip=(0, 3), chamfer=0.025)


def gate(P):
    """Six leaves folded up one behind the other at the left end of the rail, standing in a floor guide."""
    x0, pitch, t = -GATE_X + 0.10, 0.15, 0.12
    for i in range(LEAVES):
        x, off = x0 + pitch * i, 0.05 * (i % 2)
        y0, y1, c = -HY + 0.10 + off, -HY + 0.98 + off, 0.03
        prof = [(x + c, y0), (x + t - c, y0), (x + t, y0 + c), (x + t, y1 - c), (x + t - c, y1), (x + c, y1), (x, y1 - c), (x, y0 + c)]
        P.loft([[V((a, b, z)) for a, b in prof] for z in (0.05, GATE_Z - 0.10)],
               ["d_edge", "s_light", "d_face", "s_light", "d_edge", "s_light", None if i == 0 else "d_face", "s_light"])
        for z in (0.7, 3.1, 5.5):  # hinges, front and back in turn
            yy = y0 if i % 2 else y1
            if i < LEAVES - 1:
                P.block("leafhinge", (x + 0.05, yy - 0.065, z), (x + pitch + 0.07, yy + 0.065, z + 0.26), G3, axis="z", ppm=90, chamfer=0.02)
    x1 = x0 + pitch * (LEAVES - 1) + t
    P.block("leafguide", (-GATE_X + 0.02, -HY + 0.04, 0.0), (x1 + 0.06, -HY + 1.10, 0.06), G3, axis="z", caps=(0, 1), ppm=60, chamfer=0.02)
    P.block("leafstop", (x1 + 0.03, -HY + 0.36, 0.0), (x1 + 0.13, -HY + 0.72, 0.34), G3, axis="z", caps=(0, 1), ppm=80, chamfer=0.025)
    # the last leaf's pull bar
    P.tube([(x1, -HY + 0.62, 0.95), (x1 + 0.10, -HY + 0.62, 1.0), (x1 + 0.10, -HY + 0.62, 1.7), (x1, -HY + 0.62, 1.75)], 0.035, G3, caps=False)


def facade(P):
    # louvre under the ridge
    P.M = wall_frame((0, -HY, 7.28), (0, -1, 0))
    w, h = 1.5, 1.15
    frame_ring(P, w, h, 0.15, 0.17)
    P.flat([(w / 2, 0.02, 0), (-w / 2, 0.02, 0), (-w / 2, 0.02, h), (w / 2, 0.02, h)], (0, -1, 0.5), GRAPH_LO * 0.6)
    n = 6
    for i in range(n):
        z = h * (i + 0.1) / n
        prof = [(0.13, z), (0.15, z + 0.02), (0.05, z + h / n * 0.98), (0.02, z + h / n * 0.96)]
        P.sweep(prof, ["g_light", "s_bar", None, "g_dark"], [lambda a, b, x=x: V((x, a, b)) for x in (-w / 2, w / 2)])
    P.M = Matrix()
    # floodlights: wall plate, arm, tilted housing
    for s in (-1, 1):
        base = wall_frame((s * 11.15, -HY, 6.98), (0, -1, 0))
        P.M = base
        P.block("fl_plate", (-0.12, -0.01, -0.14), (0.12, 0.05, 0.14), G3, axis="y", caps=(0, 1), ppm=110, chamfer=0.02)
        P.tube([(0, 0.03, 0), (0, 0.30, 0.06), (0, 0.36, 0.0)], 0.045, G3, caps=False)
        P.M = base @ FLOOD
        P.block("fl_box", (-0.32, -0.16, -0.20), (0.32, 0.14, 0.20), G3, axis="y", ppm=110, chamfer=0.07)
        P.M = base @ FLOOD @ Matrix.Translation((0, 0, -0.16))
        frame_ring(P, 0.50, 0.32, 0.07, 0.20, kinds=("g_bar", "g_light", "g_bar"), back=0.12)
        P.M = Matrix()
    # downpipes: front right, back right, back left
    for turn, sy in ((0, -1), (0, 1), (180, -1)):  # turned about the middle rather than mirrored: no twisted bends
        P.M = H.rot(turn)
        y, z, x = sy * (HY - 0.55), line(HX + OVER), HX + 0.17
        P.tube([(12.30, y, z - 0.06), (12.30, y, 7.18), (x, y, 6.92), (x, y, 0.42), (x + 0.10, y, 0.20), (x + 0.36, y, 0.12)], 0.095, G3)
        P.tube([(12.30, y, 7.52), (12.30, y, 7.30)], 0.135, G3)
        for zc in (1.5, 3.8, 6.1):
            P.tube([(x, y, zc - 0.07), (x, y, zc + 0.07)], 0.13, S3)
            P.block("strap", (HX - 0.01, y - 0.17, zc - 0.05), (x - 0.02, y + 0.17, zc + 0.05), S3, axis="z", ppm=80, chamfer=0.015, skip=(3,))
        P.tube([(x, y, 0.50), (x, y, 0.36)], 0.125, S3)
    P.M = Matrix()


FLOOD = Matrix.Translation((0, 0.40, 0.0)) @ Matrix.Rotation(math.radians(-32), 4, "X") @ Matrix.Scale(0.8, 4)


def fittings(P):
    door(P, (-IX, DOOR_L, 0), (1, 0, 0))
    door(P, (DOOR_B, IY, 0), (0, -1, 0))
    # control cabinet on the left wall, its conduits down to the floor and up to the rail
    P.M = wall_frame((-IX, -5.6, 0), (1, 0, 0))

    def cabinet(img, x, y, ppm):
        w, h = 0.64, 0.84
        d = np.maximum(abs(x - w / 2) - (w / 2 - 0.07), abs(y - h / 2) - (h / 2 - 0.07)) * ppm
        img = over(img, GATE_HI, np.minimum(1.4 - abs(d + 4), (y > h / 2) * 9.0 - 4))
        img = over(img, INK, 1.8 - abs(d) + 0.5)
        for cx, cy, c in ((0.20, 0.64, RED), (0.32, 0.64, hexc("#F2B632")), (0.44, 0.64, hexc("#4FB06A"))):
            r = np.hypot(x - cx, y - cy) * ppm
            img = over(img, INK, 5.6 - r + 0.5)
            img = over(img, c, 3.8 - r + 0.5)
        for k in range(4):  # louvre slits
            img = over(img, INK, np.minimum(1.8 - abs(y - 0.18 - 0.045 * k) * ppm, (0.16 - abs(x - 0.32)) * ppm) + 0.5)
        return over(img, INK, np.minimum((0.018 - abs(x - 0.52)) * ppm, (0.07 - abs(y - 0.42)) * ppm) + 0.5)
    P.prism("cabinet", [(-0.36, 1.05), (0.36, 1.05), (0.36, 1.97), (-0.36, 1.97)], lambda a, b, t: V((a, t, b)), 0.05, 0.33, D3,
            chamfer=0.04, caps=(0, 0), ppm=90)
    ring = [(-0.36, 1.05), (0.36, 1.05), (0.36, 1.97), (-0.36, 1.97)]
    inner = [(-0.32, 1.09), (0.32, 1.09), (0.32, 1.93), (-0.32, 1.93)]
    for i in range(4):
        j = (i + 1) % 4
        P.flat([(ring[i][0], 0.33, ring[i][1]), (ring[j][0], 0.33, ring[j][1]), (inner[j][0], 0.37, inner[j][1]), (inner[i][0], 0.37, inner[i][1])],
               (0, 0, 1.5), D3[2] if i == 2 else D3[1])
    P.face([(a, 0.37, b) for a, b in inner], (0, 0, 1.5), "cab_front", GATE, GATE_LO, GATE_HI, ppm=130, shade=0.1, extra=cabinet)
    for x, z0, z1 in ((-0.16, 0.02, 1.07), (0.16, 0.02, 1.07), (0.0, 1.95, GIRTS[0] - 0.09)):
        P.tube([(x, 0.12, z0), (x, 0.12, z1)], 0.05, G3, caps=False)
    for x in (-0.16, 0.16):
        P.block("clip", (x - 0.09, 0.02, 0.5), (x + 0.09, 0.185, 0.58), G3, axis="z", ppm=90, skip=(0,), chamfer=0.015)
    P.block("switch", (-0.80, 0.0, 1.30), (-0.56, 0.12, 1.62), (GATE_HI, GATE, GATE_HI), axis="y", caps=(0, 1), ppm=110, chamfer=0.025)
    P.tube([(-0.60, 0.07, 1.46), (-0.34, 0.07, 1.46)], 0.03, G3, caps=False)
    # beside the back door: two switches and the extinguisher
    P.M = wall_frame((DOOR_B + 1.0, IY, 0), (0, -1, 0))
    for z in (1.30, 1.64):
        P.block("switch2", (-0.10, 0.0, z), (0.10, 0.10, z + 0.24), (GATE_HI, GATE, GATE_HI), axis="y", caps=(0, 1), ppm=110, chamfer=0.02)
    P.tube([(0, 0.05, 1.88), (0, 0.05, GIRTS[0] - 0.09)], 0.03, G3, caps=False)
    P.M = wall_frame((DOOR_B + 1.42, IY, 0.0), (0, -1, 0))
    P.block("ext_plate", (-0.13, -0.01, 0.75), (0.13, 0.05, 1.45), G3, axis="y", caps=(0, 1), ppm=80, chamfer=0.02)
    P.lathe([(0.05, 1.40), (0.13, 1.32), (0.13, 0.86), (0.105, 0.80)], [R3, R3, (RED_LO, RED_LO, RED)], n=8, at=(0, 0.19))
    P.lathe([(0.045, 1.50), (0.05, 1.39)], [G3], n=8, at=(0, 0.19))
    P.block("ext_lever", (-0.03, 0.17, 1.48), (0.03, 0.34, 1.53), G3, axis="y", ppm=110, chamfer=0.01)
    P.tube([(0.05, 0.22, 1.44), (0.15, 0.24, 1.36), (0.17, 0.24, 1.05)], 0.025, G3, caps=False)
    P.M = Matrix()


def lamp_z(x):
    """(where the rod leaves the steel, the housing's top)."""
    top = line(x) - PURLIN_H
    return top, top - (1.15 if x == 0 else 0.95)


def lamps(P, glow):
    for x, y in LAMPS:
        top, z = lamp_z(x)
        P.M = glow.M = Matrix.Translation((x, y, 0))
        P.tube([(0, 0, top + 0.02), (0, 0, z - 0.01)], 0.035, G3, n=4, caps=False)
        P.lathe([(0.07, z + 0.02), (0.12, z - 0.02), (0.12, z - 0.16), (0.16, z - 0.20), (0.29, z - 0.42), (0.30, z - 0.47), (0.245, z - 0.465)],
                [G3, G3, (GRAPH_LO, GRAPH_LO, GRAPH), G3, (GRAPH_HI, GRAPH, GRAPH_HI), (GRAPH_LO, GRAPH_LO, GRAPH_LO)])
        ring = [V((0.25 * math.cos(2 * math.pi * j / LAMP_N), 0.25 * math.sin(2 * math.pi * j / LAMP_N), z - 0.45)) for j in range(LAMP_N)]
        for j in range(LAMP_N):
            glow.quad([ring[j], ring[(j + 1) % LAMP_N], V((0, 0, z - 0.50))], (0, 0, z), [(0.5, 0.5)] * 3)
    for s in (-1, 1):
        glow.M = wall_frame((s * 11.15, -HY, 6.98), (0, -1, 0)) @ FLOOD
        pts = [(0.25, 0.165, -0.16), (-0.25, 0.165, -0.16), (-0.25, 0.165, 0.16), (0.25, 0.165, 0.16)]
        glow.quad(pts, (0, 0, 0), [(0.5, 0.5)] * 4)
    P.M = glow.M = Matrix()


def details(glow):
    P = Part()
    fittings(P)
    flashings(P)
    gate(P)
    facade(P)
    lamps(P, glow)
    return P


# ---------------------------------------------------------------- outline
def outline(mat, coll):
    """Inverted hull (what Solidify + Flip Normals leaves once the inner layer is gone), one closed shell per solid
    round its flashings: seen from anywhere only a shell's far side shows, so nothing hangs in the gate."""
    bm = bmesh.new()
    k = INK_W

    def shell(prof, frame, t0, t1):
        n = len(prof)
        a, b = ([bm.verts.new(frame(*p, t)) for p in prof] for t in (t0, t1))
        faces = [bm.faces.new([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]]) for i in range(n)]
        faces += [bm.faces.new(a[::-1]), bm.faces.new(b)]
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        bmesh.ops.reverse_faces(bm, faces=faces)

    def box(x0, x1, y0, y1, z1, z0=0.0):
        shell([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], lambda a, b, t: V((a, b, t)), z0, z1)
    o, g, z = 0.06 + k, GATE_X - 0.06 - k, GATE_Z - 0.04 - k  # the flashings stick out 0.06
    for s in (-1, 1):
        box(*sorted((s * (HX + o), s * (IX - k))), -HY, HY, line(HX))
    gable = [(HX + o, line(HX + o)), (0, RIDGE), (-HX - o, line(HX + o))]
    shell([(-HX - o, 0), (HX + o, 0)] + gable, lambda a, b, t: V((a, t, b)), IY - k, HY + o)
    shell([(-HX - o, 0), (-g, 0), (-g, z), (g, z), (g, 0), (HX + o, 0)] + gable, lambda a, b, t: V((a, t, b)), -HY - 0.09 - k, -IY + k)
    # the roof with its verges and gutters
    e, up, dn = HX + 0.50 + k, 0.38 + k, -0.10 - k
    shell([(-e, line(e) + dn), (0, RIDGE + dn), (e, line(e) + dn), (e, line(e) + up), (0, RIDGE + up), (-e, line(e) + up)],
          lambda a, b, t: V((a, t, b)), -HY - OVER - 0.08 - k, HY + OVER + 0.08 + k)
    # nothing lies on the ground
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.z < 1e-4 for v in f.verts)], context="FACES")
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.loops.layers.uv.new("UVMap")
    me = bpy.data.meshes.new("Hangar_Outline")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new("Hangar_Outline", me)
    ob.visible_shadow = False
    coll.objects.link(ob)
    return ob


# ---------------------------------------------------------------- checks, previews, export
BOX = {"Hangar_Floor", "Hangar_Wall_Left", "Hangar_Wall_Right", "Hangar_Front_Pillar_Left", "Hangar_Front_Pillar_Right"}
HULL = {"Hangar_Wall_Back", "Hangar_Front_Header", "Hangar_Roof_Left", "Hangar_Roof_Right"}
SHOW = {"Hangar_SteelFrame", "Hangar_Details", "Hangar_Lights_Neon", "Hangar_Outline"}


def check(obs, where):
    count = {o.name: tris(o) for o in obs}
    body = sum(n for k, n in count.items() if k != "Hangar_Outline")
    print(where, count, "model", body, "with outline", sum(count.values()))
    assert set(count) == BOX | HULL | SHOW, sorted(set(count) ^ (BOX | HULL | SHOW))
    assert 5000 <= body <= 9500 and sum(count.values()) <= 13000, f"triangle budget: {body}"
    assert max(count.values()) < 8000, "MeshPart budget"
    for o in obs:
        assert (o.scale - V((1, 1, 1))).length < 1e-5 and o.location.length < 1e-5, f"{o.name} transform"
        assert max(abs(c) for c in o.rotation_euler) < 1e-5, f"{o.name} rotation"
        bm = bmesh.new()
        bm.from_mesh(o.data)
        for f in bm.faces:
            assert len(f.verts) == 3 and f.calc_area() > 1e-7, f"{o.name}: n-gon or sliver at {tuple(f.calc_center_median())}"
        assert all(v.link_faces for v in bm.verts), f"{o.name}: loose vertex"
        for e in bm.edges:
            at = tuple(round(c, 3) for c in (e.verts[0].co + e.verts[1].co) / 2)
            assert len(e.link_faces) in (1, 2), f"{o.name}: non-manifold edge at {at}"
            assert o.name == "Hangar_Outline" or len(e.link_faces) == 1 or e.is_contiguous, f"{o.name}: flipped normals at {at}"
        if o.name != "Hangar_Outline":
            n = len(bm.verts)
            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
            assert len(bm.verts) == n, f"{o.name}: double vertices"
        bm.free()
    check_solids({o.name: o for o in obs})


def bounds(o):
    c = [v.co for v in o.data.vertices]
    return V([min(p[i] for p in c) for i in range(3)]), V([max(p[i] for p in c) for i in range(3)])


def check_solids(by):
    """The brief's sizes, convex collision, and a drivable gate and interior."""
    def near(a, b, what):
        assert abs(a - b) < 2e-3, f"{what}: {a} instead of {b}"
    lo, hi = bounds(by["Hangar_Floor"])
    for a, b in zip((*lo, *hi), (-12, -13, -0.15, 12, 13, 0)):
        near(a, b, "floor")
    assert tris(by["Hangar_Floor"]) == 12
    for n in ("Left", "Right"):
        lo, hi = bounds(by["Hangar_Wall_" + n])
        near(hi.y - lo.y, 26, "wall length"), near(hi.x - lo.x, 0.35, "wall thickness"), near(lo.z, 0, "wall foot")
        near(max(v.co.z for v in by["Hangar_Wall_" + n].data.vertices if abs(abs(v.co.x) - HX) < 1e-4), 7.6, "eaves")
        lo, hi = bounds(by["Hangar_Front_Pillar_" + n])
        near(hi.x - lo.x, 1.5, "pillar width")
        lo, hi = bounds(by["Hangar_Roof_" + n])
        near(hi.x - lo.x, 12.2, "roof half"), near(hi.y - lo.y, 26.4, "roof length")
    lo, hi = bounds(by["Hangar_Wall_Back"])
    near(hi.z, 9.4, "ridge"), near(hi.x - lo.x, 24, "back wall")
    lo, hi = bounds(by["Hangar_Front_Header"])
    near(lo.z, 6.4, "gate height"), near(hi.x - lo.x, 21, "gate width")
    assert 8 <= math.degrees(math.atan(SLOPE)) <= 10
    for n in BOX | HULL:
        me = by[n].data
        for p in me.polygons:  # convex: everything lies behind every face
            for v in me.vertices:
                assert (v.co - me.vertices[p.vertices[0]].co).dot(p.normal) < 1e-3, f"{n} is not convex"
    # with those collisions nothing stands in the gate or in the hall (Box = the bounds, Hull = the solid itself)
    room = (V((-GATE_X, -HY - 2, 0)), V((GATE_X, -IY, GATE_Z))), (V((-IX, -IY, 0)), V((IX, IY, GATE_Z)))
    for n in BOX | HULL:
        lo, hi = bounds(by[n])
        for a, b in room:
            assert any(hi[i] <= a[i] + 1e-3 or lo[i] >= b[i] - 1e-3 for i in range(3)), f"{n} blocks the way"
    # the hall is empty: between the frames there is nothing under the rafters but what hangs or stands at the walls
    for n in SHOW - {"Hangar_Outline"}:
        for v in by[n].data.vertices:
            p = v.co
            if abs(p.x) < 9.4 and -IY + 0.5 < p.y < IY - 0.7 and 0.05 < p.z < GATE_Z:
                raise AssertionError(f"{n} stands in the hall at {tuple(p)}")
    # every shell of the outline is inside out (signed volume; the missing ground faces lie in z = 0 and add nothing)
    bm = bmesh.new()
    bm.from_mesh(by["Hangar_Outline"].data)
    left = set(bm.faces)
    while left:
        shell, todo = set(), [next(iter(left))]
        while todo:
            f = todo.pop()
            if f not in shell:
                shell.add(f)
                todo += [g for e in f.edges for g in e.link_faces]
        left -= shell
        vol = sum(f.verts[0].co.dot(f.verts[1].co.cross(f.verts[2].co)) for f in shell) / 6
        assert vol < -1, f"outline shell not inverted: {vol}"
    bm.free()
    # no outline face shows in the opening, from outside in or from inside out
    o = by["Hangar_Outline"].data
    tree = BVHTree.FromPolygons([v.co for v in o.vertices], [tuple(p.vertices) for p in o.polygons])
    for x in np.linspace(-9.9, 9.9, 12):
        for z in np.linspace(0.3, 6.1, 8):
            for a, b in ((V((x * 0.4, -40, 2)), V((x, -13, z))), (V((x * 0.4, 5, 2)), V((x, -13, z)))):
                d = (b - a).normalized()
                hit = tree.ray_cast(a, d, (b - a).length + 0.6)
                while hit[0] is not None:
                    assert hit[1].dot(d) > 0 or abs(hit[0].y + HY) > 0.8, f"outline in the gate at {tuple(hit[0])}"
                    a = hit[0] + d * 1e-3
                    hit = tree.ray_cast(a, d, max(0.0, (b - a).dot(d)) + 0.6)


SHOTS = (("ref", (13.6, -36, 2.0), (-1.2, 0, 4.9), 30), ("34", (-30, -34, 13), (0, 0, 3.6), 32),
         ("front", (0, -42, 4.5), (0, 0, 4.6), 32), ("inside", (7.5, -12.0, 2.2), (-5.5, 9, 4.6), 18),
         ("inside_left", (6.5, 4.5, 2.0), (-11, -4.5, 3.0), 20), ("inside_back", (-4, -2, 2.0), (7.5, 12, 3.0), 22),
         ("out", (1.5, 9.5, 2.0), (-0.5, -13, 4.6), 18), ("gate", (-5.4, -17.5, 2.4), (-11, -12.6, 4.2), 26),
         ("facade", (6, -24, 5.5), (6.5, -13, 7.3), 34), ("back", (26, 34, 14), (0, 2, 3.5), 32),
         ("roof", (9, -30, 26), (0, 0, 5), 34), ("door", (6.6, 8.4, 1.8), (10.2, 12.6, 1.5), 28))


def preview(only=None):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    w = bpy.data.worlds.new("Preview")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.74, 0.78, 0.83, 1), 0.85
    coll = bpy.data.collections.new("Preview")
    sc.collection.children.link(coll)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.rotation_euler = 1.6, (math.radians(48), 0, math.radians(-28))
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    gm = bpy.data.meshes.new("Ground")
    gm.from_pydata([(-150, -150, -0.06), (150, -150, -0.06), (150, 150, -0.06), (-150, 150, -0.06)], [], [(0, 1, 2, 3)])
    gm.materials.append(H.material("Mat_Preview_Ground", col=hexc("#9AA39A")))
    for o in (sun, cam, bpy.data.objects.new("Ground", gm)):
        coll.objects.link(o)
    sc.camera = cam
    for name, loc, at, lens in SHOTS:
        if only and name not in only:
            continue
        cam.location, cam.data.lens = loc, lens
        cam.rotation_euler = (V(at) - V(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(HERE, f"preview_{name}.png")
        bpy.ops.render.render(write_still=True)
    for o in list(coll.objects):
        bpy.data.objects.remove(o)
    bpy.data.collections.remove(coll)


def export(obs):
    sc = bpy.context.scene
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    sc.unit_settings.scale_length = 0.01  # so 1 unit of the FBX is 1 stud, see helipad.export
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(HERE, "Hangar.fbx"), use_selection=True, object_types={"MESH"},
        global_scale=1 / STUD, apply_scale_options="FBX_SCALE_UNITS", bake_space_transform=True,
        mesh_smooth_type="EDGE", use_triangles=True, path_mode="COPY", embed_textures=True,
        add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")
    sc.unit_settings.scale_length = 1.0


def check_fbx(obs):
    """Re-import into a throwaway scene: names, counts, size in studs, textures."""
    want = {o.name: (tris(o), *(b / STUD for b in bounds(o))) for o in obs}
    before = set(bpy.data.objects)
    tmp = bpy.data.scenes.new("FbxCheck")
    tmp.unit_settings.scale_length = 0.01
    with bpy.context.temp_override(scene=tmp, view_layer=tmp.view_layers[0]):
        bpy.ops.import_scene.fbx(filepath=os.path.join(HERE, "Hangar.fbx"))
    new = [o for o in bpy.data.objects if o not in before]
    got = {o.name.split(".")[0]: o for o in new}
    assert set(got) == set(want), f"FBX holds {sorted(got)}"
    for k, o in got.items():
        n, lo, hi = want[k]
        c = [o.matrix_world @ v.co for v in o.data.vertices]
        lo2, hi2 = V([min(p[i] for p in c) for i in range(3)]), V([max(p[i] for p in c) for i in range(3)])
        assert tris(o) == n, k
        assert (lo - lo2).length < 0.02 and (hi - hi2).length < 0.02, f"{k}: {lo2} {hi2} instead of {lo} {hi}"
        assert k in ("Hangar_Outline", "Hangar_Lights_Neon") or o.data.uv_layers, f"{k}: no UVs"
    raw = open(os.path.join(HERE, "Hangar.fbx"), "rb").read()
    assert raw.count(b"\x89PNG\r\n\x1a\n") == 3, "three textures embedded"
    for o in new:
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    bpy.data.scenes.remove(tmp)
    lo, hi = (V([f(w[i][k] for w in want.values()) for k in range(3)]) for i, f in ((1, min), (2, max)))
    print("FBX ok, studs", [round(c, 1) for c in hi - lo])


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = "METRIC", 1.0
    coll = bpy.data.collections.new("Hangar_Comic_Roblox")
    sc.collection.children.link(coll)

    used = strips()
    for run in range(2):
        glow = Part()
        sol, frame, det = solids(), steel(), details(glow)
        if run == 0:
            H.ATLAS.plan()
    b = H.ATLAS.bins[0]
    print("trim sheet: strips", used, "px, tiles up to", b[5] + b[6], "px of", N)

    def image(name, rgb):
        return H.save_image(name, np.dstack([np.clip(rgb, 0, 1), np.ones((N, N))]))
    mats = {"panels": H.material("Mat_Hangar_Panels", img=image("Tex_Hangar_Panels.png", panels_texture())),
            "floor": H.material("Mat_Hangar_Floor", img=image("Tex_Hangar_Floor.png", floor_texture())),
            "trim": H.material("Mat_Hangar_Trim", img=image("Tex_Hangar_Trim.png", H.ATLAS.rgb))}
    obs = [p.object("Hangar_" + k, mats["floor" if k == "Floor" else "panels"], coll) for k, p in sol.items()]
    obs.append(frame.object("Hangar_SteelFrame", mats["trim"], coll))
    obs.append(det.object("Hangar_Details", mats["trim"], coll))
    obs.append(glow.object("Hangar_Lights_Neon", H.material("Mat_Neon_Light", col=NEON, emit=1.0), coll))
    obs.append(outline(H.material("Mat_Comic_Outline", col=INK), coll))
    if "draft" in args:
        print({o.name: tris(o) for o in obs})
    else:
        check(obs, "scene")
        H.check_zfight([o for o in obs if o.name != "Hangar_Outline"])
    export(obs)
    check_fbx(obs)
    for o in obs:  # Roblox recentres every MeshPart on its box: where each one goes, studs, Roblox axes
        lo, hi = (p / STUD for p in bounds(o))
        m, s = (lo + hi) / 2, hi - lo
        print("  ", o.name, "centre", [round(x, 3) for x in (-m.x, m.z, m.y)], "size", [round(x, 3) for x in (s.x, s.z, s.y)])
    if "norender" not in args:
        preview([a for a in args if a != "draft"])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "hangar.blend"), compress=True)


if __name__ == "__main__":
    main()
