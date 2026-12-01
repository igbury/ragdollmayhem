# Four comic (cel-shaded) special weapons for Roblox in one .blend: recurve bow, harpoon grappler, toy water gun, freeze ray.
#   blender -b --factory-startup -P assets/specials/specials_pack.py [-- draft] [bow grappler watergun freeze]
# Writes next to this file: Comic_SpecialWeapons_Pack_Roblox.blend (textures packed), <Name>.fbx per weapon (texture embedded),
# Tex_<Prefix>.png (1024, one atlas per weapon), preview_*.png. draft: renders and prints the counts only.
# Same route as assets/firearms/firearms_pack.py (its helpers are reused): profiles in millimetres, x from the muzzle back,
# y downwards (class Grid), built ten times its size and scaled at the end. Each weapon: +Z up, fires along -Y, its main
# object's origin in the middle of the grip, moving parts are their own objects with the origin on their axis.
# The four stand in a row along X at -1.5, -0.5, 0.5, 1.5 m. WaterGun_Tank has its own untextured purple material (set it
# translucent in Roblox); FreezeRay_Display_Neon uses the atlas (the -100 deg readout is painted on it).
import math
import os
import sys

HERE_ = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE_, "..", d) for d in ("comic", "raygun", "firearms")]
from kit import *  # noqa: E402,F403
from k2pl_paint import View, text_mask  # noqa: E402
from firearms_pack import (T, Grid, band, bore, checker, chrome, frames, grip, on, rod, side, stations, stipple, sweep,  # noqa: E402
                           views, wood, zfight)
from ray_gun import Soft  # noqa: E402

HERE, SMALL = HERE_, 0.1


def grey(h, k=0.7):
    return mix(hexc(h), slate(h), k)


COLORS = [hexc("#B27818"), hexc("#5C3814"), hexc("#C99A52"), hexc("#4A2E14"), hexc("#A06A34"), mix(hexc("#B9C2CC"), slate("#B9C2CC"), 0.4),
          hexc("#D9262B"), mix(hexc("#4A4B45"), slate("#4A4B45"), 0.5), grey("#22262E"), hexc("#F2A21C"), hexc("#D9842A"),
          hexc("#FF7414"), hexc("#FFD21A"), hexc("#E8202A"), hexc("#EEF0EC"), hexc("#2C3A58"), hexc("#C8C0B0"), grey("#3A3F48"),
          hexc("#6BFF95")]
(WOOD, WOOD_D, TAN, STRING, SHAFT, SILVER, RED, GUNM, GRAPH, ORANGE_G, ROPE, ORANGE, YELLOW, TRED, WHITE, NAVY, BLADE, WIRE,
 MINT) = range(len(COLORS))
HI, LO = hexc("#EDF3FA"), hexc("#687382")
DKGREEN, PURPLE = hexc("#0E5A2A"), np.array((175, 55, 225)) / 255


def smooth(path, times=1):
    """One midpoint on the curve between each pair of points (four-point subdivision), `times` over."""
    for _ in range(times):
        q = [path[0]] + path + [path[-1]]
        path = [v for i in range(len(path) - 1) for v in (path[i], (9 * (q[i + 1] + q[i + 2]) - q[i] - q[i + 3]) / 16)] + path[-1:]
    return path


def ovsec(w, d, n=8):
    """An oval section for sweep (dm): half width w across, half depth d."""
    return [(w * math.cos(2 * math.pi * (k + 0.5) / n), d * math.sin(2 * math.pi * (k + 0.5) / n)) for k in range(n)]


def octsec(w, d, c):
    return [(w, d - c), (w - c, d), (c - w, d), (-w, d - c), (-w, c - d), (c - w, -d), (w - c, -d), (w, c - d)]


def revolve(P, c, axis, prof, n, mat, **kw):
    """A closed ring solid: the closed profile (r, t) in mm turned about axis through c (an open drum, a rim)."""
    d = V(axis).normalized()
    b = bmesh.new()
    rows = [[b.verts.new(p) for p in circle(c + d * (t / 100), d, r / 100, n)] for r, t in prof]
    for i in range(len(rows)):
        a, e = rows[i], rows[(i + 1) % len(rows)]
        for j in range(n):
            b.faces.new((a[j], a[(j + 1) % n], e[(j + 1) % n], e[j]))
    P.add(b, mat, **kw)


def ribbed(c, d, r, n, every, bump):
    """A circle about d with every `every`-th point pushed out by `bump` (lengthwise ribs)."""
    return [c + (p - c) * (bump if k % every == 0 else 1.0) for k, p in enumerate(circle(c, d, r, n))]


# ---------------------------------------------------------------- 1. recurve bow, 1.15 m tall, arrow 0.78 m
BOW_UP = [(0, 0), (0, 70), (-8, 125), (-20, 190), (-19, 250), (0, 315), (38, 380), (88, 437), (138, 480), (176, 510), (200, 530), (212, 546),
          (213, 556)]  # the limb's centre line, upper half: (mm behind the grip, mm over it)
