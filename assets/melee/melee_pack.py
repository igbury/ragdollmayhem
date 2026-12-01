# Four comic (cel-shaded) melee weapons for Roblox in one .blend: fire axe, baseball bat, bronze spear, katana.
#   blender -b --factory-startup -P assets/melee/melee_pack.py [-- draft] [axe bat spear katana]
# Writes next to this file: Comic_MeleeWeapons_Pack_Roblox.blend (textures packed), <Name>.fbx per weapon (texture embedded),
# Tex_<Prefix>.png (1024, one atlas per weapon), preview_*.png. draft: renders and prints the counts only.
# Same route as assets/firearms/firearms_pack.py and assets/specials (their helpers are reused), built ten times its size.
# Profiles here are millimetres of the real weapon standing up: h from its bottom end up, f forward (towards the edge, -Y),
# s sideways (X). Each weapon is one object <Name>_Main (origin in the middle of the grip) + <Name>_Outline; +Z is the
# head / tip, the cutting edge faces -Y. In the .blend they stand in a row along X at -0.9, -0.3, 0.3, 0.9 m with their
# bottom ends on Z = 0; each FBX is exported with its grip's middle at the origin.
import math
import os
import sys

HERE_ = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE_, "..", d) for d in ("comic", "raygun", "firearms")]
from kit import *  # noqa: E402,F403
from firearms_pack import T, checker, on, views, zfight  # noqa: E402
from ray_gun import Soft  # noqa: E402

HERE, SMALL = HERE_, 0.1


def grey(h, k=0.7):
    return mix(hexc(h), slate(h), k)


COLORS = [hexc("#C92824"), mix(hexc("#B9C2CC"), slate("#B9C2CC"), 0.4), hexc("#9A5A32"), grey("#22262E"), hexc("#E89D6B"), hexc("#8A4A28"),
          hexc("#5E3620"), hexc("#9C6B43"), mix(hexc("#C9D2DC"), slate("#C9D2DC"), 0.3), hexc("#D8A93A"), hexc("#EEF0EC")]
RED, SILVER, WOOD, GRAPH, PEACH, BATGRIP, SHAFT, BRONZE, STEEL, BRASS, WHITE = range(len(COLORS))
HI, LO = hexc("#EDF3FA"), hexc("#687382")
GOLD = hexc("#F2C77A")
LIGHT = np.array((0.5, -0.7, 0.5)) / np.linalg.norm((0.5, -0.7, 0.5))  # from the front right, low enough to catch standing shafts
ISLAND = {"shaft": 0.3, "rubber": 0.8, "handle": 0.8, "head": 1.4, "tsuka": 1.3}  # texel density per tag (the spear's 1.8 m shaft gives way)


class Up:
    """mm of the standing weapon (h up from its bottom, f forward = -Y, s = X) -> decimetres about the grip's middle."""

    def __init__(self, h0, f0=0.0):
        self.h0, self.f0 = h0, f0

    def p(self, h, f=0.0, s=0.0):
        return V((s / 100, -(f - self.f0) / 100, (h - self.h0) / 100))

    def h(self, z):  # texel z (dm) -> mm up from the bottom
        return z * 100 + self.h0

    def f(self, y):
        return -y * 100 + self.f0


def ring(g, h, fc, hs, hf, n, phase=0.5):
    """An oval across the vertical axis at height h: half widths hs (sideways) and hf (front-back), mm."""
    return [g.p(h, fc + hf * math.sin(a), hs * math.cos(a)) for a in (2 * math.pi * (k + phase) / n for k in range(n))]


def turned(P, g, rows, n, mat, fc=lambda h: 0.0, flat=1.0, **kw):
    """A lathe body as one closed loft: rows of (h, radius) in mm; flat < 1 squeezes it sideways."""
    loft(P, [ring(g, h, fc(h), r * flat, r, n) for h, r in rows], mat, **kw)


