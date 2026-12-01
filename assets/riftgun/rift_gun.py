# Comic (cel-shaded) rift / warp launcher for Roblox, no logos or lettering: builds, paints, checks, renders and exports.
#   blender -b --factory-startup -P assets/riftgun/rift_gun.py [-- draft [view ...]]
# Writes next to this file: RiftGun.fbx (texture embedded), Tex_RiftGun.png (1024), rift_gun.blend, preview_*.png.
# Built in decimetres like the ray gun (assets/raygun/ray_gun.py, whose helpers it reuses) and scaled at the end.
# +Z up, fires along -Y, the origin in the middle of the inner grip. Symmetric: the +X half is painted and mirrored.
# Its own design, not the reference's: a faceted three-plate shell with skirts (no smooth egg), a cage of four X ribs
# round a crystal (no glass tube), four short X emitters (no thin claws), two short ribbed cables tight to the sides,
# a chevron LED bar on the spine (no round light), a square guard under the cage (no spoon).
import math
import os
import sys

HERE_ = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE_, "..", "comic"), os.path.join(HERE_, "..", "raygun")]
from kit import *  # noqa: E402,F403
from red_coupe import both, mirrored_copy  # noqa: E402
from ray_gun import Soft, oval  # noqa: E402

HERE, SMALL = HERE_, 0.1
WHITE, SHADE, ACCENT = hexc("#E8EEF5"), hexc("#BAC6D6"), hexc("#25A9C2")
GRAPH = mix(hexc("#232833"), slate("#232833"), 0.7)
NEON = "#1CE8FF"
WH, DK = range(2)
T_NONE, T_SHELL, T_CORE, T_RING, T_RIB, T_PLATE, T_GUARD, T_BARREL, T_FIN, T_ARM, T_ARMPLATE, T_CABLE, T_CRING, \
    T_SOCKET, T_VENT, T_FRAME, T_GRIP, T_TRIGGER, T_PLUG = range(19)

ZA = 0.9  # the barrel's axis over the grip's middle
AX = V((0, 1, 0))
XW, ZH, CUT, WALL = 1.2, 1.1, 0.40, 0.12  # the shell's half width and half height, its top corners' cut, its thickness
SEGS = ([(-1.40, 0.92), (-1.18, 1.0), (-0.56, 1.0)], [(-0.48, 1.0), (0.76, 1.0)], [(0.84, 1.0), (1.30, 0.86), (1.80, 0.52)])
LEAN, GRIP_L = math.radians(14), 1.02
EMIT = [math.radians(45 + 90 * k) for k in range(4)]
ARM = [(-4.30, 0.66), (-4.95, 0.86), (-5.46, 0.84), (-5.74, 0.56)]  # (y, radius) along an emitter
CABLE = [(1.26, -0.80), (1.26, -1.75), (1.22, -2.55), (1.10, -3.10), (0.92, -3.45)]  # (x, y) at the axis' height
LED_Y = 0.14


def rings(c, d, rows, n, phase=0.5):
    return [circle(c + V(d).normalized() * t, d, r, n, phase) for t, r in rows]


def shell_xz():
    """The shell's cross-section (x, z about the axis): an open-bottomed faceted hexagon, outer edge then inner."""
    R = [(0.82 * XW, -ZH), (XW, -0.40 * ZH), (XW, ZH - CUT), (XW - CUT, ZH)]
    out = [V(p) for p in R + [(-x, z) for x, z in reversed(R)]]
    left = lambda a, b: V((-(b - a).normalized().y, (b - a).normalized().x))  # inwards: left of the way round
    inn = []
    for i, p in enumerate(out):
        if i in (0, len(out) - 1):  # the feet: on the offset line, level with the outer foot
            a, b = (out[0], out[1]) if i == 0 else (out[-2], out[-1])
            q, d = p + left(a, b) * WALL, b - a
            inn.append(q + d * ((p.y - q.y) / d.y))
        else:
            n1, n2 = left(out[i - 1], p), left(p, out[i + 1])
            m = (n1 + n2).normalized()
            inn.append(p + m * (WALL / m.dot(n1)))
    return out + inn[::-1]


def oct_xz(xw, top, bot, c):
    return [(xw, bot + c), (xw, top - c), (xw - c, top), (c - xw, top), (-xw, top - c), (-xw, bot + c), (c - xw, bot), (xw - c, bot)]


