# Comic cel-shaded fire extinguisher, game-ready for Roblox. No labels, no text anywhere.
# Rebuilds the scene, bakes the albedo, checks the mesh and exports. Headless:
#   blender -b --factory-startup --python assets/weapons/extinguisher/build_extinguisher.py
# Metres. Front (gauge) -Y, up +Z, tank base on Z = 0. 1 stud = 0.28 m.
# Body origin = centre of the lower carrying lever (Tool.Handle).
# Out (next to this file): extinguisher.blend, Extinguisher.fbx, Extinguisher_Albedo_1024.png, preview_*.png.
# Same pipeline as grenade_launcher/build_grenade_launcher.py.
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
    "Paint": ("#D91E24", "#8A0D13", "#FF5C62"),
    "Rubber": ("#20242A", "#13161A", "#434B56"),
    "Chrome": ("#C9D4E0", "#637080", "#FFFFFF"),
}
ROLE_NAMES = list(ROLES)

# ------------------------------------------------------------------ reset
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for blocks in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.cameras, bpy.data.lights,
               bpy.data.curves):
    for b in list(blocks):
        blocks.remove(b)
sc = bpy.context.scene

CUBE = [[(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)], [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)],
        [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)],
        [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)], [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]]
T_BIG, T_THIN = 60, 35  # hull thickness in 0.1 mm: tank/hose 6 mm, levers/band/bezel 3.5 mm


