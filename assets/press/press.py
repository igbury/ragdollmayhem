# A comic (cel-shaded) four-column hydraulic press for Roblox: a static frame and a moving ram, each with its ink outline.
#   blender -b --factory-startup -P assets/press/press.py [-- draft]
# Writes next to this file: HydraulicPress_Comic_Roblox.blend (texture packed), HydraulicPress.fbx (texture embedded),
# Tex_Press.png (1024), preview_*.png. draft: renders and prints the counts only.
# Same route as assets/magnet (assets/comic/kit.py), built in metres. Front faces -Y, the hose is on +X, +Z up.
# Press_Static_Frame has its origin at (0, 0, 0) on the ground; Press_Ram_Movable (and its outline) on the middle of the
# press plate's underside, so a script moves it straight down by (pivot.z - ANVIL) to crush. The piston is long enough to
# stay in the cylinder over that whole stroke. Symmetric in X and Y by construction (loops over the signs, no Mirror).
import math
import os
import sys

HERE_ = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE_, "..", d) for d in ("comic", "firearms", "k2pl")]
import kit  # noqa: E402
from kit import *  # noqa: E402,F403
from firearms_pack import T, on, zfight  # noqa: E402

HERE = HERE_

# ---------------------------------------------------------------- layout (metres)
W, D, BASE_H = 2.2, 1.8, 0.34  # base plate
CX, CY, COL = 0.88, 0.68, 0.12  # column centres (+-) and half width
COL_TOP = BASE_H + 2.2  # 2.54
BEAM_Z, BEAM_T = (2.07, 2.39), 0.10  # top beams: 0.15 under the column tops, half thickness
ANVIL = 0.58  # the work table's top (the bowl's rim): where the ram stops
# a shallow bowl sunk into the table, so what lies on it stays there: (radius, height) from the rim in to its flat
# bottom; the rim's edge turns under bevel's 0.45 rad, so the table's outer edge alone is chamfered
BOWL = [(0.43, ANVIL), (0.35, 0.546), (0.27, 0.524), (0.19, 0.512), (0.11, 0.508)]
ZR = 1.30  # the ram's pivot (press plate underside) at rest: a 0.72 m stroke down to the table
PISTON = 1.5
CYL_R, TOP = 0.20, 3.60
SEG = 16  # the main cylinder; piston and rods 12, hose and nuts 8-10


def grey(h, k=0.7):
    """The brief's cool grey, mostly as its warm twin: the game's grading turned it navy (seen in Studio 2026-12-04)."""
    return mix(hexc(h), slate(h), k)


COLORS = [grey("#8C929A"), hexc("#FFD11A")]
STEEL, YELLOW = range(len(COLORS))
STEEL_D, STEEL_L = grey("#5D636C"), grey("#B0B6BE")
YEL_D, YEL_L = hexc("#D69B00"), hexc("#FFE45C")
GLEAM = hexc("#F2F5F8")
kit.INK = hexc("#111318")  # the brief's ink, for the painter's strokes too
LIGHT = np.array((0.45, -0.75, 0.5)) / np.linalg.norm((0.45, -0.75, 0.5))
SIGNS = ((1, 1), (1, -1), (-1, 1), (-1, -1))


def plate(P, a, b, c, t, mat, **kw):
    """A triangular plate (gusset): corners a, b, c, thickness t across their plane."""
    a, b, c = V(a), V(b), V(c)
    h = (b - a).cross(c - a).normalized() * t / 2
    loft(P, [[a - h, b - h, c - h], [a + h, b + h, c + h]], mat, **kw)


def hose(P, pts, r, n, mat, **kw):
    """A closed pipe along a polyline (parallel transport), so that it gets an outline like the solid pieces."""
    pts = [V(p) for p in pts]
    rings, s = [], None
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        s = s or (X if abs(t.x) < 0.9 else Z)
        s = (s - t * s.dot(t)).normalized()
        w = t.cross(s)
        rings.append([p + (s * math.cos(a) + w * math.sin(a)) * r for a in (2 * math.pi * (k + 0.5) / n for k in range(n))])
    loft(P, rings, mat, **kw)


