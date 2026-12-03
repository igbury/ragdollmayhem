"""HEAVEN'S ARMORY in the game, stage 3 (vault card "Finisher - deszcz mieczy", "Plan przejścia do gry"): v7's
effects from the live sword_rain scene into Luau data for client/HeavensArmoryFilm. Run it in Agor's Blender
through Blender MCP (never headless), with the scene open:

    exec(compile(open(path).read(), path, "exec"), {"__name__": "__main__", "__file__": path})

Roblox has no shaders, so the effects become unlit meshes: the Neon material with a colour per face (vertex
colours), which shows exactly the colour asked for while it stays under ~0.5 per channel, and only halos above
that (the white cores). `neon()` is that curve, measured in Studio with the film's lighting (Retro tonemapper, no
other post effect). What the shaders did per pixel is cut into the geometry: the bands across a ribbon, the torn
reveal, erase and dissolve as a few stages of each shape (STAGES), which suits effects that move on twos anyway.

Writes src/client/HeavensArmoryFilm/:
  - assets/finisher/upload/HeavensArmoryFx.fbx: the shapes for Studio's 3D Importer, a mesh each, coloured by vertex. The
    game wants them as ReplicatedStorage.HeavensArmoryFx, DoubleSided (that sets only in edit mode) and Precise. Changed
    shapes or colours need importing again
  - FxShapes.luau: each shape's name and box
  - FxTracks<n>.luau: where each effect is, which stage it shows, how see-through (binary: see track_rows)
  - FxCards.luau: the comic cards and cuts (everything parented to the camera) as flat shapes per film frame, in
    units of half the frame's height
"""
import base64
import math
import os
import re
import struct

import bpy
from mathutils import Matrix, Quaternion, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(REPO, "src", "client", "HeavensArmoryFilm")
C = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))  # Blender world (Z up) -> Roblox world (Y up)
CI = C.inverted()

# Colours ----------------------------------------------------------------------------------------------------
NEON = [(0, 0), (0.0715, 1.5), (0.107, 5), (0.143, 14), (0.179, 27), (0.214, 43), (0.25, 58), (0.286, 75), (0.321, 93),
        (0.357, 117), (0.393, 143), (0.429, 171), (0.464, 203), (0.5, 234), (0.53, 255)]  # part colour -> screen, 0-255


def neon(*rgb):
    """The Neon colour that shows as rgb (0-255) on screen."""
    out = []
    for c in rgb:
        for (i0, o0), (i1, o1) in zip(NEON, NEON[1:]):
            if c <= o1:
                out.append(i0 + (i1 - i0) * (c - o0) / (o1 - o0))
                break
        else:
            out.append(NEON[-1][0])
    return tuple(out)


PAL = {  # what v7 shows (its palette times its strength, clipped); the cores are over the curve on purpose: they halo
    "core": (0.64, 0.625, 0.57), "mid": neon(255, 197, 51), "edge": neon(255, 111, 12), "ink": neon(14, 9, 6),
    "core_hot": (0.76, 0.745, 0.69), "mid_hot": neon(255, 246, 110), "edge_hot": neon(255, 160, 24),
    "acc_core": (0.64, 0.57, 0.62), "acc_mid": neon(232, 36, 94), "acc_edge": neon(125, 28, 170),
    "smoke": neon(112, 110, 124), "smoke_dark": neon(74, 72, 88), "star": (0.7, 0.7, 0.67), "white": (0.7, 0.69, 0.65),
    "scorch": neon(26, 14, 8), "cream": neon(255, 243, 212), "gold": neon(255, 214, 70),
    "chrome1": neon(255, 250, 236), "chrome2": neon(255, 222, 150), "chrome3": neon(214, 132, 34), "chrome4": neon(110, 52, 12),
    "trail": neon(255, 246, 140), "ray": neon(255, 236, 60), "bolt": (0.7, 0.76, 0.85), "beam": (0.8, 0.79, 0.72),
    # the cards are drawn in a ViewportFrame, whose colours are plain
    "c_white": (1.0, 1.0, 1.0), "c_core": (1.0, 0.98, 0.925), "c_mid": (1.0, 0.77, 0.2), "c_edge": (1.0, 0.435, 0.05), "c_ink": (0.055, 0.035, 0.024),
    "cloth": neon(152, 46, 42), "cloth_dark": neon(100, 26, 28), "ring": (0.66, 0.65, 0.6),
}
BY_MATERIAL = {"SR_Glow": "trail", "SR_GlowWhite": "white", "SR_Ink": "ink", "SR_PortalRim": "ray", "SR_Bolt": "bolt",
               "SR_Beam": "beam", "SR_Wave": "ring", "SR_Ribbon": "cloth", "SR_RibbonDark": "cloth_dark",
               "SR_FX_Ink": "ink", "SR_FX_StarColour": "gold", "SR_FX_StarCore": "white",
               "SR_AFX_FlatInk": "ink", "SR_AFX_FlatGlint": "star"}
NAMES = list(PAL)


NUMBER = {n: i for i, n in enumerate(NAMES)}


def named(c):
    """A palette colour's number: by its name, or a part colour of its own (r, g, b)."""
    if c not in NUMBER:
        if c not in PAL:
            PAL[c] = c
        NUMBER[c] = len(NAMES)
        NAMES.append(c)
    return NUMBER[c]


