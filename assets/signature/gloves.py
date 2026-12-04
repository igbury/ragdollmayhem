"""SIGNATURE move of the boxing gloves: Blender preview, stage 1 = motion and camera only (no effects).

Run inside the open Blender through MCP:  exec(compile(open(P).read(), P, "exec"), {"__name__": "__main__", "__file__": P})

Everything is baked from functions of the film frame (30 fps), in Roblox studs and axes ("story" space: a character faces -Z,
+X is its right, +Y is up), then written to Blender as keys on one object per R15 part. The player faces -Z and works on the
dummy, which stands at the origin facing +Z. The player is a colour-coded mannequin with labelled parts: right side warm, left
side cool, front faces light, back faces dark. The dummy is grey.

Timing follows the reference study in the vault (Finishery/Mini finisher - rekawice bokserskie - analiza referencji.md); the
order of the body (hips, then chest, then fist; legs push before an uppercut lands) follows the CMU boxers in mocap/.
"""
import math
import random

import bpy
from mathutils import Matrix, Quaternion, Vector

FPS = 30
END = 246
CUTS = [53, 83, 128, 176, 185]           # first frame of every shot that starts with a cut
SHOTS = [(1, "A otwarcie"), (11, "B odjazd zza manekina"), (53, "C znad ramienia"), (83, "D zamach"), (115, "E doskok"),
         (128, "F sierpy"), (176, "G zejscie w dol"), (185, "H podbrodkowy")]
CONTACTS = [(4, 1), (132, -1), (141, 1), (150, -1), (159, 1), (168, -1)]  # (frame, hand: +1 right, -1 left)
UPPER, LAUNCH, LANDING = 190, 195, 231
C = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))


def V(*a):
    return Vector(a)


def to_b(p):
    return C @ Vector(p)


# R15 rig, measured in Studio (the same numbers as assets/finisher/sword_rain.py) ----------------------------------------
ATT = {
    "HumanoidRootPart": {"Root": (0, -1, 0)},
    "LowerTorso": {"Root": (0, -0.328, -0.02), "Waist": (0, 0.072, -0.02), "LeftHip": (-0.5, -0.328, -0.02), "RightHip": (0.5, -0.328, -0.02)},
    "UpperTorso": {"Waist": (0, -0.65, 0.019), "Neck": (0, 0.95, 0.019), "LeftShoulder": (-0.916, 0.603, 0.019), "RightShoulder": (0.916, 0.603, 0.019)},
    "Head": {"Neck": (0, -0.586, 0.001)},
    "LeftUpperArm": {"LeftShoulder": (0.232, 0.339, -0.075), "LeftElbow": (-0.107, -0.239, -0.075)},
    "LeftLowerArm": {"LeftElbow": (0.139, 0.295, 0.001), "LeftWrist": (-0.069, -0.45, -0.204)},
    "LeftHand": {"LeftWrist": (0.044, 0.234, 0.124)},
    "RightUpperArm": {"RightShoulder": (-0.232, 0.339, -0.075), "RightElbow": (0.106, -0.239, -0.075)},
    "RightLowerArm": {"RightElbow": (-0.14, 0.295, 0.001), "RightWrist": (0.068, -0.451, -0.204)},
    "RightHand": {"RightWrist": (-0.044, 0.233, 0.124)},
    "LeftUpperLeg": {"LeftHip": (-0.11, 0.436, -0.01), "LeftKnee": (-0.11, -0.523, -0.01)},
    "LeftLowerLeg": {"LeftKnee": (-0.08, 0.283, -0.01), "LeftAnkle": (-0.08, -0.285, -0.01)},
    "LeftFoot": {"LeftAnkle": (-0.08, 0.061, 0.184)},
    "RightUpperLeg": {"RightHip": (0.11, 0.436, -0.01), "RightKnee": (0.11, -0.523, -0.01)},
    "RightLowerLeg": {"RightKnee": (0.08, 0.284, -0.01), "RightAnkle": (0.08, -0.285, -0.01)},
    "RightFoot": {"RightAnkle": (0.08, 0.061, 0.185)},
}
SIZE = {
    "LowerTorso": (1.672, 0.632, 1.037), "UpperTorso": (1.839, 1.901, 1.073), "Head": (1.198, 1.202, 1.199),
    "UpperArm": (0.70, 1.0, 0.70), "LowerArm": (0.66, 0.95, 0.66), "Hand": (0.98, 1.02, 1.05),  # the hand wears a glove
    "UpperLeg": (0.78, 1.35, 0.80), "LowerLeg": (0.72, 0.95, 0.78), "Foot": (0.72, 0.62, 1.243),
}
JOINTS = [
    ("UpperTorso", "LowerTorso", "Waist"), ("Head", "UpperTorso", "Neck"),
    ("LeftUpperArm", "UpperTorso", "LeftShoulder"), ("LeftLowerArm", "LeftUpperArm", "LeftElbow"), ("LeftHand", "LeftLowerArm", "LeftWrist"),
    ("RightUpperArm", "UpperTorso", "RightShoulder"), ("RightLowerArm", "RightUpperArm", "RightElbow"), ("RightHand", "RightLowerArm", "RightWrist"),
    ("LeftUpperLeg", "LowerTorso", "LeftHip"), ("LeftLowerLeg", "LeftUpperLeg", "LeftKnee"), ("LeftFoot", "LeftLowerLeg", "LeftAnkle"),
    ("RightUpperLeg", "LowerTorso", "RightHip"), ("RightLowerLeg", "RightUpperLeg", "RightKnee"), ("RightFoot", "RightLowerLeg", "RightAnkle"),
]
PARTS = ["LowerTorso"] + [j[0] for j in JOINTS]
PIVOT = {"LowerTorso": V(0, 2, 0)}
CENTRE = {"LowerTorso": V(0, 2, 0) - Vector(ATT["LowerTorso"]["Root"])}
for _p, _par, _a in JOINTS:
    PIVOT[_p] = CENTRE[_par] + Vector(ATT[_par][_a])
    CENTRE[_p] = PIVOT[_p] - Vector(ATT[_p][_a])
SIDE = {1: "Right", -1: "Left"}
# The point of the hand that has to land: the middle of the mannequin's hand box, or (GLOVE set by gloves_fx.py) the middle of the
# game's glove, which sits in line with the forearm and, for the film, 0.35 studs further up the arm than in the game
GLOVE = globals().get("GLOVE", False)
FIST_REST = {s: CENTRE[SIDE[s] + "Hand"] + (V(-0.09 * s, -0.20, 0.42) if GLOVE else V(0, 0, 0)) for s in (1, -1)}


# Small maths ------------------------------------------------------------------------------------------------------------
def rx(d):
    return Matrix.Rotation(math.radians(d), 3, "X")


def ry(d):
    return Matrix.Rotation(math.radians(d), 3, "Y")