class Part:
    """One object's mesh: faces carry a role (material index) and a Shell value
    (0 = no outline, n = outline n/10 mm thick, -1 = the hull itself)."""

    def __init__(self):
        self.bm = bmesh.new()
        self.shell = self.bm.faces.layers.int.new("Shell")

    def _add(self, make, role, bevel, shell, recalc=True):
        before = set(self.bm.faces)
        make()
        faces = [f for f in self.bm.faces if f not in before]
        if recalc:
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

    def hexa(self, c, role, bevel=0.004, shell=T_THIN):
        def make():
            vs = {k: self.bm.verts.new(c[k]) for k in c}
            for q in CUBE:
                self.bm.faces.new([vs[k] for k in q])
        self._add(make, role, bevel, shell)

    def box(self, lo, hi, role, bevel=0.004, shell=T_THIN):
        self.hexa({k: V([(lo, hi)[k[i]][i] for i in range(3)]) for k in product((0, 1), repeat=3)},
                  role, bevel, shell)

    def path(self, pts, w, h, role, u=(0, 1, 0), bevel=0.003, shell=T_THIN):
        """Bent bar through pts: w across u, h across the bend plane; segments overlap at the joints."""
        u = V(u)
        for a, b in zip(pts, pts[1:]):
            a, b = V(a), V(b)
            d = (b - a).normalized()
            a, b = a - d * h * 0.35, b + d * h * 0.35
            n = d.cross(u).normalized()
            c = {(ix, iy, iz): (a, b)[iy] + u * (ix - 0.5) * w + n * (iz - 0.5) * h
                 for ix, iy, iz in product((0, 1), repeat=3)}
            self.hexa(c, role, bevel, shell)

    def cyl(self, centre, length, r, role, seg=16, axis="Z", bevel=0.0, shell=0):
        def make():
            m = Matrix.Translation(V(centre))
            if axis == "Y":
                m = m @ Matrix.Rotation(math.pi / 2, 4, "X")
            elif axis == "X":
                m = m @ Matrix.Rotation(math.pi / 2, 4, "Y")
            bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=True, segments=seg,
                                  radius1=r, radius2=r, depth=length, matrix=m)
        self._add(make, role, bevel, shell)

    def lathe(self, prof, cx, cy, role, seg=20, cap=False, shell=0, flat_shell=None):
        """Revolve (r, z) round a vertical axis through (cx, cy). prof runs bottom -> outward -> up -> inward
        so the faces point out; cap=True closes the first ring with a triangle fan (no n-gon)."""
        def make():
            rings = [[self.bm.verts.new((cx + r * math.cos(2 * math.pi * i / seg),
                                         cy + r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)]
                     for r, z in prof]
            for a, b in zip(rings, rings[1:]):
                for i in range(seg):
                    j = (i + 1) % seg
                    self.bm.faces.new((a[i], a[j], b[j], b[i]))
            if cap:
                c = self.bm.verts.new((cx, cy, prof[0][1]))
                a = rings[0]
                for i in range(seg):
                    self.bm.faces.new((c, a[(i + 1) % seg], a[i]))
        before = set(self.bm.faces)
        self._add(make, role, 0, shell, recalc=False)
        if flat_shell is not None:  # flat rings/caps (strap edges, tank bottom) get their own outline value
            for f in set(self.bm.faces) - before:
                if abs(f.normal.z) > 0.99:
                    f[self.shell] = flat_shell

    def torus(self, centre, R, r, role, seg=12, sides=6, shell=0):
        """Ring standing in the XZ plane (faces -Y), thickened for a comic read."""
        def make():
            cx, cy, cz = centre
            g = [[self.bm.verts.new((cx + (R + r * math.cos(2 * math.pi * k / sides)) * math.cos(2 * math.pi * i / seg),
                                     cy + r * math.sin(2 * math.pi * k / sides),
                                     cz + (R + r * math.cos(2 * math.pi * k / sides)) * math.sin(2 * math.pi * i / seg)))
                  for k in range(sides)] for i in range(seg)]
            for i in range(seg):
                for k in range(sides):
                    i2, k2 = (i + 1) % seg, (k + 1) % sides
                    self.bm.faces.new((g[i][k], g[i2][k], g[i2][k2], g[i][k2]))
        self._add(make, role, 0, shell)

    def curve_tube(self, pts, r, role, sides_res=2, res_u=8, shell=0):
        """Bezier curve -> Bevel Depth (round, 8-gon at sides_res=2) -> mesh, no end caps.
        pts: [(co, handle_left, handle_right)]."""
        cu = bpy.data.curves.new("hose_curve", "CURVE")
        cu.dimensions = "3D"
        cu.bevel_mode = "ROUND"
        cu.bevel_depth = r
        cu.bevel_resolution = sides_res
        cu.resolution_u = res_u
        cu.use_fill_caps = False
        sp = cu.splines.new("BEZIER")
        sp.bezier_points.add(len(pts) - 1)
        for bp, (co, hl, hr) in zip(sp.bezier_points, pts):
            bp.handle_left_type = bp.handle_right_type = "FREE"
            bp.co, bp.handle_left, bp.handle_right = co, hl, hr
        ob = bpy.data.objects.new("hose_curve", cu)
        sc.collection.objects.link(ob)
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))

        def make():
            vs = [self.bm.verts.new(v.co) for v in me.vertices]
            for p in me.polygons:
                self.bm.faces.new([vs[i] for i in p.vertices])
        self._add(make, role, 0, shell)
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
        bpy.data.curves.remove(cu)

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
R_TANK = 0.090  # 0.18 m tank
Z_CYL = 0.385  # straight wall ends, dome begins (weld line)
Z_WELD = 0.034  # lower weld line
BAND = (0.245, 0.277, 0.097)  # strap z0, z1, outer radius
Z_PORT = 0.527  # hose port height on the valve's left side
HOSE_X = -0.122  # hose runs straight down here past the strap
R_HOSE = 0.013  # ~20 % fatter than real
GAUGE = V((0.0, -0.042, 0.533))  # gauge face centre (front of the valve)
R_GAUGE = 0.025
PIN = V((0.034, -0.003, 0.553))  # pin shaft centre
HINGE = V((-0.018, 0.0, 0.566))  # trigger lever pivot
NOZZLE = V((HOSE_X, 0.0, 0.075))  # nozzle mouth
HANDLE = V((0.095, 0.0, 0.518))  # centre of the lower carrying lever = Tool.Handle

