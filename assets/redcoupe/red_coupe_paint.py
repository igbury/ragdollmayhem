# The red coupe's textures, on the K2PL tank's painter: every texel knows its 3D point, normal, material and face, so seams,
# stripes and reflections are drawn in metres. Both halves of the car share their texels (x >= 0 is painted).
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector as V

from red_coupe_model import *  # noqa: F403
from k2pl_paint import Canvas, View, bake_ao, lift, material, noise3, save_image, uv_islands  # noqa: E402,F401

INK, PINK, WHITE = hexc("#0D1014"), hexc("#FFD6D9"), hexc("#F4F0E4")
TONES = [hexc("#E8323A"), hexc("#D91E24"), hexc("#A8141C"), hexc("#7A0E18")]  # facing up, the paint, turned away, underneath
SHADE = hexc("#560A12")
STREAK, GLOW = hexc("#BFE8FF"), hexc("#26557F")


def unwrap(objs, boost, region=None):
    """Smart projection, one texel density; islands nobody looks at shrink, `boost` (by object) grows some."""
    bpy.context.scene.tool_settings.use_uv_select_sync = True
    select(objs)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.0, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    if region:  # cut the long islands, or they pack badly
        for o in objs:
            uv = o.data.uv_layers["UVMap"].data
            for p in o.data.polygons:
                for i in p.loop_indices:
                    uv[i].uv.x += 5 * region(p)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        uv, lm, lt = bm.loops.layers.uv["UVMap"], bm.faces.layers.int["Mat"], bm.faces.layers.int["Tag"]
        for isl in uv_islands(bm, uv):
            area = sum(f.calc_area() for f in isl)
            down = sum(f.calc_area() for f in isl if f.normal.z < -0.6) / max(area, 1e-9)
            k = boost.get(o.name, 1.0)
            if not o.name.startswith("w_"):
                k *= 0.5 if down > 0.7 else 1
            if all(f[lm] == DARK and f[lt] in (T_NONE, T_DIFF) for f in isl):
                k *= 0.45
            if any(f[lt] == T_FRAME for f in isl):
                k *= 1.25
            loops = [lp for f in isl for lp in f.loops]
            c = sum((lp[uv].uv for lp in loops), V((0, 0))) / len(loops)
            for lp in loops:
                lp[uv].uv = c + (lp[uv].uv - c) * k
        bm.to_mesh(o.data)
        bm.free()
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=0.0022, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")


