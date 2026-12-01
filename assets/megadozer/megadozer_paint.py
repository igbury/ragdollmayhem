# The mega dozer's textures, on the K2PL tank's painter: every texel knows its 3D point, normal, material and face, so panel
# lines, stripes, scratches and mud are drawn in metres. Both halves share their texels (x >= 0 is painted).
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector as V

from megadozer_model import *  # noqa: F403
from k2pl_paint import Canvas, View, bake_ao, lift, material, noise3, openness, save_image, text_mask, uv_islands  # noqa: E402,F401

INK, WHITE = hexc("#0B0D0F"), hexc("#F4F0E4")
TONES = [hexc("#F8C24C"), YELLOW, hexc("#CF8B12"), OCHRE]  # facing up, the paint, facing back, underneath
DEEP, GLINT = hexc("#7A4407"), hexc("#FFE3A0")
MUD, MUD_D = hexc("#7B4A28"), hexc("#55301A")
STREAK = hexc("#BFE8FF")


def unwrap(objs, boost, tree):
    """Smart projection, one texel density; islands that are hidden, dark or underneath shrink, `boost` (by object) grows some."""
    bpy.context.scene.tool_settings.use_uv_select_sync = True
    select(objs)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, scale_to_bounds=False)
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        uv, lm, lt = bm.loops.layers.uv["UVMap"], bm.faces.layers.int["Mat"], bm.faces.layers.int["Tag"]
        w = o.name.startswith("w_")
        for isl in uv_islands(bm, uv):
            area = sum(f.calc_area() for f in isl)
            down = sum(f.calc_area() for f in isl if f.normal.z < -0.6) / max(area, 1e-9)
            k = boost.get(o.name, 1.0)
            if not w:
                k *= 0.45 if down > 0.7 else 1.0
                k *= 0.65 if all(f[lm] == DARK and f[lt] in (T_NONE, T_SEAT) for f in isl) else 1.0
                if all(f[lm] != GLASS for f in isl):
                    see = sum(max(openness(p + o.location, f.normal, tree) for p in [f.calc_center_median()] + [f.calc_center_median().lerp(v.co, 0.7) for v in f.verts])
                              * f.calc_area() for f in isl) / max(area, 1e-9)
                if o.name.startswith("Walk") and all(f[lm] == GRA and f[lt] == T_NONE for f in isl):
                    k *= 0.45  # rails: thin and plain
                    k *= 0.30 + 0.70 * min(max((see - 0.10) / 0.40, 0), 1)
            loops = [lp for f in isl for lp in f.loops]
            c = sum((lp[uv].uv for lp in loops), V((0, 0))) / len(loops)
            for lp in loops:
                lp[uv].uv = c + (lp[uv].uv - c) * k
        bm.to_mesh(o.data)
        bm.free()
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=0.0014, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")


def bolt(self, u, v, r=0.016, lean=1.0):
    """View.bolt with a warm glint on the yellow paint."""
    a, b = self.u - u, (self.v - v) * lean
    self.put(a ** 2 + b ** 2 < r * r, INK)
    k = self.i[(a + r * 0.2) ** 2 + (b - r * 0.2) ** 2 < (r * 0.5) ** 2]
    self.c.rgb[k] = np.where((self.c.mat[k] == YEL)[:, None], GLINT, np.clip(self.c.base[k] * 1.7 + 0.06, 0, 1))


View.bolt = bolt