# ------------------------------------------------------------------ body: tank, strap, valve, carrying lever, gauge
body = Part()
body.lathe([(0.080, 0.0), (0.088, 0.004), (0.093, 0.013), (0.091, 0.024), (R_TANK, 0.032), (R_TANK, Z_CYL),
            (0.087, 0.414), (0.078, 0.440), (0.062, 0.458), (0.042, 0.469), (0.028, 0.474), (0.026, 0.495)],
           0, 0, "Paint", seg=20, cap=True, shell=T_BIG, flat_shell=0)
body.lathe([(R_TANK - 0.001, BAND[0]), (BAND[2], BAND[0]), (BAND[2], BAND[1]), (R_TANK - 0.001, BAND[1])],
           0, 0, "Rubber", seg=20, shell=T_THIN, flat_shell=0)
# strap's side holder: a clamp block round the hose on the left
body.box((HOSE_X - 0.022, -0.017, BAND[0] - 0.002), (-0.092, 0.017, BAND[1] + 0.002), "Rubber", 0.004)
# valve: neck collar + chunky block
body.cyl((0, 0, 0.497), 0.018, 0.034, "Chrome", seg=16, bevel=0.003)  # half hidden: no outline
body.box((-0.040, -0.026, 0.503), (0.038, 0.026, 0.568), "Chrome", 0.006)
# gauge: bezel cylinder, its front cap is the painted dial
body.cyl((GAUGE.x, GAUGE.y + 0.009, GAUGE.z), 0.018, R_GAUGE, "Chrome", seg=12, axis="Y", bevel=0.003, shell=T_THIN)
# lower carrying lever, out to the right
body.path([(0.020, 0, 0.532), (0.095, 0, 0.518), (0.172, 0, 0.503)], 0.026, 0.011, "Chrome", bevel=0.003)
for f in body.bm.faces:  # no outline where nobody can see it: inside the valve/collar, the rim's underside
    c = f.calc_center_median()
    hidden = (-0.040 < c.x < 0.038 and -0.026 < c.y < 0.026 and 0.503 < c.z < 0.568) or \
             (math.hypot(c.x, c.y) < 0.034 and 0.488 < c.z < 0.506) or c.z < 0.005
    if hidden and f[body.shell] > 0:
        f[body.shell] = 0
body_ob = body.finish("Extinguisher_Body", HANDLE)

# ------------------------------------------------------------------ trigger lever, pivot on its hinge pin
lever = Part()
lever.path([HINGE + V((-0.004, 0, 0)), (0.045, 0, 0.592), (0.172, 0, 0.566)], 0.024, 0.011, "Chrome", bevel=0.003)
lever_ob = lever.finish("Extinguisher_Lever", HINGE)

# ------------------------------------------------------------------ pin: shaft through the valve + fat ring in front
pin = Part()
pin.cyl((PIN.x, -0.002, PIN.z), 0.076, 0.004, "Chrome", seg=8, axis="Y")
pin.torus((PIN.x, -0.040, PIN.z + 0.022), 0.015, 0.0042, "Chrome")
pin_ob = pin.finish("Extinguisher_Pin", PIN)

# ------------------------------------------------------------------ hose: valve ferrule, Bezier hose, nozzle ferrule, nozzle
hose = Part()
PORT = V((-0.040, 0, Z_PORT))
hose.cyl((-0.054, 0, Z_PORT), 0.030, 0.019, "Chrome", seg=12, axis="X", bevel=0.003)  # crimp ferrule at the valve
hose.curve_tube([((-0.060, 0, Z_PORT), (-0.040, 0, Z_PORT), (-0.100, 0, Z_PORT)),
                 ((HOSE_X, 0, 0.360), (HOSE_X, 0, 0.440), (HOSE_X, 0, 0.290)),
                 ((HOSE_X, 0, 0.160), (HOSE_X, 0, 0.220), (HOSE_X, 0, 0.130))], R_HOSE, "Rubber", res_u=6, shell=T_BIG)