def at(pts, y, s=1.0):
    return [V((x * s, y, ZA + z * s)) for x, z in pts]


def radial(a):
    """Out from the axis at angle a (0 = +X, 90 = up), and round it."""
    return V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a)))


def swept(rows, half_t, half_n, t):
    """Rectangles along a path in the plane of the axis and r: rows = (point, direction, outward normal)."""
    return [[p + t * i * half_t + n * j * half_n for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p, d, n in rows]


def path_rows(pts):
    """(point, direction) with the direction averaged at the bends."""
    return [(p, (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()) for i, p in enumerate(pts)]


def build():
    P, glow, glass = Soft("RiftGun"), Part("RiftGun_Energy_Neon"), Part("RiftGun_CoreGlass")
    A = V((0, 0, ZA))
    # ---- rear shell: three faceted plates with skirts, the dark body inside them, a vent panel and the cable sockets
    prof = shell_xz()
    for seg in SEGS:
        loft(P, [at(prof, y, s) for y, s in seg], WH, bev=0.03, tag=T_SHELL)
    shrink = lambda y: next(s0 + (s1 - s0) * (y - y0) / (y1 - y0) for (y0, s0), (y1, s1) in zip(SEGS[2], SEGS[2][1:]) if y0 <= y <= y1 + 1e-6)
    core = [(-1.38, 0.92), (0.84, 1.0), (1.30, 0.86), (1.74, shrink(1.74))]
    loft(P, [at(oct_xz((XW - WALL) * s + 0.02, (ZH - WALL) * s + 0.02, -0.45, CUT * s), y) for y, s in core], DK, tag=T_CORE, outline=False)
    obox(P, V((1.215, 0.14, ZA + 0.05)), (X, Y, Z), (0.035, 0.38, 0.28), DK, bev=0.02, tag=T_VENT, outline=False)
    obox(P, V((1.27, -0.92, ZA)), (X, Y, Z), (0.13, 0.20, 0.18), DK, bev=0.025, tag=T_SOCKET, outline=False)
    obox(P, V((0, LED_Y, ZA + ZH)), (X, Y, Z), (0.24, 0.55, 0.035), DK, bev=0.015, tag=T_FRAME, outline=False)
    # ---- core cage: two base rings, four bowed X ribs with white plates, the crystal, the glass, the guard below
    cyl(P, A + AX * -1.34, A + AX * -1.66, 0.98, 16, DK, bev=0.03, tag=T_RING)
    cyl(P, A + AX * -3.34, A + AX * -3.62, 0.98, 16, DK, bev=0.03, tag=T_RING)
    rib_r = lambda y: 0.90 + 0.20 * (1 - abs(y + 2.5) / 1.0)
    for a in EMIT:
        r, t = radial(a)
        loft(P, [[A + AX * y + r * (rib_r(y) + j) + t * i for i, j in ((-0.12, -0.09), (0.12, -0.09), (0.12, 0.09), (-0.12, 0.09))] for y in (-1.50, -2.50, -3.50)],
             DK, bev=0.025, tag=T_RIB)
        loft(P, [[A + AX * y + r * (rib_r(y) + 0.12 + j) + t * i for i, j in ((-0.15, -0.035), (0.15, -0.035), (0.15, 0.035), (-0.15, 0.035))] for y in (-2.18, -2.50, -2.82)],
             WH, bev=0.015, tag=T_PLATE, outline=False)
    loft(glow, rings(A, AX, [(-1.62, 0.10), (-1.95, 0.36), (-2.50, 0.42), (-3.05, 0.36), (-3.38, 0.10)], 8, 0.0), 0)
    tube(glass, [A + AX * -1.64, A + AX * -3.36], 0.62, 0, n=12)
    loft(P, [at([(0.70, 0.08 - 0.86), (0.55, -0.08 - 0.86), (-0.55, -0.08 - 0.86), (-0.70, 0.08 - 0.86)], y) for y in (-1.85, -3.05)], WH, bev=0.03, tag=T_GUARD)
    # ---- barrel: stepped, a deep muzzle cup with a glowing ring round a dark plug, cooling fins
    loft(P, rings(A, AX, [(-4.95, 0.40), (-5.42, 0.50), (-5.40, 0.62), (-5.32, 0.67), (-4.50, 0.70), (-4.46, 0.80), (-3.84, 0.80),
                          (-3.80, 0.86), (-3.58, 0.86)], 16), DK, tag=T_BARREL)
    for y in (-4.58, -4.80):  # both behind the cup's floor (-4.95): a fin is a solid disc
        cyl(P, A + AX * y, A + AX * (y - 0.09), 0.77, 16, DK, tag=T_FIN, outline=False)
    cyl(glow, A + AX * -4.91, A + AX * -4.99, 0.36, 16, 0)
    cyl(P, A + AX * -4.90, A + AX * -5.10, 0.15, 8, DK, tag=T_PLUG, outline=False)
    # ---- four emitters in an X: chunky, past the muzzle, bent hard in towards the line of fire; white plates, glowing tips
    for a in EMIT:
        r, t = radial(a)
        pts = [A + AX * y + r * rr for y, rr in ARM]
        rows = [(p, d, (r - d * r.dot(d)).normalized()) for p, d in path_rows(pts)]
        loft(P, swept(rows, 0.13, 0.10, t), DK, bev=0.025, tag=T_ARM)
        mid = (pts[0] + pts[1]) / 2
        prow = [(p + n * 0.13, d, n) for p, d, n in [(mid, rows[1][1], rows[1][2])] + rows[1:3]]
        loft(P, swept(prow, 0.155, 0.035, t), WH, bev=0.015, tag=T_ARMPLATE, outline=False)
        p, d, n = rows[-1]
        obox(glow, p + d * 0.005, (t, n, d), (0.07, 0.05, 0.03), 0)
    # ---- two short ribbed cables from the sockets into the cage's front ring
    pts = [V((x, y, ZA)) for x, y in CABLE]
    loft(P, [circle(p, d, 0.11, 8) for p, d in path_rows(pts)], DK, tag=T_CABLE)
    seg = list(zip(pts, pts[1:]))
    for k, y in enumerate((-1.95, -2.35, -2.75)):
        a, b = next((a, b) for a, b in seg if b.y <= y <= a.y)
        c = a.lerp(b, (a.y - y) / (a.y - b.y))
        cyl(P, c - (b - a).normalized() * 0.045, c + (b - a).normalized() * 0.045, 0.145, 8, WH, tag=T_CRING, outline=False)
    # ---- the inner grip (its middle on the origin), a trigger hanging from the body in front of it
    down = V((0, math.sin(LEAN), -math.cos(LEAN)))
    top = -down * (GRIP_L / 2)
    loft(P, [oval(top + down * (t * GRIP_L), down, x, w, front=f) for t, x, w, f in [(0.0, 0.19, 0.24, 1.0), (0.16, 0.20, 0.25, 1.0), (0.27, 0.21, 0.27, 1.10), (0.38, 0.21, 0.27, 0.80), (0.49, 0.21, 0.27, 1.10),
                                (0.60, 0.21, 0.27, 0.80), (0.71, 0.21, 0.27, 1.10), (0.82, 0.21, 0.27, 0.85), (0.93, 0.25, 0.32, 1.05), (1.0, 0.22, 0.28, 1.0)]], DK, tag=T_GRIP, outline=False)
    grip_mid = (top + (top + down * GRIP_L)) / 2
    obox(P, V((0, -0.40, 0.31)), (X, V((0, 1, 0.25)), V((0, -0.25, 1))), (0.05, 0.05, 0.14), WH, bev=0.015, tag=T_TRIGGER, outline=False)
    # ---- the LED bar: four chevrons pointing forward, sitting in the dark frame on the spine
    chev = [(0, -0.10), (0.16, 0.02), (0.16, 0.09), (0, -0.03), (-0.16, 0.09), (-0.16, 0.02)]
    for k in range(4):
        y0 = LED_Y - 0.36 + 0.24 * k
        loft(glow, [[V((x, y0 + y, ZA + ZH + z)) for x, y in chev] for z in (0.01, 0.06)], 0)
    cull([[P, glow, glass]])
    bmesh.ops.bisect_plane(P.bm, geom=P.bm.verts[:] + P.bm.edges[:] + P.bm.faces[:], dist=1e-5, plane_co=(0, 0, 0), plane_no=(-1, 0, 0), clear_outer=True)
    return P, glow, glass, grip_mid


def paint(c):
    x, y, z = c.P.T
    tag, Nx, Nz = c.tag, c.N[:, 0], c.N[:, 2]
    side = np.abs(Nx) > 0.55
    zr = z - ZA
    a = np.degrees(np.arctan2(zr, x))  # about the barrel's axis: 90 is the top
    # white plates: cool shade on what faces down and on the lower facets, a clean light on the top chamfers
    white = c.mat == WH
    c.put(white & (Nz < -0.25), SHADE)
    c.put(white & side & (zr < -0.20), SHADE)
    c.put(white & (Nz > 0.45) & (np.abs(Nx) > 0.3), 1.04)
    shell = tag == T_SHELL
    c.put(shell & side & (np.abs(zr - 0.46) < 0.045), ACCENT)  # the accent stripe along both sides
    c.put(shell & side & (np.abs(zr - 0.40) < 0.010), INK)
    for yy in (-1.08, -0.64, -0.40, 0.68, 0.92):  # bolts in the plates' corners
        c.rivet(shell & side, (XW, yy, ZA + 0.62), 0.04)
        c.rivet(shell & side, (XW, yy, ZA - 0.32), 0.04)
    c.put(shell & (Nz > 0.9) & (np.abs(y - LED_Y) < 0.65) & (np.abs(x - 0.32) < 0.012), INK)  # a seam beside the LED frame
    # dark parts: a light streak on what faces up, the barrel's top band, rings lit on their tops
    dark = c.mat == DK
    c.put(dark & np.isin(tag, (T_RIB, T_ARM, T_RING, T_CABLE, T_SOCKET, T_FIN)) & (Nz > 0.55), 1.8)
    barrel = tag == T_BARREL
    c.put(barrel & (np.abs(a - 58) < 6) & (np.hypot(x, zr) > 0.66), 1.9)
    c.put(barrel & (np.hypot(x, zr) < 0.60) & (y < -4.9), 0.55)  # the cup round the glow
    c.put(barrel & (np.abs(y + 4.48) < 0.02) & (np.hypot(x, zr) > 0.66), INK)
    vent = (tag == T_VENT) & side
    s = np.mod(y - 0.14 + 0.38, 0.12)
    c.put(vent & (np.abs(zr - 0.05) < 0.21) & (np.abs(y - 0.14) < 0.32) & (s < 0.045), INK)
    c.put(vent & (np.abs(zr - 0.05) < 0.21) & (np.abs(y - 0.14) < 0.32) & (np.abs(s - 0.07) < 0.014), 1.9)
    cr = tag == T_CRING
    c.put(cr & (Nz < 0), SHADE)
    # emitter plates: a short ink notch near the tip; the guard has an accent chevron
    ap = tag == T_ARMPLATE
    c.put(ap & (np.abs(y + 5.30) < 0.02), INK)
    gd = (tag == T_GUARD) & (Nz < -0.9)
    c.put(gd & (np.abs(y + 2.45 + 0.45 * np.abs(x)) < 0.05), ACCENT)
    # grip: ink in the finger grooves, a light streak down its back
    g = tag == T_GRIP
    dn = np.array((0, math.sin(LEAN), -math.cos(LEAN)))
    h = -dn * (GRIP_L / 2)
    u = (c.P - h) @ dn / GRIP_L
    w = (c.P - h) @ np.array(X.cross(V(dn)).normalized())
    for t in (0.38, 0.60, 0.82):
        c.put(g & (np.abs(u - t) < 0.018) & (w < -0.10), INK)
    c.put(g & (w > 0.12) & (np.abs(x - 0.06) < 0.035), 1.7)
    c.put(g & (u > 0.86) & (np.abs(u - 0.90) < 0.012), INK)
    c.put((tag == T_TRIGGER) & (Nz < 0.2), SHADE)


NAMES = ["RiftGun_Body", "RiftGun_CoreGlass", "RiftGun_Energy_Neon", "RiftGun_Outline"]
C0 = (0, -0.20, 0.07)
VIEWS = (("34", (1.00, -1.20, 0.43), C0, 46), ("side", (1.95, -0.20, 0.07), C0, 60), ("front", (0.18, -2.05, 0.17), C0, 58),
         ("back", (0.85, 1.00, 0.43), C0, 46), ("below", (0.90, -0.75, -0.87), C0, 44), ("top", (0.02, -0.20, 1.93), C0, 56),
         ("muzzle", (0.32, -1.05, 0.30), (0, -0.50, 0.09), 50))


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    coll, work = scene("RiftLauncher_Comic_Roblox")
    P, glow, glass, grip_mid = build()
    ol = outline("RiftGun_Outline", [P], V(), 0.048, material("Mat_RiftGun_Outline", col=hexc("#0D1014")), coll, floor=-99)
    ol.data.transform(Matrix.Scale(SMALL, 4))
    half = to_object(P, work, [])
    by_tag = {}
    for p, t in zip(half.data.polygons, half.data.attributes["Tag"].data):
        by_tag[t.value] = by_tag.get(t.value, 0) + len(p.vertices) - 2
    twin = mirrored_copy(half, work)
    bpy.context.view_layer.update()
    unwrap([half], lambda o, fs: 0.55 if all(f.normal.z < -0.7 for f in fs) else 1.0, margin=0.004, shape="CONVEX")
    ao = bake_ao([half], [twin], "AO", (0.06, 0.5))
    c = Paint([half], ao, [WHITE, GRAPH], lambda a, b: abs(a[0]) < 1e-3 and abs(b[0]) < 1e-3)
    c.coat(up=1.03, down=0.82)
    paint(c)
    c.edges(ink=0.022, pale=0.022, rough=1.6, glint=1.45, chamfer=0.75)
    c.shade(far=0.26, dark=0.80, pitch=0, near=0.30)
    px = c.image()
    px[-24:, -24:, :3] = INK  # (nothing is unwrapped there) the outline's corner, for a game copy that joins it to the gun
    img = save_image(os.path.join(HERE, "Tex_RiftGun.png"), px)
    body = finish(both(half), "RiftGun_Body", coll, material("Mat_RiftGun", img=img))
    ob = {"RiftGun_Body": body}
    gm = material("Mat_RiftGun_CoreGlass", col=hexc("#BDF6FF"), cull=False)
    b = next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Alpha"].default_value = 0.30
    try:
        gm.surface_render_method = "BLENDED"
    except (AttributeError, TypeError):
        gm.blend_method = "BLEND"
    for p, mat in ((glass, gm), (glow, neon("Mat_RiftGun_Energy_Neon", NEON))):
        o = to_object(p, work, [])
        bm = bmesh.new()
        bm.from_mesh(clean(o.data))
        ob[p.name] = finish(bm, p.name, coll, mat)
    ob["RiftGun_Outline"] = ol
    drop(work)
    for n, o in ob.items():
        o.name = n
        if n != "RiftGun_Outline":
            o.data.transform(Matrix.Scale(SMALL, 4))
    preview(HERE, VIEWS, [a for a in args if a != "draft"], res=(1400, 1100))
    if "draft" in args:
        print({n: tris(o) for n, o in ob.items()}, sum(tris(o) for n, o in ob.items() if n != "RiftGun_Outline"))
        print("half by tag", sorted(by_tag.items(), key=lambda kv: -kv[1]))
        return
    lo, hi = check(ob, ["RiftGun_Outline"], (1800, 3400), 5000)
    size = hi - lo
    assert abs(size.y - 0.76) < 0.004 and abs(size.x - 0.28) < 0.006 and abs(size.z - 0.26) < 0.006, ("size", size)
    assert grip_mid.length < 1e-6, "the origin is in the grip's middle"
    neon_y = [p.y for p in world(ob["RiftGun_Energy_Neon"])]
    assert min(neon_y) < -0.57 and max(p.y for p in world(body)) > 0.17, "the emitters are at the front (-Y), the shell at the back"
    export(os.path.join(HERE, "RiftGun.fbx"), list(ob.values()))
    check_fbx(os.path.join(HERE, "RiftGun.fbx"), ob, 1)
    uv = ol.data.uv_layers[0] if ol.data.uv_layers else ol.data.uv_layers.new()
    uv.name = body.data.uv_layers[0].name
    for loop in uv.data:
        loop.uv = (0.993, 0.993)
    for n in NAMES[1:]:
        ob[n].parent = body
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "rift_gun.blend"), compress=True)
    print("DONE")


if __name__ == "__main__":
    main()