class Paint(Canvas):
    def base_coat(self):
        self.rgb = np.array(COLORS)[self.mat]

    def light(self):
        """Paint in four hard tones by direction; everything else in three."""
        z, y = self.N[:, 2], self.N[:, 1]
        k = np.where(z > 0.55, 1.30, np.where(z < -0.30, 0.64, 1.0))
        k = np.where((self.mat == GLASS) | (self.mat == SCREEN), 1.0, k)
        self.rgb = np.clip(self.rgb * k[:, None], 0, 1)
        yel = self.mat == YEL
        tone = np.where(z > 0.50, 0, np.where(z < -0.25, 3, np.where(y > 0.72, 2, 1)))
        self.rgb[yel] = np.array(TONES)[tone[yel]]
        rod = np.flatnonzero(self.tag == T_ROD)
        self.rgb[rod] = np.where(abs(z[rod] - 0.55) < 0.16, 1.45, np.where(z[rod] < -0.15, 0.62, 1.0))[:, None] * SILVER
        bar = np.flatnonzero(self.tag == T_BARREL)
        self.rgb[bar[abs(z[bar] - 0.62) < 0.13]] = GLINT
        self.rgb = np.clip(self.rgb, 0, 1)
        self.base = self.rgb.copy()

    def mud(self, low, high=None, amp=0.55, sel=None):
        """Flat blotches of rusty mud with a dark rim: everything under `low` (metres), in torn patches up to `low` + amp."""
        k = np.flatnonzero(np.ones(len(self.idx), bool) if sel is None else sel)
        p = self.P[k]
        h = noise3(p * 1.5 + 5.1, 61) * 0.75 + noise3(p * 4.6 + 2.3, 62) * 0.30 + noise3(p * 11.0, 63) * 0.10
        d = low + amp * h - p[:, 2]
        m = (d > 0) & (self.mat[k] != GLASS)
        self.rgb[k[m]] = MUD
        self.rgb[k[m & (d > 0.16)]] = MUD * 0.86
        self.rgb[k[(abs(d) < 0.016) & (self.mat[k] != GLASS)]] = MUD_D
        speck = (noise3(p * 9.0 + 31, 64) > 0.50) & (d < 0) & (d > -0.5)
        self.rgb[k[speck]] = MUD
        self.base[k[m | speck]] = self.rgb[k[m | speck]]

    def faces_of(self, *tags):
        """Every face with one of these tags: (texels, u, v, w, h): flat coordinates from its middle, u to the right."""
        for fi, (o, pi) in enumerate(self.faces):
            t = self.of(fi)
            if self.ftag[fi] not in tags or not len(t) or self.fch[fi]:
                continue
            p = o.data.polygons[pi]
            n = np.array(p.normal)
            u = np.cross((0, 0, 1), n) if abs(n[2]) < 0.9 else np.array([1.0, 0, 0])
            u /= np.linalg.norm(u)
            v = np.cross(n, u)
            co = np.array([o.data.vertices[i].co for i in p.vertices]) + (0 if o.name.startswith("w_") else np.array(o.location))
            a, b = co @ u, co @ v
            square = len(co) == 4 and abs(p.area - np.ptp(a) * np.ptp(b)) < 0.12 * p.area
            yield fi, t, self.P[t] @ u - (a.max() + a.min()) / 2, self.P[t] @ v - (b.max() + b.min()) / 2, np.ptp(a), np.ptp(b), square

    def put(self, k, col, a=1.0):
        col = lift(self.base[k], col) if np.isscalar(col) else np.asarray(col)
        self.rgb[k] += (col - self.rgb[k]) * a

    def bolts(self, t, u, v, pts, r=0.026):
        for a, b in pts:
            d = np.hypot(u - a, v - b)
            self.rgb[t[d < r]] = INK
            m = t[np.hypot(u - a + r * 0.2, v - b - r * 0.22) < r * 0.52]
            self.rgb[m] = np.where((self.mat[m] == YEL)[:, None], GLINT, np.clip(self.base[m] * 1.45 + 0.10, 0, 1))

    def panels(self):
        for fi, t, u, v, w, h, sq in self.faces_of(T_DOOR, T_PANEL, T_TANK):
            if not sq or min(w, h) < 0.20 or self.fmat[fi] != YEL:
                continue
            e = np.minimum(w / 2 - abs(u), h / 2 - abs(v))
            self.put(t[abs(e - 0.055) < 0.011], INK)
            self.put(t[abs(e - 0.073) < 0.007], GLINT, 0.7)
            if min(w, h) > 0.30:
                q = 0.115
                self.bolts(t, u, v, [(i * (w / 2 - q), j * (h / 2 - q)) for i in (-1, 1) for j in (-1, 1)])
            if self.ftag[fi] == T_DOOR and min(w, h) > 0.4:  # hinges on one side
                for b in (-h * 0.25, h * 0.25):
                    m = (abs(u + w / 2 - 0.04) < 0.05) & (abs(v - b) < 0.055)
                    self.put(t[m], INK)
                    self.put(t[(abs(u + w / 2 - 0.04) < 0.032) & (abs(v - b) < 0.037)], lift(GRAPHITE, 1.5))
        for fi, t, u, v, w, h, sq in self.faces_of(T_LOUVRE):
            n = max(2, round(h / 0.085))
            r = np.mod((v + h / 2) / h * n, 1)
            self.put(t, lift(GRAPHITE, 0.55))
            self.put(t[r > 0.36], lift(GRAPHITE, 1.25))
            self.put(t[r > 0.80], lift(GRAPHITE, 2.1))
            self.put(t[r < 0.16], INK)
            e = np.minimum(w / 2 - abs(u), h / 2 - abs(v))
            self.put(t[e < 0.02], INK)
        for fi, t, u, v, w, h, sq in self.faces_of(T_NICHE):
            e = np.minimum(w / 2 - abs(u), h / 2 - abs(v))
            if self.fmat[fi] == YEL:  # the cheek's sunken panel
                self.put(t, TONES[2])
                self.put(t[np.mod(u * 0.7 + v, 0.16) < 0.03], TONES[3])
                continue
            self.put(t, lift(GRAPHITE, 0.8))
            self.put(t[e < 0.03], INK)
            for a, b, c, d, col in ((0, 0.14, 0.15, 0.13, lift(GRAPHITE, 2.0)), (-0.08, -0.18, 0.07, 0.10, lift(YELLOW, 0.85)), (0.10, -0.18, 0.06, 0.06, SILVER * 0.8)):
                self.put(t[(abs(u - a) < c + 0.016) & (abs(v - b) < d + 0.016)], INK)
                self.put(t[(abs(u - a) < c) & (abs(v - b) < d)], col)
                self.put(t[(abs(u - a) < c * 0.8) & (abs(v - b - d * 0.6) < 0.012)], lift(col, 1.4))
            self.bolts(t, u, v, [(-0.10, 0.22), (0.10, 0.22), (-0.10, 0.06), (0.10, 0.06)], 0.02)

    def hazard(self, m, u, v, pitch=0.30):
        """Yellow and black warning stripes on the texels m."""
        s = np.mod(u + v, pitch) / pitch
        self.put(m, lift(self.base[m], 1.0))
        k = m[s < 0.5]
        self.rgb[k] = lift(GRAPHITE, 0.62)
        self.rgb[m[abs(s - 0.06) < 0.03]] = lift(GRAPHITE, 1.5)

    def edges(self, ink=0.020, pale=0.016, skip=()):
        """Light strokes on convex edges (broken up, as if by hand), ink where a plate stands on another one or ends, chipped
        paint along the edges that get knocked. The line of symmetry is no edge."""
        dash = noise3(self.P * 2.2, 31) > -0.40
        yel = self.mat == YEL
        up = np.where(yel[:, None], GLINT, np.clip(self.base * 1.75 + 0.10, 0, 1))
        k = np.flatnonzero((self.ch == 1) & dash & (self.N[:, 2] > -0.45) & (self.mat != DARK))
        self.rgb[k] += (up[k] - self.rgb[k]) * 0.80
        far = np.where(self.ch == 1, 0.0, 9.0)  # distance to the nearest convex edge
        fi = 0
        for o in dict.fromkeys(f[0] for f in self.faces):
            bm = bmesh.new()
            bm.from_mesh(o.data)
            lc = bm.faces.layers.int["Chamfer"]
            off = V() if o.name.startswith("w_") else o.location
            whole = o.name.startswith("w_") or o.name.endswith("_Only")
            for f in bm.faces:
                t, tag, mat, ch = self.of(fi), self.ftag[fi], self.fmat[fi], self.fch[fi]
                fi += 1
                if not len(t) or mat in (GLASS, SCREEN) or tag in skip:
                    continue
                P = self.P[t]
                for e in f.edges:
                    a, b = (np.array(v.co + off) for v in e.verts)
                    if not whole and abs(a[0]) < 1e-3 and abs(b[0]) < 1e-3:
                        continue
                    d = b - a
                    s = np.clip(((P - a) @ d) / max(d @ d, 1e-12), 0, 1)
                    dist = np.linalg.norm(P - a - s[:, None] * d, axis=1)
                    turn = e.calc_face_angle_signed(0) if len(e.link_faces) == 2 else -9
                    if turn < -0.5 and (turn != -9 or not ch):
                        self.rgb[t[dist < (ink if turn != -9 else ink * 0.8)]] = INK
                    elif turn > 0.5:
                        far[t] = np.minimum(far[t], dist)
                        if not ch and not any(g[lc] for g in e.link_faces) and mat != DARK:
                            m = t[(dist < pale) & dash[t] & (self.N[t, 2] > -0.45)]
                            self.rgb[m] += (up[m] - self.rgb[m]) * 0.7
                    elif turn > 0.30 and any(g[lc] for g in e.link_faces):
                        far[t] = np.minimum(far[t], dist)
            bm.free()
        # chips: bare metal with an ink rim, where the noise peaks, next to an edge
        n = noise3(self.P * 3.1 + 11.3, 71) + 0.45 * noise3(self.P * 13.0, 72)
        depth = np.clip((n - 0.30) * 0.22, 0, 0.075) - far
        m = yel & (depth > 0) & (self.tag != T_LABEL)
        self.rgb[m] = lift(GRAPHITE, 1.2)
        self.rgb[m & (depth > 0.014)] = SILVER * 0.78

    def shade(self, far=0.52):
        """Hard ambient shadow, hatched where it is deep; ink in the creases."""
        yel, plain = self.mat == YEL, (self.mat != GLASS) & (self.mat != SCREEN)
        up = self.N[:, 2] > -0.25
        m = plain & (self.far < far) & up
        self.rgb[m & yel] *= np.array([0.74, 0.64, 0.52])
        self.rgb[m & ~yel] *= 0.74
        hatch = np.mod(self.P @ np.array([1.0, 1.0, 1.25]), 0.11) < 0.034
        self.rgb[plain & (self.far < far - 0.25) & hatch & yel] = DEEP * 0.75
        self.rgb[plain & (self.far < far - 0.25) & hatch & ~yel] *= 0.55
        self.rgb[plain & (self.near < 0.33)] = INK

    def glass_panes(self):
        """Colour and alpha of the cab's panes: a tint with sharp slanted streaks, an ink rim."""
        alpha = np.ones(len(self.idx))
        for fi, t, u, v, w, h, sq in self.faces_of(T_NONE):
            if self.fmat[fi] != GLASS:
                continue
            d = u + v * 0.62
            b = (v + h / 2) / h
            col = np.where((b > 0.66)[:, None], hexc("#3E86A0"), np.where((b > 0.30)[:, None], hexc("#235268"), COLORS[GLASS]))
            a = np.where(b > 0.66, 0.62, 0.70)
            for c, half in ((-0.22, 0.085), (-0.04, 0.026), (0.42, 0.05)):
                m = abs(d - c * max(w, 0.8)) < half
                col[m], a[m] = STREAK, 0.86
            e = np.minimum(w / 2 - abs(u) - 0.03 * 0, h / 2 - abs(v))
            col[e < 0.035], a[e < 0.035] = INK, 1.0
            self.rgb[t], alpha[t] = col, a
        self.alpha = alpha

    def image_alpha(self):
        img = self.image()
        if hasattr(self, "alpha"):
            keep = self.rgb
            self.rgb = np.repeat(self.alpha[:, None], 3, 1)
            img[..., 3] = self.image()[..., 0]
            self.rgb = keep
        return img


