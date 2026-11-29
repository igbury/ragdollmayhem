# Comic (cel-shaded) white rectangular folding garden pool for Roblox: Pool_Body, _Buttresses, _Water, _Folded_Prop,
# _Outline. Atlas, geometry and paint helpers come from assets/helipad/helipad.py.
#   blender -b --factory-startup -P assets/pool/pool.py
# Writes next to this file: Pool.fbx (textures embedded), Pool_Atlas_1024.png, Pool_Water_512.png, pool.blend,
# preview_*.png. Asserts the whole checklist, on the scene and on the re-imported FBX.
# Axes: metres, +Z up, front to -Y, ground at Z = 0. FBX is written in studs (1 stud = 0.28 m).
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "helipad"))
import helipad as H  # noqa: E402
from helipad import STUD, Part, dots, hexc, over, rot, tris  # noqa: E402

H.HERE = HERE
H.INK = INK = hexc("#1D232A")
WHITE, SHADE, HI = hexc("#F2F6FA"), hexc("#CBD8E6"), hexc("#F8FBFE")
DEEP = hexc("#AEBFD0")  # under the rim
DOT = hexc("#A9CDE4")  # halftone strip
WET = [hexc("#CDEFF9"), hexc("#A6E2F5"), hexc("#7FD2EF")]  # under water, from the top
WET_SEAM, WET_LO = hexc("#4FAFD0"), hexc("#69C3E4")
CYAN, OUTLINE = hexc("#2BC4F3"), hexc("#1A1F26")

# what the game's three pools are filled with: the liquid's flat tone, deeper mid cell, the halo round its lines, the
# lines, the shade by the wall, the foam, and alpha | the atlas: halftone strip, walls under it x3, seams, corners
LIQUIDS = {
    "Acid": ("#7BE01F", "#53BC10", "#B4F23A", "#EEFF9A", "#3F9A10", "#DDFF7A", 0.80,
             "#8FD84A", "#E4F7B8", "#BDEB70", "#8FD63A", "#4E9A18", "#74BE28"),
    "Lava": ("#C22E0C", "#4A120A", "#FF7A14", "#FFE04A", "#7A1C0A", "#FFB01E", 1.0,
             "#FF9A4A", "#FFD9B0", "#FF9E58", "#E2561E", "#8A260C", "#C23C12"),
    "Electric": ("#1F7BFF", "#1558DC", "#59C8FF", "#FFF58A", "#1246B8", "#E8F8FF", 0.82,
                 "#F2D23C", "#CDE6FF", "#8FC2FF", "#4F95FF", "#1E56C8", "#3A7CEC"),
}

HX, HY, Z_FLOOR, Z_WATER = 1.6, 0.9, 0.04, 0.53
THICK, NX, NY = 0.08, 6, 3
GROOVE, GROOVE_W = 0.006, 0.007  # depth, half width: steeper than the auto smooth angle, so panels stay flat
SMOOTH = math.radians(35)
# the wall's section: inward offset from the wall's face, z, corner chamfer, and which way a groove pushes the row
ROWS = [(0.0, 0.0, 0.035, (1, 0)), (0.0, 0.58, 0.035, (1, 0)), (-0.02, 0.605, 0.04, (1, 0)),
        (-0.02, 0.675, 0.04, (1, 0)), (0.0, 0.70, 0.038, (0, -1)), (0.058, 0.70, 0.032, (0, -1)),
        (THICK, 0.68, 0.03, (-1, 0)), (THICK, Z_FLOOR, 0.03, (-1, -1))]
BANDS = ["wall", "soffit", "rim", "lip_out", "top", "lip_in", "inner"]
BUTT_W, BUTT_H, BUTT_OUT = 0.26, 0.46, 0.26
BUTT_LONG = (-0.8, 0.0, 0.8)
PPM, SIZE = 200, H.SIZE


class Atlas(H.Atlas):
    def __init__(self):
        super().__init__()
        self.rgb[:] = WHITE
        self.wide = [[0, 0, 650, 710, 0, 0, 0]]  # the long sides and the floor
        self.bins = self.rest = [[650, 0, SIZE, SIZE, 650, 0, 0], [0, 710, 650, SIZE, 0, 710, 0]]

    def tile(self, key, size, paint, ppm=PPM, pad=5):  # 10 px between islands: margin 0.0098
        self.bins = self.wide if size[0] > 2.5 else self.rest
        return super().tile(key, size, paint, ppm, pad)


# ---------------------------------------------------------------- paint
def seam_ink(img, x, y, ppm, lines, col, width):
    """Hand drawn verticals: they swell, thin out and sway a little."""
    for i, s in enumerate(lines):
        sway = 0.0016 * np.sin(y * 13 + i * 1.7)
        w = width * (1 + 0.28 * np.sin(y * 9 + i * 2.3))
        img = over(img, col, w / 2 - abs(x - s - sway) * ppm + 0.5)
    return img


