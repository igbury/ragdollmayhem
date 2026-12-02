# Comic (cel-shaded) K2PL "Black Panther" tank for Roblox: builds (k2pl_model.py), paints (k2pl_paint.py), checks,
# renders and exports.
#   blender -b --factory-startup -P assets/k2pl/k2pl.py
# Writes next to this file: K2PL.fbx and K2PL_Game.fbx (wheels and tracks apart; textures embedded), Tex_K2PL_Hull.png and Tex_K2PL_Turret.png (1024),
# Tex_K2PL_Tracks.png and Tex_K2PL_SlatAlpha.png (512), pivots.json (joints, studs), k2pl.blend, preview_*.png.
# The brief's checklist is asserted on the scene and again on the re-imported FBX.
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from k2pl_paint import *  # noqa: E402,F403  (brings k2pl_model along)

HULL_O, TURRET_O, GUN_O = "K2PL_Hull_Outline", "K2PL_Turret_Outline", "K2PL_Gun_Outline"
OUTLINES = (HULL_O, TURRET_O, GUN_O)
NAMES = ["K2PL_Hull", "K2PL_SlatArmor", "K2PL_Wheels", "K2PL_Tracks", "K2PL_Turret", "K2PL_RackNet", "K2PL_TurretRoof", "K2PL_MainGun",
         "K2PL_RCWS_Base", "K2PL_RCWS_Weapon"] + [f"K2PL_Lights_Optics_{k}" for k in ("Headlights", "Amber", "Tail", "Hull", "Turret", "RCWS")] + \
    list(OUTLINES)
# what turns, about what, and its pivot; the rest is fixed to the hull at (0, 0, 0)
JOINTS = {"K2PL_Turret": (TURRET, "yaw about Z, on the hull"), "K2PL_RackNet": (TURRET, "with K2PL_Turret"),
          "K2PL_TurretRoof": (TURRET, "with K2PL_Turret"), "K2PL_Lights_Optics_Turret": (TURRET, "with K2PL_Turret"),
          TURRET_O: (TURRET, "with K2PL_Turret"), "K2PL_MainGun": (GUN, "pitch about X, on K2PL_Turret"), GUN_O: (GUN, "with K2PL_MainGun"),
          "K2PL_RCWS_Base": (RCWS, "yaw about Z, on K2PL_Turret"), "K2PL_RCWS_Weapon": (RCWS_GUN, "pitch about X, on K2PL_RCWS_Base"),
          "K2PL_Lights_Optics_RCWS": (RCWS_GUN, "with K2PL_RCWS_Weapon")}


PHASES = 4  # of a track link, K2PL_Game.fbx


def pivot(n):
    return JOINTS[n][0] if n in JOINTS else V()


def give(ob, m):
    ob.data.materials.clear()
    ob.data.materials.append(m)


def world(o):
    return [o.matrix_world @ v.co for v in o.data.vertices]


def bounds(objs):
    ps = [p for o in objs for p in world(o)]
    return V([min(p[i] for p in ps) for i in range(3)]), V([max(p[i] for p in ps) for i in range(3)])


