# Comic (cel-shaded) burning meteor for Roblox: builds, paints, checks, renders and exports.
#   blender -b --factory-startup -P assets/meteor/meteor.py [-- shape|draft [view ...]]
# Writes next to this file: Meteor.fbx (2 textures embedded), Tex_Meteor_Rock.png, Tex_Meteor_Magma.png, meteor.blend, preview_*.png.
# shape: flat colours by part, no painting (quick look at the form); draft: painted, renders only, no export.
# Metres, +Z up (the dark crust), the glowing front towards -Y, the origin at the volume's centre of mass.
# The rock is a radial field: a faceted convex egg (a few dozen planes), a fault with an overhanging crust, two terraces on top,
# craters and U-shaped cracks; sampled on a dense icosphere and decimated. Magma = the rock's own faces on the crack, crater and
# crevice floors (no offset) plus the front's lava sheet (pushed out, with a skirt down to the rock): rock + magma are watertight.
import math
import os
import sys
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "comic"))
from kit import *  # noqa: E402,F403
from k2pl_model import SIZE, SS  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))  # (the kit has its own)
DIMS = np.array([4.2, 6.0, 3.8])  # x width, y length, z height
half = lambda s, k: mix(hexc(s), slate(s), k)  # noqa: E731  (greys go navy under the game's sky: part of the way warm)
CRUST, CRUST2 = half("#2A2E3B", 0.25), half("#33302F", 0.2)  # upper crust, lower (warmer) rock
EDGE = hexc("#5B657A")
EMBER, RED, ORANGE, YELLOW, WHITE_HOT = hexc("#5E1A12"), hexc("#B8240E"), hexc("#FF6B00"), hexc("#FFF066"), hexc("#FFFCD8")
AMBER = hexc("#FFB21E")
DUST = [hexc("#8FD3FF"), hexc("#B9A4FF"), hexc("#E4F1FF")]
(T_TOP, T_LOW, T_CRATER, T_CRACK, T_LAVA, T_SKIRT, T_CRACK_F, T_CRATER_F, T_CREV_F, T_FAULT) = range(10)
THR = 0.70  # lava where the heat field is over this

# ---------------------------------------------------------------- the field
rng = np.random.default_rng(11)


def unit(a):
    a = np.asarray(a, float)
    return a / np.linalg.norm(a, axis=-1, keepdims=True)


def fib(n):
    i = np.arange(n) + 0.5
    phi, th = np.arccos(1 - 2 * i / n), np.pi * (1 + 5 ** 0.5) * i
    return np.c_[np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)]


NP = 24
PLANES = unit(fib(NP) + rng.normal(0, 0.13, (NP, 3)))
AX = np.array([2.1, 3.0, 1.9])
_ax = AX * np.c_[1 - 0.17 * np.maximum(PLANES[:, 1], 0), np.ones(NP), 1 - 0.12 * np.maximum(PLANES[:, 1], 0)]  # tapers to the back
OFFS = np.sqrt(((_ax * PLANES) ** 2).sum(1)) * rng.uniform(0.86, 1.0, NP)
OFFS[PLANES[:, 1] < -0.75] *= 0.97  # a blunt front
OFFS[PLANES[:, 2] < -0.7] *= 1.03  # a massive belly


def resample(pts, step=0.06):
    """A polyline of rough positions as unit directions, no two more than `step` apart (chords stay on the sphere)."""
    d = unit(pts)
    out = [d[0]]
    for a, b in zip(d, d[1:]):
        n = max(1, int(math.acos(np.clip(a @ b, -1, 1)) / step) + 1)
        out += [unit(a + (b - a) * t) for t in np.linspace(0, 1, n + 1)[1:]]
    return np.array(out)