# ---------------------------------------------------------------- 1. fire axe, 920 mm, head 290 mm edge to pick
AXE_BOW = lambda h: -8 * math.sin(math.pi * min(h, 880) / 880) + 14 * max(0.0, 1 - h / 40) ** 2  # noqa: E731  handle bow, foot kicks forward
AXE_SILVER = (124, -118)  # f past which the blade edge / the pick's tip is bare steel


def axe():
    g = Up(200, AXE_BOW(200))
    P = Soft("FireAxe_Main")
    # handle: lower half black rubber grip, a small step onto the wood, the wood narrowing at the middle, a collar under the head
    turned(P, g, [(0, 17), (6, 22), (16, 25), (34, 21), (80, 19.3), (250, 18.8), (402, 18.6)], 12, GRAPH, fc=AXE_BOW, flat=0.74, tag=T("rubber"))
    turned(P, g, [(396, 17.2), (520, 16.2), (650, 16.0), (760, 17.4), (876, 18.5)], 12, WOOD, fc=AXE_BOW, flat=0.74, tag=T("handle"))
    turned(P, g, [(790, 20.5), (808, 20.5)], 12, GRAPH, fc=AXE_BOW, flat=0.8, bev=0.012, tag=T("collar"))
    # head: one loft from the pick's point to the blade's edge; rings of (f, bottom, top, half thickness, corner cut, edge bulge)
    rows = [(-142, 835, 841, 1.8, 0.9, 0), (-122, 829, 851, 3.2, 2.5, 0), (-86, 821, 869, 6.5, 5, 0), (-50, 814, 882, 10, 7, 0),
            (-24, 811, 889, 14.5, 7, 0), (24, 806, 893, 14.5, 7, 0), (58, 796, 897, 9.5, 6, 0), (98, 779, 903, 7, 4.5, 2),
            (124, 766, 907, 5.2, 3, 4), (150, 757, 911, 2.0, 1, 9)]
    hd = []
    for f, hb, ht, w, c, bulge in rows:
        hm = (hb + ht) / 2
        fe = lambda k: f - bulge * (1 - k * k)  # noqa: E731  the edge bows out in its middle
        hd.append([g.p(ht, fe(1), 0), g.p(ht - c, fe(0.8), w), g.p(hm, fe(0), w), g.p(hb + c, fe(0.8), w), g.p(hb, fe(1), 0),
                   g.p(hb + c, fe(0.8), -w), g.p(hm, fe(0), -w), g.p(ht - c, fe(0.8), -w)])
    loft(P, hd, RED, bev=0.008, tag=T("head"))
    # the cheek boss round the eye (the step in the reference's silhouette) and the black wedge on top
    loft(P, [[g.p(h, f, s) for f, s in ((-30, -17.5), (30, -17.5), (30, 17.5), (-30, 17.5))] for h in (818, 878)], RED, bev=0.01, tag=T("boss"))
    loft(P, [[g.p(h, f, s) for f, s in ((-9, -5), (9, -5), (9, 5), (-9, 5))] for h in (884, 899)], GRAPH, bev=0.006, tag=T("wedge"))
    return [P], g, 920


# ---------------------------------------------------------------- 2. baseball bat, 880 mm, barrel 72 mm
def bat():
    g = Up(145)
    P = Soft("BaseballBat_Main")
    # knob and taped grip (darker), its top lip is the line between grip and barrel
    turned(P, g, [(0, 16.5), (4, 22), (13, 23.5), (21, 19.5), (30, 17), (150, 17.2), (262, 17.6), (266, 19.3), (272, 19.3)], 16, BATGRIP, tag=T("grip"))
    # barrel swelling to the top, a rounded rim and the cupped end
    turned(P, g, [(268, 17.5), (276, 18.2), (390, 20.5), (520, 26.5), (650, 33), (760, 36), (838, 35.6), (866, 32.5), (877, 28), (880, 24.5),
                  (878, 21), (868, 19.5)], 16, PEACH, tag=T("barrel"))
    return [P], g, 880