# ---------------------------------------------------------------- the static frame
def frame():
    F = Part("Press_Static_Frame")
    box(F, (-W / 2, W / 2), (-D / 2, D / 2), (0, BASE_H), STEEL, bev=0.03, tag=T("base"))
    # the work table: a lower flange with a tab left and right, the raised plate on it
    box(F, (-0.55, 0.55), (-0.55, 0.55), (BASE_H - 0.01, 0.42), STEEL, bev=0.02, tag=T("anvil"))
    for sx in (1, -1):
        box(F, (0.53, 0.72), (-0.15, 0.15), (BASE_H - 0.01, 0.40), STEEL, s=sx, bev=0.015, tag=T("anvil"))
    # the raised plate, one closed piece: its sides up to the rim, in over the rim, down the bowl to its flat bottom
    # (16 directions, every 22.5 degrees: the square's ring hits its corners)
    dirs = [(math.cos(a), math.sin(a)) for a in (2 * math.pi * k / SEG for k in range(SEG))]
    square = [(0.475 * c / max(abs(c), abs(s)), 0.475 * s / max(abs(c), abs(s))) for c, s in dirs]
    rings = [[(x, y, z) for x, y in square] for z in (0.41, ANVIL)] + [[(r * c, r * s, z) for c, s in dirs] for r, z in BOWL]
    loft(F, rings, STEEL, bev=0.025, tag=T("bowl"))
    for sx, sy in SIGNS:
        x, y = sx * CX, sy * CY
        box(F, (x - 0.19, x + 0.19), (y - 0.19, y + 0.19), (BASE_H - 0.01, BASE_H + 0.05), STEEL, bev=0.015, tag=T("foot"))
        box(F, (x - COL, x + COL), (y - COL, y + COL), (BASE_H + 0.04, COL_TOP), STEEL, bev=0.025, tag=T("column"))
        cyl(F, (x, y, COL_TOP - 0.01), (x, y, COL_TOP + 0.08), 0.075, 10, STEEL, tag=T("nut"))
        box(F, (x - 0.15, x + 0.15), (y - 0.15, y + 0.15), (0.96, 1.14), YELLOW, bev=0.02, tag=T("collar"))
    for sx in (1, -1):  # the low rods, front column to back column (front and back stay open)
        cyl(F, (sx * CX, -CY + COL - 0.02, 0.56), (sx * CX, CY - COL + 0.02, 0.56), 0.055, 12, YELLOW, tag=T("rod"))
    # top beams: front / back along X, left / right along Y, ends sunk 2 cm into the columns
    z0, z1 = BEAM_Z
    for s in (1, -1):
        box(F, (-CX + COL - 0.02, CX - COL + 0.02), (s * CY - BEAM_T, s * CY + BEAM_T), BEAM_Z, STEEL, bev=0.025, tag=T("beam"))
        box(F, (s * CX - BEAM_T, s * CX + BEAM_T), (-CY + COL - 0.02, CY - COL + 0.02), BEAM_Z, STEEL, bev=0.025, tag=T("beam"))
    box(F, (-0.36, 0.36), (-CY + BEAM_T - 0.02, CY - BEAM_T + 0.02), (2.11, z1 - 0.02), STEEL, bev=0.02, tag=T("deck"))
    # gussets under every beam end, in the beam's plane, sunk 1 cm into column and beam
    g = 0.30
    for sx, sy in SIGNS:
        xi, yi = sx * (CX - COL + 0.01), sy * (CY - COL + 0.01)  # just inside the column's inner faces
        y = sy * CY
        plate(F, (xi, y, z0 + 0.01), (xi - sx * g, y, z0 + 0.01), (xi, y, z0 + 0.01 - g), 0.06, STEEL, bev=0.012, tag=T("gusset"))
        x = sx * CX
        plate(F, (x, yi, z0 + 0.01), (x, yi - sy * g, z0 + 0.01), (x, yi, z0 + 0.01 - g), 0.06, STEEL, bev=0.012, tag=T("gusset"))
    # the yellow cylinder: mounting flange on the deck, body, octagonal head with a nut and the manifold arm to +X,
    # the gland under the deck that guides the piston
    cyl(F, (0, 0, z1 - 0.03), (0, 0, z1 + 0.08), 0.29, SEG, YELLOW, bev=0.025, tag=T("cyl"))
    cyl(F, (0, 0, z1 + 0.05), (0, 0, 3.30), CYL_R, SEG, YELLOW, bev=0.02, tag=T("cyl"))
    cyl(F, (0, 0, 3.27), (0, 0, 3.51), 0.26, 8, YELLOW, bev=0.03, tag=T("head"))
    cyl(F, (0, 0, 3.50), (0, 0, TOP), 0.08, 10, YELLOW, tag=T("head"))
    box(F, (0.18, 0.50), (-0.08, 0.08), (3.32, 3.46), YELLOW, bev=0.02, tag=T("head"))
    cyl(F, (0, 0, 1.97), (0, 0, 2.12), 0.15, SEG, YELLOW, bev=0.015, tag=T("gland"))
    # the hose: down from the arm beside the cylinder and past the deck, then a bend in to the gland (never to the ram)
    hx, hz, R = 0.44, 2.03, 0.15
    arc = [(hx - R + R * math.cos(a), 0, hz + R - R * math.sin(a)) for a in (math.radians(d) for d in (0, 22.5, 45, 67.5, 90))]
    hose(F, [(hx, 0, 3.38), (hx, 0, 3.24), (hx, 0, 3.12)] + arc + [(0.12, 0, hz)], 0.035, 8, YELLOW, tag=T("hose"))
    cyl(F, (hx, 0, 3.12), (hx, 0, 3.19), 0.05, 8, YELLOW, tag=T("hose"))  # the fitting ring
    return F