CRACKS = [resample(c) for c in (
    [(-0.9, -2.3, -0.7), (-1.6, -1.0, -1.0), (-1.9, 0.4, -0.6), (-1.5, 1.7, -0.25), (-1.0, 2.5, 0.0)],
    [(1.2, -2.2, -0.4), (1.9, -0.8, -0.3), (1.9, 0.6, 0.0), (1.4, 1.7, 0.3)],
    [(1.9, -0.8, -0.3), (1.5, -0.1, -1.1), (1.0, 0.6, -1.6)],
    [(0.1, -1.9, -1.4), (-0.3, -0.4, -1.85), (0.3, 1.2, -1.7), (0.1, 2.4, -1.1)],
)]
CRACK_W = np.array([0.050, 0.046, 0.036, 0.044])  # half width as a chord (x radius ~ metres)
CRACK_D = np.array([0.24, 0.22, 0.16, 0.20])
CRATERS = [(unit((1.1, -2.0, 0.40)), 0.30, 0.55, 0.12),  # (centre, angular radius, depth, rim): the big one over the front
           (unit((-0.9, 0.3, 1.6)), 0.17, 0.13, 0.05), (unit((-1.9, -1.1, 0.35)), 0.14, 0.11, 0.04), (unit((0.8, 1.4, 1.3)), 0.15, 0.11, 0.04)]


def smooth(v, a, b):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def seg_dist(D, poly):
    """Chord distance from the directions D to a resampled polyline."""
    best = np.full(len(D), 9.0)
    for a, b in zip(poly, poly[1:]):
        d = b - a
        t = np.clip((D - a) @ d / (d @ d), 0, 1)
        best = np.minimum(best, np.linalg.norm(D - a - t[:, None] * d, axis=1))
    return best


def field(D):
    """Everything about the directions D (unit, n x 3): radii for the rock and the outline, and what each place is."""
    with np.errstate(divide="ignore"):
        dots = D @ PLANES.T
        each = np.where(dots > 1e-6, OFFS / np.maximum(dots, 1e-6), 99)
    facet, R = each.argmin(1), each.min(1)
    P = D * R[:, None]
    x, y, z = P.T
    # the fault: the crust overhangs, under it a crevice
    wob = noise3(D * 2.3, 5) * 0.16
    s = z - (-0.15 + 0.24 * y + 0.05 * x + wob)
    upper = s > 0
    e = np.clip(1 + s / 0.50, 0, 1) * ~upper  # 1 at the fault, 0 half a metre lower
    scale = (1 - 0.07 * (1 - smooth(s, -0.16, 0.0))) * (1 - 0.07 * e ** 2)
    # two terraces on the top
    t1 = smooth(z - 0.10 * y - 0.16 * x + noise3(D * 1.6, 6) * 0.10, 0.88, 0.98)
    t2 = smooth(z + 0.08 * y + 0.12 * x + noise3(D * 2.0, 7) * 0.08, 1.30, 1.40)
    scale *= (1 - 0.075 * t1) * (1 - 0.07 * t2)
    R = R * scale
    out = R.copy()
    # craters
    u0 = None
    for k, (c, a, dep, rim) in enumerate(CRATERS):
        u = np.arccos(np.clip(D @ c, -1, 1)) / a
        u0 = u if k == 0 else u0
        bowl = dep * np.clip((1 - u ** 2) * 1.5, 0, 1)
        lip = rim * np.clip(1 - abs(u - 1.08) / 0.30, 0, 1)
        R += lip - bowl
        out += lip
    # cracks (U profile, jagged sides)
    jag = noise3(D * 9, 8) * 0.008
    dc, crack, cw = np.full(len(D), 9.0), np.zeros(len(D)), np.full(len(D), 0.05)
    for poly, w, dep in zip(CRACKS, CRACK_W, CRACK_D):
        d = seg_dist(D, poly) + jag
        k = np.clip((w - d) / (w * 0.4), 0, 1)
        R -= dep * k * (1 - 0.6 * (u0 < 1.2))
        closer = d / w < dc / cw
        dc, cw = np.where(closer, d, dc), np.where(closer, w, cw)
        crack = np.maximum(crack, k)
    # heat: the front and the belly, along the cracks towards the front, not in the big crater's walls
    P = D * R[:, None]
    hf = -P[:, 1] / 3.0 - P[:, 2] / 1.9 * 0.5 + noise3(D * 2.8, 9) * 0.14
    hf += 0.30 * np.clip(1.6 - dc / cw, 0, 1) * np.clip(-P[:, 1] / 2.0 + 0.3, 0, 1)
    hf -= 0.6 * np.clip(1.35 - u0, 0, 1)
    bulge = np.where(hf > THR, 0.035 + 0.07 * np.clip((hf - THR) / 0.35, 0, 1), 0.0)
    out += bulge
    R += noise3(D * 4.0, 10) * 0.012
    return SimpleNamespace(R=R, out=out, s=s, upper=upper, e=e, u0=u0, dc=dc, cw=cw, crack=crack, hf=hf, t1=t1, t2=t2, facet=facet)


