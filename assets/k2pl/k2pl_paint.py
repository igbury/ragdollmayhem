# The K2PL tank's textures. The atlases are painted by numpy straight from the geometry: every texel knows its 3D point,
# normal, material and face, so camo, panel lines and lettering are drawn in metres. Only the ambient occlusion comes
# from Cycles. Used by k2pl.py.
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "bike")]
from cosmic_bike import uv_islands  # noqa: E402
from k2pl_model import *  # noqa: E402,F403

YELLOW, RED = hexc("#F2B21B"), hexc("#C0202C")
CYAN, NAVY = hexc("#2FB4D6"), hexc("#0E2C42")
STEELC, METALC, RUBBERC, APSC, CANVASC = (COLORS[k] for k in (STEEL, METAL, RUBBER, APS, CANVAS))


def lift(c, k):
    return np.clip(np.asarray(c) * k, 0, 1)


# ---------------------------------------------------------------- UVs
def openness(p, n, tree):
    """How much of the hemisphere over a point is clear for 1 m (0..1)."""
    u, v = basis(n)
    hit = 0
    for k in range(24):
        r, a = math.sqrt((k + 0.5) / 24), k * 2.39996
        d = u * (r * math.cos(a)) + v * (r * math.sin(a)) + n * math.sqrt(1 - r * r)
        hit += tree.ray_cast(p + n * 0.012, d, 1.0)[0] is not None
    return 1 - hit / 24


def unwrap(objs, boost, tree):
    """Smart projection, one texel density, then islands scaled by object and by how openly they can be seen, packed together."""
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
        for isl in uv_islands(bm, uv):
            area = sum(f.calc_area() for f in isl)
            down = sum(f.calc_area() for f in isl if f.normal.z < -0.6) / max(area, 1e-9)
            k = boost.get(o.name, 1.0) * (0.45 if down > 0.7 else 1.0) * (0.6 if all(f[lm] == DARK for f in isl) else 1.0)
            if any(f[lt] >= T_FLAGS for f in isl):
                k *= 1.6
            elif not o.name.startswith("w_") and not any(f[lt] in (T_LOUVRE, T_EXHAUST) for f in isl):
                see = sum(openness(f.calc_center_median() + o.location, f.normal, tree) * f.calc_area() for f in isl) / max(area, 1e-9)
                k *= 0.35 + 0.65 * min(max((see - 0.12) / 0.40, 0), 1)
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


