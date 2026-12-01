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
# folder, .blend, grip (None: the body's origin), pieces {object: piece name}
WEAPONS = {
    "Railgun": ("railgun/railgun.blend", "Railgun_Body", {"Railgun_Laser_Core": "Core"}),
    "GrenadeLauncher": ("grenade_launcher/grenade_launcher.blend", "Launcher_Body", {"Launcher_Drum": "Drum"}),
    "Extinguisher": ("extinguisher/extinguisher.blend", "Extinguisher_Body", {}),
    "Binoculars": ("binoculars/binoculars.blend", "Binoculars_Body", {}),
    "NailGun": ("../nailgun/nail_gun.blend", "NailGun_Main", {}),
}
INK_UV = (0.993, 0.993)


def rbx(p):  # Blender (faces -Y, up +Z) -> Roblox (faces -Z, up +Y), studs
    return tuple(round(c / STUD, 3) for c in (p.x, p.z, p.y))


def centred(obj, name, origin):
    """A copy of obj's world mesh about `origin`, with the specks; returns it and its true lo, hi."""
    bm = bmesh.new()
    for o in obj:
        me = o.data.copy()
        me.transform(Matrix.Translation(-origin) @ o.matrix_world)
        if o.matrix_world.determinant() < 0:
            me.flip_normals()
        bm.from_mesh(me)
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
for name, (path, body, pieces) in WEAPONS.items():
    if "--" in sys.argv and name not in sys.argv[sys.argv.index("--"):]:
        continue
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, path))
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and (o.name == body or o.parent and o.parent.name == body)]
    grip = bpy.data.objects[body].matrix_world.translation.copy()
    made, lo, hi = centred([bpy.data.objects[body]] + [o for o in meshes if o.name != body and o.name not in pieces], name, grip)
    print("UPLOADED", name, "lo", rbx(V((lo.x, lo.y, lo.z))), "hi", rbx(hi), "tris", sum(len(p.vertices) - 2 for p in made.data.polygons))
    objs = [made]
    for obj, piece in pieces.items():
        o = bpy.data.objects[obj]
        p, plo, phi = centred([o], f"{name}_{piece}", o.matrix_world.translation.copy())
        print("   piece", piece, "at", rbx(o.matrix_world.translation - grip), [m.name for m in o.data.materials])
        objs.append(p)
    for e in bpy.data.objects:
        if e.type == "EMPTY":
            print("   ref", e.name, rbx(e.matrix_world.translation - grip))
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(OUT, name + ".fbx"), use_selection=True, object_types={"MESH"},
        use_mesh_modifiers=True, mesh_smooth_type="OFF", use_triangles=True, path_mode="COPY",
        embed_textures=True, add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y",
        global_scale=1 / 28)  # 1 stud = 0.28 m (assets/bike)
