# Five comic (cel-shaded) firearms for Roblox in one .blend, no logos or lettering: builds, paints, checks, renders, exports.
#   blender -b --factory-startup -P assets/firearms/firearms_pack.py [-- draft] [pistol ak revolver shotgun sniper]
# Writes next to this file: Comic_Weapons_Pack_Roblox.blend (textures packed), <Name>.fbx per weapon (texture embedded),
# Tex_<Prefix>.png (1024, one atlas per weapon), preview_*.png. draft: renders and prints the counts only.
# Shapes are traced from the reference photos (levelled, with a millimetre grid): every profile below is written in that
# grid's millimetres, x from the muzzle back, y downwards (class Grid turns them into the model's decimetres).
# Built ten times its size (decimetres: the builder's tolerances are a vehicle's) and scaled at the end.
# Each weapon: +Z up, fires along -Y, its main object's origin in the middle of the grip, moving parts are their own
# objects with the origin on their axis of travel or turn. The five stand in a row along X, 0.8 m apart, at Z = 0.
import math
import os
import sys

HERE_ = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE_, "..", "comic"), os.path.join(HERE_, "..", "raygun")]
from kit import *  # noqa: E402,F403
from mathutils.bvhtree import BVHTree  # noqa: E402
from ray_gun import Soft, oval  # noqa: E402

HERE, SMALL = HERE_, 0.1


def grey(h, k=0.7):
    """The game's grading turns blue greys navy: mostly the warm twin (see slate)."""
    return mix(hexc(h), slate(h), k)


COLORS = [grey("#22262E"), grey("#333A45"), mix(hexc("#AEB8C4"), slate("#AEB8C4"), 0.4), hexc("#A8572B"), hexc("#7A3F22"),
          hexc("#6A3A26"), hexc("#4E5B3C"), grey("#2A2E35"), hexc("#C9A04A"), hexc("#FF5A1F")]
POLY, STEEL, STAIN, WOOD_AK, WOOD_REV, WOOD_SG, OLIVE, RUBBER, BRASS, ORANGE = range(len(COLORS))
HI, LO = hexc("#EDF3FA"), hexc("#687382")  # the stainless steel's gleam and its dark reflection
DOT = hexc("#EEF2F4")  # sight dots, lens streaks (accents only: never a base colour)
NAVY, BLUE = hexc("#13233F"), hexc("#2E5E9A")
TAGS = {}


def T(name):
    return TAGS.setdefault(name, len(TAGS) + 1)


class Grid:
    """The traced photo's millimetres (x from the muzzle back, y down) -> decimetres about the grip's middle (x0, y0)."""

    def __init__(self, x0, y0):
        self.x0, self.y0 = x0, y0

    def y(self, x):
        return (x - self.x0) / 100

    def z(self, yi):
        return (self.y0 - yi) / 100

    def p(self, x, yi, xm=0.0):
        return V((xm / 100, self.y(x), self.z(yi)))


# ---------------------------------------------------------------- pieces (sizes in mm, like the grid)
def side(P, g, pts, hw, mat, xc=0.0, **kw):
    """A side profile, as thick as 2 hw, centred on x = xc."""
    prism(P, [(g.y(x), g.z(y)) for x, y in pts], "x", (xc - hw) / 100, (xc + hw) / 100, mat, **kw)


def along(P, g, prof, x0, x1, mat, **kw):
    """A cross-section (x mm, y down) pushed along the gun from x0 to x1."""
    prism(P, [(x / 100, g.z(y)) for x, y in prof], "y", g.y(x0), g.y(x1), mat, **kw)


def rod(P, g, x0, x1, yc, r, n, mat, xc=0.0, r1=None, **kw):
    cyl(P, g.p(x0, yc, xc), g.p(x1, yc, xc), r / 100, n, mat, r1=None if r1 is None else r1 / 100, **kw)


def octa(hw, top, bot, ct, cb, k=1):
    """A cross-section with cut corners (k > 1: rounded, k segments each); top < bot (image y)."""
    def arc(cx, cy, r, a0, a1):
        return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / k)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / k))) for i in range(k + 1)]
    br = arc(hw - cb, bot - cb, cb, 90, 0)
    return br[-1:] + arc(hw - ct, top + ct, ct, 0, -90) + arc(ct - hw, top + ct, ct, -90, -180) + arc(cb - hw, bot - cb, cb, 180, 90) + br[:-1]


def stations(P, g, rows, mat, xc=0.0, k=1, **kw):
    """Lofted along the gun: rows of (x, top, bottom, half width, top corner cut, bottom corner cut)."""
    loft(P, [[g.p(x, yy, xc + xx) for xx, yy in octa(hw, top, bot, ct, cb, k)] for x, top, bot, hw, ct, cb in rows], mat, **kw)


def frames(pts, aux):
    """Along a polyline: (point, a, n) with a = aux kept square to the path, n = a x direction."""
    out = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = (aux - d * aux.dot(d)).normalized()
        out.append((p, a, a.cross(d)))
    return out


def sweep(P, pts, aux, sec, mat, **kw):
    """A section swept along 3D points; sec: [(along a, along n)] in dm, or a function of the row."""
    loft(P, [[p + a * u + n * v for u, v in (sec(i) if callable(sec) else sec)] for i, (p, a, n) in enumerate(frames(pts, aux))], mat, **kw)


def band(P, g, path, thick, hw, mat, xc=0.0, **kw):
    """A flat strip bent along a side path (trigger guards)."""
    t, h = thick / 200, hw / 100
    sweep(P, [g.p(x, y, xc) for x, y in path], X, [(-h, -t), (h, -t), (h, t), (-h, t)], mat, **kw)


def grip(P, g, top, bot, rows, mat, n=14, **kw):
    """Ovals along the grip's axis: rows of (share of its length, half width, half depth, front scale) in mm."""
    a, b = g.p(*top), g.p(*bot)
    loft(P, [oval(a + (b - a) * t, b - a, xw / 100, dw / 100, n, front=f) for t, xw, dw, f in rows], mat, **kw)


def ball(P, c, r, mat, n=10, **kw):
    loft(P, [circle(c + Y * (r * t), Y, r * math.sqrt(1 - t * t), n) for t in (-0.92, -0.6, 0.0, 0.6, 0.92)], mat, **kw)


def fluted(c, R, k, deep):
    """A revolver cylinder's section: six lands (one on top, over the barrel's chamber) and six flutes between them."""
    pts = []
    for s in range(6):
        for da, f in ((-13, 1.0), (13, 1.0), (22, 0.92), (30, 0.80), (38, 0.92)):
            a = math.radians(90 + 60 * s + da)
            r = R * k * (f if deep else 1.0)
            pts.append(c + V((r * math.cos(a), 0, r * math.sin(a))))
    return pts


