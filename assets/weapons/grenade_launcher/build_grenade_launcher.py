# Comic six-shot revolver grenade launcher (6G30 / RG-6 type, 40 mm), game-ready for Roblox.
# Rebuilds the scene, bakes the albedo, checks the mesh (incl. the 60 deg drum turn) and exports. Headless:
#   blender -b --factory-startup --python assets/weapons/grenade_launcher/build_grenade_launcher.py
# Metres. Muzzle -Y, up +Z, origin = centre of the pistol grip (Tool.Handle). 1 stud = 0.28 m.
# Out (next to this file): grenade_launcher.blend, GrenadeLauncher.fbx, GrenadeLauncher_Albedo_1024.png,
# preview_*.png. Same pipeline as railgun/build_railgun.py.
import math
import os
from itertools import product

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
V = Vector
RES = 1024
INK = "#050505"
INK_UV = (0.993, 0.993)  # hull faces sample this corner of the atlas, painted INK


def lin(h):
    h = h.lstrip("#")
    f = lambda c: (c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.0,)


# role -> (base, cel shadow, glint); roles are the bake materials, in material-index order
ROLES = {
    "Steel": ("#2E343D", "#1B1F26", "#647082"),
    "Drum": ("#3C4450", "#22272F", "#788699"),
    "Polymer": ("#212429", "#14161A", "#3B404A"),
}
ROLE_NAMES = list(ROLES)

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
    """One object's mesh: faces carry a role (material index) and a Shell flag (gets the outline)."""

    def __init__(self):
        self.bm = bmesh.new()
        self.shell = self.bm.faces.layers.int.new("Shell")

    def _add(self, make, role, bevel, shell):
        before = set(self.bm.faces)
        make()
        faces = [f for f in self.bm.faces if f not in before]
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        if bevel:  # only hard edges: box edges and cylinder rims, never the facets of a cylinder
            edges = [e for e in {e for f in faces for e in f.edges}
                     if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.6]
            bmesh.ops.bevel(self.bm, geom=edges, offset=bevel, offset_type="OFFSET", segments=1,
                            profile=0.5, affect="EDGES", clamp_overlap=True)
            faces = [f for f in self.bm.faces if f not in before]
        for f in faces:
            f.material_index = ROLE_NAMES.index(role)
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
        """Square bar from p0 to p1 in a YZ plane, w across X, h in the other direction."""
        p0, p1 = V(p0), V(p1)
        d = (p1 - p0).normalized()
        u = V((1, 0, 0))
        n = d.cross(u).normalized()
        c = {(ix, iy, iz): (p0, p1)[iy] + u * (ix - 0.5) * w + n * (iz - 0.5) * h
             for ix, iy, iz in product((0, 1), repeat=3)}
        self.hexa(c, role, bevel, shell)

    def path(self, pts, w, h, role, bevel=0.003, shell=0):
        """Bent bar through pts, segments overlap a little at the joints."""
        for a, b in zip(pts, pts[1:]):
            a, b = V(a), V(b)
            d = (b - a).normalized() * h * 0.35
            self.beam(a - d, b + d, w, h, role, bevel, shell)

    def cyl(self, centre, length, r, role, seg=16, axis="Y", bevel=0.0, shell=0):
        def make():
            m = Matrix.Translation(V(centre))
            if axis == "Y":
                m = m @ Matrix.Rotation(math.pi / 2, 4, "X")
            bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=True, segments=seg,
                                  radius1=r, radius2=r, depth=length, matrix=m)
        self._add(make, role, bevel, shell)

    def ring(self, y, length, r_out, r_in, role, seg=12, shell=1):
        """Annular collar round the Y axis through (0, y, Z_D); its inner wall gets no outline."""
        def make():
            loops = [[self.bm.verts.new((r * math.sin(2 * math.pi * i / seg), y + dy,
                                         Z_D + r * math.cos(2 * math.pi * i / seg))) for i in range(seg)]
                     for r, dy in ((r_out, -length / 2), (r_out, length / 2), (r_in, length / 2), (r_in, -length / 2))]
            for k in range(4):
                a, b = loops[k], loops[(k + 1) % 4]
                for i in range(seg):
                    j = (i + 1) % seg
                    self.bm.faces.new((a[i], a[j], b[j], b[i]))
        self._add(make, role, 0, shell)
        for f in self.bm.faces:  # inner wall: hidden by the chambers, no hull
            if f[self.shell] and abs(f.calc_center_median().y - y) < 1e-6 and                     math.hypot(f.calc_center_median().x, f.calc_center_median().z - Z_D) < r_in + 1e-4:
                f[self.shell] = 0

    def finish(self, name, origin=(0, 0, 0)):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-6)
        bmesh.ops.translate(self.bm, verts=self.bm.verts, vec=-V(origin))
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        ob = bpy.data.objects.new(name, me)
        ob.location = origin
        sc.collection.objects.link(ob)
        return ob


