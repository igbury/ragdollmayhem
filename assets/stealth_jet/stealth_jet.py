# Comic (cel-shaded) canard-delta stealth fighter for Roblox, in flight (no gear), no pilot, no real marks: builds
# (stealth_jet_model.py), paints (stealth_jet_paint.py), checks, renders and exports.
#   blender -b --factory-startup -P assets/stealth_jet/stealth_jet.py [-- draft|plain|check [view ...]]
# Writes next to this file: StealthJet.fbx (textures embedded), Tex_Jet_Airframe.png (1024), Tex_Jet_Details.png (512, alpha:
# the glass), pivots.json (studs), stealth_jet.blend, preview_*.png.
# draft: renders only; plain: renders without painting (shape only); check: plain, and the checks instead of renders.
# The brief's checklist is asserted on the scene and again on the re-imported FBX.
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from stealth_jet_paint import *  # noqa: E402,F403  (brings stealth_jet_model and the kit along)
from k2pl import bounds, check_zfight, joined, turn, world  # noqa: E402
from red_coupe import clean  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

BODY_N, CAN_L, CAN_R, RUD_L, RUD_R, INSIDE, HUD, GLASS_N, FRAME_N, NOZ, NEON, DET, RED, GREEN, WHITE_N, OUT, OUT_CL, OUT_CR, OUT_RL, OUT_RR = NAMES = [
    "Jet_" + n for n in ("Fuselage_Wings", "Canard_L", "Canard_R", "Rudder_L", "Rudder_R", "Cockpit_Interior", "Cockpit_HUD", "Canopy_Glass", "Canopy_Frame",
                         "Engines_Nozzles", "Afterburner_Neon", "Details_Lights", "Details_Lights_Red", "Details_Lights_Green", "Details_Lights_White",
                         "Outline", "Outline_Canard_L", "Outline_Canard_R", "Outline_Rudder_L", "Outline_Rudder_R")]
OUTLINES = NAMES[NAMES.index(OUT):]
flip = lambda p: V((-p.x, p.y, p.z))  # noqa: E731
# what moves: origin, axis (Blender's axes), what a positive turn does
JOINTS = {}
for o in (CAN_L, OUT_CL):
    JOINTS[o] = (CAN, X, "pitch: + = leading edge down")
for o in (CAN_R, OUT_CR):
    JOINTS[o] = (flip(CAN), X, "pitch: + = leading edge down")
for o in (RUD_L, OUT_RL):
    JOINTS[o] = (RUD, AXIS, "yaw about the canted axis")
for o in (RUD_R, OUT_RR):
    JOINTS[o] = (flip(RUD), flip(AXIS), "yaw about the canted axis")
for o in (GLASS_N, FRAME_N):
    JOINTS[o] = (HINGE, X, "canopy: - = opens (nose up)")
LIGHTS = {"Red": "#FF3B2E", "Green": "#2EE66B", "White": "#FFF6DE"}
GLOW = "#7FD4FF"
MIRROR = Matrix.Scale(-1, 4, X)


def pivot(n):
    return JOINTS[n][0] if n in JOINTS else V()


# ---------------------------------------------------------------- putting it together
def shade(ob):
    """Smooth up to 38 degrees, facets marked sharp by hand (from 18), weighted normals."""
    me = ob.data
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(38))
    if "Tag" in me.attributes:
        bm = bmesh.new()
        bm.from_mesh(me)
        lt = bm.faces.layers.int["Tag"]
        for e in bm.edges:
            if len(e.link_faces) == 2 and all(f[lt] in HARD for f in e.link_faces) and e.calc_face_angle(0) > math.radians(18):
                e.smooth = False
        bm.to_mesh(me)
        bm.free()
    select([ob])
    ob.modifiers.new("WN", "WEIGHTED_NORMAL").keep_sharp = True
    bpy.ops.object.modifier_apply(modifier="WN")
    return ob


