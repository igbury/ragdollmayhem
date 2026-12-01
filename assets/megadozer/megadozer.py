# Comic (cel-shaded) mega dozer for Roblox, no brand marks: builds (megadozer_model.py), paints (megadozer_paint.py),
# checks, renders and exports.
#   blender -b --factory-startup -P assets/megadozer/megadozer.py [-- draft [view ...]]
# Writes next to this file: MegaDozer.fbx (the brief's objects) and MegaDozer_Game.fbx (wheels once each, belts apart and in
# phases), textures embedded in both; Tex_Dozer_BodyCab.png and Tex_Dozer_BladeMetal.png (1024), Tex_Dozer_Tracks.png (512),
# pivots.json (studs), megadozer.blend, preview_*.png.
# draft: renders only, nothing checked or exported. The brief's checklist is asserted here and on the re-imported FBX.
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from megadozer_paint import *  # noqa: E402,F403  (brings megadozer_model along)
from k2pl import bounds, check_zfight, joined, tree, turn, world  # noqa: E402
from red_coupe import both, clean, finish, mirrored_copy, placed  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
BLADE, BLADE_O = "Dozer_Blade", "Dozer_Blade_Outline"
BODY_O = "Dozer_Body_Outline"
OUTLINES = (BODY_O, BLADE_O)
NAMES = ["Dozer_Chassis_Body", "Dozer_TrackFrames", "Dozer_Wheels", "Dozer_Tracks", BLADE, "Dozer_Hydraulics", "Dozer_Cab", "Dozer_Glass",
         "Dozer_Walkways_Rails", "Dozer_Details", "Dozer_Lights_Neon", "Dozer_Lights_Neon_Beacon", BODY_O, BLADE_O]
WHITE_LIGHT, AMBER = hexc("#FFF2D0"), hexc("#FF9D1E")
PHASES = 4  # of a track link, MegaDozer_Game.fbx


def pivot(n):
    return PIVOT if n in (BLADE, BLADE_O) else V()


def placed_wheels(W, kinds=None):
    """The painted wheels, copied to every station (the right side is turned, not mirrored)."""
    bm = bmesh.new()
    for kind, y, z in stations():
        for s in (1, -1):
            me = clean(W[kind].data.copy())
            me.transform(Matrix.Translation((s * TRACK_X, y, z)) @ Matrix.Rotation(0 if s > 0 else math.pi, 4, "Z"))
            bm.from_mesh(me)
            bpy.data.meshes.remove(me)
    return bm


def whole(half, *extra):
    """Both halves of a part (cut or not) and what only one side has."""
    bm = both(half, extra)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    # a beveled piece cut in the middle can leave a hair of a face
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return bm


def mirrored_outline(name, parts, pv, t, mat, coll):
    """outline() of the half-built solids, cut at x = 0 and mirrored."""
    o = outline(name, parts, V(), t, mat, coll)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=(0, 0, 0), plane_no=(-1, 0, 0), clear_outer=True)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("half")
    bm.to_mesh(me)
    me.transform(Matrix.Scale(-1, 4, X))
    me.flip_normals()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-7], context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    o.data.transform(Matrix.Translation(-pv))
    o.location = pv
    return o


