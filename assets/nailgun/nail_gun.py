# Comic (cel-shaded) nail gun for Roblox, no lettering of any kind: builds, paints, checks, renders and exports.
#   blender -b --factory-startup -P assets/nailgun/nail_gun.py [-- draft [view ...]]
# Writes next to this file: NailGun.fbx (texture embedded), Tex_NailGun.png (1024), nail_gun.blend, preview_*.png.
# draft: renders only. The brief's checklist is asserted here and on the re-imported FBX.
# Built ten times its size (decimetres for metres: the builder's tolerances are a vehicle's) and scaled at the end.
# +Z up, fires along -Y, the origin in the middle of the grip. Symmetric: the +X half is painted and mirrored.
import math
import os
import sys

HERE_ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE_, "..", "comic"))
from kit import *  # noqa: E402,F403
from red_coupe import both, mirrored_copy  # noqa: E402

HERE, SMALL = HERE_, 0.1
GREEN_C, GREEN_D, SILVER_C = hexc("#128F62"), hexc("#0B5E40"), mix(hexc("#B4C0CC"), slate("#B4C0CC"), 0.4)
GRAPH_C = mix(hexc("#242930"), slate("#242930"), 0.7)
GR, DK, SI = range(3)
COLORS = [GREEN_C, GRAPH_C, SILVER_C]
T_NONE, T_BODY, T_PANEL, T_COVER, T_NAILS, T_GRIP, T_BATTERY, T_BEAM, T_MAG, T_NOSE, T_TIP = range(11)

LEAN = math.radians(17)  # the grip's and the magazine's
DOWN, BACK = V((0, math.sin(LEAN), -math.cos(LEAN))), V((0, math.cos(LEAN), math.sin(LEAN)))
AXIS = 1.14  # the chamber's height over the grip's middle


def chamber(rows, n=16):
    """Rounds about the chamber's axis: (y, radius)."""
    return [[V((r * math.cos(a), y, AXIS + r * math.sin(a))) for a in (2 * math.pi * (k + 0.5) / n for k in range(n))] for y, r in rows]


def rect(y, x, z0, z1):
    return [V((-x, y, z0)), V((x, y, z0)), V((x, y, z1)), V((-x, y, z1))]


def leaning(at, t, x, d, c):
    """An octagon across DOWN, at distance t along it from `at`: half width x, half depth d, corners cut by c."""
    o = at + DOWN * t
    return [o + X * a + BACK * b for a, b in ((x, d - c), (x - c, d), (c - x, d), (-x, d - c), (-x, c - d), (c - x, -d), (x - c, -d), (x, c - d))]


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


def build():
    P = Soft("NailGun")
    # chamber: green in front, the motor's graphite cover behind
    loft(P, chamber([(-1.72, 0.36), (-1.52, 0.50), (0.12, 0.50)]), GR, tag=T_BODY)
    loft(P, chamber([(0.06, 0.48), (0.10, 0.535), (0.50, 0.535), (0.76, 0.43), (0.90, 0.26)]), DK, tag=T_COVER)
    # a smooth raised panel on each side
    prism(P, [(-1.30, 0.92), (-0.48, 0.92), (-0.40, 1.00), (-0.40, 1.28), (-0.48, 1.36), (-1.30, 1.36), (-1.38, 1.28), (-1.38, 1.00)], "x", -0.55, 0.55, GR,
          bev=0.045, tag=T_PANEL, outline=False)
    # nose: the driver's block and the steel tip
    loft(P, [rect(-1.62, 0.36, 0.74, 1.52), rect(-1.80, 0.36, 0.74, 1.52), rect(-2.30, 0.24, 0.86, 1.36)], DK, bev=0.05, tag=T_NOSE)
    loft(P, [rect(-2.24, 0.15, 0.93, 1.29), rect(-2.70, 0.13, 0.97, 1.25)], SI, bev=0.035, tag=T_TIP)
    # magazine, the long slot in its side showing the strip of nails
    top = V((0, -1.98, 0.90))
    corners = [top + DOWN * a + BACK * b for a, b in ((0.0, -0.325), (0.0, 0.325), (2.50, 0.325), (2.50, -0.325))]
    loft(P, [[p - X * 0.19 for p in corners], [p + X * 0.19 for p in corners]], DK, bev=0.04, tag=T_MAG, inset=(X, 0.15, 0.04, SI, T_NAILS))
    # grip
    loft(P, [leaning(V(), t, 0.19, 0.25, 0.07) for t in (-0.82, 0.86)], GR, tag=T_BODY)
    loft(P, [leaning(V(), t, x, d, 0.10) for t, x, d in ((-0.48, 0.205, 0.265), (-0.42, 0.25, 0.32), (0.10, 0.265, 0.335), (0.50, 0.25, 0.32), (0.56, 0.205, 0.265))],
         DK, tag=T_GRIP)
    # trigger
    prism(P, [(-0.66, 0.72), (-0.42, 0.72), (-0.40, 0.46), (-0.50, 0.24), (-0.66, 0.12), (-0.72, 0.20), (-0.64, 0.42)], "x", -0.11, 0.11, DK, bev=0.028)
    # beam under the fingers
    prism(P, [(-1.62, -0.74), (0.52, -0.70), (0.64, -0.82), (0.60, -1.17), (-1.46, -1.17), (-1.66, -1.02)], "x", -0.27, 0.27, GR, bev=0.06, tag=T_BEAM)
    # battery: a block with strong bevels and one crease round it
    rows = []
    for z, k in ((-1.75, 0.10), (-1.67, 0.0), (-1.50, 0.0), (-1.47, 0.03), (-1.41, 0.03), (-1.38, 0.0), (-1.20, 0.0), (-1.12, 0.08)):
        x, a, b, c = 0.40 - k, -0.62 + k, 0.48 - k, 0.10
        rows.append([V((s * x1, y1, z)) for s, x1, y1 in ((1, x, a + c), (1, x, b - c), (1, x - c, b), (-1, x - c, b), (-1, x, b - c), (-1, x, a + c), (-1, x - c, a), (1, x - c, a))])
    loft(P, rows, DK, tag=T_BATTERY)
    cull([[P]])
    bmesh.ops.bisect_plane(P.bm, geom=P.bm.verts[:] + P.bm.edges[:] + P.bm.faces[:], dist=1e-5, plane_co=(0, 0, 0), plane_no=(-1, 0, 0), clear_outer=True)
    return P