def rz(d):
    return Matrix.Rotation(math.radians(d), 3, "Z")


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def pchip(keys, f):
    """Monotone cubic through (frame, number or Vector) keys: no overshoot, so a hold stays a hold."""
    if f <= keys[0][0]:
        return keys[0][1]
    if f >= keys[-1][0]:
        return keys[-1][1]
    i = next(k for k in range(len(keys) - 1) if keys[k][0] <= f < keys[k + 1][0])
    vec = isinstance(keys[0][1], Vector)

    def one(get):
        def d(j):
            return (get(j + 1) - get(j)) / (keys[j + 1][0] - keys[j][0])

        def m(j):
            if j == 0 or j == len(keys) - 1:
                return 0.0
            a, b = d(j - 1), d(j)
            if a * b <= 0:
                return 0.0
            h0, h1 = keys[j][0] - keys[j - 1][0], keys[j + 1][0] - keys[j][0]
            w1, w2 = 2 * h1 + h0, h1 + 2 * h0
            return (w1 + w2) / (w1 / a + w2 / b)
        h = keys[i + 1][0] - keys[i][0]
        t = (f - keys[i][0]) / h
        return ((2 * t ** 3 - 3 * t * t + 1) * get(i) + (t ** 3 - 2 * t * t + t) * h * m(i)
                + (-2 * t ** 3 + 3 * t * t) * get(i + 1) + (t ** 3 - t * t) * h * m(i + 1))
    if vec:
        return Vector([one(lambda j, c=c: keys[j][1][c]) for c in range(len(keys[0][1]))])
    return one(lambda j: keys[j][1])


def cut_track(f, *segments):
    """Tracks that jump at a cut: the last segment that has started by frame f."""
    seg = segments[0]
    for s in segments:
        if f >= s[0][0]:
            seg = s
    return pchip(seg, f)


def basis(primary, secondary):
    a = primary.normalized()
    b = (secondary - a * secondary.dot(a)).normalized()
    c = a.cross(b)
    return Matrix((a, b, c)).transposed()


# Body solver ------------------------------------------------------------------------------------------------------------
KEYS = ("px", "py", "pz", "pyaw", "proll", "ppitch", "cyaw", "croll", "cpitch", "hyaw", "hroll", "hpitch")


def torso(p):
    """Pelvis, chest and head from the twelve numbers of KEYS. Leans are in the character's facing frame, after the yaw."""
    out = {}
    out["LowerTorso"] = (V(p["px"], p["py"], p["pz"]), rz(p["proll"]) @ rx(p["ppitch"]) @ ry(p["pyaw"]))
    out["UpperTorso"] = (at(out, "LowerTorso", PIVOT["UpperTorso"]), rz(p["croll"]) @ rx(p["cpitch"]) @ ry(p["cyaw"]))
    out["Head"] = (at(out, "UpperTorso", PIVOT["Head"]), rz(p["hroll"]) @ rx(p["hpitch"]) @ ry(p["hyaw"]))
    return out


def at(pose, part, rest_point):
    """Where a point given in rest-pose coordinates is now, carried by a part."""
    pos, rot = pose[part]
    return pos + rot @ (Vector(rest_point) - PIVOT[part])


def two_bone(root, target, l1, l2, pole):
    d = target - root
    dist = min(max(d.length, abs(l1 - l2) * 1.05), (l1 + l2) * 0.995)
    axis = d.normalized()
    end = root + axis * dist
    along = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    side = pole - axis * pole.dot(axis)
    if side.length < 1e-4:
        side = V(0, 0, 1) - axis * axis.z
    return root + axis * along + side.normalized() * math.sqrt(max(0.0, l1 * l1 - along * along)), end


def add_arm(pose, s, target, pole, tip=None):
    n = SIDE[s]
    up, low, hand = n + "UpperArm", n + "LowerArm", n + "Hand"
    u0, v0 = PIVOT[low] - PIVOT[up], (tip or CENTRE[hand]) - PIVOT[low]
    sh = at(pose, "UpperTorso", PIVOT[up])
    reach = (u0.length + v0.length) * 0.97
    over = (target - sh).length - reach
    if over > 0:  # the shoulder blade slides a little after a long reach
        sh += (target - sh).normalized() * min(over, 0.28)
    elbow, fist = two_bone(sh, target, u0.length, v0.length, pole)
    u, v = elbow - sh, fist - elbow
    hinge = u.cross(v)
    if hinge.length < 1e-3:
        hinge = pole.cross(u)
    x = V(1, 0, 0)
    pose[up] = (sh, basis(u, hinge) @ basis(u0, x).transposed())
    rot = basis(v, hinge) @ basis(v0, x).transposed()
    pose[low] = (elbow, rot)
    pose[hand] = (at(pose, low, PIVOT[hand]), rot)


def add_leg(pose, s, ankle, pole, foot_rot=None):
    n = SIDE[s]
    up, low, foot = n + "UpperLeg", n + "LowerLeg", n + "Foot"
    u0, v0 = PIVOT[low] - PIVOT[up], PIVOT[foot] - PIVOT[low]
    hip = at(pose, "LowerTorso", PIVOT[up])
    knee, end = two_bone(hip, ankle, u0.length, v0.length, pole)
    u, v = knee - hip, end - knee
    hinge = v.cross(u)
    if hinge.length < 1e-3:
        hinge = u.cross(pole)
    x = V(1, 0, 0)
    pose[up] = (hip, basis(u, hinge) @ basis(u0, x).transposed())
    rot = basis(v, hinge) @ basis(v0, x).transposed()
    pose[low] = (knee, rot)
    pose[foot] = (end, foot_rot if foot_rot is not None else rot)


def planted(pose, s, ball, yaw, heel):
    """A foot on the floor, turning about its toe; the heel rises by itself when the leg cannot reach."""
    ball = ball + V(0, 0, -0.28)
    n = SIDE[s]
    b0 = V(CENTRE[n + "Foot"].x, 0, CENTRE[n + "Foot"].z - 0.60)
    hip = at(pose, "LowerTorso", PIVOT[n + "UpperLeg"])
    leg = (PIVOT[n + "LowerLeg"] - PIVOT[n + "UpperLeg"]).length + (PIVOT[n + "Foot"] - PIVOT[n + "LowerLeg"]).length
    while True:
        rot = ry(yaw) @ rx(-heel)
        ankle = ball + rot @ (PIVOT[n + "Foot"] - b0)
        if (ankle - hip).length < leg * 0.985 or heel > 62:
            break
        heel += 2
    add_leg(pose, s, ankle, ry(yaw) @ V(s * 0.3, 0, -1), rot)


# The dummy ---------------------------------------------------------------------------------------------------------------
def hit_push(f):
    """+1 = pushed towards +X (by a left hook), -1 towards -X; snaps in one frame, holds, then half comes back."""
    keys = [(-5, 0.0)]
    prev = 0.0
    for i, (c, hand) in enumerate(CONTACTS):
        s = -hand
        nxt = CONTACTS[i + 1][0] if i + 1 < len(CONTACTS) else UPPER - 4
        keys += [(c - 0.9, prev), (c, lerp(prev, s, 0.35)), (c + 1.2, s), (c + 3.2, s * 0.93)]
        if nxt - c < 14:
            prev = s * 0.45
            keys.append((c + 7, prev))
        else:
            prev = 0.0
            keys += [(c + 9, s * 0.35), (c + 22, 0.0)]
    keys.append((UPPER - 3, 0.0))
    return pchip(keys, f)


