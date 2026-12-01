# Comic (cel-shaded) floor boxing ring for Roblox, no lettering: builds, paints, checks, renders and exports.
#   blender -b --factory-startup -P assets/boxingring/boxing_ring.py [-- draft [view ...]]
# Writes next to this file: BoxingRing.fbx (textures embedded), Tex_Ring_Mat.png and Tex_Ring_Parts.png (1024),
# boxing_ring.blend, preview_*.png. draft: renders only. The brief's checklist is asserted here and on the re-imported FBX.
# Metres, +Z up, front -Y, the origin on the ground in the mat's middle. A quarter (the corner at -X -Y) is built and
# turned to the others; pads, ropes and covers are painted once in every colour, the second white corner is a copy.
import math
import os
import sys

HERE_ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE_, "..", "comic"))
from kit import *  # noqa: E402,F403
from red_coupe import mirrored_copy  # noqa: E402,F401

HERE = HERE_
PINK, PINK_D, PINK_INK = hexc("#F44C6D"), hexc("#C42F55"), hexc("#8A1B3D")
RED_C, BLUE_C = hexc("#D9232E"), hexc("#1B56C9")
WHITE_C, WHITE_D = mix(hexc("#EFF3F8"), slate("#EFF3F8"), 0.25), mix(hexc("#C8D2DE"), slate("#C8D2DE"), 0.3)
GRAPH_C = mix(hexc("#20242B"), slate("#20242B"), 0.7)
GA, RE, WH, BL, RO = range(5)
COLORS = [GRAPH_C, RED_C, WHITE_C, BLUE_C, lift(GRAPH_C, 0.8)]
T_NONE, T_BEAM, T_POST, T_PLATE, T_BRACE, T_PAD, T_STRAP, T_ROPE, T_COVER, T_CAP, T_HOOK = range(11)

MAT, MAT_T = 3.075, 0.04
BEAM, TOP = 2.94, 0.15  # the beams' middle line and upper side
OUT = V((-1, -1, 0)).normalized()  # outwards, at the corner that is built
SIDE = V((1, -1, 0)).normalized()
K = V((-BEAM, -BEAM, 0))
LEAN, POST_R, POST_TOP = math.radians(11), 0.045, 1.45
ROPE, ROPE_R, LEVELS = 2.60, 0.026, (0.38, 0.68, 0.98, 1.28)
PAD, PAD_Z = K - OUT * 0.42, (0.30, 1.38)
# corner: turn from the one that is built, colour
CORNERS = {"FL": (0, RE), "FR": (90, WH), "BR": (180, BL), "BL": (270, WH)}


def axis(z):
    """The leaning post's middle at height z."""
    return K + OUT * ((z - 0.10) * math.tan(LEAN)) + Z * z


def open_loft(P, rings, mat, tag=0, chamfers=(), ends=(False, False)):
    """Quads between rings of points, no closed solid; chamfers: which strips are edges."""
    n = len(rings[0])
    c = [sum(r, V()) / n for r in rings]
    for i in range(len(rings) - 1):
        for j in range(n):
            f = P.bm.faces.new([P.bm.verts.new(p) for p in (rings[i][j], rings[i][(j + 1) % n], rings[i + 1][(j + 1) % n], rings[i + 1][j])])
            f.normal_update()
            if f.normal.dot(f.calc_center_median() - (c[i] + c[i + 1]) / 2) < 0:
                f.normal_flip()
            f[P.lm], f[P.lt], f[P.lc] = mat, tag, int(i in chamfers)
    for k, i, d in ((0, 0, c[0] - c[1]), (1, -1, c[-1] - c[-2])):
        if ends[k]:
            f = P.bm.faces.new([P.bm.verts.new(p) for p in rings[i]])
            f.normal_update()
            if f.normal.dot(d) < 0:
                f.normal_flip()
            f[P.lm], f[P.lt] = mat, tag