# ---------------------------------------------------------------- ambient occlusion (Cycles), near and far in one bake
def bake_ao(objs, occluders, name, dist=(0.05, 0.42)):
    img = bpy.data.images.new(name, SIZE, SIZE, alpha=False, float_buffer=True)
    img.colorspace_settings.name = "Non-Color"
    m = bpy.data.materials.new("AO")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    comb = nt.nodes.new("ShaderNodeCombineColor")
    for k, d in enumerate(dist):
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 32
        ao.inputs["Distance"].default_value = d
        nt.links.new(ao.outputs["AO"], comb.inputs[k])
    em, out, tgt = (nt.nodes.new(t) for t in ("ShaderNodeEmission", "ShaderNodeOutputMaterial", "ShaderNodeTexImage"))
    nt.links.new(comb.outputs[0], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    tgt.image = img
    nt.nodes.active = tgt
    for o in bpy.data.objects:
        o.hide_render = o not in objs and o not in occluders
    for o in objs:
        o.data.materials.clear()
        o.data.materials.append(m)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device, sc.cycles.samples = "CPU", 8
    select(objs)
    bpy.ops.object.bake(type="EMIT", margin=4, use_clear=True)
    px = np.empty(SIZE * SIZE * 4, np.float32)
    img.pixels.foreach_get(px)
    for o in bpy.data.objects:
        o.hide_render = False
    bpy.data.images.remove(img)
    a = px.reshape(SIZE, SIZE, 4)[..., :2]
    b = a.copy()  # a small blur, so that thresholds draw clean edges
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        b += np.roll(a, (dy, dx), (0, 1))
    return (b / 5).repeat(SS, 0).repeat(SS, 1).reshape(-1, 2)


# ---------------------------------------------------------------- the canvas: texels with their 3D point
def noise3(p, seed):
    """Perlin noise, vectorised."""
    rng = np.random.default_rng(seed)
    perm = np.tile(rng.permutation(256), 3)
    g = rng.normal(size=(256, 3))
    g /= np.linalg.norm(g, axis=1, keepdims=True)
    i = np.floor(p).astype(int)
    f = p - i
    i &= 255
    w = f * f * f * (f * (f * 6 - 15) + 10)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = g[perm[perm[perm[i[:, 0] + dx] + i[:, 1] + dy] + i[:, 2] + dz]]
                d = f - (dx, dy, dz)
                k = (w[:, 0] if dx else 1 - w[:, 0]) * (w[:, 1] if dy else 1 - w[:, 1]) * (w[:, 2] if dz else 1 - w[:, 2])
                out = out + k * (h * d).sum(1)
    return out


class View:
    """Some texels of a canvas with flat coordinates, in metres."""

    def __init__(self, c, sel, u, v):
        self.c, self.i = c, np.flatnonzero(sel)
        self.u, self.v = u[self.i], v[self.i]

    def put(self, mask, col, a=1.0):
        k = self.i[mask]
        col = lift(self.c.base[k], col) if np.isscalar(col) else np.asarray(col)  # a number: the colour underneath, lifted
        self.c.rgb[k] += (col - self.c.rgb[k]) * a

    def seg(self, p, q, w, col=INK):
        a, b = self.u - p[0], self.v - p[1]
        du, dv = q[0] - p[0], q[1] - p[1]
        t = np.clip((a * du + b * dv) / max(du * du + dv * dv, 1e-12), 0, 1)
        self.put((a - t * du) ** 2 + (b - t * dv) ** 2 < w * w / 4, col)

    def rect(self, u0, u1, v0, v1, col=INK, a=1.0):
        self.put((self.u > u0) & (self.u < u1) & (self.v > v0) & (self.v < v1), col, a)

    def frame(self, u0, u1, v0, v1, w, col=INK):
        for p, q in (((u0, v0), (u1, v0)), ((u1, v0), (u1, v1)), ((u1, v1), (u0, v1)), ((u0, v1), (u0, v0))):
            self.seg(p, q, w, col)

    def dot(self, u, v, r, col=INK):
        self.put((self.u - u) ** 2 + (self.v - v) ** 2 < r * r, col)

    def bolt(self, u, v, r=0.016, lean=1.0):
        """`lean`: what one metre of v is along the plate (a sloped plate drawn in x, z)."""
        a, b = self.u - u, (self.v - v) * lean
        self.put(a ** 2 + b ** 2 < r * r, INK)
        k = self.i[(a + r * 0.2) ** 2 + (b - r * 0.2) ** 2 < (r * 0.5) ** 2]
        self.c.rgb[k] = np.clip(self.c.base[k] * 1.7 + 0.06, 0, 1)

    def ring(self, u, v, r, w, col=INK):
        self.put(abs(np.hypot(self.u - u, self.v - v) - r) < w / 2, col)

    def stamp(self, mask, u0, u1, v0, v1, col):
        h, w = mask.shape
        x, y = (self.u - u0) / (u1 - u0) * w, (self.v - v0) / (v1 - v0) * h
        ok = (x >= 0) & (x < w) & (y >= 0) & (y < h)
        a = np.zeros(len(x))
        a[ok] = mask[y[ok].astype(int), x[ok].astype(int)]
        self.c.rgb[self.i] += (np.asarray(col) - self.c.rgb[self.i]) * a[:, None]


class Canvas:
    def __init__(self, objs, ao):
        n = SIZE * SS
        fid, pos, nrm = np.full(n * n, -1, np.int32), np.zeros((n * n, 3), np.float32), np.zeros((n * n, 3), np.float32)
        self.faces, self.name = [], []  # per face id: (object, polygon); per object: name
        mats, tags, chs, obj = [], [], [], []
        for oi, o in enumerate(objs):
            me = o.data
            me.calc_loop_triangles()
            off = np.zeros(3) if o.name.startswith("w_") else np.array(o.location)
            co = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get("co", co)
            co = co.reshape(-1, 3) + off
            uv = np.empty(len(me.loops) * 2)
            me.uv_layers["UVMap"].data.foreach_get("uv", uv)
            uv = uv.reshape(-1, 2) * n - 0.5
            cn = np.array([c.vector[:] for c in me.corner_normals])
            vi = np.array([lp.vertex_index for lp in me.loops])
            base = len(self.faces)
            self.faces += [(o, p.index) for p in me.polygons]
            self.name.append(o.name)
            for lst, key in ((mats, "Mat"), (tags, "Tag"), (chs, "Chamfer")):
                a = np.empty(len(me.polygons), np.int32)
                me.attributes[key].data.foreach_get("value", a)
                lst.append(a)
            obj.append(np.full(len(me.polygons), oi))
            for t in me.loop_triangles:
                ls = list(t.loops)
                (ax, ay), (bx, by), (cx, cy) = uv[ls]
                det = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
                if abs(det) < 1e-9:
                    continue
                x0, x1 = int(max(min(ax, bx, cx) - 1, 0)), int(min(max(ax, bx, cx) + 2, n - 1))
                y0, y1 = int(max(min(ay, by, cy) - 1, 0)), int(min(max(ay, by, cy) + 2, n - 1))
                gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
                w1 = ((gx - ax) * (cy - ay) - (cx - ax) * (gy - ay)) / det
                w2 = ((bx - ax) * (gy - ay) - (gx - ax) * (by - ay)) / det
                w0 = 1 - w1 - w2
                e = [0.8 * math.hypot(*d) / abs(det) for d in ((cx - bx, cy - by), (cx - ax, cy - ay), (bx - ax, by - ay))]
                near = (w0 > -e[0]) & (w1 > -e[1]) & (w2 > -e[2])
                inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
                k = (gy * n + gx)
                ok = near & (inside | (fid[k] < 0))
                k = k[ok]
                w = np.stack([w0[ok], w1[ok], w2[ok]], 1)
                fid[k] = base + t.polygon_index
                pos[k] = w @ co[vi[ls]]
                nrm[k] = w @ cn[ls]
        self.n, self.idx = n, np.flatnonzero(fid >= 0)
        self.fid, self.P = fid[self.idx], pos[self.idx].astype(np.float64)
        N = nrm[self.idx].astype(np.float64)
        self.N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        self.fmat, self.ftag, self.fch, fob = (np.concatenate(a) for a in (mats, tags, chs, obj))
        self.mat, self.tag, self.ch, self.ob = (a[self.fid] for a in (self.fmat, self.ftag, self.fch, fob))
        order = np.argsort(self.fid, kind="stable")
        cut = np.searchsorted(self.fid[order], np.arange(len(self.faces) + 1))
        self.of = lambda f: order[cut[f]:cut[f + 1]]
        self.near, self.far = ao[self.idx].T
        area = sum(p.area for o in objs for p in o.data.polygons)
        print("canvas", len(self.faces), "faces, atlas filled", round(len(self.idx) / n / n, 3), "px per m",
              round(math.sqrt(len(self.idx) / SS / SS / area)))

    def sel(self, tag=None, obj=None, n=None):
        m = np.ones(len(self.idx), bool)
        if tag is not None:
            m &= self.tag == tag
        if obj is not None:
            m &= self.ob == self.name.index(obj)
        if n is not None:
            a = np.asarray(n, float)
            m &= self.N @ (a / np.linalg.norm(a)) > 0.72
        return m

    def side(self, s, **kw):
        """Looking at the tank's side from outside: u runs to the viewer's right."""
        return View(self, self.sel(n=(s, 0, 0), **kw), self.P[:, 1] * s, self.P[:, 2])

    def top(self, **kw):
        return View(self, self.sel(n=(0, 0, 1), **kw), self.P[:, 0], self.P[:, 1])

    def base_coat(self):
        self.rgb = np.array(COLORS)[self.mat]
        camo = np.flatnonzero(self.mat == CAMO)
        p = self.P[camo] * (0.62, 0.56, 0.80)
        p = p + 0.30 * np.stack([noise3(p * 1.9 + 7.3, 11), noise3(p * 1.9 + 3.1, 12), noise3(p * 1.9 + 9.7, 13)], 1)
        g, b = noise3(p + 41.3, 5), noise3(p + 17.9, 23)
        col = np.where((b > 0.07)[:, None], BROWN, OLIVE)
        col = np.where((g > 0.10)[:, None], GRAPHITE, col)
        self.rgb[camo] = col
        for t, c in ((T_GREEN, OLIVE * 0.92), (T_FLAGS, RED), (T_FLAGS + 1, YELLOW), (T_FLAGS + 2, WHITE)):
            self.rgb[self.tag == t] = c

    def light(self):
        """Two hard tones by direction, a brighter one for what faces the sky."""
        k = np.where(self.N[:, 2] > 0.62, 1.16, np.where(self.N[:, 2] < -0.30, 0.64, 1.0))
        k = np.where((self.mat == GLASS) | (self.tag >= T_FLAGS), 1.0, k)
        self.rgb = np.clip(self.rgb * k[:, None], 0, 1)
        self.base = self.rgb.copy()

    def edges(self):
        """The curvature pass, taken from the mesh itself: light strokes on convex edges (broken up, as if by hand),
        ink where a plate stands on another one or turns inwards, bolts and a groove on the plates."""
        dash = noise3(self.P * 5.0, 31) > -0.36
        up = np.clip(self.base * 1.55 + 0.075, 0, 1)
        k = np.flatnonzero((self.ch == 1) & dash & (self.N[:, 2] > -0.45) & (self.mat != DARK) & (self.mat != RUBBER))
        self.rgb[k] += (up[k] - self.rgb[k]) * 0.72
        fi = 0
        for o in dict.fromkeys(f[0] for f in self.faces):
            bm = bmesh.new()
            bm.from_mesh(o.data)
            lc = bm.faces.layers.int["Chamfer"]
            off = V() if o.name.startswith("w_") else o.location
            for f in bm.faces:
                t, tag, mat, ch = self.of(fi), self.ftag[fi], self.fmat[fi], self.fch[fi]
                fi += 1
                if not len(t) or mat == GLASS or tag >= T_FLAGS:
                    continue
                P = self.P[t]
                dmin, dark = np.full(len(t), 9.0), np.zeros(len(t), bool)
                for e in f.edges:
                    a, b = (np.array(v.co + off) for v in e.verts)
                    d = b - a
                    s = np.clip(((P - a) @ d) / max(d @ d, 1e-12), 0, 1)
                    dist = np.linalg.norm(P - a - s[:, None] * d, axis=1)
                    dmin = np.minimum(dmin, dist)
                    turn = e.calc_face_angle_signed(0) if len(e.link_faces) == 2 else -9
                    if turn < -0.5 and (turn == -9 or not ch):
                        dark |= dist < 0.009
                    elif turn > 0.5 and not ch and not any(g[lc] for g in e.link_faces) and mat in (CAMO, METAL, STEEL, CANVAS):
                        m = t[(dist < 0.008) & dash[t]]
                        self.rgb[m] += (up[m] - self.rgb[m]) * 0.55
                self.rgb[t[dark]] = INK
                if not ch and tag in (T_TILE, T_PANEL, T_BOX, T_BLOWOFF) and len(f.verts) == 4 and f.calc_area() > 0.02:
                    if tag != T_TILE and f.calc_area() > 0.06:
                        self.rgb[t[abs(dmin - 0.034) < 0.0055]] = INK
                        m = t[abs(dmin - 0.045) < 0.0045]
                        self.rgb[m] += (up[m] - self.rgb[m]) * 0.5
                    ins = 0.034 if tag == T_TILE else 0.07
                    vs = [v.co + off for v in f.verts]
                    for i, p in enumerate(vs):  # a bolt in every corner
                        q, r = vs[i - 1] - p, vs[(i + 1) % 4] - p
                        if min(q.length, r.length) < ins * 2.6:
                            continue
                        dd = np.linalg.norm(P - np.array(p + q.normalized() * ins + r.normalized() * ins), axis=1)
                        self.rgb[t[dd < 0.0155]] = INK
                        self.rgb[t[dd < 0.007]] = up[t[dd < 0.007]]
            bm.free()

    def shade(self):
        """Hard ambient shadow with hatching in its depth, ink in the creases."""
        plain = (self.mat != GLASS) & (self.tag < T_FLAGS)
        self.rgb[plain & (self.far < 0.52) & (self.N[:, 2] > -0.3)] *= 0.70  # undersides are dark already
        hatch = np.mod(self.P @ np.array([1.0, 1.0, 1.25]), 0.062) < 0.019
        self.rgb[plain & (self.far < 0.42) & hatch] *= 0.42
        self.rgb[plain & (self.near < 0.40)] = INK

    def glass(self):
        """Every pane on its own: navy to cyan in two hard steps, a sharp white diagonal, an ink rim."""
        for fi, (o, pi) in enumerate(self.faces):
            t = self.of(fi)
            if self.fmat[fi] != GLASS or not len(t):
                continue
            n = np.array(o.data.polygons[pi].normal)
            u = np.cross((0, 0, 1), n) if abs(n[2]) < 0.9 else np.array([1.0, 0, 0])
            u /= np.linalg.norm(u)
            a, b = self.P[t] @ u, self.P[t] @ np.cross(n, u)
            big = o.name.endswith("_Turret") and np.ptp(b) > 0.10  # the two main sights are greener
            a, b = ((x - x.min()) / max(np.ptp(x), 1e-6) for x in (a, b))
            hi = CYAN + (hexc("#3FD08A") - CYAN) * (0.4 if big else 0.0)
            col = np.where((b > 0.62)[:, None], hi, np.where((b > 0.30)[:, None], (hi + NAVY) / 2, NAVY))
            d = a - b * 0.45
            col = np.where(((d > 0.16) & (d < 0.30) | (d > 0.36) & (d < 0.41))[:, None], WHITE, col)
            rim = np.minimum(np.minimum(a, 1 - a), np.minimum(b, 1 - b)) < 0.05
            self.rgb[t] = np.where(rim[:, None], INK, col)

    def image(self):
        n = self.n
        img, have = np.zeros((n * n, 3)), np.zeros(n * n, bool)
        img[self.idx], have[self.idx] = np.clip(self.rgb, 0, 1), True
        img, have = img.reshape(n, n, 3), have.reshape(n, n)
        for _ in range(14):  # bleed the islands outwards, so that mipmaps pick up no background
            acc, cnt = np.zeros_like(img), np.zeros((n, n))
            for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
                h = np.roll(have, d, ax)
                acc += np.roll(img, d, ax) * h[..., None]
                cnt += h
            new = ~have & (cnt > 0)
            img[new] = acc[new] / cnt[new][:, None]
            have |= new
        img[~have] = self.rgb.mean(0)
        return np.dstack([img.reshape(SIZE, SS, SIZE, SS, 3).mean((1, 3)), np.ones((SIZE, SIZE))])


# ---------------------------------------------------------------- what is drawn on the hull and on the turret
def checker(view, u, v, h):
    """The Polish chequered square, small and discreet."""
    view.rect(u - h, u + h, v - h, v + h, WHITE)
    view.rect(u - h, u, v, v + h, RED)
    view.rect(u, u + h, v - h, v, RED)
    view.frame(u - h, u + h, v - h, v + h, 0.010, INK)


def paint_hull(c):
    for s in (1, -1):
        e = c.side(s, tag=T_ERA)
        for k in range(4):  # heavy modules: a 4 x 3 block of tiles, the crew step sunk into two of them
            y0 = -2.96 + 0.86 * k
            U = lambda y: (y0 + y) * s  # noqa: E731, B023
            for j in range(1, 4):
                y = 0.835 * j / 4
                e.seg((U(y), 0.885), (U(y), 1.36), 0.013)
                e.seg((U(y + 0.0115), 0.885), (U(y + 0.0115), 1.36), 0.006, 1.55)
            for z in (1.04, 1.20):
                e.seg((U(0.02), z), (U(0.815), z), 0.013)
                e.seg((U(0.02), z - 0.0115), (U(0.815), z - 0.0115), 0.006, 1.55)
            for j in range(4):
                for z in (0.96, 1.12, 1.28):
                    e.bolt(U(0.835 * (j + 0.5) / 4), z, 0.0135)
            if k in (0, 2):
                a, b = sorted((U(0.28), U(0.55)))
                e.rect(a, b, 0.905, 1.005, lift(GRAPHITE, 0.6))
                e.frame(a, b, 0.905, 1.005, 0.015)
                e.seg((a + 0.02, 0.922), (b - 0.02, 0.922), 0.011, 1.6)
        checker(c.side(s, tag=T_PANEL, obj="K2PL_Hull"), 1.48 * s, 1.13, 0.085)
        # black chevron on the fenders, as in the reference
        f = View(c, c.sel(tag=T_PANEL, obj="K2PL_Hull", n=(0, -0.75, 0.66)) & (c.P[:, 0] * s > 0.95) & (c.P[:, 1] < -3.2),
                 c.P[:, 0] * s, c.P[:, 2])
        f.seg((1.10, 1.30), (1.29, 1.09), 0.06, INK)
        f.seg((1.29, 1.09), (1.48, 1.30), 0.06, INK)
    g = c.top(tag=T_GLACIS)
    for y in (-2.02, -2.82):
        g.seg((-0.95, y), (0.95, y), 0.012)
    for x in np.arange(-0.84, 0.85, 0.24):
        g.bolt(x, -1.99)
    fr = View(c, c.sel(tag=T_GLACIS, n=(0, -0.7, 0.7)), c.P[:, 0], c.P[:, 2])
    fr.seg((-0.36, 1.27), (0.36, 1.27), 0.012)
    for x in (-0.30, -0.1, 0.1, 0.30):
        fr.bolt(x, 1.31, lean=1.41)
        fr.bolt(x, 1.18, lean=1.41)
    lo = View(c, c.sel(tag=T_GLACIS, n=(0, -0.55, -0.83)), c.P[:, 0], c.P[:, 2])
    lo.seg((-0.95, 0.76), (0.95, 0.76), 0.012)
    for x in np.arange(-0.85, 0.86, 0.17):
        lo.bolt(x, 0.80, lean=1.2)
    d = c.top(tag=T_DECK)
    for x in (-1.24, 1.24):
        d.seg((x, -1.9), (x, 3.45), 0.012)
    for y in (-1.30, 1.26, 3.18):
        d.seg((-1.6, y), (1.6, y), 0.012)
    for y in np.arange(-1.8, 3.4, 0.26):
        for x in (-1.27, 1.27):
            d.bolt(x, y, 0.014)
    anti = c.top(tag=T_PANEL, obj="K2PL_Hull")  # anti-slip dots on the fenders
    uu, vv = anti.u / 0.05, anti.v / 0.05
    near = np.hypot(uu - np.round(uu), vv - np.round(vv)) < 0.17
    anti.put(near & (abs(anti.u) > 1.08) & (abs(anti.u) < 1.54) & (anti.v < -2.1) & (anti.v > -3.1), INK, 0.65)
    lv = c.top(tag=T_LOUVRE)
    r = np.mod(lv.v, 0.075) / 0.075
    lv.put(r > 0.45, lift(STEELC, 0.82))
    lv.put(r > 0.86, lift(STEELC, 1.45))
    for x in (0.57, -0.57):
        lv.seg((x, 1.4), (x, 3.1), 0.035, lift(STEELC, 0.6))
    ex = View(c, c.sel(tag=T_EXHAUST), c.P[:, 0], c.P[:, 2])
    r = np.mod(ex.v, 0.052) / 0.052
    ex.put(r > 0.5, lift(STEELC, 0.75))
    ex.put(r > 0.86, lift(STEELC, 1.3))
    for x in (-0.64, -0.48, -0.32, 0.32, 0.48, 0.64):
        ex.seg((x, 1.2), (x, 1.5), 0.02)
    for sg in (1, -1):
        fl = View(c, c.sel(tag=T_FLAP) & (c.N[:, 1] * sg > 0.5), c.P[:, 0], c.P[:, 2])
        r = np.mod(abs(fl.u) - 0.06, 0.17)
        fl.put(r < 0.016, INK)
        fl.put((r > 0.022) & (r < 0.033), lift(RUBBERC, 1.7))
        fl.seg((-1.7, 0.65), (1.7, 0.65), 0.014, lift(RUBBERC, 1.9))
    h = c.top(tag=T_HATCH, obj="K2PL_Hull")
    for x, y, R in ((0, -2.36, 0.20), (1.36, 2.72, 0.14), (-1.36, 2.72, 0.14)):
        h.ring(x, y, R, 0.013)
        h.ring(x, y, R - 0.013, 0.007, 1.6)
        for k in range(6):
            h.bolt(x + (R + 0.035) * math.cos(k * 1.0472), y + (R + 0.035) * math.sin(k * 1.0472), 0.012)
    h.seg((-0.09, -2.42), (0.09, -2.42), 0.03, lift(METALC, 1.2))
    for name, R, bolts, br in (("w_road", WHEEL_R, 8, 0.135), ("w_idler", IDLER_R, 8, 0.125), ("w_sprocket", SPROCKET_R, 13, 0.255)):
        w = View(c, c.sel(obj=name) & (c.P[:, 0] > 0.1) & (c.N[:, 0] > 0.12), c.P[:, 1], c.P[:, 2])
        rim = w.i[c.mat[w.i] == RIM]
        c.rgb[rim] = np.where((c.P[rim, 2] + 0.35 * c.P[rim, 1] < -0.02)[:, None], c.base[rim] * 1.28, c.base[rim] * 0.92)
        for k in range(bolts):
            a = 2 * math.pi * (k + 0.5) / bolts
            w.bolt(br * math.cos(a), br * math.sin(a), 0.017)
        w.ring(0, 0, 0.099, 0.014)
        w.ring(0, 0, 0.070, 0.008, lift(METALC, 1.9))
        w.ring(0, 0, 0.030, 0.012)
        if name != "w_sprocket":
            w.ring(0, 0, R - 0.085, 0.012)
            w.ring(0, 0, R - 0.063, 0.010, lift(OLIVE, 1.45))
            w.ring(0, 0, R - 0.052, 0.012)
            w.ring(0, 0, R - 0.020, 0.008, lift(RUBBERC, 2.0))
        else:
            w.ring(0, 0, R - 0.07, 0.014)
            w.ring(0, 0, R - 0.055, 0.006, lift(STEELC, 1.6))


def text_mask(s, w=1024):
    """The lettering as a coverage mask, cropped to its box, rendered flat from a system font."""
    sc = bpy.data.scenes.new("Text")
    cu = bpy.data.curves.new("Text", "FONT")
    cu.body, cu.align_x, cu.align_y = s, "CENTER", "CENTER"
    path = r"C:\Windows\Fonts\ariblk.ttf"
    if os.path.exists(path):
        cu.font = bpy.data.fonts.load(path)
    ob = bpy.data.objects.new("Text", cu)
    cam = bpy.data.objects.new("TextCam", bpy.data.cameras.new("TextCam"))
    cam.data.type, cam.location = "ORTHO", (0, 0, 5)
    for o in (ob, cam):
        sc.collection.objects.link(o)
    sc.camera = cam
    sc.view_layers[0].update()
    cam.data.ortho_scale = ob.evaluated_get(sc.view_layers[0].depsgraph).dimensions.x * 1.04
    r = sc.render
    r.engine, r.resolution_x, r.resolution_y, r.film_transparent = "BLENDER_WORKBENCH", w, w // 4, True
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
    r.filepath = os.path.join(bpy.app.tempdir, "text.png")
    bpy.ops.render.render(write_still=True, scene=sc.name)
    img = bpy.data.images.load(r.filepath)
    px = np.empty(w * (w // 4) * 4, np.float32)
    img.pixels.foreach_get(px)
    a = px.reshape(w // 4, w, 4)[..., 3]
    bpy.data.images.remove(img)
    bpy.data.objects.remove(ob)
    bpy.data.objects.remove(cam)
    bpy.data.scenes.remove(sc)
    ys, xs = np.flatnonzero(a.max(1) > 0.5), np.flatnonzero(a.max(0) > 0.5)
    return a[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]


def paint_turret(c):
    name = text_mask("ZAKAPIOR-04")
    r = c.top(tag=T_ROOF, obj="K2PL_Turret")
    for p, q in (((-1.02, 1.30), (1.02, 1.30)), ((-1.0, -0.72), (1.0, -0.72)), ((0, 1.30), (0, 1.95)), ((-0.26, -0.72), (-0.26, 1.30)),
                 ((0.26, -0.72), (0.26, 0.45)), ((-1.0, 0.46), (-0.26, 0.46)), ((0.26, 0.62), (1.0, 0.62))):
        r.seg(p, q, 0.012)
    for y in np.arange(-0.62, 1.9, 0.21):
        for x in (-0.95, 0.95):
            r.bolt(x, y, 0.014)
    for x in np.arange(-0.84, 0.85, 0.21):
        r.bolt(x, 1.255, 0.014)
    for s in (1, -1):
        b = c.side(s, tag=T_ROOF, obj="K2PL_Turret")
        b.seg((1.08 * s, 1.75), (1.08 * s, 2.4), 0.012)
        for z in (1.90, 2.06, 2.22):
            b.bolt(1.03 * s, z, 0.015)
    bk = View(c, c.sel(tag=T_ROOF, obj="K2PL_Turret", n=(0, 1, 0)), -c.P[:, 0], c.P[:, 2])
    for x in (-0.64, 0, 0.64):
        bk.seg((x, 1.9), (x, 2.36), 0.012)
    bk.seg((-1.25, 2.02), (1.25, 2.02), 0.012)
    for x in np.arange(-1.12, 1.13, 0.16):
        bk.bolt(x, 2.28, 0.014)
    for s in (1, -1):  # APS radar faces: dark plate, grid, one hard glint
        for lo, hi in ((-2.2, 0), (0, 2.2)):
            m = c.sel(tag=T_APS) & (c.P[:, 0] * s > 0) & (c.P[:, 1] > lo) & (c.P[:, 1] < hi)
            n = c.N[m].mean(0)
            u = np.cross((0, 0, 1), n)
            u /= np.linalg.norm(u)
            mid = c.P[m].mean(0)
            a = View(c, m, (c.P - mid) @ u, (c.P - mid) @ np.cross(n, u))
            for k in range(-4, 5):
                a.put(abs(a.u - k * 0.085) < 0.005, lift(APSC, 0.55))
                a.put(abs(a.v - k * 0.085) < 0.005, lift(APSC, 0.55))
            t = a.u + a.v * 0.55
            a.put((abs(t + 0.02) < 0.020) | (abs(t - 0.055) < 0.008), lift(APSC, 1.75))
    h = c.top(tag=T_HATCH, obj="K2PL_TurretRoof")
    for x, y in ((-0.58, 0.02), (0.60, 0.20)):
        h.ring(x, y, 0.205, 0.013)
        h.ring(x, y, 0.192, 0.007, 1.6)
        for k in range(8):
            h.bolt(x + 0.24 * math.cos(k * math.pi / 4), y + 0.24 * math.sin(k * math.pi / 4), 0.012)
    bl = c.top(tag=T_BLOWOFF)
    for s in (1, -1):
        for x in np.arange(0.14, 0.66, 0.12):
            bl.bolt(s * x, 1.40, 0.011)
            bl.bolt(s * x, 1.82, 0.011)
    for s in (1, -1):  # the gun: clamp ink, the name on both sides
        b = View(c, c.sel(tag=T_BARREL, obj="K2PL_MainGun") & (c.N[:, 0] * s > 0.25), c.P[:, 1] * s, c.P[:, 2] - GUN.z)
        for t in (6.22, 5.32, 4.40, 2.86):
            for e in (-0.052, 0.052):
                b.put(abs(abs(b.u) - t - e) < 0.006, INK)
        for t in (3.88, 3.73, 3.29, 3.10, 6.88):
            b.put(abs(abs(b.u) - t) < 0.006, INK)
        mid = -(5.27 + 4.45) / 2 * s
        b.rect(mid - 0.40, mid + 0.40, -0.066, 0.066, lift(OLIVE, 1.18))
        b.stamp(name, mid - 0.375, mid + 0.375, -0.05, 0.05, lift(GRAPHITE, 0.45))
    top = View(c, c.sel(tag=T_BARREL, obj="K2PL_MainGun", n=(0, 0, 1)), c.P[:, 0], c.P[:, 1])
    top.put((abs(top.u) < 0.006) & (abs(top.v) > 3.95) & (abs(top.v) < 6.8), INK)
    k = np.flatnonzero(c.sel(tag=T_JACKET))  # perforated jacket of the 12.7
    q = c.P[k, 1] / 0.062
    a8 = np.arctan2(c.P[k, 2] - RCWS_GUN.z - 0.02, c.P[k, 0]) / (math.pi / 4) + 0.5 * (np.floor(q) % 2)
    c.rgb[k[np.hypot((q - np.floor(q) - 0.5) * 0.062, (a8 - np.round(a8)) * 0.044) < 0.013]] = INK
    k = np.flatnonzero(c.sel(tag=T_BELLOWS))
    ang = np.arctan2(c.P[k, 2] - GUN.z, c.P[k, 0]) / (math.pi / 7)
    c.rgb[k[abs(ang - np.round(ang)) < 0.06]] = lift(CANVASC, 0.5)


def paint(objs, ao, draw):
    c = Canvas(objs, ao)
    c.base_coat()
    c.light()
    draw(c)
    c.edges()
    c.shade()
    c.glass()
    return c.image()


# ---------------------------------------------------------------- the two small textures
def tracks_texture(n=512):
    """u across the belt's section (k2pl_model.SECTION), v along it: two links per repeat, seamless in v."""
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    steel = lift(STEELC * 0.9 + BROWN * 0.12, 0.80)
    img = np.ones((n, n, 3)) * steel
    lv = np.mod(y * 2, 1.0)  # one link

    def put(m, col):
        img[m] = col
    out = (x > 0.10) & (x < 0.60)
    w = (x - 0.10) / 0.50  # across the outer face
    put(out, lift(steel, 0.72))
    for a, b in ((0.07, 0.46), (0.54, 0.93)):  # double rubber pads with chamfered corners
        du, dv = np.minimum(w - a, b - w) * 0.63, np.minimum(lv - 0.16, 0.84 - lv) * 0.18
        d, corner = np.minimum(du, dv), du + dv
        pad = (out & (d > 0)) & (corner > 0.022)
        put(pad, INK)
        put(pad & (d > 0.009) & (corner > 0.034), RUBBERC * 1.15)
        put(pad & (d > 0.009) & (d < 0.018) & (lv > 0.5) & (corner > 0.04), lift(RUBBERC, 2.6))
        put(pad & (abs(lv - 0.5) < 0.045) & (w > a + 0.09) & (w < b - 0.09), INK)
    put(out & (abs(w - 0.5) < 0.030), lift(steel, 0.5))
    put(out & ((lv < 0.055) | (lv > 0.945)), INK)
    put(out & (lv > 0.055) & (lv < 0.085), lift(steel, 1.5))
    for a, b in ((0.0, 0.10), (0.60, 0.70)):  # end connectors with their pins
        e = (x >= a) & (x < b)
        m = (x - a) / (b - a)
        put(e, lift(steel, 0.55))
        put(e & (lv > 0.13) & (lv < 0.87), lift(steel, 1.15))
        put(e & (lv > 0.78) & (lv < 0.87), lift(steel, 1.7))
        put(e & ((abs(lv - 0.13) < 0.025) | (abs(lv - 0.87) < 0.025)), INK)
        for yy in (0.33, 0.67):
            rr = np.hypot((m - 0.5) * 0.09, (lv - yy) * 0.18)
            put(e & (rr < 0.021), INK)
            put(e & (rr < 0.010), lift(steel, 1.9))
        put(e & ((x - a < 0.006) | (b - x < 0.006)), INK)
    inn = x >= 0.70
    w = (x - 0.73) / 0.24
    put(inn, lift(steel, 0.85))
    put(inn & ((lv < 0.06) | (lv > 0.94)), INK)
    put(inn & (abs(lv - 0.5) < 0.02), lift(steel, 0.5))
    put(inn & (abs(w - 0.5) < 0.15) & (lv > 0.18) & (lv < 0.82), INK)  # guide horns
    put(inn & (abs(w - 0.5) < 0.115) & (lv > 0.24) & (lv < 0.76), lift(steel, 1.2))
    put(inn & (abs(w - 0.5) < 0.115) & (lv > 0.62) & (lv < 0.76), lift(steel, 1.8))
    put(inn & (abs(abs(w - 0.5) - 0.32) < 0.02), lift(steel, 0.55))
    return np.dstack([np.clip(img, 0, 1), np.ones((n, n))])


def slat_texture(n=512):
    """Bottom quarter: opaque painted steel for the frames. The rest: bars and uprights with alpha, 2.0 x 1.5 m."""
    img, a = np.ones((n, n, 3)) * INK, np.zeros((n, n))
    yy, xx = np.mgrid[0:n, 0:n] + 0.5
    q = n // 4
    v = yy / q
    strip = yy < q
    img[strip] = OLIVE
    img[strip & (v > 0.66)] = lift(OLIVE, 1.45)
    img[strip & (v < 0.30)] = lift(OLIVE, 0.66)
    img[strip & (np.minimum(v - 0.02, 0.9 - v) < 0.075)] = INK
    img[strip & (np.hypot(np.mod(xx, 64) - 32, yy - q * 0.46) < 6)] = INK
    a[strip] = 1
    ppm = n / LATTICE_M[0]
    net = yy >= q

    def bars(coord, pitch, half, col):
        side = np.mod(coord + pitch / 2, pitch) - pitch / 2
        m = net & (abs(side) < half)
        core = net & (abs(side) < half - 2 / ppm)
        img[m] = INK
        img[core] = col
        img[core & (side > half * 0.15)] = lift(col, 1.4)
        a[m] = 1
    bars(xx / ppm, 0.33, 0.024, lift(OLIVE, 0.75))
    bars((yy - q) / ppm, 0.107, 0.022, OLIVE)
    return np.dstack([np.clip(img, 0, 1), a])


# ---------------------------------------------------------------- images and materials
def save_image(name, rgba):
    h, w, _ = rgba.shape
    img = bpy.data.images.new(name, w, h, alpha=True)
    img.alpha_mode = "CHANNEL_PACKED"  # keep the dark colour under clear texels: no light fringe
    img.pixels.foreach_set(rgba.astype(np.float32).ravel())
    img.filepath_raw, img.file_format = os.path.join(HERE, name), "PNG"
    img.save()
    return img


def material(name, col=None, img=None, emit=0.0, alpha=False, cull=True):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = 1.0
    b.inputs["Specular IOR Level"].default_value = 0.0
    if col is not None:
        lin = [float(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in col]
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
