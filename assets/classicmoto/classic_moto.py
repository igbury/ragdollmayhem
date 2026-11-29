# Classic British roadster motorcycle (Bullet-style single) in comic cel style for Roblox: 7 MeshParts, one 2048
# atlas with baked two-tone AO, ink hatching, cel strokes and COMIC CHROME (sky / dark horizon line / ground bands
# and white diagonal glints, computed per pixel from the surface normal in the bake), plus a black inverted-hull
# outline. Reuses the COSMIC bike's builder, unwrap, bake and outline (assets/bike).
# Headless (does not touch an open Blender session):
#   blender -b --factory-startup -P assets/classicmoto/classic_moto.py
# Writes next to this file: ClassicMoto.fbx (texture embedded), ClassicMoto_Albedo_2048.png, classic_moto.blend,
# preview_side.png, preview_34.png, preview_back.png.
# Axes: metres, +Z up, faces -Y, tyres rest on Z = 0, exhaust and polished engine cover on the left (+X).
# FBX pre-scaled to 1 stud = 0.28 m (~7.7 studs long). Outline faces are reversed: keep DoubleSided = false.
# Roblox setup: Moto_Frame is the PrimaryPart; Moto_Steering hinges on its "steer_axis" through its pivot;
# Moto_Stand is modelled folded, rotate it "deploy_deg" about +X (Blender) round its pivot to park;
# Moto_Light_Head (welded to Steering) and Moto_Light_Tail (welded to Frame) take Material = Neon.
# Every textured part: SurfaceAppearance/TextureID, Roughness 0.9, Metalness 0.
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bike"))
import cosmic_bike as cb  # noqa: E402
from cosmic_bike import Part, SQ2, X, Z, cyl_x, hexc, line, lin, loft, rho, tube, annulus, bezier, mix, math_node, feed  # noqa: E402

cb.HERE, cb.SIZE, cb.ALBEDO = HERE, 2048, "ClassicMoto_Albedo_2048.png"
Y = V((0, 1, 0))

# palette (brief section 4B)
DARK, DARK_SH, DARK_HI = hexc("#21252B"), hexc("#14171B"), hexc("#3E4550")
BLUE = hexc("#1B5E8A")
PIPING = hexc("#F5F7FA")
ALU, ALU_SH, ALU_HI = hexc("#8D97A3"), hexc("#353B42"), hexc("#C4CFD9")
RED, GLASS, INK = hexc("#E62429"), hexc("#EEF5FA"), hexc("#050505")
SKY, HORIZON, GROUND, WHITE = hexc("#DCEBF5"), hexc("#2B3540"), hexc("#7E8B99"), hexc("#FFFFFF")
CHROME = SKY  # chrome faces are flagged by Dec 9; the bake replaces their colour with the band ramp


def ch(t, n):
    return CHROME, 9


# ---------------------------------------------------------------- layout (side view y, z)
R_OUT, TW, TH = 0.335, 0.062, 0.058  # tyre outer radius, half width, radial half height (~15% fat)
R_MAJ = R_OUT - TH * math.cos(math.pi / 8)  # the 8-sided tyre's tread face lands exactly on Z = 0
FRONT, REAR = V((0, -0.66, R_OUT)), V((0, 0.66, R_OUT))
AXIS = V((0, math.sin(math.radians(27)), math.cos(math.radians(27))))  # 27 deg rake, through the front hub
W = V((0, -AXIS.z, AXIS.y))  # perpendicular to the fork, forward
LEG = 0.112  # fork leg x
FRAME_PIVOT = V((0, -0.02, 0.25))
STAND_PIVOT, STAND_LEN, STAND_FOLD = V((0, 0.10, 0.16)), 0.16, math.radians(75)
SWING = V((0, 0.18, 0.33))
CYL_BASE, CYL_DIR = V((0, -0.07, 0.35)), V((0, -0.2, 0.98)).normalized()
LAMP = V((0, -0.50, 0.89))


def ax(t):
    return FRONT + AXIS * t


def box(P, a, b, hs, hu, c, hull=False, paint=None, k=1):
    tube(P, line(a, b, k), hs * SQ2, c, n=4, caps=(True, True), hull=hull, paint=paint, ry=hu * SQ2)