def make(bm, name, coll, mat=None, at=V(), strip=True):
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.transform(Matrix.Translation(-at))
    ob = bpy.data.objects.new(name, me)
    ob.location = at
    coll.objects.link(ob)
    shade(ob)
    if mat:
        me.materials.append(mat)
    if strip:
        for a in ("Mat", "Tag", "Chamfer", "Solid", "Shared"):
            if a in me.attributes:
                me.attributes.remove(me.attributes[a])
    return ob


def copy_into(bm, me, M=Matrix(), keep=None):
    """Adds a mesh, moved by M (turned over if M mirrors it), only the faces that `keep` wants."""
    me = clean(me.copy())
    if keep:
        b = bmesh.new()
        b.from_mesh(me)
        ls = b.faces.layers.int.get("Shared")
        bmesh.ops.delete(b, geom=[f for f in b.faces if not keep(f[ls])], context="FACES")
        b.to_mesh(me)
        b.free()
    me.transform(M)
    if M.determinant() < 0:
        me.flip_normals()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    return bm


def weld(bm, dist=1e-4):
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=dist)
    return bm


def shared(k, o):
    """Faces whose texels both sides use: what looks down, and the fins' inner sides."""
    at = o.data.attributes.new("Shared", "INT", "FACE").data
    mat = o.data.attributes["Mat"].data
    for p in o.data.polygons:
        at[p.index].value = int(mat[p.index].value in (LIGHT, DARK) or (k == "Rudder" and p.normal.dot(ACROSS) < 0) or (k == "Body" and p.normal.z < -0.04))


def air_temp(k, half, work):
    """What gets unwrapped: the left half and the right half's faces that have texels of their own."""
    shared(k, half)
    bm = copy_into(bmesh.new(), half.data)
    copy_into(bm, half.data, MIRROR, lambda s: not s)
    return make(weld(bm), "T_" + k, work, strip=False)


def air_full(k, t, work):
    bm = copy_into(bmesh.new(), t.data)
    copy_into(bm, t.data, MIRROR, lambda s: s)
    return make(weld(bm), k, work, strip=False)


def ink(P, coll, mat):
    """The outlines: the solids pushed out and flipped; nothing over the cockpit or in the inlet's mouth."""
    o = outline(OUT, [P["Body"]], V(), 0.035, mat, coll, floor=-99)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.normal_update()
    gone = []
    for f in bm.faces:
        c = f.calc_center_median()
        if CANOPY[0] < c.y < CANOPY[-1] and f.normal.z < -0.1 and abs(c.x) < sill(c.y)[0] + .02 and c.z > .40:
            gone.append(f)
        elif all(-4.85 < v.co.y < -3.0 for v in f.verts) and f.normal.y > .35 and abs(c.x) < 1.5:
            gone.append(f)
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=(0, 0, 0), plane_no=(-1, 0, 0), clear_outer=True)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    me = bpy.data.meshes.new("half")
    bm.to_mesh(me)
    copy_into(bm, me, MIRROR)
    bpy.data.meshes.remove(me)
    weld(bm)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-7], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(o.data)
    bm.free()
    out = {OUT: o}
    for k, l, r in (("Canard", OUT_CL, OUT_CR), ("Rudder", OUT_RL, OUT_RR)):
        out[l] = outline(l, [P[k]], pivot(l), 0.032, mat, coll, floor=-99)
        bm = copy_into(bmesh.new(), out[l].data, MIRROR)
        me = bpy.data.meshes.new(r)
        bm.to_mesh(me)
        bm.free()
        if not me.materials:
            me.materials.append(mat)
        out[r] = bpy.data.objects.new(r, me)
        out[r].location = pivot(r)
        coll.objects.link(out[r])
    return out


def side(bm, s):
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().x * s < 0], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    return bm


