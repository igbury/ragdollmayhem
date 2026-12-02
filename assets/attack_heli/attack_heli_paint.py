# The attack helicopter's textures, on the K2PL tank's painter (comic/kit.py): every texel knows its 3D point, normal and
# face, so panel lines, rivets, soot and stripes are drawn in metres. Mirrored halves share their texels (x >= 0 is painted).
import math

import numpy as np

from attack_heli_model import *  # noqa: F403  (first: it sets the path to the kit)
import kit  # noqa: E402
import k2pl_paint  # noqa: E402
from k2pl_paint import View, bake_ao, lift, material, noise3, openness, save_image, text_mask  # noqa: F401
from megadozer_paint import Paint as DozerPaint

INK, YELLOW, WHITE = kit.INK, hexc("#E2AC1C"), hexc("#EEF3EE")
SOOT, LIT, PALE = hexc("#1E2018"), hexc("#6E6F50"), hexc("#B9B49C")
BLUES = hexc("#12304E"), hexc("#1C4A7C"), hexc("#2F74B4")


class Paint(kit.Paint):
    faces_of = DozerPaint.faces_of

    def coat(self):
        """Olive in three flat tones (the one underneath is the brief's cooler shade), the rest by factors."""
        self.FN = np.array([o.data.polygons[i].normal[:] for o, i in self.faces])[self.fid]
        z, oli = self.N[:, 2], self.mat == OLI
        self.rgb = np.array(self.colors)[self.mat]
        self.rgb *= np.where(self.calm, 1.0, np.where(z > 0.55, 1.35, np.where(z < -0.28, 0.66, 1.0)))[:, None]
        self.rgb[oli] = np.where((z > 0.55)[:, None], LIT, np.where((z < -0.28)[:, None], SHADE, OLIVE))[oli]
        self.rgb = np.clip(self.rgb, 0, 1)
        self.base = self.rgb.copy()

    # ---- lines in metres
    def seam(self, sel, ax, at, lo=-99, hi=99, w=0.016, along=None):
        """Ink where the coordinate `ax` is `at`, a pale line beside it; between lo and hi on the axis `along`."""
        along = (2 if ax == 1 else 1) if along is None else along
        t = np.sqrt(np.maximum(1 - self.FN[:, ax] ** 2, 0.05))
        d = (self.P[:, ax] - at) / t
        k = sel & (self.P[:, along] > lo) & (self.P[:, along] < hi) & (abs(self.FN[:, ax]) < 0.9)
        self.put(k & (abs(d - w * 0.95) < w * 0.42), 1.30, 0.8)
        self.put(k & (abs(d) < w / 2), INK)

    def rivets(self, sel, ax, at, pitch=0.14, r=0.0135, lo=-99, hi=99):
        """A row of rivets along the line where the coordinate `ax` is `at`."""
        n, p = self.FN, self.P
        t = np.sqrt(np.maximum(1 - n[:, ax] ** 2, 0.05))
        if ax == 1:
            side = abs(n[:, 0]) > abs(n[:, 2])
            s = np.where(side, p[:, 2] / np.sqrt(np.maximum(1 - n[:, 2] ** 2, 0.1)), p[:, 0] / np.sqrt(np.maximum(1 - n[:, 0] ** 2, 0.1)))
            o = p[:, 2]
        else:
            s = p[:, 1] / np.sqrt(np.maximum(1 - n[:, 1] ** 2, 0.1))
            o = p[:, 1]
        a, b = (p[:, ax] - at) / t, np.mod(s, pitch) - pitch / 2
        k = sel & (o > lo) & (o < hi) & (abs(n[:, ax]) < 0.9)
        self.put(k & (a ** 2 + b ** 2 < r * r), INK, 0.85)
        g = k & ((a + r * 0.1) ** 2 + (b - r * 0.25) ** 2 < (r * 0.5) ** 2)
        self.rgb[g] = np.clip(self.base[g] * 1.5 + 0.04, 0, 1)

    def hatch(self, sel, y0, y1, z0, z1, latch=True):
        """A service door on a side: a frame, rivets in its corners, a latch."""
        v = View(self, sel & (abs(self.FN[:, 0]) > 0.45), self.P[:, 1], self.P[:, 2])
        v.frame(y0 + .012, y1 + .012, z0 - .012, z1 - .012, 0.008, 1.32)
        v.frame(y0, y1, z0, z1, 0.015, INK)
        m = 0.038
        for y in (y0 + m, y1 - m):
            for z in (z0 + m, z1 - m):
                v.bolt(y, z, 0.013)
        if latch:
            c = (y0 + y1) / 2
            v.rect(c - .04, c + .04, z0 + .035, z0 + .065, INK)
            v.rect(c - .03, c + .03, z0 + .045, z0 + .056, 1.9)

    def slats(self, tag, col, pitch=0.06):
        for fi, t, u, v, w, h, sq in self.faces_of(tag):
            r = np.mod(v + h / 2, pitch) / pitch
            self.put(t, lift(col, 0.55))
            self.put(t[r > 0.40], lift(col, 1.1))
            self.put(t[r > 0.80], lift(col, 1.9))
            self.put(t[r < 0.18], INK)
            self.put(t[np.minimum(w / 2 - abs(u), h / 2 - abs(v)) < 0.016], INK)

    def lenses(self):
        """Deep blue optics: hard steps and a sharp white stroke."""
        for fi, t, u, v, w, h, sq in self.faces_of(T_LENS):
            if self.fmat[fi] != LENS or not sq:
                continue
            b, d = (v + h / 2) / h, (u - v * 0.45) / max(w, h)
            col = np.where((b > 0.60)[:, None], BLUES[2], np.where((b > 0.28)[:, None], BLUES[1], BLUES[0]))
            col[abs(d + 0.05) < 0.085] = WHITE
            col[abs(d - 0.16) < 0.03] = WHITE
            col[np.minimum(w / 2 - abs(u), h / 2 - abs(v)) < 0.011] = INK
            self.rgb[t] = col

    def stencil(self, k, u, v, mask, u0, v0, h, col):
        """The mask, h high, with its lower left corner at (u0, v0), on the texels k with flat coordinates u, v."""
        w = h * mask.shape[1] / mask.shape[0]
        a, b = (u - u0) / w * mask.shape[1], (v - v0) / h * mask.shape[0]
        ok = (a >= 0) & (a < mask.shape[1]) & (b >= 0) & (b < mask.shape[0])
        q = np.zeros(len(k))
        q[ok] = mask[b[ok].astype(int), a[ok].astype(int)]
        self.rgb[k] += (col - self.rgb[k]) * q[:, None]
        return w