# ---------------------------------------------------------------- checks
def check(ob):
    print("---- checks")
    bpy.context.view_layer.update()
    assert list(ob) == NAMES
    count = {n: tris(o) for n, o in ob.items()}
    for n, k in count.items():
        print(f"{n:30} {k:5}  pivot {tuple(round(c, 3) for c in ob[n].location)}")
        assert k < 8000, n
    body = sum(k for n, k in count.items() if n not in OUTLINES)
    print("body", body, "with outline", sum(count.values()))
    assert 14000 <= body <= 20000 and sum(count.values()) <= 26000, "budget"
    for n, o in ob.items():
        assert (o.location - pivot(n)).length < 1e-6 and o.scale == V((1, 1, 1)) and tuple(o.rotation_euler) == (0, 0, 0), (n, "transform")
        bm = bmesh.new()
        bm.from_mesh(o.data)
        assert all(len(f.verts) <= 4 for f in bm.faces), (n, "n-gon")
        assert all(f.calc_area() > 1e-8 for f in bm.faces), (n, "sliver")
        assert all(v.link_faces for v in bm.verts), (n, "loose vertex")
        if n not in OUTLINES:
            k = len(bm.verts)
            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=5e-5)
            assert len(bm.verts) == k, (n, "double vertices", k - len(bm.verts))
        bm.free()
    # size
    lo, hi = bounds([ob[n] for n in ("K2PL_Hull", "K2PL_SlatArmor", "K2PL_Wheels", "K2PL_Tracks")])
    lg, _ = bounds([ob["K2PL_MainGun"]])
    _, hr = bounds([ob["K2PL_RCWS_Weapon"]])
    _, hall = bounds(ob.values())
    print(f"hull {hi.y - lo.y:.2f} m, with gun {hi.y - lg.y:.2f}, width {hi.x - lo.x:.2f}, ground {lo.z:.3f}, RCWS top {hr.z:.2f}, antennas "
          f"{hall.z:.2f}; studs {(hi.y - lg.y) / STUD:.1f} x {(hi.x - lo.x) / STUD:.1f} x {hr.z / STUD:.1f}")
    assert abs(hi.y - lo.y - 7.5) < 0.06 and abs(hi.y - lg.y - 10.8) < 0.1 and 3.4 <= hi.x - lo.x <= 3.62
    assert abs(lo.z) < 0.002 and abs(hr.z - 3.1) < 0.1
    roof_z = max(p.z for p in world(ob["K2PL_Turret"]) if abs(p.x) < 0.5)
    assert abs(roof_z - 2.4) < 0.03, roof_z
    # the pivots lie on the axes the geometry turns about
    for n, z, at in (("K2PL_Turret", 1.7, TURRET), ("K2PL_RCWS_Base", RCWS.z - 0.02, RCWS)):
        ring = [p for p in world(ob[n]) if p.z < z]
        c = sum(ring, V()) / len(ring)
        assert (c.xy - at.xy).length < 1e-3, (n, "ring", c)
    drum = [p for p in world(ob["K2PL_MainGun"]) if abs(abs(p.x) - 0.347) < 1e-3 and p.y > GUN.y + 0.1]  # the trunnion's back half
    assert drum and max(abs((p.yz - GUN.yz).length - 0.25) for p in drum) < 1e-3, "trunnion"
    check_motion(ob)
    check_zfight([o for n, o in ob.items() if n not in OUTLINES])


def tree(o, M=Matrix()):
    return BVHTree.FromPolygons([M @ p for p in world(o)], [list(p.vertices) for p in o.data.polygons])


def joined(objs):
    co, fs = [], []
    for o in objs:
        fs += [[i + len(co) for i in p.vertices] for p in o.data.polygons]
        co += world(o)
    return co, fs


def turn(p, ang, axis):
    return Matrix.Translation(p) @ Matrix.Rotation(math.radians(ang), 4, axis) @ Matrix.Translation(-p)


def check_motion(ob):
    """The turret turns all the way round over the hull, the gun moves -8..+18 deg ahead, the RCWS clears the roof."""
    below = {n: tree(ob[n]) for n in ("K2PL_Hull", "K2PL_SlatArmor", "K2PL_Lights_Optics_Amber", "K2PL_Lights_Optics_Headlights")}
    ring = {p.index for p in ob["K2PL_Turret"].data.polygons if p.center.z < 0.15 and p.center.xy.length < 1.03}  # sits in the deck
    for a in range(0, 360, 10):
        for n in ("K2PL_Turret", "K2PL_TurretRoof", "K2PL_RackNet", "K2PL_MainGun"):
            t = tree(ob[n], turn(TURRET, a, "Z"))
            for m, b in below.items():
                hit = [h for h in b.overlap(t) if not (n == "K2PL_Turret" and h[1] in ring)]
                assert not hit, (n, "hits", m, "at yaw", a, [tuple(round(c, 2) for c in ob[m].data.polygons[h[0]].center) for h in hit[:4]])
    for e in range(-8, 19, 2):  # a positive turn about X lowers what points to -Y
        g = tree(ob["K2PL_MainGun"], turn(GUN, -e, "X"))
        for m, b in below.items():
            assert not b.overlap(g), ("gun hits", m, "at elevation", e)
    roof_ = {n: tree(ob[n]) for n in ("K2PL_Turret", "K2PL_TurretRoof", "K2PL_Lights_Optics_Turret")}
    for a in range(0, 360, 10):
        for e in (0, 20, 45):
            g = tree(ob["K2PL_RCWS_Weapon"], turn(RCWS, a, "Z") @ turn(RCWS_GUN, -e, "X"))
            for n, t in roof_.items():
                hit = t.overlap(g)
                assert not hit, ("RCWS hits", n, a, e, [tuple(round(c, 2) for c in ob[n].matrix_world @ ob[n].data.polygons[h[0]].center) for h in hit[:3]])
    print("motion: turret 360 deg, gun -8..+18, RCWS 360 deg x 0..45: no contact")


