# An industrial comic (cel-shaded) jetpack for Roblox, worn on the back: two spindle thrusters with fuel gauges, hazard
# stripes, vents, aerospike nozzles and ribbed heat shields; a drum with a split cover and four cyan LED arcs; a red fuel
# tank with a riveted clamp, a steel dome and a valve; two corrugated hoses, a yellow cable, a copper coil and a red rocker
# switch. No logos or lettering (the only sign is a plain warning triangle).
#   blender -b --factory-startup -P assets/jetpack_industrial/jetpack_industrial.py [-- draft]
# Writes next to this file: Jetpack_Industrial_Comic.blend (texture packed), Jetpack_Industrial_Roblox.fbx (texture
# embedded), Tex_JetpackIndustrial.png (1024), preview_*.png. draft: renders and prints the counts only.
# Same route as assets/magnet and the weapon packs (assets/comic/kit.py), built ten times its size (decimetres) and scaled
# down at the end. Objects: Jetpack_Body (the atlas), Jetpack_Lights_Cyan (one Neon colour, no texture),
# Jetpack_Gauges_Neon (both gauges and the rocker, painted on the atlas), Jetpack_Outline (inverted hull, #0D1014).
# Axes: up +Z; the side that lies on the wearer's back faces -Y and is flat on Y = 0; the detailed side faces +Y. Every
# origin is (0, 0, 0), the middle of that flat face, for BodyBackAttachment. Seen from behind (+Y) the viewer's right is -X:
# the yellow cable and the valve are there; the rocker switch and the warning sign are on the left (+X).
# Symmetric parts are built for both sides in one loop, so there is no Mirror modifier to apply.
import math
import os
import sys

HERE_ = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE_, "..", d) for d in ("comic", "raygun", "firearms", "k2pl")]
from kit import *  # noqa: E402,F403
from firearms_pack import T, on, sweep, zfight  # noqa: E402
from ray_gun import Soft  # noqa: E402

HERE, SMALL = HERE_, 0.1


def grey(h, k=0.45):
    """The game's grading turns blue greys navy: about half the warm twin (see slate) keeps them steel."""
    return mix(hexc(h), slate(h), k)


COLORS = [grey("#8A939E"), grey("#4A5360"), mix(hexc("#3C526B"), slate("#3C526B"), 0.25), hexc("#D62424"), hexc("#F2B705"),
          hexc("#B86432"), grey("#22262E"), hexc("#F4FEFF")]
STEEL, DARK, NOZZLE, RED, YELLOW, COPPER, GRAPH, GLOW = range(len(COLORS))
CYAN = "#66F0FF"
HI, LO = hexc("#F4F8FB"), grey("#59616C")
RUBY, PINK, CREAM = hexc("#8E1218"), hexc("#FF8A7A"), hexc("#F6F3EA")
LIGHT = np.array((-0.35, 0.62, 0.70)) / np.linalg.norm((-0.35, 0.62, 0.70))
GAUGE_STOPS = [(0.0, "#FF3A1E"), (0.3, "#FF9A3C"), (0.55, "#F4FEFF"), (0.78, "#B8FAFF"), (1.0, CYAN)]

# ---------------------------------------------------------------- layout (decimetres: the brief's metres x 10)
BOX = (1.9, 3.0, 2.4)  # half width, depth (Y from 0, the wearer's back), half height
DRUM_Z = 0.45  # the drum's centre height; (Y, radius) rings from inside the box to the recessed floor
DRUM = [(2.85, 1.86), (3.86, 1.90), (4.06, 1.84), (4.18, 1.70), (4.20, 1.56), (4.12, 1.46), (3.92, 1.43)]
COVER = (0.98, 0.07, 3.86, 4.10)  # radius, half the groove, back, front
LED = (1.10, 1.38, 28)  # inner, outer radius, half span in degrees
TANK = V((0, 1.9, 3.15))
TANK_END = [(2.30, 0.30), (2.16, 0.64), (1.92, 0.84), (1.60, 0.90)]  # (x, r) of one rounded end
ENGINE = (2.95, 2.4, -1.0, 6.0)  # centre x, y, z; splay out at the bottom, degrees
# (local z, r), top socket down to the bottom cap: collar, cone, body, the dividing ring, the narrower lower part
ENG = [(2.90, 0.40), (2.64, 0.44), (2.54, 0.60), (1.95, 0.93), (1.45, 1.06), (-0.48, 1.10), (-0.56, 1.19), (-0.80, 1.19),
       (-0.88, 1.00), (-2.30, 0.82), (-2.55, 0.70)]
