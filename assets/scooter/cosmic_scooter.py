# "COSMIC" comic e-scooter for Roblox: 6 MeshParts (body, steering, two wheels, kickstand, lights), one 1024 atlas
# with baked two-tone AO, ink hatching, cel strokes, the COSMIC stem text, a dash screen and tyre tread, plus a
# black inverted-hull outline. Reuses the COSMIC bike's builder, unwrap, bake and outline (assets/bike).
# Headless (does not touch an open Blender session):
#   blender -b --factory-startup -P assets/scooter/cosmic_scooter.py
# Writes next to this file: CosmicScooter.fbx (texture embedded), Scooter_Albedo_1024.png, Scooter_Decal.png,
# cosmic_scooter.blend, preview_side.png, preview_34.png, preview_back.png.
# Axes: metres, +Z up, faces -Y, tyres rest on Z = 0. FBX pre-scaled to 1 stud = 0.28 m. Keep DoubleSided = false.
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bike"))
import cosmic_bike as cb  # noqa: E402
from cosmic_bike import Part, SQ2, X, bezier, cyl_x, hexc, line, loft, rho, tube, annulus  # noqa: E402

cb.HERE, cb.ALBEDO = HERE, "Scooter_Albedo_1024.png"

FRAME, STEM, TYRE = hexc("#343940"), hexc("#22262B"), hexc("#1A1D21")
ORANGE, CHROME, CH_HI, CH_SH = hexc("#FF5A1F"), hexc("#C8D4DE"), hexc("#FFFFFF"), hexc("#5D6B78")
AMBER, LIGHT, RED, SCREEN = hexc("#FFB81C"), hexc("#F2F6FA"), hexc("#E62429"), hexc("#0E1820")

# ---------------------------------------------------------------- layout (side view y, z)
R_OUT, TW, TH = 0.125, 0.045, 0.032  # tyre: outer radius, half width, radial half height (fat 10")
R_MAJ = R_OUT - TH * math.cos(math.pi / 8)  # the 8-sided tyre's tread face lands exactly on Z = 0
FRONT, REAR = V((0, -0.45, R_OUT)), V((0, 0.47, R_OUT))
AXIS = V((0, 0.21, 0.978)).normalized()  # steering axis, ~12 deg back, through the front hub
W = V((0, -AXIS.z, AXIS.y))  # perpendicular to the stem, pointing forward
BODY_PIVOT = V((0, 0, R_OUT))


def ax(t):
    return FRONT + AXIS * t


BAR = ax(1.10)
DISPLAY = BAR + V((0, 0, 0.016))
SEG = 2 * math.pi / 24
DEC_BOOST = {1: 2.0, 6: 2.5, 8: 2.0, 7: 1.4}  # Dec: 1 stem text, 5 tread, 6 screen, 7 deck mat, 8 reflector


def box(P, a, b, hs, hu, c, hull=False, paint=None):
    tube(P, [a, b], hs * SQ2, c, n=4, caps=(True, True), hull=hull, paint=paint, ry=hu * SQ2)


def fender(P, hub, a0, a1, seg, R, hw):
    prof = [(0, -hw), (0.0105, -0.58 * hw), (0.0135, 0), (0.0105, 0.58 * hw), (0, hw),
            (0.0045, 0.55 * hw), (0.0068, 0), (0.0045, -0.55 * hw)]
    rings, cents = [], []
    for k in range(seg + 1):
        d = rho(a0 + (a1 - a0) * k / seg)
        rings.append([P.v(hub + d * (R + dr) + X * x) for dr, x in prof])
        cents.append(hub + d * (R + 0.007))
    loft(P, rings, cents, STEM, caps=(True, True), hull=True)


def chrome(t, n):  # comic chrome: one hard white stripe toward the key light, shadow on the back
    if n.dot(V((0.6, -0.8, 0))) > 0.85:
        return CH_HI, 0
    if n.y > 0.5:
        return CH_SH, 0


