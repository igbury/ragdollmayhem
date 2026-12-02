# Comic (cel-shaded) shrink-ray gun for Roblox, no lettering of any kind: builds, paints, checks, renders and exports.
#   blender -b --factory-startup -P assets/raygun/ray_gun.py [-- draft [view ...]]
# Writes next to this file: RayGun.fbx (texture embedded), Tex_RayGun.png (1024), ray_gun.blend, preview_*.png.
# draft: renders only. The brief's checklist is asserted here and on the re-imported FBX.
# Built ten times its size (decimetres for metres: the builder's tolerances are a vehicle's) and scaled at the end.
# +Z up, fires along -Y, the origin in the middle of the rear grip. Symmetric: the +X half is painted and mirrored.
# Glowing parts are three meshes, one per colour (a Neon MeshPart has one colour): lens, power ring, side cores.
import math
import os
import sys

HERE_ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE_, "..", "comic"))
from kit import *  # noqa: E402,F403
from red_coupe import both, mirrored_copy  # noqa: E402

HERE, SMALL = HERE_, 0.1
TEAL_C, TEAL_D, TEAL_L = hexc("#1F8A8C"), hexc("#0D4A52"), hexc("#82F0EC")
GRAPH_C = mix(hexc("#242930"), slate("#242930"), 0.7)
TE, DK = range(2)
COLORS = [TEAL_C, GRAPH_C]
# texture suffix: body base, its shadow, its gleam, the glow (lens, power ring, side cores). "" is the brief's model;
# _Blue (Shrink Ray) and _Red (Grow Ray) are the game's, same meshes (assets/weapons/export_textured.py).
PALETTES = {
    "": (TEAL_C, TEAL_D, TEAL_L, ("#1FE074", "#C7FFDA", "#D4E84A")),
    "_Blue": (hexc("#2F6FD8"), hexc("#173A84"), hexc("#94C8FF"), ("#38B6FF", "#D2F0FF", "#7FE6FF")),
    "_Red": (hexc("#D23A3A"), hexc("#7A1822"), hexc("#FFA08E"), ("#FF4A2E", "#FFD9C8", "#FFB43A")),
}
T_NONE, T_TUBE, T_BEZEL, T_RIB, T_GROOVE, T_SHOULDER, T_HUB, T_SOCKET, T_TEETH, T_TANK, T_TANKRIB, T_TAIL, T_ARMOR, \
    T_RAIL, T_NOZZLE, T_ARM, T_ARMRIB, T_HINGE, T_GRIP = range(19)

ZA = 2.24  # the barrel's axis over the grip's middle
AX = V((0, 1, 0))
LEAN, FLEAN = math.radians(16), math.radians(-10)  # rear grip leans back at the foot, the front one forward
GRIP_L, FGRIP_L = 1.45, 1.18


def rings(c, d, rows, n, phase=0.5):
    """Circles about axis d through c: (t along d, radius)."""
    return [circle(c + V(d).normalized() * t, d, r, n, phase) for t, r in rows]


def frame(d):
    """Across a grip running along d: X, and w (towards its back)."""
    d = V(d).normalized()
    return X, X.cross(d).normalized()


def oval(o, d, xw, dw, n=10, front=1.0):
    """An oval across d at o: half width xw, half depth dw; its front half (towards -w) scaled by `front`."""
    u, w = frame(d)
    pts = []
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        s = math.sin(a)
        pts.append(o + u * xw * math.cos(a) + w * dw * s * (front if s < 0 else 1.0))
    return pts


def oct8(o, d, xw, dw, c):
    """An octagon across d at o: half width xw, half depth dw, corners cut by c."""
    u, w = frame(d)
    return [o + u * a + w * b for a, b in ((xw, dw - c), (xw - c, dw), (c - xw, dw), (-xw, dw - c), (-xw, c - dw), (c - xw, -dw), (xw - c, -dw), (xw, c - dw))]


def toothed(c, d, r_out, r_in, teeth):
    """A ring of `teeth` square teeth about d: four points per tooth."""
    u, v = basis(d)
    pts = []
    for k in range(teeth):
        for j, r in ((0.0, r_out), (0.45, r_out), (0.5, r_in), (0.95, r_in)):
            a = 2 * math.pi * (k + j + 0.25) / teeth
            pts.append(c + (u * math.cos(a) + v * math.sin(a)) * r)
    return pts


