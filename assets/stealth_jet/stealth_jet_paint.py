# The stealth jet's textures, on the K2PL tank's painter (comic/kit.py): every texel knows its 3D point, normal and face, so
# camouflage, stripes, panel lines and saw-toothed doors are drawn in metres. The camouflage is different on the two sides;
# what looks down (and the fins' inner sides) shares its texels, so there everything is drawn from |x|.
import math
import os

import numpy as np

from stealth_jet_model import *  # noqa: F403  (first: it sets the path to the kit)
import kit  # noqa: E402
import k2pl_paint  # noqa: E402
from k2pl_paint import View, bake_ao, lift, material, noise3, openness, save_image, text_mask  # noqa: E402
from k2pl import joined  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

INK, PAPER = kit.INK, hexc("#EEF3EE")
RADOME, EDGE = warm("#4E5C6C"), np.clip(PALE * 1.14, 0, 1)
SAPPH = hexc("#171E4A"), hexc("#2A3A8C"), hexc("#5B5FD0"), hexc("#8F86F0")


def cells(u, v, size, seed):
    """Every point's nearest seed of a jittered grid: (seed's u, seed's v). Its cells give the camouflage its angular edges."""
    i, j = np.floor(u / size).astype(int), np.floor(v / size).astype(int)
    best, bu, bv = np.full(len(u), 1e9), np.zeros(len(u)), np.zeros(len(u))
    rng = np.random.default_rng(seed)
    jit = rng.random((256, 256, 2)) * .86 + .07
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            q = jit[(i + di) & 255, (j + dj) & 255]
            su, sv = (i + di + q[:, 0]) * size, (j + dj + q[:, 1]) * size
            d = (su - u) ** 2 + (sv - v) ** 2
            m = d < best
            best[m], bu[m], bv[m] = d[m], su[m], sv[m]
    return bu, bv


class Paint(kit.Paint):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.FN = np.array([o.data.polygons[i].normal[:] for o, i in self.faces])[self.fid]

    def v(self, sel, u, v):
        return View(self, sel, u, v)

    def poly(self, view, pts, w, col=INK, close=True):
        for a, b in zip(pts, pts[1:] + pts[:1] if close else pts[1:]):
            view.seg(a, b, w, col)

    def face_frames(self, *tags):
        """Every face with these tags: its number, texels, distance to its edges, flat coordinates -1..1 (u right, v up)."""
        for fi, (o, pi) in enumerate(self.faces):
            t = self.of(fi)
            if self.ftag[fi] not in tags or not len(t):
                continue
            p = o.data.polygons[pi]
            n = np.array(p.normal)
            u = np.cross((0, 0, 1), n) if abs(n[2]) < 0.9 else np.array([1.0, 0, 0])
            u /= np.linalg.norm(u)
            v = np.cross(n, u)
            co = np.array([o.data.vertices[i].co[:] for i in p.vertices]) + np.array(o.location)
            P, d = self.P[t], np.full(len(t), 9.0)
            for a, b in zip(co, np.roll(co, -1, 0)):
                e = b - a
                s = np.clip(((P - a) @ e) / max(e @ e, 1e-12), 0, 1)
                d = np.minimum(d, np.linalg.norm(P - a - s[:, None] * e, axis=1))
            a, b = co @ u, co @ v
            yield fi, t, d, (P @ u - (a.max() + a.min()) / 2) / max(np.ptp(a) / 2, 1e-6), (P @ v - (b.max() + b.min()) / 2) / max(np.ptp(b) / 2, 1e-6)


def saw(x0, x1, y, depth, n):
    """A saw-toothed edge from (x0, y) to (x1, y), the teeth pointing to `depth`."""
    xs = np.linspace(x0, x1, 2 * n + 1)
    return [(float(x), y + (depth if k % 2 else 0)) for k, x in enumerate(xs)]


def door(x0, x1, y0, y1, depth, n):
    """A door with saw-toothed ends, as a closed outline."""
    return saw(x0, x1, y0, -depth, n) + saw(x1, x0, y1, depth, n)


def inside(u, v, pts):
    """Even-odd test, vectorised."""
    r = np.zeros(len(u), bool)
    for (a, b), (c, d) in zip(pts, pts[1:] + pts[:1]):
        m = (b > v) != (d > v)
        r ^= m & (u < (c - a) * (v - b) / ((d - b) or 1e-9) + a)
    return r


def panel(c, sel, u, v, pts, w=.032, trim=.085, tone=.90, bright=EDGE):
    """A door: darker inside, a broad light trim along its edge, ink round it."""
    w_ = c.v(sel, u, v)
    i = w_.i[inside(w_.u, w_.v, pts)]
    m = np.zeros(len(u), bool)
    m[i] = True
    c.put(m, tone)
    q = c.v(m, u, v)
    for a, b in zip(pts, pts[1:] + pts[:1]):
        q.seg(a, b, trim * 2, bright)
    for a, b in zip(pts, pts[1:] + pts[:1]):
        w_.seg(a, b, w, INK)
    return m


def rivets(view, pts, r=.026):
    for p in pts:
        view.bolt(*p, r)