# ---------------------------------------------------------------- parts
def body():
    P = Part("Scooter_Body", BODY_PIVOT, 0.010)
    # deck spine: neck out of the head tube, flat deck, kicktail up into the rear fender
    spine = (bezier(V((0, -0.39, 0.40)), V((0, -0.31, 0.25)), V((0, -0.28, 0.135)), V((0, -0.17, 0.135)), 5)
             + line(V((0, -0.17, 0.135)), V((0, 0.20, 0.135)), 3)[1:]
             + bezier(V((0, 0.20, 0.135)), V((0, 0.27, 0.135)), V((0, 0.31, 0.17)), V((0, 0.345, 0.222)), 3)[1:])
    size = [(0.034 + (0.115 - 0.034) * i / 5, 0.042 - 0.007 * i / 5) for i in range(6)] + [(0.115, 0.035)] * 3
    size += [(0.115 - 0.012 * i, 0.035 - 0.003 * i) for i in (1, 2, 3)]
    rings = []
    for p, (t, s, u), (w, h) in zip(spine, cb.frames(spine, False), size):
        k = 0.4 * h  # chamfered box section: flat top for the feet
        rings.append([P.v(p + s * x + u * y) for x, y in ((w, -h + k), (w, h - k), (w - k, h), (-w + k, h),
                                                           (-w, h - k), (-w, -h + k), (-w + k, -h), (w - k, -h))])
    m = len(spine) - 1
    loft(P, rings, spine, FRAME, caps=(False, True), hull=True,
         paint=lambda t, n: (TYRE, 7) if 5 / m < t < 8 / m and n.z > 0.8 else None)  # black grip mat
    box(P, V((0, 0.12, 0.171)), V((0, 0.17, 0.171)), 0.03, 0.003, ORANGE)  # orange tab at the back of the mat
    tube(P, line(ax(0.27), ax(0.43)), 0.036, FRAME, n=10, caps=(True, True), hull=True)  # head tube
    for sx in (1, -1):  # rear fork plates with amber side reflectors
        a, b = V((sx * 0.062, 0.29, 0.15)), REAR + X * sx * 0.062
        box(P, a, b, 0.008, 0.026, FRAME, hull=True)
        o = X * sx * 0.009
        box(P, a.lerp(b, 0.35) + o, a.lerp(b, 0.82) + o, 0.003, 0.009, AMBER, paint=lambda t, n: (AMBER, 8))
    cyl_x(P, REAR, -0.075, 0.075, 0.01, STEM, n=6)  # rear axle
    fender(P, REAR, math.radians(142), math.radians(-8), 10, 0.14, 0.05)
    return P


