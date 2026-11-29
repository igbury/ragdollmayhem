# Comic cel-shaded Porro binoculars, game-ready Roblox Tool. Made-up brand only (SCOUT-X), no real logo.
# Rebuilds the scene, bakes the albedo, checks everything (scene and re-imported FBX), exports and renders. Headless:
#   blender -b --factory-startup --python-exit-code 1 -P assets/weapons/binoculars/build_binoculars.py
# Metres. Objectives -Y, eyepieces +Y (the player), up +Z; the user's left is +X. Origin = the middle of the body's
# box, which is where Roblox puts a MeshPart's CFrame, so Handle.CFrame is the body's middle. FBX in studs (0.28 m).
# Out (next to this file): binoculars.blend, Binoculars.fbx, Binoculars_Albedo_1024.png, preview_*.png.
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
STUD, RES = 0.28, 1024
INK = "#0C0E12"
ALBEDO = os.path.join(HERE, "Binoculars_Albedo_1024.png")


def lin(h):
    f = lambda c: (c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5)) + (1.0,)


# role -> (base, cel shadow, glint); roles are the bake materials, in material-index order
ROLES = {
    "Rubber": ("#242933", "#161921", "#4A5366"),
    "Edge": ("#4A5366", "#2F3644", "#7E8AA0"),  # every chamfer: the painted rim light
    "Bridge": ("#343B49", "#1C212A", "#66728A"),
    "Knob": ("#3B4353", "#20252F", "#7E8AA0"),
    "Well": ("#191D25", "#191D25", "#191D25"),
    "Lens": ("#2C2A8C", "#15104A", "#35D3F2"),
}
NAMES = list(ROLES)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system, sc.unit_settings.scale_length = "METRIC", 1.0
coll = bpy.data.collections.new("Binoculars_Comic_Roblox")
sc.collection.children.link(coll)

# ------------------------------------------------------------------ layout (metres)
TUBE_X, EYE_X, AXIS_Z = 0.068, 0.042, 0.018  # objective and eyepiece axes; the hinge's height
R_RIM, R_HOLE, Y_LENS = 0.0425, 0.0365, -0.087  # chunky objective rim, its hole, the lens 18 mm in
R_CUP, R_EYE, Y_EYE = 0.0225, 0.0165, 0.097
SEG, SEG_EYE, SEG_BOX = 18, 16, 12
KNOB = (-0.0015, 0.0335, 0.018)  # y0, y1, radius
CAP = (-0.046, 0.014)  # front face y, radius
T, T_FINE = 30, 25  # outline, 0.1 mm
# the prism chamber, from the front: y, middle x, half width, half height, how far a finger groove cuts the outside.
# It leans: wide-set at the tubes, close-set at the eyepieces (Porro).
CHAMBER = [(-0.022, 0.0700, 0.0420, 0.0335, 0), (-0.015, 0.0700, 0.0470, 0.0375, 0), (0.003, 0.0700, 0.0490, 0.0380, 0.0045),
           (0.0125, 0.0700, 0.0500, 0.0385, 0), (0.0205, 0.0695, 0.0495, 0.0385, 0), (0.030, 0.0640, 0.0460, 0.0380, 0.0045), (0.046, 0.0585, 0.0420, 0.0370, 0),
           (0.053, 0.0570, 0.0365, 0.0315, 0)]


