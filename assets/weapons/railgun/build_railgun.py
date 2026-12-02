# White + neon pink comic coilgun, game-ready for Roblox. Rebuilds the whole scene, bakes the albedo,
# checks the mesh and exports. Headless:
#   blender -b --factory-startup --python assets/weapons/railgun/build_railgun.py
# Metres. Muzzle -Y, up +Z, origin = centre of the pistol grip (Tool.Handle). 1 stud = 0.28 m.
# Out (next to this file): railgun.blend, Railgun.fbx, Railgun_Albedo_1024.png, preview_*.png.
import math
import os
from itertools import product

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
V = Vector
RES = 1024
HULL_T = 0.005  # inverted hull thickness (m)
INK_UV = (0.993, 0.993)  # hull faces sample this corner of the atlas, painted #050505


def lin(h):
    h = h.lstrip("#")
    f = lambda c: (c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.0,)


# role -> (base, cel shadow) ; roles are the bake materials
ROLES = {
    "White": ("#EDF1F7", "#B8C3D1"),
    "Graphite": ("#474E59", "#2F343C"),
    "GraphiteDark": ("#262A30", "#16181C"),
    "Pink": ("#FF2E93", "#B81465"),
}
NEON = "#FF1E8E"

# ------------------------------------------------------------------ reset
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for blocks in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.cameras, bpy.data.lights):
    for b in list(blocks):
        blocks.remove(b)
sc = bpy.context.scene

CUBE = [[(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)], [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)],
        [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)],
        [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)], [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]]


class Part:
    """One object's mesh: parts carry a role (material index) and a Shell flag (gets the outline)."""

    def __init__(self, roles):
        self.roles = roles
        self.bm = bmesh.new()
        self.shell = self.bm.faces.layers.int.new("Shell")

    def _add(self, make, role, bevel, shell):
        before = set(self.bm.faces)
        make()
        faces = [f for f in self.bm.faces if f not in before]
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        if bevel:
            edges = list({e for f in faces for e in f.edges})
            bmesh.ops.bevel(self.bm, geom=edges, offset=bevel, offset_type="OFFSET", segments=1,
                            profile=0.5, affect="EDGES", clamp_overlap=True)
            faces = [f for f in self.bm.faces if f not in before]
        for f in faces:
            f.material_index = self.roles.index(role)
            f[self.shell] = shell
            f.smooth = True

    def hexa(self, c, role, bevel=0.004, shell=1):
        """c[(ix, iy, iz)] -> point: a deformed box."""
        def make():
            vs = {k: self.bm.verts.new(c[k]) for k in c}
            for q in CUBE:
                self.bm.faces.new([vs[k] for k in q])
        self._add(make, role, bevel, shell)

    def box(self, lo, hi, role, bevel=0.004, shell=1):
        self.hexa({k: V([(lo, hi)[k[i]][i] for i in range(3)]) for k in product((0, 1), repeat=3)},
                  role, bevel, shell)

    def beam(self, p0, p1, w, h, role, bevel=0.003, shell=0):
        """Square bar from p0 to p1, w across X, h in the other direction."""
        p0, p1 = V(p0), V(p1)
        d = (p1 - p0).normalized()
        u = V((1, 0, 0))
        n = d.cross(u).normalized()
        c = {}
        for ix, iy, iz in product((0, 1), repeat=3):
            c[(ix, iy, iz)] = (p0, p1)[iy] + u * (ix - 0.5) * w + n * (iz - 0.5) * h
        self.hexa(c, role, bevel, shell)

    def cyl(self, centre, length, r, role, seg=12, caps=True, shell=0):
        """Cylinder along Y."""
        def make():
            m = Matrix.Translation(V(centre)) @ Matrix.Rotation(math.pi / 2, 4, "X")
            ret = bmesh.ops.create_cone(self.bm, cap_ends=caps, cap_tris=True, segments=seg,
                                        radius1=r, radius2=r, depth=length, matrix=m)
            if not caps:
                return ret
        self._add(make, role, 0, shell)

    def finish(self, name, origin=(0, 0, 0)):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-6)
        bmesh.ops.translate(self.bm, verts=self.bm.verts, vec=-V(origin))
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        ob = bpy.data.objects.new(name, me)
        ob.location = origin
        sc.collection.objects.link(ob)
        return ob


