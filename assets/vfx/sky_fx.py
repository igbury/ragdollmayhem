"""The sky and the far land of HEAVEN'S ARMORY (assets/finisher/sword_rain.py), from code, after Agor's notes on the
game version (2026-12-02): the portals read as circles stuck on the sky, and there was nothing behind the houses.

His reference for the portals: a magic circle drawn in thin bright lines, so the sky shows through it; a white-hot
core with long tapering rays; ribbons of energy winding past it; a coloured nebula and drifting lights all round.

  seal_mesh()      the circle: rings, marks, an eight-pointed star of lines, the core (rich and plain versions)
  flare_mesh()     the light in its middle: long tapering rays, always facing the lens
  glow_mesh()      a faint see-through glow behind it that dies into the sky's own colour
  portal()         the three together: a slit of light, the circle spinning open, a slow turn, a twinkle, shut again
  nebula()         a turning violet sky with a spiral round the zenith, its own stars
  stream()         a long ribbon flowing along its own arc round the dome
  motes()          lights drifting at every depth
  land()           what is behind the houses, one mesh for each light of the film (PHASES): mountains, wooded hills, a
                   castle, the rest of the town with its windows lit, trees, a road

Every mesh here carries its colours by face corner ("Col", linear, above 1 = it glows) under one unlit material, so
bake_fx.py takes it into the game exactly as it looks here. Positions are Blender's (+Z up), in studs.
"""
import math
import random

import bpy
from mathutils import Matrix, Quaternion, Vector, noise

import anime_fx as afx

PREFIX = "SR_SKY_"
TAU = 2 * math.pi
_MESHES = {}


def reset():
    _MESHES.clear()


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(x + (y - x) * t for x, y in zip(a, b))


class Paint:
    """Polygons with an sRGB colour (0-255, more glows) for the whole face or for each corner."""

    def __init__(self):
        self.v, self.f, self.c = [], [], []

    def poly(self, pts, colour):
        o = len(self.v)
        self.v += [tuple(p) for p in pts]
        self.f.append(tuple(range(o, o + len(pts))))
        self.c += [colour] * len(pts) if isinstance(colour[0], (int, float)) else list(colour)

    def ring(self, r0, r1, c0, c1=None, n=48, z=0.0, a0=0.0, a1=TAU):
        c1 = c1 or c0
        p = lambda r, i: (r * math.cos(a0 + (a1 - a0) * i / n), r * math.sin(a0 + (a1 - a0) * i / n), z)
        for i in range(n):
            self.poly([p(r0, i), p(r1, i), p(r1, i + 1), p(r0, i + 1)], [c0, c1, c1, c0])

    def disc(self, r, c0, c1=None, n=24, z=0.0, at=(0, 0)):
        c1 = c1 or c0
        p = lambda i: (at[0] + r * math.cos(TAU * i / n), at[1] + r * math.sin(TAU * i / n), z)
        for i in range(n):
            self.poly([(at[0], at[1], z), p(i), p(i + 1)], [c0, c1, c1])

    def line(self, a, b, w0, w1=None, c0=(255, 255, 255), c1=None, z=0.0):
        a, b = Vector((a[0], a[1], z)), Vector((b[0], b[1], z))
        w1, c1 = w0 if w1 is None else w1, c1 or c0
        s = (b - a).cross(Vector((0, 0, 1))).normalized()
        if w1 <= 1e-6:
            self.poly([a - s * w0 / 2, a + s * w0 / 2, b], [c0, c0, c1])
        else:
            self.poly([a - s * w0 / 2, a + s * w0 / 2, b + s * w1 / 2, b - s * w1 / 2], [c0, c0, c1, c1])

    def mesh(self, name):
        if name in _MESHES:
            return _MESHES[name]
        me = bpy.data.meshes.new(PREFIX + name)
        me.from_pydata(self.v, [], self.f)
        col = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        col.data.foreach_set("color", [x for c in self.c for x in (*(hot(v) for v in c), 1.0)])
        me.materials.append(material())
        _MESHES[name] = me
        return me


def hot(v):  # sRGB 0-255 -> linear; above 255 straight up, so 400 is a clear glow
    return afx.lin(v) if v <= 255 else 1.0 + (v - 255) / 40


def material(solid=False):
    """Unlit: the face corner's colour times afx_glow, as see-through as afx_alpha. `solid`: for the big shells that
    stand behind everything (blended surfaces sort by their middles, and theirs is at the lens)."""
    key = afx.PREFIX + ("SkySolid" if solid else "SkyPaint")
    if key in afx._MATS:
        return afx._MATS[key]
    m, nt, out = afx._new_mat("SkySolid" if solid else "SkyPaint")
    if solid:
        m.surface_render_method = "DITHERED"
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_type, a.attribute_name = "GEOMETRY", "Col"
    return afx._finish(m, nt, out, a.outputs["Color"], afx._attr(nt, "afx_glow"), afx._attr(nt, "afx_alpha"))


def place(col, name, me, loc=(0, 0, 0), scale=1.0, rot=None, alpha=1.0, solid=False):
    ob = afx._obj(col, name, me, loc, mat=material(True) if solid else None)
    ob.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    if rot is not None:
        ob.rotation_quaternion = rot
    ob["afx_alpha"] = alpha
    return ob


# The portals ------------------------------------------------------------------------------------------------
WHITE, CREAM, LIGHT, GOLD, DEEP = (330, 322, 300), (255, 246, 214), (255, 228, 140), (255, 190, 74), (232, 140, 38)