def check_zfight(objs):
    """No two faces lie in one plane on top of each other (nearer than 2 mm), facing the same way."""
    co, fs, own = [], [], []
    for o in objs:
        for p in o.data.polygons:
            for k in range(2, len(p.vertices)):
                fs.append([len(co) + p.vertices[0], len(co) + p.vertices[k - 1], len(co) + p.vertices[k]])
                own.append((o.name, p.index))
        co += world(o)
    t = BVHTree.FromPolygons(co, fs)
    bad = set()
    for k, f in enumerate(fs):
        a, b, c = (co[i] for i in f)
        n = (b - a).cross(c - a).normalized()
        for u, v in ((1 / 3, 1 / 3), (0.6, 0.2), (0.2, 0.6), (0.2, 0.2)):
            p = a + (b - a) * u + (c - a) * v
            for _, n2, j, _ in t.find_nearest_range(p, 0.002):
                if own[j] != own[k] and n.dot(n2) > 0.999 and not set(f) & set(fs[j]):
                    bad.add((own[k][0], own[j][0], tuple(round(x, 2) for x in p)))
    for b in sorted(bad)[:40]:
        print("z-fight", b)
    assert not bad, f"{len(bad)} z-fights"


# ---------------------------------------------------------------- previews, export
VIEWS = (("34", (8.2, -11.8, 5.4), (0.1, -1.55, 1.25), 48), ("side", (19, -1.6, 2.6), (0, -1.6, 1.75), 50), ("front", (1.2, -15.5, 3.4), (0, 0, 1.55), 78),
         ("back", (-7.4, 10.6, 5.6), (0, 0.5, 1.2), 46), ("top", (0.01, -1.6, 21), (0, -1.6, 0), 55), ("wheels", (4.8, -5.4, 1.5), (1.2, -1.9, 0.85), 40),
         ("turret", (4.6, -4.6, 4.9), (0.15, -0.35, 2.15), 42), ("roof", (-3.6, 3.6, 5.4), (0, 0.3, 2.3), 40), ("name", (3.2, -6.4, 2.6), (0, -4.6, 1.95), 45))


def preview(objs):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    w = bpy.data.worlds.new("Preview")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.62, 0.74, 0.88, 1), 0.95
    coll = bpy.data.collections.new("Preview")
    sc.collection.children.link(coll)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.rotation_euler = 2.2, (math.radians(38), 0, math.radians(38))
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    gm = bpy.data.meshes.new("Ground")
    gm.from_pydata([(-80, -80, 0), (80, -80, 0), (80, 80, 0), (-80, 80, 0)], [], [(0, 1, 2, 3)])
    gm.materials.append(material("Mat_Preview_Ground", col=hexc("#A9AD97")))
    rm = bpy.data.meshes.new("R15")  # a 1.7 m stand-in for an avatar (preview only)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, 0, 0.85)) @ Matrix.Diagonal((0.55, 0.3, 1.7, 1)))
    bm.to_mesh(rm)
    bm.free()
    rm.materials.append(material("Mat_Preview_R15", col=hexc("#E0A050")))
    r15 = bpy.data.objects.new("R15", rm)
    r15.location = (-2.7, -2.6, 0)
    for o in (sun, cam, bpy.data.objects.new("Ground", gm), r15):
        coll.objects.link(o)
    sc.camera = cam

    def shot(n, loc, at, lens, scale):
        cam.location, cam.data.lens = loc, lens
        cam.rotation_euler = (V(at) - V(loc)).to_track_quat("-Z", "Y").to_euler()
        r15.hide_render = not scale
        sc.render.filepath = os.path.join(HERE, f"preview_{n}.png")
        bpy.ops.render.render(write_still=True)
    for n, loc, at, lens in VIEWS:
        shot(n, loc, at, lens, n in ("34", "side", "front"))
    # a pose: everything moved about its pivot
    save = {o: o.matrix_world.copy() for o in objs}
    T, B = turn(TURRET, 40, "Z"), turn(RCWS, -70, "Z")
    G, E = turn(GUN, -12, "X"), turn(RCWS_GUN, -25, "X")
    for o in objs:
        M = {"K2PL_MainGun": T @ G, GUN_O: T @ G, "K2PL_RCWS_Base": T @ B, "K2PL_RCWS_Weapon": T @ B @ E,
             "K2PL_Lights_Optics_RCWS": T @ B @ E}.get(o.name, T if o.name in JOINTS else Matrix())
        o.matrix_world = M @ o.matrix_world
    shot("pose", (9.5, -10.5, 5.6), (0.9, -1.2, 1.5), 40, False)
    for o, m in save.items():
        o.matrix_world = m
    for o in list(coll.objects):
        bpy.data.objects.remove(o)
    bpy.data.collections.remove(coll)