def ring_y(c, r, seg):  # circle facing -Y
    return [c + V((math.cos(a) * r, 0, math.sin(a) * r)) for a in (2 * math.pi * k / seg for k in range(seg))]


# tank: teardrop rings along Y, superellipse section (flat-ish sides for the knee pads)
TANK_T = (0, 0.08, 0.25, 0.5, 0.75, 0.92, 1)
TANK_W = (0.04, 0.105, 0.150, 0.155, 0.13, 0.09, 0.04)
TANK_TOP = (0.865, 0.92, 0.94, 0.935, 0.91, 0.88, 0.855)
TANK_BOT = (0.80, 0.755, 0.735, 0.73, 0.735, 0.755, 0.795)
TANK_Y = (-0.25, 0.11)
SE_X, SE_Z = 0.6, 0.75


def tank_at(t):
    t = min(max(t, 0), 1)
    i = max(k for k in range(len(TANK_T) - 1) if TANK_T[k] <= t)
    f = (t - TANK_T[i]) / (TANK_T[i + 1] - TANK_T[i])
    w, top, bot = (a[i] + (a[i + 1] - a[i]) * f for a in (TANK_W, TANK_TOP, TANK_BOT))
    return TANK_Y[0] + (TANK_Y[1] - TANK_Y[0]) * t, w, (top + bot) / 2, (top - bot) / 2


def tank_inside(p, pad=0.0):
    t = (p.y - TANK_Y[0]) / (TANK_Y[1] - TANK_Y[0])
    if not 0 <= t <= 1:
        return False
    _, w, zc, h = tank_at(t)
    return (abs(p.x) / (w + pad)) ** (2 / SE_X) + (abs(p.z - zc) / (h + pad)) ** (2 / SE_Z) < 1


def sgnpow(v, e):
    return math.copysign(abs(v) ** e, v)


# ---------------------------------------------------------------- parts
def tank(P):
    rings, cents = [], []
    for k in range(13):
        y, w, zc, h = tank_at(k / 12)
        c = V((0, y, zc))
        rings.append([P.v(c + V((w * sgnpow(math.cos(a), SE_X), 0, h * sgnpow(math.sin(a), SE_Z))))
                      for a in (2 * math.pi * j / 16 + math.pi / 16 for j in range(16))])
        cents.append(c)
    loft(P, rings, cents, CHROME, caps=(True, True), hull=True, paint=ch)
    for sx in (1, -1):  # ribbed rubber knee pads
        y, w, zc, h = tank_at(0.47)
        c = V((sx * (w + 0.006), y, zc - 0.012))
        box(P, c - Y * 0.085, c + Y * 0.085, 0.011, 0.048, DARK, hull=True, k=5,
            paint=lambda t, n: (DARK_SH, 0) if abs(n.x) > 0.7 and int(t * 5) % 2 else None)
    cap = V((0, TANK_Y[0] + 0.13, 0.93))
    tube(P, [cap, cap + Z * 0.025], 0.032, CHROME, n=8, caps=(False, True), paint=ch)  # filler cap