class Mesh:
    """Faces carry a role (material index) and Shell: the outline's thickness over them in 0.1 mm (0: none)."""

    def __init__(self):
        self.bm = bmesh.new()
        self.shell = self.bm.faces.layers.int.new("Shell")

    def face(self, vs, role, shell):
        f = self.bm.faces.new(vs)
        f.material_index, f[self.shell], f.smooth = NAMES.index(role), shell, True
        return f

    def rings(self, rings, bands, out):
        """Skin closed rings of points; bands[i] = (role, shell) of the skin from ring i. out: the way it must face in
        its first face (a vector)."""
        rows = [[self.bm.verts.new(p) for p in r] for r in rings]
        faces = []
        for a, b, (role, shell) in zip(rows, rows[1:], bands):
            for i in range(len(a)):
                j = (i + 1) % len(a)
                faces.append(self.face((a[i], a[j], b[j], b[i]), role, shell))
        faces[0].normal_update()
        if faces[0].normal.dot(out) < 0:
            bmesh.ops.reverse_faces(self.bm, faces=faces)
        return rows

    def lathe(self, prof, cx, cz, seg, bands):
        """Revolve (r, y) round an axis along Y; the profile runs so that its left side is the outside."""
        ang = [math.pi / 2 + 2 * math.pi * i / seg for i in range(seg)]  # a vertex straight up and (even) straight down
        rings = [[V((cx + r * math.cos(a), y, cz + r * math.sin(a))) for a in ang] for r, y in prof]
        (r0, y0), (r1, y1) = prof[:2]
        a = (ang[0] + ang[1]) / 2
        return self.rings(rings, bands, V(((y1 - y0) * math.cos(a), -(r1 - r0), (y1 - y0) * math.sin(a))))

    def fan(self, ring, point, role, shell, out):
        c = self.bm.verts.new(point)
        faces = [self.face((c, ring[i], ring[(i + 1) % len(ring)]), role, shell) for i in range(len(ring))]
        faces[0].normal_update()
        if faces[0].normal.dot(out) < 0:
            bmesh.ops.reverse_faces(self.bm, faces=faces)

    def mirror(self):
        """The +X half, again on -X."""
        dup = bmesh.ops.duplicate(self.bm, geom=self.bm.verts[:] + self.bm.edges[:] + self.bm.faces[:])["geom"]
        for v in dup:
            if isinstance(v, bmesh.types.BMVert):
                v.co.x *= -1
        bmesh.ops.reverse_faces(self.bm, faces=[f for f in dup if isinstance(f, bmesh.types.BMFace)])

    def finish(self, name):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-6)
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        return ob


# ------------------------------------------------------------------ body, one half
body = Mesh()
R, E = "Rubber", "Edge"
# objective tube: well, rim, chamfer, rim's side, step back, taper into the chamber
body.lathe([(0.0335, Y_LENS), (R_HOLE, -0.105), (0.0398, -0.105), (R_RIM, -0.102), (R_RIM, -0.083), (0.0362, -0.079),
            (0.028, -0.016)], TUBE_X, 0, SEG,
           [("Well", 0), (R, T), (E, T), (R, T), (E, T), (R, T)])
# eyepiece: neck, step, cup, chamfer, rim, well
body.lathe([(0.0185, 0.050), (0.0190, 0.064), (R_CUP, 0.068), (R_CUP, 0.101), (0.0200, 0.105), (R_EYE + 0.0005, 0.105),
            (0.0150, Y_EYE)], EYE_X, 0, SEG_EYE,
           [("Bridge", T), (E, T), (R, T), (E, T), (R, T), ("Well", 0)])
# prism chamber: rounded boxes, closed onto the tube and the eyepiece inside them
N_SUP = 2.8
ANG = [math.radians(15 + 30 * i) for i in range(SEG_BOX)]
sup = lambda c: math.copysign(abs(c) ** (2 / N_SUP), c)
K = 1 / sup(math.cos(math.radians(15)))
circle = lambda x, r, y: [V((x + r * math.cos(a), y, r * math.sin(a))) for a in ANG]
secs = [circle(TUBE_X, 0.0265, CHAMBER[0][0])]
for y, cx, hw, hh, cut in CHAMBER:
    ring = []
    for a in ANG:
        x, z = cx + hw * K * sup(math.cos(a)), hh * K * sup(math.sin(a))
        ring.append(V((x - cut * max(0.0, math.cos(a)) ** 0.5 if math.cos(a) > 0.5 else x, y, z)))
    secs.append(ring)
secs.append(circle(EYE_X, 0.0165, CHAMBER[-1][0]))
body.rings(secs, [(R, 0), (E, T)] + [(R, T)] * 5 + [(E, T), (R, 0)], V((0, -1, 0)))
body.mirror()

# ------------------------------------------------------------------ body, the middle: two arms, shaft, focus knob, cap
for y in (-0.0140, 0.0440):
    W, H, C = 0.0085, 0.0115, 0.004  # half depth, half height, chamfer
    rows = []
    for x, s in ((-0.036, 0.85), (0.0, 1.12), (0.036, 0.85)):
        w, h = W * (1.0 if s < 1 else 1.12), H * s
        rows.append([V((x, y + p, AXIS_Z + q)) for p, q in ((-w, -h + C), (-w, h - C), (-w + C, h), (w - C, h), (w, h - C),
                                                            (w, -h + C), (w - C, -h), (-w + C, -h))])
    for i in range(8):  # sides and chamfers alternate, so one strip at a time
        j = (i + 1) % 8
        n = (rows[1][i] + rows[1][j]) / 2 - V((0, y, AXIS_Z))
        for a, b in zip(rows, rows[1:]):
            vs = [body.bm.verts.new(p) for p in (a[i], a[j], b[j], b[i])]
            f = body.face(vs, "Edge" if i % 2 else "Bridge", T_FINE)
            f.normal_update()
            if f.normal.dot(n) < 0:
                f.normal_flip()