# ------------------------------------------------------------------ layout
Z_D = 0.135  # drum axis height
R_CH, r_CH = 0.062, 0.029  # chamber ring radius, chamber radius
R_RING = 0.098  # drum reinforcing rings (pushed ~15% for silhouette)
DF, DB = -0.40, -0.13  # drum front / back
RINGS_Y = (-0.375, -0.265, -0.155)
CH_ANG = [math.radians(90 + 60 * k) for k in range(6)]  # top chamber lines up with the barrel
ZBAR = Z_D + R_CH  # barrel axis = top chamber
R_BAR = 0.045
MUZZLE_Y = -0.58
ZT, R_T = 0.275, 0.026  # top carrying tube
STOCK_Y = 0.075  # body tube ends / stock begins
DISC = (-0.112, -0.090, 0.105)  # rear thrust disc y0, y1, radius
PLATE = (-0.44, -0.418)  # front plate y0, y1
HULL = {"Launcher_Body": 0.005, "Launcher_Drum": 0.006, "Launcher_Stock": 0.005}

# ------------------------------------------------------------------ body
body = Part()
# front barrel: short, very wide, bevelled muzzle collar
body.cyl((0, (MUZZLE_Y + 0.02 + PLATE[0]) / 2 + 0.005, ZBAR), PLATE[0] - MUZZLE_Y - 0.01, R_BAR, "Steel",
         bevel=0.003, shell=1)
body.cyl((0, MUZZLE_Y + 0.012, ZBAR), 0.024, R_BAR + 0.005, "Steel", bevel=0.004, shell=1)
body.cyl((0, -0.455, ZBAR), 0.02, R_BAR + 0.004, "Steel", bevel=0.003, shell=0)  # rear barrel collar
# front plate: carries barrel, tube, axle and the bow
body.box((-0.045, PLATE[0], 0.02), (0.045, PLATE[1], ZT + 0.02), "Steel", 0.005)
# top carrying tube, front plate to stock
body.cyl((0, (PLATE[0] - 0.01 + STOCK_Y) / 2, ZT), STOCK_Y - PLATE[0] + 0.01, R_T, "Steel", bevel=0.003, shell=1)
body.cyl((0, -0.30, ZT), 0.018, R_T + 0.004, "Steel", bevel=0.002, shell=0)  # tube band
# drum axle (visible in the gaps either end of the drum)
body.cyl((0, (PLATE[1] + DISC[0]) / 2, Z_D), DISC[0] - PLATE[1] + 0.004, 0.014, "Steel", seg=10)
# rear thrust disc + its post up to the tube
body.cyl((0, (DISC[0] + DISC[1]) / 2, Z_D), DISC[1] - DISC[0], DISC[2], "Steel", seg=24, bevel=0.004, shell=1)
body.box((-0.022, DISC[0], Z_D + DISC[2] - 0.02), (0.022, DISC[1] + 0.03, ZT), "Steel", 0.004)
# thin bent bow under the drum, plate bottom to disc bottom
body.path([(0, -0.43, 0.035), (0, -0.41, 0.01), (0, -0.30, 0.005), (0, -0.20, 0.005), (0, -0.135, 0.01),
           (0, -0.10, 0.03)], 0.018, 0.016, "Steel", 0.003, shell=0)