def engine(P):
    c = V((0, -0.02, 0.27))
    tube(P, [c - X * 0.10, c + X * 0.10], 0.11, ALU, n=12, caps=(True, True), hull=True, ry=0.17)  # crankcase
    tube(P, [c + X * 0.10, c + X * 0.128], 0.092, CHROME, n=16, caps=(False, True), hull=True, ry=0.142,
         paint=ch)  # big polished outer cover (left)
    for k in range(6):  # cover screws, inked
        a = 2 * math.pi * k / 6 + 0.2
        p = c + V((0.13, math.cos(a) * 0.12, math.sin(a) * 0.075))
        box(P, p - X * 0.004, p + X * 0.004, 0.008, 0.008, INK)
    tube(P, [c - X * 0.10, c - X * 0.118], 0.07, ALU, n=12, caps=(False, True), ry=0.09)  # right cover
    box(P, V((0, 0.14, 0.20)), V((0, 0.14, 0.40)), 0.095, 0.075, ALU, hull=True)  # gearbox
    # air-cooled cylinder: dark core + 5 fat fins, head, rocker box
    top = CYL_BASE + CYL_DIR * 0.25
    box(P, CYL_BASE, top, 0.055, 0.055, ALU_SH, hull=True)
    for k in range(5):
        p = CYL_BASE + CYL_DIR * (0.03 + 0.045 * k)
        box(P, p - CYL_DIR * 0.009, p + CYL_DIR * 0.009, 0.098, 0.088, ALU,
            paint=lambda t, n: (ALU_HI, 0) if n.dot(CYL_DIR) > 0.7 else None)
    box(P, top - CYL_DIR * 0.01, top + CYL_DIR * 0.05, 0.09, 0.08, ALU, hull=True,
        paint=lambda t, n: (ALU_HI, 0) if n.dot(CYL_DIR) > 0.7 else None)
    box(P, top + CYL_DIR * 0.05, top + CYL_DIR * 0.085, 0.06, 0.05, CHROME, paint=ch)  # rocker cover
    carb = CYL_BASE + CYL_DIR * 0.12 + V((0, 0.10, 0))
    tube(P, [carb - Y * 0.03, carb + Y * 0.07], 0.03, ALU, n=8, caps=(False, True))
    # exhaust: front port, sweep down the left side, long chrome silencer
    p0 = CYL_BASE + CYL_DIR * 0.16 + V((0.03, -0.08, 0))
    pts = bezier(p0, p0 + V((0.05, -0.12, -0.05)), V((0.16, -0.25, 0.12)), V((0.165, 0.05, 0.20)), 9)
    pts += line(pts[-1], V((0.165, 0.42, 0.24)), 3)[1:]
    tube(P, pts, 0.026, CHROME, n=8, paint=ch)
    sil = [V((0.17, 0.40, 0.24)), V((0.17, 0.62, 0.275)), V((0.17, 0.86, 0.31))]
    tube(P, sil, 0.048, CHROME, n=10, caps=(True, True), hull=True, paint=ch)
    tube(P, [sil[-1], sil[-1] + V((0, 0.035, 0.005))], 0.03, CHROME, n=8, caps=(False, True), paint=ch)