rows = body.lathe([(0.008, -0.030), (0.008, 0.0585), (0.0055, 0.061)], 0, AXIS_Z, 12, [("Bridge", 0), (E, 0)])
body.fan(rows[-1], (0, 0.061, AXIS_Z), "Bridge", 0, V((0, 1, 0)))
y0, y1, r = KNOB
rows = body.lathe([(r - 0.003, y0), (r, y0 + 0.003), (r, y1 - 0.003), (r - 0.003, y1)], 0, AXIS_Z, 16,
                  [(E, 0), ("Knob", T_FINE), (E, 0)])
body.fan(rows[0], (0, y0, AXIS_Z), "Bridge", 0, V((0, -1, 0)))
body.fan(rows[-1], (0, y1, AXIS_Z), "Bridge", 0, V((0, 1, 0)))
y, r = CAP
rows = body.lathe([(r - 0.002, y), (r, y + 0.002), (r, -0.0225)], 0, AXIS_Z, 16, [(E, T_FINE), ("Bridge", T_FINE)])
body.fan(rows[0], (0, y, AXIS_Z), "Bridge", 0, V((0, -1, 0)))
body_ob = body.finish("Binoculars_Body")

# ------------------------------------------------------------------ lenses, their rims buried in the wells' walls
lens = Mesh()
rows = lens.lathe([(0.0348, Y_LENS), (0.020, Y_LENS - 0.003)], TUBE_X, 0, SEG, [("Lens", 0)])
lens.fan(rows[-1], (TUBE_X, Y_LENS - 0.004, 0), "Lens", 0, V((0, -1, 0)))
bmesh.ops.reverse_faces(lens.bm, faces=[f for f in lens.bm.faces if (f.normal_update() or f.normal.y) > 0])
front = set(lens.bm.faces)
ring = [lens.bm.verts.new((EYE_X + 0.0165 * math.cos(a), Y_EYE, 0.0165 * math.sin(a)))
        for a in [math.pi / 2 + 2 * math.pi * i / SEG_EYE for i in range(SEG_EYE)]]
lens.fan(ring, (EYE_X, Y_EYE + 0.0015, 0), "Lens", 0, V((0, 1, 0)))
lens.mirror()
lens_ob = lens.finish("Binoculars_Lenses")
PARTS = [body_ob, lens_ob]

# ------------------------------------------------------------------ decals (numpy masks, projected in the bake)
def mask(name, w, h, inside):
    yy, xx = np.mgrid[0:h, 0:w]
    a = inside((xx + 0.5) / h, (yy + 0.5) / h).astype(np.float32)  # in units of the height
    im = bpy.data.images.new(name, w, h, alpha=False)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(np.dstack([a, a, a, np.ones_like(a)]).ravel())
    im.update()
    return im


LETTERS = {  # strokes in a 0.7 x 1 box
    "S": [(.65, .9, .1, .9), (.1, .9, .1, .52), (.1, .52, .6, .52), (.6, .52, .6, .1), (.6, .1, .05, .1)],
    "C": [(.65, .9, .1, .9), (.1, .9, .1, .1), (.1, .1, .65, .1)],
    "O": [(.1, .9, .6, .9), (.6, .9, .6, .1), (.6, .1, .1, .1), (.1, .1, .1, .9)],
    "U": [(.1, .95, .1, .1), (.1, .1, .6, .1), (.6, .1, .6, .95)],
    "T": [(.0, .9, .7, .9), (.35, .9, .35, .05)],
    "-": [(.12, .5, .5, .5)],
    "X": [(.08, .93, .62, .07), (.62, .93, .08, .07)],
}
WORD, STEP = "SCOUT-X", 0.88


def word(x, y):
    hit = np.zeros(x.shape, bool)
    for n, ch in enumerate(WORD):
        for x0, y0, x1, y1 in LETTERS[ch]:
            px, py, dx, dy = x - (n * STEP + 0.05) - x0, y - y0, x1 - x0, y1 - y0
            t = np.clip((px * dx + py * dy) / (dx * dx + dy * dy), 0, 1)
            hit |= np.maximum(abs(px - t * dx), abs(py - t * dy)) < 0.098
    return hit


def eye(x, y):  # a round badge: ring, an eye's almond, pupil
    x, y = x * 2 - 1, y * 2 - 1
    rr = np.hypot(x, y)
    lid = (np.hypot(x, y + 0.55) < 0.98) & (np.hypot(x, y - 0.55) < 0.98)
    inner = (np.hypot(x, y + 0.55) < 0.84) & (np.hypot(x, y - 0.55) < 0.84)
    return ((rr > 0.82) & (rr < 1)) | (lid & ~inner) | ((rr < 0.22) & ~(np.hypot(x - .07, y - .08) < 0.06))