# ---------------------------------------------------------------- the moving ram
def ram():
    R = Part("Press_Ram_Movable", V((0, 0, ZR)))
    box(R, (-0.44, 0.44), (-0.44, 0.44), (ZR, ZR + 0.07), STEEL, bev=0.012, tag=T("ram"))
    # under the plate the bowl's own shape the other way up: at the bottom of the stroke it fills the bowl whole
    # (its top sunk 1 cm into the plate)
    dirs = [(math.cos(a), math.sin(a)) for a in (2 * math.pi * k / SEG for k in range(SEG))]
    prof = [(BOWL[0][0], ZR + 0.01)] + [(r, ZR - (ANVIL - z)) for r, z in BOWL]
    loft(R, [[(r * c, r * s, z) for c, s in dirs] for r, z in prof], STEEL, tag=T("dome"))
    box(R, (-0.45, 0.45), (-0.45, 0.45), (ZR + 0.06, ZR + 0.40), STEEL, bev=0.03, tag=T("ram"))
    box(R, (-0.31, 0.31), (-0.31, 0.31), (ZR + 0.39, ZR + 0.46), STEEL, bev=0.015, tag=T("ram"))
    box(R, (-0.20, 0.20), (-0.20, 0.20), (ZR + 0.45, ZR + 0.52), STEEL, bev=0.015, tag=T("ram"))
    cyl(R, (0, 0, ZR + 0.51), (0, 0, ZR + 0.51 + PISTON), 0.09, 12, STEEL, tag=T("piston"))
    return R


