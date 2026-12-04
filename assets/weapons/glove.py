# Builds the comic boxing gloves in weapons.blend: "BoxingGloves" (right) and "BoxingGloveLeft" (its mirror).
# The padding (mitt, finger roll, heel of the hand, thumb) is one smooth skin round a distance field, so there is no hole in the
# fist and every crease is a soft fold; the cuff, the strap and the seams lie over it. Flat sRGB face colours ("Col"), a shade per
# vertex that darkens the folds ("Tone": WeaponMeshes multiplies the two) and one black outline shell round the lot.
# Run inside Blender with weapons.blend open (through MCP), then export.py with NAMES = ["BoxingGloves", "BoxingGloveLeft"]:
#   P = r"<repo>/assets/weapons/glove.py"; exec(compile(open(P).read(), P, "exec"), {"__name__": "__main__"})
# Modelled in the glove space of src/shared/BoxingGloves.luau (Roblox axes: -Z out along the fingers, +Z up the forearm,
# +Y the back of the hand, thumb on -X for the right hand); the origin is that space's origin. Blender = (-x, z, y) of Roblox.
# Keep it under ~8k triangles before the outline (the icon atlas, WeaponMeshes.icon) and 20k with it (EditableMesh).
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

RED = (0.89, 0.06, 0.09)
SEAM = (0.30, 0.01, 0.035)
WHITE = (0.97, 0.95, 0.90)
DARK = (0.13, 0.03, 0.05)
OUTLINE = 0.024
A = np.array


def blender(p):
    return Vector((-p[0], p[2], p[1]))


# The distance field (Roblox space, studs; p = N x 3) -----------------------------------------------------------------------
def oval(p, c, r, n=2.0, tilt=0.0):
    """An ellipsoid, squarer with a higher n, turned about X by tilt (radians)."""
    q = p - A(c)
    if tilt:
        co, si = math.cos(tilt), math.sin(tilt)
        q = np.stack((q[:, 0], co * q[:, 1] + si * q[:, 2], -si * q[:, 1] + co * q[:, 2]), 1)
    u = np.abs(q / A(r)) + 1e-9
    k = (u ** n).sum(1) ** (1 / n)
    g = np.linalg.norm((u ** (n - 1)) / A(r), axis=1) * k ** (1 - n)
    return (k - 1) / np.maximum(g, 1e-6)


def rod(p, a, b, ra, rb):
    a, b = A(a), A(b)
    t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(p - a - t[:, None] * (b - a), axis=1) - (ra + (rb - ra) * t)


def join(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k / 4


THUMB = [(-0.33, -0.16, 0.05), (-0.53, -0.13, -0.16), (-0.575, -0.08, -0.40), (-0.49, -0.07, -0.60)]
THUMB_R = [0.17, 0.20, 0.205, 0.175]
_t = np.linspace(0, 3, 13)
_fit = lambda v: np.polyval(np.polyfit(range(4), v, 3), _t)  # a smooth bend through the four
THUMB_LINE = np.stack([_fit([q[i] for q in THUMB]) for i in range(3)], 1)
THUMB_WIDE = _fit(THUMB_R)


def back(p):
    """The knuckles' padding, the back of the hand, its heel and the wrist."""
    d = oval(p, (0, 0.05, -0.43), (0.535, 0.475, 0.50), 2.3, tilt=0.16)
    d = join(d, oval(p, (0, 0.02, -0.06), (0.45, 0.40, 0.46), 2.3), 0.22)
    heel = join(oval(p, (0.03, -0.20, 0.0), (0.37, 0.235, 0.30), 2.2), oval(p, (0, -0.02, 0.24), (0.405, 0.385, 0.30), 2.4), 0.16)
    return join(d, heel, 0.10)


def fingers(p):
    """Rolled in under the knuckles."""
    return oval(p, (0.0, -0.235, -0.51), (0.47, 0.295, 0.285), 2.25)


def mitt(p):
    return join(back(p), fingers(p), 0.075)


def thumb(p):
    return np.min([rod(p, THUMB_LINE[i], THUMB_LINE[i + 1], THUMB_WIDE[i], THUMB_WIDE[i + 1]) for i in range(12)], axis=0)


def field(p):
    return join(mitt(p), thumb(p), 0.035)


def grad(p, f=field, e=0.004):
    g = np.stack([f(p + A(v)) - f(p - A(v)) for v in ((e, 0, 0), (0, e, 0), (0, 0, e))], 1) / (2 * e)
    return g


def snap(p, f=field, off=0.0, steps=6):
    """Onto the surface (or off studs above it)."""
    for _ in range(steps):
        g = grad(p, f)
        p = p - g * ((f(p) - off) / np.maximum((g * g).sum(1), 0.05))[:, None]
    return p


def crease(p, f, g, steps=14):
    """Into the fold where the bodies f and g meet."""
    for _ in range(steps):
        d = lambda q: f(q) - g(q)
        for fn in (d, field):
            k = grad(p, fn)
            p = p - k * (np.clip(fn(p), -0.06, 0.06) / np.maximum((k * k).sum(1), 0.05))[:, None]
    return p


def even(p, n, closed=False):
    """n points evenly along a line, smoothed a little."""
    for _ in range(6):
        q = p.copy()
        q[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
        p = q
    s = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))))
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, p[:, i]) for i in range(3)], 1)