def halftone(img, col, x, y, ppm, d, reach):
    """Flat tone where d < 0, breaking up into dots over `reach` beyond it."""
    g = np.clip(1 - d / reach, 0, 1) * (d > 0)
    img = over(img, col, dots(x, y, 8 / ppm, 0.60 * g) * 8 + 0.5 * (g > 0))
    return over(img, col, -d * ppm + 0.5)


def band_paint(band, a, seams, corner, butts):
    """One band of the wall; x runs along the side (0..2a), y up the section from the band's first row."""
    def paint(x, y, ppm):
        s, img = x - a, np.ones(x.shape + (3,))
        ends = 1e9 if corner else (a - {"rim": 0.02, "inner": 0.11}.get(band, 0.035) - abs(s)) * ppm
        if band == "wall":
            img = halftone(img * WHITE, SHADE, x, y, ppm, y - 0.09, 0.085)
            if not corner:
                for q in (*seams, a - 0.03):  # a flat shade down the left of every seam and at the corners
                    w = 0.030 + 0.05 * np.clip(0.3 - y, 0, 1)
                    img = over(img, SHADE, np.minimum(s - q + w, q - s) * ppm + 0.5)
                for q in butts:  # the wedge's shadow on the wall
                    d = abs(s - q) - BUTT_W / 2
                    img = over(img, SHADE, np.minimum(0.032 - d, 0.020 + BUTT_H - y) * ppm + 0.5)
            cell, t = 0.0235, abs(y - 0.527)  # halftone strip
            img = over(img, DOT, np.where(t < 0.03, dots(x, y - 0.527, cell, 0.40 - 3 * t) * cell * ppm + 0.5, 0))
            img = over(img, SHADE, (y - 0.565) * ppm + 0.5)
            img = over(img, INK, (y - 0.580) * ppm + 1.8)
            img = over(img, INK, 1.5 - y * ppm)
            for q in seams:  # a light stroke to the right of a seam, a few pen ticks at its foot
                img = over(img, HI, np.minimum(1.4 - abs(s - q - 0.018) * ppm, (0.22 - abs(y - 0.27)) * ppm))
                for k in range(3):
                    img = over(img, INK, np.minimum(0.9 - abs(s - q + 0.020 + 0.016 * k) * ppm,
                                                    (0.075 - 0.02 * k - abs(y - 0.09)) * ppm))
        elif band == "soffit":
            img = img * DEEP
        elif band == "rim":
            img = over(img * WHITE, SHADE, (0.024 - y) * ppm + 0.5)
            img = over(img, INK, 1.7 - y * ppm)
        elif band == "lip_out":
            img = img * HI
        elif band == "lip_in":
            img = over(img * HI, INK, (y - 0.0285) * ppm + 1.6)
        elif band == "top":
            img = over(img * WHITE, SHADE, (y - 0.046) * ppm + 0.5)
        else:  # inner, y runs down from the rim
            z = 0.68 - y
            img = over(img * WHITE, SHADE, (z - 0.645) * ppm + 0.5)
            img = over(img, WET[0], (Z_WATER - z) * ppm + 0.5)
            img = halftone(img, WET[1], x, y, ppm, z - 0.38, 0.07)
            img = halftone(img, WET[2], x, y, ppm, z - 0.20, 0.07)
            img = over(img, CYAN, 1.5 - abs(z - Z_WATER) * ppm)
            img = over(img, WET_LO, (Z_FLOOR + 0.035 - z) * ppm + 0.5)
            img = over(img, WET_SEAM, 1.2 - (z - Z_FLOOR) * ppm)
            img = np.where((z < Z_WATER)[..., None], seam_ink(img, s, y, ppm, seams, WET_SEAM, 2.8),
                           seam_ink(img, s, y, ppm, seams, INK, 3.2))
            return over(img, WET_SEAM, 1.0 - ends)
        img = seam_ink(img, s, y, ppm, seams, INK, 4.2 if band == "wall" else 3.2)
        return over(img, INK, 1.6 - ends) if band in ("wall", "rim") else img
    return paint


def floor_paint(a, b):
    def paint(x, y, ppm):
        s, t = x - a, y - b
        edge = np.minimum(a - abs(s), b - abs(t))
        img = halftone(np.ones(x.shape + (3,)) * WET[2], WET_LO, x, y, ppm, edge - 0.07, 0.10)
        # a light stroke in the upper left of every panel
        px, py = np.mod(s + HX, 2 * HX / NX), np.mod(t + HY, 2 * HY / NY)
        left = np.minimum(1.6 - abs(px - 0.04) * ppm, np.minimum(py - 0.30, 0.55 - py) * ppm)
        top = np.minimum(1.6 - abs(py - 0.56) * ppm, np.minimum(px - 0.05, 0.28 - px) * ppm)
        img = over(img, WET[1], np.minimum(np.maximum(left, top), (edge - 0.06) * ppm))
        img = seam_ink(img, s, y, ppm, seams_of(HX, NX), WET_SEAM, 2.8)
        img = seam_ink(img, t, x, ppm, seams_of(HY, NY), WET_SEAM, 2.8)
        return over(img, WET_SEAM, 1.3 - edge * ppm)
    return paint