def mark(p, kind, r, a, s, w, colour):
    """Our own line marks, each in a cell of the rune band."""
    rad, tan = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
    q = lambda x, y: tuple((rad * (r + y * s) + tan * x * s))[:2]
    strokes = [
        [(-0.6, -1, 0, 1), (0, 1, 0.6, -1), (-0.3, 0, 0.3, 0)],
        [(-0.5, -1, -0.5, 1), (-0.5, 1, 0.5, 0.1), (0.5, 0.1, -0.5, -0.2)],
        [(0, -1, 0, 1), (0, 0.2, 0.6, 1), (0, 0.2, -0.6, 1)],
        [(-0.6, 1, 0.6, -1), (-0.6, -1, 0.6, 1)],
        [(-0.5, -1, -0.5, 1), (0.5, -1, 0.5, 1), (-0.5, 1, 0.5, -1)],
        [(0, 1, 0.6, 0), (0.6, 0, 0, -1), (0, -1, -0.6, 0), (-0.6, 0, 0, 1)],
        [(-0.5, 1, 0.5, 0.3), (0.5, 0.3, -0.5, -0.3), (-0.5, -0.3, 0.5, -1)],
    ][kind % 7]
    for x0, y0, x1, y1 in strokes:
        p.line(q(x0, y0), q(x1, y1), w, w, colour)