def dummy_torso(f):
    h, c, p = hit_push(f), hit_push(f - 0.8), hit_push(f - 1.6)
    sway = math.sin(f / 30 * 2 * math.pi * 0.45)
    sag = pchip([(1, 0.0), (128, 0.0), (172, 0.16), (188, 0.2), (190, 0.16), (195, 0)], f)
    up = pchip([(UPPER - 0.5, 0.0), (UPPER + 1.2, 0.75), (LAUNCH, 1.0), (LAUNCH + 8, 0.8), (LANDING, 0.45), (LANDING + 4, 0.1)], f)
    lift = pchip([(UPPER, 0.0), (UPPER + 1.2, 0.12), (LAUNCH, 0.42)], f)
    hang = pchip([(169, 0.0), (180, 0.85), (UPPER - 0.6, 1.0), (UPPER + 1.2, 0.0)], f)
    flight = f >= UPPER
    q = dict(px=-p * 0.14 - sway * 0.05, py=1.86 - sag + lift, pz=0.0,
             pyaw=p * 8, proll=p * 5, ppitch=-2 + 10 * up,
             cyaw=c * 24, croll=c * 15 + sway * 3, cpitch=-7 - 22 * hang + 20 * up,
             hyaw=h * 50, hroll=h * 34 + sway * 5, hpitch=-16 - 16 * hang + 10 * abs(h) + 76 * up)
    q["pz"] = 0.22 * hang - 0.15 * up + (0.0 if flight else 0.10 * abs(c))
    return torso(q)


FLIGHT_T, FLIGHT_Y1, APEX = (LANDING - LAUNCH) / FPS, -1.62, 10.5     # pelvis heights from its standing height
FLIGHT_VY = (2 * APEX + math.sqrt(4 * APEX * (APEX - FLIGHT_Y1))) / FLIGHT_T
FLIGHT_G = 2 * (FLIGHT_VY * FLIGHT_T - FLIGHT_Y1) / FLIGHT_T ** 2


def dummy_world(f):
    """Whole-body transform: at the origin facing +Z, then the flight after the uppercut."""
    pivot = V(0, 2, 0)
    if f <= LAUNCH:
        return Matrix.Translation(V(0, 0, 0)) @ ry(180).to_4x4()
    T, t, y0, y1, vy, g = FLIGHT_T, (f - LAUNCH) / FPS, 0.0, FLIGHT_Y1, FLIGHT_VY, FLIGHT_G
    if t <= T:
        y, z = y0 + vy * t - g * t * t / 2, -8.5 * t / T
        spin = -450 * (t / T) ** 0.92
    else:
        u = (f - LANDING)
        y = y1 + 0.55 * max(0.0, 1 - ((u - 3) / 3) ** 2) if u < 6 else y1
        z, spin = -8.5 - 1.6 * (1 - math.exp(-u / 4)), -450
    return Matrix.Translation(pivot + V(0, y, z)) @ rx(spin).to_4x4() @ Matrix.Translation(-pivot) @ ry(180).to_4x4()


def bake_dummy():
    """Torso from the functions above; arms (and legs in the air) are weights on a string, so they dangle and trail."""
    frames, points = {}, {}
    arm_len = ((PIVOT["RightLowerArm"] - PIVOT["RightUpperArm"]).length + (CENTRE["RightHand"] - PIVOT["RightLowerArm"]).length) * 0.985
    leg_len = 1.5

    def anchors(f):
        G, q = dummy_world(f), dummy_torso(f)
        a = {("arm", s): G @ at(q, "UpperTorso", PIVOT[SIDE[s] + "UpperArm"]) for s in (1, -1)}
        a.update({("leg", s): G @ at(q, "LowerTorso", PIVOT[SIDE[s] + "UpperLeg"]) for s in (1, -1)})
        return G, q, a
    G, q, A = anchors(1)
    for k, a in A.items():
        points[k] = [a + V(0, -(arm_len if k[0] == "arm" else leg_len), 0)] * 2
    SUB = 4
    for f in range(1, END + 1):
        if f > 1:
            for n in range(1, SUB + 1):
                G, q, A = anchors(f - 1 + n / SUB)
                airborne = f > UPPER + 1
                for k, a in A.items():
                    L = arm_len if k[0] == "arm" else leg_len
                    if k[0] == "leg" and not airborne:
                        continue
                    pos, old = points[k]
                    new = pos + (pos - old) * 0.965 + V(0, -(FLIGHT_G if LAUNCH < f <= LANDING else 110) / (FPS * SUB) ** 2, 0)
                    if k[0] == "arm" and UPPER <= f <= UPPER + 2:  # flung behind by the jolt, clear of the fist
                        new += V(k[1] * -0.01, 0.0, -0.045)
                    if k[0] == "arm" and not airborne:  # stay beside the body
                        loc = G.inverted() @ new
                        if loc.x * k[1] < 1.12 and loc.y < 4:
                            loc.x = 1.12 * k[1]
                            new = G @ loc
                    new.y = max(new.y, 0.42)
                    d = new - a
                    new = a + d.normalized() * min(max(d.length, L * 0.8), L)
                    points[k] = [new, pos]
        G, q, A = anchors(f)
        Gi = G.inverted()
        for s in (1, -1):
            hand, side = Gi @ points[("arm", s)][0], q["UpperTorso"][1] @ V(1, 0, 0)
            # the elbow bends about the shoulder line whichever way the arm is thrown, so a limp arm never flips over
            add_arm(q, s, hand, (hand - at(q, "UpperTorso", PIVOT[SIDE[s] + "UpperArm"])).cross(side).normalized() + V(s * 0.9, 0, 0))
            if f <= UPPER + 1:
                heel = 0
                planted(q, s, V(s * 0.62, 0, -0.35 + 0.12 * s), -s * 10, heel)
                points[("leg", s)] = [G @ q[SIDE[s] + "Foot"][0]] * 2
            else:
                foot = Gi @ points[("leg", s)][0]
                add_leg(q, s, foot, V(1, 0, 0).cross(foot - at(q, "LowerTorso", PIVOT[SIDE[s] + "UpperLeg"])) + V(s * 0.2, 0, 0))
        R = G.to_3x3()
        frames[f] = {p: (G @ pos, R @ rot) for p, (pos, rot) in q.items()}
    return frames


DUMMY = bake_dummy()


def dummy_head(f, point="CENTRE"):
    f = min(max(f, 1), END)
    a, b = int(math.floor(f)), min(END, int(math.floor(f)) + 1)
    p = CENTRE["Head"] if point == "CENTRE" else PIVOT["Head"]
    return at(DUMMY[a], "Head", p).lerp(at(DUMMY[b], "Head", p), f - a)


def chin(f, off):
    return ("W", dummy_head(f, "neck") + off)


# The player --------------------------------------------------------------------------------------------------------------
PH_FREE = [(1, 0.28), (2, 0.34), (3, 0.42), (4, 0.5), (5, 0.53), (7, 0.58), (10, 0.75), (52, 3.5), (82, 7.25)]
PH_COIL = [(83, 7.98), (87, 8.12), (99, 9.0), (118, 9.02), (121, 9.14), (124, 9.4), (126, 9.52), (127, 9.6)]
def linear(keys, f):
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if f <= b:
            return lerp(x, y, (f - a) / (b - a))
    return keys[-1][1]


def phase(f):
    """Phase of the figure-eight in radians: x = cos, height = -sin(2x). It slows down at the edges, as in the reference."""
    if f >= 83:
        return pchip(PH_COIL, f) * math.pi
    th = (linear(PH_FREE, f) if f > 10 else pchip(PH_FREE, f)) * math.pi
    mod = 0.115 * smooth(8, 14, f) 
    return th + mod * math.sin(4 * th)


HOOK_Z = 2.18


