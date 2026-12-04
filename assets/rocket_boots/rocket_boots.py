# A comic (cel-shaded) pair of rocket boots for Roblox: red boots with a white band, a grey buckle and heel guard, a
# fluffy white cuff and a stepped grey rocket nozzle on each heel; one mesh per foot, a Neon core disc and an ink outline.
#   blender -b --factory-startup -P assets/rocket_boots/rocket_boots.py [-- draft]
# Writes next to this file: RocketBoots_Comic_Roblox.blend (texture packed), RocketBoots.fbx (texture embedded),
# Tex_RocketBoots.png (1024, both boots share it), preview_*.png. draft: renders and prints the counts only.
# Same route as assets/press (assets/comic/kit.py), built in metres. Toes face -Y, nozzles +Y, soles on Z = 0.
# RocketBoot_R is built (on X = 0, then moved to X = +0.16); RocketBoot_L is its mirror image on X = -0.16. Each boot,
# its CoreNeon and its Outline have their origin under the middle of the ankle opening, on the sole's plane (Z = 0).
# The buckle and the cuff's strap are on each boot's outer side as the pair stands here (R: +X). Note: a wearer facing
# -Y has their right foot on -X, so on an avatar these would end up on the inner side; swap the names L/R if so.
import math
import os
import sys

HERE_ = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE_, "..", d) for d in ("comic", "firearms", "k2pl")]
import kit  # noqa: E402
from kit import *  # noqa: E402,F403
from firearms_pack import T, on, zfight  # noqa: E402

HERE = HERE_

# ---------------------------------------------------------------- layout (metres, one boot about its own origin)
XB = 0.16  # R on +XB, L on -XB
LENGTH, WIDTH, HEIGHT, UPPER = 0.66, 0.19, 0.22, 0.42
Y_TIP, Y_HEEL = -0.29, 0.13  # the upper, toe to heel: 0.42; the ankle opening's middle at y = 0
Z_MID, TILT = 0.07, math.radians(12)  # the white band's edges lean forward at the top by TILT about this height
BAND = (-0.0675, 0.0175)  # its edges at Z_MID: 0.085 wide
# the boot's cross-section: half of it, (x / half width, height share) from the sole up, without the middle points
HALF = [(0.78, 0.0), (0.95, 0.08), (1.0, 0.30), (0.93, 0.58), (0.75, 0.82), (0.42, 0.97)]
SECTION = HALF + [(0.0, 1.0)] + [(-u, v) for u, v in reversed(HALF)]  # (the flat sole: one quad across)
# stations along the boot: (y, half width, sole height, top height, leaning with the band); the tip lifts off the
# ground a little, the heel's lower back corner is rounded
STATIONS = [(Y_TIP, 0.005, 0.017, 0.025, False), (-0.283, 0.022, 0.006, 0.042, False), (-0.265, 0.042, 0.001, 0.061, False),
            (-0.235, 0.059, 0.0, 0.080, False), (-0.185, 0.073, 0.0, 0.100, False), (-0.130, 0.081, 0.0, 0.117, False),
            (BAND[0], 0.083, 0.0, 0.131, True), (BAND[1], 0.082, 0.0, 0.140, True), (0.058, 0.079, 0.0, 0.143, False),
            (0.100, 0.074, 0.0, 0.142, False), (0.118, 0.069, 0.012, 0.140, False), (Y_HEEL, 0.060, 0.036, 0.136, False)]
GUARD = 0.005  # how far the heel guard stands off the boot
GUARD_TOP = [(0.058, 0.40), (0.100, 0.50), (0.118, 0.53), (Y_HEEL, 0.53)]  # (y, top as a height share)
PLATE = (0.121, 0.139)  # the nozzle's mounting plate on the heel's back (y)
ZN, SEG = 0.098, 14  # the nozzle's axis height (level), vertices round it
# the nozzle's profile (radius, t from the plate's back face): three cones widening to 0.10 / 0.125 / 0.155, each a
# sharp step in from the one before; the 0.185 flange, 0.025 thick (both ways); the bore in to its floor
LIP, FLOOR = 0.0675, 0.165
STEPS = (0.068, 0.137)
NOZZLE = [(0.032, -0.012), (0.050, STEPS[0]), (0.043, STEPS[0]), (0.0625, STEPS[1]), (0.055, STEPS[1]), (0.0775, 0.206),
          (0.086, 0.206), (0.0925, 0.211), (0.0925, 0.226), (0.086, 0.231), (LIP, 0.231), (0.054, FLOOR)]