def assemble(coll, work, plain):
    P, L = build()
    half = {k: to_object(p, work, []) for k, p in P.items()}
    lamp = {k: to_object(p, work, []) for k, p in L.items()}
    T = {k: air_temp(k, half[k], work) for k in ("Body", "Canard", "Rudder")}
    if plain:
        air = {k: air_full(k, t, work) for k, t in T.items()}
        m = {"air": material("Plain", col=MID), "kit": material("PlainKit", col=KIT_COLORS[METAL]), "glass": material("PlainGlass", col=KIT_COLORS[GLASS])}
        tint = [material(f"Air{i}", col=c) for i, c in enumerate((MID, PALE, ANTH, PALE))]
    else:
        m, air = paint_all(HERE, half, T, air_full, work)
    ob = {}
    ob[BODY_N] = make(copy_into(bmesh.new(), air["Body"].data), BODY_N, coll, m["air"], strip=not plain)
    for k, l, r in (("Canard", CAN_L, CAN_R), ("Rudder", RUD_L, RUD_R)):
        for n, s in ((l, 1), (r, -1)):
            ob[n] = make(side(copy_into(bmesh.new(), air[k].data), s), n, coll, m["air"], pivot(n), strip=not plain)
    if plain:  # (colours by material, to see the pieces)
        for n in (BODY_N, CAN_L, CAN_R, RUD_L, RUD_R):
            o = ob[n]
            o.data.materials.clear()
            for t in tint:
                o.data.materials.append(t)
            for p in o.data.polygons:
                p.material_index = o.data.attributes["Mat"].data[p.index].value
    ob[INSIDE] = make(copy_into(bmesh.new(), half["Cockpit"].data), INSIDE, coll, m["kit"])
    ob[HUD] = make(copy_into(bmesh.new(), half["HUD"].data), HUD, coll, m["glass"])
    for n, k, mm in ((GLASS_N, "Glass", "glass"), (FRAME_N, "Frame", "kit"), (DET, "Details", "kit")):
        bm = copy_into(copy_into(bmesh.new(), half[k].data), half[k].data, MIRROR)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if sum(abs(v.co.x) < 1e-4 for v in f.verts) > 2])
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(abs(v.co.x) < 1e-4 for v in f.verts)], context="FACES")
        bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if abs(v.co.x) < 1e-4], dist=1e-4)
        bm.transform(Matrix.Translation(half[k].location))
        ob[n] = make(bm, n, coll, m[mm], half[k].location.copy())
    bm = bmesh.new()
    for p in (ENG, flip(ENG)):
        for k in range(N):
            copy_into(bm, half["Petal"].data, Matrix.Translation(p) @ Matrix.Rotation(2 * ST * k, 4, "Y"))
    ob[NOZ] = make(weld(bm), NOZ, coll, m["kit"])
    neon = {k: kit.neon("Mat_Jet_Neon_" + k, c) for k, c in LIGHTS.items()}
    bm = bmesh.new()
    for p in (ENG, flip(ENG)):
        copy_into(bm, half["Neon"].data, Matrix.Translation(p))
    ob[NEON] = make(weld(bm), NEON, coll, kit.neon("Mat_Jet_Afterburner_Neon", GLOW))
    for n, k in ((RED, "Red"), (GREEN, "Green"), (WHITE_N, "White")):
        ob[n] = make(copy_into(bmesh.new(), lamp[k].data), n, coll, neon[k])
    ob.update(ink(P, coll, material("Mat_Comic_Outline", col=OUTLINE)))
    kit.drop(work)
    return {n: ob[n] for n in NAMES}