EXHAUST = [(-2.45, 0.58), (-2.70, 0.60), (-2.94, 0.47), (-2.86, 0.38)]
SPIKE = [(0.0, 0.72), (0.10, 0.65), (0.21, 0.48), (0.29, 0.25), (0.33, 0.0)]  # (r, t) from the tip, t down from z -2.80
SHIELD = [(-2.05, 0.80, 60), (-2.40, 0.90, 62), (-3.00, 0.98, 62), (-3.50, 0.96, 52), (-3.73, 0.84, 26)]  # z, R, half span
GAUGE = (30, 0.55, 0.84, 0.175)  # degrees out from +Y, middle z, half length, half width
HOSE = (0.28, 0.35)  # corrugation: valley and rib radius


def engine(s):
    x, y, z, tilt = ENGINE
    return Matrix.Translation((s * x, y, z)) @ Matrix.Rotation(math.radians(-s * tilt), 4, "Y")


# ---------------------------------------------------------------- pieces
def extrude(P, prof, o, u, v, w, a, b, mat, **kw):
    """A 2D profile (along u, v about o) pushed along w from a to b."""
    loft(P, [[o + u * p + v * q + w * t for p, q in prof] for t in (a, b)], mat, **kw)


def shell(P, outer, inner, mat, **kw):
    """A curved plate: two grids of the same rows x columns, closed round the rim."""
    b = bmesh.new()
    vo = [[b.verts.new(p) for p in row] for row in outer]
    vi = [[b.verts.new(p) for p in row] for row in inner]
    R, C = len(outer), len(outer[0])
    for i in range(R - 1):
        for j in range(C - 1):
            b.faces.new((vo[i][j], vo[i][j + 1], vo[i + 1][j + 1], vo[i + 1][j]))
            b.faces.new((vi[i][j], vi[i + 1][j], vi[i + 1][j + 1], vi[i][j + 1]))
    rim = [(0, j) for j in range(C)] + [(i, C - 1) for i in range(1, R)] + [(R - 1, j) for j in range(C - 2, -1, -1)] + \
          [(i, 0) for i in range(R - 2, 0, -1)]
    for (i0, j0), (i1, j1) in zip(rim, rim[1:] + rim[:1]):
        b.faces.new((vo[i0][j0], vo[i1][j1], vi[i1][j1], vi[i0][j0]))
    P.add(b, mat, **kw)


def stadium(w, L, k=4):
    """A capsule outline: half width w, half length L, k segments per round end."""
    top = [(w * math.cos(a), L - w + w * math.sin(a)) for a in np.linspace(0, math.pi, k + 1)]
    return top + [(-p, -q) for p, q in top]


def polygon(r, n=8):
    return [(r * math.cos(2 * math.pi * (k + 0.5) / n), r * math.sin(2 * math.pi * (k + 0.5) / n)) for k in range(n)]


def resample(pts, n):
    """n points spaced evenly along a polyline."""
    d = [0.0]
    for a, b in zip(pts, pts[1:]):
        d.append(d[-1] + (b - a).length)
    out, j = [], 0
    for k in range(n):
        s = d[-1] * k / (n - 1)
        while j < len(d) - 2 and d[j + 1] < s:
            j += 1
        out.append(pts[j].lerp(pts[j + 1], (s - d[j]) / max(d[j + 1] - d[j], 1e-9)))
    return out


