# Comic (cel-shaded) attack helicopter for Roblox, no army marks, no mast radar, empty seats: builds (attack_heli_model.py),
# paints (attack_heli_paint.py), checks, renders and exports.
#   blender -b --factory-startup -P assets/attack_heli/attack_heli.py [-- draft|plain|check [view ...]]
# Writes next to this file: AttackHeli.fbx (the brief's 12 objects, textures embedded), AttackHeli_Game.fbx (what the game
# loads: one missile apart, the lights by colour), Tex_Heli_Fuselage.png and
# Tex_Heli_GearWeapons.png (1024), Tex_Heli_Glass.png (512, alpha), pivots.json (studs), attack_heli.blend, preview_*.png.
# draft: renders only; plain: renders without painting (shape only); check: plain, and the checks instead of renders. The brief's checklist is asserted on the scene and
# again on the re-imported FBX.
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from attack_heli_paint import *  # noqa: E402,F403  (brings attack_heli_model and the kit along)
from k2pl import bounds, check_zfight, joined, turn, world  # noqa: E402
from red_coupe import both, clean, finish  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

FUS, INSIDE, GLASS, WINGS, PODS, GEAR, MAIN, TAILR, CHIN, NOSE, DET, OUT = NAMES = [
    "Heli_" + n for n in ("Fuselage", "Cockpit_Interior", "Canopy_Glass", "Wings_Pylons", "Weapons_Pods", "LandingGear", "MainRotor", "TailRotor", "ChinGun", "NoseTADS",
                          "Details_Lights", "Outline")]
JOINTS = {MAIN: (MAST, "yaw about Z"), TAILR: (TAIL, "roll about X"), CHIN: (GUN, "yaw about Z, pitch about X"), NOSE: (TADS, "yaw about Z")}
LIGHTS = {"red": "#FF3B2E", "green": "#2EE66B", "white": "#FFF6DE"}


def pivot(n):
    return JOINTS[n][0] if n in JOINTS else V()


def whole(half, *extra):
    """Both halves of a part and what only one side has."""
    bm = both(half, extra)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return bm


def join(bm, ob, moves, slot=0):
    for M in moves:
        me = clean(ob.data.copy())
        me.transform(M)
        for p in me.polygons:
            p.material_index = slot
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    return bm


T_, R_ = Matrix.Translation, lambda a, ax: Matrix.Rotation(a, 4, ax)


def ink_hull(parts, inks, mat, coll):
    """The outline: the static solids pushed out and flipped, cut at x = 0 and mirrored, and the canopy's frame (not its panes)."""
    o = outline(OUT, parts, V(), 0.035, mat, coll)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    # nothing hangs inside the cockpit
    bm.normal_update()
    gone = []
    for f in bm.faces:
        c = f.calc_center_median()
        if -3.40 < c.y < -0.56 and 1.80 < c.z < 3.0 and abs(c.x) < xc(c.y, c.z) - 0.03:
            gone.append(f)
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=(0, 0, 0), plane_no=(-1, 0, 0), clear_outer=True)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("half")
    bm.to_mesh(me)
    me.transform(Matrix.Scale(-1, 4, X))
    me.flip_normals()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    for ps, n in inks:
        f = bm.faces.new([bm.verts.new(p) for p in ps])
        f.normal_update()
        if f.normal.dot(n) > 0:
            f.normal_flip()
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-7], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(o.data)
    bm.free()
    return o