# ---------------------------------------------------------------- 3. bronze spear, 2150 mm, head 340 mm
def spear():
    g = Up(820)
    P = Soft("BronzeSpear_Main")
    turned(P, g, [(0, 9), (5, 16), (16, 19), (40, 19)], 12, BRONZE, tag=T("butt"))  # the ferrule, rounded at its foot
    turned(P, g, [(40, 21.5), (50, 21.5)], 12, BRONZE, bev=0.008, tag=T("buttring"))
    turned(P, g, [(36, 18.4), (900, 18), (1800, 17.2)], 12, SHAFT, tag=T("shaft"))
    # socket flaring slightly, two raised rings
    turned(P, g, [(1785, 18.6), (1835, 20.5), (1846, 11)], 12, BRONZE, tag=T("socket"))
    for h in (1795, 1817):
        turned(P, g, [(h, 23.5), (h + 10, 23.5)], 12, BRONZE, bev=0.008, tag=T("ring"))
    # head: rhombic section (edges at -Y / +Y, the midrib on the flat sides), a slanted diamond base, a long leaf to the point
    rows = [(1830, 15, 11), (1846, 40, 12.5), (1876, 55, 12), (1905, 53.5, 11), (1960, 43, 9), (2020, 30, 6.5), (2080, 16, 4), (2125, 6.5, 2),
            (2150, 0.6, 0.6)]
    loft(P, [[g.p(h, w, 1.2), g.p(h, 0, t), g.p(h, -w, 1.2), g.p(h, -w, -1.2), g.p(h, 0, -t), g.p(h, w, -1.2)] for h, w, t in rows], BRONZE,
         bev=0.004, tag=T("head"))
    return [P], g, 2150


# ---------------------------------------------------------------- 4. katana, 1080 mm: tsuka 300, blade 740
KAT = dict(base=340, top=1080, yokote=0.88, sori=25.0)


def blade_at(u):
    """Spine f, width and thickness (mm) at share u of the blade (0 at the habaki, 1 at the point)."""
    spine = -16 - KAT["sori"] * u * u
    y = KAT["yokote"]
    if u <= y:
        return spine, 32 - 8 * u, 7.5 - 1.5 * u
    t = (u - y) / (1 - y)
    k = math.sqrt(max(1 - t ** 1.7, 0.0))  # the kissaki's round edge rising to the spine
    return spine, (32 - 8 * y) * max(k, 0.035), (7.5 - 1.5 * y) * (0.25 + 0.75 * k)


def blade_ring(g, h, spine, B, T_, grow=0.0):
    e = 0.7 + grow / 2
    pts = [(T_ * 0.35 + grow, 0 - grow), (T_ * 0.5 + grow, 0.3 * B), (e, B + grow)]
    pts = pts + [(-s, f) for s, f in reversed(pts)]
    return [g.p(h, spine + f, s) for s, f in pts]


def katana():
    g = Up(153)
    P = Soft("Katana_Main")
    # tsuka: flattened oval wavy at each crossing of the wrap, kashira at the foot, fuchi at the top
    rows = [(22 + 13 * k, (13 if k % 2 == 0 else 12) , (18 if k % 2 == 0 else 17)) for k in range(21)]
    loft(P, [ring(g, h, 0, hs, hf, 10) for h, hs, hf in rows], GRAPH, tag=T("tsuka"))
    loft(P, [ring(g, h, 0, hs, hf, 10) for h, hs, hf in ((0, 9, 13), (5, 13, 18.5), (26, 13.5, 19))], GRAPH, bev=0.006, tag=T("kashira"))
    loft(P, [ring(g, h, 0, hs, hf, 10) for h, hs, hf in ((280, 13.5, 19), (300, 13.5, 19.5))], GRAPH, bev=0.006, tag=T("fuchi"))
    # tsuba: an oval disc; habaki: a tapered collar round the blade's root
    loft(P, [ring(g, h, 0, 39, 42.5, 16) for h in (300, 308)], GRAPH, bev=0.012, tag=T("tsuba"))
    sp, B, T_ = blade_at(0)
    loft(P, [blade_ring(g, 308, sp, B, T_, 3.2), blade_ring(g, 340, sp, B, T_, 2.2)], BRASS, bev=0.006, tag=T("habaki"))
    # blade: rings square to the axis (the curve is gentle), ten along the body, five in the kissaki
    us = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, KAT["yokote"], 0.915, 0.945, 0.97, 0.988, 1.0]
    L = KAT["top"] - KAT["base"]
    loft(P, [blade_ring(g, KAT["base"] - 4 if u == 0 else KAT["base"] + L * u, *blade_at(u)) for u in us], STEEL, tag=T("blade"))
    return [P], g, 1080