def seal_mesh(rich):
    """A circle of radius 1 facing +Z, nothing but lines and a core."""
    p = Paint()
    at = lambda r, a: (r * math.cos(a), r * math.sin(a))
    if rich:
        p.ring(0.965, 1.0, LIGHT, GOLD, 48)
        p.ring(0.9, 0.918, GOLD, n=40)
        p.ring(0.7, 0.722, LIGHT, n=40)
        p.ring(0.655, 0.667, GOLD, n=40)
        for k in range(20):
            mark(p, k * 3 + k // 7, 0.811, TAU * (k + 0.5) / 20, 0.062, 0.018, CREAM)
        for sq in range(2):
            pts = [at(0.655, TAU * i / 4 + sq * math.pi / 4) for i in range(4)]
            for i in range(4):
                p.line(pts[i], pts[(i + 1) % 4], 0.02, 0.02, GOLD)
        for i in range(8):  # a finer star inside it
            p.line(at(0.46, TAU * i / 8), at(0.46, TAU * (i + 3) / 8), 0.012, 0.012, DEEP)
        for i in range(32):
            a = TAU * i / 32
            p.line(at(0.36, a), at(0.395 if i % 4 else 0.43, a), 0.01, 0.01, GOLD)
        for i in range(4):  # ringed dots on the rim, as on a compass
            a = TAU * i / 4 + math.pi / 4
            c = at(0.958, a)
            for r0, r1, colour in ((0.0, 0.026, WHITE), (0.05, 0.07, LIGHT)):
                q = Paint()
                q.ring(r0, r1, colour, n=12)
                for k in range(0, len(q.v), 4):
                    p.poly([(c[0] + v[0], c[1] + v[1], 0.002) for v in q.v[k:k + 4]], colour)
        p.ring(0.325, 0.345, LIGHT, n=40)
        p.ring(0.235, 0.275, GOLD, CREAM, 36)
        p.disc(0.2, WHITE, (255, 214, 110), 28)
    else:  # seen small: fewer lines, thicker
        p.ring(0.94, 1.0, LIGHT, GOLD, 32)
        p.ring(0.79, 0.825, GOLD, n=32)
        for k in range(12):
            a = TAU * k / 12
            p.line(at(0.84, a), at(0.93, a), 0.05, 0.05, CREAM)
        for sq in range(2):
            pts = [at(0.79, TAU * i / 4 + sq * math.pi / 4) for i in range(4)]
            for i in range(4):
                p.line(pts[i], pts[(i + 1) % 4], 0.04, 0.04, GOLD)
        p.ring(0.31, 0.36, LIGHT, n=20)
        p.disc(0.22, WHITE, (255, 214, 110), 16)
    return p.mesh("SealRich" if rich else "SealPlain")


def flare_mesh(rich):
    """Rays from the middle, the upright one the longest; radius 1 = the circle's rim. +Y is up the screen."""
    p = Paint()
    spec = [(90, 1.95, 0.15), (270, 2.3, 0.15), (0, 1.55, 0.11), (180, 1.55, 0.11)]
    spec += [(45, 1.15, 0.08), (135, 1.15, 0.08), (225, 1.15, 0.08), (315, 1.15, 0.08)] if rich else []
    for deg, length, w in spec:
        a = math.radians(deg)
        d, s = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        z = 0.004 * w
        for half in (1, -1):  # white along the middle, gold at the sides, each ray thinning to a point
            ring = [(0.0, w), (0.3 * length, w * 0.5), (0.62 * length, w * 0.2), (length, 0.0)]
            heart = [WHITE, WHITE, CREAM, LIGHT]
            side = [LIGHT, GOLD, GOLD, DEEP]
            for j in range(3):
                (x0, w0), (x1, w1) = ring[j], ring[j + 1]
                pts = [d * x0, d * x1, d * x1 + s * half * w1 / 2, d * x0 + s * half * w0 / 2]
                cols = [heart[j], heart[j + 1], side[j + 1], side[j]]
                if w1 <= 0:
                    pts, cols = pts[:2] + pts[3:], cols[:2] + cols[3:]
                p.poly([q + Vector((0, 0, z)) for q in pts], cols)
    p.disc(0.13, WHITE, WHITE, 16, z=0.004)
    return p.mesh("FlareRich" if rich else "FlarePlain")


def glow_mesh():
    """A see-through pane of warm light inside the circle: it ends under the rim, so it has no edge of its own."""
    p = Paint()
    stops = [(0.0, (255, 214, 120)), (0.28, (238, 152, 70)), (0.62, (176, 92, 92)), (0.97, (112, 58, 128))]
    for (r0, c0), (r1, c1) in zip(stops, stops[1:]):
        p.ring(r0, r1, c0, c1, 28)
    return p.mesh("SealGlow")


def ripple_mesh():
    p = Paint()
    p.ring(0.975, 1.0, LIGHT, GOLD, 48)
    return p.mesh("Ripple")


def f_of(t):
    return afx.frame(t)


def portal(col, cam, at, centre, radius, t_open, t_close, rich, seed, pulses=()):
    """A portal at `at` facing `centre`, open from film second t_open to t_close. `pulses`: film seconds at which a
    sword leaves it."""
    r = random.Random(seed)
    f0, f1 = f_of(t_open), f_of(t_close)
    at, centre = Vector(at), Vector(centre)
    face = (centre - at).normalized().to_track_quat("Z", "Y")
    z = Vector((0, 0, 1))
    spin, turn0 = r.choice((-1, 1)) * math.radians(r.uniform(7, 13)), r.uniform(0, TAU)  # a second
    hits = sorted(f_of(t) for t in pulses if f0 + 12 < f_of(t) < f1 - 6)

    seal = place(col, "Seal", seal_mesh(rich), at)
    a = lambda f: turn0 + spin * (f - f0) / afx.FPS
    for f, s, extra in ((f0 + 1, 0.12, 2.6), (f0 + 3, 0.8, 1.2), (f0 + 5, 1.16, 0.5), (f0 + 9, 1.0, 0.12), (f0 + 15, 1.0, 0.0)):
        afx.key_tf(seal, f, rot=face @ Quaternion(z, a(f) - math.copysign(extra, spin)), scale=radius * s)
    for f in range(f0 + 45, f1 - 6, 45):
        afx.key_tf(seal, f, rot=face @ Quaternion(z, a(f)))
    afx.key_tf(seal, f1 - 7, rot=face @ Quaternion(z, a(f1 - 7)), scale=radius)
    afx.key_tf(seal, f1 - 5, rot=face @ Quaternion(z, a(f1 - 5)), scale=radius * 1.12)
    afx.key_tf(seal, f1, rot=face @ Quaternion(z, a(f1) + math.copysign(1.6, spin)), scale=radius * 0.04)
    afx.life(seal, f0 + 1, f1)
    # (quaternions of one turn: the same side all along)
    q_prev = None
    curves = {fc.array_index: fc for fc in afx._fcurves(seal) if fc.data_path == "rotation_quaternion"}
    for k in range(len(curves[0].keyframe_points)):
        q = Quaternion([curves[i].keyframe_points[k].co.y for i in range(4)])
        if q_prev is not None and q_prev.dot(q) < 0:
            q.negate()
            for i in range(4):
                curves[i].keyframe_points[k].co.y = q[i]
        q_prev = q
    for fc in curves.values():
        fc.update()
    afx.interp(seal, "LINEAR", ("rotation", "scale"))

    flare = place(col, "Flare", flare_mesh(rich), at + (centre - at).normalized() * 0.25)
    afx.billboard(flare, cam)
    ks = {f0: (0.12, 1.5), f0 + 1: (0.2, 2.3), f0 + 3: (1.5, 1.7), f0 + 6: (1.05, 1.1), f0 + 14: (0.62, 0.66)}
    for f in range(f0 + 30, f1 - 12, 16):  # a twinkle of its own
        s = r.uniform(0.5, 0.8)
        ks[f + r.randint(0, 5)] = (s, s * r.uniform(0.95, 1.2))
    for h in hits:
        for df, s in ((-2, 0.7), (0, 1.5), (3, 1.05), (9, 0.65)):
            ks[h + df] = (s, s * 1.15)
    ks = {f: s for f, s in ks.items() if f < f1 - 6 or f <= f0 + 1}
    ks.update({f1 - 6: (0.7, 0.8), f1 - 3: (1.1, 1.3), f1 - 1: (0.12, 2.1), f1: (0.04, 0.4)})
    for f, (sx, sy) in sorted(ks.items()):
        afx.key_tf(flare, f, scale=(radius * sx, radius * sy, radius))
    afx.interp(flare, "LINEAR")
    afx.life(flare, f0, f1)

    if rich:
        glow = place(col, "SealGlow", glow_mesh(), at - (centre - at).normalized() * 0.4, radius, face)
        afx.keys(glow, "afx_alpha", [(f0 + 2, 0.0), (f0 + 8, 0.6), (f0 + 20, 0.42), (f1 - 6, 0.42), (f1, 0.0)])
        afx.interp(glow, "LINEAR")
        afx.life(glow, f0 + 2, f1)
        waves = [f0 + 3, f0 + 9] + hits
    else:
        waves = [f0 + 3]
    for k, w in enumerate(waves):  # rings run out from it, as on water
        rp = place(col, "Ripple", ripple_mesh(), at + (centre - at).normalized() * 0.1, 1.0, face)
        n = 12 if rich else 9
        for j in range(0, n + 1, 3):
            x = j / n
            afx.key_tf(rp, w + j, scale=radius * (0.8 + 1.1 * afx.ease_out(x, 2)))
            afx.key(rp, "afx_alpha", w + j, 0.75 * (1 - x) ** 1.3)
        afx.interp(rp, "LINEAR")
        afx.life(rp, w, w + n - 1)
    return seal


def flash(col, cam, at, t, size=2.0, hold=0, seed=0):
    """A blow's light: the flare out of nothing, whole on the second frame, gone on the sixth (hold: frames it stands)."""
    r = random.Random(seed)
    ob = place(col, "Flash", flare_mesh(True), at)
    c = afx.empty(col, "FlashAt", at)  # turned about the lens's axis by its own parent
    afx.billboard(c, cam)
    ob.parent, ob.location = c, (0, 0, 0)
    ob.rotation_quaternion = Quaternion((0, 0, 1), r.uniform(-0.5, 0.5))
    f = f_of(t)
    for df, s in ((0, 0.75), (1, 1.15), (2 + hold, 0.95), (4 + hold, 0.4), (6 + hold, 0.05)):
        afx.key_tf(ob, f + df, scale=size * s)
    afx.interp(ob, "LINEAR")
    afx.life(ob, f, f + 5 + hold)
    return ob


def spray(col, cam, at, along, t, size=1.5, n=12, seed=0):
    """Sparks of light thrown out along a blow, drawn out in their flight, falling."""
    r = random.Random(seed)
    along = Vector(along).normalized()
    f0 = f_of(t)
    for k in range(n):
        v = (along + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-0.4, 1.0))) * 0.65).normalized() * r.uniform(5, 13) * size
        ob = place(col, "Spark", spark_mesh(), at)
        L = r.randint(7, 13)
        for j in range(0, L + 1, 2):
            x = j / afx.FPS
            q = Vector(at) + v * x * (1 - 0.9 * x) + Vector((0, 0, -16 * x * x))
            w = v * (1 - 1.8 * x) + Vector((0, 0, -32 * x))
            s = size * 0.5 * (1 - j / (L + 1)) ** 0.7
            afx.key_tf(ob, f0 + j, loc=q, rot=w.normalized().to_track_quat("X", "Z"), scale=(s * (0.8 + 0.06 * w.length), s, s))
        afx.interp(ob, "CONSTANT")
        afx.life(ob, f0, f0 + L)