# ---------------------------------------------------------------- checks
def facts(ob, where):
    """The brief's checklist, read off the meshes: run on the scene (metres) and on the re-imported FBX (studs, made metres)."""
    count = {n: tris(o) for n, o in ob.items()}
    co = {n: np.array([p[:] for p in world(o)]) * (1 if where == "scene" else STUD) for n, o in ob.items()}
    at = {n: np.array(o.matrix_world.translation) * (1 if where == "scene" else STUD) for n, o in ob.items()}
    print("----", where)
    turned = V((0 if where == "scene" else math.pi / 2, 0, 0))  # (Blender stands a Y-up file up with the object; the file has none)
    assert list(ob) == NAMES, list(ob)
    for n in NAMES:
        print(f"{n:24} {count[n]:5} tris  origin {tuple(float(round(c, 4)) for c in at[n])}")
        assert count[n] < 8000, n
        assert np.abs(at[n] - np.array(pivot(n))).max() < 2e-3, (n, "origin", at[n])
        assert all(abs(s - 1) < 1e-5 for s in ob[n].matrix_world.to_scale()) and (V(ob[n].matrix_world.to_euler()) - turned).length < 1e-5, (n, "transform")
    body = sum(k for n, k in count.items() if n != OUT)
    print("without outline", body, "with", sum(count.values()))
    assert 12000 <= body <= 18000 and sum(count.values()) <= 23000, "budget"
    lo, hi = (lambda n: co[n].min(0)), (lambda n: co[n].max(0))
    nose, tail = min(lo(n)[1] for n in (FUS, NOSE)), hi(FUS)[1]
    span = hi(WINGS)[0] - lo(WINGS)[0]
    rotor = 2 * np.hypot(co[MAIN][:, 0], co[MAIN][:, 1]).max()
    top = max(hi(n)[2] for n in (FUS, MAIN))
    wheels = {k: co[GEAR][m, 2].min() for k, m in (("left", co[GEAR][:, 0] > .5), ("right", co[GEAR][:, 0] < -.5), ("tail", co[GEAR][:, 1] > 5))}
    r_tail = 2 * np.hypot(co[TAILR][:, 1] - TAIL.y, co[TAILR][:, 2] - TAIL.z).max()
    print(f"fuselage {tail - nose:.3f} m (nose y {nose:.3f}, tail {tail:.3f}), main rotor {rotor:.3f}, wings {span:.3f}, height {top:.3f}, tail rotor {r_tail:.2f}, "
          f"tail rotor's top {hi(TAILR)[2]:.2f}, antenna {hi(DET)[2]:.2f}; wheels' bottoms", {k: float(round(v, 5)) for k, v in wheels.items()})
    assert abs(tail - nose - 15.0) < 0.02 and abs(rotor - 14.6) < 0.02 and abs(span - 5.2) < 0.01 and abs(top - 4.1) < 0.02, "size"
    assert all(abs(v) < 1e-3 for v in wheels.values()) and min(c[:, 2].min() for c in co.values()) > -1e-3, "wheels on the ground"
    assert nose < -4.9 and tail > 9.9, "nose to -Y"
    assert lo(TAILR)[0] > 0.25, "the tail rotor is on the left (+X)"
    # rotors: four blades, the mast's axis and the hub's are the middle of what turns
    m = co[MAIN][:, :2]
    ang = np.degrees(np.arctan2(m[:, 1], m[:, 0]))[np.hypot(*m.T) > 6.6] % 360
    tips = np.sort([ang[abs((ang - a + 180) % 360 - 180) < 20].mean() if a else ((ang[abs((ang + 180) % 360 - 180) < 20] + 180) % 360).mean() - 180 for a in (0, 90, 180, 270)])
    q = co[TAILR][:, 1:] - np.array((TAIL.y, TAIL.z))
    far = np.hypot(*q.T) > R_TAIL * .9
    ta = np.sort(np.degrees(np.arctan2(q[far, 1], q[far, 0])) % 360)
    groups = np.split(ta, np.flatnonzero(np.diff(ta) > 20) + 1)
    if 360 - groups[-1][-1] + groups[0][0] < 20:
        groups[0] = np.concatenate([groups[0], groups.pop() - 360])
    mid = np.sort([(g.max() + g.min()) / 2 for g in groups])
    gaps = np.diff(np.append(mid, mid[0] + 360))
    pair = [co[TAILR][np.hypot(*q.T) > .5][:, 0][np.abs(((np.degrees(np.arctan2(q[np.hypot(*q.T) > .5][:, 1], q[np.hypot(*q.T) > .5][:, 0])) - a + 90) % 180) - 90) < 15].mean() for a in (30, 150)]
    print("main blades at", tips.round(1), "deg; tail blades", len(groups), "with gaps", gaps.round(1), "deg, pairs at x", [float(round(p, 3)) for p in pair])
    assert len(groups) == 4 and np.allclose(np.sort(gaps), (60, 60, 120, 120), atol=3) and abs(pair[0] - pair[1]) > .08, "scissor"
    assert np.allclose(np.diff(tips), 90, atol=2), "four blades"
    for n, p, ax in ((MAIN, MAST, (0, 1)), (TAILR, TAIL, (1, 2))):  # what turns is the same when turned by 180 degrees
        c = co[n][:, ax] - np.array(p)[list(ax)]
        r = np.hypot(*c.T)
        assert abs(c[r > r.max() * .2].mean(0)).max() < 2e-3, (n, "axis", c.mean(0))
    assert co[MAIN][:, 2].max() < 4.11 and lo(OUT)[2] > 0