# ---------------------------------------------------------------- checks
def check(ob):
    print("---- checks")
    bpy.context.view_layer.update()
    assert list(ob) == NAMES
    count = {n: tris(o) for n, o in ob.items()}
    for n, k in count.items():
        print(f"{n:26} {k:5}  pivot {tuple(round(c, 3) for c in ob[n].location)}")
        assert k < 8000, n
    body = sum(k for n, k in count.items() if n not in OUTLINES)
    print("body", body, "with outline", sum(count.values()))
    assert 14000 <= body <= 21000 and sum(count.values()) <= 27000, "budget"
    for n, o in ob.items():
        assert (o.location - pivot(n)).length < 1e-6 and o.scale == V((1, 1, 1)) and tuple(o.rotation_euler) == (0, 0, 0), (n, "transform")
        assert not o.modifiers and len(o.data.materials) == 1, n
        bm = bmesh.new()
        bm.from_mesh(o.data)
        assert all(len(f.verts) <= 4 for f in bm.faces), (n, "n-gon")
        assert all(f.calc_area() > 1e-8 for f in bm.faces), (n, "sliver")
        assert all(v.link_faces for v in bm.verts), (n, "loose vertex")
        k = len(bm.verts)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=5e-5)
        assert n in OUTLINES or len(bm.verts) == k, (n, "double vertices", k - len(bm.verts))
        bm.free()
    everything = [o for n, o in ob.items() if n not in OUTLINES]
    lo, hi = bounds(everything)
    tl, th = bounds([ob["Dozer_Tracks"]])
    bl, bh = bounds([ob[BLADE]])
    _, lamps = bounds([ob["Dozer_Lights_Neon_Beacon"]])
    _, deck = bounds([ob["Dozer_Chassis_Body"]])
    print(f"length {hi.y - lo.y:.2f}, without the blade {hi.y + 3.62:.2f}, width {hi.x - lo.x:.2f}, over the belts {th.x - tl.x:.2f}, belts {th.z:.2f} high, "
          f"lights {lamps.z:.2f}, antennas {hi.z:.2f}, ground {lo.z:.3f}; studs {(hi.y - lo.y) / STUD:.1f} x {(hi.x - lo.x) / STUD:.1f} x {lamps.z / STUD:.1f}")
    assert abs(hi.y - lo.y - 11.5) < 0.08 and abs(hi.x - lo.x - 6.4) < 0.02 and abs(th.x - tl.x - 4.6) < 0.02
    assert abs(th.z - 2.95) < 0.08 and abs(lamps.z - 5.8) < 0.1 and abs(lo.z) < 0.004 and abs(bh.x - 3.2) < 0.01
    assert all(abs(k) < 0.06 for k in (tl.x + th.x, tl.y + th.y)), "the origin is under the middle of the undercarriage"
    # the blade's pivot is the axis of the eye that the trunnion goes through
    eye = [p for p in world(ob[BLADE]) if 0.60 < p.y and abs(p.x) > 2.3]
    c = (max(p.z for p in eye) + min(p.z for p in eye)) / 2
    r = [(p.yz - PIVOT.yz).length for p in eye if abs(p.x) > 2.82]
    assert abs(c - PIVOT.z) < 0.02 and r and max(r) - min(r) < 0.01, ("eye", c, r)
    up, down = 0, 0
    fixed = {n: tree(ob[n]) for n in ("Dozer_Chassis_Body", "Dozer_Wheels", "Dozer_Tracks", "Dozer_Walkways_Rails", "Dozer_Cab", "Dozer_Details")}
    fixed["Dozer_TrackFrames"] = BVHTree.FromPolygons([p for p in world(ob["Dozer_TrackFrames"])], [list(p.vertices) for p in ob["Dozer_TrackFrames"].data.polygons
                                                      if abs((p.center).x) < 2.1])  # without the trunnion, which sits in the eye
    for a in range(-4, 15):
        t = tree(ob[BLADE], turn(PIVOT, -a, "X"))
        hit = {n: f.overlap(t) for n, f in fixed.items()}
        hit = {n: [tuple(round(x, 2) for x in ob[BLADE].matrix_world @ ob[BLADE].data.polygons[h[1]].center) for h in v[:3]] for n, v in hit.items() if v}
        if hit:
            print("blade at", a, "deg touches", hit)
            break
        up, down = max(up, a), min(down, a)
    print("motion: the blade is free from", down, "to", up, "deg")
    assert up >= 12 and down <= -4
    check_zfight(everything)


# ---------------------------------------------------------------- previews, export
VIEWS = (("34", (11.6, -16.6, 7.6), (0.1, -1.1, 2.2), 45), ("side", (27, -0.8, 3.2), (0, -0.8, 2.75), 58), ("front", (2.2, -23, 4.2), (0, 0, 2.6), 62),
         ("back", (-9.8, 14.6, 7.4), (0, 0.5, 2.3), 48), ("top", (0.01, -0.8, 29), (0, -0.8, 0), 55), ("ladder", (8.0, -9.6, 5.0), (1.5, -2.2, 2.7), 52),
         ("blade_back", (6.6, -0.6, 7.0), (0.6, -4.8, 1.8), 40), ("cab", (4.8, -7.2, 7.8), (0, -0.6, 4.6), 52), ("wheels", (7.4, -3.4, 1.9), (1.75, 0.2, 1.3), 34),
         ("label", (5.4, -5.6, 4.0), (1.0, -2.2, 3.0), 50), ("right", (-11.0, -13.5, 5.5), (0, -1.0, 2.4), 48))