def frame():
    P = Part("Moto_Frame", FRAME_PIVOT, 0.013)
    tube(P, line(ax(0.50), ax(0.73)), 0.036, DARK, caps=(True, True), hull=True)  # head tube
    tube(P, line(ax(0.69), V((0, 0.10, 0.74)), 3), 0.024, DARK)  # backbone under the tank
    tube(P, line(ax(0.54), V((0, -0.33, 0.28)), 3), 0.027, DARK)  # down tube
    tube(P, line(V((0, 0.21, 0.40)), V((0, 0.10, 0.75)), 3), 0.025, DARK)  # seat tube
    for sx in (1, -1):
        s = X * sx
        cradle = [V((0, -0.33, 0.28)) + s * 0.03, V((0, -0.29, 0.15)) + s * 0.07, V((0, 0.16, 0.14)) + s * 0.07,
                  V((0, 0.21, 0.30)) + s * 0.07, V((0, 0.21, 0.40)) + s * 0.02]
        tube(P, cradle, 0.02, DARK, n=6)
        rail = [V((0, 0.06, 0.73)) + s * 0.03, V((0, 0.30, 0.70)) + s * 0.10, V((0, 0.86, 0.67)) + s * 0.09]
        tube(P, rail, 0.018, DARK, n=6, caps=(False, True))
        tube(P, [V((0, 0.21, 0.40)) + s * 0.03, V((0, 0.60, 0.69)) + s * 0.10], 0.016, DARK, n=6)  # seat stay
        tube(P, line(SWING + s * 0.105, REAR + s * 0.105, 2), 0.022, DARK, caps=(False, True))  # swingarm
        lo, hi = REAR + V((sx * 0.125, -0.05, 0.035)), V((sx * 0.125, 0.62, 0.69))
        d = (hi - lo).normalized()
        tube(P, line(lo, lo + d * 0.13), 0.013, ALU)  # damper rod
        tube(P, line(lo + d * 0.24, hi), 0.03, ALU, caps=(True, True))  # top shroud
        for k in range(5):  # spring coils as fat rings
            q = lo + d * (0.03 + 0.042 * k)
            tube(P, [q - d * 0.011, q + d * 0.011], 0.028, DARK, n=8, caps=(True, True))
        for e in (lo, hi):
            cyl_x(P, e, -0.02, 0.02, 0.022, ALU, n=6)  # eyes
        tube(P, [V((sx * 0.07, 0.10, 0.28)), V((sx * 0.21, 0.11, 0.28))], 0.02, DARK, n=6, caps=(False, True))  # pegs
    cyl_x(P, SWING, -0.12, 0.12, 0.025, DARK, n=8)
    cyl_x(P, REAR, -0.13, 0.13, 0.014, ALU, n=6)  # rear axle
    tank(P)
    engine(P)
    box(P, V((0, 0.13, 0.54)), V((0, 0.40, 0.54)), 0.125, 0.12, BLUE, hull=True)  # blue tool box / side panel
    for sx in (1, -1):  # chrome badge on each side
        cyl_x(P, V((0, 0.265, 0.55)), sx * 0.125, sx * 0.133, 0.042, CHROME, n=10)
    # dual seat with white piping on the top edges
    rows = ((0.05, 0.09, 0.765, 0.70), (0.12, 0.125, 0.795, 0.69), (0.30, 0.135, 0.80, 0.69),
            (0.46, 0.135, 0.815, 0.685), (0.60, 0.125, 0.815, 0.68), (0.66, 0.10, 0.80, 0.69))
    rings, cents = [], []
    for y, w, top, bot in rows:
        k = 0.014  # piping chamfer
        rings.append([P.v(V((x, y, z))) for x, z in ((-w, bot + 0.01), (-w, top - k), (-w + k, top), (w - k, top),
                                                      (w, top - k), (w, bot + 0.01), (w - 0.02, bot), (-w + 0.02, bot))])
        cents.append(V((0, y, (top + bot) / 2)))
    loft(P, rings, cents, DARK, caps=(True, True), hull=True,
         paint=lambda t, n: (PIPING, 0) if abs(n.x) > 0.6 and n.z > 0.25 else None)  # n = centre->face, not normal
    # deep chrome rear mudguard, plate holder
    fender(P, REAR, math.radians(168), math.radians(-35), 12, 0.40, 0.088)
    for sx in (1, -1):
        tube(P, [REAR + rho(math.radians(10)) * 0.405 + X * sx * 0.08, V((sx * 0.09, 0.84, 0.67))], 0.011, DARK, n=6)
    a = math.radians(-14)
    pc = REAR + rho(a) * 0.445
    tau = V((0, -math.sin(a), math.cos(a)))
    box(P, pc - tau * 0.06, pc + tau * 0.06, 0.09, 0.008, DARK)  # number plate
    box(P, REAR + rho(a) * 0.40, pc, 0.025, 0.006, DARK)  # plate bracket
    t = REAR + rho(math.radians(4)) * 0.44
    tube(P, [t - Y * 0.03, t], 0.04, DARK, n=10, caps=(True, False))  # tail lamp body
    # chain on the right, round gearbox sprocket and rear sprocket
    circles = ((V((0, 0.12, 0.30)), 0.05), (REAR, 0.10))
    pts = [(c.y + r * math.cos(q), c.z + r * math.sin(q)) for c, r in circles for q in (2 * math.pi * k / 16 for k in range(16))]
    tube(P, [V((-0.10, y, z)) for y, z in cb.hull2d(pts)], 0.005 * SQ2, DARK_SH, n=4, closed=True, ry=0.008 * SQ2)
    box(P, V((-0.112, 0.16, 0.38)), V((-0.112, 0.66, 0.46)), 0.008, 0.03, DARK)  # chain guard
    return P


def fender(P, hub, a0, a1, seg, R, hw):
    sk = -0.055  # deep valance: side skirts drop past the tyre's shoulder
    prof = [(sk, -hw), (0, -hw), (0.016, -0.62 * hw), (0.021, 0), (0.016, 0.62 * hw), (0, hw), (sk, hw),
            (sk, hw - 0.006), (0.0, hw - 0.006), (0.010, 0), (0.0, -hw + 0.006), (sk, -hw + 0.006)]
    rings, cents = [], []
    for k in range(seg + 1):
        d = rho(a0 + (a1 - a0) * k / seg)
        rings.append([P.v(hub + d * (R + dr) + X * x) for dr, x in prof])
        cents.append(hub + d * (R + 0.01))
    loft(P, rings, cents, CHROME, caps=(True, True), hull=True, paint=ch)