def outward(ob):
    """Rays from all round (26 sides, 5 cm apart): the first thing met shows its front, else it is flipped or a hole shows the inside."""
    count, bad = {}, {}
    use = [n for n in ob if n not in (OUT, GLASS)]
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
        print(f"{n:24} seen {count.get(n, 0)} times, its back {len(k)} times", k[:3])
    assert all(len(k) <= 0.001 * count[n] for n, k in bad.items()), "a back shows"
    vol = sum((ob[OUT].matrix_world @ p.center).dot(p.normal) * p.area for p in ob[OUT].data.polygons) / 3
    assert vol < 0, "the outline is inverted"


def attached(ob):
    """Nothing floats: each loose piece of a mesh meets another piece, of its own object or of another one."""
    pieces = []
    for n, o in ob.items():
        if n in (OUT, GLASS):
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
        near = near or any(t.find_nearest(c, 0.006)[0] for j, t in enumerate(trees) if j != i for q in p for c in q)
        if not near:
            loose.append((n, [round(c, 2) for c in sum((c for q in p for c in q), V()) / sum(len(q) for q in p)]))
    print("pieces", len(pieces), "floating", loose)
    assert not loose, "a piece floats"


def motion(ob):
    """Rotors all the way round, the gun and the head through their range: nothing touches."""
    fixed = {n: BVHTree.FromPolygons(*joined([ob[n]])) for n in (FUS, WINGS, PODS, GEAR, DET, GLASS)}

    def tree(n, M, skip=lambda c: False):
        o = ob[n]
        ps = [p for p in o.data.polygons if not skip(p.center)]
        return BVHTree.FromPolygons([M @ (o.matrix_world @ v.co) for v in o.data.vertices], [list(p.vertices) for p in ps]), ps

    def clear(n, M, skip=lambda c: False, against=fixed, what=""):
        t, ps = tree(n, M, skip)
        for m, f in against.items():
            hit = f.overlap(t)
            assert not hit, (n, "hits", m, what, [tuple(round(x, 2) for x in ob[m].data.polygons[h[0]].center) for h in hit[:4]])
    shaft = lambda c: c.z < -.30 and c.xy.length < .40  # noqa: E731  (the shaft stands in its collar)
    for a in range(0, 90, 6):
        clear(MAIN, turn(MAST, a, "Z"), shaft, what=a)
    stub = lambda c: c.x < -.11 and c.yz.length < .16  # noqa: E731  (the hub sits on its shaft)
    for a in range(0, 180, 6):
        clear(TAILR, turn(TAIL, a, "X"), stub, what=a)
    t1 = tree(MAIN, Matrix())[0]
    for a in range(0, 180, 6):
        for b in range(0, 90, 6):
            assert a and b or not BVHTree.overlap(t1, tree(TAILR, turn(TAIL, a, "X"))[0])
    drum = lambda c: c.z > -.14 and c.xy.length < .30  # noqa: E731  (the gun's drum sits in its mount)
    for yaw in range(-84, 85, 12):
        for el in (-30, -15, 0, 10):
            clear(CHIN, turn(GUN, yaw, "Z") @ turn(GUN, -el, "X"), drum, what=(yaw, el))
    neck = lambda c: c.z < -.18 and c.xy.length < .28  # noqa: E731
    for yaw in range(-90, 91, 10):
        clear(NOSE, turn(TADS, yaw, "Z"), neck, what=yaw)
    print("motion: main rotor and tail rotor 360 deg, gun +-84 x -30..+10, sensor head +-90: no contact")


def clean_mesh(ob):
    for n, o in ob.items():
        assert not o.modifiers and (len(o.data.materials) == 1 or n == DET), n
        bm = bmesh.new()
        bm.from_mesh(o.data)
        assert all(len(f.verts) <= 4 for f in bm.faces), (n, "n-gon")
        assert all(f.calc_area() > 1e-8 for f in bm.faces), (n, "sliver")
        assert all(v.link_faces for v in bm.verts), (n, "loose vertex")
        k = len(bm.verts)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=5e-5)
        assert n == OUT or len(bm.verts) == k, (n, "double vertices", k - len(bm.verts))
        bm.free()
        assert all(0 <= c <= 1 for l in o.data.uv_layers[0].data for c in l.uv), (n, "UV out of the square")