def spark_mesh():
    p = Paint()
    for a in (0.0, math.pi / 2):
        d = Vector((0, math.cos(a), math.sin(a))) * 0.13
        x = Vector((1, 0, 0))
        for side in (1, -1):
            p.poly([x * 0.9, d * side, Vector((0, 0, 0))], [WHITE, GOLD, WHITE])
            p.poly([x * -1.1, d * side, Vector((0, 0, 0))], [DEEP, GOLD, WHITE])
    return p.mesh("Spark")


# The sky ----------------------------------------------------------------------------------------------------
def fbm(v, octaves=4):  # about 0..1
    return 0.5 + 0.5 * noise.fractal(v, 0.9, 2.1, octaves)


def nebula_mesh(stars=520, seed=11):
    """The sky over the dome: violet and blue clouds wound in a spiral round the zenith, dark towards it, radius 1."""
    p = Paint()
    night, navy, blue, violet, rose, gold = (5, 6, 18), (13, 13, 42), (30, 40, 116), (74, 36, 138), (150, 48, 128), (214, 130, 88)
    rows = [-12, -5, 0, 3, 6, 9, 12, 15.5, 19, 22.5, 26, 30, 34, 38, 42, 46, 50, 54, 58, 62, 66, 70, 74, 78, 82, 86, 90]
    n = 80

    def colour(e, a):
        co = max(0.02, math.radians(90 - e))
        w = a + 1.35 * math.log(co + 0.12)  # the winding
        d = Vector((math.cos(w) * co, math.sin(w) * co, e / 120))
        warp = Vector((noise.noise(d * 1.7), noise.noise(d * 1.7 + Vector((7, 3, 1))), 0)) * 0.7
        arms = 0.5 + 0.5 * math.sin(2 * w + 2.2 * noise.noise(d * 1.3 + Vector((2, 9, 4))))
        f = fbm(d * 1.9 + warp) * 0.62 + arms * 0.5 - 0.08
        g = fbm(d * 3.6 + warp * 2 + Vector((3, 1, 8)))
        c = mix(navy, night, (0.35 - f) / 0.25)
        c = mix(c, blue, (f - 0.34) / 0.3 * (0.45 + 0.75 * g))
        c = mix(c, violet, (f - 0.48) / 0.24)
        c = mix(c, rose, (f - 0.66) / 0.3 * (0.2 + 1.1 * g))
        c = mix(c, gold, (f - 0.86) / 0.3)
        low = max(0.0, 1 - (e + 5) / 22)  # the horizon keeps a glow, the land stands out against it
        return mix(c, (58, 34, 92), low * 0.75)

    cs = [[colour(e, TAU * i / n) for i in range(n)] for e in rows]
    at = lambda e, i: (math.cos(TAU * i / n) * math.cos(math.radians(e)), math.sin(TAU * i / n) * math.cos(math.radians(e)), math.sin(math.radians(e)))
    for j, (e0, e1) in enumerate(zip(rows, rows[1:])):
        for i in range(n):
            k = (i + 1) % n
            if e1 == 90:
                p.poly([at(e0, i), at(e0, i + 1), at(e1, i)], [cs[j][i], cs[j][k], cs[j + 1][0]])
            else:
                p.poly([at(e0, i), at(e0, i + 1), at(e1, i + 1), at(e1, i)], [cs[j][i], cs[j][k], cs[j + 1][k], cs[j + 1][i]])
    r = random.Random(seed)
    for _ in range(stars):
        z, a = r.uniform(0.05, 0.99), r.uniform(0, TAU)
        d = Vector((math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z))
        t = d.cross(Vector((0, 0, 1))).normalized()
        b = d.cross(t)
        w = r.choice((0.0013, 0.0017, 0.0017, 0.0026))
        p.poly([d * 0.985 + v * w for v in (t, b, -t, -b)], r.choice(((235, 226, 255), (200, 190, 255), (255, 236, 200))))
    return p.mesh("Nebula")


def nebula(col, t0, t1, t2, t3, radius=640.0, dim=None):  # (beyond the mountains)
    """Comes up from t0 to t1, goes from t2 to t3 (film seconds), turning all the while. dim: (from, to, how bright after)."""
    ob = place(col, "Nebula", nebula_mesh(), scale=radius, alpha=0.0, solid=True)
    f0, f3 = f_of(t0), f_of(t3)
    afx.keys(ob, "afx_alpha", [(f0, 0.0), (f_of(t1), 1.0), (f_of(t2), 1.0), (f3, 0.0)])
    if dim:
        afx.keys(ob, "afx_glow", [(f_of(dim[0]), 1.0), (f_of(dim[1]), dim[2])])
    for f in list(range(f0, f3, 60)) + [f3]:
        x = (f - f0) / afx.FPS
        afx.key_tf(ob, f, rot=Quaternion((0, 0, 1), math.radians(2.2) * x))
    afx.interp(ob, "LINEAR")
    afx.life(ob, f0, f3)
    return ob