# receiver behind the disc, strut from its back up to the tube
body.box((-0.032, DISC[1] - 0.004, 0.04), (0.032, 0.07, 0.115), "Steel", 0.005)
body.box((-0.02, 0.03, 0.11), (0.02, 0.075, ZT), "Steel", 0.004)
# pistol grip, raked and blocky, centred on the origin (width 0.08 m)
body.hexa({(ix, iy, iz): V(((-0.04, 0.04)[ix], ((-0.02, 0.045), (-0.045, 0.02))[iz][iy], (-0.06, 0.06)[iz]))
           for ix, iy, iz in product((0, 1), repeat=3)}, "Polymer", 0.007)
# trigger guard (thin: no outline)
body.box((-0.009, -0.112, -0.014), (0.009, -0.03, -0.002), "Steel", 0.003, shell=0)
body.box((-0.009, -0.112, -0.014), (0.009, -0.098, 0.045), "Steel", 0.003, shell=0)
# bent lever under the rear disc (right side)
body.path([(0.03, -0.105, 0.03), (0.03, -0.15, 0.004), (0.03, -0.205, 0.0)], 0.014, 0.012, "Steel", 0.003)
# vertical foregrip under the barrel: clamp, grip, 3 chunky rings in the lower half
FG_Y = -0.51
body.box((-0.032, FG_Y - 0.025, ZBAR - R_BAR - 0.014), (0.032, FG_Y + 0.025, ZBAR - R_BAR + 0.01), "Steel", 0.004)
body.cyl((0, FG_Y, (ZBAR - R_BAR - 0.014 - 0.02) / 2), ZBAR - R_BAR - 0.014 + 0.02, 0.023, "Polymer",
         seg=12, axis="Z", bevel=0.003, shell=1)
for z in (0.0, 0.025, 0.05):
    body.cyl((0, FG_Y, z), 0.012, 0.029, "Polymer", seg=12, axis="Z", bevel=0.002)
body_ob = body.finish("Launcher_Body")

# ------------------------------------------------------------------ drum (6 chambers, rings), pivot on its axis
drum = Part()
for a in CH_ANG:  # = an Array of 6 at 60 deg
    drum.cyl((R_CH * math.cos(a), (DF + DB) / 2, Z_D + R_CH * math.sin(a)), DB - DF, r_CH, "Drum", seg=12, shell=1)
for y in RINGS_Y:
    drum.ring(y, 0.016, R_RING, 0.03, "Drum")
DRUM_PIVOT = (0, (DF + DB) / 2, Z_D)
drum_ob = drum.finish("Launcher_Drum", DRUM_PIVOT)

# ------------------------------------------------------------------ stock: rear tube, latch collar, brace, butt pad
stock = Part()
PAD = (0.275, 0.30)
stock.cyl((0, (STOCK_Y + PAD[0] + 0.005) / 2, ZT), PAD[0] + 0.005 - STOCK_Y, R_T, "Steel", bevel=0.003, shell=1)
stock.cyl((0, STOCK_Y + 0.012, ZT), 0.022, R_T + 0.005, "Steel", bevel=0.003, shell=0)
stock.path([(0, 0.07, 0.07), (0, PAD[0] + 0.005, 0.085)], 0.03, 0.022, "Steel", 0.004, shell=1)
stock.box((-0.038, PAD[0], 0.05), (0.038, PAD[1], ZT + 0.032), "Polymer", 0.006)
stock_ob = stock.finish("Launcher_Stock", (0, STOCK_Y, ZT))

# ------------------------------------------------------------------ folding frame sight, rear hinge on the barrel
sight = Part()
HINGE = V((0, -0.462, ZBAR + R_BAR + 0.003))
sight.box((-0.022, -0.47, ZBAR + R_BAR - 0.006), (0.022, -0.454, ZBAR + R_BAR + 0.01), "Steel", 0.003, shell=0)
for x in (-0.019, 0.019):
    sight.beam((x, -0.462, HINGE.z), (x, -0.478, HINGE.z + 0.075), 0.01, 0.01, "Steel", 0.002)
for z in (0.045, 0.075):
    sight.box((-0.024, -0.484 + (0.075 - z) * 0.21, HINGE.z + z - 0.006),
              (0.024, -0.472 + (0.075 - z) * 0.21, HINGE.z + z + 0.006), "Steel", 0.002, shell=0)
