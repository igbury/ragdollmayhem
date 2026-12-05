# The rebuilt Arena's own models (2026-12): mountains, the volcano, conifers, retaining walls and cliffs, the
# podiums, the press's shelter, the pools' truss deck, road signs and lamps, the depot's crane, pallets, barrels
# and a farm hut. Same comic look and toolkit as assets/arena/build.py: chunky shapes, flat colours, a black shell.
#
# Run in Agor's open Blender through the Blender MCP (never headless), in a scene of its own:
#   exec(compile(open(path).read(), path, "exec"), {"__name__": "__main__", "__file__": path})
# then export.py (Arena2Kit.glb, manifest.json, src/server/Arena2Solids.luau, src/server/Arena2Voxels.luau).
#
# Roblox space, studs (x right, y up, front -Z); every piece stands on the ground at its origin.
import math
import os
import random
import re

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))

# the Piece toolkit from the army kit, then the arena kit's palette and helpers (everything before its first piece)
_army = open(os.path.join(REPO, "assets", "army", "build.py"), encoding="utf-8").read()
_head = _army.split("# ---------------------------------------------------------------- Soldier")[0]
_arena = open(os.path.join(REPO, "assets", "arena", "build.py"), encoding="utf-8").read()
_pal = _arena.split("# ---------------------------------------------------------------- palette")[1]
_pal = "# palette" + _pal.split("\n# ---------------------------------------------------------------- the plaza")[0]
exec(compile(_head + '\nPAINT = "FE01FE"\n' + _pal, "toolkit", "exec"))
B2R = R2B.inverted()


class Piece(Piece):  # noqa: F811 - one chamfer per edge, none on thin things: cut, angular shapes and few triangles
    def box(self, size, at, h, rot=(0, 0, 0), bevel=0.05):
        super().box(size, at, h, rot, bevel if bevel >= 0.12 and min(size) >= 1.2 else 0)

    def _bevel(self, edges, offset, clamp=False):
        shape = {f for e in edges for f in e.link_faces}
        others = set(self.bm.faces) - shape
        bmesh.ops.bevel(self.bm, geom=edges, offset=offset, segments=1, profile=0.5, affect="EDGES", clamp_overlap=clamp)
        faces = [f for f in self.bm.faces if f not in others]
        return faces, list({v for f in faces for v in f.verts})


# ---------------------------------------------------------------- palette --------------------
CONC, CONC_L, CONC_LL = "3A3E45", "5A606A", "8C929C"  # the spec's industrial concrete and two lighter ones
HAZ = "F7C52E"
BASALT, BASALT_L, BASALT_D, RUST = "232528", "34373D", "18191C", "8B3A2B"
ROCK_L, ROCK_M, ROCK_DK, SNOW = "8C93A0", "646B78", "434954", "EEF2F7"
LAVA_O, LAVA_Y = "FF3B00", "FF9A1E"  # neon
FIR = ("1E5A38", "2A7046", "3C8A54")
BRK, BRK_L, BRK_D = "9A4E3C", "B9694F", "74372A"
STEEL, STEEL_D = "4E5664", "2E333C"
WARN_R = "D8402F"
OUT = 0.14  # the shell on props
OUT_BIG = 0.32  # on mountains and the like: seen from a hundred studs and more

KIT = "Arena2Kit"
SOLIDS = {}  # [piece] = [(cframe's 12 numbers, size)]: what an unbreakable piece collides as
LOOK_ONLY = set()  # pieces that are scenery: no cubes to break into


def raw(p, pts, faces, color):
    """A closed shape from points; color: a hex or f(normal, centre) -> hex."""
    vs = [p.bm.verts.new(R2B @ Vector(q)) for q in pts]
    fs = [p.bm.faces.new([vs[i] for i in f]) for f in faces]
    bmesh.ops.recalc_face_normals(p.bm, faces=fs)
    for f in fs:
        f.normal_update()
        f.material_index = p._col(color(B2R @ f.normal, B2R @ f.calc_center_median()) if callable(color) else color)
    return fs


LIGHT = Vector((-0.45, 0.72, 0.5)).normalized()


def toned(light, mid, dark, top=None, above=None):
    """Painted shading: a facet's colour by how it faces the sun; over `above`, up-facing ones are `top`."""
    def pick(n, c):
        d = n.dot(LIGHT)
        if top and above and c.y > above and n.y > 0.05:
            return top
        return light if d > 0.52 else mid if d > 0.08 else dark
    return pick


def extrude(p, outline, z0, z1, color, m=None):
    """An XY outline pushed from z0 to z1, then moved by m (a Roblox-space 4x4)."""
    m = m or Matrix.Identity(4)
    n = len(outline)
    pts = [m @ Vector((x, y, z0)) for x, y in outline] + [m @ Vector((x, y, z1)) for x, y in outline]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    raw(p, pts, faces, color)


def stripes(p, length, height, depth, m, pitch=3.2, yellow=HAZ, black=INK):
    """A hazard band: a yellow bar `length` x `height` x `depth` centred at m, slanted black stripes on its front and back."""
    hx, hy = length / 2, height / 2
    extrude(p, [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)], -depth / 2, depth / 2, yellow, m)
    n = max(1, round(length / pitch))
    step = length / n
    for i in range(n):
        x = -hx + (i + 0.25) * step
        w, lean = step * 0.46, min(height * 0.6, step * 0.5)
        out = [(x, -hy), (x + w, -hy), (min(x + w + lean, hx), hy), (min(x + lean, hx), hy)]
        extrude(p, out, -depth / 2 - 0.05, depth / 2 + 0.05, black, m)


def place(x=0, y=0, z=0, yaw=0, pitch=0, roll=0):
    return (Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Y")
            @ Matrix.Rotation(math.radians(pitch), 4, "X") @ Matrix.Rotation(math.radians(roll), 4, "Z"))