# the cuff round the ankle (radius across, height): base sunk in the boot, a big roll, the crease, a smaller roll over
# the top lip, the recessed dark floor; 5 % longer than wide. Every turn of the rolls stays under SMOOTH, so they shade
# round; the crease and the lip are sharp (inked)
CUFF = [(0.055, 0.105), (0.072, 0.119), (0.0835, 0.135), (0.081, 0.154), (0.068, 0.165), (0.0765, 0.180), (0.0775, 0.196),
        (0.069, 0.2125), (0.053, HEIGHT), (0.042, 0.207)]
CUFF_SEG = 12
SMOOTH = 44  # auto smooth (degrees): the brief's 38-45, under the 45 of a one-segment chamfer
OUTLINE_T = 0.0045


def grey(h, k=0.7):
    """The brief's cool grey, mostly as its warm twin: the game's grading turns such greys navy (the press, 2026-12-04)."""
    return mix(hexc(h), slate(h), k)


COLORS = [hexc("#E02A1E"), hexc("#F2F5F8"), grey("#9EA6B0"), grey("#22262E")]
RED, WHITE, GREY, DARK = range(len(COLORS))
RED_D, WHITE_D = hexc("#A31812"), hexc("#C8D1DC")
GREY_D, GREY_L, GLEAM = grey("#646C78"), grey("#BCC3CC"), hexc("#F2F5F8")
CORE = "#FFA51F"  # the Neon glow, yellow-orange
kit.INK = hexc("#0D0E12")  # the brief's ink, for the painter's strokes too
LIGHT = np.array((0.45, -0.75, 0.5)) / np.linalg.norm((0.45, -0.75, 0.5))


# ---------------------------------------------------------------- the boot (right, outer side +X)
def lean(z, slanted):
    return -(z - Z_MID) * math.tan(TILT) if slanted else 0.0


def ring(st):
    y, w, z0, h, sl = st
    return [V((u * w, y + lean(z0 + v * (h - z0), sl), z0 + v * (h - z0))) for u, v in SECTION]


def station(y):
    """The section at y between two stations (the boot's surface is straight between them)."""
    k = next(i for i in range(len(STATIONS) - 1) if STATIONS[i][0] <= y <= STATIONS[i + 1][0])
    a, b = STATIONS[k], STATIONS[k + 1]
    f = (y - a[0]) / (b[0] - a[0])
    return tuple(a[i] + (b[i] - a[i]) * f for i in range(4)) + (False,)


def guard_ring(y, vt, back=0.0):
    """The heel guard's section: the boot's side from the sole's edge up to the height share vt, both sides, pushed
    out by GUARD; closed straight across inside the boot."""
    _, w, z0, h, _ = station(y)
    xz = lambda u, v: np.array((u * w, z0 + v * (h - z0)))  # noqa: E731
    out = lambda d: np.array((d[1], -d[0])) / np.linalg.norm(d)  # noqa: E731
    a, b, c = xz(0.95, 0.08), xz(1.0, 0.30), xz(0.93, 0.58)
    top = b + (c - b) * (vt - 0.30) / 0.28
    n0, n1, n2 = out(a - xz(0.78, 0.0)), out(b - a), out(c - b)
    right = [p + n / np.linalg.norm(n) * GUARD for p, n in ((top, n2), (b, n1 + n2), (a, n0 + n1))]
    pts = [(-x, z) for x, z in right] + [(x, z) for x, z in reversed(right)]
    return [V((x, y + back, z)) for x, z in pts]


def ellipse(r, z, n=CUFF_SEG):
    return [V((r * math.cos(a), 1.05 * r * math.sin(a), z)) for a in (2 * math.pi * (k + 0.5) / n for k in range(n))]


def recolour(P, tag, test, mat):
    P.bm.normal_update()
    for f in P.bm.faces:
        if f[P.lt] == tag and test(f.calc_center_median(), f.normal):
            f[P.lm] = mat


def in_bore(c, n, side=1):
    """In the nozzle's bore (or on its floor): past the floor, inside the lip, facing the axis (side -1: away from it)."""
    return (c.y - PLATE[1] > FLOOR - 1e-4 and math.hypot(c.x, c.z - ZN) < LIP - 1e-4
            and side * (n.x * c.x + n.z * (c.z - ZN)) < 1e-6)