def slope_extra(img, x, y, ppm):
    """A sunk panel drawn on a wedge's slope: its ink frame, shaded at the top and left."""
    cx, cy, hx, hy = 0.11, 0.245, 0.058, 0.155
    d = np.maximum(abs(x - cx) - hx, abs(y - cy) - hy) * ppm
    img = over(img, SHADE, np.minimum(-d, np.maximum((cx - hx + 0.022) - x, y - (cy + hy - 0.022)) * ppm) + 0.5)
    return over(img, INK, 1.7 - abs(d))


def fold_top(img, x, y, ppm):
    d = np.maximum(abs(x - 0.366) - 0.315, abs(y - 0.231) - 0.18) * ppm
    g = np.clip((x * 0.6 - y * 0.8 + 0.02) / 0.35, 0, 1)
    img = over(img, SHADE, np.minimum(dots(x, y, 8 / ppm, 0.6 * g) * 8, -d) + 0.5 * (g > 0))
    return over(img, INK, 1.6 - abs(d))


# ---------------------------------------------------------------- parts
def seams_of(half, n):
    return [-half + 2 * half * i / n for i in range(1, n)]


def grooved(seams):
    """(position, pushed in?) of every column at the seams."""
    return [c for s in seams for c in ((s - GROOVE_W, 0), (s, 1), (s + GROOVE_W, 0))]


def body(P, panels=True):
    """One open sheet: outer wall, rim, inner wall, floor. panels=False is the plain shell the outline grows from."""
    for side in range(4):
        M = rot(90 * side)
        a, b, n = (HX, HY, NX) if side % 2 == 0 else (HY, HX, NY)
        seams = seams_of(a, n)
        cols = grooved(seams) if panels else []

        def at(row, s, push=0):
            d, z, _, (pd, pz) = ROWS[row]
            return M @ V((s, -(b - d - GROOVE * pd * push), z + GROOVE * pz * push))
        for i, band in enumerate(BANDS):
            (d0, z0, c0, _), (d1, z1, c1, _) = ROWS[i], ROWS[i + 1]
            h, r = math.hypot(d1 - d0, z1 - z0), z1 - z0
            e0, e1 = a - d0 - c0, a - d1 - c1
            lower, upper = [(-e0, 0), *cols, (e0, 0)], [(-e1, 0), *cols, (e1, 0)]
            x0, y0, k = H.ATLAS.tile((band, side % 2), (2 * a, h), band_paint(
                band, a, seams, False, BUTT_LONG if side % 2 == 0 else (0.0,)))
            for j in range(len(lower) - 1):
                q = [(i, *lower[j], 0), (i, *lower[j + 1], 0), (i + 1, *upper[j + 1], h), (i + 1, *upper[j], h)]
                pts = [at(row, s, p) for row, s, p, _ in q]
                P.quad(pts, sum(pts, V()) / 4 - M @ V((0, -r, d1 - d0)),
                       [((x0 + (s + a) * k) / SIZE, (y0 + t * k) / SIZE) for _, s, _, t in q])
            # the corner to the next side
            x0, y0, k = H.ATLAS.tile((band, "corner"), (0.06, h), band_paint(band, 0.03, [], True, ()))
            pts = [M @ V(p) for p in ((e0, -(b - d0), z0), (a - d0, -(b - d0 - c0), z0),
                                      (a - d1, -(b - d1 - c1), z1), (e1, -(b - d1), z1))]
            P.quad(pts, sum(pts, V()) / 4 - M @ V((r * 0.7071, -r * 0.7071, d1 - d0)),
                   [((x0 + s * k) / SIZE, (y0 + t * k) / SIZE) for s, t in ((0, 0), (0.06, 0), (0.06, h), (0, h))])
    if not panels:
        return P
    a, b, c = HX - THICK, HY - THICK, ROWS[-1][2]
    xs, ys = ([(-e, 0), *grooved(seams_of(f, n)), (e, 0)] for e, f, n in ((a, HX, NX), (b, HY, NY)))
    x0, y0, k = H.ATLAS.tile("floor", (2 * a, 2 * b), floor_paint(a, b))

    def corner(i, j):
        (x, px), (y, py) = xs[i], ys[j]
        z = Z_FLOOR - GROOVE * max(px, py)
        sx, sy = math.copysign(1, x), math.copysign(1, y)
        if abs(x) == a and abs(y) == b:  # the chamfered corner of the room, counter-clockwise
            two = [V((x, y - sy * c, z)), V((x - sx * c, y, z))]
            return two if sx * sy > 0 else two[::-1]
        # a seam runs on into the wall's groove
        return [V((x + sx * GROOVE * py * (abs(x) == a), y + sy * GROOVE * px * (abs(y) == b), z))]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            pts = [p for u, v in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)) for p in corner(u, v)]
            P.quad(pts, sum(pts, V()) / len(pts) - V((0, 0, 1)),
                   [((x0 + (p.x + a) * k) / SIZE, (y0 + (p.y + b) * k) / SIZE) for p in pts])
    return P


