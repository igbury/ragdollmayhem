# Comic (cel-shaded) red sports coupe for Roblox, no badges: builds (red_coupe_model.py), paints (red_coupe_paint.py),
# checks, renders and exports.
#   blender -b --factory-startup -P assets/redcoupe/red_coupe.py [-- draft]
# Writes next to this file: RedCoupe.fbx (textures embedded), Tex_Coupe_Body.png and Tex_Coupe_Details.png (1024),
# Tex_Coupe_Glass.png (512, alpha), pivots.json (studs), red_coupe.blend, preview_*.png.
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
from red_coupe_paint import *  # noqa: E402,F403  (brings red_coupe_model along)
from k2pl import bounds, check_zfight, joined, world  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
WHEELS = {"Wheel_FL": (1, FA), "Wheel_FR": (-1, FA), "Wheel_RL": (1, RA), "Wheel_RR": (-1, RA)}  # Blender's +X is the car's left
LIGHTS = {"Car_Lights_Front": ("#FFF4D6", 1.0), "Car_Lights_Rear": ("#FF2B22", 1.0), "Car_SideMarkers": ("#FF9D1E", 1.0)}
NAMES = ["Car_Body", "Car_Trim_Vents", "Car_Glass", "Car_Lights_Front", "Car_Lights_Rear", "Car_SideMarkers", "Car_Interior_Simple",
         "Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR", "Car_Calipers", "Car_Outline"]


def pivot(n):
    if n not in WHEELS:
        return V()
    s, y = WHEELS[n]
    return V((s * (TRACK_F if y < 0 else TRACK_R), y, ZC))


def clean(me):
    for a in ("custom_normal", "sharp_edge", "sharp_face"):
        if a in me.attributes:
            me.attributes.remove(me.attributes[a])
    return me


def finish(bm, name, coll, mat, at=V()):
    """A finished object out of bm: triangulation-safe, auto smooth 38 degrees, weighted normals."""
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for a in ("Mat", "Tag", "Chamfer", "Solid"):
        if a in me.attributes:
            me.attributes.remove(me.attributes[a])
    ob = bpy.data.objects.new(name, me)
    ob.location = at
    coll.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(38))
    me.materials.append(mat)
    select([ob])
    ob.modifiers.new("WN", "WEIGHTED_NORMAL").keep_sharp = True
    bpy.ops.object.modifier_apply(modifier="WN")
    return ob


def both(half, extra=()):
    """Half a mesh and its mirror image, welded along x = 0 (same texels on both sides)."""
    me = clean(half.data.copy())
    bm = bmesh.new()
    bm.from_mesh(me)
    me.transform(Matrix.Scale(-1, 4, X))
    me.flip_normals()
    bm.from_mesh(me)
    for o in extra:
        m2 = clean(o.data.copy())
        bm.from_mesh(m2)
        bpy.data.meshes.remove(m2)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(abs(v.co.x) < 1e-4 for v in f.verts)], context="FACES")  # the halves' inner walls
    bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if abs(v.co.x) < 1e-4], dist=1e-4)
    bpy.data.meshes.remove(me)
    return bm


def placed(ob, moves):
    bm = bmesh.new()
    for M in moves:
        me = clean(ob.data.copy())
        me.transform(M)
        if M.determinant() < 0:
            me.flip_normals()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    return bm


def mirrored_copy(o, coll):
    me = o.data.copy()
    me.transform(Matrix.Scale(-1, 4, X))
    me.flip_normals()
    c = bpy.data.objects.new(o.name + "_twin", me)
    coll.objects.link(c)
    return c