def base_z(f):
    return cut_track(f, [(1, 2.35), (8, 2.35), (16, 4.0), (30, 3.9), (52, 3.5)], [(53, 3.4), (82, 3.0)],
                     [(83, 3.0), (116, 3.05), (119, 2.9), (126, 1.7), (127, 1.6)],
                     [(128, HOOK_Z), (END, HOOK_Z)])


def SIDESTEP(f):
    """In the slow weave the player steps from side to side, so that he shows past both edges of the dummy."""
    return cut_track(f, [(1, 0.0), (7, 0.0), (14, -1.1), (20, -1.1), (28, 1.1), (35, 1.1), (43, -1.1), (52, -1.1)], [(53, -0.75), (82, -0.75)], [(83, 0.0)])


def weave(f):
    ph, w = phase(f), smooth(117, 121, f) if f < 128 else 0.0      # w: 0 = only weaving, 1 = into the lunge
    a = cut_track(f, [(1, 0.8), (10, 0.9), (22, 1.15), (52, 1.15)], [(53, 1.0), (82, 1.0), (118, 0.9)], [(128, 0.85), (END, 0.85)])
    lead_c, lead_p = lerp(0.25, 0.75, w), lerp(0.55, 1.1, w)
    x, low = math.cos(ph), 0.5 + 0.5 * math.sin(2 * ph)
    lowp = 0.5 + 0.5 * math.sin(2 * ph + 0.45)
    return dict(px=SIDESTEP(f) + 0.40 * a * math.cos(ph + 0.35), py=1.84 - 0.66 * a * lowp, pz=base_z(f) + 0.12 * lowp,
                pyaw=-lerp(22, 40, w) * a * math.cos(ph + lead_p), proll=-9 * a * x, ppitch=-5 - 9 * lowp,
                cyaw=-lerp(34, 62, w) * a * math.cos(ph + lead_c), croll=-30 * a * x, cpitch=-13 - 20 * low,
                hyaw=-7 * a * x, hroll=-15 * a * x, hpitch=-9 - 3 * low)


# A hook with the RIGHT hand (the left one is its mirror). In the reference the body is upright only for the blow itself; then it
# folds over the far hip and hangs there for three or four frames, and that fold is at the same time the wind-up of the next hook.
HIT = dict(px=0.0, py=1.92, pz=0.0, pyaw=26, proll=2, ppitch=-3, cyaw=10, croll=3, cpitch=-6, hyaw=0, hroll=2, hpitch=-7)
FOLD = dict(px=-0.50, py=1.12, pz=0.42, pyaw=50, proll=11, ppitch=-16, cyaw=72, croll=36, cpitch=-38, hyaw=10, hroll=24, hpitch=-14)
FLIP = {"px", "pyaw", "proll", "cyaw", "croll", "hyaw", "hroll"}


def swing_keys(k):
    def v(pose, h):
        return pose[k] * (h if k in FLIP else 1)
    keys = [(-1.0, v(FOLD, -1) * 0.8 if k in FLIP else lerp(HIT[k], FOLD[k], 0.6))]
    for c, h in CONTACTS:
        if c == 132:
            keys += [(128.0, v(FOLD, 1)), (129.6, v(FOLD, 1) * 1.02)]
        keys += [(c, v(HIT, h)), (c + 1.3, lerp(v(HIT, h), v(FOLD, h), 0.14)), (c + 4.0, lerp(v(HIT, h), v(FOLD, h), 0.92)), (c + 5.9, v(FOLD, h))]
        if c == 4:
            keys.append((16.0, v(FOLD, h)))
    return keys


SWING = {k: swing_keys(k) for k in KEYS}
LEAD = {"pyaw": 1.7, "px": 1.0, "py": 1.0, "cyaw": 0.8, "proll": 0.8, "hyaw": -0.3, "hroll": -0.3, "hpitch": -0.3}  # hips, then chest, then fist


def swing(f):
    q = {k: pchip(SWING[k], max(f + LEAD.get(k, 0.0), 128.0 if f >= 128 else -1.0)) for k in KEYS}
    q["pz"] += base_z(f)
    return q


COIL = dict(px=-0.34, py=1.10, pz=3.15, pyaw=38, proll=6, ppitch=-14, cyaw=68, croll=14, cpitch=-31, hyaw=6, hroll=5, hpitch=-6)
UP_KEYS = [
    (181.0, dict(px=0.30, py=1.12, pz=2.75, pyaw=-34, proll=-7, ppitch=-14, cyaw=-58, croll=-23, cpitch=-36, hyaw=-6, hroll=-8, hpitch=-4)),
    (184.8, dict(px=0.33, py=0.99, pz=2.85, pyaw=-41, proll=-8, ppitch=-16, cyaw=-67, croll=-25, cpitch=-42, hyaw=-8, hroll=-9, hpitch=0)),
    (187.4, dict(px=0.18, py=1.20, pz=2.70, pyaw=2, proll=-4, ppitch=-10, cyaw=-30, croll=-15, cpitch=-26, hyaw=-4, hroll=-5, hpitch=6)),
    (190.0, dict(px=-0.28, py=1.42, pz=2.70, pyaw=26, proll=-1, ppitch=-6, cyaw=14, croll=-3, cpitch=-16, hyaw=0, hroll=0, hpitch=10)),
    (195.0, dict(px=-0.32, py=1.62, pz=2.42, pyaw=34, proll=2, ppitch=-2, cyaw=28, croll=3, cpitch=-8, hyaw=2, hroll=2, hpitch=20)),
    (198.0, dict(px=-0.22, py=2.18, pz=2.15, pyaw=54, proll=5, ppitch=6, cyaw=70, croll=13, cpitch=11, hyaw=10, hroll=6, hpitch=34)),
    (213.0, dict(px=-0.05, py=2.08, pz=2.05, pyaw=51, proll=4, ppitch=5, cyaw=64, croll=11, cpitch=8, hyaw=8, hroll=5, hpitch=32)),
    (230.0, dict(px=0.0, py=1.84, pz=2.1, pyaw=14, proll=0, ppitch=-2, cyaw=14, croll=0, cpitch=-4, hyaw=2, hroll=0, hpitch=0)),
    (END, dict(px=0.0, py=1.80, pz=2.1, pyaw=12, proll=0, ppitch=-2, cyaw=12, croll=0, cpitch=-6, hyaw=0, hroll=0, hpitch=-4)),
]


def coil(f):
    return pchip([(83, 0), (88, 0.06), (100, 0.90), (113, 1.0), (116.5, 1.09), (119, 0.85), (122, 0.3), (125, 0)], f) if f < 128 else 0.0


def player_params(f):
    p = weave(f)
    w = 1.0 if f >= 128 else 1 - smooth(6, 12, f)
    if w > 0:
        h = swing(f)
        p = {k: lerp(p[k], h[k], w) for k in KEYS}
    c = coil(f)
    p = {k: lerp(p[k], COIL[k] if k != "pz" else base_z(f) + 0.15, c) for k in KEYS}
    u = smooth(172, 180.5, f)
    if u > 0:
        up = {k: pchip([(a, d[k]) for a, d in UP_KEYS], f) for k in KEYS}
        p = {k: lerp(p[k], up[k], u) for k in KEYS}
    return p


def GUARD(s):
    return ("C", V(s * 0.56, 4.02, -0.98))


def TUCK(s):
    return ("C", V(s * 1.12, 3.95, -0.66))