# Shapes -----------------------------------------------------------------------------------------------------
class Shape:
    """Triangles in Blender space, a palette colour for each corner (all the same but for the skies)."""

    def __init__(self):
        self.verts, self.index, self.tris = [], {}, []

    def vert(self, p):
        k = (round(p[0], 4), round(p[1], 4), round(p[2], 4))
        if k not in self.index:
            self.index[k] = len(self.verts)
            self.verts.append(k)
        return self.index[k]

    def poly(self, pts, colour):
        """colour: one name, or one per point."""
        cols = [named(c) for c in ([colour] * len(pts) if isinstance(colour, str) else colour)]
        ids = [(self.vert(p), c) for p, c in zip(pts, cols)]
        ids = [a for a, b in zip(ids, ids[1:] + ids[:1]) if a[0] != b[0]]
        for k in range(1, len(ids) - 1):
            (a, ca), (b, cb), (c, cc) = ids[0], ids[k], ids[k + 1]
            if len({a, b, c}) == 3:
                self.tris.append((a, b, c, ca, cb, cc))


def clip(poly, sign=1):
    """The part of poly [(point, field)] where sign * field > 0."""
    out = []
    for (p, g), (q, h) in zip(poly, poly[1:] + poly[:1]):
        g, h = g * sign, h * sign
        if g > 0:
            out.append((p, g * sign))
        if (g > 0) != (h > 0):
            t = g / (g - h)
            out.append((p.lerp(q, t), 0.0))
    return out


def fbm(x, y, z, octaves):  # like the shader's noise: 0..1, mostly 0.25..0.75
    return 0.5 + 0.42 * noise.fractal(Vector((x, y, z)), 0.9, 2.0, octaves)


def ribbon(line, bands, stage, seed, nu=30, scale=(7.0, 2.0), bias=0.35, octaves=3, hot=False):
    """A band along line(u) -> (middle, side, width), in hard colour bands [(distance from the middle 0..1, colour)],
    torn as anime_fx._ribbon_alpha tears it at stage (reveal, erase, dissolve)."""
    rev, era, dis = stage
    s = Shape()
    ds = [d for d, _ in bands] + [1.0]
    half = []
    for (d0, c), d1 in zip(bands, ds[1:]):
        n = 2 if d1 - d0 > 0.3 else 1
        for k in range(n):
            half.append((d0 + (d1 - d0) * k / n, d0 + (d1 - d0) * (k + 1) / n, c))
    strips = [(0.5 - b / 2, 0.5 - a / 2, c) for a, b, c in reversed(half)] + [(0.5 + a / 2, 0.5 + b / 2, c) for a, b, c in half]
    thr = dis * 0.8 * (1.0 + bias + 0.05) - (bias + 0.02)  # (0.8: this noise has shorter peaks than the shader's)

    def at(u, v):
        m, side, w = line(u)
        ur = u + (fbm(u * 2.0, v * 9.0, seed + 1.7, 2) - 0.5) * 0.14
        g = min(rev * 1.08 - ur if rev < 1 else 1.0, ur - era if era > 0 else 1.0)
        if dis > 0:
            g = min(g, fbm(u * scale[0], v * scale[1], seed, octaves) - abs(v - 0.5) * 2 * bias - thr)
        return (m + side * ((v - 0.5) * max(w, 1e-3)), g)

    for i in range(nu):
        u0, u1 = i / nu, (i + 1) / nu
        for v0, v1, c in strips:
            quad = clip([at(u0, v0), at(u0, v1), at(u1, v1), at(u1, v0)])
            if len(quad) > 2:
                s.poly([p for p, _ in quad], (c + "_hot") if hot and c + "_hot" in PAL else c)
    return s


ENERGY = [(0.0, "core"), (0.22, "mid"), (0.6, "edge"), (0.84, "ink")]
INK = [(0.0, "ink"), (0.88, "edge")]
ACCENT = [(0.0, "acc_core"), (0.22, "acc_mid"), (0.6, "acc_edge"), (0.84, "ink")]
WISP = [(0.0, "smoke"), (0.55, "smoke_dark")]
BANDS = {"E": ENERGY, "I": INK, "A": ACCENT, "W": WISP}
# a ribbon's life: shooting out (bright), whole, then eaten from the tail and torn (anime_fx._ribbon_life)
STAGES = [(0.55, 0, 0), (1, 0, 0), (1, 0.14, 0.02), (1, 0.31, 0.14), (1, 0.49, 0.34), (1, 0.66, 0.54), (1, 0.83, 0.74)]


def crescent(span, width):
    def line(u):
        a = math.radians(span) * u
        r = Vector((math.cos(a), math.sin(a), 0))
        return r, r, width * math.sin(math.pi * u) ** 0.8 * (0.3 + 0.7 * u) if 0 < u < 1 else 0.0
    return line


def arc(width):
    def line(u):
        tan = Vector((1, 0, 4 - 8 * u)).normalized()
        w = width * math.sin(math.pi * min(1.0, u * 1.08)) ** 0.7 * (0.5 + 0.5 * math.sin(math.pi * u)) if 0 < u < 0.92 else 0.0
        return Vector((u, 0, 4 * u * (1 - u))), Vector((-tan.z, 0, tan.x)), w
    return line


