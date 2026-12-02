# Every model of the "sword rain" finisher, built from code (brief: obsVault/ragdollmayhem/Finishery/
# Finisher - deszcz mieczy - brief modeli.md). Our own designs: no names, letters or runes of anyone else's.
#
#   Blender -b -P assets/finisher/models/build_models.py -- [--export] [--sheet DIR]
#
# Metres (1 stud = 0.28 m), Z up. Swords: blade along +Z, tip at the origin, flats facing +-Y, edges +-X.
# Portals and circles face -Z (they look down at the plaza). Houses face -Y. Saves sword_rain_models.blend
# beside this file; --export writes one .fbx per collection (one palette atlas texture, triangles, metres);
# --sheet renders every model (Workbench) into DIR for review. sword_rain.py appends the meshes, scales
# them to studs and swaps the palette materials for its own comic ones by name.
#
# Every object carries ["rest"]: where its origin sits in its assembly (colossus, gate, medium sword: the
# blade tip or the gate's centre at 0), and ["tris"].
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HERE = os.path.dirname(os.path.abspath(__file__))
STUD = 0.28
TAU = 2 * math.pi


def opt(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


# Palette: the preview's colours (sword_rain.py) plus the tones the models add. hero: black in silhouette cards.
PALETTE = [
    ("Gold", (255, 180, 40), 0.35, True), ("GoldDark", (170, 100, 20), 0.15, True), ("GoldEdge", (255, 226, 140), 0.5, True),
    ("Glow", (255, 205, 90), 2.2, False), ("GlowWhite", (255, 246, 220), 4.0, False),
    ("Grip", (90, 30, 34), 0.0, True), ("Ribbon", (220, 30, 40), 0.5, True), ("RibbonDark", (150, 18, 30), 0.3, True),
    ("Ink", (14, 16, 20), 0.0, False), ("PortalRim", (255, 160, 30), 1.5, False), ("PortalInner", (255, 196, 80), 1.25, False),
    ("PortalVoid", (22, 14, 40), 0.0, False), ("PortalHalo", (255, 170, 50), 1.0, False),
    ("ColossusGold", (255, 150, 45), 1.1, True), ("ColossusGoldDark", (200, 100, 25), 0.5, True),
    ("ColossusEdge", (255, 214, 120), 1.4, True),
    ("Wall1", (196, 170, 130), 0.0, False), ("Wall2", (160, 150, 140), 0.0, False), ("Wall3", (190, 130, 100), 0.0, False),
    ("Timber", (66, 40, 30), 0.0, False), ("Roof", (120, 60, 46), 0.0, False), ("RoofDark", (86, 40, 32), 0.0, False),
    ("Window", (255, 200, 110), 1.5, False), ("WindowDark", (24, 20, 26), 0.0, False), ("Door", (96, 58, 36), 0.0, False),
    ("Stone", (96, 92, 86), 0.0, False), ("StoneDark", (70, 66, 62), 0.0, False), ("StoneLight", (132, 126, 116), 0.0, False),
    ("Joint", (44, 42, 42), 0.0, False), ("Rock", (78, 72, 70), 0.0, False), ("RockDark", (52, 48, 48), 0.0, False),
    ("Scorch", (36, 28, 26), 0.0, False), ("CloudTop", (62, 66, 88), 0.0, False), ("CloudBottom", (28, 30, 42), 0.0, False),
]
PAL = {n: (rgb, emit, hero) for n, rgb, emit, hero in PALETTE}
ORDER = [p[0] for p in PALETTE]
CELLS = 8  # the atlas: 8 x 8 flat swatches


def lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


MATS = {}


def mat(name):
    if name in MATS:
        return MATS[name]
    rgb, emit, hero = PAL[name]
    m = bpy.data.materials.new("SR_M_" + name)
    if bpy.app.version < (5, 0, 0):
        m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    col = (lin(rgb[0]), lin(rgb[1]), lin(rgb[2]), 1.0)
    metal = "Gold" in name or name.endswith("Edge")
    bsdf.inputs["Base Color"].default_value = col
    bsdf.inputs["Roughness"].default_value = 0.35 if metal else 0.85
    bsdf.inputs["Metallic"].default_value = 0.5 if metal else 0.0
    if emit:
        bsdf.inputs["Emission Color"].default_value = col
        bsdf.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = col
    m["rgb"], m["emit"], m["hero"] = list(rgb), float(emit), 1.0 if hero else 0.0
    m["rough"], m["metal"] = 0.3 if metal else 0.55, 0.5 if metal else 0.0
    MATS[name] = m
    return m


def newell(pts):
    n = Vector((0, 0, 0))
    for a, b in zip(pts, pts[1:] + pts[:1]):
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return n


class Geo:
    """Faces with a palette name each. Closed islands get outward normals on build; open ones (flat
    marks, discs, the crater's skin) keep the winding they were made with (flat() aims them by a hint)."""

    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def add(self, verts, faces, mats):
        o = len(self.v)
        self.v += [Vector(p) for p in verts]
        self.f += [tuple(i + o for i in fc) for fc in faces]
        self.m += list(mats) if isinstance(mats, (list, tuple)) else [mats] * len(faces)

    def extend(self, other, M=None):
        verts = [M @ v for v in other.v] if M else other.v
        self.add(verts, other.f, other.m)

    def transform(self, M):
        self.v = [M @ v for v in self.v]
        return self

    def flat(self, pts, m, hint):
        pts = [Vector(p) for p in pts]
        if newell(pts).dot(Vector(hint)) < 0:
            pts.reverse()
        self.add(pts, [tuple(range(len(pts)))], m)

    def strip(self, path, widths, m, hint, lift=0.0):
        """A flat ribbon along a polyline (cracks, joints, scratches), its width per point."""
        h = Vector(hint).normalized()
        for i in range(len(path) - 1):
            a, b = Vector(path[i]) + h * lift, Vector(path[i + 1]) + h * lift
            side = (b - a).cross(h).normalized()
            wa, wb = widths[i] / 2, widths[i + 1] / 2
            self.flat([a - side * wa, b - side * wb, b + side * wb, a + side * wa], m, hint)

    def piece(self, verts, faces, mats, bevel=0.0, edge=None, angle=30.0):
        mats = list(mats) if isinstance(mats, (list, tuple)) else [mats] * len(faces)
        if not bevel:
            self.add(verts, faces, mats)
            return
        bm = bmesh.new()
        lay = bm.faces.layers.int.new("pal")
        vs = [bm.verts.new(p) for p in verts]
        names = sorted(set(mats))
        for fc, mn in zip(faces, mats):
            f = bm.faces.new([vs[i] for i in fc])
            f[lay] = names.index(mn)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(angle)]
        res = bmesh.ops.bevel(bm, geom=edges, offset=bevel, offset_type="OFFSET", segments=1, profile=0.5,
                              affect="EDGES", clamp_overlap=True)
        new = set(res["faces"])
        bm.verts.index_update()
        vv = [v.co.copy() for v in bm.verts]
        ff = [tuple(v.index for v in f.verts) for f in bm.faces]
        mm = [(edge or names[f[lay]]) if f in new else names[f[lay]] for f in bm.faces]
        bm.free()
        self.add(vv, ff, mm)

    def loft(self, rings, mats, cap=None):
        """Rings of equal point counts joined by quads (a one-point ring is a tip), both ends capped;
        mats: one name or a list per segment round the ring."""
        def mk(i):
            return mats[i % len(mats)] if isinstance(mats, (list, tuple)) else mats
        verts, idx = [], []
        for r in rings:
            idx.append(list(range(len(verts), len(verts) + len(r))))
            verts += [tuple(p) for p in r]
        faces, fm = [], []
        for a, b in zip(idx, idx[1:]):
            if len(b) == 1:
                faces += [(a[i], a[(i + 1) % len(a)], b[0]) for i in range(len(a))]
                fm += [mk(i) for i in range(len(a))]
            elif len(a) == 1:
                faces += [(a[0], b[(i + 1) % len(b)], b[i]) for i in range(len(b))]
                fm += [mk(i) for i in range(len(b))]
            else:
                n = len(a)
                faces += [(a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]) for i in range(n)]
                fm += [mk(i) for i in range(n)]
        for end, rev in ((idx[0], True), (idx[-1], False)):
            if len(end) > 2:
                faces.append(tuple(reversed(end)) if rev else tuple(end))
                fm.append(cap or mk(0))
        self.add(verts, faces, fm)

    def prism(self, outline, depth, mats, axis="y", centre=(0, 0, 0), bevel=0.0, edge=None, M=None):
        """An outline (u, v) extruded along axis; mats: (caps, sides) or one name."""
        cap, side = (mats, mats) if isinstance(mats, str) else mats
        c, n = Vector(centre), len(outline)

        def P(u, v, s):
            q = {"y": (u, s * depth / 2, v), "z": (u, v, s * depth / 2), "x": (s * depth / 2, u, v)}[axis]
            q = Vector(q)
            return c + (M @ q if M else q)
        verts = [P(u, v, -1) for u, v in outline] + [P(u, v, 1) for u, v in outline]
        faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        self.piece(verts, faces, [cap, cap] + [side] * n, bevel, edge)

    def box(self, centre, size, mats, rot=None, bevel=0.0, edge=None):
        """mats: one name or six (bottom, top, -Y, +X, +Y, -X)."""
        sx, sy, sz = size
        c = Vector(centre)
        pts = []
        for x, y, z in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)):
            p = Vector((x * sx / 2, y * sy / 2, z * sz / 2))
            pts.append(c + (rot @ p if rot else p))
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self.piece(pts, faces, mats, bevel, edge)

    def beam(self, a, b, size, mats, bevel=0.0, edge=None, up="Z"):
        """A box from a to b, its section size (across, the other way)."""
        a, b = Vector(a), Vector(b)
        d = b - a
        if abs(d.normalized().dot(Vector((0, 0, 1)) if up == "Z" else Vector((0, 1, 0)))) > 0.99:
            up = "Y" if up == "Z" else "Z"
        rot = d.to_track_quat("X", up).to_matrix()
        self.box((a + b) / 2, (d.length, size[0], size[1]), mats, rot, bevel, edge)

    def ring_verts(self, r, n, z, a0=0.0):
        return [(r * math.cos(a0 + TAU * i / n), r * math.sin(a0 + TAU * i / n), z) for i in range(n)]

    def annulus(self, r0, r1, n, m, z=0.0, hint=(0, 0, -1), a0=0.0):
        inner, outer = self.ring_verts(r0, n, z, a0), self.ring_verts(r1, n, z, a0)
        faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        if newell([Vector(inner[0]), Vector(inner[1]), Vector(outer[1]), Vector(outer[0])]).dot(Vector(hint)) < 0:
            faces = [tuple(reversed(f)) for f in faces]
        self.add(inner + outer, faces, m)

    def disc(self, r, n, m, z=0.0, hint=(0, 0, -1), centre=(0, 0)):
        ring = [(centre[0] + x, centre[1] + y, z) for x, y, _ in self.ring_verts(r, n, z)]
        faces = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
        if newell([Vector((centre[0], centre[1], z)), Vector(ring[0]), Vector(ring[1])]).dot(Vector(hint)) < 0:
            faces = [tuple(reversed(f)) for f in faces]
        self.add([(centre[0], centre[1], z)] + ring, faces, m)

    def ring_solid(self, r0, r1, n, z0, z1, face, side, bevel=0.0, edge=None, a0=0.0):
        """A closed flat ring from z0 (its face, looking -Z) to z1."""
        v = self.ring_verts(r1, n, z0, a0) + self.ring_verts(r1, n, z1, a0) + self.ring_verts(r0, n, z0, a0) + self.ring_verts(r0, n, z1, a0)
        faces, mats = [], []
        for i in range(n):
            j = (i + 1) % n
            faces += [(i, j, 2 * n + j, 2 * n + i), (n + i, 3 * n + i, 3 * n + j, n + j), (i, n + i, n + j, j),
                      (2 * n + i, 2 * n + j, 3 * n + j, 3 * n + i)]
            mats += [face, side, side, side]
        self.piece(v, faces, mats, bevel, edge)

    def tube(self, r, z0, z1, n, m, centre=(0, 0), a0=math.pi / 8, cap=None):
        ring = [(centre[0] + r * math.cos(a0 + TAU * i / n), centre[1] + r * math.sin(a0 + TAU * i / n)) for i in range(n)]
        self.loft([[(x, y, z0) for x, y in ring], [(x, y, z1) for x, y in ring]], m, cap)

    def octa(self, centre, rx, ry, rz, m):
        c = Vector(centre)
        pts = [c + Vector(d) for d in ((rx, 0, 0), (-rx, 0, 0), (0, ry, 0), (0, -ry, 0), (0, 0, rz), (0, 0, -rz))]
        if isinstance(m, str):
            m = [m] * 8
        self.add(pts, [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)], m)

    def torus(self, R, r, nu, nv, centre, m, M=None):
        c = Vector(centre)
        rings = []
        for i in range(nu):
            a = TAU * i / nu
            ring = []
            for j in range(nv):
                b = TAU * j / nv
                p = Vector(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
                ring.append(c + (M @ p if M else p))
            rings.append(ring)
        verts = [p for ring in rings for p in ring]
        faces = [(i * nv + j, i * nv + (j + 1) % nv, ((i + 1) % nu) * nv + (j + 1) % nv, ((i + 1) % nu) * nv + j)
                 for i in range(nu) for j in range(nv)]
        self.add(verts, faces, m)

    def sphere(self, centre, radii, nu, nv, mat_of, floor=None):
        """A UV sphere; floor clamps it flat underneath (comic clouds); mat_of(normal) picks each face's tone."""
        c, (rx, ry, rz) = Vector(centre), radii
        verts = [Vector((0, 0, 1))]
        for i in range(1, nv):
            th = math.pi * i / nv
            for j in range(nu):
                ph = TAU * j / nu
                verts.append(Vector((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th))))
        verts.append(Vector((0, 0, -1)))
        pts = [c + Vector((v.x * rx, v.y * ry, v.z * rz)) for v in verts]
        if floor is not None:
            for p in pts:
                p.z = max(p.z, floor)
        faces = [(0, 1 + j, 1 + (j + 1) % nu) for j in range(nu)]
        for i in range(nv - 2):
            a, b = 1 + i * nu, 1 + (i + 1) * nu
            faces += [(a + j, b + j, b + (j + 1) % nu, a + (j + 1) % nu) for j in range(nu)]
        last, bot = 1 + (nv - 2) * nu, len(pts) - 1
        faces += [(last + j, bot, last + (j + 1) % nu) for j in range(nu)]
        mats = [mat_of(newell([pts[i] for i in f]).normalized()) for f in faces]
        self.add(pts, faces, mats)

    def hull(self, pts, mat_of):
        bm = bmesh.new()
        for p in pts:
            bm.verts.new(p)
        res = bmesh.ops.convex_hull(bm, input=bm.verts[:])
        bmesh.ops.delete(bm, geom=list(set(res["geom_interior"]) | set(res["geom_unused"])), context="VERTS")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.verts.index_update()
        verts = [v.co.copy() for v in bm.verts]
        faces = [tuple(v.index for v in f.verts) for f in bm.faces]
        mats = [mat_of(f.normal.copy()) for f in bm.faces]
        bm.free()
        self.add(verts, faces, mats)