# ---------------------------------------------------------------- painting
def wood_v(c, m, seed, k=8.0):
    """Grain along a standing handle: wavy bands across its width, a dark line in each."""
    ix = np.flatnonzero(m)
    p, n = c.P[ix], c.N[ix]
    across = np.where(np.abs(n[:, 0]) > np.abs(n[:, 1]), p[:, 1], p[:, 0])
    f = np.mod(across * k + p[:, 2] * 0.35 + noise3(p * np.array([1.6, 1.6, 0.25]), seed) * 2.4, 1.0)
    c.rgb[ix[f < 0.2]] *= 0.84
    c.rgb[ix[f < 0.04]] *= 0.62
    up = ix[(f > 0.5) & (f < 0.55)]
    c.rgb[up] = np.clip(c.rgb[up] * 1.14, 0, 1)


def lit(c):
    return c.N @ LIGHT


def steel(c, m, base):
    """Flat cel bands of polished metal: a bright band facing the light, a dark one turned away."""
    v = lit(c)
    c.put(m, base)
    c.put(m & (v > 0.55), HI, 0.7)
    c.put(m & (v > 0.35) & (v < 0.42), HI, 0.45)
    c.put(m & (v < -0.15), LO, 0.75)


def paint_axe(c, g):
    x, y, z = c.P.T
    f, h = g.f(y), g.h(z)
    wood_v(c, on(c, "handle"), 5)
    # red paint chips (stylised), the bare steel bands: the blade's ground edge and the pick's point, with an ink seam
    red = on(c, "head", "boss")
    nz = noise3(c.P * 9, 4)
    c.put(red & (nz > 0.4), COLORS[SILVER])
    c.put(red & (nz > 0.34) & (nz <= 0.4), INK, 0.9)
    c.put(red & (lit(c) > 0.7), 1.25, 0.6)
    edge = on(c, "head") & ((f > AXE_SILVER[0]) | (f < AXE_SILVER[1]))
    steel(c, edge, COLORS[SILVER])
    c.put(edge & (np.abs(c.N[:, 0]) > 0.5) & (np.mod(h * 0.08 + f * 0.05, 1.0) < 0.08), HI, 0.9)
    c.put(on(c, "head") & ((np.abs(f - AXE_SILVER[0]) < 2.2) | (np.abs(f - AXE_SILVER[1]) < 1.8)), INK)
    # rubber: knurled diamonds
    rb = on(c, "rubber")
    ang = np.arctan2(x, y - (-(AXE_BOW(200) - g.f0) / 100))
    checker(c, rb & (h > 30), ang * 0.17, z, 0.05, 0.22)
    c.put(on(c, "collar", "wedge") & (lit(c) > 0.5), 1.6, 0.6)


def late_axe(c, g):
    pass