def palm(p, n):
    """0..1: the darker leather inside the hand."""
    def up(x, a, b):
        t = np.clip((x - a) / (b - a), 0, 1)
        return t * t * (3 - 2 * t)
    return up(-n[:, 1], 0.45, 0.62) * up(p[:, 2], -0.30, -0.25) * up(thumb(p), 0.02, 0.07) * (1 - up(p[:, 2], 0.10, 0.16))


def shade(p, n, f):
    """How open the surface is: 1 on the bulges, down to about 0.3 in the folds."""
    dark = np.zeros(len(p))
    for k, h in enumerate((0.03, 0.07, 0.13, 0.22)):
        dark += np.maximum(0, h - f(p + n * h)) / h * (0.42 * 0.8 ** k)
    return np.clip(1.06 - dark, 0.3, 1.0)


# Pieces ----------------------------------------------------------------------------------------------------------------------
class Glove:
    def __init__(self):
        self.v, self.f, self.c, self.hull = [], [], [], []

    def add(self, verts, faces, rgb, hull=True):
        """rgb: one colour, or one per face. hull: it gets the black outline."""
        n = len(self.v)
        self.v += [tuple(p) for p in verts]
        self.f += [tuple(i + n for i in f) for f in faces]
        self.c += list(rgb) if isinstance(rgb, list) else [rgb] * len(faces)
        self.hull += [hull] * len(faces)

    def padding(self, quads=1750):
        """The skin of the field: marching through a grid, then Quadriflow's even quads, then back onto the field."""
        import openvdb
        lo, hi, h = A((-0.85, -0.68, -1.08)), A((0.68, 0.68, 0.66)), 0.02
        n = np.ceil((hi - lo) / h).astype(int)
        grid = np.stack(np.meshgrid(*[lo[i] + h * np.arange(n[i]) for i in range(3)], indexing="ij"), -1).reshape(-1, 3)
        sd = np.concatenate([field(c) for c in np.array_split(grid, 12)]).reshape(n).astype(np.float32)
        g = openvdb.FloatGrid(1.0)
        g.copyFromArray(sd)
        pts, quad = g.convertToQuads(0.0)
        me = bpy.data.meshes.new("GLOVE_tmp")
        me.from_pydata([blender(lo + h * p) for p in pts], [], [tuple(int(i) for i in q) for q in quad])
        ob = bpy.data.objects.new("GLOVE_tmp", me)
        bpy.context.scene.collection.objects.link(ob)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        for o in bpy.context.selected_objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.quadriflow_remesh(mode="FACES", target_faces=quads, use_mesh_symmetry=False, use_preserve_sharp=False, seed=3)
        vs = A([(-v.co.x, v.co.z, v.co.y) for v in ob.data.vertices])
        fs = [tuple(p.vertices) for p in ob.data.polygons]
        me = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
        near = [[] for _ in vs]
        for f in fs:
            for a, b in zip(f, f[1:] + f[:1]):
                near[a].append(b)
                near[b].append(a)
        for _ in range(8):  # evens the quads out without leaving the surface
            vs = snap(vs * 0.5 + A([vs[k].mean(0) for k in near]) * 0.5, steps=2)
        vs = snap(vs)
        self.add(vs, fs, RED)

    def tube(self, pts, r, rgb, ring=6, closed=False, hull=False, flat=1.0, lift=0.0):
        """Along points that lie on the field, half sunk into it."""
        pts = snap(A(pts), off=lift, steps=3)
        nrm = grad(pts)
        nrm /= np.linalg.norm(nrm, axis=1)[:, None]
        m = len(pts)
        vs, fs = [], []
        for i in range(m):
            a, b = (pts[(i - 1) % m], pts[(i + 1) % m]) if closed else (pts[max(i - 1, 0)], pts[min(i + 1, m - 1)])
            t = (b - a) / np.linalg.norm(b - a)
            s = np.cross(t, nrm[i])
            s /= np.linalg.norm(s)
            k = 1.0 if closed else min(1.0, 0.15 + 3 * min(i, m - 1 - i) / m * 2)
            for j in range(ring):
                w = 2 * math.pi * j / ring
                vs.append(pts[i] + s * (r * k * math.cos(w)) + nrm[i] * (r * k * flat * math.sin(w)))
        for i in range(m if closed else m - 1):
            for j in range(ring):
                a, b = i * ring + j, i * ring + (j + 1) % ring
                c, d = ((i + 1) % m) * ring + (j + 1) % ring, ((i + 1) % m) * ring + j
                fs.append((a, b, c, d))
        self.add(vs, fs, rgb, hull)

    def star(self, at, size, turn=0.0, rings=4, cut=0.47):
        """A white star with a dark edge on the back of the hand, laid onto the padding."""
        for grow, up, rgb in ((1.22, 0.006, DARK), (1.0, 0.012, WHITE)):
            edge = []
            for k in range(10):
                a, b = [size * (1 if j % 2 == 0 else cut) * A((math.sin(j * math.pi / 5 + turn), -math.cos(j * math.pi / 5 + turn))) for j in (k, k + 1)]
                edge += [a, (a + b) / 2]
            edge = A(edge)
            if grow > 1:  # the same width all round, the points a little blunt
                nxt, prv = np.roll(edge, -1, 0), np.roll(edge, 1, 0)
                t = nxt - prv
                nrm = np.stack((t[:, 1], -t[:, 0]), 1) / np.linalg.norm(t, axis=1)[:, None]
                edge = edge + np.where((nrm * edge).sum(1) > 0, 1, -1)[:, None] * nrm * size * 0.16
                edge[::4] *= 1.06
            m = len(edge)
            flat = np.concatenate([edge * (1 - i / rings) for i in range(rings)] + [np.zeros((1, 2))])
            vs = snap(np.stack((flat[:, 0] + at[0], np.full(len(flat), 0.75), flat[:, 1] + at[1]), 1) * A((1, 0, 1)) + A((0, 0.5, 0)), mitt, up, steps=1)
            for _ in range(8):  # straight down onto it, so it keeps its shape
                vs[:, 1] -= (mitt(vs) - up) / np.maximum(grad(vs, mitt)[:, 1], 0.4)
            fs = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(rings - 1) for j in range(m)]
            fs += [((rings - 1) * m + j, (rings - 1) * m + (j + 1) % m, rings * m) for j in range(m)]
            self.add(vs, fs, rgb, hull=False)

    def lathe(self, prof, rgb, segs=44, hull=True, squash=0.95, y=-0.015, n=2.25):
        """A band round Z: prof = (z, radius) from one open end to the other; a rounded square in section."""
        vs, fs = [], []
        for z, r in prof:
            for k in range(segs):
                w = 2 * math.pi * k / segs
                c, s = math.cos(w), math.sin(w)
                q = (abs(c) ** n + abs(s) ** n) ** (-1 / n)
                vs.append((r * q * c, y + r * squash * q * s, z))
        for i in range(len(prof) - 1):
            for k in range(segs):
                fs.append((i * segs + k, i * segs + (k + 1) % segs, (i + 1) * segs + (k + 1) % segs, (i + 1) * segs + k))
        self.add(vs, fs, rgb, hull)

    def finish(self, name):
        bm = bmesh.new()
        col = bm.loops.layers.color.new("Col")
        tone = bm.verts.layers.float.new("Tone")
        vs = A(self.v)
        bv = [bm.verts.new(blender(p)) for p in self.v]
        bf = []
        for f, c in zip(self.f, self.c):
            face = bm.faces.new([bv[i] for i in f])
            face.smooth = True
            for loop in face.loops:
                loop[col] = (*c, 1)
            bf.append(face)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.normal_update()
        nrm = A([(-v.normal.x, v.normal.z, v.normal.y) for v in bv])
        t = shade(vs, nrm, lambda p: np.minimum(field(p), cuff_field(p)))
        red = {i for f, c in zip(self.f, self.c) if c == RED for i in f}
        dark = palm(vs, nrm)
        t = A([k * (1 - 0.36 * d) if i in red else max(k, 0.8) for i, (k, d) in enumerate(zip(t, dark))])
        for v, k in zip(bv, t):
            v[tone] = float(k)
        # the outline: one shell, pushed out and turned inside out; the seams do not get one
        out = {}
        for face, h in zip(bf, self.hull):
            if not h:
                continue
            for v in face.verts:
                if v not in out:
                    out[v] = bm.verts.new(v.co + v.normal * OUTLINE)
                    out[v][tone] = 1.0
        for face, h in zip(bf, self.hull):
            if h:
                g = bm.faces.new([out[v] for v in reversed(face.verts)])
                g.smooth = True
                for loop in g.loops:
                    loop[col] = (0, 0, 0, 1)
        for e in bm.edges:
            e.smooth = not (e.is_manifold and e.calc_face_angle(0) > math.radians(62))
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(bpy.data.materials["WeaponVertexColor"])
        return place(name, me)