def hook_keys(c, s):
    """One hook, in frames from its contact: lifted out beside the shoulder, carried round level by the chest, on the jaw, through."""
    def stuck(d, off):
        return ("W", dummy_head(c + d) + off)
    return [(c - 8.6, TUCK(s)), (c - 5.0, ("C", V(s * 1.42, 3.55, -0.92))), (c - 1.8, ("C", V(s * 1.88, 3.68, -0.92))),
            (c, stuck(0, V(s * 1.02, -0.20, 0.30))), (c + 1.3, stuck(1.3, V(s * 0.98, -0.20, 0.36))),
            (c + 2.8, ("C", V(s * 0.75, 4.05, -1.30))), (c + 4.6, ("C", V(-s * 0.05, 3.60, -1.22))), (c + 6.4, ("C", V(s * 0.25, 3.70, -1.12))), (c + 9.0, TUCK(s))]


def fist_keys(s):
    """Film keys of one fist, split at the cuts where the action jumps: (frame, (space, point)); C = carried by the chest, W = world."""
    free = [k for c, h in CONTACTS[:1] if h == s for k in hook_keys(c, s)] or [(1, GUARD(s))]
    free.append((86, GUARD(s)))
    if s == -1:
        free += [(92, ("C", V(-1.25, 3.2, -0.5))), (100, ("W", V(-2.15, 2.75, 3.75))), (114, ("W", V(-2.22, 2.68, 3.95))), (117.5, ("W", V(-2.25, 2.66, 4.05))),
                 (121.5, ("C", V(-1.95, 3.3, -0.5))), (126.8, ("W", V(-0.35, 4.0, 0.35)))]
    else:
        free += [(97, ("C", V(0.35, 3.95, -1.02))), (118, ("C", V(0.35, 3.95, -1.02))), (127, GUARD(s))]
    barrage = []
    for c, h in CONTACTS[1:]:
        if h != s:
            continue
        ks = hook_keys(c, s)
        if c == 132:  # the shot opens on the cocked hold
            ks = [(128, ("C", V(s * 1.60, 3.50, -0.85))), (130.2, ("C", V(s * 1.88, 3.68, -0.92)))] + ks[3:]
        barrage += ks
    barrage = barrage if barrage[0][0] == 128 else [(128, TUCK(s)), (133, TUCK(s))] + barrage[1:]
    if s == 1:
        barrage = [k for k in barrage if k[0] < 173]
        barrage += [(173, ("C", V(1.05, 3.1, -0.8))), (181, ("C", V(1.02, 2.85, -0.55))), (184.8, ("C", V(1.08, 2.72, -0.30))), (187.4, ("C", V(0.80, 2.75, -0.95))),
                    (188.6, ("C", V(0.62, 2.80, -1.15))), (190, chin(190, V(0.10, -0.42, 0.66))), (191.2, chin(191.2, V(0.10, -0.02, 0.92))), (195, chin(195, V(0.10, 0.0, 0.92))),
                    (197.6, ("W", V(0.22, 6.15, 0.95))), (213, ("W", V(0.24, 6.05, 1.0))),
                    (229, ("C", V(0.95, 2.95, -0.75))), (END, ("C", V(0.95, 2.95, -0.75)))]
    else:
        barrage += [(195, GUARD(s)), (199, ("C", V(-0.85, 3.5, -0.75))), (213, ("C", V(-0.85, 3.5, -0.75))),
                    (229, ("C", V(-0.95, 2.95, -0.75))), (END, ("C", V(-0.95, 2.95, -0.75)))]
    return free, barrage


def pole_keys(s):
    down, out = V(s * 0.45, -1, 0.35), V(s * 0.9, 0.1, 0.5)
    # the elbow rises with the fist and stays out beside the shoulder: level at contact, in front once the fist has crossed, then down
    lift, level, across = V(s * 0.8, -0.45, 0.45), V(s, 0.05, 0.10), V(s * 0.8, -0.05, -0.45)
    free = ([(1, out), (4, level), (8, across), (13, down)] if s == 1 else [(1, down)]) + [(86, down)]
    if s == -1:
        free += [(99, V(-0.5, 0.2, 1)), (118, V(-0.5, 0.2, 1)), (122, out), (127, out)]
    bar = [(128, lift if s == -1 else down)]
    for c, h in CONTACTS[1:]:
        if h == s:
            bar += ([] if c == 132 else [(c - 8.6, down), (c - 5.0, lift)]) + [(c - 1.8, out), (c, level), (c + 4.6, across), (c + 6.4, V(s * 0.7, -0.6, -0.2)), (c + 9.0, down)]
    if s == 1:
        bar = [k for k in bar if k[0] < 173] + [(173, down), (181, V(0.5, -0.5, 1)), (187, V(0.5, -0.7, 0.8)), (190, V(0.35, -1, 0.0)), (195, V(0.35, -1, 0.0)), (199, down), (END, down)]
    else:
        bar += [(END, down)]
    return free, sorted({k[0]: k for k in bar}.values(), key=lambda k: k[0])


FIST = {s: fist_keys(s) for s in (1, -1)}
POLE = {s: pole_keys(s) for s in (1, -1)}

# Feet: where the ball of each foot stands; a step = (first frame, last frame, side, x, z), start == end is a jump at a cut
STEPS = [(1, 1, 1, 0.72, 2.45), (1, 1, -1, -0.72, 2.0), (7, 12, -1, -1.85, 3.65), (10, 15, 1, -0.35, 4.2),
         (20, 25, 1, 1.85, 4.0), (24, 29, -1, 0.35, 3.5), (35, 40, -1, -1.85, 3.35), (39, 44, 1, -0.35, 3.85),
         (53, 53, 1, 0.05, 3.6), (53, 53, -1, -1.55, 3.05), (57, 61, 1, 0.05, 3.35), (65, 69, -1, -1.55, 2.75), (73, 77, 1, 0.05, 3.2),
         (83, 83, 1, 0.82, 2.85), (83, 83, -1, -0.82, 3.2), (119, 125, 1, 0.75, 1.5),
         (128, 128, 1, 0.82, 2.75), (128, 128, -1, -0.82, 2.35), (186, 190, -1, -0.75, 2.1), (196, 200, 1, 0.62, 2.45)]


def foot_at(f, s):
    x, z, y = 0.0, 0.0, 0.0
    for a, b, side, nx, nz in STEPS:
        if side != s or f < a:
            continue
        t = 1.0 if f >= b else (f - a) / (b - a)
        e = t * t * (3 - 2 * t)
        x, z, y = (nx, nz, 0.0) if a == b else (lerp(x, nx, e), lerp(z, nz, e), 0.22 * math.sin(math.pi * t))
    return V(x, y, z)


def player_pose(f):
    """The player at any film frame, whole or not (the effects read the fists' paths between frames)."""
    p = player_params(f)
    q = torso(p)
    for s in (1, -1):
        seg = 1 if f >= 128 else 0
        pts = [(k, at(q, "UpperTorso", v) if space == "C" else v) for k, (space, v) in FIST[s][seg]]
        # a chest key and a world key are blended at the current frame's chest, so the fist never lags the body
        fist = pchip(sorted(pts, key=lambda k: k[0]), f)
        if any(1.4 < f - c < 6 and h == s for c, h in CONTACTS):  # a hook that went through passes in front of the chest, not into it
            fist.z = max(fist.z, 1.12 - 0.9 * max(0.0, abs(fist.x) - 1.1))
        pole = q["UpperTorso"][1] @ pchip(POLE[s][seg], f)
        add_arm(q, s, fist, pole, FIST_REST[s])
        yaw = p["pyaw"]
        driving = max(0.0, s * yaw)                      # this foot's hip is coming forward: it pivots on the ball
        loaded = max(0.0, -s * yaw)
        planted(q, s, foot_at(f, s), 0.75 * driving * s - 0.3 * loaded * s - s * 12, min(48, driving * 1.05))
    return q