# ---------------------------------------------------------------- checks
def facts(ob, where):
    """The brief's checklist, read off the meshes: run on the scene (metres) and on the re-imported FBX (studs, made metres)."""
    k = 1 if where == "scene" else STUD
    count = {n: tris(o) for n, o in ob.items()}
    co = {n: np.array([p[:] for p in world(o)]) * k for n, o in ob.items()}
    at = {n: np.array(o.matrix_world.translation) * k for n, o in ob.items()}
    print("----", where)
    turned = V((0 if where == "scene" else math.pi / 2, 0, 0))  # (Blender stands a Y-up file up with the object; the file has none)
    assert list(ob) == NAMES, list(ob)
    for n in NAMES:
        print(f"{n:24} {count[n]:5} tris  origin {tuple(float(round(c, 4)) for c in at[n])}")
        assert count[n] < 8000, n
        assert np.abs(at[n] - np.array(pivot(n))).max() < 2e-3, (n, "origin", at[n])
        assert all(abs(s - 1) < 1e-5 for s in ob[n].matrix_world.to_scale()) and (V(ob[n].matrix_world.to_euler()) - turned).length < 1e-5, (n, "transform")
        assert len(ob[n].data.materials) == 1, (n, "materials")
    body = sum(t for n, t in count.items() if n not in OUTLINES)
    print("without outlines", body, "with", sum(count.values()))
    assert 8000 <= body <= 14000 and sum(count.values()) <= 18000, "budget"
    assert 400 <= count[INSIDE] <= 600, "cockpit"
    use = np.concatenate([co[n] for n in NAMES if n not in OUTLINES])
    lo, hi = use.min(0), use.max(0)
    size = hi - lo
    cans = np.concatenate([co[CAN_L], co[CAN_R]])
    print("length %.3f  span %.3f  canards %.3f  height %.3f  box y %.3f..%.3f z %.3f..%.3f" % (size[1], size[0], np.ptp(cans[:, 0]), size[2], lo[1], hi[1], lo[2], hi[2]))
    for have, want in ((size[1], 20.4), (size[0], 13.0), (np.ptp(cans[:, 0]), 5.6), (size[2], 4.4)):
        assert abs(have - want) < 0.01, ("size", have, want)
    tip = use[use[:, 1].argmin()]
    assert abs(tip[0]) < .02 and abs(lo[1] + 10.2) < .01 and abs(lo[1] + hi[1]) < .02, "nose to -Y, the origin amidships"
    for a, b in ((CAN_L, CAN_R), (RUD_L, RUD_R), (BODY_N, BODY_N), (NOZ, NOZ), (GLASS_N, GLASS_N), (FRAME_N, FRAME_N), (OUT, OUT)):  # left = right, mirrored
        A, B = co[a], co[b] * (-1, 1, 1)
        far = max(float(np.linalg.norm(B - p, axis=1).min()) for p in A)
        assert far < 2e-3, (a, b, "not mirrored", far)
    # angles, off the meshes: canards rise outwards, fins lean 25-30 degrees out, the ventral fins go down and out
    c = co[CAN_L]
    root, end = c[(c[:, 0] > 1.42) & (c[:, 0] < 1.62)].mean(0), c[c[:, 0] > CAN_SPAN / 2 - .06].mean(0)
    dihedral = math.degrees(math.atan2(end[2] - root[2], end[0] - root[0]))
    c = co[RUD_L]
    s = (c - np.array(RUD)) @ np.array(AXIS)
    root, end = c[(s > -.01) & (s < .20)].mean(0), c[s > s.max() - .12].mean(0)
    lean = math.degrees(math.atan2(end[0] - root[0], end[2] - root[2]))
    off = abs((root - np.array(RUD)) @ np.array(ACROSS))
    c = co[BODY_N]
    low = c[c[:, 2].argmin()]
    eots = co[DET][(abs(co[DET][:, 1] + 7.3) < .7) & (abs(co[DET][:, 0]) < .35)]
    le = math.degrees(math.atan2(WING_LE[1][1] - WING_LE[0][1], WING_LE[1][0] - WING_LE[0][0]))
    print("canard dihedral %.1f deg, fins lean %.1f deg (base %.3f m off the axis), ventral fins' tips at x %.2f y %.2f z %.2f, EOTS down to z %.2f, wing's leading edge %.1f deg"
          % (dihedral, lean, off, abs(low[0]), low[1], low[2], eots[:, 2].min(), le))
    assert dihedral > 8 and 25 <= lean <= 30 and off < .03 and abs(low[0]) > 2.2 and low[1] > 8 and eots[:, 2].min() < -.6 and 44 < le < 51
    q = co[NOZ][co[NOZ][:, 0] > 0] - np.array(ENG)
    r = np.hypot(q[:, 0], q[:, 2])
    ring = (co[NEON][co[NEON][:, 0] > 0] - np.array(ENG))[:, [0, 2]]
    print("nozzle: radius %.2f, length %.2f, %d petals; the rings' radius %.2f" % (r.max(), np.ptp(q[:, 1]), N, np.hypot(*ring.T).max()))
    assert 12 <= N <= 18 and co[NEON][:, 1].max() < co[NOZ][:, 1].max(), "nozzles"
    assert np.abs(at[GLASS_N] - at[FRAME_N]).max() < 1e-4 and abs(at[GLASS_N][1] - co[FRAME_N][:, 1].max()) < .05, "the canopy's one hinge, at its rear"


