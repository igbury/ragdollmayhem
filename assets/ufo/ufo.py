# Comic (cel-shaded) UFO with violet lights for Roblox: builds, paints, checks, renders and exports.
#   blender -b --factory-startup -P assets/ufo/ufo.py [-- draft [view ...]]
# Writes next to this file: UFO.fbx (texture embedded), Tex_UFO.png (1024, alpha: the dome's glass), ufo.blend, preview_*.png.
# draft: renders only. The brief's checklist is asserted here and on the re-imported FBX.
# Metres, +Z up, front -Y, the origin on the axis in the middle of the saucer (deck's step at 1.0, hull's bottom at -1.0,
# dome to 2.7, reactor to -1.7). It is the same every 45 degrees: one sector (round +X) is built and painted, then copied.
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "comic"))
from kit import *  # noqa: E402,F403

HERE = os.path.dirname(os.path.abspath(__file__))  # (the kit has its own)
SEG = 32
STEP = 2 * math.pi / SEG
half = lambda s, k: mix(hexc(s), slate(s), k)  # noqa: E731  (greys go navy under the game's sky: part of the way warm)
STEEL_C, SHADE_C, DARK_C = half("#768296", 0.28), half("#434C5E", 0.28), half("#222633", 0.4)
VIOLET, PINK, LAV = hexc("#9D2BFF"), hexc("#C44DFF"), hexc("#F3DBFF")
NAVY = hexc("#171036")
ST, PL, DK, GL, SE = range(5)
COLORS = [STEEL_C, SHADE_C, DARK_C, NAVY, half("#3A3550", 0.2)]
(T_NONE, T_DECK, T_RING, T_RIM, T_BAND, T_LIP, T_POCKET, T_MID, T_WELL, T_EMIT, T_COLLAR, T_FLOOR, T_SOCKET, T_RIB, T_GLASS, T_STEP,
 T_SCREEN) = range(17)

# profile (r, z, material, tag, chamfer) of the strip that starts there; from the top, outwards, round the rim and back underneath
TOP = [(2.42, 1.00, ST, T_STEP, 0), (2.67, 1.00, ST, T_NONE, 1), (2.73, 0.94, ST, T_STEP, 0), (2.75, 0.83, ST, T_DECK, 0),
       (3.15, 0.80, ST, T_NONE, 1), (3.19, 0.855, PL, T_RING, 0), (3.43, 0.82, ST, T_NONE, 1), (3.48, 0.745, ST, T_DECK, 0),
       (4.45, 0.575, ST, T_NONE, 1), (4.49, 0.63, PL, T_RING, 0), (4.74, 0.565, ST, T_NONE, 1), (4.79, 0.49, ST, T_DECK, 0),
       (5.42, 0.305, DK, T_NONE, 0), (5.50, 0.205, DK, T_NONE, 0), (5.58, 0.30, ST, T_NONE, 1), (5.65, 0.335, ST, T_RIM, 0),
       (5.87, 0.262, ST, T_RIM, 0), (6.00, 0.11, ST, T_RIM, 0), (6.00, -0.11, ST, T_RIM, 0), (5.87, -0.262, ST, T_RIM, 0),
       (5.65, -0.335, ST, T_NONE, 1), (5.58, -0.30, DK, T_NONE, 0), (5.50, -0.205, DK, T_NONE, 0), (5.42, -0.305, PL, T_BAND, 0),
       (5.06, -0.455, PL, T_BAND, 0), (4.74, -0.645, PL, T_BAND, 0), (4.44, -0.93, ST, T_NONE, 1), (4.37, -0.98, ST, T_LIP, 0),
       (4.25, -0.98, ST, T_NONE, 1), (4.19, -0.93, DK, T_POCKET, 0), (4.16, -0.44, None, 0, 0)]
CENTRE = [(2.70, -0.44, DK, T_POCKET, 0), (2.70, -0.98, ST, T_NONE, 1), (2.63, -1.05, ST, T_MID, 0), (2.50, -1.24, ST, T_NONE, 1),
          (2.40, -1.29, PL, T_MID, 0), (2.22, -1.62, ST, T_NONE, 1), (2.13, -1.70, ST, T_MID, 0), (1.97, -1.70, ST, T_NONE, 1),
          (1.90, -1.64, DK, T_WELL, 0), (1.86, -1.26, DK, T_WELL, 0), (1.26, -1.26, DK, T_EMIT, 0), (1.20, -1.38, DK, T_NONE, 1),
          (1.11, -1.43, DK, T_EMIT, 0), (0.46, -1.46, DK, T_NONE, 1), (0.39, -1.53, DK, T_EMIT, 0), (0, -1.55, None, 0, 0)]