# ------------------------------------------------------------------ geometry
ZB = 0.07  # bottom of receiver / barrel
LR = (ZB, ZB + 0.045)  # lower rail z
UR = (ZB + 0.105, ZB + 0.155)  # upper rail z; the slot is between
SLOT_Z = (LR[1] + UR[0]) / 2
MUZZLE_Y = -0.72
W = 0.04  # barrel half width

body = Part(["White", "Graphite", "GraphiteDark", "Pink"])
# split barrel: two rails, chunky muzzle blocks, a step-down near the receiver
body.box((-W, -0.64, LR[0]), (W, -0.10, LR[1]), "White")
body.box((-W, -0.64, UR[0]), (W, -0.10, UR[1]), "White")
body.box((-0.048, MUZZLE_Y, LR[0] - 0.01), (0.048, -0.64, LR[1] + 0.003), "White", 0.006)
body.box((-0.048, MUZZLE_Y, UR[0] - 0.003), (0.048, -0.64, UR[1] + 0.01), "White", 0.006)
body.box((-0.03, -0.60, UR[1]), (0.03, -0.24, UR[1] + 0.012), "Graphite", 0.003)  # top spine
body.box((-0.03, -0.56, LR[0] - 0.012), (0.03, -0.20, LR[0]), "Graphite", 0.003)  # under spine
# receiver: top and bottom blocks, front and rear bulkheads; the side window shows the core cylinder
RY = (-0.10, 0.20)
WIN = (-0.03, 0.13)
body.box((-0.048, RY[0], UR[0] - 0.005), (0.048, RY[1], 0.245), "White", 0.006)
body.box((-0.048, RY[0], ZB), (0.048, RY[1], LR[1] + 0.005), "White", 0.006)
body.box((-0.048, RY[0], LR[1]), (0.048, WIN[0], UR[0]), "White", 0.004)
body.box((-0.048, WIN[1], LR[1]), (0.048, RY[1], UR[0]), "White", 0.004)
body.cyl((0, sum(WIN) / 2, SLOT_Z), WIN[1] - WIN[0] + 0.01, 0.034, "GraphiteDark", seg=10)
for x in (-0.043, 0.043):  # the X truss over each window
    body.beam((x, WIN[0] + 0.004, LR[1] + 0.004), (x, WIN[1] - 0.004, UR[0] - 0.004), 0.008, 0.012, "Graphite")
    body.beam((x, WIN[0] + 0.004, UR[0] - 0.004), (x, WIN[1] - 0.004, LR[1] + 0.004), 0.008, 0.012, "Graphite")
for sx in (-1, 1):  # raised frame round each window, raised panels on the rail sides
    x0, x1 = sorted((sx * 0.046, sx * 0.053))
    for lo, hi in (((WIN[0] - 0.008, LR[1]), (WIN[0], UR[0])), ((WIN[1], LR[1]), (WIN[1] + 0.008, UR[0])),
                   ((WIN[0], LR[1]), (WIN[1], LR[1] + 0.007)), ((WIN[0], UR[0] - 0.007), (WIN[1], UR[0]))):
        body.box((x0, lo[0], lo[1]), (x1, hi[0], hi[1]), "Graphite", 0.002, shell=0)
    x0, x1 = sorted((sx * 0.038, sx * 0.046))
    for z0, z1 in ((LR[0] + 0.008, LR[1] - 0.008), (UR[0] + 0.008, UR[1] - 0.008)):
        body.box((x0, -0.58, z0), (x1, -0.22, z1), "White", 0.003, shell=0)
