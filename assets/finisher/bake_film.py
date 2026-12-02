"""HEAVEN'S ARMORY in the game, stage 2 (vault card "Finisher - deszcz mieczy", "Plan przejścia do gry"): the
film's motion from the live sword_rain scene into Luau data for client/HeavensArmory. Run it in Agor's Blender
through Blender MCP (never headless), after building the scene (sword_rain.py):

    exec(compile(open(path).read(), path, "exec"), {"__name__": "__main__", "__file__": path})

Every frame of the film is evaluated and recorded, then each track is cut down to the frames a straight blend
from its neighbours cannot reproduce (positions within 0.01-0.02 studs, angles within 0.3 degrees), so a hold
costs two samples and a linear move its ends. Writes src/client/HeavensArmoryFilm/:
  - Camera.luau: the camera, its vertical field of view in the scale slot.
  - Figures.luau: the player and the dummy as a Roblox R15 rig would play them: the LowerTorso's place
    (its box centre) and turn, and each Motor6D's Transform turn, frame by frame; `shown` when visible.
  - Actors.luau: each stage piece made of an exported mesh (export_game.py): its object's place, turn,
    scale and visibility.
A sample is 12 numbers: frame, flags (1 = shown, 2 = hold: no blend to the next), x, y, z, qx, qy, qz, qw,
sx, sy, sz, all in Roblox axes and studs, world space with the plaza's middle at the origin.
"""
import math
import os

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(REPO, "src", "client", "HeavensArmoryFilm")

C = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))  # Blender world (Z up) -> Roblox world (Y up)
D = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))  # a Roblox figure's axes (right, up, back) -> the rig's (it faces -Y)
CI, DI = C.inverted(), D.inverted()

PARTS = ["LowerTorso", "UpperTorso", "Head", "LeftUpperArm", "LeftLowerArm", "LeftHand", "RightUpperArm", "RightLowerArm",
         "RightHand", "LeftUpperLeg", "LeftLowerLeg", "LeftFoot", "RightUpperLeg", "RightLowerLeg", "RightFoot"]
JOINTS = {  # Motor6D name: (Part0, Part1), as in a Roblox R15 rig
    "Waist": ("LowerTorso", "UpperTorso"), "Neck": ("UpperTorso", "Head"),
    "LeftShoulder": ("UpperTorso", "LeftUpperArm"), "LeftElbow": ("LeftUpperArm", "LeftLowerArm"), "LeftWrist": ("LeftLowerArm", "LeftHand"),
    "RightShoulder": ("UpperTorso", "RightUpperArm"), "RightElbow": ("RightUpperArm", "RightLowerArm"), "RightWrist": ("RightLowerArm", "RightHand"),
    "LeftHip": ("LowerTorso", "LeftUpperLeg"), "LeftKnee": ("LeftUpperLeg", "LeftLowerLeg"), "LeftAnkle": ("LeftLowerLeg", "LeftFoot"),
    "RightHip": ("LowerTorso", "RightUpperLeg"), "RightKnee": ("RightUpperLeg", "RightLowerLeg"), "RightAnkle": ("RightLowerLeg", "RightFoot"),
}
FIGURES = {"Player": "SR_Player", "Dummy": "SR_Dummy"}


def meshes():  # the pieces export_game.py writes, by scene mesh
    path = os.path.join(HERE, "export_game.py")
    g = {"__name__": "export_game", "__file__": path}
    exec(compile(open(path).read(), path, "exec"), g)
    return set(g["MESHES"])


def sample(f, shown, loc, quat, scale):
    q = quat.normalized()
    return [f, shown, *loc, q.x, q.y, q.z, q.w, *scale]


def continuous(track):
    """Each turn on the same side as the one before it (q and -q are the same turn), so blends go the short way."""
    for a, b in zip(track, track[1:]):
        if a[5] * b[5] + a[6] * b[6] + a[7] * b[7] + a[8] * b[8] < 0:
            b[5:9] = [-v for v in b[5:9]]
    return track


def unseen(track):
    """A hidden sample's place does not show: it takes the next shown one's (else the last shown one's), so a
    hidden stretch costs nothing and the piece appears where it should."""
    nxt = None
    for s in reversed(track):
        if s[1] & 1:
            nxt = s
        elif nxt is not None:
            s[2:] = list(nxt[2:])
    prev = None
    for s in track:
        if s[1] & 1:
            prev = s
        elif prev is not None and nxt is None:
            s[2:] = list(prev[2:])
    return track