COLLS = {}
GROUP_AT = {"SR_Swords": (0, 0, 0), "SR_Colossus": (12, 0, 0), "SR_Portals": (-6, 0, 3), "SR_Gate": (32, 0, 18),
            "SR_Rune": (-26, 0, 18), "SR_Clouds": (0, 70, 20), "SR_Debris": (-14, -12, 0), "SR_Village": (0, -40, 0)}


def build(geo, name, group, rest=(0, 0, 0), smooth=40.0, layout=(0, 0, 0)):
    """geo -> a mesh object in its group's collection: palette slots, UVs into the atlas swatches,
    closed islands' normals outward, ngons triangulated, sharp edges over `smooth` degrees."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in geo.v], [], geo.f)
    names = sorted(set(geo.m), key=ORDER.index)
    for n in names:
        me.materials.append(mat(n))
    for poly, mn in zip(me.polygons, geo.m):
        poly.material_index = names.index(mn)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    seen = set()
    for f0 in bm.faces:
        if f0.index in seen:
            continue
        seen.add(f0.index)
        stack, island = [f0], []
        while stack:
            f = stack.pop()
            island.append(f)
            for e in f.edges:
                for g2 in e.link_faces:
                    if g2.index not in seen:
                        seen.add(g2.index)
                        stack.append(g2)
        if all(len(e.link_faces) == 2 for f in island for e in f.edges):
            bmesh.ops.recalc_face_normals(bm, faces=island)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], quad_method="BEAUTY", ngon_method="BEAUTY")
    lim = math.radians(smooth)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = not (len(e.link_faces) != 2 or e.calc_face_angle(math.pi) > lim)
    bm.to_mesh(me)
    bm.free()
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        k = ORDER.index(me.materials[poly.material_index].name[5:])
        u, v = ((k % CELLS) + 0.5) / CELLS, 1 - ((k // CELLS) + 0.5) / CELLS
        for li in poly.loop_indices:
            uv.data[li].uv = (u, v)
    me.update()
    if group not in COLLS:
        COLLS[group] = bpy.data.collections.new(group)
        bpy.context.scene.collection.children.link(COLLS[group])
    ob = bpy.data.objects.new(name, me)
    COLLS[group].objects.link(ob)
    ob.location = Vector(GROUP_AT[group]) + Vector(layout) + Vector(rest)
    ob["rest"] = list(rest)
    ob["tris"] = sum(len(p.vertices) - 2 for p in me.polygons)
    return ob


def outline(obs, name, thickness):
    """An inverted hull (ink) round rigid modules, for the game: the preview builds its own."""
    g = Geo()
    for ob in obs:
        me = ob.data
        off = Vector(ob["rest"])
        base = len(g.v)
        g.v += [v.co + v.normal * thickness + off for v in me.vertices]
        g.f += [tuple(reversed([i + base for i in p.vertices])) for p in me.polygons]
        g.m += ["Ink"] * len(me.polygons)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in g.v], [], g.f)
    me.materials.append(mat("Ink"))
    uv = me.uv_layers.new(name="UVMap")
    k = ORDER.index("Ink")
    for d in uv.data:
        d.uv = (((k % CELLS) + 0.5) / CELLS, 1 - ((k // CELLS) + 0.5) / CELLS)
    me.update()
    grp = obs[0].users_collection[0]
    ob = bpy.data.objects.new(name, me)
    grp.objects.link(ob)
    ob.location = obs[0].location - Vector(obs[0]["rest"])
    ob["rest"], ob["tris"] = [0, 0, 0], len(me.polygons)
    return ob


# Blades ---------------------------------------------------------------------------------------------------
def section8(w, t, sh=0.38, e=0.22):
    """Edge +X, the +Y face (bevel, light half, ridge, dark half, bevel), edge -X, the -Y face."""
    e *= w
    return [(w / 2, 0), (w / 2 - e, sh * t), (0, t / 2), (-(w / 2 - e), sh * t), (-w / 2, 0),
            (-(w / 2 - e), -sh * t), (0, -t / 2), (w / 2 - e, -sh * t)]


def section14(w, t, f, g, d, sh=0.34, e=0.2):
    """As section8 with a fuller (a groove) down the middle of both faces: rim f, groove floor g wide, d deep."""
    e *= w
    y1, yt, yg = sh * t, t / 2, t / 2 - d
    return [(w / 2, 0), (w / 2 - e, y1), (f, yt), (g, yg), (-g, yg), (-f, yt), (-(w / 2 - e), y1), (-w / 2, 0),
            (-(w / 2 - e), -y1), (-f, -yt), (-g, -yg), (g, -yg), (f, -yt), (w / 2 - e, -y1)]


def mats8(gold, dark, edge):  # light from +X: the +X half of each face bright, the -X half dark
    return [edge, gold, dark, edge, edge, dark, gold, edge]


def mats14(gold, dark, edge):
    return [edge, gold, dark, dark, gold, dark, edge, edge, dark, gold, dark, dark, gold, edge]


class Blade:
    def __init__(self, stations, kind=8, dx=None):
        self.st, self.kind, self.dx = stations, kind, dx

    def params(self, z):
        st = self.st
        if z <= st[0][0]:
            return dict(st[0][1])
        for (za, pa), (zb, pb) in zip(st, st[1:]):
            if z <= zb:
                u = (z - za) / (zb - za)
                return {k: pa[k] + (pb[k] - pa[k]) * u for k in pa}
        return dict(st[-1][1])

    def sec(self, z):
        p = self.params(z)
        pts = section8(p["w"], p["t"]) if self.kind == 8 else section14(p["w"], p["t"], p["f"], p["g"], p["d"])
        dx = self.dx(z) if self.dx else 0.0
        return [(x + dx, y) for x, y in pts]

    def rings(self):
        tip = (self.dx(0.0) if self.dx else 0.0, 0.0, 0.0)
        return [[tip]] + [[(x, y, z) for x, y in self.sec(z)] for z, _ in self.st]

    def surf(self, z, x, side):
        """The point of the +Y (side 1) or -Y face at height z, x across."""
        s = self.sec(z)
        n = len(s) // 2
        poly = s[:n + 1] if side > 0 else s[n:] + s[:1]
        for (x0, y0), (x1, y1) in zip(poly, poly[1:]):
            if min(x0, x1) - 1e-9 <= x <= max(x0, x1) + 1e-9 and abs(x1 - x0) > 1e-9:
                return Vector((x, y0 + (y1 - y0) * (x - x0) / (x1 - x0), z))
        return Vector((x, 0, z))


def rune(g, blade, z, x, h, w, side, m, eps):
    top, bot = blade.surf(z + h / 2, x, side), blade.surf(z - h / 2, x, side)
    r, l = blade.surf(z, x + w / 2, side), blade.surf(z, x - w / 2, side)
    off = Vector((0, side * eps, 0))
    hint = (0, side, 0)
    g.flat([top + off, r + off, bot + off], m, hint)
    g.flat([top + off, bot + off, l + off], m, hint)


def chip(g, blade, z, side, xs, size, m, eps):
    """A flat notch on an edge's bevel: two points on the edge, the third up the bevel."""
    def edge_pt(zz, u):
        s = blade.sec(zz)
        n = len(s) // 2
        e = s[0] if xs > 0 else s[n]
        sh = (s[1] if side > 0 else s[-1]) if xs > 0 else (s[n - 1] if side > 0 else s[n + 1])
        return Vector((e[0] + (sh[0] - e[0]) * u, e[1] + (sh[1] - e[1]) * u, zz))
    a, b, c = edge_pt(z - size / 2, 0.02), edge_pt(z + size / 2, 0.02), edge_pt(z + size * 0.15, 0.75)
    out = Vector((c.x, c.y, 0)).normalized() * eps
    g.flat([a + out, b + out, c + out], m, (c.x, c.y, 0))