STREAMS = {  # dark edge, body, light, the thread of light
    "Gold": ((150, 70, 24), (255, 170, 56), (255, 228, 146), (320, 310, 280)),
    "Violet": ((58, 22, 108), (138, 44, 170), (232, 112, 216), (255, 206, 246)),
}


def stream_mesh(tone, seed, span=150.0, width=0.085):
    """A ribbon winding round a circle of radius 1 about +Z, its face to the middle: a body and loose strands that
    leave it and run out on their own, all thinning to points. Turned about +Z it flows along."""
    r = random.Random(seed)
    edge, body, light, thread = STREAMS[tone]
    p = Paint()
    n = 64
    ph, turns, amp = r.uniform(0, TAU), r.uniform(1.15, 1.6), r.uniform(0.2, 0.3)

    def mid(u):
        th = math.radians(span) * (u + 0.035 * math.sin(TAU * 2 * u + ph))
        R = 1 + 0.12 * math.sin(ph + TAU * turns * u + 1.1)
        return Vector((R * math.cos(th), R * math.sin(th), amp * math.sin(ph + TAU * turns * u) * (0.7 + 0.5 * u)))

    def frame_at(u):
        m = mid(u)
        t = (mid(u + 0.004) - mid(u - 0.004)).normalized()
        inward = -Vector((m.x, m.y, m.z * 0.5)).normalized()
        return m, t.cross(inward).normalized(), inward

    taper = lambda u: max(0.0, math.sin(math.pi * u)) ** 0.75 * (0.3 + 0.7 * u)

    def strip(u0, u1, off, w, cols, lift=0.0):
        """off(u): how far beside the middle line; cols: across the width."""
        rows = []
        for i in range(n + 1):
            x = i / n
            u = u0 + (u1 - u0) * x
            m, side, inward = frame_at(u)
            rows.append([m + side * (off(u) + w(x) * (k / (len(cols) - 1) - 0.5)) + inward * lift for k in range(len(cols))])
        for a, b in zip(rows, rows[1:]):
            for k in range(len(cols) - 1):
                p.poly([a[k], b[k], b[k + 1], a[k + 1]], [cols[k], cols[k], cols[k + 1], cols[k + 1]])

    strip(0, 1, lambda u: 0.0, lambda x: width * taper(x), [edge, body, body, light, body, edge])
    strip(0.06, 0.97, lambda u: width * 0.2 * taper(u), lambda x: width * 0.09 * taper(x), [thread, thread], lift=0.004)
    for k in range(5):
        u0 = r.uniform(0.0, 0.45)
        u1 = min(1.0, u0 + r.uniform(0.35, 0.6))
        side, reach = r.choice((-1, 1)), r.uniform(0.6, 1.5) * width
        strip(u0, u1, lambda u, s=side, q=reach, a=u0, b=u1: s * (0.34 * width * taper(u) + q * ((u - a) / (b - a)) ** 1.8),
              lambda x, ww=width * r.uniform(0.07, 0.2): ww * max(0.0, math.sin(math.pi * x)) ** 0.7,
              [edge, light if k % 2 else body, edge], lift=0.006)
    return p.mesh("Stream%s%d" % (tone, seed))


def stream(col, tone, seed, t0, t1, radius, height, tilt, start, speed, span=150.0, width=0.085, alpha=0.9):
    """Round the dome's middle at `height`, its circle tilted by tilt = (degrees, about which heading); `speed` degrees
    a second; film seconds."""
    ob = place(col, "Stream", stream_mesh(tone, seed, span, width), (0, 0, height), radius, alpha=0.0)
    f0, f1 = f_of(t0), f_of(t1)
    tip = Quaternion((math.cos(math.radians(tilt[1])), math.sin(math.radians(tilt[1])), 0), math.radians(tilt[0]))
    sign = 1 if speed > 0 else -1
    fast = 70.0  # it shoots out, then settles
    for f in sorted({*range(f0, f0 + 30, 3), *range(f0 + 30, f1, 30), f1}):
        x = (f - f0) / afx.FPS
        a = start + speed * x + sign * fast * afx.ease_out(x / 1.2, 3)
        afx.key_tf(ob, f, rot=tip @ Quaternion((0, 0, 1), math.radians(a)))
    afx.keys(ob, "afx_alpha", [(f0, 0.0), (f0 + 10, alpha), (f1 - 10, alpha), (f1, 0.0)])
    afx.interp(ob, "LINEAR")
    q_prev = None
    curves = {fc.array_index: fc for fc in afx._fcurves(ob) if fc.data_path == "rotation_quaternion"}
    for k in range(len(curves[0].keyframe_points)):
        q = Quaternion([curves[i].keyframe_points[k].co.y for i in range(4)])
        if q_prev is not None and q_prev.dot(q) < 0:
            q.negate()
            for i in range(4):
                curves[i].keyframe_points[k].co.y = q[i]
        q_prev = q
    afx.life(ob, f0, f1)
    return ob


def mote_mesh(kind):
    p = Paint()
    c0, c1 = {"Gold": ((320, 300, 250), (255, 190, 80)), "Rose": ((255, 222, 244), (214, 92, 196)), "Blue": ((226, 240, 255), (96, 140, 240))}[kind]
    p.disc(0.45, c0, c1, 14, z=0.01)
    return p.mesh("Mote" + kind)