class Soft(Part):
    """Its outline follows the bevelled pieces (on something this small the unbevelled corners would stick out)."""

    def add(self, b, mat, bev=0.0, outline=True, **kw):
        if outline:
            c = b.copy()
            bmesh.ops.recalc_face_normals(c, faces=c.faces[:])
            c.normal_update()
            if bev:
                bmesh.ops.bevel(c, geom=[e for e in c.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.45], offset=bev, offset_type="OFFSET",
                                segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
            c.verts.index_update()
            self.shells.append(([v.co.copy() for v in c.verts], [[v.index for v in f.verts] for f in c.faces]))
            c.free()
        super().add(b, mat, bev=bev, outline=False, **kw)


def grip(P, top, d, length, rows, mat, tag):
    """rows: (t as a share of length, half width, half depth, front scale): the finger grooves are on the front."""
    d = V(d).normalized()
    loft(P, [oval(top + d * (t * length), d, x, w, front=f) for t, x, w, f in rows], mat, tag=tag)


def build():
    P, lens, ring, core = Soft("RayGun"), Part("RayGun_Energy_Neon"), Part("RayGun_PowerRing_Neon"), Part("RayGun_Core_Neon")
    A = V((0, 0, ZA))
    # ---- barrel: the bezel's cup, the tube with its rounded front rim, the dark groove and the rear shoulder
    loft(P, rings(A, AX, [(-4.15, 0.84), (-4.40, 0.88), (-4.45, 0.99), (-4.33, 1.11), (-3.95, 1.37), (-3.70, 1.37)], 24), DK, tag=T_BEZEL)
    for k in range(12):  # chunky ribs on the bezel's slope
        a = math.radians(15 + 30 * k)
        r = V((math.cos(a), 0, math.sin(a)))
        a0, a1 = A + AX * -4.33 + r * 1.11, A + AX * -3.95 + r * 1.37
        along = (a1 - a0).normalized()
        out = r.cross(AX).cross(along).normalized()
        out = out if out.dot(r) > 0 else -out
        obox(P, (a0 + a1) / 2 + out * 0.03, (r.cross(AX), out, along), (0.075, 0.07, 0.23), DK, tag=T_RIB, outline=False)
    loft(P, rings(A, AX, [(-3.90, 1.30), (-3.86, 1.57), (-3.62, 1.57), (-3.55, 1.50), (-1.08, 1.50)], 24), TE, tag=T_TUBE)
    loft(P, rings(A, AX, [(-1.10, 1.25), (-0.72, 1.25)], 24), DK, tag=T_GROOVE)
    loft(P, rings(A, AX, [(-0.76, 1.42), (-0.70, 1.48), (-0.54, 1.48), (-0.32, 1.02)], 24), TE, tag=T_SHOULDER)
    # rails: a double pipe in a housing on each upper shoulder, dark nozzles past the rim
    for a in (math.radians(42), math.radians(138)):
        r, t = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a)))
        obox(P, A + r * 1.53 + AX * -2.50, (t, r, AX), (0.21, 0.11, 1.05), TE, bev=0.03, tag=T_RAIL, outline=False)
        for s in (-1, 1):
            c = A + r * 1.68 + t * (0.105 * s)
            cyl(P, c + AX * -1.42, c + AX * -3.70, 0.078, 8, TE, tag=T_RAIL, outline=False)
            cyl(P, c + AX * -3.66, c + AX * -4.02, 0.058, 8, DK, tag=T_NOZZLE, outline=False)
    # ---- rear: the drum hub, its side sockets, the ribbed tank on top, the tail cone
    H = A + AX * 0.35
    loft(P, rings(H, AX, [(-0.90, 0.62), (-0.70, 0.84), (-0.35, 0.92), (0.40, 0.92), (0.70, 0.82), (0.90, 0.60)], 16), TE, tag=T_HUB)
    for s in (-1, 1):
        sx = V((s, 0, 0))
        cyl(P, H + sx * 0.70, H + sx * 0.99, 0.43, 14, TE, bev=0.03, tag=T_SOCKET, outline=False)
        loft(P, [toothed(H + sx * 0.96, sx, 0.35, 0.29, 8), toothed(H + sx * 1.02, sx, 0.35, 0.29, 8)], DK, tag=T_TEETH, outline=False)
        loft(core, [circle(H + sx * 1.00, sx, 0.23, 14), circle(H + sx * 1.045, sx, 0.23, 14), circle(H + sx * 1.075, sx, 0.15, 14)], 0)
    up = V((0, 0.50, 0.866))
    tb = H + AX * 0.30 + V((0, 0, 0.62))
    cyl(P, tb, tb + up * 0.62, 0.25, 12, TE, bev=0.03, tag=T_TANK, outline=False)
    for t in (0.22, 0.36, 0.50):
        cyl(P, tb + up * (t - 0.035), tb + up * (t + 0.035), 0.30, 12, DK, tag=T_TANKRIB, outline=False)
    path = [(H + AX * 0.70 + V((0, 2.29 * s, -0.34 * s * s)), r) for s, r in ((0.0, 0.70), (0.2, 0.64), (0.4, 0.52), (0.6, 0.38), (0.8, 0.22), (1.0, 0.035))]
    dirs = [(path[min(i + 1, 5)][0] - path[max(i - 1, 0)][0]).normalized() for i in range(6)]
    loft(P, [circle(p, d, r, 12) for (p, r), d in zip(path, dirs)], DK, tag=T_TAIL)
    for a0, a1 in ((238, 302), (-32, 18), (162, 212)):  # top and side armour; the gaps show the dark vents
        rows = []
        for (p, r), d in list(zip(path, dirs))[:5]:
            u, v = basis(d)
            arc = [math.radians(a0 + (a1 - a0) * k / 3) for k in range(4)]
            ro, ri = r * 1.12 + 0.02, r * 0.85
            rows.append([p + (u * math.cos(a) + v * math.sin(a)) * ro for a in arc] + [p + (u * math.cos(a) + v * math.sin(a)) * ri for a in arc[::-1]])
        loft(P, rows, TE, tag=T_ARMOR)
    # ---- rear grip: ribbed arm from the hub, a teal hinge, the grip with finger grooves
    down = V((0, math.sin(LEAN), -math.cos(LEAN)))
    hinge = -down * (GRIP_L / 2)
    top = H + V((0, -0.12, -0.70))
    arm = hinge - top
    loft(P, [oct8(top + arm * t, arm, 0.19, 0.22, 0.06) for t in (0.0, 1.0)], DK, tag=T_ARM)
    for t in (0.30, 0.47, 0.64, 0.81):
        loft(P, [oct8(top + arm * (t + e), arm, 0.25, 0.28, 0.08) for e in (-0.05, 0.05)], TE, tag=T_ARMRIB, outline=False)
    cyl(P, hinge + X * 0.29, hinge - X * 0.29, 0.21, 10, TE, bev=0.03, tag=T_HINGE, outline=False)
    grip(P, hinge, down, GRIP_L, [(0.16, 0.20, 0.25, 1.0), (0.27, 0.21, 0.27, 1.10), (0.38, 0.21, 0.27, 0.80), (0.49, 0.21, 0.27, 1.10),
                                  (0.60, 0.21, 0.27, 0.80), (0.71, 0.21, 0.27, 1.10), (0.82, 0.21, 0.27, 0.85), (0.93, 0.25, 0.32, 1.05), (1.0, 0.22, 0.28, 1.0)], DK, T_GRIP)
    # ---- front grip under the barrel, leaning forward
    fdown = V((0, math.sin(FLEAN), -math.cos(FLEAN)))
    fh = V((0, -2.62, 0.40))
    loft(P, [oct8(p, d, 0.14, 0.17, 0.05) for p, d in ((A + V((0, -2.50, -1.38)), V((0, -0.1, -1))), (V((0, -2.52, 0.62)), V((0, -0.3, -1))), (fh, V((0, -0.3, -1))))], DK, tag=T_ARM)
    cyl(P, fh + X * 0.25, fh - X * 0.25, 0.18, 10, TE, bev=0.03, tag=T_HINGE, outline=False)
    grip(P, fh, fdown, FGRIP_L, [(0.18, 0.18, 0.23, 1.0), (0.31, 0.19, 0.25, 1.10), (0.45, 0.19, 0.25, 0.80), (0.59, 0.19, 0.25, 1.10),
                                 (0.73, 0.19, 0.25, 0.82), (0.88, 0.22, 0.29, 1.05), (1.0, 0.20, 0.26, 1.0)], DK, T_GRIP)
    # ---- glow: the lens in the bezel's cup, the segmented power ring in the groove
    loft(lens, rings(A, AX, [(-4.13, 0.86), (-4.24, 0.86), (-4.33, 0.60)], 24), 0)
    for k in range(12):
        a = math.radians(15 + 30 * k)
        r, t = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a)))
        obox(ring, A + r * 1.26 + AX * -0.91, (t, r, AX), (0.25, 0.05, 0.065), 0)
    cull([[P, lens, ring, core]])
    bmesh.ops.bisect_plane(P.bm, geom=P.bm.verts[:] + P.bm.edges[:] + P.bm.faces[:], dist=1e-5, plane_co=(0, 0, 0), plane_no=(-1, 0, 0), clear_outer=True)
    return P, *zip((lens, ring, core), PALETTES[""][3])