ARROW = {}


def bow():
    g = Grid(310, 575)
    gp = lambda dy, dz, xm=0.0: g.p(310 + dy, 575 - dz, xm)  # noqa: E731
    bd, st = Soft("Bow_Body"), Part("Bow_String", gp(470, 0))
    ar = Soft("Bow_Arrow", gp(470, 0))
    # stave: one sweep tip to tip, a flattened oval thinning towards the tips; the riser is set back (the "3" wave)
    pts2 = [(dy, -dz) for dy, dz in reversed(BOW_UP[1:])] + BOW_UP
    path = [gp(dy, dz) for dy, dz in pts2]
    wd = [(np.interp(abs(dz), [0, 120, 190, 556], [19, 19, 17, 10]) / 100, np.interp(abs(dz), [0, 120, 190, 556], [16, 16, 12, 7]) / 100) for _, dz in pts2]
    sweep(bd, path, X, lambda i: ovsec(*wd[i]), WOOD, tag=T("limb"))
    for s in (1, -1):
        ball(bd, gp(210, s * 562), 0.13, WOOD, n=8, tag=T("limb"))
        i = pts2.index((200, s * 530))  # the string's lashing
        p, a, n = frames(path, X)[i]
        dd = n.cross(a)
        sweep(bd, [p - dd * 0.08, p + dd * 0.08], X, ovsec(wd[i][0] + 0.03, wd[i][1] + 0.03), WOOD_D, tag=T("node"))
    # grip wrap with a light band at each end
    grip(bd, g, (310, 490), (310, 660), [(0, 23, 21, 1), (0.04, 25, 23, 1), (0.5, 26, 24, 1), (0.96, 25, 23, 1), (1, 23, 21, 1)], WOOD_D, n=12, tag=T("wrap"))
    for t0, t1 in ((-0.1, 0.03), (0.97, 1.1)):
        grip(bd, g, (310, 490), (310, 660), [(t0, 27, 25, 1), (t1, 27, 25, 1)], TAN, n=12, bev=0.008, tag=T("band"))
    # string: a little V drawn back to the nock, three points at its middle for a draw bone or shape key
    tube(st, [gp(204, 531), gp(470, 14), gp(470, 0), gp(470, -14), gp(204, -531)], 0.06, STRING, n=6, tag=T("string"))
    # arrow: from the nock on the string past the riser's side (archer's paradox), broadhead, three vanes at 120 deg
    nk, ps = gp(470, 0), gp(0, 0, 38)
    d = (ps - nk).normalized()
    side_ = d.cross(Z).normalized()
    A = lambda u, s=0.0, h=0.0: nk + d * (u / 100) + side_ * (s / 100) + Z * (h / 100)  # noqa: E731
    ARROW.update(nock=nk, d=d)
    cyl(ar, A(-6), A(22), 0.075, 8, WOOD_D, bev=0.006, tag=T("nock"))
    cyl(ar, A(20), A(704), 0.06, 8, SHAFT, tag=T("shaft"))
    vane = [(30, 4), (142, 4), (136, 16), (120, 30), (100, 34), (90, 28), (78, 34), (54, 33), (38, 26)]
    for k in range(3):
        ang = math.radians(90 + 120 * k)
        r = side_ * math.cos(ang) + Z * math.sin(ang)
        tt = d.cross(r)
        loft(ar, [[nk + d * (u / 100) + r * (h / 100) + tt * (s / 100) for u, h in vane] for s in (-2, 2)], RED, tag=T("vane"))
    cyl(ar, A(700), A(720), 0.065, 8, SILVER, r1=0.09, tag=T("head"))
    blade = [(780, 0), (716, 26), (694, 34), (708, 10), (708, -10), (694, -34), (716, -26)]
    loft(ar, [[A(u, s, h) for u, h in blade] for s in (-4, 4)], SILVER, bev=0.006, tag=T("head"))
    dia = lambda u, s, h: [A(u, s, 0), A(u, 0, h), A(u, -s, 0), A(u, 0, -h)]  # noqa: E731
    loft(ar, [dia(712, 9, 8), dia(776, 1.2, 1.0)], SILVER, tag=T("ridge"))
    return [bd, st, ar], g, ((310, 490), (310, 660))


def ball(P, c, r, mat, n=10, **kw):
    loft(P, [circle(c + Z * (r * t), Z, r * math.sqrt(1 - t * t), n) for t in (-0.92, -0.6, 0.0, 0.6, 0.92)], mat, **kw)