# ---------------------------------------------------------------- checks
def check(ob):
    print("---- checks")
    bpy.context.view_layer.update()
    assert list(ob) == NAMES
    count = {n: tris(o) for n, o in ob.items()}
    for n, k in count.items():
        print(f"{n:22} {k:5}  pivot {tuple(round(c, 3) for c in ob[n].location)}")
        assert k < 8000, n
    body = sum(k for n, k in count.items() if n != "Car_Outline")
    print("car", body, "with outline", sum(count.values()))
    assert 8000 <= body <= 13000 and sum(count.values()) <= 17000, "budget"
    for n, o in ob.items():
        assert (o.location - pivot(n)).length < 1e-6 and o.scale == V((1, 1, 1)) and tuple(o.rotation_euler) == (0, 0, 0), (n, "transform")
        assert not o.modifiers, (n, "modifier")
        assert len(o.data.materials) == 1, (n, "materials")
        bm = bmesh.new()
        bm.from_mesh(o.data)
        assert all(len(f.verts) <= 4 for f in bm.faces), (n, "n-gon")
        assert all(f.calc_area() > 1e-8 for f in bm.faces), (n, "sliver")
        assert all(v.link_faces for v in bm.verts), (n, "loose vertex")
        if n != "Car_Outline":
            k = len(bm.verts)
            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=5e-5)
            assert len(bm.verts) == k, (n, "double vertices", k - len(bm.verts))
        bm.free()
    assert 600 <= count["Car_Interior_Simple"] <= 900, "interior"
    # size: the shell is 4.55 x 1.92 x 1.24 m (mirrors stand out), tyres on the ground
    shell = [ob[n] for n in NAMES[:6]]
    lo, hi = bounds(shell)
    wide = max(abs(p.x) for o in shell for p in world(o) if p.z < 0.90)
    glo, _ = bounds([ob[n] for n in WHEELS])
    print(f"length {hi.y - lo.y:.3f}, width {2 * wide:.3f} (mirrors {hi.x - lo.x:.3f}), height {hi.z:.3f}, ground {glo.z:.4f}, clearance {lo.z:.3f}; "
          f"studs {(hi.y - lo.y) / STUD:.2f} x {2 * wide / STUD:.2f} x {hi.z / STUD:.2f}")
    assert abs(hi.y - lo.y - 4.55) < 0.01 and abs(2 * wide - 1.92) < 0.01 and abs(hi.z - 1.24) < 0.01 and abs(glo.z) < 0.002
    assert abs(hi.y + lo.y) < 0.01 and abs(RA - FA - 2.72) < 1e-6
    # every wheel's pivot lies on its axle: the tyre is round about it
    for n in WHEELS:
        r = [v.co.yz.length for v in ob[n].data.vertices]
        assert abs(max(r) - R) < 1e-4 and abs(2 * R - 0.69) < 0.02, n
        b = [v.co for v in ob[n].data.vertices if v.co.yz.length > R - 1e-4]
        assert (sum(b, V()) / len(b)).yz.length < 1e-4, (n, "off centre")
        assert abs(max(v.co.x for v in ob[n].data.vertices) - min(v.co.x for v in ob[n].data.vertices) - (0.27 if WHEELS[n][1] < 0 else 0.31)) < 1e-3
    # the car's nose is at -Y: the headlights are there, the tail lamps at +Y; the steering wheel is on the left
    assert all(p.y < -1.4 for p in world(ob["Car_Lights_Front"])) and all(p.y > 1.6 for p in world(ob["Car_Lights_Rear"]))
    check_motion(ob)
    check_zfight([o for n, o in ob.items() if n != "Car_Outline"])


def check_motion(ob):
    """A wheel turns without touching its caliper or the car."""
    still = BVHTree.FromPolygons(*joined([ob[n] for n in ("Car_Body", "Car_Trim_Vents", "Car_Calipers", "Car_SideMarkers")]))
    for n in WHEELS:
        for a in range(0, 72, 6):
            M = ob[n].matrix_world @ Matrix.Rotation(math.radians(a), 4, "X")
            vs = ob[n].data.vertices
            polys = [list(p.vertices) for p in ob[n].data.polygons]
            disc = [all(vs[i].co.yz.length < 0.2005 and abs(vs[i].co.x) < 0.05 for i in f) and all(vs[i].co.yz.length > 0.059 for i in f)
                    and max(vs[i].co.x for i in f) - min(vs[i].co.x for i in f) < 0.025 for f in polys]  # runs inside the caliper, as it should
            polys = [f for f, d in zip(polys, disc) if not d]
            t = BVHTree.FromPolygons([M @ v.co for v in vs], polys)
            hit = still.overlap(t)
            assert not hit, (n, "touches the car at", a, [tuple(round(c, 3) for c in M @ vs[polys[h[1]][0]].co) for h in hit[:4]])
    print("motion: wheels turn freely")