# ---------------------------------------------------------------- meshes
def shaped(work, sub, target, kind):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    D = unit([v.co[:] for v in bm.verts])
    R = getattr(field(D), kind)
    for v, p in zip(bm.verts, D * R[:, None]):
        v.co = p
    me = bpy.data.meshes.new("dense")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("dense", me)
    work.objects.link(ob)
    m = ob.modifiers.new("D", "DECIMATE")
    m.ratio, m.use_collapse_triangulate = target / len(me.polygons), True
    select([ob])
    bpy.ops.object.modifier_apply(modifier="D")
    co = np.array([v.co[:] for v in me.vertices])
    fs = np.array([p.vertices[:] for p in me.polygons])
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return co, fs


def split(co, fs):
    """Rock faces and magma faces (floors as they are, the lava sheet pushed out, a skirt round it)."""
    F = field(unit(co))
    lo = lambda a: a[fs].min(1)  # noqa: E731
    hi = lambda a: a[fs].max(1)  # noqa: E731
    crack_f = (hi(F.dc / F.cw) < 0.72) & (lo(F.crack) > 0.5)
    crater_f = hi(F.u0) < 0.62
    crev_f = (lo(F.e) > 0.72) & ~hi(F.upper.astype(float)).astype(bool)
    lava = lo(F.hf) > THR
    floor = (crack_f | crater_f | crev_f) & ~lava
    a, b, c = (co[fs[:, i]] for i in range(3))
    fn = np.cross(b - a, c - a)
    vn = np.zeros_like(co)
    for i in range(3):
        np.add.at(vn, fs[:, i], fn)
    vn = unit(vn)
    bulge = 0.035 + 0.07 * np.clip((F.hf - THR) / 0.35, 0, 1)
    pushed = co + vn * bulge[:, None]
    up = F.upper[fs].mean(1) > 0.5
    fault = (hi(F.e) > 0.3) | (lo(np.abs(F.s)) < 0.12)
    rock_tag = np.where(hi(F.crack) > 0.05, T_CRACK, np.where(fault, T_FAULT, np.where(F.u0[fs].min(1) < 1.0, T_CRATER, np.where(up, T_TOP, T_LOW))))
    floor_tag = np.where(crater_f, T_CRATER_F, np.where(crack_f, T_CRACK_F, T_CREV_F))
    rock, magma = [], []
    for i, f in enumerate(fs):
        if lava[i]:
            magma.append(([("p", j) for j in f], T_LAVA))
        elif floor[i]:
            magma.append(([("o", j) for j in f], floor_tag[i]))
        else:
            rock.append(([("o", j) for j in f], rock_tag[i], int(up[i])))
    # the skirt: every edge of a lava face whose other face is not lava
    lava_e = {}
    for i in np.flatnonzero(lava):
        f = fs[i]
        for k in range(3):
            lava_e[(f[k], f[(k + 1) % 3])] = True
    for (p, q) in list(lava_e):
        if (q, p) not in lava_e:
            magma.append(([("o", p), ("o", q), ("p", q), ("p", p)], T_SKIRT))
    print("faces: rock", len(rock), "magma", len(magma), "(lava", int(lava.sum()), "floors", int(floor.sum()), ")")
    return co, pushed, rock, magma