class Paint(Canvas):
    def stroke(self, pts, width, col, taper=False, sel=None, a=1.0):
        """A line through 3D points; taper: thin at its ends. A number as the colour lifts what is there."""
        pts = [np.array(p) for p in pts]
        seg = [np.linalg.norm(b - a_) for a_, b in zip(pts, pts[1:])]
        total, s0 = sum(seg), 0.0
        for p, q, ln in zip(pts, pts[1:], seg):
            if ln < 1e-6:
                continue
            lo, hi = np.minimum(p, q) - width, np.maximum(p, q) + width
            k = np.flatnonzero(((self.P > lo) & (self.P < hi)).all(1) if sel is None else sel & ((self.P > lo) & (self.P < hi)).all(1))
            d = (q - p) / ln
            t = np.clip((self.P[k] - p) @ d, 0, ln)
            dist = np.linalg.norm(self.P[k] - p - t[:, None] * d, axis=1)
            u = (s0 + t) / total
            w = width * (np.clip(np.sin(np.pi * u), 0, 1) ** 0.5 if taper else 1)
            m = k[dist < w / 2]
            c = lift(self.base[m], col) if np.isscalar(col) else col
            self.rgb[m] += (c - self.rgb[m]) * a
            s0 += ln

    def base_coat(self):
        self.rgb = np.array(COLORS)[self.mat]

    def light(self):
        """Paint in four hard tones by direction; everything else in three."""
        z, red = self.N[:, 2], self.mat == RED
        k = np.where(z > 0.62, 1.22, np.where(z < -0.30, 0.62, 1.0))
        k = np.where((self.mat == SCREEN) | (self.tag == T_SPOKE), 1.0, k)
        self.rgb = np.clip(self.rgb * k[:, None], 0, 1)
        tone = np.where(z > 0.52, 0, np.where(z > -0.06, 1, np.where(z > -0.42, 2, 3)))
        self.rgb[red] = np.array(TONES)[tone[red]]
        self.base = self.rgb.copy()

    def edges(self, ink=0.011, pale=0.0075, skip=(), turn=0.72, hollow=0.72):
        """Pale strokes along convex edges, ink along open and hollow ones (the mirror line is neither)."""
        dash = noise3(self.P * 4.0, 31) > -0.34
        red = self.mat == RED
        up = np.where(red[:, None], hexc("#FF8087"), np.clip(self.base * 1.9 + 0.10, 0, 1))
        fi = 0
        for o in dict.fromkeys(f[0] for f in self.faces):
            bm = bmesh.new()
            bm.from_mesh(o.data)
            mirrored = not o.name.startswith("w_") and o.name != "Car_Glass"
            for f in bm.faces:
                t, tag, mat = self.of(fi), self.ftag[fi], self.fmat[fi]
                fi += 1
                if not len(t) or mat in (SCREEN, RUBBER) or tag in skip or (mat == DARK and tag != T_GRILLE):
                    continue
                P = self.P[t]
                for e in f.edges:
                    a, b = (np.array(v.co) for v in e.verts)
                    if mirrored and abs(a[0]) < 1e-3 and abs(b[0]) < 1e-3:
                        continue
                    d = b - a
                    s = np.clip(((P - a) @ d) / max(d @ d, 1e-12), 0, 1)
                    dist = np.linalg.norm(P - a - s[:, None] * d, axis=1)
                    ang = e.calc_face_angle_signed(0) if len(e.link_faces) == 2 else -9
                    if ang < -hollow:
                        self.rgb[t[dist < ink]] = INK
                    elif ang > turn and self.N[t, 2].mean() > -0.5:
                        m = t[(dist < pale) & dash[t]]
                        self.rgb[m] += (up[m] - self.rgb[m]) * 0.85
            bm.free()

    def shade(self, far=0.50):
        """Hard ambient shadow, hatched where it is deep; ink in the creases."""
        red = self.mat == RED
        plain = (self.mat != SCREEN) & (self.mat != LENS)
        m = red & (self.far < far) & (self.N[:, 2] > -0.42)
        self.rgb[m] = np.minimum(self.rgb[m], TONES[3])
        self.rgb[plain & ~red & (self.far < far)] *= 0.72
        hatch = np.mod(self.P @ np.array([1.0, 1.0, 1.25]), 0.044) < 0.012
        self.rgb[red & (self.far < far - 0.10) & hatch] = SHADE
        self.rgb[plain & ~red & (self.far < far - 0.16) & hatch] *= 0.55
        self.rgb[plain & (self.near < 0.34)] = INK