def paint(c):
    x, y, z = c.P.T
    tag, side = c.tag, abs(c.N[:, 0]) > 0.55
    green = c.mat == GR
    # cel shading of the green: a cool dark lower part, a light band on the chamber's shoulder
    low = green & (c.N[:, 2] < -0.25)
    c.put(low, GREEN_D)
    body = (tag == T_BODY) & (y < 0.2) & (z > 0.60)
    a = np.degrees(np.arctan2(z - AXIS, x))
    c.put(body & (a < -14), GREEN_D)
    c.put(body & (abs(a - 50) < 9), 1.32)
    cover = tag == T_COVER
    c.put(cover & (abs(a - 50) < 9), 1.75)
    c.put(cover & (a < -30), 0.72)
    c.put(cover & (abs(y - 0.30) < 0.020), INK)
    c.put(cover & (abs(y - 0.345) < 0.016), 1.7)
    # vents: four short thick strokes on the green side behind the panel
    for k in range(4):
        d = y + 0.315 - 0.105 * k + (z - 1.14) * 0.20
        v = side & (tag == T_BODY) & (z > 0.95) & (z < 1.33)
        c.put(v & (abs(d) < 0.030), INK)
        c.put(v & (abs(d - 0.042) < 0.010), 1.4)
    panel = (tag == T_PANEL) & side
    c.put(panel & (z < 1.06 - (y + 0.4) * 0.05), GREEN_D)
    c.put(panel & (abs(z - 1.22 - (y + 0.9) * 0.10) < 0.035) & (y < -0.55) & (y > -1.22), 1.5)  # one gleam
    # the strip of nails
    n = tag == T_NAILS
    t = (c.P - np.array((0, -1.98, 0.90))) @ np.array(DOWN)
    b = (c.P - np.array((0, -1.98, 0.90))) @ np.array(BACK)
    c.put(n, SILVER_C)
    c.put(n & (b > 0.06), SILVER_C * 0.72)
    c.put(n & (b < -0.10), np.clip(SILVER_C * 1.22, 0, 1))
    c.put(n & (np.mod(t, 0.20) < 0.030), INK)
    # nose and tip
    tip = tag == T_TIP
    c.put(tip & side & (z < 1.07), SILVER_C * 0.72)
    c.put(tip & side & (abs(z - 1.18) < 0.022), np.clip(SILVER_C * 1.3, 0, 1))
    nose = (tag == T_NOSE) & side
    c.put(nose & (z < 0.98), 0.70)
    mag = (tag == T_MAG) & side
    c.put(mag & (b > 0.255), 0.72)
    # grip: two grooves drawn across it
    g = tag == T_GRIP
    u = c.P @ np.array(DOWN)
    w = c.P @ np.array(BACK)
    c.put(g & side & (w > 0.10), 0.74)
    for at in (-0.22, 0.04, 0.30):
        c.put(g & (abs(u - at) < 0.016) & (w < 0.16), INK)
        c.put(g & (abs(u - at + 0.034) < 0.012) & (w < 0.16), 1.6)
    beam = (tag == T_BEAM) & side
    c.put(beam & (z < -1.03), GREEN_D)
    bat = tag == T_BATTERY
    c.put(bat & (z < -1.56) & (c.N[:, 2] > -0.5), 0.74)
    c.put(bat & (abs(z + 1.44) < 0.026), INK)
    c.put(bat & (abs(z + 1.36) < 0.018) & (abs(c.N[:, 2]) < 0.5), 1.7)