def to_bm(co, pushed, faces, M):
    """faces: (keys, tag[, mat]); M: maps a point to its final place."""
    bm = bmesh.new()
    L = bm.faces.layers.int
    lm, lt, lc = L.new("Mat"), L.new("Tag"), L.new("Chamfer")
    vs = {}
    for keys, tag, *mat in faces:
        for kk in keys:
            if kk not in vs:
                vs[kk] = bm.verts.new(M((co if kk[0] == "o" else pushed)[kk[1]]))
        f = bm.faces.new([vs[kk] for kk in keys])
        f[lm], f[lt], f[lc] = (mat[0] if mat else 0), int(tag), 0
    bm.normal_update()
    return bm


def centroid(bms):
    vol, mom = 0.0, np.zeros(3)
    for bm in bms:
        for f in bm.faces:
            p = [np.array(v.co) for v in f.verts]
            for k in range(1, len(p) - 1):
                v = p[0] @ np.cross(p[k], p[k + 1]) / 6
                vol += v
                mom += v * (p[0] + p[k] + p[k + 1]) / 4
    return mom / vol, vol


def work_object(bm, name, work):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    work.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(38))
    me.uv_layers.new(name="UVMap")
    return ob


def build(coll, work):
    co, fs = shaped(work, 6, 2750, "R")
    co, pushed, rock, magma = split(co, fs)
    lo = np.minimum(co.min(0), pushed[np.unique([k[1] for f, *_ in magma for k in f if k[0] == "p"] or [0])].min(0))
    hi = np.maximum(co.max(0), pushed[np.unique([k[1] for f, *_ in magma for k in f if k[0] == "p"] or [0])].max(0))
    S = DIMS / (hi - lo)
    rb = to_bm(co, pushed, rock, lambda p: V(p * S))
    mb = to_bm(co, pushed, magma, lambda p: V(p * S))
    C, vol = centroid([rb, mb])
    print("scale", S.round(3), "volume", round(vol, 2), "centre of mass", C.round(3))
    for bm in (rb, mb):
        for v in bm.verts:
            v.co -= V(C)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    oc, ofs = shaped(work, 5, 1950, "out")
    shell = SimpleNamespace(solids=[], shells=[([V(p * S - C) for p in oc], [list(f) for f in ofs])])
    ol = outline("Meteor_Outline", [shell], V(), 0.05, material("Mat_Meteor_Outline", col=hexc("#0D0E14")), coll, floor=-99)
    return work_object(rb, "Rock", work), work_object(mb, "Magma", work), ol, (S, C)


# ---------------------------------------------------------------- paint
def at(c, T):
    """The field at the canvas texels (back in the field's own frame)."""
    S, C = T
    return field(unit((c.P + C) / S))


def paint_rock(c, T):
    F = at(c, T)
    x, y, z = c.P.T
    tag = c.tag
    n = len(c.P)
    # facets: every face a touch lighter or darker (cut stone)
    k = (np.sin(F.facet * 12.9898 + 0.3) * 43758.5453) % 1
    c.rgb *= (0.93 + 0.12 * k)[:, None]
    # heat next to the magma: hard graphic bands, darkest outside
    lava = np.clip((F.hf - (THR - 0.15)) / 0.15, 0, 1) * 0.72  # next to the lava sheet: red at most
    crk = np.clip((1.55 - F.dc / F.cw) / 0.55, 0, 1)
    crt = np.clip((1.30 - F.u0) / 0.40, 0, 1)
    crv = np.clip((F.e - 0.45) / 0.50, 0, 1)
    heat = np.maximum.reduce([lava, crk, crt, crv]) + noise3(c.P * 3.0, 21) * 0.08
    for lo_, col, a in ((0.12, EMBER, 0.7), (0.45, RED, 1.0), (0.80, ORANGE, 1.0)):
        c.put(heat > lo_, col, a)
    c.base = c.rgb.copy()
    # lava veins: thin, branching, on the lower and front rock
    where = np.clip((F.hf - 0.15) / 0.35, 0, 1) * (~F.upper | (F.hf > 0.45))
    v = abs(noise3(c.P * 1.25, 31)) + abs(noise3(c.P * 3.1, 32)) * 0.35
    on = (noise3(c.P * 0.8, 33) > -0.15) & (where > 0.05) & (tag != T_CRACK) & (heat < 0.35)
    w = 0.020 + 0.022 * where
    c.put(on & (v < w * 1.7), INK)
    c.put(on & (v < w), ORANGE)
    c.put(on & (v < w * 0.45), YELLOW)
    # cosmic dust on the upper crust
    top = np.flatnonzero((tag == T_TOP) & (c.N[:, 2] > 0.2) & (heat < 0.1))
    r2 = np.random.default_rng(4)
    for p in c.P[r2.choice(top, 90, replace=False)]:
        d = np.linalg.norm(c.P[top] - p, axis=1)
        big = r2.random() < 0.15
        rad = r2.uniform(0.028, 0.04) if big else r2.uniform(0.014, 0.022)
        col = DUST[r2.integers(3)]
        if big:
            c.rgb[top[d < rad * 2.2]] = mix(c.rgb[top[d < rad * 2.2]], col, 0.18)
        c.rgb[top[d < rad]] = mix(c.rgb[top[d < rad]], col, 1.0 if big else 0.75)
    # ink: the crater rims, the cracks' lips, the fault's edge
    for cc, a, *_ in CRATERS:
        u = np.arccos(np.clip(unit((c.P + T[1]) / T[0]) @ cc, -1, 1)) / a
        c.put((abs(u - 1.0) < 0.05), INK)
        c.put((u > 1.05) & (u < 1.2) & (c.N[:, 2] > -0.3) & (noise3(c.P * 2.2, 34) > -0.3), EDGE, 0.7)
    c.put(abs(F.dc / F.cw - 1.0) < 0.12, INK)
    c.put(F.upper & (F.s < 0.035) & (tag != T_CRACK), INK)
    c.put((tag == T_CRACK) & (F.dc / F.cw < 1.0), RED * 0.7)
    return n