# ---------------------------------------------------------------- 2. harpoon grappler, 620 mm long, 360 mm tall
def grappler():
    g = Grid(508, 247.5)
    bd, hp = Soft("Grappler_Body"), Soft("Grappler_Harpoon", g.p(240, 85))
    rl, rp, tr = Soft("Grappler_Reel", g.p(400, 228)), Soft("Grappler_RopeLoop", g.p(400, 228)), Part("Grappler_Trigger", g.p(467, 160))
    # upper tube: stepped nose, orange collar, main tube with a clamp ring, rear cap, knurled knob
    rod(bd, g, 220, 252, 85, 19, 16, GUNM, tag=T("nose"))
    rod(bd, g, 250, 264, 85, 24, 16, GUNM, bev=0.006, tag=T("nose"))
    rod(bd, g, 262, 279, 85, 31, 16, ORANGE_G, bev=0.008, tag=T("collar"))
    rod(bd, g, 277, 586, 85, 33, 16, GUNM, tag=T("tube"))
    rod(bd, g, 400, 413, 85, 35.5, 16, GUNM, bev=0.006, tag=T("clamp"))
    rod(bd, g, 584, 598, 85, 30, 16, GUNM, bev=0.006, tag=T("tube"))
    rod(bd, g, 596, 620, 85, 22, 16, GUNM, bev=0.008, tag=T("knob"))
    # lower cylinder, two ribbed plugs side by side at its front, the elbow the rope leaves from
    rod(bd, g, 300, 575, 140, 19, 14, GUNM, tag=T("lower"))
    for s in (1, -1):
        rod(bd, g, 285, 302, 140, 8.5, 10, GRAPH, xc=s * 9.5, bev=0.004, tag=T("plug"))
    cyl(bd, g.p(312, 152), g.p(312, 172), 0.09, 10, GUNM, bev=0.005, tag=T("elbow"))
    # sights: chunky front post, rear block with two ears
    side(bd, g, [(300, 57), (328, 57), (323, 44), (306, 40)], 5, GUNM, bev=0.006, tag=T("sight"))
    side(bd, g, [(512, 57), (562, 57), (562, 42), (522, 42)], 13, GUNM, bev=0.008, tag=T("sight"))
    for s in (1, -1):
        side(bd, g, [(530, 44), (556, 44), (556, 30), (536, 30)], 3, GUNM, xc=s * 9, bev=0.004, tag=T("sight"))
    # frame under the tubes, reel fork with its axle bolts, angular trigger guard, grip with the orange foot
    side(bd, g, [(470, 150), (560, 150), (548, 182), (482, 182)], 16, GUNM, bev=0.008, tag=T("frame"))
    for s in (1, -1):
        side(bd, g, [(372, 150), (428, 150), (418, 238), (382, 238)], 3, GUNM, xc=s * 31, bev=0.004, tag=T("fork"))
        cyl(bd, g.p(400, 228, s * 33), g.p(400, 228, s * 37.5), 0.08, 6, GUNM, tag=T("bolt"))
    band(bd, g, [(440, 152), (440, 210), (448, 218), (497, 218)], 6, 5, GUNM, bev=0.005, tag=T("guard"))
    grip(bd, g, (488, 170), (528, 325), [(-0.08, 15, 22, 1), (0.1, 16, 23, 1), (0.5, 17, 24, 1), (0.9, 17, 24, 1), (0.96, 17, 24, 1)], GRAPH, n=10,
         tag=T("grip"))
    grip(bd, g, (488, 170), (528, 325), [(0.93, 18.5, 25.5, 1), (0.97, 20, 27, 1), (1.1, 20, 27, 1), (1.14, 18, 25, 1)], ORANGE_G, n=10, bev=0.006,
         tag=T("foot"))
    # harpoon: shaft, collar, a broad blade with a half-round bite out of each back corner, a raised centre ridge
    rod(hp, g, 120, 242, 85, 13, 12, GUNM, tag=T("shaft"))
    rod(hp, g, 140, 160, 85, 17, 12, GUNM, bev=0.006, tag=T("shaft"))
    up = [(0, 85), (156, 0), (151, 17), (143, 20), (139, 30), (143, 40), (151, 43), (152, 72)]
    lo = [(x, 170 - y) for x, y in reversed(up[1:])]
    side(hp, g, up + lo, 6, SILVER, bev=0.01, tag=T("head"))
    dia = lambda x, s, h: [g.p(x, 85 - h), g.p(x, 85, -s), g.p(x, 85 + h), g.p(x, 85, s)]  # noqa: E731
    loft(hp, [dia(10, 6.5, 4), dia(140, 14, 20)], SILVER, tag=T("ridge"))
    # reel: two side discs, the drum with five turns of rope, a hex nut each side
    C = g.p(400, 228)
    for s in (1, -1):
        cyl(rl, C + X * (s * 0.205), C + X * (s * 0.27), 0.52, 16, GUNM, bev=0.008, tag=T("disc"))
        cyl(rl, C + X * (s * 0.265), C + X * (s * 0.31), 0.1, 6, GUNM, tag=T("hub"))
    loft(rl, [circle(C + X * (k / 100 - 0.21), X, (44 if k % 4 == 0 else 48.5) / 100, 16) for k in range(0, 43, 2)], ROPE, tag=T("coil"))
    # rope loop: from the elbow down in a U to the drum
    path = smooth([g.p(*p) for p in ((312, 168), (306, 195), (304, 225), (314, 252), (332, 266), (350, 262), (362, 246))], 2)
    sweep(rp, path, X, ovsec(0.07, 0.07), ROPE, tag=T("rope"))
    side(tr, g, [(462, 156), (472, 156), (472, 170), (468, 185), (461, 196), (457, 193), (462, 181), (463, 168)], 3.5, GUNM, bev=0.004,
         tag=T("trigger"))
    return [bd, hp, rl, rp, tr], g, ((488, 170), (528, 325))