# ---------------------------------------------------------------- 1. pistol (G45-like), 190 mm, traced from the side photo
def pistol():
    g = Grid(147, 81)
    top, bot = g.p(135, 40), g.p(159, 122)  # the grip's axis
    fr, sl, br = Soft("G45_Frame"), Soft("G45_Slide", g.p(176, 15)), Soft("G45_Barrel", g.p(126, 15))
    mg, tr = Soft("G45_Mag", top + (bot - top) * 0.15), Soft("G45_Trigger", g.p(95, 44))
    # slide: the top's corners cut, the nose drawn in, the ejection port cut from the right (-X) side across the top
    def sec(port=False, k=0.0):
        s = [(12.5, 25), (12.5, 10), (8.5, 5.2), (-0.5, 5.2), (-1.5, 11.5 if port else 5.2), (-8.5, 11.5 if port else 5.2),
             (-12.5, 11.5 if port else 10), (-12.5, 25)]
        return [(x * (12.5 - k) / 12.5, y + k if y < 15 else y - k) for x, y in s]
    rings = [(1.5, sec(k=1.2)), (3.5, sec()), (93, sec()), (93.8, sec(True)), (126.2, sec(True)), (127, sec()), (176, sec()), (177.3, sec(k=0.8))]
    loft(sl, [[g.p(x, y, xx) for xx, y in s] for x, s in rings], STEEL, bev=0.011, tag=T("slide"))
    side(sl, g, [(9, 5.8), (14.5, 5.8), (14, 0.6), (9.6, 0.6)], 1.7, STEEL, bev=0.004, tag=T("fsight"), outline=False)
    along(sl, g, [(-6, 5.8), (6, 5.8), (6, 0.4), (1.7, 0.4), (1.7, 2.8), (-1.7, 2.8), (-1.7, 0.4), (-6, 0.4)], 165.5, 172.5, STEEL,
          bev=0.004, tag=T("rsight"))
    # barrel: its hood shows in the port, the muzzle in the slide's nose
    side(br, g, [(94.6, 6.6), (125.4, 6.6), (125.4, 21), (94.6, 21)], 7.6, STEEL, xc=-3.6, bev=0.006, tag=T("hood"), outline=False)
    rod(br, g, 0.8, 12, 15, 5, 14, STEEL, tag=T("muzzle"), outline=False)
    # frame: dust cover with the beavertail, the junction behind the trigger guard, the guard, the grip
    side(fr, g, [(3, 25.4), (168, 25.4), (182, 27.5), (187, 30), (186.5, 32.5), (178, 34.5), (166, 38.5), (160, 43), (62, 43), (60, 41.5),
                 (6, 41.5), (3, 39)], 11.5, POLY, bev=0.011, tag=T("frame"))
    side(fr, g, [(100, 42), (126, 42), (119, 62), (108, 60)], 11.5, POLY, bev=0.008, tag=T("frame"))
    band(fr, g, [(62.5, 40), (62, 68.5), (65.5, 71.3), (97, 71.3), (104, 67), (112, 57)], 5, 5.5, POLY, bev=0.008, tag=T("frame"))
    grip(fr, g, (135, 40), (159, 122), [(-0.04, 11, 25.5, 1), (0.1, 13.8, 26, 1), (0.45, 15.5, 25.5, 1), (0.8, 15.5, 24, 1), (0.93, 16, 24, 1),
                                        (1.0, 16, 24, 1)], POLY, tag=T("grip"))
    for s in (1, -1):  # slide stop, both sides
        side(fr, g, [(117, 27), (129, 27.5), (129, 32.5), (117, 32)], 1.1, POLY, xc=s * 12.3, bev=0.004, tag=T("lever"), outline=False)
    side(fr, g, [(108, 47), (118, 47), (117, 57), (108, 57)], 1.0, POLY, xc=12.3, bev=0.004, tag=T("button"), outline=False)
    # magazine: hidden body, the base plate under the grip
    d = bot - top
    loft(mg, [oval(top + d * t, d, 0.105, 0.155, 8) for t in (0.15, 0.99)], POLY, tag=T("mag"), outline=False)
    loft(mg, [oval(top + d * t, d, x, w, 12) for t, x, w in ((0.99, 0.14, 0.21), (1.035, 0.145, 0.215), (1.06, 0.135, 0.205))], POLY, tag=T("magbase"))
    # trigger with its safety blade standing out of the face
    side(tr, g, [(93, 43), (99, 44), (97.5, 50), (94, 57), (90.5, 64), (87, 66.5), (85.5, 65), (88.5, 57), (91.5, 50)], 3.0, POLY, bev=0.004,
         tag=T("trigger"), outline=False)
    side(tr, g, [(90.6, 49), (91.6, 49), (88.8, 56.5), (86.3, 63.5), (85.2, 63), (87.6, 56)], 0.9, POLY, tag=T("trigger"), outline=False)
    return [fr, sl, br, mg, tr], g, ((135, 40), (159, 122))