hose.cyl((HOSE_X, 0, 0.152), 0.036, 0.018, "Chrome", seg=12, bevel=0.003)  # crimp ferrule above the nozzle
hose.lathe([(0.016, NOZZLE.z), (0.0135, 0.128), (0.0135, 0.136)], HOSE_X, 0, "Rubber", seg=12, cap=True, shell=T_BIG)
hose_ob = hose.finish("Extinguisher_Hose", PORT)

nozzle = bpy.data.objects.new("Extinguisher_Nozzle_Ref", None)
nozzle.empty_display_type = "SPHERE"
nozzle.empty_display_size = 0.02
nozzle.location = NOZZLE
sc.collection.objects.link(nozzle)
PARTS = [body_ob, lever_ob, pin_ob, hose_ob]
for ob in PARTS[1:] + [nozzle]:
    ob.parent = body_ob
    ob.matrix_parent_inverse = body_ob.matrix_world.inverted()  # keep world placement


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
    SX, SY, SZ = sep(geo.outputs["Normal"])  # smooth normal: long highlight stripes on round parts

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

    def AND(*ms):
        r = ms[0]
        for x in ms[1:]:
            r = op("MULTIPLY", r, x)
        return r

    def dist2(a, b):
        return op("SQRT", op("ADD", op("MULTIPLY", a, a), op("MULTIPLY", b, b)))

    def dot_s(dx, dy, dz):  # smooth normal . direction
        return op("ADD", op("ADD", op("MULTIPLY", SX, dx), op("MULTIPLY", SY, dy)), op("MULTIPLY", SZ, dz))

    rho = dist2(X, Y)  # distance from the tank axis
    # hard cel shadow: AO through a constant ColorRamp + the side turned away from the key light + undersides
    ao = N.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.03
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[1].position = 0.62
    L.new(ao.outputs["AO"], ramp.inputs[0])
    key = dot_s(-0.45, -0.55, 0.70)  # key light from front-left-top
    lit = AND(ramp.outputs[0], op("GREATER_THAN", NZ, -0.35), op("GREATER_THAN", key, -0.45))
    shade = op("SUBTRACT", 1.0, lit)
    col = mix(shade, base, shadow)
    # comic hatching inside the shadow (under the strap, under the valve neck, behind the hose)
    hatch = op("GREATER_THAN", op("SINE", op("MULTIPLY", op("ADD", X, Z), 650.0)), 0.88)
    col = mix(op("MULTIPLY", shade, hatch), col, INK)

    if role == "Paint":
        # sharp vertical highlight down the whole cylinder: pink band + thin white core
        wall = AND(op("LESS_THAN", op("ABSOLUTE", SZ), 0.3), band(Z, Z_WELD + 0.008, Z_CYL - 0.004))
        s = dot_s(-0.55, -0.835, 0.0)
        col = mix(AND(wall, band(s, 0.86, 0.985)), col, glint_c)
        col = mix(AND(wall, band(s, 0.93, 0.955)), col, "#FFFFFF")
        # small second stripe on the right for a lacquer read
        col = mix(AND(wall, band(dot_s(0.6, -0.8, 0.0), 0.97, 0.99)), col, glint_c)
        # white tick where the dome turns, same azimuth as the stripe
        dome = band(Z, 0.40, 0.45)
        col = mix(AND(dome, band(dot_s(-0.4, -0.6, 0.69), 0.965, 0.985)), col, "#FFFFFF")
        # ink weld lines: lower seam and the dome seam
        col = mix(AND(op("GREATER_THAN", rho, 0.085), OR2(op, near(Z, Z_WELD + 0.004, 0.0012),
                                                           near(Z, Z_CYL, 0.0012))), col, INK)
        # bottom face: flat shadow
        col = mix(op("LESS_THAN", NZ, -0.9), col, shadow)
    if role == "Rubber":
        # edge glint along the hose and on the strap top
        s = dot_s(-0.6, -0.6, 0.53)
        col = mix(band(s, 0.88, 0.97), col, glint_c)
        # nozzle mouth: dark ring + black hole
        mouth = AND(op("LESS_THAN", NZ, -0.9), op("LESS_THAN", Z, NOZZLE.z + 0.002))
        r_m = dist2(op("SUBTRACT", X, NOZZLE.x), Y)
        col = mix(AND(mouth, op("LESS_THAN", r_m, 0.011)), col, INK)
    if role == "Chrome":
        # cool cel bands: shadow strip on the side away from the light, white diagonal glints on the lit side
        col = mix(AND(lit, band(key, -0.45, -0.05)), col, shadow)
        diag = band(op("FRACT", op("MULTIPLY", op("ADD", op("ADD", X, Z), op("MULTIPLY", Y, 0.5)), 38.0)), 0.0, 0.12)
        col = mix(AND(lit, op("GREATER_THAN", key, 0.35), diag), col, "#FFFFFF")
        # crimp lines on both hose ferrules (paint, not geometry)
        top_f = AND(band(X, -0.069, -0.039), near(Z, Z_PORT, 0.021))
        col = mix(AND(top_f, op("LESS_THAN", op("FRACT", op("DIVIDE", X, 0.006)), 0.28)), col, INK)
        low_f = AND(band(Z, 0.134, 0.170), op("LESS_THAN", dist2(op("SUBTRACT", X, HOSE_X), Y), 0.0195))
        col = mix(AND(low_f, op("LESS_THAN", op("FRACT", op("DIVIDE", Z, 0.006)), 0.28)), col, INK)
        # gauge dial on the bezel's front cap: red dial, green top sector, yellow needle, hub, glare, no text
        gx, gz = op("SUBTRACT", X, GAUGE.x), op("SUBTRACT", Z, GAUGE.z)
        gr = dist2(gx, gz)
        face = AND(op("LESS_THAN", NY, -0.9), op("LESS_THAN", Y, GAUGE.y + 0.001), op("LESS_THAN", gr, R_GAUGE))
        ga = op("ARCTAN2", gx, gz)  # 0 = straight up, + = clockwise to the right
        col = mix(AND(face, op("LESS_THAN", gr, 0.0215)), col, INK)
        col = mix(AND(face, op("LESS_THAN", gr, 0.0195)), col, "#D62828")
        col = mix(AND(face, band(gr, 0.009, 0.0185), op("LESS_THAN", op("ABSOLUTE", ga), 0.55)), col, "#28C74A")
        nd = V((math.sin(0.25), math.cos(0.25)))  # needle pointing into the green, a little right of top
        along = op("ADD", op("MULTIPLY", gx, nd.x), op("MULTIPLY", gz, nd.y))
        across = op("ABSOLUTE", op("SUBTRACT", op("MULTIPLY", gx, nd.y), op("MULTIPLY", gz, nd.x)))
        needle = AND(face, band(along, -0.003, 0.0165), op("LESS_THAN", across, 0.0016))
        col = mix(needle, col, INK)
        col = mix(AND(needle, op("LESS_THAN", across, 0.0010)), col, "#FFE033")
        col = mix(AND(face, op("LESS_THAN", gr, 0.0028)), col, INK)
        glare = AND(face, near(op("SUBTRACT", gz, gx), 0.010, 0.0011), op("LESS_THAN", gr, 0.017),
                    op("LESS_THAN", gx, 0.0))
        col = mix(glare, col, "#FFFFFF")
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


