# A comic (cel-shaded) horseshoe magnet for Roblox: a red "U" with silver poles, one MeshPart + its ink outline.
#   blender -b --factory-startup -P assets/magnet/magnet.py [-- draft]
# Writes next to this file: Magnet_Comic_Roblox.blend (texture packed), Magnet.fbx (texture embedded), Tex_Magnet.png (512),
# preview_*.png. draft: renders and prints the counts only.
# Same route as assets/melee (assets/comic/kit.py), built ten times its size (decimetres) and scaled down at the end.
# The U stands up in the X-Z plane: poles up (+Z), flat fronts facing -Y / +Y, the bottom of the bend on Z = 0 and the
# origin there, at (0, 0, 0). Symmetric left-right by construction (no Mirror modifier needed).
import math
import os
import sys

HERE_ = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE_, "..", d) for d in ("comic", "raygun", "firearms", "k2pl")]
from kit import *  # noqa: E402,F403
import k2pl_paint  # noqa: E402
from firearms_pack import T, on, zfight  # noqa: E402
from ray_gun import Soft  # noqa: E402

HERE, SMALL = HERE_, 0.1

# ---------------------------------------------------------------- shape (decimetres; the brief's metres x 10)
H = 3.8  # height
RO, RI = 1.6, 0.75  # outer / inner radius of the bend: 0.32 m across, arms 0.085 m wide, 0.15 m between them
D = 1.0  # depth (Y), -0.05 .. +0.05 m
ZC = RO  # the bend's centre: its outer bottom on Z = 0
SPLIT = 2.75  # red below, silver above (72 % of the height)
SEG = 16  # segments round the half circle of the bend
BEV = 0.09  # one-segment chamfer, 9 mm

COLORS = [hexc("#E32222"), hexc("#DCE3EC")]
RED, SILVER = range(len(COLORS))
RUBY, STEELD, WHITE, PINK = hexc("#9E1118"), hexc("#8C99AB"), hexc("#FFFFFF"), hexc("#FF7A6E")
LIGHT = np.array((0.45, -0.75, 0.5)) / np.linalg.norm((0.45, -0.75, 0.5))


def section(c, out):
    """The arm's rectangle at centre c, `out` the unit way from the inner face to the outer one (in X-Z)."""
    w = (RO - RI) / 2
    return [c - out * w + V((0, -D / 2, 0)), c + out * w + V((0, -D / 2, 0)), c + out * w + V((0, D / 2, 0)), c - out * w + V((0, D / 2, 0))]


def magnet():
    P = Soft("Magnet_Main")
    rm = (RO + RI) / 2
    rings = []
    # left arm, from the top down to where the bend starts (a ring on the colour line: the red / silver edge loop)
    for z in (H, SPLIT, ZC):
        rings.append(section(V((-rm, 0, z)), V((-1, 0, 0))))
    # the bend: SEG segments from the left (-X) under the bottom to the right (+X)
    for k in range(1, SEG):
        a = math.pi * k / SEG
        out = V((-math.cos(a), 0, -math.sin(a)))
        rings.append(section(V((0, 0, ZC)) + out * rm, out))
    for z in (ZC, SPLIT, H):
        rings.append(section(V((rm, 0, z)), V((1, 0, 0))))
    loft(P, rings, RED, bev=BEV, tag=T("body"))
    return P


# ---------------------------------------------------------------- painting
def lit(c):
    return c.N @ LIGHT


def paint(c):
    x, y, z = c.P.T
    nx, ny, nz = c.N.T
    red, top = z < SPLIT, z >= SPLIT
    # where on the U: distance from the bend's centre (below it) or from the middle line (the arms)
    r = np.where(z < ZC, np.hypot(x, z - ZC), np.abs(x))
    # the inner face: its normal points back into the U (to the bend's centre, or to x = 0 on the arms)
    inward = np.where(z < ZC, (nx * (0 - x) + nz * (ZC - z)) / np.maximum(np.hypot(x, z - ZC), 1e-6), -nx * np.sign(x))
    inner = inward > 0.5
    front = np.abs(ny) > 0.7
    c.put(np.flatnonzero(top), COLORS[SILVER])
    c.base = c.rgb.copy()
    # red: ruby cel shadow along the inside of the U and on the side turned from the light, a light streak round the outside
    c.put(red & inner, RUBY, 0.9)
    c.put(red & ~inner & ~front & (lit(c) < 0.1), RUBY, 0.55)
    c.put(red & front & (lit(c) < -0.2), RUBY, 0.6)
    c.put(red & front & (r > RO - 0.27) & (r < RO - 0.19), PINK, 0.75)
    c.put(red & front & (r > RO - 0.34) & (r < RO - 0.31), PINK, 0.4)
    c.put(red & ~inner & ~front & (lit(c) > 0.55), PINK, 0.5)
    # silver poles: steel-grey sides, two slanted white gleams across each front, a bright top
    c.put(top & ~front & (np.abs(nx) > 0.6), STEELD, 0.8)
    c.put(top & (lit(c) < -0.25), STEELD, 0.7)
    t = (z - SPLIT) - (np.abs(x) - (RO + RI) / 2) * 0.9 * np.sign(y + 1e-9)
    c.put(top & front & (((t > 0.28) & (t < 0.44)) | ((t > 0.56) & (t < 0.62))), WHITE, 0.95)
    c.put(top & (nz > 0.7), WHITE, 0.55)
    c.put(top & (nz > 0.7) & (np.abs(np.abs(x) - (RO + RI) / 2) < 0.12), STEELD, 0.5)  # the pole's face: a darker middle stripe
    # the ink seam round the arm where red meets silver
    c.put(np.abs(z - SPLIT) < 0.03, INK)