# ---------------------------------------------------------------- body, frames, cab
def grille(c, k, u, v, du, dv, bar):
    """A grid: thin bars du apart across, dv apart up."""
    c.rgb[k] = lift(GRAPHITE, 0.34)
    for x, d in ((u, du), (v, dv)):
        if d:
            s = abs(np.mod(x + d / 2, d) - d / 2)
            c.rgb[k[s < bar]] = lift(GRAPHITE, 1.15)
            c.rgb[k[s < bar * 0.4]] = lift(GRAPHITE, 1.9)


def paint_body(c):
    body, fr = c.name.index("Body"), c.name.index("Frames")
    c.mud(1.35, amp=0.60, sel=c.ob == body)
    c.mud(0.86, amp=0.45, sel=c.ob == fr)
    c.panels()
    x, y, z = c.P.T
    # the smooth plate behind the lettering
    for fi, t, u, v, w, h, sq in c.faces_of(T_LABEL):
        e = np.minimum(w / 2 - abs(u), h / 2 - abs(v))
        if c.name[c.fob_of(fi)] == "Body":
            c.put(t[abs(e - 0.045) < 0.010], INK)
            c.bolts(t, u, v, [(i * (w / 2 - 0.10), j * (h / 2 - 0.10)) for i in (-1, 1) for j in (-1, 1)], 0.024)
        elif w > 1 and abs(c.N[t, 0].mean()) > 0.5:
            c.put(t, hexc("#F3B52E"))
            m = t[v < -h * 0.5 + 0.13]
            s = np.mod(u[v < -h * 0.5 + 0.13] + v[v < -h * 0.5 + 0.13], 0.22) < 0.11
            c.rgb[m[s]] = lift(GRAPHITE, 0.6)
            c.put(t[abs(v + h * 0.5 - 0.13) < 0.010], INK)
            mask = c.label
            a = ((u + 0.62) / 1.24 * mask.shape[1]).astype(int)
            b = ((v + 0.085) / 0.27 * mask.shape[0]).astype(int)
            ok = (a >= 0) & (a < mask.shape[1]) & (b >= 0) & (b < mask.shape[0])
            q = np.zeros(len(t))
            q[ok] = mask[b[ok], a[ok]]
            c.rgb[t] += (lift(GRAPHITE, 0.5) - c.rgb[t]) * q[:, None]
            c.put(t[e < 0.018], INK)
            for i in (-1, 1):
                for j in (0.02, 0.16):
                    c.bolts(t, u, v, [(i * (w / 2 - 0.09), j)], 0.022)
    # grilles and fans
    g = np.flatnonzero((c.tag == T_GRILLE))
    n = abs(c.N[g])
    f, up = g[n[:, 1] > 0.7], g[n[:, 2] > 0.7]
    grille(c, f, x[f], z[f], 0.085, 0.085, 0.014)
    grille(c, up, x[up], y[up], 0.0, 0.115, 0.030)
    s = abs(abs(x[up]) - 0.36) < 0.022
    c.rgb[up[s]] = lift(GRAPHITE, 0.9)
    k = np.flatnonzero((c.tag == T_FAN) & (c.N[:, 2] > 0.7))
    for yc in (2.88, 3.60):
        dx, dy = x[k] - 0.40, y[k] - yc
        r, a = np.hypot(dx, dy), np.arctan2(dy, dx)
        m = r < 0.40
        bl = np.mod((a + r * 2.2) / (2 * math.pi) * 7, 1)
        c.rgb[k[m]] = lift(GRAPHITE, 0.35)
        c.rgb[k[m & (bl < 0.55)]] = lift(GRAPHITE, 1.1)
        c.rgb[k[m & (bl < 0.14)]] = lift(GRAPHITE, 2.0)
        for R in (0.11, 0.19, 0.27):
            c.rgb[k[m & (abs(r - R) < 0.010)]] = INK
        c.rgb[k[m & (r < 0.07)]] = lift(YELLOW, 0.9)
        c.rgb[k[m & (abs(r - 0.07) < 0.010)]] = INK
    # hazard stripes: nose bar, counterweight, the frames' rail
    hz = c.tag == T_HAZARD
    m = np.flatnonzero(hz & (c.N[:, 1] < -0.7))
    c.hazard(m, x[m], z[m], 0.26)
    m = np.flatnonzero(hz & (c.N[:, 1] > 0.9) & (abs(z - 1.78) < 0.26) & (c.ob == body))
    c.hazard(m, x[m], z[m], 0.36)
    m = np.flatnonzero(hz & (c.N[:, 1] > 0.9) & (abs(abs(z - 1.78) - 0.26) < 0.014))
    c.rgb[m] = INK
    m = np.flatnonzero(hz & (c.N[:, 0] > 0.7) & (c.ob == fr))
    c.hazard(m, y[m], z[m], 0.22)
    # hood and deck: seams, rows of bolts
    top = View(c, (c.tag == T_HOOD) & (c.N[:, 2] > 0.6), x, y)
    for yy in (-2.72, -1.98, 0.95, 2.37, 4.06):
        top.seg((0, yy), (1.3, yy), 0.024)
        top.seg((0, yy + 0.021), (1.3, yy + 0.021), 0.010, GLINT)
        for xx in (0.48, 0.62):
            top.bolt(xx, yy + 0.09, 0.024)
    sl = View(c, (c.tag == T_HOOD) & (c.N[:, 0] > 0.4), y, z)
    for yy in (-2.72, -1.98, 2.37):
        sl.seg((yy, 3.2), (yy, 4.0), 0.024)
    for yy in np.arange(-3.3, -1.2, 0.30):
        sl.bolt(yy, 3.43, 0.022)
    fr_ = View(c, (c.tag == T_HOOD) & (c.N[:, 1] > 0.7), x, z)
    fr_.seg((0, 3.64), (1.2, 3.64), 0.022)
    # pedestal, rear walls: vertical seams between the panels
    sd = View(c, (c.ob == body) & (c.tag == T_NONE) & (c.N[:, 0] > 0.8) & (c.mat == YEL), y, z)
    for yy in (-0.45, 0.22, 2.30):
        sd.seg((yy, 1.4), (yy, 3.1), 0.022)
        for zz in np.arange(1.9, 3.1, 0.24):
            sd.bolt(yy + 0.07, zz, 0.022)
    bk = View(c, (c.ob == body) & (c.tag == T_NONE) & (c.N[:, 1] > 0.8) & (c.mat == YEL), x, z)
    bk.seg((1.40, 2.4), (1.40, 3.4), 0.022)
    for zz in (2.55, 2.85, 3.15):
        bk.bolt(1.50, zz, 0.024)
    # frames: ribs and bolts on the beam, rings on the tower
    sf = View(c, (c.ob == fr) & (c.N[:, 0] > 0.8) & (c.mat == GRA), y, z)
    for yy in np.arange(-1.9, 2.05, 0.31):
        sf.bolt(yy, 0.80, 0.026)
    tw = View(c, (c.ob == fr) & (c.N[:, 0] > 0.8) & (c.mat == YEL) & (c.P[:, 0] < 1.7), y, z)
    tw.ring(*SPROCKET, 0.47, 0.022)
    for k in range(10):
        a = math.pi * (k + 0.5) / 5
        tw.bolt(SPROCKET[0] + 0.40 * math.cos(a), SPROCKET[1] + 0.40 * math.sin(a), 0.028)
    for yy in (0.1, 1.2):
        tw.seg((yy, 1.5), (0.65 + (yy - 0.65) * 0.5, 1.9), 0.024)
    cp = c.side(1, obj="Frames")
    for cc in (FRONT, REAR):
        for k in range(6):
            a = math.pi * (k + 0.5) / 3
            cp.bolt(cc[0] + 0.080 * math.cos(a), cc[1] + 0.080 * math.sin(a), 0.014)
        cp.ring(*cc, 0.045, 0.012)
    # cab: roof seams, seat quilting
    cab = c.name.index("Cab")
    rf = View(c, (c.ob == cab) & (c.N[:, 2] > 0.8) & (c.mat == YEL), x, y)
    rf.seg((1.05, -1.4), (1.05, 0.9), 0.020)
    rf.seg((0, -1.20), (1.3, -1.20), 0.020)
    for yy in np.arange(-1.1, 0.8, 0.31):
        rf.bolt(1.17, yy, 0.022)
    s = np.flatnonzero(c.tag == T_SEAT)
    c.rgb[s[np.mod(y[s] * 0.8 + z[s], 0.12) < 0.016]] = INK
    c.rgb[s[abs(x[s] - 0.17) < 0.012]] = lift(YELLOW, 0.8)
    d = View(c, (c.ob == cab) & (c.mat == SEAT) & (c.N[:, 1] > 0.3) & (c.tag == T_NONE), x, z)  # the dashboard's dials
    for xx, col in ((0.12, lift(YELLOW, 1.0)), (0.30, hexc("#7FE08A")), (0.50, SILVER)):
        d.dot(xx, 4.40, 0.06, INK)
        d.dot(xx, 4.40, 0.042, col)
        d.seg((xx, 4.40), (xx + 0.025, 4.425), 0.012)
    k = np.flatnonzero((c.ob == cab) & (c.mat == DARK) & (c.N[:, 1] > 0.6) & (z > 4.5) & (y < -0.6))  # screens
    c.rgb[k] = hexc("#0E2C42")
    c.rgb[k[abs(z[k] - 4.60 - 0.03 * np.sin(x[k] * 40)) < 0.012]] = COLORS[SCREEN]