def preview(objs, only=()):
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
    cam.data.clip_end = 300
    gm = bpy.data.meshes.new("Ground")
    gm.from_pydata([(-99, -99, 0), (99, -99, 0), (99, 99, 0), (-99, 99, 0)], [], [(0, 1, 2, 3)])
    gm.materials.append(material("Mat_Preview_Ground", col=hexc("#A9AD97")))
    rm = bpy.data.meshes.new("R15")  # a 1.7 m stand-in for an avatar (preview only)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, 0, 0.85)) @ Matrix.Diagonal((0.55, 0.3, 1.7, 1)))
    bm.to_mesh(rm)
    bm.free()
    rm.materials.append(material("Mat_Preview_R15", col=hexc("#4C86C8")))
    r15 = bpy.data.objects.new("R15", rm)
    r15.location = (3.9, -3.4, 0)
    for o in (sun, cam, bpy.data.objects.new("Ground", gm), r15):
        coll.objects.link(o)
    sc.camera = cam

    def shot(n, loc, at, lens):
        cam.location, cam.data.lens = loc, lens
        cam.rotation_euler = (V(at) - V(loc)).to_track_quat("-Z", "Y").to_euler()
        r15.hide_render = n not in ("34", "side", "front")
        sc.render.filepath = os.path.join(HERE, f"preview_{n}.png")
        bpy.ops.render.render(write_still=True)
    for v in VIEWS:
        if not only or v[0] in only:
            shot(*v)
    if not only or "pose" in only:  # the blade raised about its pivot
        save = {o: o.matrix_world.copy() for o in objs}
        for o in objs:
            if o.name in (BLADE, BLADE_O):
                o.matrix_world = turn(PIVOT, -10, "X") @ o.matrix_world
            if o.name == "Dozer_Hydraulics":
                o.hide_render = True
        shot("pose", (12.5, -13.0, 4.6), (0.3, -1.6, 2.4), 46)
        for o, m in save.items():
            o.matrix_world, o.hide_render = m, False
    for o in list(coll.objects):
        bpy.data.objects.remove(o)
    bpy.data.collections.remove(coll)


def export(objs, name="MegaDozer.fbx"):
    sc = bpy.context.scene
    select(objs)
    # "FBX Units Scale" with the file's unit at 1 cm: whether or not a reader applies the unit, 1 unit = 1 stud
    sc.unit_settings.scale_length = 0.01
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(HERE, name), use_selection=True, object_types={"MESH"}, global_scale=1 / STUD,
        apply_scale_options="FBX_SCALE_UNITS", bake_space_transform=True, mesh_smooth_type="FACE", use_triangles=True,
        path_mode="COPY", embed_textures=True, add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")
    sc.unit_settings.scale_length = 1.0


def export_game(ob, W, belt, coll, mm, mt):
    """MegaDozer_Game.fbx, what the game loads: the same, but each wheel once, about its hub (the game puts a copy at every
    station and turns it), and the belts apart, in PHASES: Roblox cannot scroll a mesh's texture, the game shows them in turn."""
    out = [o for n, o in ob.items() if n not in ("Dozer_Wheels", "Dozer_Tracks")]
    extra = []
    for kind, w in W.items():
        y, z = next((y, z) for k, y, z in stations() if k == kind)
        extra.append(finish(placed(w, [Matrix()]), f"Dozer_Wheel_{kind}", coll, mm, V((TRACK_X, y, z))))
    for k in range(PHASES):
        for s, side in ((1, "L"), (-1, "R")):
            P = Part("belt")
            megadozer_belt(P, k / PHASES)
            o = to_object(P, coll, [])
            bm = placed(o, [Matrix.Diagonal((s, 1, 1, 1))])
            bpy.data.objects.remove(o)
            extra.append(finish(bm, f"Dozer_Track_{side}{k}", coll, mt))
    bpy.context.view_layer.update()
    export(out + extra, "MegaDozer_Game.fbx")
    print("game FBX:", len(out) + len(extra), "meshes")
    json.dump({"wheels": [[k, *(round(c / STUD, 4) for c in (TRACK_X, z, y))] for k, y, z in stations()],
               "radius": {"sprocket": SPROCKET_R / STUD, "idler_f": FRONT_R / STUD, "idler_r": REAR_R / STUD, "roller": ROLLER_R / STUD, "carrier": CARRIER_R / STUD},
               "pitch": BELT["pitch"] / STUD}, open(os.path.join(HERE, "wheels.json"), "w"), indent=1)
    for o in extra:
        bpy.data.objects.remove(o)