def clean_mesh(ob):
    for n, o in ob.items():
        assert not o.modifiers, n
        bm = bmesh.new()
        bm.from_mesh(o.data)
        assert all(len(f.verts) <= 4 for f in bm.faces), (n, "n-gon")
        assert all(f.calc_area() > 1e-8 for f in bm.faces), (n, "sliver")
        assert all(v.link_faces for v in bm.verts), (n, "loose vertex")
        seen, twice = set(), []
        for f in bm.faces:
            key = frozenset(v.index for v in f.verts)
            if key in seen:
                twice.append([tuple(round(c, 3) for c in v.co) for v in f.verts])
            seen.add(key)
        assert not twice, (n, "doubled faces", twice)
        k = len(bm.verts)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=5e-5)
        assert n in OUTLINES or len(bm.verts) == k, (n, "double vertices", k - len(bm.verts))
        bm.free()
        assert not o.data.uv_layers or all(-1e-4 <= c <= 1.0001 for l in o.data.uv_layers[0].data for c in l.uv), (n, "UV out of the square")


def outward(ob):
    """Rays from all round (26 sides, 5 cm apart): the first thing met shows its front, else it is flipped or a hole shows the inside."""
    count, bad = {}, {}
    use = [n for n in ob if n not in OUTLINES + [GLASS_N, HUD]]
    co, fs, own = [], [], []
    for n in use:
        c, f = joined([ob[n]])
        fs += [[i + len(co) for i in q] for q in f]
        co += list(c)
        own += [(n, j) for j in range(len(f))]
    bvh = BVHTree.FromPolygons(co, fs)
    for sx in (-1, 0, 1):
        for sy in (-1, 0, 1):
            for sz in (-1, 0, 1):
                if not (sx or sy or sz):
                    continue
                d = V((sx, sy, sz)).normalized()
                u = d.orthogonal().normalized()
                v = d.cross(u)
                A, B = ([p.dot(w) for p in co] for w in (u, v))
                for a in np.arange(min(A), max(A), 0.05):
                    for b in np.arange(min(B), max(B), 0.05):
                        hit, hn, j, t = bvh.ray_cast(u * a + v * b + d * 30, -d)
                        if hit is None:
                            continue
                        n = own[j][0]
                        count[n] = count.get(n, 0) + 1
                        if hn.dot(d) < -0.02:
                            bad.setdefault(n, []).append(tuple(round(c, 2) for c in hit))
    for n in use:
        k = bad.get(n, [])
        print(f"{n:24} seen {count.get(n, 0)} times, its back {len(k)} times", k[:4])
    assert all(len(k) <= 0.001 * count[n] for n, k in bad.items()), "a back shows"
    for n in OUTLINES:
        p = ob[n].matrix_world.translation
        vol = sum((ob[n].matrix_world @ f.center - p).dot(f.normal) * f.area for f in ob[n].data.polygons) / 3
        assert vol < 0, (n, "the outline is inverted")


def attached(ob):
    """Nothing floats: each loose piece of a mesh meets another piece, of its own object or of another one."""
    pieces = []
    for n, o in ob.items():
        if n in OUTLINES:
            continue
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.transform(o.matrix_world)
        todo = set(bm.faces)
        while todo:
            isl = [todo.pop()]
            for f in isl:
                new = {g for v in f.verts for g in v.link_faces} & todo
                todo -= new
                isl += new
            pieces.append((n, [[v.co.copy() for v in f.verts] for f in isl]))
        bm.free()

    def tree(polys):
        return BVHTree.FromPolygons([c for p in polys for c in p], [list(range(sum(len(q) for q in polys[:i]), sum(len(q) for q in polys[:i + 1]))) for i in range(len(polys))])
    trees, loose = [tree(p) for _, p in pieces], []
    for i, (n, p) in enumerate(pieces):
        near = any(j != i and trees[i].overlap(t) for j, t in enumerate(trees))
        near = near or any(t.find_nearest(c, 0.012)[0] for j, t in enumerate(trees) if j != i for q in p for c in q)
        if not near:
            loose.append((n, [round(c, 2) for c in sum((c for q in p for c in q), V()) / sum(len(q) for q in p)]))
    print("pieces", len(pieces), "floating", loose)
    assert not loose, "a piece floats"


