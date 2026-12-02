"""HEAVEN'S ARMORY in the game, stage 2 (vault card "Finisher - deszcz mieczy", "Plan przejścia do gry"):
the finisher's meshes as one FBX for Roblox's 3D Importer, taken from the live sword_rain scene so they match
what bake_film.py records. Run it in Agor's Blender through Blender MCP (never headless):

    exec(compile(open(path).read(), path, "exec"), {"__name__": "__main__", "__file__": path})

The scene's meshes colour their faces by material and have no UVs, so each face gets a UV in the middle of
its material's cell of a palette atlas (upload/Tex_HA_Palette.png, sRGB, 16 px cells). Faces of glowing
materials (emission strength >= GLOW) go into an object of their own, "<mesh>__<material>", to be Neon in
the game. Writes:
  - assets/finisher/upload/HeavensArmory.fbx (one object per piece, Y up, -Z forward)
  - src/client/HeavensArmoryFilm/Meshes.luau: per piece its box centre and size in mesh space (Roblox axes,
    studs) and the Neon colour; the film needs them because Roblox recentres every imported mesh on its box.
    (Studio's 3D Importer also turns the meshes half a turn about Y, which the film undoes: IMPORT_TURN.)
"""
import os

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "upload")
MANIFEST = os.path.join(REPO, "src", "client", "HeavensArmoryFilm", "Meshes.luau")
GLOW = 1.5  # emission strength from which a material is Neon in the game
CELL, SIZE = 16, 256  # atlas cell and image size, px

MESHES = [
    "SR_PlazaMesh", "SR_HouseA", "SR_HouseB", "SR_HouseC",
    "SR_SwordMesh", "SR_MediumMesh", "SR_PortalMesh", "SR_RimMesh", "SR_RuneMesh",
    "SR_ColBlade", "SR_ColZig", "SR_ColHilt", "SR_ColGem",
    "SR_GateInnerMesh", "SR_GateMidMesh", "SR_GateOuterMesh", "SR_GateCoreMesh",
    *[f"SR_GateSpokeMesh{i}" for i in range(8)],
    "SR_CloudMeshA", "SR_CloudMeshB", "SR_CloudMeshC", "SR_CloudMeshD", "SR_CloudRingMesh",
    "SR_CraterMesh", *[f"SR_RockMesh{c}" for c in "ABCDEF"],
]


def srgb(c):
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def colour(mat):
    """(sRGB colour, emission strength) of a scene material: its Principled base colour."""
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return (1.0, 0.0, 1.0), 0.0
    c = bsdf.inputs["Base Color"].default_value
    s = bsdf.inputs.get("Emission Strength")
    return tuple(srgb(max(0.0, min(1.0, c[i]))) for i in range(3)), (s.default_value if s else 0.0)


def rbx(v):  # Blender (x, y, z) -> Roblox (x, z, -y), the FBX axes below
    return (v.x, v.z, -v.y)


