"""Blox Square: a comic Times Square map for Ragdoll Mayhem, built only from grid-snapped boxes so every piece
can be cut into cubes by the game's destruction (Map.shatter splits a block by its "Piece" size).

Run in the live Blender (MCP: exec this file, then call stage1() ... stage8(), or build()), or headless:
  blender -b --factory-startup -P assets/timessquare/times_square.py [-- 1 2 3 ...]
Stages: 1 scene/units/materials/R15 ref, 2 blockout, 3 streets + plaza + TKTS, 4 buildings and towers,
5 billboards and trusses, 6 street props, 7 preview light and cameras, 8 audit + FBX + box manifest + .blend.

Units: metres, 1 stud = 0.28 m (vault rule). Layout numbers below are studs; GRID = 0.5 stud: every axis-aligned
box has both faces of every axis on it, so neighbours touch flush and never overlap.
Axes: +X east, +Y north (towards the wedge tower), +Z up. The R15 reference stands at (6, -176); the eye camera is 14 studs behind it, looking north.
"""
import json
import math
import os
import random
import re
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = r"C:\Users\nxmvk\Documents\ragdollmayhem\assets\timessquare"
TEX = os.path.join(HERE, "tex")
OUT = HERE

STUD = 0.28  # metres per stud
GRID = 0.5   # base grid unit in studs (0.14 m)
EYE = 5.0    # R15 eye height, studs
# destruction cube edge per prefix, studs (written on each object as "piece")
KINDS = {"Road": 2.0, "Concrete": 2.0, "Metal": 1.0, "Glass": 1.0, "Billboard": 2.0, "Prop": 1.0}
C0, C1, C2, C3, C4, C5, C6 = COLLS = ("00_ScaleRef", "01_Streets_And_Plaza", "02_Central_Tower_And_Skyline",
                                      "03_West_Facades_And_TKTS", "04_East_Facades_And_Marriott",
                                      "05_Billboards_And_Trusses", "06_Street_Props_Micro")
BLOCKOUT = "XX_Blockout"
INK = "#15181D"

# name: (base colour, world tile in studs, texture recipe, emission strength)
MATS = {
    "Asphalt_Comic": ("#3E434C", 8, dict(dots=("#4A505A", 10, 1.6), specks=("#31353C", 0.03)), 0),
    "Sidewalk_Comic": ("#BDB6A8", 4, dict(dots=("#C8C2B5", 8, 1.2), grid=("#6E685D", 64, 64, 4)), 0),
    "Paint_White": ("#ECE9DF", 4, dict(specks=("#D2CEC3", 0.05)), 0),
    "BikeLane_Green": ("#2DB35C", 4, dict(dots=("#41CB72", 8, 1.5), grid=("#17693A", 64, 64, 4)), 0),
    "Brick_ArtDeco": ("#A4553C", 4, dict(bricks=("#5A2A1E", 4, 2, 3)), 0),
    "Stone_Beige": ("#D9C69E", 8, dict(dots=("#E3D3B0", 10, 1.4), grid=("#9C8963", 64, 32, 3)), 0),
    "Concrete_Dark": ("#2F3540", 4, dict(dots=("#3B4250", 8, 1.4), grid=("#566074", 64, 64, 4)), 0),
    "Metal_Truss": ("#22262D", 2, dict(grid=("#3C424C", 64, 64, 4)), 0),
    "Glass_Cyan": ("#1C9DB3", 4, dict(grid=("#0D4E5B", 64, 64, 5), streak=("#8BEAF3", 0.55)), 0),
    "TKTS_RedNeon": ("#E8202E", 4, dict(grid=("#9E0E1A", 64, 64, 4)), 1.4),
    "Bollard_Steel": ("#8F979E", 2, dict(grid=("#3B4046", 64, 64, 6), streak=("#CDD3D8", 0.35)), 0),
    "Traffic_Yellow": ("#F5C518", 2, dict(dots=("#FFD84D", 8, 1.4), grid=("#5C4600", 64, 64, 6)), 0),
    "Light_Warm": ("#FFE6A0", 2, {}, 2.5),
}
TILES = {k: v[1] for k, v in MATS.items()}
LANDSCAPE, PORTRAIT, SQUARE = ("01", "02", "03", "04", "05", "06"), ("07", "08", "09"), ("10", "11", "12")


# ------------------------------------------------------------------ small helpers
def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def snap(v):
    return math.floor(v / GRID + 0.5) * GRID


def spans(a, b, step):
    out, s = [], a
    while b - s > 1e-6:
        out.append((s, min(s + step, b)))
        s += step
    return out


def MAT(name):
    return bpy.data.materials["MAT_" + name]


_N = [0]


# ------------------------------------------------------------------ the box
FACES = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (3, 0, 4, 7), (1, 2, 6, 5))
NORMALS = ((0, 0, -1), (0, 0, 1), (0, -1, 0), (0, 1, 0), (-1, 0, 0), (1, 0, 0))
SIGNS = ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))


def create_destructible_box(name, location, dimensions, material, collection, grid_snap=True, kind="Concrete",
                            rot=None, uv=None, rect=None, prefix=None):
    """One closed box (8 verts, 6 outward quads = 12 tris), origin at its centre, scale 1.
    location: centre in studs (world); dimensions: size in studs along the box's own axes; rot: 3x3 world rotation.
    An axis-aligned box is baked unrotated and snapped (each face separately, so touching neighbours stay touching).
    uv: "world" (tiles at the material's size, seams line up across boxes), "fit" (each face one tile, repeated along
    its long side), or rect=(u0, v0, u1, v1): the front face (local -Y) shows that part of the image, the rest a dark
    corner pixel (billboard screens)."""
    R = rot.copy() if rot is not None else Matrix.Identity(3)
    c, d = Vector(location), Vector(dimensions)
    aligned = all(abs(abs(R[i][j]) - round(abs(R[i][j]))) < 1e-6 for i in range(3) for j in range(3))
    if aligned:
        R = Matrix([[float(round(R[i][j])) for j in range(3)] for i in range(3)])
        A = Matrix([[abs(R[i][j]) for j in range(3)] for i in range(3)])
        wd = A @ d
        lo = [c[i] - wd[i] / 2 for i in range(3)]
        hi = [c[i] + wd[i] / 2 for i in range(3)]
        if grid_snap:
            lo, hi = [snap(v) for v in lo], [snap(v) for v in hi]
            hi = [max(h, l + GRID) for l, h in zip(lo, hi)]
        c = Vector([(l + h) / 2 for l, h in zip(lo, hi)])
        d = A.transposed() @ Vector([h - l for l, h in zip(lo, hi)])
    assert min(d) >= GRID * 0.999, (name, tuple(d))  # no flat plates
    h = d / 2
    local = [Vector((sx * h.x, sy * h.y, sz * h.z)) for sx, sy, sz in SIGNS]
    world = [c + R @ v for v in local]
    mode = uv or ("fit" if kind in ("Prop", "Metal") else "world")
    tile = TILES.get(material, 4)
    uvs = []
    for f, n in zip(FACES, NORMALS):
        if rect is not None:
            if n == (0, -1, 0):
                for vi in f:
                    v = local[vi]
                    uvs += [rect[0] + (rect[2] - rect[0]) * (v.x + h.x) / d.x, rect[1] + (rect[3] - rect[1]) * (v.z + h.z) / d.z]
            else:
                uvs += [0.006, 0.006] * 4
        elif mode == "fit":
            a, b = (local[f[1]] - local[f[0]]).length, (local[f[3]] - local[f[0]]).length
            nu = max(1, round(a / b)) if a > b else 1
            nv = max(1, round(b / a)) if b > a else 1
            uvs += [0, 0, nu, 0, nu, nv, 0, nv]
        else:
            nw = R @ Vector(n)
            ax = max(range(3), key=lambda i: abs(nw[i]))
            pu, pv = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[ax]
            for vi in f:
                uvs += [world[vi][pu] / tile, world[vi][pv] / tile]
    _N[0] += 1
    full = f"{prefix if prefix is not None else 'DESTR_' + kind + '_'}{name}_{_N[0]:04d}"
    me = bpy.data.meshes.new(full)
    me.from_pydata([tuple((R @ v if aligned else v) * STUD) for v in local], [], FACES)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", uvs)
    me.materials.append(MAT(material))
    ob = bpy.data.objects.new(full, me)
    if aligned:
        ob.location = c * STUD
    else:
        ob.matrix_world = Matrix.Translation(c * STUD) @ R.to_4x4()
    if prefix is None:
        ob["kind"], ob["piece"], ob["aligned"] = kind, KINDS[kind], int(aligned)
        ob["uv"] = "rect" if rect is not None else mode
        if rect is not None:
            ob["rect"] = list(rect)  # the image part on the local -Y face (roblox_data)
    bpy.data.collections[collection].objects.link(ob)
    return ob


box = create_destructible_box


class Frame:
    """Local studs (u right as the viewer sees it, w into the wall, z up) to world studs."""

    def __init__(self, M):
        self.M = M

    @classmethod
    def facing(cls, origin, right, into):
        r, i = Vector(right), Vector(into)
        up = r.cross(i)
        assert abs(up.length - 1) < 1e-6
        M = Matrix((r, i, up)).transposed().to_4x4()
        M.translation = Vector(origin)
        return cls(M)

    def box(self, name, c, d, mat, kind, coll, **kw):
        return box(name, self.M @ Vector(c), d, mat, coll, kind=kind, rot=self.M.to_3x3(), **kw)

    def sub(self, at, rot):
        return Frame(self.M @ Matrix.Translation(Vector(at)) @ rot.to_4x4())


WORLD = Frame(Matrix.Identity(4))


def tiles(x0, x1, y0, y1, z0, z1, sx, sy, mat, kind, coll, name, holes=()):
    """Slabs of at most sx x sy over a rectangle, minus holes (other slabs fill them flush)."""
    rects = [(x, y, min(x + sx, x1), min(y + sy, y1)) for x in np.arange(x0, x1 - 1e-6, sx) for y in np.arange(y0, y1 - 1e-6, sy)]
    for hx0, hy0, hx1, hy1 in holes:
        nxt = []
        for r in rects:
            a0, b0, a1, b1 = r
            if hx0 >= a1 or hx1 <= a0 or hy0 >= b1 or hy1 <= b0:
                nxt.append(r)
                continue
            c0, d0, c1, d1 = max(a0, hx0), max(b0, hy0), min(a1, hx1), min(b1, hy1)
            nxt += [q for q in ((a0, b0, a1, d0), (a0, d1, a1, b1), (a0, d0, c0, d1), (c1, d0, a1, d1))
                    if q[2] - q[0] > 1e-6 and q[3] - q[1] > 1e-6]
        rects = nxt
    for a0, b0, a1, b1 in rects:
        box(name, ((a0 + a1) / 2, (b0 + b1) / 2, (z0 + z1) / 2), (a1 - a0, b1 - b0, z1 - z0), mat, coll, kind=kind)


def wipe(coll):
    c = bpy.data.collections.get(coll)
    if c:
        for o in list(c.objects):
            me = o.data
            bpy.data.objects.remove(o)
            if me and me.users == 0:
                bpy.data.meshes.remove(me)


def begin():
    _N[0] = len(bpy.data.objects)


# ------------------------------------------------------------------ textures
FONT = {
    "A": ".###./#...#/#...#/#####/#...#/#...#/#...#", "B": "####./#...#/#...#/####./#...#/#...#/####.",
    "C": ".####/#..../#..../#..../#..../#..../.####", "D": "####./#...#/#...#/#...#/#...#/#...#/####.",
    "E": "#####/#..../#..../####./#..../#..../#####", "F": "#####/#..../#..../####./#..../#..../#....",
    "G": ".####/#..../#..../#.###/#...#/#...#/.####", "H": "#...#/#...#/#...#/#####/#...#/#...#/#...#",
    "I": "#####/..#../..#../..#../..#../..#../#####", "J": "..###/...#./...#./...#./#..#./#..#./.##..",
    "K": "#...#/#..#./#.#../##.../#.#../#..#./#...#", "L": "#..../#..../#..../#..../#..../#..../#####",
    "M": "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#", "N": "#...#/##..#/#.#.#/#..##/#...#/#...#/#...#",
    "O": ".###./#...#/#...#/#...#/#...#/#...#/.###.", "P": "####./#...#/#...#/####./#..../#..../#....",
    "Q": ".###./#...#/#...#/#...#/#.#.#/#..#./.##.#", "R": "####./#...#/#...#/####./#.#../#..#./#...#",
    "S": ".####/#..../#..../.###./....#/....#/####.", "T": "#####/..#../..#../..#../..#../..#../..#..",
    "U": "#...#/#...#/#...#/#...#/#...#/#...#/.###.", "V": "#...#/#...#/#...#/#...#/#...#/.#.#./..#..",
    "W": "#...#/#...#/#...#/#.#.#/#.#.#/##.##/#...#", "X": "#...#/#...#/.#.#./..#../.#.#./#...#/#...#",
    "Y": "#...#/#...#/.#.#./..#../..#../..#../..#..", "Z": "#####/....#/...#./..#../.#.../#..../#####",
    "!": "..#../..#../..#../..#../..#../...../..#..", " ": "...../...../...../...../...../...../.....",
}


def save_image(name, rgb):
    """rgb: (h, w, 3), top row first, sRGB 0..1 -> PNG in tex/ and an image datablock."""
    h, w, _ = rgb.shape
    img = bpy.data.images.get(name)
    if img is None or tuple(img.size) != (w, h):
        if img:
            bpy.data.images.remove(img)
        img = bpy.data.images.new(name, w, h)
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = np.clip(rgb[::-1], 0, 1)
    img.pixels.foreach_set(px.ravel())
    os.makedirs(TEX, exist_ok=True)
    img.filepath_raw = os.path.join(TEX, name + ".png")
    img.file_format = "PNG"
    img.save()
    return img