def buttresses(P):
    ch, w, back = 0.02, BUTT_W / 2, -0.010  # sunk behind the wall's grooves
    F = [(BUTT_OUT, 0.0), (BUTT_OUT, 0.04), (0.035, BUTT_H), (back, BUTT_H)]
    S = [(BUTT_OUT - ch, 0.0), (BUTT_OUT - ch, 0.035), (0.026, BUTT_H - ch), (back, BUTT_H - ch)]
    for side in range(4):
        P.M = rot(90 * side)
        for s in BUTT_LONG if side % 2 == 0 else (0.0,):
            def at(p, t):
                return V((s + t, -(HX if side % 2 else HY) - p[0], p[1]))
            mid = at((0.05, 0.12), 0)
            for i, (key, col, kw) in enumerate((
                    ("toe", (SHADE, None, None), {"ink": "h", "width": 1.2}),
                    ("slope", (WHITE, SHADE, HI), {"shade": 0.22, "extra": slope_extra, "width": 2.2}),
                    ("cap", (HI, None, None), {"up": (0, 1, 0), "ink": "none"}))):
                P.face([at(F[i], ch - w), at(F[i], w - ch), at(F[i + 1], w - ch), at(F[i + 1], ch - w)], mid,
                       f"butt_{key}", *col, ppm=PPM, **kw)
                for sg in (-1, 1):
                    P.flat([at(F[i], sg * (w - ch)), at(F[i + 1], sg * (w - ch)), at(S[i + 1], sg * w), at(S[i], sg * w)],
                           mid, HI if i else SHADE)
            for sg, col, lo in ((-1, WHITE, SHADE), (1, SHADE, DEEP)):  # the left side catches the light
                P.face([at((back, 0), sg * w)] + [at(p, sg * w) for p in S], mid, f"butt_side{sg}", col, lo, None,
                       ppm=PPM, width=2.2, shade=0.2)
    return P


def water(P):
    a, b, nx, ny = HX - THICK + 0.01, HY - THICK + 0.01, 8, 5

    def p(i, j):
        edge = i in (0, nx) or j in (0, ny)
        return V((-a + 2 * a * i / nx, -b + 2 * b * j / ny, Z_WATER + (0 if edge else 0.015 * math.sin(i * 2.1 + j * 1.3))))
    for i in range(nx):
        for j in range(ny):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            pts = [p(*c) for c in q]
            P.quad(pts, sum(pts, V()) / 4 - V((0, 0, 1)), [(u / nx, v / ny) for u, v in q])
    return P