# ---------------------------------------------------------------- 2. AK, 875 mm, traced from the (levelled) photo
def ak():
    g = Grid(609, 133.5)
    bd, bo = Soft("AK_Body"), Soft("AK_Bolt", g.p(447, 39, -14))
    mg, tr = Soft("AK_Mag", g.p(428, 76)), Soft("AK_Trigger", g.p(549, 81))
    # muzzle nut, front sight block with its open-topped hood, bayonet lug
    rod(bd, g, 0, 13, 56, 7.5, 14, STEEL, bev=0.01, tag=T("muzzle"))
    side(bd, g, [(12, 47), (41, 47), (41, 65), (12, 65)], 9.5, STEEL, bev=0.012, tag=T("fsb"))
    for s in (1, -1):
        side(bd, g, [(15, 47), (17, 11), (27, 11), (33, 47)], 1.8, STEEL, xc=s * 5.8, bev=0.006, tag=T("fsb"))
    side(bd, g, [(15, 47.5), (33, 47.5), (31, 36), (17, 36)], 6.8, STEEL, bev=0.006, tag=T("fsb"))
    side(bd, g, [(21, 36.5), (24, 36.5), (23.4, 19), (21.6, 19)], 1.2, STEEL, tag=T("post"), outline=False)
    side(bd, g, [(16, 65), (38, 65), (36, 72), (18, 72)], 4.5, STEEL, bev=0.006, tag=T("fsb"))
    # barrel, cleaning rod, gas block (the angled neck), gas tube
    rod(bd, g, 10, 350, 56, 8, 14, STEEL, tag=T("barrel"))
    rod(bd, g, 7, 352, 69.5, 2.8, 6, STEEL, tag=T("rod"), outline=False)
    side(bd, g, [(132, 46), (146, 46), (146, 66), (132, 66)], 9, STEEL, bev=0.01, tag=T("gas"))
    a, b = g.p(138, 55), g.p(165, 36)
    d = (b - a).normalized()
    obox(bd, (a + b) / 2, (X, X.cross(d), d), (0.07, 0.07, 0.17), STEEL, bev=0.01, tag=T("gas"))
    side(bd, g, [(158, 25), (178, 25), (178, 47), (158, 47)], 10, STEEL, bev=0.012, tag=T("gas"))
    rod(bd, g, 170, 232, 36, 10.5, 14, STEEL, tag=T("gastube"))
    # wooden handguards: the upper over the gas tube, the lower with its finger swell, a ferrule in front
    stations(bd, g, [(224, 25, 46, 12.5, 7, 1), (229, 23.5, 46, 14, 8, 1), (336, 22, 46, 14, 8, 1), (343, 23.5, 46, 12.5, 7, 1)], WOOD_AK, k=3, tag=T("uhg"))
    stations(bd, g, [(217, 45.5, 71, 17.5, 2, 6), (224, 45.5, 72, 18.5, 2, 6)], STEEL, tag=T("ferrule"))
    stations(bd, g, [(222, 47, 70, 17, 2, 6), (228, 46, 75, 20, 3, 8), (300, 46, 78, 21, 3, 9), (340, 46, 83, 21.5, 3, 10), (362, 46, 87, 21.5, 3, 10),
                     (372, 46, 85, 20, 3, 9), (376, 47, 80, 18, 3, 6)], WOOD_AK, k=3, tag=T("lhg"))
    # receiver, rear sight block and leaf, the rounded dust cover, the tang
    stations(bd, g, [(346, 24, 79, 15, 2, 2), (640, 28, 80, 15, 2, 2)], STEEL, tag=T("recv"))
    side(bd, g, [(345, 9), (352, 7), (401, 9), (403, 26), (345, 26)], 10.5, STEEL, bev=0.01, tag=T("recv"))
    side(bd, g, [(358, 6), (402, 4), (402, 7.5), (358, 9)], 6, STEEL, bev=0.004, tag=T("leaf"), outline=False)
    side(bd, g, [(379, 2), (388, 2), (388, 6.5), (379, 6.5)], 7.5, STEEL, bev=0.004, tag=T("leaf"), outline=False)
    stations(bd, g, [(400, 9, 34, 15.6, 8, 1), (590, 9, 34, 15.6, 8, 1), (624, 22, 34, 15.6, 6, 1)], STEEL, tag=T("cover"))
    rod(bd, g, 621, 629, 26, 3, 8, STEEL, tag=T("recv"), outline=False)
    side(bd, g, [(625, 30), (650, 36), (650, 62), (625, 72)], 13, STEEL, bev=0.008, tag=T("recv"))
    # the long safety lever on the right, its pivot
    side(bd, g, [(468, 52), (482, 48), (574, 50), (582, 51.5), (582, 58), (574, 59.5), (484, 58), (472, 66), (466, 62)], 1.25, STEEL, xc=-16.2,
         bev=0.004, tag=T("selector"), outline=False)
    cyl(bd, g.p(575, 54.5, -15), g.p(575, 54.5, -18.3), 0.04, 8, STEEL, tag=T("selector"), outline=False)
    # trigger guard, magazine catch, pistol grip
    band(bd, g, [(517, 78), (516, 108), (522, 113.5), (560, 113.5), (566, 107), (568, 79)], 3.2, 5, STEEL, bev=0.005, tag=T("tg"))
    side(bd, g, [(492, 79), (503, 79), (510, 95), (511, 112), (506, 118), (503, 116), (505, 104), (499, 92)], 5, STEEL, bev=0.005, tag=T("catch"),
         outline=False)
    grip(bd, g, (596, 89), (622, 178), [(-0.12, 11.5, 21, 1), (0.1, 12.5, 22, 1), (0.4, 13.5, 22, 1), (0.75, 14.5, 21.5, 1), (0.93, 14.5, 21, 1),
                                        (1.0, 12.5, 18, 1)], WOOD_AK, tag=T("grip"))
    # stock: dropping, its back cut (the step at the comb), steel butt plate, sling loop on the left
    stations(bd, g, [(636, 40, 80, 14.5, 3, 3), (650, 42, 84, 16, 4, 4), (725, 49, 112, 17, 5, 5), (733, 44, 115, 17.5, 5, 5), (855, 56, 149, 19.5, 5, 5)],
             WOOD_AK, k=3, tag=T("stock"))
    stations(bd, g, [(854, 55.5, 149.6, 19.9, 5, 5), (874, 57, 150, 19.9, 5, 5)], STEEL, bev=0.01, tag=T("butt"))
    side(bd, g, [(830, 131), (846, 131), (846, 145), (830, 145)], 0.8, STEEL, xc=19.6, tag=T("sling"), outline=False)
    tube(bd, [V((0.21, g.y(838) + 0.05 * math.cos(a), g.z(138) + 0.05 * math.sin(a))) for a in (2 * math.pi * k / 8 for k in range(9))], 0.013, STEEL,
         n=6, tag=T("sling"))
    for px, py in ((356, 60), (370, 68), (384, 60), (614, 50), (628, 60)):  # trunnion rivet heads, both sides
        for s in (1, -1):
            cyl(bd, g.p(px, py, s * 14.6), g.p(px, py, s * 15.7), 0.022, 8, STEEL, tag=T("recv"), outline=False)
    # bolt carrier in the port, the charging handle bent up at its end
    side(bo, g, [(428, 35.5), (500, 35.5), (500, 43), (428, 43)], 1.0, STEEL, xc=-14.6, tag=T("carrier"), outline=False)
    sweep(bo, [g.p(436, 39, -15), g.p(436, 39.5, -23.5), g.p(434, 36, -29.5), g.p(433, 31, -32)], Y,
          [(-0.035, -0.025), (0.035, -0.025), (0.035, 0.025), (-0.035, 0.025)], STEEL, tag=T("handle"))
    # the curved 30-round magazine, its ribs, its base plate
    path = [g.p(461, 74), g.p(456, 125), g.p(443, 165), g.p(418, 203), g.p(377, 233)]
    q = [path[0]] + path + [path[-1]]  # one midpoint on the curve between each pair, so it bends smoothly
    path = [v for i in range(len(path) - 1) for v in (path[i], (9 * (q[i + 1] + q[i + 2]) - q[i] - q[i + 3]) / 16)] + path[-1:]
    hd, hw, ch = list(np.interp(np.arange(9) / 2, range(5), [0.33, 0.325, 0.315, 0.305, 0.29])), 0.125, 0.03
    oc = lambda w, dd, c: [(w, dd - c), (w - c, dd), (c - w, dd), (-w, dd - c), (-w, c - dd), (c - w, -dd), (w - c, -dd), (w, c - dd)]
    sweep(mg, path, X, lambda i: oc(hw, hd[i], ch), STEEL, bev=0.006, tag=T("mag"))
    fr_ = frames(path, X)
    for s in (1, -1):
        for off in (-0.17, -0.04, 0.09):
            pts = [p + n * off + X * s * (hw + 0.004) for p, a, n in fr_[2:7]]
            sweep(mg, pts, X, [(-0.008, -0.022), (0.008, -0.022), (0.008, 0.022), (-0.008, 0.022)], STEEL, tag=T("rib"), outline=False)
    e, dd = path[-1], (path[-1] - path[-2]).normalized()
    sweep(mg, [e - dd * 0.01, e + dd * 0.07], X, oc(0.14, 0.305, 0.03), STEEL, bev=0.008, tag=T("magbase"))
    side(tr, g, [(545, 80), (553, 80), (553, 88), (549, 100), (543, 103), (546, 92)], 3, STEEL, bev=0.004, tag=T("trigger"), outline=False)
    return [bd, bo, mg, tr], g, ((596, 89), (622, 178))


# ---------------------------------------------------------------- 3. revolver, 320 mm, 6.5 in barrel, traced from the side photo
def revolver():
    g = Grid(281.5, 100)
    fr, cy = Soft("Rev_Frame"), Soft("Rev_Cylinder", g.p(199.5, 42))
    hm, tr = Soft("Rev_Hammer", g.p(247, 40)), Soft("Rev_Trigger", g.p(208, 80))
    # barrel with the flat rib, the ramp with its orange insert, the partial underlug ending in a step
    rod(fr, g, 2, 156, 23, 10, 16, STAIN, bev=0.008, tag=T("barrel"))
    side(fr, g, [(28, 11.8), (156, 11.8), (156, 19), (28, 19)], 4.5, STAIN, bev=0.008, tag=T("frame"))
    side(fr, g, [(4, 13.5), (5, 3), (8, 1.5), (18, 1.5), (40, 12), (42, 13.5)], 2.0, STAIN, bev=0.004, tag=T("fsight"), outline=False)
    side(fr, g, [(8.4, 1.0), (17.6, 1.0), (21.5, 3.6), (12.5, 3.6)], 2.6, ORANGE, tag=T("orange"), outline=False)
    side(fr, g, [(89, 31), (95, 47), (156, 47), (156, 31)], 7.5, STAIN, bev=0.008, tag=T("frame"))
    # frame round the cylinder window: front, top strap, below, the recoil shield running into the grip frame
    side(fr, g, [(152, 14), (174, 14), (174, 64), (166, 79), (156, 78), (152, 70)], 10, STAIN, bev=0.01, tag=T("frame"))
    side(fr, g, [(170, 12.5), (228, 12.5), (228, 22), (170, 22)], 8.5, STAIN, bev=0.008, tag=T("frame"))
    side(fr, g, [(170, 62), (246, 62), (246, 78.4), (167, 78.4)], 10, STAIN, bev=0.01, tag=T("frame"))
    side(fr, g, [(226, 12.5), (240, 12.5), (250, 20), (262, 34), (284, 48), (286, 56), (258, 63), (252, 79), (226, 79)], 10.5, STAIN, bev=0.01,
         tag=T("frame"))
    along(fr, g, [(-6.5, 13), (6.5, 13), (6.5, 6.5), (1.6, 6.5), (1.6, 9), (-1.6, 9), (-1.6, 6.5), (-6.5, 6.5)], 228, 241, STEEL, bev=0.004,
          tag=T("rsight"))
    band(fr, g, [(181, 77), (182, 96), (190, 108), (208, 112.5), (226, 108), (234, 96), (236, 78)], 4.5, 5, STAIN, bev=0.006, tag=T("frame"))
    side(fr, g, [(232, 51), (246, 51), (246, 57), (232, 57)], 1.3, STAIN, xc=11.6, bev=0.004, tag=T("latch"), outline=False)
    grip(fr, g, (270, 52), (293, 148), REV_GRIP, WOOD_REV, tag=T("grips"))
    # six-shot cylinder: chamfered ends, six flutes
    rows = [(174, 0.93, False), (176, 1, False), (182, 1, False), (186, 1, True), (213, 1, True), (217, 1, False), (223, 1, False), (225, 0.95, False)]
    loft(cy, [fluted(g.p(x, 42), 0.20, k, f) for x, k, f in rows], STAIN, tag=T("cyl"))
    side(hm, g, [(242, 40), (242, 27), (247, 22), (256, 17.5), (266, 17), (273, 18.5), (274, 23), (266, 24.5), (258, 28), (253, 36), (252, 42)], 3.2, STAIN,
         bev=0.005, tag=T("hammer"))
    side(tr, g, [(203, 78), (214, 78), (215, 88), (211, 98), (203, 105.5), (196, 107.5), (195, 106), (200, 100), (205, 92), (205, 84)], 3.2, STAIN,
         bev=0.005, tag=T("trigger"), outline=False)
    return [fr, cy, hm, tr], g, ((270, 52), (293, 148))