# ---------------------------------------------------------------- previews, export
VIEWS = (("34", (9.8, -14.6, 5.6), (0.5, 0.7, 1.75), 42), ("side", (30, 2.0, 2.6), (0, 2.0, 2.1), 58), ("front", (2.4, -23, 2.9), (0, 0, 2.0), 62),
         ("back", (-10.5, 17.5, 6.6), (0, 2.6, 1.6), 38), ("top", (0.01, 1.9, 34), (0, 1.9, 0), 42), ("cockpit", (4.4, -6.2, 4.6), (0, -1.9, 2.1), 46),
         ("cockpit_in", (1.9, -4.6, 4.3), (0, -1.75, 2.0), 46), ("deck", (2.6, 5.0, 7.0), (.7, 1.6, 2.5), 50), ("chin", (2.6, -7.4, 1.5), (0, -3.6, 1.15), 38), ("tail_rotor", (5.2, 5.6, 4.5), (0.1, 9.0, 2.6), 40),
         ("ref1", (12.5, -14.2, 0.9), (0.6, 2.2, 2.3), 46), ("ref2", (6.6, -13.2, 0.5), (0.5, 0.8, 2.2), 42), ("weapons", (5.6, -3.4, 2.1), (1.7, 0.4, 1.45), 36),
         ("right", (-10.5, -12.5, 4.2), (0, 1.2, 1.8), 34), ("nacelle", (5.0, 5.2, 4.2), (0.9, 1.6, 2.2), 42), ("belly", (4.6, -7.0, 0.30), (0.4, -1.2, 1.0), 34),
         ("text", (6.2, 5.6, 1.9), (0.3, 6.3, 1.7), 46), ("text_right", (-6.2, 5.6, 1.9), (-0.3, 6.3, 1.7), 46))


def pose(ob):
    """Everything that moves, moved about its origin: an object's own rotation, nothing else."""
    ob[MAIN].rotation_euler.z = math.radians(38)
    ob[TAILR].rotation_euler.x = math.radians(55)
    ob[CHIN].rotation_euler = (math.radians(14), 0, math.radians(42))
    ob[NOSE].rotation_euler.z = math.radians(55)
    kit.preview(HERE, (("pose", (8.6, -11.6, 4.4), (0.3, 0.4, 1.75), 32), ("pose_chin", (3.6, -7.6, 1.9), (0.1, -3.6, 1.15), 38)), ground=0.0)
    for n in JOINTS:
        ob[n].rotation_euler = (0, 0, 0)


def write_pivots(ob):
    """Roblox puts a MeshPart's own frame at its box centre: where every part goes and where its joint is, in studs, in the
    axes of an Open Cloud import (Blender x, y, z -> -x, z, y)."""
    rb = lambda p: [round(c / STUD, 3) for c in (-p.x, p.z, p.y)]  # noqa: E731
    d = {}
    for n, o in ob.items():
        lo, hi = bounds([o])
        s = hi - lo
        d[n] = {"centre": rb((lo + hi) / 2), "size": [round(c / STUD, 3) for c in (s.x, s.z, s.y)], "pivot": rb(o.location),
                "pivot_from_centre": rb(o.location - (lo + hi) / 2), "moves": JOINTS.get(n, (0, "fixed"))[1], "tris": tris(o)}
    seats = {"gunner_seat": V((0, -2.42, 1.42)), "pilot_seat": V((0, -1.12, 1.74)), "gun_muzzle": V((0, GUN.y - .34 - 1.46, .50))}
    for s, k in ((1, "left"), (-1, "right")):
        seats[f"pod_{k}"] = V((s * POD.x, POD.y - .90, POD.z))
        for i, (x, z) in enumerate(MISSILES):
            seats[f"missile_{k}_{i + 1}"] = V((s * x, .68, z))
    d["points"] = {k: rb(p) for k, p in seats.items()}
    json.dump(d, open(os.path.join(HERE, "pivots.json"), "w"), indent=1)