FLOOR = [(0, 0.97, DK, T_FLOOR, 0), (2.32, 0.97, None, 0, 0)]
COLLAR = [(2.34, 1.36, ST, T_COLLAR, 0), (2.46, 1.36, ST, T_NONE, 1), (2.545, 1.30, ST, T_COLLAR, 0), (2.57, 1.22, DK, T_COLLAR, 0),
          (2.47, 1.20, None, 0, 0)]
COLLAR2 = [(2.47, 1.105, DK, T_COLLAR, 0), (2.58, 1.085, ST, T_NONE, 1), (2.60, 1.05, ST, T_COLLAR, 0), (2.60, 1.00, None, 0, 0)]
DOME_R, DOME_Z, DOME_TOP, DOME_N, DOME_P = 2.35, 1.35, 2.70, 8, 2 / 2.25
LAMP = V((4.90, 0, -0.55)), V((0.50, 0, -0.866))  # middle and direction of a rim lamp's socket (turned to its angle)
LAMPS = (-11.25, 11.25)  # degrees in the sector: 16 all round
TORUS_R, TORUS_T, TORUS_Z = 1.55, 0.24, -1.43


def polar(r, a, z):
    return V((r * math.cos(a), r * math.sin(a), z))


def spin(P, prof, k0, n):
    """A strip round Z for every step of the profile, n segments from segment k0 on."""
    for (r0, z0, mat, tag, ch), (r1, z1, *_) in zip(prof, prof[1:]):
        if mat is None:
            continue
        for k in range(k0, k0 + n):
            a, b = k * STEP, (k + 1) * STEP
            pts = [polar(r0, a, z0), polar(r1, a, z1), polar(r1, b, z1), polar(r0, b, z0)]
            if r0 < 1e-6:
                pts = pts[:3]
            elif r1 < 1e-6:
                pts = [pts[0], pts[1], pts[3]]
            f = P.bm.faces.new([P.bm.verts.new(p) for p in pts])
            f.normal_update()
            out = V((0, 0, r1 - r0)) + polar(z0 - z1, (a + b) / 2, 0)
            if f.normal.dot(out) < 0:
                f.normal_flip()
            f[P.lm], f[P.lt], f[P.lc] = mat, tag, ch


def dome_profile(n):
    out = []
    for k in range(n + 1):
        t = math.pi / 2 * k / n
        out.append((DOME_R * max(math.cos(t), 0) ** DOME_P if k < n else 0.0, DOME_Z + (DOME_TOP - DOME_Z) * math.sin(t) ** DOME_P, GL, T_GLASS, 0))
    return out[::-1]


def rib(P, deg):
    """One vane across the pocket under the hull, slightly curved; open where it meets the hull."""
    w, c, secs = 0.07, 0.035, []
    for r, turn, low in ((2.67, 0.0, -0.955), (3.40, 1.1, -0.95), (4.21, 5.0, -0.92)):
        a = math.radians(deg - 2.4 + turn)
        mid, t = polar(r, a, 0), V((-math.sin(a), math.cos(a), 0))
        top = -0.49
        secs.append([mid + t * x + Z * z for x, z in ((-w, top), (-w, low + c), (-w + c, low), (w - c, low), (w, low + c), (w, top))])
    for s, e in zip(secs, secs[1:]):
        c0 = sum(s + e, V()) / 12
        for i in range(5):
            f = P.bm.faces.new([P.bm.verts.new(p) for p in (s[i], s[i + 1], e[i + 1], e[i])])
            f.normal_update()
            if f.normal.dot(f.calc_center_median() - c0) < 0:
                f.normal_flip()
            f[P.lm], f[P.lt], f[P.lc] = DK, T_RIB, int(i in (1, 3))


def at_angle(v, deg):
    return Matrix.Rotation(math.radians(deg), 4, "Z") @ v