def paint_bat(c, g):
    x, y, z = c.P.T
    h = g.h(z)
    bar = on(c, "barrel")
    # long comic grain strokes and a swirl knot on each flat of the barrel
    ix = np.flatnonzero(bar)
    ang = np.arctan2(x[ix], y[ix])
    s = np.mod(ang * 3.2 / math.pi + noise3(c.P[ix] * np.array([2.0, 2.0, 0.22]), 7) * 1.1, 1.0)
    c.rgb[ix[(s < 0.045) & (h[ix] > 330) & (h[ix] < 860)]] *= 0.7
    for sx in (1, -1):
        r = np.hypot(y / 0.17, (h - 640) / 95 * 1.0)
        m = bar & (x * sx > 0.15) & (r < 1.0)
        c.put(m & (np.mod(r * 3.2, 1) < 0.16), 0.62)
    # the long white gleam down the barrel and its little twin
    v = lit(c)
    c.put(bar & (v > 0.8) & (h > 300) & (h < 870), COLORS[WHITE], 0.85)
    c.put(bar & (v > 0.6) & (v < 0.65) & (h > 420) & (h < 850), COLORS[WHITE], 0.5)
    # grip: tape spirals, a soft gleam
    gr = on(c, "grip") & (h > 30) & (h < 262)
    c.put(gr & (np.mod(h / 22 + np.arctan2(x, y) / (2 * math.pi), 1) < 0.1), 0.72)
    c.put(on(c, "grip") & (v > 0.7), 1.3, 0.6)


def late_bat(c, g):
    x, y, z = c.P.T
    c.put(on(c, "barrel") & (g.h(z) > 866) & (c.N[:, 2] > 0.6) & (np.hypot(x, y) < 0.205), 0.6)  # inside the cup


def paint_spear(c, g):
    x, y, z = c.P.T
    f, h = g.f(y), g.h(z)
    wood_v(c, on(c, "shaft"), 11, k=10)
    met = on(c, "butt", "buttring", "socket", "ring")
    c.put(met & (lit(c) > 0.55), GOLD, 0.65)
    c.put(met & (lit(c) < -0.2), 0.7)
    hd = on(c, "head")
    # gold edges along both cutting edges, ink down the midrib, one stylised scratch on each flat
    ix = np.flatnonzero(hd)
    rows = [(1830, 15), (1846, 40), (1876, 55), (1905, 53.5), (1960, 43), (2020, 30), (2080, 16), (2125, 6.5), (2150, 0.6)]
    w = np.interp(h[ix], [r[0] for r in rows], [r[1] for r in rows])
    rel = np.abs(f[ix]) / np.maximum(w, 1e-3)
    c.rgb[ix[rel > 0.72]] = mix(c.rgb[ix[rel > 0.72]], GOLD, 0.8)
    c.rgb[ix[(rel > 0.66) & (rel < 0.72)]] *= 0.75
    c.rgb[ix[(np.abs(f[ix]) < 3.0) & (h[ix] > 1850)]] = INK
    c.put(hd & (lit(c) > 0.6), 1.2, 0.6)
    for sx in (1, -1):
        d = np.abs((h - 1935) * 0.45 + (f * sx - 22))
        c.put(hd & (x * sx > 0) & (d < 1.3) & (h > 1915) & (h < 1965), GOLD, 0.95)


def late_spear(c, g):
    pass


def paint_katana(c, g):
    x, y, z = c.P.T
    f, h = g.f(y), g.h(z)
    bl = on(c, "blade")
    u = np.clip((h - KAT["base"]) / (KAT["top"] - KAT["base"]), 0, 1)
    spine = -16 - KAT["sori"] * u * u
    width = np.where(u <= KAT["yokote"], 32 - 8 * u, 1.0)
    side = bl & (np.abs(c.N[:, 0]) > 0.35)
    steel(c, bl, COLORS[STEEL])
    edge_d = spine + width - f  # mm from the edge (body only)
    body = side & (u <= KAT["yokote"])
    hamon = 8.5 + 2.6 * np.sin(h * 0.11) + 1.2 * np.sin(h * 0.27 + 1.0)
    c.put(body & (edge_d < hamon), COLORS[WHITE], 0.75)
    c.put(body & (np.abs(edge_d - hamon) < 0.9), LO, 0.9)
    c.put(body & (edge_d < 2.2), COLORS[WHITE])
    kis = side & (u > KAT["yokote"])
    c.put(kis & (np.mod(h * 0.06, 1) < 0.5) & (lit(c) > 0), COLORS[WHITE], 0.4)
    c.put(bl & (c.N[:, 1] > 0.8), LO, 0.6)  # the mune (back) a shade darker
    # habaki brass, tsuba/fuchi/kashira graphite with a cool gleam
    c.put(on(c, "habaki") & (lit(c) > 0.45), GOLD, 0.8)
    c.put(on(c, "habaki") & (np.mod(h * 0.25, 1) < 0.12), 0.75)
    for t in ("tsuba", "fuchi", "kashira"):
        c.put(on(c, t) & (lit(c) > 0.55), 1.9, 0.6)
    # tsuka: graphite ito in crossing diamonds, white samegawa showing through each window, dotted
    ts = on(c, "tsuka")
    flat = ts & (np.abs(c.N[:, 0]) > 0.55)
    zz = np.mod(h - 22, 26) - 13
    across = (y + 0) * 100 / 15.5  # -1..1 across the flat
    dia = np.abs(zz) / 11.5 + np.abs(across)
    win = flat & (dia < 0.8)
    c.put(win, COLORS[WHITE])
    c.put(win & (noise3(c.P * 60, 3) > 0.25), 0.82)
    c.put(flat & (dia > 0.86) & (dia < 0.94), 2.2, 0.7)  # the threads' light edges round each window
    c.put(ts & ~flat & (np.mod((h - 22) / 13, 1) < 0.12), 2.0, 0.6)