# ---------------------------------------------------------------- previews, export
VIEWS = (("34", (4.0, -5.3, 1.9), (0.05, -0.1, 0.55), 48), ("side", (10, 0, 1.0), (0, 0, 0.62), 72), ("front", (0, -8.5, 1.15), (-0.35, 0, 0.66), 66),
         ("back", (-3.7, 5.2, 2.0), (0, 0.2, 0.55), 48), ("rear", (0, 8.5, 1.15), (0, 0, 0.62), 85), ("top", (0.01, 0, 11), (0, 0, 0), 72),
         ("nose", (1.9, -4.0, 1.25), (0.42, -1.75, 0.52), 52), ("tail", (2.2, 4.3, 1.4), (0.35, 1.8, 0.62), 48), ("wheel", (2.9, -2.3, 0.7), (0.85, -1.2, 0.5), 58),
         ("cabin", (1.75, -2.1, 2.3), (0.1, 0.1, 0.85), 50))


def preview(only=None):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    w = bpy.data.worlds.new("Preview")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.74, 0.80, 0.88, 1), 0.85
    coll = bpy.data.collections.new("Preview")
    sc.collection.children.link(coll)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.rotation_euler = 1.6, (math.radians(38), 0, math.radians(38))
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    gm = bpy.data.meshes.new("Ground")
    gm.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)])
    gm.materials.append(material("Mat_Preview_Ground", col=hexc("#9A9C98")))
    rm = bpy.data.meshes.new("R15")  # a 1.7 m stand-in for an avatar (preview only)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, 0, 0.85)) @ Matrix.Diagonal((0.55, 0.3, 1.7, 1)))
    bm.to_mesh(rm)
    bm.free()
    rm.materials.append(material("Mat_Preview_R15", col=hexc("#E0A050")))
    r15 = bpy.data.objects.new("R15", rm)
    r15.location = (-1.6, -0.2, 0)
    for o in (sun, cam, bpy.data.objects.new("Ground", gm), r15):
        coll.objects.link(o)
    sc.camera = cam
    for n, loc, at, lens in VIEWS:
        if only and n not in only:
            continue
        cam.location, cam.data.lens = loc, lens
        cam.rotation_euler = (V(at) - V(loc)).to_track_quat("-Z", "Y").to_euler()
        r15.hide_render = n not in ("front",)
        sc.render.filepath = os.path.join(HERE, f"preview_{n}.png")
        bpy.ops.render.render(write_still=True)
    for o in list(coll.objects):
        bpy.data.objects.remove(o)
    bpy.data.collections.remove(coll)


def export(objs):
    sc = bpy.context.scene
    select(objs)
    # "FBX Units Scale" with the file's unit at 1 cm: whether or not a reader applies the unit, 1 unit = 1 stud
    sc.unit_settings.scale_length = 0.01
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(HERE, "RedCoupe.fbx"), use_selection=True, object_types={"MESH"}, global_scale=1 / STUD,
        apply_scale_options="FBX_SCALE_UNITS", bake_space_transform=True, mesh_smooth_type="FACE", use_triangles=True,
        path_mode="COPY", embed_textures=True, add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")
    sc.unit_settings.scale_length = 1.0