REV_GRIP = [(-0.06, 14, 12.5, 1), (0.1, 15.5, 15, 1), (0.35, 16.5, 18, 1), (0.6, 17, 21.5, 1), (0.85, 17.5, 25, 1), (1.0, 17, 26.5, 1)]


# ---------------------------------------------------------------- 4. pump-action shotgun, 1036 mm, traced from the (levelled) photo
def shotgun():
    g = Grid(735, 105)
    bd, pm, tr = Soft("Shotgun_Body"), Soft("Shotgun_Pump", g.p(262, 79.5)), Soft("Shotgun_Trigger", g.p(644, 97))
    # barrel and its ramp sight, magazine tube, the cap with its stud
    rod(bd, g, 0, 452, 56, 11.5, 16, STEEL, bev=0.01, tag=T("barrel"))
    side(bd, g, [(14, 45.5), (20, 36), (36, 35), (44, 45.5)], 3.5, STEEL, bev=0.006, tag=T("fsight"))
    rod(bd, g, 155, 452, 79.5, 10.5, 14, STEEL, tag=T("tube"))
    rod(bd, g, 138, 157, 79.5, 12.5, 14, STEEL, bev=0.01, tag=T("cap"))
    rod(bd, g, 130, 139, 79.5, 3.5, 8, STEEL, tag=T("cap"), outline=False)
    # receiver, trigger plate, guard, cross-bolt safety
    stations(bd, g, [(451, 22, 93, 15.5, 8, 3), (570, 22, 92, 15.5, 8, 3), (640, 22, 96, 15.5, 8, 3), (662, 31, 100, 15.5, 7, 3)], STEEL, bev=0.012,
             tag=T("recv"))
    side(bd, g, [(573, 90), (662, 90), (662, 103), (580, 100)], 11, STEEL, bev=0.008, tag=T("recv"))
    band(bd, g, [(604, 97), (603, 108), (610, 115.5), (650, 115.5), (658, 109), (660, 98)], 4, 5, STEEL, bev=0.006, tag=T("tg"))
    cyl(bd, g.p(652, 96.5, -12.2), g.p(652, 96.5, 12.2), 0.032, 8, STEEL, tag=T("safety"), outline=False)
    # Picatinny rail on the receiver (base and teeth), the ghost-ring sight at its back
    side(bd, g, [(456, 17.5), (596, 17.5), (596, 22.8), (456, 22.8)], 8, STEEL, bev=0.006, tag=T("rail"))
    for k in range(14):
        x0 = 458 + 10 * k
        side(bd, g, [(x0, 13.5), (x0 + 5.5, 13.5), (x0 + 5.5, 17.8), (x0, 17.8)], 10.5, STEEL, tag=T("rail"), outline=False)
    side(bd, g, [(570, 6), (588, 6), (590, 14), (568, 14)], 6, STEEL, bev=0.006, tag=T("peep"))
    for s in (1, -1):
        side(bd, g, [(573, -0.5), (586, -0.5), (586, 6.5), (573, 6.5)], 1.5, STEEL, xc=s * 5, bev=0.004, tag=T("peep"), outline=False)
    rod(bd, g, 575.5, 583.5, 3.3, 3.4, 8, STEEL, tag=T("aperture"), outline=False)
    # walnut stock with the half pistol grip, thick rubber pad, sling stud
    stations(bd, g, [(659, 31, 100, 15, 5, 4), (685, 38, 107, 15.5, 6, 5), (720, 48, 124, 16, 6, 6), (750, 56, 146, 16.5, 6, 7), (772, 55, 150, 17.5, 6, 7),
                     (790, 53, 148, 18.5, 6, 7), (812, 52, 145, 19, 6, 6), (900, 56, 165, 20.5, 6, 6), (1000, 61, 190, 21, 6, 6)], WOOD_SG, tag=T("stock"))
    stations(bd, g, [(999, 60.5, 190.5, 21.3, 6, 6), (1030, 61, 192, 21.3, 6, 6), (1036, 64, 189, 20.5, 7, 7)], RUBBER, bev=0.01, tag=T("pad"))
    cyl(bd, g.p(940, 171), g.p(940, 181), 0.03, 8, STEEL, tag=T("stud"), outline=False)
    # the pump: a flattened oval round the tube (top flat under the barrel), flared ends, three grooves; action bars
    def ring(x, kx, kz):
        pts = []
        for i in range(14):
            a = 2 * math.pi * (i + 0.5) / 14
            s = math.sin(a)
            pts.append(g.p(x, 86.5 - (18 * s if s > 0 else 20 * kz * s), 20.5 * kx * math.cos(a)))
        return pts
    rows = [(163, .86, .9), (168, 1, 1), (178, 1.03, 1.03), (186, .98, .98)]
    for x in (225, 263, 300):
        rows += [(x, .98, .98), (x + 3, .93, .94), (x + 8, .93, .94), (x + 11, .98, .98)]
    rows += [(338, .98, .98), (346, 1.03, 1.03), (356, 1, 1), (360, .88, .9)]
    loft(pm, [ring(*r) for r in rows], WOOD_SG, tag=T("pump"))
    for s in (1, -1):
        side(pm, g, [(352, 77.5), (452, 77.5), (452, 81.5), (352, 81.5)], 0.8, STEEL, xc=s * 11.3, tag=T("bars"), outline=False)
    side(tr, g, [(640, 96), (648, 96), (648, 104), (645, 112), (639, 114), (642, 106)], 3, STEEL, bev=0.004, tag=T("trigger"), outline=False)
    return [bd, pm, tr], g, ((700, 70), (770, 140))


