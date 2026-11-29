# Comic (cel-shaded) round helipad for Roblox: Helipad_Base, _Stairs, _Brackets, _SafetyNet, _Lights, _Outline.
# One 1024 atlas for base/stairs/brackets: every face is mapped flat onto a tile painted in its own shape (ink along
# the edges, two flat tones, halftone), repeated faces share a tile. The net has its own 256 tiling alpha texture.
#   blender -b --factory-startup -P assets/helipad/helipad.py            (also runs inside an open Blender)
# Writes next to this file: Helipad.fbx (textures embedded), Helipad_Atlas_1024.png, Helipad_Net_256.png,
# helipad.blend, preview_*.png. Asserts the whole checklist, on the scene and on the re-imported FBX.
# Axes: metres, +Z up, front to -Y, ground at Z = 0. FBX is written in studs (1 stud = 0.28 m).
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
STUD = 0.28
SIZE, DISC = 1024, 800  # atlas, and the plate's square in it (px)


def hexc(s):
    return np.array([int(s[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def slate(s):
    """A blue grey, toned down: the game's colour grading saturates it back (left as it is, it comes out navy)."""
    c = hexc(s)
    return (c + (c @ (0.3, 0.59, 0.11) - c) * 0.65) * 1.12


PLATE, PLATE_LO, PLATE_HI = slate("#3A4959"), slate("#2F3C4A"), slate("#445566")
RIM, RIM_LO, RIM_HI = slate("#5C7087"), slate("#46576A"), slate("#93A9C0")
WALL, WALL_LO = slate("#34414F"), slate("#26303B")
STEEL, STEEL_LO, STEEL_HI = slate("#4A5C70"), slate("#35434F"), slate("#8299B0")
YEL, YEL_LO, YEL_HI = hexc("#FFC81E"), hexc("#E8940A"), hexc("#FFEB8A")
WHITE, INK, NEON = hexc("#F4F0E4"), hexc("#0A0C10"), hexc("#FFE08A")

# ---------------------------------------------------------------- layout (metres)
SEG = 32
R, R_IN, Z_PLATE, Z_RIM = 7.0, 6.65, 1.60, 1.72
APO = R * math.cos(math.pi / SEG)
FACET = 360 / SEG  # facet centres sit on multiples of this, so a stair meets a flat facet
STAIRS = (21 * FACET, 31 * FACET)  # 236.25 = front-left, 348.75 = right; 112.5 apart
GAP = 13.0  # half of the opening in net and brackets at a stair (deg)
BAYS = ((STAIRS[0] + GAP, STAIRS[1] - GAP, 3), (STAIRS[1] + GAP, STAIRS[0] + 360 - GAP, 8))  # from, to, spans
SPLIT = 3  # net segments per span
NET_IN, NET_OUT = (6.96, 1.62), (8.85, 1.935)  # r, z
LAMPS = 16
STEPS, RISE, RUN, TREAD, THICK = 9, Z_PLATE / 9, 0.30, 0.36, 0.20
STAIR_R0 = 6.95
SLOPE = RISE / RUN


# ---------------------------------------------------------------- atlas
class Atlas:
    """Shelf packing into the L left over round the plate's square (bottom left)."""

    def __init__(self):
        self.rgb = np.ones((SIZE, SIZE, 3)) * INK
        self.tiles = {}
        self.bins = [[0, DISC, SIZE, SIZE, 0, DISC, 0], [DISC, 0, SIZE, DISC, DISC, 0, 0]]  # x0 y0 x1 y1 | x y shelf

    def room(self, w, h):
        for b in self.bins:
            x0, _, x1, y1, x, y, shelf = b
            if x + w > x1:
                x, y, shelf = x0, y + shelf, 0
            if x + w <= x1 and y + h <= y1:
                b[4], b[5], b[6] = x + w, y, max(shelf, h)
                return x, y
        raise RuntimeError(f"atlas full: {w}x{h}")

    def tile(self, key, size, paint, ppm=80, pad=3):
        """paint(x, y, ppm) -> rgb, x and y in metres over the tile and its padding."""
        if key not in self.tiles:
            w, h = (max(4, math.ceil(s * ppm)) + 2 * pad for s in size)
            x0, y0 = self.room(w, h)
            xs, ys = np.meshgrid((np.arange(w) - pad + 0.5) / ppm, (np.arange(h) - pad + 0.5) / ppm)
            self.rgb[y0:y0 + h, x0:x0 + w] = paint(xs, ys, ppm)
            self.tiles[key] = (x0 + pad, y0 + pad, ppm)
        return self.tiles[key]


ATLAS = Atlas()


def over(img, col, a):
    return img + (np.asarray(col) - img) * np.clip(a, 0, 1)[..., None]


def dots(x, y, cell, r):
    """Halftone: 45 degree dot grid, r is the dot radius in cells (array)."""
    u, v = (x + y) / cell * 0.7071, (x - y) / cell * 0.7071
    return r - np.hypot(u - np.round(u), v - np.round(v))


def poly_paint(poly, col, lo=None, hi=None, ink="all", width=2.6, shade=0.38, extra=None):
    """Flat fill, a darker lower part with a halftone edge, a light stroke under the top ink line, ink on the edges."""
    n, hgt = len(poly), max(p[1] for p in poly)

    def paint(x, y, ppm):
        img = np.ones(x.shape + (3,)) * col
        if lo is not None:
            img = over(img, lo, (shade * hgt - y) * ppm + 0.5)
            if hgt * ppm > 26 and hgt > 0.5 or hgt * ppm > 60:
                band = np.clip(1 - (y - shade * hgt) / (0.22 * hgt), 0, 1) * (y >= shade * hgt)
                img = over(img, lo, dots(x, y, 7 / ppm, 0.46 * band) * 7 + 0.5 * (band > 0))
        if extra:
            img = extra(img, x, y, ppm)
        edge, top = np.full(x.shape, 1e9), np.full(x.shape, 1e9)
        for i in range(n):
            (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
            ex, ey = bx - ax, by - ay
            ln = math.hypot(ex, ey)
            d = (ex * (y - ay) - ey * (x - ax)) / ln * ppm  # px, inside is positive
            if ink == "all" or (ink == "h" and abs(ex) > abs(ey)):
                edge = np.minimum(edge, d)
            if ex / ln < -0.7:
                top = np.minimum(top, d)
        if hi is not None:
            img = over(img, hi, np.minimum(top - width + 0.5, width + 2.6 - top))
        return over(img, INK, width - edge + 0.5)
    return paint


def wall_extra(door):
    def extra(img, x, y, ppm):
        cx, cy, hx, hy = 0.66, 0.40, 0.50, 0.25
        d = np.maximum(abs(x - cx) - hx, abs(y - cy) - hy) * ppm
        img = over(img, WALL_LO * 0.78, -d + 0.5)
        if door:  # louvre slats
            img = over(img, WALL * 1.15, np.minimum(-d - 4, (np.mod(y, 0.12) - 0.05) * ppm) + 0.5)
        else:  # cross hatching in one corner
            s = np.abs(np.mod(x + y, 0.10) - 0.05) * ppm
            img = over(img, WALL * 0.98, np.minimum(np.minimum(-d - 3, 1.3 - s), (x + y - 0.95) * ppm) + 0.5)
        return over(img, INK, 1.8 - abs(d) + 0.5)
    return extra


def plate_paint(x, y):
    """The deck, metres from its centre: slabs, the H, the yellow ring, four white arcs, each inked."""
    ppm = DISC / (2 * R_IN)
    r, a = np.hypot(x, y), np.degrees(np.arctan2(y, x)) % 360
    img = np.ones(x.shape + (3,)) * PLATE
    img = over(img, PLATE_HI, (2.9 - r) * ppm + 0.5)
    # slab joints: a ring and eight spokes
    ray = np.radians((a + 22.5) % 45 - 22.5)
    spoke = np.abs(np.sin(ray)) * r * ppm
    img = over(img, PLATE_LO * 0.72, np.minimum(1.6 - spoke, (r - 3.5) * ppm) + 0.5)
    # shade at the rim: dots growing into a flat dark band
    g = np.clip((r - 5.65) / 0.75, 0, 1)
    img = over(img, PLATE_LO, dots(x, y, 8 / ppm, 0.62 * g) * 8 + 0.5 * (g > 0))
    img = over(img, PLATE_LO, (r - 6.4) * ppm + 0.5)

    def h_shape(x, y):
        w, h, s = 1.22, 1.75, 0.40  # half width, half height, half stroke
        legs = np.maximum(abs(abs(x) - (w - s)) - s, abs(y) - h)
        return np.minimum(legs, np.maximum(abs(x) - (w - s), abs(y) - 0.36))

    def ring(r, rad, half):
        return abs(r - rad) - half

    off = np.abs((a - 45 + 45) % 90 - 45)  # from the nearest arc's middle: 45, 135, 225, 315
    arcs = np.maximum(ring(r, 5.2, 0.28), np.sin(np.radians(off - 32)) * r)
    shapes = [(arcs, WHITE), (ring(r, 3.2, 0.26), YEL), (h_shape(x, y), WHITE)]
    for d, _ in shapes:
        img = over(img, INK, 0.075 * ppm - d * ppm + 0.5)
    for d, col in shapes:
        img = over(img, col, -d * ppm + 0.5)
    # flat second tone on the paint: lower right of the ring, foot of the H
    t = (x * 0.5 - y * 0.87)
    img = over(img, YEL_LO, np.minimum(-(ring(r, 3.2, 0.26)) * ppm - 1, (t - 1.5) * ppm) + 0.5)
    img = over(img, YEL_HI, np.minimum(1.6 - abs(r - 3.36) * ppm, (-t - 1.2) * ppm) + 0.5)
    band = np.clip((-y - 0.75) / 0.9, 0, 1)
    grey = WHITE * np.array([0.76, 0.80, 0.86])
    img = over(img, grey, np.minimum(dots(x, y, 7 / ppm, 0.6 * band) * 7, -h_shape(x, y) * ppm - 1) + 0.5 * (band > 0))
    return over(img, INK, (r - R_IN) * ppm + 3.0)


# ---------------------------------------------------------------- geometry builder
class Part:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.M = Matrix()

    def quad(self, pts, mid, uvs):
        pts = [V(p) for p in pts]
        n = sum(((pts[i] - pts[0]).cross(pts[i + 1] - pts[0]) for i in range(1, len(pts) - 1)), V())
        if n.dot(sum(pts, V()) / len(pts) - V(mid)) < 0:
            pts, uvs = pts[::-1], uvs[::-1]
        f = self.bm.faces.new([self.bm.verts.new(self.M @ p) for p in pts])
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv
        return f

    def face(self, pts, mid, key, col, lo=None, hi=None, up=(0, 0, 1), ppm=80, **kw):
        """A flat polygon facing away from `mid`, mapped onto a tile of its own shape."""
        pts = [V(p) for p in pts]
        n = sum(((pts[i] - pts[0]).cross(pts[i + 1] - pts[0]) for i in range(1, len(pts) - 1)), V()).normalized()
        if n.dot(sum(pts, V()) / len(pts) - V(mid)) < 0:
            pts, n = pts[::-1], -n
        v = V(up) - n * n.dot(V(up))
        v = (v if v.length > 1e-3 else V((1, 0, 0)) - n * n.x).normalized()
        u = v.cross(n)
        xy = [(p.dot(u), p.dot(v)) for p in pts]
        ox, oy = min(p[0] for p in xy), min(p[1] for p in xy)
        xy = [(a - ox, b - oy) for a, b in xy]
        size = (max(p[0] for p in xy), max(p[1] for p in xy))
        x0, y0, s = ATLAS.tile(key, size, poly_paint(xy, col, lo, hi, **kw), ppm)
        return self.quad(pts, mid, [((x0 + a * s) / SIZE, (y0 + b * s) / SIZE) for a, b in xy])

    def flat(self, pts, mid, col):
        """One plain colour: every corner on the same swatch."""
        key = "flat_%02x%02x%02x" % tuple(int(c * 255) for c in col)
        x0, y0, _ = ATLAS.tile(key, (0.04, 0.04), lambda x, y, ppm: np.ones(x.shape + (3,)) * col, 100)
        return self.quad(pts, mid, [((x0 + 2) / SIZE, (y0 + 2) / SIZE)] * len(pts))

    def prism(self, key, profile, frame, t0, t1, cols, chamfer=0.03, caps=(1, 1), skip=(), ppm=80, up=(0, 0, 1)):
        """Convex profile (a, b) extruded along t; 1-segment chamfer round the caps. frame(a, b, t) -> point."""
        col, lo, hi = cols
        n = len(profile)
        area = sum(profile[i][0] * profile[(i + 1) % n][1] - profile[(i + 1) % n][0] * profile[i][1] for i in range(n))
        if area < 0:
            profile = profile[::-1]
            skip = [(n - 2 - i) % n for i in skip]
        P = [V(p) for p in profile]

        def inset(i):  # the corner moved in by the chamfer from both edges
            a, b = (P[i] - P[i - 1]).normalized(), (P[(i + 1) % n] - P[i]).normalized()
            na, nb = V((-a.y, a.x)), V((-b.y, b.x))
            return P[i] + (na + nb) * chamfer / (1 + na.dot(nb))
        Q = [inset(i) for i in range(n)]
        c = sum(P, V((0, 0))) / n
        mid = frame(c.x, c.y, (t0 + t1) / 2)
        c0, c1 = (t0 + chamfer if caps[0] else t0), (t1 - chamfer if caps[1] else t1)
        for i in range(n):
            if i in skip:
                continue
            a, b = P[i], P[(i + 1) % n]
            self.face([frame(*a, c0), frame(*b, c0), frame(*b, c1), frame(*a, c1)], mid, f"{key}_s{i}", col, lo, hi, ppm=ppm, up=up)
            for on, t, tc in ((caps[0], t0, c0), (caps[1], t1, c1)):
                if on:
                    qa, qb = Q[i], Q[(i + 1) % n]
                    top = frame(*(a + b) / 2, 0).z > frame(c.x, c.y, 0).z
                    self.flat([frame(*a, tc), frame(*b, tc), frame(*qb, t), frame(*qa, t)], mid, hi if top else lo)
        for on, t in ((caps[0], t0), (caps[1], t1)):
            if on:
                self.face([frame(*q, t) for q in Q], mid, f"{key}_cap{int(t == t1)}", col, lo, hi, ppm=ppm, up=up)

    def tube(self, pts, r, cols, n=6, caps=True):
        """n-gon pipe along a polyline; cel bands run round it, light on top."""
        col, lo, hi = cols
        key = "tube_%02x%02x%02x" % tuple(int(c * 255) for c in col)
        bands = {6: [hi, col, lo, lo * 0.8, lo, col], 4: [hi, col, lo, col]}[n]

        def paint(x, y, ppm):
            j = np.clip(np.floor(x * n), 0, n - 1).astype(int)
            img = np.array(bands)[j]
            return over(img, INK, 0.6 - np.abs(x - np.round(x * n) / n) * ppm + 0.5)
        x0, y0, s = ATLAS.tile(f"{key}_{n}", (1, 0.3), paint, 48)
        pts = [V(p) for p in pts]
        rings = []
        for i, p in enumerate(pts):
            d0 = (p - pts[i - 1]).normalized() if i else None
            d1 = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else None
            d = ((d0 or d1) + (d1 or d0)).normalized()
            k = 1 / max(0.3, d.dot(d1 or d0))
            up = V((0, 0, 1)) if abs(d.z) < 0.9 else V((1, 0, 0))
            side = d.cross(up).normalized()
            top = side.cross(d)
            rings.append([p + (top * math.cos(q) * k + side * math.sin(q)) * r
                          for q in ((j - 0.5) * 2 * math.pi / n for j in range(n))])
        for i in range(len(pts) - 1):
            mid = (pts[i] + pts[i + 1]) / 2
            for j in range(n):
                q = [rings[i][j], rings[i][(j + 1) % n], rings[i + 1][(j + 1) % n], rings[i + 1][j]]
                u0, u1 = (x0 + s * j / n) / SIZE, (x0 + s * (j + 1) / n) / SIZE
                self.quad(q, mid, [(u0, y0 / SIZE), (u1, y0 / SIZE), (u1, (y0 + 14) / SIZE), (u0, (y0 + 14) / SIZE)])
        if caps:
            for e, o in ((0, 1), (-1, -2)):
                self.quad(rings[e], pts[o], [((x0 + s * 0.5 / n) / SIZE, (y0 + 7) / SIZE)] * n)

    def object(self, name, mat, coll):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts[:], dist=1e-4)
        bmesh.ops.triangulate(self.bm, faces=self.bm.faces[:])
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.set_sharp_from_angle(angle=math.radians(40))  # auto smooth
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        return ob


def rot(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Z")


def polar(deg, r, z):
    return V((r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg)), z))


# ---------------------------------------------------------------- parts
# profile rows: r, z, then the band from this row to the next: key, colours, options
PROFILE = [
    (R_IN, 1.60, "rim_in", (RIM_LO, None, None), {"ink": "h"}),
    (R_IN, 1.685, "rim_c1", (RIM_HI, None, None), {"ink": "none"}),
    (R_IN + 0.04, Z_RIM, "rim_top", (RIM, None, RIM_HI), {"ink": "h", "width": 2.0}),
    (R - 0.05, Z_RIM, "rim_c2", (RIM_HI, None, None), {"ink": "none"}),
    (R, 1.665, "collar", (RIM, RIM_LO, RIM_HI), {"ink": "h"}),
    (R, 1.29, "collar_c", (RIM_LO * 0.8, None, None), {"ink": "none"}),
    (R - 0.05, 1.24, "soffit", (WALL_LO * 0.6, None, None), {"ink": "none"}),
    (6.72, 1.24, "wall", (WALL, WALL_LO, None), {}),
    (6.52, 0.34, "foot_top", (STEEL, None, STEEL_HI), {"ink": "h", "width": 1.6}),
    (6.78, 0.28, "foot", (STEEL, STEEL_LO, STEEL_HI), {"ink": "h"}),
    (6.84, 0.0, None, None, None),
]


def base():
    P = Part()
    h = math.pi / SEG
    for k in range(SEG):
        P.M = rot(k * FACET)

        def at(r, z, s):
            return V((r * math.cos(h), s * r * math.sin(h), z))
        for (r0, z0, key, cols, kw), (r1, z1, *_) in zip(PROFILE, PROFILE[1:]):
            pts = [at(r0, z0, -1), at(r0, z0, 1), at(r1, z1, 1), at(r1, z1, -1)]
            c = sum(pts, V()) / 4
            out = V((z0 - z1, 0, r1 - r0)).normalized()  # profile runs rim inside -> over the top -> down the wall
            if key == "rim_in":
                out = V((-1, 0, 0))
            kw = dict(kw)
            if key == "wall":
                key, kw["extra"] = f"wall{k % 2}", wall_extra(k % 2)
            P.face(pts, c - out, key, *cols, up=V((0, 0, 1)) if abs(out.z) < 0.9 else V((1, 0, 0)), **kw)
        # the plate: projected from above onto its square of the atlas
        tri = [V((0, 0, Z_PLATE)), at(R_IN, Z_PLATE, -1), at(R_IN, Z_PLATE, 1)]
        uv = [((P.M @ p).x / (2 * R_IN), (P.M @ p).y / (2 * R_IN)) for p in tri]
        P.quad(tri, (0, 0, 0), [((a + 0.5) * DISC / SIZE, (b + 0.5) * DISC / SIZE) for a, b in uv])
    # lamp housings
    for k in range(LAMPS):
        P.M = rot(k * 360 / LAMPS) @ Matrix.Translation((6.825, 0, 0))
        for j in range(8):
            a, b = (j - 0.5) * 45, (j + 0.5) * 45
            rows = [(0.15, 1.70), (0.14, 1.80), (0.10, 1.80)]
            for i, (key, col, up) in enumerate((("lamp_side", STEEL_LO, (0, 0, 1)), ("lamp_top", STEEL_HI, (1, 0, 0)))):
                (r0, z0), (r1, z1) = rows[i], rows[i + 1]
                up = up if i == 0 else polar((a + b) / 2, 1, 0)
                P.face([polar(a, r0, z0), polar(b, r0, z0), polar(b, r1, z1), polar(a, r1, z1)], (0, 0, 1.6),
                       key, col, up=up, ppm=140, width=1.6)
    yy, xx = np.mgrid[0:DISC, 0:DISC]
    m = 2 * R_IN / DISC
    ATLAS.rgb[:DISC, :DISC] = plate_paint((xx + 0.5) * m - R_IN, (yy + 0.5) * m - R_IN)
    return P


def stairs():
    P = Part()
    steel, yel, tread = (STEEL, STEEL_LO, STEEL_HI), (YEL, YEL_LO, YEL_HI), (RIM, RIM_LO, RIM_HI)

    def nose(s):  # the line over the treads' front edges
        return Z_PLATE - (s - TREAD) * SLOPE
    for deg in STAIRS:
        P.M = rot(deg) @ Matrix.Translation((STAIR_R0, 0, 0))
        for k in range(STEPS):
            s, z = k * RUN, Z_PLATE - k * RISE
            zb, ch, w = max(0.0, z - THICK), 0.035, 0.86
            prof = [(s, zb), (s + TREAD, zb), (s + TREAD, z - ch), (s + TREAD - ch, z), (s, z)]
            mid = V((s + TREAD / 2, 0, (z + zb) / 2))
            for i, (key, cols, up, kw) in enumerate((
                    ("tread_under", (STEEL_LO * 0.7, None, None), (1, 0, 0), {}),
                    ("tread_front", (YEL, YEL_LO, None), (0, 0, 1), {"width": 2.2}),
                    ("tread_nose", (YEL_HI, None, None), (0, 0, 1), {"ink": "none"}),
                    ("tread_top", tread, (-1, 0, 0), {}),
                    ("tread_back", (STEEL_LO * 0.7, None, None), (0, 0, 1), {}))):
                if zb == 0 and i == 0:
                    continue
                if zb == 0 and i in (1, 4):
                    key += "_low"
                a, b = prof[i], prof[(i + 1) % 5]
                P.face([(a[0], -w, a[1]), (a[0], w, a[1]), (b[0], w, b[1]), (b[0], -w, b[1])], mid, key, *cols,
                       up=up, ppm=80, **kw)
        # stringers
        end, up, down = STEPS * RUN + 0.10, 0.10, 0.42
        prof = [(-0.10, Z_PLATE + up), (TREAD, Z_PLATE + up), (end, nose(end) + up), (end, 0.0),
                (TREAD + (Z_PLATE - down) / SLOPE, 0.0), (-0.10, 1.26)]
        for side in (-1, 1):
            t = sorted((side * 0.83, side * 1.07))
            P.prism("stringer", prof, lambda a, b, t: V((a, t, b)), *t, steel, skip=(3, 5), ppm=72)
            y = side * 0.95
            for s in (0.16, 1.46, 2.66):  # three posts
                top = min(nose(s), Z_PLATE) + 0.90
                P.tube([(s, y, min(nose(s), Z_PLATE) + 0.05), (s, y, top)], 0.055, steel, caps=False)
            for hgt, r, cols in ((0.95, 0.07, yel), (0.50, 0.05, steel)):
                z1 = Z_PLATE + hgt
                P.tube([(0.02, y, z1), (TREAD, y, z1), (2.66, y, nose(2.66) + hgt), (2.86, y, nose(2.66) + hgt)]
                       if hgt > 0.9 else [(0.16, y, z1), (TREAD, y, z1), (2.62, y, nose(2.62) + hgt)], r, cols, caps=hgt > 0.9)
    return P


def bracket_angles():
    return [a + (b - a) * i / n for a, b, n in BAYS for i in range(n + 1)]


def brackets():
    P = Part()
    t = math.radians(12)
    d, up, root = V((math.cos(t), 0, math.sin(t))), V((-math.sin(t), 0, math.cos(t))), V((6.95, 0, 1.38))
    steel, yel = (STEEL, STEEL_LO, STEEL_HI), (YEL, YEL_LO, YEL_HI)
    for deg in bracket_angles():
        P.M = rot(deg)

        def sec(L):
            f = L / 2.2
            w, h, c = 0.17 - 0.06 * f, 0.20 - 0.08 * f, root + d * L
            return [c + V((0, w * sy, 0)) + up * h * su for sy, su in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        s0, s1 = sec(0.0), sec(1.95)  # its end hides in the yellow cap
        mid = root + d
        for i, key in enumerate(("beam_top", "beam_l", "beam_under", "beam_r")):
            j = (i + 1) % 4
            cols = {0: (STEEL, None, None), 2: (STEEL_LO * 0.7, None, None)}.get(i, steel)
            P.face([s0[i], s0[j], s1[j], s1[i]], mid, key, *cols, up=up if i % 2 else (1, 0, 0), ppm=100)
        box = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        P.prism("tip", [(a * 0.19, b * 0.21) for a, b in box], lambda a, b, t: root + d * t + V((0, a, 0)) + up * b,
                1.78, 2.28, yel, chamfer=0.045, ppm=130, up=up)
        P.prism("flange", [(a * 0.29, 1.42 + b * 0.16) for a, b in box], lambda a, b, t: V((t, a, b)),
                6.88, 7.06, steel, chamfer=0.03, caps=(0, 1), ppm=90)
    # one thick edge rope per bay
    P.M = Matrix()
    for a, b, n in BAYS:
        k = n * SPLIT
        P.tube([polar(a + (b - a) * i / k, NET_OUT[0], NET_OUT[1]) for i in range(k + 1)], 0.05,
               (RIM_LO, STEEL_LO, RIM_HI), n=4, caps=False)
    return P


def net():
    P = Part()
    for a, b, n in BAYS:
        k = n * SPLIT
        for i in range(k):
            g0, g1 = a + (b - a) * i / k, a + (b - a) * (i + 1) / k
            pts = [polar(g0, *NET_IN), polar(g0, *NET_OUT), polar(g1, *NET_OUT), polar(g1, *NET_IN)]
            P.quad(pts, sum(pts, V()) / 4 - V((0, 0, 1)), [(p.x, p.y) for p in pts])  # flat: 1 tile = 1 m, no skew
    return P


def lights():
    P = Part()
    for k in range(LAMPS):
        P.M = rot(k * 360 / LAMPS) @ Matrix.Translation((6.825, 0, 0))
        lo, hi = ([polar((j - 0.5) * 45, r, z) for j in range(8)] for r, z in ((0.105, 1.79), (0.065, 1.87)))
        for j in range(8):
            P.quad([lo[j], lo[(j + 1) % 8], hi[(j + 1) % 8], hi[j]], (0, 0, 1.7), [(0.5, 0.5)] * 4)
        P.quad(hi, (0, 0, 1.7), [(0.5, 0.5)] * 8)
    return P


def outline(obs, mat, coll):
    """Inverted hull (what Solidify + Flip Normals leaves once the inner layer is deleted)."""
    bm = bmesh.new()
    for ob, thick in obs:
        one = bmesh.new()
        one.from_mesh(ob.data)
        if ob.name == "Helipad_Base":  # no hull on the lamp housings (z 1.70 and 1.80) nor over the plate
            bmesh.ops.delete(one, context="FACES", geom=[
                f for f in one.faces if any(v.co.z > 1.75 or abs(v.co.z - 1.70) < 0.004 for v in f.verts)
                or all(abs(v.co.z - Z_PLATE) < 0.004 for v in f.verts)])
        one.normal_update()
        move = []
        for v in one.verts:
            n = sum((f.normal * f.calc_area() ** 0.5 for f in v.link_faces), V()).normalized()
            if v.co.z < 1e-4:  # the foot of a wall: straight out along the ground
                n = V((n.x, n.y, 0)).normalized()
            move.append((v, v.co + n * thick * min(v.calc_shell_factor(), 1.5)))
        for v, co in move:
            v.co = co
            v.co.z = max(v.co.z, 0)
        bmesh.ops.reverse_faces(one, faces=one.faces[:])
        me = bpy.data.meshes.new("tmp")
        one.to_mesh(me)
        one.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    # what was clamped flat onto the ground is never seen
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-5 or all(v.co.z < 1e-4 for v in f.verts)],
                     context="FACES")
    for layer in list(bm.loops.layers.uv):
        for f in bm.faces:
            for lp in f.loops:
                lp[layer].uv = (0.5, 0.5)
    me = bpy.data.meshes.new("Helipad_Outline")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new("Helipad_Outline", me)
    ob.visible_shadow = False
    coll.objects.link(ob)
    return ob


# ---------------------------------------------------------------- textures and materials
def save_image(name, rgba):
    h, w, _ = rgba.shape
    img = bpy.data.images.get(name) or bpy.data.images.new(name, w, h, alpha=True)
    img.alpha_mode = "CHANNEL_PACKED"  # keep the dark colour under clear texels: no light fringe
    img.pixels.foreach_set(rgba.astype(np.float32).ravel())
    img.filepath_raw = os.path.join(HERE, name)
    img.file_format = "PNG"
    img.save()
    return img


def net_texture(n=256, cells=3):
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * cells
    d = np.minimum(abs(x + y - np.round(x + y)), abs(x - y - np.round(x - y))) * n / cells / math.sqrt(2)  # px to a rope
    a = np.clip(9.0 - d + 0.5, 0, 1)
    rgb = over(np.ones((n, n, 3)) * INK, STEEL_LO, 3.6 - d + 0.5)
    return np.dstack([rgb, a])


def material(name, col=None, img=None, emit=0.0, alpha=False, cull=True):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = 1.0
    b.inputs["Specular IOR Level"].default_value = 0.0
    if col is not None:
        lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in col]
        b.inputs["Base Color"].default_value = (*lin, 1)
        m.diffuse_color = (*lin, 1)
        if emit:
            b.inputs["Emission Color"].default_value = (*lin, 1)
            b.inputs["Emission Strength"].default_value = emit
    if img:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        if alpha:  # alpha clip
            g = nt.nodes.new("ShaderNodeMath")
            g.operation = "GREATER_THAN"
            nt.links.new(t.outputs["Alpha"], g.inputs[0])
            nt.links.new(g.outputs[0], b.inputs["Alpha"])
    m.use_backface_culling = cull
    m.use_backface_culling_shadow = cull
    return m


# ---------------------------------------------------------------- checks, previews, export
def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def check(obs, where):
    count = {o.name: tris(o) for o in obs}
    body = sum(n for k, n in count.items() if k != "Helipad_Outline")
    print(where, count, "model", body, "with outline", sum(count.values()))
    assert 2500 <= body <= 5000 and sum(count.values()) <= 6000, "triangle budget"
    for o in obs:
        assert (o.scale - V((1, 1, 1))).length < 1e-5 and o.location.length < 1e-5, f"{o.name} transform"
        assert max(abs(c) for c in o.rotation_euler) < 1e-5, f"{o.name} rotation"
        bm = bmesh.new()
        bm.from_mesh(o.data)
        assert all(len(f.verts) == 3 and f.calc_area() > 1e-7 for f in bm.faces), f"{o.name}: n-gon or sliver"
        assert all(v.link_faces for v in bm.verts), f"{o.name}: loose vertex"
        assert all(len(e.link_faces) in (1, 2) for e in bm.edges), f"{o.name}: non-manifold edge"
        if o.name != "Helipad_Outline":
            assert all(e.is_contiguous for e in bm.edges if len(e.link_faces) == 2), f"{o.name}: flipped normals"
            n = len(bm.verts)
            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
            assert len(bm.verts) == n, f"{o.name}: double vertices"
        bm.free()


def check_fit(ob):
    """Nothing of the net or the brackets stands in a stairway."""
    for v in ob.data.vertices:
        for deg in STAIRS:
            p = rot(-deg) @ v.co
            assert not (p.x > 6.9 and abs(p.y) < 1.10), f"{ob.name} blocks a stair at {tuple(v.co)}"


def check_zfight(obs):
    """No two faces lie in one plane on top of each other (nearer than 3 mm)."""
    co, fs = [], []
    for o in obs:
        fs += [[i + len(co) for i in p.vertices] for p in o.data.polygons]
        co += [v.co.copy() for v in o.data.vertices]
    tree = BVHTree.FromPolygons(co, fs)
    for k, f in enumerate(fs):
        a, b, c = (co[i] for i in f)
        n = (b - a).cross(c - a).normalized()
        for u, v in ((1 / 3, 1 / 3), (0.6, 0.2), (0.2, 0.6), (0.2, 0.2)):
            p = a + (b - a) * u + (c - a) * v
            for _, n2, j, _ in tree.find_nearest_range(p, 0.003):
                if j != k and abs(n.dot(n2)) > 0.999 and not set(f) & set(fs[j]):
                    raise AssertionError(f"z-fight at {tuple(p)}")


def preview(obs):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    w = bpy.data.worlds.new("Preview")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.5, 0.66, 0.85, 1), 0.75
    coll = bpy.data.collections.new("Preview")
    sc.collection.children.link(coll)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.rotation_euler = 2.4, (math.radians(40), 0, math.radians(-30))
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    gm = bpy.data.meshes.new("Ground")
    gm.from_pydata([(-60, -60, -0.01), (60, -60, -0.01), (60, 60, -0.01), (-60, 60, -0.01)], [], [(0, 1, 2, 3)])
    gm.materials.append(material("Mat_Preview_Ground", col=hexc("#8FA68C")))
    for o in (sun, cam, bpy.data.objects.new("Ground", gm)):
        coll.objects.link(o)
    sc.camera = cam
    s = rot(STAIRS[1])
    for name, loc, at, lens in (
            ("34", (6, -21, 14), (0.3, -0.3, 0.4), 35), ("top", (0, -0.01, 46), (0, 0, 0), 50),
            ("front", (0, -24, 4), (0, 0, 1.2), 35), ("back", (-13, 19, 9), (0, 0, 0.5), 35),
            ("stairs", s @ V((13.5, -4.5, 4.2)), s @ V((7.8, 0, 1.1)), 35)):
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
    # "FBX Units Scale" with the file's unit at 1 cm: whether or not a reader applies the unit, 1 unit = 1 stud,
    # the same size the helicopter's and the truck's FBX import at.
    sc.unit_settings.scale_length = 0.01
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(HERE, "Helipad.fbx"), use_selection=True, object_types={"MESH"},
        global_scale=1 / STUD, apply_scale_options="FBX_SCALE_UNITS", bake_space_transform=True,
        mesh_smooth_type="EDGE", use_triangles=True, path_mode="COPY", embed_textures=True,
        add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")
    sc.unit_settings.scale_length = 1.0