def boot():
    B, N = Part("RocketBoot_R"), Part("RocketBoot_R_CoreNeon")
    loft(B, [ring(st) for st in STATIONS], RED, tag=T("body"))
    # the heel guard over the lower back corner (its front top corner rounded off), the plate the nozzle sits on
    loft(B, [guard_ring(y, vt, GUARD if y == Y_HEEL else 0.0) for y, vt in GUARD_TOP], GREY, tag=T("guard"))
    box(B, (-0.036, 0.036), PLATE, (0.058, 0.134), GREY, tag=T("plate"))
    # the buckle: a long grey capsule across the band's lower part, on the outer side
    yc = sum(BAND) / 2 + lean(0.041, True)
    box(B, (0.074, WIDTH - 0.0925), (yc - 0.055, yc + 0.055), (0.030, 0.052), GREY, bev=0.006, tag=T("buckle"))
    # the nozzle: one closed piece, round the outside and into the bore; the bore and its floor graphite
    loft(B, [circle(V((0, PLATE[1] + t, ZN)), Y, r, SEG, phase=0) for r, t in NOZZLE], GREY, tag=T("nozzle"))
    recolour(B, T("nozzle"), in_bore, DARK)
    # the cuff, its floor dark; the strap on its outer side, pointing back, its end standing off
    loft(B, [ellipse(r, z) for r, z in CUFF], WHITE, tag=T("cuff"))
    recolour(B, T("cuff"), lambda c, n: math.hypot(c.x, c.y) < 0.01, DARK)
    r, z = 0.0815, 0.150  # the cuff's radius at the strap's height
    rings = []
    for deg, off, k in ((-15, 0.0, 0.7), (15, 0.0015, 1.0), (43, 0.004, 1.0), (70, 0.008, 0.75)):
        a = math.radians(deg)
        p, rad = V(((r + off) * math.cos(a), 1.05 * (r + off) * math.sin(a), z)), V((math.cos(a), math.sin(a), 0))
        rings.append([p - rad * 0.006 + Z * 0.010 * k, p + rad * 0.004 + Z * 0.007 * k, p + rad * 0.004 - Z * 0.007 * k,
                      p - rad * 0.006 - Z * 0.010 * k])  # a flat strap: its outer face flat, its edges chamfered
    loft(B, rings, GREY, tag=T("strap"))
    # the Neon disc, 3 mm off the bore's floor, facing out of the nozzle
    N.face(circle(V((0, PLATE[1] + FLOOR + 0.003, ZN)), Y, 0.050, SEG, phase=0), 0, tag=T("core"), out=V((0, 0, ZN)))
    return B, N


def trim(ol):
    """Outline faces nobody can see: inside the nozzle's bore (they would only cover the opening), the flat bottom
    (pressed onto the ground plane, inside the boot), over the cuff's floor (facing down, inside the cuff)."""
    bm = bmesh.new()
    bm.from_mesh(ol.data)
    bm.normal_update()
    gone = [f for f in bm.faces if in_bore(f.calc_center_median() + V((0, 0.01, 0)), f.normal, side=-1)
            or all(v.co.z < 1e-6 for v in f.verts) or (f.calc_center_median().z > 0.2 and f.calc_center_median().xy.length < 0.03)]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(ol.data)
    bm.free()


# ---------------------------------------------------------------- painting
def paint(c):
    x, y, z = c.P.T
    nz, l = c.N[:, 2], c.N @ LIGHT
    body, grey_ = on(c, "body"), c.mat == GREY
    k = math.tan(TILT)
    d0, d1 = ((y - BAND[0] + (z - Z_MID) * k) / math.hypot(1, k), (y - BAND[1] + (z - Z_MID) * k) / math.hypot(1, k))
    band = body & (d0 > 0) & (d1 < 0) & (z > 0.002)
    c.put(band, COLORS[WHITE])
    c.base = c.rgb.copy()
    red, white = (c.mat == RED) & ~band, (c.mat == WHITE) | band
    # flat two-tone cel shading: warm dark red under the boot and along the sole, the light grey in the cuff's creases
    dark = (nz < -0.25) | ((l < -0.12) & (nz < 0.55))
    sole = body & (z < 0.016) & (nz < 0.5)
    c.put(red & (dark | sole), RED_D)
    c.put(white & (dark | sole), WHITE_D)
    c.put(grey_ & (nz > 0.55), GREY_L)
    c.put(grey_ & dark, GREY_D)
    # a white gleam along the top of every nozzle ring, a dark collar where each cone comes out of the one before
    # (the reference's dark bands), a softer gleam on the small grey pieces
    noz, t = on(c, "nozzle") & grey_, y - PLATE[1]
    c.put(noz & (nz > 0.86), GLEAM, 0.9)
    c.put(noz & (((t > STEPS[0] - 1e-4) & (t < STEPS[0] + 0.012)) | ((t > STEPS[1] - 1e-4) & (t < STEPS[1] + 0.013))), GREY_D)
    c.put(on(c, "guard", "plate", "buckle", "strap") & (nz > 0.8), GLEAM, 0.5)
    # ink: the band's two edges, the cuff's crease and the edge of its floor (the stroke pass skips the cuff: its
    # 12 sides turn 30 degrees, past the painter's stroke threshold), a ring round the bore on the flange's back face
    cuff = on(c, "cuff")
    c.put(cuff & ((np.abs(z - CUFF[4][1]) < 0.0012) | ((z > 0.2) & (z < CUFF[-1][1] + 0.0022))), kit.INK)
    c.put(body & ((np.abs(d0) < 0.0019) | (np.abs(d1) < 0.0019)), kit.INK)
    c.put(noz & (t > NOZZLE[-2][1] - 0.001) & (np.hypot(x, z - ZN) < LIP + 0.0028), kit.INK)