def motion(ob):
    """Canards +-25, fins +-20, the canopy open to 50 degrees: nothing touches but their pins and the hinge."""
    def tree(n, M=Matrix(), skip=lambda c: False):
        o = ob[n]
        return BVHTree.FromPolygons([M @ (o.matrix_world @ v.co) for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons if not skip(p.center)])
    fixed = {n: tree(n) for n in (BODY_N, NOZ, DET)}
    inside = {n: tree(n) for n in (BODY_N, INSIDE, HUD)}

    def clear(n, angles, skip, against):
        p, axis, _ = JOINTS[n]
        for a in angles:
            t = tree(n, turn(p, a, axis), skip)
            for m, f in against.items():
                hit = f.overlap(t)
                assert not hit, (n, "hits", m, a, [tuple(round(x, 2) for x in ob[m].data.polygons[h[0]].center) for h in hit[:4]])
    pin = lambda c: c.yz.length < .13 and abs(c.x) < .26  # noqa: E731  (what stands in the body: the pins)
    for n in (CAN_L, CAN_R):
        clear(n, range(-25, 26, 5), pin, fixed)
    for n in (RUD_L, RUD_R):
        ax = JOINTS[n][1]
        clear(n, range(-20, 21, 5), lambda c: c.dot(ax) < .05 and (c - ax * c.dot(ax)).length < .14, fixed)  # noqa: B023
    for n in (GLASS_N, FRAME_N):
        clear(n, range(-50, 0, 2), lambda c: c.y > -.19, inside)  # (the hinge)
    print("motion: canards +-25, fins +-20, canopy 0..50 deg: no contact but the pins and the hinge")


# ---------------------------------------------------------------- previews
VIEWS = (("34", (13.0, -19.0, 9.0), (0.2, -0.2, 0.1), 46), ("side", (40, 0, 1.0), (0, 0, 0.3), 62), ("front", (0.01, -30, 1.2), (0, 0, 0.2), 70), ("back", (-9.5, 22.0, 5.5), (-.6, 2.6, 0.1), 38),
         ("top", (0.01, 0, 40), (0, 0, 0), 38), ("belly", (9.5, -17.0, -17.0), (0.2, -.4, 0), 38), ("bottom", (0.01, 0, -40), (0, 0, 0), 38), ("inlet", (2.3, -12.0, 0.1), (0.95, -3.8, -0.14), 100),
         ("nozzles", (2.6, 16.2, 1.7), (0.1, 9.0, 0.1), 50), ("nose", (4.6, -13.4, -1.1), (0, -7.4, 0.0), 40), ("wing", (12.0, -1.0, 6.0), (3.4, 4.6, 0.2), 40),
         ("bays", (1.8, -3.0, -8.0), (0.0, 0.2, -.8), 34), ("text_left", (13.0, 9.0, 3.0), (2.6, 8.9, 1.5), 90), ("text_right", (-13.0, 9.0, 3.0), (-2.6, 8.9, 1.5), 90))


def moved(ob, turns, views):
    """Renders with the parts turned about their origins, and puts them back."""
    for n, a in turns.items():
        ob[n].matrix_world = turn(JOINTS[n][0], a, JOINTS[n][1]) @ ob[n].matrix_world
    bpy.context.view_layer.update()
    kit.preview(HERE, views)
    for n in turns:
        ob[n].matrix_world = Matrix.Translation(JOINTS[n][0])
    bpy.context.view_layer.update()


