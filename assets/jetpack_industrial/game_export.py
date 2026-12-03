# The game's copy of the jetpack (server/Jetpack), cut from Jetpack_Industrial_Comic.blend into what flies apart when it
# bursts: Core (box, drum, tank, cable, LEDs, rocker) and the two thrusters, L (+X, the wearer's left) and R, each with
# its share of the outline; each thruster's gauge is cut into its 7 painted steps (Neon in game, going dark one by one as
# the fuel runs down). Every piece is a solid of the model's own, sorted by where its middle lies.
#   blender -b --factory-startup -P assets/jetpack_industrial/game_export.py
# Writes Jetpack_Industrial_Game.fbx (1 unit = 1 stud, the atlas embedded) and prints each step's colour for the Lua.
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import jetpack_industrial as J  # noqa: E402

CORE = 0.2  # m: a solid whose middle is within this of the centre line stays on the core (the box is 0.19 wide each way)


def islands(bm):
    bm.faces.ensure_lookup_table()
    seen, out = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        seen.add(f.index)
        stack, isl = [f], []
        while stack:
            g = stack.pop()
            isl.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen:
                        seen.add(h.index)
                        stack.append(h)
        out.append(isl)
    return out


def side(isl):
    area = sum(f.calc_area() for f in isl) or 1
    x = sum(f.calc_center_median().x * f.calc_area() for f in isl) / area
    return "Core" if abs(x) < CORE else ("L" if x > 0 else "R")


def piece(src, name, keep, cuts=()):
    """A copy of src with only the faces in keep, then cut by (point, normal, drop the positive side) planes."""
    ob = src.copy()
    ob.data = src.data.copy()
    ob.name = ob.data.name = name
    ob.parent = None
    ob.matrix_world = src.matrix_world
    bpy.context.scene.collection.objects.link(ob)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context="FACES")
    for co, no, above in cuts:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=co, plane_no=no,
                               clear_outer=above, clear_inner=not above)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()
    return ob if ob.data.polygons else bpy.data.objects.remove(ob)


def main():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "Jetpack_Industrial_Comic.blend"))
    src = {n: bpy.data.objects[n] for n in J.NAMES}
    for o in src.values():
        o.data.transform(o.matrix_world)  # (every origin is (0, 0, 0): this only drops the parenting)
    for o in src.values():
        o.parent, o.matrix_world = None, J.Matrix()
    out = []
    for n, kind in (("Jetpack_Body", "Body"), ("Jetpack_Outline", "Outline"), ("Jetpack_Lights_Cyan", "Lights")):
        bm = bmesh.new()
        bm.from_mesh(src[n].data)
        by = {}
        for isl in islands(bm):
            by.setdefault(side(isl), set()).update(f.index for f in isl)
        bm.free()
        out += [piece(src[n], f"{s}_{kind}", keep) for s, keep in by.items()]
    # the gauges: the rocker stays whole on the core, each thruster's gauge is cut at its painted steps
    deg, zc, gl, gw = J.GAUGE
    bm = bmesh.new()
    bm.from_mesh(src["Jetpack_Gauges_Neon"].data)
    by = {}
    for isl in islands(bm):
        by.setdefault(side(isl), set()).update(f.index for f in isl)
    bm.free()
    out.append(piece(src["Jetpack_Gauges_Neon"], "Core_Rocker", by["Core"]))
    stops = np.array([p for p, _ in J.GAUGE_STOPS])
    cols = np.array([J.hexc(h) for _, h in J.GAUGE_STOPS])
    for s, key in ((1, "L"), (-1, "R")):
        M = J.engine(s)
        up = (M.to_3x3() @ V((0, 0, 1))).normalized()
        at = [(M @ V((0, 0, zc - gl + 2 * gl * k / 7))) * J.SMALL for k in range(8)]
        for k in range(7):
            cuts = ([(at[k], up, False)] if k > 0 else []) + ([(at[k + 1], up, True)] if k < 6 else [])
            out.append(piece(src["Jetpack_Gauges_Neon"], f"{key}_Gauge{k + 1}", by[key], cuts))
    rgb = [tuple(round(float(np.interp(k / 6, stops, cols[:, i])) * 255) for i in range(3)) for k in range(7)]
    print("STEPS", ", ".join(f"Color3.fromRGB{c}" for c in rgb))
    for o in src.values():
        bpy.data.objects.remove(o)
    out = [o for o in out if o]
    print("PIECES", {o.name: len(o.data.polygons) for o in out})
    assert {"Core_Body", "L_Body", "R_Body", "Core_Outline", "Core_Rocker", "L_Gauge7", "R_Gauge1"} <= {o.name for o in out}
    J.export(os.path.join(HERE, "Jetpack_Industrial_Game.fbx"), out)
    print("DONE")


main()