# ---------------------------------------------------------------- 5. bolt-action sniper rifle (AW-like), 1200 mm, from its proportions
def sniper():
    g = Grid(897.5, 187.5)
    bd, sc, bp = Soft("Sniper_Body"), Soft("Sniper_Scope", g.p(766, 38)), Soft("Sniper_Bipod", g.p(552, 151))
    bo, mg, tr = Soft("Sniper_Bolt", g.p(760, 100)), Soft("Sniper_Mag", g.p(758, 150)), Soft("Sniper_Trigger", g.p(822.5, 169))
    # muzzle brake (ports painted) and its clamp screw, the heavy free-floating barrel
    stations(bd, g, [(0, 86, 114, 14, 5.5, 5.5), (3, 84, 116, 16, 6.5, 6.5), (77, 84, 116, 16, 6.5, 6.5), (82, 86, 114, 14, 5.5, 5.5)], STEEL, tag=T("brake"))
    cyl(bd, g.p(68, 114), g.p(68, 120.5), 0.028, 8, STEEL, tag=T("brake"), outline=False)
    rod(bd, g, 80, 650, 100, 11.5, 16, STEEL, r1=14, tag=T("barrel"))
    # olive stock: the forend as a U channel round the barrel, the centre, the grip, the bridges round the thumbhole, the butt
    def usec(hw, yb, c, yt=97, yf=118, wi=17):
        return [(hw, yb - c), (hw, yt + 3), (hw - 3, yt), (wi + 1, yt), (wi, yt + 1.5), (wi, yf), (-wi, yf), (-wi, yt + 1.5), (-wi - 1, yt), (3 - hw, yt),
                (-hw, yt + 3), (-hw, yb - c), (c - hw, yb), (hw - c, yb)]
    loft(bd, [[g.p(x, yy, xx) for xx, yy in usec(hw, yb, c)] for x, hw, yb, c in ((520, 27, 138, 8), (530, 31, 148, 10), (760, 32, 158, 10), (785, 32, 160, 10))],
         OLIVE, bev=0.012, tag=T("stock"))
    side(bd, g, [(760, 98), (786, 98), (790, 97), (876, 97), (884, 112), (870, 168), (760, 166)], 30, OLIVE, bev=0.012, tag=T("stock"))
    grip(bd, g, (877, 118), (918, 257), [(-0.05, 15.5, 22, 1), (0.2, 16, 22.5, 1), (0.5, 16.5, 23, 1), (0.8, 17, 23, 1), (0.95, 17, 22, 1),
                                         (1.0, 15, 19, 1)], OLIVE, tag=T("grip"))
    side(bd, g, [(866, 97), (900, 90), (975, 73), (985, 74), (985, 124), (970, 122), (965, 116), (950, 112.5), (900, 113.5), (884, 120)], 22.5, OLIVE,
         bev=0.012, tag=T("stock"))
    side(bd, g, [(905, 160), (950, 159), (965, 155), (985, 145), (985, 230), (925, 218), (912, 195)], 22.5, OLIVE, bev=0.012, tag=T("stock"))
    side(bd, g, [(970, 76), (1170, 70), (1170, 262), (1150, 258), (1122, 240), (1098, 240), (1082, 262), (1068, 262), (1050, 238), (970, 228)], 24,
         OLIVE, bev=0.014, tag=T("stock"))
    side(bd, g, [(1169, 66), (1196, 63), (1202, 90), (1202, 240), (1196, 266), (1169, 264)], 23.5, RUBBER, bev=0.02, tag=T("pad"))
    side(bd, g, [(990, 77), (1003, 57), (1130, 53), (1142, 58), (1146, 74)], 20, RUBBER, bev=0.015, tag=T("cheek"))
    # receiver, its rail, the guard, a sling stud
    stations(bd, g, [(640, 70, 116, 18, 6, 4), (875, 70, 116, 18, 6, 4)], STEEL, bev=0.01, tag=T("recv"))
    side(bd, g, [(648, 62.5), (868, 62.5), (868, 70.5), (648, 70.5)], 9.5, STEEL, bev=0.006, tag=T("rail"))
    band(bd, g, [(790, 166), (791, 190), (803, 199), (845, 199), (857, 190), (860, 170)], 6, 8, OLIVE, bev=0.008, tag=T("tg"))
    cyl(bd, g.p(600, 150), g.p(600, 160), 0.03, 8, STEEL, tag=T("stud"), outline=False)
    # bolt: hidden body, the shroud behind the receiver, the handle bent down to a ball knob on the right
    rod(bo, g, 763, 872, 100, 10, 12, STEEL, tag=T("bolt"), outline=False)
    rod(bo, g, 872, 905, 100, 13, 12, STEEL, bev=0.008, tag=T("bolt"))
    sweep(bo, [g.p(845, 96, -17), g.p(845, 100, -33), g.p(847, 110, -45)], Y, [(-0.045, -0.035), (0.045, -0.035), (0.045, 0.035), (-0.045, 0.035)],
          STEEL, tag=T("handle"))
    ball(bo, g.p(848, 115, -51), 0.09, STEEL, tag=T("handle"))
    side(mg, g, [(733, 150), (783, 150), (783, 203), (733, 203)], 13, POLY, bev=0.008, tag=T("mag"))
    side(mg, g, [(731, 200), (785, 200), (785, 208), (731, 208)], 14, POLY, bev=0.006, tag=T("mag"))
    side(tr, g, [(818, 168), (827, 168), (827, 178), (823, 190), (817, 193), (820, 182)], 3, STEEL, bev=0.004, tag=T("trigger"), outline=False)
    # scope: recessed objective in a wide bell, tube, turret saddle, eyepiece (recessed lens); three turrets; two rings on bases
    rows = [(546, 23), (540, 23), (540, 27.5), (546, 28), (606, 27), (636, 15.5), (742, 15.5), (742, 18.5), (790, 18.5), (790, 15.5), (880, 15.5),
            (900, 19), (957, 20.5), (962, 19.5), (962, 15), (958, 15)]
    loft(sc, [circle(g.p(x, 38), Y, r / 100, 16) for x, r in rows], STEEL, tag=T("scope"))
    cyl(sc, g.p(766, 22), g.p(766, 4), 0.11, 12, STEEL, bev=0.006, tag=T("turret"))
    for s in (1, -1):
        cyl(sc, g.p(766, 38, s * 15), g.p(766, 38, s * 33), 0.105, 12, STEEL, bev=0.006, tag=T("turret"))
    for x in (700, 820):
        rod(sc, g, x - 7, x + 7, 38, 18.5, 16, STEEL, bev=0.006, tag=T("ring"))
        side(sc, g, [(x - 10, 55), (x + 10, 55), (x + 10, 63), (x - 10, 63)], 11, STEEL, bev=0.006, tag=T("ring"))
    # bipod folded forward under the forend: mount, hinge, two telescopic legs, round rubber feet facing forward
    side(bp, g, [(526, 137), (562, 137), (562, 152), (526, 152)], 13, STEEL, bev=0.008, tag=T("bipod"))
    cyl(bp, g.p(552, 151, -17), g.p(552, 151, 17), 0.055, 8, STEEL, tag=T("bipod"))
    for s in (1, -1):
        rod(bp, g, 437.5, 552, 152.5, 5.5, 8, STEEL, xc=s * 14, tag=T("leg"))
        rod(bp, g, 435, 447, 152.5, 7, 8, STEEL, xc=s * 14, bev=0.004, tag=T("leg"))
        rod(bp, g, 334, 437, 152.5, 4.3, 8, STEEL, xc=s * 14, tag=T("leg"), outline=False)
        rod(bp, g, 324, 335, 152.5, 9.5, 10, RUBBER, xc=s * 14, bev=0.006, tag=T("foot"))
    return [bd, sc, bp, bo, mg, tr], g, ((877, 118), (918, 257))


# ---------------------------------------------------------------- painting helpers
def on(c, *names):
    return np.isin(c.tag, [T(n) for n in names])


def stipple(c, m, a, b, pitch, r=0.27):
    """Halftone dots on a diagonal grid (the polymer grip's texture), each with a light speck."""
    u, v = (a + b) / pitch, (a - b) / pitch
    du, dv = np.mod(u, 1) - 0.5, np.mod(v, 1) - 0.5
    c.put(m & (np.hypot(du, dv) < r), 0.42)
    c.put(m & (np.hypot(du - 0.13, dv - 0.13) < r * 0.45), 1.75)


def checker(c, m, a, b, pitch, w=0.2):
    u, v = (a + b) / pitch, (a - b) / pitch
    line = (np.mod(u, 1) < w) | (np.mod(v, 1) < w)
    c.put(m & line, 0.55)
    c.put(m & ~line & (np.mod(u, 1) < 0.5), 1.12)