W_WORD = len(WORD) * STEP
MASKS = {"word": mask("word", int(128 * W_WORD), 128, word), "eye": mask("eye", 256, 256, eye)}


# ------------------------------------------------------------------ bake materials (world-space procedural paint)
def bake_mat(role):
    base, shadow, glint = ROLES[role]
    m = bpy.data.materials.new("bake_" + role)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    N.clear()
    out, emit, geo = (N.new("ShaderNode" + k) for k in ("OutputMaterial", "Emission", "NewGeometry"))
    L.new(emit.outputs[0], out.inputs[0])

    def sep(sock):
        s = N.new("ShaderNodeSeparateXYZ")
        L.new(sock, s.inputs[0])
        return s.outputs

    def op(o, a, b=None):
        n = N.new("ShaderNodeMath")
        n.operation = o
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            elif v is not None:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    add, sub, mul = (lambda a, b: op("ADD", a, b)), (lambda a, b: op("SUBTRACT", a, b)), (lambda a, b: op("MULTIPLY", a, b))
    gt, lt = (lambda a, b: op("GREATER_THAN", a, b)), (lambda a, b: op("LESS_THAN", a, b))

    def AND(*ms):
        r = ms[0]
        for x in ms[1:]:
            r = mul(r, x)
        return r

    OR = lambda a, b: op("MAXIMUM", a, b)
    band = lambda v, lo, hi: AND(gt(v, lo), lt(v, hi))
    hyp = lambda a, b: op("SQRT", add(mul(a, a), mul(b, b)))

    def mix(fac, a, b):
        n = N.new("ShaderNodeMix")
        n.data_type = "RGBA"
        L.new(fac, n.inputs["Factor"])
        for sock, v in ((n.inputs[6], a), (n.inputs[7], b)):
            if isinstance(v, str):
                sock.default_value = lin(v)
            else:
                L.new(v, sock)
        return n.outputs[2]

    def decal(name, u, v):
        c, t = N.new("ShaderNodeCombineXYZ"), N.new("ShaderNodeTexImage")
        t.image, t.extension, t.interpolation = MASKS[name], "CLIP", "Linear"
        L.new(u, c.inputs[0])
        L.new(v, c.inputs[1])
        L.new(c.outputs[0], t.inputs[0])
        return gt(sep(t.outputs["Color"])[0], 0.5)

    X, Y, Z = sep(geo.outputs["Position"])
    NX, NY, NZ = sep(geo.outputs["True Normal"])
    SX, SY, SZ = sep(geo.outputs["Normal"])
    dot_s = lambda x, y, z: add(add(mul(SX, x), mul(SY, y)), mul(SZ, z))
    col = mix(op("MULTIPLY", 0.0, 0.0), base, base)
    if role == "Lens":
        side, isfront = op("SIGN", X), lt(Y, 0.0)
        ax = add(mul(isfront, TUBE_X), mul(sub(1.0, isfront), EYE_X))
        rad = add(mul(isfront, 0.0335), mul(sub(1.0, isfront), 0.0155))
        # u runs to the viewer's right at both ends, so the glints slant the same way
        u = op("DIVIDE", mul(sub(X, mul(side, ax)), sub(mul(isfront, 2.0), 1.0)), rad)
        v = op("DIVIDE", Z, rad)
        rr = hyp(u, v)
        tone = add(v, mul(u, -0.25))
        for at, c in ((-0.52, "#3A2FA8"), (-0.18, "#2E55D6"), (0.16, "#2390E6"), (0.48, glint)):
            col = mix(gt(tone, at), col, c)
        # deeper crescent low down, as a curved glass has
        col = mix(gt(hyp(add(u, 0.14), sub(v, 0.24)), 0.98), col, shadow)
        d = add(u, mul(v, -0.62))
        col = mix(AND(band(d, -0.62, -0.26), lt(rr, 0.74)), col, "#FFFFFF")
        col = mix(AND(band(d, -0.16, -0.04), lt(rr, 0.74)), col, "#BFF1FF")
        col = mix(gt(rr, 0.86), col, "#0D0A2C")
        L.new(col, emit.inputs["Color"])
        return m

    # hard cel shadow: AO through a constant ramp, the side away from the key light, undersides
    ao = N.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.016
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[1].position = 0.52
    L.new(ao.outputs["AO"], ramp.inputs[0])
    key = dot_s(0.40, -0.25, 0.88)
    lit = AND(ramp.outputs[0], gt(key, -0.42))
    shade = sub(1.0, lit)
    col = mix(shade, base, shadow)
    hatch = gt(op("SINE", mul(add(add(X, Z), Y), 1500.0)), 0.80)
    if role != "Well":
        col = mix(AND(shade, hatch, gt(key, -0.85)), col, INK)

    if role == "Rubber":
        ring = lt(Y, -0.080)  # the objective's rim
        cup = gt(Y, 0.060)
        box = AND(gt(Y, -0.0225), lt(Y, 0.054), gt(op("ABSOLUTE", X), 0.012))
        # long sharp glints on the top shoulder of every round form
        s = dot_s(0.45, 0.0, 0.89)
        col = mix(AND(lit, band(s, 0.955, 0.988), sub(1.0, box)), col, glint)
        s2 = dot_s(-0.62, 0.0, 0.78)
        col = mix(AND(lit, band(s2, 0.975, 0.992), sub(1.0, box)), col, "#39414F")
        # the chambers' flat tops: two slanted gloss strokes on the right one (the left one has the word)
        d = add(Y, mul(X, 0.55))
        gloss = AND(box, gt(NZ, 0.8), lt(X, -0.055), gt(X, -0.094), lt(op("ABSOLUTE", sub(Y, 0.0115)), 0.0215))
        col = mix(AND(gloss, OR(band(d, -0.0360, -0.0270), band(d, -0.0240, -0.0210))), col, glint)
        # finger grooves: slanted strokes in each, a light edge on the ridge between them
        side = mul(SX, op("SIGN", X))
        strokes = gt(op("SINE", mul(add(Y, mul(Z, 0.30)), 1570.0)), 0.35)
        in_groove = OR(band(Y, -0.0045, 0.0095), band(Y, 0.0235, 0.0380))
        col = mix(AND(box, gt(mul(X, op("SIGN", X)), 0.085), lt(op("ABSOLUTE", NZ), 0.6), in_groove, strokes,
                      lt(op("ABSOLUTE", Z), 0.019)), col, INK)
        col = mix(AND(box, gt(side, 0.6), band(Y, 0.0135, 0.0195), lt(op("ABSOLUTE", Z), 0.022)), col, glint)
        # ink where segments meet: round the rim, round the tube at the chamber, round the cup
        for at in (-0.0965, -0.0885):
            col = mix(AND(ring, lt(op("ABSOLUTE", sub(Y, at)), 0.0007), lt(op("ABSOLUTE", NY), 0.5)), col, INK)
        col = mix(AND(lt(op("ABSOLUTE", add(Y, 0.0285)), 0.0009)), col, INK)
        for at in (0.077, 0.083, 0.089):  # the eyecup's rubber folds
            col = mix(AND(cup, lt(op("ABSOLUTE", sub(Y, at)), 0.0010), lt(op("ABSOLUTE", NY), 0.5)), col, INK)
        # silver trim at the rear bend
        trim = op("ABSOLUTE", sub(Y, 0.0415))
        col = mix(AND(box, lt(trim, 0.0026)), col, INK)
        col = mix(AND(box, lt(trim, 0.0016)), col, "#D3DAE4")
        # the word on top of the left (+X) chamber, read from outside
        h = 0.0085
        w = h * W_WORD
        hit = decal("word", op("DIVIDE", sub(Y, 0.0115 - w / 2), w), op("DIVIDE", sub(0.0695 + h / 2, X), h))
        col = mix(AND(hit, gt(NZ, 0.6), gt(X, 0.0), box), col, "#EEF2F7")
    elif role == "Knob":
        ang = op("ARCTAN2", X, sub(Z, AXIS_Z))
        rib = op("FRACT", op("DIVIDE", add(ang, 4.0), 2 * math.pi / 20))
        col = mix(gt(rib, 0.48), col, INK)
        col = mix(AND(band(rib, 0.0, 0.13), lit), col, glint)
    elif role == "Edge":
        col = mix(AND(lit, gt(key, 0.80)), col, glint)
    elif role == "Bridge":
        s = dot_s(0.30, 0.0, 0.95)
        col = mix(AND(lit, gt(s, 0.93), band(op("FRACT", mul(add(X, Y), 42.0)), 0.0, 0.16)), col, glint)
        rr = hyp(X, sub(Z, AXIS_Z))
        facing = AND(lt(NY, -0.9), lt(Y, CAP[0] + 0.0005))
        col = mix(facing, col, "#1C212A")
        e = 0.0107
        hit = decal("eye", op("DIVIDE", add(X, e), 2 * e), op("DIVIDE", add(sub(Z, AXIS_Z), e), 2 * e))
        col = mix(AND(facing, hit), col, "#F4F7FA")
    elif role == "Well":
        col = mix(band(Y, -0.0985, -0.0955), col, "#39414F")  # one light ring inside each tube
    # ink along hard edges: Bevel-node normal against the true one
    bev = N.new("ShaderNodeBevel")
    bev.samples = 8
    bev.inputs["Radius"].default_value = 0.0008 if role == "Edge" else 0.0011
    dn = N.new("ShaderNodeVectorMath")
    dn.operation = "DOT_PRODUCT"
    L.new(bev.outputs[0], dn.inputs[0])
    L.new(geo.outputs["True Normal"], dn.inputs[1])
    edge = lt(dn.outputs["Value"], 0.93)
    if role == "Rubber":  # not on the grooves' soft folds: it blots there
        edge = AND(edge, sub(1.0, AND(band(Y, -0.0165, 0.0475), gt(op("ABSOLUTE", X), 0.080))))
    col = mix(edge, col, INK)
    L.new(col, emit.inputs["Color"])
    return m