def fix_chamfers(objs):
    """A sunken panel's slanting rim or a whole sloping plate is no chamfer."""
    for o in objs:
        at = o.data.attributes["Chamfer"].data
        for p in o.data.polygons:
            vs = [o.data.vertices[i].co for i in p.vertices]
            if at[p.index].value and p.area > 0.078 * max((vs[i] - vs[i - 1]).length for i in range(len(vs))):
                at[p.index].value = 0


def scaler(bvh, boost):
    """UV scale of an island: smaller where it is hidden, dark or underneath."""
    def k(o, isl):
        lm, lt = (o.data.attributes[a].data for a in ("Mat", "Tag"))
        area = sum(f.calc_area() for f in isl)
        down = sum(f.calc_area() for f in isl if f.normal.z < -0.6) / max(area, 1e-9)
        s = boost.get(o.name, 1.0)
        tags = {lt[f.index].value for f in isl}
        by = {T_TEXT: 1.5, T_LENS: 1.7, T_MFD: 1.8, T_TUBES: 1.9, T_FRAME: 1.0, T_BLADE: 0.75, T_STAB: 0.85}
        s *= max([by[t] for t in tags if t in by], default=1.0)
        if o.name.startswith("w_") or tags & {T_TEXT, T_LENS, T_MFD, T_TUBES, T_EXH}:
            return s
        if o.name not in ("Blade", "TBlade", "Arm", "Hub", "THub"):
            see = sum(openness(f.calc_center_median() + o.location, f.normal, bvh) * f.calc_area() for f in isl) / max(area, 1e-9)
            s *= 0.35 + 0.65 * min(max((see - 0.12) / 0.40, 0), 1)
        return s * (0.55 if down > 0.7 else 1.0) * (0.6 if all(lm[f.index].value == DARK for f in isl) else 1.0)
    return k