def tile_texture(name, base, recipe, n=64, seed=1):
    rgb = np.empty((n, n, 3))
    rgb[:] = hexc(base)
    y, x = np.mgrid[0:n, 0:n]
    rng = np.random.default_rng(seed)
    if "specks" in recipe:
        col, p = recipe["specks"]
        rgb[rng.random((n, n)) < p] = hexc(col)
    if "dots" in recipe:
        col, step, r = recipe["dots"]
        row = y // step
        dx = (x + (row % 2) * (step // 2)) % step - step / 2 + 0.5
        dy = y % step - step / 2 + 0.5
        rgb[dx * dx + dy * dy <= r * r] = hexc(col)
    if "bricks" in recipe:
        col, rows, cols, w = recipe["bricks"]
        rh, bw = n // rows, n // cols
        xs = (x + (y // rh % 2) * (bw // 2)) % bw
        rgb[(y % rh < w / 2) | (y % rh >= rh - w / 2) | (xs < w / 2) | (xs >= bw - w / 2)] = hexc(col)
    if "grid" in recipe:
        col, gx, gy, w = recipe["grid"]
        rgb[(x % gx < w / 2) | (x % gx >= gx - w / 2) | (y % gy < w / 2) | (y % gy >= gy - w / 2)] = hexc(col)
    if "streak" in recipe:
        col, a = recipe["streak"]
        d = (x + y) % n
        m = ((d >= 12) & (d < 19)) | ((d >= 25) & (d < 28))
        rgb[m] = rgb[m] * (1 - a) + hexc(col) * a
    return save_image("T_" + name, rgb)


def poly_mask(X, Y, pts):
    inside = np.zeros(X.shape, bool)
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        cond = (y1 > Y) != (y2 > Y)
        xi = (x2 - x1) * (Y - y1) / ((y2 - y1) if y2 != y1 else 1e-9) + x1
        inside ^= cond & (X < xi)
    return inside


class Canvas:
    """A comic ad drawn in pixels (x right, y down)."""

    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.rgb = np.empty((h, w, 3))
        self.rgb[:] = hexc(bg)
        self.Y, self.X = np.mgrid[0:h, 0:w] + 0.5

    def put(self, m, col):
        self.rgb[m] = hexc(col)

    def rect(self, x0, y0, x1, y1, col):
        self.put((self.X >= x0) & (self.X < x1) & (self.Y >= y0) & (self.Y < y1), col)

    def disc(self, cx, cy, r, col, ink=None):
        if ink:
            self.disc(cx, cy, r + 3, ink)
        self.put((self.X - cx) ** 2 + (self.Y - cy) ** 2 <= r * r, col)

    def poly(self, pts, col):
        self.put(poly_mask(self.X, self.Y, pts), col)

    def rays(self, cx, cy, n, col):
        a = np.arctan2(self.Y - cy, self.X - cx)
        self.put(np.floor((a + np.pi) / (2 * np.pi) * 2 * n) % 2 == 0, col)

    def burst(self, cx, cy, r0, r1, n, col, ink=INK):
        a = np.arctan2(self.Y - cy, self.X - cx)
        t = np.abs(((a / (2 * np.pi) * n) % 1) * 2 - 1)
        r = np.hypot(self.X - cx, self.Y - cy)
        self.put(r <= r0 + (r1 - r0) * t + 4, ink)
        self.put(r <= r0 + (r1 - r0) * t, col)

    def halftone(self, col, step, r, where=None):
        row = (self.Y // step).astype(int)
        dx = (self.X + (row % 2) * step / 2) % step - step / 2
        dy = self.Y % step - step / 2
        m = dx * dx + dy * dy <= r * r
        self.put(m if where is None else m & where, col)

    def text(self, s, cx, cy, maxw, col, maxh=1e9, ink=INK):
        rows = ["" for _ in range(7)]
        for ch in s:
            g = FONT.get(ch, FONT[" "]).split("/")
            rows = [r + g[i] + "." for i, r in enumerate(rows)]
        bm = np.array([[c == "#" for c in r[:-1]] for r in rows])
        k = max(1, int(min(maxw / bm.shape[1], maxh / 7)))
        m = np.kron(bm, np.ones((k, k), bool))
        fill = np.zeros((self.h, self.w), bool)
        x0, y0 = int(round(cx - m.shape[1] / 2)), int(round(cy - m.shape[0] / 2))
        xa, ya = max(x0, 0), max(y0, 0)
        xb, yb = min(x0 + m.shape[1], self.w), min(y0 + m.shape[0], self.h)
        fill[ya:yb, xa:xb] = m[ya - y0:yb - y0, xa - x0:xb - x0]
        d = max(2, k // 2)
        out = fill.copy()
        for sx in range(-d, d + 1):
            for sy in range(-d, d + 1):
                out |= np.roll(np.roll(fill, sy, 0), sx, 1)
        self.put(np.roll(np.roll(out, d, 0), d, 1), INK)
        self.put(out, ink)
        self.put(fill, col)

    def border(self, w=3, col=INK):
        self.put((self.X < w) | (self.X >= self.w - w) | (self.Y < w) | (self.Y >= self.h - w), col)


def star(cx, cy, r):
    return [(cx + (r if i % 2 == 0 else r * 0.45) * math.sin(i * math.pi / 5), cy - (r if i % 2 == 0 else r * 0.45) * math.cos(i * math.pi / 5)) for i in range(10)]


def ads():
    """The 12 parody ads (fictional brands only), as (key, Canvas)."""
    out = {}
    c = Canvas(256, 128, "#E8178A")  # 01 the square's own name
    c.rays(128, 64, 12, "#FF4FB0")
    c.halftone("#B80F6C", 8, 1.5)
    c.text("BLOX", 128, 46, 210, "#FFD21F", 56)
    c.text("SQUARE", 128, 101, 160, "#F4F1E8", 22)
    out["01"] = c
    c = Canvas(256, 128, "#E21B2A")  # 02 parody soda
    c.halftone("#B5121F", 7, 1.6)
    c.put((c.Y > 74 + 9 * np.sin(c.X / 18)) & (c.Y < 96 + 9 * np.sin(c.X / 18)), "#F4F1E8")
    c.disc(36, 40, 24, "#F4F1E8", INK)
    c.disc(36, 40, 15, "#E21B2A")
    c.text("POW!", 150, 40, 170, "#F4F1E8", 49)
    c.text("COLA", 128, 88, 120, "#E21B2A", 21, "#F4F1E8")
    out["02"] = c
    c = Canvas(256, 128, "#FFD21F")  # 03 burger
    c.halftone("#FF9E1A", 7, 1.8)
    c.disc(58, 60, 37, INK)
    c.put(((c.X - 58) ** 2 + (c.Y - 62) ** 2 <= 34 ** 2) & (c.Y < 62), "#E08A2E")
    c.rect(20, 62, 96, 70, "#4FC23A")
    c.rect(22, 70, 94, 82, "#6B3218")
    c.rect(24, 82, 92, 96, "#E08A2E")
    for sx, sy in ((44, 42), (60, 36), (74, 46), (54, 52)):
        c.rect(sx, sy, sx + 4, sy + 2, "#FFF3C4")
    c.text("MEGA", 174, 42, 124, "#E8202E", 42)
    c.text("BURGER", 174, 92, 124, "#E8202E", 28)
    out["03"] = c
    c = Canvas(256, 128, "#1E6BFF")  # 04 comic shop
    c.rays(128, 64, 14, "#3D85FF")
    c.burst(128, 60, 38, 62, 14, "#FFD21F")
    c.text("HEROES", 128, 58, 220, "#E8202E", 42)
    c.text("COMICS", 128, 108, 120, "#F4F1E8", 14)
    out["04"] = c
    c = Canvas(256, 128, "#121418")  # 05 energy drink
    c.halftone("#1E2D24", 6, 1.4)
    bolt = [(62, 8), (30, 70), (56, 70), (40, 122), (98, 48), (70, 48), (90, 8)]
    c.poly([(x + 4, y + 4) for x, y in bolt], "#FFD21F")
    c.poly(bolt, "#7CFF4F")
    c.text("ZAP!", 172, 64, 150, "#7CFF4F", 70, "#FFD21F")
    out["05"] = c
    c = Canvas(256, 128, "#5A23B8")  # 06 musical
    c.poly([(10, 0), (60, 0), (150, 128), (100, 128)], "#7444D0")
    c.poly([(196, 0), (246, 0), (156, 128), (106, 128)], "#7444D0")
    c.text("BOOM!", 128, 48, 220, "#FFD21F", 56)
    c.text("THE MUSICAL", 128, 106, 220, "#F4F1E8", 14)
    out["06"] = c
    c = Canvas(128, 256, "#FF4FB0")  # 07 ice pop
    c.halftone("#FF7CC6", 8, 2)
    cone = [(40, 150), (88, 150), (64, 214)]
    c.poly([(x + 3, y + 3) for x, y in cone], INK)
    c.poly(cone, "#E8A54B")
    c.put(poly_mask(c.X, c.Y, cone) & ((c.X + c.Y) % 12 < 2), "#A9662A")
    c.disc(64, 136, 26, "#7FE6F0", INK)
    c.disc(64, 102, 22, "#F4F1E8", INK)
    c.disc(64, 76, 7, "#E8202E", INK)
    c.text("ICE", 64, 34, 110, "#FFD21F", 35)
    c.text("POP", 64, 236, 110, "#FFD21F", 28)
    out["07"] = c
    c = Canvas(128, 256, "#36D05A")  # 08 big comic eyes
    c.halftone("#2BB54B", 8, 2)
    for ex in (38, 90):
        c.disc(ex, 96, 25, "#F4F1E8", INK)
        c.disc(ex + 6, 102, 11, INK)
        c.disc(ex + 9, 97, 4, "#F4F1E8")
    r = np.hypot(c.X - 64, c.Y - 140)
    c.put((r >= 30) & (r <= 37) & (c.Y > 146), INK)
    c.text("YUM!", 64, 214, 116, "#FFD21F", 42)
    out["08"] = c
    c = Canvas(128, 256, "#E8202E")  # 09 vertical cascade
    for i, col in enumerate(("#E8202E", "#1E6BFF", "#FF7A1A", "#E8202E", "#1E6BFF", "#FF7A1A", "#E8202E", "#1E6BFF")):
        c.rect(0, i * 32, 128, i * 32 + 32, col)
        c.rect(0, i * 32 + 29, 128, i * 32 + 32, INK)
    c.text("LIVE", 64, 56, 110, "#F4F1E8", 35)
    c.text("BLOX", 64, 128, 110, "#FFD21F", 28)
    c.text("TV", 64, 200, 110, "#F4F1E8", 56)
    out["09"] = c
    c = Canvas(192, 192, "#FF7A1A")  # 10 kapow
    c.rays(96, 96, 14, "#FF9A3D")
    c.burst(96, 96, 52, 88, 16, "#FFD21F")
    c.text("KA", 96, 74, 150, "#E8202E", 49)
    c.text("POW!", 96, 126, 150, "#E8202E", 42)
    out["10"] = c
    c = Canvas(192, 192, "#19C3E6")  # 11 the game itself
    c.halftone("#53D8F0", 9, 2.2)
    c.disc(96, 74, 15, "#FFD21F", INK)
    c.rect(84, 92, 108, 130, INK)
    c.rect(87, 95, 105, 127, "#E8202E")
    c.rect(52, 92, 84, 102, "#E8202E")
    c.rect(108, 86, 140, 96, "#E8202E")
    c.rect(86, 130, 95, 162, "#1E6BFF")
    c.rect(98, 130, 107, 158, "#1E6BFF")
    c.text("RAGDOLL", 96, 26, 176, "#F4F1E8", 21)
    c.text("MAYHEM", 96, 178, 176, "#FFD21F", 21)
    out["11"] = c
    c = Canvas(192, 192, "#13203F")  # 12 thank you heroes
    for sx, sy, sr in ((24, 24, 10), (170, 30, 8), (30, 150, 7), (164, 160, 11), (96, 18, 6)):
        c.poly(star(sx, sy, sr), "#FFD21F")
    c.text("THANK", 96, 62, 170, "#F4F1E8", 35)
    c.text("YOU", 96, 108, 170, "#F4F1E8", 35)
    c.text("HEROES", 96, 158, 150, "#FFD21F", 21)
    out["12"] = c
    for c in out.values():
        c.border()
    return out


def make_material(name, img, base, glow):
    m = bpy.data.materials.new("MAT_" + name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image, tex.interpolation, tex.location = img, "Closest", (-420, 220)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9
    bsdf.inputs["Metallic"].default_value = 0.0
    for key in ("Specular IOR Level", "Specular"):
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = 0.15
            break
    if glow:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = glow
    m.diffuse_color = (*lin(hexc(base)), 1.0)
    m["base"] = base
    return m


# ------------------------------------------------------------------ layout (studs)
FACADE, BACK, DEPTH = 76, 120, 44
CROSS = ((-136, -112), (124, 148))          # cross streets (y)
BLOCKS = ((-200, -136), (-112, 124))        # avenue blocks (y)
ISLAND = (148, 200)                         # tower plaza (y)
ZEBRAS = ((-146, -136), (-112, -102), (114, 124))
LANES_Y = ((-200, -146), (-102, 114))
# (label, row, y0, y1, height, wall, ads)
BUILDINGS = (
    ("W1", "W", -200, -136, 150, "Stone_Beige", "wall"),
    ("W2", "W", -112, -52, 126, "Brick_ArtDeco", "wrap"),
    ("W3", "W", -52, 4, 196, "Concrete_Dark", "tilt"),
    ("W4", "W", 4, 64, 140, "Stone_Beige", "wall"),
    ("W5", "W", 64, 124, 176, "Brick_ArtDeco", "wall"),
    ("W6", "W", 148, 200, 150, "Stone_Beige", "wall"),
    ("E1", "E", -200, -136, 168, "Glass_Cyan", "wall"),
    ("E2", "E", -112, -56, 132, "Stone_Beige", "wall"),
    ("E3", "E", -56, 64, 184, "Concrete_Dark", "mega"),
    ("E4", "E", 64, 124, 150, "Brick_ArtDeco", "wall"),
    ("E5", "E", 148, 200, 114, "Brick_ArtDeco", None),      # the clock tower's base
    ("S1", "S", 0, 74, 120, "Stone_Beige", "wall"),         # south backdrop, faces north; 2 short of the rows,
    ("S2", "S", -74, 0, 140, "Brick_ArtDeco", "wall"),        # whose end piers and cornices stick out 2
)
AWNINGS = {"W3": (1, 5), "W4": (1, 5), "W5": (2,)}
GOODS = ("TKTS_RedNeon", "Traffic_Yellow", "Glass_Cyan", "BikeLane_Green", "Paint_White")  # shop shelves, by bay
TANKS = ("W1", "W4", "E4")
SKYLINE = ((-150, -108, 236, 276, 190, "Stone_Beige"), (-104, -80, 250, 280, 250, "Glass_Cyan"),
           (36, 72, 262, 300, 220, "Stone_Beige"), (34, 70, 214, 250, 150, "Brick_ArtDeco"),
           (110, 150, 236, 280, 270, "Glass_Cyan"), (-46, -10, 270, 306, 170, "Stone_Beige"),
           (-150, -118, 300, 340, 300, "Glass_Cyan"), (80, 108, 300, 336, 230, "Stone_Beige"))
ENDS = ((-136, -120, -136, -112, 84, "Brick_ArtDeco", "right"), (120, 136, -136, -112, 90, "Stone_Beige", "left"),
        (-136, -120, 124, 148, 96, "Stone_Beige", "right"), (120, 136, 124, 148, 80, "Brick_ArtDeco", "left"))


def frame_of(row, y0, y1):
    if row == "W":
        return Frame.facing((-FACADE, y0, 0), (0, 1, 0), (-1, 0, 0)), y1 - y0, DEPTH
    if row == "E":
        return Frame.facing((FACADE, y1, 0), (0, -1, 0), (1, 0, 0)), y1 - y0, DEPTH
    return Frame.facing((y1, -200, 0), (-1, 0, 0), (0, -1, 0)), y1 - y0, 32  # S: y0..y1 is x here


def bays_of(L):
    bays = max(2, round(L / 8))
    bw = L / bays
    mull = [min(max(i * bw - 0.5, 0), L - 1) for i in range(bays + 1)]
    e = bays // 2
    return bays, bw, mull, e, mull[e] + 1, mull[e + 1]


def detail_top(H):
    return 21 + 13 * max(0, min(7, int((H - 23) // 13)))


# ------------------------------------------------------------------ stage 1: scene, units, materials, R15 ref
def stage1():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.cameras, bpy.data.lights, bpy.data.collections):
        for b in list(coll):
            coll.remove(b)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length, sc.unit_settings.length_unit = "METRIC", 1.0, "METERS"
    sc["stud_m"], sc["grid_studs"] = STUD, GRID
    for name in COLLS:
        sc.collection.children.link(bpy.data.collections.new(name))
    try:
        for area in bpy.context.screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.overlay.grid_scale = STUD
                area.spaces.active.clip_end = 2000
    except AttributeError:
        pass
    for name, (base, _, recipe, glow) in MATS.items():
        make_material(name, tile_texture(name, base, recipe, seed=len(name)), base, glow)
    for key, c in ads().items():
        make_material(f"Billboard_{key}", save_image(f"T_Billboard_{key}", c.rgb), "#FF4FB0", 1.1)
    begin()
    # R15 at the start (studs): legs 2.5, torso 2, head 1 = 5.5; arms beside the torso
    for part, cc, dd, m in (("LegL", (5.5, -176, 1.25), (1, 1, 2.5), "Concrete_Dark"), ("LegR", (6.5, -176, 1.25), (1, 1, 2.5), "Concrete_Dark"),
                            ("Torso", (6, -176, 3.5), (2, 1, 2), "TKTS_RedNeon"), ("ArmL", (4.5, -176, 3.5), (1, 1, 2), "Traffic_Yellow"),
                            ("ArmR", (7.5, -176, 3.5), (1, 1, 2), "Traffic_Yellow"), ("Head", (6, -176, 5), (1, 1, 1), "Traffic_Yellow")):
        box(part, cc, dd, m, C0, prefix="REF_Roblox_R15_")
    cams()
    return f"stage 1: {len(MATS) + 12} materials, {len(COLLS)} collections"


def cams():
    sc = bpy.context.scene
    for name, at, to in (("CAM_PlayerEye", (6, -190, EYE + 2.5), (0, 60, 34)), ("CAM_BirdsEye", (0, -300, 230), (0, 10, 10)),
                         ("CAM_West", (40, -40, 10), (-76, -20, 75)), ("CAM_Marriott", (-40, -60, 10), (76, 10, 60)),
                         ("CAM_Plaza", (40, 40, 9), (70, 95, 12)), ("CAM_TKTS", (-20, 18, 16), (-48, 58, 8))):
        cd = bpy.data.cameras.get(name) or bpy.data.cameras.new(name)
        cd.sensor_fit, cd.angle, cd.clip_end = "VERTICAL", math.radians(70), 3000
        ob = bpy.data.objects.get(name) or bpy.data.objects.new(name, cd)
        if ob.name not in bpy.data.collections[C0].objects:
            bpy.data.collections[C0].objects.link(ob)
        ob.location = Vector(at) * STUD
        ob.rotation_euler = (Vector(to) * STUD - ob.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = bpy.data.objects["CAM_PlayerEye"]
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900


# ------------------------------------------------------------------ stage 2: blockout
def stage2():
    if BLOCKOUT not in bpy.data.collections:
        bpy.context.scene.collection.children.link(bpy.data.collections.new(BLOCKOUT))
    wipe(BLOCKOUT)
    begin()
    b = lambda n, x0, x1, y0, y1, z0, z1, m: box(n, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), m, BLOCKOUT, prefix="BLOCK_")
    b("Road", -36, 24, -200, 148, -2, 0, "Asphalt_Comic")
    for cy0, cy1 in CROSS:
        b("Cross", -120, -36, cy0, cy1, -2, 0, "Asphalt_Comic")
        b("Cross", 24, 120, cy0, cy1, -2, 0, "Asphalt_Comic")
    for y0, y1 in BLOCKS:
        b("WestWalk", -76, -36, y0, y1, -1, 1, "Sidewalk_Comic")
        b("EastWalk", 24, 76, y0, y1, -1, 1, "Sidewalk_Comic")
    b("Island", -76, 76, 148, 200, -1, 1, "Stone_Beige")
    for label, row, y0, y1, H, wall, _ in BUILDINGS:
        fr, L, D = frame_of(row, y0, y1)
        fr.box("Mass_" + label, (L / 2, D / 2, H / 2), (L, D, H), wall, None, BLOCKOUT, prefix="BLOCK_")
    for x0, x1, y0, y1, H, wall in SKYLINE + ((-28, 28, 212, 252, 300, "Glass_Cyan"), (-72, -48, 212, 236, 250, "Concrete_Dark")):
        b("Sky", x0, x1, y0, y1, -2, H, wall)
    b("Wedge", -10, 10, 156, 196, 1, 221, "Concrete_Dark")
    b("Wedge", -16, -10, 168, 196, 1, 201, "Concrete_Dark")
    b("Wedge", 10, 16, 168, 196, 1, 201, "Concrete_Dark")
    b("TKTS", -58, -38, 40, 76, 1, 19, "TKTS_RedNeon")
    return f"stage 2: {len(bpy.data.collections[BLOCKOUT].objects)} blockout boxes"


# ------------------------------------------------------------------ stage 3: streets, plaza, TKTS
LANE_STRIPS = (  # x0, x1, material, dashed
    (-36, -29, "BikeLane_Green", False), (-29, -28, "Paint_White", False), (-28, -25, "Asphalt_Comic", False),
    (-25, -24, "Paint_White", False), (-24, -12.5, "Asphalt_Comic", False), (-12.5, -11.5, "Paint_White", True),
    (-11.5, -0.5, "Asphalt_Comic", False), (-0.5, 0.5, "Traffic_Yellow", False), (0.5, 11.5, "Asphalt_Comic", False),
    (11.5, 12.5, "Paint_White", True), (12.5, 24, "Asphalt_Comic", False))
GRATES = ((-20, -16, -184, -178), (4, 8, -153, -147), (-8, -4, -60, -54), (16, 20, 30, 36))
ARROW_Y = -172


def arrows():
    out = []
    for cx in (-18, -6, 6, 18):
        out += [(cx - 1, cx + 1, ARROW_Y, ARROW_Y + 8)]  # shaft, then a stepped head, long enough to read from eye height
        out += [(cx - hw, cx + hw, ARROW_Y + 8 + 2 * k, ARROW_Y + 10 + 2 * k) for k, hw in enumerate((3.5, 2.5, 1.5, 0.5))]
    return out


def stage3():
    wipe(BLOCKOUT)
    wipe(C1)
    for o in [o for o in bpy.data.collections[C3].objects if "TKTS" in o.name]:
        bpy.data.objects.remove(o)
    begin()
    paint = arrows()
    holes = [(a, c, b, d) for a, b, c, d in GRATES + tuple(paint)]  # (x0, y0, x1, y1)
    # avenue lanes
    for y0, y1 in LANES_Y:
        for x0, x1, mat, dashed in LANE_STRIPS:
            if dashed:
                for y, yy in spans(y0, y1, 8):
                    on = int((y + 200) // 8) % 2 == 0
                    box("LaneDash" if on else "Lane", ((x0 + x1) / 2, (y + yy) / 2, -1), (x1 - x0, yy - y, 2), mat if on else "Asphalt_Comic", C1, kind="Road")
            else:
                tiles(x0, x1, y0, y1, -2, 0, x1 - x0, 32, mat, "Road", C1, "Lane", holes if mat == "Asphalt_Comic" else ())
    for x0, x1, y0, y1 in paint:
        box("Arrow", ((x0 + x1) / 2, (y0 + y1) / 2, -1), (x1 - x0, y1 - y0, 2), "Paint_White", C1, kind="Road")
    for x0, x1, y0, y1 in GRATES:
        for i, x in enumerate(np.arange(x0, x1, 1)):
            box("Grate", (x + 0.5, (y0 + y1) / 2, -1), (1, y1 - y0, 2), "Bollard_Steel" if i % 2 == 0 else "Metal_Truss", C1, kind="Metal")
    for y0, y1 in ZEBRAS:  # stripes run along the avenue, a walker steps over them
        for i, x in enumerate(np.arange(-36, 24, 2)):
            box("Zebra", (x + 1, (y0 + y1) / 2, -1), (2, y1 - y0, 2), "Paint_White" if i % 2 == 0 else "Asphalt_Comic", C1, kind="Road")
    # cross streets: intersection, both arms out to the alley ends, zebras for the sidewalks
    for cy0, cy1 in CROSS:
        tiles(-36, 24, cy0, cy1, -2, 0, 12, 12, "Asphalt_Comic", "Road", C1, "Junction")
        for zx0, zx1, ax0, ax1 in ((-74, -62, -120, -36), (62, 74, 24, 120)):
            tiles(ax0, ax1, cy0, cy1, -2, 0, 16, 12, "Asphalt_Comic", "Road", C1, "CrossStreet", [(zx0, cy0, zx1, cy1)])
            for i, y in enumerate(np.arange(cy0, cy1, 2)):
                box("Zebra", ((zx0 + zx1) / 2, y + 1, -1), (zx1 - zx0, 2, 2), "Paint_White" if i % 2 == 0 else "Asphalt_Comic", C1, kind="Road")
    # sidewalks, plazas, curbs, the east plaza's low wall
    for b0, b1 in BLOCKS:
        n0 = b0 if b0 == -200 else b0 + 1
        n1 = b1 - 1
        for x0, x1 in ((-76, -37), (25, 76)):
            if b0 != -200:
                tiles(x0, x1, b0, b0 + 1, -2, 1, 16, 1, "Sidewalk_Comic", "Road", C1, "Curb")
            tiles(x0, x1, b1 - 1, b1, -2, 1, 16, 1, "Sidewalk_Comic", "Road", C1, "Curb")
        tiles(-37, -36, b0, b1, -2, 1, 1, 32, "Sidewalk_Comic", "Road", C1, "Curb")
        tiles(24, 25, b0, b1, -2, 1, 1, 32, "Sidewalk_Comic", "Road", C1, "Curb")
        tiles(-76, -60, n0, n1, -1, 1, 16, 32, "Sidewalk_Comic", "Road", C1, "Sidewalk")
        tiles(-60, -37, n0, n1, -1, 1, 12, 32, "Stone_Beige", "Road", C1, "Plaza")
        tiles(60, 76, n0, n1, -1, 1, 16, 32, "Sidewalk_Comic", "Road", C1, "Sidewalk")
        walls = [(y, min(y + 32, n1 - 4)) for y in np.arange(n0 + 4, n1 - 12, 40)]
        tiles(25, 60, n0, n1, -1, 1, 12, 32, "Stone_Beige", "Road", C1, "Plaza", [(25, a, 27, b) for a, b in walls])
        for a, b in walls:  # low black wall, cut on the street side
            for y, yy in spans(a, b, 16):
                box("PlazaWall", (26, (y + yy) / 2, 0.75), (2, yy - y, 3.5), "Concrete_Dark", C1, kind="Concrete")
                box("PlazaWallTop", (26.5, (y + yy) / 2, 3.25), (1, yy - y, 1.5), "Concrete_Dark", C1, kind="Concrete")
    tiles(-76, 76, 148, 149, -2, 1, 16, 1, "Sidewalk_Comic", "Road", C1, "Curb")
    tiles(-76, 76, 149, 200, -1, 1, 16, 16, "Stone_Beige", "Road", C1, "Plaza")
    tiles(-160, 160, 200, 340, -2, 0, 64, 70, "Asphalt_Comic", "Road", C1, "Backdrop")
    tkts()
    n = len(bpy.data.collections[C1].objects)
    return f"stage 3: {n} street/plaza boxes, TKTS {len([o for o in bpy.data.collections[C3].objects if 'TKTS' in o.name])}"


def tkts():
    x0, x1, ys = -58, -38, 40
    xc = (x0 + x1) / 2
    for i in range(12):
        y, top = ys + 3 * i, 1 + 1.5 * (i + 1)
        if i < 5:
            box("TKTS_Step", (xc, y + 1.5, (1 + top) / 2), (20, 3, top - 1), "TKTS_RedNeon", C3, kind="Concrete")
        else:  # 3 deep (1.5 over the booth's roof), so each tread rests face to face on the one below (Map settles by faces)
            z0 = max(8.5, top - 3)
            box("TKTS_Tread", (xc, y + 1.5, (z0 + top) / 2), (20, 3, top - z0), "TKTS_RedNeon", C3, kind="Concrete")
        for gx in (x0 + 0.25, x1 - 0.25):  # on the steps' edges, each overlapping the next by half
            box("TKTS_Rail", (gx, y + 1.5, top + 1.5), (0.5, 3, 3), "Glass_Cyan", C3, kind="Glass")
    box("TKTS_Booth", (xc, 65.5, 4.75), (20, 21, 7.5), "Concrete_Dark", C3, kind="Concrete")
    for gx in (x0 - 0.25, x1 + 0.25):
        box("TKTS_BoothWindow", (gx, 66, 5), (0.5, 16, 4), "Glass_Cyan", C3, kind="Glass")
    for px in (x0 + 1.5, x1 - 1.5):  # posts from the booth roof to the treads above it (clear of the rails)
        box("TKTS_Post", (px, 64.5, 10), (1, 1, 3), "Metal_Truss", C3, kind="Metal")
        box("TKTS_Post", (px, 75.5, 12.25), (1, 1, 7.5), "Metal_Truss", C3, kind="Metal")
    for kx in (x0 + 3, x1 - 3):  # ticket booths at the foot
        box("TKTS_Kiosk", (kx, 36, 4.5), (6, 6, 7), "Concrete_Dark", C3, kind="Concrete")
        box("TKTS_KioskRoof", (kx, 36, 8.5), (6, 6, 1), "TKTS_RedNeon", C3, kind="Concrete")
        box("TKTS_KioskWindow", (kx, 32.75, 5), (4, 0.5, 3), "Glass_Cyan", C3, kind="Glass")


# ------------------------------------------------------------------ stage 4: buildings and towers
def tower_block(fr, u0, u1, w0, w1, z0, z1, wall, strip, label, coll, floor=13, band=8, faces=("front",), seg=48):
    kind = "Glass" if wall == "Glass_Cyan" else "Concrete"
    skind = "Glass" if strip == "Glass_Cyan" else "Metal"
    for a, c in spans(z0, z1, seg):
        fr.box(label + "_Mass", ((u0 + u1) / 2, (w0 + w1) / 2, (a + c) / 2), (u1 - u0, w1 - w0, c - a), wall, kind, coll)
    z = z0 + 3
    while z + band <= z1 - 2:
        zc = z + band / 2
        for f in faces:
            c, d = {"front": (((u0 + u1) / 2, w0 - 0.25, zc), (u1 - u0 - 4, 0.5, band)),
                    "back": (((u0 + u1) / 2, w1 + 0.25, zc), (u1 - u0 - 4, 0.5, band)),
                    "left": ((u0 - 0.25, (w0 + w1) / 2, zc), (0.5, w1 - w0 - 4, band)),
                    "right": ((u1 + 0.25, (w0 + w1) / 2, zc), (0.5, w1 - w0 - 4, band))}[f]
            fr.box(label + "_Band", c, d, strip, skind, coll)
        z += floor


def building(fr, L, H, wall, label, coll, D=DEPTH, awnings=(), tank=False):
    b = lambda part, c, d, mat, kind: fr.box(f"{label}_{part}", c, d, mat, kind, coll)
    glassy = wall == "Glass_Cyan"
    spandrel, core = ("Metal_Truss", "Concrete_Dark") if glassy else (wall, wall)
    HD = detail_top(H)
    bays, bw, mull, e, d0, d1 = bays_of(L)
    # ground floor shop: sill, mullions, glass, recessed door, dark header, a room behind
    for a0, a1 in ((0, d0), (d1, L)):
        b("Sill", ((a0 + a1) / 2, 0.5, 2), (a1 - a0, 1, 2), "Concrete_Dark", "Concrete")
    b("Doorstep", ((d0 + d1) / 2, 0.5, 0), (d1 - d0, 1, 2), "Sidewalk_Comic", "Road")
    for m in mull:
        b("Mullion", (m + 0.5, 0.5, 10), (1, 1, 14), "Metal_Truss", "Metal")
    for i in range(bays):
        g0, g1 = mull[i] + 1, mull[i + 1]
        if i == e:
            b("Door", ((g0 + g1) / 2, 4.25, 9), (g1 - g0, 0.5, 16), "Glass_Cyan", "Glass")
        else:
            b("Shopfront", ((g0 + g1) / 2, 0.75, 10), (g1 - g0, 0.5, 14), "Glass_Cyan", "Glass")
    b("Header", (L / 2, 0.5, 19), (L, 1, 4), "Metal_Truss", "Metal")
    for u in (0.5, L - 0.5):
        b("PartyWall", (u, 8.5, 10), (1, 15, 22), core, "Concrete")
    b("ShopFloor", (L / 2, 8.5, 0), (L - 2, 15, 2), "Stone_Beige", "Road")
    b("ShopCeiling", (L / 2, 8.5, 20.5), (L - 2, 15, 1), "Concrete_Dark", "Concrete")
    # the shop behind the (see-through in game) windows: a light strip under the ceiling, coloured goods on the
    # back wall per bay, a counter behind the bay next to the door
    b("ShopLight", (L / 2, 8, 19.75), (L - 2, 2, 0.5), "Light_Warm", "Prop")
    for i in range(bays):
        if i != e:
            g0, g1 = mull[i] + 1, mull[i + 1]
            b("Shelf", ((g0 + g1) / 2, 15, 7), (g1 - g0 - 1, 2, 12), GOODS[i % len(GOODS)], "Prop")
    if e + 1 < bays:
        g0, g1 = mull[e + 1] + 1, mull[e + 2]
        b("Counter", ((g0 + g1) / 2, 9, 2.5), (g1 - g0 - 2, 2, 3), "Concrete_Dark", "Concrete")
        b("CounterTop", ((g0 + g1) / 2, 9, 4.25), (g1 - g0 - 1, 3, 0.5), "Stone_Beige", "Concrete")
    b("ShopBack", (L / 2, (16 + D) / 2, 10), (L, D - 16, 22), "Concrete_Dark", "Concrete")
    # floors 1..7: spandrel + window band per floor, piers in front, cornice; dark end piers and cornice = comic ink
    for a, c in spans(21, HD + 2, 48):
        b("Core", (L / 2, (1 + D) / 2, (a + c) / 2), (L, D - 1, c - a), core, "Concrete")
    for k in range((HD - 21) // 13):
        z0 = 21 + 13 * k
        b("Spandrel", (L / 2, 0.5, z0 + 2), (L, 1, 4), spandrel, "Concrete")
        b("Window", (L / 2, 0.75, z0 + 8.5), (L, 0.5, 9), "Glass_Cyan", "Glass")
    for i in range(bays + 1):
        p0 = min(max(i * bw - 0.75, 0), L - 1.5)
        b("Pier", (p0 + 0.75, -0.5, (21 + HD) / 2), (1.5, 1, HD - 21), "Metal_Truss" if i in (0, bays) else spandrel, "Concrete")
    b("Cornice", (L / 2, -0.5, HD + 1), (L, 3, 2), "Metal_Truss", "Concrete")
    top = HD + 2
    if H > HD + 6:
        if glassy:
            tower_block(fr, 2, L - 2, 5, D - 2, HD + 2, H, "Glass_Cyan", "Metal_Truss", label, coll, band=1.5, faces=("front", "left", "right"))
        else:
            tower_block(fr, 2, L - 2, 5, D - 2, HD + 2, H, core, "Glass_Cyan", label, coll, faces=("front", "left", "right"))
        b("Roof", (L / 2, (4 + D - 1) / 2, H + 0.75), (L - 2, D - 5, 1.5), "Metal_Truss", "Concrete")
        top = H + 1.5
    for i in awnings:
        a0, a1 = mull[i], mull[i + 1] + 1
        b("Awning", ((a0 + a1) / 2, -3, 17.5), (a1 - a0, 6, 1), "BikeLane_Green", "Metal")
        for m in (mull[i], mull[i + 1]):
            b("AwningArm", (m + 0.5, -2.5, 16.5), (1, 5, 1), "Metal_Truss", "Metal")
    if tank:  # NYC water tank on the roof
        tu, tw = L * 0.65, D * 0.6
        for du in (-2.5, 2.5):
            for dw in (-2.5, 2.5):
                b("TankLeg", (tu + du, tw + dw, top + 2), (1, 1, 4), "Metal_Truss", "Metal")
        b("Tank", (tu, tw, top + 7.5), (7, 7, 7), "Brick_ArtDeco", "Concrete")
        b("TankRoof", (tu, tw, top + 11.75), (5, 5, 1.5), "Metal_Truss", "Metal")
        b("TankCap", (tu, tw, top + 13), (2, 2, 1), "Metal_Truss", "Metal")
    return HD


def stage4():
    for c in (C2, C3, C4):
        for o in [o for o in bpy.data.collections[c].objects if "TKTS" not in o.name]:
            bpy.data.objects.remove(o)
    wipe(BLOCKOUT)
    begin()
    for label, row, y0, y1, H, wall, _ in BUILDINGS:
        fr, L, D = frame_of(row, y0, y1)
        coll = {"W": C3, "E": C4, "S": C2}[row] if label != "E5" else C2
        building(fr, L, H, wall, label, coll, D, AWNINGS.get(label, ()), label in TANKS)
    clock_tower()
    wedge_tower()
    tower_block(WORLD, -28, 28, 212, 252, 0, 300, "Glass_Cyan", "Metal_Truss", "GlassTower", C2, band=1.5, faces=("front", "left", "right"), seg=60)
    for i in range(5):  # the sharply cut roof, stepped: low to the south, high to the north
        box("GlassTower_Slant", (0, 216 + 8 * i, 300 + 4 * (i + 1)), (56, 8, 8 * (i + 1)), "Glass_Cyan", C2, kind="Glass")
    tower_block(WORLD, -72, -48, 212, 236, 0, 250, "Concrete_Dark", "Metal_Truss", "TwoTS", C2, faces=())
    box("TwoTS_Crown", (-60, 224, 253), (20, 20, 6), "Metal_Truss", C2, kind="Metal")
    for x0, x1, y0, y1, H, wall in SKYLINE:
        glassy = wall == "Glass_Cyan"
        top = H - 24
        tower_block(WORLD, x0, x1, y0, y1, 0, top, wall, "Metal_Truss" if glassy else "Glass_Cyan", "Sky", C2,
                    floor=18, band=1.5 if glassy else 10, faces=("front",), seg=64)  # far backdrop: front bands only
        tower_block(WORLD, x0 + 4, x1 - 4, y0 + 4, y1 - 4, top, H, wall, "", "SkyCrown", C2, faces=())
        box("SkyCap", ((x0 + x1) / 2, (y0 + y1) / 2, H + 1), (x1 - x0 - 12, y1 - y0 - 12, 2), "Metal_Truss", C2, kind="Concrete")
    for x0, x1, y0, y1, H, wall, face in ENDS:
        tower_block(WORLD, x0, x1, y0, y1, -2, H, wall, "Glass_Cyan", "AlleyEnd", C2, faces=(face,))
    for x in (-75, 75):  # the backdrop's corners, where it stops 2 short of the rows
        box("BackdropCorner", (x, -216, 59.5), (2, 32, 121), "Concrete_Dark", C2, kind="Concrete")
    return f"stage 4: {sum(len(bpy.data.collections[c].objects) for c in (C2, C3, C4))} building boxes"


def clock_tower():
    for x0, x1, y0, y1, z0, z1, faces in ((80, 116, 152, 196, 114, 150, ("front", "left")), (84, 112, 156, 192, 150, 176, ("front", "left")),
                                          (88, 108, 160, 188, 176, 200, ())):
        tower_block(WORLD, x0, x1, y0, y1, z0, z1, "Brick_ArtDeco", "Glass_Cyan", "ClockTower", C2, floor=9, band=5, faces=faces)
    for x0, x1, y0, y1, z0, z1 in ((91, 105, 163, 185, 200, 206), (94, 102, 166, 182, 206, 211), (96, 100, 170, 178, 211, 215)):
        box("ClockTower_Roof", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), "Brick_ArtDeco", C2, kind="Concrete")
    box("ClockTower_Globe", (98, 174, 217), (3, 3, 4), "Light_Warm", C2, kind="Glass")
    # two clocks: south face (y = 160) and west face (x = 88), lit faces in dark rings, two hands each
    fs = Frame.facing((98, 160, 188), (1, 0, 0), (0, 1, 0))
    fw = Frame.facing((88, 174, 188), (0, -1, 0), (1, 0, 0))
    for fr in (fs, fw):
        fr.box("Clock_Face", (0, -0.5, 0), (10, 1, 10), "Light_Warm", "Glass", C2)
        for c, d in (((0, -0.5, 5.5), (12, 1, 1)), ((0, -0.5, -5.5), (12, 1, 1)), ((-5.5, -0.5, 0), (1, 1, 10)), ((5.5, -0.5, 0), (1, 1, 10))):
            fr.box("Clock_Ring", c, d, "Metal_Truss", "Metal", C2)
        fr.box("Clock_Hour", (0, -1.25, 2), (1, 0.5, 4), "Metal_Truss", "Metal", C2)
        fr.box("Clock_Minute", (2, -1.75, 0), (4, 0.5, 1), "Metal_Truss", "Metal", C2)


def wedge_tower():
    for a, c in spans(1, 221, 44):
        box("Wedge_Core", (0, 176, (a + c) / 2), (20, 40, c - a), "Concrete_Dark", C2, kind="Concrete")
    for x in (-13, 13):
        for a, c in spans(1, 201, 40):
            box("Wedge_Wing", (x, 182, (a + c) / 2), (6, 28, c - a), "Concrete_Dark", C2, kind="Concrete")
    box("Wedge_Lobby", (0, 155.75, 9), (18, 0.5, 14), "Glass_Cyan", C2, kind="Glass")
    for x in (-9.5, 9.5):
        box("Wedge_LobbyFrame", (x, 155.5, 9), (1, 1, 14), "Metal_Truss", C2, kind="Metal")
    box("Wedge_LobbyHeader", (0, 155.5, 16.5), (20, 1, 1), "Metal_Truss", C2, kind="Metal")
    # the steel mast on top: four posts, three rings, a pole and the ball
    for x in (-8.5, 8.5):
        for y in (157.5, 194.5):
            box("Wedge_MastPost", (x, y, 236), (1, 1, 30), "Metal_Truss", C2, kind="Metal")
    for z in (231.5, 241.5, 251.5):
        full = z > 250
        for y in (157.5, 194.5):
            box("Wedge_MastRing", (0, y, z), (18 if full else 16, 1, 1), "Metal_Truss", C2, kind="Metal")
        for x in (-8.5, 8.5):
            box("Wedge_MastRing", (x, 176, z), (1, 36, 1), "Metal_Truss", C2, kind="Metal")
    box("Wedge_Pole", (0, 176, 241), (2, 2, 40), "Bollard_Steel", C2, kind="Metal")
    box("Wedge_Ball", (0, 176, 263), (4, 4, 4), "Light_Warm", C2, kind="Glass")


# ------------------------------------------------------------------ stage 5: billboards and trusses
def pick(rng, w, h):
    a = w / h
    keys = LANDSCAPE if a > 1.4 else PORTRAIT if a < 0.75 else SQUARE
    return "Billboard_" + rng.choice(keys)


def billboard(fr, u0, z0, W, H, mat, label="BB", stand=2, w0=-1.0, uv=(0.0, 1.0)):
    """A screen in a thick dark frame, on a truss `stand` deep off the wall plane w0 (none when stand is 0).
    Truss w [w0-stand, w0], frame w [w0-stand-2, w0-stand], panels in the back half of the frame (lips in front)."""
    B = 1.5 if min(W, H) >= 8 else 1.0
    if stand > 0:
        wt = w0 - stand / 2
        for z in (z0 + 0.5, z0 + H - 0.5):
            fr.box(label + "_TrussRail", (u0 + W / 2, wt, z), (W, stand, 1), "Metal_Truss", "Metal", C5)
        n = 3 if W >= 32 else 2  # end posts, plus one in the middle of a wide screen
        for i in range(n):
            p = u0 + 0.5 + (W - 1) * i / (n - 1)
            fr.box(label + "_TrussPost", (p, wt, z0 + H / 2), (1, stand, H - 2), "Metal_Truss", "Metal", C5)
    wf = w0 - stand
    for c, d in (((u0 + W / 2, wf - 1, z0 + B / 2), (W, 2, B)), ((u0 + W / 2, wf - 1, z0 + H - B / 2), (W, 2, B)),
                 ((u0 + B / 2, wf - 1, z0 + H / 2), (B, 2, H - 2 * B)), ((u0 + W - B / 2, wf - 1, z0 + H / 2), (B, 2, H - 2 * B))):
        fr.box(label + "_Frame", c, d, "Metal_Truss", "Metal", C5)
    k = max(1, round((W - 2 * B) / 24))
    pw = (W - 2 * B) / k
    for i in range(k):
        r = (uv[0] + (uv[1] - uv[0]) * i / k, 0.0, uv[0] + (uv[1] - uv[0]) * (i + 1) / k, 1.0)
        fr.box(label + "_Screen", (u0 + B + pw * (i + 0.5), wf - 0.5, z0 + H / 2), (pw, 1, H - 2 * B), mat, "Billboard", C5, rect=r)


def ad_wall(fr, u0, u1, z0, z1, rng, label, big=False, w0=-1.0):
    """A cascade of billboards over a rectangle of wall, rows of random height, random widths, some gaps."""
    z = z0
    while z1 - z >= 12:
        h = min(rng.choice((28, 32, 36, 40) if big else (14, 16, 20, 24, 28)), z1 - z)
        u = u0
        while u1 - u >= 8:
            w = min(rng.choice((32, 40, 48, 56) if big else (12, 16, 20, 24, 32)), u1 - u)
            if u1 - u - w < 8:
                w = u1 - u
            if big or rng.random() > 0.22:
                billboard(fr, u, z, w, h, pick(rng, w, h), label, w0=w0)
                if z == z0:  # the lowest row: a lit strip along the front of the bottom frame bar (marquee)
                    B = 1.5 if min(w, h) >= 8 else 1.0
                    fr.box(label + "_Bulbs", (u + w / 2, w0 - 2 - 2.25, z + B / 2), (w - 2 * B - 2, 0.5, 1), "Light_Warm", "Prop", C5)
            u += w + (0 if big else rng.choice((0, 0, 2, 4)))
        z += h + (0 if big else rng.choice((0, 2, 4)))


def stack(fr, u0, W, z0, z1, rng, label, mats):
    z, i = z0, 0
    while z1 - z >= 12:
        h = min(rng.choice((20, 24, 28, 32, 36)), z1 - z)
        billboard(fr, u0, z, W, h, mats[i % len(mats)], label, stand=0, w0=0)
        z, i = z + h, i + 1


def stage5():
    wipe(C5)
    begin()
    rng = random.Random(42)
    for label, row, y0, y1, H, wall, kind in BUILDINGS:
        fr, L, D = frame_of(row, y0, y1)
        HD = detail_top(H)
        _, _, _, _, d0, d1 = bays_of(L)
        fr.box(label + "_ShopSign", ((d0 + d1) / 2, -0.25, 19), (d1 - d0, 0.5, 3), "Billboard_" + rng.choice(LANDSCAPE), "Billboard", C5, rect=(0, 0, 1, 1))
        if kind == "wall":
            ad_wall(fr, 3, L - 3, 24, HD - 4, rng, label)
        elif kind == "mega":  # the Marriott-style wall: one huge connected cascade
            ad_wall(fr, 1, L - 1, 23, HD - 2, rng, label, big=True)
        elif kind == "tilt":
            ad_wall(fr, 3, L - 3, 24, 66, rng, label)
            tilted(fr, label)
        elif kind == "wrap":
            wrap(fr, label, L, HD, rng)
    # the south faces of the first middle-block buildings look at the player's start
    ad_wall(Frame.facing((76, -112, 0), (1, 0, 0), (0, 1, 0)), 4, 40, 24, detail_top(132) - 4, rng, "E2Side", w0=0)
    # the wedge tower: a column of screens from the lobby to the mast, narrow ones on the wings and sides
    stack(Frame.facing((-10, 156, 0), (1, 0, 0), (0, 1, 0)), 0, 20, 18, 220, rng, "Wedge", ["Billboard_" + k for k in ("01", "04", "11", "02", "10", "05", "12", "03", "06")])
    for x in (-16, 10):
        stack(Frame.facing((x, 168, 0), (1, 0, 0), (0, 1, 0)), 0, 6, 18, 200, rng, "WedgeWing", ["Billboard_" + k for k in PORTRAIT])
    for fr in (Frame.facing((-16, 196, 0), (0, -1, 0), (1, 0, 0)), Frame.facing((16, 168, 0), (0, 1, 0), (-1, 0, 0))):
        for z0, z1 in ((40, 80), (100, 150)):
            billboard(fr, 1, z0, 26, z1 - z0, pick(rng, 26, z1 - z0), "WedgeSide", stand=0, w0=0)
    for fr, u0 in ((Frame.facing((-10, 168, 0), (0, -1, 0), (1, 0, 0)), 3), (Frame.facing((10, 156, 0), (0, 1, 0), (-1, 0, 0)), 1)):
        stack(fr, u0, 8, 24, 196, rng, "WedgeSide", ["Billboard_" + k for k in PORTRAIT + SQUARE])  # clear of the wing screens
    # the 2 Times Square-style tower: a red, blue and orange cascade
    stack(Frame.facing((-72, 212, 0), (1, 0, 0), (0, 1, 0)), 0, 24, 20, 246, rng, "TwoTS", ["Billboard_" + k for k in ("09", "02", "10", "07", "05", "09")])
    return f"stage 5: {len(bpy.data.collections[C5].objects)} billboard boxes"


def tilted(fr, label):
    """A giant screen leaning out over the sidewalk (10 deg), hung on outriggers from the piers."""
    t = math.radians(10)
    sub = fr.sub((6, -3, 70), Matrix.Rotation(t, 3, "X"))
    billboard(sub, 0, 0, 44, 36, "Billboard_06", label + "Tilt", stand=0, w0=0)
    for u in (8, 24, 40, 48):
        fr.box(label + "Tilt_Bracket", (u, -2, 70.5), (1, 2, 1), "Metal_Truss", "Metal", C5)
        z = 100.5
        reach = 3 + (z - 70) * math.tan(t) - 0.5
        fr.box(label + "Tilt_Outrigger", (u, -1 - (reach - 1) / 2, z), (1, reach - 1, 1), "Metal_Truss", "Metal", C5)


def wrap(fr, label, L, HD, rng):
    """One screen wrapped round the building's corner: flat on the south face, a 10-segment arc, flat on the front.
    Each arc box is as wide as its arc's inner chord, so neighbours never cut into each other (a thin seam in front)."""
    side = Frame.facing((-120, -112, 0), (1, 0, 0), (0, 1, 0))
    C, R, n = Vector((-81, -107, 0)), 10.0, 10
    arc = R * math.pi / 2
    widths = (34.5, arc, 34.5)
    tot = sum(widths)
    cut = (0, widths[0] / tot, (widths[0] + arc) / tot, 1)
    mat = "Billboard_01"
    billboard(side, 4, 30, 34.5, 40, mat, label + "Wrap", stand=3, w0=0, uv=(cut[0], cut[1]))
    billboard(fr, 5.5, 30, 34.5, 40, mat, label + "Wrap", stand=2, w0=-1, uv=(cut[2], cut[3]))
    half = math.radians(90 / n) / 2
    rc = R * math.cos(half)  # the chord's distance from C; boxes reach 2 in from it
    chord = 2 * (rc - 2) * math.tan(half)
    for i in range(n):
        th = math.radians(-90 + 90 / n * (i + 0.5))
        rad = Vector((math.cos(th), math.sin(th), 0))
        sf = Frame.facing(C + rad * rc, (-math.sin(th), math.cos(th), 0), -rad)
        f0 = cut[1] + (cut[2] - cut[1]) * i / n
        f1 = cut[1] + (cut[2] - cut[1]) * (i + 1) / n
        for z, hgt in ((30.75, 1.5), (69.25, 1.5)):
            sf.box(label + "Arc_Frame", (0, 1, z), (chord, 2, hgt), "Metal_Truss", "Metal", C5)
        sf.box(label + "Arc_Screen", (0, 1.5, 50), (chord, 1, 37), mat, "Billboard", C5, rect=(f0, 0, f1, 1))
    ad_wall(fr, 42, L - 3, 24, HD - 4, rng, label)
    ad_wall(fr, 3, 40, 74, HD - 4, rng, label)
    ad_wall(side, 4, 40, 74, HD - 4, rng, label + "Side", w0=0)


# ------------------------------------------------------------------ stage 6: street props
def lamp(x, y, s):
    b = lambda p, c, d, m: box("Lamp_" + p, c, d, m, C6, kind="Metal")
    b("Base", (x, y, 2), (2, 2, 2), "Bollard_Steel")
    for z0 in (3, 12, 21):
        b("Pole", (x, y, z0 + 4.5), (1, 1, 9), "Bollard_Steel")
    b("Arm", (x + s * 4, y, 29.5), (7, 1, 1), "Bollard_Steel")
    b("Head", (x + s * 6.5, y, 28.5), (3, 2, 1), "Concrete_Dark")
    box("Lamp_Light", (x + s * 6.5, y, 27.75), (2, 1, 0.5), "Light_Warm", C6, kind="Prop")


def bollard(x, y, z=0):
    box("Bollard_Base", (x, y, z + 0.5), (2, 2, 1), "Bollard_Steel", C6, kind="Metal")
    box("Bollard_Shaft", (x, y, z + 2), (1, 1, 2), "Bollard_Steel", C6, kind="Metal")
    box("Bollard_Cap", (x, y, z + 3.25), (2, 2, 0.5), "Traffic_Yellow", C6, kind="Metal")


def signal_pole(x, y, s, heads, street):
    b = lambda p, c, d, m: box("Signal_" + p, c, d, m, C6, kind="Prop")
    b("Base", (x, y, 2), (2, 2, 2), "Bollard_Steel")
    for z0 in (3, 11, 19):
        b("Pole", (x, y, z0 + 4), (1, 1, 8), "Bollard_Steel")
    far = max(abs(h - x) for h in heads) + 2
    b("Arm", (x + s * (0.5 + far / 2), y, 25.5), (far, 1, 1), "Bollard_Steel")
    for hx in heads:
        b("Hanger", (hx, y, 24.5), (1, 1, 1), "Metal_Truss")
        b("Housing", (hx, y, 20.5), (2, 2, 7), "Traffic_Yellow")
        for k, m in enumerate(("BikeLane_Green", "Light_Warm", "TKTS_RedNeon")):
            b("Light", (hx, y - 1.25, 18.25 + 2 * k), (1, 0.5, 1.5), m)
            b("Visor", (hx, y - 1.5, 19.25 + 2 * k), (2, 1, 0.5), "Metal_Truss")
    for o in (b("StreetSign", (x, y - 0.75, 15), (6, 0.5, 2), "Paint_White"),
              b("StreetSignFace", (x, y - 1.25, 15), (5, 0.5, 1), "BikeLane_Green")):
        o["street"] = street


def sign(x, y, kind):
    box("Sign_Post", (x, y, 5), (1, 1, 8), "Bollard_Steel", C6, kind="Prop")
    box("Sign_Post", (x, y, 11), (1, 1, 4), "Bollard_Steel", C6, kind="Prop")
    if kind == "noentry":
        box("Sign_Plate", (x, y - 0.75, 11.5), (3, 0.5, 3), "TKTS_RedNeon", C6, kind="Prop")
        box("Sign_Bar", (x, y - 1.25, 11.75), (2, 0.5, 0.5), "Paint_White", C6, kind="Prop")
    else:
        box("Sign_Plate", (x, y - 0.75, 12), (5, 0.5, 2), "Concrete_Dark", C6, kind="Prop")
        box("Sign_Arrow", (x - 0.5, y - 1.25, 12), (3, 0.5, 0.5), "Paint_White", C6, kind="Prop")
        box("Sign_ArrowHead", (x + 1.5, y - 1.25, 12), (1, 0.5, 1.5), "Paint_White", C6, kind="Prop")


def bench(x, y, s):
    fr = Frame.facing((x, y, 0), (0, s, 0), (-s, 0, 0))
    for p, c, d in (("Foot", (0, 0, 1.25), (8, 4, 0.5)), ("Riser", (0, 1.25, 2.25), (8, 1.5, 1.5)),
                    ("Seat", (0, 0, 3.5), (8, 4, 1)), ("Back", (0, 2.5, 3.5), (8, 1, 5))):
        fr.box("Bench_" + p, c, d, "Concrete_Dark", "Prop", C6)


def bin_(x, y):
    box("Bin_Body", (x, y, 2.5), (2, 2, 3), "Concrete_Dark", C6, kind="Prop")
    box("Bin_Lid", (x, y, 4.25), (3, 3, 0.5), "Concrete_Dark", C6, kind="Prop")
    box("Bin_Graphic", (x, y - 1.25, 2.5), (1, 0.5, 2), "Billboard_11", C6, kind="Prop", rect=(0, 0, 1, 1))


def planter(x, y):
    box("Planter_Box", (x, y, 2.5), (6, 6, 3), "Concrete_Dark", C6, kind="Prop")
    box("Planter_Bush", (x, y, 5), (5, 5, 2), "BikeLane_Green", C6, kind="Prop")
    box("Planter_Top", (x, y, 6.75), (3, 3, 1.5), "BikeLane_Green", C6, kind="Prop")


def kiosk(x, y, color):
    box("Kiosk_Body", (x, y, 5), (6, 6, 8), color, C6, kind="Prop")
    box("Kiosk_Roof", (x, y, 9.5), (8, 8, 1), "TKTS_RedNeon" if color != "TKTS_RedNeon" else "Metal_Truss", C6, kind="Prop")
    box("Kiosk_Sign", (x, y - 3.25, 7), (4, 0.5, 2), "Billboard_" + ("04" if color != "TKTS_RedNeon" else "02"), C6, kind="Prop", rect=(0, 0, 1, 1))
    box("Kiosk_Window", (x, y - 3.25, 4.5), (4, 0.5, 3), "Glass_Cyan", C6, kind="Prop")


def flagpole(x, y, cols):
    box("Flag_Base", (x, y, 1.5), (3, 3, 1), "Concrete_Dark", C6, kind="Metal")
    for z0 in (2, 12, 22, 32):
        box("Flag_Pole", (x, y, z0 + 5), (1, 1, 10), "Bollard_Steel", C6, kind="Metal")
    box("Flag_Finial", (x, y, 42.5), (2, 2, 1), "Traffic_Yellow", C6, kind="Metal")
    for k, m in enumerate(cols):  # a stiff comic wave: each third steps half a stud, still sharing a face with the last
        box("Flag_Cloth", (x + 2 + 3 * k, y + (0.5 if k % 2 == 0 else 1.0), 37.5), (3, 1, 7), m, C6, kind="Prop")


def hydrant(x, y):
    box("Hydrant_Base", (x, y, 1.25), (2, 2, 0.5), "Traffic_Yellow", C6, kind="Prop")
    box("Hydrant_Body", (x, y, 2.75), (1, 1, 2.5), "Traffic_Yellow", C6, kind="Prop")
    box("Hydrant_Cap", (x, y, 4.25), (2, 2, 0.5), "Traffic_Yellow", C6, kind="Prop")
    for s in (-1, 1):
        box("Hydrant_Nozzle", (x + s * 0.75, y, 3), (0.5, 1, 1), "Bollard_Steel", C6, kind="Prop")


def ebox(x, y):
    box("EBox_Body", (x, y, 3), (3, 2, 4), "Bollard_Steel", C6, kind="Prop")
    box("EBox_Lid", (x, y, 5.25), (3, 2, 0.5), "Concrete_Dark", C6, kind="Prop")


def taxi_parts(x, y, fwd, z=0):
    fwd = Vector(fwd)
    fr = Frame.facing((x, y, z), fwd.cross(Vector((0, 0, 1))), fwd)
    parts = [("Wheel", (su * 3, sw * 3.5, 1.5), (1, 3, 3), "Concrete_Dark") for su in (-1, 1) for sw in (-1, 1)]
    parts += [("Body", (0, 0, 2.5), (5, 14, 3), "Traffic_Yellow"), ("Cabin", (0, -0.25, 5), (4, 5.5, 2), "Glass_Cyan"),
              ("Roof", (0, -0.25, 6.25), (4, 5.5, 0.5), "Traffic_Yellow"), ("RoofSign", (0, -0.5, 7), (2, 1, 1), "Light_Warm"),
              ("Bumper", (0, 7.25, 1.5), (5, 0.5, 1), "Bollard_Steel"), ("Bumper", (0, -7.25, 1.5), (5, 0.5, 1), "Bollard_Steel")]
    parts += [("Headlight", (su * 1.5, 7.25, 3), (1, 0.5, 1), "Light_Warm") for su in (-1, 1)]
    parts += [("Taillight", (su * 1.5, -7.25, 3), (1, 0.5, 1), "TKTS_RedNeon") for su in (-1, 1)]
    parts += [("Checker", (su * 2.75, 0, 3.5), (0.5, 3, 1), "Concrete_Dark") for su in (-1, 1)]
    return [(fr, "Taxi_" + p, c, d, m, "Prop", {}) for p, c, d, m in parts]


def taxi(x, y, fwd):
    for fr, n, c, d, m, k, kw in taxi_parts(x, y, fwd):
        fr.box(n, c, d, m, k, C6, **kw)


def shed(y0, y1):
    """NYC sidewalk shed over the east sidewalk: posts, beams, a deck, a dark green fascia and lamps under it."""
    posts = list(range(y0 + 2, y1, 8))
    for p in posts:
        for x in (62.5, 74.5):
            box("Shed_Post", (x, p, 7), (1, 1, 12), "Bollard_Steel", C6, kind="Metal")
        box("Shed_CrossBeam", (68.5, p, 13.5), (11, 1, 1), "Metal_Truss", C6, kind="Metal")
    for x in (62.5, 74.5):
        box("Shed_Beam", (x, (y0 + y1) / 2, 13.5), (1, y1 - y0 - 2, 1), "Metal_Truss", C6, kind="Metal")
    for a, c in spans(y0, y1, 16):
        box("Shed_Deck", (69, (a + c) / 2, 14.5), (14, c - a, 1), "Metal_Truss", C6, kind="Metal")
        box("Shed_Fascia", (61.75, (a + c) / 2, 14.5), (0.5, c - a, 5), "BikeLane_Green", C6, kind="Metal")
    for p in posts[:-1]:
        box("Shed_Lamp", (68.5, p + 4, 13.75), (4, 2, 0.5), "Light_Warm", C6, kind="Prop")


# ------------------------------------------------------------------ street details: placed only where they fit
class Props:
    """A prop's boxes all go in or none: each spot is checked against every box already there (no overlap) and
    against the floor under it (one flat top, so nothing hangs over a curb). Skipped spots are listed."""

    def __init__(self):
        bpy.context.view_layer.update()
        lo, hi, flo, fhi = [], [], [], []
        for o in bpy.data.objects:
            if o.name.startswith("DESTR_"):
                pts = np.array([o.matrix_world @ Vector(c) for c in o.bound_box]) / STUD
                lo.append(pts.min(0))
                hi.append(pts.max(0))
                if o.users_collection[0].name == C1 and "PlazaWall" not in o.name:
                    flo.append(lo[-1])
                    fhi.append(hi[-1])
        self.lo, self.hi, self.flo, self.fhi = np.array(lo), np.array(hi), np.array(flo), np.array(fhi)
        self.placed, self.skipped = 0, []

    def ground(self, x0, y0, x1, y1):
        tops = []
        for px, py in ((x0, y0), (x0, y1), (x1, y0), (x1, y1), ((x0 + x1) / 2, (y0 + y1) / 2)):
            px, py = px + (0.25 if px == x0 else -0.25), py + (0.25 if py == y0 else -0.25)
            under = (self.flo[:, 0] <= px) & (px <= self.fhi[:, 0]) & (self.flo[:, 1] <= py) & (py <= self.fhi[:, 1])
            if not under.any():
                return None
            tops.append(self.fhi[under, 2].max())
        return tops[0] if max(tops) - min(tops) < 1e-6 else None

    def put(self, label, make, x, y, r):
        """make(z) -> parts (frame, name, c, d, mat, kind, kw); r: the prop's half footprint for the floor check."""
        z = self.ground(x - r, y - r, x + r, y + r)
        if z is None:
            self.skipped.append((label, x, y, "floor"))
            return False
        parts = make(z)
        L, H = [], []
        for fr, _, c, d, _, _, _ in parts:
            R = np.abs(np.array(fr.M.to_3x3()))
            w, wd = np.array(fr.M @ Vector(c)), R @ np.array(d)
            L.append([snap(v) for v in w - wd / 2])
            H.append([snap(v) for v in w + wd / 2])
        L, H = np.array(L), np.array(H)
        ov = np.minimum(H[:, None], self.hi[None]) - np.maximum(L[:, None], self.lo[None])
        if (ov > 1e-3).all(2).any():
            self.skipped.append((label, x, y, "taken"))
            return False
        for fr, n, c, d, m, k, kw in parts:
            fr.box(n, c, d, m, k, C6, **kw)
        self.lo, self.hi = np.vstack([self.lo, L]), np.vstack([self.hi, H])
        self.placed += 1
        return True


def at(x, y, z):
    return Frame(Matrix.Translation(Vector((x, y, z))))


def bus_parts(x, y, z):
    """A city bus heading north: white body, a window band, lights, an ad on each side (lit in game)."""
    fr = Frame.facing((x, y, z), (1, 0, 0), (0, 1, 0))
    p = [(fr, "Bus_Wheel", (su * 3.5, sw * 10, 2), (1, 4, 4), "Concrete_Dark") for su in (-1, 1) for sw in (-1, 1)]
    p += [(fr, "Bus_Body", (0, 0, 4), (6, 30, 4), "Paint_White"), (fr, "Bus_Windows", (0, 0, 8), (6, 28, 4), "Glass_Cyan"),
          (fr, "Bus_Roof", (0, 0, 10.5), (6, 30, 1), "Paint_White"), (fr, "Bus_Sign", (0, 15.25, 8.5), (4, 0.5, 1), "Light_Warm")]
    p += [(fr, "Bus_Cap", (0, s * 14.5, 8), (6, 1, 4), "Paint_White") for s in (-1, 1)]
    p += [(fr, "Bus_Headlight", (su * 2, 15.25, 3.5), (1, 0.5, 1), "Light_Warm") for su in (-1, 1)]
    p += [(fr, "Bus_Taillight", (su * 2, -15.25, 3.5), (1, 0.5, 1), "TKTS_RedNeon") for su in (-1, 1)]
    out = [(f, n, c, d, m, "Prop", {}) for f, n, c, d, m in p]
    for side, ad in ((1, "02"), (-1, "04")):  # into the bus from its side: the image faces out
        sf = Frame.facing((x + side * 3.5, y, z), (0, side, 0), (-side, 0, 0))
        out.append((sf, "Bus_Ad", (0, 0.25, 4.25), (8, 0.5, 3.5), "Billboard_" + ad, "Prop", {"rect": (0, 0, 1, 1)}))
    return out


def cart_parts(x, y, z):
    """A hot dog cart with a yellow and red umbrella, its MEGA BURGER side to the south."""
    W = at(x, y, z)
    p = [(W, "Cart_Wheel", (s * 2.5, 0, 1), (1, 2, 2), "Concrete_Dark", {}) for s in (-1, 1)]
    p += [(W, "Cart_Body", (0, 0, 2.75), (4, 3, 3.5), "Bollard_Steel", {}),
          (W, "Cart_Graphic", (0, -1.75, 2.75), (3, 0.5, 2.5), "Billboard_03", {"rect": (0.38, 0, 0.98, 1)}),
          (W, "Cart_Counter", (0, 0, 4.75), (4, 3, 0.5), "Paint_White", {}),
          (W, "Cart_Pole", (0, 0, 7.5), (1, 1, 5), "Bollard_Steel", {}),
          (W, "Cart_Umbrella", (0, 0, 10.5), (7, 7, 1), "Traffic_Yellow", {}),
          (W, "Cart_UmbrellaTop", (0, 0, 11.5), (4, 4, 1), "TKTS_RedNeon", {})]
    p += [(W, "Cart_Bottle", (s * 1.25, 0, 5.5), (1, 1, 1), m, {}) for s, m in ((-1, "TKTS_RedNeon"), (1, "Traffic_Yellow"))]
    return [(f, n, c, d, m, "Prop", kw) for f, n, c, d, m, kw in p]


def news_parts(x, y, z, face):
    """Three newspaper boxes side by side along y, their windows towards `face` (+1 east, -1 west)."""
    W, out = at(x, y, z), []
    for k, m in enumerate(("TKTS_RedNeon", "Glass_Cyan", "Traffic_Yellow")):
        out += [(W, "News_Box", (0, 2 * k - 2, 1.5), (2, 2, 3), m, "Prop", {}),
                (W, "News_Lid", (0, 2 * k - 2, 3.25), (2, 2, 0.5), "Concrete_Dark", "Prop", {}),
                (W, "News_Window", (face * 1.25, 2 * k - 2, 2), (0.5, 1, 1), "Paint_White", "Prop", {})]
    return out


def link_parts(x, y, z, ad):
    """A street kiosk: a slim pillar with an ad screen on both faces (north and south), a lit top."""
    W = at(x, y, z)
    north = Frame.facing((x, y, z), (-1, 0, 0), (0, -1, 0))
    return [(W, "Link_Pillar", (0, 0, 5), (3, 1, 10), "Concrete_Dark", "Prop", {}),
            (W, "Link_Top", (0, 0, 10.5), (3, 1, 1), "Light_Warm", "Prop", {}),
            (W, "Link_Screen", (0, -0.75, 6.5), (2, 0.5, 5), "Billboard_" + ad, "Prop", {"rect": (0, 0, 1, 1)}),
            (north, "Link_Screen", (0, -0.75, 6.5), (2, 0.5, 5), "Billboard_" + ad, "Prop", {"rect": (0, 0, 1, 1)})]


def steam_parts(x, y, z):
    """A Con Ed steam stack in the road: orange and white bands on a dark base (steams in game)."""
    W = at(x, y, z)
    out = [(W, "SteamStack_Base", (0, 0, 0.5), (3, 3, 1), "Concrete_Dark", "Prop", {})]
    out += [(W, "SteamStack_Band", (0, 0, 2 + 2 * k), (2, 2, 2), "TKTS_RedNeon" if k % 2 == 0 else "Paint_White", "Prop", {}) for k in range(4)]
    return out


def cafe_parts(x, y, z, canopy):
    """A plaza table under an umbrella, a stool each side."""
    W = at(x, y, z)
    out = [(W, "Cafe_Leg", (0, 0, 1.5), (1, 1, 3), "Concrete_Dark"), (W, "Cafe_Top", (0, 0, 3.25), (4, 4, 0.5), "Paint_White"),
           (W, "Cafe_Pole", (0, 0, 5.5), (1, 1, 4), "Bollard_Steel"), (W, "Cafe_Umbrella", (0, 0, 8), (6, 6, 1), canopy)]
    out += [(W, "Cafe_Stool", (s * 3.5, 0, 1), (2, 2, 2), "Concrete_Dark") for s in (-1, 1)]
    return [(f, n, c, d, m, "Prop", {}) for f, n, c, d, m in out]


def details():
    """More life at street level: traffic, a bus, carts, newspaper boxes, ad kiosks, steam stacks, cafe tables."""
    P = Props()
    for x, y, f in ((-18, -64, (0, 1, 0)), (-6, -30, (0, 1, 0)), (6, 18, (0, 1, 0)), (18, 64, (0, 1, 0)), (-6, 92, (0, 1, 0)),
                    (18, -182, (0, 1, 0)), (-18, 40, (0, -1, 0)), (-96, -124, (1, 0, 0)), (90, 136, (-1, 0, 0))):
        P.put("taxi", lambda z, x=x, y=y, f=f: taxi_parts(x, y, f, z), x, y, 3.5)
    P.put("bus", lambda z: bus_parts(18, -40, z), 18, -40, 4)
    for x, y in ((-48, -92), (-48, 20), (-56, 172)):
        P.put("cart", lambda z, x=x, y=y: cart_parts(x, y, z), x, y, 3.5)
    for x, y, face in ((-42, -170, 1), (-42, 104, 1), (34, -186, -1), (34, -24, -1)):
        P.put("news", lambda z, x=x, y=y, face=face: news_parts(x, y, z, face), x, y, 3)
    for (x, y), ad in zip(((-44, -150), (-44, -40), (-44, 84), (31, -176), (31, -60), (31, 84)), ("07", "08", "09", "07", "09", "08")):
        P.put("link", lambda z, x=x, y=y, ad=ad: link_parts(x, y, z, ad), x, y, 1.5)
    for x, y in ((-6, -190), (6, 40), (-18, 104)):
        P.put("steam", lambda z, x=x, y=y: steam_parts(x, y, z), x, y, 1.5)
    for y, m in zip((-84, -48, 12, 36, 84, 108), ("TKTS_RedNeon", "BikeLane_Green", "Traffic_Yellow", "TKTS_RedNeon", "BikeLane_Green", "Traffic_Yellow")):
        P.put("cafe", lambda z, y=y, m=m: cafe_parts(43, y, z, m), 43, y, 4.5)
    return P.placed, P.skipped


def stage6():
    wipe(C6)
    begin()
    for y in (-190, -150, -96, -56, -16, 24, 84, 116):
        lamp(-62, y, 1)
    for y in (-190, -150, -96, -56, -16, 24):
        lamp(62, y, -1)
    lamp(-40, 172, 1)
    lamp(40, 172, -1)
    for y0, y1 in LANES_Y:
        for y in range(y0 + 4, y1 - 2, 8):
            bollard(-26.5, y)
    for b0, b1 in BLOCKS:
        for y in range(b0 + 4, b1 - 2, 8):
            if not 30 <= y <= 80 and not (b0 == -200 and y > -146) and not (b0 == -112 and y < -100):
                bollard(-39.5, y, 1)
    for x in range(-72, 73, 8):
        if abs(x) > 20:
            bollard(x, 151, 1)
    signal_pole(-40, -142, 1, (-18, -6, 6), "W 44 ST")
    signal_pole(28, -106, -1, (18, 6), "W 45 ST")
    signal_pole(-40, 118, 1, (-18, -6, 6), "W 47 ST")
    signal_pole(28, 151, -1, (18, 8), "W 48 ST")
    for x, y, k in ((-58, -144, "noentry"), (58, -104, "oneway"), (-58, 116, "oneway"), (-30, 156, "noentry")):
        sign(x, y, k)
    for x, s in ((36, 1), (50, -1)):
        for y in (-96, -72, -48, 0, 24, 48, 96):
            bench(x, y, s)
    for x, y in ((30, -84), (30, -36), (30, 12), (30, 60), (30, 108), (-66, -170), (-66, -100), (-66, -40), (-66, 20), (-66, 90), (-50, 190), (50, 190)):
        bin_(x, y)
    for y in (-88, -40, 8, 56, 104):
        planter(56, y)
    for x in (-46, 46):
        planter(x, 162)
    kiosk(44, -20, "TKTS_RedNeon")
    kiosk(44, 72, "TKTS_RedNeon")
    kiosk(-68, -80, "Concrete_Dark")
    kiosk(-30, 186, "Concrete_Dark")
    kiosk(30, 186, "TKTS_RedNeon")
    flagpole(44, -60, ("TKTS_RedNeon", "Paint_White", "Glass_Cyan"))
    flagpole(-24, 160, ("Glass_Cyan", "Paint_White", "TKTS_RedNeon"))
    flagpole(24, 160, ("Traffic_Yellow", "TKTS_RedNeon", "Traffic_Yellow"))
    for x, y in ((-70, -170), (-70, 30), (70, -170), (70, 0), (-70, 160)):
        hydrant(x, y)
    for x, y in ((-73.5, -60), (73.5, -96), (-73.5, 100), (73.5, 40)):
        ebox(x, y)
    for x, y, f in ((-18, -122, (0, 1, 0)), (6, -96, (0, 1, 0)), (18, -150, (0, 1, 0)), (-2, -128, (1, 0, 0))):
        taxi(x, y, f)
    shed(64, 124)
    placed, skipped = details()
    return f"stage 6: {len(bpy.data.collections[C6].objects)} prop boxes, {placed} details placed, skipped {skipped}"


# ------------------------------------------------------------------ stage 7: preview light, comic look, cameras
def stage7():
    sc = bpy.context.scene
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            sc.render.engine = eng
            break
        except TypeError:
            pass
    try:
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
    except TypeError:
        pass
    world = sc.world or bpy.data.worlds.new("World")
    sc.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (*lin(hexc("#8FCBFF")), 1)
    bg.inputs[1].default_value = 0.45  # a strong blue sky turns comic yellows olive
    ld = bpy.data.lights.get("SUN_Preview") or bpy.data.lights.new("SUN_Preview", "SUN")
    ld.energy, ld.angle, ld.color = 4.2, math.radians(2), (1.0, 0.95, 0.86)
    sun = bpy.data.objects.get("SUN_Preview") or bpy.data.objects.new("SUN_Preview", ld)
    if sun.name not in bpy.data.collections[C0].objects:
        bpy.data.collections[C0].objects.link(sun)
    sun.rotation_euler = (math.radians(48), 0, math.radians(-35))
    cams()
    return "stage 7: preview light and cameras set"


# ------------------------------------------------------------------ stage 8: audit, exports
def audit():
    obs = [o for o in bpy.data.objects if o.name.startswith("DESTR_")]
    bad = {"type": [], "scale": [], "thin": [], "origin": [], "normals": [], "faces": []}
    lo, hi, rot = [], [], []
    for o in obs:
        if o.type != "MESH":
            bad["type"].append(o.name)
            continue
        if any(abs(s - 1) > 1e-6 for s in o.scale):
            bad["scale"].append(o.name)
        co = np.array([v.co[:] for v in o.data.vertices]) / STUD
        ext = co.max(0) - co.min(0)
        if ext.min() < GRID * 0.999:
            bad["thin"].append(o.name)
        if np.abs(co.mean(0)).max() > 1e-4:
            bad["origin"].append(o.name)
        if len(o.data.polygons) != 6:
            bad["faces"].append(o.name)
        if any(p.normal.dot(p.center) <= 0 for p in o.data.polygons):
            bad["normals"].append(o.name)
        if o.get("aligned"):
            c = np.array(o.location) / STUD
            lo.append(c + co.min(0))
            hi.append(c + co.max(0))
        else:
            rot.append(o)
    al = [o for o in obs if o.get("aligned")]
    lo, hi = np.array(lo), np.array(hi)
    overlaps = []
    for i in range(len(al)):
        ov = np.minimum(hi[i], hi[i + 1:]) - np.maximum(lo[i], lo[i + 1:])
        for j in np.flatnonzero((ov > 1e-3).all(1)):
            overlaps.append((al[i].name, al[i + 1 + j].name, round(float(np.prod(ov[j])), 3)))
    off = int(np.count_nonzero(np.abs(np.concatenate([lo, hi]) / GRID - np.round(np.concatenate([lo, hi]) / GRID)) > 1e-4))
    keys = {(tuple(np.round(np.array(o.matrix_world.translation) / STUD, 3)), tuple(np.round(o.dimensions / STUD, 3))) for o in rot}
    # rotated boxes: points sampled through each one (2 % in from its faces) must sit in no other box
    t = (np.arange(7) + 0.5) / 7 * 0.96 + 0.02
    grid = np.stack(np.meshgrid(t, t, t, indexing="ij"), -1).reshape(-1, 3)
    rot_hits = []
    for o in rot:
        co = np.array([v.co[:] for v in o.data.vertices])
        pts = co.min(0) + grid * (co.max(0) - co.min(0))
        W = np.array([o.matrix_world @ Vector(p) for p in pts]) / STUD
        inside = ((W[:, None, :] > lo[None] + 1e-3) & (W[:, None, :] < hi[None] - 1e-3)).all(2).any(0)
        rot_hits += [(o.name, al[j].name) for j in np.flatnonzero(inside)]
        for q in rot:
            if q is not o:
                inv = q.matrix_world.inverted()
                cq = np.array([v.co[:] for v in q.data.vertices])
                L = np.array([inv @ Vector(p * STUD) for p in W])
                if ((L > cq.min(0) + 1e-4) & (L < cq.max(0) - 1e-4)).all(1).any():
                    rot_hits.append((o.name, q.name))
    per ={c: len([o for o in bpy.data.collections[c].objects if o.name.startswith("DESTR_")]) for c in COLLS[1:]}
    kinds = {k: len([o for o in obs if o.get("kind") == k]) for k in KINDS}
    mats = {m.name for o in obs for m in o.data.materials}
    return dict(objects=len(obs), tris=sum(2 * len(o.data.polygons) for o in obs), materials=len(mats), per_collection=per,
                kinds=kinds, rotated=len(rot), rotated_duplicates=len(rot) - len(keys), off_grid_faces=off,
                overlaps=len(overlaps), overlap_list=overlaps[:30], rotated_hits=rot_hits[:20],
                **{k: len(v) for k, v in bad.items()},
                bad_examples={k: v[:5] for k, v in bad.items() if v})


def manifest(path):
    """Every box as a native Roblox Part (Map.shatter cuts Parts): Blender (x, y, z) -> Roblox (-x, z, y)."""
    P = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
    rows = []
    for o in bpy.data.objects:
        if not o.name.startswith("DESTR_"):
            continue
        R = P @ o.matrix_world.to_3x3().normalized() @ P.transposed()
        co = np.array([v.co[:] for v in o.data.vertices]) / STUD
        dx, dy, dz = co.max(0) - co.min(0)
        p = P @ (o.matrix_world.translation / STUD)
        coll = o.users_collection[0].name
        rows.append(dict(name=o.name, folder=coll, kind=o["kind"], piece=o["piece"], material=o.data.materials[0].name,
                         color=o.data.materials[0].get("base", "#FFFFFF"), size=[round(dx, 3), round(dz, 3), round(dy, 3)],
                         cframe=[round(v, 4) for v in (*p, *R[0], *R[1], *R[2])]))
    with open(path, "w") as f:
        json.dump(dict(stud_m=STUD, grid=GRID, axes="Roblox (x, y, z) = Blender (-x, z, y), studs", parts=rows), f)
    return len(rows)


# ------------------------------------------------------------------ the game's data module (src/server/TimesSquareData.luau)
P_RBX = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))  # Blender (x, y, z) -> Roblox (-x, z, y); its own inverse
GROUND = 1.0    # Roblox y of the sidewalk top: a structure brick whose bottom is no higher (Map's 0.1) stands
BEDROCK = -2.0  # top of the unbreakable plate under the map (the road slabs' bottom)
DATA = os.path.join(HERE, "..", "..", "src", "server", "TimesSquareData.luau")
NORMAL_IDS = {(0, 1): 0, (1, 1): 1, (2, 1): 2, (0, -1): 3, (1, -1): 4, (2, -1): 5}  # (axis, sign) -> Enum.NormalId value


def family(name):
    """Which structure a box belongs to: (name, whole) - a whole family is one structure (a building with its
    billboards, the clock tower on its base), otherwise every touching cluster of the family is one (a lamp)."""
    n = re.sub(r"_\d{4}$", "", re.sub(r"^DESTR_[A-Za-z]+_", "", name))
    tok = n.split("_")[0]
    m = re.match(r"^([WES]\d)", tok)
    if m:
        return m.group(1), True
    for head, fam in (("Clock", "E5"), ("Wedge", "Wedge"), ("Sky", "Sky"), ("PlazaWall", "PlazaWall")):
        if tok.startswith(head):
            return fam, fam in ("E5", "Wedge")
    return tok, tok in ("GlassTower", "TwoTS", "TKTS")


def touching(a, b, eps=0.05):
    """Map.luau pair(): boxes (lo, hi) share a face."""
    gaps = [max(a[0][i], b[0][i]) - min(a[1][i], b[1][i]) for i in range(3)]  # < 0: overlap on that axis
    return all(g <= eps for g in gaps) and sum(g < -eps for g in gaps) >= 2


SHOP_GLASS = re.compile(r"_(Shopfront|Door)_\d{4}$")  # Glass_Cyan boxes the game shows see-through ("Glass_Shop")
ALIAS = {"Glass_Shop": "Glass_Cyan"}  # game-only materials: the Blender material they look like


def glow_of(o, r):
    """The light a screen gives off: the mean colour of its part `r` of the ad, at full brightness (hex)."""
    img = next(n for n in o.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE").image
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)  # rows from the bottom, as v
    y0, x0 = int(r[1] * h), int(r[0] * w)
    a = px[y0:max(y0 + 1, round(r[3] * h)), x0:max(x0 + 1, round(r[2] * w)), :3].reshape(-1, 3).mean(0)
    a = a / max(a.max(), 1e-3)
    return "".join(f"{round(v * 255):02X}" for v in a)


def roblox_data(path=DATA):
    bpy.context.view_layer.update()  # boxes made in this same call still have matrix_world = identity
    ids = json.load(open(os.path.join(HERE, "roblox_ids.json")))["image"]
    ids.update({k: ids[v] for k, v in ALIAS.items() if v in ids})
    mats = list(MATS) + [f"Billboard_{k}" for k in LANDSCAPE + PORTRAIT + SQUARE] + list(ALIAS)
    kinds = list(KINDS)
    boxes = []
    for o in sorted((o for o in bpy.data.objects if o.name.startswith("DESTR_")), key=lambda o: o.name):
        M = P_RBX @ o.matrix_world.to_3x3().normalized() @ P_RBX
        co = np.array([v.co[:] for v in o.data.vertices]) / STUD
        e = co.max(0) - co.min(0)
        size = np.array((e[0], e[2], e[1]))
        c = np.array(P_RBX @ (o.matrix_world.translation / STUD))
        fam, whole = family(o.name)
        floor = o.users_collection[0].name == C1 and fam != "PlazaWall"
        mat = o.data.materials[0].name[4:]
        if mat == "Glass_Cyan" and SHOP_GLASS.search(o.name):
            mat = "Glass_Shop"
        b = dict(name=o.name, kind=o["kind"], mat=mat, uv=o["uv"], aligned=bool(o["aligned"]),
                 size=size, c=c, M=M, fam=fam, whole=whole, floor=floor, lo=c - size / 2, hi=c + size / 2)
        if "rect" in o:
            b["rect"] = list(o["rect"])
            b["glow"] = glow_of(o, b["rect"])
            if b["aligned"]:  # baked: which world face is the image's (the one whose UVs are not the corner pixel)
                uv = o.data.uv_layers[0].data
                p = next(p for p in o.data.polygons if any(abs(uv[i].uv[0] - 0.006) > 1e-4 for i in p.loop_indices))
                n = P_RBX @ p.normal
                ax = max(range(3), key=lambda i: abs(n[i]))
                b["face"] = NORMAL_IDS[(ax, 1 if n[ax] > 0 else -1)]
            else:
                b["face"] = 5  # Blender local -Y is Roblox local -Z: Front
        boxes.append(b)
    # structures: whole families, touching clusters of the rest, every turned box alone (Map links in its own frame)
    groups = {}
    for b in boxes:
        if not b["floor"] and (b["whole"] or not b["aligned"]):
            groups.setdefault(b["fam"] if b["aligned"] else b["name"], []).append(b)
    loose = [b for b in boxes if not b["floor"] and not b["whole"] and b["aligned"]]
    parent = list(range(len(loose)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i, a in enumerate(loose):
        for j in range(i + 1, len(loose)):
            if a["fam"] == loose[j]["fam"] and touching((a["lo"], a["hi"]), (loose[j]["lo"], loose[j]["hi"])):
                parent[root(i)] = root(j)
    for i, b in enumerate(loose):
        groups.setdefault(f"{b['fam']}#{root(i)}", []).append(b)
    names = sorted(groups, key=lambda k: (not groups[k][0]["whole"], k))
    for g, k in enumerate(names, 1):
        for b in groups[k]:
            b["group"] = g
    # what nothing holds up (it would drop at the first hit on its structure)
    floating = []
    for k in names:
        bs = [b for b in groups[k] if b["aligned"]]
        held = [i for i, b in enumerate(bs) if b["lo"][1] <= GROUND + 0.1]
        seen = set(held)
        while held:
            i = held.pop()
            for j, b in enumerate(bs):
                if j not in seen and touching((bs[i]["lo"], bs[i]["hi"]), (b["lo"], b["hi"])):
                    seen.add(j)
                    held.append(j)
        floating += [b["name"] for j, b in enumerate(bs) if j not in seen]
    # faces that show: not flat against another box's face (bottoms never get a texture)
    planes = {}
    for b in boxes:
        if b["aligned"]:
            for ax in range(3):
                planes.setdefault((ax, -1, round(b["lo"][ax] * 2)), []).append(b)
                planes.setdefault((ax, 1, round(b["hi"][ax] * 2)), []).append(b)
    textures = 0
    for b in boxes:
        has = ids.get(b["mat"]) and (b["uv"] != "rect" or "rect" in b)
        b["mask"] = 0
        if not has:
            continue
        if "rect" in b:
            b["mask"] = 1 << b["face"]
        elif not b["aligned"]:
            b["mask"] = 0b101111  # all but the bottom
        else:
            for (ax, s), nid in NORMAL_IDS.items():
                if nid == 4:
                    continue
                at = b["hi"][ax] if s > 0 else b["lo"][ax]
                o1, o2 = [i for i in range(3) if i != ax]
                cover = any(n is not b and n["lo"][o1] <= b["lo"][o1] + 1e-6 and n["hi"][o1] >= b["hi"][o1] - 1e-6
                            and n["lo"][o2] <= b["lo"][o2] + 1e-6 and n["hi"][o2] >= b["hi"][o2] - 1e-6
                            for n in planes.get((ax, -s, round(at * 2)), ()))
                if not cover:
                    b["mask"] |= 1 << nid
        textures += bin(b["mask"]).count("1")
    # dummies: a free column on a floor tile
    tops = [b for b in boxes if b["floor"]]
    solid = [b for b in boxes if not b["floor"]]
    dummies = []
    for x, y in ((-50, -100), (40, -20), (0, 170), (-66, 30), (66, 100), (-30, 100), (10, -60), (-10, 60), (-66, -160),
                 (50, -170), (-40, 170), (40, 180)):
        p = np.array((-x, 0, y), float)
        under = [b["hi"][1] for b in tops if b["lo"][0] <= p[0] <= b["hi"][0] and b["lo"][2] <= p[2] <= b["hi"][2]]
        if not under:
            continue
        y0 = max(under)
        lo, hi = np.array((p[0] - 1.5, y0, p[2] - 1.5)), np.array((p[0] + 1.5, y0 + 6, p[2] + 1.5))
        if not any(all(b["lo"][i] < hi[i] and b["hi"][i] > lo[i] for i in range(3)) for b in solid):
            dummies.append((p[0], y0 + 3, p[2]))

    def num(v):
        s = f"{float(v):.4f}".rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s
    out = ["-- Times Square: every box of the map, generated by assets/timessquare/times_square.py (roblox_data). Do not edit.",
           "-- Roblox studs from the map's origin: x = -Blender x, y = up, z = north (Blender y). Read by server/TimesSquare.",
           "return {",
           "\tMATS = { -- name, colour, image id (0: plain colour), world tile in studs",
           *[f'\t\t{{ "{m}", "{(INK if m.startswith("Billboard") else MATS[ALIAS.get(m, m)][0]).lstrip("#")}", {ids.get(m, 0)}, '
             f'{num(TILES.get(ALIAS.get(m, m), 0))} }},' for m in mats],
           "\t},",
           "\tKINDS = { " + ", ".join(f'"{k}"' for k in kinds) + " },",
           "\tPIECE = { " + ", ".join(num(KINDS[k]) for k in kinds) + " }, -- destruction cube edge per kind",
           "\tGROUPS = { " + ", ".join(f'"{groups[k][0]["fam"]}"' for k in names) + " }, -- structure names",
           "\t-- group (0: floor tile), kind, material, uv (1 world, 2 fit, 3 rect), textured faces (bits by Enum.NormalId value),",
           "\t-- size x, y, z, centre x, y, z",
           "\tBOXES = {"]
    rot, rect = [], []
    for i, b in enumerate(boxes, 1):
        g = 0 if b["floor"] else b["group"]
        out.append("\t\t{ " + ", ".join(str(v) for v in (g, kinds.index(b["kind"]) + 1, mats.index(b["mat"]) + 1,
                                                           {"world": 1, "fit": 2, "rect": 3}[b["uv"]], b["mask"]))
                   + ", " + ", ".join(num(v) for v in (*b["size"], *b["c"])) + " },")
        if not b["aligned"]:
            rot.append(f"\t\t[{i}] = {{ " + ", ".join(num(b["M"][r][k]) for r in range(3) for k in range(3)) + " },")
        if "rect" in b:
            rect.append(f"\t\t[{i}] = {{ " + ", ".join(num(v) for v in b["rect"]) + f', {b["face"]}, "{b["glow"]}" }},')
    out += ["\t},", "\tROT = { -- turned boxes: rotation matrix by rows", *rot, "\t},",
            "\tRECT = { -- screens: u0, v0, u1, v1 of the image on that face (v up), face (Enum.NormalId value), light colour",
            *rect, "\t},",
            f"\tSPAWN = {{ {num(-6)}, {num(GROUND + 4)}, {num(-176)} }},",
            "\tDUMMIES = { " + ", ".join("{ " + ", ".join(num(v) for v in d) + " }" for d in dummies) + " },",
            "}", ""]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out))
    return dict(boxes=len(boxes), floor=sum(b["floor"] for b in boxes), structures=len(names), turned=len(rot),
                screens=len(rect), textures=textures, floating=floating[:20], floating_n=len(floating), dummies=len(dummies),
                kb=round(os.path.getsize(path) / 1024))


def export_fbx():
    sc = bpy.context.scene
    done = []
    for cname in COLLS[1:]:
        obs = [o for o in bpy.data.collections[cname].objects if o.name.startswith("DESTR_")]
        if not obs:
            continue
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        for o in obs:
            o.select_set(True)
        sc.unit_settings.scale_length = 0.01  # 1 FBX unit = 1 stud (the project's proven route, see hangar.export)
        path = os.path.join(OUT, f"TimesSquare_{cname}.fbx")
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, global_scale=1 / STUD,
                                 apply_scale_options="FBX_SCALE_UNITS", bake_space_transform=True, mesh_smooth_type="FACE",
                                 use_triangles=True, use_custom_props=True, path_mode="COPY", embed_textures=True,
                                 add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")
        sc.unit_settings.scale_length = 1.0
        done.append((os.path.basename(path), len(obs), round(os.path.getsize(path) / 1e6, 1), check_fbx(path, obs)))
    return done


def check_fbx(path, obs):
    """Re-import into a throwaway scene: every name, 12 tris each, the same extent in studs, UVs, textures embedded."""
    want = {o.name: o for o in obs}
    lo = np.min([np.array(o.matrix_world @ v.co) for o in obs for v in o.data.vertices], 0) / STUD
    hi = np.max([np.array(o.matrix_world @ v.co) for o in obs for v in o.data.vertices], 0) / STUD
    before = (set(bpy.data.objects), set(bpy.data.meshes), set(bpy.data.materials), set(bpy.data.images))
    tmp = bpy.data.scenes.new("FbxCheck")
    tmp.unit_settings.scale_length = 0.01
    with bpy.context.temp_override(scene=tmp, view_layer=tmp.view_layers[0]):
        bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before[0]]
    got = {o.name.split(".")[0]: o for o in new}
    assert set(got) == set(want), f"{os.path.basename(path)}: {len(got)} names back, {len(want)} sent"
    assert all(sum(len(p.vertices) - 2 for p in o.data.polygons) == 12 and o.data.uv_layers for o in new)
    pts = np.array([np.array(o.matrix_world @ v.co) for o in new for v in o.data.vertices])
    assert np.abs(pts.min(0) - lo).max() < 0.02 and np.abs(pts.max(0) - hi).max() < 0.02, (pts.min(0), lo, pts.max(0), hi)
    imgs = {m.node_tree.nodes[n].image.name for o in obs for m in o.data.materials for n in range(len(m.node_tree.nodes))
            if m.node_tree.nodes[n].type == "TEX_IMAGE"}
    raw = open(path, "rb").read()
    assert raw.count(b"\x89PNG\r\n\x1a\n") >= len(imgs), "textures embedded"
    for o in new:
        bpy.data.objects.remove(o)
    for coll, keep in zip((bpy.data.meshes, bpy.data.materials, bpy.data.images), before[1:]):
        for b in [b for b in coll if b not in keep]:
            coll.remove(b)
    bpy.data.scenes.remove(tmp)
    return [round(float(v), 1) for v in hi - lo]


def previews():
    sc = bpy.context.scene
    os.makedirs(os.path.join(OUT, "previews"), exist_ok=True)
    try:
        sc.eevee.taa_render_samples = 32
    except AttributeError:
        pass
    for n in ("CAM_PlayerEye", "CAM_BirdsEye", "CAM_West", "CAM_Marriott", "CAM_Plaza", "CAM_TKTS"):
        sc.camera = bpy.data.objects[n]
        sc.render.filepath = os.path.join(OUT, "previews", n[4:] + ".png")
        bpy.ops.render.render(write_still=True)
    sc.camera = bpy.data.objects["CAM_PlayerEye"]


def stage8(export=True, render=True):
    rep = audit()
    # the brief's checklist: the script stops here when the map breaks it
    # (the brief's 4000 objects, raised 2026-12-03 when the user asked for more detail: shops, street props)
    assert rep["objects"] <= 4600 and rep["materials"] <= 25, (rep["objects"], rep["materials"])
    assert rep["overlaps"] == 0 and not rep["rotated_hits"] and rep["off_grid_faces"] == 0, rep["overlap_list"][:5]
    assert not any(rep[k] for k in ("type", "scale", "thin", "origin", "normals", "faces", "rotated_duplicates")), rep["bad_examples"]
    if render:
        previews()
    if export:
        bpy.data.collections[C0].hide_render = True
        for o in bpy.data.collections[C0].objects:
            o.hide_set(o.name.startswith("REF_"))
        rep["manifest"] = manifest(os.path.join(OUT, "TimesSquare_boxes.json"))
        rep["roblox"] = roblox_data()
        rep["fbx"] = export_fbx()
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "TimesSquare_Comic.blend"), relative_remap=True)
    return rep


def build(stages=(1, 3, 4, 5, 6, 7, 8)):
    out = []
    for s in stages:
        out.append(globals()[f"stage{s}"]())
    return out


if __name__ == "__main__" and "--" in sys.argv:
    args = [int(a) for a in sys.argv[sys.argv.index("--") + 1:]] or (1, 3, 4, 5, 6, 7, 8)
    for line in build(args):
        print(line)