# ---------------------------------------------------------------- painting
def paint(c):
    nz, l = c.N[:, 2], c.N @ LIGHT
    st, ye = c.mat == STEEL, c.mat == YELLOW
    top, dark = nz > 0.6, (nz < -0.3) | ((l < -0.05) & (nz <= 0.6))
    # flat two-tone cel shading: a light tone on what faces up, the shadow tone on what turns from the light
    c.put(st & top, STEEL_L)
    c.put(st & dark, STEEL_D)
    c.put(ye & top, YEL_L)
    c.put(ye & dark, YEL_D)
    # the bowl: light like the rest of the top (the ram's shadow darkens it in game), its wall on the lit side in the
    # mid tone, a gleam on the far one, an ink ring round its rim
    r = np.linalg.norm(c.P[:, :2], axis=1)
    bowl = on(c, "bowl") & (r < BOWL[0][0] + 0.002) & (c.P[:, 2] > 0.5) & (nz > 0.6)
    c.put(bowl & (l < 0.4), COLORS[STEEL])
    c.put(bowl & (l > 0.68), GLEAM, 0.6)
    c.put(bowl & (r > BOWL[0][0] - 0.014), kit.INK)
    c.base = c.rgb.copy()
    # gleams: a light streak down the lit side of the round yellow parts, a chrome stripe on the piston
    side = np.abs(nz) < 0.5
    c.put(on(c, "cyl", "gland", "rod", "hose") & side & (l > 0.62), YEL_L, 0.9)
    c.put(on(c, "piston") & (l > 0.5), GLEAM, 0.85)
    c.put(on(c, "piston") & (l > 0.3) & (l <= 0.5), STEEL_L, 0.8)
    # rivets: two at each end of every top beam's outer face, one in the middle of each gusset
    beam, gus = on(c, "beam"), on(c, "gusset")
    for s in (1, -1):
        for e in (1, -1):
            for z in (2.14, 2.32):
                c.rivet(beam, (e * (CX - COL - 0.08), s * (CY + BEAM_T), z), 0.02)
                c.rivet(beam, (s * (CX + BEAM_T), e * (CY - COL - 0.08), z), 0.02)
    for sx, sy in SIGNS:
        zc = BEAM_Z[0] - 0.09
        for d in (1, -1):
            c.rivet(gus, (sx * (CX - COL - 0.09), sy * CY + d * 0.03, zc), 0.016)
            c.rivet(gus, (sx * CX + d * 0.03, sy * (CY - COL - 0.09), zc), 0.016)