def vertical_fov(cd, rx, ry):
    """The render's vertical field of view in degrees (Roblox's FieldOfView). The sensor size goes across the
    image's width or height by the camera's sensor fit: sword_rain's camera fits it vertically, so its angle is
    already the vertical one."""
    fit = cd.sensor_fit if cd.sensor_fit != "AUTO" else ("HORIZONTAL" if rx >= ry else "VERTICAL")
    size = cd.sensor_height if cd.sensor_fit == "VERTICAL" else cd.sensor_width
    half = size / 2 / cd.lens
    return math.degrees(2 * math.atan(half * ry / rx if fit == "HORIZONTAL" else half))


def angle(a, b):  # degrees between the turns of two samples
    d = abs(a[5] * b[5] + a[6] * b[6] + a[7] * b[7] + a[8] * b[8])
    return 2 * math.degrees(math.acos(min(1.0, d)))


def error(a, b, s, pos_tol, rot_tol, scale_tol):
    """How far sample s is from the blend of a and b at its frame, in tolerances (above 1: keep it)."""
    t = (s[0] - a[0]) / (b[0] - a[0])
    pos = max(abs(a[k] + (b[k] - a[k]) * t - s[k]) for k in (2, 3, 4))
    qa, qb = Quaternion((a[8], a[5], a[6], a[7])), Quaternion((b[8], b[5], b[6], b[7]))
    q = qa.slerp(qb, t)
    rot = angle(s, [0, 0, 0, 0, 0, q.x, q.y, q.z, q.w])
    sc = max(abs(a[k] + (b[k] - a[k]) * t - s[k]) / max(1.0, abs(s[k])) for k in (9, 10, 11))
    return max(pos / pos_tol, rot / rot_tol, sc / scale_tol)


def simplify(track, pos_tol, rot_tol, scale_tol=0.01):
    """The samples a blend between kept neighbours cannot stand in for (Douglas-Peucker; a change of
    visibility keeps both sides). A one-frame jump of more than 2 studs or 30 degrees holds, then cuts."""
    n = len(track)
    if n <= 2:
        return track
    keep = [False] * n
    keep[0] = keep[-1] = True
    for k in range(1, n):
        if track[k][1] != track[k - 1][1]:
            keep[k - 1] = keep[k] = True
    marks = [k for k in range(n) if keep[k]]
    stack = list(zip(marks, marks[1:]))
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        ta, tb = track[a], track[b]
        if all(track[k][2:] == ta[2:] for k in range(a + 1, b)) and tb[2:] == ta[2:]:
            continue  # a hold
        worst, at = 1.0, -1
        for k in range(a + 1, b):
            e = error(ta, tb, track[k], pos_tol, rot_tol, scale_tol)
            if e > worst:
                worst, at = e, k
        if at >= 0:
            keep[at] = True
            stack += [(a, at), (at, b)]
    kept = [list(track[k]) for k in range(n) if keep[k]]
    for a, b in zip(kept, kept[1:]):
        if b[0] - a[0] == 1 and (math.dist(a[2:5], b[2:5]) > 2 or angle(a, b) > 30):
            a[1] |= 2
    return kept


def fmt(x, digits=4):
    if isinstance(x, int):
        return str(x)
    s = f"{x:.{digits}f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def flat(track):  # places and sizes to a thousandth of a stud, turns to 4 digits
    return ",".join(fmt(v, 4 if 5 <= k <= 8 else 3) for s in track for k, v in enumerate(s))