def motes(col, cam, t0, t1, n=64, inside=(26.0, 66.0), floor=9.0, clear=(), seed=3):
    """Lights drifting up slowly at every depth, each with its own breath; none near the lenses in `clear`."""
    r = random.Random(seed)
    f0, f1 = f_of(t0), f_of(t1)
    for k in range(n):
        for _ in range(60):
            a, e, d = r.uniform(0, TAU), math.asin(r.uniform(0.12, 0.97)), r.uniform(*inside)
            at = Vector((d * math.cos(e) * math.cos(a), d * math.cos(e) * math.sin(a), max(floor, d * math.sin(e))))
            if all((at - Vector(c)).length > 9 for c in clear):
                break
        kind = "Gold" if k % 5 < 3 else ("Rose" if k % 5 == 3 else "Blue")
        ob = place(col, "Mote", mote_mesh(kind), at)
        afx.billboard(ob, cam)
        s = r.choice((0.28, 0.36, 0.5, 0.5, 0.85))
        start = f0 + r.randint(0, 24)
        drift = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(0.3, 1.2)))
        step = r.randint(20, 34)
        for j, f in enumerate([*range(start, f1, step), f1]):
            q = at + drift * (f - start) / afx.FPS * 0.8 + Vector((r.uniform(-0.5, 0.5), r.uniform(-0.5, 0.5), 0))
            afx.key_tf(ob, f, loc=q, scale=s * ((0.0 if j == 0 or f == f1 else r.uniform(0.55, 1.15))))
        afx.interp(ob, "LINEAR")
        afx.life(ob, start, f1)


# The far land -----------------------------------------------------------------------------------------------
# every light of the film in its own colours, sRGB: (top, foot) of each ridge, far to near; trees (lit, body, dark);
# the far town's walls, roofs and windows; the road; the mist the land stands in
PHASES = {
    "Dusk": dict(ridges=[((176, 88, 112), (226, 128, 92)), ((130, 62, 92), (190, 98, 82)), ((88, 46, 66), (136, 72, 64))],
                 tree=((150, 78, 46), (84, 48, 44), (48, 30, 36)), wall=(126, 76, 66), roof=(96, 40, 40), window=(255, 222, 130),
                 road=(140, 96, 72), castle=(112, 54, 84), field=(98, 70, 46)),
    "Night": dict(ridges=[((15, 16, 36), (20, 20, 46)), ((10, 12, 26), (14, 15, 32)), ((6, 8, 17), (9, 11, 22))],
                  tree=((20, 24, 36), (10, 13, 22), (5, 7, 13)), wall=(22, 20, 32), roof=(16, 12, 20), window=(238, 190, 96),
                  road=(18, 19, 28), castle=(9, 10, 24), field=(9, 12, 13)),
    "Storm": dict(ridges=[((34, 24, 66), (62, 40, 100)), ((24, 18, 46), (44, 30, 74)), ((16, 15, 28), (28, 23, 44))],
                  tree=((112, 104, 46), (46, 50, 32), (20, 22, 22)), wall=(64, 48, 52), roof=(58, 28, 34), window=(255, 214, 120),
                  road=(74, 66, 46), castle=(22, 16, 46), field=(34, 37, 26)),
    "Plum": dict(ridges=[((58, 22, 38), (84, 36, 46)), ((44, 16, 30), (62, 26, 36)), ((30, 11, 21), (42, 17, 26))],
                 tree=((104, 50, 34), (48, 20, 26), (26, 9, 17)), wall=(70, 34, 36), roof=(60, 20, 26), window=(255, 206, 120),
                 road=(66, 34, 32), castle=(38, 13, 27), field=(40, 16, 21)),
}
S = 0.01  # the land's meshes are built at a hundredth, for Studio's importer


def _ball(p, at, rad, tones, light, r, squash=0.85, seed=0.0, fine=True):
    """A lumpy crown, shaded softly from its lit side to its dark foot."""
    rows, n = ([-58, -18, 20, 58], 8) if fine else ([-42, 8, 52], 6)
    pt, col = {}, {}

    def tone(d):
        k = d.normalized().dot(light) * 0.75 + 0.5 * d.z + 0.2 * noise.noise(d * 3.1 + Vector((seed, 5, 0)))
        return mix(tones[1], tones[0], k * 1.5) if k > 0 else mix(tones[1], tones[2], -k * 1.7)

    def put(key, d):
        pt[key] = (at + Vector((d.x, d.y, d.z * squash)) * rad * (1 + 0.2 * noise.noise(d * 2.3 + Vector((seed, 0, 0))))) * S
        col[key] = tone(d)

    for j, e in enumerate(rows):
        for i in range(n):
            a = TAU * (i + 0.5 * (j % 2)) / n
            put((j, i), Vector((math.cos(a) * math.cos(math.radians(e)), math.sin(a) * math.cos(math.radians(e)), math.sin(math.radians(e)))))
    put("top", Vector((0, 0, 1)))
    put("low", Vector((0, 0, -1)))
    face = lambda *ks: p.poly([pt[k] for k in ks], [col[k] for k in ks])
    for i in range(n):
        for j in range(len(rows) - 1):
            a, b, c, d = (j, i), (j, (i + 1) % n), (j + 1, (i + 1) % n), (j + 1, i)
            if j % 2 == 0:
                face(a, b, d)
                face(b, c, d)
            else:
                face(a, b, c)
                face(a, c, d)
        face((len(rows) - 1, i), (len(rows) - 1, (i + 1) % n), "top")
        face((0, (i + 1) % n), (0, i), "low")


def _tree(p, at, h, tones, light, r, fine=True):
    w = h * 0.055
    for a in (0.0, math.pi / 2):
        d = Vector((math.cos(a), math.sin(a), 0)) * w
        p.poly([q * S for q in (at - d, at + d, at + d * 0.7 + Vector((0, 0, h * 0.5)), at - d * 0.7 + Vector((0, 0, h * 0.5)))], tones[2])
    if r.random() < 0.3:  # a poplar
        _ball(p, at + Vector((0, 0, h * 0.62)), h * 0.2, tones, light, r, squash=2.1, seed=r.uniform(0, 99), fine=fine)
        return
    _ball(p, at + Vector((0, 0, h * 0.66)), h * 0.34, tones, light, r, seed=r.uniform(0, 99), fine=fine)
    for _ in range(2):
        a = r.uniform(0, TAU)
        _ball(p, at + Vector((math.cos(a) * h * 0.25, math.sin(a) * h * 0.25, h * r.uniform(0.46, 0.6))), h * r.uniform(0.2, 0.26), tones, light, r,
              seed=r.uniform(0, 99), fine=False)