def bake_player():
    return {f: player_pose(f) for f in range(1, END + 1)}


PLAYER = bake_player()


def glove_rolls():
    """How far each glove is turned about the forearm (degrees, round the way the fist points, from the game's grip), frame by
    frame. The arms are solved without a twist of their own, which left the palms facing out; a boxer's are turned in: the back of
    the hand away from the body (out, and a little forward), so the thumb is up on a hook and by the face in the guard. The
    uppercut screws in until the back of the hand faces the dummy and the palm him."""
    out = {1: {}, -1: {}}
    for s, track_ in out.items():
        last = None
        for f in range(1, END + 1):
            hand, chest = PLAYER[f][SIDE[s] + "Hand"][1], PLAYER[f]["UpperTorso"][1]
            fist, back = hand @ V(0, -1, 0), hand @ V(0, 0, -1)
            k = smooth(186, 190, f) * (1 - smooth(214, 226, f)) if s == 1 else 0.0
            to = (chest @ V(s, 0, -0.6)).lerp(V(0.25, 0, -1), k)
            to -= fist * to.dot(fist)
            a = math.degrees(math.atan2(fist.dot(back.cross(to)), back.dot(to)))
            if last is not None:
                a += 360 * round((last - a) / 360)
            track_[f] = last = a
    return out


ROLL = glove_rolls()


# Camera: eye, target, field of view, roll, for every frame -----------------------------------------------------------------
def track(f, *keys):
    return pchip([(k, Vector(v) if isinstance(v, tuple) else v) for k, v in keys], f)


def body(who, part, f):
    f = min(max(f, 1), END)
    return at(who[int(f)], part, CENTRE[part])


def lagged(who, part, f, first, n=5):
    """A soft follow: the mean of the last n frames of this shot."""
    fs = [max(first, f - i) for i in range(n)]
    return sum((body(who, part, g) for g in fs), V(0, 0, 0)) / n


def camera(f):
    roll = 0.0
    if f < 53:     # A and B: one move, from a close-up behind the dummy's head down its back and out
        eye = track(f, (1, (-1.55, 4.75, -2.15)), (6, (-1.62, 4.72, -2.25)), (9, (-1.3, 4.45, -2.1)), (16, (0.05, 3.4, -2.1)), (24, (0.3, 4.3, -3.7)),
                    (38, (0.45, 5.6, -5.9)), (52, (0.5, 5.8, -6.2)))
        tgt = track(f, (1, (0.0, 4.35, 0.1)), (6, (-0.1, 4.35, 0.1)), (9, (0, 4.05, 0.2)), (16, (0.0, 2.9, 0.6)), (24, (0.0, 2.9, 1.6)),
                    (38, (0.0, 2.75, 2.2)), (52, (0.0, 2.75, 2.2)))
        fov = track(f, (1, 42.0), (16, 47.0), (42, 43.0))
    elif f < 83:   # C: over the dummy's shoulder, creeping in
        eye = track(f, (53, (-3.5, 5.3, -2.6)), (82, (-3.2, 5.0, -1.9)))
        tgt = V(-0.45, 3.2, 2.4) + (lagged(PLAYER, "Head", f, 53, 6) - V(-0.75, 3.6, 2.6)) * 0.18
        fov = track(f, (53, 40.0), (82, 37.0))
        roll = -2.0 * math.cos(phase(f - 1.5))
    elif f < 128:  # D and E: in front of the player; backs off while the swing is drawn, then rides the arm to the glove
        eye = track(f, (83, (0.5, 3.6, -1.3)), (89, (0.0, 3.1, -1.7)), (101, (-2.5, 2.15, -2.8)), (116, (-3.0, 1.9, -3.0)), (119, (-2.7, 2.2, -2.5)),
                    (123, (-1.3, 3.3, -1.7)), (127, (-0.35, 4.0, -0.75)))
        head, sh = lagged(PLAYER, "Head", f, 83, 4), body(PLAYER, "LeftUpperArm", f)
        fist = body(PLAYER, "LeftHand", f)
        a, b = smooth(118, 121, f), smooth(120.5, 124.5, f)
        tgt = (head + V(0, -0.75, 0)).lerp(sh, a).lerp(fist, b)
        fov = track(f, (83, 38.0), (101, 46.0), (116, 43.0), (120, 50.0), (127, 56.0))
        roll = track(f, (83, 0.0), (101, -4.0), (116, -6.0), (123, 8.0), (127, 10.0))
    elif f < 176:  # F: from the side, a little low, coming round to three-quarter while the hooks land
        eye = track(f, (128, (6.9, 2.3, 2.6)), (131, (6.8, 2.3, 2.5)), (150, (6.6, 2.6, 1.6)), (168, (6.2, 2.9, 0.8)), (175, (6.1, 2.9, 0.7)))
        tgt = V(0, 3.15, 1.25)
        fov = track(f, (128, 44.0), (168, 42.0), (175, 44.0))
    elif f < 185:  # G: low beside the loaded glove, an empty beat
        eye = track(f, (176, (5.0, 1.35, 0.9)), (184, (4.6, 1.15, 0.9)))
        tgt = track(f, (176, (0.1, 2.9, 1.75)), (184, (0.1, 2.75, 1.8)))
        fov, roll = track(f, (176, 46.0), (184, 43.0)), 4.0
    else:          # H: the uppercut, then back and up after the dummy
        eye = track(f, (185, (5.6, 1.2, 1.2)), (190, (5.5, 1.1, 0.9)), (195, (5.4, 1.0, 0.7)), (206, (9.2, 1.2, 3.2)), (218, (9.8, 1.4, 4.0)), (230, (12.0, 1.9, 0.2)), (END, (12.4, 2.1, -2.0)))
        near = track(f, (185, (0.1, 3.05, 1.5)), (190, (0.1, 3.5, 1.15)), (195, (0.0, 3.8, 1.0)))
        d = lagged(DUMMY, "LowerTorso", f, 195, 4)
        w = track(f, (195, 0.60), (206, 0.54), (214, 0.54), (228, 0.54), (236, 0.50))
        far = d * w + body(PLAYER, "UpperTorso", f) * (1 - w)
        tgt = near.lerp(far, smooth(194.5, 201, f))
        fov = track(f, (185, 44.0), (190, 42.0), (195, 42.0), (199, 52.0), (204, 52.0), (218, 50.0), (230, 49.0), (END, 48.0))
        roll = track(f, (185, 4.0), (190, 5.0), (196, 5.0), (206, 0.0))
    # the camera answers every blow: a push along the blow, a turn, a small tremble, gone in about six frames
    for c, hand in CONTACTS + [(UPPER, 0), (LAUNCH, 0), (LANDING, 0)]:
        if not (c <= f < c + 9) or (c < 11) != (f < 53):
            continue
        u = f - c
        big = {UPPER: 1.6, LAUNCH: 1.5, LANDING: 2.4}.get(c, 1.0) if hand == 0 else (0.45 if c == 4 else 1.0)
        k = big * math.exp(-u / 2.4)
        r = random.Random(c * 100 + f)
        push = V(-hand * 0.16, 0.0, 0) if hand else V(0, 0.22 if c != LANDING else -0.15, 0)
        eye = eye + (push + V(r.uniform(-.06, .06), r.uniform(-.06, .06), r.uniform(-.04, .04))) * k
        tgt = tgt + (push * 0.4 + V(0, r.uniform(-.05, .05), r.uniform(-.05, .05))) * k
        roll += k * (hand * 2.2 if hand else r.uniform(-1.5, 1.5))
        fov -= k * 1.6
    return eye, tgt, fov, roll