def paint(c, D, L):
    x, y, z = c.P.T
    tag, side = c.tag, abs(c.N[:, 0]) > 0.55
    teal = c.mat == TE
    a = np.degrees(np.arctan2(z - ZA, x))  # about the barrel's axis: 90 is the top
    barrel = np.isin(tag, (T_TUBE, T_SHOULDER, T_RAIL))
    # cel shading of the teal: dark lower third, a sharp light band on the upper shoulder, a second thin one
    c.put(teal & (c.N[:, 2] < -0.30), D)
    c.put(barrel & (a < -18), D)
    c.put(barrel & (abs(a - 52) < 7), L)
    c.put(barrel & (abs(a - 64) < 2.2), L)
    tube = tag == T_TUBE
    c.put(tube & (abs(y + 3.59) < 0.025), INK)  # the rim's crease
    for at in (-2.95, -1.95):  # panel seams, a light line under each
        c.put(tube & (abs(y - at) < 0.016) & (a > -60), INK)
        c.put(tube & (abs(y - at - 0.04) < 0.012) & (a > -18), L)
    for yy in (-3.25, -2.70, -2.25, -1.65):  # bolts along the side
        c.rivet(tube & side, (1.50, yy, ZA - 0.12), 0.055)
    # hub: a ring of light on its shoulder, darker underneath
    hub = tag == T_HUB
    b = np.degrees(np.arctan2(z - ZA, x))
    c.put(hub & (b < -25), D)
    c.put(hub & (abs(b - 55) < 8), L)
    sock = tag == T_SOCKET
    rr = np.hypot(y - (0.35), z - ZA)
    c.put(sock & side & (rr > 0.37), L)
    c.put(sock & side & (rr < 0.37) & (z < ZA - 0.05), D)
    c.put(sock & ~side & (z < ZA), D)
    tank = tag == T_TANK
    c.put(tank & (x > 0.12), D)
    c.put(tank & (abs(x - 0.03) < 0.05), L)
    # tail: light on the armour's top, dark vents ribbed across
    arm_ = tag == T_ARMOR
    c.put(arm_ & (z < ZA - 0.10), D)
    c.put(arm_ & (c.N[:, 2] > 0.6) & (abs(x - 0.10) < 0.05), L)
    vent = tag == T_TAIL
    s = np.mod(y - 1.05, 0.16)
    c.put(vent & (s < 0.045), INK)
    c.put(vent & (np.abs(s - 0.07) < 0.018), 1.9)
    # grips: ink in the finger grooves, a light streak down the back
    g = tag == T_GRIP
    rear = y > -1.0
    for dn, L, h, rows in ((V((0, math.sin(LEAN), -math.cos(LEAN))), GRIP_L, -V((0, math.sin(LEAN), -math.cos(LEAN))) * (GRIP_L / 2), (0.38, 0.60, 0.82)),
                           (V((0, math.sin(FLEAN), -math.cos(FLEAN))), FGRIP_L, V((0, -2.62, 0.40)), (0.45, 0.73))):
        u = (c.P - np.array(h)) @ np.array(dn) / L
        w = (c.P - np.array(h)) @ np.array(X.cross(dn).normalized())
        here = g & (rear if L == GRIP_L else ~rear)
        for t in rows:
            c.put(here & (np.abs(u - t) < 0.018) & (w < -0.10), INK)
        c.put(here & (w > 0.12) & (np.abs(x - 0.06) < 0.035), 1.7)
        c.put(here & (u > 0.86) & (np.abs(u - 0.90) < 0.012), INK)
    ribs = tag == T_ARMRIB
    c.put(ribs & (c.N[:, 2] < -0.2), D)
    c.put(ribs & (c.N[:, 2] > 0.4), L)
    hin = tag == T_HINGE
    c.put(hin & side, L)
    c.put(hin & ~side & (c.N[:, 2] < 0), D)
    bez = tag == T_BEZEL
    c.put(bez & (np.hypot(x, z - ZA) < 0.97) & (y > -4.43), 0.55)  # the cup round the lens