def track_line(u):  # a ground track from the origin to x = 1, full width at the end
    return Vector((u, 0.03 * math.sin(math.pi * u) - 0.012 * math.sin(3 * math.pi * u), 0)), Vector((0, 1, 0)), min(1.0, u * 4) * (0.8 + 0.2 * math.sin(9 * u))


def ring_line(width):
    def line(u):
        a = 2 * math.pi * u
        r = Vector((math.cos(a), math.sin(a), 0))
        return r, r, width
    return line


def disc(radii, colour):
    s = Shape()
    n = len(radii)
    ring = [Vector((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), 0)) for i, r in enumerate(radii)]
    for i in range(n):
        s.poly([Vector((0, 0, 0)), ring[i], ring[(i + 1) % n]], colour)
    return s


def puff(k, dis):
    """A flat two-grey cloud, its blotches and its tears cut along the noise."""
    import random
    r = random.Random(400 + k)
    ph, lobes = r.uniform(0, 6.28), r.randint(5, 7)
    radii = [0.8 + 0.3 * abs(math.sin(lobes * math.pi * i / 48 + ph)) + r.uniform(-0.04, 0.04) for i in range(48)]
    s = Shape()
    rings = 7
    thr = dis * 1.05 - 0.02
    p = lambda i, j: Vector((radii[i % 48] * math.cos(2 * math.pi * i / 48), radii[i % 48] * math.sin(2 * math.pi * i / 48), 0)) * (j / rings)
    alive = lambda q: fbm(q.x * 3, q.y * 3, k + 5.0, 3) - thr if dis > 0 else 1.0
    dark = lambda q: fbm(q.x * 1.6, q.y * 1.6, k, 2) - 0.56
    for i in range(0, 48, 2):
        for j in range(rings):
            quad = [p(i, j), p(i, j + 1), p(i + 2, j + 1), p(i + 2, j)] if j else [p(i, 0), p(i, 1), p(i + 2, 1)]
            whole = [q for q, _ in clip([(q, alive(q)) for q in quad])]
            for sign, colour in ((1, "smoke_dark"), (-1, "smoke")):
                part = clip([(q, dark(q)) for q in whole], sign) if len(whole) > 2 else []
                if len(part) > 2:
                    s.poly([q for q, _ in part], colour)
    return s


def wave(stage):
    """The liquid-chrome splash (anime_fx.wave_mesh): cream, gold blotches, a black lip."""
    rev, era, dis = stage
    prof = [(0.0, 0.0), (0.04, 0.3), (0.09, 0.6), (0.17, 0.84), (0.29, 0.99), (0.41, 1.02), (0.5, 0.92), (0.53, 0.8)]
    s = Shape()
    nu, nv = 28, 12

    def at(u, v):
        x = v * (len(prof) - 1)
        i = min(int(x), len(prof) - 2)
        r, h = (prof[i][k] + (prof[i + 1][k] - prof[i][k]) * (x - i) for k in (0, 1))
        a, taper = math.radians(80) * (u - 0.5), math.sin(math.pi * u) ** 0.8 if 0 < u < 1 else 0.0
        q = Vector(((1 + r * 0.6 * taper) * math.cos(a), (1 + r * 0.6 * taper) * math.sin(a), h * taper))
        ur = u + (fbm(u * 2, v * 9, 1.7, 2) - 0.5) * 0.14
        g = min(rev * 1.08 - ur if rev < 1 else 1.0, ur - era if era > 0 else 1.0)
        if dis > 0:
            g = min(g, fbm(u * 5, v * 2, 0.3, 3) - abs(v - 0.5) * 0.6 - (dis * 1.35 - 0.32))
        return q, g

    for i in range(nu):
        for j in range(nv):
            quad = clip([at(i / nu, j / nv), at((i + 1) / nu, j / nv), at((i + 1) / nu, (j + 1) / nv), at(i / nu, (j + 1) / nv)])
            if len(quad) < 3:
                continue
            u, v = (i + 0.5) / nu, (j + 0.5) / nv
            b = fbm(u * 3, v * 7, 3.1, 2)
            colour = "ink" if abs(v - 0.5) * 2 > 0.88 else "chrome1" if b < 0.42 or fbm(u * 14, v * 2.5, 7.7, 1) > 0.78 else \
                "chrome2" if b < 0.55 else "chrome3" if b < 0.7 else "chrome4"
            s.poly([q for q, _ in quad], colour)
    return s


def from_scene(name, colour=None):
    """A scene mesh as it is, coloured by its materials (or all in one colour)."""
    me = bpy.data.meshes[name]
    s = Shape()
    if name.startswith("SR_SKY_"):  # sky_fx: its colours are on the face corners, linear, above 1 a glow
        c = me.color_attributes["Col"].data
        own = lambda li: tuple(round(v, 3) for v in (neon(*(srgb(x) for x in c[li].color[:3])) if max(c[li].color[:3]) <= 1.001 else
                                                     tuple(0.53 + 0.11 * (x - 1.0) if x > 1 else neon(srgb(x))[0] for x in c[li].color[:3])))
        for p in me.polygons:
            s.poly([me.vertices[v].co for v in p.vertices], [own(li) for li in p.loop_indices])
        return s
    for p in me.polygons:
        mat = me.materials[p.material_index].name
        if mat == "SR_Ink" and name.startswith("SR_RibbonMesh"):
            continue  # the cloth's outline is a hull turned inside out: drawn from both sides it would cover the cloth
        s.poly([me.vertices[v].co for v in p.vertices], colour or BY_MATERIAL[mat])
    return s