def build():
    hull, dome, vents, glass, seat = (Part(n) for n in ("Hull", "Collar", "Vents", "Glass", "Seat"))
    spin(hull, TOP, -2, 4)
    spin(hull, CENTRE, -2, 4)
    spin(hull, FLOOR, -2, 4)
    for d in LAMPS:
        lathe(hull, at_angle(LAMP[0], d), at_angle(LAMP[1], d), [(0.15, 0.085), (0.215, 0.07), (0.245, -0.05)], 8, DK, T_SOCKET)
    spin(dome, COLLAR, -2, 4)
    spin(dome, COLLAR2, -2, 4)
    spin(glass, dome_profile(DOME_N), -4, 8)
    for k in range(4):
        rib(vents, -16.875 + 11.25 * k)
    box(seat, (-0.34, 0.34), (-0.30, 0.36), (0.96, 1.15), SE, bev=0.05)
    prism(seat, [(0.22, 1.12), (0.42, 1.12), (0.56, 1.82), (0.38, 1.86)], "x", -0.30, 0.30, SE, bev=0.05)
    prism(seat, [(-1.32, 0.96), (-1.02, 0.96), (-1.02, 1.10), (-1.32, 1.26)], "x", -0.46, 0.46, DK, tag=T_SCREEN)
    core, acc = Part("UFO_Lights_Purple_Core"), Part("UFO_Lights_Purple_Accents")
    spin(core, [(TORUS_R + TORUS_T * math.cos(a), TORUS_Z + TORUS_T * math.sin(a), 0, 0, 0) for a in
                (-2 * math.pi * k / 8 + math.pi / 8 for k in range(9))], 0, SEG)
    spin(core, [(4.19, -0.485, 0, 0, 0), (2.69, -0.56, 0, 0, 0)], 0, SEG)
    spin(acc, [(2.46, 1.22, 0, 0, 0), (2.535, 1.152, 0, 0, 0), (2.46, 1.085, 0, 0, 0)], 0, SEG)
    for k in range(8):
        for d in LAMPS:
            lathe(acc, at_angle(LAMP[0], d + 45 * k), at_angle(LAMP[1], d + 45 * k), [(0, 0.145), (0.10, 0.128), (0.152, 0.07)], 8, 0)
    # the silhouette, closed, for the outline
    prof = [(r, z) for r, z, *_ in dome_profile(6)] + [(2.46, 1.36), (2.575, 1.29), (2.60, 1.05), (2.73, 0.97), (2.75, 0.84)] + \
        [(3.19, 0.85), (3.46, 0.80), (4.45, 0.60), (4.74, 0.565), (5.42, 0.31), (5.65, 0.335), (5.87, 0.262), (6.00, 0.11), (6.00, -0.11), (5.87, -0.262), (5.65, -0.335),
         (5.42, -0.305), (4.74, -0.645), (4.42, -0.95), (4.25, -0.98), (2.66, -1.02), (2.50, -1.24), (2.40, -1.29), (2.15, -1.69), (1.97, -1.70), (0, -1.70)]
    vs, fs, rows = [], [], []
    for r, z in prof:
        rows.append(list(range(len(vs), len(vs) + (1 if r < 1e-6 else SEG))))
        vs += [polar(r, k * STEP, z) for k in range(len(rows[-1]))]
    for a, b in zip(rows, rows[1:]):
        for k in range(SEG):
            j = (k + 1) % SEG
            fs.append([a[0], b[k], b[j]] if len(a) == 1 else [a[k], b[0], a[j]] if len(b) == 1 else [a[k], b[k], b[j], a[j]])
    hull.shells.append((vs, fs))
    return hull, dome, vents, glass, seat, core, acc


# ---------------------------------------------------------------- paint
def seam(a, b):
    """Both ends on the sector's own border."""
    def on(p):
        t = math.degrees(math.atan2(p[1], p[0]))
        return np.hypot(p[0], p[1]) < 1e-3 or abs(abs(t) - 22.5) < 0.02 or abs(abs(t) - 45) < 0.02
    return on(a) and on(b)