def steering():
    P = Part("Moto_Steering", ax(0.61), 0.009)
    for z in (0.53, 0.71):  # yokes
        box(P, ax(z) - X * (LEG + 0.03), ax(z) + X * (LEG + 0.03), 0.022, 0.03, DARK, hull=True)
    for sx in (1, -1):
        leg = X * sx * LEG
        tube(P, line(ax(0.38) + leg, ax(0.73) + leg), 0.034, DARK, caps=(True, True), hull=True)  # shrouds
        tube(P, line(ax(-0.03) + leg, ax(0.40) + leg, 2), 0.026, ALU, caps=(True, False), hull=True,
             paint=lambda t, n: (ALU_HI, 0) if n.dot(V((0.5, -0.86, 0))) > 0.8 else None)  # sliders
        # mudguard stays (hex, no outline)
        for a in (115,):
            tube(P, [FRONT + rho(math.radians(a)) * 0.40 + X * sx * 0.07, ax(0.06) + leg * 0.92], 0.009, ALU_HI, n=6)
    cyl_x(P, FRONT, -LEG - 0.02, LEG + 0.02, 0.016, ALU, n=6)  # axle
    fender(P, FRONT, math.radians(40), math.radians(205), 13, 0.40, 0.074)
    # headlamp nacelle: dark shell, chrome rim (glass is Moto_Light_Head)
    rings, cents = [], []
    for dy, r in ((-0.055, 0.105), (0.0, 0.104), (0.05, 0.088), (0.085, 0.05)):  # round bucket
        c = LAMP + Y * dy
        rings.append([P.v(q) for q in ring_y(c, r, 16)])
        cents.append(c)
    loft(P, rings, cents, DARK, caps=(False, True), hull=True)
    rim = ring_y(LAMP - Y * 0.062, 0.098, 16)
    tube(P, rim, 0.016, CHROME, n=6, closed=True, paint=ch)
    box(P, LAMP + Y * 0.04 - X * 0.09, LAMP + Y * 0.04 + X * 0.09, 0.03, 0.025, DARK)  # lamp ears to shrouds
    speedo = LAMP + V((0, 0.09, 0.115))
    tube(P, [speedo - Z * 0.02, speedo + Z * 0.03], 0.04, CHROME, n=10, caps=(False, True), paint=ch)
    # bent touring bar, grips, levers, mirror on the left
    c = ax(0.735) + Z * 0.03
    tube(P, [c - Z * 0.03, c], 0.022, DARK, n=6)
    for sx in (1, -1):
        s = X * sx
        bar = bezier(c, c + s * 0.15, c + s * 0.24 + V((0, 0.05, 0.03)), c + s * 0.31 + V((0, 0.14, 0.03)), 5)
        tube(P, bar, 0.0175, CHROME, n=8, paint=ch)
        g0 = bar[-1]
        tube(P, line(g0 - s * 0.01, g0 + s * 0.11 + V((0, 0.03, 0))), 0.025, DARK, caps=(True, True))
        cyl_x(P, g0 - s * 0.03, -0.015, 0.015, 0.022, ALU, n=6)  # lever clamp
        box(P, g0 - s * 0.03 + V((0, -0.02, 0)), g0 + s * 0.09 + V((0, -0.05, -0.01)), 0.006, 0.012, ALU)
    m0 = c + X * 0.20 + V((0, 0.04, 0.03))
    m1 = m0 + V((0.05, 0.03, 0.16))
    tube(P, [m0, m1], 0.009, CHROME, n=6, paint=ch)  # mirror stalk
    tube(P, [m1 + Y * 0.012, m1 - Y * 0.012], 0.055, DARK, n=10, caps=(True, True),
         paint=lambda t, n: (CHROME, 9) if n.y > 0.7 else None)  # mirror head, glass toward the rider
    return P