# ---------------------------------------------------------------- blade, hydraulics, wheels, rails, details
def paint_metal(c):
    bl = c.name.index("Blade")
    x, y, z = c.P.T
    c.mud(0.62, amp=0.42, sel=(c.ob == bl) & (c.tag != T_BLADE) & (c.tag != T_EDGE))
    c.panels()
    # the mouldboard: paint above, scratched bare steel below, torn upright strokes between them
    f = np.flatnonzero((c.tag == T_BLADE) & (c.N[:, 1] < -0.25))
    X_, Z_ = x[f], z[f]
    one = np.zeros(len(f))
    n = lambda fx, seed, fz=0.0: noise3(np.stack([X_ * fx, Z_ * fz, one + 0.37], 1), seed)  # noqa: E731
    edge = 1.52 + 0.30 * n(0.9, 81) + 0.34 * n(5.5, 82) + 0.30 * np.abs(n(17, 83)) * np.sign(n(3.1, 84))
    d = edge - Z_
    steel = d > 0
    c.rgb[f] = np.where((Z_ > 2.30)[:, None], TONES[1], np.where((Z_ > 1.9)[:, None], hexc("#D99413"), TONES[2]))
    c.rgb[f[(n(9, 85) > 0.28) & (Z_ < 2.45 + 0.5 * n(4, 86)) & ~steel]] = TONES[3]  # worn streaks in the paint
    c.rgb[f[(n(21, 87) > 0.42) & (Z_ < 2.2 + 0.4 * n(6, 88)) & ~steel]] = SILVER * 0.85
    c.rgb[f[steel]] = SILVER * 0.88
    c.rgb[f[steel & (n(12, 89, 0.35) > 0.12)]] = SILVER * 0.70
    c.rgb[f[steel & (n(26, 90, 0.5) > 0.26)]] = np.clip(SILVER * 1.18, 0, 1)
    c.rgb[f[steel & (abs(n(34, 91, 0.8) - 0.30) < 0.035)]] = INK
    c.rgb[f[steel & (n(40, 92, 0.6) > 0.46)]] = WHITE
    c.rgb[f[abs(d) < 0.020]] = INK
    c.rgb[f[(d < -0.02) & (d > -0.05)]] = DEEP
    md = 0.72 + 0.50 * n(1.3, 93, 1.2) + 0.22 * n(5.0, 94, 4.0) - Z_
    c.rgb[f[md > 0]] = MUD
    c.rgb[f[md > 0.12]] = MUD * 0.84
    c.rgb[f[abs(md) < 0.016]] = MUD_D
    c.rgb[f[(n(8, 95, 7) > 0.46) & (Z_ < 1.5)]] = MUD
    seam = View(c, (c.tag == T_BLADE) & (c.N[:, 1] < -0.25), x, z)
    seam.seg((1.9, 0.3), (1.9, 3.0), 0.022)
    for zz in np.arange(1.9, 2.9, 0.2):
        seam.bolt(1.82, zz, 0.024)
        seam.bolt(1.98, zz, 0.024)
    seam.seg((0, 2.72), (3.1, 2.72), 0.016, DEEP)
    back = View(c, (c.tag == T_BLADE) & (c.N[:, 1] > 0.25), x, z)
    for xx in (0.32, 1.48, 2.2):
        back.seg((xx, 0.3), (xx, 2.9), 0.020)
    for xx in np.arange(0.2, 3.1, 0.26):
        back.bolt(xx, 1.86, 0.024)
        back.bolt(xx, 1.10, 0.024)
    # cutting edge: bare steel, two rows of plough bolts, a bright worn lip
    e = np.flatnonzero(c.tag == T_EDGE)
    c.rgb[e] = lift(SILVER, 0.92) * np.where((c.N[e, 2] > 0.5), 1.1, np.where(c.N[e, 2] < -0.4, 0.55, 1.0))[:, None]
    s = noise3(np.stack([x[e] * 11, z[e] * 1.4, y[e] * 1.4], 1), 96)
    c.rgb[e[s > 0.26]] = SILVER * 0.70
    c.rgb[e[abs(s - 0.18) < 0.025]] = INK
    ft = c.N[e, 1] < -0.3
    for zz, off in ((0.40, 0.0), (0.26, 0.15)):
        a = np.mod(x[e] + off, 0.30) - 0.15
        r = np.hypot(a, (z[e] - zz) * 1.15)
        c.rgb[e[ft & (r < 0.048)]] = INK
        c.rgb[e[ft & (r < 0.034)]] = SILVER * 0.62
        c.rgb[e[ft & (np.hypot(a + 0.008, (z[e] - zz) * 1.15 - 0.010) < 0.018)]] = WHITE
    c.rgb[e[ft & (z[e] < 0.125 + 0.03 * np.sin(x[e] * 9))]] = WHITE
    c.rgb[e[ft & (abs(z[e] - 0.130 - 0.03 * np.sin(x[e] * 9)) < 0.010)]] = INK
    m = 0.11 * noise3(np.stack([x[e] * 2.0, z[e] * 3, z[e] * 0], 1), 97) + 0.47 - z[e]
    c.rgb[e[ft & (m < -0.02) & (z[e] > 0.40)]] = MUD
    # horns: a bolted cover plate drawn round the pin, a weld along the edge
    h = View(c, (c.ob == bl) & (c.tag == T_NONE) & (abs(c.N[:, 0]) > 0.8) & (z > 1.8), y, z)
    h.ring(-5.0, 3.28, 0.27, 0.022)
    h.ring(-5.0, 3.28, 0.165, 0.014)
    for k in range(8):
        a = math.pi * k / 4 + 0.2
        if k not in (6,):
            h.bolt(-5.0 + 0.32 * math.cos(a), 3.28 + 0.32 * math.sin(a), 0.024)
    for zz in (2.15, 2.45, 2.75):
        h.bolt(-4.80, zz, 0.026)
    # push arms: rows of bolts, rings round the eye
    a_ = View(c, (c.ob == bl) & (c.N[:, 0] > 0.8), y, z)
    for yy in np.arange(-4.6, 0.4, 0.34):
        a_.bolt(yy, 1.075, 0.022)
        a_.bolt(yy, 0.60, 0.022)
    for R, w in ((0.31, 0.022), (0.20, 0.016)):
        a_.ring(*PIVOT.yz, R, w)
    for k in range(10):
        q = math.pi * k / 5
        a_.bolt(PIVOT.y + 0.255 * math.cos(q), PIVOT.z + 0.255 * math.sin(q), 0.026)
    # gratings, treads
    gr = np.flatnonzero((c.tag == T_GRATE) & (c.N[:, 2] > 0.7))
    u, v = np.mod(x[gr], 0.075), np.mod(y[gr], 0.21)
    c.rgb[gr] = lift(GRAPHITE, 1.35)
    c.rgb[gr[(u > 0.026) & (v > 0.040)]] = lift(GRAPHITE, 0.42)
    c.rgb[gr[(u > 0.016) & (u < 0.026)]] = lift(GRAPHITE, 2.2)
    st = np.flatnonzero((c.tag == T_STEP) & (c.N[:, 2] > 0.7))
    u, v = np.mod(x[st], 0.065) - 0.0325, np.mod(y[st], 0.065) - 0.0325
    c.rgb[st] = lift(GRAPHITE, 1.45)
    c.rgb[st[np.hypot(u, v) < 0.017]] = lift(GRAPHITE, 0.45)
    # kerbs: warning stripes on the outside
    k = np.flatnonzero((c.mat == YEL) & (c.ob == c.name.index("Walk")) & (c.N[:, 0] > 0.8) & (x > 2.1))
    c.hazard(k, y[k], z[k], 0.34)
    # exhaust: slots in the heat shield, soot at the mouth
    k = np.flatnonzero(c.tag == T_HEAT)
    a = np.arctan2(y[k] + 1.80, x[k] - 0.50) / (2 * math.pi) * 12
    zz = z[k] - (hood_z(-1.8) + 0.30)
    s = (abs(np.mod(a, 1) - 0.5) < 0.17) & (np.mod(zz, 0.34) > 0.10) & (np.mod(zz, 0.34) < 0.28) & (abs(c.N[k, 2]) < 0.4)
    c.rgb[k[s]] = INK
    c.rgb[k[(abs(np.mod(a, 1) - 0.5 + 0.19) < 0.025) & (np.mod(zz, 0.34) > 0.10) & (np.mod(zz, 0.34) < 0.28)]] = lift(GRAPHITE, 2.3)
    # wheels
    for name, R in (("w_idler_f", FRONT_R), ("w_idler_r", REAR_R)):
        w = View(c, c.sel(obj=name) & (c.P[:, 0] > 0.0) & (c.N[:, 0] > 0.10), y, z)
        dish = w.i[(c.mat[w.i] == YEL)]
        c.rgb[dish] = np.where((z[dish] + 0.35 * y[dish] < -0.02)[:, None], TONES[1], TONES[2])
        w.ring(0, 0, R - 0.20, 0.018)
        w.ring(0, 0, R - 0.145, 0.016)
        w.ring(0, 0, R - 0.05, 0.018)
        w.ring(0, 0, R - 0.10, 0.012, lift(SILVER, 0.62))
        w.ring(0, 0, 0.205, 0.016)
        for k in range(12):
            a = math.pi * k / 6
            w.bolt(0.335 * math.cos(a), 0.335 * math.sin(a), 0.026)
        for k in range(6):  # hand holes
            a = math.pi * (k + 0.5) / 3
            w.dot(0.27 * math.cos(a), 0.27 * math.sin(a), 0.030)
        m = np.flatnonzero(c.sel(obj=name) & (noise3(c.P * 4.0 + 3, 99) > 0.30) & (np.hypot(y, z) > R - 0.17))
        c.rgb[m] = MUD
    w = View(c, c.sel(obj="w_sprocket") & (c.P[:, 0] > 0.0) & (c.N[:, 0] > 0.10), y, z)
    for r, b in ((0.43, 0.022), (0.36, 0.016), (0.31, 0.016), (0.185, 0.016)):
        w.ring(0, 0, r, b)
    for k in range(18):
        a = 2 * math.pi * (k + 0.17) / 18
        w.bolt(0.485 * math.cos(a), 0.485 * math.sin(a), 0.024)
    for k in range(6):  # its segments
        a = 2 * math.pi * k / 6
        w.seg((0.43 * math.cos(a), 0.43 * math.sin(a)), (0.60 * math.cos(a), 0.60 * math.sin(a)), 0.020)
    for k in range(12):
        a = math.pi * (k + 0.5) / 6
        w.bolt(0.247 * math.cos(a), 0.247 * math.sin(a), 0.022)
    for name, r0 in (("w_roller", 0.125), ("w_carrier", 0.10)):
        w = View(c, c.sel(obj=name) & (c.N[:, 0] > 0.2), y, z)
        w.ring(0, 0, r0, 0.020)
        w.ring(0, 0, 0.048, 0.014)
        for k in range(5):
            a = 2 * math.pi * k / 5
            w.bolt(0.185 * math.cos(a), 0.185 * math.sin(a), 0.020)
        m = np.flatnonzero(c.sel(obj=name) & (c.mat == GRA) & (noise3(c.P * 7.0 + 8, 98) > 0.25))
        c.rgb[m] = MUD