body.box((-0.012, -0.70, UR[1] + 0.01), (0.012, -0.665, UR[1] + 0.028), "GraphiteDark", 0.003)  # front sight
body.box((-0.03, 0.17, 0.245), (0.03, 0.205, 0.265), "Graphite", 0.004)  # rear sight / emitter fin
body.box((-0.044, RY[1] - 0.002, LR[1] + 0.01), (0.044, RY[1] + 0.008, UR[0] - 0.01), "GraphiteDark", 0.003)  # rear cap
body.box((0.046, -0.13, ZB + 0.012), (0.054, -0.112, ZB + 0.03), "Pink", 0.002, shell=0)  # mag release
# charge indicator frame on top (the glowing strip is in the core)
body.box((-0.02, -0.06, 0.245), (0.02, 0.15, 0.252), "GraphiteDark", 0.002)
# coil collars in the slot (outer housings, graphite); the pink windings between them are the core
COIL_Y = [-0.62 + i * (0.44 / 8) for i in range(9)]
for y in COIL_Y:
    body.cyl((0, y, SLOT_Z), 0.012, 0.029, "Graphite", seg=12, shell=1)
# magazine well collar
body.box((-0.04, -0.262, ZB - 0.012), (0.04, -0.138, ZB), "Graphite", 0.003)
# pistol grip, raked, centred on the origin
body.hexa({(ix, iy, iz): V(((-0.04, 0.04)[ix], ((-0.015, 0.055), (-0.055, 0.015))[iz][iy], (-0.07, ZB)[iz]))
           for ix, iy, iz in product((0, 1), repeat=3)}, "Graphite", 0.006)
# trigger guard
body.box((-0.012, -0.135, -0.005), (0.012, -0.03, 0.008), "GraphiteDark", 0.003)
body.box((-0.012, -0.135, -0.005), (0.012, -0.122, ZB), "GraphiteDark", 0.003)
# skeleton stock: top bar, bottom bar (from the grip heel: the thumbhole), rear block, butt plate
body.beam((0, RY[1] - 0.01, 0.215), (0, 0.39, 0.19), 0.05, 0.035, "White", 0.005, shell=1)
body.beam((0, 0.04, -0.055), (0, 0.39, 0.0), 0.05, 0.03, "White", 0.005, shell=1)
body.hexa({(ix, iy, iz): V(((-0.045, 0.045)[ix], ((0.37, 0.49), (0.36, 0.48))[iz][iy], (-0.04, 0.215)[iz]))
           for ix, iy, iz in product((0, 1), repeat=3)}, "White", 0.007)
body.box((-0.04, 0.48, -0.035), (0.04, 0.50, 0.21), "GraphiteDark", 0.004)
for i in range(3):  # slanted vent ribs on both sides of the block
    z = 0.02 + i * 0.055
    for x0, x1 in ((-0.051, -0.045), (0.045, 0.051)):
        body.hexa({(ix, iy, iz): V(((x0, x1)[ix], (0.39 + 0.03 * iz, 0.45 + 0.03 * iz)[iy], z + iz * 0.03))
                   for ix, iy, iz in product((0, 1), repeat=3)}, "Graphite", 0.002, shell=0)
body_ob = body.finish("Railgun_Body")

mag = Part(["White", "Graphite", "GraphiteDark", "Pink"])
MAG_TOP = V((0, -0.2, ZB - 0.012))
mag.hexa({(ix, iy, iz): V(((-0.034, 0.034)[ix], ((-0.27, -0.165), (-0.255, -0.145))[iz][iy], (-0.055, ZB - 0.012)[iz]))
          for ix, iy, iz in product((0, 1), repeat=3)}, "White", 0.006)
mag.hexa({(ix, iy, iz): V(((-0.037, 0.037)[ix], ((-0.276, -0.162), (-0.274, -0.16))[iz][iy], (-0.068, -0.055)[iz]))
          for ix, iy, iz in product((0, 1), repeat=3)}, "Graphite", 0.004)
mag_ob = mag.finish("Railgun_Magazine", MAG_TOP)