def export_game(ob, game):
    """AttackHeli_Game.fbx, what the game loads: the same, but one missile (the game hangs a copy at every missile_* point and
    hides the ones fired), and the lights apart by colour."""
    coll = bpy.context.scene.collection
    out = {n: o for n, o in ob.items() if n not in (PODS, DET)} | game
    for o in game.values():
        coll.objects.link(o)
    bpy.context.view_layer.update()
    path = os.path.join(HERE, "AttackHeli_Game.fbx")
    kit.export(path, list(out.values()))
    kit.check_fbx(path, out, 3, {n: p for n, (p, _) in JOINTS.items()})
    for o in game.values():
        coll.objects.unlink(o)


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
    print("slots of", DET, [m.name for m in new[DET].data.materials])
    if bpy.context.window:
        bpy.context.window.scene = old
    for o in new.values():
        bpy.data.objects.remove(o)
    bpy.data.scenes.remove(tmp)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = [a for a in args if a not in ("draft", "plain", "check")]
    coll, work = kit.scene("AttackHeli_Comic_Roblox")
    P, O, L, U, inks = build()
    half = {k: to_object(p, work, []) for k, p in P.items()}
    one = {k: to_object(p, work, []) for k, p in O.items()}
    unit = {k: to_object(p, work, []) for k, p in U.items()}
    lamp = {k: to_object(p, work, []) for k, p in L.items()}
    for i, k in enumerate(("w_missile", "w_wheel", "w_tail")):  # out of everything's shade
        unit[k].location = (0, 3 * i, -60)
    bpy.context.view_layer.update()
    twins = []
    for o in half.values():
        me = clean(o.data.copy())
        me.transform(Matrix.Scale(-1, 4, X))
        me.flip_normals()
        t = bpy.data.objects.new(o.name + "_twin", me)
        t.location = o.location
        work.objects.link(t)
        twins.append(t)
    bpy.context.view_layer.update()
    skin = [half["Fuselage"], half["Wings"], one["Fuselage"]]
    kitted = [half[k] for k in ("Cockpit", "Weapons", "Gear", "Gun", "Details")] + [one[k] for k in ("Gun", "TADS", "Details")] + list(unit.values())
    if "plain" in args or "check" in args:
        col = [material(f"M{i}", col=c) for i, c in enumerate(COLORS)]
        mats = {k: None for k in ("skin", "kit", "glass")}
        mf = mk = material("Plain", col=OLIVE)
        mk = material("PlainDark", col=lift(GRAPHITE, 1.4))
        mg = material("PlainGlass", col=hexc("#3F86B8"))
        for o in skin + kitted:
            o.data.materials.clear()
        del col, mats
    else:
        bvh = BVHTree.FromPolygons(*joined([o for o in list(half.values()) + list(one.values()) + twins if not o.name.startswith("Glass")]))
        kit.unwrap(skin, scaler(bvh, {"Wings": 0.95}), margin=0.0018)
        kit.unwrap(kitted, scaler(bvh, {"w_missile": 1.15, "w_wheel": 1.1, "w_tail": 1.0, "TADS_Only": 1.35, "Gun": 1.15, "Blade": 0.95, "TBlade": 1.1, "Cockpit": 1.0, "Weapons": 1.1}),
                   margin=0.0018)
        panes = [half["Glass"], one["Glass"]]
        kit.unwrap(panes, margin=0.01)
        rest = [o for o in list(half.values()) + list(one.values()) + twins if not o.name.startswith("Glass")]
        text = text_mask("AIR CORPS"), short_text("042")
        img = {}
        for k, objs, draw in (("Fuselage", skin, paint_fuselage), ("GearWeapons", kitted, paint_gear)):
            # (what only one side has throws no shade on texels both sides share)
            ao = bake_ao(objs, [o for o in rest if o not in objs and o is not one["Details"]], "AO_" + k, (0.06, 0.60))
            img[k] = save_image(os.path.join(HERE, f"Tex_Heli_{k}.png"), atlas(objs, ao, draw, text))
        img["Glass"] = save_image(os.path.join(HERE, "Tex_Heli_Glass.png"), glass_atlas(panes))
        for p in one["Fuselage"].data.polygons:  # the stencils' plates: off their islands' rims
            if one["Fuselage"].data.attributes["Tag"].data[p.index].value == T_TEXT:
                uv = [one["Fuselage"].data.uv_layers[0].data[i] for i in p.loop_indices]
                mid = sum((u.uv for u in uv), V((0, 0))) / len(uv)
                for u in uv:
                    u.uv = mid + (u.uv - mid) * 0.97
        mf, mk, mg = (material("Mat_Heli_" + k, img=i) for k, i in img.items())
        nt = mg.node_tree
        tex, bsdf = (next(n for n in nt.nodes if n.type == t) for t in ("TEX_IMAGE", "BSDF_PRINCIPLED"))
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        mg.surface_render_method = "BLENDED"
    neon = {k: kit.neon("Mat_NavLight_Neon_" + k.title(), c) for k, c in LIGHTS.items()}
    ob = {}
    for n, k, ex, m in ((FUS, "Fuselage", ["Fuselage"], mf), (INSIDE, "Cockpit", [], mk), (GLASS, "Glass", ["Glass"], mg), (WINGS, "Wings", [], mf)):
        ob[n] = finish(whole(half[k], *[one[e] for e in ex]), n, coll, m)
    side = lambda p, s: Matrix.Translation((s * p.x, p.y, p.z))  # noqa: E731
    bm = join(whole(half["Weapons"]), unit["w_missile"], [T_((s * x, .68, z)) for s in (1, -1) for x, z in MISSILES])
    ob[PODS] = finish(bm, PODS, coll, mk)
    bm = join(whole(half["Gear"]), unit["w_wheel"], [side(WHEEL, 1), side(WHEEL, -1) @ R_(math.pi, "Z")])
    ob[GEAR] = finish(join(bm, unit["w_tail"], [T_(TWHEEL)]), GEAR, coll, mk)
    quarter = [R_(math.pi / 2 * k, "Z") for k in range(4)]
    bm = join(bmesh.new(), unit["Hub"], [Matrix()])
    ob[MAIN] = finish(join(join(bm, unit["Arm"], quarter), unit["Blade"], quarter), MAIN, coll, mk, MAST)
    bm = join(bmesh.new(), unit["THub"], [Matrix()])
    blades = [T_((dx, 0, 0)) @ R_(a + t, "X") for dx, t in ((-.055, TAIL_T), (.055, -TAIL_T)) for a in (0, math.pi)]
    ob[TAILR] = finish(join(bm, unit["TBlade"], blades), TAILR, coll, mk, TAIL)
    ob[CHIN] = finish(whole(half["Gun"], one["Gun"]), CHIN, coll, mk, GUN)
    ob[NOSE] = finish(join(bmesh.new(), one["TADS"], [Matrix()]), NOSE, coll, mk, TADS)
    bm = whole(half["Details"], one["Details"])
    for i, k in enumerate(LIGHTS):
        join(bm, lamp[k], [Matrix()], i + 1)
    ob[DET] = finish(bm, DET, coll, mk)
    for k in LIGHTS:
        ob[DET].data.materials.append(neon[k])
    ob[OUT] = ink_hull([P["Fuselage"], P["Wings"]], inks, material("Mat_Comic_Outline", col=OUTLINE), coll)
    ob = {n: ob[n] for n in NAMES}
    game = {"Heli_Racks": finish(whole(half["Weapons"]), "Heli_Racks", coll, mk),
            "Heli_Missile": finish(join(bmesh.new(), unit["w_missile"], [Matrix()]), "Heli_Missile", coll, mk),
            "Heli_Details": finish(whole(half["Details"], one["Details"]), "Heli_Details", coll, mk)}
    for k in LIGHTS:
        game[f"Heli_Light_{k.title()}"] = finish(join(bmesh.new(), lamp[k], [Matrix()]), f"Heli_Light_{k.title()}", coll, neon[k])
    for o in game.values():  # (only in the game's FBX)
        coll.objects.unlink(o)
    kit.drop(work)
    bpy.context.view_layer.update()
    print({n: tris(o) for n, o in ob.items()}, "sum", sum(tris(o) for n, o in ob.items() if n != OUT), "+", tris(ob[OUT]))
    if args and "check" not in args:
        kit.preview(HERE, VIEWS, only, ground=0.0)
        if "pose" in only:
            pose(ob)
        return
    facts(ob, "scene")
    clean_mesh(ob)
    attached(ob)
    motion(ob)
    outward(ob)
    check_zfight([o for n, o in ob.items() if n != OUT])
    if args:
        return
    fbx = os.path.join(HERE, "AttackHeli.fbx")
    kit.export(fbx, list(ob.values()))
    kit.check_fbx(fbx, ob, 3, {n: p for n, (p, _) in JOINTS.items()})
    reimport(fbx)
    export_game(ob, game)
    write_pivots(ob)
    kit.preview(HERE, VIEWS[:1], ground=0.0, stand=(-3.6, -3.6, 0))
    kit.preview(HERE, VIEWS[1:], ground=0.0)
    pose(ob)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "attack_heli.blend"), compress=True)
    print("DONE")


if __name__ == "__main__":
    main()