# Blender objects -----------------------------------------------------------------------------------------------------------
PRE = "SG_"


def clear():
    for ob in list(bpy.data.objects):
        if ob.name.startswith(PRE) or ob.name in ("Cube", "Light", "Camera"):
            bpy.data.objects.remove(ob, do_unlink=True)
    for pool in (bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights, bpy.data.materials, bpy.data.actions):
        for it in list(pool):
            if it.users == 0 or it.name.startswith(PRE):
                pool.remove(it)
    for c in list(bpy.data.collections):
        if c.name.startswith(PRE):
            bpy.data.collections.remove(c)


def hsv(h, s, v):
    import colorsys
    return tuple(x ** 2.2 for x in colorsys.hsv_to_rgb(h, s, v))


MATS = {}


def mat(rgb, emit=0.35, cull=False):
    key = (tuple(round(x, 3) for x in rgb), emit, cull)
    if key not in MATS:
        m = bpy.data.materials.new(PRE + "mat%d" % len(MATS))
        try:
            m.use_nodes = True
        except Exception:
            pass
        nt = m.node_tree
        nt.nodes.clear()
        o, b = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = 0.9
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emit
        nt.links.new(b.outputs[0], o.inputs[0])
        m.use_backface_culling = cull
        if hasattr(m, "use_backface_culling_shadow"):
            m.use_backface_culling_shadow = cull
        MATS[key] = m
    return MATS[key]


INK = None
CODE = {"Head": (5 / 6, 0.60, 0.95), "UpperTorso": (2 / 6, 0.75, 0.80), "LowerTorso": (2 / 6, 0.75, 0.52)}
HUE = {"RightArm": 0.0, "RightLeg": 1 / 7, "LeftLeg": 3 / 6, "LeftArm": 0.61}
NAMES = {"Head": "GLOWA", "UpperTorso": "", "LowerTorso": "BIODRA", "UpperArm": "RAMIE", "LowerArm": "PRZEDR.", "Hand": "PIESC",
         "UpperLeg": "UDO", "LowerLeg": "LYDKA", "Foot": "STOPA"}
NAMES.update({"Head": "GŁOWA", "UpperArm": "RAMIĘ", "Hand": "PIĘŚĆ", "LowerLeg": "ŁYDKA"})


def kind(part):
    return part.replace("Left", "").replace("Right", "")


def part_colours(part, coded):
    if not coded:
        v = 0.62 if part != "Head" else 0.74
        base = (0.09, 0.10, v)
    else:
        k = kind(part)
        if k in CODE:
            base = CODE[k]
        else:
            hue = HUE[("Right" if part.startswith("Right") else "Left") + ("Arm" if k in ("UpperArm", "LowerArm", "Hand") else "Leg")]
            base = (hue, 0.85 if k != "Hand" else 0.72, {"UpperArm": 0.92, "LowerArm": 0.68, "Hand": 1.0, "UpperLeg": 0.92, "LowerLeg": 0.66, "Foot": 0.95}[k])
    h, s, v = base
    return hsv(h, s, v * 0.82), hsv(h, s * 0.62, min(1, v * 1.12)), hsv(h, s, v * 0.42)