def rhombus(u):  # anime_fx.rhombus_mesh(0.34)
    a = 2 * math.pi * u
    c, d = math.cos(a), math.sin(a)
    return Vector((math.copysign(abs(c) ** 1.6, c), math.copysign(abs(d) ** 1.6, d), 0)), Vector((c, d, 0)), 0.34


def lin(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def srgb(c):
    c = max(0.0, min(1.0, c))
    return 255 * (12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055)


# the skies: colour by height, 0 = straight down, 0.5 = the horizon, 1 = the zenith (sword_rain's world ramps times
# 0.8; `gold` after the slam is the grade's plum, read off the render)
SKIES = {
    "SkyDusk": [(0.0, (90, 60, 70)), (0.5, (255, 150, 80)), (0.56, (235, 120, 110)), (0.75, (120, 80, 140)), (1.0, (40, 40, 90))],
    "SkyNight": [(0.0, (2, 3, 8)), (0.5, (16, 20, 42)), (0.6, (8, 10, 24)), (1.0, (2, 3, 9))],
    "SkyGold": [(0.0, (34, 14, 20)), (0.5, (80, 36, 42)), (0.6, (58, 24, 34)), (0.75, (42, 16, 28)), (1.0, (32, 10, 22))],
}


def sky(name):
    import random
    stops = SKIES[name]
    gain = 1.0 if name == "SkyGold" else 0.8

    def colour(z):
        x = (z + 1) / 2
        for (a, ca), (b, cb) in zip(stops, stops[1:]):
            if x <= b:
                t = (x - a) / (b - a)
                return tuple(srgb((lin(p) + (lin(q) - lin(p)) * t) * gain) for p, q in zip(ca, cb))
        return tuple(srgb(lin(p) * gain) for p in stops[-1][1])

    s = Shape()
    n, rows = 24, [-90, -20, -6, -2, 0, 1.5, 3, 4.5, 6, 8, 10, 12.5, 15, 18, 21, 25, 29, 33, 38, 44, 50, 58, 66, 76, 90]
    p = lambda i, e: Vector((math.cos(2 * math.pi * i / n) * math.cos(math.radians(e)), math.sin(2 * math.pi * i / n) * math.cos(math.radians(e)),
                             math.sin(math.radians(e))))
    for e in rows:
        key = f"{name}{e}"
        PAL.setdefault(key, neon(*colour(math.sin(math.radians(e)))))
    for e0, e1 in zip(rows, rows[1:]):
        for i in range(n):
            s.poly([p(i, e0), p(i + 1, e0), p(i + 1, e1), p(i, e1)], [f"{name}{e}" for e in (e0, e0, e1, e1)])
    if name != "SkyDusk":  # stars: little diamonds just inside the dome
        r = random.Random(5)
        for _ in range(420):
            z = r.uniform(0.04, 1.0)
            a = r.uniform(0, 2 * math.pi)
            d = Vector((math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z))
            t = d.cross(Vector((0, 0, 1)) if z < 0.98 else Vector((1, 0, 0))).normalized()
            b = d.cross(t)
            w = r.choice((0.0011, 0.0014, 0.0022))
            s.poly([d * 0.985 + v * w for v in (t, b, -t, -b)], "chrome1" if name == "SkyNight" else "chrome2")
    return s


def shapes():
    """[(name, Shape)]: every stage of a family in a row; an effect's record points at the first."""
    out = []
    first = {}

    def add(family, stages):
        first[family] = len(out)
        for k, s in enumerate(stages):
            out.append((f"{family}_{k}", s))

    for span in (130, 185):
        for width in (16, 22, 36):
            add(f"E{span}_{width}", [ribbon(crescent(span, width / 100), ENERGY, st, span + width, hot=k == 0) for k, st in enumerate(STAGES)])
    for pal in "IA":
        add(f"{pal}165_30", [ribbon(crescent(165, 0.30), BANDS[pal], st, 7 if pal == "I" else 11, scale=(4.0, 1.5) if pal == "I" else (7.0, 2.0),
                                    bias=0.25 if pal == "I" else 0.35) for st in STAGES])
    add("W125_24", [ribbon(crescent(125, 0.24), WISP, st, 3, nu=20, scale=(5.0, 2.0), bias=0.45) for st in STAGES])
    add("ArcE", [ribbon(arc(0.16), ENERGY, st, 21, nu=24, hot=k == 0) for k, st in enumerate(STAGES)])
    add("ArcI", [ribbon(arc(0.42), INK, st, 22, nu=24, scale=(4.0, 1.5), bias=0.25) for st in STAGES])
    add("Line", [ribbon(track_line, ENERGY, (r, e, 0), 31, nu=40, hot=h) for r, e, h in LINE])
    add("Scorch", [ribbon(track_line, [(0.0, "scorch")], (1, 0, d), 31, nu=40, scale=(30.0, 2.0)) for _, d in SCORCH])
    add("Ring", [ribbon(ring_line(0.11), ENERGY, (r, 0, 0), 33, nu=64, hot=h) for r, h in RING])
    for k in range(3):
        add(f"Shard{k}", [from_shard(k)])
    add("DotInk", [disc([1.0] * 12, "ink")])
    add("DotGold", [disc([1.0] * 12, "gold")])
    add("DotWhite", [disc([1.0] * 16, "white")])
    add("Star", [disc([1.0 if i % 2 == 0 else 0.2 for i in range(8)], "star")])
    for k in range(3):
        add(f"Puff{k}", [puff(k, d) for d in PUFF])
    add("Wave", [wave(st) for st in WAVE])
    add("Dome", [ribbon(ring_line(0.035), [(0.0, "chrome1"), (0.6, "mid")], (1, 0, 0), 0, nu=48)])
    for fam, bands in (("PillarE", ENERGY),):
        add(fam, [ribbon(lambda u: (Vector((0, 0, u)), Vector((1, 0, 0)), 1.0), bands, (1, 0, 0), 0, nu=1)])
    for fam, bands in (("SlashE", ENERGY), ("SlashA", ACCENT)):
        add(fam, [ribbon(lambda u: (Vector((u - 0.5, 0, 0)), Vector((0, 1, 0)), 1.0), bands, (1, 0, 0), 0, nu=1)])
    for name in sorted({o.data.name for o in bpy.context.scene.objects if o.type == "MESH" and GENERIC.match(o.data.name)}):
        add(name, [from_scene(name)])
    for name in SKIES:
        add(name, [sky(name)])
    add("CardStar", [from_scene(f"SR_AFX_Star4_{k}", "c_white") for k in (0, 2, 3)])
    add("CardTri", [from_scene("SR_AFX_Tri", "c_white")])
    add("CardRhombus", [ribbon(rhombus, [(0.0, "c_core"), (0.22, "c_mid"), (0.6, "c_edge"), (0.84, "c_ink")], (1, 0, 0), 0, nu=48)])
    add("CardLines", [from_scene(f"SR_FX_PointLines{k}", "c_ink") for k in range(3)])
    return out, first


LINE = [(0.17, 0, 0), (0.33, 0, 0), (0.5, 0, 0), (0.67, 0, 0), (0.83, 0, 0), (1, 0, 0), (1, 0, 1), (1, 0.25, 1), (1, 0.5, 1), (1, 0.75, 1)]
SCORCH = [(0.0, 0.0), (0.3, 0.5), (0.5, 0.64), (0.66, 0.77)]  # v7's dissolve, what looks like it in this noise
RING = [(k / 8, 0) for k in range(1, 9)] + [(1, 1)]
PUFF = [0.0, 0.35, 0.5, 0.62, 0.75]
WAVE = [(0.4, 0, 0), (1, 0, 0), (1, 0.2, 0.2), (1, 0.45, 0.45), (1, 0.7, 0.7)]
GENERIC = re.compile(r"SR_(SKY_\w+|TrailMesh|StreakMesh|RayMesh|BoltMesh|CrackMesh\d|WaveMesh|CylMesh|RibbonMesh\d|FX_Star|AFX_Spiky\d|AFX_Star4_1\.001|AFX_Star4_0)$")


def from_shard(k):
    me = bpy.data.meshes[f"SR_AFX_Shard{k}"]
    s = Shape()
    for p in me.polygons:
        s.poly([me.vertices[v].co for v in p.vertices], "ink")
    return s


def nearest(stages, *want):
    weights = (1.0, 1.0, 1.4)
    return min(range(len(stages)), key=lambda k: sum(w * (a - b) ** 2 for w, a, b in zip(weights, stages[k], want)))


# Records ----------------------------------------------------------------------------------------------------
def prop(o, name, default=0.0):
    return float(o.get("afx_" + name, default))


def family(o):
    """(family name, stage(o), fixed local turn) of a scene object, or None when it is not an effect."""
    mn = o.data.name
    mat = next((s.material.name for s in o.material_slots if s.material), "")
    m = re.match(r"SR_AFX_Crescent_(\d+)_(\d+)", mn)
    ribbon_stage = lambda q: nearest(STAGES, prop(q, "reveal", 1), prop(q, "erase"), prop(q, "dissolve"))
    if m:
        span, width = int(m[1]), int(m[2])
        if mat == "SR_AFX_Energy":
            s = min((130, 185), key=lambda v: abs(v - span))
            fam = f"E{s}_{min((16, 22, 36), key=lambda v: abs(v - width))}"
        else:
            s, fam = {"SR_AFX_Ink": (165, "I165_30"), "SR_AFX_Accent": (165, "A165_30"), "SR_AFX_Wisp": (125, "W125_24")}[mat]
        return fam, ribbon_stage, Matrix.Rotation(math.radians((span - s) / 2), 3, "Z")
    if mn.startswith("SR_AFX_Arc"):
        return ("ArcI" if mat == "SR_AFX_Ink" else "ArcE"), ribbon_stage, None
    if mn.startswith("SR_AFX_Line"):
        def st(q):
            if prop(q, "burn") > 0.5:
                return len(LINE) + min(range(len(SCORCH)), key=lambda k: abs(SCORCH[k][0] - prop(q, "dissolve")))
            if prop(q, "erase") > 0.05:
                return min(range(7, 10), key=lambda k: abs(LINE[k][1] - prop(q, "erase")))
            return 6 if prop(q, "glow", 1) > 1.8 and prop(q, "reveal", 1) > 0.95 else min(range(6), key=lambda k: abs(LINE[k][0] - prop(q, "reveal", 1)))
        return "Line", st, None  # (Scorch's stages follow Line's)
    if mn.startswith("SR_AFX_Ring"):
        return "Ring", lambda q: 8 if prop(q, "glow", 1) > 2 else max(0, min(7, round(prop(q, "reveal", 1) * 8) - 1)), None
    m = re.match(r"SR_AFX_(Shard|Puff)(\d)", mn)
    if m:
        k = int(m[2]) % 3
        return f"{m[1]}{k}", (lambda q: 0) if m[1] == "Shard" else (lambda q: min(range(len(PUFF)), key=lambda j: abs(PUFF[j] - prop(q, "dissolve")))), None
    flat = {"SR_AFX_FlatInk": "DotInk", "SR_AFX_FlatGatherGold": "DotGold", "SR_AFX_FlatGatherHalo": "DotGold", "SR_AFX_FlatGatherHot": "DotWhite"}
    if mn in ("SR_AFX_Dot", "SR_AFX_Disc") and mat in flat:
        return flat[mat], lambda q: 0, None
    if mn == "SR_AFX_Star":
        return "Star", lambda q: 0, None
    if mn == "SR_AFX_Wave80":
        return "Wave", lambda q: nearest(WAVE, prop(q, "reveal", 1), prop(q, "erase"), prop(q, "dissolve")), None
    if mn == "SR_AFX_Dome":
        return "Dome", lambda q: 0, None
    if mn == "SR_AFX_Pillar":
        return "PillarE", lambda q: 0, None
    if mn == "SR_AFX_Quad" and mat in ("SR_AFX_Energy", "SR_AFX_Accent"):
        return "SlashE" if mat == "SR_AFX_Energy" else "SlashA", lambda q: 0, None
    if GENERIC.match(mn):
        return mn, lambda q: 0, None
    return None


ALPHA = {"Wisp": 0.5, "Puff": 0.62, "Wave": 0.6, "Dome": 0.75}


def on_camera(o):
    while o:
        if o.type == "CAMERA":
            return True
        o = o.parent
    return False


def line_frame(o):
    """A ground track's mesh is in world space: its start, its direction and length, its width."""
    vs = [o.data.vertices[i].co for i in range(len(o.data.vertices))]
    n = len(vs) // 2
    a, b = (vs[0] + vs[n]) / 2, (vs[n - 1] + vs[2 * n - 1]) / 2
    if (a - b).length < 1e-3:  # (verts interleaved)
        a, b = (vs[0] + vs[1]) / 2, (vs[-2] + vs[-1]) / 2
    d = b - a
    width = max((vs[i] - vs[i + n]).length for i in range(n))
    return a, Quaternion((0, 0, 1), math.atan2(d.y, d.x)), d.length, width


def record(o, fam, stage, turn, cam):
    """One frame of an effect: [frame, stage, alpha, place, turn, size], or None when it does not show."""
    if o.hide_render:
        return None
    mw = o.matrix_world
    loc, q, s = mw.decompose()
    a = prop(o, "alpha", 1.0) * next((v for k, v in ALPHA.items() if fam.startswith({"Wisp": "W1"}.get(k, k))), 1.0)
    if fam in ("Line", "Ring", "PillarE") or fam[0] in "EIA" or fam.startswith(("Arc", "W1")):
        if prop(o, "reveal", 1) - prop(o, "erase") < 0.04 or prop(o, "dissolve") > 0.93:
            return None
    if fam == "Line":
        a0, q, length, width = line_frame(o)
        loc, s = a0, Vector((length, width, 1.0))
    elif fam == "PillarE":  # revealed and erased upwards: the same box, shorter
        r, e = min(1.0, prop(o, "reveal", 1)), prop(o, "erase")
        loc = loc + Vector((0, 0, s.z * e))
        s = Vector((s.x, 1.0, s.z * (r - e)))
    elif fam == "Dome":
        s = Vector((s.x, s.z, 1.0))  # seen as a ring that faces the lens
    if turn is not None:
        q = (q.to_matrix() @ turn).to_quaternion()
    if max(abs(s.x), abs(s.y)) < 2e-3 or a < 0.03:
        return None
    r = (C @ q.to_matrix() @ CI).to_quaternion()
    return [stage(o), a, C @ loc, r, Vector((max(abs(s.x), 1e-3), max(abs(s.z), 1e-3), max(abs(s.y), 1e-3)))]


def blend(a, b, t):
    return a[2].lerp(b[2], t), a[3].slerp(b[3], t), a[4].lerp(b[4], t), a[1] + (b[1] - a[1]) * t


def thin(rows, eye):
    """Douglas-Peucker over [(frame, record)], looser the further from the lens; a new stage keeps its frame."""
    n = len(rows)
    keep = {0, n - 1}
    for k in range(1, n):
        if rows[k][1][0] != rows[k - 1][1][0]:
            keep |= {k}
    marks = sorted(keep)
    stack = list(zip(marks, marks[1:]))
    while stack:
        i, j = stack.pop()
        if j - i < 2:
            continue
        worst, at = 1.0, -1
        for k in range(i + 1, j):
            f, r = rows[k]
            p, q, s, a = blend(rows[i][1], rows[j][1], (f - rows[i][0]) / (rows[j][0] - rows[i][0]))
            tol = 0.02 + 0.003 * (r[2] - eye[f]).length
            size = max(r[4])
            turn = 2 * math.degrees(math.acos(min(1.0, abs(q.dot(r[3])))))
            e = max((p - r[2]).length / tol, turn * size * 0.017 / max(tol, 0.03 * size), max(abs(x - y) for x, y in zip(s, r[4])) / max(tol, 0.03 * size),
                    abs(a - r[1]) / 0.12)
            if e > worst:
                worst, at = e, k
        if at >= 0:
            keep.add(at)
            stack += [(i, at), (at, j)]
    return [rows[k] for k in sorted(keep)]


# Binary -----------------------------------------------------------------------------------------------------
def i16(x):
    return max(-32767, min(32767, int(round(x))))


def shape_row(name, s):
    """Its box in Roblox axes: the film places the mesh by it, as the importer recentres every mesh on its own box (and
    drops vertices no triangle uses, so they do not count)."""
    vs = [C @ Vector(s.verts[i]) for i in sorted({i for t in s.tris for i in t[:3]})]
    lo = Vector([min(v[k] for v in vs) for k in range(3)])
    hi = Vector([max(v[k] for v in vs) for k in range(3)])
    mid, size = (lo + hi) / 2, hi - lo
    t = lambda v: ", ".join(f"{x:.4f}".rstrip("0").rstrip(".") or "0" for x in v)
    return f'\t{{ name = "{name}", centre = Vector3.new({t(mid)}), size = Vector3.new({t(size)}) }},\n'


def export_fbx(table):
    """Every shape as a mesh named after it, like export_game.py's pieces, with its colours on the face corners."""
    made = []
    for name, s in table:
        me = bpy.data.meshes.new(name)
        me.from_pydata(s.verts, [], [t[:3] for t in s.tris])
        col = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        for p, t in zip(me.polygons, s.tris):
            for li, c in zip(p.loop_indices, t[3:]):
                col.data[li].color_srgb = (*PAL[NAMES[c]], 1.0)
        ob = bpy.data.objects.new(name, me)
        assert ob.name == name, f"{name} is taken in this scene"
        bpy.context.scene.collection.objects.link(ob)
        made.append(ob)
    vl = bpy.context.view_layer
    was = [o for o in vl.objects if o.select_get()], vl.objects.active
    for o in was[0]:
        o.select_set(False)
    for o in made:
        o.select_set(True)
    vl.objects.active = made[0]
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(HERE, "upload", "HeavensArmoryFx.fbx"), use_selection=True, object_types={"MESH"},
        use_mesh_modifiers=False, mesh_smooth_type="OFF", use_triangles=True, add_leaf_bones=False, bake_anim=False,
        axis_forward="-Z", axis_up="Y", global_scale=0.01, colors_type="SRGB")
    for o in made:
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    for o in was[0]:
        o.select_set(True)
    vl.objects.active = was[1]