def airframe(objs, ao, text):
    c = Paint(objs, ao, AIR_COLORS, plain=(T_LOUVRE,))
    x, y, z = c.P.T
    ax, nz = abs(x), c.FN[:, 2]
    T = lambda *t: np.isin(c.tag, t)  # noqa: E731
    ob = lambda n: c.ob == c.name.index(n)  # noqa: E731
    left = np.where(x > 0, 1, -1)
    body, can, fin = ob("Body"), ob("Canard"), ob("Rudder")
    camo, light = c.mat == CAMO, c.mat == LIGHT
    # along the fins' axis, and across them
    q = np.stack([ax, y, z], 1) - np.array(RUD)
    s = q @ np.array(AXIS)
    # ---- base colours: two-tone camouflage in angular patches, light underneath
    u, v = x + .10 * y, y - .06 * x
    u, v = np.where(fin, x * .25 + left * (s * 1.0 + 11), u), np.where(fin, y * 1.0, v)
    cu, cv = cells(u, v, .36, 5)
    n = noise3(np.stack([cu * .52 + 3.1, cv * .40 + 7.7, np.full(len(cu), 2.5)], 1), 19) + .40 * noise3(np.stack([cu * .85 + 1.7, cv * .75, np.full(len(cu), 6.2)], 1), 8)
    c.rgb = np.array(AIR_COLORS)[c.mat]
    for part in (body, can, fin):  # (half of each part is dark)
        k = camo & part
        c.rgb[k] = np.where((n[k] > np.median(n[k]))[:, None], DARK_G, MID)
        n[k] -= np.median(n[k])
    print("dark share of the top:", round(float((n[camo & body & (nz > .5)] > 0).mean()), 2))
    radome = T(T_NOSE) & (y < -8.05)
    c.rgb[radome & camo] = RADOME
    c.rgb[radome & light] = RADOME * 1.28
    c.rgb[T(T_NOSE) & (c.ch == 1)] = EDGE
    tone = np.where(camo, np.where(nz > .80, 1.10, np.where(nz > .35, .97, .84)), np.where(nz < -.80, .95, np.where(nz < -.2, .97, 1.02)))
    tone[c.mat == DARK] = 1
    tone[fin & (c.FN @ np.array(ACROSS) * 1 < 0) & camo] *= .92
    c.rgb = np.clip(c.rgb * tone[:, None], 0, 1)
    c.base = c.rgb.copy()
    top, low = camo & (nz > .25), light & (nz < -.45)
    flank = body & light & (nz > -.62) & ~T(T_VENT, T_NAC, T_POD, T_BUMP)

    # ---- the light stripes (the signature): leading, trailing edges and tips; ink where they end
    def band(sel, d, w, line_=.030, col=None):
        c.put(sel & (d < w), EDGE if col is None else col)
        c.put(sel & (abs(d - w) < line_ / 2), INK)
    wing = T(T_WING) & (nz > .2)
    le = np.where(ax > WING_LE[1][0], np.interp(ax, *np.array(WING_LE[1:]).T), WING_LE[0][1] + (ax - WING_LE[0][0]) * (WING_LE[1][1] - WING_LE[0][1]) / (WING_LE[1][0] - WING_LE[0][0]))
    le_w = np.interp(ax, [p[0] for p in WING_SECS], [p[2] for p in WING_SECS])
    te = np.interp(ax, *np.array(WING_TE).T)
    out = 1.45  # the flaps' plates are on the trailing edge: the stripe runs over them
    del out
    front, rear, tip = y - le - le_w, te - y - .17, (SPAN / 2 - ax) - .24
    d = np.minimum(np.minimum(front, rear), tip)
    c.put(wing & (d < 0), EDGE)
    c.put(wing & (abs(d) < .016), INK)
    c.put(T(T_WING) & (abs(nz) <= .2), EDGE)
    wu = T(T_WING) & (nz < -.2)
    c.put(wu & (d < 0), EDGE)
    c.put(wu & (abs(d) < .016), INK)
    cle, cte = np.interp(ax, *np.array(CAN_LE).T), np.interp(ax, *np.array(CAN_TE).T)
    clw = np.interp(ax, [p[0] for p in CAN_LE], (.24, .22, .18))
    d = np.minimum(np.minimum(y - cle - clw, cte - y - .16), CAN_SPAN / 2 - ax - .15)
    k = can & (c.mat != DARK)
    c.put(k & (d < 0), EDGE)
    c.put(k & (abs(d) < .015), INK)
    c.put(can & (c.mat != DARK) & (abs(nz) < .3), EDGE)
    fle, fte = np.interp(s, *np.array(FIN_LE).T), np.interp(s, *np.array(FIN_TE).T)
    flw = np.interp(s, [p[0] for p in FIN_LE], (.24, .22, .17))
    d = np.minimum(np.minimum(y - fle - flw, fte - y - .15), FIN_S - s - .13)
    k = fin & (c.mat != DARK)
    across = abs((c.FN * np.stack([left, np.ones(len(x)), np.ones(len(x))], 1)) @ np.array(ACROSS))
    c.put(k & (d < 0), EDGE)
    c.put(k & (abs(d) < .015), INK)
    c.put(k & (across < .4), EDGE)
    c.put(T(T_VENT), .88)
    vs = (ax - 1.96) / math.sin(SPLAY)
    d = np.minimum(y - np.interp(vs, *np.array(VEN_LE).T) - .20, np.interp(vs, *np.array(VEN_TE).T) - y - .13)
    c.put(T(T_VENT) & (d < 0), EDGE)
    c.put(T(T_VENT) & (abs(d) < .014), INK)
    # inlet lips, the strake's edge, the beams' ends, the housings' hot ends
    along = np.where(nz > .3, np.interp(ax, (LIP_TI.x, LIP_TO.x), (LIP_TI.y, LIP_TO.y)), np.where(nz < -.75, np.interp(ax, (LIP_BI.x, LIP_BO.x), (LIP_BI.y, LIP_BO.y)),
                                                                                                        np.interp(z, (LIP_BO.z, LIP_TO.z), (LIP_BO.y, LIP_TO.y))))
    lip = T(T_BODY) & (y < -2.5) & (ax > .5)
    c.put(T(T_BODY) & light & (nz > -.75), .93)
    band(lip, y - along, .30)
    c.put(T(T_LIP), EDGE)
    side_x = np.interp(y, BODY_YS, [body_half(t)[3][0] for t in BODY_YS])
    st = np.interp(y, (-1.2, 1.5), (.02, .42))
    k = T(T_BODY) & camo & (nz > .05) & (y > -1.2) & (y < 1.6)
    c.put(k & (side_x - ax < st), EDGE)
    c.put(k & (abs(side_x - ax - st) < .016), INK)
    k = T(T_BOOM) & (y + .35 * (ax - 1.95) > 9.46)
    c.put(k, EDGE)
    c.put(T(T_BOOM) & (abs(y + .35 * (ax - 1.95) - 9.46) < .017), INK)
    nac = T(T_NAC)
    wob = .06 * np.sign(np.sin(np.arctan2(z - ENG.z, ax - ENG.x) * 8))
    c.put(nac & (y + wob > 8.02), ANTH * 1.75)
    c.put(nac & (y > 8.34), ANTH * 1.25)
    c.put(nac & (abs(y - 8.34) < .016), INK)
    c.put(nac & (abs(y - 8.40) < .014), warm("#8C949C"))

    # ---- panel lines on the back
    back = body & top & T(T_NOSE, T_BODY)
    b = c.v(back, ax, y)
    for p, q_ in (((0, -8.05), (2, -8.05)), ((0, -7.40), (.9, -7.40))):
        b.seg(p, q_, .036)
        b.seg((p[0], p[1] + .036), (q_[0], q_[1] + .036), .022, 1.35)
    for at in (-3.30, -1.15, 2.05):
        b.seg((0, at), (.40, at), .030)
        b.seg((0, at + .03), (.40, at + .03), .018, 1.30)
    b.seg((.40, -3.30), (.36, -.5), .030)
    b.seg((.36, -.5), (.25, 2.05), .030)
    # saw-toothed panels: shelves beside the spine, behind the cockpit, over the engines
    for pts in (door(.88, 1.22, -2.95, -1.25, .16, 2), door(.50, 1.05, .85, 2.35, .16, 3), [(.95, 2.75)] + saw(.95, 1.70, 2.75, -.18, 2)[1:] + [(1.70, 4.2), (.95, 4.2)]):
        c.poly(c.v(body & top & T(T_BODY), ax, y), pts, .030)
        c.poly(c.v(body & top & T(T_BODY), ax + .028, y - .028), pts, .016, 1.32)
    # the dark plate between the engines with its vents, as in the photo
    hump = [(0, 4.05), (.30, 3.82), (.62, 4.25), (.50, 5.9), (.34, 6.7), (0, 6.95)]
    k = c.v(body & top & T(T_BODY, T_NAC), ax, y)
    i = k.i[inside(k.u, k.v, hump)]
    c.rgb[i] = DARK_G * .80
    c.base[i] = DARK_G * .80
    for a, b_ in zip(hump, hump[1:]):
        k.seg(a, b_, .034)
        k.seg((a[0] + .03, a[1] - .02), (b_[0] + .03, b_[1] - .02), .018, 1.4)
    for at in (4.55, 4.75, 4.95, 5.15):
        k.rect(.10, .40, at, at + .07, INK)
        k.rect(.11, .39, at + .05, at + .066, 2.0)
    for at in (5.55, 6.15):
        k.seg((0, at), (.44, at), .026)
    rivets(k, [(.24, t) for t in (5.7, 5.85, 6.0, 6.3, 6.45)], .022)
    # flare and chaff dispensers: louvres on the shoulders
    for x0, y0 in ((1.02, 4.45), (1.02, 5.15)):
        k = c.v(body & top, ax, y)
        k.rect(x0, x0 + .30, y0, y0 + .52, DARK_G * .62)
        for j in range(4):
            k.rect(x0 + .03 + .0675 * j, x0 + .03 + .0675 * j + .042, y0 + .05, y0 + .24, INK)
            k.rect(x0 + .03 + .0675 * j, x0 + .03 + .0675 * j + .042, y0 + .28, y0 + .47, INK)
        k.frame(x0, x0 + .30, y0, y0 + .52, .028)
        k.frame(x0 + .022, x0 + .278, y0 + .022, y0 + .498, .012, 1.9)
    # housings: rings with rivets
    k = c.v(nac & camo, ax, y)
    for at in (6.35, 7.62):
        k.put(abs(k.v - at) < .015, INK)
        k.put(abs(k.v - at - .030) < .010, 1.35)
        rivets(k, [(t, at - .07) for t in np.arange(.30, 1.10, .13)], .022)
    c.put(nac & light & ((abs(y - 6.35) < .015) | (abs(y - 7.62) < .015)), INK)
    # small light plates and a marking or two on the back (as in the photo), the refuelling door on the right side only
    k = c.v(back & (x * 1.0 > -9), ax, y)
    for u0, u1, v0, v1 in ((.10, .26, -3.02, -2.62), (.12, .24, -.95, -.70)):
        k.rect(u0, u1, v0, v1, EDGE)
        k.frame(u0, u1, v0, v1, .024)
    c.poly(c.v(back & (x < 0), ax, y), [(.56, -2.6), (.74, -2.35), (.74, -1.85), (.56, -1.6)], .028)
    # the nose: facet lines, a light highlight along the crest
    k = c.v(T(T_NOSE) & camo & (y < -7.5), ax, y)
    k.put((abs(k.u - .05 * (k.v + 10.2)) < .016) & (k.v > -9.9) & (k.v < -7.62) & (np.mod(k.v, .9) < .74), 1.55, .9)
    k.seg((.36, -7.95), (.46, -7.55), .026)
    k.rect(.30, .42, -7.36, -7.14, 1.0)
    for pts in ([(.40, -7.28), (.62, -7.10), (.62, -6.72), (.44, -6.66)], [(.66, -5.9), (.80, -5.9), (.82, -5.1), (.70, -5.1)]):
        c.poly(c.v(T(T_NOSE) & camo & (nz > .1), ax, y), pts, .026)
    rivets(c.v(T(T_NOSE) & camo, ax, y), [(.30 + .04 * j, -7.98 + .0 * j) for j in range(0, 5)], .018)
    # wings: leading flap's joints, spars, rivets, the pin's plate
    k = c.v(T(T_WING) & (nz > .2) & (front > 0) & (rear > 0) & (tip > 0), ax, y)
    for x0 in (3.20, 4.80):
        a = line(WING_LE, x0) if x0 > 6.3 else wing_le(x0)
        k.seg((x0, a), (x0, line(WING_TE, x0) - 1.75), .026)
    k.seg((2.35, 4.35), (6.10, 6.65), .026)
    k.seg((2.35, 6.45), (6.10, 6.95), .026)
    k.seg((2.37, 6.48), (6.12, 6.98), .014, 1.3)
    rivets(k, [(2.5 + .24 * j, 4.45 + .24 * j * .613 + .09) for j in range(14)], .020)
    rivets(k, [(2.5 + .30 * j, 6.40 + .30 * j * .133) for j in range(12)], .020)
    c.poly(k, door(3.45, 4.45, 5.75, 6.20, .12, 2), .024)
    k.frame(5.05, 5.45, 6.30, 6.55, .024)
    # gaps of the flaps
    for sel in (T(T_WING) & (nz > .2), T(T_WING) & (nz < -.2)):
        k = c.v(sel & (tip > 0), ax, y)
        for x0, x1 in ((2.62, 4.20), (4.40, 6.12)):
            a, b_ = (wing_pt(t, w_, 1).y for t, w_ in ((x0, .80), (x1, .74)))
            c.poly(k, [(x0, a), (x1, b_), (x1, line(WING_TE, x1)), (x0, line(WING_TE, x0))], .036)
    # canards and fins: pin plates, panel, rivets
    k = c.v(can & (c.mat != DARK), ax, y)
    k.ring(1.78, CAN.y, .16, .026)
    for j in range(6):
        k.bolt(1.78 + .11 * math.cos(j * 1.047), CAN.y + .11 * math.sin(j * 1.047), .018)
    k.seg((1.62, -2.95), (1.62, -1.22), .024)
    k.seg((1.62, -1.75), (2.60, -.95), .024)
    k = c.v(fin & (c.mat != DARK), y, s)
    k.seg((7.6, .30), (9.45, .30), .028)
    k.seg((7.6, .33), (9.45, .33), .014, 1.3)
    k.seg((8.10, .30), (8.95, 1.55), .022)
    k.ring(RUD.y, .16, .085, .022)
    rivets(k, [(7.85 + .17 * j, .22) for j in range(9)], .018)
    rivets(k, [(8.62 + .10 * j, 1.86 + .0 * j) for j in range(9)], .016)
    stub = c.v(T(T_STUB), y, ax)
    for at in (7.0, 8.0, 9.0):
        stub.put(abs(stub.u - at) < .014, INK)
    boom = c.v(T(T_BOOM) & camo, ax, y)
    for at in (7.1, 8.75):
        boom.put(abs(boom.v - at) < .014, INK)

    # ---- the belly: nose gear doors, the main bay, side bays, main gear doors, seams of the nose
    fl = c.v(low & T(T_NOSE, T_BODY), ax, y)
    L = low & T(T_NOSE, T_BODY)
    fl.put(abs(fl.v + 8.05) < .018, INK)
    panel(c, L, ax, y, door(0, .30, -6.05, -4.35, .14, 1), trim=.05)
    panel(c, L, ax, y, door(0, .74, -2.15, 3.05, .24, 3), trim=.10)
    panel(c, L & (nz < -.5), ax, y, [(.86, 2.2)] + saw(.86, 1.22, 2.2, -.16, 1)[1:] + [(1.22, 4.75)] + saw(1.22, .80, 4.75, .16, 1)[1:], trim=.05)
    fl.put((ax[fl.i] < .016) & (fl.v > -6.2) & (fl.v < -4.2), INK)
    fl.put((ax[fl.i] < .018) & (fl.v > -2.4) & (fl.v < 3.3), INK)
    for at in (-.45, 1.25):
        fl.seg((0, at), (.74, at), .026)
        rivets(fl, [(t, at + o_) for t in (.12, .30, .48, .62) for o_ in (-.10, .10)], .024)
    fl.seg((0, 3.75), (.95, 3.75), .030)
    fl.seg((0, 5.2), (1.1, 5.2), .030)
    for at in (3.95, 4.95):
        rivets(fl, [(t, at) for t in np.arange(.10, .75, .13)], .022)
    for a, b_, c_, d_ in ((.30, .56, 4.12, 4.75), (.12, .34, -3.35, -2.75)):
        fl.frame(a, b_, c_, d_, .028)
        for j in range(4):
            t = c_ + (d_ - c_) * (j + .5) / 4
            fl.seg((a + .05, t), (b_ - .05, t), .030)
    rivets(fl, [(.10 + .08 * j, -7.92) for j in range(3)], .020)
    # flanks of the nose and the side bays
    k = c.v(flank & T(T_NOSE), y, z)
    k.put(abs(k.u + 8.05) < .018, INK)
    for pts in ([(-7.05, -.42), (-6.55, -.38), (-6.55, -.10), (-7.05, -.12)], [(-6.2, -.60), (-5.55, -.60), (-5.55, -.28), (-6.2, -.28)]):
        c.poly(k, pts, .026)
        rivets(k, [(sum(p[0] for p in pts) / 4 + dx, sum(p[1] for p in pts) / 4) for dx in (-.16, 0, .16)], .020)
    for at in (-7.22, -5.35):
        k.put(abs(k.u - at) < .013, INK)
    sb = [(-2.25, -.42), (-2.45, -.29), (-2.25, -.16), (-2.45, -.03), (-2.25, .10), (.95, .10), (1.15, -.03), (.95, -.16), (1.15, -.29), (.95, -.42)]
    panel(c, flank & T(T_BODY), y, z, sb, trim=.06, tone=.90)
    k = c.v(flank & T(T_BODY), y, z)
    k.seg((-.65, -.42), (-.65, .10), .024)
    rivets(k, [(-2.0 + .30 * j, -.33) for j in range(10)], .020)
    rivets(k, [(-2.0 + .30 * j, .02) for j in range(10)], .020)
    for at in (1.75, 2.9, 4.3):
        k.put(abs(k.u - at) < .014, INK)
    k.frame(-3.75, -3.15, -.28, .02, .026)
    rivets(k, [(-3.67, -.20), (-3.23, -.20), (-3.67, -.06), (-3.23, -.06)], .020)
    # under the wings and canards
    k = c.v(wu & (front > 0) & (rear > 0), ax, y)
    k.seg((2.35, 4.60), (6.10, 6.75), .026)
    for x0 in (3.05, 4.75):
        k.seg((x0, wing_le(x0)), (x0, 6.2), .026)
    rivets(k, [(2.5 + .30 * j, 4.80 + .30 * j * .573) for j in range(12)], .020)
    c.poly(k, door(3.4, 4.4, 5.6, 6.1, .12, 2), .024)
    # louvres: slats
    for fi, t, d, a, b_ in c.face_frames(T_LOUVRE):
        yy = c.P[t, 1]
        r = np.mod(yy, .085) / .085
        c.rgb[t] = ANTH * .8
        c.rgb[t[r > .45]] = ANTH * 1.7
        c.rgb[t[r > .82]] = warm("#8C949C")
        c.rgb[t[d < .018]] = INK
    # the duct: darker inwards; the bump: light with a hard shadow
    k = np.flatnonzero(T(T_DUCT) | ((T(T_NOSE, T_BUMP)) & (y > -3.75) & (z < .32) & (ax > .40) & light & (nz > -.9) & (y < -2.2)))
    c.rgb[k] = np.where((y[k] > -3.15)[:, None], ANTH * .45, ANTH * .85)
    k = T(T_BUMP) & (y <= -3.75)
    c.put(k & (nz < -.35), .80)
    c.put(k & (nz > .30), 1.10)
    c.put(k & (abs(y + 3.79) < .03), INK)
    # fictional type mark on the fins' outer sides: each side in its own texels, read from outside
    for sg in (1, -1):
        k = fin & (x * sg > 0) & (c.FN @ np.array((sg * ACROSS.x, 0, ACROSS.z)) > .7)
        u = y * sg
        h = .27
        w = h * text.shape[1] / text.shape[0]
        c.v(k, u, s).stamp(text, 8.95 * sg - w / 2, 8.95 * sg + w / 2, .84, .84 + h, EDGE)
    c.ch[T(T_BODY, T_NOSE) & (nz < -.30)] = 0  # (no glints underneath)
    c.edges(ink=.030, pale=.026, rough=1.1, glint=1.38, skip=(T_DUCT,), chamfer=.80)
    c.shade(far=.50, dark=.76, pitch=.20, deep=.24, near=.30)
    return c.image()