trig = Part(["Graphite"])
trig.hexa({(ix, iy, iz): V(((-0.007, 0.007)[ix], (-0.09 + (0, 0.012)[iy] + (0.015, 0)[iz]), (0.03, ZB)[iz]))
           for ix, iy, iz in product((0, 1), repeat=3)}, "Graphite", 0.002, shell=0)
trig_ob = trig.finish("Railgun_Trigger", (0, -0.084, ZB))

core = Part(["Neon"])
core.cyl((0, (MUZZLE_Y + 0.02 - 0.06) / 2, SLOT_Z), -0.06 - MUZZLE_Y - 0.02, 0.011, "Neon", seg=8, shell=0)
for a, b in zip(COIL_Y, COIL_Y[1:]):  # windings between the collars (no caps: hidden by the collars)
    core.cyl((0, (a + b) / 2, SLOT_Z), b - a - 0.012, 0.023, "Neon", seg=12, caps=False, shell=0)
for x in (-0.031, 0.031):  # energy rails on the inner faces of both rails
    for z0, z1 in ((LR[1], LR[1] + 0.006), (UR[0] - 0.006, UR[0])):
        core.box((x - 0.004, -0.64, z0), (x + 0.004, -0.11, z1), "Neon", 0, 0)
core.box((-0.012, -0.05, 0.252), (0.012, 0.14, 0.257), "Neon", 0, 0)  # charge indicator
core_ob = core.finish("Railgun_Laser_Core")

muzzle = bpy.data.objects.new("Railgun_Muzzle_Ref", None)
muzzle.empty_display_type = "SPHERE"
muzzle.empty_display_size = 0.02
muzzle.location = (0, MUZZLE_Y, SLOT_Z)
sc.collection.objects.link(muzzle)
for ob in (mag_ob, trig_ob, core_ob, muzzle):
    ob.parent = body_ob  # body sits at the world origin, so local = world