# ---------------------------------------------------------------- the paint
def paint_body(S):
    def draw(c):
        red = c.mat == RED
        ring = lambda pts: S.line("ring", pts)  # noqa: E731
        # reflections: sharp pale bands that follow the panels
        for pts, w in (([(A(3), 1.86), (A(11), 1.86)], 0.020), ([(A(12), 1.86), (D(4), 1.86)], 0.017), ([(D(5), 1.86), (B(3), 1.86)], 0.015),
                       ([(B(4), 1.84), (B(11), 1.80)], 0.020), ([(A(13), 7.86), (D(5), 7.86)], 0.014), ([(D(6), 7.86), (B(0), 7.86)], 0.012),
                       ([(T(7.0), 4.82), (T(3.0), 4.82)], 0.016), ([(0, 3.55), (4.4, 3.55)], 0.018), ([(5.4, 3.5), (7.6, 3.45)], 0.014),
                       ([(A(6), 0.30), (A(12), 0.35)], 0.016), ([(B(4), 0.25), (B(10), 0.25)], 0.020)):
            c.stroke(ring(pts), w, PINK, taper=True, sel=red)
        for pts, w in (([(1.4, 1.70), (7.0, 1.70)], 0.022), ([(8.2, 1.70), (12.0, 1.70)], 0.014), ([(2.6, 7.2), (7.5, 7.0)], 0.028)):
            c.stroke(S.line("hood", pts), w, PINK, taper=True, sel=red)
        for pts, w in (([(3.2, 5.5), (7.0, 5.5)], 0.020), ([(8.4, 5.5), (14.5, 5.5)], 0.016), ([(3.6, 2.9), (6.0, 2.9)], 0.014), ([(0.4, 5.45), (2.5, 5.45)], 0.014)):
            c.stroke(S.line("gh", pts), w, PINK, taper=True, sel=red)
        # darker crimson bands: the hood's valley, under the shoulder
        c.stroke(S.line("hood", [(1.8, 3.35), (6.0, 3.35)]), 0.030, TONES[2], taper=True, sel=red)
        c.stroke(S.line("hood", [(11.2, 3.3), (14.4, 3.2)]), 0.024, TONES[2], taper=True, sel=red)
        # three slanted black stripes over the rear of the door and the sill, narrowing downwards
        for s in (View(c, red & (c.N[:, 0] > 0.25) & (c.P[:, 2] < 0.86), c.P[:, 1], c.P[:, 2]),):
            for j in range(3):
                v = (s.v - 0.17) / (0.800 - 0.17)
                mid = 0.015 + 0.150 * j + 0.300 * v
                half = 0.008 + 0.037 * np.clip(v, 0, 1)
                s.put((abs(s.u - mid) < half) & (v > 0) & (s.v < 0.800), INK)
                s.put((abs(s.u - mid + half * 0.55) < 0.005) & (v > 0.12) & (s.v < 0.780), hexc("#3A3F47"))
        # seams: door, hood, bumpers, boot lid, sill
        for pts in ([(D(1) + 0.45, 0.02), (D(1) + 0.45, 2.0), (D(1) + 0.20, 6.0), (D(1) + 0.35, 7.0)], [(D(7) + 0.10, 0.02), (D(7) + 0.10, 3.0), (D(6) + 0.6, 6.4), (D(6) + 0.3, 7.0)],
                    [(D(1) + 0.35, 7.0), (D(6) + 0.3, 7.0)], [(A(1) + 0.4, 3.0), (A(1) + 0.4, 6.9)], [(B(11) + 0.6, 3.0), (B(11) + 0.4, 6.9)],
                    [(5, 3.0), (4.5, 3.75)], [(A(13) + 0.1, 0.4), (A(13) + 0.1, 3)], [(0, 0.45), (5.0, 0.45)], [(5.0, 0.45), (5.2, 1)], [(8.6, 1), (8.6, 0)]):
            c.stroke(ring(pts), 0.010, INK, sel=red)
            c.stroke([p + V((0, 0.0085, -0.0015)) for p in ring(pts)], 0.004, PINK, sel=red, a=0.6)
        for patch, pts in (("hood", [(0.6, 8), (2.2, 7.5), (15, 7.6)]), ("deck", [(0.0, 7.0), (2, 7.0)]), ("shelf", [(17, 1.0), (17, 2.0)]), ("gh", [(16.9, 8), (17, 9)]), ("hood", [(14.6, 0), (14.6, 7.5)])):
            c.stroke(S.line(patch, pts), 0.010, INK, sel=red)
        c.stroke(S.line("gh", [(0.4, 8.5), (13.2, 8.5)]), 0.034, INK, sel=red)  # under the door glass
        # fuel cap on the rear fender
        p = np.array(S.at("ring", B(4) + 0.3, 1.45))
        d = np.linalg.norm(c.P - p, axis=1)
        c.rgb[red & (d < 0.062)] = TONES[0]
        c.rgb[red & (abs(d - 0.062) < 0.0055)] = INK
        c.rgb[red & (abs(d - 0.046) < 0.003) & (c.P[:, 1] < p[1]) & (c.P[:, 2] > p[2])] = PINK
        # carbon ducktail
        g = np.flatnonzero(c.mat == GRAPH)
        c.rgb[g[np.mod(c.P[g, 0] * 1.0 + c.P[g, 1] + c.P[g, 2] * 0.6, 0.034) < 0.013]] *= 1.35
        # ink round the arches' lip, a dark lip return
        for a0 in (A, B):
            c.stroke(ring([(a0(k), 7.0) for k in range(1, 13)]), 0.008, INK, sel=red)
            c.stroke(ring([(a0(k), 8.0) for k in range(1, 13)]), 0.009, PINK, sel=red & (c.N[:, 0] > 0.6), taper=True)
            lip = np.array([S.g["ring"][a0(k)][10] for k in range(14)])
            mid = np.array([0, FA if a0 is A else RA, ZC])
            rr = np.hypot(c.P[:, 1] - mid[1], c.P[:, 2] - mid[2])
            c.rgb[red & (abs(rr - AR) < 0.006) & (c.N[:, 0] < 0.55) & (c.P[:, 0] > lip[:, 0].min() - 0.02)] = TONES[3]
    return draw