def main():
    draft = "draft" in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for cl in list(bpy.data.collections):
        bpy.data.collections.remove(cl)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = "METRIC", 1.0
    k2pl_paint.SIZE = 512
    coll, work = bpy.data.collections.new("Magnet_Comic_Roblox"), bpy.data.collections.new("Work")
    sc.collection.children.link(coll)
    sc.collection.children.link(work)
    P = magnet()
    olmat = material("Mat_Outline", col=hexc("#0D1014"))
    ol = outline("Magnet_Outline", [P], P.pivot, 0.06, olmat, coll, floor=-99)
    o = to_object(P, work, [])
    bpy.context.view_layer.update()
    unwrap([o], margin=0.006, shape="CONVEX")
    c = Paint([o], bake_ao([o], [], "AO_Magnet", (0.05, 0.45)), COLORS)
    c.coat(up=1.08, down=0.8)
    paint(c)
    c.edges(ink=0.012, pale=0.016, rough=2.0, glint=1.4, chamfer=0.7)
    c.shade(far=0.26, dark=0.82, pitch=0, near=0.25)
    c.put(np.abs(c.P[:, 2] - SPLIT) < 0.03, INK)  # (again: the edge strokes must not break the seam)
    px = c.image()
    px[-12:, -12:, :3] = INK  # (nothing is unwrapped there) the outline's corner, for a game copy that joins it in
    mat = material("Mat_Magnet", img=save_image(os.path.join(HERE, "Tex_Magnet.png"), px))
    for a in ("Mat", "Tag", "Chamfer", "Solid"):
        if a in o.data.attributes:
            o.data.attributes.remove(o.data.attributes[a])
    o.data.materials.clear()
    o.data.materials.append(mat)
    work.objects.unlink(o)
    coll.objects.link(o)
    drop(work)
    ob = {}
    for x in (o, ol):
        x.data.transform(Matrix.Scale(SMALL, 4))
        x.location = x.location * SMALL
        ob[x.name] = x
    bpy.context.view_layer.update()
    for p in ol.data.uv_layers[0].data:
        p.uv = (0.993, 0.993)

    c0 = V((0, 0, H * SMALL / 2))
    preview(HERE, [("Magnet_front", c0 + V((0, -0.85, 0.03)), c0, 50), ("Magnet_34", c0 + V((0.52, -0.66, 0.36)), c0, 50),
                   ("Magnet_back", c0 + V((-0.5, 0.62, 0.33)), c0, 50), ("Magnet_side", c0 + V((0.85, 0, 0.06)), c0, 50),
                   ("Magnet_top", c0 + V((0.18, -0.3, 0.6)), c0 + V((0, 0, 0.1)), 50)], res=(1200, 1200))
    preview(HERE, [("Magnet_scale", V((0.9, -4.4, 1.2)), V((0.35, 0, 0.82)), 50)], res=(1200, 1200), stand=V((0.6, 0, 0)))
    print("TRIS", tris(o), tris(o) + tris(ol))
    if draft:
        print("ZFIGHT", zfight([o]))
        return
    lo, hi = check(ob, [ol.name], (300, 700), 1200, zfight=False)
    assert zfight([o]) == 0, "z-fights"
    assert abs(lo.z) < 1e-4 and abs(lo.x + hi.x) < 1e-4 and abs(lo.y + hi.y) < 1e-4, ("origin: bottom middle", lo, hi)
    for want, got in ((0.38, hi.z - lo.z), (0.32, hi.x - lo.x), (0.10, hi.y - lo.y)):
        assert abs(got - want) < 0.002, ("size", want, got)
    path = os.path.join(HERE, "Magnet.fbx")
    export(path, list(ob.values()))
    check_fbx(path, ob, 1)
    ol.parent = o
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    for im in bpy.data.images:
        if im.filepath:
            im.name = bpy.path.display_name_from_filepath(im.filepath)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "Magnet_Comic_Roblox.blend"), compress=True)
    print("DONE")


if __name__ == "__main__":
    main()