def paint(c):
    x, y, z = c.P.T
    r, th = np.hypot(x, y), np.degrees(np.arctan2(y, x))
    arc = np.radians(th) * r  # metres along the circle from the sector's middle
    tag, mat = c.tag, c.mat
    edge = np.radians(22.5 - abs(th)) * r  # to the sector's border
    up = c.N[:, 2] > 0
    dash = noise3(c.P * 2.0 + 3.3, 12) > -0.35

    def line(sel, d, w=0.020, light=True):
        c.put(sel & (d < w), INK)
        if light:
            c.put(sel & (d >= w) & (d < w * 1.75) & dash, 1.55, 0.6)

    # ---- deck: sectors, rings, dark plates, rivets
    deck = tag == T_DECK
    line(deck, abs(edge), 0.018)
    outer = deck & (r > 4.79)
    mid = deck & (r > 3.4) & (r < 4.5)
    inner = deck & (r < 3.2)
    c.put(mid & (r < 3.66), 0.80)
    c.put(mid & (r < 3.60), 0.72)
    line(mid, abs(r - 3.66), 0.013, False)
    line(mid, abs(arc) + np.where(r < 3.66, 9, 0), 0.013)
    for s in (-1, 1):  # two dark plates in every sector
        d = np.maximum(abs(arc - s * np.radians(11.25) * r) - 0.34, abs(r - 4.05) - 0.20)
        k = mid & (d < 0)
        c.put(k, SHADE_C * 0.82)
        c.put(k & (np.mod(r * 1.0 + arc * 0.6, 0.16) < 0.03), SHADE_C * 0.62)
        c.put(mid & (abs(d) < 0.014), INK)
        c.put(mid & (d > 0.014) & (d < 0.030) & dash, 1.5, 0.7)
        bar = np.maximum(abs(arc - s * np.radians(11.25) * r) - 0.20, abs(r - 4.05) - 0.035)  # a violet slit in it
        c.put(k & (bar < 0.018), INK)
        c.put(k & (bar < 0), VIOLET)
        c.put(k & (bar < -0.014), PINK)
    for q in np.linspace(-18.5, 18.5, 5):
        for rr, zz in ((4.35, 0.593), (3.74, 0.70)):
            c.rivet(mid, polar(rr, math.radians(q), zz)[:], 0.034)
    line(outer, abs(arc), 0.014)
    line(outer, abs(r - 5.22), 0.011, False)
    for q in (-16.9, -11.25, -5.6, 5.6, 11.25, 16.9):
        c.rivet(outer, polar(5.31, math.radians(q), 0.337)[:], 0.032)
    k = outer & (r < 5.20) & (abs(abs(th) - 11.25) < 4.2) & (r > 4.90)
    c.put(k, SHADE_C)
    line(outer, np.abs(np.maximum((abs(abs(th) - 11.25) - 4.2) * 0.0875, abs(r - 5.05) - 0.15)), 0.011, False)
    for q in (-15, -5, 5, 15):
        c.rivet(inner, polar(2.96, math.radians(q), 0.815)[:], 0.032)
    ring = tag == T_RING
    c.put(ring, SHADE_C * 1.18)
    c.put(ring & (np.mod(th + 45, 3.75) < 0.55), SHADE_C * 0.62)
    c.put(ring & (edge < 0.10), STEEL_C)
    line(ring, abs(edge - 0.10), 0.012, False)
    # ---- rim: two tones, joints, rivets
    rim = tag == T_RIM
    c.put(rim & (z < 0.0), 0.80)
    c.put(rim & (z < -0.11), 0.66)
    c.put(rim & (z > 0.10) & (z < 0.20) & dash, 1.30, 0.8)
    line(rim, abs(edge), 0.020)
    line(rim, abs(arc), 0.013, False)
    c.put(rim & (abs(z + 0.005) < 0.011), INK)
    for q in (-16.9, -5.6, 5.6, 16.9):
        c.rivet(rim, polar(5.94, math.radians(q), 0.185)[:], 0.034)
    # ---- underneath
    band, lip, midr = tag == T_BAND, tag == T_LIP, tag == T_MID
    c.put(band, SHADE_C * 0.92)
    c.put(band & (r < 4.72), SHADE_C * 0.74)
    line(band, abs(edge), 0.018)
    line(band, abs(arc), 0.012, False)
    line(band, abs(r - 5.30), 0.012, False)
    for d in LAMPS:  # the lamps' glow on the plates round them
        q = np.linalg.norm(c.P - np.array(at_angle(LAMP[0], d)), axis=1)
        for rad, a in ((0.52, 0.22), (0.40, 0.30), (0.31, 0.45)):
            c.put(band & (q < rad), VIOLET, a)
        c.put((tag == T_SOCKET) & (q < 0.215), VIOLET, 0.8)
        c.put((tag == T_SOCKET) & (q < 0.180), PINK, 0.8)
        c.put(band & (abs(q - 0.262) < 0.014), INK)
        for s in (-1, 1):
            c.rivet(band, at_angle(polar(5.24, 0, -0.38), d + s * 6.0)[:], 0.028)
    c.put(lip, STEEL_C * 0.86)
    line(lip, abs(edge), 0.016, False)
    for q in np.linspace(-19.7, 19.7, 8):
        c.rivet(lip, polar(4.31, math.radians(q), -0.98)[:], 0.030)
    c.put(midr, STEEL_C * 0.80)
    c.put(midr & (mat == PL), SHADE_C * 0.9)
    line(midr, abs(edge), 0.016)
    for q in (-16.9, -5.6, 5.6, 16.9):
        c.rivet(midr & (r > 2.5), polar(2.565, math.radians(q), -1.145)[:], 0.034)
        c.rivet(midr & (r < 2.13), polar(2.05, math.radians(q), -1.70)[:], 0.030)
    k = midr & (mat == PL) & (abs(th) < 9) & (z < -1.36) & (z > -1.56)
    c.put(k, DARK_C * 1.2)
    c.put(midr & (mat == PL) & (np.minimum(abs(abs(th) - 9) * 0.04, 9) < 0.011) & (z < -1.36) & (z > -1.56), INK)
    c.put(midr & (mat == PL) & (abs(th) < 9) & ((abs(z + 1.36) < 0.011) | (abs(z + 1.56) < 0.011)), INK)
    c.put(k & (abs(z + 1.46) < 0.035) & (abs(th) < 7), VIOLET)
    c.put(k & (abs(z + 1.46) < 0.016) & (abs(th) < 6.6), PINK)
    # ---- baked violet: the pocket behind the vanes, the vanes, the reactor's well, the collar, the floor
    pocket, vane = tag == T_POCKET, tag == T_RIB
    for top, a in ((-0.86, 0.22), (-0.74, 0.34), (-0.63, 0.50)):
        c.put(pocket & (z > top), VIOLET, a)
    c.put(pocket & (z > -0.56), PINK, 0.75)
    c.put(vane, DARK_C)
    for top, a in ((-0.86, 0.16), (-0.75, 0.30), (-0.65, 0.45)):
        c.put(vane & (z > top) & (abs(c.N[:, 2]) < 0.5), VIOLET, a)
    c.put(vane & (z > -0.565) & (abs(c.N[:, 2]) < 0.5), PINK, 0.75)
    c.put(vane & (c.N[:, 2] < -0.85), DARK_C * 1.5)
    well = tag == T_WELL
    for d, a in ((0.36, 0.25), (0.26, 0.40), (0.16, 0.55)):
        c.put(well & (abs(np.hypot(r - TORUS_R, z - TORUS_Z) - TORUS_T) < d), VIOLET, a)
    c.put(well & (abs(np.hypot(r - TORUS_R, z - TORUS_Z) - TORUS_T) < 0.08), PINK, 0.7)
    emit = tag == T_EMIT
    c.put(emit, DARK_C * 0.8)
    c.put(emit & (r > 1.16), VIOLET, 0.55)
    flat = emit & (r < 1.11)
    for rr, w in ((1.03, 0.028), (0.78, 0.018), (0.33, 0.024)):
        c.put(flat & (abs(r - rr) < w + 0.014), VIOLET)
        c.put(flat & (abs(r - rr) < w), PINK)
        c.put(flat & (abs(r - rr) < w * 0.45), LAV)
    ray = flat & (r < 1.03) & (r > 0.48)
    c.put(ray & (abs(arc) < 0.036), VIOLET)
    c.put(ray & (abs(arc) < 0.020), PINK)
    c.put(ray & (abs(arc) < 0.008), LAV)
    c.put(flat & (r < 0.20), VIOLET)
    c.put(flat & (r < 0.16), PINK)
    c.put(flat & (r < 0.10), LAV)
    col = tag == T_COLLAR
    for d, a in ((0.13, 0.30), (0.09, 0.40), (0.06, 0.55)):
        c.put(col & (abs(z - 1.152) < d + 0.02), VIOLET, a)
    c.put((tag == T_STEP) & (r < 2.67) & (r > 2.58), VIOLET, 0.35)
    line(col, abs(edge), 0.012, False)
    fl = tag == T_FLOOR
    for rr, a in ((1.75, 0.18), (1.95, 0.25), (2.12, 0.40)):
        c.put(fl & (r > rr), VIOLET, a)
    c.put(fl & (abs(r - 1.55) < 0.015), INK)
    c.put(fl & (r < 1.5) & (np.mod(x, 0.30) < 0.02), 1.6, 0.5)
    c.put((tag == T_SCREEN) & (c.N[:, 2] > 0.5), VIOLET)
    k = (tag == T_SCREEN) & (c.N[:, 2] > 0.5) & (abs(abs(x) - 0.22) < 0.16) & (abs(y + 1.17) < 0.09)
    c.put(k, PINK)
    c.put(k & (np.mod(y, 0.05) < 0.012), LAV)