def scratch(g, blade, z, x, dz, dx, side, m, eps, width):
    a, b = blade.surf(z, x, side), blade.surf(z + dz, x + dx, side)
    g.strip([a, b], [width, width * 0.3], m, (0, side, 0), lift=eps)


def guard_outline(right):
    """A symmetric outline from the right half (top centre round to bottom centre)."""
    return right + [(-x, z) for x, z in reversed(right[1:-1])]


def sword_small():
    L = 5.2 * STUD  # 1.456 m of blade, as in the preview
    blade = Blade([(0.20, dict(w=0.135, t=0.040)), (0.62, dict(w=0.165, t=0.043)), (1.10, dict(w=0.180, t=0.045)),
                   (L, dict(w=0.190, t=0.046))])
    g = Geo()
    g.loft(blade.rings(), mats8("Gold", "GoldDark", "GoldEdge"))
    for k, z in enumerate((0.48, 0.78, 1.08)):
        for side in (1, -1):
            rune(g, blade, z, 0.0, 0.11, 0.07, side, "Ink", 0.0012)
            rune(g, blade, z, 0.0, 0.08, 0.045 if k % 2 else 0.05, side, "Glow", 0.0024)
    zc = L + 0.042
    right = [(0.0, 0.05), (0.07, 0.05), (0.18, 0.042), (0.252, 0.068), (0.272, 0.0), (0.238, -0.062), (0.17, -0.034),
             (0.07, -0.042), (0.0, -0.045)]
    g.prism(guard_outline(right), 0.072, ("Gold", "GoldDark"), centre=(0, 0, zc), bevel=0.006, edge="GoldEdge")
    g.box((0, 0, L - 0.02), (0.13, 0.066, 0.06), "GoldDark")
    g.octa((0, 0, zc), 0.032, 0.05, 0.042, "GlowWhite")
    z0 = zc + 0.05
    z1 = z0 + 0.30
    g.tube(0.026, z0, z1, 8, "Grip")
    for zb in (0.05, 0.135, 0.22):
        g.tube(0.033, z0 + zb, z0 + zb + 0.026, 8, "GoldDark")
    g.tube(0.036, z1 - 0.03, z1 + 0.005, 8, "Gold")
    g.octa((0, 0, z1 + 0.05), 0.046, 0.046, 0.062, ["Gold", "GoldDark"] * 4)
    g.octa((0, 0, z1 + 0.05), 0.022, 0.052, 0.026, "Glow")
    return build(g, "SR_Sword_Small", "SR_Swords")


def sword_medium():
    L, W, T = 40 * STUD, 1.68, 0.34
    blade = Blade([(1.5, dict(w=0.60 * W, t=0.85 * T)), (3.6, dict(w=0.86 * W, t=0.93 * T)), (6.6, dict(w=0.95 * W, t=0.97 * T)),
                   (9.6, dict(w=1.0 * W, t=T)), (L, dict(w=1.04 * W, t=T))])
    gb, gr = Geo(), Geo()
    gb.loft(blade.rings(), mats8("Gold", "GoldDark", "GoldEdge"))
    for k, z in enumerate((2.8, 4.2, 5.6, 7.0, 8.4, 9.8)):
        for xs in (1, -1):
            x = xs * 0.14 * blade.params(z)["w"]
            for side in (1, -1):
                h, w = (0.46, 0.2) if (k + (xs > 0)) % 2 else (0.36, 0.16)
                rune(gb, blade, z, x, h * 1.45, w * 1.5, side, "Ink", 0.006)
                rune(gr, blade, z, x, h, w, side, "Glow", 0.012)
    r = random.Random(4)
    for _ in range(14):
        chip(gb, blade, r.uniform(1.6, 10.6), r.choice((1, -1)), r.choice((1, -1)), r.uniform(0.18, 0.32), "GoldDark", 0.006)
    for _ in range(8):
        side = r.choice((1, -1))
        scratch(gb, blade, r.uniform(2, 10), r.uniform(0.1, 0.3) * W * 0.5, 0.35, -0.12, side, "GoldDark", 0.006, 0.03)
    gh = Geo()
    zc = L + 0.27
    right = [(0.0, 0.42), (0.35, 0.3), (0.9, 0.26), (1.5, 0.5), (2.05, 1.0), (1.85, 0.4), (2.2, 0.16), (1.6, -0.08),
             (1.1, -0.2), (1.0, -0.85), (0.7, -0.3), (0.0, -0.36)]
    gh.prism(guard_outline(right), 0.52, ("Gold", "GoldDark"), centre=(0, 0, zc), bevel=0.035, edge="GoldEdge")
    gh.prism(guard_outline([(x * 0.6, z * 0.6) for x, z in right]), 0.62, ("GoldEdge", "GoldDark"), centre=(0, 0, zc),
             bevel=0.02, edge="Gold")
    gh.box((0, 0, L - 0.05), (0.95, 0.46, 0.2), "GoldDark", bevel=0.02, edge="Gold")
    gh.octa((0, 0, zc), 0.2, 0.36, 0.26, "GlowWhite")
    z0 = zc + 0.33
    z1 = z0 + 2.2
    gh.tube(0.15, z0, z1, 8, "Grip")
    for k in range(5):
        zb = z0 + 0.18 + k * 0.42
        gh.tube(0.19, zb, zb + 0.12, 8, "GoldDark")
    gh.tube(0.21, z1 - 0.12, z1 + 0.04, 8, "Gold")
    gh.octa((0, 0, z1 + 0.32), 0.3, 0.3, 0.4, ["Gold", "GoldDark"] * 4)
    gh.octa((0, 0, z1 + 0.32), 0.14, 0.34, 0.16, "Glow")
    gh.torus(0.2, 0.06, 10, 6, (0, 0, z1 + 0.84), "GoldDark", Matrix.Rotation(math.pi / 2, 3, "X"))
    obs = [build(gb, "SR_Sword_Medium_Blade", "SR_Swords", layout=(3, 0, 0)),
           build(gh, "SR_Sword_Medium_Hilt", "SR_Swords", layout=(3, 0, 0)),
           build(gr, "SR_Sword_Medium_Runes_Neon", "SR_Swords", layout=(3, 0, 0))]
    outline(obs[:2], "SR_Sword_Medium_Outline", 0.05)
    return obs