# ---------------------------------------------------------------- the small things: 512 px
def details(objs, ao):
    def cut(a, b):
        if a[2] < -50:
            return all(abs(abs(math.atan2(p[2] + 60, p[0])) - ST) < .004 for p in (a, b))
        return abs(a[0]) < 1e-3 and abs(b[0]) < 1e-3
    c = Paint(objs, ao, KIT_COLORS, cut=cut, plain=(K_GLASS, K_HUD, K_MFD, K_EOTS))
    x, y, z = c.P.T
    T = lambda *t: np.isin(c.tag, t)  # noqa: E731
    c.coat(up=1.22, down=.66, top=.55, low=-.35)
    alpha = np.ones(len(x))
    # ---- nozzle petals: glints, gaps, rivets, heat
    zz = z + 60
    r, a = np.hypot(x, zz), np.arctan2(zz, x) / ST  # a: -1..1 across the petal
    pet = T(K_PETAL)
    side = np.where(a > 0, 1.12, .84)
    c.rgb[pet] = np.clip(c.base[pet] * side[pet][:, None], 0, 1)
    c.base[pet] = c.rgb[pet]
    c.put(pet & (y > .93), kit.mix(KIT_COLORS[METAL], hexc("#6A5A4A"), .42))
    c.put(pet & (y > 1.10), kit.mix(KIT_COLORS[METAL], hexc("#4C5C86"), .40))
    c.put(pet & (y > 1.10) & (a > 0), kit.mix(KIT_COLORS[METAL], hexc("#4C5C86"), .40) * 1.25)
    c.put(pet & (abs(y - .93) < .010), INK)
    c.put(pet & (abs(y - 1.10) < .010), INK)
    c.put(pet & (abs(a - .40) < .07) & (np.mod(y, .46) < .38), warm("#8C949C"))
    c.put(pet & (abs(a) > .80), INK)
    c.put(pet & (abs(a) > .66) & (abs(a) < .74) & (a > 0), warm("#8C949C"), .7)
    for at in (.30, .48, .68, .84):
        d = np.hypot(y - at, (a + .12) * ST * r)
        c.put(pet & (d < .024), INK)
        c.put(pet & (np.hypot(y - at + .004, (a + .12) * ST * r - .005) < .011), warm("#A0A8B0"))
    ring = T(K_RING)
    c.put(ring & (abs(y - .105) < .013), INK)
    c.put(ring & (y > .12) & (y < .15), 1.45)
    d = np.hypot(y - .07, (np.mod(a + 1, 1) - .5) * ST * r)
    c.put(ring & (d < .020), INK)
    inn = T(K_IN)
    c.put(inn & (abs(a) > .84), INK)
    c.put(inn & (abs(a) < .10) & (y > .80), 1.9)
    glow = hexc("#7FD4FF")
    for at in (.06, .20, .675, .97):
        for w, k_ in ((.15, .22), (.09, .35), (.05, .55)):
            c.put(inn & (abs(y - at) < w), glow * .9, k_)
    cone = T(K_CONE)
    for at in (.14, .24):
        c.put(cone & (abs(y - at) < .010), INK)
    c.put(cone & (y < .10), glow, .5)
    c.put(cone & (a > 0) & (y > .1), 1.2)
    # ---- cockpit
    tub, pan, seat = T(K_TUB), T(K_PANEL), T(K_SEAT)
    cp = c.ob == c.name.index("Cockpit")
    c.put(tub & (abs(np.mod(y, .52) - .26) < .010) & (abs(c.FN[:, 0]) > .5), INK)
    c.put(tub & (abs(z + .02) < .010), 1.6)
    for fi, t, d, u, v in c.face_frames(K_SEAT):
        if c.fch[fi] or len(t) < 200:
            continue
        c.put(t[(d > .030) & (d < .042)], INK)
        c.put(t[(d > .045) & (d < .058)], 1.45)
    strap = seat & (c.FN[:, 1] < -.5) & (z < .62)
    c.put(strap & (abs(abs(x) - .12) < .035), hexc("#5E5238"))
    c.put(strap & (abs(abs(abs(x) - .12) - .035) < .008), INK)
    c.put(strap & (abs(z - .12) < .045) & (abs(x) < .06), warm("#8C949C"))
    c.put(T(K_HANDLE) & (np.mod(x + z * .8, .05) < .025), hexc("#D9A91C"))
    c.put(T(K_HANDLE) & (np.mod(x + z * .8, .05) >= .025), INK)
    top = pan & (c.FN[:, 2] > .8) & (abs(x) > .33) & (z < .3)
    for yy in np.arange(-5.2, -4.8, .10):
        for xx in (.37, .42, .47):
            d = np.hypot(abs(x) - xx, y - yy)
            c.put(top & (d < .020), INK)
            c.put(top & (d < .012), hexc("#8FE3B0") if (round(yy * 10) + round(xx * 100)) % 3 == 0 else warm("#8C949C"))
    for fi, t, d, u, v in c.face_frames(K_MFD):
        navy, cy = hexc("#0C1E34"), hexc("#49C4E8")
        c.rgb[t] = navy
        c.rgb[t[v > .25]] = hexc("#12385A")
        g = (abs(np.mod(u * 4.6, 1) - .5) < .03) | (abs(np.mod(v * 2.2, 1) - .5) < .04)
        c.rgb[t[g]] = hexc("#1F4F73")
        c.rgb[t[(abs(v - .25 + .0 * u) < .04) & (abs(u) < .30)]] = cy
        for R in (.22, .40):
            rr = np.hypot((u + .62) * 1.0, v * .44)
            c.rgb[t[abs(rr - R * .8) < .018]] = cy
        c.rgb[t[(abs((u + .62) - v * .22) < .018) & (v > 0) & (v < .7)]] = hexc("#8FF0B8")
        c.rgb[t[(abs(u - .40) < .012) & (abs(v) < .8)]] = cy
        for j in range(4):
            w_ = (.46, .30, .40, .22)[j]
            c.rgb[t[(abs(v - .55 + j * .36) < .07) & (u > .48) & (u < .48 + w_)]] = (hexc("#8FF0B8"), cy, hexc("#F0B23A"), cy)[j]
        c.rgb[t[d < .020]] = lift(KIT_COLORS[FRAME], 1.5)
        c.rgb[t[d < .008]] = INK
    # ---- frame, probes, optics
    fr = T(K_FRAME)
    c.put(fr & (np.mod(y, .24) < .022) & (z < .75) & (abs(c.FN[:, 0]) > .3), INK)
    for fi, t, d, u, v in c.face_frames(K_FRAME):
        if c.FN[t[0]][2] > .1 and len(t) > 40:
            c.put(t[abs(v) < .10], 1.5, .0)
    c.put(T(K_PROBE) & (c.mat == STEEL) & (y < -8.75), INK)
    for fi, t, d, u, v in c.face_frames(K_EOTS):
        big = len(t) > 150
        c.rgb[t] = SAPPH[0]
        c.rgb[t[v > -.35]] = SAPPH[1]
        c.rgb[t[v > .30]] = SAPPH[2]
        g = u * .8 - v * .55
        c.rgb[t[(abs(g) < .14)]] = SAPPH[3]
        c.rgb[t[(abs(g + .02) < .055)]] = PAPER
        rim = .022 if big else .016
        c.rgb[t[d < rim]] = KIT_COLORS[STEEL]
        c.rgb[t[abs(d - rim) < .008]] = INK
        c.rgb[t[d < .008]] = INK
    # ---- the canopy: gold over smoky blue, hard white reflections; its alpha
    gl = T(K_GLASS)
    x0 = np.interp(y, [q[0] for q in SILL], [q[1] for q in SILL])
    z0, z1 = np.interp(y, [q[0] for q in SILL], [q[2] for q in SILL]), np.interp(y, *np.array(CREST).T)
    h = np.clip((z - z0) / np.maximum(z1 - z0, 1e-3), 0, 1)
    col = np.where((h > .86)[:, None], hexc("#C2AC6E"), np.where((h > .66)[:, None], hexc("#7F8A86"), np.where((h > .30)[:, None], hexc("#42718E"), hexc("#274B68"))))
    al = np.where(h > .86, .44, np.where(h > .66, .42, np.where(h > .30, .50, .58)))
    c.rgb[gl], alpha[gl] = col[gl], al[gl]
    d = y * 1.0 + h * .62
    for at, w in ((-5.98, .13), (-5.72, .035), (-4.55, .10), (-4.34, .03)):
        k = gl & (abs(d - at) < w) & (h > .20) & (h < .92)
        c.rgb[k], alpha[k] = PAPER, .86
    k = gl & (h < .27) & (np.abs(np.abs(d + 5.6) - .9) < .12)
    c.rgb[k], alpha[k] = hexc("#7FB4CC"), .66
    hud = T(K_HUD)
    c.rgb[hud], alpha[hud] = hexc("#5FB0A0"), .30
    for fi, t, d, u, v in c.face_frames(K_HUD):
        g = (abs(np.hypot(u, v) - .42) < .06) | ((abs(v) < .05) & (abs(u) > .55)) | ((abs(u) < .05) & (abs(v) < .16))
        c.rgb[t[g]], alpha[t[g]] = hexc("#8FF7B0"), .95
        c.rgb[t[d < .010]], alpha[t[d < .010]] = KIT_COLORS[STEEL], .9
    calm = gl | hud
    keep = c.rgb[calm].copy()
    c.edges(ink=.012, pale=.010, rough=3.0, glint=1.6, chamfer=.7)
    c.shade(far=.46, dark=.74, pitch=.07, deep=.28, near=.26)
    c.rgb[calm] = keep
    del cp, r, x0
    return c.image_alpha(alpha)