def _house(p, at, yaw, w, d, h, ph, light, r):
    """A far house: walls, a steep roof, windows lit."""
    ux, uy = Vector((math.cos(yaw), math.sin(yaw), 0)), Vector((-math.sin(yaw), math.cos(yaw), 0))
    P = lambda x, y, z: at + ux * x * w / 2 + uy * y * d / 2 + Vector((0, 0, z))
    roof = h * r.uniform(0.65, 0.95)

    def wall(pts, nrm, base):
        p.poly([q * S for q in pts], mix(base, tuple(c * 0.62 for c in base), 0.5 - 0.5 * nrm.dot(light)))

    for y in (-1, 1):
        wall([P(-1, y, 0), P(1, y, 0), P(1, y, h), P(-1, y, h)], uy * y, ph["wall"])
        wall([P(-1.14, y * 1.16, h * 0.93), P(1.14, y * 1.16, h * 0.93), P(1.14, 0, h + roof), P(-1.14, 0, h + roof)], (uy * y + Vector((0, 0, 0.8))).normalized(), ph["roof"])
    for x in (-1, 1):
        wall([P(x, -1, 0), P(x, 1, 0), P(x, 1, h), P(x, 0, h + roof * 0.98), P(x, -1, h)], ux * x, ph["wall"])
    for y in (-1, 1):
        for x in (-0.55, 0.0, 0.55):
            for z in ((0.2, 0.46), (0.6, 0.86)):
                if r.random() < 0.62:
                    p.poly([q * S for q in (P(x - 0.15, y * 1.03, h * z[0]), P(x + 0.15, y * 1.03, h * z[0]), P(x + 0.15, y * 1.03, h * z[1]), P(x - 0.15, y * 1.03, h * z[1]))], ph["window"])
    for x in (-1, 1):
        for y in (-0.45, 0.45):
            if r.random() < 0.6:
                p.poly([q * S for q in (P(x * 1.03, y - 0.15, h * 0.5), P(x * 1.03, y + 0.15, h * 0.5), P(x * 1.03, y + 0.15, h * 0.8), P(x * 1.03, y - 0.15, h * 0.8))], ph["window"])


def _castle(p, az, dist, base, ph):
    """Towers on a hill, flat like a paper cut, lit windows."""
    out = Vector((math.cos(az), math.sin(az), 0))
    side = Vector((-out.y, out.x, 0))
    q = lambda x, z: (out * dist + side * x + Vector((0, 0, base + z))) * S
    body, dark = ph["castle"], mix(ph["castle"], (0, 0, 0), 0.22)
    p.poly([q(-34, -22), q(34, -22), q(30, 13), q(-30, 13)], body)
    for k in range(-5, 6):
        p.poly([q(k * 5.6 - 1.4, 13), q(k * 5.6 + 1.4, 13), q(k * 5.6 + 1.4, 15.5), q(k * 5.6 - 1.4, 15.5)], body)
    for x, w, h, spire in ((-27, 5.5, 25, 15), (-11, 7.5, 40, 22), (6, 5, 31, 17), (18, 4, 24, 12), (28, 6, 34, 19)):
        p.poly([q(x - w, -22), q(x + w, -22), q(x + w, h), q(x - w, h)], dark)
        p.poly([q(x - w * 1.3, h), q(x + w * 1.3, h), q(x, h + spire)], body)
        for z in (0.45, 0.72):
            p.poly([q(x - 0.9, h * z) - out * 0.02, q(x + 0.9, h * z) - out * 0.02, q(x + 0.9, h * z + 3) - out * 0.02, q(x - 0.9, h * z + 3) - out * 0.02], ph["window"])