def shell(P, rings):
    """A closed piece that only feeds the outline."""
    n = len(rings[0])
    vs = [p for r in rings for p in r]
    fs = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(rings) - 1) for j in range(n)]
    P.shells.append((vs, fs + [list(range(n))[::-1], [len(vs) - n + j for j in range(n)]]))


def frame():
    P = Part("Frame")
    c = 0.018
    prof = [(-0.06, MAT_T), (-0.06, TOP - c), (-0.06 + c, TOP), (0.06 - c, TOP), (0.06, TOP - c), (0.06, MAT_T)]  # across the beam: outside, height
    for swap in (False, True):  # along X, along Y; mitred in the corner, cut in the middle of the side
        def at(u, z, mid):
            p = V((0 if mid else -(BEAM + u), -(BEAM + u), z))
            return V((p.y, p.x, p.z)) if swap else p
        for i in range(len(prof) - 1):
            (u0, z0), (u1, z1) = prof[i], prof[i + 1]
            f = P.bm.faces.new([P.bm.verts.new(p) for p in (at(u0, z0, False), at(u1, z1, False), at(u1, z1, True), at(u0, z0, True))])
            f.normal_update()
            want = V((0, -(z1 - z0) if u0 == u1 else 0, abs(u1 - u0)))
            want = V((0, -1 if u0 < -0 and u0 == u1 else 1 if u0 == u1 else 0, abs(u1 - u0)))
            m = (u0 + u1) / 2
            want = V((0, -m * 10, max(z0 + z1 - 2 * TOP + 0.05, 0) * 10)) if abs(z1 - z0) > 1e-6 else Z
            want = V((want.y, want.x, want.z)) if swap else want
            if f.normal.dot(want) < 0:
                f.normal_flip()
            f[P.lm], f[P.lt], f[P.lc] = GA, T_BEAM, int(i in (1, 3))
        ends = [[at(u, z, mid) for u, z in ((-0.06, MAT_T), (-0.06, TOP), (0.06, TOP), (0.06, MAT_T))] for mid in (False, True)]
        shell(P, ends)
    # plate in the corner, the leaning post with its cap
    q = 0.15
    box(P, (-BEAM - q * 0.55, -BEAM + q), (-BEAM - q * 0.55, -BEAM + q), (TOP - 0.03, TOP + 0.028), GA, bev=0.014, tag=T_PLATE, outline=False)
    d = (axis(1.0) - axis(0.0)).normalized()
    ring = lambda z, r: circle(axis(z), d, r, 12)  # noqa: E731
    open_loft(P, [ring(TOP + 0.02, POST_R), ring(POST_TOP - 0.05, POST_R)], GA, T_POST)
    top = [ring(POST_TOP - 0.06, POST_R), ring(POST_TOP - 0.055, 0.058), ring(POST_TOP - 0.018, 0.058), ring(POST_TOP, 0.044)]
    lift_ = POST_TOP - max(p.z for p in top[-1])  # the cap's highest point is the post's height
    open_loft(P, [[p + Z * lift_ for p in r] for r in top], GA, T_CAP, (2,), (False, True))
    shell(P, [ring(TOP, POST_R), ring(POST_TOP - 0.05 + lift_, POST_R)])
    shell(P, [[p + Z * lift_ for p in top[1]], [p + Z * lift_ for p in ring(POST_TOP, 0.058)]])
    # two braces
    for swap in (False, True):
        a, b = axis(0.55), V((-3.0 + 0.65, -BEAM, TOP - 0.01))
        b = V((b.y, b.x, b.z)) if swap else b
        u = (b - a).normalized()
        s = u.cross(Z).normalized() * 0.025
        w = s.normalized().cross(u).normalized() * 0.025
        ends = [[p + s * i + w * j for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p in (a + u * 0.02, b + u * 0.03)]
        open_loft(P, ends, GA, T_BRACE)
        shell(P, ends)
    return P


def section(k, d=0.0):
    """The pad's cross-section (a trapezoid with a round front), scaled about its middle; d: how much it is blown up."""
    pts = [(-0.13, 0.075), (-0.13, 0.005), (-0.105, -0.045), (-0.055, -0.075), (0.055, -0.075), (0.105, -0.045), (0.13, 0.005), (0.13, 0.075), (0.10, 0.085), (-0.10, 0.085)]
    return [(a * k + math.copysign(d, a), b * k + math.copysign(d, b)) for a, b in pts]


def pad(mat):
    P = Part("Pad_" + "grwb"[mat])
    at = lambda s, z: [PAD + SIDE * a + OUT * b + Z * z for a, b in s]  # noqa: E731
    z0, z1 = PAD_Z
    open_loft(P, [at(section(0.80), z0), at(section(0.95), z0 + 0.022), at(section(1.0), z0 + 0.06), at(section(1.0), z1 - 0.06), at(section(0.95), z1 - 0.022), at(section(0.80), z1)],
              mat, T_PAD, (), (True, True))
    for z in (z0 + 0.125, z1 - 0.125):
        open_loft(P, [at(section(1.0, 0.0), z - 0.034), at(section(1.0, 0.011), z - 0.024), at(section(1.0, 0.011), z + 0.024), at(section(1.0, 0.0), z + 0.034)],
                  GA, T_STRAP, (0, 2))
    shell(P, [at(section(1.0), z0 + 0.01), at(section(1.0), z1 - 0.01)])
    return P


def ropes(mat):
    """One corner's covers and the rope halves on one of its sides (the other side's are their mirror image)."""
    P, C = Part("Ropes_" + "grwb"[mat]), Part("Covers_" + "grwb"[mat])
    for z in LEVELS:
        a, b = V((-ROPE + 0.02, -ROPE, z)), V((0, -ROPE, z))
        ends = [circle(p, X, ROPE_R, 8) for p in (a, b)]
        open_loft(P, ends, mat, T_ROPE)
        shell(P, ends)
        a, post = PAD + OUT * 0.05 + Z * z, axis(z)
        end = post - OUT * 0.095
        rings = [circle(a, OUT, 0.0375, 8), circle(end - OUT * 0.016, OUT, 0.0375, 8), circle(end, OUT, 0.025, 8)]
        open_loft(C, rings, mat, T_COVER, (1,), (False, True))
        shell(C, [rings[0], circle(end, OUT, 0.0375, 8)])
        open_loft(C, [circle(p, OUT, 0.011, 4) for p in (end - OUT * 0.01, post)], GA, T_HOOK)
    return P, C


def ring_mat(img, coll):
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    c = 0.016
    rows = [[V((x * r, y * r, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for r, z in ((MAT, 0.0), (MAT, MAT_T - c), (MAT - c, MAT_T))]
    vs = [[bm.verts.new(p) for p in r] for r in rows]
    for a, b in zip(vs, vs[1:]):
        for j in range(4):
            bm.faces.new((a[j], a[(j + 1) % 4], b[(j + 1) % 4], b[j]))
    bm.faces.new(vs[-1])
    for f in bm.faces:
        for lp in f.loops:
            k = 1 - 0.004 * (MAT_T - lp.vert.co.z) / MAT_T  # the sides take their colour from the rim
            lp[uv].uv = [0.5 + 0.5 * lp.vert.co[i] / MAT * k for i in (0, 1)]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if max(bm.faces, key=lambda f: f.calc_area()).normal.z < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return finish(bm, "Ring_Mat", coll, material("Mat_Ring_Mat", img=img))


# ---------------------------------------------------------------- paint
def mat_texture(n=1024):
    m = n * 2
    g = (np.arange(m) + 0.5) / m * 2 * MAT - MAT
    x, y = np.meshgrid(g, g)
    img = np.ones((m, m, 3)) * PINK
    cell = 2 * MAT / 6
    i, j = np.floor((x + MAT) / cell).astype(int), np.floor((y + MAT) / cell).astype(int)
    img[(i + j) % 2 == 1] = mix(PINK, PINK_D, 0.16)

    def teeth(t, p=0.171):
        """The jigsaw's rounded tooth: -1..1 along t."""
        return np.clip(np.sin(2 * math.pi * t / p) * 2.6, -1, 1)
    for k in range(1, 6):
        c = -MAT + cell * k
        for a, b in ((x, y), (y, x)):
            d = a - c - 0.030 * teeth(b + 0.04)
            img[abs(d) < 0.014] = PINK_INK
            img[(d > 0.014) & (d < 0.027)] = mix(PINK, (1, 1, 1), 0.30)
    speck = noise3(np.stack([x.ravel(), y.ravel(), 0 * x.ravel()], 1) * 9.0, 5).reshape(m, m)
    img[(speck > 0.60)] *= 0.955  # the foam
    e = MAT - np.maximum(abs(x), abs(y))  # to the mat's rim; the beam lies from 0.075 to 0.195
    t = np.where(abs(x) > abs(y), y, x)
    shade = e < 0.30
    img[shade] = img[shade] * np.array((0.86, 0.80, 0.84))
    hatch = (e < 0.36) & (e >= 0.30) & (np.mod(x + y, 0.10) < 0.030)
    img[hatch] = img[hatch] * np.array((0.86, 0.80, 0.84))
    deep = e < 0.235
    img[deep] = img[deep] * np.array((0.80, 0.70, 0.76))
    img[abs(e - 0.195) < 0.016] = INK
    # outside the frame: the rim's teeth, drawn
    rim = e < 0.075
    img[rim] = mix(PINK, PINK_D, 0.55)
    d = e - 0.030 - 0.016 * teeth(t)
    img[rim & (d < 0)] = hexc("#4A0E22")
    img[rim & (abs(d) < 0.009)] = INK
    img[rim & (d > 0.009) & (d < 0.018)] = mix(PINK, (1, 1, 1), 0.25)
    img[e < 0.004] = INK
    img = np.clip(img, 0, 1).reshape(n, 2, n, 2, 3).mean((1, 3))
    return np.dstack([img, np.ones((n, n))])


def local(p, deg):
    """Turned back to the corner that was built."""
    a = -math.radians(deg)
    q = p.copy()
    q[:, 0], q[:, 1] = p[:, 0] * math.cos(a) - p[:, 1] * math.sin(a), p[:, 0] * math.sin(a) + p[:, 1] * math.cos(a)
    return q


def paint(c, deg_of):
    P, N = c.P.copy(), c.N.copy()
    for i, name in enumerate(c.name):
        m = c.ob == i
        P[m], N[m] = local(c.P[m], deg_of[name]), local(c.N[m], deg_of[name])
    x, y, z = P.T
    tag, mat = c.tag, c.mat
    white, red, blue = mat == WH, mat == RE, mat == BL

    def tone(k, f, w=None):
        """A darker (or lighter) step of the paint: the white has its own grey."""
        c.put(k & ~white, f)
        c.put(k & white, WHITE_D * (1.0 if w is None else w))
    # ---- pads
    pd = tag == T_PAD
    s, o = (P - np.array(PAD)) @ np.array(SIDE), (P - np.array(PAD)) @ np.array(OUT)
    tone(pd & (s < -0.050), 0.80)
    tone(pd & (o > 0.0), 0.72, 0.92)
    tone(pd & (z < 0.36), 0.66, 0.86)
    c.put(pd & (abs(s - 0.048) < 0.011) & (o < -0.03) & (z > 0.50) & (z < 1.15), 1.35)
    for z0, d in ((PAD_Z[1] - 0.21, 1), (PAD_Z[0] + 0.21, -1)):  # folds under the straps
        for s0, ln, tilt in ((-0.085, 0.085, 0.30), (-0.005, 0.12, -0.10), (0.075, 0.075, -0.45)):
            t = (z0 + d * 0.035 - z) * d
            w = 0.0085 * (1 - np.clip(t / ln, 0, 1))
            k = pd & (t > 0) & (t < ln) & (abs(s - s0 - tilt * t) < w) & (o < 0.02)
            c.put(k, INK)
            tone(pd & (t > 0) & (t < ln * 0.9) & (abs(s - s0 - tilt * t - 0.012) < w * 0.8) & (o < 0.02), 0.74)
    for q in (-0.118, 0.118):  # seams
        c.put(pd & (abs(s - q) < 0.005) & (o < 0.06) & (z > 0.36) & (z < 1.32), INK)
    for zz in (PAD_Z[0] + 0.052, PAD_Z[1] - 0.052):
        c.put(pd & (abs(z - zz) < 0.0055), INK)
    st = tag == T_STRAP
    c.put(st & (abs(z - (PAD_Z[0] + 0.125)) < 0.005), 1.8)
    c.put(st & (abs(z - (PAD_Z[1] - 0.125)) < 0.005), 1.8)
    # ---- ropes and covers: a dark lower side, slanted shading, the tape in the middle of the side
    r = tag == T_ROPE
    zc = np.array(LEVELS)[np.argmin(abs(z[:, None] - np.array(LEVELS)), 1)]
    ang = np.arctan2(z - zc, y + ROPE)
    tone(r & (np.mod(x + ang * 0.030, 0.24) < 0.085), 0.86, 1.03)
    tone(r & (z < zc - 0.008), 0.70)
    c.put(r & (abs(ang - 2.1) < 0.28), 1.28)
    c.put(r & (x > -0.045), lift(GRAPH_C, 0.8))
    c.put(r & (abs(x + 0.045) < 0.006), INK)
    c.put(r & (x > -0.040) & (abs(ang - 2.1) < 0.4), lift(GRAPH_C, 2.0))
    tone(r & (x < -2.36), 0.62, 0.8)  # in the pad's shadow
    cv = tag == T_COVER
    d = (P - np.array(PAD)) @ np.array(OUT)
    tone(cv & (z < zc - 0.012), 0.72)
    c.put(cv & (z > zc + 0.022), 1.25)
    tone(cv & (np.mod(d + (z - zc) * 0.6, 0.13) < 0.030), 0.84, 1.0)
    c.put((tag == T_HOOK), lift(GRAPH_C, 1.25))
    # ---- frame: worn edges, welds, bolts
    b = tag == T_BEAM
    along = np.where(abs(x) < abs(y), -x, -y)  # from the side's middle to the corner
    c.put(b & (N[:, 2] > 0.7), 1.22)
    c.put(b & (abs(N[:, 2]) < 0.4) & (z < 0.085), 0.74)
    c.put(b & (N[:, 2] > 0.9) & (noise3(P * 2.6, 9) > 0.42), 1.45)
    for a in (2.20, 2.50):  # where the braces are welded on
        c.put(b & (N[:, 2] > 0.7) & (abs(abs(along - 2.35) - 0.055) < 0.007), INK)
    c.put(b & (abs(along) < 0.012), INK)
    c.put(b & (abs(along - 0.022) < 0.007), 1.8)
    for a in (0.09, 1.2):
        c.put(b & (N[:, 2] > 0.9) & (np.hypot(along - a, np.where(abs(x) < abs(y), -y, -x) - BEAM) < 0.020), INK)
        c.put(b & (N[:, 2] > 0.9) & (np.hypot(along - a + 0.004, np.where(abs(x) < abs(y), -y, -x) - BEAM - 0.004) < 0.011), 2.2)
    pl = (tag == T_PLATE) & (N[:, 2] > 0.9)
    e = np.hypot(x + BEAM, y + BEAM)
    c.put(pl, 1.2)
    c.put(pl & (abs(e - 0.070) < 0.010), INK)
    for u, v in ((0.10, 0.10), (0.10, -0.035), (-0.035, 0.10)):
        q = np.hypot(x + BEAM - u, y + BEAM - v)
        c.put(pl & (q < 0.017), INK)
        c.put(pl & (np.hypot(x + BEAM - u - 0.003, y + BEAM - v - 0.003) < 0.009), 2.2)
    ps = tag == T_POST
    rel = P - np.array([axis(0.0) + (axis(1.0) - axis(0.0)) * k for k in (0.0,)])[0]
    rel = P - (np.array(axis(0.0)) + np.outer(z, np.array(axis(1.0) - axis(0.0))))
    a = np.degrees(np.arctan2(rel @ np.array(SIDE), rel @ -np.array(OUT)))  # 0: towards the ring's middle
    c.put(ps & (abs(a) > 110), 0.72)
    c.put(ps & (abs(a - 28) < 17), 1.55)
    c.put(ps & (abs(z - 0.55) < 0.007), INK)
    c.put(ps & (abs(z - 0.49) < 0.007) & (abs(a) < 120), INK)
    c.put(ps & (z < TOP + 0.048) & (z > TOP + 0.030), INK)
    for lv in LEVELS:
        c.put(ps & (abs(abs(z - lv) - 0.022) < 0.005), INK)
    br = tag == T_BRACE
    c.put(br & (N[:, 2] > 0.5), 1.35)
    c.put(br & (N[:, 2] < -0.5), 0.7)
    c.put(br & (z < TOP + 0.022), INK)


# ---------------------------------------------------------------- checks, previews
NAMES = ["Ring_Mat", "Ring_Frame", "Ring_Ropes", "Ring_CornerPads", "Ring_Outline"]
VIEWS = (("34", (7.0, -9.4, 5.4), (0, 0, 0.3), 42), ("front", (0, -11.5, 2.2), (0, 0, 0.55), 46), ("top", (0.01, 0, 13), (0, 0, 0), 46),
         ("corner", (-4.6, -3.9, 1.9), (-2.7, -2.6, 0.75), 40), ("inside", (1.6, 1.4, 1.6), (-2.4, -2.4, 0.6), 30), ("back", (-7.4, 9.4, 5.2), (0, 0, 0.3), 42))


def checks(ob):
    lo, hi = check(ob, ["Ring_Outline"], (2200, 4200), 6200)
    ml, mh = bounds([ob["Ring_Mat"]])
    assert abs(mh.x - 3.075) < 1e-3 and abs(ml.x + 3.075) < 1e-3 and abs(mh.z - MAT_T) < 1e-4 and abs(ml.z) < 1e-5
    f = world(ob["Ring_Frame"])
    beams = [p for p in f if p.z < TOP + 0.001]
    assert abs(max(p.x for p in beams if abs(p.y) < 2) - 3.0) < 1e-3 and abs(max(p.z for p in f) - POST_TOP) < 0.01
    # posts lean outwards, by 10 to 12 degrees, along the diagonal
    for sx in (1, -1):
        for sy in (1, -1):
            top = [p for p in f if p.x * sx > 2 and p.y * sy > 2 and p.z > 1.42]
            foot = [p for p in f if abs(p.z - TOP - 0.02) < 0.012 and math.hypot(p.x - sx * BEAM, p.y - sy * BEAM) < 0.09 and p.x * sx > 2]
            c, d = (sum(q, V()) / len(q) for q in (top, foot))
            out = ((c - d).xy @ V((sx, sy)).normalized())
            lean = math.degrees(math.atan2(out, c.z - d.z))
            assert 10 <= lean <= 12, lean
    print("post lean ok")
    # colours: the middle texel of pads and ropes, by corner
    img = next(n for n in ob["Ring_Ropes"].data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE").image
    px = np.array(img.pixels[:]).reshape(img.size[1], img.size[0], 4)

    def colour(o, want):
        me, votes = o.data, []
        for p in me.polygons:
            if want(o.matrix_world @ p.center) and p.area > 1e-3:
                u = sum((me.uv_layers[0].data[i].uv for i in p.loop_indices), V((0, 0))) / len(p.loop_indices)
                r, g, b = px[int(u.y * img.size[1]) % img.size[1], int(u.x * img.size[0]) % img.size[0], :3]
                votes.append("red" if r > 2 * b and r > 0.3 else "blue" if b > 1.6 * r and b > 0.25 else "white" if min(r, g, b) > 0.5 else "dark")
        return max(set(votes), key=votes.count), len(votes)
    WANT = {(-1, -1): "red", (1, -1): "white", (1, 1): "blue", (-1, 1): "white"}
    for (sx, sy), name in WANT.items():
        assert colour(ob["Ring_CornerPads"], lambda p: p.x * sx > 2 and p.y * sy > 2)[0] == name, ("pad", sx, sy)
        for z in LEVELS:
            for test in (lambda p: abs(p.x - sx * 1.3) < 0.2 and p.y * sy > 2.5, lambda p: abs(p.y - sy * 1.3) < 0.2 and p.x * sx > 2.5):
                got = colour(ob["Ring_Ropes"], lambda p: test(p) and abs(p.z - z) < 0.05)
                assert got[0] == name and got[1] >= 8, ("rope", sx, sy, z, got)
    print("colours ok: 4 pads, 16 ropes of two halves")
    # the inside is empty: nothing over the mat within the ropes
    for n in ("Ring_Frame", "Ring_Ropes"):
        assert not any(abs(p.x) < 2.55 and abs(p.y) < 2.55 for p in world(ob[n])), n


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    coll, work = scene("BoxingRing_Comic_Roblox")
    turn = {n: Matrix.Rotation(math.radians(d), 4, "Z") for n, (d, _) in CORNERS.items()}
    F = frame()
    parts, deg = [F], {"Frame": 0}
    by = {}  # colour: (pad, ropes, covers), standing in that colour's corner
    for mat, corner in ((RE, "FL"), (WH, "FR"), (BL, "BR")):
        p, (r, c) = pad(mat), ropes(mat)
        for q in (p, r, c):
            q.home = corner
            deg[q.name] = CORNERS[corner][0]
        by[mat] = (p, r, c)
        parts += [p, r, c]
    # the outline, from the red corner (nothing is turned yet)
    ink = material("Mat_Ring_Outline", col=hexc("#0D1014"))
    R, Cv = by[RE][1], by[RE][2]
    mirror = Part("mirror")  # the other side's ropes
    mirror.shells = [([V((p.y, p.x, p.z)) for p in vs], [f[::-1] for f in fs]) for vs, fs in R.shells]
    q = outline("quarter", [F, by[RE][0]], V(), 0.019, ink, work, floor=MAT_T + 0.004)
    q2 = outline("quarter2", [R, mirror, Cv], V(), 0.015, ink, work, floor=0.0)
    bm = bmesh.new()
    for o in (q, q2):
        bm.from_mesh(o.data)
    for no in (X, Y):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=(0, 0, 0), plane_no=no, clear_outer=True)
    # faces that lie inside a pad or in the middle of a side are never seen
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(abs(v.co.x) < 1e-4 for v in f.verts) or all(abs(v.co.y) < 1e-4 for v in f.verts)], context="FACES")
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    tmp = bpy.data.meshes.new("quarter_cut")
    bm.to_mesh(tmp)
    bm.free()
    qo = bpy.data.objects.new("quarter_cut", tmp)
    work.objects.link(qo)
    bm = placed(qo, list(turn.values()))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-7], context="FACES")
    me = bpy.data.meshes.new("Ring_Outline")
    bm.to_mesh(me)
    bm.free()
    me.materials.clear()
    me.materials.append(ink)
    ol = bpy.data.objects.new("Ring_Outline", me)
    coll.objects.link(ol)

    cull([[F]])
    for p in parts[1:]:
        for v in p.bm.verts:
            v.co = turn[p.home] @ v.co
    S = {p.name: to_object(p, work, []) for p in parts}
    # for the ambient occlusion: everything that stands round the red corner's neighbours
    shade = bpy.data.meshes.new("shade")
    bm = placed(S["Frame"], [turn[n] for n in ("FR", "BR", "BL")])
    bm.to_mesh(shade)
    bm.free()
    so = bpy.data.objects.new("shade", shade)
    work.objects.link(so)
    bpy.context.view_layer.update()
    objs = list(S.values())
    unwrap(objs, lambda o, fs: (1.35 if o.name.startswith("Pad") else 1.1 if o.name.startswith("Covers") else 1.0) *
           (0.5 if all(f.normal.z < -0.7 for f in fs) else 1.0), margin=0.003)
    side = lambda p: abs(p[0]) < 1e-3 or abs(p[1]) < 1e-3  # noqa: E731
    c = Paint(objs, bake_ao(objs, [so], "AO", (0.02, 0.14)), COLORS, lambda a, b: (side(a) and side(b)) or (abs(abs(a[0]) - abs(a[1])) < 1e-3 and abs(abs(b[0]) - abs(b[1])) < 1e-3),
              plain=(T_HOOK,))
    c.coat(up=1.10, down=0.72)
    paint(c, deg)
    c.edges(ink=0.010, pale=0.011, rough=3.0, glint=1.9, skip=(T_ROPE, T_PAD, T_COVER), chamfer=0.8)
    c.shade(far=0.30, dark=0.76, pitch=0, near=0.22)
    img = save_image(os.path.join(HERE, "Tex_Ring_Parts.png"), c.image())
    img_m = save_image(os.path.join(HERE, "Tex_Ring_Mat.png"), mat_texture())
    mp = material("Mat_Ring_Parts", img=img)

    def whole(*parts):
        bm = bmesh.new()
        for o, moves in parts:
            b = placed(o, moves)
            me = bpy.data.meshes.new("t")
            b.to_mesh(me)
            b.free()
            bm.from_mesh(me)
            bpy.data.meshes.remove(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
        return bm
    one, quarter = Matrix(), Matrix.Rotation(math.pi, 4, "Z")
    swap = Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))  # across the diagonal of the corner that was built
    pads, rope = [], []
    for mat, homes in ((RE, ("FL",)), (WH, ("FR", "BL")), (BL, ("BR",))):
        p, r, cv = (S[q.name] for q in by[mat])
        for n in homes:
            go = quarter if n != by[mat][0].home else one
            h = turn[by[mat][0].home]
            pads.append((p, [go]))
            rope += [(r, [go, go @ h @ swap @ h.inverted()]), (cv, [go])]
    ob = {"Ring_Mat": ring_mat(img_m, coll), "Ring_Frame": finish(whole((S["Frame"], list(turn.values()))), "Ring_Frame", coll, mp),
          "Ring_Ropes": finish(whole(*rope), "Ring_Ropes", coll, mp), "Ring_CornerPads": finish(whole(*pads), "Ring_CornerPads", coll, mp), "Ring_Outline": ol}
    ob = {n: ob[n] for n in NAMES}
    drop(work)
    preview(HERE, VIEWS, [a for a in args if a != "draft"], ground=-0.004, stand=(0.5, 0.9, MAT_T))
    if "draft" in args:
        print({n: tris(o) for n, o in ob.items()}, sum(tris(o) for n, o in ob.items() if n != "Ring_Outline"))
        return
    checks(ob)
    export(os.path.join(HERE, "BoxingRing.fbx"), list(ob.values()))
    check_fbx(os.path.join(HERE, "BoxingRing.fbx"), ob, 2)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "boxing_ring.blend"), compress=True)
    print("DONE")


if __name__ == "__main__":
    main()