def wheel(name, hub, rear):
    P = Part(name, hub, 0.013)
    seg = 24  # a ring vertex at the bottom, so the flat tread face sits on Z = 0
    ring = [hub + rho(2 * math.pi * k / seg) * R_MAJ for k in range(seg)]
    tube(P, ring, TW, DARK, n=8, closed=True, hull=True, ry=TH,
         paint=lambda t, n: (DARK_SH, 0) if round(t * seg - 0.5) % 2 and n.dot(rho(2 * math.pi * t)) > 0.8 else None)
    annulus(P, hub, 0.235, 0.262, -0.036, 0.036, CHROME, seg=20, paint=ch)  # chrome rim
    cyl_x(P, hub, -0.055, 0.055, 0.088, ALU, n=12)  # big alloy brake drum
    for sx in (1, -1):
        annulus(P, hub, 0.03, 0.07, sx * 0.055, sx * 0.06, ALU_HI, seg=12)
    for k in range(12):  # 12 fat stylised spokes
        d = rho(2 * math.pi * k / 12)
        sx = 0.045 if k % 2 else -0.045
        tube(P, [hub + d * 0.07 + X * sx, hub + d * 0.24], 0.0075, ALU_HI, n=4)
    if rear:  # sprocket on the right
        annulus(P, hub, 0.06, 0.10, -0.098, -0.092, DARK_SH, seg=12)
    return P


def stand():
    P = Part("Moto_Stand", STAND_PIVOT, 0)
    rot = Matrix.Rotation(STAND_FOLD, 3, "X")  # built deployed, then folded up under the frame
    pv = STAND_PIVOT
    tube(P, [pv - X * 0.10, pv + X * 0.10], 0.014, DARK, n=6, caps=(True, True))
    for sx in (1, -1):
        tube(P, [pv + X * sx * 0.09, pv + X * sx * 0.10 - Z * STAND_LEN], 0.013, DARK, n=6)
        box(P, pv + V((sx * 0.07, 0, -STAND_LEN)), pv + V((sx * 0.13, 0, -STAND_LEN)), 0.025, 0.006, DARK)
    for v in P.bm.verts:
        v.co = pv + rot @ (v.co - pv)
    return P


def lights():
    head = Part("Moto_Light_Head", ax(0.61), 0)  # same pivot as Moto_Steering: weld it there
    g = LAMP - Y * 0.058
    tube(head, [g, g - Y * 0.018], 0.088, GLASS, n=16, caps=(False, True))
    tail = Part("Moto_Light_Tail", FRAME_PIVOT, 0)
    t = REAR + rho(math.radians(4)) * 0.44
    tube(tail, [t, t + Y * 0.02], 0.034, RED, n=10, caps=(False, True))
    return [head, tail]