def OR2(op, a, b):
    return op("MAXIMUM", a, b)


def final_mat(img):
    m = bpy.data.materials.new("Extinguisher_Albedo")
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
    ob.data.set_sharp_from_angle(angle=math.radians(40))  # auto smooth 40 deg = Mark Sharp on strap, bezel, levers, rim

bpy.ops.object.select_all(action="DESELECT")
for ob in PARTS:
    ob.select_set(True)
bpy.context.view_layer.objects.active = body_ob
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004, scale_to_bounds=False)
bpy.ops.object.mode_set(mode="OBJECT")
# gauge dial gets ~3x the texel density so its sectors and needle stay crisp
me = body_ob.data
uvl = me.uv_layers.active.data
for p in me.polygons:
    c = body_ob.matrix_world @ p.center
    if p.normal.y < -0.9 and (c - GAUGE).length < R_GAUGE:
        mid = sum((uvl[i].uv for i in p.loop_indices), V((0, 0))) / p.loop_total
        for i in p.loop_indices:
            uvl[i].uv = mid + (uvl[i].uv - mid) * 3.0
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.pack_islands(margin=0.004, rotate=True)
bpy.ops.object.mode_set(mode="OBJECT")
for ob in PARTS:  # leave the top-right corner free for the ink texel
    for d in ob.data.uv_layers.active.data:
        d.uv = d.uv * 0.975