# ------------------------------------------------------------------ UV: one 1024 atlas for body and lenses
mats = [bake_mat(r) for r in ROLES]
for ob in PARTS:
    for m in mats:
        ob.data.materials.append(m)
    ob.data.set_sharp_from_angle(angle=math.radians(40))
lens_ob.data.set_sharp_from_angle(angle=math.pi)

bpy.ops.object.select_all(action="DESELECT")
for ob in PARTS:
    ob.select_set(True)
bpy.context.view_layer.objects.active = body_ob
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.01, scale_to_bounds=False)
bpy.ops.object.mode_set(mode="OBJECT")


def grow(ob, pick, k):
    """Denser texels for the faces `pick` chooses, each flat patch about its own middle."""
    uv, groups = ob.data.uv_layers.active.data, {}
    for p in ob.data.polygons:
        key = pick(p)
        if key is not None:
            groups.setdefault(key, []).extend(p.loop_indices)
    for loops in groups.values():
        mid = sum((uv[i].uv for i in loops), V((0, 0))) / len(loops)
        for i in loops:
            uv[i].uv = mid + (uv[i].uv - mid) * k


grow(body_ob, lambda p: "cap" if p.normal.y < -0.9 and p.center.y < CAP[0] + 5e-4 and p.center.y > CAP[0] - 5e-4
     and abs(p.center.x) < 0.02 else None, 2.6)