sight_ob = sight.finish("Launcher_Sight", HINGE)

trig = Part()
trig.hexa({(ix, iy, iz): V(((-0.007, 0.007)[ix], -0.075 + (0, 0.012)[iy] + (0.014, 0)[iz], (0.005, 0.042)[iz]))
           for ix, iy, iz in product((0, 1), repeat=3)}, "Steel", 0.002, shell=0)
trig_ob = trig.finish("Launcher_Trigger", (0, -0.068, 0.042))

muzzle = bpy.data.objects.new("Launcher_Muzzle_Ref", None)
muzzle.empty_display_type = "SPHERE"
muzzle.empty_display_size = 0.02
muzzle.location = (0, MUZZLE_Y, ZBAR)
sc.collection.objects.link(muzzle)
PARTS = [body_ob, drum_ob, stock_ob, sight_ob, trig_ob]
for ob in PARTS[1:] + [muzzle]:
    ob.parent = body_ob  # body sits at the world origin, so local = world


# ------------------------------------------------------------------ bake materials (world-space procedural paint)
def bake_mat(role):
    base, shadow, glint_c = ROLES[role]
    m = bpy.data.materials.new("bake_" + role)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    emit = N.new("ShaderNodeEmission")
    L.new(emit.outputs[0], out.inputs[0])
    geo = N.new("ShaderNodeNewGeometry")

    def sep(sock):
        s = N.new("ShaderNodeSeparateXYZ")
        L.new(sock, s.inputs[0])
        return s.outputs

    X, Y, Z = sep(geo.outputs["Position"])
    NX, NY, NZ = sep(geo.outputs["True Normal"])
    SX, SY, SZ = sep(geo.outputs["Normal"])  # smooth shading normal: long highlight stripes on tubes

    def op(o, a, b=None):
        n = N.new("ShaderNodeMath")
        n.operation = o
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    def band(v, lo, hi):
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

    def dist2(a, b):
        return op("SQRT", op("ADD", op("MULTIPLY", a, a), op("MULTIPLY", b, b)))

    def dot_s(dx, dy, dz):  # smooth normal . direction
        return op("ADD", op("ADD", op("MULTIPLY", SX, dx), op("MULTIPLY", SY, dy)), op("MULTIPLY", SZ, dz))

    # polar coords round the drum axis (disc rivets, ring ticks, chamber tips)
    DZ = op("SUBTRACT", Z, Z_D)
    rho = dist2(X, DZ)
    ang = op("ARCTAN2", X, DZ)
    side = op("GREATER_THAN", op("ABSOLUTE", NX), 0.9)
    facing_y = op("GREATER_THAN", op("ABSOLUTE", NY), 0.9)

    # hard cel shadow: AO through a constant ColorRamp, plus undersides
    ao = N.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.03
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[1].position = 0.62
    L.new(ao.outputs["AO"], ramp.inputs[0])
    lit = op("MULTIPLY", ramp.outputs[0], op("GREATER_THAN", NZ, -0.35))
    shade = op("SUBTRACT", 1.0, lit)
    col = mix(shade, base, shadow)
    # comic hatching in the shadow (under the drum, under the tube, the grip corner)
    hatch = op("GREATER_THAN", op("SINE", op("MULTIPLY", op("ADD", Y, Z), 700.0)), 0.88)
    col = mix(op("MULTIPLY", shade, hatch), col, INK)
    # glint on up-facing bevels
    col = mix(AND(band(NZ, 0.45, 0.92), lit), col, glint_c)

    if role == "Steel":
        # long highlight down the round parts (barrel, tube): grey band + thin near-white line
        s = dot_s(0.35, 0.0, 0.94)
        tube = op("LESS_THAN", op("ABSOLUTE", SY), 0.3)
        col = mix(AND(tube, band(s, 0.80, 0.95)), col, glint_c)
        col = mix(AND(tube, band(s, 0.95, 0.975)), col, "#DCE4F0")
        # rivets on both faces of the rear disc: dark dot with a light catch-light
        on_disc = AND(facing_y, band(Y, DISC[0] - 0.003, DISC[1] + 0.003))
        seg = 2 * math.pi / 10
        t = op("SUBTRACT", op("FRACT", op("DIVIDE", ang, seg)), 0.5)
        arc = op("MULTIPLY", op("MULTIPLY", t, seg), rho)
        dr = op("SUBTRACT", rho, 0.085)
        d = dist2(arc, dr)
        col = mix(AND(on_disc, op("LESS_THAN", d, 0.0065)), col, INK)
        col = mix(AND(on_disc, op("LESS_THAN", dist2(op("SUBTRACT", arc, 0.0015), op("SUBTRACT", dr, 0.0015)), 0.002)),
                  col, glint_c)
        # bore: black hole + dark ring on the muzzle face
        bore_r = dist2(X, op("SUBTRACT", Z, ZBAR))
        muzzle_face = AND(op("LESS_THAN", NY, -0.9), op("LESS_THAN", Y, MUZZLE_Y + 0.003))
        col = mix(AND(muzzle_face, op("LESS_THAN", bore_r, 0.036)), col, "#14161A")
        col = mix(AND(muzzle_face, op("LESS_THAN", bore_r, 0.031)), col, INK)
        # ink panel lines on the receiver, red safety dot on its right side
        rec = AND(side, band(Y, -0.09, 0.07), band(Z, 0.04, 0.115))
        col = mix(AND(rec, OR(near(Y, 0.0, 0.0012), near(Z, 0.065, 0.0012))), col, INK)
        col = mix(AND(rec, op("GREATER_THAN", X, 0), op("LESS_THAN", dist2(op("SUBTRACT", Y, 0.035),
                                                                              op("SUBTRACT", Z, 0.09)), 0.0075)),
                  col, "#D92B2B")
        # sight scale: white ticks up the posts
        sight_side = AND(side, band(Y, -0.49, -0.45), op("GREATER_THAN", Z, ZBAR + R_BAR + 0.012))
        ticks = op("LESS_THAN", op("FRACT", op("DIVIDE", Z, 0.011)), 0.3)
        col = mix(AND(sight_side, ticks), col, "#E6ECF2")
    if role == "Drum":
        # a sharp light stripe along each chamber (smooth normal facing up-right)
        s = dot_s(0.5, 0.0, 0.866)
        col = mix(AND(op("LESS_THAN", op("ABSOLUTE", SY), 0.3), band(s, 0.86, 0.97)), col, glint_c)
        # short ink ticks across the rings
        on_ring = AND(op("GREATER_THAN", rho, 0.093), op("LESS_THAN", op("ABSOLUTE", NY), 0.5))
        tk = op("LESS_THAN", op("FRACT", op("DIVIDE", ang, 2 * math.pi / 24)), 0.16)
        col = mix(AND(on_ring, tk), col, INK)
        # loaded grenades seen from the front: brass nose, olive body ring, ink rim
        front = AND(op("LESS_THAN", NY, -0.9), op("LESS_THAN", Y, DF + 0.003))
        dmin = None
        for a in CH_ANG:
            dk = dist2(op("SUBTRACT", X, R_CH * math.cos(a)), op("SUBTRACT", Z, Z_D + R_CH * math.sin(a)))
            dmin = dk if dmin is None else op("MINIMUM", dmin, dk)
        col = mix(AND(front, op("LESS_THAN", dmin, 0.025)), col, INK)
        col = mix(AND(front, op("LESS_THAN", dmin, 0.022)), col, "#4E6B42")
        col = mix(AND(front, op("LESS_THAN", dmin, 0.014)), col, "#C79B3B")
    if role == "Polymer":
        # grip grooves, butt pad ribs (on the rubber, as paint not geometry)
        grip = AND(side, band(Z, -0.05, 0.05), band(Y, -0.05, 0.05))
        col = mix(AND(grip, op("GREATER_THAN", op("FRACT", op("DIVIDE", Z, 0.016)), 0.8)), col, INK)
        pad = AND(op("GREATER_THAN", Y, PAD[0] - 0.003), OR(op("GREATER_THAN", NY, 0.9), side))
        col = mix(AND(pad, band(Z, 0.06, ZT + 0.025), op("GREATER_THAN", op("FRACT", op("DIVIDE", Z, 0.014)), 0.7)),
                  col, INK)
    # ink on every hard edge: Bevel-node normal vs the true normal
    bev = N.new("ShaderNodeBevel")
    bev.samples = 8
    bev.inputs["Radius"].default_value = 0.0025
    dn = N.new("ShaderNodeVectorMath")
    dn.operation = "DOT_PRODUCT"
    L.new(bev.outputs[0], dn.inputs[0])
    L.new(geo.outputs["True Normal"], dn.inputs[1])
    col = mix(op("LESS_THAN", dn.outputs["Value"], 0.93), col, INK)
    L.new(col, emit.inputs["Color"])
    return m