def fmt(x):
    s = f"{x:.3f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)
    cells = {}  # material name -> (cell index, sRGB colour, glow)
    for name in MESHES:
        for m in bpy.data.meshes[name].materials:
            if m and m.name not in cells:
                rgb, strength = colour(m)
                cells[m.name] = (len(cells), rgb, strength >= GLOW)
    per_row = SIZE // CELL
    img = bpy.data.images.new("Tex_HA_Palette", SIZE, SIZE, alpha=False)
    px = [0.0] * (SIZE * SIZE * 4)
    for k, rgb, _ in cells.values():
        cx, cy = k % per_row, per_row - 1 - k // per_row
        for y in range(cy * CELL, (cy + 1) * CELL):
            for x in range(cx * CELL, (cx + 1) * CELL):
                i = (y * SIZE + x) * 4
                px[i:i + 4] = [*rgb, 1.0]
    img.pixels = px
    img.filepath_raw = os.path.join(OUT, "Tex_HA_Palette.png")
    img.file_format = "PNG"
    img.save()
    mat = bpy.data.materials.new("HA_Atlas")
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image, tex.interpolation = img, "Closest"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    def uv_of(matname):
        k = cells[matname][0]
        return ((k % per_row + 0.5) / per_row, 1 - (k // per_row + 0.5) / per_row)

    made, rows = [], []
    for name in MESHES:
        src = bpy.data.meshes[name]
        groups = {}  # piece name -> material names
        for m in src.materials:
            if m:
                piece = f"{name}__{m.name}" if cells[m.name][2] else name
                groups.setdefault(piece, set()).add(m.name)
        for piece, keep in groups.items():
            bm = bmesh.new()
            bm.from_mesh(src)
            drop = [f for f in bm.faces if not (src.materials[f.material_index] and src.materials[f.material_index].name in keep)]
            bmesh.ops.delete(bm, geom=drop, context="FACES")
            # the scene meshes carry loose vertices (no face) that Roblox's importer drops: keep them out of the
            # box below, or the film puts and sizes the piece by a box the imported mesh doesn't have
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
            if not bm.faces:
                bm.free()
                continue
            uv = bm.loops.layers.uv.new("UVMap")
            for f in bm.faces:
                at = uv_of(src.materials[f.material_index].name)
                f.material_index = 0
                for loop in f.loops:
                    loop[uv].uv = at
            me = bpy.data.meshes.new(piece)
            bm.to_mesh(me)
            bm.free()
            me.materials.append(mat)
            ob = bpy.data.objects.new(piece, me)
            bpy.context.scene.collection.objects.link(ob)
            made.append(ob)
            cos = [v.co for v in me.vertices]
            lo = Vector([min(c[i] for c in cos) for i in range(3)])
            hi = Vector([max(c[i] for c in cos) for i in range(3)])
            centre, size = rbx((lo + hi) / 2), rbx(hi - lo)
            glow = None
            if piece != name:  # one glowing material per piece
                glow = cells[next(iter(keep))][1]
            rows.append((piece, name, centre, tuple(abs(s) for s in size), glow, len(me.polygons)))

    vl = bpy.context.view_layer
    for o in vl.objects:
        o.select_set(False)
    for o in made:
        o.select_set(True)
    vl.objects.active = made[0]
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(OUT, "HeavensArmory.fbx"), use_selection=True, object_types={"MESH"},
        use_mesh_modifiers=False, mesh_smooth_type="OFF", use_triangles=True, path_mode="COPY",
        embed_textures=True, add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y",
        global_scale=0.01)  # the scene is in studs; like the weapons' 1 stud = 0.28 m (export_textured.py)

    with open(MANIFEST, "w") as f:
        f.write("-- GENERATED by assets/finisher/export_game.py (Blender MCP) from assets/finisher/sword_rain.blend: do not edit.\n"
                "-- HEAVEN'S ARMORY's meshes, imported in Studio from assets/finisher/upload/HeavensArmory.fbx. Per piece (the\n"
                "-- imported MeshPart's name): mesh = the scene mesh it is part of, centre / size = its box in that mesh's space\n"
                "-- (Roblox axes, studs; Roblox recentres an imported mesh on its box), neon = its colour when it glows.\n"
                "return {\n")
        for piece, mesh, centre, size, glow, tris in rows:
            neon = f", neon = Color3.new({', '.join(fmt(c) for c in glow)})" if glow else ""
            f.write(f'\t["{piece}"] = {{ mesh = "{mesh}", centre = Vector3.new({", ".join(fmt(c) for c in centre)}), '
                    f'size = Vector3.new({", ".join(fmt(c) for c in size)}){neon} }}, -- {tris} tris\n')
        f.write("}\n")

    for o in made:
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    bpy.data.materials.remove(mat)
    bpy.data.images.remove(img)
    print(f"HeavensArmory.fbx: {len(rows)} pieces, {sum(r[5] for r in rows)} faces, {len(cells)} palette cells")


if __name__ == "__main__":
    main()