grow(lens_ob, lambda p: (p.center.x > 0, "rear") if p.center.y > 0 else None, 1.6)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.pack_islands(margin=0.01, margin_method="FRACTION", rotate=True)
bpy.ops.object.mode_set(mode="OBJECT")
for ob in PARTS:  # the top right corner is kept for a flat ink patch: the outline's texel when all is one mesh (export_textured.py)
    for d in ob.data.uv_layers.active.data:
        d.uv *= 0.972

img = bpy.data.images.new("Binoculars_Albedo_1024", RES, RES, alpha=False)
for m in mats:
    t = m.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = img
    m.node_tree.nodes.active = t
sc.render.engine = "CYCLES"
sc.cycles.samples, sc.cycles.device = 64, "CPU"
sc.render.bake.margin, sc.render.bake.use_clear = 8, True
bpy.ops.object.bake(type="EMIT")
px = np.array(img.pixels[:]).reshape(RES, RES, 4)
px[-16:, -16:, :3] = [int(INK[i:i + 2], 16) / 255 for i in (1, 3, 5)]
img.pixels[:] = px.ravel()
img.filepath_raw, img.file_format = ALBEDO, "PNG"
img.save()


def flat_mat(name, image=None):
    m = bpy.data.materials.new(name)
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = 1.0, 0.0
    m.diffuse_color = lin(INK)
    bsdf.inputs["Base Color"].default_value = lin(INK)
    if image:
        tex = m.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = image
        m.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return m


albedo = flat_mat("Binoculars_Albedo", img)
for ob in PARTS:
    ob.data.materials.clear()
    ob.data.materials.append(albedo)
    ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))

# ------------------------------------------------------------------ the outline: the flagged faces, pushed out, inside out
bm = bmesh.new()
bm.from_mesh(body_ob.data)
shell = bm.faces.layers.int["Shell"]
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[shell] == 0], context="FACES")
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bm.normal_update()
# the outline skips the grooves (the pool's does too); the ridge stays, or it would come through
for y in (CHAMBER[2][0], CHAMBER[3][0], CHAMBER[5][0]):
    loop = [e for e in bm.edges if all(abs(v.co.y - y) < 1e-5 and abs(v.co.x) > 0.01 for v in e.verts)]
    assert len(loop) == 2 * SEG_BOX, (y, len(loop))
    bmesh.ops.dissolve_edges(bm, edges=loop, use_verts=True)