def paint_magma(c, T):
    F = at(c, T)
    tag = c.tag
    hot = F.hf - THR
    c.rgb[:] = ORANGE
    lava = tag == T_LAVA
    for lo_, col in ((0.08, AMBER), (0.20, YELLOW), (0.34, WHITE_HOT)):
        c.put(lava & (hot + noise3(c.P * 1.8, 41) * 0.05 > lo_), col)
    flow = abs(noise3(c.P * np.array([1.6, 0.6, 1.6]), 42)) < 0.018  # comic flow lines, stretched along the flight
    c.put(lava & flow & (hot > 0.08), ORANGE, 0.85)
    c.put(lava & (hot < 0.03), RED, 0.5)
    c.put(tag == T_SKIRT, RED, 0.35)
    fl = np.isin(tag, (T_CRACK_F, T_CREV_F))
    c.put(fl & (F.dc / F.cw < 0.30), AMBER)
    c.put(fl & (F.dc / F.cw < 0.14), YELLOW)
    cf = tag == T_CRATER_F
    c.put(cf & (F.u0 < 0.45), AMBER)
    c.put(cf & (F.u0 < 0.28), YELLOW)
    c.put(cf & (F.u0 < 0.12), WHITE_HOT)
    c.put(tag == T_CREV_F, RED, 0.25)


# ---------------------------------------------------------------- checks, previews
NAMES = ["Meteor_Rock", "Meteor_Magma_Neon", "Meteor_Outline"]
VIEWS = (("34", (9.5, -12.0, 4.0), (0, 0, 0), 50), ("ref", (-11.0, -8.5, -5.5), (0, 0, 0.1), 50), ("front", (0.01, -17, 0.5), (0, 0, 0), 55),
         ("side", (17, 0, 0.5), (0, 0, 0), 55), ("back", (-8.5, 12, 6), (0, 0, 0), 50), ("top", (0.01, 0, 17), (0, 0, 0), 50),
         ("bottom", (0.01, 0, -17), (0, 0, 0), 50), ("crater", (6.0, -6.5, 3.5), (0.9, -1.8, 0.6), 45))