COL_L, COL_W, COL_T = 90 * STUD, 12 * STUD, 2.4 * STUD  # 25.2 x 3.36 x 0.672 m
COL_ZC = COL_L + 0.9  # the guard's centre (and the gem's)


def colossus_blade(dx=None, dense=False):
    W, T = COL_W, COL_T
    st = [(2.6, dict(w=0.55 * W, t=0.9 * T, f=0.02 * W, g=0.01 * W, d=0.0)),
          (5.0, dict(w=0.86 * W, t=0.95 * T, f=0.03 * W, g=0.015 * W, d=0.0)),
          (7.5, dict(w=0.94 * W, t=0.97 * T, f=0.15 * W, g=0.085 * W, d=0.14 * T)),
          (12.0, dict(w=0.97 * W, t=T, f=0.17 * W, g=0.095 * W, d=0.19 * T)),
          (18.0, dict(w=1.0 * W, t=T, f=0.17 * W, g=0.095 * W, d=0.19 * T)),
          (23.0, dict(w=1.02 * W, t=T, f=0.17 * W, g=0.095 * W, d=0.19 * T)),
          (COL_L, dict(w=1.05 * W, t=T, f=0.16 * W, g=0.09 * W, d=0.17 * T))]
    b = Blade(st, kind=14)
    if dense:
        b = Blade([(z, b.params(z)) for z in [1.0 + (COL_L - 1.0) * i / 22 for i in range(23)]], kind=14, dx=dx)
    return b