def check_fbx(names):
    """Re-import into a throwaway scene: names, counts, size in studs, textures."""
    old, before = bpy.context.window.scene if bpy.context.window else bpy.context.scene, set(bpy.data.objects)
    tmp = bpy.data.scenes.new("FbxCheck")
    tmp.unit_settings.scale_length = 0.01
    if bpy.context.window:
        bpy.context.window.scene = tmp
    with bpy.context.temp_override(scene=tmp, view_layer=tmp.view_layers[0]):
        bpy.ops.import_scene.fbx(filepath=os.path.join(HERE, "Helipad.fbx"))
    new = [o for o in bpy.data.objects if o not in before]
    got = {o.name.split(".")[0]: o for o in new}
    assert set(got) == set(names), f"FBX holds {sorted(got)}"
    co = [o.matrix_world @ v.co for o in new for v in o.data.vertices]
    size = [max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)]
    print("FBX size in studs (x, y, z)", [round(s, 2) for s in size], "tris", {k: tris(o) for k, o in got.items()})
    plate = max(math.hypot(*(got["Helipad_Base"].matrix_world @ v.co).xy) for v in got["Helipad_Base"].data.vertices)
    assert abs(plate * 2 - 14 / STUD) < 0.1, f"plate is {plate * 2} studs across"
    assert min(c.z for c in co) > -0.01, "below ground"
    raw = open(os.path.join(HERE, "Helipad.fbx"), "rb").read()
    assert raw.count(b"\x89PNG\r\n\x1a\n") == 2, "both textures embedded"
    if bpy.context.window:
        bpy.context.window.scene = old
    for o in new:
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    bpy.data.scenes.remove(tmp)