def final_mat(img):
    m = bpy.data.materials.new("GrenadeLauncher_Albedo")
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Closest"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Metallic"].default_value = 0.0
    return m


# ------------------------------------------------------------------ UV atlas (one 1024 map for all parts)
bake_mats = [bake_mat(r) for r in ROLES]
for ob in PARTS:
    for m in bake_mats:
        ob.data.materials.append(m)
    ob.data.set_sharp_from_angle(angle=math.radians(40))  # auto smooth 40 deg = Mark Sharp on rims, rings, pad, grip

bpy.ops.object.select_all(action="DESELECT")
for ob in PARTS:
    ob.select_set(True)
bpy.context.view_layer.objects.active = body_ob
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004, scale_to_bounds=False)
bpy.ops.uv.pack_islands(margin=0.004, rotate=True)
bpy.ops.object.mode_set(mode="OBJECT")
for ob in PARTS:  # leave the top-right corner free for the ink texel
    for d in ob.data.uv_layers.active.data:
        d.uv = d.uv * 0.975

img = bpy.data.images.new("GrenadeLauncher_Albedo_1024", RES, RES, alpha=False)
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

px = list(img.pixels)
ink = lin(INK)
for yy in range(int(RES * 0.982), RES):
    for xx in range(int(RES * 0.982), RES):
        i = (yy * RES + xx) * 4
        px[i:i + 4] = [ink[0], ink[1], ink[2], 1.0]