def wood(c, m, seed):
    """Graphic grain: wavy bands across the height (across the width on tops and bottoms), a dark line in each."""
    k = np.flatnonzero(m)
    p, n = c.P[k], c.N[k]
    across = np.where(np.abs(n[:, 0]) > np.abs(n[:, 2]), p[:, 2], p[:, 0])
    f = np.mod(across * 8 + p[:, 1] * 0.6 + noise3(p * np.array([1.6, 0.3, 1.6]), seed) * 2.6, 1.0)
    c.rgb[k[f < 0.22]] *= 0.82
    c.rgb[k[f < 0.04]] *= 0.62
    up = k[(f > 0.5) & (f < 0.56)]
    c.rgb[up] = np.clip(c.rgb[up] * 1.15, 0, 1)


def chrome(c, m, round_=None):
    """Stainless: a cool gleam on top, a dark reflection band; round parts banded by their normal, flat sides by streaks."""
    y, z = c.P[:, 1], c.P[:, 2]
    Nx, Nz = c.N[:, 0], c.N[:, 2]
    rnd = np.zeros_like(m) if round_ is None else round_
    flat = m & ~rnd
    c.put(flat & (Nz > 0.55), HI, 0.6)
    c.put(flat & (Nz < -0.35), LO)
    s = np.mod(y * 0.9 + z * 1.4, 0.75)
    sd = flat & (np.abs(Nx) > 0.6)
    c.put(sd & (s < 0.07), HI, 0.7)
    c.put(sd & (s > 0.10) & (s < 0.26), LO, 0.55)
    a = np.degrees(np.arctan2(Nz, np.abs(Nx)))
    r = m & rnd
    c.put(r & (a > 28) & (a < 56), HI, 0.65)
    c.put(r & (a > -16) & (a < 6), LO, 0.75)
    c.put(r & (a < -45), LO)


def grip_uv(c, g, top, bot, rows):
    """Texels in the grip's own terms: share along its axis, offset towards its back, its half depth there."""
    a, b = np.array(g.p(*top)), np.array(g.p(*bot))
    L = np.linalg.norm(b - a)
    d = (b - a) / L
    w = np.cross((1, 0, 0), d)
    t = (c.P - a) @ d / L
    return t, (c.P - a) @ w, np.interp(t, [r[0] for r in rows], [r[2] / 100 for r in rows])


def bore(c, tag, g, x, yc, r):
    c.rgb[on(c, tag) & (c.N[:, 1] < -0.8) & (np.hypot(c.P[:, 0] - x, c.P[:, 2] - g.z(yc)) < r)] = INK


# ---------------------------------------------------------------- painting, one pair per weapon (before the shading, after it)
def paint_pistol(c, g):
    x, y, z = c.P.T
    sideF = np.abs(c.N[:, 0]) > 0.6
    sl = on(c, "slide") & sideF
    for a, b in ((12, 47.5), (136, 167)):  # cocking serrations, front and back, both sides
        r = sl & (y > g.y(a)) & (y < g.y(b)) & (z < g.z(8)) & (z > g.z(23.5))
        s = np.mod(y - g.y(a), 0.052)
        c.put(r & (s < 0.017), INK)
        c.put(r & (s >= 0.017) & (s < 0.025), 1.6)
    c.put(on(c, "hood"), 1.3)
    stipple(c, on(c, "grip") & (z < g.z(41)) & (z > g.z(119)), np.where(sideF, y, x), z, 0.034)
    fr = on(c, "frame") & sideF
    stipple(c, fr & (y > g.y(42)) & (y < g.y(76)) & (z < g.z(27.5)) & (z > g.z(36)), y, z, 0.034)  # the thumb rest
    c.put(fr & (y < g.y(46)) & (np.abs(z - g.z(35.5)) < 0.009), INK)  # the rail's slot line
    c.put(fr & (y < g.y(46)) & (np.abs(z - g.z(37.5)) < 0.006), 1.5)
    tk = fr & (np.abs(y - g.y(81.5)) < 0.022) & (z < g.z(29)) & (z > g.z(36.5))  # takedown lever
    c.put(tk, INK)
    c.put(tk & (np.mod(z, 0.016) < 0.006), 1.8)
    for px, py in ((93, 37), (156, 52)):  # pins
        d = np.hypot(y - g.y(px), z - g.z(py))
        m = (fr | (on(c, "grip") & sideF))
        c.put(m & (d < 0.021), INK)
        c.put(m & (d < 0.01), 1.7)
    for t in ("lever", "button"):
        c.put(on(c, t) & sideF & (np.mod(y, 0.022) < 0.007), INK)


def late_pistol(c, g):
    x, z, Ny = c.P[:, 0], c.P[:, 2], c.N[:, 1]
    bore(c, "muzzle", g, 0, 15, 0.033)
    c.rgb[on(c, "fsight") & (Ny > 0.8) & (np.hypot(x, z - g.z(2.6)) < 0.011)] = DOT
    c.rgb[on(c, "rsight") & (Ny > 0.8) & (np.hypot(np.abs(x) - 0.038, z - g.z(3.2)) < 0.010)] = DOT


def paint_ak(c, g):
    x, y, z = c.P.T
    Nx, Nz = c.N[:, 0], c.N[:, 2]
    sideF = np.abs(Nx) > 0.6
    wood(c, c.mat == WOOD_AK, 3)
    uh = on(c, "uhg") & sideF
    for yc in (255, 312):  # the upper handguard's cooling slots
        e = ((y - g.y(yc)) / 0.12) ** 2 + ((z - g.z(37)) / 0.03) ** 2
        c.put(uh & (e < 1), INK)
        c.put(uh & (e >= 1) & (e < 1.6) & (z < g.z(37)), 1.35)
    rc = on(c, "recv") & sideF
    for px, py in ((356, 60), (370, 68), (384, 60), (614, 50), (628, 60)):  # trunnion rivets
        for s in (1, -1):
            c.rivet(rc & (x * s > 0), (s * 0.15, g.y(px), g.z(py)), 0.022)
    e = ((y - g.y(470)) / 0.075) ** 2 + ((z - g.z(64)) / 0.03) ** 2  # stamped dimple over the magazine well
    c.put(rc & (e < 1), 0.62)
    c.put(rc & (np.abs(e - 1) < 0.2), INK)
    c.put(on(c, "recv") & (Nx < -0.6) & (y > g.y(428)) & (y < g.y(503)) & (z < g.z(34.5)) & (z > g.z(45)), INK)  # ejection port
    c.put(on(c, "carrier"), 1.35)
    cv = on(c, "cover") & (Nz > 0.5)
    for xx in (-0.05, 0.05):  # the dust cover's ribs
        c.put(cv & (np.abs(x - xx) < 0.006), INK)
        c.put(cv & (np.abs(x - xx - 0.012) < 0.004), 1.6)
    gt = on(c, "gastube") & sideF
    for yc in (180, 196, 212):
        c.put(gt & (((y - g.y(yc)) / 0.05) ** 2 + ((z - g.z(36)) / 0.022) ** 2 < 1), INK)
    c.put(on(c, "leaf") & (Nz > 0.5) & (np.mod(y, 0.04) < 0.008), INK)
    c.put(on(c, "rib"), 1.3)


def late_ak(c, g):
    c.put(on(c, "selector"), 1.4)
    bore(c, "muzzle", g, 0, 56, 0.04)


def paint_rev(c, g):
    x, y, z = c.P.T
    Nx, Ny, Nz = c.N.T
    chrome(c, c.mat == STAIN, on(c, "barrel", "cyl"))
    cy = on(c, "cyl") & (np.abs(Ny) < 0.5)
    c.put(cy & (np.hypot(x, z - g.z(42)) < 0.192), 0.72)  # the flutes
    ang = np.degrees(np.arctan2(z - g.z(42), x))
    land = np.abs(np.mod(ang - 60, 60) - 30) < 4
    c.put(cy & (y > g.y(218.5)) & (y < g.y(222.5)) & land, INK)  # the stop notches
    fm = on(c, "frame") & (np.abs(Nx) > 0.6)
    for px, py in ((200, 68), (236, 70), (262, 46)):  # side plate screws
        d = np.hypot(y - g.y(px), z - g.z(py))
        c.put(fm & (d < 0.024), INK)
        c.put(fm & (d < 0.015) & (np.abs(z - g.z(py)) > 0.004), 1.25)
    hm = on(c, "hammer") & (Nz > 0.3)
    c.put(hm & ((np.mod(y + z, 0.02) < 0.006) | (np.mod(y - z, 0.02) < 0.006)), INK)
    gp = on(c, "grips")
    wood(c, gp, 11)
    t, w, dw = grip_uv(c, g, (270, 52), (293, 148), REV_GRIP)
    sd = gp & (np.abs(Nx) > 0.5)
    panel = sd & (t > 0.26) & (t < 0.93) & (np.abs(w) < dw - 0.05)
    checker(c, panel, y, z, 0.03)
    c.put(sd & (t > 0.24) & (t < 0.95) & ~panel & (np.abs(w) < dw - 0.035), INK)