NAMES = ["NailGun_Main", "NailGun_Outline"]
VIEWS = (("34", (0.50, -0.52, 0.22), (0, -0.07, -0.01), 46), ("left", (0.95, -0.09, 0.0), (0, -0.09, -0.005), 64), ("front", (0.10, -0.95, 0.10), (0, -0.05, 0), 62),
         ("back", (0.42, 0.56, 0.20), (0, -0.06, 0), 46), ("below", (0.46, -0.30, -0.42), (0, -0.07, -0.02), 42), ("hand", (0.20, 0.32, 0.30), (0, -0.14, 0.04), 40))


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    coll, work = scene("NailGun_Comic_Roblox")
    P = build()
    ol = outline("NailGun_Outline", [P], V(), 0.036, material("Mat_NailGun_Outline", col=hexc("#0D1014")), coll, floor=-99)
    ol.data.transform(Matrix.Scale(SMALL, 4))
    half = to_object(P, work, [])
    twin = mirrored_copy(half, work)
    bpy.context.view_layer.update()
    unwrap([half], lambda o, fs: 0.55 if all(f.normal.z < -0.7 for f in fs) else 1.0, margin=0.004, shape="CONVEX")
    c = Paint([half], bake_ao([half], [twin], "AO", (0.06, 0.5)), COLORS, lambda a, b: abs(a[0]) < 1e-3 and abs(b[0]) < 1e-3, plain=(T_NAILS,))
    c.flat(T_MAG)  # (its sides slope to the slot: smooth normals would tone them in blots)
    c.coat(up=1.14, down=0.72)
    paint(c)
    c.edges(ink=0.020, pale=0.022, rough=1.6, glint=1.36, chamfer=0.75)
    c.shade(far=0.26, dark=0.76, pitch=0, near=0.30)
    px = c.image()
    px[-24:, -24:, :3] = INK  # (nothing is unwrapped there) the outline's corner: assets/weapons/export_textured.py joins it to the gun
    img = save_image(os.path.join(HERE, "Tex_NailGun.png"), px)
    main_ = finish(both(half), "NailGun_Main", coll, material("Mat_NailGun", img=img))
    main_.data.transform(Matrix.Scale(SMALL, 4))
    ob = {"NailGun_Main": main_, "NailGun_Outline": ol}
    drop(work)
    preview(HERE, VIEWS, [a for a in args if a != "draft"], res=(1400, 1100))
    if "draft" in args:
        print({n: tris(o) for n, o in ob.items()})
        return
    lo, hi = check(ob, ["NailGun_Outline"], (600, 1300), 2000)
    assert abs(hi.x - lo.x - 0.11) < 0.002 and abs(hi.y - lo.y - 0.36) < 0.002 and abs(hi.z - lo.z - 0.34) < 0.004
    # the origin is in the middle of the grip: the dark part reaches as far up as down, and to both sides
    g = [p for p in world(main_) if abs(p.x) < 0.027 and -0.06 < p.y < 0.06 and -0.055 < p.z < 0.055]
    assert all(abs(max(p[i] for p in g) + min(p[i] for p in g)) < 0.012 for i in range(3)), "the origin is in the grip's middle"
    export(os.path.join(HERE, "NailGun.fbx"), list(ob.values()))
    check_fbx(os.path.join(HERE, "NailGun.fbx"), ob, 1)
    uv = ol.data.uv_layers[0] if ol.data.uv_layers else ol.data.uv_layers.new()
    uv.name = main_.data.uv_layers[0].name
    for loop in uv.data:
        loop.uv = (0.993, 0.993)
    ol.parent = main_
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "nail_gun.blend"), compress=True)
    print("DONE")


if __name__ == "__main__":
    main()