# ---------------------------------------------------------------- trim, wheels, cabin
def hexgrid(u, v, s):
    """Distance from the nearest honeycomb wall (0 on it), cells s across."""
    u, v = u / s, v / s
    best = None
    for du, dv in ((0, 0), (0.5, 0.8660254)):
        a = u - du - np.round(u - du)
        b = v - dv - np.round((v - dv) / 1.7320508) * 1.7320508
        h = np.maximum(abs(a), abs(a) * 0.5 + abs(b) * 0.8660254)
        best = h if best is None else np.minimum(best, h)
    return (0.5 - best) * s


def paint_details(c):
    g = np.flatnonzero(c.sel(tag=T_GRILLE))
    n, p = abs(c.N[g]), c.P[g]
    ax = n.argmax(1)
    u = np.where(ax == 0, p[:, 1], p[:, 0])
    v = np.where(ax == 2, p[:, 1], p[:, 2])
    w = hexgrid(u, v, 0.046)
    c.rgb[g] = INK
    c.rgb[g[w < 0.0065]] = lift(COLORS[GRAPH], 1.35)
    c.rgb[g[(w < 0.0025)]] = lift(COLORS[GRAPH], 2.4)
    # carbon weave on the splitter, the skirts and the diffuser
    for m in (np.flatnonzero((c.mat == GRAPH) & (c.tag == T_NONE) & (c.ob == c.name.index("Car_Trim_Vents"))), np.flatnonzero(c.tag == T_DIFF)):
        c.rgb[m[np.mod(c.P[m] @ np.array([1, 1, 0.8]), 0.036) < 0.014]] *= 1.30
    # exhaust tips: a hot ring
    e = np.flatnonzero((c.mat == METAL) & (c.ob == c.name.index("Car_Trim_Vents")) & (c.P[:, 1] > 1.9))
    c.rgb[e[c.P[e, 1] < 2.215]] *= 0.60
    c.rgb[e[abs(c.P[e, 1] - 2.215) < 0.005]] = INK
    c.rgb[e[abs(c.P[e, 1] - 2.240) < 0.006]] = lift(COLORS[METAL], 1.6)
    # wheel
    k = np.flatnonzero(c.sel(obj="w_wheel"))
    x, y, z = c.P[k].T
    r, a = np.hypot(y, z), np.arctan2(z, y)
    tag, mat = c.tag[k], c.mat[k]

    def put(m, col):
        c.rgb[k[m]] = col
    rub = COLORS[RUBBER]
    tread = tag == T_TREAD
    put(tread, lift(rub, 1.0))
    s = np.mod(a / (2 * math.pi) * 36 + abs(x) * 9, 1)  # slanted lugs, two straight grooves
    put(tread & (s < 0.16), INK)
    put(tread & (s > 0.16) & (s < 0.24), lift(rub, 2.1))
    put(tread & ((abs(x) < 0.007) | (abs(abs(x) - 0.048) < 0.006)), INK)
    put(tread & (abs(abs(x) - 0.058) < 0.004), lift(rub, 2.1))
    sw = tag == T_SIDEWALL
    out = sw & (x > 0)
    put(out & (r > 0.300), lift(rub, 1.25))
    put(out & (abs(r - 0.331) < 0.004), INK)
    put(out & (abs(r - 0.322) < 0.004), lift(rub, 2.3))
    put(out & (abs(r - 0.288) < 0.003), lift(rub, 1.8))
    for a0 in (math.radians(38), math.radians(218)):  # glints on the sidewall
        d = abs((a - a0 + math.pi) % (2 * math.pi) - math.pi)
        put(out & (r > 0.283) & (r < 0.312) & (d < 0.36 - abs(r - 0.297) * 8), lift(rub, 2.6))
    sp = tag == T_SPOKE
    face = c.N[k, 0] > 0.62
    put(sp & face, lift(COLORS[RIM], 1.60))
    put(sp & ~face, lift(COLORS[RIM], 0.62))
    put(sp & face & (r > 0.254), lift(COLORS[RIM], 2.3))
    put((sp | sw) & (x > 0) & (abs(r - 0.2715) < 0.0035), INK)
    put(sp & face & (r > 0.10) & (r < 0.135) & (mat == RIM), lift(COLORS[RIM], 1.15))
    d = tag == T_DISC
    put(d, COLORS[DISC])
    put(d & (np.mod(a / (2 * math.pi) * 12 + r * 5, 1) < 0.10) & (r > 0.10) & (r < 0.188), lift(COLORS[DISC], 0.45))
    put(d & (abs(r - 0.195) < 0.006), lift(COLORS[DISC], 1.35))
    put(d & (r < 0.095), lift(COLORS[DISC], 0.55))
    put(d & (abs(r - 0.097) < 0.004), INK)
    gl = abs((a - math.radians(40) + math.pi / 2) % math.pi - math.pi / 2)
    put(d & (gl < 0.16) & (r > 0.10) & (r < 0.188), lift(COLORS[DISC], 1.3))
    h = tag == T_HUB
    put(h & (r < 0.024), lift(COLORS[METAL], 1.35))
    put(h & (abs(r - 0.027) < 0.003), INK)
    for j in range(5):  # nuts round the plain cap
        q = 2 * math.pi * (j + 0.5) / 5 + math.pi / 2
        dd = np.hypot(y - 0.049 * math.cos(q), z - 0.049 * math.sin(q))
        put(h & (dd < 0.0075), INK)
        put(h & (dd < 0.0045), lift(COLORS[METAL], 1.5))
    # calipers: ribs and a bright edge
    k = np.flatnonzero(c.sel(obj="w_caliper"))
    x, y, z = c.P[k].T
    r, a = np.hypot(y, z), np.arctan2(z, y)
    c.rgb[k[(abs(abs(a) - 0.30) < 0.02) & (x > -0.01)]] = INK
    c.rgb[k[(abs(r - 0.205) < 0.004) & (x > 0.0)]] = hexc("#FFE08A")
    for q in (-0.48, 0.48):
        dd = np.hypot(y - 0.176 * math.cos(q), z - 0.176 * math.sin(q))
        c.rgb[k[(dd < 0.013) & (x > 0)]] = INK
        c.rgb[k[(dd < 0.008) & (x > 0)]] = lift(COLORS[METAL], 1.4)
    # seats: quilted, a red band down the middle; the screen
    s = np.flatnonzero(c.tag == T_SEAT)
    x, y, z = c.P[s].T
    flow = y + z
    c.rgb[s[abs(x - 0.395) < 0.050]] = COLORS[ACCENT]
    c.rgb[s[np.mod(flow, 0.085) < 0.010]] = INK
    c.rgb[s[abs(abs(x - 0.395) - 0.053) < 0.004]] = INK
    c.rgb[s[abs(abs(x - 0.395) - 0.145) < 0.004]] = lift(COLORS[SEAT], 2.0)
    k = np.flatnonzero(c.mat == SCREEN)
    x, z = c.P[k, 0], c.P[k, 2]
    c.rgb[k] = hexc("#0E2C42")
    c.rgb[k[(abs(z - 0.775 - 0.03 * np.sin(x * 60)) < 0.006)]] = COLORS[SCREEN]
    c.rgb[k[(z > 0.815) & (x > 0.02) & (x < 0.085)]] = COLORS[SCREEN]
    c.rgb[k[(z < 0.735) & (np.mod(x, 0.03) < 0.018)]] = COLORS[CALIPER]
    # frames: one hard lit edge on what faces up
    m = np.flatnonzero((c.tag == T_FRAME) & (c.N[:, 2] > 0.55))
    c.rgb[m] = lift(COLORS[GRAPH], 1.5)