def colossus():
    W = COL_W
    blade = colossus_blade()
    gb, gr = Geo(), Geo()
    gb.loft(blade.rings(), mats14("ColossusGold", "ColossusGoldDark", "ColossusEdge"))
    for k in range(9):
        z = 8.6 + k * 1.72
        big = k % 2 == 0
        for side in (1, -1):
            rune(gb, blade, z, 0.0, 1.2 if big else 1.0, 0.58 if big else 0.5, side, "Ink", 0.01)
            rune(gr, blade, z, 0.0, 0.9 if big else 0.7, 0.42 if big else 0.34, side, "Glow", 0.02)
    r = random.Random(9)
    for _ in range(26):
        chip(gb, blade, r.uniform(2.5, 24.4), r.choice((1, -1)), r.choice((1, -1)), r.uniform(0.35, 0.7), "ColossusGoldDark", 0.012)
    for _ in range(16):
        side, xs = r.choice((1, -1)), r.choice((1, -1))
        x = xs * r.uniform(0.27, 0.36) * W
        scratch(gb, blade, r.uniform(4, 23), x, r.uniform(0.6, 1.1), -xs * r.uniform(0.15, 0.3), side,
                "ColossusGoldDark" if xs > 0 else "ColossusEdge", 0.012, 0.07)

    # the guard: wings up and down, a dark raised plate, a socket for the gem, the ribbon's knot
    gg = Geo()
    zc = COL_ZC
    right = [(0.0, 1.5), (0.8, 1.05), (2.0, 0.9), (3.4, 1.6), (4.9, 3.0), (4.4, 1.3), (5.2, 0.7), (3.9, 0.1), (2.6, -0.3),
             (2.3, -1.9), (1.6, -0.6), (0.0, -1.4)]
    gg.prism(guard_outline(right), 1.6, ("ColossusGold", "ColossusGoldDark"), centre=(0, 0, zc), bevel=0.1, edge="ColossusEdge")
    gg.prism(guard_outline([(x * 0.62, z * 0.62) for x, z in right]), 1.86, ("ColossusGoldDark", "ColossusGoldDark"),
             centre=(0, 0, zc), bevel=0.06, edge="ColossusEdge")
    sock = Geo()
    sock.ring_solid(0.72, 1.0, 10, -1.04, 1.04, "ColossusGold", "ColossusGoldDark", bevel=0.05, edge="ColossusEdge")
    gg.extend(sock, Matrix.Translation((0, 0, zc)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
    gg.box((0, 0, COL_L - 0.15), (1.15 * W, 0.95, 0.5), "ColossusGoldDark", bevel=0.06, edge="ColossusEdge")
    for x in (3.1, 3.9):  # the ribbon's bow under the right arm
        gg.octa((x, 0, zc - 0.1), 0.42, 0.14, 0.26, ["Ribbon", "RibbonDark"] * 4)
    gg.octa((3.5, 0, zc - 0.2), 0.2, 0.2, 0.24, "RibbonDark")

    gem = Geo()
    n = 10
    gird = [(0.7 * math.cos(TAU * i / n), 0.0, 0.7 * math.sin(TAU * i / n)) for i in range(n)]
    for s in (1, -1):
        table = [(0.38 * math.cos(TAU * (i + 0.5) / n), s * 1.16, 0.38 * math.sin(TAU * (i + 0.5) / n)) for i in range(n)]
        for i in range(n):
            gem.flat([gird[i], gird[(i + 1) % n], table[i]], "GlowWhite" if i % 2 else "Glow", (gird[i][0], s, gird[i][2]))
            gem.flat([gird[(i + 1) % n], table[(i + 1) % n], table[i]], "Glow" if i % 2 else "GlowWhite",
                     (table[i][0], s, table[i][2]))
        gem.flat(table, "GlowWhite", (0, s, 0))

    gp = Geo()  # the grip (bands bevelled at the origin, then lifted into place) and the pommel
    z0 = zc + 1.2
    z1 = z0 + 5.2
    gp.tube(0.55, z0, z1, 8, "Grip")
    for k in range(4):
        zb = z0 + 0.45 + k * 1.3
        band = Geo()
        band.tube(0.68, 0, 0.38, 8, "ColossusGoldDark")
        bev = Geo()
        bev.piece(band.v, band.f, band.m, bevel=0.05, edge="ColossusEdge")
        gp.extend(bev, Matrix.Translation((0, 0, zb)))
    gpom = Geo()
    gpom.tube(0.84, z1 - 0.05, z1 + 0.34, 8, "ColossusGold")
    gpom.octa((0, 0, z1 + 1.25), 1.0, 1.0, 1.15, ["ColossusGold", "ColossusGoldDark"] * 4)
    gpom.octa((0, 0, z1 + 1.25), 0.45, 1.06, 0.5, "Glow")
    gpom.torus(0.62, 0.18, 12, 6, (0, 0, z1 + 2.75), "ColossusGoldDark", Matrix.Rotation(math.pi / 2, 3, "X"))

    zig = colossus_blade(dx=lambda z: 0.55 * W * (2 / math.pi) * math.asin(math.sin(TAU * (COL_L - z) / (0.23 * COL_L))), dense=True)
    gz = Geo()
    gz.loft(zig.rings(), mats14("ColossusGold", "ColossusGoldDark", "ColossusEdge"))

    obs = [build(gb, "SR_Colossus_Blade", "SR_Colossus"),
           build(gr, "SR_Colossus_Runes_Neon", "SR_Colossus"),
           build(gz, "SR_Colossus_Edge_Zig", "SR_Colossus", layout=(9, 0, 0)),
           build(gg, "SR_Colossus_Guard", "SR_Colossus"),
           build(gem, "SR_Colossus_Gem", "SR_Colossus", rest=(0, 0, zc)),
           build(gp, "SR_Colossus_Grip", "SR_Colossus"),
           build(gpom, "SR_Colossus_Pommel", "SR_Colossus")]
    # the ribbon: 8 segments hanging from the bow down beside the blade, each pivoting at its top edge
    rr = random.Random(5)
    for j in range(8):
        seg = Geo()
        w = 0.9 - 0.02 * j
        wv = rr.uniform(-0.06, 0.06)
        if j < 7:
            pts = [(-w / 2, 0.02), (w / 2, 0.02), (w / 2 + 0.03 + wv, -0.4), (w / 2 - 0.02, -0.8), (w / 2 - wv, -1.18),
                   (-w / 2 - wv, -1.18), (-w / 2 + 0.02, -0.8), (-w / 2 + wv, -0.4)]
        else:
            pts = [(-w / 2, 0.02), (w / 2, 0.02), (w / 2 + 0.03, -0.5), (w / 2 + 0.05, -1.35), (0.0, -0.9),
                   (-w / 2 - 0.05, -1.35), (-w / 2 + 0.03, -0.5)]
        seg.prism(pts, 0.07, ("Ribbon", "RibbonDark"))
        obs.append(build(seg, "SR_Colossus_Ribbon_%02d" % (j + 1), "SR_Colossus", rest=(3.5, 0, zc - 0.35 - j * 1.11)))
    outline([o for o in obs if o.name in ("SR_Colossus_Blade", "SR_Colossus_Guard", "SR_Colossus_Grip", "SR_Colossus_Pommel")],
            "SR_Colossus_Outline", 0.12)
    return obs


# Portals, the gate, the rune circle -----------------------------------------------------------------------
def portal_small():
    g = Geo()
    g.annulus(0.86, 1.0, 24, "PortalRim", z=0.0)
    for k in range(6):
        a = TAU * k / 6
        g.flat([(math.cos(a - 0.09), math.sin(a - 0.09), 0), (1.14 * math.cos(a), 1.14 * math.sin(a), 0),
                (math.cos(a + 0.09), math.sin(a + 0.09), 0)], "PortalRim", (0, 0, -1))
    g.annulus(0.64, 0.72, 24, "PortalInner", z=-0.01)
    g.annulus(0.46, 0.5, 24, "PortalRim", z=-0.02)
    g.annulus(0.24, 0.34, 24, "Glow", z=-0.025)
    g.disc(0.24, 24, "GlowWhite", z=-0.03)
    g.disc(0.86, 24, "PortalVoid", z=0.02)  # a dark hole in the sky: the gold rings read on it, the rings never merge
    g.annulus(1.0, 1.32, 24, "PortalHalo", z=0.015)  # a flat see-through glow round the rim (the game: a Beam or a glow decal)
    lod = Geo()
    lod.annulus(0.86, 1.0, 16, "PortalRim")
    lod.annulus(0.64, 0.72, 16, "PortalInner", z=-0.01)
    lod.disc(0.3, 16, "GlowWhite", z=-0.02)
    lod.disc(0.86, 16, "PortalVoid", z=0.02)
    return [build(g, "SR_Portal_Small", "SR_Portals"), build(lod, "SR_Portal_Small_LOD", "SR_Portals", layout=(-2.6, 0, 0))]


def glyph(g, kind, c, rad, tan, s, m, z):
    """Our own marks on a face looking -Z: a diamond, twin bars, a chevron, a ringed dot."""
    c = Vector((c[0], c[1], z))
    rad, tan = Vector((rad[0], rad[1], 0)), Vector((tan[0], tan[1], 0))
    hint = (0, 0, -1)
    if kind == 0:
        g.flat([c + rad * s, c + tan * s * 0.55, c - rad * s, c - tan * s * 0.55], m, hint)
    elif kind == 1:
        for o in (-0.3, 0.3):
            q = c + tan * s * o
            g.flat([q - rad * s - tan * s * 0.1, q + rad * s - tan * s * 0.1, q + rad * s + tan * s * 0.1,
                    q - rad * s + tan * s * 0.1], m, hint)
    elif kind == 2:
        for o in (1, -1):
            g.flat([c - rad * s * 0.6, c + tan * s * 0.6 * o + rad * s * 0.2, c + tan * s * 0.6 * o + rad * s * 0.55,
                    c - rad * s * 0.2], m, hint)
    else:
        g.flat([c + rad * s * 0.35, c + tan * s * 0.35, c - rad * s * 0.35, c - tan * s * 0.35], m, hint)
        for k in range(6):
            a0, a1 = TAU * k / 6, TAU * (k + 0.6) / 6
            p0 = c + (rad * math.cos(a0) + tan * math.sin(a0)) * s * 0.8
            p1 = c + (rad * math.cos(a1) + tan * math.sin(a1)) * s * 0.8
            q0 = c + (rad * math.cos(a0) + tan * math.sin(a0)) * s * 0.62
            q1 = c + (rad * math.cos(a1) + tan * math.sin(a1)) * s * 0.62
            g.flat([p0, p1, q1, q0], m, hint)


def polar(r, a):
    return (r * math.cos(a), r * math.sin(a))


def gate():
    obs = []
    # the inner ring: teeth round its rim, our marks on its face
    gi, gin = Geo(), Geo()
    gi.ring_solid(3.9, 5.0, 32, -0.25, 0.25, "PortalRim", "GoldDark", bevel=0.06, edge="GoldEdge")
    for k in range(16):
        a = TAU * k / 16
        rot = Matrix.Rotation(a, 3, "Z")
        gi.box((*polar(5.18, a), 0), (0.45, 0.5, 0.4), ["GoldDark", "GoldDark", "GoldDark", "GoldDark", "GoldDark", "GoldDark"],
               rot)
        gi.box((*polar(5.18, a), -0.2), (0.3, 0.34, 0.04), "PortalRim", rot)
        glyph(gin, k % 4, polar(4.45, a + TAU / 32), polar(1, a + TAU / 32), polar(1, a + TAU / 32 + math.pi / 2), 0.32,
              "GlowWhite", -0.27)
    # the middle ring: two rails, twelve crossbars, a mark in every cell
    gm, gmn = Geo(), Geo()
    gm.ring_solid(5.6, 5.88, 48, -0.2, 0.2, "PortalRim", "GoldDark", bevel=0.04, edge="GoldEdge")
    gm.ring_solid(7.32, 7.6, 48, -0.2, 0.2, "PortalRim", "GoldDark", bevel=0.04, edge="GoldEdge")
    for k in range(12):
        a = TAU * k / 12
        gm.beam((*polar(5.8, a), 0), (*polar(7.4, a), 0), (0.3, 0.34), ["PortalRim", "PortalRim", "GoldDark", "GoldDark", "GoldDark", "GoldDark"])
        glyph(gmn, (k + 1) % 4, polar(6.6, a + TAU / 24), polar(1, a + TAU / 24), polar(1, a + TAU / 24 + math.pi / 2), 0.5,
              "GlowWhite", -0.08)
    # the outer ring: thick, sixteen spikes, a row of notches and marks
    go, gon = Geo(), Geo()
    go.ring_solid(8.4, 9.6, 48, -0.4, 0.4, "PortalRim", "GoldDark", bevel=0.08, edge="GoldEdge")
    for k in range(16):
        a = TAU * k / 16
        tip = 11.2 if k % 2 == 0 else 10.5
        out = [polar(9.45, a - 0.075), polar(tip, a), polar(9.45, a + 0.075)]
        go.prism(out, 0.6, ("GoldDark", "GoldDark"), axis="z", bevel=0.05, edge="GoldEdge")
        go.flat([(*out[0], -0.31), (*out[1], -0.31), (*out[2], -0.31)], "PortalRim", (0, 0, -1))
        glyph(gon, 0, polar(9.0, a), polar(1, a), polar(1, a + math.pi / 2), 0.32, "GlowWhite", -0.42)
        b = a + TAU / 32
        go.box((*polar(9.0, b), -0.4), (0.5, 0.16, 0.06), "Ink", Matrix.Rotation(b, 3, "Z"))
    obs.append(build(gi, "SR_Gate_InnerRing", "SR_Gate"))
    obs.append(build(gin, "SR_Gate_InnerGlyphs_Neon", "SR_Gate"))
    obs.append(build(gm, "SR_Gate_MidRing", "SR_Gate"))
    obs.append(build(gmn, "SR_Gate_MidGlyphs_Neon", "SR_Gate"))
    obs.append(build(go, "SR_Gate_OuterRing", "SR_Gate"))
    obs.append(build(gon, "SR_Gate_OuterGlyphs_Neon", "SR_Gate"))
    # the spokes: an iris of eight wedges over the opening that slide out behind the rings
    for k in range(8):
        a = TAU * k / 8 + TAU / 16
        hw = math.pi / 8 - 0.025
        out = [polar(0.25, a - 0.05), polar(4.5, a - hw), polar(4.6, a), polar(4.5, a + hw), polar(0.25, a + 0.05)]
        sp = Geo()
        sp.prism(out, 0.3, ("Gold", "GoldDark"), axis="z", centre=(0, 0, 0.6), bevel=0.04, edge="GoldEdge")
        sp.strip([(*polar(0.7, a), 0.44), (*polar(4.3, a), 0.44)], [0.05, 0.12], "Ink", (0, 0, -1))
        obs.append(build(sp, "SR_Gate_Spoke_%02d" % (k + 1), "SR_Gate"))
    core = Geo()
    core.disc(2.6, 32, "GlowWhite", z=0.9)
    core.annulus(2.6, 3.95, 32, "Glow", z=0.9)
    obs.append(build(core, "SR_Gate_Core", "SR_Gate"))
    for ring in ("Inner", "Mid", "Outer"):
        outline([o for o in obs if o.name == "SR_Gate_%sRing" % ring], "SR_Gate_%sRing_Outline" % ring, 0.06)
    return obs


def rune_circle():
    gr, gn, gy = Geo(), Geo(), Geo()
    for r0, r1, n in ((5.0, 5.2, 64), (4.72, 4.8, 64), (3.62, 3.75, 64), (1.6, 1.72, 48), (0.6, 0.72, 32)):
        gr.annulus(r0, r1, n, "PortalRim")
    for k in range(24):
        a = TAU * k / 24
        gr.strip([(*polar(3.75, a), 0), (*polar(4.72, a), 0)], [0.05, 0.05], "PortalRim", (0, 0, -1))
        b = a + TAU / 48
        glyph(gn, k % 4, polar(4.24, b), polar(1, b), polar(1, b + math.pi / 2), 0.28, "GlowWhite", -0.01)
    for sq in range(2):  # two squares: an eight-pointed star of bars
        pts = [(*polar(3.55, TAU * i / 4 + sq * math.pi / 4), 0) for i in range(4)]
        for i in range(4):
            gr.strip([pts[i], pts[(i + 1) % 4]], [0.09, 0.09], "PortalRim", (0, 0, -1))
    for k in range(8):
        a = TAU * k / 8
        glyph(gn, 0, polar(1.15, a), polar(1, a), polar(1, a + math.pi / 2), 0.22, "GlowWhite", -0.01)
    gn.disc(0.3, 16, "GlowWhite", z=-0.01)
    for k in range(16):
        a = TAU * k / 16
        tip = 7.2 if k % 2 == 0 else 6.3
        gy.flat([(*polar(5.25, a - 0.045), 0), (*polar(tip, a), 0), (*polar(5.25, a + 0.045), 0)], "PortalRim", (0, 0, -1))
    return [build(gr, "SR_RuneCircle_Rings", "SR_Rune"), build(gn, "SR_RuneCircle_Glyphs_Neon", "SR_Rune"),
            build(gy, "SR_RuneCircle_Rays", "SR_Rune")]


# Clouds, debris, the crater ---------------------------------------------------------------------------------
def cloud_tone(n):
    return "CloudBottom" if n.z < -0.3 else "CloudTop"


def cloud(key, seed, balls, length):
    r = random.Random(seed)
    g = Geo()
    for i in range(balls):
        u = i / (balls - 1) - 0.5
        rad = r.uniform(1.1, 1.6) * (1.3 - abs(u) * 1.0)
        c = (u * length + r.uniform(-0.3, 0.3), r.uniform(-1.0, 1.0), rad * 0.3 + r.uniform(0.0, 0.5))
        g.sphere(c, (rad, rad * 0.9, rad * 0.8), 12, 7, cloud_tone, floor=0.0)
    return build(g, "SR_Cloud_" + key, "SR_Clouds", layout=((ord(key) - 65) * 14, 0, 0))


def cloud_ring():
    r = random.Random(31)
    g = Geo()
    for k in range(20):
        a = TAU * k / 20 + r.uniform(-0.08, 0.08)
        for j in range(2):
            rr = r.uniform(18.5, 27.0)
            rad = r.uniform(4.0, 6.5)
            c = (*polar(rr, a + r.uniform(-0.12, 0.12)), r.uniform(0.0, 1.2))
            g.sphere(c, (rad * 1.3, rad, rad * 0.5), 10, 6, cloud_tone, floor=0.0)
    return build(g, "SR_CloudRing", "SR_Clouds", layout=(20, 60, 0))


def rubble(key, seed, slab=False):
    r = random.Random(seed)
    pts = []
    for _ in range(10):
        a, b = r.uniform(0, TAU), r.uniform(-1, 1)
        q = math.sqrt(1 - b * b)
        pts.append(Vector((q * math.cos(a) * r.uniform(0.25, 0.36), q * math.sin(a) * r.uniform(0.2, 0.3),
                           b * r.uniform(0.17, 0.25) + 0.22)))
    if slab:
        for p in pts:
            p.z = min(p.z, 0.3)
    g = Geo()
    g.hull(pts, lambda n: ("Stone" if slab else "Rock") if n.z > 0.45 else ("StoneDark" if slab else "RockDark"))
    return build(g, "SR_Rubble_" + key, "SR_Debris", layout=((ord(key) - 65) * 1.2, 0, 0))


def convex2d(pts):
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def clip(a, b, poly):
    """The part of segment a-b inside a convex counter-clockwise polygon (Cyrus-Beck), or None."""
    t0, t1 = 0.0, 1.0
    d = (b[0] - a[0], b[1] - a[1])
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]
        n = (-(q[1] - p[1]), q[0] - p[0])  # inward for CCW
        num = n[0] * (a[0] - p[0]) + n[1] * (a[1] - p[1])
        den = n[0] * d[0] + n[1] * d[1]
        if abs(den) < 1e-12:
            if num < 0:
                return None
            continue
        t = -num / den
        if den > 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return None
    return (a[0] + d[0] * t0, a[1] + d[1] * t0), (a[0] + d[0] * t1, a[1] + d[1] * t1)


def plaza_slab(key, seed):
    r = random.Random(seed)
    pts = [polar(r.uniform(0.5, 0.75), TAU * i / 9 + r.uniform(-0.2, 0.2)) for i in range(9)]
    poly = convex2d([(round(x, 4), round(y, 4)) for x, y in pts])
    th = 0.2
    g = Geo()
    g.prism(poly, th, ("Stone", "StoneDark"), axis="z", centre=(0, 0, th / 2), bevel=0.02, edge="StoneLight")
    off = r.uniform(-0.1, 0.1)
    rows = [off - 0.36, off, off + 0.36]
    for y in rows:
        seg = clip((-1, y), (1, y), poly)
        if seg:
            g.strip([(*seg[0], th + 0.003), (*seg[1], th + 0.003)], [0.035, 0.035], "Joint", (0, 0, 1))
    for i, (ya, yb) in enumerate(zip(rows, rows[1:])):
        for x in (-0.45, 0.0, 0.45):
            x += 0.22 * (i % 2)
            seg = clip((x, ya), (x, yb), poly)
            if seg:
                g.strip([(*seg[0], th + 0.003), (*seg[1], th + 0.003)], [0.035, 0.035], "Joint", (0, 0, 1))
    return build(g, "SR_PlazaSlab_" + key, "SR_Debris", layout=((ord(key) - 65) * 1.8, -2.0, 0))


def crater():
    r = random.Random(11)
    radii = [0.0, 0.6, 1.2, 1.8, 2.2, 2.6, 2.95, 3.4, 3.9, 4.5]
    height = [0.02, 0.02, 0.03, 0.05, 0.16, 0.36, 0.44, 0.3, 0.12, 0.0]
    tone = ["Scorch", "Scorch", "Scorch", "RockDark", "RockDark", "Rock", "StoneLight", "Stone", "Stone"]
    n = 28
    g = Geo()
    grid = []
    for i, (rad, h) in enumerate(zip(radii, height)):
        if i == 0:
            grid.append([Vector((0, 0, h))])
            continue
        ring = []
        for j in range(n):
            a = TAU * j / n + (r.uniform(-0.05, 0.05) if i < len(radii) - 1 else 0)
            rj = rad * (r.uniform(0.92, 1.08) if 0 < i < len(radii) - 1 else 1)
            hj = h + (r.uniform(-0.06, 0.06) if 3 < i < len(radii) - 1 else 0)
            ring.append(Vector((rj * math.cos(a), rj * math.sin(a), hj)))
        grid.append(ring)
    for i in range(len(grid) - 1):
        a, b = grid[i], grid[i + 1]
        for j in range(n):
            if len(a) == 1:
                g.flat([a[0], b[j], b[(j + 1) % n]], tone[i], (0, 0, 1))
            else:
                g.flat([a[j], b[j], b[(j + 1) % n], a[(j + 1) % n]], tone[i], (0, 0, 1))
    for k in range(16):  # slabs of the plaza tipped up round the rim, inner edge raised
        a = TAU * k / 16 + r.uniform(-0.1, 0.1)
        rad = r.uniform(2.75, 3.7)
        size = (r.uniform(0.8, 1.2), r.uniform(0.65, 0.95), 0.2)
        tilt = math.radians(r.uniform(18, 42))
        rot = Matrix.Rotation(a, 3, "Z") @ Matrix.Rotation(tilt, 3, "Y") @ Matrix.Rotation(r.uniform(-0.3, 0.3), 3, "Z")
        g.box((*polar(rad, a), 0.32 + r.uniform(0.0, 0.15)), size, ["StoneDark", "Stone", "StoneDark", "StoneDark", "StoneDark", "StoneDark"], rot)
    for k in range(14):  # cracks running out across the plaza
        a = TAU * k / 14 + r.uniform(-0.12, 0.12)
        length = r.uniform(5.5, 8.5)
        path, widths = [], []
        steps = 7
        for s in range(steps + 1):
            u = s / steps
            rad = 3.6 + (length - 3.6) * u
            aa = a + r.uniform(-0.06, 0.06) * (s > 0)
            path.append((*polar(rad, aa), 0.012))
            widths.append(0.16 * (1 - u) + 0.02)
        g.strip(path, widths, "Ink", (0, 0, 1))
        if k % 3 == 0:  # a branch
            m = len(path) // 2
            b0 = Vector(path[m])
            ba = a + r.choice((-1, 1)) * 0.35
            g.strip([b0, (b0.x + 1.4 * math.cos(ba), b0.y + 1.4 * math.sin(ba), 0.012)], [widths[m] * 0.7, 0.02], "Ink", (0, 0, 1))
    for k in range(9):  # and across the scorched floor
        a = TAU * k / 9 + r.uniform(-0.2, 0.2)
        g.strip([(*polar(0.5, a), 0.04), (*polar(1.2, a + 0.1), 0.045), (*polar(2.0, a - 0.05), 0.08)], [0.08, 0.06, 0.02], "Ink", (0, 0, 1))
    return build(g, "SR_Crater", "SR_Debris", layout=(4, -10, 0))


# Houses and the plaza -----------------------------------------------------------------------------------------
def shards(g, back, c, right, up, normal, ww, wh, r):
    """A cracked pane: dark behind, glass shards fanned from a hit point, a few gone."""
    def P(u, v, out):
        return c + right * u + up * v + normal * out
    back.flat([P(-ww / 2, -wh / 2, 0.006), P(ww / 2, -wh / 2, 0.006), P(ww / 2, wh / 2, 0.006), P(-ww / 2, wh / 2, 0.006)],
              "WindowDark", normal)
    hit = (r.uniform(-0.15, 0.15) * ww, r.uniform(-0.1, 0.2) * wh)
    corners = [(ww / 2, wh / 2), (-ww / 2, wh / 2), (-ww / 2, -wh / 2), (ww / 2, -wh / 2)]
    cang = [math.atan2(v - hit[1], u - hit[0]) % TAU for u, v in corners]
    n = r.randint(7, 9)
    angs = sorted((TAU * i / n + r.uniform(-0.25, 0.25)) % TAU for i in range(n))

    def border(a):  # where the ray from the hit leaves the pane
        d = (math.cos(a), math.sin(a))
        ts = []
        for k, lim in ((0, ww / 2), (0, -ww / 2), (1, wh / 2), (1, -wh / 2)):
            if abs(d[k]) > 1e-9:
                t = (lim - hit[k]) / d[k]
                if t > 0:
                    ts.append(t)
        t = min(ts)
        return (hit[0] + d[0] * t, hit[1] + d[1] * t)
    gone = set(r.sample(range(n), 2))
    for i in range(n):
        a0, a1 = angs[i], angs[(i + 1) % n] + (TAU if i == n - 1 else 0)
        pts = [hit, border(a0)]
        for ca, cp in sorted(zip(cang, corners)):
            for cc in (ca, ca + TAU):
                if a0 < cc < a1:
                    pts.append(cp)
        pts.append(border(a1 % TAU))
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        pts = [(cx + (p[0] - cx) * 0.9, cy + (p[1] - cy) * 0.9) for p in pts]
        if i in gone:
            continue
        g.flat([P(u, v, 0.014) for u, v in pts], "Window", normal)


def house(key, w, d, h, rows, cols, ridge, wall, door_col, porch=False, chim=0.28, seed=1):
    r = random.Random(seed)
    W_, R_, N_, B_ = Geo(), Geo(), Geo(), Geo()
    pl, tb, pr = 0.34, 0.13, 0.035  # plinth height, timber width, how far timber stands proud
    W_.box((0, 0, pl / 2), (w + 0.1, d + 0.1, pl), "Stone", bevel=0.02, edge="StoneLight")
    W_.box((0, 0, h / 2), (w, d, h), wall)
    for sx in (-1, 1):
        for sy in (-1, 1):
            W_.box((sx * (w / 2 - tb / 2 + pr), sy * (d / 2 - tb / 2 + pr), (pl + h) / 2), (tb, tb, h - pl), "Timber")
    floor = h * 0.5 if rows == 2 else None
    levels = [pl + 0.06, h - 0.07] + ([floor] if floor else [])
    for z in levels:
        for sy in (-1, 1):
            W_.box((0, sy * d / 2, z), (w, 2 * pr, 0.12), "Timber")
        for sx in (-1, 1):
            W_.box((sx * w / 2, 0, z), (2 * pr, d, 0.12), "Timber")
    top_brace = floor or h - 0.1
    for sy in (-1, 1):
        for sx in (-1, 1):
            W_.beam((sx * (w / 2 - 0.12), sy * d / 2, pl + 0.1), (sx * (w / 2 - 0.75), sy * d / 2, top_brace - 0.05), (2 * pr, 0.1), "Timber")
    faces = {"front": (Vector((0, -d / 2, 0)), Vector((1, 0, 0)), Vector((0, -1, 0)), w),
             "back": (Vector((0, d / 2, 0)), Vector((-1, 0, 0)), Vector((0, 1, 0)), w),
             "left": (Vector((-w / 2, 0, 0)), Vector((0, -1, 0)), Vector((-1, 0, 0)), d),
             "right": (Vector((w / 2, 0, 0)), Vector((0, 1, 0)), Vector((1, 0, 0)), d)}
    if rows == 2:
        row_z = [pl + (floor - pl) * 0.52, floor + (h - floor) * 0.5]
    else:
        row_z = [pl + (h - pl) * 0.55]
    up = Vector((0, 0, 1))
    for fname, (o, right, normal, span) in faces.items():
        ncol = cols if fname in ("front", "back") else 1
        xs = [-span / 2 + span * (i + 0.5) / ncol for i in range(ncol)]
        for ri, zc in enumerate(row_z):
            for ci, x in enumerate(xs):
                c = o + right * x + up * zc
                if fname == "front" and ri == 0 and ci == door_col:  # the door
                    dw, dh = 0.8, 1.5
                    dc = o + right * x + up * (pl - 0.02 + dh / 2) + normal * 0.03
                    W_.box(dc, (dw if right.x else 0.06, 0.06 if right.x else dw, dh), "Door")
                    for s in (-1, 1):
                        W_.box(o + right * (x + s * (dw / 2 + 0.05)) + up * (pl + dh / 2) + normal * 0.04,
                               (0.1, 0.08, dh + 0.06), "Timber")
                    W_.box(o + right * x + up * (pl + dh + 0.04) + normal * 0.04, (dw + 0.3, 0.08, 0.1), "Timber")
                    W_.box(o + right * x + up * 0.06 + normal * 0.25, (dw + 0.3, 0.4, 0.12), "StoneLight")
                    W_.box(o + right * (x + 0.25) + up * (pl + dh * 0.5) + normal * 0.07, (0.06, 0.04, 0.06), "GoldDark")
                    continue
                ww = min(0.6, span / ncol * 0.46)
                wh = min(0.78, (h / len(row_z)) * 0.42)
                rot = None if right.x else Matrix.Rotation(math.pi / 2, 3, "Z")

                def B(cc, size, m):
                    W_.box(cc, size, m, rot)
                fo = normal * pr
                B(c + up * (wh / 2 + 0.04) + fo, (ww + 0.16, 2 * pr + 0.02, 0.08), "Timber")
                B(c - up * (wh / 2 + 0.04) + fo, (ww + 0.16, 2 * pr + 0.02, 0.08), "Timber")
                for s in (-1, 1):
                    B(c + right * s * (ww / 2 + 0.04) + fo, (0.08, 2 * pr + 0.02, wh), "Timber")
                B(c - up * (wh / 2 + 0.1) + normal * (pr * 2), (ww + 0.26, 0.16, 0.06), "Timber")  # the sill
                B(c + normal * (pr + 0.012), (0.04, 0.03, wh), "Timber")  # the cross
                B(c + normal * (pr + 0.012), (ww, 0.03, 0.04), "Timber")
                if ri == len(row_z) - 1 and fname == "front":  # shutters folded back
                    for s in (-1, 1):
                        B(c + right * s * (ww / 2 + 0.08 + ww * 0.25) + normal * 0.025, (ww * 0.5, 0.04, wh), "Door")
                pane = [c + right * (-ww / 2) + up * (-wh / 2), c + right * (ww / 2) + up * (-wh / 2),
                        c + right * (ww / 2) + up * (wh / 2), c + right * (-ww / 2) + up * (wh / 2)]
                N_.flat([p + normal * 0.012 for p in pane], "Window", normal)
                if fname == "front":
                    shards(B_, B_, c, right, up, normal, ww, wh, r)
    # the roof, built with its ridge along local X, turned when the ridge runs along Y
    rw, rd = (w, d) if ridge == "x" else (d, w)
    rh = 0.62 * rd
    ox, oy, th = 0.22, 0.3, 0.14
    a = math.atan2(rh, rd / 2)
    Rm = Matrix.Identity(4) if ridge == "x" else Matrix.Rotation(math.pi / 2, 4, "Z")
    roof = Geo()
    for s in (-1, 1):
        nrm = Vector((0, s * math.sin(a), math.cos(a)))
        eave = Vector((0, s * (rd / 2 + oy), h - oy * math.tan(a)))
        top = Vector((0, 0, h + rh))
        sec = [eave, eave + nrm * th, top + nrm * th + Vector((0, -s * th * 0.5, 0)), top + Vector((0, -s * th * 0.6, 0))]
        roof.prism([(p.y, p.z) for p in sec], rw + 2 * ox, ("RoofDark", "RoofDark"), axis="x")
        n_rows = 8
        slope = (top - eave).length
        dirv = (top - eave).normalized()
        for k in range(n_rows):
            u = (k + 0.5) / n_rows
            centre = eave + dirv * slope * u + nrm * (th + 0.04 + 0.014 * (n_rows - k))
            tilt = Matrix.Rotation(-s * (math.pi / 2 - a) + s * math.radians(-6), 3, "X")
            roof.box(centre, (rw + 2 * ox + 0.04, slope / n_rows * 1.2, 0.055), "Roof" if k % 2 else "RoofDark", tilt)
    roof.box((0, 0, h + rh + 0.06), (rw + 2 * ox + 0.08, 0.26, 0.26), "RoofDark", Matrix.Rotation(math.pi / 4, 3, "X"))
    for sx in (-1, 1):  # gables: wall, a king post, a collar beam, an attic window
        x = sx * (rw / 2 - 0.07)
        roof.prism([(-rd / 2, h), (rd / 2, h), (0, h + rh)], 0.14, (wall, wall), axis="x", centre=(x, 0, 0))
        xo = sx * (rw / 2 + pr)
        roof.box((xo, 0, h + rh * 0.42), (2 * pr, 0.12, rh * 0.84), "Timber")
        roof.box((xo, 0, h + rh * 0.2), (2 * pr, rd * 0.62, 0.1), "Timber")
        for s in (-1, 1):
            roof.beam((xo, s * (rd / 2 - 0.1), h + 0.05), (xo, s * 0.08, h + rh * 0.8), (2 * pr, 0.1), "Timber", up="Y")
        aw = 0.34
        attic = [(x + sx * 0.085, s1 * aw / 2, h + rh * 0.48 + s2 * aw / 2) for s1, s2 in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        win_geo = Geo()
        win_geo.flat(attic, "Window", (sx, 0, 0))
        N_.extend(win_geo, Rm)
    cz = h + rh * 0.75 + 0.45  # the chimney through the roof
    cy = rd * 0.18
    roof.box((chim * rw, cy, (h * 0.9 + cz) / 2), (0.42, 0.42, cz - h * 0.9), "Stone", bevel=0.02, edge="StoneLight")
    roof.box((chim * rw, cy, cz + 0.05), (0.56, 0.56, 0.1), "StoneDark")
    R_.extend(roof, Rm)
    if porch:  # a lean-to roof on two posts over the door
        x = -w / 2 + w * (door_col + 0.5) / cols
        R_.box((x, -d / 2 - 0.5, 1.85), (1.5, 1.05, 0.1), ["RoofDark", "Roof", "RoofDark", "RoofDark", "RoofDark", "RoofDark"],
               Matrix.Rotation(math.radians(14), 3, "X"))
        for s in (-1, 1):
            R_.box((x + s * 0.62, -d / 2 - 0.85, 0.86), (0.1, 0.1, 1.72), "Timber")
    lay = {"A": (-8, 0, 0), "B": (0, 0, 0), "C": (8, 0, 0)}[key]
    obs = [build(W_, "SR_House_%s_Walls" % key, "SR_Village", layout=lay),
           build(R_, "SR_House_%s_Roof" % key, "SR_Village", layout=lay),
           build(N_, "SR_House_%s_Windows_Neon" % key, "SR_Village", layout=lay),
           build(B_, "SR_House_%s_Windows_Broken" % key, "SR_Village", layout=lay)]
    outline(obs[:2], "SR_House_%s_Outline" % key, 0.04)
    return obs


def plaza():
    radii = [0.0, 0.55, 1.25, 2.0, 2.8, 3.6, 4.4, 5.1, 5.6]
    cells = [8, 16, 16, 24, 32, 32, 40, 48]
    g = Geo()
    z = 0.03
    for i, n in enumerate(cells):
        r0, r1 = radii[i], radii[i + 1]
        off = (i % 2) * 0.5
        for j in range(n):
            a0, a1 = TAU * (j + off) / n, TAU * (j + 1 + off) / n
            m = "StoneDark" if (j + i) % 2 else "Stone"
            if r0 == 0:
                g.flat([(0, 0, z), (*polar(r1, a0), z), (*polar(r1, a1), z)], "StoneDark", (0, 0, 1))
            else:
                g.flat([(*polar(r0, a0), z), (*polar(r1, a0), z), (*polar(r1, a1), z), (*polar(r0, a1), z)], m, (0, 0, 1))
            if r0 > 0:
                g.strip([(*polar(r0, a0), z), (*polar(r1, a0), z)], [0.03, 0.03], "Joint", (0, 0, 1), lift=0.003)
        if r0 > 0:
            g.annulus(r0 - 0.02, r0 + 0.02, max(n, 16), "Joint", z=z + 0.004, hint=(0, 0, 1))
    for k in range(8):  # an eight-pointed star of light stone in the middle
        a = TAU * k / 8
        g.flat([(0, 0, z + 0.005), (*polar(0.22, a - 0.39), z + 0.005), (*polar(0.52, a), z + 0.005), (*polar(0.22, a + 0.39), z + 0.005)],
               "StoneLight", (0, 0, 1))
    g.ring_solid(5.6, 5.95, 64, 0.0, 0.14, "StoneDark", "StoneDark")
    g.annulus(5.6, 5.95, 64, "StoneLight", z=0.141, hint=(0, 0, 1))
    return build(g, "SR_Plaza", "SR_Village", layout=(0, -16, 0))


# Atlas, export, review sheet ------------------------------------------------------------------------------------
def atlas():
    size = 256
    img = bpy.data.images.new("Tex_SR_Palette", size, size, alpha=False)
    px = [0.0] * (size * size * 4)
    cell = size // CELLS
    for k, (name, rgb, _, _) in enumerate(PALETTE):
        cx, cy = k % CELLS, CELLS - 1 - k // CELLS
        col = [c / 255.0 for c in rgb]
        for y in range(cy * cell, (cy + 1) * cell):
            for x in range(cx * cell, (cx + 1) * cell):
                i = (y * size + x) * 4
                px[i:i + 4] = col + [1.0]
    img.pixels = px
    img.filepath_raw = os.path.join(HERE, "Tex_SR_Palette.png")
    img.file_format = "PNG"
    img.save()
    m = bpy.data.materials.new("SR_M_Atlas")
    if bpy.app.version < (5, 0, 0):
        m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Closest"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def export_all(atlas_mat):
    vl = bpy.context.view_layer
    for gname, coll in COLLS.items():
        obs = [o for o in coll.objects if o.type == "MESH"]
        for o in vl.objects:
            o.select_set(False)
        saved = {}
        for o in obs:
            o.select_set(True)
            saved[o.name] = (o.location.copy(), [s.material for s in o.material_slots])
            o.location = Vector(o["rest"])
            for s in o.material_slots:
                s.material = atlas_mat
        vl.objects.active = obs[0]
        bpy.ops.export_scene.fbx(filepath=os.path.join(HERE, gname + ".fbx"), use_selection=True, object_types={"MESH"},
                                 apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", use_triangles=True,
                                 path_mode="COPY", embed_textures=True, bake_anim=False, add_leaf_bones=False)
        for o in obs:
            loc, mats = saved[o.name]
            o.location = loc
            for s, m in zip(o.material_slots, mats):
                s.material = m


SHEET = [  # (file, name prefixes, view from, excluded substrings)
    ("01_sword_small", ["SR_Sword_Small"], (-0.35, -1, 0.15), ["LOD"]),
    ("02_sword_small_front", ["SR_Sword_Small"], (0, -1, 0), ["LOD"]),
    ("03_sword_medium", ["SR_Sword_Medium"], (-0.35, -1, 0.15), []),
    ("04_colossus", ["SR_Colossus"], (-0.45, -1, 0.1), ["Zig"]),
    ("05_colossus_hilt", ["SR_Colossus_Guard", "SR_Colossus_Gem", "SR_Colossus_Grip", "SR_Colossus_Pommel",
                          "SR_Colossus_Ribbon"], (-0.5, -1, 0.25), []),
    ("06_colossus_zig", ["SR_Colossus_Edge_Zig"], (0, -1, 0), []),
    ("07_portal_small", ["SR_Portal_Small"], (0.15, -0.35, -1), []),
    ("08_gate", ["SR_Gate"], (0.2, -0.4, -1), []),
    ("09_gate_side", ["SR_Gate"], (0.1, -1, -0.45), []),
    ("10_rune", ["SR_RuneCircle"], (0.15, -0.35, -1), []),
    ("11_clouds", ["SR_Cloud_"], (-0.3, -1, 0.3), []),
    ("12_cloud_ring", ["SR_CloudRing"], (-0.2, -1, 0.7), []),
    ("13_rubble_slabs", ["SR_Rubble", "SR_PlazaSlab"], (-0.4, -1, 0.7), []),
    ("14_crater", ["SR_Crater"], (-0.5, -1, 0.75), []),
    ("15_house_A", ["SR_House_A"], (-0.65, -1, 0.35), ["Broken"]),
    ("16_house_B", ["SR_House_B"], (-0.65, -1, 0.35), ["Broken"]),
    ("17_house_C", ["SR_House_C"], (-0.65, -1, 0.35), ["Broken"]),
    ("18_house_A_broken", ["SR_House_A_Walls", "SR_House_A_Windows_Broken"], (-0.2, -1, 0.1), []),
    ("19_plaza", ["SR_Plaza"], (-0.2, -0.7, 1), ["Slab"]),
    ("20_cloud_A", ["SR_Cloud_A"], (-0.3, -1, 0.3), []),
]


def render_sheet(out):
    os.makedirs(out, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = scene.render.resolution_y = 720
    scene.render.film_transparent = True
    sh = scene.display.shading
    sh.light, sh.color_type = "STUDIO", "MATERIAL"
    sh.show_object_outline = True
    sh.object_outline_color = (0, 0, 0)
    sh.show_cavity = True
    try:
        sh.cavity_type = "BOTH"
    except Exception:
        pass
    cam = bpy.data.objects.new("SheetCam", bpy.data.cameras.new("SheetCam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.type = "ORTHO"
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    for fname, prefixes, view, excl in SHEET:
        obs = [o for o in meshes if any(o.name.startswith(p) for p in prefixes) and not o.name.endswith("_Outline")
               and not any(x in o.name for x in excl)]
        if not obs:
            continue
        for o in meshes:
            o.hide_render = o not in obs
        pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        centre, size = (lo + hi) / 2, (hi - lo).length
        d = Vector(view).normalized()
        q = (-d).to_track_quat("-Z", "Y")
        cam.rotation_mode = "QUATERNION"
        cam.rotation_quaternion = q
        cam.location = centre + d * size * 3
        right, upv = q @ Vector((1, 0, 0)), q @ Vector((0, 1, 0))
        ext = max(max(p.dot(right) for p in pts) - min(p.dot(right) for p in pts),
                  max(p.dot(upv) for p in pts) - min(p.dot(upv) for p in pts))
        cam.data.ortho_scale = ext * 1.08
        cam.data.clip_end = size * 10
        scene.render.filepath = os.path.join(out, fname + ".png")
        bpy.ops.render.render(write_still=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0
    sword_small()
    sword_medium()
    colossus()
    portal_small()
    gate()
    rune_circle()
    for key, seed, balls, length in (("A", 3, 6, 7.5), ("B", 8, 5, 6.0), ("C", 13, 6, 9.0), ("D", 21, 4, 5.0)):
        cloud(key, seed, balls, length)
    cloud_ring()
    for i, key in enumerate("ABCDEF"):
        rubble(key, 40 + i, slab=key in "EF")
    for i, key in enumerate("ABC"):
        plaza_slab(key, 60 + i)
    crater()
    house("A", 3.4, 2.8, 2.6, 2, 3, "x", "Wall1", door_col=1, chim=0.28, seed=1)
    house("B", 2.9, 3.0, 3.3, 2, 2, "y", "Wall2", door_col=0, chim=-0.25, seed=2)
    house("C", 4.2, 3.0, 2.3, 1, 4, "x", "Wall3", door_col=1, porch=True, chim=-0.3, seed=3)
    plaza()
    atlas_mat = atlas()
    print("\n%-34s %7s" % ("object", "tris"))
    worst = 0
    for coll in COLLS.values():
        for o in coll.objects:
            print("%-34s %7d" % (o.name, o["tris"]))
            worst = max(worst, o["tris"])
    print("largest mesh: %d tris (limit 8000)" % worst)
    if "--export" in argv:
        export_all(atlas_mat)
    bpy.context.preferences.filepaths.save_version = 0  # no .blend1 beside it
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "sword_rain_models.blend"))
    if opt("--sheet"):
        render_sheet(opt("--sheet"))


main()