def export(objs, name="K2PL.fbx"):
    sc = bpy.context.scene
    select(objs)
    # "FBX Units Scale" with the file's unit at 1 cm: whether or not a reader applies the unit, 1 unit = 1 stud
    sc.unit_settings.scale_length = 0.01
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(HERE, name), use_selection=True, object_types={"MESH"}, global_scale=1 / STUD,
        apply_scale_options="FBX_SCALE_UNITS", bake_space_transform=True, mesh_smooth_type="FACE", use_triangles=True,
        path_mode="COPY", embed_textures=True, add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")
    sc.unit_settings.scale_length = 1.0


def export_game(ob, wheels):
    """K2PL_Game.fbx, what the game loads: the same, but the three wheels once each, about their own hubs (the game puts
    a copy at every station and turns it), and the tracks apart, so that each scrolls at its own speed."""
    coll = bpy.context.scene.collection
    out = [o for n, o in ob.items() if n not in ("K2PL_Wheels", "K2PL_Tracks")]
    for kind, at in (("road", (WHEELS[0], WHEEL_Z)), ("idler", IDLER), ("sprocket", SPROCKET)):
        w = wheels[kind]
        w.name, w.location = f"K2PL_Wheel_{kind.title()}", (TRACK_X, *at)
        out.append(w)
    extra = []
    for side, name in ((1, "K2PL_Track_L"), (-1, "K2PL_Track_R")):  # Blender's +X is the tank's left
        for k in range(PHASES):  # Roblox cannot scroll a mesh's texture: the game shows these in turn
            o = bpy.data.objects.new(f"{name}{k}", ob["K2PL_Tracks"].data.copy())
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x * side < 0], context="VERTS")
            uv = bm.loops.layers.uv.active
            for f in bm.faces:
                for lp in f.loops:
                    lp[uv].uv.y += k / PHASES / 2  # a repeat is two links: one link's worth, in PHASES steps
            bm.to_mesh(o.data)
            bm.free()
            coll.objects.link(o)
            extra.append(o)
    bpy.context.view_layer.update()
    export(out + extra, "K2PL_Game.fbx")
    for o in extra:
        bpy.data.objects.remove(o)
    print("game FBX:", len(out) + len(extra), "meshes,", {o.name: tris(o) for o in out if "Wheel" in o.name})


def write_pivots(ob):
    """Roblox puts a MeshPart's own frame at its box centre: where every part goes and where its joint is, in studs,
    in the axes of an Open Cloud import (Blender x, y, z -> -x, z, y)."""
    rb = lambda p: [round(c / STUD, 3) for c in (-p.x, p.z, p.y)]  # noqa: E731
    d = {}
    for n, o in ob.items():
        lo, hi = bounds([o])
        s = hi - lo
        d[n] = {"centre": rb((lo + hi) / 2), "size": [round(c / STUD, 3) for c in (s.x, s.z, s.y)], "pivot": rb(o.location),
                "pivot_from_centre": rb(o.location - (lo + hi) / 2), "moves": JOINTS.get(n, (0, "fixed to the hull"))[1]}
    json.dump(d, open(os.path.join(HERE, "pivots.json"), "w"), indent=1)