# ------------------------------------------------------------------ bake materials
def bake_mat(role):
    base, shadow = ROLES[role]
    m = bpy.data.materials.new("bake_" + role)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    emit = N.new("ShaderNodeEmission")
    L.new(emit.outputs[0], out.inputs[0])
    geo = N.new("ShaderNodeNewGeometry")
    pos = N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Position"], pos.inputs[0])
    nrm = N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["True Normal"], nrm.inputs[0])
    X, Y, Z = pos.outputs
    NX, NY, NZ = nrm.outputs

    def op(o, a, b=None, clamp=False):
        n = N.new("ShaderNodeMath")
        n.operation = o
        n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    def band(v, lo, hi):  # 1 inside lo..hi
        return op("MULTIPLY", op("GREATER_THAN", v, lo), op("LESS_THAN", v, hi))

    def near(v, c, w):
        return op("LESS_THAN", op("ABSOLUTE", op("SUBTRACT", v, c)), w)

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

    def OR(*ms):
        r = ms[0]
        for x in ms[1:]:
            r = op("MAXIMUM", r, x)
        return r

    def AND(*ms):
        r = ms[0]
        for x in ms[1:]:
            r = op("MULTIPLY", r, x)
        return r

    # cel shadow: hard AO (ColorRamp constant) + undersides
    ao = N.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.035
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[1].position = 0.62
    L.new(ao.outputs["AO"], ramp.inputs[0])
    lit = op("MULTIPLY", ramp.outputs[0], op("GREATER_THAN", NZ, -0.35))
    shade = op("SUBTRACT", 1.0, lit)
    col = mix(shade, base, shadow)
    # hatching inside the shadow on the white shell
    if role == "White":
        hatch = op("GREATER_THAN", op("SINE", op("MULTIPLY", op("ADD", Y, Z), 520.0)), 0.82)
        col = mix(op("MULTIPLY", shade, hatch), col, "#9AA6B6")
    # highlight on up-facing bevels (normal ~45 deg up) = sharp comic glint
    glint = AND(band(NZ, 0.45, 0.92), op("LESS_THAN", ramp.outputs[0], 2.0))
    col = mix(op("MULTIPLY", glint, lit), col, "#FFFFFF")

    side = op("GREATER_THAN", op("ABSOLUTE", NX), 0.9)
    on_barrel = band(Y, -0.64, -0.10)
    if role == "White":
        # pink accents: two slanted stripes behind the muzzle blocks, a cross band near the receiver,
        # one on the magazine, one round the stock block
        slant = op("ADD", Y, op("MULTIPLY", op("SUBTRACT", Z, SLOT_Z), 0.6))
        pink = OR(AND(on_barrel, OR(near(slant, -0.595, 0.008), near(slant, -0.57, 0.004))),
                  AND(on_barrel, near(Y, -0.17, 0.008)),
                  AND(band(Y, -0.29, -0.13), near(Z, -0.035, 0.007)),
                  AND(band(Y, 0.35, 0.50), near(Z, 0.16, 0.008)))
        col = mix(pink, col, mix(shade, "#FF2E93", "#B81465"))
        # ink: panel lines across rails / receiver / stock
        lines = OR(*[near(Y, y, 0.0014) for y in (-0.47, -0.31, -0.03, 0.13, 0.30)],
                   AND(band(Y, -0.10, 0.20), side, near(Z, UR[1] + 0.035, 0.0014)),
                   AND(band(Y, 0.37, 0.49), side, near(Z, 0.08, 0.0014)))
        # bolts: rows along the rail sides, each a black dot with a grey drop shadow
        bolts = 0.0
        drop = 0.0
        pitch = 0.04
        u = op("SUBTRACT", op("FRACT", op("DIVIDE", Y, pitch)), 0.5)
        for zc in (sum(LR) / 2, sum(UR) / 2):
            for k, (dy, dz) in enumerate(((0, 0), (0.06, -0.12))):
                du = op("ADD", op("MULTIPLY", u, pitch), dy * 0.04)
                dv = op("ADD", op("SUBTRACT", Z, zc), dz * 0.04)
                d = op("SQRT", op("ADD", op("MULTIPLY", du, du), op("MULTIPLY", dv, dv)))
                dot = AND(side, band(Y, -0.62, -0.12), op("LESS_THAN", d, 0.0042))
                if k:
                    drop = OR(drop, dot) if drop else dot
                else:
                    bolts = OR(bolts, dot) if bolts else dot
        col = mix(drop, col, "#8E99A8")
        col = mix(OR(lines, bolts), col, "#050505")
    if role in ("White", "GraphiteDark"):
        # horizontal vent slots on the back of the stock
        back = AND(op("GREATER_THAN", NY, 0.9), op("GREATER_THAN", Y, 0.47))
        slots = AND(back, band(Z, 0.0, 0.18), op("GREATER_THAN", op("FRACT", op("DIVIDE", Z, 0.03)), 0.6),
                    op("LESS_THAN", op("ABSOLUTE", X), 0.028))
        col = mix(slots, col, "#050505")
    if role == "Graphite":
        # ink grooves on the grip, darker vent lines
        grooves = AND(side, band(Z, -0.06, 0.05), op("GREATER_THAN", op("FRACT", op("DIVIDE", Z, 0.018)), 0.82),
                      band(Y, -0.06, 0.06))
        col = mix(grooves, col, "#050505")
    # ink on every hard edge: shading normal from the Bevel node vs the true normal
    bev = N.new("ShaderNodeBevel")
    bev.samples = 8
    bev.inputs["Radius"].default_value = 0.0025
    dotn = N.new("ShaderNodeVectorMath")
    dotn.operation = "DOT_PRODUCT"
    L.new(bev.outputs[0], dotn.inputs[0])
    L.new(geo.outputs["True Normal"], dotn.inputs[1])
    edge = op("LESS_THAN", dotn.outputs["Value"], 0.93)
    col = mix(edge, col, "#050505")
    L.new(col, emit.inputs["Color"])
    return m