def mirrored(o, name, mat, coll, smooth=True):
    bm = placed(o, [Matrix.Scale(-1, 4, X)])
    if smooth:
        return finish(bm, name, coll, mat, at=V((-XB, 0, 0)))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.location = (-XB, 0, 0)
    coll.objects.link(ob)
    return ob


def resmooth(o):
    """Auto smooth at SMOOTH instead of the kit's 38 degrees, weighted normals again."""
    clean(o.data)
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.set_sharp_from_angle(angle=math.radians(SMOOTH))
    select([o])
    o.modifiers.new("WN", "WEIGHTED_NORMAL").keep_sharp = True
    bpy.ops.object.modifier_apply(modifier="WN")


def volume(o):
    return sum(p.normal.dot(p.center) * p.area for p in o.data.polygons) / 3


def main():
    draft = "draft" in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for cl in list(bpy.data.collections):
        bpy.data.collections.remove(cl)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = "METRIC", 1.0
    coll, work = bpy.data.collections.new("RocketBoots_Comic_Roblox"), bpy.data.collections.new("Work")
    sc.collection.children.link(coll)
    sc.collection.children.link(work)
    B, N = boot()
    cull([[B]])
    olmat = material("Mat_RocketBoots_Outline", col=hexc("#0D0E12"))
    olr = outline("RocketBoot_R_Outline", [B], V(), OUTLINE_T, olmat, coll, floor=0.0)
    trim(olr)
    br = to_object(B, work, [])
    resmooth(br)
    cr = to_object(N, coll, [neon("Mat_RocketBoots_CoreNeon", CORE)])
    bpy.context.view_layer.update()
    # texels where they show: less under the sole and in the dark bore, more on the small grey pieces
    grow = {T("buckle"): 1.5, T("strap"): 1.5, T("plate"): 1.2, T("guard"): 1.2}

    def scale(o, isl):
        tag, mat = (o.data.attributes[a].data[isl[0].index].value for a in ("Tag", "Mat"))
        return grow.get(tag, 1.0) * (0.5 if mat == DARK or all(f.normal.z < -0.7 for f in isl) else 1.0)

    unwrap([br], scale=scale, margin=0.004)
    c = Paint([br], bake_ao([br], [], "AO_RocketBoots", (0.006, 0.07)), COLORS)
    c.coat(up=1.0, down=1.0)
    paint(c)
    c.edges(ink=0.0022, pale=0.0018, rough=20, glint=1.4, chamfer=0.7, skip=(T("cuff"),))
    c.shade(far=0.45, dark=0.84, pitch=0, near=0.3)
    px = c.image()
    px[-12:, -12:, :3] = kit.INK  # (nothing is unwrapped there) the outlines' corner, for a game copy that joins them in
    mat = material("Mat_RocketBoots", img=save_image(os.path.join(HERE, "Tex_RocketBoots.png"), px))
    for o in (br, cr):
        for a in ("Mat", "Tag", "Chamfer", "Solid"):
            if a in o.data.attributes:
                o.data.attributes.remove(o.data.attributes[a])
    br.data.materials.clear()
    br.data.materials.append(mat)
    work.objects.unlink(br)
    coll.objects.link(br)
    drop(work)
    for p in olr.data.uv_layers[0].data:
        p.uv = (0.993, 0.993)
    # the left boot: the right one mirrored in X, normals turned back out (the outline's back in)
    bl = mirrored(br, "RocketBoot_L", mat, coll)
    resmooth(bl)
    cl = mirrored(cr, "RocketBoot_L_CoreNeon", cr.data.materials[0], coll)
    oll = mirrored(olr, "RocketBoot_L_Outline", olmat, coll, smooth=False)
    for o in (br, cr, olr):
        o.location = (XB, 0, 0)
    ob = {o.name: o for o in (br, cr, olr, bl, cl, oll)}
    assert set(ob) == {"RocketBoot_R", "RocketBoot_R_CoreNeon", "RocketBoot_R_Outline", "RocketBoot_L", "RocketBoot_L_CoreNeon",
                       "RocketBoot_L_Outline"}, sorted(ob)
    bpy.context.view_layer.update()

    c0 = V((0, 0.04, 0.10))
    views = [("34", V((1.25, -1.15, 0.75)), c0, 50), ("side", V((2.0, 0.04, 0.14)), V((XB, 0.04, 0.11)), 60),
             ("ref", V((-1.6, -0.25, 0.22)), V((-XB, 0.04, 0.11)), 60), ("back", V((0.7, 1.7, 0.55)), V((0, 0.25, 0.10)), 50),
             ("top", V((0.25, -0.15, 2.0)), V((0, 0.04, 0.05)), 50), ("front", V((0, -1.9, 0.35)), V((0, 0, 0.10)), 50),
             ("nozzle", V((0.62, 0.78, 0.36)), V((XB, 0.26, 0.10)), 50), ("cuff", V((0.75, -0.30, 0.55)), V((XB, 0.0, 0.16)), 50)]
    preview(HERE, [(f"RocketBoots_{n}", a, b, f) for n, a, b, f in views], res=(1200, 900))
    preview(HERE, [("RocketBoots_scale", V((0.6, -3.4, 1.0)), V((0.45, 0, 0.6)), 40)], res=(1200, 900), stand=V((0.85, 0, 0)))
    body = sum(tris(o) for n, o in ob.items() if "Outline" not in n)
    print("TRIS", {n: tris(o) for n, o in ob.items()}, "body", body, "with outlines", sum(tris(o) for o in ob.values()))
    if draft:
        print("ZFIGHT", zfight([br, cr]))
        return
    outlines = [olr.name, oll.name]
    piv = {n: (XB if n.startswith("RocketBoot_R") else -XB, 0, 0) for n in ob}
    check(ob, outlines, (1200, 2400), 3600, pivots=piv, zfight=False)
    assert zfight([br, cr, bl, cl]) == 0, "z-fights"
    assert SEG in range(14, 17), "the nozzle's cylinders: 14-16 vertices"
    for s, b, cn in ((1, br, cr), (-1, bl, cl)):
        lo, hi = bounds([b, cn])
        for want, got in ((LENGTH, hi.y - lo.y), (WIDTH, hi.x - lo.x), (HEIGHT, hi.z - lo.z)):
            assert abs(got - want) < 0.002, (b.name, "size", want, got)
        assert abs(lo.z) < 1e-5, (b.name, "sole on Z = 0")
        up = [p for p in world(b) if p.y < Y_HEEL + 0.001]
        assert abs(max(p.y for p in up) - min(p.y for p in up) - UPPER) < 0.002, (b.name, "the upper is 0.42 long")
        tip = min(world(b), key=lambda p: p.y)
        assert abs(tip.x - s * XB) < 0.01 and tip.z < 0.05, (b.name, "the toe at -Y")
        tail = max(world(b), key=lambda p: p.y)
        assert abs(tail.z - ZN) < 0.095 and abs(hi.y - (Y_TIP + LENGTH)) < 1e-4, (b.name, "the nozzle at +Y")
        rim = [p for p in world(b) if abs(p.z - HEIGHT) < 1e-5]
        mid = sum(rim, V()) / len(rim)
        assert len(rim) == CUFF_SEG and abs(mid.x - s * XB) < 1e-4 and abs(mid.y) < 1e-4, (b.name, "the origin under the ankle opening")
        assert volume(b) > 0, (b.name, "normals in")
    for o in (olr, oll):
        assert volume(o) < 0, (o.name, "outline not inverted")
    assert abs(volume(bl) - volume(br)) < 1e-7, "L is not R's mirror image"
    lr, hr = bounds([br, cr, olr])
    ll, hl = bounds([bl, cl, oll])
    assert (V((-hr.x, lr.y, lr.z)) - ll).length < 1e-5 and (V((-lr.x, hr.y, hr.z)) - hl).length < 1e-5, "L is not R's mirror image"
    path = os.path.join(HERE, "RocketBoots.fbx")
    export(path, list(ob.values()))
    check_fbx(path, ob, 1, pivots=piv)
    for ol, o in ((olr, br), (oll, bl)):
        ol.parent = o
        ol.matrix_parent_inverse = o.matrix_world.inverted()
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    for im in bpy.data.images:
        if im.filepath:
            im.name = bpy.path.display_name_from_filepath(im.filepath)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "RocketBoots_Comic_Roblox.blend"), compress=True)
    print("DONE")


if __name__ == "__main__":
    main()