def soot(c, parts):
    """One graphic smear with torn ends behind the suppressors: (texels, y from, y to, z, half height)."""
    x, y, z = c.P.T
    n = noise3(np.stack([y * .3, z * 9, x * 3], 1), 81)
    for m, y0, y1, z0, h in parts:
        t = np.clip((y - y0) / (y1 - y0), 0, 1)
        q = m & (h * (1 - t) + .16 * n - abs(z - z0 + t * .12) > 0) & (y - y1 < n * .5)
        c.rgb[q] = c.rgb[q] * .25 + SOOT * .75
        c.rgb[q & (np.mod(z * 12 + n * .8, 1) < .22)] = SOOT * .72


def paint_fuselage(c):
    x, y, z = c.P.T
    T = lambda *t: np.isin(c.tag, t)  # noqa: E731
    body, dog, efab, nac, boom = T(T_BODY) & (c.mat == OLI), T(T_DOG), T(T_EFAB, T_DOOR), T(T_NAC), T(T_BOOM)
    side = abs(c.FN[:, 0]) > 0.35
    # lines round the body and the boom
    low = body & ~((z > 1.86) & (y < -.5))
    for at in (-2.95, -0.95, 0.0, 1.30, 2.40):
        c.seam(low, 1, at)
        c.rivets(low, 1, at - .045)
    c.seam(body & side & (y > .3), 2, 1.52)
    c.rivets(body & side & (y > .3), 2, 1.565)
    c.seam(body & (c.FN[:, 2] < -.5) & (abs(x) < .5), 0, 0.26, along=1)
    c.rivets(body & (c.FN[:, 1] < -.5), 2, 1.40, 0.09)
    for at in (3.55, 4.65, 7.25, 8.30, 8.95):
        c.seam(boom, 1, at)
        c.rivets(boom, 1, at + .045)
        c.rivets(boom, 1, at - .045)
    for at in (5.91, 7.67):
        c.rivets(boom, 1, at)
    c.seam(boom & side & (c.FN[:, 2] > .2), 2, 2.02, hi=6.2)
    c.seam(boom & (abs(c.FN[:, 2]) < .2), 2, 1.56, lo=7.3, hi=9.0)
    c.hatch(boom & (c.FN[:, 2] < .35), 3.72, 4.18, 1.42, 1.74)
    c.hatch(boom & (c.FN[:, 2] < .35), 7.86, 8.14, 1.50, 1.68)
    c.hatch(body, 1.42, 1.98, 1.14, 1.44)
    c.hatch(body, 2.06, 2.36, 1.60, 1.84)
    c.hatch(body, -0.90, -0.66, 1.92, 2.06, False)
    # side pods
    for at in (-3.0, -2.0, -0.95):
        c.seam(efab, 1, at)
        c.rivets(efab & ~T(T_DOOR), 1, at - .045, .11)
        c.rivets(efab & ~T(T_DOOR), 1, at + .045, .11)
    for fi, t, u, v, w, h, sq in c.faces_of(T_DOOR):
        e = np.minimum(w / 2 - abs(u), h / 2 - abs(v))
        c.put(t, 0.90)
        c.put(t[abs(e - 0.03) < 0.007], INK)
        c.put(t[abs(e - 0.043) < 0.005], 1.35, 0.8)
        n = max(2, round(w / 0.16))
        for i in range(n + 1):
            for sv in (-1, 1):
                a, b = -w / 2 + .065 + (w - .13) * i / n, sv * (h / 2 - .065)
                c.put(t[np.hypot(u - a, v - b) < .013], INK)
                c.put(t[np.hypot(u - a + .003, v - b - .003) < .006], 1.7)
        for a in (-.25, .25):
            c.put(t[(abs(u - a * w) < .05) & (abs(v) < .022)], INK)
            c.put(t[(abs(u - a * w) < .038) & (abs(v - .004) < .009)], 1.9)
    v = View(c, efab & (c.FN[:, 0] > .4) & ~T(T_DOOR), y, z)  # a cooling slot behind the doors
    v.rect(.10, .24, 1.30, 1.52, INK)
    for k in range(4):
        v.rect(.115, .225, 1.318 + .048 * k, 1.338 + .048 * k, lift(GRAPHITE, 1.8))
    # cowl
    for at in (0.30, 1.55, 2.40):
        c.seam(dog & (z > 1.9), 1, at)
        c.rivets(dog & (z > 1.9) & (y < 3.5), 1, at + .05)
    c.seam(dog & side, 2, 2.80, lo=-.6, hi=.28)
    c.rivets(dog & side, 2, 2.845, lo=-.55, hi=.25)
    c.hatch(dog & (c.FN[:, 0] > .4), -.52, -.12, 1.98, 2.16)
    c.hatch(dog & (c.FN[:, 0] > .4), .42, 1.0, 2.70, 2.92)
    # nacelle
    r = np.hypot(x - NAC.x, z - NAC.z)
    ang = np.arctan2(z - NAC.z, x - NAC.x)
    for at in (0.66, 1.28, 2.48):
        c.seam(nac, 1, at)
        c.rivets(nac, 1, at + .05, .12)
    c.seam(nac & (c.FN[:, 2] > -.2), 2, NAC.z + .20, lo=.66, hi=1.36)
    v = View(c, nac & (c.N[:, 0] > .3), y, z)
    v.frame(.80, 1.14, 2.22, 2.46, .015)
    v.rect(.88, 1.06, 2.25, 2.275, INK)
    k = np.flatnonzero((T(T_INTAKE) & (c.mat == OLI) & (r > .42)) | (nac & (y < .30)))
    s = np.mod(ang[k] * .46 + y[k] * .7, .12) < .06  # warning stripes round the intake's lip
    b = (y[k] > .07) & (y[k] < .15)
    c.rgb[k[b]] = np.where(s[b][:, None], YELLOW, lift(GRAPHITE, .7))
    c.rgb[k[abs(y[k] - .066) < .007]] = INK
    c.rgb[k[abs(y[k] - .156) < .008]] = INK
    c.put(T(T_INTAKE) & (c.mat == OLI) & (np.hypot(x - NAC.x - .06, z - NAC.z - .07) < .03), 1.8)  # a glint on the dome
    k = np.flatnonzero(T(T_INTAKE) & (c.mat == DARK) & (c.FN[:, 1] < -.5))  # the compressor's blades behind it
    bl = np.mod(ang[k] / (2 * math.pi) * 15 + r[k] * 2, 1)
    c.rgb[k[bl < .45]] = lift(GRAPHITE, 1.25)
    c.rgb[k[bl < .14]] = lift(GRAPHITE, 2.0)
    # suppressor
    supp = T(T_SUPP)
    c.seam(supp, 2, 2.62, lo=1.5, hi=2.9)
    c.rivets(supp, 2, 2.66, .12)
    k = np.flatnonzero(T(T_EXH))
    s = np.mod(z[k] - 2.37 + .0725, .145) / .145
    c.rgb[k] = lift(GRAPHITE, .5)
    c.rgb[k[s > .55]] = lift(GRAPHITE, .95)
    c.rgb[k[s > .9]] = lift(GRAPHITE, 1.8)
    c.slats(T_LOUVRE, GRAPHITE, 0.07)
    soot(c, ((supp & (c.FN[:, 1] > -.4) & (y > 2.2), 2.0, 2.75, 2.37, .5), (nac & (y > 2.0) & (x > 1.3) & (c.FN[:, 1] < .8), 2.0, 3.0, 2.37, .42),
             ((boom | body) & (x > .15) & (y > 2.4), 2.4, 4.95, 2.06, .24), (dog & (y > 2.3), 2.3, 3.75, 2.2, .4)))
    # fin and stabilator
    fin = T(T_FIN)
    for at in (2.30, 3.02):
        c.seam(fin, 2, at, along=1)
    for at in (2.36, 2.24, 2.96, 3.70):
        c.rivets(fin, 2, at, .11)
    lead, trail = y - (8.02 + .50 * (z - 1.70)), (9.28 + .30 * (z - 1.70)) - y
    c.put(fin & (abs(lead - .30) < .008) & (z > 1.9) & (z < 3.6), INK)
    c.put(fin & (abs(trail - .20) < .008) & (z > 1.9) & (z < 3.0), INK)
    stab = T(T_STAB)
    for at in (.42, 1.05, 1.52):
        c.seam(stab, 0, at, along=1)
        c.rivets(stab, 0, at - .05, .13)
    c.seam(stab & (abs(c.FN[:, 2]) > .5), 1, 9.14, along=0, lo=.30)
    for at in np.arange(4.0, 8.2, .62):
        c.seam(T(T_SPINE), 1, at)
    # wings and pylons
    w = T(T_WING)
    for at in (1.10, 1.95):
        c.seam(w, 0, at, along=1)
        c.rivets(w, 0, at + .05, .12)
    c.seam(w & (abs(c.FN[:, 2]) > .5), 1, .92, along=0, hi=2.45)
    v = View(c, T(T_PYLON) & (abs(c.FN[:, 0]) > .6), y, z)
    for a in (.36, .62, .88):
        v.bolt(a, 1.50, .015)
        v.bolt(a, 1.40, .015)
    v.rect(.98, 1.06, 1.42, 1.47, YELLOW)
    # frame screws
    for fi, t, u, vv, ww, h, sq in c.faces_of(T_FRAME):
        m, n = (u, vv) if ww >= h else (vv, u)
        if max(ww, h) > .3 and c.fmat[fi] == GRA:
            c.put(t[(np.mod(m, .13) < .020) & (abs(n) < .010)], lift(GRAPHITE, 2.2))
    # stencils: each side in its own texels
    for s in (1, -1):
        for (y0, y1), mask in zip(TEXTS, c.text):
            k = np.flatnonzero(T(T_TEXT) & (x * s > 0) & (y > y0 - .01) & (y < y1 + .01))
            h = .165
            c.stencil(k, y[k] * s, z[k], mask, (y0 + y1) / 2 * s - h * mask.shape[1] / mask.shape[0] / 2, 1.522, h, lift(SHADE, .55))