def paint_atlas(objs, ao, draw, label=None, skip=()):
    for o in objs:  # a sunken panel's slanting rim is no chamfer
        at = o.data.attributes["Chamfer"].data
        for p in o.data.polygons:
            vs = [o.data.vertices[i].co for i in p.vertices]
            if at[p.index].value and p.area > 0.078 * max((vs[i] - vs[i - 1]).length for i in range(len(vs))):
                at[p.index].value = 0
    c = Paint(objs, ao)
    c.label = label
    obj = np.concatenate([np.full(len(o.data.polygons), i) for i, o in enumerate(objs)])
    c.fob_of = lambda fi: obj[fi]
    c.base_coat()
    c.light()
    draw(c)
    c.edges(skip=skip)
    c.shade()
    if any(o.name.startswith("Glass") for o in objs):
        c.glass_panes()
    return c.image_alpha()


# ---------------------------------------------------------------- the belt's texture
def tracks_texture(n=512):
    """u across the belt's section (megadozer_model.SECTION), v along it: two links per repeat, seamless in v."""
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    ang = y * 2 * math.pi
    ring = np.stack([np.cos(ang) * 1.6, np.sin(ang) * 1.6, x * 5.0], -1).reshape(-1, 3)
    tear = (noise3(ring * 1.3 + 3, 5) + 0.45 * noise3(ring * 3.7, 6)).reshape(n, n)
    fine = noise3(ring * (2.2, 2.2, 9) + 9, 7).reshape(n, n)
    iron = slate("#343A42")
    img = np.ones((n, n, 3)) * iron
    lv = np.mod(y * 2, 1.0)  # one link

    def put(m, col):
        img[m] = col
    out = (x > 0.09) & (x < 0.61)
    w = (x - 0.09) / 0.52  # across the outer face
    put(out, iron)
    put(out & (lv > 0.5), lift(iron, 0.82))
    put(out & (tear > 0.10) & ((lv < 0.30) | (lv > 0.70)), MUD)
    put(out & (abs(tear - 0.10) < 0.035) & ((lv < 0.30) | (lv > 0.70)), MUD_D)
    for row in (0.20, 0.80):  # double rows of bolts
        for cx in (0.13, 0.23, 0.77, 0.87):
            r = np.hypot((w - cx) * 1.03, (lv - row) * 0.357)
            put(out & (r < 0.034), INK)
            put(out & (r < 0.022), lift(iron, 2.0))
            put(out & (np.hypot((w - cx + 0.006) * 1.03, (lv - row - 0.02) * 0.357) < 0.009), SILVER)
    put(out & (abs(w - 0.5) < 0.16) & (abs(abs(lv - 0.5) - 0.30) < 0.020), lift(iron, 0.5))
    put(out & ((lv < 0.035) | (lv > 0.965)), INK)  # the gap between two shoes
    put(out & (lv > 0.035) & (lv < 0.065), lift(iron, 1.7))
    put(out & (lv > 0.30) & (lv < 0.70), lift(iron, 0.55))  # shadow round the grouser
    bar = out & (lv > 0.36) & (lv < 0.64)
    put(bar, lift(iron, 0.85))
    put(bar & (lv > 0.57), lift(iron, 1.35))
    top = bar & (lv > 0.43) & (lv < 0.57)
    put(top, SILVER * 0.86)  # worn bright
    put(top & (fine > 0.16), SILVER * 0.64)
    put(top & (fine < -0.30), np.clip(SILVER * 1.15, 0, 1))
    put(bar & (abs(abs(lv - 0.5) - 0.07) < 0.010), INK)
    put(bar & (abs(abs(lv - 0.5) - 0.14) < 0.012), INK)
    put(out & ((w < 0.012) | (w > 0.988)), INK)
    for a, b in ((0.0, 0.09), (0.61, 0.70)):  # the shoes' ends
        e = (x >= a) & (x < b)
        put(e, lift(iron, 0.75))
        put(e & (lv > 0.06) & (lv < 0.94), lift(iron, 1.25))
        put(e & (lv > 0.82) & (lv < 0.94), lift(iron, 2.0))
        put(e & (tear > 0.16), MUD)
        put(e & ((x - a < 0.008) | (b - x < 0.008)), INK)
        put(e & ((lv < 0.06) | (lv > 0.94)), INK)
    inn = x >= 0.70
    w = (x - 0.73) / 0.24
    put(inn, lift(iron, 0.62))
    put(inn & ((lv < 0.05) | (lv > 0.95)), INK)
    put(inn & (abs(lv - 0.5) < 0.02), INK)
    for cx in (0.30, 0.70):  # the chain's two rails with their bushings
        rail = inn & (abs(w - cx) < 0.085)
        put(inn & (abs(w - cx) < 0.11), INK)
        put(rail, lift(iron, 1.15))
        put(rail & (abs(w - cx) < 0.045), SILVER * 0.72)
        put(rail & ((lv < 0.06) | (lv > 0.94)), INK)
    put(inn & (abs(w - 0.5) < 0.11) & (abs(lv - 0.25) < 0.13), INK)
    put(inn & (abs(w - 0.5) < 0.11) & (abs(lv - 0.25) < 0.09), lift(iron, 1.5))
    return np.dstack([np.clip(img, 0, 1), np.ones((n, n))])