def final_mat(img):
    m = bpy.data.materials.new("Railgun_Albedo")
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Closest"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Metallic"].default_value = 0.0
    return m


def neon_mat():
    m = bpy.data.materials.new("Railgun_Neon")
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = lin(NEON)
    bsdf.inputs["Emission Color"].default_value = lin(NEON)
    bsdf.inputs["Emission Strength"].default_value = 3.0
    m.diffuse_color = lin(NEON)  # viewport / workbench
    return m


# ------------------------------------------------------------------ UV atlas (body + magazine)
textured = [body_ob, mag_ob]
bake_mats = [bake_mat(r) for r in ROLES]
for ob in textured:
    for m in bake_mats:
        ob.data.materials.append(m)
for ob in (body_ob, mag_ob, trig_ob):
    ob.data.set_sharp_from_angle(angle=math.radians(35))
trig_ob.data.materials.append(bake_mats[1])  # its index 0 = Graphite role
core_ob.data.materials.append(neon_mat())

bpy.ops.object.select_all(action="DESELECT")
for ob in textured + [trig_ob]:
    ob.select_set(True)
bpy.context.view_layer.objects.active = body_ob
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004, scale_to_bounds=False)
bpy.ops.uv.pack_islands(margin=0.004, rotate=True)
bpy.ops.object.mode_set(mode="OBJECT")
for ob in textured + [trig_ob]:  # leave the top-right corner free for the ink texel
    for d in ob.data.uv_layers.active.data:
        d.uv = d.uv * 0.975

img = bpy.data.images.new("Railgun_Albedo_1024", RES, RES, alpha=False)
img.colorspace_settings.name = "sRGB"
for m in bake_mats:
    t = m.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = img
    m.node_tree.nodes.active = t

try:
    sc.render.engine = "CYCLES"
except TypeError as e:
    raise SystemExit(f"no Cycles: {e}")
sc.cycles.samples = 64
sc.cycles.device = "CPU"
bk = sc.render.bake
bk.margin = 6
bk.use_clear = True
bpy.ops.object.bake(type="EMIT")

# paint the ink corner, save
px = list(img.pixels)
for yy in range(int(RES * 0.982), RES):
    for xx in range(int(RES * 0.982), RES):
        i = (yy * RES + xx) * 4
        px[i:i + 4] = [lin("#050505")[0]] * 3 + [1.0]
img.pixels = px
img.filepath_raw = os.path.join(HERE, "Railgun_Albedo_1024.png")
img.file_format = "PNG"
img.save()

albedo = final_mat(img)
for ob in textured + [trig_ob]:
    ob.data.materials.clear()
    ob.data.materials.append(albedo)
    for p in ob.data.polygons:
        p.material_index = 0


# ------------------------------------------------------------------ inverted hull
def add_hull(ob, t=HULL_T):
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    shell = bm.faces.layers.int["Shell"]
    uv = bm.loops.layers.uv.active
    src = [f for f in bm.faces if f[shell]]
    bm.normal_update()
    acc = {}  # averaged normal per position: split edges must not crack the shell
    for f in src:
        for v in f.verts:
            k = tuple(round(c, 5) for c in v.co)
            acc[k] = acc.get(k, V()) + f.normal * f.calc_area()
    dup = bmesh.ops.duplicate(bm, geom=src)["geom"]
    faces = [f for f in dup if isinstance(f, bmesh.types.BMFace)]
    for v in (g for g in dup if isinstance(g, bmesh.types.BMVert)):
        n = acc[tuple(round(c, 5) for c in v.co)]
        if n.length > 1e-9:
            v.co += n.normalized() * t
    bmesh.ops.reverse_faces(bm, faces=faces)
    for f in faces:
        f[shell] = 2  # 2 = hull
        f.smooth = False
        for lp in f.loops:
            lp[uv].uv = INK_UV
    bm.to_mesh(me)
    bm.free()
    return len(faces)