def place(name, me):
    ob = bpy.data.objects.get(name)
    if ob:
        old = ob.data
        ob.data = me
        bpy.data.meshes.remove(old)
    else:
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
    me.name = name
    return ob


# The cuff: in at the wrist, under the strap, out again over the forearm (the R15 lower arm is ~0.82 x 0.91 thick)
def cuff_r(z):
    t = min(1, max(0, (z - 0.14) / 0.30))
    return 0.435 + 0.085 * t * t * (3 - 2 * t)


def cuff_field(p):
    r = np.sqrt(p[:, 0] ** 2 + ((p[:, 1] + 0.015) / 0.95) ** 2)
    return np.maximum(r - np.interp(p[:, 2], [0.14, 0.44, 0.6], [0.435, 0.52, 0.52]), np.abs(p[:, 2] - 0.38) - 0.22)


def band(z0, z1, up, r=cuff_r, n=5):
    """A band's profile with rounded edges, `up` above the cuff."""
    out = [(z0, r(z0) - 0.03)]
    for k in range(n + 1):
        z = z0 + (z1 - z0) * k / n
        out.append((z + (0.012 if k == 0 else -0.012 if k == n else 0), r(z) + up * (0.72 if k in (0, n) else 1)))
    return out + [(z1, r(z1) - 0.03)]