def steering():
    P = Part("Scooter_Steering", ax(0.35), 0.007)
    crown = ax(0.25)
    box(P, crown - X * 0.088, crown + X * 0.088, 0.02, 0.028, STEM, hull=True)
    tube(P, line(ax(0.245), ax(0.28)), 0.02, STEM)  # steerer between crown and head tube
    for sx in (1, -1):  # telescopic fork: chrome stanchions into dark lowers
        leg = X * sx * 0.066
        tube(P, line(ax(0.11) + leg, ax(0.25) + leg), 0.0125, CHROME, hull=True, paint=chrome)
        tube(P, line(ax(-0.025) + leg, ax(0.135) + leg, 2), 0.019, FRAME, caps=(True, True), hull=True)
    cyl_x(P, FRONT, -0.088, 0.088, 0.009, STEM, n=6)  # front axle
    box(P, ax(0.15), ax(0.245), 0.014, 0.008, STEM)  # fender bracket
    fender(P, FRONT, math.radians(62), math.radians(150), 6, 0.14, 0.042)
    box(P, ax(0.435), ax(0.505), 0.034, 0.038, FRAME, hull=True)  # folding block
    box(P, ax(0.445) + W * 0.04, ax(0.50) + W * 0.046, 0.013, 0.006, STEM)  # folding lever
    cyl_x(P, ax(0.44) + W * 0.03, -0.04, 0.04, 0.011, STEM, n=6)  # hinge pin
    tube(P, line(ax(0.50), ax(1.09), 4), 0.024, STEM, hull=True,
         paint=lambda t, n: (STEM, 1) if 0.15 < t < 0.85 and abs(n.x) > 0.35 else None)  # stem, COSMIC text
    box(P, DISPLAY - X * 0.036, DISPLAY + X * 0.036, 0.022, 0.03, STEM, hull=True,
        paint=lambda t, n: (SCREEN, 6) if n.z > 0.7 else None)  # display, screen on top
    tube(P, line(BAR - X * 0.275, BAR + X * 0.275), 0.014, STEM, caps=(True, True), hull=True)
    for sx in (1, -1):
        tube(P, line(BAR + X * sx * 0.175, BAR + X * sx * 0.28), 0.02, TYRE, caps=(True, True), hull=True)
    cyl_x(P, BAR + X * 0.15, -0.012, 0.012, 0.019, STEM, n=6)  # brake lever clamp (left)
    box(P, BAR + V((0.15, -0.02, -0.004)), BAR + V((0.255, -0.06, -0.018)), 0.006, 0.011, STEM)
    box(P, BAR + V((-0.165, -0.012, 0)), BAR + V((-0.165, -0.05, -0.012)), 0.012, 0.005, STEM)  # thumb throttle
    p0, p3 = BAR + V((-0.03, -0.02, 0)), ax(0.93) + W * 0.022 - X * 0.008
    cable = bezier(p0, p0 + V((-0.01, -0.13, -0.03)), p3 + W * 0.12 + AXIS * 0.06, p3, 8)
    tube(P, cable, 0.0065, ORANGE, n=6)  # orange cable loop, hex section, no outline
    return P


def wheel(name, hub, front):
    P = Part(name, hub, 0.010)
    ring = [hub + rho(2 * math.pi * k / 24) * R_MAJ for k in range(24)]
    tube(P, ring, TW, TYRE, n=8, closed=True, hull=True, ry=TH,
         paint=lambda t, n: (TYRE, 5) if n.dot(rho(2 * math.pi * t)) > 0.3 else None)
    if front:  # dark six-spoke rim
        annulus(P, hub, 0.054, 0.068, -0.03, 0.03, STEM, seg=20)
        cyl_x(P, hub, -0.042, 0.042, 0.022, FRAME, n=10)
        for k in range(6):
            d = rho(2 * math.pi * k / 6 + 0.2)
            box(P, hub + d * 0.018, hub + d * 0.058, 0.011, 0.008, STEM)
    else:  # closed hub-motor shell
        cyl_x(P, hub, -0.036, 0.036, 0.068, STEM, n=20)
        for sx in (1, -1):
            annulus(P, hub, 0.03, 0.05, sx * 0.036, sx * 0.041, FRAME, seg=16)
        cyl_x(P, hub, -0.046, 0.046, 0.016, STEM, n=8)
    return P


def kickstand():
    k = V((0.075, -0.02, 0.098))  # hinge under the deck, left side
    P = Part("Scooter_Kickstand", k, 0)
    box(P, k - X * 0.012, k + X * 0.012, 0.012, 0.014, STEM)
    end = V((0.092, 0.20, 0.09))
    tube(P, [k + X * 0.008, end], 0.008, STEM, n=6, caps=(False, True))
    box(P, end + V((0, -0.01, 0)), end + V((0, 0.012, 0)), 0.014, 0.006, STEM)
    return P


def lights():
    P = Part("Scooter_Lights", BODY_PIVOT, 0)
    box(P, ax(0.30) + W * 0.035, ax(0.41) + W * 0.035, 0.012, 0.007, LIGHT)  # vertical LED on the head tube
    a = math.radians(22)
    c, tau = REAR + rho(a) * 0.155, V((0, -math.sin(a), math.cos(a)))
    box(P, c - tau * 0.013, c + tau * 0.013, 0.022, 0.006, RED)  # tail lamp on the fender
    return P