def paint_gear(c):
    x, y, z = c.P.T
    T = lambda *t: np.isin(c.tag, t)  # noqa: E731
    ob = lambda n: c.ob == c.name.index(n)  # noqa: E731
    # rocket pod: 19 tubes with the rockets' noses
    k = np.flatnonzero(T(T_TUBES))
    u, v = x[k] - POD.x, z[k] - POD.z
    c.rgb[k] = hexc("#8F8D6C")
    for q in range(-2, 3):
        for r in range(-2, 3):
            if abs(q + r) > 2:
                continue
            a, b = (q + r / 2) * .0745, r * .0645
            d = np.hypot(u - a, v - b)
            c.rgb[k[d < .0345]] = hexc("#5F5E46")
            c.rgb[k[d < .0300]] = INK
            c.rgb[k[d < .0185]] = lift(GRAPHITE, 2.0)
            c.rgb[k[np.hypot(u - a + .004, v - b - .005) < .0075]] = WHITE * .95
    pod = T(T_POD)
    for at in (.62, 1.30, -.06):
        c.put(pod & (abs(y - at) < .008), INK)
        c.put(pod & (abs(y - at - .014) < .005), 1.7)
    c.put(pod & (abs(y - (POD.y - .62)) < .026), YELLOW)
    c.put(pod & (abs(abs(y - (POD.y - .62)) - .032) < .007), INK)
    a = np.arctan2(z - POD.z, x - POD.x)
    c.put(pod & (abs(a - 1.05) < .05) & (abs(y - POD.y) < .75), 1.65, .8)
    k = np.flatnonzero(pod & (c.FN[:, 1] > .7))
    c.rgb[k[np.mod(np.hypot(x[k] - POD.x, z[k] - POD.z), .07) < .02]] = INK
    # missile: yellow and white bands, a glint along the back
    mi = T(T_MISSILE) & ob("w_missile")
    rr = np.hypot(x, z)
    core = mi & (rr < .093)
    for at, h, col in ((-.60, .030, YELLOW), (-.50, .012, WHITE * .92), (.22, .030, YELLOW), (.16, .010, WHITE * .92)):
        c.put(core & (abs(y - at) < h), col)
        c.put(core & (abs(abs(y - at) - h - .006) < .006), INK)
    c.put(core & (abs(np.arctan2(z, x) - 1.2) < .16) & (abs(y) < .12), 2.0, .8)
    c.put(core & (abs(y - .78) < .012), INK)
    k = np.flatnonzero(T(T_LENS) & ob("w_missile"))
    c.rgb[k] = np.where((z[k] > .02)[:, None], BLUES[1], BLUES[0])
    c.rgb[k[(abs(z[k] - .045) < .011) & (x[k] < .03)]] = WHITE
    c.rgb[k[abs(y[k] + .705) < .008]] = INK
    c.put(mi & (rr > .135) & (abs(c.FN[:, 1]) < .5), 1.8, .5)
    # wheels
    for name, R, n in (("w_wheel", WHEEL_R, 8), ("w_tail", TWHEEL_R, 5)):
        m = ob(name)
        w = View(c, m & (abs(c.N[:, 0]) > .12), y, z)
        r, a = np.hypot(y, z), np.arctan2(z, y)
        for j in range(n):
            t = 2 * math.pi * (j + .5) / n
            w.bolt(R * .42 * math.cos(t), R * .42 * math.sin(t), R * .042)
        w.ring(0, 0, R * .58, R * .035)
        w.ring(0, 0, R * .22, R * .035)
        w.ring(0, 0, R * .80, R * .022, lift(COLORS[RUB], 1.9))
        rub = m & (c.mat == RUB)
        c.put(rub & (r > R * .64) & (r < R * .74) & (abs(a - 2.0) < .42) & (abs(c.N[:, 0]) > .5), 2.1, .85)
        tread = rub & (abs(c.FN[:, 0]) < .62) & (r > R * .9)
        g = np.mod(a / (2 * math.pi) * 18 + .5, 1)
        c.put(tread & (abs(abs(x) - .045) < .011), INK)
        c.put(tread & (g < .16) & (abs(x) > .05), INK)
        c.put(tread & (abs(g - .21) < .04) & (abs(x) > .05), 1.8)
    # main rotor blades
    b = T(T_BLADE) & (y > 1.75)
    c.put(b & (x < -.215), 1.75)
    c.put(b & (abs(x + .20) < .010), INK)
    c.put(b & (abs(x - .13) < .006), INK)
    c.put(b & (x > .225), 1.5, .8)
    c.put(b & (y > 6.86) & (y < 7.02), PALE)
    for at in (1.80, 6.80, 6.855, 7.025):
        c.put(b & (abs(y - at) < .011), INK)
    up = c.FN[:, 2] > .3
    c.put(b & up & (abs(x + .06 + .02 * np.sin(y * 2.0)) < .012) & (np.mod(y, 1.7) < 1.1), 1.55, .8)
    for at in np.arange(2.3, 6.7, .9):
        c.put(b & up & (abs(y - at) < .012) & (abs(x - .05) < .05), 1.5, .7)
    t, yy, zz = T(T_TBLADE), y - TAIL.y, z - TAIL.z
    c.put(t & (zz > .085), 1.8)
    c.put(t & (abs(zz - .078) < .006), INK)
    c.put(t & (zz < -.105), 1.5, .8)
    c.put(t & (yy > 1.16) & (yy < 1.26), PALE)
    c.put(t & ((abs(yy - 1.155) < .009) | (abs(yy - 1.265) < .009)), INK)
    c.put(t & (abs(zz) < .010) & (yy > .5) & (yy < 1.0), 1.55, .8)
    # rotor head: rings and bolts
    hub = T(T_HUB) & ob("Hub")
    r, a = np.hypot(x, y), np.arctan2(y, x)
    for R, n in ((.185, 8), (.30, 12)):
        d = np.hypot(r - R, (np.mod(a / (2 * math.pi) * n, 1) - .5) * 2 * math.pi / n * R)
        c.put(hub & (c.FN[:, 2] > .7) & (d < .017), INK)
        c.put(hub & (c.FN[:, 2] > .7) & (d < .008), 2.0)
    c.put(hub & (abs(c.FN[:, 2]) < .5) & (np.mod(a / (2 * math.pi) * 6, 1) < .10), 1.6, .8)
    arm = T(T_HUB) & ob("Arm") & (c.FN[:, 2] > .6)
    for at in (.24, .48, .84, 1.12, 1.34):
        for s in (-.10, .10):
            d = np.hypot(x - s, y - at)
            c.put(arm & (d < .024), INK)
            c.put(arm & (d < .012), 2.1)
    c.put(arm & (np.hypot(x, y - .66) < .055), INK)
    c.put(arm & (np.hypot(x, y - .66) < .038), 1.8)
    # gun
    ba = T(T_BARREL)
    for at in (-2.95, -3.40, -3.62, -3.80, -4.04):
        c.put(ba & (abs(y - at) < .010), INK)
        c.put(ba & (abs(y - at + .017) < .006), 1.9)
    c.put(ba & (c.N[:, 2] > .55) & (y > -3.8) & (y < -2.9) & (abs(x) < .012), 2.1, .9)
    c.put(ba & (y < -3.83) & (y > -4.02) & (np.mod(y, .065) < .028) & (abs(c.N[:, 0]) > .75), INK)
    v = View(c, ob("Gun") & (c.mat == GRA) & (abs(c.FN[:, 0]) > .7) & (x > .10), y, z)
    v.frame(-2.62, -2.15, .455, .545, .011)
    for p in ((-2.00, .50), (-1.90, .50), (-1.90, .57)):
        v.bolt(*p, .015)
    # sensor head: lens, its glint, panel lines
    ta = ob("TADS_Only")
    k = np.flatnonzero(ta & T(T_LENS) & (x < -.05) & (z < 1.65))
    u, w_ = (x[k] + .225) / .15, (z[k] - TADS.z) / .15
    r = np.hypot(u, w_)
    c.rgb[k] = np.where((r > .80)[:, None], BLUES[0] * .6, np.where((r > .55)[:, None], hexc("#173F6B"), hexc("#235C97")))
    c.rgb[k[(r < .55) & (u + w_ < -.15)]] = hexc("#14365C")
    d = u - w_ * .6
    c.rgb[k[(abs(d + .12) < .13) & (r < .74)]] = WHITE
    c.rgb[k[(abs(d - .20) < .045) & (r < .70)]] = WHITE
    c.rgb[k[r > .95]] = INK
    tb = ta & (c.mat == OLI)
    c.seam(tb, 2, TADS.z - .19, along=1)
    c.seam(tb, 2, TADS.z + .19, along=1)
    c.rivets(tb & (z < 1.70), 2, TADS.z + .225, .085, .011)
    for at, R in ((-.512, .17), (.50, .15)):
        w = View(c, tb & (abs(x - at) < .02) & (abs(c.FN[:, 0]) > .8), y, z)
        w.ring(TADS.y - .12, TADS.z, R * .62, .012)
        for j in range(6):
            w.bolt(TADS.y - .12 + R * .80 * math.cos(j * 1.047), TADS.z + R * .80 * math.sin(j * 1.047), .011)
    c.seam(tb & (z > 1.76), 2, 1.90, along=1)
    c.lenses()
    # cockpit: screens, cushions
    glow = hexc("#4CF08A")
    for fi, t, u, v, w, h, sq in c.faces_of(T_MFD):
        e = np.minimum(w / 2 - abs(u), h / 2 - abs(v))
        c.rgb[t] = COLORS[SCREEN]
        c.rgb[t[(abs(np.mod(u + .02, .06) - .03) < .004) | (abs(np.mod(v + .02, .05) - .025) < .004)]] = hexc("#1F6B3C")
        c.rgb[t[abs(v - .25 * u) < .007]] = glow
        c.rgb[t[abs(np.hypot(u, v) - .045) < .006]] = glow
        c.rgb[t[(abs(u - w * .30) < .008) & (v < h * .2)]] = glow
        c.rgb[t[e < .016]] = lift(GRAPHITE, 1.6)
        c.rgb[t[e < .006]] = INK
    for fi, t, u, v, w, h, sq in c.faces_of(T_SEAT):
        if min(w, h) < .2:
            continue
        e = np.minimum(w / 2 - abs(u), h / 2 - abs(v))
        c.put(t[abs(e - .045) < .008], INK)
        c.put(t[abs(e - .058) < .006], 1.5)
        c.put(t[(abs(abs(u) - w * .17) < .006) & (e > .06)], .65)
    g = ob("Gear")
    for at in (.62, .84):
        c.put(g & (c.mat == OLI) & (abs(z - at) < .010) & (y < 2), INK, .8)
    c.put(g & (c.mat == STE) & (c.N[:, 2] > .4), 1.5, .5)