def paint_glass(c):
    """Dark violet glass: three tones upwards, one slanted white-violet reflection to each side, an ink rim. Gives the alpha."""
    g = c.tag == T_GLASS
    x, y, z = c.P.T
    v = (z - DOME_Z) / (DOME_TOP - DOME_Z)
    col = np.where((v > 0.80)[:, None], hexc("#5B3CA8"), np.where((v > 0.42)[:, None], hexc("#33226E"), NAVY))
    a = np.where(v > 0.80, 0.58, np.where(v > 0.42, 0.60, 0.66))
    d = y + 0.55 * (z - DOME_Z)  # y: to the side, seen from the sector's middle
    cut = (v > 0.16) & (v < 0.86) & (x > 0.6)
    for lo, hi in ((-0.62, 0.02), (0.18, 0.32)):
        m = cut & (d > lo) & (d < hi)
        col[m], a[m] = mix(LAV, PINK, 0.22), 0.80
        m = cut & (d > lo) & (d < lo + (hi - lo) * 0.28)
        col[m], a[m] = hexc("#FFFFFF"), 0.88
    m = (v < 0.50) & (v > 0.12) & (x > 0.4) & (y > 0.85) & (d > 1.05) & (d < 1.20)
    col[m], a[m] = mix(LAV, PINK, 0.5), 0.7
    rim = z < DOME_Z + 0.05
    col[rim], a[rim] = INK, 1.0
    rim = (z > DOME_Z + 0.05) & (z < DOME_Z + 0.10)
    col[rim], a[rim] = VIOLET, 0.9
    c.rgb[g] = col[g]
    return np.where(g, a, 1.0)