NAMES = ["RayGun_Body", "RayGun_Energy_Neon", "RayGun_PowerRing_Neon", "RayGun_Core_Neon", "RayGun_Outline"]
C0 = (0, -0.05, 0.14)
VIEWS = (("34", (1.00, -1.05, 0.50), C0, 46), ("side", (1.95, -0.05, 0.14), C0, 60), ("front", (0.18, -1.90, 0.24), C0, 58),
         ("back", (0.85, 1.15, 0.50), C0, 46), ("below", (0.90, -0.60, -0.80), C0, 44), ("top", (0.02, -0.05, 2.0), C0, 56),
         ("lens", (0.30, -0.95, 0.30), (0, -0.40, 0.22), 50))


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    coll, work = scene("RayGun_Comic_Roblox")
    P, *glow = build()
    ol = outline("RayGun_Outline", [P], V(), 0.045, material("Mat_RayGun_Outline", col=hexc("#0D1014")), coll, floor=-99)
    ol.data.transform(Matrix.Scale(SMALL, 4))
    half = to_object(P, work, [])
    twin = mirrored_copy(half, work)
    bpy.context.view_layer.update()
    unwrap([half], lambda o, fs: 0.55 if all(f.normal.z < -0.7 for f in fs) else 1.0, margin=0.004, shape="CONVEX")
    ao = bake_ao([half], [twin], "AO", (0.06, 0.5))
    for suffix, (base, dark, light, _) in PALETTES.items():  # the brief's teal, then the game's two rays on the same UVs
        c = Paint([half], ao, [base, GRAPH_C], lambda a, b: abs(a[0]) < 1e-3 and abs(b[0]) < 1e-3)
        c.coat(up=1.12, down=0.74)
        paint(c, dark, light)
        c.edges(ink=0.022, pale=0.022, rough=1.6, glint=1.45, chamfer=0.75)
        c.shade(far=0.26, dark=0.76, pitch=0, near=0.30)
        px = c.image()
        px[-24:, -24:, :3] = INK  # (nothing is unwrapped there) the outline's corner, for a game copy that joins it to the gun
        tex = save_image(os.path.join(HERE, f"Tex_RayGun{suffix}.png"), px)
        img = img if suffix else tex
    body = finish(both(half), "RayGun_Body", coll, material("Mat_RayGun", img=img))
    ob = {"RayGun_Body": body}
    for p, col in glow:
        o = to_object(p, work, [])
        bm = bmesh.new()
        bm.from_mesh(clean(o.data))
        ob[p.name] = finish(bm, p.name, coll, neon("Mat_" + p.name, col))
    ob["RayGun_Outline"] = ol
    drop(work)
    for n, o in ob.items():
        o.name = n
        if n != "RayGun_Outline":
            o.data.transform(Matrix.Scale(SMALL, 4))
    preview(HERE, VIEWS, [a for a in args if a != "draft"], res=(1400, 1100))
    if "draft" in args:
        print({n: tris(o) for n, o in ob.items()}, sum(tris(o) for n, o in ob.items() if n != "RayGun_Outline"))
        return
    lo, hi = check(ob, ["RayGun_Outline"], (1600, 3200), 4800)
    assert abs(hi.y - lo.y - 0.78) < 0.004 and abs(hi.z - lo.z - 0.46) < 0.006, "size"
    blo, bhi = bounds([o for n, o in ob.items() if n in ("RayGun_Body",)])
    tube = [p for p in world(body) if -0.358 < p.y < -0.10]
    assert abs(max(p.x for p in tube) - min(p.x for p in tube) - 0.30) < 0.01, "the barrel is 0.30 m across"
    assert max(p.y for p in world(ob["RayGun_Energy_Neon"])) < -0.40 and bhi.y > 0.3, "the lens is at the front (-Y), the tail at the back"
    # the origin is in the middle of the rear grip: its dark part reaches as far up as down, and to both sides
    g = [p for p in world(body) if abs(p.y) < 0.06 and -0.055 < p.z < 0.055]
    assert all(abs(max(p[i] for p in g) + min(p[i] for p in g)) < 0.012 for i in (0, 2)), "the origin is in the grip's middle"
    export(os.path.join(HERE, "RayGun.fbx"), list(ob.values()))
    check_fbx(os.path.join(HERE, "RayGun.fbx"), ob, 1)
    uv = ol.data.uv_layers[0] if ol.data.uv_layers else ol.data.uv_layers.new()
    uv.name = body.data.uv_layers[0].name
    for loop in uv.data:
        loop.uv = (0.993, 0.993)
    for n in NAMES[1:]:
        ob[n].parent = body
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "ray_gun.blend"), compress=True)
    print("DONE")


if __name__ == "__main__":
    main()