def poses(ob, only):
    if not only or "cockpit" in only:
        moved(ob, {GLASS_N: -42, FRAME_N: -42}, (("cockpit", (3.3, -8.6, 3.9), (0, -5.35, .42), 40), ("cockpit_in", (.28, -4.42, 1.22), (-.04, -6.1, .28), 20)))
    if not only or "pose" in only:
        a, b = 22, 18
        moved(ob, {CAN_L: a, OUT_CL: a, CAN_R: -a, OUT_CR: -a, RUD_L: b, OUT_RL: b, RUD_R: b, OUT_RR: b, GLASS_N: -38, FRAME_N: -38},
              (("pose", (13.0, -19.0, 9.0), (0.2, -0.2, 0.3), 43), ("pose_back", (-8.5, 21.0, 5.5), (-.5, 2.6, 0.5), 36)))


# points of both photos (model, pixels): the cameras are fitted to them
def at_fin(s, y, sg):
    return sg * (RUD.x + AXIS.x * s), y, RUD.z + AXIS.z * s


PHOTOS = {"ref1": ((1179, 718), [((0, -10.2, -.15), (47, 350)), ((6.3, 6.02, .1), (908, 682)), ((6.5, 7.76, .1), (1007, 711)), ((1.95, 1.5, .25), (672, 518)), ((-1.95, 1.5, .25), (528, 288)),
                                 ((-6.3, 6.02, .1), (607, 132)), ((-6.5, 7.76, .1), (680, 130)), (at_fin(0, 7.25, -1), (758, 318)), (at_fin(2.02, 8.92, -1), (905, 195)),
                                 (at_fin(2.48, 10.2, -1), (955, 200)), (at_fin(2.02, 8.92, 1), (1080, 478)), (at_fin(2.48, 10.2, 1), (1110, 487)), ((-.67, 9.6, .03), (910, 405)), ((.67, 9.6, .03), (950, 462))]),
          "ref2": ((1179, 642), [((0, -10.2, -.15), (1065, 12)), ((-6.3, 6.02, .1), (390, 140)), ((-6.5, 7.76, .1), (325, 170)), ((-1.95, 1.5, .25), (580, 175)), ((6.3, 6.02, .1), (430, 515)),
                                 ((6.5, 7.76, .1), (370, 535)), ((1.95, 1.5, .25), (565, 345)), ((-.67, 9.6, .03), (142, 425)), ((.67, 9.6, .03), (148, 470)), (at_fin(2.48, 10.2, -1), (90, 235)),
                                 (at_fin(2.02, 8.92, -1), (145, 200)), ((0, -5.2, 1.2), (835, 45))])}


def refs(ob, only):
    """The jet as each photo shows it: a distant camera fitted to the points, the jet turned in front of it."""
    for name, ((w, h), pts) in PHOTOS.items():
        if only and name not in only:
            continue
        A = np.c_[np.array([p for p, _ in pts]), np.ones(len(pts))]
        px = np.array([(x, -y) for _, (x, y) in pts], float)
        M = np.linalg.lstsq(A, px, rcond=None)[0][:3].T
        U, _, Vt = np.linalg.svd(M, full_matrices=False)
        r, u = U @ Vt
        R = np.array((r, np.cross(u, r), u))
        G = Matrix.Identity(4)
        for i in range(3):
            G[i][:3] = R[i]
        old = {n: o.matrix_world.copy() for n, o in ob.items()}
        for n, o in ob.items():
            o.matrix_world = G @ old[n]
        bpy.context.view_layer.update()
        lo, hi = bounds(list(ob.values()))
        at, wide = (lo + hi) / 2, max(hi.x - lo.x, (hi.z - lo.z) * w / h) * 1.06
        kit.preview(HERE, ((name, (at.x, -200, at.z), (at.x, 0, at.z), 36 * 200 / wide),), clip=50, res=(w, h))
        for n, o in ob.items():
            o.matrix_world = old[n]
        bpy.context.view_layer.update()