# ---------------------------------------------------------------- checks, previews
NAMES = ["UFO_Hull", "UFO_Dome", "UFO_UnderVents", "UFO_Lights_Purple_Core", "UFO_Lights_Purple_Accents", "UFO_Outline"]
VIEWS = (("34", (12.5, -14.5, 6.2), (0, 0, 0.2), 48), ("side", (0, -26, 1.2), (0, 0, 0.4), 62), ("under", (9.0, -11.0, -8.5), (0, 0, -0.4), 46),
         ("bottom", (0.01, 0, -20), (0, 0, 0), 48), ("top", (0.01, 0, 21), (0, 0, 0), 48), ("dome", (4.6, -6.4, 4.3), (0, 0, 1.5), 46),
         ("vents", (4.2, -5.2, -3.4), (1.4, -1.8, -0.8), 40), ("rim", (4.6, -8.4, 2.0), (2.2, -4.2, 0.2), 50))


def checks(ob):
    lo, hi = check(ob, ["UFO_Outline"], (3500, 6500), 9000)
    assert abs(hi.x - lo.x - 12.0) < 0.01 and abs(hi.y - lo.y - 12.0) < 0.01 and abs(hi.z - lo.z - 4.4) < 0.01
    assert all(abs(a + b) < 0.01 for a, b in ((lo.x, hi.x), (lo.y, hi.y))), "the origin is on the axis"
    img = bpy.data.images.load(os.path.join(HERE, "Tex_UFO.png"), check_existing=False)
    px = np.array(img.pixels[:]).reshape(-1, 4)[:, :3]
    s, w = px.max(1), px.max(1) - px.min(1)
    red = (px[:, 0] > px[:, 2] * 1.35) & (w > 0.30 * s) & (s > 0.15)
    print("red or orange texels:", int(red.sum()))
    assert not red.any(), "no red, no orange"
    for n in NAMES[3:5]:
        m = ob[n].data.materials[0]
        assert m.diffuse_color[2] > m.diffuse_color[0] > m.diffuse_color[1], n


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    coll, work = scene("UFO_Purple_Comic_Roblox")
    hull, dome, vents, glass, seat, core, acc = build()
    ink = material("Mat_UFO_Outline", col=hexc("#0D0E14"))
    ol = outline("UFO_Outline", [hull], V(), 0.048, ink, coll, floor=-99)
    S = {p.name: to_object(p, work, []) for p in (hull, dome, vents, glass, seat)}
    turned = [Matrix.Rotation(math.radians(45 * k), 4, "Z") for k in range(8)]
    shade = bpy.data.meshes.new("shade")  # the other seven sectors, for the ambient occlusion
    bm = bmesh.new()
    for n in ("Hull", "Collar", "Vents"):
        for M in turned[1:]:
            me = clean(S[n].data.copy())
            me.transform(M)
            bm.from_mesh(me)
            bpy.data.meshes.remove(me)
    bm.to_mesh(shade)
    bm.free()
    shade = bpy.data.objects.new("shade", shade)
    work.objects.link(shade)
    bpy.context.view_layer.update()

    def scale(o, _faces):
        return {"Glass": 0.62, "Seat": 0.55}.get(o.name, 1.0)
    objs = list(S.values())
    unwrap(objs, scale)
    c = Paint(objs, bake_ao(objs, [shade], "AO", (0.06, 0.55)), COLORS, seam, plain=(T_GLASS, T_POCKET, T_WELL, T_EMIT, T_RIB))
    c.coat(up=1.12, down=0.80)
    paint(c)
    c.edges(ink=0.016, pale=0.016, skip=(T_SOCKET,), glint=1.28, chamfer=0.75)
    c.shade(far=0.50, dark=0.74, pitch=0.10, deep=0.22, near=0.30)
    img = save_image(os.path.join(HERE, "Tex_UFO.png"), c.image_alpha(paint_glass(c)))

    mat = material("Mat_UFO_Atlas", img=img)
    mg = material("Mat_UFO_Dome_Glass", img=img)
    nt = mg.node_tree
    tex, bsdf = (next(n for n in nt.nodes if n.type == t) for t in ("TEX_IMAGE", "BSDF_PRINCIPLED"))
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    mg.surface_render_method = "BLENDED"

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
    ob = {"UFO_Hull": finish(whole((S["Hull"], turned), (S["Seat"], [Matrix()])), "UFO_Hull", coll, mat),
          "UFO_Dome": finish(whole((S["Collar"], turned), (S["Glass"], turned[::2])), "UFO_Dome", coll, mg),
          "UFO_UnderVents": finish(whole((S["Vents"], turned)), "UFO_UnderVents", coll, mat)}
    for p, col in ((core, "#B44DFF"), (acc, "#A63DFF")):
        o = to_object(p, work, [])
        bm = bmesh.new()
        bm.from_mesh(clean(o.data))
        ob[p.name] = finish(bm, p.name, coll, neon("Mat_" + p.name, col))
    ob["UFO_Outline"] = ol
    ob = {n: ob[n] for n in NAMES}
    drop(work)
    for n, o in ob.items():
        o.name = n  # (the lights' raw parts had the names until now)
    preview(HERE, VIEWS, [a for a in args if a != "draft"])
    if "draft" in args:
        print({n: tris(o) for n, o in ob.items()}, sum(tris(o) for n, o in ob.items() if n != "UFO_Outline"))
        return
    checks(ob)
    export(os.path.join(HERE, "UFO.fbx"), list(ob.values()))
    check_fbx(os.path.join(HERE, "UFO.fbx"), ob, 1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "ufo.blend"), compress=True)
    print("DONE")


if __name__ == "__main__":
    main()