def lettering(p, s, width, height, depth, m, h, back=False):
    """Heavy raised letters on the XY plane of m, reading from -Z (back: from +Z), at most width x height."""
    font = None
    win = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    for path in [os.path.join("/System/Library/Fonts/Supplemental", f) for f in ("Arial Black.ttf", "Impact.ttf", "Arial Bold.ttf")] \
            + [os.path.join(win, f) for f in ("ariblk.ttf", "impact.ttf", "arialbd.ttf")]:  # the same fonts on Windows
        if os.path.exists(path):
            font = bpy.data.fonts.load(path, check_existing=True)
            break
    cu = bpy.data.curves.new("_txt", "FONT")
    cu.body, cu.align_x, cu.align_y, cu.extrude, cu.resolution_u = s, "CENTER", "CENTER", depth / 2, 1
    if font:
        cu.font = font
    ob = bpy.data.objects.new("_txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    xs, ys = [v.co.x for v in me.vertices], [v.co.y for v in me.vertices]
    k = min(width / (max(xs) - min(xs)), height / (max(ys) - min(ys)))
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    side = 1 if back else -1
    vs = [p.bm.verts.new(R2B @ (m @ Vector((side * (v.co.x - cx) * k, (v.co.y - cy) * k, side * v.co.z)))) for v in me.vertices]
    fs = [p.bm.faces.new([vs[i] for i in q.vertices]) for q in me.polygons]
    ob.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    bmesh.ops.recalc_face_normals(p.bm, faces=fs)
    i = p._col(h)
    for f in fs:
        f.material_index = i


def solid(name, size, at, rot=None):
    m = Matrix.Translation(at) @ (rot.to_4x4() if rot else Matrix.Identity(4))
    SOLIDS.setdefault(name, []).append((m, size))


def finish(p, look_only=False):
    ob = p.finish()
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    col = bpy.data.collections.get(KIT) or bpy.data.collections.new(KIT)
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    col.objects.link(ob)
    if look_only or p.name in SOLIDS:
        LOOK_ONLY.add(p.name)
    return ob


# ---------------------------------------------------------------- mountains ------------------
def spire(p, rng, at, rx, rz, h, color, n=8, lean=(0, 0), bands=(0.0, 0.3, 0.6, 0.82)):
    """A spiky rock: rings of points closing on an apex, every facet flat."""
    pts, faces = [], []
    off = rng.uniform(0, math.tau)
    for k, t in enumerate(bands):
        r = (1 - t) ** 0.92
        for i in range(n):
            a = off + math.tau * (i + (0.5 if k % 2 else 0) + rng.uniform(-0.16, 0.16)) / n
            j = rng.uniform(0.8, 1.16) * r
            y = 0 if k == 0 else h * t + rng.uniform(-0.04, 0.04) * h
            pts.append((at[0] + lean[0] * t * h + math.cos(a) * rx * j, at[1] + y, at[2] + lean[1] * t * h + math.sin(a) * rz * j))
    pts.append((at[0] + lean[0] * h, at[1] + h, at[2] + lean[1] * h))
    for k in range(len(bands) - 1):
        for i in range(n):
            a, b = k * n + i, k * n + (i + 1) % n
            c, d = a + n, b + n
            if k % 2 == 0:  # the next ring is turned half a step on
                faces += [(a, b, c), (b, d, c)]
            else:
                faces += [(a, d, c), (a, b, d)]
    top = (len(bands) - 1) * n
    faces += [(top + i, top + (i + 1) % n, len(pts) - 1) for i in range(n)]
    faces.append(tuple(range(n - 1, -1, -1)))
    raw(p, pts, faces, color)


def peak(name, seed, parts, snow):
    rng = random.Random(seed)
    p = Piece(name, exact=True, outline=OUT_BIG)
    for at, rx, rz, h, lean in parts:
        spire(p, rng, (at[0], 0, at[1]), rx, rz, h, toned(ROCK_L, ROCK_M, ROCK_DK, SNOW, snow), lean=lean)
    return finish(p, True)


def peaks():
    peak("A2_PeakA", 3, [((0, 0), 26, 22, 47, (0.05, 0.02)), ((-21, -3), 17, 15, 31, (-0.12, -0.05)), ((20, 4), 18, 16, 35, (0.12, 0)),
                         ((8, -13), 13, 11, 20, (0.04, -0.14)), ((-10, 13), 13, 11, 22, (0, 0.1))], 37)
    peak("A2_PeakB", 11, [((-9, 1), 21, 19, 43, (-0.08, 0)), ((13, -2), 20, 18, 46, (0.07, -0.02)), ((30, 5), 13, 12, 24, (0.14, 0.02)),
                          ((-28, -4), 13, 12, 22, (-0.16, 0)), ((2, -14), 12, 10, 18, (0, -0.16))], 37)
    peak("A2_PeakC", 23, [((0, 0), 24, 18, 36, (-0.04, 0.03)), ((22, -3), 15, 13, 25, (0.1, -0.04)), ((-22, 3), 16, 13, 28, (-0.1, 0)),
                          ((-4, -12), 14, 10, 15, (0, -0.1))], 99)


# ---------------------------------------------------------------- the volcano ----------------
VOLCANO_RINGS = [(57, 0), (45, 11), (34.5, 22), (26, 33), (19.5, 45)]  # radius, height: steeper toward the rim
VOLCANO_IN = [(15.5, 45), (12, 37)]  # the crater: its lip, the lava


def volcano():
    """Based on the crater's floor (y -10), its rim at 45 (+35 in the world); lava in the crater and down its sides."""
    rng = random.Random(8)
    p = Piece("A2_Volcano", exact=True, outline=OUT_BIG)
    n = 16
    grid = []
    for k, (r, y) in enumerate(VOLCANO_RINGS):
        ring = []
        for i in range(n):
            a = math.tau * i / n
            j = rng.uniform(0.95, 1.07) if k < 4 else rng.uniform(0.97, 1.03)
            yy = 0 if k == 0 else y + (rng.uniform(-1.4, 1.4) if k < 4 else rng.choice((-2.2, 0, 0, -1)))
            ring.append(Vector((math.cos(a) * r * j, yy, math.sin(a) * r * j)))
        grid.append(ring)
    for r, y in VOLCANO_IN:
        base = grid[4] if y == 45 else None
        grid.append([Vector((math.cos(math.tau * i / n) * r, base[i].y if base else y, math.sin(math.tau * i / n) * r)) for i in range(n)])
    pts = [tuple(v) for ring in grid for v in ring]
    faces = []
    for k in range(len(grid) - 1):
        for i in range(n):
            a, b = k * n + i, k * n + (i + 1) % n
            faces += [(a, b, b + n), (a, b + n, a + n)] if (i + k) % 2 else [(a, b, a + n), (b, b + n, a + n)]
    last = (len(grid) - 1) * n
    faces += [tuple(range(last, last + n)), tuple(range(n - 1, -1, -1))]
    tone = toned(BASALT_L, BASALT, BASALT_D)

    def paint(nrm, c):
        if abs(c.y - 37) < 0.6 and math.hypot(c.x, c.z) < 6:
            return LAVA_O
        return tone(nrm, c)
    raw(p, pts, faces, paint)

    def on(k, i, s):  # on the cone: between columns i and i+1 at ring k
        return grid[k][i % n].lerp(grid[k][(i + 1) % n], s)

    def ribbon(col, widths, color, lift, start=4, end=0):
        rows = []
        for q, k in enumerate(range(start, end - 1, -1)):
            w = widths[q]
            mid = grid[k][col % n]
            nrm = Vector((mid.x, 0, mid.z)).normalized() * 0.75 + Vector((0, 0.66, 0))
            rows.append([on(k, col - 1, 1 - w) + nrm * lift, mid + nrm * (lift + 0.25), on(k, col, w) + nrm * lift])
        under = [[v - Vector((v.x, 0, v.z)).normalized() * 1.2 - Vector((0, 0.9, 0)) for v in row] for row in rows]
        m = len(rows)
        pts = [tuple(v) for row in rows for v in row] + [tuple(v) for row in under for v in row]
        fs, o = [], 3 * m
        for q in range(m - 1):
            for s in range(2):
                a = q * 3 + s
                fs += [(a, a + 1, a + 4, a + 3), (o + a, o + a + 3, o + a + 4, o + a + 1)]
            fs += [(q * 3, q * 3 + 3, o + q * 3 + 3, o + q * 3), (q * 3 + 2, o + q * 3 + 2, o + q * 3 + 5, q * 3 + 5)]
        fs += [(0, o, o + 1, o + 2, 2, 1), (3 * m - 3, 3 * m - 2, 3 * m - 1, o + 3 * m - 1, o + 3 * m - 2, o + 3 * m - 3)]
        raw(p, pts, fs, color)
    # streams run out of the notches in the rim, toward the arena (+x, +z) and one behind
    for col, widths in ((1, (0.5, 0.42, 0.3, 0.3, 0.42)), (3, (0.42, 0.3, 0.34, 0.24, 0.3)), (6, (0.36, 0.3, 0.2, 0.22, 0.3)), (13, (0.4, 0.3, 0.26, 0.2, 0.26))):
        ribbon(col, widths, LAVA_O, 0.5)
        ribbon(col, [w * 0.42 for w in widths], LAVA_Y, 0.95)
    for col in (0, 4, 5, 8, 9, 11, 14, 15):  # rusty cracks between them
        k = rng.choice((3, 4))
        ribbon(col, [0.05, 0.09, 0.06, 0.1, 0.05][: k], RUST, 0.3, start=k - 1, end=0)
    for i in range(9):  # boulders round its foot
        a = math.tau * (i + rng.uniform(-0.3, 0.3)) / 9
        s = rng.uniform(5, 10)
        spire(p, rng, (math.cos(a) * 55, 0, math.sin(a) * 55), s * 0.8, s * 0.7, s * 1.1, toned(BASALT_L, BASALT, BASALT_D), n=6, bands=(0, 0.5))
    # what it collides as: a slab under every facet, the crater's walls and the lava
    for k in range(len(grid) - 1):
        for i in range(n):
            a, b, c, d = grid[k][i], grid[k][(i + 1) % n], grid[k + 1][(i + 1) % n], grid[k + 1][i]
            up = ((c + d) / 2 - (a + b) / 2)
            right = ((b + c) / 2 - (a + d) / 2)
            nrm = right.cross(up).normalized()
            mid = (a + b + c + d) / 4
            out = Vector((mid.x, 0, mid.z)).normalized()
            want = out if k < 4 else Vector((0, 1, 0)) if k == 4 else -out
            if nrm.dot(want) < 0:
                nrm = -nrm
            y = up.normalized()
            x = y.cross(nrm).normalized()
            rot = Matrix((x, y, nrm)).transposed()
            wide = max((b - a).length, (c - d).length)
            solid("A2_Volcano", (wide, up.length + 0.6, 3), mid - nrm * 1.5, rot)
    finish(p, True)


# ---------------------------------------------------------------- conifers -------------------
def fir(p, rng, at, h, r, tiers=5):
    x, z = at
    p.cyl(r * 0.42, h * 0.22, (x, h * 0.11, z), TRUNK, segs=7)
    y, top = h * 0.14, h
    for i in range(tiers):
        t = i / tiers
        dia = 2 * r * (1 - t * 0.78)
        tall = (top - y) * (0.46 if i < tiers - 1 else 1)
        p.cyl(dia, tall, (x + rng.uniform(-0.3, 0.3), y + tall / 2, z + rng.uniform(-0.3, 0.3)), FIR[(i + rng.randrange(2)) % 3], segs=7,
              d2=dia * (0.22 if i < tiers - 1 else 0.02), rot=(rng.uniform(-3, 3), rng.uniform(0, 50), rng.uniform(-3, 3)))
        y += tall * 0.56


def firs():
    rng = random.Random(5)
    p = Piece("A2_FirA", exact=True, outline=0.2)
    fir(p, rng, (0, 0), 34, 8.5, 5)
    finish(p, True)
    p = Piece("A2_FirB", exact=True, outline=0.2)
    fir(p, rng, (0, 0), 25, 7, 4)
    finish(p, True)
    p = Piece("A2_FirClump", exact=True, outline=0.24)  # 34 wide, 18 deep: a wall of them shuts the west
    for at, h, r in (((-11, 2), 30, 8), ((1, -3), 37, 9), ((12, 3), 28, 7.6), ((-4, 7), 20, 6)):
        fir(p, rng, at, h, r, 4)
    for x in (-15, -6, 7, 16):
        p.ball((7, 5, 6), (x, 1.6, -6 + rng.uniform(-1, 1)), FIR[rng.randrange(3)], segs=7, rings=5)
    finish(p, True)


# ---------------------------------------------------------------- walls and cliffs ------------
def wall_panel():
    """The plateau's retaining wall, 16 wide: bricks set in a frame of concrete, a hazard band under the parapet. It
    faces -Z; its back (z 0) stands against the plateau, 15 up to the street and a parapet of 3 over it."""
    rng = random.Random(4)
    p = Piece("A2_WallPanel", exact=True, outline=OUT)
    p.box((16, 18, 1.6), (0, 9, -0.8), CONC_L, bevel=0)
    p.box((16, 2.4, 3.2), (0, 1.2, -1.6), CONC, bevel=0.2)
    p.box((16, 2.2, 2.6), (0, 12.1, -1.3), CONC, bevel=0.2)
    for x in (-7.1, 7.1):
        p.box((1.8, 9.4, 2.6), (x, 6.6, -1.3), CONC, bevel=0.2)
    p.box((12.2, 8.8, 0.5), (0, 6.7, -1.8), BRK_D, bevel=0)  # the mortar's shadow
    for row in range(6):
        y = 2.9 + row * 1.48
        for k in range(-3, 4):
            x = k * 2.2 + (1.1 if row % 2 else 0)
            lo, hi = max(x - 1.0, -6.0), min(x + 1.0, 6.0)
            if hi - lo < 0.5:
                continue
            p.box((hi - lo, 1.24, 0.5), ((lo + hi) / 2, y + 0.55, -2.1 - rng.choice((0, 0, 0.14))), rng.choice((BRK, BRK, BRK, BRK_L)), bevel=0.06)
    stripes(p, 16, 1.5, 3.0, place(0, 14.1, -1.5))
    p.box((16, 2.4, 2.0), (0, 16.1, -1.0), CONC_L, bevel=0.12)
    p.box((16, 0.8, 2.8), (0, 17.6, -1.0), CONC, bevel=0.15)
    solid(p.name, (16, 18, 2.6), (0, 9, -1.3))
    finish(p)
    p = Piece("A2_WallPillar", exact=True, outline=OUT)
    p.box((5, 2.6, 5), (0, 1.3, 0), CONC, bevel=0.25)
    p.box((4, 18, 4), (0, 9, 0), CONC_L, bevel=0.25)
    p.box((4.4, 1.0, 4.4), (0, 6, 0), CONC, bevel=0.15)
    stripes(p, 4.6, 1.5, 4.6, place(0, 14.1, 0), pitch=1.7)
    stripes(p, 4.58, 1.48, 4.62, place(0, 14.1, 0, yaw=90), pitch=1.7)
    p.box((5.2, 1.2, 5.2), (0, 18.4, 0), CONC, bevel=0.25)
    p.box((2.6, 1.8, 2.6), (0, 19.8, 0), WARM, bevel=0.3)
    p.box((3.2, 0.5, 3.2), (0, 20.9, 0), CONC, bevel=0.12)
    solid(p.name, (4.4, 19, 4.4), (0, 9.5, 0))
    finish(p)


def cliffs():
    """The crater's edge, 16 wide, 10 down: columns of basalt, rust in the gaps. It faces -Z, its back at z 0."""
    for name, seed in (("A2_CliffA", 2), ("A2_CliffB", 9)):
        rng = random.Random(seed)
        p = Piece(name, exact=True, outline=0.18)
        p.box((16, 9.6, 2), (0, 4.8, -1.0), RUST, bevel=0)
        x = -8.4
        while x < 7.6:
            d = rng.uniform(2.8, 4.6)
            h = rng.uniform(8.2, 11.4)
            z = -2.2 - rng.uniform(0, 1.5)
            p.cyl(d * 1.14, h, (x + d / 2, h / 2, z), rng.choice((BASALT, BASALT, BASALT_L, BASALT_D)), segs=6, rot=(rng.uniform(-3, 3), rng.uniform(0, 60), rng.uniform(-3, 3)))
            if rng.random() < 0.6:
                hh = h * rng.uniform(0.25, 0.5)
                p.cyl(d * 0.8, hh, (x + d * rng.uniform(0.2, 0.8), hh / 2, z - d * 0.62), rng.choice((BASALT_L, BASALT)), segs=6, rot=(0, rng.uniform(0, 60), 0))
            x += d * 0.86
        solid(p.name, (16, 10, 4), (0, 5, -2))
        finish(p)
    rng = random.Random(6)
    p = Piece("A2_Basalt", exact=True, outline=0.16)  # a clump of spikes on the crater's floor
    for at, r, h, lean in (((0, 0), 3.2, 14, (0.06, 0)), ((3.4, 1.6), 2.6, 9, (0.22, 0.06)), ((-3.2, 1.2), 2.8, 10, (-0.2, 0.05)),
                           ((0.8, -3.2), 2.4, 7, (0, -0.24)), ((-1.4, 3.4), 2.2, 5.5, (-0.05, 0.2))):
        spire(p, rng, (at[0], 0, at[1]), r, r, h, toned(BASALT_L, BASALT, BASALT_D), n=6, lean=lean, bands=(0, 0.45))
    for a in (0.4, 2.2, 4.4):
        p.box((0.7, 0.3, 6.5), (math.cos(a) * 3.6, 0.15, math.sin(a) * 3.6), RUST, rot=(0, math.degrees(-a) + 90, 0), bevel=0)
    finish(p)


# ---------------------------------------------------------------- the hub --------------------
def chamfered(h, c):
    return [(-h + c, -h), (h - c, -h), (h, -h + c), (h, h - c), (h - c, h), (-h + c, h), (-h, h - c), (-h, -h + c)]


def podium():
    """What the press and the ring stand on: 44 square with cut corners, 2 up, a thick frame and a hazard band round
    its edge, two steps up each side."""
    p = Piece("A2_Podium", exact=True, outline=OUT)
    p.slab(chamfered(22, 6), 0, 1.8, (0, 0, 0), CONC, bevel=0.2)
    p.slab(chamfered(21.4, 5.8), 1.7, 2.0, (0, 0, 0), HAZ, bevel=0)
    side, cut = 2 * (21.4 - 5.8), 5.8 * math.sqrt(2)
    for k in range(4):
        n = 10
        for i in range(n):  # stripes across the yellow frame on top
            t = -side / 2 + (i + 0.5) * side / n
            m = place(yaw=90 * k) @ place(t, 2.0, -20.35, yaw=28)
            extrude(p, [(-0.62, -0.06), (0.62, -0.06), (0.62, 0.08), (-0.62, 0.08)], -1.15, 1.15, INK, m)
        for i in range(3):
            t = -cut / 2 + (i + 0.5) * cut / 3
            m = place(yaw=90 * k + 45) @ place(t, 2.0, -(21.4 * 2 - 5.8) / math.sqrt(2) + 1.05, yaw=28)
            extrude(p, [(-0.62, -0.06), (0.62, -0.06), (0.62, 0.08), (-0.62, 0.08)], -1.1, 1.1, INK, m)
        for y, d, h in ((0.35, 2.6, 0.7), (0.75, 1.3, 1.5)):  # steps
            m = place(yaw=90 * k)
            extrude(p, [(-6, 0), (6, 0), (6, h), (-6, h)], -22 - d, -21.5, CONC_L, m)
    p.slab(chamfered(19.2, 5.2), 1.9, 2.15, (0, 0, 0), CONC_L, bevel=0)
    for i in range(-2, 3):  # the plates' joints
        for yaw in (0, 90):
            m = place(yaw=yaw) @ place(i * 7.6, 2.15, 0)
            w = 18.6 if abs(i) < 2 else 14.6
            extrude(p, [(-0.14, -0.05), (0.14, -0.05), (0.14, 0.04), (-0.14, 0.04)], -w, w, CONC, m)
    solid(p.name, (44, 2.15, 32), (0, 1.075, 0))
    solid(p.name, (32, 2.15, 6), (0, 1.075, 19))
    solid(p.name, (32, 2.15, 6), (0, 1.075, -19))
    for k in range(4):
        m = Matrix.Rotation(math.radians(90 * k), 3, "Y")
        solid(p.name, (12, 0.7, 2.6), m @ Vector((0, 0.35, -23.3)), m)
        solid(p.name, (12, 1.5, 1.3), m @ Vector((0, 0.75, -22.65)), m)
    finish(p)


def shelter():
    """The hydraulic press's open steel roof, over the podium (its origin is the podium's top): the press is 42 high."""
    p = Piece("A2_Shelter", exact=True, outline=OUT)
    X, Z, H = 18, 15.5, 47
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * X, sz * Z
            p.box((4.6, 1.2, 4.6), (x, 0.6, z), CONC, bevel=0.2)
            for dx in (-1.15, 1.15):  # an H-beam column
                p.box((0.7, H, 2.8), (x + dx, H / 2, z), STEEL, bevel=0.08)
            p.box((1.7, H, 0.7), (x, H / 2, z), STEEL_D, bevel=0.05)
            stripes(p, 3.4, 5.5, 3.3, place(x, 4.2, z), pitch=3.0)
            beam(p, (x, H - 9, z), (x - sx * 8, H - 0.6, z), 1.1, STEEL_D, bevel=0.08)
            beam(p, (x, H - 9, z), (x, H - 0.6, z - sz * 8), 1.1, STEEL_D, bevel=0.08)
            solid(p.name, (3.4, H, 3), (x, H / 2, z))
    for sz in (-1, 1):  # trusses along x
        z = sz * Z
        p.box((44, 1.2, 1.4), (0, H, z), STEEL, bevel=0.1)
        p.box((44, 1.2, 1.4), (0, H + 5, z), STEEL, bevel=0.1)
        for i in range(8):
            x0, x1 = -20 + i * 5, -15 + i * 5
            a, b = (x0, H, z), (x1, H + 5, z)
            if i % 2:
                a, b = (x0, H + 5, z), (x1, H, z)
            beam(p, a, b, 0.8, STEEL_D, bevel=0.05)
    for sx in (-1, 1):
        p.box((1.4, 1.2, 2 * Z), (sx * X, H, 0), STEEL, bevel=0.1)
        p.box((1.4, 1.2, 2 * Z), (sx * 21, H + 5, 0), STEEL, bevel=0.1)
    for i in range(6):  # the roof: panels with gaps, red and cream
        x = -19.5 + i * 7.8
        p.box((6.2, 0.8, 38), (x, H + 6.2, 0), WARN_R if i % 2 == 0 else TRIM, bevel=0.15)
    for sz in (-1, 1):
        stripes(p, 47, 1.8, 1.0, place(0, H + 6.1, sz * 19.4))
    lettering(p, "HYDRAULIC PRESS", 30, 3.2, 0.5, place(0, H + 2.5, -Z - 1.0), HAZ)
    p.box((33, 4.4, 0.5), (0, H + 2.5, -Z - 0.75), INK, bevel=0.15)
    solid(p.name, (47, 1, 39), (0, H + 6.2, 0))
    finish(p)


# ---------------------------------------------------------------- the hazard zone -------------
POOL_X, DECK_Y, WALK_Y = 42, 6, 13  # the pools' pitch, the deck they stand on, the catwalks


def pool_deck():
    """The three pools' trestle, the row along x, the jump along -Z: a deck 6 up on trusses, catwalks at 13 between and
    beside the pools, all joined by a walkway across the launch side (under the ramp's lip), stairs at its ends."""
    p = Piece("A2_PoolDeck", exact=True, outline=OUT)
    W, Z0, Z1 = 67, -29, 29
    p.box((2 * W, 1, Z1 - Z0), (0, DECK_Y - 0.5, 0), CONC_L, bevel=0.1)
    for z in (Z0, Z1):
        p.box((2 * W + 1, 1.5, 1.2), (0, DECK_Y - 0.6, z), STEEL, bevel=0.1)
        p.box((2 * W + 1, 1.0, 1.2), (0, 0.5, z), STEEL, bevel=0.1)
        n = 12
        for i in range(n + 1):
            x = -W + i * 2 * W / n
            p.box((1.2, DECK_Y - 1, 1.2), (x, DECK_Y / 2 - 0.2, z), STEEL_D, bevel=0.06)
            if i < n:
                x1 = x + 2 * W / n
                beam(p, (x, 0.8, z), (x1, DECK_Y - 1.2, z), 0.7, STEEL_D, bevel=0.04)
                beam(p, (x, DECK_Y - 1.2, z), (x1, 0.8, z), 0.7, STEEL_D, bevel=0.04)
    for x in (-W, W):
        p.box((1.2, 1.5, Z1 - Z0), (x, DECK_Y - 0.6, 0), STEEL, bevel=0.1)
        for i in range(6):
            z0, z1 = Z0 + i * 58 / 6, Z0 + (i + 1) * 58 / 6
            beam(p, (x, 0.8, z0), (x, DECK_Y - 1.2, z1), 0.7, STEEL_D, bevel=0.04)
            beam(p, (x, DECK_Y - 1.2, z0), (x, 0.8, z1), 0.7, STEEL_D, bevel=0.04)
    stripes(p, 2 * W, 1.4, 0.5, place(0, DECK_Y - 0.6, Z0 - 0.75))
    solid(p.name, (2 * W, DECK_Y, Z1 - Z0), (0, DECK_Y / 2, 0))

    def rail(x0, x1, z0, z1):  # a handrail along x or z
        along = max(x1 - x0, z1 - z0)
        for y in (1.6, 3.2):
            p.box((max(x1 - x0, 0.45), 0.45, max(z1 - z0, 0.45)), ((x0 + x1) / 2, WALK_Y + y, (z0 + z1) / 2), HAZ, bevel=0.05)
        n = max(1, round(along / 8))
        for i in range(n + 1):
            t = i / n
            p.box((0.6, 3.4, 0.6), (x0 + (x1 - x0) * t, WALK_Y + 1.7, z0 + (z1 - z0) * t), HAZ, bevel=0.05)

    for x, w in ((-63, 7), (-21, 6), (21, 6), (63, 7)):  # catwalks along the pools
        p.box((w, 0.7, Z1 - Z0), (x, WALK_Y - 0.35, 0), STEEL, bevel=0.06)
        for z in range(-26, 27, 4):
            p.box((w - 0.8, 0.16, 0.5), (x, WALK_Y + 0.02, z), STEEL_D, bevel=0)
        for z in (-25, 0, 25):
            for dx in (-w / 2 + 0.6, w / 2 - 0.6):
                p.box((0.9, WALK_Y - DECK_Y - 0.7, 0.9), (x + dx, (WALK_Y + DECK_Y) / 2 - 0.35, z), STEEL_D, bevel=0.05)
        rail(x - w / 2, x - w / 2, Z0, Z1)
        rail(x + w / 2, x + w / 2, Z0, Z1)
        rail(x - w / 2, x + w / 2, Z0, Z0)
        solid(p.name, (w, 0.8, Z1 - Z0), (x, WALK_Y - 0.4, 0))
    # the walkway across, under the ramp's lip
    p.box((2 * W, 0.8, 7), (0, WALK_Y - 0.4, Z1 + 3.5), STEEL, bevel=0.06)
    for x in range(-64, 65, 4):
        p.box((0.5, 0.16, 6), (x, WALK_Y + 0.02, Z1 + 3.5), STEEL_D, bevel=0)
    for x in (-66, -44, -22, 22, 44, 66):
        for z in (Z1 + 1, Z1 + 6):
            p.box((1.2, WALK_Y - 0.8, 1.2), (x, (WALK_Y - 0.8) / 2, z), STEEL_D, bevel=0.06)
        beam(p, (x, 0.6, Z1 + 1), (x, WALK_Y - 1, Z1 + 6), 0.7, STEEL_D, bevel=0.04)
    solid(p.name, (2 * W, 0.8, 7), (0, WALK_Y - 0.4, Z1 + 3.5))
    rail(-W, -60, Z1 + 7, Z1 + 7)
    rail(-50, 50, Z1 + 7, Z1 + 7)
    rail(60, W, Z1 + 7, Z1 + 7)
    for x0, x1 in ((-59.5, -24), (-18, 18), (24, 59.5)):
        rail(x0, x1, Z1, Z1)
    stripes(p, 2 * W, 1.0, 0.4, place(0, WALK_Y - 0.5, Z1 + 7.2))
    # stairs at either end, down away from the pools
    run = 22
    for x in (-55, 55):
        n = 11
        for i in range(n):
            y = WALK_Y * (1 - (i + 1) / (n + 1))
            p.box((9, 0.7, 2.3), (x, y - 0.35, Z1 + 7 + (i + 0.5) * run / n), STEEL, bevel=0.06)
        for dx in (-4.7, 4.7):
            beam(p, (x + dx, WALK_Y - 0.7, Z1 + 7), (x + dx, 0.2, Z1 + 7 + run), 1.1, STEEL_D, bevel=0.05, depth=0.7)
            beam(p, (x + dx, WALK_Y + 3, Z1 + 7), (x + dx, 3.2, Z1 + 7 + run), 0.45, HAZ, bevel=0.05)
            for i in range(4):
                t = i / 3
                p.box((0.6, 3.6, 0.6), (x + dx, WALK_Y * (1 - t) + 1.5, Z1 + 7 + run * t), HAZ, bevel=0.05)
        ang = math.atan2(WALK_Y, run)
        rot = Matrix.Rotation(ang, 3, "X")
        solid(p.name, (10, 1, math.hypot(WALK_Y, run) + 0.5), Vector((x, WALK_Y / 2, Z1 + 7 + run / 2)) + rot @ Vector((0, -0.5, 0)), rot)
    finish(p)


# ---------------------------------------------------------------- roads ----------------------
SIGN_COLOURS = {"DOWNTOWN": "3A7AD8", "INDUSTRIAL": "F08A24", "HAZARD ZONE": "D8402F", "FARM": "3E9A3A", "BOSS ARENA": "6B3FA8", "CENTRAL HUB": "F7C52E"}


def arrow(p, text, y, yaw, length=18, high=4.2):
    """One board of a signpost, pointing along `yaw` (0: +x; degrees, turning toward -z)."""
    m = place(0, y, 0, yaw=yaw) @ place(length / 2 - 2.6, 0, 0)
    color = SIGN_COLOURS[text]

    def outline(g):
        hx, hy, tip = length / 2 + g, high / 2 + g, 2.6 + g * 0.6
        return [(-hx, -hy), (hx - tip, -hy), (hx - tip, -hy - 0.8), (hx + 0.9, 0), (hx - tip, hy + 0.8), (hx - tip, hy), (-hx, hy), (-hx + 1.1, 0)]
    extrude(p, outline(0.32), -0.5, 0.5, INK, m)
    extrude(p, outline(0), -0.66, 0.66, color, m)
    ink = INK if text == "CENTRAL HUB" else "FFF8E8"
    for back in (False, True):
        lettering(p, text, length - 6.4, 2.6, 0.4, m @ place(0.7, 0, 0.75 if back else -0.75), ink, back)  # clear of the post


def signpost(name, boards):
    p = Piece(name, exact=True, outline=OUT)
    p.slab(ngon(3.4, 8, math.pi / 8), 0, 1.3, (0, 0, 0), CONC, bevel=0.2)
    p.slab(ngon(2.5, 8, math.pi / 8), 1.2, 2.2, (0, 0, 0), HAZ, bevel=0.15)
    for k in range(8):
        a = math.tau * k / 8
        p.box((0.8, 1.05, 0.5), (math.cos(a) * 2.2, 1.7, math.sin(a) * 2.2), INK, rot=(0, 90 - math.degrees(a), 24), bevel=0)
    top = 9.2 + 5.0 * len(boards)
    p.cyl(1.7, top - 1.6, (0, top / 2 + 0.8, 0), STEEL_D, segs=8)
    for i, (text, yaw) in enumerate(boards):
        arrow(p, text, top - 2.6 - i * 5.0, yaw)
    p.ball((2.9, 2.6, 2.9), (0, top + 0.9, 0), WARN_R, segs=8, rings=6)
    finish(p)


def signs():
    # yaw 0 points at +x (east), 90 at -z (north), 180 at west, 270 at south: the world's, so they stand unturned
    signpost("A2_SignNE", [("INDUSTRIAL", 0), ("BOSS ARENA", 180), ("CENTRAL HUB", 225)])
    signpost("A2_SignSE", [("DOWNTOWN", 0), ("INDUSTRIAL", 90), ("CENTRAL HUB", 180)])
    signpost("A2_SignS", [("DOWNTOWN", 0), ("FARM", 180), ("CENTRAL HUB", 90)])
    signpost("A2_SignSW", [("FARM", 225), ("HAZARD ZONE", 90), ("CENTRAL HUB", 45)])
    signpost("A2_SignW", [("HAZARD ZONE", 180), ("FARM", 270), ("CENTRAL HUB", 0)])
    signpost("A2_SignN", [("BOSS ARENA", 90), ("INDUSTRIAL", 0), ("HAZARD ZONE", 180)])


def road_lamp():
    """A fat street lamp, its arm out over the road (-Z)."""
    p = Piece("A2_RoadLamp", exact=True, outline=OUT)
    p.box((3.2, 1.6, 3.2), (0, 0.8, 0), CONC, bevel=0.25)
    stripes(p, 2.5, 2.6, 2.5, place(0, 2.8, 0), pitch=1.3)
    p.cyl(1.5, 14, (0, 10.5, 0), STEEL_D, segs=8, d2=1.15)
    p.cyl(2.0, 0.8, (0, 9, 0), STEEL, segs=8)
    for a, b in (((0, 17, 0), (0, 19.2, -1.6)), ((0, 19, -1.3), (0, 20, -4)), ((0, 19.9, -3.6), (0, 19.6, -7))):
        rod(p, a, b, 1.15, STEEL_D, segs=8)
    p.box((3.4, 1.3, 5.2), (0, 19.6, -8), STEEL, bevel=0.3)
    p.box((2.6, 0.6, 4.2), (0, 18.8, -8), WARM, bevel=0.12)
    finish(p)


# ---------------------------------------------------------------- the depot ------------------
def gantry():
    """A goods yard's gantry crane, its girder along x: 48 across, 27 high, a container on the hook."""
    p = Piece("A2_Gantry", exact=True, outline=OUT)
    H = 22
    for sx in (-1, 1):
        x = sx * 20
        p.box((2.6, 2.2, 18), (x, 2.2, 0), ORANGE, bevel=0.2)
        for sz in (-1, 1):
            p.cyl(2.8, 1.4, (x, 1.4, sz * 6.5), STEEL_D, axis="x", segs=12)
            p.cyl(2.8, 1.4, (x, 1.4, sz * 4.0), STEEL_D, axis="x", segs=12)
            beam(p, (x, 2.6, sz * 7.4), (x, H, sz * 2.6), 2.0, ORANGE, bevel=0.15)
            stripes(p, 3.0, 2.0, 2.4, place(x, 2.2, sz * 8.6), pitch=1.5)
        p.box((1.5, 1.5, 10), (x, 10, 0), ORANGE, bevel=0.12)
        beam(p, (x, 10.4, -4.6), (x, 18, 3.0), 0.9, STEEL_D, bevel=0.05)
    for z in (-2.8, 2.8):
        p.box((50, 3.0, 1.8), (0, H + 1.2, z), ORANGE, bevel=0.2)
        for i in range(12):
            p.box((0.7, 2.2, 0.4), (-22 + i * 4, H + 1.2, z + (1.0 if z > 0 else -1.0)), STEEL_D, bevel=0)
    for sx in (-1, 1):
        stripes(p, 7.6, 3.2, 1.0, place(sx * 25.2, H + 1.2, 0, yaw=90), pitch=2.4)
    lettering(p, "CLASH CARGO", 24, 1.9, 0.4, place(-2, H + 1.2, -3.95), INK)
    # trolley, cables, hook, the container under it
    p.box((7, 2.0, 8), (7, H + 3.8, 0), STEEL, bevel=0.2)
    p.cyl(2.4, 5, (7, H + 5.4, 0), STEEL_D, axis="x", segs=10)
    for dx in (-2, 2):
        for dz in (-1, 1):
            p.box((0.35, 9, 0.35), (7 + dx, H - 1.4, dz), INK, bevel=0)
    p.box((6, 1.2, 4), (7, H - 6.4, 0), HAZ, bevel=0.15)
    p.box((14, 6.6, 6.4), (7, H - 11, 0), "3A7AD8", bevel=0.12)
    for i in range(6):
        p.box((0.7, 5.8, 6.8), (1.5 + i * 2.2, H - 11, 0), "2A5CA8", bevel=0.04)
    for dx in (-5, 5):
        beam(p, (7 + dx * 0.45, H - 6.9, 0), (7 + dx, H - 7.7, 0), 0.4, INK, bevel=0)
    # the driver's cabin under one end
    p.box((5, 4.6, 5), (-14, H - 3, -0.2), TRIM, bevel=0.2)
    p.box((4.2, 2.2, 5.3), (-14, H - 2.4, -0.2), WINDOW, bevel=0.05)
    p.box((5.3, 2.2, 4.2), (-14, H - 2.4, -0.2), WINDOW, bevel=0.05)
    finish(p)


def pallets():
    p = Piece("A2_Pallets", exact=True, outline=0.1)
    rng = random.Random(2)
    for x, layers in ((-5, 4), (5, 3)):
        for z in (-3, 0, 3):
            p.box((8, 0.8, 0.9), (x, 0.4, z), WOOD_D, bevel=0.05)
        for k in range(layers):
            y = 1.2 + k * 1.5
            for i in range(4):
                p.box((8.2 + rng.uniform(-0.5, 0.5), 1.3, 1.7), (x + rng.uniform(-0.15, 0.15), y, -2.85 + i * 1.9), rng.choice((WOOD_L, "D0A068", "C08E54")), bevel=0.12)
        for dx in (-2.4, 2.4):
            p.box((0.4, 1.5 * layers + 0.5, 8.0), (x + dx, 0.75 * layers + 0.6, 0), IRON, bevel=0)
    finish(p)


def barrels():
    p = Piece("A2_Barrels", exact=True, outline=0.1)
    spots = [(-3.2, 0, 0), (0, 0, 0.3), (3.2, 0, -0.1), (-1.6, 4.3, 0.1), (1.6, 4.3, 0.2), (0, 8.6, 0.1)]
    for i, (x, y, z) in enumerate(spots):
        c = (WARN_R, "3A7AD8", HAZ)[i % 3]
        p.cyl(3.0, 4.2, (x, y + 2.1, z), c, segs=12, bevel=0.12)
        for dy in (0.9, 3.3):
            p.cyl(3.25, 0.4, (x, y + dy, z), INK, segs=12)
        p.cyl(2.4, 0.2, (x, y + 4.22, z), IRON_L, segs=12)
    finish(p)


def hut():
    """A farmhand's log hut, its door toward -Z."""
    p = Piece("A2_Hut", exact=True, outline=OUT)
    p.box((17, 1, 14), (0, 0.5, 0), STONE_D, bevel=0.2)
    for i in range(5):  # log walls
        y = 1.9 + i * 1.75
        c = WOOD if i % 2 else "9A6640"
        for z in (-5.6, 5.6):
            p.cyl(1.8, 16.4, (0, y, z), c, axis="x", segs=8)
        for x in (-7, 7):
            p.cyl(1.8, 13, (x, y, 0), c, axis="z", segs=8)
    p.box((13, 8.6, 10.4), (0, 5.2, 0), WOOD_D, bevel=0)
    for s in (-1, 1):
        extrude(p, [(-7.6, 9.6), (7.6, 9.6), (0, 15.2)], s * 5.9 - 0.4, s * 5.9 + 0.4, WOOD_L)
    ang = math.degrees(math.atan2(6.2, 8.6))
    for s in (-1, 1):
        for k in range(4):
            t = (k + 0.5) / 4
            p.box((3.2, 0.8, 16.4), (s * (9.2 - 8.9 * t), 9.1 + 6.6 * t + 0.12 * k, 0), ROOF_R if k % 2 else ROOF_RD, rot=(0, 0, -s * ang), bevel=0.12)
    p.box((2, 0.9, 17), (0, 16.2, 0), WOOD_D, bevel=0.15)
    p.box((3.6, 6.6, 0.8), (-2, 4.3, -6.5), "7A4A2C", bevel=0.12)
    p.box((4.6, 7.4, 0.5), (-2, 4.6, -6.35), TRIM, bevel=0.08)
    p.ball((0.6, 0.6, 0.6), (-0.8, 4.2, -7), GOLD, segs=8, rings=6)
    window(p, 4, 5.6, -6.4, 2.8, 2.8, -1, shutters=SHUTTER, box=1)
    window(p, 0, 5.6, 6.4, 3, 2.8, 1, shutters=SHUTTER)
    p.box((3, 9, 3), (4.6, 14, 2.6), STONE, bevel=0.2)
    p.box((3.7, 0.9, 3.7), (4.6, 18.6, 2.6), STONE_D, bevel=0.15)
    p.box((5.6, 0.6, 2.6), (-2, 0.9, -8), STONE, bevel=0.12)
    finish(p)


PIECES = [peaks, volcano, firs, wall_panel, cliffs, podium, shelter, pool_deck, signs, road_lamp, gantry, pallets, barrels, hut]


def main():
    sc = bpy.data.scenes.get("Arena2") or bpy.data.scenes.new("Arena2")
    bpy.context.window.scene = sc
    sc.view_settings.view_transform = "Standard"
    for f in PIECES:
        f()
    sc["solids"] = repr({k: [([list(r) for r in m], list(map(float, s))) for m, s in v] for k, v in SOLIDS.items()})
    sc["look_only"] = repr(sorted(LOOK_ONLY))
    x, row, z = 0, 0, 0
    for ob in sorted(bpy.data.collections[KIT].objects, key=lambda o: o.name):
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        ob.location = (x + ob.dimensions.x / 2, z, 0)
        x += ob.dimensions.x + 12
        row = max(row, ob.dimensions.y)
        if x > 420:
            x, z, row = 0, z - row - 30, 0
        print(f"{ob.name}: {tris} tris, {len(ob.data.materials)} colours, " + " x ".join(f"{d:.1f}" for d in (ob.dimensions.x, ob.dimensions.z, ob.dimensions.y)))


main()