def bezier(p0, p1, p2, p3, n):
    return resample([p0 * (1 - t) ** 3 + p1 * (3 * (1 - t) ** 2 * t) + p2 * (3 * (1 - t) * t * t) + p3 * t ** 3
                     for t in (i / 240 for i in range(241))], n)


def spline(pts, n):
    """Catmull-Rom through pts."""
    pts = [V(p) for p in pts]
    q = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    dense = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1], q[i], q[i + 1], q[i + 2]
        for k in range(24):
            t = k / 24
            dense.append((b * 2 + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3) * 0.5)
    return resample(dense + [pts[-1]], n)


def shield_point(z, R, a):
    """On the heat shield's arc round the nozzle, a degrees from -Y (the wearer's side)."""
    return V((R * math.sin(math.radians(a)), -R * math.cos(math.radians(a)), z))


# ---------------------------------------------------------------- the model
def build():
    B, L, G = Soft("Jetpack_Body"), Part("Jetpack_Lights_Cyan"), Part("Jetpack_Gauges_Neon")
    bx, by, bz = BOX
    # ---- carrier box, flat against the wearer's back (Y = 0)
    box(B, (-bx, bx), (0, by), (-bz, bz), STEEL, bev=0.10, tag=T("box"))
    # ---- the drum on its back: rounded rim, recessed floor, a cover split by a vertical groove, four LED arcs
    o = V((0, 0, DRUM_Z))
    loft(B, [circle(o + Y * y, Y, r, 20) for y, r in DRUM], STEEL, tag=T("drum"))
    rc, g, y0, y1 = COVER
    al = math.acos(g / rc)
    half = [(rc * math.cos(a), rc * math.sin(a)) for a in np.linspace(-al, al, 9)]
    for s in (-1, 1):
        extrude(B, [(s * p, q) for p, q in half], o, X, Z, Y, y0, y1, STEEL, bev=0.035, tag=T("cover"), outline=False)
    r0, r1, span = LED
    for c0 in (0, 90, 180, 270):
        rings = []
        for a in np.radians(np.linspace(c0 - span, c0 + span, 7)):
            rd = V((math.cos(a), 0, math.sin(a)))
            rings.append([o + rd * r + Y * y for r, y in ((r0, 3.88), (r1, 3.88), (r1, 3.99), ((r0 + r1) / 2, 4.04), (r0, 3.99))])
        loft(L, rings, 0, tag=T("led"), outline=False)
    # ---- under the drum: a dark housing with a slot, the copper coil across it, the rocker switch on the left cheek
    box(B, (-1.45, 1.45), (2.90, 3.28), (-2.32, -1.56), DARK, bev=0.05, tag=T("housing"), outline=False)
    for s in (-1, 1):
        box(B, sorted((s * 0.62, s * 1.40)), (3.20, 3.72), (-2.26, -1.62), DARK, bev=0.05, tag=T("housing"), outline=False)
    loft(B, [circle(V((x, 3.42, -1.94)), X, 0.25, 12) for x in (-0.72, 0.72)], COPPER, tag=T("coil"), outline=False)
    box(B, (0.84, 1.20), (3.66, 3.80), (-2.12, -1.76), GRAPH, bev=0.025, tag=T("switch"), outline=False,
        inset=(Y, 0.045, 0.05, GRAPH, T("well")))
    prism(G, [(3.73, -2.02), (3.83, -2.02), (3.88, -1.86), (3.73, -1.86)], "x", 0.94, 1.10, GLOW, tag=T("rocker"))
    # ---- the fuel tank on top: a capsule across X, a riveted clamp round its middle, a steel dome, a valve on the right
    ends = [(-x, r) for x, r in TANK_END] + [(x, r) for x, r in reversed(TANK_END)]
    loft(B, [circle(TANK + X * x, X, r, 16) for x, r in ends], RED, tag=T("tank"))
    lathe(B, TANK, X, [(0.86, 0.36), (1.00, 0.36), (1.00, -0.36), (0.86, -0.36)], 16, STEEL, tags=T("clamp"))
    lathe(B, TANK + Z * 0.92, Z, [(0.0, 0.38), (0.19, 0.33), (0.30, 0.20), (0.35, 0.04), (0.35, -0.06)], 10, STEEL, tags=T("dome"))
    vp = TANK + X * -1.25
    loft(B, [circle(vp + Z * z, Z, r, 10) for z, r in ((0.70, 0.15), (1.02, 0.15), (1.02, 0.20), (1.10, 0.20))], GRAPH,
         tag=T("valve"), outline=False)
    # ---- the thrusters, splayed out at the bottom, each with its hose from the tank's end
    for s in (-1, 1):
        M = engine(s)
        R3 = M.to_3x3()
        loft(B, [[M @ p for p in circle(V((0, 0, z)), Z, r, 18)] for z, r in ENG], STEEL, tag=T("engine"))
        loft(B, [[M @ p for p in circle(V((0, 0, z)), Z, r, 14)] for z, r in EXHAUST], DARK, tag=T("exhaust"))
        lathe(B, M @ V((0, 0, -2.80)), -(R3 @ Z), SPIKE, 14, NOZZLE, tags=T("spike"))
        # the gauge: a dark frame with a sunk well, the capsule light in it
        deg, zc, gl, gw = GAUGE
        gd = V((s * math.sin(math.radians(deg)), math.cos(math.radians(deg)), 0))
        gt = Z.cross(gd)
        obox(B, M @ (gd * 1.06 + Z * zc), (R3 @ gt, R3 @ Z, R3 @ gd), (0.32, 1.0, 0.12), GRAPH, bev=0.03, tag=T("gframe"),
             outline=False, inset=(R3 @ gd, 0.07, 0.04, GRAPH, T("well")))
        loft(G, [[M @ (gt * p + Z * (zc + q) + gd * r) for p, q in stadium(gw, gl)] for r in (1.12, 1.215)], GLOW, bev=0.03,
             tag=T("gauge"), outline=False)
        # the heat shield on the wearer's side of the nozzle, its three ribs inside, facing the nozzle
        cols = lambda am: np.linspace(-am, am, 7)  # noqa: E731
        shell(B, [[M @ shield_point(z, R, a) for a in cols(am)] for z, R, am in SHIELD],
              [[M @ shield_point(z, R - 0.09, a) for a in cols(am)] for z, R, am in SHIELD], STEEL, bev=0.02, tag=T("shield"))
        for a in (-30, 0, 30):
            pts = [M @ shield_point(z, np.interp(-z, [-r[0] for r in SHIELD], [r[1] for r in SHIELD]) - 0.09, a) for z in (-2.45, -3.0, -3.45)]
            inward = R3 @ V((-math.sin(math.radians(a)), math.cos(math.radians(a)), 0))
            sweep(B, pts, inward, [(-0.05, -0.045), (0.10, -0.045), (0.10, 0.045), (-0.05, 0.045)], STEEL, tag=T("rib"), outline=False)
        top, up = M @ V((0, 0, 2.62)), (R3 @ Z).normalized()
        pts = bezier(TANK + X * (s * 2.05), TANK + V((s * 3.0, 0.05, 1.3)), top + up * 1.7, top, 17)
        sweep(B, pts, Y, lambda i: polygon(HOSE[i % 2], 8), GRAPH, tag=T("hose"), outline=False)
    # ---- the yellow cable down the right (-X) edge of the drum into the right thruster, with two black clips
    arc = [(-1.96 * math.cos(math.radians(a)), 3.10, DRUM_Z + 1.96 * math.sin(math.radians(a))) for a in (35, 15, -5, -25, -45)]
    pts = spline([(-0.95, 2.70, 2.25), (-1.20, 3.02, 2.50), (-1.52, 3.10, 2.12)] + arc + [(-1.95, 3.02, -1.30), (-2.25, 2.62, -2.10)], 21)
    tube(B, pts, 0.10, YELLOW, n=6, tag=T("cable"))
    for a in (15, -25):
        r = V((-math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        c = V((0, 3.10, DRUM_Z)) + r * 1.96
        obox(B, c, (r.cross(Y), r, Y), (0.07, 0.14, 0.14), GRAPH, tag=T("clip"), outline=False)
    return B, L, G


# ---------------------------------------------------------------- painting
def frames():
    """Each thruster's frame as numpy (rotation, origin): texels to its own (x, y, z)."""
    return {s: (np.array(engine(s).to_3x3()), np.array(engine(s).translation)) for s in (-1, 1)}


def eng_coords(c, s, R, t):
    """Local z, the angle round the thruster (0 out, 90 back, 180 in) and the radius."""
    lp = (c.P - t) @ R
    return lp, lp[:, 2], np.degrees(np.arctan2(lp[:, 1], lp[:, 0] * s))


def zones(c):
    """Before the coat: which colour each region gets."""
    x, y = c.P[:, 0], c.P[:, 1]
    for s, (R, t) in frames().items():
        e = on(c, "engine") & (x * s > 0)
        lp, lz, ang = eng_coords(c, s, R, t)
        c.mat[e & (lz < -0.90)] = DARK
        band = e & (lz < -0.98) & (lz > -1.62)
        c.mat[band & (np.mod((np.radians(ang) + lz) / 0.36, 1) < 0.5)] = YELLOW
        c.mat[e & (lz < -1.72) & (lz > -2.24) & (np.abs(ang - 90) < 30)] = GRAPH
    c.mat[on(c, "drum") & (c.N[:, 1] > 0.9) & (y < 3.95)] = GRAPH


def gleam(c, m, k=1.0):
    """Cel-shaded metal: a sharp gleam and a thinner second streak towards the light, a cool dark reflection away from it."""
    lit = c.N @ LIGHT
    c.put(m & (lit > 0.86), HI, 0.7 * k)
    c.put(m & (lit > 0.70) & (lit < 0.74), HI, 0.45 * k)
    c.put(m & (lit < -0.25), LO, 0.45 * k)


def paint(c):
    x, y, z = c.P.T
    nx, ny, nz = c.N.T
    lit = c.N @ LIGHT
    # ---- thrusters: gleams, seams, rivets, chipped hazard stripes, the vent's slats
    for s, (R, t) in frames().items():
        e = on(c, "engine") & (x * s > 0)
        lp, lz, ang = eng_coords(c, s, R, t)
        gleam(c, e)
        band = e & (lz < -0.98) & (lz > -1.62)
        stripe = band & (np.mod((np.radians(ang) + lz) / 0.36, 1) < 0.5)
        chip = noise3(lp * np.array((3.2, 3.2, 2.4)), 7 + s)
        c.put(stripe & (chip > 0.30), COLORS[STEEL] * 1.05)
        c.put(stripe & (chip > 0.24) & (chip <= 0.30), INK)
        for zl in (2.52, 1.95, -0.92, -0.98, -1.62):
            c.put(e & (np.abs(lz - zl) < 0.022), INK)
        vent = e & (lz < -1.72) & (lz > -2.24) & (np.abs(ang - 90) < 30)
        f = np.mod((lz + 2.24) / 0.104, 1)
        c.put(vent & (f > 0.50) & (f < 0.74), 2.6)
        c.put(vent & (f < 0.16), INK)
        c.put(e & ~vent & (lz < -1.69) & (lz > -2.27) & (np.abs(ang - 90) < 33), INK)
        sel = on(c, "engine", "exhaust") & (x * s > 0)
        M = np.array(engine(s))
        for zl in (1.75, -0.30, -2.05):
            r = np.interp(-zl, [-p[0] for p in ENG], [p[1] for p in ENG])
            for a in np.radians(np.arange(15, 360, 30)):
                if zl == -2.05 and abs(math.degrees(a) - 90) < 40:
                    continue
                at = M @ np.array((r * math.cos(a), r * math.sin(a), zl, 1.0))
                c.rivet(sel, at[:3], 0.045)
    # ---- drum: rim gleam and bolts, the cover's diagonal shine
    d = on(c, "drum")
    gleam(c, d & (c.mat == STEEL))
    for a in np.radians(np.arange(18, 360, 36)):
        c.rivet(d, (1.63 * math.cos(a), 4.19, DRUM_Z + 1.63 * math.sin(a)), 0.055)
    cv = on(c, "cover")
    u = x + (z - DRUM_Z) * 0.75
    c.put(cv & (ny > 0.9) & (u > 0.22) & (u < 0.40), HI, 0.55)
    c.put(cv & (ny > 0.9) & (u > 0.48) & (u < 0.54), HI, 0.4)
    # ---- the box's back: a panel line round it and four corner bolts
    bk = on(c, "box") & (ny > 0.9)
    c.put(bk & (((np.abs(np.abs(x) - 1.66) < 0.022) & (np.abs(z) < 2.16)) | ((np.abs(np.abs(z) - 2.16) < 0.022) & (np.abs(x) < 1.66))), INK)
    for xs in (-1.5, 1.5):
        for zs in (-2.02, 2.02):
            c.rivet(bk, (xs, BOX[1], zs), 0.06)
    # ---- tank: ruby shadow underneath, a sharp white gleam along the top, ink round the clamp, the warning sign
    tk = on(c, "tank")
    phi = np.degrees(np.arctan2(nz, ny))
    c.put(tk & (lit < -0.05), RUBY, 0.75)
    c.put(tk & (phi > 52) & (phi < 64) & (np.abs(nx) < 0.5), CREAM, 0.95)
    c.put(tk & (phi > 69) & (phi < 73) & (np.abs(nx) < 0.5), PINK, 0.7)
    c.put(tk & (np.abs(nx) > 0.55) & (lit > 0.45), PINK, 0.6)
    c.put(tk & (np.abs(np.abs(x) - 0.39) < 0.035), INK)
    u, v = x, 0.9 * np.arctan2(z - TANK.z, y - TANK.y)
    u0, v0, h = 1.0, 0.60, 0.58
    A, Bv, C = (u0 - h / 2, v0 - h * 0.289), (u0 + h / 2, v0 - h * 0.289), (u0, v0 + h * 0.577)

    def edge(p, q):  # signed distance to the line pq (positive inside)
        nn = np.array((p[1] - q[1], q[0] - p[0]))
        nn /= np.linalg.norm(nn)
        return (u - p[0]) * nn[0] + (v - p[1]) * nn[1]
    dist = np.minimum(np.minimum(edge(A, Bv), edge(Bv, C)), edge(C, A))
    back = tk & (y > TANK.y)
    c.put(back & (dist > 0), INK)
    c.put(back & (dist > 0.045), CREAM)
    c.put(back & (np.abs(u - u0) < 0.03) & (v > v0 - 0.02) & (v < v0 + 0.21), INK)
    c.put(back & ((u - u0) ** 2 + (v - v0 + 0.09) ** 2 < 0.036 ** 2), INK)
    cl = on(c, "clamp", "dome", "valve")
    gleam(c, cl)
    for xs in (-0.25, 0.25):
        for a in np.radians((15, 40, 140, 165)):
            c.rivet(on(c, "clamp"), (xs, TANK.y + math.cos(a), TANK.z + math.sin(a)), 0.05)
    # ---- hoses, cable, coil, heat shields, nozzles
    h = on(c, "hose")
    c.put(h & (lit > 0.55), 2.6)
    c.put(h & (lit > 0.82), 4.2)
    cb = on(c, "cable")
    c.put(cb & (lit > 0.45), hexc("#FFE680"), 0.85)
    c.put(cb & (lit < -0.1), hexc("#B07D00"), 0.8)
    co = on(c, "coil")
    w = np.mod((x + 0.72) / 0.12 + np.arctan2(z + 1.94, y - 3.42) / (2 * math.pi) * 0.5, 1)
    c.put(co & (w < 0.16), INK)
    c.put(co & (lit > 0.45) & (w > 0.3), hexc("#F0A56E"), 0.9)
    c.put(co & (lit > 0.7) & (w > 0.42) & (w < 0.62), CREAM, 0.95)
    sh = on(c, "shield", "rib")
    gleam(c, sh, 0.8)
    sp = on(c, "spike")
    c.put(sp & (lit > 0.6), 1.7)
    c.put(sp & (lit > 0.85), HI, 0.5)


def late(c):
    """After the ink and shadows: the gauges' glow and the rocker switch."""
    x = c.P[:, 0]
    deg, zc, gl, gw = GAUGE
    stops = np.array([p for p, _ in GAUGE_STOPS])
    cols = np.array([hexc(h) for _, h in GAUGE_STOPS])
    for s, (R, t) in frames().items():
        k = on(c, "gauge") & (x * s > 0)
        lz = ((c.P[k] - t) @ R)[:, 2]
        tt = np.floor(np.clip((lz - zc + gl) / (2 * gl), 0, 0.999) * 7) / 6
        c.rgb[k] = np.stack([np.interp(tt, stops, cols[:, i]) for i in range(3)], 1)
    rk = on(c, "rocker")
    c.rgb[rk] = hexc("#FF3B2A")
    c.rgb[rk & (c.N[:, 2] > 0.5)] = hexc("#FF8A6E")


def glowing(name, img):
    """The atlas, also as emission: the gauges light up in the previews."""
    m = material(name, img=img)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    nt.links.new(next(n for n in nt.nodes if n.type == "TEX_IMAGE").outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    return m


C0 = V((0, 0.21, -0.01))
VIEWS = [("back34", C0 + V((-1.15, 1.85, 0.95)), C0, 50), ("back34_left", C0 + V((1.3, 1.75, 0.7)), C0, 50),
         ("back", C0 + V((0, 2.5, 0.35)), C0, 50), ("side", C0 + V((2.5, 0.05, 0.2)), C0, 50),
         ("front", C0 + V((0.4, -2.4, 0.3)), C0, 50), ("top", C0 + V((0.2, 0.9, 2.3)), C0, 50),
         ("below", C0 + V((0.9, 1.6, -1.6)), C0, 50)]
NAMES = ["Jetpack_Body", "Jetpack_Lights_Cyan", "Jetpack_Gauges_Neon", "Jetpack_Outline"]


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for cl in list(bpy.data.collections):
        bpy.data.collections.remove(cl)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = "METRIC", 1.0
    coll, work = bpy.data.collections.new("Jetpack_Comic_Roblox"), bpy.data.collections.new("Work")
    sc.collection.children.link(coll)
    sc.collection.children.link(work)
    B, L, G = build()
    ol = outline("Jetpack_Outline", [B], V(), 0.06, material("Mat_Jetpack_Outline", col=hexc("#0D1014")), coll, floor=-99)
    cull([[B, L, G]])
    body, gauges, lights = (to_object(P, work, []) for P in (B, G, L))
    bpy.context.view_layer.update()

    def density(o, fs):
        if o is gauges:
            return 1.4
        if all(f.normal.y < -0.8 for f in fs):  # the face on the wearer's back is never seen
            return 0.3
        return 0.6 if all(f.normal.z < -0.7 for f in fs) else 1.0
    unwrap([body, gauges], density, margin=0.003, shape="CONVEX")
    c = Paint([body, gauges], bake_ao([body, gauges], [lights], "AO_Jetpack", (0.05, 0.45)), COLORS, plain=(T("gauge"), T("rocker")))
    zones(c)
    c.coat(up=1.08, down=0.78)
    paint(c)
    c.edges(ink=0.018, pale=0.02, rough=1.6, glint=1.4, chamfer=0.7)
    c.shade(far=0.26, dark=0.8, pitch=0, near=0.28)
    late(c)
    px = c.image()
    px[-24:, -24:, :3] = INK  # (nothing is unwrapped there) the outline's corner, for a game copy that joins it in
    img = save_image(os.path.join(HERE, "Tex_JetpackIndustrial.png"), px)
    for o, m in ((body, material("Mat_Jetpack", img=img)), (gauges, glowing("Mat_Jetpack_Gauges", img)),
                 (lights, neon("Mat_Jetpack_Lights_Cyan", CYAN))):
        for a in ("Mat", "Tag", "Chamfer", "Solid"):
            if a in o.data.attributes:
                o.data.attributes.remove(o.data.attributes[a])
        o.data.materials.clear()
        o.data.materials.append(m)
        work.objects.unlink(o)
        coll.objects.link(o)
    drop(work)
    ob = {}
    for o in (body, lights, gauges, ol):
        o.data.transform(Matrix.Scale(SMALL, 4))
        ob[o.name] = o
    bpy.context.view_layer.update()
    for p in ol.data.uv_layers[0].data:
        p.uv = (0.993, 0.993)
    only = [a for a in args if a != "draft"]
    preview(HERE, VIEWS, only, res=(1200, 1200))
    if not only or "scale" in only:
        preview(HERE, [("scale", V((1.7, 3.4, 0.5)), V((0, -0.1, -0.35)), 50)], res=(1200, 1200), stand=V((0, -0.15, -1.25)))
    lo, hi = bounds([o for n, o in ob.items() if n != "Jetpack_Outline"])
    print("TRIS", {n: tris(o) for n, o in ob.items()}, "SIZE", [round(v, 4) for v in hi - lo], "FROM", [round(v, 4) for v in lo])
    if "draft" in args:
        print("ZFIGHT", zfight([o for n, o in ob.items() if n != "Jetpack_Outline"]))
        return

    # ---- the brief's checklist
    lo, hi = check(ob, ["Jetpack_Outline"], (2200, 4200), 6000, zfight=False)
    assert zfight([o for n, o in ob.items() if n != "Jetpack_Outline"]) == 0, "z-fights"
    for want, got in ((0.84, hi.x - lo.x), (0.42, hi.y - lo.y), (0.92, hi.z - lo.z)):
        assert abs(got - want) < 0.01, ("size", want, got)
    assert abs(lo.y) < 1e-6 and abs(lo.x + hi.x) < 1e-4, "the back face lies on Y = 0, the pack is symmetric in X"
    flat = [p for p in world(body) if abs(p.y) < 1e-6]
    assert len(flat) >= 4 and all(abs(max(p[i] for p in flat) + min(p[i] for p in flat)) < 1e-4 for i in (0, 2)), \
        "the origin is the middle of the flat back face"
    tank = [p for p in world(body) if p.z > 0.40]
    assert tank and max(p.z for p in world(body)) > 0.43, "the tank and dome are on top (+Z)"
    assert min(p.y for p in world(lights)) > 0.38 and min(p.y for p in world(gauges)) > 0.2, "lights face +Y (the back)"
    path = os.path.join(HERE, "Jetpack_Industrial_Roblox.fbx")
    export(path, list(ob.values()))
    check_fbx(path, ob, 1)
    for n in NAMES[1:]:
        ob[n].parent = body
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    for im in bpy.data.images:
        if im.filepath:
            im.name = bpy.path.display_name_from_filepath(im.filepath)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "Jetpack_Industrial_Comic.blend"), compress=True)
    print("DONE")


if __name__ == "__main__":
    main()