def main():
    draft = "draft" in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for cl in list(bpy.data.collections):
        bpy.data.collections.remove(cl)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = "METRIC", 1.0
    coll, work = bpy.data.collections.new("HydraulicPress_Comic_Roblox"), bpy.data.collections.new("Work")
    sc.collection.children.link(coll)
    sc.collection.children.link(work)
    F, R = frame(), ram()
    cull([[F], [R]])  # (two rigid groups: the piston inside the cylinder must stay, it slides out)
    F.bm.normal_update()
    bmesh.ops.delete(F.bm, geom=[f for f in F.bm.faces if all(v.co.z < 1e-4 for v in f.verts)], context="FACES")  # under the base
    olmat = material("Mat_Outline", col=hexc("#111318"))
    olf = outline("Press_Outline_Static", [F], F.pivot, 0.022, olmat, coll)
    olr = outline("Press_Outline_Ram", [R], R.pivot, 0.022, olmat, coll, floor=-99)
    fo, ro = to_object(F, work, []), to_object(R, work, [])
    bpy.context.view_layer.update()
    # texels where they show: more on the small gussets, nuts and hose, less on what is mostly hidden or plain
    grow = {T("gusset"): 1.8, T("nut"): 1.3, T("hose"): 1.3, T("beam"): 1.15, T("base"): 0.75, T("deck"): 0.7, T("piston"): 0.8,
            T("bowl"): 1.2}
    unwrap([fo, ro], scale=lambda o, isl: grow.get(o.data.attributes["Tag"].data[isl[0].index].value, 1.0), margin=0.003)
    c = Paint([fo, ro], bake_ao([fo, ro], [], "AO_Press", (0.05, 0.42)), COLORS)
    c.coat(up=1.0, down=1.0)
    paint(c)
    c.edges(ink=0.016, pale=0.016, rough=2.2, glint=1.45, chamfer=0.75)
    c.shade(far=0.48, dark=0.8, pitch=0, near=0.3)
    px = c.image()
    px[-12:, -12:, :3] = kit.INK  # (nothing is unwrapped there) the outlines' corner, for a game copy that joins them in
    mat = material("Mat_Press", img=save_image(os.path.join(HERE, "Tex_Press.png"), px))
    ob = {}
    for o in (fo, ro):
        for a in ("Mat", "Tag", "Chamfer", "Solid"):
            if a in o.data.attributes:
                o.data.attributes.remove(o.data.attributes[a])
        o.data.materials.clear()
        o.data.materials.append(mat)
        work.objects.unlink(o)
        coll.objects.link(o)
    drop(work)
    for o in (fo, ro, olf, olr):
        ob[o.name] = o
    for ol in (olf, olr):
        for p in ol.data.uv_layers[0].data:
            p.uv = (0.993, 0.993)
    bpy.context.view_layer.update()

    c0 = V((0, 0, 1.8))
    views = [("front", c0 + V((0, -8.5, 0.2)), c0, 70), ("34", c0 + V((5.6, -6.4, 2.2)), c0, 70),
             ("back", c0 + V((-5.4, 6.0, 2.0)), c0, 70), ("side", c0 + V((8.5, 0, 0.2)), c0, 70),
             ("top", c0 + V((1.2, -2.2, 8.0)), c0 + V((0, 0, 0.6)), 60),
             ("cylinder", V((2.2, -2.4, 3.6)), V((0.1, 0, 2.75)), 50), ("table", V((1.4, -2.6, 1.6)), V((0, 0, 0.75)), 40),
             ("gusset", V((-0.2, -1.7, 1.75)), V((-0.72, -0.68, 1.95)), 50)]
    preview(HERE, [(f"Press_{n}", a, b, f) for n, a, b, f in views], res=(1200, 1200))
    for o in (ro, olr):  # the ram at the bottom of its stroke
        o.location.z = ANVIL
    preview(HERE, [("Press_crushed", c0 + V((5.6, -6.4, 2.2)), c0, 70), ("Press_crushed_close", V((1.6, -2.6, 1.9)), V((0, 0, 1.3)), 40)],
            res=(1200, 1200))
    for o in (ro, olr):
        o.location.z = ZR
    preview(HERE, [("Press_scale", V((1.0, -9.5, 2.0)), V((0.75, 0, 1.6)), 55)], res=(1200, 1200), stand=V((1.75, 0, 0)))
    bpy.context.view_layer.update()
    body = tris(fo) + tris(ro)
    print("TRIS frame", tris(fo), "ram", tris(ro), "body", body, "with outlines", body + tris(olf) + tris(olr))
    if draft:
        print("ZFIGHT", zfight([fo, ro]))
        return
    piv = {ro.name: (0, 0, ZR), olr.name: (0, 0, ZR)}
    lo, hi = check(ob, [olf.name, olr.name], (1200, 2400), 3800, pivots=piv, zfight=False)
    assert zfight([fo, ro]) == 0, "z-fights"
    assert abs(lo.z) < 1e-4 and abs(lo.x + hi.x) < 1e-4 and abs(lo.y + hi.y) < 1e-4, ("origin: bottom middle", lo, hi)
    for want, got in ((W, hi.x - lo.x), (D, hi.y - lo.y), (TOP, hi.z - lo.z)):
        assert abs(got - want) < 0.002, ("size", want, got)
    # the piston still reaches into the gland at the bottom of the stroke
    assert ANVIL + 0.51 + PISTON > 2.12 + 0.3, "piston too short"
    assert BOWL[0][0] < 0.44, "the dome is wider than the press plate"
    path = os.path.join(HERE, "HydraulicPress.fbx")
    export(path, list(ob.values()))
    check_fbx(path, ob, 1, pivots=piv)
    for ol, o in ((olf, fo), (olr, ro)):
        ol.parent = o
        ol.matrix_parent_inverse = o.matrix_world.inverted()
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    for im in bpy.data.images:
        if im.filepath:
            im.name = bpy.path.display_name_from_filepath(im.filepath)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "HydraulicPress_Comic_Roblox.blend"), compress=True)
    print("DONE")


if __name__ == "__main__":
    main()