def late_katana(c, g):
    x, y, z = c.P.T
    h = g.h(z)
    yk = KAT["base"] + (KAT["top"] - KAT["base"]) * KAT["yokote"]
    c.put(on(c, "blade") & (np.abs(c.N[:, 0]) > 0.35) & (np.abs(h - yk) < 1.4), INK, 0.9)  # the yokote


# ---------------------------------------------------------------- assembly
# key, collection, prefix, FBX name, X in the row, builder, painters, outline (dm), small, triangles without outline
WEAPONS = [
    ("axe", "01_FireAxe", "FireAxe", "FireAxe", -0.9, axe, paint_axe, late_axe, 0.04, False, (600, 1200)),
    ("bat", "02_BaseballBat", "BaseballBat", "BaseballBat", -0.3, bat, paint_bat, late_bat, 0.04, False, (350, 700)),
    ("spear", "03_BronzeSpear", "BronzeSpear", "BronzeSpear", 0.3, spear, paint_spear, late_spear, 0.03, False, (500, 1000)),
    ("katana", "04_Katana", "Katana", "Katana", 0.9, katana, paint_katana, late_katana, 0.028, True, (700, 1400)),
]


def make(spec, olmat):
    key, cname, prefix, fbx, xoff, build, paint, late, olt, small, budget = spec
    sc = bpy.context.scene
    coll, work = bpy.data.collections.new(cname), bpy.data.collections.new("Work_" + prefix)
    sc.collection.children.link(coll)
    sc.collection.children.link(work)
    parts, g, length = build()
    P = parts[0]
    ol = outline(prefix + "_Outline", [P], P.pivot, olt, olmat, coll, floor=-99)
    cull([[P]])
    o = to_object(P, work, [])
    bpy.context.view_layer.update()
    tg = {T(k): v for k, v in ISLAND.items()}
    unwrap([o], lambda o, fs: tg.get(o.data.attributes["Tag"].data[fs[0].index].value, 1.0), margin=0.004, shape="CONVEX")
    c = Paint([o], bake_ao([o], [], "AO_" + prefix, (0.03, 0.25) if small else (0.05, 0.45)), COLORS)
    c.coat(up=1.10, down=0.74)
    paint(c, g)
    if small:
        c.edges(ink=0.009, pale=0.010, rough=3.0, glint=1.45, chamfer=0.7)
    else:
        c.edges(ink=0.014, pale=0.015, rough=2.0, glint=1.45, chamfer=0.7)
    c.shade(far=0.26, dark=0.80, pitch=0, near=0.30)
    late(c, g)
    px = c.image()
    px[-24:, -24:, :3] = INK  # (nothing is unwrapped there) the outline's corner, for a game copy that joins it in
    mat = material("Mat_" + prefix, img=save_image(os.path.join(HERE, f"Tex_{prefix}.png"), px))
    for a in ("Mat", "Tag", "Chamfer", "Solid"):
        if a in o.data.attributes:
            o.data.attributes.remove(o.data.attributes[a])
    o.data.materials.clear()
    o.data.materials.append(mat)
    work.objects.unlink(o)
    coll.objects.link(o)
    drop(work)
    lift = V((xoff, 0, g.h0 / 1000))  # the bottom end on Z = 0
    ob = {}
    for x in (o, ol):
        x.data.transform(Matrix.Scale(SMALL, 4))
        x.location = x.location * SMALL + lift
        ob[x.name] = x
    bpy.context.view_layer.update()
    return dict(spec=spec, coll=coll, ob=ob, main=o, ol=ol, lift=lift, length=length / 1000)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    draft = "draft" in args
    only = [a for a in args if a != "draft"] or [s[0] for s in WEAPONS]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for cl in list(bpy.data.collections):
        bpy.data.collections.remove(cl)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = "METRIC", 1.0
    olmat = material("Mat_Outline", col=hexc("#0D1014"))
    done = [make(s, olmat) for s in WEAPONS if s[0] in only]
    for w in done:
        for o in bpy.data.objects:
            o.hide_render = o.name not in w["ob"]
        lo, hi = bounds([w["main"]])
        L, p = hi.z - lo.z, w["spec"][2]
        top = V(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, hi.z - min(0.22, L * 0.25)))
        vs = [(n, c + (cam - c) * 1.0, c, fl) for n, cam, c, fl in views(w)][:3] + \
             [(f"{p}_top", top + V((0.42, -0.5, 0.28)) * (1.6 if L > 1.5 else 1.0), top, 50),
              (f"{p}_grip", V((top.x, 0, w["lift"].z)) + V((0.45, -0.4, 0.1)), V((top.x, 0, w["lift"].z)), 50)]
        preview(HERE, vs, res=(1200, 1200))
    for o in bpy.data.objects:
        o.hide_render = False
    if len(done) == len(WEAPONS):
        preview(HERE, [("row", V((0.7, -4.6, 1.5)), V((0, 0, 0.9)), 35)], res=(1800, 1200))
    for w in done:
        print("TRIS", w["spec"][2], tris(w["main"]), tris(w["main"]) + tris(w["ol"]))
    if draft:
        for w in done:
            print("ZFIGHT", w["spec"][2], zfight([w["main"]]))
        return
    for w in done:
        key, cname, prefix, fbx, xoff, *_, budget = w["spec"]
        ob, lift = w["ob"], w["lift"]
        lo, hi = check(ob, [w["ol"].name], budget, 99999, {n: o.location.copy() for n, o in ob.items()}, zfight=False)
        assert zfight([w["main"]]) == 0, (prefix, "z-fights")
        assert abs(lo.z) < 1e-4, (prefix, "the bottom end stands on Z = 0", lo.z)
        assert abs((hi.z - lo.z) / w["length"] - 1) < 0.03, (prefix, "length", hi.z - lo.z)
        for o in ob.values():
            o.location -= lift
        bpy.context.view_layer.update()
        path = os.path.join(HERE, fbx + ".fbx")
        export(path, list(ob.values()))
        check_fbx(path, ob, 1, {n: o.location.copy() for n, o in ob.items()})
        for o in ob.values():
            o.location += lift
        bpy.context.view_layer.update()
        for loop in w["ol"].data.uv_layers[0].data:
            loop.uv = (0.993, 0.993)
        w["ol"].parent = w["main"]
        w["ol"].matrix_parent_inverse = w["main"].matrix_world.inverted()
    if len(done) == len(WEAPONS):
        bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
        for im in bpy.data.images:
            if im.filepath:
                im.name = bpy.path.display_name_from_filepath(im.filepath)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "Comic_MeleeWeapons_Pack_Roblox.blend"), compress=True)
    print("DONE")


if __name__ == "__main__":
    main()