bm.normal_update()
push = {v: sum((f.normal * f.calc_area() for f in v.link_faces), V()).normalized()
        * max(f[shell] for f in v.link_faces) / 10000 for v in bm.verts}
# where the skin ends at a rim, a chamber's shoulder or the cap it stays on the body: no slit to see daylight through
shut = [-0.105, 0.105, CHAMBER[0][0], CHAMBER[-1][0], CAP[0]]
shut = {v for v in bm.verts if v.is_boundary and any(abs(v.co.y - y) < 1e-5 for y in shut)}
for v, d in push.items():
    if v not in shut:
        v.co += d
bmesh.ops.reverse_faces(bm, faces=bm.faces)
uv = bm.loops.layers.uv.active
for f in bm.faces:
    f.smooth, f.material_index = False, 0
    for loop in f.loops:
        loop[uv].uv = (0.993, 0.993)
me = bpy.data.meshes.new("Binoculars_Outline")
bm.to_mesh(me)
bm.free()
me.materials.append(flat_mat("Mat_Comic_Outline"))
hull_ob = bpy.data.objects.new("Binoculars_Outline", me)
coll.objects.link(hull_ob)
ALL = PARTS + [hull_ob]
for ob in ALL:
    for name in ("Shell",):
        if name in ob.data.attributes:
            ob.data.attributes.remove(ob.data.attributes[name])


# ------------------------------------------------------------------ checks
def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def box(ob):
    c = np.array([tuple(ob.matrix_world @ v.co) for v in ob.data.vertices])
    return c.min(0), c.max(0)