def late_rev(c, g):
    x, y, z = c.P.T
    Ny = c.N[:, 1]
    bore(c, "barrel", g, 0, 23, 0.05)
    cy = on(c, "cyl")
    for k in range(6):  # chamber mouths in front, brass case heads behind
        a = math.radians(90 + 60 * k)
        d = np.hypot(x - 0.12 * math.cos(a), z - g.z(42) - 0.12 * math.sin(a))
        c.rgb[cy & (Ny < -0.8) & (d < 0.048)] = INK
        c.rgb[cy & (Ny > 0.8) & (d < 0.058)] = COLORS[BRASS]
        c.rgb[cy & (Ny > 0.8) & (d < 0.058) & (d > 0.047)] = COLORS[BRASS] * 0.7
        c.rgb[cy & (Ny > 0.8) & (d < 0.018)] = np.clip(COLORS[BRASS] * 1.2, 0, 1)
    gp = on(c, "grips") & (np.abs(c.N[:, 0]) > 0.5)
    d = np.hypot(y - g.y(277), z - g.z(82))  # a plain brass medallion (no emblem)
    c.rgb[gp & (d < 0.058)] = INK
    c.rgb[gp & (d < 0.048)] = COLORS[BRASS]
    c.rgb[gp & (d < 0.048) & (z - g.z(82) > 0.018)] = np.clip(COLORS[BRASS] * 1.25, 0, 1)
    d = np.hypot(y - g.y(293), z - g.z(125))
    c.rgb[gp & (d < 0.026)] = COLORS[STAIN] * 0.8
    c.rgb[gp & (d < 0.026) & (np.abs(y - g.y(293)) < 0.005)] = INK


def paint_sg(c, g):
    x, y, z = c.P.T
    Nx, Ny, Nz = c.N.T
    sideF = np.abs(Nx) > 0.6
    wood(c, c.mat == WOOD_SG, 5)
    t, w, _ = grip_uv(c, g, (715, 80), (775, 132), ((0, 0, 18), (1, 0, 18)))  # checkering on the wrist: a slanted panel, pointed ends
    lim = 0.18 * np.clip(np.minimum(t, 1 - t) / 0.3, 0, 1)
    st = on(c, "stock") & sideF & (t > 0) & (t < 1)
    inner = st & (np.abs(w) < lim - 0.025)
    checker(c, inner, y, z, 0.032)
    c.put(st & (np.abs(w) < lim) & ~inner, INK)
    pm = on(c, "pump") & (Nz < 0.6) & (y > g.y(186)) & (y < g.y(338))  # the pump's dense ribs
    s = np.mod(y, 0.045)
    c.put(pm & (s < 0.013), INK, 0.85)
    c.put(pm & (s > 0.013) & (s < 0.02), 1.4)
    cp = on(c, "cap") & (np.abs(Ny) < 0.5)
    c.put(cp & (np.mod(np.arctan2(z - g.z(79.5), x) * 24 / (2 * math.pi), 1) < 0.3), 0.55)
    rc = on(c, "recv")
    port = (y > g.y(497)) & (y < g.y(572))
    c.put(rc & (Nx < -0.6) & port & (z < g.z(48)) & (z > g.z(72)), INK)  # ejection port, right side
    c.put(rc & (Nx < -0.6) & port & (np.abs(z - g.z(73.5)) < 0.007), 1.6)
    c.put(rc & (Nz < -0.8) & (y > g.y(462)) & (y < g.y(560)) & (np.abs(x) < 0.095), INK)  # loading port
    for px in (594, 632):
        d = np.hypot(y - g.y(px), z - g.z(96))
        c.put(rc & sideF & (d < 0.02), INK)
        c.put(rc & sideF & (d < 0.01), 1.7)
    c.put(on(c, "safety") & (x > 0.105), hexc("#C8282A"))
    c.put(on(c, "pad") & sideF & (np.mod(z, 0.08) < 0.018), 0.55)
    c.put(on(c, "rail") & (Nz > 0.6), 1.3)


def late_sg(c, g):
    x, y, z = c.P.T
    bore(c, "barrel", g, 0, 56, 0.085)
    c.rgb[on(c, "fsight") & (c.N[:, 2] > 0.5) & (np.hypot(y - g.y(28), x) < 0.025)] = COLORS[BRASS]
    c.rgb[on(c, "aperture") & (np.abs(c.N[:, 1]) > 0.8) & (np.hypot(x, z - g.z(3.3)) < 0.018)] = INK


def paint_sn(c, g):
    x, y, z = c.P.T
    Nx, Ny, Nz = c.N.T
    sideF = np.abs(Nx) > 0.6
    ol = c.mat == OLIVE
    c.put(ol & (np.abs(x) < 0.007) & (np.abs(Nz) > 0.6), INK)  # where the stock's two halves meet
    for px, py, hw in ((560, 125, 32), (700, 135, 32), (1000, 150, 24), (1140, 150, 24)):
        for s in (1, -1):
            c.rivet(ol & sideF & (x * s > 0), (s * hw / 100, g.y(px), g.z(py)), 0.028)
    c.put(on(c, "rail") & ((Nz > 0.5) | sideF) & (np.mod(y, 0.1) < 0.045), 0.5)
    c.put(on(c, "recv") & (Nx < -0.6) & (y > g.y(715)) & (y < g.y(800)) & (z < g.z(76)) & (z > g.z(93)), INK)
    br = on(c, "brake") & sideF
    for yc in (18, 36, 54):  # the brake's ports
        m = br & (np.abs(z - g.z(100)) < 0.07)
        c.put(m & (np.abs(y - g.y(yc)) < 0.055), INK)
        c.put(m & (np.abs(y - g.y(yc) - 0.065) < 0.008), 1.6)
    tu = on(c, "turret")
    a = np.where(np.abs(Nz) < 0.5, np.arctan2(Ny, Nx), np.arctan2(Nz, Ny))
    c.put(tu & ((np.abs(Nz) < 0.5) | (np.abs(Nx) < 0.5)) & (np.mod(a * 20 / (2 * math.pi), 1) < 0.35), 0.55)
    c.put(on(c, "pad") & sideF & (np.mod(z, 0.08) < 0.018), 0.55)


def late_sn(c, g):
    x, y, z = c.P.T
    Ny = c.N[:, 1]
    bore(c, "brake", g, 0, 100, 0.06)
    sc = on(c, "scope")
    zr = z - g.z(38)
    r = np.hypot(x, zr)
    lens = sc & (Ny < -0.8) & (r < 0.226) & (y > g.y(543))  # objective: navy to blue, two white streaks, an ink rim
    d = (x + zr) * 0.707
    col = np.where((zr > 0.04)[:, None], BLUE, NAVY)
    col = np.where((((d > 0.04) & (d < 0.09)) | ((d > 0.12) & (d < 0.145)))[:, None], DOT, col)
    col = np.where((r > 0.205)[:, None], INK, col)
    c.rgb[lens] = col[lens]
    eye = sc & (Ny > 0.8) & (r < 0.151) & (y > g.y(955))
    c.rgb[eye] = NAVY * 0.6
    c.rgb[eye & (np.abs(d - 0.05) < 0.012)] = DOT