# ---------------------------------------------------------------- export
def write_pivots(ob):
    """Roblox puts a MeshPart's own frame at its box centre: where every part goes and where its joint is, in studs, in the
    axes of an Open Cloud import (Blender x, y, z -> -x, z, y)."""
    def rb(p, k=STUD):
        return [round(c / k, 4 if k == 1 else 3) + 0.0 for c in (-p.x, p.z, p.y)]
    d = {}
    for n, o in ob.items():
        lo, hi = bounds([o])
        s = hi - lo
        d[n] = {"centre": rb((lo + hi) / 2), "size": [round(c / STUD, 3) for c in (s.x, s.z, s.y)], "pivot": rb(o.location), "pivot_from_centre": rb(o.location - (lo + hi) / 2), "tris": tris(o),
                "moves": JOINTS[n][2] if n in JOINTS else "fixed"}
        if n in JOINTS:
            d[n]["axis"] = rb(V(JOINTS[n][1]).normalized(), 1)  # positive turns: about this axis, right hand
    pts = {"pilot_seat": V((0, -5.20, -.06)), "weapon_bay": V((0, .45, -.86)), "eots": V((0, -7.3, -.85)), "nose": V((0, -10.2, -.15))}
    for s, k in ((1, "left"), (-1, "right")):
        pts |= {f"nozzle_{k}": V((s * ENG.x, ENG.y + 1.2, ENG.z)), f"side_bay_{k}": V((s * 1.45, -.6, -.16)), f"wing_tip_{k}": V((s * 6.5, 7.1, .09)), f"wing_hardpoint_{k}": V((s * 3.4, 5.2, -.05))}
    d["points"] = {k: rb(p) for k, p in pts.items()}
    json.dump(d, open(os.path.join(HERE, "pivots.json"), "w"), indent=1)


def reimport(path):
    """facts() and outward() once more, on what the FBX holds."""
    before, old = set(bpy.data.objects), bpy.context.scene
    tmp = bpy.data.scenes.new("Again")
    tmp.unit_settings.scale_length = 0.01
    if bpy.context.window:
        bpy.context.window.scene = tmp
    with bpy.context.temp_override(scene=tmp, view_layer=tmp.view_layers[0]):
        bpy.ops.import_scene.fbx(filepath=path)
    tmp.view_layers[0].update()
    new = {o.name.split(".")[0]: o for o in bpy.data.objects if o not in before}
    facts({n: new[n] for n in NAMES}, "FBX")
    for o in new.values():  # back to metres
        o.data.transform(Matrix.Scale(STUD, 4) @ o.matrix_world)
        o.matrix_world = Matrix()
    tmp.view_layers[0].update()
    outward({n: new[n] for n in NAMES})
    if bpy.context.window:
        bpy.context.window.scene = old
    for o in new.values():
        bpy.data.objects.remove(o)
    bpy.data.scenes.remove(tmp)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = [a for a in args if a not in ("draft", "plain", "check")]
    coll, work = kit.scene("StealthFighter_J20_Comic")
    ob = assemble(coll, work, "plain" in args or "check" in args)
    bpy.context.view_layer.update()
    count = {n: tris(o) for n, o in ob.items()}
    print("tris", sum(k for n, k in count.items() if n not in OUTLINES), "with outlines", sum(count.values()))
    if not args or "check" in args:
        if "check" in args:  # (the shape-only run has several materials)
            for o in ob.values():
                while len(o.data.materials) > 1:
                    o.data.materials.pop()
        facts(ob, "scene")
        clean_mesh(ob)
        attached(ob)
        motion(ob)
        outward(ob)
        check_zfight([o for n, o in ob.items() if n not in OUTLINES])
    if "check" in args:
        return
    if not args:
        fbx = os.path.join(HERE, "StealthJet.fbx")
        kit.export(fbx, list(ob.values()))
        kit.check_fbx(fbx, ob, 2, {n: j[0] for n, j in JOINTS.items()})
        reimport(fbx)
        write_pivots(ob)
    if not only or any(v[0] in only for v in VIEWS):
        kit.preview(HERE, VIEWS, only)
    poses(ob, only)
    refs(ob, only)
    if not args:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "stealth_jet.blend"), compress=True)
        print("DONE")


if __name__ == "__main__":
    main()