# ---------------------------------------------------------------- bake: comic chrome + cel shading
def bake_material(_decal, target):
    """Col (alpha 0 = chrome) -> chrome faces get sky / dark horizon / ground bands from the world normal plus white
    diagonal glints; then AO through a hard step (two-tone shadow), ink hatching in creases, a lighter cel band on
    painted parts and a white stroke toward the key light. Emission only."""
    mat = bpy.data.materials.new("MotoBake")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "Col"
    is_chrome = math_node(nt, "LESS_THAN", attr.outputs["Alpha"], 0.5)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Normal"], sep.inputs[0])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wob = nt.nodes.new("ShaderNodeTexWave")  # a slow wobble so the horizon is not a ruler line
    wob.wave_type, wob.bands_direction = "BANDS", "X"
    wob.inputs["Scale"].default_value = 1.3
    nt.links.new(tc.outputs["Object"], wob.inputs["Vector"])
    psep = nt.nodes.new("ShaderNodeSeparateXYZ")  # world height: vertical chrome gets sky above, ground below
    nt.links.new(geo.outputs["Position"], psep.inputs[0])
    h = math_node(nt, "ADD", sep.outputs["Z"], math_node(nt, "MULTIPLY", sep.outputs["Y"], -0.12))
    h = math_node(nt, "ADD", h, math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", psep.outputs["Z"], 0.6), 0.8))
    h = math_node(nt, "ADD", h, math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", wob.outputs["Fac"], 0.5), 0.12))
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, lin(hexc("#5E6A77"))
    els[1].position, els[1].color = 0.25, lin(GROUND)
    for pos, col in ((0.47, HORIZON), (0.56, SKY), (0.93, WHITE)):
        e = els.new(pos)
        e.color = lin(col)
    nt.links.new(math_node(nt, "ADD", math_node(nt, "MULTIPLY", h, 0.5), 0.5), ramp.inputs["Fac"])
    glint = nt.nodes.new("ShaderNodeTexWave")
    glint.wave_type, glint.bands_direction = "BANDS", "DIAGONAL"
    glint.inputs["Scale"].default_value = 0.35
    nt.links.new(tc.outputs["Object"], glint.inputs["Vector"])
    gl = math_node(nt, "MULTIPLY", math_node(nt, "GREATER_THAN", glint.outputs["Fac"], 0.9),
                   math_node(nt, "GREATER_THAN", h, 0.15))
    chrome = mix(nt, gl, ramp.outputs["Color"], lin(WHITE))
    base = mix(nt, is_chrome, attr.outputs["Color"], chrome)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local = 16, False
    ao.inputs["Distance"].default_value = 0.06
    lit = math_node(nt, "GREATER_THAN", ao.outputs["AO"], 0.55)
    crease = math_node(nt, "LESS_THAN", ao.outputs["AO"], 0.22)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type, wave.bands_direction = "BANDS", "DIAGONAL"
    wave.inputs["Scale"].default_value = 7.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    hatch = math_node(nt, "MULTIPLY", crease, math_node(nt, "GREATER_THAN", wave.outputs["Fac"], 0.8))
    hatch = math_node(nt, "MULTIPLY", hatch, math_node(nt, "LESS_THAN", is_chrome, 0.5))  # no hatching on chrome
    shade = mix(nt, lit, mix(nt, 1.0, base, (0.55, 0.55, 0.62, 1), "MULTIPLY"), base)
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Normal"], dot.inputs[0])
    dot.inputs[1].default_value = V((0.25, -0.35, 0.9)).normalized()
    facing = dot.outputs["Value"]
    painted = math_node(nt, "SUBTRACT", 1.0, is_chrome)
    band = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", lit, painted), math_node(nt, "GREATER_THAN", facing, 0.8))
    stroke = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", lit, painted), math_node(nt, "GREATER_THAN", facing, 0.95))
    c = mix(nt, band, shade, mix(nt, 1.0, base, (1.6, 1.6, 1.6, 1), "MULTIPLY"))
    c = mix(nt, math_node(nt, "MULTIPLY", stroke, 0.7), c, lin(WHITE))
    c = mix(nt, hatch, c, lin(INK))
    em = nt.nodes.new("ShaderNodeEmission")
    feed(nt, em.inputs["Color"], c)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    tgt = nt.nodes.new("ShaderNodeTexImage")
    tgt.image = target
    nt.nodes.active = tgt
    return mat


def boost(me):
    """Chrome islands get 1.4x texel density so the band edges stay crisp."""
    bm = bmesh.new()
    bm.from_mesh(me)
    uv, dec = bm.loops.layers.uv["UVMap"], bm.faces.layers.int["Dec"]
    for isl in cb.uv_islands(bm, uv):
        if any(f[dec] == 9 for f in isl):
            loops = [lp for f in isl for lp in f.loops]
            c = sum((lp[uv].uv for lp in loops), V((0, 0))) / len(loops)
            for lp in loops:
                lp[uv].uv = c + (lp[uv].uv - c) * 1.4
    bm.to_mesh(me)
    bm.free()


cb.boost, cb.bake_material = boost, bake_material


# ---------------------------------------------------------------- checks, preview, export
def check(objs):
    lo, hi = V((9, 9, 9)), V((-9, -9, -9))
    body_total = hull_total = 0
    for o in objs:
        me = o.data
        hl = me.attributes["Hull"].data
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        hull = sum(1 for tri in me.loop_triangles if hl[tri.polygon_index].value == 2)
        body_total, hull_total = body_total + n - hull, hull_total + hull
        assert n < 10000, f"{o.name} has {n} tris"
        if "Wheel" in o.name:
            assert n - hull < 1000, f"{o.name} body {n - hull} tris"
        assert o.scale == V((1, 1, 1)) and tuple(o.rotation_euler) == (0, 0, 0), o.name
        body = {i for p in me.polygons if hl[p.index].value != 2 for i in p.vertices}
        for i in body:
            co = o.matrix_world @ me.vertices[i].co
            lo, hi = V(map(min, lo, co)), V(map(max, hi, co))
        if "Wheel" in o.name:
            assert abs(min((o.matrix_world @ me.vertices[i].co).z for i in body)) < 1e-4, o.name
    dims = hi - lo
    print(f"body tris {body_total}, outline tris {hull_total}")
    print(f"size  length {dims.y:.3f}  height {dims.z:.3f}  width {dims.x:.3f}  (studs {dims.y / 0.28:.2f} x {dims.z / 0.28:.2f})")
    assert 2.05 < dims.y < 2.25 and abs(lo.z) < 0.002, dims
    # steering sweeps +-35 deg round its axis without touching the tank
    st = next(o for o in objs if o.name == "Moto_Steering")
    hl = st.data.attributes["Hull"].data
    pts = [st.matrix_world @ st.data.vertices[i].co for p in st.data.polygons if hl[p.index].value != 2 for i in p.vertices]
    for deg in (-35, -20, 20, 35):
        R = Matrix.Rotation(math.radians(deg), 3, AXIS)
        hits = [q for q in (st.location + R @ (p - st.location) for p in pts) if tank_inside(q, 0.01)]
        assert not hits, f"steering {deg} deg puts {len(hits)} verts in the tank, e.g. {hits[0]}"
    # wheels spin clear of the mudguards: fender inner radius vs tyre outer radius
    assert 0.40 - R_OUT > 0.05
    print("checks OK: steering sweep +-35 deg clear of the tank")


def preview():
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_backface_culling, sh.show_object_outline = "FLAT", "TEXTURE", True, False
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = 1500, 1000
    sc.render.film_transparent = False
    sc.world = sc.world or bpy.data.worlds.new("W")
    sc.world.color = (0.55, 0.62, 0.55)
    cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    target = V((0, 0.02, 0.55))
    for name, pos, ortho in (("side", V((5, 0.02, 0.55)), 2.4), ("34", V((2.6, -3.2, 1.3)), 0),
                             ("back", V((-2.4, 3.0, 1.6)), 0)):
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
    coll = bpy.data.collections.new("ClassicMoto")
    bpy.context.scene.collection.children.link(coll)
    parts = [frame(), steering(), wheel("Moto_Wheel_Front", FRONT, False), wheel("Moto_Wheel_Rear", REAR, True),
             stand(), *lights()]
    for P in parts:
        bmesh.ops.triangulate(P.bm, faces=[f for f in P.bm.faces if len(f.verts) > 4], ngon_method="BEAUTY")
        for f in P.bm.faces:  # chrome flag rides in Col alpha for the bake
            if f[P.dec] == 9:
                for lp in f.loops:
                    lp[P.col] = (*lp[P.col][:3], 0.0)
        P.bm.loops.layers.uv.new("UVMap")
    objs = [cb.to_object(P, coll) for P in parts]
    cb.unwrap(objs)
    img = cb.bake(objs, None)
    img.name = "ClassicMoto_Albedo"
    mat = cb.final_material(img)
    mat.name = "ClassicMoto_Toon"
    for o in objs:
        cb.add_hull(o)
        me = o.data
        me.color_attributes.remove(me.color_attributes["Col"])
        me.materials.clear()
        me.materials.append(mat)
    objs[1]["steer_axis"] = tuple(AXIS)  # HingeConstraint axis for steering (Blender axes)
    objs[4]["deploy_deg"] = -math.degrees(STAND_FOLD)  # rotate about +X round the pivot to put the stand down
    cb.report(objs)
    check(objs)
    preview()
    cb.select(objs)
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(HERE, "ClassicMoto.fbx"), use_selection=True, object_types={"MESH"},
        use_mesh_modifiers=True, mesh_smooth_type="OFF", use_triangles=True, path_mode="COPY",
        embed_textures=True, add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y",
        global_scale=1 / 28)  # Roblox reads this FBX as cm (1 m = 100 studs); 1/28 gives 1 stud = 0.28 m
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "classic_moto.blend"))


main()
