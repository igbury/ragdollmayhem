# One colour of one arena kit piece as a single manifold mesh: its overlapping boxes unioned (exact boolean), so
# Roblox CSG can cut it. Writes <out>.glb the way assets/arena/export.py does (centred, turned 180 about Z) and
# <out>_test.luau (welded tris, Roblox axes) for a CSG test in Studio before any upload.
#   blender -b assets/arena/arena.blend --python assets/arena/union_colour.py -- Arena_Shop F6F0E2 assets/arena/ShopTrim
# (assets/arena/ShopTrim.glb went up as Model 91370810582737, in the place as ReplicatedStorage.KitFix.Arena_Shop.F6F0E2)
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

piece, colour, out = sys.argv[sys.argv.index("--") + 1:]
ob = bpy.data.objects[piece]
me = ob.data
mi = next(i for i, m in enumerate(me.materials) if m.name == colour)
mat = me.materials[mi]
faces = [p for p in me.polygons if p.material_index == mi]
used = sorted({v for p in faces for v in p.vertices})
remap = {v: i for i, v in enumerate(used)}
co = [me.vertices[v].co.copy() for v in used]
lo = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
hi = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
centre = (lo + hi) / 2
src = bpy.data.meshes.new("src")
src.from_pydata([c - centre for c in co], [], [[remap[v] for v in p.vertices] for p in faces])


def stats(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bad = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    tris = sum(len(f.verts) - 2 for f in bm.faces)
    bm.free()
    return bad, tris


print("source: non-manifold edges, tris =", stats(src))

# loose parts as built (before any weld: boxes that only touch, like the parapet's corners, stay apart), one object
# each, welded on its own
bm = bmesh.new()
bm.from_mesh(src)
bm.faces.ensure_lookup_table()
seen, parts = set(), []
for f in bm.faces:
    if f.index in seen:
        continue
    stack, group = [f], []
    seen.add(f.index)
    while stack:
        g = stack.pop()
        group.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen:
                    seen.add(h.index)
                    stack.append(h)
    parts.append(group)
print("loose parts:", len(parts))
col = bpy.data.collections.new("TrimParts")
bpy.context.scene.collection.children.link(col)
objs = []
for i, group in enumerate(parts):
    verts = sorted({v.index for f in group for v in f.verts})
    idx = {v: k for k, v in enumerate(verts)}
    bm.verts.ensure_lookup_table()
    m = bpy.data.meshes.new(f"part{i}")
    m.from_pydata([bm.verts[v].co.copy() for v in verts], [], [[idx[v.index] for v in f.verts] for f in group])
    pb = bmesh.new()
    pb.from_mesh(m)
    bmesh.ops.remove_doubles(pb, verts=pb.verts, dist=0.0005)
    pb.to_mesh(m)
    pb.free()
    open_edges = stats(m)[0]
    if open_edges:
        print("part", i, "still open:", open_edges)
    o = bpy.data.objects.new(f"part{i}", m)
    col.objects.link(o)
    objs.append(o)
bm.free()

base = objs[0]
rest = bpy.data.collections.new("Rest")
bpy.context.scene.collection.children.link(rest)
for o in objs[1:]:
    col.objects.unlink(o)
    rest.objects.link(o)
mod = base.modifiers.new("U", "BOOLEAN")
mod.operation, mod.operand_type, mod.solver = "UNION", "COLLECTION", "EXACT"
mod.collection = rest
dg = bpy.context.evaluated_depsgraph_get()
name = f"{piece}__{colour}"
res = bpy.data.meshes.new_from_object(base.evaluated_get(dg))
res.name = name
bmr = bmesh.new()
bmr.from_mesh(res)
bmesh.ops.remove_doubles(bmr, verts=bmr.verts, dist=0.0005)
bmesh.ops.dissolve_degenerate(bmr, edges=bmr.edges, dist=0.0005)
bmr.to_mesh(res)
bmr.free()
bad, tris = stats(res)
rlo = Vector((min(v.co.x for v in res.vertices), min(v.co.y for v in res.vertices), min(v.co.z for v in res.vertices)))
rhi = Vector((max(v.co.x for v in res.vertices), max(v.co.y for v in res.vertices), max(v.co.z for v in res.vertices)))
print("union: non-manifold edges", bad, "tris", tris, "box", tuple(round(x, 4) for x in rlo), tuple(round(x, 4) for x in rhi),
      "source box", tuple(round(x, 4) for x in lo - centre), tuple(round(x, 4) for x in hi - centre))

# shells of the result (for the report)
bm = bmesh.new()
bm.from_mesh(res)
bm.faces.ensure_lookup_table()
seen, shells = set(), 0
for f in bm.faces:
    if f.index in seen:
        continue
    shells += 1
    stack = [f]
    seen.add(f.index)
    while stack:
        g = stack.pop()
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen:
                    seen.add(h.index)
                    stack.append(h)
print("union shells:", shells)

# the Studio test: welded triangles in Roblox axes (x, z, -y), same winding
bmesh.ops.triangulate(bm, faces=bm.faces)
bm.verts.ensure_lookup_table()
bm.verts.index_update()
with open(out + "_test.luau", "w", newline="\n") as fh:
    fh.write("return {\n\tpos = {")
    fh.write(",".join(f"{v.co.x:.4f},{v.co.z:.4f},{-v.co.y:.4f}" for v in bm.verts))
    fh.write("},\n\ttris = {")
    fh.write(",".join(f"{f.verts[0].index + 1},{f.verts[1].index + 1},{f.verts[2].index + 1}" for f in bm.faces))
    fh.write("},\n}\n")
bm.free()

# the .glb, as export.py makes it
res.materials.clear()
res.materials.append(mat)
for p in res.polygons:
    p.use_smooth = False
res.transform(Matrix.Rotation(3.141592653589793, 4, "Z"))
res.update()
final = bpy.data.objects.new(name, res)
bpy.context.scene.collection.objects.link(final)
for o in bpy.context.view_layer.objects:
    o.select_set(False)
final.select_set(True)
bpy.context.view_layer.objects.active = final
bpy.ops.export_scene.gltf(filepath=out + ".glb", export_format="GLB", use_selection=True, export_apply=True,
                          export_yup=True, export_materials="EXPORT", export_normals=True)
print("wrote", out + ".glb")
