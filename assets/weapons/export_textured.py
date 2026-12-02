# The textured weapons (railgun, grenade launcher, extinguisher): their .blend -> upload/<Name>.fbx, one mesh
# per MeshPart client/WeaponMeshes UPLOADED builds: <Name> (everything that does not move, joined) and
# its pieces (the drum, the neon core). Roblox recentres a mesh on its bounding box, so each gets two 1 mm
# specks that make the box symmetric about its origin: the MeshPart's CFrame is then the grip (a piece:
# its own pivot). Prints the numbers UPLOADED needs (studs, Roblox axes). Headless:
#   blender -b --factory-startup -P assets/weapons/export_textured.py [-- Name ...]
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "upload")
STUD = 0.28
# folder, .blend, grip (None: the body's origin), pieces {object: piece name}[, options]
# options: texture (in place of the body's); pack (the weapon is every mesh in the body's collection, a piece takes its
# children along, *_Outline faces are inked); scale (to the old model's size in client/WeaponMeshes)
RAY_PIECES = {"RayGun_Energy_Neon": "Lens", "RayGun_PowerRing_Neon": "Ring", "RayGun_Core_Neon": "Core"}
WEAPONS = {
    "Railgun": ("railgun/railgun.blend", "Railgun_Body", {"Railgun_Laser_Core": "Core"}),
    "GrenadeLauncher": ("grenade_launcher/grenade_launcher.blend", "Launcher_Body", {"Launcher_Drum": "Drum"}),
    "Extinguisher": ("extinguisher/extinguisher.blend", "Extinguisher_Body", {}),
    "Binoculars": ("binoculars/binoculars.blend", "Binoculars_Body", {}),
    "NailGun": ("../nailgun/nail_gun.blend", "NailGun_Main", {}),
    # one model, two textures (assets/raygun/ray_gun.py PALETTES); the glow's colours are set in UPLOADED
    "ShrinkRay": ("../raygun/ray_gun.blend", "RayGun_Body", RAY_PIECES, {"texture": "../raygun/Tex_RayGun_Blue.png"}),
    "GrowRay": ("../raygun/ray_gun.blend", "RayGun_Body", RAY_PIECES, {"texture": "../raygun/Tex_RayGun_Red.png"}),
    # the glow is one piece, recoloured to the rift fired last (client/Rifts); the glass a see-through piece
    "RiftGun": ("../riftgun/rift_gun.blend", "RiftGun_Body", {"RiftGun_Energy_Neon": "Glow", "RiftGun_CoreGlass": "Glass"}),
    # the comic packs (assets/firearms, melee, specials) in place of the old weapons; the moving pieces client/Inspect poses
    **{name: ("../firearms/Comic_Weapons_Pack_Roblox.blend", body, pieces, {"pack": True, "scale": k}) for name, body, pieces, k in (
        ("Handgun", "G45_Frame", {"G45_Slide": "Slide", "G45_Mag": "Mag"}, 2.0),
        ("Rifle", "AK_Body", {}, 1.19),
        ("Revolver", "Rev_Frame", {"Rev_Cylinder": "Cylinder"}, 1.28),
        ("Shotgun", "Shotgun_Body", {"Shotgun_Pump": "Pump"}, 1.0),
        ("Sniper", "Sniper_Body", {}, 1.18))},
    **{name: ("../melee/Comic_MeleeWeapons_Pack_Roblox.blend", body, {}, {"pack": True, "scale": k}) for name, body, k in (
        ("Axe", "FireAxe_Main", 0.92), ("Bat", "BaseballBat_Main", 1.1), ("Spear", "BronzeSpear_Main", 0.7), ("Katana", "Katana_Main", 1.13))},
    **{name: ("../specials/Comic_SpecialWeapons_Pack_Roblox.blend", body, pieces, {"pack": True, "scale": k}) for name, body, pieces, k in (
        ("Bow", "Bow_Body", {}, 0.75),
        ("Harpoon", "Grappler_Body", {}, 1.5),
        ("Boilgun", "WaterGun_Body", {"WaterGun_Tank": "Tank"}, 1.45),  # the tank: untextured, see-through in UPLOADED
        ("Frostgun", "FreezeRay_Body", {}, 1.1))},
    # the comic horseshoe magnet (assets/magnet): origin at the bend's bottom, poles up
    "Magnet": ("../magnet/Magnet_Comic_Roblox.blend", "Magnet_Main", {}, {"pack": True}),
}
INK_UV = (0.993, 0.993)