hull_tris = {}
for ob in textured:
    before = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    add_hull(ob)
    hull_tris[ob.name] = sum(len(p.vertices) - 2 for p in ob.data.polygons) - before


# ------------------------------------------------------------------ checks
def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def check():
    report = []
    ok = True
    for ob in (body_ob, mag_ob, trig_ob, core_ob):
        me = ob.data
        ngons = sum(len(p.vertices) > 4 for p in me.polygons)
        rot0 = all(abs(a) < 1e-9 for a in ob.rotation_euler) and all(abs(s - 1) < 1e-9 for s in ob.scale)
        # outward normals: every non-hull island must enclose positive volume
        bm = bmesh.new()
        bm.from_mesh(me)
        sh = bm.faces.layers.int.get("Shell")
        vol_base = sum(f.calc_center_median().dot(f.normal) * f.calc_area()
                       for f in bm.faces if not sh or f[sh] != 2)
        vol_hull = sum(f.calc_center_median().dot(f.normal) * f.calc_area()
                       for f in bm.faces if sh and f[sh] == 2)
        bm.free()
        report.append(f"{ob.name}: {tris(ob)} tris, ngons={ngons}, rot0/scale1={rot0}, "
                      f"base flux={vol_base:+.4f} hull flux={vol_hull:+.4f}")
        ok &= ngons == 0 and rot0 and vol_base > 0 and vol_hull <= 0
    base = sum(tris(o) for o in (body_ob, mag_ob, trig_ob, core_ob)) - sum(hull_tris.values())
    hull = sum(hull_tris.values())
    pts = [o.matrix_world @ v.co for o in (body_ob, mag_ob) for v in o.data.vertices]
    lo = V([min(p[i] for p in pts) for i in range(3)])
    hi = V([max(p[i] for p in pts) for i in range(3)])
    size = hi - lo
    report.append(f"base geometry {base} tris (2500-4000), hull {hull} tris (1200-2000), "
                  f"largest part {max(tris(o) for o in (body_ob, mag_ob, core_ob))} (<10000)")
    report.append(f"size {size.x:.3f} x {size.y:.3f} x {size.z:.3f} m = {size.y / 0.28:.2f} studs long")
    ok &= 2500 <= base <= 4000 and max(tris(o) for o in (body_ob, mag_ob, core_ob)) < 10000
    ok &= 1.15 <= size.y <= 1.30 and 1200 <= hull <= 2000
    report.append("CHECKS PASS" if ok else "CHECKS FAIL")
    return "\n".join(report)


print(check())

# ------------------------------------------------------------------ export
bpy.ops.object.select_all(action="DESELECT")
for ob in (body_ob, mag_ob, trig_ob, core_ob, muzzle):
    ob.select_set(True)
bpy.ops.export_scene.fbx(filepath=os.path.join(HERE, "Railgun.fbx"), use_selection=True,
                         object_types={"MESH", "EMPTY"}, use_mesh_modifiers=True, mesh_smooth_type="FACE",
                         path_mode="COPY", embed_textures=True, add_leaf_bones=False, bake_anim=False)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "railgun.blend"))


# ------------------------------------------------------------------ previews (workbench, culled backfaces)
def render(name, loc, target, ortho=None):
    cam_data = bpy.data.cameras.new(name)
    if ortho:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = ortho
    cam = bpy.data.objects.new(name, cam_data)
    sc.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (V(target) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    sc.render.filepath = os.path.join(HERE, f"preview_{name}.png")
    bpy.ops.render.render(write_still=True)


sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light = "FLAT"
sh.color_type = "TEXTURE"
sh.show_backface_culling = True
sc.render.resolution_x, sc.render.resolution_y = 1600, 900
sc.world = sc.world or bpy.data.worlds.new("w")
sh.background_type = "VIEWPORT"
sh.background_color = (0.55, 0.6, 0.68)
render("side", (1.6, -0.1, 0.09), (0, -0.1, 0.09), ortho=1.4)
render("three_quarter", (0.95, -1.35, 0.55), (0, -0.15, 0.08))