# ---------------------------------------------------------------- decal image + UVs
def make_decal():
    """1024 RGBA: COSMIC (top quarter), dash screen (bottom-left), tread band (bottom-right)."""
    cos = cb.make_decal()
    c = np.empty(len(cos.pixels), np.float32)
    cos.pixels.foreach_get(c)
    img = np.zeros((1024, 1024, 4), np.float32)
    img[768:] = c.reshape(256, 1024, 4)
    s = img[:256, :256]  # rows go up; top of the screen is away from the rider
    s[:] = (*hexc("#2A3138"), 1)
    s[16:240, 16:240] = (*SCREEN, 1)
    cyan, green = (*hexc("#7FE9FF"), 1), (*hexc("#7CFF4F"), 1)
    for x0, segs in ((40, "abged"), (134, "afgcd")):  # 7-segment "25"
        y0, w, h, t = 36, 72, 124, 16
        r = {"a": (y0 + h - t, y0 + h, x0, x0 + w), "d": (y0, y0 + t, x0, x0 + w),
             "g": (y0 + h // 2 - t // 2, y0 + h // 2 + t // 2, x0, x0 + w),
             "f": (y0 + h // 2, y0 + h, x0, x0 + t), "b": (y0 + h // 2, y0 + h, x0 + w - t, x0 + w),
             "e": (y0, y0 + h // 2, x0, x0 + t), "c": (y0, y0 + h // 2, x0 + w - t, x0 + w)}
        for k in segs:
            y1, y2, x1, x2 = r[k]
            s[y1:y2, x1:x2] = cyan
    s[178:224, 56:192] = cyan  # battery outline, nub, four bars
    s[184:218, 62:186] = (*SCREEN, 1)
    s[192:210, 192:202] = cyan
    for i in range(4):
        s[189:213, 68 + i * 29:91 + i * 29] = green
    y, x = np.mgrid[0:256, 384:1024]  # tread: diagonal grooves, period 128 px (the tile is 256 wide)
    ph = (x + 2.7 * y) % 128
    band = img[:256, 384:]
    band[ph < 24] = (*hexc("#07080A"), 1)
    band[(ph >= 24) & (ph < 30)] = (*hexc("#3A4149"), 1)
    im = bpy.data.images.new("Scooter_Decal", 1024, 1024, alpha=True)
    im.pixels.foreach_set(img.ravel())
    im.filepath_raw, im.file_format = os.path.join(HERE, "Scooter_Decal.png"), "PNG"
    im.save()
    return im


def decal_uv(P):
    P.bm.loops.layers.uv.new("UVMap")  # first, so it is the FBX's UV0
    uv = P.bm.loops.layers.uv.new("Decal")
    a = ax(0.50)
    for f in P.bm.faces:
        k = f[P.dec]
        fc = f.calc_center_median()
        sx = 1 if fc.x > 0 else -1
        if k == 5:
            q = fc - P.pivot
            base = math.floor(math.atan2(q.z, q.y) / SEG) * SEG
        for lp in f.loops:
            p = lp.vert.co
            if k == 1:  # reads top to bottom on both sides
                u = (0.385 - (p - a).dot(AXIS)) / 0.17
                lp[uv].uv = (u, 0.75 + 0.25 * (0.5 + (p - a).dot(-W * sx) / 0.05))
            elif k == 5:  # one tread tile per tyre segment
                q = p - P.pivot
                du = ((math.atan2(q.z, q.y) - base + math.pi) % (2 * math.pi) - math.pi) / SEG
                lp[uv].uv = (0.5 + 0.25 * du, 0.25 * (0.5 + q.x / 0.092))
            elif k == 6:  # upright for the rider (rider looks toward -Y, right hand at -X)
                q = p - DISPLAY
                lp[uv].uv = (0.25 * (0.5 - q.x / 0.072), 0.25 * (0.5 - q.y / 0.06))
            else:
                lp[uv].uv = (-5, -5)


def boost(me):
    """Text, screen, reflectors and the deck mat get more texel density."""
    bm = bmesh.new()
    bm.from_mesh(me)
    uv, dec = bm.loops.layers.uv["UVMap"], bm.faces.layers.int["Dec"]
    for isl in cb.uv_islands(bm, uv):
        k = max(DEC_BOOST.get(f[dec], 1) for f in isl)
        if k > 1:
            loops = [lp for f in isl for lp in f.loops]
            c = sum((lp[uv].uv for lp in loops), V((0, 0))) / len(loops)
            for lp in loops:
                lp[uv].uv = c + (lp[uv].uv - c) * k
    bm.to_mesh(me)
    bm.free()


cb.boost = boost  # cb.unwrap calls it


# ---------------------------------------------------------------- checks, preview, export
def check(objs):
    lo, hi = V((9, 9, 9)), V((-9, -9, -9))
    for o in objs:
        me = o.data
        hl = me.attributes["Hull"].data
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        assert n < 1200, f"{o.name} has {n} tris"
        body = {i for p in me.polygons if hl[p.index].value != 2 for i in p.vertices}
        for i in body:
            co = o.matrix_world @ me.vertices[i].co
            lo, hi = V(map(min, lo, co)), V(map(max, hi, co))
        if "Wheel" in o.name:
            assert abs(min((o.matrix_world @ me.vertices[i].co).z for i in body)) < 1e-4, o.name
    dims = hi - lo
    print(f"size  length {dims.y:.3f}  height {dims.z:.3f}  width {dims.x:.3f}  (studs {dims.y / 0.28:.2f} x {dims.z / 0.28:.2f})")
    assert 1.1 < dims.y < 1.3 and 1.18 < hi.z < 1.26 and abs(lo.z) < 1e-4


def preview():
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_backface_culling, sh.show_object_outline = "FLAT", "TEXTURE", True, False
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = 1000, 1100
    sc.render.film_transparent = False
    sc.world = sc.world or bpy.data.worlds.new("W")
    sc.world.color = (0.62, 0.72, 0.82)
    cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    target = V((0, 0.03, 0.6))
    for name, pos, ortho in (("side", V((4, 0.03, 0.62)), 1.42), ("34", V((1.7, -2.3, 0.45)), 0),
                             ("back", V((-1.5, 2.0, 1.7)), 0)):
        cam.location = pos
        cam.rotation_euler = (target - pos).to_track_quat("-Z", "Y").to_euler()
        cam.data.type = "ORTHO" if ortho else "PERSP"
        cam.data.ortho_scale, cam.data.lens = ortho or 1, 50
        sc.render.filepath = os.path.join(HERE, f"preview_{name}.png")
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    coll = bpy.data.collections.new("CosmicScooter")
    bpy.context.scene.collection.children.link(coll)
    parts = [body(), steering(), wheel("Scooter_Wheel_Front", FRONT, True), wheel("Scooter_Wheel_Rear", REAR, False),
             kickstand(), lights()]
    for P in parts:  # no n-gons: tube caps become triangles
        bmesh.ops.triangulate(P.bm, faces=[f for f in P.bm.faces if len(f.verts) > 4], ngon_method="BEAUTY")
        decal_uv(P)
    objs = [cb.to_object(P, coll) for P in parts]
    cb.unwrap(objs)
    img = cb.bake(objs, make_decal())
    img.name = "Scooter_Albedo"
    mat = cb.final_material(img)
    mat.name = "Scooter_Toon"
    for o in objs:
        cb.add_hull(o)
        me = o.data
        me.uv_layers.remove(me.uv_layers["Decal"])
        me.color_attributes.remove(me.color_attributes["Col"])
        me.materials.clear()
        me.materials.append(mat)
    objs[1]["steer_axis"] = tuple(AXIS)  # HingeConstraint axis for steering (Blender axes)
    cb.report(objs)
    check(objs)
    preview()
    cb.select(objs)
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(HERE, "CosmicScooter.fbx"), use_selection=True, object_types={"MESH"},
        use_mesh_modifiers=True, mesh_smooth_type="OFF", use_triangles=True, path_mode="COPY",
        embed_textures=True, add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y",
        global_scale=1 / 28)  # Roblox reads this FBX as cm (1 m = 100 studs); 1/28 gives 1 stud = 0.28 m
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "cosmic_scooter.blend"))


main()