def folded(P, x0=2.55, n=11):
    """The pool folded up like an accordion: flat panels, every second one a little out, straps on alternate ends."""
    hx, hy, t, ch, gap = 0.375, 0.24, 0.035, 0.009, 0.004
    for k in range(n):
        z, cx = k * (t + gap), x0 + (0.012 if k % 2 else -0.012)
        rings = [[V((cx + sx * (hx - i), sy * (hy - i), z + dz)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                 for dz, i in ((0, ch), (ch, 0), (t - ch, 0), (t, ch))]
        mid = V((cx, 0, z + t / 2))
        for j in range(4):
            lo, side, top = ([rings[i][j], rings[i][(j + 1) % 4], rings[i + 1][(j + 1) % 4], rings[i + 1][j]] for i in range(3))
            P.flat(lo, mid, INK)  # the gap between two panels: a solid comic line
            P.flat(side, mid, SHADE if j in (1, 2) else WHITE)
            P.flat(top, mid, HI)
        P.face(rings[3], mid, "fold_top", WHITE, None, HI, up=(0, 1, 0), ppm=PPM, width=2.6, extra=fold_top)
        if k:
            P.flat(rings[0], mid, DEEP)
    for k in range(n - 1):  # fold straps
        sg = 1 if k % 2 else -1
        e, z0, z1 = x0 + sg * (hx + 0.012), k * (t + gap) + t / 2 + 0.006, (k + 1) * (t + gap) + t / 2 - 0.006
        lo, hi = ([V((e + sg * o, y, z)) for y, o in ((-0.11, -0.03), (-0.10, 0.014), (0.10, 0.014), (0.11, -0.03))]
                  for z in (z0, z1))
        mid = V((e - sg * 0.05, 0, (z0 + z1) / 2))
        for i in range(3):
            q = [lo[i], lo[i + 1], hi[i + 1], hi[i]]
            if i == 1:
                P.face(q, mid, "strap", SHADE, None, None, ppm=PPM, width=1.1)
            else:
                P.flat(q, mid, DEEP)
        P.flat(hi, mid, HI)
    return P


def skirt(line, sources):
    """The ink on the ground: from the foot of the model out to the foot of its hull, just above the grass."""
    foot = [v.co for o in sources for v in o.data.vertices if v.co.z < 1e-5]
    bm = bmesh.new()
    bm.from_mesh(line.data)
    for e in [e for e in bm.edges if e.is_boundary and all(v.co.z < 1e-4 for v in e.verts)]:
        out = [v.co.copy() for v in e.verts]
        pts = [*out, *(min(foot, key=lambda p: (p - q).length) for q in out[::-1])]
        f = bm.faces.new([bm.verts.new((p.x, p.y, 0.006)) for p in pts])
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    for f in bm.faces:
        for lp in f.loops:
            lp[bm.loops.layers.uv.active].uv = (0.5, 0.5)
    bm.to_mesh(line.data)
    bm.free()


# ---------------------------------------------------------------- water texture
def water_texture(n=512, kind=None):
    a, b = HX - THICK + 0.01, HY - THICK + 0.01
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    x, y = x * 2 * a, y * 2 * b  # metres, so nothing is stretched on the sheet
    rng, step, soft = np.random.default_rng(7), 0.30, 2 * a / n
    pts = [((i + 0.5 + rng.uniform(-0.36, 0.36)) * step, (j + 0.5 + rng.uniform(-0.36, 0.36)) * step)
           for i in range(-1, int(2 * a / step) + 2) for j in range(-1, int(2 * b / step) + 2)]
    if kind == "Electric":  # zigzags in place of waves
        def zig(q):
            return abs(np.mod(q, 1) - 0.5) * 4 - 1
        x, y = x + 0.030 * zig(y * 9), y + 0.030 * zig(x * 8)
    wx, wy = x + 0.016 * np.sin(y * 21) + 0.008 * np.sin(y * 47), y + 0.016 * np.sin(x * 19 + 1) + 0.008 * np.sin(x * 43)
    D = np.sort(np.stack([np.hypot(wx - p, wy - q) for p, q in pts]), axis=0)
    gap, line = D[1] - D[0], 0.016 + 0.010 * np.sin(x * 4.1 + y * 5.3)
    base, deep, halo, ink, shade, froth, alpha, *_ = LIQUIDS.get(
        kind, ("#2BC4F3", "#17A9DD", "#6FDDF9", "#F4FCFF", "#12A0D6", "#F4FCFF", 0.66))
    halo_w, deep_at = {"Lava": (0.045, 0.085), "Electric": (0.030, 0.135)}.get(kind, (0.020, 0.135))

    def step_(d):
        return np.clip(d / soft + 0.5, 0, 1)
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * np.array([2 * b, 2 * a])[:, None, None]
    edge = np.minimum(np.minimum(x, 2 * a - x), np.minimum(y, 2 * b - y)) - 0.01  # from the wall
    width = 0.038 + 0.012 * np.sin((x + y) * 17) + 0.008 * np.sin((x + y) * 41 + 1)
    foam, rim = step_(width - edge), step_(width + 0.022 - edge)
    for _ in range(46):  # loose bubbles by the foam
        s, d, r = rng.uniform(0, 4 * (a + b)), rng.uniform(0.075, 0.15), rng.uniform(0.008, 0.019)
        p = ((s, d) if s < 2 * a else (s - 2 * a, 2 * b - d) if s < 4 * a else
             (d, s - 4 * a) if s < 4 * a + 2 * b else (2 * a - d, s - 4 * a - 2 * b))
        foam = np.maximum(foam, step_(r - np.hypot(x - p[0], y - p[1])))
    caustic = step_(line - gap) * (1 - rim)
    rgb = over(np.ones((n, n, 3)) * hexc(base), hexc(deep), step_(gap - deep_at))  # a deeper flat tone mid cell
    rgb = over(rgb, hexc(halo), step_(line + halo_w - gap))
    rgb = over(rgb, hexc(shade), rim)
    rgb = over(rgb, hexc(ink), caustic)
    rgb = over(rgb, hexc(froth), foam)
    if kind == "Acid":  # fat comic bubbles, inked, with a glint
        for _ in range(34):
            px, py, r = rng.uniform(0.2, 2 * a - 0.2), rng.uniform(0.2, 2 * b - 0.2), rng.uniform(0.018, 0.062)
            d = np.hypot(x - px, y - py)
            rgb = over(rgb, hexc("#2F6A0C"), step_(r + 0.011 - d))
            rgb = over(rgb, hexc("#A6EE38"), step_(r - d))
            rgb = over(rgb, hexc("#F6FFD0"), step_(r * 0.30 - np.hypot(x - px + r * 0.35, y - py - r * 0.35)))
    return np.dstack([rgb, np.maximum(np.minimum(alpha + 0.22 * caustic + 0.08 * rim, 1), 0.94 * foam)])


def game_liquid():
    """The liquid the game's pools hold: a finer sheet on bones (client/Fx sloshes them), as Pool_Liquid.fbx. A grid
    of bones, the sheet weighted bilinearly between them; what is at the walls hangs on Root and stays put."""
    a, b, nx, ny, bx, by = HX - THICK + 0.01, HY - THICK + 0.01, 18, 12, 6, 4
    sc = bpy.context.scene
    me = bpy.data.meshes.new("Pool_Liquid")
    grid = [(i / nx, j / ny) for j in range(ny + 1) for i in range(nx + 1)]
    me.from_pydata([(a * (2 * u - 1) / STUD, b * (2 * v - 1) / STUD, 0) for u, v in grid], [], [
        (j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i)
        for j in range(ny) for i in range(nx)])
    uv = me.uv_layers.new(name="UVMap")
    for lp in me.loops:
        uv.data[lp.index].uv = grid[lp.vertex_index]
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new("Pool_Liquid", me)
    rig = bpy.data.objects.new("Rig", bpy.data.armatures.new("Rig"))
    for o in (ob, rig):
        sc.collection.objects.link(o)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    root = rig.data.edit_bones.new("Root")
    root.head, root.tail = (0, 0, 0), (0, 0, 1)
    for i in range(1, bx):
        for j in range(1, by):
            bone = rig.data.edit_bones.new(f"B{i}_{j}")
            bone.head = (a * (2 * i / bx - 1) / STUD, b * (2 * j / by - 1) / STUD, 0)
            bone.tail, bone.parent = bone.head + V((0, 0, 1)), root
    bpy.ops.object.mode_set(mode="OBJECT")
    for k, (u, v) in enumerate(grid):
        i, j = min(int(u * bx + 1e-6), bx - 1), min(int(v * by + 1e-6), by - 1)
        fu, fv = u * bx - i, v * by - j
        for di, dj, w in ((0, 0, (1 - fu) * (1 - fv)), (1, 0, fu * (1 - fv)), (0, 1, (1 - fu) * fv), (1, 1, fu * fv)):
            inside = 0 < i + di < bx and 0 < j + dj < by
            name = f"B{i + di}_{j + dj}" if inside else "Root"
            if w > 1e-6:
                (ob.vertex_groups.get(name) or ob.vertex_groups.new(name=name)).add([k], w, "ADD")
    for v in me.vertices:
        assert abs(sum(g.weight for g in v.groups) - 1) < 1e-4 and len(v.groups) <= 4, "weights"
    ob.parent = rig
    ob.modifiers.new("Rig", "ARMATURE").object = rig
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    rig.select_set(True)
    sc.unit_settings.scale_length = 0.01
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(HERE, "Pool_Liquid.fbx"), use_selection=True, object_types={"MESH", "ARMATURE"},
        apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", use_triangles=True, add_leaf_bones=False,
        bake_anim=False, axis_forward="-Z", axis_up="Y")
    sc.unit_settings.scale_length = 1.0
    print("liquid", tris(ob), "tris", len(rig.data.bones), "bones")
    for o in (ob, rig):
        bpy.data.objects.remove(o)
    bpy.data.orphans_purge(do_recursive=True)


def game_textures():
    """The three pools of the game: each its own liquid and an atlas coloured to it (the layout stays the same)."""
    for kind, (*_, dot, w0, w1, w2, seam, low) in LIQUIDS.items():
        globals().update(DOT=hexc(dot), WET=[hexc(c) for c in (w0, w1, w2)], WET_SEAM=hexc(seam), WET_LO=hexc(low),
                         CYAN=hexc(LIQUIDS[kind][0]))
        H.ATLAS = Atlas()
        for part, build in ((Part(), body), (Part(), buttresses), (Part(), folded)):
            build(part).bm.free()
        H.save_image(f"Pool_{kind}_Atlas_1024.png", np.dstack([np.clip(H.ATLAS.rgb, 0, 1), np.ones((SIZE, SIZE))]))
        H.save_image(f"Pool_{kind}_512.png", water_texture(kind=kind))


# ---------------------------------------------------------------- checks, previews, export
def check(obs):
    count = {o.name: tris(o) for o in obs}
    pool = sum(count[k] for k in ("Pool_Body", "Pool_Buttresses", "Pool_Water"))
    print(count, "pool", pool, "with outline", pool + count["Pool_Outline"])
    assert 1000 <= pool <= 2200 and pool + count["Pool_Outline"] <= 3500, "triangle budget"
    assert 300 <= count["Pool_Folded_Prop"] <= 500, "triangle budget of the folded pool"
    for o in obs:
        assert (o.scale - V((1, 1, 1))).length < 1e-5 and o.location.length < 1e-5, f"{o.name} transform"
        assert max(abs(c) for c in o.rotation_euler) < 1e-5 and not o.modifiers, f"{o.name} rotation, modifiers"
        assert all(-1e-6 <= c <= 1 + 1e-6 for l in o.data.uv_layers[0].data for c in l.uv), f"{o.name}: UV outside 0..1"
        bm = bmesh.new()
        bm.from_mesh(o.data)
        assert all(len(f.verts) == 3 and f.calc_area() > 1e-7 for f in bm.faces), f"{o.name}: n-gon or sliver"
        assert all(v.link_faces for v in bm.verts), f"{o.name}: loose vertex"
        assert all(len(e.link_faces) in (1, 2) for e in bm.edges), f"{o.name}: non-manifold edge"
        assert all(e.is_contiguous for e in bm.edges if len(e.link_faces) == 2), f"{o.name}: flipped normals"
        assert all(v.co.z >= 0 for v in bm.verts), f"{o.name}: below ground"
        assert not any(all(v.co.z < 1e-5 for v in f.verts) for f in bm.faces), f"{o.name}: face on the ground"
        if o.name != "Pool_Outline":  # the hull pulls apart where a wedge's parts are one skin: checked on its sources
            n = len(bm.verts)
            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
            assert len(bm.verts) == n, f"{o.name}: double vertices"
        bm.free()


def check_shape(ob):
    """One open sheet with no hole but the one on the ground, facing out, the spec's size plus the rim."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for e in bm.edges:
        assert e.is_manifold or all(v.co.z < 1e-6 for v in e.verts), f"hole in the body at {tuple(e.verts[0].co)}"

    def size(co):
        return [round(max(c[i] for c in co) - min(c[i] for c in co), 4) for i in range(3)]
    foot, whole = size([v.co for v in bm.verts if v.co.z < 1e-6]), size([v.co for v in bm.verts])
    assert foot[:2] == [2 * HX, 2 * HY] and whole == [2 * HX + 0.04, 2 * HY + 0.04, 0.70], (foot, whole)
    for f in bm.faces:
        c = f.calc_center_median()
        if abs(f.normal.z) > 0.99:
            assert f.normal.z > 0, "a floor or rim face looks down"
        elif abs(f.normal.z) < 0.01:  # outer walls look away from the middle, inner ones toward it
            outer = max(abs(c.x) - HX, abs(c.y) - HY) > -THICK / 2
            assert (f.normal.x * c.x * (abs(f.normal.x) > 0.6) + f.normal.y * c.y * (abs(f.normal.y) > 0.6) > 0) == outer \
                or min(abs(f.normal.x), abs(f.normal.y)) > 0.3, f"wall face turned round at {tuple(c)}"
    bm.free()


def preview(obs):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    w = bpy.data.worlds.new("Preview")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.62, 0.74, 0.88, 1), 0.55
    coll = bpy.data.collections.new("Preview")
    sc.collection.children.link(coll)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.rotation_euler = 2.2, (math.radians(38), 0, math.radians(-30))
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    gm = bpy.data.meshes.new("Ground")
    gm.from_pydata([(-40, -40, -0.003), (40, -40, -0.003), (40, 40, -0.003), (-40, 40, -0.003)], [], [(0, 1, 2, 3)])
    gm.materials.append(H.material("Mat_Preview_Ground", col=hexc("#86A873")))
    for o in (sun, cam, bpy.data.objects.new("Ground", gm)):
        coll.objects.link(o)
    sc.camera = cam
    for name, loc, at, lens, hide in (
            ("34", (3.4, -5.6, 3.6), (0.45, 0.0, 0.2), 38, ()), ("top", (0, -0.01, 8), (0, 0, 0), 60, ("Folded",)),
            ("front", (0, -7.5, 1.0), (0, 0, 0.3), 50, ("Folded",)), ("wall", (1.9, -2.4, 1.15), (0.75, -0.8, 0.36), 40, ("Folded",)),
            ("inside", (-0.4, -1.75, 1.9), (0.2, 0.4, 0.2), 28, ("Folded", "Water")),
            ("folded", (3.7, -1.5, 1.05), (2.55, 0, 0.2), 50, ("Body", "Buttr", "Water", "Outline"))):
        for o in obs:
            o.hide_render = any(h in o.name for h in hide)
        cam.location, cam.data.lens = loc, lens
        cam.rotation_euler = (V(at) - V(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(HERE, f"preview_{name}.png")
        bpy.ops.render.render(write_still=True)
    for o in obs:
        o.hide_render = False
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
        filepath=os.path.join(HERE, "Pool.fbx"), use_selection=True, object_types={"MESH"},
        global_scale=1 / STUD, apply_scale_options="FBX_SCALE_UNITS", bake_space_transform=True,
        mesh_smooth_type="EDGE", use_triangles=True, path_mode="COPY", embed_textures=True,
        add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")
    sc.unit_settings.scale_length = 1.0


def check_fbx(obs):
    """Re-import: the same names, triangles and places, in studs, and both textures."""
    before, sc = set(bpy.data.objects), bpy.context.scene
    sc.unit_settings.scale_length = 0.01
    bpy.ops.import_scene.fbx(filepath=os.path.join(HERE, "Pool.fbx"))
    sc.unit_settings.scale_length = 1.0
    new = [o for o in bpy.data.objects if o not in before]
    got = {o.name.split(".")[0]: o for o in new}
    assert set(got) == {o.name for o in obs}, f"FBX holds {sorted(got)}"
    bpy.context.view_layer.update()
    for o in obs:
        g = got[o.name]
        assert tris(g) == tris(o), f"{o.name}: triangles changed"
        for i in range(3):
            for f in (min, max):
                want, have = f(v.co[i] for v in o.data.vertices) / STUD, f((g.matrix_world @ v.co)[i] for v in g.data.vertices)
                assert abs(want - have) < 0.01, f"{o.name}: axis {i} at {have}, not {want}"
    assert open(os.path.join(HERE, "Pool.fbx"), "rb").read().count(b"\x89PNG\r\n\x1a\n") == 2, "both textures embedded"
    print("FBX ok", {k: tris(o) for k, o in got.items()})
    for o in new:
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)


def main():
    for pool in (bpy.data.objects, bpy.data.collections, bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for x in list(pool):
            pool.remove(x)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = "METRIC", 1.0
    coll = bpy.data.collections.new("WhitePool_Comic_Roblox")
    sc.collection.children.link(coll)
    H.ATLAS = Atlas()

    parts = [("Pool_Body", body(Part())), ("Pool_Buttresses", buttresses(Part())), ("Pool_Folded_Prop", folded(Part()))]
    mat = H.material("Mat_Pool_Atlas", img=H.save_image(
        "Pool_Atlas_1024.png", np.dstack([np.clip(H.ATLAS.rgb, 0, 1), np.ones((SIZE, SIZE))])))
    obs = [p.object(name, mat, coll) for name, p in parts]
    wm = H.material("Mat_Pool_Water", img=H.save_image("Pool_Water_512.png", water_texture()), cull=False)
    tex, bsdf = (next(n for n in wm.node_tree.nodes if n.type == t) for t in ("TEX_IMAGE", "BSDF_PRINCIPLED"))
    wm.node_tree.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    wm.surface_render_method = "BLENDED"
    sheet = water(Part()).object("Pool_Water", wm, coll)
    for o in obs:
        o.data.set_sharp_from_angle(angle=SMOOTH)
    # the outline grows from the body without its panel grooves and floor: the same silhouette, far fewer triangles
    shell = body(Part(), panels=False).object("shell", mat, coll)
    line = H.outline([(shell, 0.02), (obs[1], 0.02)], H.material("Mat_Comic_Outline", col=OUTLINE), coll)
    line.name = line.data.name = "Pool_Outline"
    skirt(line, [shell, obs[1]])
    me = shell.data
    bpy.data.objects.remove(shell)
    bpy.data.meshes.remove(me)
    obs += [sheet, line]
    check(obs)
    check_shape(obs[0])
    H.check_zfight(obs[:-1])
    export(obs)
    check_fbx(obs)
    bpy.data.orphans_purge(do_recursive=True)
    print("atlas used up to y =", [b[5] + b[6] for b in H.ATLAS.wide + H.ATLAS.rest])
    for o in obs:  # Roblox recentres every MeshPart on its box: studs, Blender (x, y, z) is Roblox (-x, z, y)
        lo, hi = (V([f(v.co[i] for v in o.data.vertices) for i in range(3)]) / STUD for f in (min, max))
        m, s = (lo + hi) / 2, hi - lo
        print("  ", o.name, "centre", [round(x, 2) for x in (-m.x, m.z, m.y)], "size", [round(x, 2) for x in (s.x, s.z, s.y)])
    preview(obs)
    layout = dict(H.ATLAS.tiles)
    game_liquid()
    game_textures()
    assert H.ATLAS.tiles == layout, "the pools' atlases share one layout"
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "pool.blend"))


if __name__ == "__main__":
    main()