# ---------------------------------------------------------------- UVs, baking, both atlases
def scaler(bvh, boost, seen=True):
    """An island's size: what hides or looks down gets fewer texels."""
    def k(o, isl):
        lm, lt = (o.data.attributes[a].data for a in ("Mat", "Tag"))
        area = sum(f.calc_area() for f in isl)
        down = sum(f.calc_area() for f in isl if f.normal.z < -.5) / max(area, 1e-9)
        tags = {lt[f.index].value for f in isl}
        s = boost.get(o.name, 1.0) * max([{K_MFD: 1.9, K_EOTS: 1.3, K_HUD: 1.5}.get(t, 1.0) for t in tags], default=1)
        if seen:
            see = sum(openness(f.calc_center_median() + o.location, f.normal, bvh) * f.calc_area() for f in isl) / max(area, 1e-9)
            s *= .40 + .60 * min(max((see - .10) / .40, 0), 1)
        return s * (.80 if down > .7 and seen else 1.0) * (.55 if all(lm[f.index].value == DARK for f in isl) and o.name.startswith("T_") else 1.0)
    return k


def short_text(s):
    """text_mask cuts what is taller than a quarter of its width: written twice, the first one kept."""
    m = text_mask(s + "    " + s)
    full = m.max(0) > 0.5
    run, best, end = 0, 0, 0
    for i, f in enumerate(full):
        run = 0 if f else run + 1
        if run > best:
            best, end = run, i
    return m[:, :end - best + 1]