def atlas(objs, ao, draw, text=None):
    fix_chamfers(objs)
    c = Paint(objs, ao, COLORS, cut=lambda a, b: abs(a[0]) < 1e-3 and abs(b[0]) < 1e-3, plain=(T_LENS, T_MFD, T_TUBES, T_EXH))
    c.text = text
    c.coat()
    draw(c)
    c.edges(ink=0.013, pale=0.011, rough=2.4, glint=1.55, skip=(T_TEXT,), chamfer=0.62)
    k = (c.mat == OLI) & (c.rgb.sum(1) > c.base.sum(1) * 1.15)
    c.rgb[k] *= (1.02, 0.97, 0.88)  # the pale edges warm
    c.shade(far=0.50, dark=0.74, pitch=0.10, deep=0.26, near=0.34)
    return c.image()


def glass_atlas(objs):
    """512 px with alpha: a navy tint, sharp slanted glints, brighter towards the top."""
    k2pl_paint.SIZE = 512
    n = 512 * k2pl_paint.SS
    c = Paint(objs, np.ones((n * n, 2)), COLORS)
    c.coat()
    alpha = np.ones(len(c.idx))
    for fi, t, u, v, w, h, sq in c.faces_of(T_PANE):
        if abs(c.FN[t[0], 0]) > 0.5:  # a side pane may be several faces: drawn in (y, z)
            y, z = c.P[t, 1], c.P[t, 2]
            front = y.mean() < -2.0
            u, v, w, h = (y + 2.42, z - 2.22, 0.95, 0.56) if front else (y + 1.12, z - 2.56, 0.9, 0.78)
        b, d = (v + h / 2) / h, u - v * 0.62
        col = np.where((b > 0.60)[:, None], hexc("#4A90BE"), np.where((b > 0.22)[:, None], hexc("#2B5F8A"), hexc("#1B3D5C")))
        a = np.where(b > 0.60, 0.42, np.where(b > 0.22, 0.48, 0.54))
        for at, half in ((-0.17, 0.060), (-0.045, 0.018)):
            m = abs(d - at * max(w, 0.7)) < half * min(max(w, .6), 1.1)
            col[m], a[m] = WHITE, 0.78
        c.rgb[t], alpha[t] = col, a
    img = c.image_alpha(alpha)
    k2pl_paint.SIZE = 1024
    return img


def short_text(s):
    """text_mask cuts what is taller than a quarter of its width: written twice, the first one kept."""
    m = text_mask(s + "   " + s)
    full = m.max(0) > 0.5
    run, best, end = 0, 0, 0
    for i, f in enumerate(full):
        run = 0 if f else run + 1
        if run > best:
            best, end = run, i
    return m[:, :end - best + 1]