img = bpy.data.images.new("Extinguisher_Albedo_1024", RES, RES, alpha=False)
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
img.filepath_raw = os.path.join(HERE, "Extinguisher_Albedo_1024.png")
img.file_format = "PNG"
img.save()

albedo = final_mat(img)
for ob in PARTS:
    ob.data.materials.clear()
    ob.data.materials.append(albedo)
    for p in ob.data.polygons:
        p.material_index = 0


# ------------------------------------------------------------------ inverted hull (baked, so FBX needs no modifier)
def add_hull(ob):
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    shell = bm.faces.layers.int["Shell"]
    uv = bm.loops.layers.uv.active
    src = [f for f in bm.faces if f[shell] > 0]
    if not src:
        bm.free()
        return
    bm.normal_update()
    acc, thick = {}, {}  # averaged normal + thickest outline per position: split edges must not crack the shell
    for f in src:
        for v in f.verts:
            k = tuple(round(c, 5) for c in v.co)
            acc[k] = acc.get(k, V()) + f.normal * f.calc_area()
            thick[k] = max(thick.get(k, 0), f[shell] / 10000)
    dup = bmesh.ops.duplicate(bm, geom=src)["geom"]
    faces = [f for f in dup if isinstance(f, bmesh.types.BMFace)]
    for v in (g for g in dup if isinstance(g, bmesh.types.BMVert)):
        k = tuple(round(c, 5) for c in v.co)
        if acc[k].length > 1e-9:
            v.co += acc[k].normalized() * thick[k]
    bmesh.ops.reverse_faces(bm, faces=faces)
    for f in faces:
        f[shell] = -1
        f.smooth = False
        for lp in f.loops:
            lp[uv].uv = INK_UV
    bm.to_mesh(me)
    bm.free()


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


hull_tris = {}
for ob in PARTS:
    before = tris(ob)
    add_hull(ob)
    hull_tris[ob.name] = tris(ob) - before