def check_fbx(ob):
    old, before = bpy.context.scene, set(bpy.data.objects)
    tmp = bpy.data.scenes.new("FbxCheck")
    tmp.unit_settings.scale_length = 0.01
    if bpy.context.window:
        bpy.context.window.scene = tmp
    with bpy.context.temp_override(scene=tmp, view_layer=tmp.view_layers[0]):
        bpy.ops.import_scene.fbx(filepath=os.path.join(HERE, "K2PL.fbx"))
    tmp.view_layers[0].update()
    new = {o.name.split(".")[0]: o for o in bpy.data.objects if o not in before}
    assert set(new) == set(NAMES), sorted(new)
    for n, o in new.items():
        assert tris(o) == tris(ob[n]), n
        assert all(len(p.vertices) == 3 for p in o.data.polygons), (n, "not triangulated")
        assert (o.matrix_world.translation - pivot(n) / STUD).length < 0.01, (n, "pivot", o.matrix_world.translation, pivot(n) / STUD)
    co = [o.matrix_world @ v.co for o in new.values() for v in o.data.vertices]
    size = [max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)]
    print("FBX: studs (x, y, z)", [round(s, 2) for s in size], "tris", sum(tris(o) for o in new.values()))
    assert abs(size[1] - 10.8 / STUD) < 0.4
    raw = open(os.path.join(HERE, "K2PL.fbx"), "rb").read()
    assert raw.count(b"\x89PNG\r\n\x1a\n") == 4, ("embedded textures", raw.count(b"\x89PNG\r\n\x1a\n"))
    if bpy.context.window:
        bpy.context.window.scene = old
    for o in new.values():
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    bpy.data.scenes.remove(tmp)


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = "METRIC", 1.0
    coll = bpy.data.collections.new("K2PL_BlackPanther_Comic")
    sc.collection.children.link(coll)
    P, L, W = build(coll)
    ob = {p.name: to_object(p, coll, []) for p in list(P.values()) + list(L.values())}
    ink = material("Mat_Comic_Outline", col=OUTLINE)
    for n, ps, pv, t in ((HULL_O, ("Hull", "Tracks"), V(), 0.030), (TURRET_O, ("Turret", "TurretRoof"), TURRET, 0.027), (GUN_O, ("MainGun",), GUN, 0.025)):
        ob[n] = outline(n, [P[k] for k in ps], pv, t, ink, coll)
    wheels = {k: to_object(w, coll, []) for k, w in W.items()}
    for i, w in enumerate(wheels.values()):
        w.location = (0, 3 * i, -60)  # apart, so that they do not shade each other
    bpy.context.view_layer.update()

    hull_objs = [ob["K2PL_Hull"]] + list(wheels.values())
    tur_objs = [ob[n] for n in ("K2PL_Turret", "K2PL_TurretRoof", "K2PL_MainGun", "K2PL_RCWS_Base", "K2PL_RCWS_Weapon")]
    optics = [ob[f"K2PL_Lights_Optics_{k}"] for k in ("Hull", "Turret", "RCWS")]
    unwrap(hull_objs, {"w_road": 1.6, "w_idler": 1.4, "w_sprocket": 1.4}, BVHTree.FromPolygons(*joined([ob["K2PL_Hull"], ob["K2PL_Tracks"]])))
    unwrap(tur_objs + optics, {"K2PL_MainGun": 1.6, "K2PL_RCWS_Weapon": 1.2, **{o.name: 1.8 for o in optics}},
           BVHTree.FromPolygons(*joined(tur_objs)))
    img_h = save_image("Tex_K2PL_Hull.png", paint(hull_objs, bake_ao(hull_objs, [ob["K2PL_Tracks"]], "AO_Hull"), paint_hull))
    img_t = save_image("Tex_K2PL_Turret.png", paint(tur_objs + optics, bake_ao(tur_objs + optics, [], "AO_Turret"), paint_turret))
    mh, mt, glass = (material(n, img=i) for n, i in (("Mat_K2PL_Hull", img_h), ("Mat_K2PL_Turret", img_t), ("Mat_Optics_Glass", img_t)))
    alpha = material("Mat_K2PL_SlatAlpha", img=save_image("Tex_K2PL_SlatAlpha.png", slat_texture()), alpha=True, cull=False)
    for os_, m in ((hull_objs, mh), (tur_objs, mt), (optics, glass), ([ob["K2PL_SlatArmor"], ob["K2PL_RackNet"]], alpha),
                   ([ob["K2PL_Tracks"]], material("Mat_K2PL_Tracks", img=save_image("Tex_K2PL_Tracks.png", tracks_texture()))),
                   ([ob["K2PL_Lights_Optics_Headlights"]], material("Mat_Headlight_Neon", col=HEAD, emit=0.8)),
                   ([ob["K2PL_Lights_Optics_Amber"]], material("Mat_Amber_Neon", col=AMBER, emit=0.8)),
                   ([ob["K2PL_Lights_Optics_Tail"]], material("Mat_Tail_Neon", col=TAIL, emit=0.8))):
        for o in os_:
            give(o, m)
    ob["K2PL_Wheels"] = place_wheels(wheels, coll, [mh])
    for o in (*ob.values(), *wheels.values()):  # the painter's layers are not for export
        for a in ("Mat", "Tag", "Chamfer", "Solid"):
            if a in o.data.attributes:
                o.data.attributes.remove(o.data.attributes[a])
    ob = {n: ob[n] for n in NAMES}
    bpy.context.view_layer.update()
    export_game(ob, wheels)
    for w in wheels.values():
        bpy.data.objects.remove(w)
    preview(list(ob.values()))
    check(ob)
    export(list(ob.values()))
    check_fbx(ob)
    write_pivots(ob)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "k2pl.blend"), compress=True)
    print("DONE")


if __name__ == "__main__":
    main()