def write_pivots(ob):
    """Roblox puts a MeshPart's own frame at its box centre: where every part goes and where its pivot is, in studs, in the
    axes of an Open Cloud import (Blender x, y, z -> -x, z, y)."""
    rb = lambda p: [round(c / STUD, 3) for c in (-p.x, p.z, p.y)]  # noqa: E731
    d = {}
    for n, o in ob.items():
        lo, hi = bounds([o])
        s = hi - lo
        d[n] = {"centre": rb((lo + hi) / 2), "size": [round(c / STUD, 3) for c in (s.x, s.z, s.y)], "pivot": rb(o.location),
                "pivot_from_centre": rb(o.location - (lo + hi) / 2), "moves": "pitch about X" if n in (BLADE, BLADE_O) else "fixed to the body"}
    json.dump(d, open(os.path.join(HERE, "pivots.json"), "w"), indent=1)


def check_fbx(ob, names, name="MegaDozer.fbx"):
    old, before = bpy.context.scene, set(bpy.data.objects)
    tmp = bpy.data.scenes.new("FbxCheck")
    tmp.unit_settings.scale_length = 0.01
    if bpy.context.window:
        bpy.context.window.scene = tmp
    with bpy.context.temp_override(scene=tmp, view_layer=tmp.view_layers[0]):
        bpy.ops.import_scene.fbx(filepath=os.path.join(HERE, name))
    tmp.view_layers[0].update()
    new = {o.name.split(".")[0]: o for o in bpy.data.objects if o not in before}
    assert set(new) == set(names), sorted(new)
    for n, o in new.items():
        assert tris(o) == tris(ob[n]), n
        assert all(len(p.vertices) == 3 for p in o.data.polygons), (n, "not triangulated")
        assert (o.matrix_world.translation - pivot(n) / STUD).length < 0.01, (n, "pivot", o.matrix_world.translation, pivot(n) / STUD)
        # wound the same way as here
        a = sum(p.normal.dot(p.center) * p.area for p in o.data.polygons)
        b = sum(p.normal.dot(p.center) * p.area for p in ob[n].data.polygons)
        assert (a > 0) == (b > 0), (n, "flipped")
    co = [o.matrix_world @ v.co for n, o in new.items() if n not in OUTLINES for v in o.data.vertices]
    size = [max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)]
    print("FBX: studs (x, y, z)", [round(s, 2) for s in size], "tris", sum(tris(o) for o in new.values()))
    assert abs(size[1] - 11.5 / STUD) < 0.4 and sum(c.y for c in co) / len(co) < 2
    raw = open(os.path.join(HERE, name), "rb").read()
    assert raw.count(b"\x89PNG\r\n\x1a\n") == 3, ("embedded textures", raw.count(b"\x89PNG\r\n\x1a\n"))
    if bpy.context.window:
        bpy.context.window.scene = old
    for o in new.values():
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    bpy.data.scenes.remove(tmp)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = "METRIC", 1.0
    coll = bpy.data.collections.new("MegaDozer_Comic_Roblox")
    sc.collection.children.link(coll)
    work = bpy.data.collections.new("Work")  # the halves that are painted
    sc.collection.children.link(work)
    P, O, wh = build()
    half = {k: to_object(p, work, []) for k, p in P.items()}
    only = {k: to_object(p, work, []) for k, p in O.items()}
    W = {k: to_object(p, work, []) for k, p in wh.items()}
    for i, w in enumerate(W.values()):
        w.location = (0, 3 * i, -60)  # out of the machine's shade
    bpy.context.view_layer.update()
    # occluders: everything else that stands there
    twins = [mirrored_copy(half[k], work) for k in ("Body", "Frames", "Cab", "Blade", "Hydraulics", "Walk", "Details", "Tracks")]
    ws = bpy.data.meshes.new("wheels_shade")
    b = placed_wheels(W)
    b.to_mesh(ws)
    b.free()
    shade = bpy.data.objects.new("wheels_shade", ws)
    work.objects.link(shade)
    bpy.context.view_layer.update()
    still = [half[k] for k in ("Body", "Frames", "Cab", "Blade", "Hydraulics", "Walk", "Details", "Tracks")] + [only["Walk"], only["Details"]]
    bvh = BVHTree.FromPolygons(*joined(still + twins))
    occl = still + twins + [shade]

    body = [half["Body"], half["Frames"], half["Cab"], only["Body"], only["Glass"]]
    unwrap(body, {"Body_Only": 1.7, "Glass_Only": 0.75, "Frames": 0.9, "Cab": 0.95}, bvh)
    img_b = save_image(os.path.join(HERE, "Tex_Dozer_BodyCab.png"),
                       paint_atlas(body, bake_ao(body[:4], [o for o in occl if o not in body], "AO_Body", (0.09, 0.85)), paint_body, text_mask("MEGA-X1"),
                                   skip=(T_GRILLE, T_LOUVRE, T_FAN)))
    metal = [half["Blade"], half["Hydraulics"], half["Walk"], half["Details"], only["Walk"], only["Details"]] + list(W.values())
    unwrap(metal, {"Walk": 0.72, "Walk_Only": 0.72, "Details": 0.85, "Details_Only": 0.9, "Hydraulics": 0.9, "Blade": 1.12, "w_sprocket": 1.25, "w_idler_f": 1.15, "w_idler_r": 1.1,
                   "w_roller": 1.2, "w_carrier": 1.0}, bvh)
    img_m = save_image(os.path.join(HERE, "Tex_Dozer_BladeMetal.png"),
                       paint_atlas(metal, bake_ao(metal, [o for o in occl if o not in metal and o is not shade], "AO_Metal", (0.09, 0.85)), paint_metal,
                                   skip=(T_EDGE, T_GRATE, T_STEP)))
    img_t = save_image(os.path.join(HERE, "Tex_Dozer_Tracks.png"), tracks_texture())

    mb, mm, mt = material("Mat_Dozer_BodyCab", img=img_b), material("Mat_Dozer_BladeMetal", img=img_m), material("Mat_Dozer_Tracks", img=img_t)
    mg = material("Mat_Dozer_Glass", img=img_b)
    nt = mg.node_tree
    tex, bsdf = (next(n for n in nt.nodes if n.type == t) for t in ("TEX_IMAGE", "BSDF_PRINCIPLED"))
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    mg.surface_render_method = "BLENDED"
    ink = material("Mat_Comic_Outline", col=OUTLINE)
    ob = {BODY_O: mirrored_outline(BODY_O, [P[k] for k in ("Body", "Frames", "Cab")], V(), 0.038, ink, coll),
          BLADE_O: mirrored_outline(BLADE_O, [P["Blade"]], PIVOT, 0.038, ink, coll)}
    for n, k, ex, m in (("Dozer_Chassis_Body", "Body", [only["Body"]], mb), ("Dozer_TrackFrames", "Frames", [], mb), ("Dozer_Cab", "Cab", [], mb), (BLADE, "Blade", [], mm),
                        ("Dozer_Hydraulics", "Hydraulics", [], mm), ("Dozer_Walkways_Rails", "Walk", [only["Walk"]], mm), ("Dozer_Details", "Details", [only["Details"]], mm),
                        ("Dozer_Tracks", "Tracks", [], mt), ("Dozer_Lights_Neon", "Lights", [], material("Mat_WorkLight_Neon", col=WHITE_LIGHT, emit=1.0)),
                        ("Dozer_Lights_Neon_Beacon", "Beacon", [], material("Mat_Beacon_Orange", col=AMBER, emit=1.0))):
        ob[n] = finish(whole(half[k], *ex), n, coll, m, pivot(n))
    ob["Dozer_Wheels"] = finish(placed_wheels(W), "Dozer_Wheels", coll, mm)
    bm = bmesh.new()
    bm.from_mesh(clean(only["Glass"].data))
    ob["Dozer_Glass"] = finish(bm, "Dozer_Glass", coll, mg)
    ob = {n: ob[n] for n in NAMES}
    if "draft" not in args:
        export_game(ob, W, P["Tracks"], coll, mm, mt)
    for o in list(work.objects):
        bpy.data.objects.remove(o)
    bpy.data.collections.remove(work)
    bpy.context.view_layer.update()
    preview(list(ob.values()), [a for a in args if a != "draft"])
    if "draft" in args:
        print({n: tris(o) for n, o in ob.items()}, sum(tris(o) for n, o in ob.items() if n not in OUTLINES))
        return
    check(ob)
    export(list(ob.values()))
    check_fbx(ob, NAMES)
    write_pivots(ob)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "megadozer.blend"), compress=True)
    print("DONE")


if __name__ == "__main__":
    main()