def rbx(p):  # Blender (faces -Y, up +Z) -> Roblox (faces -Z, up +Y), studs
    return tuple(round(c / STUD, 3) for c in (p.x, p.z, p.y))


def centred(obj, name, origin, scale=1.0):
    """A copy of obj's world mesh about `origin`, scaled, with the specks; returns it and its true lo, hi."""
    bm = bmesh.new()
    uvname = obj[0].data.uv_layers.active.name
    for o in obj:
        me = o.data.copy()
        me.transform(Matrix.Scale(scale, 4) @ Matrix.Translation(-origin) @ o.matrix_world)
        if o.matrix_world.determinant() < 0:
            me.flip_normals()
        if o.data.materials and o.data.materials[0].name.startswith("Mat_Outline"):  # the black shell: ink from the atlas
            layer = me.uv_layers.get(uvname) or me.uv_layers.new(name=uvname)
            for d in layer.data:
                d.uv = INK_UV
        bm.from_mesh(me)
    for f in bm.faces:
        f.material_index = 0
    cos = [v.co for v in bm.verts]
    lo = V([min(c[i] for c in cos) for i in range(3)])
    hi = V([max(c[i] for c in cos) for i in range(3)])
    ext = V([max(-lo[i], hi[i]) for i in range(3)])
    uv = bm.loops.layers.uv.verify()
    for s in (1, -1):
        c = ext * s
        f = bm.faces.new([bm.verts.new(c - V(d) * s) for d in ((0, 0, 0), (0.001, 0, 0), (0, 0.001, 0.001))])
        for loop in f.loops:
            loop[uv].uv = INK_UV
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(obj[0].data.materials[0])
    out = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(out)
    out.location = origin
    return out, lo, hi


os.makedirs(OUT, exist_ok=True)
for name, (path, body, pieces, *opts) in WEAPONS.items():
    if "--" in sys.argv and name not in sys.argv[sys.argv.index("--"):]:
        continue
    opts = opts[0] if opts else {}
    k = opts.get("scale", 1.0)
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, path))
    if opts.get("texture"):
        img = bpy.data.images.load(os.path.join(HERE, opts["texture"]))
        for n in bpy.data.objects[body].data.materials[0].node_tree.nodes:
            if n.type == "TEX_IMAGE":
                n.image = img
    if opts.get("pack"):
        meshes = [o for o in bpy.data.objects[body].users_collection[0].objects if o.type == "MESH"]
    else:
        meshes = [o for o in bpy.data.objects if o.type == "MESH" and (o.name == body or o.parent and o.parent.name == body)]
    owner = {o.name: o.name if o.name in pieces else o.parent.name if o.parent and o.parent.name in pieces else body for o in meshes}
    grip = bpy.data.objects[body].matrix_world.translation.copy()
    made, lo, hi = centred([bpy.data.objects[body]] + [o for o in meshes if o.name != body and owner[o.name] == body], name, grip, k)
    print("UPLOADED", name, "lo", rbx(V((lo.x, lo.y, lo.z))), "hi", rbx(hi), "tris", sum(len(p.vertices) - 2 for p in made.data.polygons))
    objs = [made]
    for obj, piece in pieces.items():
        o = bpy.data.objects[obj]
        p, plo, phi = centred([o] + [c for c in meshes if c is not o and owner[c.name] == obj], f"{name}_{piece}", o.matrix_world.translation.copy(), k)
        print("   piece", piece, "at", rbx((o.matrix_world.translation - grip) * k), [m.name for m in o.data.materials])
        objs.append(p)
    for e in bpy.data.objects:
        if e.type == "EMPTY":
            print("   ref", e.name, rbx((e.matrix_world.translation - grip) * k))
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(OUT, name + ".fbx"), use_selection=True, object_types={"MESH"},
        use_mesh_modifiers=True, mesh_smooth_type="OFF", use_triangles=True, path_mode="COPY",
        embed_textures=True, add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y",
        global_scale=1 / 28)  # 1 stud = 0.28 m (assets/bike)