def build():
    g = Glove()
    g.padding()
    # the seam between the back and the palm side: from the thumb's tip over the knuckles' front and back along the little finger
    side = []
    for k in range(120):
        w = math.pi * k / 119
        side.append((0.6 * math.cos(w), 0.13 - 0.10 * math.sin(w) ** 2, 0.12 - 1.12 * math.sin(w) ** 0.8))
    side = snap(A(side), mitt)
    g.tube(even(side[(thumb(side) > 0.02) & (side[:, 2] < 0.13)], 44), 0.016, SEAM, ring=5)
    # the folds, inked: round the thumb, and under the rolled fingers
    loop = A([(-0.45, -0.10 + 0.27 * math.sin(w), -0.27 - 0.46 * math.cos(w)) for w in np.linspace(2.75, -2.55, 90)])
    loop = crease(loop, mitt, thumb)
    g.tube(even(loop, 50), 0.021, SEAM, ring=6, lift=0.005)
    fold = crease(A([(x, -0.46, -0.24) for x in np.linspace(-0.30, 0.43, 40)]), back, fingers)
    g.tube(even(fold, 18), 0.021, SEAM, ring=6, lift=0.005)
    g.star((0.0, -0.36), 0.25)
    # the cuff, its strap and its rolled white end, closed inside: the arm goes through it
    g.lathe([(0.12, 0.36), (0.14, cuff_r(0.14)), (0.2, cuff_r(0.2)), (0.4, cuff_r(0.4)), (0.46, cuff_r(0.46)), (0.54, 0.5)], RED)
    g.lathe(band(0.21, 0.41, 0.034, n=3), WHITE)
    ring = [(0.54 + 0.05 * math.cos(w), 0.515 + 0.05 * math.sin(w)) for w in [math.pi * (1.25 - k * 1.75 / 7) for k in range(8)]]
    g.lathe(ring + [(0.5, 0.40), (0.48, 0.02)], [WHITE] * 44 * 7 + [DARK] * 88)
    return g.finish("BoxingGloves")


def mirror(right, name):
    me = right.data.copy()
    me.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    return place(name, me)


def main():
    right = build()
    right.location = (12.5, 0, -4)
    tris = [len(p.vertices) - 2 for p in right.data.polygons]
    col = right.data.color_attributes["Col"].data
    ink = sum(t for p, t in zip(right.data.polygons, tris) if max(col[p.loop_start].color_srgb[:3]) == 0)
    print("BoxingGloves", sum(tris) - ink, "triangles and", ink, "of outline")
    mirror(right, "BoxingGloveLeft").location = (14, 0, -4)


if __name__ == "__main__":
    main()