def main():
    sc = bpy.context.scene
    f0, f1 = sc.frame_start, sc.frame_end
    keep = meshes()
    actors = [o for o in sc.objects if o.type == "MESH" and o.data.name in keep and not o.name.startswith("SR_AFX_")]
    cam = sc.camera
    rx, ry = sc.render.resolution_x, sc.render.resolution_y
    figs = {}
    for key, rig in FIGURES.items():
        parts = {p: bpy.data.objects[f"{rig}_{p}"] for p in PARTS}
        vs = [v.co for v in parts["LowerTorso"].data.vertices]
        centre = Vector([(min(v[i] for v in vs) + max(v[i] for v in vs)) / 2 for i in range(3)])
        figs[key] = (parts, centre)

    tracks = {"camera": [], "actors": {o.name: [] for o in actors},
              "figures": {k: {"root": [], **{j: [] for j in JOINTS}} for k in figs}}
    was = sc.frame_current
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        m = cam.matrix_world
        vfov = vertical_fov(cam.data, rx, ry)
        rot = (C @ m.to_3x3().normalized()).to_quaternion()
        tracks["camera"].append(sample(f, 1, C @ m.translation, rot, (vfov, 1.0, 1.0)))
        for o in actors:
            mw = o.matrix_world
            loc, q, s = mw.decompose()
            r = (C @ q.to_matrix() @ CI).to_quaternion()
            shown = 0 if o.hide_render or min(abs(s.x), abs(s.y), abs(s.z)) < 1e-4 else 1
            tracks["actors"][o.name].append(sample(f, shown, C @ loc, r, (abs(s.x), abs(s.z), abs(s.y))))
        for key, (parts, centre) in figs.items():
            mats = {p: parts[p].matrix_world for p in PARTS}
            shown = 0 if parts["Head"].hide_render else 1
            lt = mats["LowerTorso"]
            r = (C @ lt.to_3x3().normalized() @ D).to_quaternion()
            tracks["figures"][key]["root"].append(sample(f, shown, C @ (lt @ centre), r, (1.0, 1.0, 1.0)))
            for j, (p0, p1) in JOINTS.items():
                rel = (mats[p0].inverted() @ mats[p1]).to_3x3().normalized()
                q = (DI @ rel @ D).to_quaternion()
                tracks["figures"][key][j].append(sample(f, shown, (0.0, 0.0, 0.0), q, (1.0, 1.0, 1.0)))
    sc.frame_set(was)

    os.makedirs(OUT, exist_ok=True)
    head = ("-- GENERATED by assets/finisher/bake_film.py (Blender MCP) from assets/finisher/sword_rain.blend: do not edit.\n"
            "-- A sample is 12 numbers: frame, flags (1 shown, 2 hold), x, y, z, qx, qy, qz, qw, sx, sy, sz (Roblox axes, studs).\n")
    cam_track = simplify(continuous(tracks["camera"]), 0.01, 0.15, 0.002)
    with open(os.path.join(OUT, "Camera.luau"), "w") as fh:
        fh.write(head + "-- The camera: sx is the vertical field of view in degrees.\n")
        fh.write(f"return {{ fps = {sc.render.fps}, frames = {f1 - f0 + 1}, first = {f0}, track = {{{flat(cam_track)}}} }}\n")
    counts = {"camera": len(cam_track)}
    with open(os.path.join(OUT, "Figures.luau"), "w") as fh:
        fh.write(head + "-- The player and the dummy: root = the LowerTorso's box centre and turn; the rest = each Motor6D's Transform turn.\n")
        fh.write("return {\n")
        for key, t in tracks["figures"].items():
            fh.write(f"\t{key} = {{\n")
            for name, track in t.items():
                s = simplify(continuous(unseen(track)), 0.02, 0.3)
                counts[f"{key}.{name}"] = len(s)
                fh.write(f"\t\t{name} = {{{flat(s)}}},\n")
            fh.write("\t},\n")
        fh.write("}\n")
    rows, total = [], 0
    for o in actors:
        debris = o.name.startswith(("SR_Rubble", "SR_Chip"))  # small and fast: looser
        s = simplify(continuous(unseen(tracks["actors"][o.name])), 0.05 if debris else 0.02, 2.0 if debris else 0.3)
        total += len(s)
        rows.append(f'\t{{ name = "{o.name}", mesh = "{o.data.name}", track = {{{flat(s)}}} }},\n')
    for old in os.listdir(OUT):
        if old.startswith("Actors"):
            os.remove(os.path.join(OUT, old))
    chunks, size = [[]], 0
    for r in rows:  # modules of at most ~300 KB, like the biggest data modules the game already has
        if size + len(r) > 300_000 and chunks[-1]:
            chunks.append([])
            size = 0
        chunks[-1].append(r)
        size += len(r)
    for n, chunk in enumerate(chunks, 1):
        with open(os.path.join(OUT, f"Actors{n}.luau"), "w") as fh:
            fh.write(head + f"-- Stage pieces, part {n} of {len(chunks)}: each its scene object, the scene mesh (Meshes.luau pieces belong to it) and its track.\n")
            fh.write("return {\n" + "".join(chunk) + "}\n")
    counts["actors"] = total
    sizes = {n: os.path.getsize(os.path.join(OUT, n)) for n in sorted(os.listdir(OUT))}
    print("bake:", len(actors), "actors;", "samples", {k: v for k, v in counts.items() if not k.startswith(("Player.", "Dummy."))},
          "figure samples", sum(v for k, v in counts.items() if k.startswith(("Player.", "Dummy."))), "bytes", sizes)


if __name__ == "__main__":
    main()