# ------------------------------------------------------------------ checks
def world_pts(ob, hull=None):
    sh = ob.data.attributes.get("Shell")
    if hull is None or sh is None:
        return [ob.matrix_world @ v.co for v in ob.data.vertices]
    vs = {i for p in ob.data.polygons if (sh.data[p.index].value == -1) == hull for i in p.vertices}
    return [ob.matrix_world @ ob.data.vertices[i].co for i in vs]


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
        vb, vh = flux(lambda f: f[sh] != -1), flux(lambda f: f[sh] == -1)
        bm.free()
        report.append(f"{ob.name}: {tris(ob)} tris, ngons={ngons}, rot0/scale1={rot0}, "
                      f"base flux={vb:+.6f} (out) hull flux={vh:+.6f} (in)")
        ok &= ngons == 0 and rot0 and vb > 0 and vh <= 0
    hull = sum(hull_tris.values())
    base = sum(tris(o) for o in PARTS) - hull
    report.append(f"base geometry {base} tris (1200-2200), hull {hull} (600-1100), "
                  f"total {base + hull}, biggest part {max(tris(o) for o in PARTS)} (<10000)")
    ok &= 1200 <= base <= 2200 and 600 <= hull <= 1100
    pts = [p for o in PARTS for p in world_pts(o, hull=False)]
    lo = V([min(p[i] for p in pts) for i in range(3)])
    hi = V([max(p[i] for p in pts) for i in range(3)])
    report.append(f"height {hi.z - lo.z:.3f} m = {(hi.z - lo.z) / 0.28:.2f} studs (0.55-0.65), base z={lo.z:+.4f} (0), "
                  f"footprint {hi.x - lo.x:.3f} x {hi.y - lo.y:.3f} m")
    ok &= 0.55 <= hi.z - lo.z <= 0.65 and abs(lo.z) < 1e-5
    report.append(f"tank diameter {2 * R_TANK:.3f} m (0.17-0.19)")
    # hose and nozzle clear the tank wall (hulls included)
    tank_r = lambda z: R_TANK + 0.0065 if 0.03 < z < Z_CYL else 0.0
    gap = min(math.hypot(p.x, p.y) - tank_r(p.z) for p in world_pts(hose_ob)
              if 0.03 < p.z < Z_CYL and not (BAND[0] - 0.01 < p.z < BAND[1] + 0.01))
    report.append(f"hose clearance to tank (outside the strap) {gap * 1000:.1f} mm")
    ok &= gap > 0.002
    # pivots
    report.append(f"pivots: Body={tuple(round(c, 3) for c in body_ob.matrix_world.translation)} (lower lever centre), "
                  f"Lever={tuple(round(c, 3) for c in lever_ob.matrix_world.translation)} (hinge), "
                  f"Pin={tuple(round(c, 3) for c in pin_ob.matrix_world.translation)} (shaft), "
                  f"Hose={tuple(round(c, 3) for c in hose_ob.matrix_world.translation)} (valve port), "
                  f"Nozzle_Ref={tuple(round(c, 3) for c in nozzle.matrix_world.translation)}")
    ok &= (lever_ob.matrix_world.translation - HINGE).length < 1e-6 and (nozzle.matrix_world.translation - NOZZLE).length < 1e-6
    # 12 deg squeeze of the trigger lever stays clear of the carrying lever
    rot = Matrix.Translation(HINGE) @ Matrix.Rotation(math.radians(12), 4, "Y") @ Matrix.Translation(-HINGE)
    tip_up = min((rot @ p).z for p in world_pts(lever_ob, hull=False) if p.x > 0.15)
    tip_lo = max(p.z for p in world_pts(body_ob, hull=False) if p.x > 0.15)
    report.append(f"lever squeezed 12 deg: tip gap {(tip_up - tip_lo) * 1000:.1f} mm to the carrying lever")
    ok &= tip_up > tip_lo
    report.append("labels/text: none modelled or painted (no INSTRUCTIONS sticker, logo, hose print, tag, dial text)")
    report.append("CHECKS PASS" if ok else "CHECKS FAIL")
    return "\n".join(report)


print(check())

# ------------------------------------------------------------------ export
bpy.ops.object.select_all(action="DESELECT")
for ob in PARTS + [nozzle]:
    ob.select_set(True)
bpy.ops.export_scene.fbx(filepath=os.path.join(HERE, "Extinguisher.fbx"), use_selection=True,
                         object_types={"MESH", "EMPTY"}, use_mesh_modifiers=True, mesh_smooth_type="FACE",
                         path_mode="COPY", embed_textures=True, add_leaf_bones=False, bake_anim=False)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "extinguisher.blend"))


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
sc.render.resolution_x, sc.render.resolution_y = 900, 1200
sh.background_type = "VIEWPORT"
sh.background_color = (0.62, 0.66, 0.72)
render("front", (0.02, -1.6, 0.30), (0.02, 0, 0.30), ortho=0.75)
render("three_quarter", (-0.75, -1.0, 0.62), (0.0, 0, 0.29))
render("side", (-1.6, 0.0, 0.30), (0, 0, 0.30), ortho=0.75)