# the player's aura is the game's own (src/client/HeavensArmoryFilm/Aura.luau): anime_fx's aura() and gather() stay out
OWN_AURA = re.compile(r"AFX_(Aura|Gather|Wisp)")


def main():
    sc = bpy.context.scene
    cam = sc.camera
    table, first = shapes()
    empty = [n for n, s in table if not s.tris]
    assert not empty, f"nothing left of {empty}"
    export_fbx(table)
    effects, cards = [], []
    for o in sc.objects:
        if o.type != "MESH" or OWN_AURA.match(o.name):
            continue
        if on_camera(o):
            cards.append(o)
            continue
        fam = family(o)
        if fam:
            bill = any(c.type == "TRACK_TO" for c in o.constraints) or fam[0] == "Dome"
            effects.append((o, *fam, bill))
    rows = {o.name: [] for o, *_ in effects}
    eye, shown = {}, {}
    was = sc.frame_current
    for f in range(sc.frame_start, sc.frame_end + 1):
        sc.frame_set(f)
        eye[f] = C @ cam.matrix_world.translation
        for o, fam, stage, turn, bill in effects:
            r = record(o, fam, stage, turn, cam)
            if r:
                rows[o.name].append((f, r))
        inv = cam.matrix_world.inverted()
        h = math.tan(math.atan(cam.data.sensor_height / 2 / cam.data.lens))
        flat = []
        for o in cards:
            if o.hide_render or prop(o, "alpha", 1.0) < 0.03:
                continue
            m = inv @ o.matrix_world
            loc, q, s = m.decompose()
            if max(abs(s.x), abs(s.y)) < 1e-6 or loc.z > -1e-6:
                continue
            x_axis = q @ Vector((1, 0, 0))
            mat = next((sl.material.name for sl in o.material_slots if sl.material), "")
            flat.append((-loc.z, o.data.name, mat, loc.x / -loc.z / h, loc.y / -loc.z / h, math.degrees(math.atan2(x_axis.y, x_axis.x)),
                         abs(s.x) / -loc.z / h, abs(s.y) / -loc.z / h, prop(o, "alpha", 1.0)))
        if flat:
            shown[f] = sorted(flat, key=lambda t: -t[0])  # far to near
    sc.frame_set(was)

    blob, count, samples = [], 0, 0
    for o, fam, stage, turn, bill in effects:
        rs = rows[o.name]
        runs, run = [], []
        for f, r in rs:  # each stretch it shows is its own record
            if run and f != run[-1][0] + 1:
                runs.append(run)
                run = []
            run.append((f, r))
        if run:
            runs.append(run)
        for run in runs:
            f0, f1 = run[0][0], run[-1][0]
            still = lambda a, b: (a[2] - b[2]).length < 1e-4 and abs(a[3].dot(b[3])) > 0.999999 and (a[4] - b[4]).length < 1e-4
            twos = len(run) > 3 and all(still(run[k][1], run[k + 1][1]) for k in range(0, len(run) - 1, 2)) and not all(still(run[0][1], r) for _, r in run)
            for (_, a), (_, b) in zip(run, run[1:]):  # turns the short way round
                if a[3].dot(b[3]) < 0:
                    b[3].negate()
            kept = thin(run[::2] if twos else run, eye)
            b = struct.pack("<HHHBH", first[fam], f0, f1, (1 if bill else 0) | (2 if twos else 0) | (4 if o.data.name.startswith("SR_SKY_") else 0), len(kept))
            for f, (st, a, p, q, s) in kept:
                b += struct.pack("<HBB3h4h3H", f, st, int(round(min(1.0, a) * 255)), *(i16(v * 40) for v in p),
                                 *(i16(v * 32767) for v in (q.x, q.y, q.z, q.w)), *(max(0, min(65535, int(round((math.log(v) + 10) * 3000)))) for v in s))
            blob.append((f0, b))
            count += 1
            samples += len(kept)
    blob.sort(key=lambda t: t[0])

    os.makedirs(OUT, exist_ok=True)
    for old in os.listdir(OUT):
        if re.fullmatch(r"Fx(Shapes|Tracks\d+|Cards)\.luau", old):  # (Fx.luau is code)
            os.remove(os.path.join(OUT, old))
    head = "-- GENERATED by assets/finisher/bake_fx.py (Blender MCP) from assets/finisher/sword_rain.blend: do not edit.\n"
    with open(os.path.join(OUT, "FxShapes.luau"), "w") as fh:
        fh.write(head + "-- The effects' shapes, imported in Studio from assets/finisher/upload/HeavensArmoryFx.fbx: a track's shape number counts\n"
                        "-- them in this order. centre / size = its box (Roblox axes, studs; Roblox recentres an imported mesh on its box).\n"
                        "return {\n")
        for name, s in table:
            fh.write(shape_row(name, s))
        fh.write("}\n")
    parts, size = [[]], 0
    for _, b in blob:
        if size > 210_000 and parts[-1]:
            parts.append([])
            size = 0
        parts[-1].append(b)
        size += len(b)
    for n, part in enumerate(parts, 1):
        with open(os.path.join(OUT, f"FxTracks{n}.luau"), "w") as fh:
            fh.write(head + "-- The effects over the film (base64, little endian). A record: first shape u16 (0-based), from u16, to u16 (film frames), flags\n"
                            "-- u8 (1 faces the lens, 2 moves on twos, 4 sky and land: not in a silhouette), samples u16; a sample: frame u16, stage u8, alpha u8, place 3 x i16 (1/40 stud), turn 4 x i16,\n"
                            "-- size 3 x u16 (ln, (v / 3000) - 10).\n"
                            f"return {{ count = {len(part)}, data = \"{base64.b64encode(b''.join(part)).decode()}\" }}\n")
    kinds, colours = {}, {}
    num = lambda v: f"{v:.4f}".rstrip("0").rstrip(".") or "0"
    with open(os.path.join(OUT, "FxCards.luau"), "w") as fh:
        fh.write(head + "-- The comic cards over the shots: per film frame, far to near, { shape, material, x, y, turn in degrees (anticlockwise), width, height,\n"
                        "-- alpha }, in units of half the frame's height from its middle, y up.\n")
        lines = []
        for f, flat in shown.items():
            es = []
            for _, me, mat, x, y, a, w, hh, al in flat:
                k = kinds.setdefault(re.sub(r"\.\d+$", "", me.replace("SR_AFX_", "").replace("SR_FX_", "")), len(kinds) + 1)
                c = colours.setdefault(mat.replace("SR_AFX_", "").replace("SR_FX_", ""), len(colours) + 1)
                es.append("{" + ",".join([str(k), str(c), *(num(v) for v in (x, y, round(a, 1), w, hh, round(al, 2)))]) + "}")
            lines.append(f"\t[{f}] = {{{','.join(es)}}},\n")
        fh.write("return {\n\tshapes = {" + ", ".join(f'"{k}"' for k in kinds) + "},\n\tcolours = {" + ", ".join(f'"{k}"' for k in colours) + "},\n\tframes = {\n")
        fh.write("".join(lines) + "\t},\n}\n")
    tris = [len(s.tris) for _, s in table]
    print("shapes", len(table), "tris", sum(tris), "max", max(tris), "| effects", len(effects), "records", count, "samples", samples,
          "| card frames", len(shown), "shapes", list(kinds), "colours", list(colours),
          "| bytes", {n: os.path.getsize(os.path.join(OUT, n)) for n in sorted(os.listdir(OUT)) if n.startswith("Fx")})


if __name__ == "__main__":
    main()