def check():
    base, hull = tris(body_ob) + tris(lens_ob), tris(hull_ob)
    print("tris", {o.name: tris(o) for o in ALL}, "base", base, "with outline", base + hull)
    assert 800 <= base <= 1800 and base + hull <= 2800, "triangle budget"
    lo, hi = box(body_ob)
    print("size", np.round(hi - lo, 4), "m =", np.round((hi - lo) / STUD, 2), "studs")
    assert np.allclose(hi - lo, (0.24, 0.21, 0.085), atol=0.001), hi - lo
    assert np.allclose(lo + hi, 0, atol=2e-4), "the body's box is not centred on the origin"
    for ob in ALL:
        assert ob.location.length < 1e-9 and (ob.scale - V((1, 1, 1))).length < 1e-9 and not any(ob.rotation_euler), ob.name
        assert not ob.modifiers and all(len(p.vertices) <= 4 for p in ob.data.polygons), f"{ob.name}: n-gon"
        assert all(p.area > 1e-9 for p in ob.data.polygons), f"{ob.name}: sliver"
        b = bmesh.new()
        b.from_mesh(ob.data)
        assert all(len(e.link_faces) in (1, 2) and (len(e.link_faces) < 2 or e.is_contiguous) for e in b.edges), f"{ob.name}: normals"
        n = len(b.verts)
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6)
        assert len(b.verts) == n or ob is body_ob, f"{ob.name}: double vertices"
        # each connected piece faces out (the outline: in)
        todo = set(b.faces)
        while todo:
            isle, stack = [], [todo.pop()]
            while stack:
                f = stack.pop()
                isle.append(f)
                for e in f.edges:
                    for g in e.link_faces:
                        if g in todo:
                            todo.remove(g)
                            stack.append(g)
            mid = sum((f.calc_center_median() for f in isle), V()) / len(isle)
            flux = sum((f.calc_center_median() - mid).dot(f.normal) * f.calc_area() for f in isle)
            if len(isle) > 4 and ob is not lens_ob:
                assert (flux > 0) == (ob is not hull_ob), f"{ob.name}: a piece is inside out ({len(isle)} faces, {flux})"
        b.free()
        if ob is not hull_ob:
            assert all(-1e-6 <= c <= 1 + 1e-6 for d in ob.data.uv_layers.active.data for c in d.uv), "UV outside"
    # Porro: objectives wider apart than eyepieces; lenses sit back in their tubes and face out
    assert TUBE_X > EYE_X + 0.02
    for p in lens_ob.data.polygons:
        assert p.normal.y * p.center.y > 0, "lens facing in"
    llo, lhi = box(lens_ob)
    assert llo[1] > lo[1] + 0.010 and lhi[1] < hi[1] - 0.005, "lenses not recessed"
    for p in hull_ob.data.polygons:  # nothing black in front of the glass
        c = p.center
        assert not (c.y < Y_LENS and math.hypot(abs(c.x) - TUBE_X, c.z) < R_HOLE) and \
            not (c.y > Y_EYE and math.hypot(abs(c.x) - EYE_X, c.z) < R_EYE), "outline in a well"
    # the knob turns freely: hull and all, it clears the chambers
    near = min(math.hypot(v.co.x, v.co.z - AXIS_Z) for v in body_ob.data.vertices
               if KNOB[0] < v.co.y < KNOB[1] and abs(v.co.x) > KNOB[2] + 1e-4)
    print(f"knob clears the chambers' corners by {1000 * (near - KNOB[2]):.1f} mm")
    # dark, but not black: the mean of the painted body, and how little of it is ink
    a = np.empty(RES * RES * 4, np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(-1, 4)[:, :3]
    used = a[a.sum(1) > 1e-4]
    assert 0.015 < used.mean() < 0.6 and (used.max(1) < 0.02).mean() < 0.02, "the body reads as black"
    print(f"atlas used {100 * len(used) / len(a):.0f} %, pure black in use: {(used.max(1) < 0.02).mean():.3f}")
    c = (llo + lhi) / 2
    print("Roblox offsets from Binoculars_Body, studs (x, y, z): lenses", np.round([-c[0] / STUD, c[2] / STUD, c[1] / STUD], 3))
    c = sum(box(hull_ob)) / 2
    print("   outline", np.round([-c[0] / STUD, c[2] / STUD, c[1] / STUD], 3))


check()

# ------------------------------------------------------------------ export, in studs (as assets/helipad, assets/pool)
bpy.ops.object.select_all(action="DESELECT")
for ob in ALL:
    ob.select_set(True)
FBX = os.path.join(HERE, "Binoculars.fbx")
sc.unit_settings.scale_length = 0.01
bpy.ops.export_scene.fbx(
    filepath=FBX, use_selection=True, object_types={"MESH"}, global_scale=1 / STUD, apply_scale_options="FBX_SCALE_UNITS",
    bake_space_transform=True, mesh_smooth_type="EDGE", use_triangles=True, path_mode="COPY", embed_textures=True,
    add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")
before = set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=FBX)
sc.unit_settings.scale_length = 1.0
new = [o for o in bpy.data.objects if o not in before]
bpy.context.view_layer.update()
got = {o.name.split(".")[0]: o for o in new}
assert set(got) == {o.name for o in ALL}, got
for ob in ALL:
    assert tris(got[ob.name]) == tris(ob), f"{ob.name}: triangles changed in the FBX"
    for a, b in zip(box(ob), box(got[ob.name])):
        assert np.allclose(a / STUD, b, atol=0.01), (ob.name, a / STUD, b)
assert open(FBX, "rb").read().count(b"\x89PNG\r\n\x1a\n") == 1, "texture embedded once"
print("CHECKS PASS, FBX ok", {k: tris(o) for k, o in got.items()})
for o in new:
    bpy.data.objects.remove(o)
for ob in (lens_ob, hull_ob):
    ob.parent = body_ob  # one weapon for export_textured.py
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "binoculars.blend"))


# ------------------------------------------------------------------ previews (workbench, culled backfaces)
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light, sh.color_type, sh.show_backface_culling = "FLAT", "TEXTURE", True
sh.background_type, sh.background_color = "VIEWPORT", (0.62, 0.66, 0.72)
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = 1400, 1000
for name, loc, ortho in (("34", (0.30, -0.42, 0.26), None), ("back", (-0.24, 0.42, 0.28), None), ("front", (0, -1, 0), 0.30),
                         ("top", (0, 0.0001, 1), 0.33), ("side", (1, 0, 0), 0.30), ("rear", (0, 1, 0), 0.30),
                         ("word", (0.30, 0.02, 0.36), None), ("far", (1.2, -1.7, 1.0), None)):
    cd = bpy.data.cameras.new(name)
    if ortho:
        cd.type, cd.ortho_scale = "ORTHO", ortho
    cam = bpy.data.objects.new(name, cd)
    sc.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (-V(loc)).to_track_quat("-Z", "Y").to_euler()
    if name == "top":  # seen from above, the eyepieces at the bottom: what the player would look down on
        cam.rotation_euler = Matrix(((-1, 0, 0), (0, -1, 0), (0, 0, 1))).to_euler()
    sc.camera = cam
    sc.render.filepath = os.path.join(HERE, f"preview_{name}.png")
    bpy.ops.render.render(write_still=True)