# ---------------------------------------------------------------- assembly
# key, collection, prefix, FBX name, X in the row, builder, painters, outline (dm), small, triangles without outline, length (m)
WEAPONS = [
    ("pistol", "01_Pistol_G45", "G45", "Pistol_G45", -1.6, pistol, paint_pistol, late_pistol, 0.025, True, (1200, 2200), 0.19),
    ("ak", "02_Rifle_AK", "AK", "Rifle_AK", -0.8, ak, paint_ak, late_ak, 0.04, False, (2500, 4000), 0.88),
    ("revolver", "03_Revolver_Magnum", "Rev", "Revolver_Magnum", 0.0, revolver, paint_rev, late_rev, 0.028, True, (1500, 2500), 0.32),
    ("shotgun", "04_Shotgun_Pump", "Shotgun", "Shotgun_Pump", 0.8, shotgun, paint_sg, late_sg, 0.04, False, (1800, 3000), 1.04),
    ("sniper", "05_Sniper_AWP", "Sniper", "Sniper_AWP", 1.6, sniper, paint_sn, late_sn, 0.045, False, (3000, 4800), 1.20),
]


def make(spec, olmat):
    key, cname, prefix, fbx, xoff, build, paint, late, olt, small, budget, length = spec
    sc = bpy.context.scene
    coll, work = bpy.data.collections.new(cname), bpy.data.collections.new("Work_" + prefix)
    sc.collection.children.link(coll)
    sc.collection.children.link(work)
    parts, g, (gt, gb) = build()
    assert (g.p(*gt) + g.p(*gb)).length < 1e-6, "the origin is in the middle of the grip"
    ols = []
    for i, P in enumerate(parts):
        if P.shells:
            ols.append((outline(prefix + "_Outline" if i == 0 else P.name + "_Outline", [P], P.pivot, olt, olmat, coll, floor=-99), P.name))
        cull([[P]])  # each moving part on its own: nothing it uncovers when it moves was dropped
    objs = [to_object(P, work, []) for P in parts]
    bpy.context.view_layer.update()
    unwrap(objs, lambda o, fs: 0.55 if all(f.normal.z < -0.7 for f in fs) else 1.0, margin=0.004, shape="CONVEX")
    c = Paint(objs, bake_ao(objs, [], "AO_" + prefix, (0.03, 0.25) if small else (0.05, 0.45)), COLORS, plain=(T("orange"),))
    c.coat(up=1.10, down=0.74)
    paint(c, g)
    if small:
        c.edges(ink=0.009, pale=0.010, rough=3.0, glint=1.45, chamfer=0.7)
    else:
        c.edges(ink=0.016, pale=0.017, rough=1.8, glint=1.45, chamfer=0.7)
    c.shade(far=0.26, dark=0.80, pitch=0, near=0.30)
    late(c, g)
    px = c.image()
    px[-24:, -24:, :3] = INK  # (nothing is unwrapped there) the outline's corner, for a game copy that joins it in
    mat = material("Mat_" + prefix, img=save_image(os.path.join(HERE, f"Tex_{prefix}.png"), px))
    for o in objs:
        for a in ("Mat", "Tag", "Chamfer", "Solid"):
            if a in o.data.attributes:
                o.data.attributes.remove(o.data.attributes[a])
        o.data.materials.clear()
        o.data.materials.append(mat)
        work.objects.unlink(o)
        coll.objects.link(o)
    drop(work)
    ob = {}
    for o in objs + [ol for ol, _ in ols]:
        o.data.transform(Matrix.Scale(SMALL, 4))
        o.location = o.location * SMALL + V((xoff, 0, 0))
        ob[o.name] = o
    bpy.context.view_layer.update()
    return dict(spec=spec, coll=coll, ob=ob, ols=ols, body=parts[0].name)


def zfight(objs, tol=0.0003):
    """No two faces (of one object or two) lie on each other closer than tol, facing the same way."""
    co, fs, own = [], [], []
    for o in objs:
        base = len(co)
        co += [o.matrix_world @ v.co for v in o.data.vertices]
        for p in o.data.polygons:
            for k in range(2, len(p.vertices)):
                fs.append((base + p.vertices[0], base + p.vertices[k - 1], base + p.vertices[k]))
                own.append((o.name, p.index))
    tr = BVHTree.FromPolygons(co, fs)
    bad = set()
    for k, f in enumerate(fs):
        a, b, cc = (co[i] for i in f)
        n = (b - a).cross(cc - a)
        if n.length < 1e-12:
            continue
        n.normalize()
        for _, n2, j, _ in tr.find_nearest_range((a + b + cc) / 3, tol):
            if own[j] != own[k] and n.dot(n2) > 0.999 and not set(f) & set(fs[j]):
                bad.add((own[k][0], own[j][0], tuple(round(v, 3) for v in (a + b + cc) / 3)))
    for b in sorted(bad)[:20]:
        print("z-fight", b)
    return len(bad)


def views(w):
    ob = w["ob"]
    lo, hi = bounds([o for n, o in ob.items() if not n.endswith("_Outline")])
    c, L = (lo + hi) / 2, max(hi - lo)
    p = w["spec"][2]
    return [(f"{p}_side", c + V((L * 1.7, 0, 0)), c, 50), (f"{p}_right", c + V((-L * 1.7, 0, 0)), c, 50),
            (f"{p}_34", c + V((L * 1.15, -L * 1.45, L * 0.7)), c, 50), (f"{p}_back", c + V((-L * 1.0, L * 1.4, L * 0.7)), c, 50)]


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
        preview(HERE, views(w), res=(1400, 900))
    for o in bpy.data.objects:
        o.hide_render = False
    if len(done) == len(WEAPONS):
        preview(HERE, [("row", V((3.3, -3.0, 1.9)), V((0, -0.15, 0)), 35)], res=(1800, 1000))
    report = []
    for w in done:
        ob, spec = w["ob"], w["spec"]
        body = sum(tris(o) for n, o in ob.items() if not n.endswith("_Outline"))
        report.append((spec[2], body, sum(tris(o) for o in ob.values()), {n: tris(o) for n, o in ob.items()}))
    for r in report:
        print("TRIS", r)
    if draft:
        for w in done:
            print("ZFIGHT", w["spec"][2], zfight([o for n, o in w["ob"].items() if not n.endswith("_Outline")]))
        return
    for w in done:
        key, cname, prefix, fbx, xoff, *_, budget, length = w["spec"]
        ob = w["ob"]
        outl = [n for n in ob if n.endswith("_Outline")]
        lo, hi = check(ob, outl, budget, 99999, {n: o.location.copy() for n, o in ob.items()}, zfight=False)
        assert zfight([o for n, o in ob.items() if n not in outl]) == 0, (prefix, "z-fights")
        assert (ob[w["body"]].location - V((xoff, 0, 0))).length < 1e-9, "the main object's origin is the grip's middle, in its place in the row"
        assert abs((hi.y - lo.y) / length - 1) < 0.06, (prefix, "length", hi.y - lo.y)
        assert -lo.y > hi.y, (prefix, "the muzzle is at -Y")
        dx = V((xoff, 0, 0))
        for o in ob.values():
            o.location -= dx
        bpy.context.view_layer.update()
        path = os.path.join(HERE, fbx + ".fbx")
        export(path, list(ob.values()))
        check_fbx(path, ob, 1, {n: o.location.copy() for n, o in ob.items()})
        for o in ob.values():
            o.location += dx
        bpy.context.view_layer.update()
        for ol, owner in w["ols"]:  # the outline follows its part when it is animated
            for loop in ol.data.uv_layers[0].data:
                loop.uv = (0.993, 0.993)
            par = ob[owner]
            ol.parent = par
            ol.matrix_parent_inverse = par.matrix_world.inverted()
    if len(done) == len(WEAPONS):
        bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)  # what check_fbx imported, the bakes
        for im in bpy.data.images:
            if im.filepath:
                im.name = bpy.path.display_name_from_filepath(im.filepath)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "Comic_Weapons_Pack_Roblox.blend"), compress=True)
    print("DONE")


if __name__ == "__main__":
    main()