# ---------------------------------------------------------------- 3. toy water gun, 460 mm long, 220 mm tall
def watergun():
    g = Grid(216, 157.5)
    bd, tk, tr = Soft("WaterGun_Body"), Part("WaterGun_Tank", g.p(233, 80)), Part("WaterGun_Trigger", g.p(150, 120))
    A = lambda x: g.p(x, 62)  # noqa: E731
    # yellow nozzle with four ribs (no stream), front body bulging in the middle, sight fin, ribbed dummy barrel below
    loft(bd, [ribbed(A(x), Y, r / 100, 16, 4, 1.13) for x, r in ((0, 9), (3, 12), (38, 17), (44, 21), (58, 21))], YELLOW, tag=T("nozzle"))
    stations(bd, g, [(50, 40, 88, 24, 12, 12), (58, 34, 96, 28, 16, 16), (120, 28, 104, 34, 20, 20), (180, 32, 104, 30, 18, 16),
                     (202, 38, 100, 28, 14, 14)], ORANGE, k=3, tag=T("body"))
    side(bd, g, [(64, 42), (112, 42), (102, 20), (84, 13), (70, 22)], 5, YELLOW, bev=0.006, tag=T("fin"))
    rows = [(20, 11), (24, 13)] + [(x + o, r) for x in (30, 46) for o, r in ((0, 13), (2, 11.5), (8, 11.5), (10, 13))] + [(60, 13)]
    loft(bd, [circle(g.p(x, 94), Y, r / 100, 14) for x, r in rows], ORANGE, tag=T("pump"))
    # oval plates on both sides, the yellow screw cap the tank sits in, carry handle onto a strap over the tank
    for s in (1, -1):
        loft(bd, [[g.p(170 + 22 * math.cos(a), 66 + 16 * math.sin(a), s * xm) for a in (2 * math.pi * (k + 0.5) / 12 for k in range(12))]
                  for xm in (24, 33.5)], ORANGE, bev=0.006, tag=T("oval"))
    rod(bd, g, 199, 236, 80, 40.5, 18, YELLOW, bev=0.006, tag=T("cap"))
    hp = smooth([g.p(*p) for p in ((132, 40), (150, 16), (185, 8), (240, 8), (300, 11), (336, 22), (352, 38))], 1)
    sweep(bd, hp, X, octsec(0.11, 0.07, 0.03), ORANGE, tag=T("handle"))
    arc = [g.p(352, 80 - 41.5 * math.sin(math.radians(a)), 41.5 * math.cos(math.radians(a))) for a in range(-80, 261, 17)]
    sweep(bd, arc, Y, [(-0.08, -0.025), (0.08, -0.025), (0.08, 0.025), (-0.08, 0.025)], ORANGE, bev=0.004, tag=T("strap"))
    # grip and square guard
    grip(bd, g, (200, 100), (232, 215), [(-0.05, 17, 21, 1), (0.2, 17.5, 22, 0.92), (0.5, 18, 23, 1), (0.8, 18.5, 23, 0.92), (1.0, 18, 22, 1)],
         ORANGE, n=10, tag=T("grip"))
    band(bd, g, [(120, 100), (120, 152), (128, 160), (205, 160)], 7, 6, ORANGE, bev=0.006, tag=T("guard"))
    # tank: long cylinder with a round end (18 sides, smooth: no texture, see the header)
    rows = [(233, 37), (236, 38), (420, 38), (432, 35.5), (442, 31), (450, 24.5), (456, 16), (459.5, 6.5)]
    loft(tk, [circle(g.p(x, 80), Y, r / 100, 18) for x, r in rows], WHITE, tag=T("tank"))
    # red T trigger on a white stem (slides along Y)
    side(tr, g, [(144, 112), (156, 112), (156, 146), (144, 146)], 9, TRED, bev=0.005, tag=T("trigger"))
    side(tr, g, [(140, 108), (160, 108), (160, 116), (140, 116)], 12, TRED, bev=0.005, tag=T("trigger"))
    rod(tr, g, 155, 196, 122, 4.5, 8, WHITE, tag=T("stem"))
    return [bd, tk, tr], g, ((200, 100), (232, 215))


# ---------------------------------------------------------------- 4. freeze ray, 660 mm long, ~440 mm tall
DRUM, AXIS = (260, 110), 232