img.pixels = px
img.filepath_raw = os.path.join(HERE, "GrenadeLauncher_Albedo_1024.png")
img.file_format = "PNG"
img.save()

albedo = final_mat(img)
for ob in PARTS:
    ob.data.materials.clear()
    ob.data.materials.append(albedo)
    for p in ob.data.polygons:
        p.material_index = 0


# ------------------------------------------------------------------ inverted hull (baked, so FBX needs no modifier)
def add_hull(ob, t):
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


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


hull_tris = {}
for ob in PARTS:
    if ob.name in HULL:
        before = tris(ob)
        add_hull(ob, HULL[ob.name])
        hull_tris[ob.name] = tris(ob) - before


# ------------------------------------------------------------------ checks
def world_pts(ob):
    return [ob.matrix_world @ v.co for v in ob.data.vertices]


def drum_check():
    """60 deg turn about the drum's local Y: maps the drum onto itself, and its swept annulus
    (hull included) touches nothing on the body or stock."""
    rot = Matrix.Rotation(math.radians(60), 4, "Y")
    me = drum_ob.data
    key = lambda c: tuple(round(x, 4) for x in c)
    orig = {key(v.co) for v in me.vertices}
    same = all(key(rot @ v.co) in orig for v in me.vertices)
    ax = V(DRUM_PIVOT)
    pts = world_pts(drum_ob)
    radial = [math.hypot(p.x - ax.x, p.z - ax.z) for p in pts]
    r_lo, r_hi = min(radial), max(radial)
    y_lo, y_hi = min(p.y for p in pts), max(p.y for p in pts)
    worst = 1.0
    for ob in (body_ob, stock_ob, sight_ob, trig_ob):
        mw = ob.matrix_world
        samples = [mw @ p.center for p in ob.data.polygons]
        for e in ob.data.edges:
            a, b = (mw @ ob.data.vertices[i].co for i in e.vertices)
            samples += [a.lerp(b, k / 10) for k in range(11)]
        for p in samples:
            if y_lo - 0.001 <= p.y <= y_hi + 0.001:
                r = math.hypot(p.x - ax.x, p.z - ax.z)
                worst = min(worst, r - r_hi if r >= r_hi else (r_lo - r if r <= r_lo else -1.0))
    return same, worst, (r_lo, r_hi)