def paint_atlas(objs, ao, draw, **edge):
    c = Paint(objs, ao)
    c.base_coat()
    c.light()
    draw(c)
    c.edges(**edge)
    c.shade()
    return c.image()


def paint_glass(objs):
    """Colour and alpha: tinted navy panes with slanted pale streaks, an ink rim; nearly clear covers over the lamps."""
    c = Paint(objs, np.ones((2048 * 2048, 2), np.float32))
    lens = c.mat == LENS
    x, y, z = c.P.T
    side = abs(c.N[:, 0]) > 0.55
    t = np.where(side, y * 1.0 + z * 1.15, x * 0.80 - y * 0.75)  # slanted alike all round
    streak = np.zeros(len(x), bool)
    soft = np.zeros(len(x), bool)
    for lo, w in ((0.02, 0.070), (0.115, 0.022), (0.74, 0.10), (0.87, 0.026), (1.50, 0.08), (-0.62, 0.075), (-0.515, 0.02), (-1.22, 0.10), (-1.10, 0.025)):
        streak |= (t > lo) & (t < lo + w)
        soft |= (t > lo - 0.075) & (t < lo)
    c.rgb = np.where(soft[:, None], GLOW * 0.55 + COLORS[GLASS] * 0.45, COLORS[GLASS])
    alpha = np.full(len(x), 0.80)
    c.rgb[streak], alpha[streak] = STREAK, 0.92
    q = np.mod(x * np.sign(x) * 0.9 + z * 0.9 - y * 0.35, 0.21)
    c.rgb[lens], alpha[lens] = hexc("#DDF1FA"), 0.05
    m = lens & (q < 0.030)
    c.rgb[m], alpha[m] = WHITE, 0.80
    fi = 0
    for o in dict.fromkeys(f[0] for f in c.faces):
        bm = bmesh.new()
        bm.from_mesh(o.data)
        for f in bm.faces:
            k = c.of(fi)
            fi += 1
            for e in f.edges:
                if len(e.link_faces) > 1 or not len(k):
                    continue
                a, b = (np.array(v.co) for v in e.verts)
                d = b - a
                s = np.clip(((c.P[k] - a) @ d) / max(d @ d, 1e-12), 0, 1)
                m = k[np.linalg.norm(c.P[k] - a - s[:, None] * d, axis=1) < (0.006 if f[bm.faces.layers.int["Mat"]] == LENS else 0.011)]
                c.rgb[m], alpha[m] = INK, 1.0
        bm.free()
    img = c.image()
    c.rgb = np.repeat(alpha[:, None], 3, 1)
    img[..., 3] = c.image()[..., 0]
    return img.reshape(512, 2, 512, 2, 4).mean((1, 3))