def freeze():
    g = Grid(511, 323.5)
    bd, fan, dp = Soft("FreezeRay_Body"), Part("FreezeRay_FanBlades", g.p(*DRUM)), Part("FreezeRay_Display_Neon", g.p(435, 230, 45.75))
    # barrel: recessed muzzle cone, three stepped segments, the body tapering into the raised tail spike
    rows = [(25, 30, AXIS), (0, 34, AXIS), (0, 46, AXIS), (4, 50, AXIS), (62, 62, AXIS), (62, 70, AXIS), (120, 70, AXIS), (120, 64, AXIS),
            (180, 64, AXIS), (180, 58, AXIS), (245, 58, AXIS), (245, 52, AXIS), (330, 49, AXIS), (420, 46, AXIS), (480, 42, 230),
            (540, 32, 222), (590, 20, 206), (630, 10, 190), (660, 1.5, 174)]
    loft(bd, [circle(g.p(x, cy), Y, r / 100, 18) for x, r, cy in rows], NAVY, tag=T("barrel"))
    # turbine drum: open both sides, thick rim; saddle onto the barrel; crest of four spikes on its back top
    C = g.p(*DRUM)
    revolve(bd, C, X, [(60, -48), (60, 48), (63, 52), (71, 52), (74, 48), (74, -48), (71, -52), (63, -52)], 20, NAVY, tag=T("drum"))
    side(bd, g, [(215, 175), (305, 175), (295, 196), (225, 196)], 34, NAVY, bev=0.008, tag=T("saddle"))
    pol = lambda phi, r: (DRUM[0] + r * math.sin(math.radians(phi)), DRUM[1] - r * math.cos(math.radians(phi)))  # noqa: E731
    for phi, h in ((18, 40), (40, 35), (62, 29), (84, 22)):
        side(bd, g, [pol(phi - 10, 70), pol(phi - 8, 72 + 0.55 * h), pol(phi - 11, 72 + h), pol(phi + 1, 72 + 0.5 * h), pol(phi + 9, 70)], 5, NAVY,
             bev=0.008, tag=T("spike"))
    # segmented hose from the drum's back down into the body
    hose = smooth([g.p(*p) for p in ((329, 122), (352, 117), (376, 124), (395, 140), (408, 162), (414, 194))], 1)
    sweep(bd, hose, X, lambda i: ovsec(0.085 if i % 2 else 0.07, 0.085 if i % 2 else 0.07), GRAPH, tag=T("hose"))
    # grip with a riveted ring, the spike under it, the long bent wire guard, trigger
    G = ((492, 262), (530, 385))
    grip(bd, g, *G, [(-0.05, 14, 18, 1), (0.3, 14, 18.5, 1), (0.7, 15, 19.5, 1), (1.0, 16, 21, 1)], NAVY, n=10, tag=T("grip"))
    grip(bd, g, *G, [(-0.03, 16.5, 21, 1), (0.11, 16.5, 21, 1)], NAVY, n=10, bev=0.006, tag=T("gripring"))
    grip(bd, g, *G, [(0.97, 15.5, 20.5, 1), (1.12, 9, 11, 1), (1.4, 1.2, 1.2, 1)], NAVY, n=10, tag=T("tail"))
    band(bd, g, [(228, 284), (234, 300), (250, 384), (262, 394), (522, 390)], 12, 6, WIRE, tag=T("wire"))
    side(bd, g, [(462, 270), (474, 270), (474, 282), (468, 298), (460, 307), (457, 304), (463, 290), (463, 280)], 4, WIRE, bev=0.004, tag=T("trigger"))
    # display: capsule bezel on the left (+X) side, the glowing face as its own object
    def capsule(cx, cy, hl, r, step=30):
        return [(cx + hl + r * math.sin(math.radians(a)), cy - r * math.cos(math.radians(a))) for a in range(0, 181, step)] + \
               [(cx - hl - r * math.sin(math.radians(a)), cy + r * math.cos(math.radians(a))) for a in range(0, 181, step)]
    side(bd, g, capsule(435, 230, 25, 19, 45), 4.5, GRAPH, xc=42.5, tag=T("bezel"))
    side(dp, g, capsule(435, 230, 25, 15), 4.25, MINT, xc=45.75, bev=0.004, tag=T("display"))
    # fan: hub with two nose cones, eleven curved, pitched, overlapping blades
    cyl(fan, C - X * 0.26, C + X * 0.26, 0.2, 16, NAVY, tag=T("hub"))
    for s in (1, -1):
        cyl(fan, C + X * (s * 0.255), C + X * (s * 0.34), 0.2, 16, NAVY, r1=0.07, tag=T("hub"))
    for k in range(11):
        st = []
        for r, ch, sw in ((17, 16, 0), (31, 22, 4), (44, 29, 9), (56, 36, 16)):
            th = 2 * math.pi * k / 11 + math.radians(sw)
            rr = Y * math.cos(th) + Z * math.sin(th)
            tg = X.cross(rr)
            cd = tg * math.cos(math.radians(35)) + X * math.sin(math.radians(35))
            nm = cd.cross(rr).normalized()
            p = C + rr * (r / 100)
            st.append([p + cd * (a * ch / 200) + nm * (b * 0.02) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        loft(fan, st, BLADE, tag=T("blade"))
    return [bd, fan, dp], g, G


# ---------------------------------------------------------------- painting
def gleam(c, m, k=1.0):
    """Toy plastic: one sharp white band and a thin second one where the normal meets the light."""
    v = c.N @ (V((0.25, -0.45, 0.86)).normalized())
    c.put(m & (v > 0.93), COLORS[WHITE], 0.85 * k)
    c.put(m & (v > 0.80) & (v < 0.835), COLORS[WHITE], 0.6 * k)


def paint_bow(c, g):
    x, y, z = c.P.T
    wood(c, on(c, "limb"), 7)
    wood(c, on(c, "shaft"), 3)
    ang = np.arctan2(y, x)
    wr = on(c, "wrap") & (np.abs(c.N[:, 2]) < 0.6)
    s = np.mod(z + ang / (2 * math.pi) * 0.09, 0.09)
    c.put(wr & (s < 0.016), INK, 0.85)
    c.put(wr & (s > 0.02) & (s < 0.03), 1.35)
    rel = c.P - np.array(ARROW["nock"])
    u = rel @ np.array(ARROW["d"])
    rr = np.linalg.norm(rel - u[:, None] * np.array(ARROW["d"]), axis=1)
    vn = on(c, "vane")
    c.put(vn & (np.mod(u + rr * 0.7, 0.3) < 0.06), INK, 0.9)
    c.put(vn & (rr < 0.09), 0.7)
    hd = on(c, "head", "ridge")
    c.put(hd & (c.N[:, 2] > 0.3), HI, 0.6)
    c.put(hd & (c.N[:, 2] < -0.4), LO)
    c.put(on(c, "band") & (np.abs(c.N[:, 2]) < 0.6) & (np.mod(z, 0.05) < 0.01), 0.6)


def late_bow(c, g):
    rel = c.P - np.array(ARROW["nock"])
    u = rel @ np.array(ARROW["d"])
    c.put(on(c, "nock") & (u < -0.04) & (np.abs(rel[:, 2]) < 0.02), INK)  # the nock's slot


def paint_grappler(c, g):
    x, y, z = c.P.T
    Nx, Ny, Nz = c.N.T
    sideF = np.abs(Nx) > 0.6
    chrome(c, c.mat == GUNM, on(c, "nose", "tube", "lower", "knob", "clamp", "shaft", "elbow"))
    hd = on(c, "head", "ridge")
    chrome(c, hd)
    s = np.mod(y + z * 1.7, 0.23)  # a few straight scratches, broken up
    c.put(hd & sideF & (s < 0.008) & (noise3(c.P * 3, 8) > 0.2), HI, 0.9)
    c.put(hd & sideF & (np.abs(s - 0.011) < 0.003) & (noise3(c.P * 3, 8) > 0.2), LO, 0.8)
    stipple(c, on(c, "grip"), np.where(sideF, y, x), z, 0.03)
    kn = on(c, "knob") & (np.abs(Ny) < 0.5)
    checker(c, kn, np.arctan2(z - g.z(85), x) * 0.22, y, 0.03)
    c.put(on(c, "plug") & (np.abs(Ny) < 0.5) & (np.mod(y, 0.035) < 0.012), INK)
    co = on(c, "coil")
    rr = np.hypot(y - g.y(400), z - g.z(228))
    c.put(co & (rr < 0.455), 0.6)
    c.put(co & (np.mod(np.arctan2(z - g.z(228), y - g.y(400)) * 3 / math.pi + x * 9, 1) < 0.12), 0.72)
    c.put(on(c, "rope") & (np.mod((x + y + z) * 9, 1) < 0.22), 0.72)
    dk = on(c, "disc") & sideF
    for k in range(6):
        a = 2 * math.pi * k / 6
        for s in (1, -1):
            c.rivet(dk & (x * s > 0), (s * 0.27, g.y(400) + 0.38 * math.cos(a), g.z(228) + 0.38 * math.sin(a)), 0.035)
    c.put(on(c, "collar") & (np.abs(Ny) < 0.5) & (np.abs(z - g.z(85)) < 0.03), COLORS[WHITE], 0.5)


def late_grappler(c, g):
    x, y, z = c.P.T
    ft = on(c, "foot") & (np.abs(c.N[:, 0]) > 0.6)
    a, b = np.array(g.p(488, 170)), np.array(g.p(528, 325))
    for s in (1, -1):
        p = a + (b - a) * 1.035
        d = np.hypot(y - p[1], z - p[2])
        m = ft & (x * s > 0)
        c.rgb[m & (d < 0.06)] = INK
        c.rgb[m & (d < 0.046)] = COLORS[SILVER]
        c.rgb[m & (d < 0.046) & (np.abs(y - p[1]) < 0.008)] = INK
    bore(c, "nose", g, 0, 85, 0.17)


def paint_wg(c, g):
    x, y, z = c.P.T
    Nx, Ny, Nz = c.N.T
    sideF = np.abs(Nx) > 0.6
    gleam(c, np.isin(c.mat, [ORANGE, YELLOW, TRED]))
    seam = on(c, "body", "handle", "grip", "fin", "pump", "nozzle") & (np.abs(x) < 0.006) & (np.abs(Nx) < 0.5)
    c.put(seam, INK, 0.9)
    gr = on(c, "grip") & sideF
    c.put(gr & (np.mod(y * 0.8 + z, 0.07) < 0.016), 0.62)
    cp = on(c, "cap") & (np.abs(Ny) < 0.5)
    c.put(cp & (np.mod(y, 0.03) < 0.008), 0.7)
    ov = on(c, "oval") & sideF
    e = ((y - g.y(170)) / 0.22) ** 2 + ((z - g.z(66)) / 0.16) ** 2
    c.put(ov & (e > 0.62) & (e < 0.75), INK)
    c.put(ov & (e < 0.62), 1.12)
    c.put(on(c, "stem"), COLORS[WHITE])


def late_wg(c, g):
    bore(c, "nozzle", g, 0, 62, 0.045)


def paint_fr(c, g):
    x, y, z = c.P.T
    Nx, Ny, Nz = c.N.T
    nv = c.mat == NAVY
    sp = noise3(c.P * 28, 9)
    c.put(nv & (sp > 0.5), 1.25, 0.7)
    c.put(nv & (sp < -0.55), 0.8)
    br = on(c, "barrel") & (np.abs(Ny) < 0.6)
    for xs, r in ((68, 70), (126, 64), (186, 58), (252, 52)):
        for k in range(12):
            a = 2 * math.pi * (k + 0.5) / 12
            c.rivet(br, (r / 100 * math.cos(a), g.y(xs), g.z(AXIS) + r / 100 * math.sin(a)), 0.034)
    dr = on(c, "drum")
    for s in (1, -1):
        for k in range(14):
            a = 2 * math.pi * k / 14
            c.rivet(dr & (np.abs(Nx) > 0.7) & (x * s > 0), (s * 0.52, g.y(DRUM[0]) + 0.67 * math.cos(a), g.z(DRUM[1]) + 0.67 * math.sin(a)), 0.03)
    a, b = np.array(g.p(492, 262)), np.array(g.p(530, 385))
    p = a + (b - a) * 0.04
    for k in range(8):
        ang = 2 * math.pi * k / 8
        c.rivet(on(c, "gripring"), (0.17 * math.cos(ang), p[1] + 0.21 * math.sin(ang), p[2]), 0.028)
    bl = on(c, "blade")
    rr = np.hypot(y - g.y(DRUM[0]), z - g.z(DRUM[1]))
    c.put(bl & (rr < 0.3), 0.8)
    c.put(bl & (rr > 0.5), 1.12)
    hs = on(c, "hose")
    c.put(hs & (np.mod((y + z) * 6, 1) < 0.1), 1.5)
    c.put(on(c, "spike") & (np.abs(Nx) > 0.6), 1.08)


def late_fr(c, g):
    x, y, z = c.P.T
    c.rgb[on(c, "barrel") & (y < g.y(27)) & (np.hypot(x, z - g.z(AXIS)) < 0.345)] = INK  # the deep muzzle
    m = on(c, "display") & (c.N[:, 0] > 0.7)
    vw = View(c, m, y, -z)
    uc, vc = g.y(435), -g.z(230)
    du = np.maximum(np.abs(vw.u - uc) - 0.25, 0)
    vw.put(np.hypot(du, vw.v - vc) > 0.12, DKGREEN)
    mask = text_mask("-100°")[::-1]  # (rendered rows run bottom up)
    h = 0.11
    w = h * mask.shape[1] / mask.shape[0]
    vw.stamp(mask, g.y(437) - w / 2, g.y(437) + w / 2, vc - h / 2, vc + h / 2, DKGREEN)
    su, r = g.y(409), 0.07  # snowflake: three bars and a tick pair at each end
    for k in range(3):
        a = math.radians(90 + 60 * k)
        ca, sa = math.cos(a), math.sin(a)
        vw.seg((su - r * ca, vc - r * sa), (su + r * ca, vc + r * sa), 0.016, DKGREEN)
        for e in (1, -1):
            for t in (1, -1):
                b = a + t * math.radians(40)
                p = (su + e * r * 0.62 * ca, vc + e * r * 0.62 * sa)
                vw.seg(p, (p[0] + e * 0.03 * math.cos(b), p[1] + e * 0.03 * math.sin(b)), 0.012, DKGREEN)
    u0, u1 = g.y(456), g.y(468)  # battery: frame, nub, two bars
    vw.frame(u0, u1, vc - 0.045, vc + 0.045, 0.014, DKGREEN)
    vw.rect(u1, u1 + 0.025, vc - 0.02, vc + 0.02, DKGREEN)
    for k in range(2):
        vw.rect(u0 + 0.02 + k * 0.045, u0 + 0.05 + k * 0.045, vc - 0.025, vc + 0.025, DKGREEN)


# ---------------------------------------------------------------- assembly
# key, collection, prefix, FBX name, X in the row, builder, painters, outline (dm), small, triangles without outline, length (m), muzzle axis (mm)
WEAPONS = [
    ("bow", "01_Bow_Recurve", "Bow", "Bow_Recurve", -1.5, bow, paint_bow, late_bow, 0.035, False, (700, 1400), 0.78, 575),
    ("grappler", "02_Grappler_Harpoon", "Grappler", "Grappler_Harpoon", -0.5, grappler, paint_grappler, late_grappler, 0.035, False, (1800, 3200),
     0.62, 85),
    ("watergun", "03_WaterGun_Toy", "WaterGun", "WaterGun_Toy", 0.5, watergun, paint_wg, late_wg, 0.03, True, (1400, 2600), 0.46, 62),
    ("freeze", "04_FreezeRay_Gun", "FreezeRay", "FreezeRay_Gun", 1.5, freeze, paint_fr, late_fr, 0.04, False, (2200, 3800), 0.66, AXIS),
]
GLASS = {"WaterGun_Tank"}


def tank_material():
    m = material("Mat_WaterGun_Tank", col=PURPLE)
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Alpha"].default_value = 0.65  # (preview only: Roblox takes Transparency = 0.35 on the part)
    for attr, val in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
        try:
            setattr(m, attr, val)
        except (AttributeError, TypeError):
            pass
    return m


def make(spec, olmat):
    key, cname, prefix, fbx, xoff, build, paint, late, olt, small, budget, length, axis = spec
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
        cull([[P]])
    objs = [to_object(P, work, []) for P in parts]
    painted = [o for o in objs if o.name not in GLASS]
    bpy.context.view_layer.update()
    unwrap(painted, lambda o, fs: 0.55 if all(f.normal.z < -0.7 for f in fs) else 1.0, margin=0.004, shape="CONVEX")
    c = Paint(painted, bake_ao(painted, [], "AO_" + prefix, (0.03, 0.25) if small else (0.05, 0.45)), COLORS, plain=(T("display"),))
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
        o.data.materials.append(tank_material() if o.name in GLASS else mat)
        work.objects.unlink(o)
        coll.objects.link(o)
    drop(work)
    ob = {}
    for o in objs + [ol for ol, _ in ols]:
        o.data.transform(Matrix.Scale(SMALL, 4))
        o.location = o.location * SMALL + V((xoff, 0, 0))
        ob[o.name] = o
    bpy.context.view_layer.update()
    return dict(spec=spec, coll=coll, ob=ob, ols=ols, body=parts[0].name, g=g)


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
        preview(HERE, [(n, c + (p - c) * (1.6 if w["spec"][0] == "bow" else 1.0), c, f) for n, p, c, f in views(w)], res=(1400, 900))
    for o in bpy.data.objects:
        o.hide_render = False
    if len(done) == len(WEAPONS):
        preview(HERE, [("row", V((0.9, -4.4, 1.3)), V((0, 0, 0.0)), 35)], res=(1800, 1000))
    for w in done:
        ob = w["ob"]
        print("TRIS", w["spec"][2], sum(tris(o) for n, o in ob.items() if not n.endswith("_Outline")), sum(tris(o) for o in ob.values()),
              {n: tris(o) for n, o in ob.items()})
    if draft:
        for w in done:
            print("ZFIGHT", w["spec"][2], zfight([o for n, o in w["ob"].items() if not n.endswith("_Outline")]))
        return
    for w in done:
        key, cname, prefix, fbx, xoff, *_, budget, length, axis = w["spec"]
        ob, g = w["ob"], w["g"]
        outl = [n for n in ob if n.endswith("_Outline")]
        lo, hi = check(ob, outl, budget, 99999, {n: o.location.copy() for n, o in ob.items()}, zfight=False)
        assert zfight([o for n, o in ob.items() if n not in outl]) == 0, (prefix, "z-fights")
        assert (ob[w["body"]].location - V((xoff, 0, 0))).length < 1e-9, "the main object's origin is the grip's middle, in its place in the row"
        assert abs((hi.y - lo.y) / length - 1) < 0.06, (prefix, "length", hi.y - lo.y)
        front = [p for n, o in ob.items() if n not in outl for p in world(o) if p.y < lo.y + 0.002]
        assert abs(sum(p.z for p in front) / len(front) - g.z(axis) * SMALL) < 0.03, (prefix, "the muzzle (the frontmost point) is at -Y")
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
        bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
        for im in bpy.data.images:
            if im.filepath:
                im.name = bpy.path.display_name_from_filepath(im.filepath)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "Comic_SpecialWeapons_Pack_Roblox.blend"), compress=True)
    print("DONE")


if __name__ == "__main__":
    main()