def main(render=True):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for pool in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for x in [x for x in pool if not x.users or x.name.startswith("Helipad")]:
            pool.remove(x)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = "METRIC", 1.0
    coll = bpy.data.collections.new("Helipad_Comic_Roblox")
    sc.collection.children.link(coll)

    parts = {"Base": base(), "Stairs": stairs(), "Brackets": brackets()}
    atlas = save_image("Helipad_Atlas_1024.png", np.dstack([np.clip(ATLAS.rgb, 0, 1), np.ones((SIZE, SIZE))]))
    mat = material("Mat_Helipad_Atlas", img=atlas)
    obs = [p.object(f"Helipad_{k}", mat, coll) for k, p in parts.items()]
    netmat = material("Mat_SafetyNet", img=save_image("Helipad_Net_256.png", net_texture()), alpha=True, cull=False)
    obs.append(net().object("Helipad_SafetyNet", netmat, coll))
    obs.append(lights().object("Helipad_Lights", material("Mat_Neon_Light", col=NEON, emit=1.0), coll))
    ink = material("Mat_Comic_Outline", col=INK * 0)
    obs.append(outline([(obs[0], 0.05), (obs[1], 0.04), (obs[2], 0.04)], ink, coll))
    check(obs, "scene")
    check_zfight(obs[:-1])
    check_fit(obs[2])
    check_fit(obs[3])
    export(obs)
    check_fbx([o.name for o in obs])
    print("brackets", len(bracket_angles()), "net segments", sum(n for *_, n in BAYS) * SPLIT, "lamps", LAMPS)
    for o in obs:  # Roblox recentres every MeshPart on its box: where each one goes, studs, Roblox axes
        c = [V(p) for p in o.bound_box]
        lo, hi = (V([f(p[i] for p in c) for i in range(3)]) / STUD for f in (min, max))
        m, s = (lo + hi) / 2, hi - lo
        print("  ", o.name, "centre", [round(x, 2) for x in (m.x, m.z, -m.y)], "size", [round(x, 2) for x in (s.x, s.z, s.y)])
    if render:
        preview(obs)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "helipad.blend"))


if __name__ == "__main__":
    main()