def make_part(who, part, coll, coded):
    sx, sy, sz = SIZE[kind(part)]
    if not coded and kind(part) == "Hand":
        sx, sy, sz = 0.70, 0.85, 0.75
    c = CENTRE[part] - PIVOT[part]
    vs = [to_b(c + V(x * sx / 2, y * sy / 2, z * sz / 2)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    faces = [((0, 1, 3, 2), 0), ((4, 6, 7, 5), 0), ((0, 4, 5, 1), 0), ((2, 3, 7, 6), 0), ((0, 2, 6, 4), 1), ((1, 5, 7, 3), 2)]
    me = bpy.data.meshes.new(PRE + who + part)
    me.from_pydata(vs, [], [f for f, _ in faces])
    side, front, back = part_colours(part, coded)
    for m in (mat(side), mat(front), mat(back), INK):
        me.materials.append(m)
    for poly, (_, i) in zip(me.polygons, faces):
        poly.material_index = i
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(PRE + who + part, me)
    coll.objects.link(ob)
    bv = ob.modifiers.new("Bevel", "BEVEL")
    bv.width, bv.segments = (0.26, 4) if kind(part) == "Hand" and coded else (0.07, 2)
    so = ob.modifiers.new("Outline", "SOLIDIFY")
    so.thickness, so.offset, so.use_flip_normals, so.material_offset = 0.035, 1, True, 3
    ob.rotation_mode = "QUATERNION"
    label = (("P " if part.startswith("Right") else "L " if part.startswith("Left") else "") + NAMES[kind(part)]) if coded else ""
    sides = []
    if coded:
        if part == "UpperTorso":
            sides = [("front", "PRZÓD"), ("back", "TYŁ")]
        elif part == "Head":
            sides = [("back", label), ("left", label), ("right", label)]
        else:
            sides = [("front", label), ("back", label)] + ([("right", label)] if part.startswith("Right") else [("left", label)] if part.startswith("Left") else [])
        if kind(part) == "Foot":
            sides = sides[2:]
    elif part == "UpperTorso":
        sides = [("front", "CEL"), ("back", "CEL TYŁ")]
    turn = {"front": 0, "back": 180, "right": -90, "left": 90}
    for where, text in sides:
        cu = bpy.data.curves.new(PRE + "txt", "FONT")
        cu.body, cu.align_x, cu.align_y, cu.size, cu.offset = text, "CENTER", "CENTER", 1.0, 0.012
        t = bpy.data.objects.new(PRE + who + part + "_" + where, cu)
        coll.objects.link(t)
        bpy.context.view_layer.update()
        w, hgt = (sx if where in ("front", "back") else sz) * (0.66 if kind(part) == "Hand" else 0.84), sy * 0.34
        k = min(w / max(0.01, t.dimensions.x), hgt / max(0.01, t.dimensions.y))
        off = {"front": V(0, 0, -sz / 2 - 0.012), "back": V(0, 0, sz / 2 + 0.012), "right": V(sx / 2 + 0.012, 0, 0), "left": V(-sx / 2 - 0.012, 0, 0)}[where]
        t.matrix_world = Matrix.Translation(to_b(c + off)) @ Matrix.Rotation(math.radians(turn[where]), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Scale(k, 4)
        cu.materials.append(INK if where != "back" else mat((0.9, 0.9, 0.9), 0.6))
        t.parent = ob
        t.matrix_parent_inverse = Matrix()
    if part == "Head":  # a face, so it is clear where the head looks
        for dx, dy, w, hh in ((-0.24, 0.10, 0.16, 0.26), (0.24, 0.10, 0.16, 0.26), (0, -0.28, 0.42, 0.08)):
            m2 = bpy.data.meshes.new(PRE + "face")
            m2.from_pydata([to_b(c + V(dx + a * w / 2, dy + b * hh / 2, -sz / 2 - 0.015)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)])
            m2.materials.append(mat((0.008, 0.008, 0.012), 0.0))
            e = bpy.data.objects.new(PRE + who + "face", m2)
            coll.objects.link(e)
            e.parent = ob
    return ob


def fcurves(ob):
    act = ob.animation_data.action
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                out += list(bag.fcurves)
    return out


def finish(id_):
    last = {c - 1 for c in CUTS}
    for fc in fcurves(id_):
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT" if round(kp.co.x) in last else "LINEAR"  # nothing smears across a cut


def animate(ob, part, data):
    prev = None
    for f in range(1, END + 1):
        pos, rot = data[f][part]
        q = (C @ rot @ C).to_quaternion()
        if prev and prev.dot(q) < 0:
            q.negate()
        prev = q
        ob.location, ob.rotation_quaternion = to_b(pos), q
        ob.keyframe_insert("location", frame=f)
        ob.keyframe_insert("rotation_quaternion", frame=f)
    finish(ob)


def arena(coll):
    def box(name, centre, size, rgb):
        x, y, z = (v / 2 for v in size)
        vs = [to_b(V(*centre) + V(a * x, b * y, c * z)) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
        me = bpy.data.meshes.new(PRE + name)
        me.from_pydata(vs, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        me.materials.append(mat(rgb, 0.1))
        ob = bpy.data.objects.new(PRE + name, me)
        coll.objects.link(ob)
    box("floor", (0, -0.5, 0), (400, 1, 400), (0.20, 0.21, 0.24))
    for i in range(-10, 11):  # a 4-stud grid, so slides and camera moves can be read
        for size, centre in (((0.06, 0.02, 80), (i * 4, 0.01, 0)), ((80, 0.02, 0.06), (0, 0.01, i * 4))):
            box("grid", centre, size, (0.09, 0.095, 0.11))
    r = random.Random(5)
    for i in range(26):  # plain blocks round the place: the launch needs something to be high against
        a = i / 26 * 2 * math.pi
        d, h = r.uniform(42, 66), r.uniform(8, 26)
        box("block", (d * math.cos(a), h / 2, d * math.sin(a)), (r.uniform(8, 13), h, r.uniform(8, 13)), (0.33, 0.35, 0.40))


def build():
    global INK
    clear()
    sc = bpy.context.scene
    sc.name = "SIGNATURE gloves"
    INK = mat((0.008, 0.008, 0.012), 0.0, True)
    colls = {}
    for n in ("Player", "Dummy", "Arena"):
        colls[n] = bpy.data.collections.new(PRE + n)
        sc.collection.children.link(colls[n])
    arena(colls["Arena"])
    for who, data, coded in (("Player", PLAYER, True), ("Dummy", DUMMY, False)):
        for part in PARTS:
            animate(make_part(who, part, colls[who], coded), part, data)
    for ob in colls["Dummy"].objects:  # the wind-up and the lunge belong to the player alone
        for f, hide in ((1, False), (83, True), (128, False)):
            ob.hide_render = ob.hide_viewport = hide
            ob.keyframe_insert("hide_render", frame=f)
            ob.keyframe_insert("hide_viewport", frame=f)
    cam = bpy.data.objects.new(PRE + "Camera", bpy.data.cameras.new(PRE + "Camera"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.sensor_fit, cam.data.sensor_height = "VERTICAL", 24
    cam.data.clip_start, cam.data.clip_end = 0.05, 1000
    cam.rotation_mode = "QUATERNION"
    prev = None
    for f in range(1, END + 1):
        eye, tgt, fov, roll = camera(f)
        e, t = to_b(eye), to_b(tgt)
        q = (t - e).to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), math.radians(roll))
        if prev and prev.dot(q) < 0:
            q.negate()
        prev = q
        cam.location, cam.rotation_quaternion = e, q
        cam.data.lens = 12 / math.tan(math.radians(fov) / 2)
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
    finish(cam)
    finish(cam.data)
    sun = bpy.data.objects.new(PRE + "Sun", bpy.data.lights.new(PRE + "Sun", "SUN"))
    sun.data.energy, sun.data.angle = 2.6, 0.05
    sun.rotation_euler = (math.radians(38), math.radians(-28), math.radians(20))
    sc.collection.objects.link(sun)
    world = sc.world or bpy.data.worlds.new("World")
    sc.world = world
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs[0].default_value, bg.inputs[1].default_value = (0.50, 0.56, 0.66, 1), 0.75
    sc.timeline_markers.clear()
    for f, n in SHOTS:
        sc.timeline_markers.new(n, frame=f)
    sc.frame_start, sc.frame_end, sc.render.fps = 1, END, FPS
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 50
    sc.render.image_settings.file_format = "PNG"
    sc.eevee.taa_render_samples = 16
    sc.view_settings.view_transform = "Standard"
    sc.render.use_motion_blur, sc.render.motion_blur_shutter, sc.render.motion_blur_position = True, 0.45, "START"
    sc.frame_set(1)
    print("built:", len(bpy.data.objects), "objects,", END, "frames, %.1f s" % (END / FPS))


def report():
    """Numbers that say whether the body works: where fists land, elbow angles, foot slides, the order of the hips, chest and fist."""
    def ang(a, b):
        return math.degrees(a.angle(b))
    for c, h in CONTACTS + [(UPPER, 1)]:
        n, q = SIDE[h], PLAYER[c]
        sh, el = q[n + "UpperArm"][0], q[n + "LowerArm"][0]
        fist = at(q, n + "Hand", FIST_REST[h])
        gap = fist - body(DUMMY, "Head", c)
        sp = [(body(PLAYER, n + "Hand", c + d) - body(PLAYER, n + "Hand", c + d - 1)).length for d in range(-3, 3) if c + d > 1]
        p = {d: player_params(c + d) for d in (-4, 0)}
        print("contact %3d %s elbow %3.0f  gap from head centre (%.2f %.2f %.2f)  yaw hips %3.0f->%3.0f chest %3.0f->%3.0f  fist step %s" % (
            c, n[0], ang(sh - el, fist - el), *gap, p[-4]["pyaw"], p[0]["pyaw"], p[-4]["cyaw"], p[0]["cyaw"], " ".join("%.2f" % x for x in sp)))
    hy = [body(PLAYER, "Head", f) for f in range(53, 83)]
    print("weave: head x %.2f..%.2f  y %.2f..%.2f" % (min(v.x for v in hy), max(v.x for v in hy), min(v.y for v in hy), max(v.y for v in hy)))
    worst = []
    for who, d in (("player", PLAYER), ("dummy", DUMMY)):
        for f in range(2, END + 1):
            if f in CUTS:
                continue
            for part in PARTS:
                a, b = d[f - 1][part][1].to_quaternion(), d[f][part][1].to_quaternion()
                g = math.degrees(a.rotation_difference(b).angle)
                worst.append((min(g, 360 - g), who, part, f))
    worst.sort(reverse=True)
    print("fastest turns a frame:", [(round(g), w, p, f) for g, w, p, f in worst[:14]])
    low = min((to_b(at(PLAYER[f], s + "Foot", CENTRE[s + "Foot"] + V(x, -0.31, z))).z, f, s) for f in PLAYER for s in ("Left", "Right")
              for x in (-.36, .36) for z in (-.62, .62))
    print("lowest sole corner:", low)


if __name__ == "__main__":
    build()
    report()