def checks(ob):
    lo, hi = check(ob, ["Meteor_Outline"], (1500, 3500), 5500)
    assert np.allclose(np.array(hi - lo), DIMS, atol=0.01), "size"
    bms = []
    for n in NAMES[:2]:
        bm = bmesh.new()
        bm.from_mesh(ob[n].data)
        bms.append(bm)
    C, _ = centroid(bms)
    print("centre of mass", C.round(4))
    assert np.linalg.norm(C) < 0.01, "origin at the centre of mass"
    edges = {}
    for bm in bms:  # rock + magma: closed, every edge twice
        for e in bm.edges:
            k = tuple(sorted((tuple(round(c, 4) for c in e.verts[0].co), tuple(round(c, 4) for c in e.verts[1].co))))
            edges[k] = edges.get(k, 0) + len(e.link_faces)
        bm.free()
    assert all(v == 2 for v in edges.values()), ("open edges", sum(v != 2 for v in edges.values()))
    mg = np.array([o.co[:] for o in ob["Meteor_Magma_Neon"].data.vertices])
    assert mg[:, 1].mean() < -0.5, "the glow is at the front (-Y)"


def magma_material(img):
    m = material("Mat_Meteor_Magma_Neon", img=img)
    nt = m.node_tree
    tex, b = (next(n for n in nt.nodes if n.type == t) for t in ("TEX_IMAGE", "BSDF_PRINCIPLED"))
    nt.links.new(tex.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.6
    return m


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    coll, work = scene("Meteor_Comic_Roblox")
    rock, magma, ol, T = build(coll, work)
    if "shape" in args:
        cols = [hexc(h) for h in ("#3A4050", "#4A4038", "#606878", "#7A5A50", "#FFD040", "#FF8000", "#FF5000", "#FFF066", "#FF3000", "#5A6070")]
        for o, name in ((rock, "Meteor_Rock"), (magma, "Meteor_Magma_Neon")):
            tags = np.empty(len(o.data.polygons), np.int32)
            o.data.attributes["Tag"].data.foreach_get("value", tags)
            for t in sorted(set(tags)):
                o.data.materials.append(material(f"t{t}", col=cols[t], emit=1.0 if o is magma else 0.0))
            for p, t in zip(o.data.polygons, tags):
                p.material_index = sorted(set(tags)).index(t)
            o.name = name
        preview(HERE, VIEWS, [a for a in args if a != "shape"])
        print({o.name: tris(o) for o in (rock, magma, ol)})
        return
    unwrap([rock])
    unwrap([magma])
    ao = bake_ao([rock], [magma], "AO", (0.10, 0.70))
    c = Paint([rock], ao, [CRUST, CRUST2], plain=())
    c.flat(T_TOP, T_LOW, T_CRATER, T_CRACK, T_FAULT)
    c.coat(up=1.22, down=0.72, top=0.5, low=-0.35)
    paint_rock(c, T)
    c.edges(ink=0.030, pale=0.030, rough=1.4, glint=1.7, chamfer=0.0, skip=(T_CRACK, T_FAULT))
    c.shade(far=0.50, dark=0.72, pitch=0.16, deep=0.22, near=0.30)
    rimg = save_image(os.path.join(HERE, "Tex_Meteor_Rock.png"), c.image())
    m = Paint([magma], np.ones(((SIZE * SS) ** 2, 2)), [ORANGE], plain=tuple(range(9)))
    m.coat()
    paint_magma(m, T)
    mimg = save_image(os.path.join(HERE, "Tex_Meteor_Magma.png"), m.image())

    def final(o, name, mat):
        bm = bmesh.new()
        bm.from_mesh(clean(o.data.copy()))
        return finish(bm, name, coll, mat)
    ob = {"Meteor_Rock": final(rock, "Meteor_Rock", material("Mat_Meteor_Rock", img=rimg)),
          "Meteor_Magma_Neon": final(magma, "Meteor_Magma_Neon", magma_material(mimg)), "Meteor_Outline": ol}
    drop(work)
    for n, o in ob.items():
        o.name = n
    preview(HERE, VIEWS, [a for a in args if a != "draft"])
    if "draft" in args:
        print({n: tris(o) for n, o in ob.items()})
        return
    checks(ob)
    export(os.path.join(HERE, "Meteor.fbx"), list(ob.values()))
    check_fbx(os.path.join(HERE, "Meteor.fbx"), ob, 2)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "meteor.blend"), compress=True)
    print("DONE")


if __name__ == "__main__":
    main()