def land_meshes(phase, clear, near_light, seed=21, road=None, lanes=()):
    """[(name, mesh)]: the ridges with the castle, the far town and woods, the trees by the houses. `clear(x, y)`: whether
    a tree or a house may stand there. near_light: where the light comes from. road: a list of points from the plaza out."""
    ph = PHASES[phase]
    light = Vector(near_light).normalized()
    far, front = Paint(), Paint()  # front: the nearer hills on the far shot's side (story (120, 320))
    n = 144
    before = lambda i: abs((TAU * (i + 0.5) / n - math.atan2(320, -120) + math.pi) % TAU - math.pi) < math.radians(48)
    layers = [(470.0, 46, 100, 1.6, 0), (300.0, 20, 44, 2.6, 1), (214.0, 9, 20, 4.2, 2)]
    for dist, lo, hi, rough, k in layers:
        top, foot = ph["ridges"][k]
        hs, lit = [], []
        if k == 0:  # peaks: unevenly spaced, each with a lit and a shaded side
            r = random.Random(seed + 9)
            xs, x = [], 0.0
            while x < n - 3:
                xs.append((x, r.uniform(0.35, 1.0) ** 1.3))
                x += r.uniform(3.0, 8.5)
            for i in range(n):
                a = max((q for q in xs if q[0] <= i), key=lambda q: q[0])
                b = min((q for q in xs if q[0] > i), key=lambda q: q[0], default=(float(n), xs[0][1]))
                u, dip = (i - a[0]) / (b[0] - a[0]), 0.28 * min(1.0, (b[0] - a[0]) / 6)
                hs.append(lo + (hi - lo) * (a[1] + (b[1] - a[1]) * u - dip * (1 - abs(2 * u - 1)) * 1.6 + 0.03 * noise.noise(Vector((i * 0.9, 0, 0)))))
                lit.append(u > 0.5)
        else:
            for i in range(n):
                a = TAU * i / n
                hs.append(lo + (hi - lo) * max(0.0, min(1.0, fbm(Vector((math.cos(a) * rough, math.sin(a) * rough, 7.0 * k)), 4))))
                lit.append(False)
        P = lambda i, h: Vector((math.cos(TAU * i / n) * dist, math.sin(TAU * i / n) * dist, h)) * S
        waist = mix(foot, top, 0.6)
        for i in range(n):
            j = (i + 1) % n
            on = front if k and before(i) else far
            c = mix(top, foot, 0.4) if lit[i] else top
            on.poly([P(i, -6), P(i + 1, -6), P(i + 1, hs[j] * 0.45), P(i, hs[i] * 0.45)], [foot, foot, waist, waist])
            on.poly([P(i, hs[i] * 0.45), P(i + 1, hs[j] * 0.45), P(i + 1, hs[j]), P(i, hs[i])], [waist, waist, c, c])
        if k == 1:  # (before the nearer hill is drawn over its foot)
            _castle(front, math.radians(101), dist - 8, 34, ph)  # over the town's road, behind the player as he walks in
        if k == 2:  # woods along the crest: scalloped tops
            r = random.Random(seed)
            for i in range(n * 2):
                h = hs[(i // 2) % n] * 0.5 + hs[((i + 1) // 2) % n] * 0.5
                a = TAU * i / (2 * n)
                w, up = r.uniform(5.5, 9), r.uniform(4, 9)
                o, s = Vector((math.cos(a), math.sin(a), 0)) * (dist - 1), Vector((-math.sin(a), math.cos(a), 0))
                q = lambda x, z: (o + s * x * w + Vector((0, 0, h * 0.8 + z * up))) * S
                (front if before(i / 2) else far).poly([q(-1, -0.8), q(1, -0.8), q(0.95, 0.35), q(0.45, 0.9), q(-0.2, 1.0), q(-0.8, 0.6)], mix(top, (0, 0, 0), 0.12 if i % 3 else 0.0))
    town = Paint()
    r = random.Random(seed + 1)
    placed = []
    for _ in range(900):
        if len(placed) >= 46:
            break
        a, d = r.uniform(0, TAU), r.uniform(104, 176)
        x, y = d * math.cos(a), d * math.sin(a)
        if not clear(x, y, 12) or any(math.hypot(x - q[0], y - q[1]) < 19 for q in placed):
            continue
        placed.append((x, y))
        _house(town, Vector((x, y, -0.3)), a + math.pi / 2 + r.uniform(-0.5, 0.5), r.uniform(11, 16), r.uniform(9, 12), r.uniform(7, 11), ph, light, r)
    woods = []
    for _ in range(1500):
        if len(woods) >= 60:
            break
        a, d = r.uniform(0, TAU), r.uniform(98, 196)
        x, y = d * math.cos(a), d * math.sin(a)
        if clear(x, y, 6) and all(math.hypot(x - q[0], y - q[1]) > 10 for q in placed) and all(math.hypot(x - q[0], y - q[1]) > 7 for q in woods):
            woods.append((x, y))
            _tree(town, Vector((x, y, -0.3)), r.uniform(13, 21), ph["tree"], light, r, fine=False)
    near = Paint()
    r = random.Random(seed + 2)
    trees = []
    for _ in range(3000):
        if len(trees) >= 44:
            break
        a, d = r.uniform(0, TAU), r.uniform(46, 100)
        x, y = d * math.cos(a), d * math.sin(a)
        if clear(x, y, 5) and all(math.hypot(x - q[0], y - q[1]) > 8 for q in trees):
            trees.append((x, y))
            _tree(near, Vector((x, y, -0.2)), r.uniform(9, 17), ph["tree"], light, r)
    for _ in range(2000):  # bushes nearer in, where no lens stands
        if len(trees) >= 44 + 38:
            break
        a, d = r.uniform(0, TAU), r.uniform(25, 84)
        x, y = d * math.cos(a), d * math.sin(a)
        if clear(x, y, 3) and all(math.hypot(x - q[0], y - q[1]) > 5 for q in trees):
            trees.append((x, y))
            _ball(near, Vector((x, y, 0.7)), r.uniform(1.3, 2.4), ph["tree"], light, r, squash=0.75, seed=r.uniform(0, 99))
    if road:
        for a, b in zip(road, road[1:]):
            (p0, w0), (p1, w1) = a, b
            d = (Vector(p1) - Vector(p0)).normalized()
            s = Vector((-d.y, d.x))
            z = lambda q: (q[0] * S, q[1] * S, 0.12 * S)
            near.poly([z(Vector(p0) - s * w0 / 2), z(Vector(p0) + s * w0 / 2), z(Vector(p1) + s * w1 / 2), z(Vector(p1) - s * w1 / 2)],
                      [ph["road"], ph["road"], mix(ph["road"], ph["field"], (Vector(p1).length - 20) / 180), mix(ph["road"], ph["field"], (Vector(p1).length - 20) / 180)])
            for side in (-1, 1):  # a fence along it
                e = (Vector(p0) + Vector(p1)) / 2
                for base in (Vector(p0), e):
                    if base.length < 27:
                        continue
                    q = base + s * side * (w0 / 2 + 1.0)
                    nxt = q + d * (Vector(p1) - Vector(p0)).length / 2
                    c, dk = ph["tree"][0], ph["tree"][2]
                    up = lambda v, h: Vector((v[0], v[1], h)) * S
                    near.poly([up(q - d * 0.2, 0), up(q + d * 0.2, 0), up(q + d * 0.2, 2.5), up(q - d * 0.2, 2.5)], dk)
                    for h in (1.0, 1.9):
                        near.poly([up(q, h), up(nxt, h), up(nxt, h + 0.32), up(q, h + 0.32)], mix(c, dk, 0.4))
    return [("Ridges", far.mesh("Ridges" + phase)), ("RidgesNear", front.mesh("RidgesNear" + phase)), ("Town", town.mesh("Town" + phase)), ("Trees", near.mesh("Trees" + phase))]


def land(col, spans, clear, near_lights, road=None):
    """spans: [(phase, first frame, last frame, names left out)]."""
    for phase, f0, f1, without in spans:
        for name, me in land_meshes(phase, clear, near_lights[phase], road=road):
            if name in without:
                continue
            ob = place(col, "Land" + name, me, scale=1 / S, solid=True)
            afx.life(ob, f0, f1)