def paint_all(here, half, T, full, work):
    text = short_text("X-20")
    for o in work.objects:
        o.hide_set(False)
    air_t = list(T.values())
    for k in ("Body", "Canard", "Rudder"):
        bpy.data.objects.remove(half.pop(k))
    half["Petal"].location = (0, 0, -60)  # (out of everything's shade)
    half["Neon"].location = (0, 0, -90)
    bpy.context.view_layer.update()
    bvh = BVHTree.FromPolygons(*joined(air_t))
    kit.unwrap(air_t, scaler(bvh, {"T_Canard": 1.0, "T_Rudder": 1.0}), margin=.0022)
    air = {k: full(k, t, work) for k, t in T.items()}
    for t in air_t:
        bpy.data.objects.remove(t)
    kit_objs = [half[k] for k in ("Cockpit", "HUD", "Frame", "Glass", "Petal", "Details")]
    kit.unwrap(kit_objs, scaler(bvh, {"Glass": .62, "Frame": .9, "Petal": 1.0, "Cockpit": .95, "Details": 1.05}, seen=False), margin=.004)
    rest = [half[k] for k in ("Cockpit", "Details", "Frame")]
    img = save_image(os.path.join(here, "Tex_Jet_Airframe.png"), airframe(list(air.values()), bake_ao(list(air.values()), rest, "AO_Air", (.10, 1.1)), text))
    for j in range(1, N):  # the petal's neighbours, for its shadows
        o = bpy.data.objects.new(f"PetalTwin{j}", half["Petal"].data.copy())
        o.location = half["Petal"].location
        o.rotation_euler.y = 2 * ST * j
        work.objects.link(o)
    bpy.context.view_layer.update()
    k2pl_paint.SIZE = 512
    twins = [o for o in work.objects if o.name.startswith("PetalTwin")]
    occ = list(air.values()) + twins
    ao = bake_ao([o for o in kit_objs if o.name not in ("Glass", "HUD")], occ, "AO_Kit", (.035, .30))
    dimg = save_image(os.path.join(here, "Tex_Jet_Details.png"), details(kit_objs, ao))
    k2pl_paint.SIZE = 1024
    for o in twins:
        bpy.data.objects.remove(o)
    half["Petal"].location = half["Neon"].location = (0, 0, 0)
    for o in kit_objs:
        o.data.materials.clear()
    for o in air.values():
        o.data.materials.clear()
    m = {"air": material("Mat_Jet_Airframe", img=img), "kit": material("Mat_Jet_Details", img=dimg), "glass": material("Mat_Jet_Glass", img=dimg, cull=False)}
    nt = m["glass"].node_tree
    tex, bsdf = (next(n for n in nt.nodes if n.type == t) for t in ("TEX_IMAGE", "BSDF_PRINCIPLED"))
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    m["glass"].surface_render_method = "BLENDED"
    return m, air