def check():
    report = []
    ok = True
    for ob in PARTS:
        me = ob.data
        ngons = sum(len(p.vertices) > 4 for p in me.polygons)
        rot0 = all(abs(a) < 1e-9 for a in ob.rotation_euler) and all(abs(s - 1) < 1e-9 for s in ob.scale)
        bm = bmesh.new()
        bm.from_mesh(me)
        sh = bm.faces.layers.int.get("Shell")
        flux = lambda keep: sum(f.calc_center_median().dot(f.normal) * f.calc_area() for f in bm.faces if keep(f))
        vb, vh = flux(lambda f: f[sh] != 2), flux(lambda f: f[sh] == 2)
        bm.free()
        report.append(f"{ob.name}: {tris(ob)} tris, ngons={ngons}, rot0/scale1={rot0}, "
                      f"base flux={vb:+.5f} (out) hull flux={vh:+.5f} (in)")
        ok &= ngons == 0 and rot0 and vb > 0 and vh <= 0
    hull = sum(hull_tris.values())
    base = sum(tris(o) for o in PARTS) - hull
    body_base = tris(body_ob) - hull_tris["Launcher_Body"]
    drum_base = tris(drum_ob) - hull_tris["Launcher_Drum"]
    report.append(f"base geometry {base} tris (2500-4000), hull {hull} (1200-1800); "
                  f"body base {body_base}, drum base {drum_base} (<2000 each); biggest part "
                  f"{max(tris(o) for o in PARTS)} (<10000)")
    ok &= 2500 <= base <= 4000 and 1200 <= hull <= 1800 and body_base < 2000 and drum_base < 2000
    pts = [p for o in PARTS for p in world_pts(o)]
    lo = V([min(p[i] for p in pts) for i in range(3)])
    hi = V([max(p[i] for p in pts) for i in range(3)])
    size = hi - lo
    report.append(f"size {size.x:.3f} x {size.y:.3f} x {size.z:.3f} m = {size.y / 0.28:.2f} studs long")
    ok &= 0.80 <= size.y <= 0.90
    gx = [p for p in world_pts(body_ob) if -0.07 < p.z < 0.07 and -0.05 < p.y < 0.05]
    gw = max(p.x for p in gx) - min(p.x for p in gx)
    report.append(f"grip width {gw:.3f} m incl. outline (0.07-0.09)")
    ok &= 0.07 <= gw <= 0.095
    same, gap, (r_lo, r_hi) = drum_check()
    report.append(f"drum: 60 deg turn maps onto itself={same}, swept annulus {r_lo:.3f}-{r_hi:.3f} m, "
                  f"min clearance to body/stock {gap * 1000:.1f} mm (hulls included)")
    ok &= same and gap > 0.001
    report.append("CHECKS PASS" if ok else "CHECKS FAIL")
    return "\n".join(report)


print(check())

# ------------------------------------------------------------------ export
bpy.ops.object.select_all(action="DESELECT")
for ob in PARTS + [muzzle]:
    ob.select_set(True)
bpy.ops.export_scene.fbx(filepath=os.path.join(HERE, "GrenadeLauncher.fbx"), use_selection=True,
                         object_types={"MESH", "EMPTY"}, use_mesh_modifiers=True, mesh_smooth_type="FACE",
                         path_mode="COPY", embed_textures=True, add_leaf_bones=False, bake_anim=False)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "grenade_launcher.blend"))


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
sh.background_type = "VIEWPORT"
sh.background_color = (0.62, 0.66, 0.72)
render("side", (1.6, -0.14, 0.12), (0, -0.14, 0.12), ortho=1.05)
render("three_quarter", (0.85, -1.15, 0.5), (0, -0.16, 0.12))
render("front", (0.25, -1.3, 0.25), (0, -0.3, 0.14))