def write_pivots(ob):
    """Roblox puts a MeshPart's own frame at its box centre: where every part goes and where its pivot is, in studs, in the
    axes of an Open Cloud import (Blender x, y, z -> -x, z, y)."""
    rb = lambda p: [round(c / STUD, 3) for c in (-p.x, p.z, p.y)]  # noqa: E731
    d = {}
    for n, o in ob.items():
        lo, hi = bounds([o])
        s = hi - lo
        d[n] = {"centre": rb((lo + hi) / 2), "size": [round(c / STUD, 3) for c in (s.x, s.z, s.y)], "pivot": rb(o.location),
                "pivot_from_centre": rb(o.location - (lo + hi) / 2), "moves": "turns about X" if n in WHEELS else "fixed to the body"}
    json.dump(d, open(os.path.join(HERE, "pivots.json"), "w"), indent=1)


def check_fbx(ob):
    old, before = bpy.context.scene, set(bpy.data.objects)
    tmp = bpy.data.scenes.new("FbxCheck")
    tmp.unit_settings.scale_length = 0.01
    if bpy.context.window:
        bpy.context.window.scene = tmp
    with bpy.context.temp_override(scene=tmp, view_layer=tmp.view_layers[0]):
        bpy.ops.import_scene.fbx(filepath=os.path.join(HERE, "RedCoupe.fbx"))
    tmp.view_layers[0].update()
    new = {o.name.split(".")[0]: o for o in bpy.data.objects if o not in before}
    assert set(new) == set(NAMES), sorted(new)
    for n, o in new.items():
        assert tris(o) == tris(ob[n]), n
        assert all(len(p.vertices) == 3 for p in o.data.polygons), (n, "not triangulated")
        assert (o.matrix_world.translation - pivot(n) / STUD).length < 0.01, (n, "pivot", o.matrix_world.translation, pivot(n) / STUD)
    co = [o.matrix_world @ v.co for n, o in new.items() if n != "Car_Outline" for v in o.data.vertices]
    size = [max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)]
    print("FBX: studs (x, y, z)", [round(s, 2) for s in size], "tris", sum(tris(o) for o in new.values()))
    assert abs(size[1] - 4.55 / STUD) < 0.1
    raw = open(os.path.join(HERE, "RedCoupe.fbx"), "rb").read()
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
    coll = bpy.data.collections.new("RedCoupe_Comic_Roblox")
    sc.collection.children.link(coll)
    work = bpy.data.collections.new("Work")  # the halves that are painted
    sc.collection.children.link(work)
    S, P, wheel_, caliper_ = build()
    half = {k: to_object(p, work, []) for k, p in P.items()}
    wh, cal = to_object(wheel_, work, []), to_object(caliper_, work, [])
    wh.location, cal.location = (0, 0, -60), (0, 3, -60)  # out of the car's shade
    bpy.context.view_layer.update()

    normals = Normals(S)
    normals.give(half["Body"].data)
    # body atlas
    def region(p):
        a, b = (-0.95, 0.95) if abs(p.normal.x) > 0.6 else (-0.60, 0.80)
        return (p.center.y > a) + (p.center.y > b)
    unwrap([half["Body"]], {}, region)
    twins = [mirrored_copy(half[k], work) for k in ("Body", "Trim", "Interior")]
    img_b = save_image(os.path.join(HERE, "Tex_Coupe_Body.png"),
                       paint_atlas([half["Body"]], bake_ao([half["Body"]], twins + [half["Trim"]], "AO_Body"), paint_body(S), ink=0.011, turn=0.80, hollow=1.0))
    # details atlas
    det = [half["Trim"], wh, cal, half["Interior"], half["Steer"]]
    unwrap(det, {"w_wheel": 1.75, "w_caliper": 1.6, "Car_Interior_Simple": 0.55, "w_steer": 0.8})
    img_d = save_image(os.path.join(HERE, "Tex_Coupe_Details.png"),
                       paint_atlas(det, bake_ao(det, twins + [half["Body"]], "AO_Details"), paint_details, ink=0.006, pale=0.0055,
                                   skip=(T_GRILLE, T_DISC, T_TREAD, T_SIDEWALL, T_HUB)))
    # glass: both halves have their own texels, so that the streaks run one way
    bm = both(half["Glass"])
    me = bpy.data.meshes.new("Car_Glass")
    bm.to_mesh(me)
    bm.free()
    glass = bpy.data.objects.new("Car_Glass", me)
    work.objects.link(glass)
    half["Glass"].name, glass.name = "Car_Glass_half", "Car_Glass"
    unwrap([glass], {})
    img_g = save_image(os.path.join(HERE, "Tex_Coupe_Glass.png"), paint_glass([glass]))

    mb, md = material("Mat_Coupe_Body", img=img_b), material("Mat_Coupe_Details", img=img_d)
    mg = material("Mat_Coupe_Glass", img=img_g)
    nt = mg.node_tree
    tex, bsdf = (next(n for n in nt.nodes if n.type == t) for t in ("TEX_IMAGE", "BSDF_PRINCIPLED"))
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    mg.surface_render_method = "BLENDED"
    ink = material("Mat_Comic_Outline", col=INK)
    for o in [*half.values(), glass, wh, cal]:  # the builder's names are for the finished objects
        o.name = "half_" + o.name
    ob = {"Car_Body": finish(both(half["Body"]), "Car_Body", coll, mb),
          "Car_Trim_Vents": finish(both(half["Trim"]), "Car_Trim_Vents", coll, md)}
    bm = bmesh.new()
    bm.from_mesh(clean(glass.data))
    ob["Car_Glass"] = finish(bm, "Car_Glass", coll, mg)
    for k, n in (("Front", "Car_Lights_Front"), ("Rear", "Car_Lights_Rear"), ("Marker", "Car_SideMarkers")):
        ob[n] = finish(both(half[k]), n, coll, material("Mat_" + n, col=hexc(LIGHTS[n][0]), emit=LIGHTS[n][1]))
    normals.give(ob["Car_Body"].data)
    ob["Car_Interior_Simple"] = finish(both(half["Interior"], [half["Steer"]]), "Car_Interior_Simple", coll, md)
    for n, (s, y) in WHEELS.items():
        bm = placed(wh, [Matrix()])
        if y > 0:  # the rear tyre is wider, inwards
            for v in bm.verts:
                v.co.x -= (WHEEL_W_R - WHEEL_W) * (v.co.x < -0.06)
        mid = (max(v.co.x for v in bm.verts) + min(v.co.x for v in bm.verts)) / 2 if y > 0 else 0
        bmesh.ops.translate(bm, vec=(-mid, 0, 0), verts=bm.verts[:])  # the pivot in the wheel's very middle
        if s < 0:
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi, 3, "Z"), verts=bm.verts[:])
        ob[n] = finish(bm, n, coll, md, pivot(n))
    moves = []
    for n, (s, y) in WHEELS.items():
        shift = 0.0 if y < 0 else (WHEEL_W_R - WHEEL_W) / 2
        M = Matrix.Translation(pivot(n)) @ Matrix.Diagonal((s, 1, 1, 1)) @ Matrix.Translation((shift, 0, 0))
        moves.append(M @ Matrix.Rotation(math.pi if y > 0 else 0, 4, "X"))  # front ones behind the axle, rear ones ahead of it
    ob["Car_Calipers"] = finish(placed(cal, moves), "Car_Calipers", coll, md)
    ob["Car_Outline"] = finish(hull(S, P["Body"]), "Car_Outline", coll, ink)
    for o in list(work.objects):
        bpy.data.objects.remove(o)
    bpy.data.collections.remove(work)
    bpy.context.view_layer.update()
    preview([a for a in args if a != "draft"])
    if "draft" in args:
        print({n: tris(o) for n, o in ob.items()}, sum(tris(o) for n, o in ob.items() if n != "Car_Outline"))
        return
    check(ob)
    export(list(ob.values()))
    check_fbx(ob)
    write_pivots(ob)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "red_coupe.blend"), compress=True)
    print("DONE")


if __name__ == "__main__":
    main()
