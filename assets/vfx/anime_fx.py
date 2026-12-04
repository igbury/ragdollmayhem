"""Anime "battlegrounds" VFX for Blender previews of Ragdoll Mayhem cinematics (EEVEE, Blender 5.x), from code.

The look Agor asked for "exactly" (vault: Anime/VFX w stylu battlegrounds - refka Haymaker (2026-12-02)):
three tones on every shape (a white-hot core, the colour, a thin black edge) under a bloom; black shards,
ink dots and dark twins as accents; see-through shapes in layers; a fast start and a long ragged dissolve.

Pieces (keyed in FILM seconds, positions in Blender coordinates, +Z up):
  swirl()        crescent ribbons spinning round a point (flat at a landing, upright round a hit)
  shards()       black splinters thrown up, tumbling, on twos
  dome()         a see-through shock bubble with a bright rim, a few frames
  ground_lines() energy tracks that crawl to an impact, flare, and stay as dark scorch
  wave()         a big liquid-chrome splash sheet
  halfrings()    half rings rolling over an impact
  fountains()    arcs of energy with dark twins that tear apart
  smoke()        flat two-grey puffs (billboards)
  dots()         black ink dots and white four-point stars
  impact_card()  2-3 frames over the shot: streaks, halftone dot bands, a glowing rhombus, a needle, black spikes
  aura()         upright crescents cycling round a figure, rising dots and stars
  bloom(scene)   the compositor glare that makes the whites glow
v7 (the fire-domain and red-orb references, vault: Anime/Refki VFX - domena ognia i czerwona kula):
  wipe()         a cut made through the effect: diagonal streaks in, cream and black streak cards, streaks out
  star_card()    climax cards of ragged four-point stars that die out in specks
  gather()       the power gathering: grey wind spiralling in, gold motes drawn in, a swelling core, a glint
  ring_draw()    a ring traced on the ground by a bright point, flaring, then imploding into its centre
  converge()     motes sucked into a point in a few frames (the implosion before the blow)
  pillar()       a column of light that thins to a hairline as it dies
  black_burst()  a black spiky starburst with gold slashes, in colour, re-dealt for 3 frames
  mat_accent()   the sparse crimson-violet accent ribbon; ground_lines(implode_at=) sucks tracks into the blow
Every effect material ends in a Mix(Transparent, look) node marked fx_alpha: comic_fx.comicify() wraps only
the look, so an effect keeps its shape in the impact cards. Objects carry afx_* custom properties that the
materials read (reveal / erase along a ribbon, ragged dissolve, glow, alpha, burn to scorch).

Gallery (a side-on test of one full blow, like the reference):
  Blender -b -P assets/vfx/anime_fx.py -- --frames DIR
"""
import math
import random
import sys

import bpy
import bmesh
from mathutils import Quaternion, Vector

FPS = 30
PREFIX = "AFX_"
# the gold version of the reference's blue (Agor, 2026-12-02): sRGB 0-255
PALETTE = dict(core=(255, 250, 236), mid=(255, 186, 48), edge=(240, 96, 10), ink=(14, 9, 6), scorch=(52, 26, 10),
               smoke=(112, 110, 124), smoke_dark=(74, 72, 88), star=(255, 252, 240),
               # v7 (the fire / red-orb references, 2026-12-02): a sparse hot accent inside the gold, cream for cards
               acc_core=(255, 228, 242), acc_mid=(214, 32, 86), acc_edge=(110, 24, 150), cream=(255, 243, 212),
               chrome_lit=(255, 222, 150), chrome=(214, 132, 34), chrome_dark=(110, 52, 12))  # the liquid wave's body
PROPS = dict(afx_reveal=1.0, afx_erase=0.0, afx_dissolve=0.0, afx_glow=1.0, afx_alpha=1.0, afx_burn=0.0, afx_seed=0.0)
_MATS, _MESHES = {}, {}


def frame(t):
    return int(math.floor(t * FPS + 0.5 + 1e-6)) + 1


def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgba(name):
    return tuple(lin(v) for v in PALETTE[name]) + (1.0,)


def ease_out(x, p=3.0):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** p


# Materials -----------------------------------------------------------------------------------------------
def _in(nt, sock, v):
    if isinstance(v, bpy.types.NodeSocket):
        nt.links.new(v, sock)
    else:
        sock.default_value = v


def _math(nt, op, a, b=None, clamp=False):
    nd = nt.nodes.new("ShaderNodeMath")
    nd.operation, nd.use_clamp = op, clamp
    _in(nt, nd.inputs[0], a)
    if b is not None:
        _in(nt, nd.inputs[1], b)
    return nd.outputs[0]


def _attr(nt, name):
    nd = nt.nodes.new("ShaderNodeAttribute")
    nd.attribute_type, nd.attribute_name = "OBJECT", name
    return nd.outputs["Fac"]


def _ramp(nt, x, stops, interp="CONSTANT"):
    nd = nt.nodes.new("ShaderNodeValToRGB")
    cr = nd.color_ramp
    cr.interpolation = interp
    while len(cr.elements) > 1:
        cr.elements.remove(cr.elements[-1])
    cr.elements[0].position, cr.elements[0].color = stops[0]
    for pos, col in stops[1:]:
        cr.elements.new(pos).color = col
    _in(nt, nd.inputs[0], x)
    return nd


def _noise(nt, vec, scale, detail, w):
    nd = nt.nodes.new("ShaderNodeTexNoise")
    nd.noise_dimensions = "4D"
    nt.links.new(vec, nd.inputs["Vector"])
    nd.inputs["Scale"].default_value = scale
    nd.inputs["Detail"].default_value = detail
    _in(nt, nd.inputs["W"], w)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    nt.links.new(nd.outputs["Fac"], mr.inputs["Value"])
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.3, 0.7
    return mr.outputs["Result"]


def _vmul(nt, v, s):
    nd = nt.nodes.new("ShaderNodeVectorMath")
    nd.operation = "MULTIPLY"
    nt.links.new(v, nd.inputs[0])
    nd.inputs[1].default_value = s
    return nd.outputs[0]


def _new_mat(name):
    old = bpy.data.materials.get(PREFIX + name)
    if old:
        bpy.data.materials.remove(old)
    m = bpy.data.materials.new(PREFIX + name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    m.surface_render_method = "BLENDED"
    m.use_backface_culling = False
    try:
        m.use_transparency_overlap = True
    except AttributeError:
        pass
    m.diffuse_color = rgba("mid")
    return m, nt, out


def _finish(m, nt, out, colour, strength, alpha):
    em = nt.nodes.new("ShaderNodeEmission")
    _in(nt, em.inputs["Color"], colour)
    _in(nt, em.inputs["Strength"], strength)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix["fx_alpha"] = 1  # comic_fx wraps input 2 (the look), the alpha stays outside
    _in(nt, mix.inputs[0], alpha)
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    _MATS[m.name] = m
    return m


def _ribbon_alpha(nt, noise_scale=(7.0, 2.0, 1.0), edge_bias=0.35, detail=3.0):
    """u along the ribbon, v across: shown where erase <= u <= reveal, torn by a ragged dissolve (edges first)."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs[0])
    u, v = sep.outputs[0], sep.outputs[1]
    d = _math(nt, "MULTIPLY", _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", v, 0.5)), 2.0)  # 0 middle, 1 edge
    # v7: the reveal / erase front is torn, not a straight cut (the fire reference's ribbons end in rags)
    rag_u = _noise(nt, _vmul(nt, tc.outputs["UV"], (2.0, 9.0, 1.0)), 1.0, 2.0, _math(nt, "ADD", _attr(nt, "afx_seed"), 1.7))
    ur = _math(nt, "ADD", u, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", rag_u, 0.5), 0.14))
    a_rev = _math(nt, "LESS_THAN", ur, _math(nt, "ADD", _attr(nt, "afx_reveal"), 1e-4))
    a_er = _math(nt, "GREATER_THAN", ur, _math(nt, "SUBTRACT", _attr(nt, "afx_erase"), 1e-4))
    nz = _noise(nt, _vmul(nt, tc.outputs["UV"], noise_scale), 1.0, detail, _attr(nt, "afx_seed"))
    rag = _math(nt, "SUBTRACT", nz, _math(nt, "MULTIPLY", d, edge_bias))
    thr = _math(nt, "SUBTRACT", _math(nt, "MULTIPLY", _attr(nt, "afx_dissolve"), 1.0 + edge_bias + 0.05), edge_bias + 0.02)
    a_dis = _math(nt, "GREATER_THAN", rag, thr)
    a = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", a_rev, a_er), _math(nt, "MULTIPLY", a_dis, _attr(nt, "afx_alpha")))
    return u, v, d, a


def _bands(nt, d, stops):
    """Colour and emission strength in hard bands across the ribbon: stops [(d, palette name, strength)]."""
    col = _ramp(nt, d, [(p, rgba(c)) for p, c, s in stops])
    stren = _ramp(nt, d, [(p, (s / 10, s / 10, s / 10, 1.0)) for p, c, s in stops])
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(stren.outputs["Color"], bw.inputs[0])
    return col.outputs["Color"], _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", bw.outputs[0], 10.0), _attr(nt, "afx_glow"))


# a thin white-hot core, wide saturated colour (strength near 1 keeps it gold, not clipped to yellow-white)
ENERGY_BANDS = [(0.0, "core", 3.5), (0.22, "mid", 1.15), (0.6, "edge", 1.35), (0.84, "ink", 0.0)]
INK_BANDS = [(0.0, "ink", 0.0), (0.88, "edge", 0.8)]


def mat_energy():
    if PREFIX + "Energy" in _MATS:
        return _MATS[PREFIX + "Energy"]
    m, nt, out = _new_mat("Energy")
    u, v, d, a = _ribbon_alpha(nt)
    col, s = _bands(nt, d, ENERGY_BANDS)
    return _finish(m, nt, out, col, s, a)


def mat_ink():  # dark twins and shards: black with a thin glowing rim, torn in bigger tatters
    if PREFIX + "Ink" in _MATS:
        return _MATS[PREFIX + "Ink"]
    m, nt, out = _new_mat("Ink")
    u, v, d, a = _ribbon_alpha(nt, noise_scale=(4.0, 1.5, 1.0), edge_bias=0.25, detail=4.0)
    col, s = _bands(nt, d, INK_BANDS)
    return _finish(m, nt, out, col, s, a)


def mat_line():  # ground energy lines: energy bands that burn down to scorch
    if PREFIX + "Line" in _MATS:
        return _MATS[PREFIX + "Line"]
    m, nt, out = _new_mat("Line")
    u, v, d, a = _ribbon_alpha(nt, noise_scale=(30.0, 2.0, 1.0))
    col, s = _bands(nt, d, [(0.0, "core", 4.0), (0.28, "mid", 1.2), (0.62, "edge", 1.35), (0.82, "ink", 0.0)])
    burn = _attr(nt, "afx_burn")
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    nt.links.new(burn, mx.inputs["Factor"])
    nt.links.new(col, mx.inputs[6])
    mx.inputs[7].default_value = rgba("scorch")
    s = _math(nt, "MULTIPLY", s, _math(nt, "SUBTRACT", 1.0, burn))
    s = _math(nt, "ADD", s, _math(nt, "MULTIPLY", burn, 0.35))  # scorch: flat, faintly lit
    return _finish(m, nt, out, mx.outputs[2], s, a)


def mat_chrome():  # the liquid wave: cream with dark gold blotches, white glints, a black edge
    if PREFIX + "Chrome" in _MATS:
        return _MATS[PREFIX + "Chrome"]
    m, nt, out = _new_mat("Chrome")
    u, v, d, a = _ribbon_alpha(nt, noise_scale=(5.0, 2.0, 1.0), edge_bias=0.3)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    blot = _noise(nt, _vmul(nt, tc.outputs["UV"], (3.0, 7.0, 1.0)), 1.0, 2.0, _math(nt, "ADD", _attr(nt, "afx_seed"), 3.1))
    glint = _noise(nt, _vmul(nt, tc.outputs["UV"], (14.0, 2.5, 1.0)), 1.0, 1.0, _math(nt, "ADD", _attr(nt, "afx_seed"), 7.7))
    base = _ramp(nt, blot, [(0.0, rgba("core")), (0.42, rgba("chrome_lit")), (0.62, rgba("chrome")), (0.8, rgba("chrome_dark"))])
    col = nt.nodes.new("ShaderNodeMix")
    col.data_type = "RGBA"
    hi = _math(nt, "GREATER_THAN", glint, 0.78)
    nt.links.new(hi, col.inputs["Factor"])
    nt.links.new(base.outputs["Color"], col.inputs[6])
    col.inputs[7].default_value = rgba("core")
    edge = _math(nt, "GREATER_THAN", d, 0.88)
    col2 = nt.nodes.new("ShaderNodeMix")
    col2.data_type = "RGBA"
    nt.links.new(edge, col2.inputs["Factor"])
    nt.links.new(col.outputs[2], col2.inputs[6])
    col2.inputs[7].default_value = rgba("ink")
    s = _math(nt, "ADD", 1.05, _math(nt, "MULTIPLY", hi, 3.0))
    s = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", s, _math(nt, "SUBTRACT", 1.0, edge)), _attr(nt, "afx_glow"))
    return _finish(m, nt, out, col2.outputs[2], s, _math(nt, "MULTIPLY", a, 0.6))


def mat_dome():  # see-through bubble: only the rim shows, bright
    if PREFIX + "Dome" in _MATS:
        return _MATS[PREFIX + "Dome"]
    m, nt, out = _new_mat("Dome")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    rim = _math(nt, "POWER", lw.outputs["Facing"], 3.5)
    col = _ramp(nt, rim, [(0.0, rgba("mid")), (0.6, rgba("core"))], "LINEAR")
    a = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", rim, 0.75, clamp=True), _attr(nt, "afx_alpha"))
    return _finish(m, nt, out, col.outputs["Color"], _math(nt, "MULTIPLY", 2.2, _attr(nt, "afx_glow")), a)


def mat_smoke():  # flat two-grey puffs, ragged as they go
    if PREFIX + "Smoke" in _MATS:
        return _MATS[PREFIX + "Smoke"]
    m, nt, out = _new_mat("Smoke")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    blot = _noise(nt, _vmul(nt, tc.outputs["Object"], (1.6, 1.6, 1.6)), 1.0, 2.0, _attr(nt, "afx_seed"))
    col = _ramp(nt, blot, [(0.0, rgba("smoke")), (0.58, rgba("smoke_dark"))])
    rag = _noise(nt, _vmul(nt, tc.outputs["Object"], (3.0, 3.0, 3.0)), 1.0, 3.0, _math(nt, "ADD", _attr(nt, "afx_seed"), 5.0))
    alive = _math(nt, "GREATER_THAN", rag, _math(nt, "SUBTRACT", _math(nt, "MULTIPLY", _attr(nt, "afx_dissolve"), 1.05), 0.02))
    a = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", alive, 0.62), _attr(nt, "afx_alpha"))
    return _finish(m, nt, out, col.outputs["Color"], 1.0, a)


def mat_flat(name, colour, strength):  # dots, stars, the card's pieces
    key = PREFIX + "Flat" + name
    if key in _MATS:
        return _MATS[key]
    m, nt, out = _new_mat("Flat" + name)
    return _finish(m, nt, out, rgba(colour) if isinstance(colour, str) else colour,
                   _math(nt, "MULTIPLY", strength, _attr(nt, "afx_glow")), _attr(nt, "afx_alpha"))


# Meshes (unit size; objects scale them) --------------------------------------------------------------------
def _strip(name, pts, sides, widths):
    """A ribbon through pts widened along sides by widths: UV u along it, v across."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new()
    left = [bm.verts.new(p - s * max(w, 1e-3) / 2) for p, s, w in zip(pts, sides, widths)]
    right = [bm.verts.new(p + s * max(w, 1e-3) / 2) for p, s, w in zip(pts, sides, widths)]
    n = len(pts)
    for i in range(n - 1):
        f = bm.faces.new((left[i], right[i], right[i + 1], left[i + 1]))
        u0, u1 = i / (n - 1), (i + 1) / (n - 1)
        for loop, c in zip(f.loops, ((u0, 0.0), (u0, 1.0), (u1, 1.0), (u1, 0.0))):
            loop[uv].uv = c
    me = bpy.data.meshes.new(PREFIX + name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat_energy())
    return me


def crescent_mesh(span=160, width=0.2, seg=28):
    """An arc of radius 1 in the XY plane from angle 0 to span: thin tail at u=0, a pointed, fuller head at u=1."""
    key = ("cres", span, width, seg)
    if key not in _MESHES:
        pts, sides, ws = [], [], []
        for i in range(seg + 1):
            u = i / seg
            a = math.radians(span) * u
            r = Vector((math.cos(a), math.sin(a), 0))
            pts.append(r)
            sides.append(r)
            ws.append(width * math.sin(math.pi * u) ** 0.8 * (0.3 + 0.7 * u))
        _MESHES[key] = _strip("Crescent_%d_%d" % (span, int(width * 100)), pts, sides, ws)
    return _MESHES[key]


def rhombus_mesh(width=0.14, seg=64, p=1.25):
    """A hollow rhombus with rounded corners (a superellipse), radius 1, constant band width."""
    if ("rhombus", width) not in _MESHES:
        pts, sides = [], []
        for i in range(seg + 1):
            a = 2 * math.pi * i / seg
            c, s_ = math.cos(a), math.sin(a)
            v = Vector((math.copysign(abs(c) ** (2 / p), c), math.copysign(abs(s_) ** (2 / p), s_), 0))
            pts.append(v)
            sides.append(Vector((c, s_, 0)))
        _MESHES[("rhombus", width)] = _strip("Rhombus", pts, sides, [width] * (seg + 1))
    return _MESHES[("rhombus", width)]


def arc_mesh(width=0.16, seg=24):
    """A fountain: from the origin up to height 1 and down at x = 1, in the XZ plane, widest at the top."""
    key = ("arc", width)
    if key not in _MESHES:
        pts, sides, ws = [], [], []
        for i in range(seg + 1):
            u = i / seg
            pts.append(Vector((u, 0, 4 * u * (1 - u))))
            tan = Vector((1, 0, 4 - 8 * u)).normalized()
            sides.append(Vector((-tan.z, 0, tan.x)))
            ws.append(width * math.sin(math.pi * min(1.0, u * 1.08)) ** 0.7 * (0.5 + 0.5 * math.sin(math.pi * u)))
        _MESHES[key] = _strip("Arc_%d" % int(width * 100), pts, sides, ws)
    return _MESHES[key]


def shard_mesh(k):
    key = ("shard", k)
    if key not in _MESHES:
        r = random.Random(900 + k)
        bend = r.uniform(-0.15, 0.15)
        pts = [Vector((bend * u * u, 0, u)) for u in (0.0, 0.35, 0.7, 1.0)]
        _MESHES[key] = _strip("Shard%d" % k, pts, [Vector((1, 0, 0))] * 4, [r.uniform(0.14, 0.24) * (1 - u) for u in (0.0, 0.35, 0.7, 1.0)])
    return _MESHES[key]


def line_mesh(name, a, b, width, bend, seg=40):
    """A ground track from a to b (Blender, on the ground plane), bowed sideways by bend, full width at b."""
    side = (b - a).cross(Vector((0, 0, 1))).normalized()
    mid = (a + b) / 2 + side * bend
    pts, sides, ws = [], [], []
    for i in range(seg + 1):
        u = i / seg
        p = a * (1 - u) ** 2 + mid * 2 * u * (1 - u) + b * u * u
        tan = (mid - a) * 2 * (1 - u) + (b - mid) * 2 * u
        pts.append(p)
        sides.append(tan.cross(Vector((0, 0, 1))).normalized())
        ws.append(width * min(1.0, u * 4) * (0.8 + 0.2 * math.sin(9 * u)))
    me = _strip(name, pts, sides, ws)
    me.materials[0] = mat_line()
    return me


def wave_mesh(span=80, seg_u=28, seg_v=12):
    """A breaking wave: a hooked profile swept round an arc of radius 1, tapered at both ends; u along the arc,
    v up the profile (0 at the ground, 1 at the curling lip)."""
    key = ("wave", span)
    if key not in _MESHES:
        prof = [(0.0, 0.0), (0.04, 0.3), (0.09, 0.6), (0.17, 0.84), (0.29, 0.99), (0.41, 1.02), (0.5, 0.92), (0.53, 0.8)]
        res = []
        for j in range(seg_v + 1):
            x = j / seg_v * (len(prof) - 1)
            i0 = min(int(x), len(prof) - 2)
            f = x - i0
            res.append((prof[i0][0] * (1 - f) + prof[i0 + 1][0] * f, prof[i0][1] * (1 - f) + prof[i0 + 1][1] * f))
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new()
        grid = []
        for i in range(seg_u + 1):
            u = i / seg_u
            a = math.radians(span) * (u - 0.5)
            taper = math.sin(math.pi * u) ** 0.8
            grid.append([bm.verts.new(((1 + r * 0.6 * taper) * math.cos(a), (1 + r * 0.6 * taper) * math.sin(a), h * taper)) for r, h in res])
        for i in range(seg_u):
            for j in range(seg_v):
                f = bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
                for loop, c in zip(f.loops, ((i / seg_u, j / seg_v), ((i + 1) / seg_u, j / seg_v), ((i + 1) / seg_u, (j + 1) / seg_v), (i / seg_u, (j + 1) / seg_v))):
                    loop[uv].uv = c
        me = bpy.data.meshes.new(PREFIX + "Wave%d" % span)
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(mat_chrome())
        _MESHES[key] = me
    return _MESHES[key]


def _disc_mesh(name, radii, mat):
    bm = bmesh.new()
    c = bm.verts.new((0, 0, 0))
    ring = [bm.verts.new((r * math.cos(2 * math.pi * i / len(radii)), r * math.sin(2 * math.pi * i / len(radii)), 0)) for i, r in enumerate(radii)]
    for i in range(len(ring)):
        bm.faces.new((c, ring[i], ring[(i + 1) % len(ring)]))
    me = bpy.data.meshes.new(PREFIX + name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


def puff_mesh(k):
    key = ("puff", k)
    if key not in _MESHES:
        r = random.Random(400 + k)
        ph, lobes = r.uniform(0, 6.28), r.randint(5, 7)
        _MESHES[key] = _disc_mesh("Puff%d" % k, [0.8 + 0.3 * abs(math.sin(lobes * math.pi * i / 48 + ph)) + r.uniform(-0.04, 0.04) for i in range(48)], mat_smoke())
    return _MESHES[key]


def dot_mesh():
    if "dot" not in _MESHES:
        _MESHES["dot"] = _disc_mesh("Dot", [1.0] * 12, mat_flat("Ink", "ink", 0.0))
    return _MESHES["dot"]


def star_mesh():
    if "star" not in _MESHES:
        _MESHES["star"] = _disc_mesh("Star", [1.0 if i % 2 == 0 else 0.2 for i in range(8)], mat_flat("Star", "star", 6.0))
    return _MESHES["star"]


def dome_mesh():
    if "dome" not in _MESHES:
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1.0)
        me = bpy.data.meshes.new(PREFIX + "Dome")
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(mat_dome())
        _MESHES["dome"] = me
    return _MESHES["dome"]


# Objects and keys ------------------------------------------------------------------------------------------
_COUNT = [0]


def _obj(col, name, data, loc=(0, 0, 0), parent=None, mat=None, seed=None):
    _COUNT[0] += 1
    ob = bpy.data.objects.new("%s%s_%d" % (PREFIX, name, _COUNT[0]), data)
    col.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    ob.rotation_mode = "QUATERNION"
    for k, v in PROPS.items():
        ob[k] = v
    ob["afx_seed"] = float(seed if seed is not None else _COUNT[0] % 97) * 1.37
    try:
        ob.visible_shadow = False  # light, not matter: effects never cast shadows (v7)
    except AttributeError:
        pass
    if mat is not None and data is not None:
        ob.material_slots[0].link = "OBJECT"
        ob.material_slots[0].material = mat
    return ob


def empty(col, name, loc=(0, 0, 0), parent=None):
    return _obj(col, name, None, loc, parent)


def key(ob, prop, f, v):
    ob[prop] = v
    ob.keyframe_insert('["%s"]' % prop, frame=f)


def keys(ob, prop, pairs):
    for f, v in pairs:
        key(ob, prop, f, v)


def key_tf(ob, f, loc=None, rot=None, scale=None):
    if loc is not None:
        ob.location = loc
        ob.keyframe_insert("location", frame=f)
    if rot is not None:
        ob.rotation_quaternion = rot
        ob.keyframe_insert("rotation_quaternion", frame=f)
    if scale is not None:
        ob.scale = (scale, scale, scale) if isinstance(scale, (int, float)) else scale
        ob.keyframe_insert("scale", frame=f)


def _fcurves(ob):
    ad = ob.animation_data
    if not ad or not ad.action:
        return []
    out = []
    try:
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
    except AttributeError:
        out = list(ad.action.fcurves)
    return out


def interp(ob, mode, props=None):
    """props None: every channel; else only channels whose path starts with one of props."""
    for fc in _fcurves(ob):
        if props is None or any(fc.data_path.startswith(p) for p in props):
            for kp in fc.keyframe_points:
                kp.interpolation = mode


def life(ob, f0, f1):
    """Rendered only from frame f0 to f1 (a hidden effect costs nothing)."""
    for f, h in ((1, True), (f0, False), (f1 + 1, True)):
        if f >= 1:
            ob.hide_render = h
            ob.keyframe_insert("hide_render", frame=f)
            ob.hide_viewport = h
            ob.keyframe_insert("hide_viewport", frame=f)


def billboard(ob, cam):
    c = ob.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = cam, "TRACK_Z", "UP_Y"


def _ribbon_life(ob, f0, L, reveal=3, erase_from=0.3, dissolve_from=0.45, glow=2.2, dissolve_to=0.95):
    keys(ob, "afx_reveal", [(f0, 0.0), (f0 + max(1, reveal // 2), 0.55), (f0 + reveal, 1.0)])
    keys(ob, "afx_erase", [(f0, 0.0), (f0 + int(erase_from * L), 0.0), (f0 + L, 1.0)])
    keys(ob, "afx_dissolve", [(f0, 0.0), (f0 + int(dissolve_from * L), 0.0), (f0 + L, dissolve_to)])
    keys(ob, "afx_glow", [(f0, glow), (f0 + 4, 1.0)])
    life(ob, f0, f0 + L)


def _quat_z_to(axis):
    axis = Vector(axis).normalized()
    return Vector((0, 0, 1)).rotation_difference(axis)


# Effects ---------------------------------------------------------------------------------------------------
def swirl(col, at, t, size=1.0, n=10, life_s=1.0, axis=(0, 0, 1), tilt=22.0, upright=False, lift=0.25, spin=1.0,
          width=1.0, stagger=0.25, seed=0, mat=None):
    """Crescents spinning round `at` about `axis`: flat (a landing) or upright (round a hit, a figure)."""
    r = random.Random(seed)
    root = empty(col, "Swirl", at)
    root.rotation_quaternion = _quat_z_to(axis)
    f0 = frame(t)
    sign = 1 if seed % 2 else -1
    for k in range(n):
        me = crescent_mesh(int(r.uniform(11, 23)) * 10, round(r.uniform(0.13, 0.26) * width, 2))
        ob = _obj(col, "Cres", me, parent=root, mat=mat, seed=seed * 31 + k)
        rad = size * r.uniform(0.55, 1.2)
        a0 = r.uniform(0, 2 * math.pi)
        tax = Vector((math.cos(a0 + math.pi / 2), math.sin(a0 + math.pi / 2), 0))
        q_tilt = Quaternion(tax, math.radians((90 if upright else 0) + r.uniform(-tilt, tilt)))
        z0 = size * lift * r.uniform(0, 1) if not upright else size * r.uniform(-0.35, 0.35)
        d0 = f0 + int(r.uniform(0, stagger * life_s * FPS))
        L = max(6, int(life_s * FPS * r.uniform(0.7, 1.1)))
        turn = sign * spin * r.uniform(1.6, 3.2)
        for j in range(0, L + 2, 2):  # transforms on twos
            x = min(1.0, j / L)
            q = Quaternion((0, 0, 1), a0 + turn * ease_out(x)) @ q_tilt
            key_tf(ob, d0 + j, loc=(0, 0, z0 + size * 0.15 * x), rot=q, scale=rad * (0.55 + 0.6 * ease_out(x, 2)))
        _ribbon_life(ob, d0, L)
        interp(ob, "CONSTANT", ("location", "rotation", "scale"))
        interp(ob, "LINEAR", ('["',))
    return root


def shards(col, at, t, size=1.0, n=10, life_s=0.9, cone=55.0, speed=1.0, seed=0):
    """Black splinters thrown up and out from `at`, tumbling and falling, on twos."""
    r = random.Random(seed)
    f0 = frame(t)
    at = Vector(at)
    for k in range(n):
        ob = _obj(col, "Shard", shard_mesh(k % 6), at, mat=mat_ink(), seed=seed * 17 + k)
        az, el = r.uniform(0, 2 * math.pi), math.radians(90 - r.uniform(0, cone))
        v = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))) * size * r.uniform(6, 11) * speed
        g = 22.0 * size
        spin_ax = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))).normalized()
        w = r.uniform(4, 10)
        sz = size * r.uniform(2.6, 5.0)
        L = int(life_s * FPS * r.uniform(0.7, 1.1))
        for j in range(0, L + 2, 2):
            dt = j / FPS
            x = min(1.0, j / L)
            p = at + v * dt + Vector((0, 0, -0.5 * g * dt * dt))
            p.z = max(p.z, at.z)
            key_tf(ob, f0 + j, loc=p, rot=Quaternion(spin_ax, w * dt), scale=sz * (1.0 if x < 0.65 else max(0.0, (1 - x) / 0.35)))
        life(ob, f0, f0 + L)
        interp(ob, "CONSTANT")


def dome(col, at, t, size=1.0, dur=0.15, squash=0.8, seed=0):
    ob = _obj(col, "Dome", dome_mesh(), at, seed=seed)
    f0, L = frame(t), max(3, int(dur * FPS))
    for j in range(0, L * 2 + 1):
        x = min(1.0, j / L)
        s = size * (0.25 + 0.85 * ease_out(x, 2.5))
        key_tf(ob, f0 + j, scale=(s, s, s * squash))
    keys(ob, "afx_alpha", [(f0, 1.0), (f0 + L // 2, 1.0), (f0 + 2 * L, 0.0)])
    keys(ob, "afx_glow", [(f0, 1.8), (f0 + L, 1.0)])
    life(ob, f0, f0 + 2 * L)
    interp(ob, "LINEAR")


def ground_lines(col, starts, end, t0, t1, width=0.5, t_flash=None, burn_at=None, burn_len=0.6, fade_len=1.4,
                 bend=0.15, z=0.2, ease=1.6, implode_at=None, implode_frames=4, seed=0):
    """Energy tracks from each start to `end`, crawling there between t0 and t1 (faster at the end), a flare on
    the blow (t_flash), then burnt down to dark scorch that fades. implode_at (v7, the red-orb reference): instead
    of burning, at that time each track is sucked into `end` in implode_frames and is gone."""
    r = random.Random(seed)
    end = Vector(end)
    t_flash = t1 if t_flash is None else t_flash
    burn_at = t_flash + 0.5 if burn_at is None else burn_at
    for k, s in enumerate(starts):
        s = Vector(s)
        a, b = Vector((s.x, s.y, end.z + z)), Vector((end.x, end.y, end.z + z))
        me = line_mesh("Line%d_%d" % (seed, k), a, b, width * r.uniform(0.7, 1.2), (b - a).length * bend * r.uniform(-1, 1))
        ob = _obj(col, "Line", me, mat=mat_line(), seed=seed * 13 + k)
        f0, f1 = frame(t0 + r.uniform(0, 0.06)), frame(t1)
        rev = [(f0 + j, ((j / max(1, f1 - f0)) ** ease)) for j in range(0, f1 - f0 + 1)]
        keys(ob, "afx_reveal", rev)
        if implode_at is not None:
            fi = frame(implode_at)
            keys(ob, "afx_glow", [(f0, 1.0), (f1, 1.4), (fi, 2.6)])
            keys(ob, "afx_erase", [(f0, 0.0), (fi, 0.0), (fi + implode_frames, 1.0)])
            life(ob, f0, fi + implode_frames - 1)
            interp(ob, "LINEAR")
            continue
        ff, fb = frame(t_flash), frame(burn_at)
        keys(ob, "afx_glow", [(f0, 1.0), (ff - 1, 1.2), (ff, 3.0), (ff + 5, 1.5), (fb, 1.2)])
        keys(ob, "afx_burn", [(fb, 0.0), (frame(burn_at + burn_len), 1.0)])
        fe = frame(burn_at + burn_len)
        keys(ob, "afx_dissolve", [(fe, 0.0), (frame(burn_at + burn_len + fade_len), 0.97)])
        life(ob, f0, frame(burn_at + burn_len + fade_len))
        interp(ob, "LINEAR")


def wave(col, at, t, size=1.0, direction=0.0, life_s=0.7, height=1.0, push=0.35, span=80, seed=0):
    """A liquid-chrome splash sheet round `at`, facing outwards at angle `direction` (radians, about +Z)."""
    ob = _obj(col, "Wave", wave_mesh(span), at, mat=mat_chrome(), seed=seed)
    f0, L = frame(t), max(6, int(life_s * FPS))
    out = Vector((math.cos(direction), math.sin(direction), 0))
    for j in range(0, L + 2, 2):
        x = min(1.0, j / L)
        s = size * (0.6 + 0.55 * ease_out(x, 2.5))
        key_tf(ob, f0 + j, loc=Vector(at) + out * size * push * ease_out(x), rot=Quaternion((0, 0, 1), direction),
               scale=(s, s, s * height * (0.7 + 0.5 * ease_out(x))))
    keys(ob, "afx_reveal", [(f0, 0.25), (f0 + 2, 0.7), (f0 + 4, 1.0)])
    keys(ob, "afx_erase", [(f0, 0.0), (f0 + int(0.45 * L), 0.0), (f0 + L, 1.0)])
    keys(ob, "afx_dissolve", [(f0, 0.0), (f0 + int(0.4 * L), 0.0), (f0 + L, 0.9)])
    keys(ob, "afx_glow", [(f0, 1.6), (f0 + 4, 1.0)])
    life(ob, f0, f0 + L)
    interp(ob, "CONSTANT", ("location", "rotation", "scale"))
    interp(ob, "LINEAR", ('["',))


def _side_to(at, face):
    view = Vector(face) - Vector(at)
    view.z = 0
    return view.normalized().cross(Vector((0, 0, 1))).normalized() if view.length > 1e-4 else Vector((1, 0, 0))


def halfrings(col, at, t, size=1.0, n=2, face=(0, -10, 2), life_s=0.45, seed=0):
    """Half rings arching over `at`, rolling over towards `face` (the camera's eye)."""
    r = random.Random(seed)
    side = _side_to(at, face)
    yaw = math.atan2(side.y, side.x)
    f0 = frame(t)
    for k in range(n):
        d0, L = f0 + k * 2, max(6, int(life_s * FPS * r.uniform(0.85, 1.15)))
        sz = size * r.uniform(0.8, 1.2)
        for twin in (False, True):
            ob = _obj(col, "HalfRing", crescent_mesh(180, 0.2 if twin else 0.16), at, mat=mat_ink() if twin else mat_energy(),
                      seed=seed * 7 + k * 2 + twin)
            for j in range(0, L + 2, 2):
                x = min(1.0, j / L)
                roll = math.radians(-70 + 140 * ease_out(x, 1.6) + (9 if twin else 0)) * (1 if k % 2 == 0 else -1)
                q = Quaternion((0, 0, 1), yaw) @ Quaternion((1, 0, 0), math.pi / 2 + roll)
                key_tf(ob, d0 + j, rot=q, scale=sz * (0.7 + 0.45 * ease_out(x)) * (1.03 if twin else 1.0))
            keys(ob, "afx_alpha", [(d0, 0.85 if twin else 0.7)])
            _ribbon_life(ob, d0, L, reveal=3, erase_from=0.45, dissolve_from=0.3 if twin else 0.5)
            interp(ob, "CONSTANT", ("location", "rotation", "scale"))
            interp(ob, "LINEAR", ('["',))


def fountains(col, at, t, size=1.0, n=6, face=(0, -10, 2), spread=1.0, life_s=0.6, seed=0):
    """A row of energy arcs across the view at `at`, each with a dark twin that tears apart."""
    r = random.Random(seed)
    side = _side_to(at, face)
    f0 = frame(t)
    for k in range(n):
        off = (k - (n - 1) / 2) * spread * size * 0.45 + r.uniform(-0.1, 0.1) * size
        base = Vector(at) + side * off
        dirn = side if r.random() < 0.5 else -side
        yaw = math.atan2(dirn.y, dirn.x)
        D, H = size * r.uniform(0.35, 0.6), size * r.uniform(0.55, 0.95)
        d0, L = f0 + int(r.uniform(0, 0.15) * FPS), max(8, int(life_s * FPS * r.uniform(0.8, 1.15)))
        for twin in (False, True):
            ob = _obj(col, "Fount", arc_mesh(0.42 if twin else 0.16), base - dirn * (0.1 * size if twin else 0),
                      mat=mat_ink() if twin else mat_energy(), seed=seed * 19 + k * 2 + twin)
            ob.rotation_quaternion = Quaternion((0, 0, 1), yaw)
            sc = 1.15 if twin else 1.0
            ob.scale = (D * sc, D * sc, H * sc)
            lag = 1 if twin else 0
            keys(ob, "afx_reveal", [(d0 + lag, 0.0), (d0 + lag + 3, 0.6), (d0 + lag + 6, 1.0)])
            keys(ob, "afx_erase", [(d0, 0.0), (d0 + int(0.4 * L) + lag, 0.0), (d0 + L + lag, 1.0)])
            if twin:
                keys(ob, "afx_dissolve", [(d0, 0.1), (d0 + int(0.3 * L), 0.25), (d0 + L + 2, 0.97)])
            else:
                keys(ob, "afx_dissolve", [(d0, 0.0), (d0 + int(0.5 * L), 0.0), (d0 + L, 0.9)])
                keys(ob, "afx_glow", [(d0, 2.0), (d0 + 4, 1.0)])
            life(ob, d0, d0 + L + 2)
            interp(ob, "LINEAR")


def smoke(col, cam, at, t, size=1.0, n=5, life_s=1.6, rise=0.5, spread=1.0, seed=0):
    """Flat two-grey puffs round `at`, growing, drifting up, tearing apart."""
    r = random.Random(seed)
    f0 = frame(t)
    for k in range(n):
        a = r.uniform(0, 2 * math.pi)
        p0 = Vector(at) + Vector((math.cos(a), math.sin(a), 0)) * size * spread * r.uniform(0.1, 0.7) + Vector((0, 0, size * 0.3))
        ob = _obj(col, "Puff", puff_mesh(k % 5), p0, mat=mat_smoke(), seed=seed * 23 + k)
        billboard(ob, cam)
        d0, L = f0 + int(r.uniform(0, 0.12) * FPS), int(life_s * FPS * r.uniform(0.8, 1.15))
        sz = size * r.uniform(0.45, 0.8)
        for j in range(0, L + 2, 2):
            x = min(1.0, j / L)
            key_tf(ob, d0 + j, loc=p0 + Vector((math.cos(a), math.sin(a), 0)) * size * 0.3 * ease_out(x) + Vector((0, 0, size * rise * x)),
                   scale=sz * (0.35 + 0.75 * ease_out(x, 2.5)))
        keys(ob, "afx_dissolve", [(d0, 0.0), (d0 + int(0.45 * L), 0.05), (d0 + L, 1.0)])
        life(ob, d0, d0 + L)
        interp(ob, "CONSTANT", ("location", "scale"))
        interp(ob, "LINEAR", ('["',))


def dots(col, cam, at, t, size=1.0, n=14, life_s=0.9, stars=0.4, speed=1.0, seed=0):
    """Black ink dots and white four-point stars thrown from `at`, on twos."""
    r = random.Random(seed)
    f0 = frame(t)
    for k in range(n):
        star = r.random() < stars
        ob = _obj(col, "Star" if star else "Dot", star_mesh() if star else dot_mesh(), at, seed=seed * 29 + k)
        billboard(ob, cam)
        az, el = r.uniform(0, 2 * math.pi), math.radians(r.uniform(15, 80))
        v = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))) * size * r.uniform(5, 12) * speed
        g = 22.0 * size
        sz = size * (r.uniform(0.2, 0.36) if star else r.uniform(0.1, 0.2))
        d0, L = f0 + int(r.uniform(0, 0.2) * FPS), int(life_s * FPS * r.uniform(0.6, 1.2))
        for j in range(0, L + 2, 2):
            dt, x = j / FPS, min(1.0, j / L)
            p = Vector(at) + v * dt + Vector((0, 0, -0.5 * g * dt * dt))
            tw = (1.0 if (j // 2) % 2 == 0 else 0.6) if star else 1.0
            key_tf(ob, d0 + j, loc=p, scale=sz * tw * (1.0 if x < 0.6 else max(0.0, (1 - x) / 0.4)))
        life(ob, d0, d0 + L)
        interp(ob, "CONSTANT")


def impact_card(col, cam, t, fov_deg, frames=3, centre=(0.0, 0.0), seed=0):
    """The reference's impact frame over the running shot, for `frames` frames from t: horizontal streaks,
    bands of big halftone dots in perspective, a glowing hollow rhombus at `centre` (in frame units: x, y in
    -1..1 of the half height), a needle of light up, black spikes round it. Rebuilt a little every frame."""
    r = random.Random(seed)
    D = 1.0
    h = D * math.tan(math.radians(fov_deg) / 2)  # half the frame's height at D (the camera fits vertically)
    w = h * 16 / 9
    root = empty(col, "Card", (0, 0, -D), parent=cam)
    c = Vector((centre[0] * h, centre[1] * h, 0))
    f0 = frame(t)
    gold, white, ink = mat_flat("CardGold", "mid", 3.0), mat_flat("CardWhite", "core", 6.0), mat_flat("CardInk", "ink", 0.0)
    quad = _MESHES.get("quad")
    if quad is None:
        quad = _strip("Quad", [Vector((-0.5, 0, 0)), Vector((0.5, 0, 0))], [Vector((0, 1, 0))] * 2, [1.0, 1.0])
        _MESHES["quad"] = quad
    tri = _MESHES.get("tri")
    if tri is None:
        tri = _strip("Tri", [Vector((0, 0, 0)), Vector((0, 1, 0))], [Vector((1, 0, 0))] * 2, [1.0, 0.0])
        _MESHES["tri"] = tri
    parts = []
    for k in range(40):  # streaks
        ob = _obj(col, "CardStreak", quad, parent=root, mat=ink if k % 3 == 0 else (white if k % 5 == 0 else gold))
        parts.append(("streak", ob))
    disc = _MESHES.get("disc") or _MESHES.setdefault("disc", _disc_mesh("Disc", [1.0] * 14, mat_flat("CardGold", "mid", 3.0)))
    # halftone patches: grids of big dots on receding planes (rows shrink and close up towards the far side)
    for band, (x0, x1, yb, rows, cols, r0, m_) in enumerate(((0.12, 0.55, 0.42, 4, 9, 0.03, gold), (0.2, 0.75, -0.05, 4, 10, 0.036, white),
                                                             (-0.7, -0.25, -0.38, 3, 7, 0.04, gold))):
        for i in range(rows):
            for k in range(cols):
                u = k / (cols - 1)
                persp = 0.35 + 0.9 * (u if band != 2 else 1 - u)
                ob = _obj(col, "CardDot", disc, parent=root, mat=m_)
                rad = h * r0 * persp * (1 - 0.12 * i)
                ob.location = (c.x + w * (x0 + (x1 - x0) * u), c.y + h * (yb + 0.075 * persp * (i - rows / 2)), 0.001)
                ob.scale = (rad, rad, rad)
                keys(ob, "afx_alpha", [(f0, 0.9)])
                parts.append(("dot", ob))
    rh = _obj(col, "CardRhombus", rhombus_mesh(0.34), parent=root, mat=mat_energy())  # the hollow rhombus
    fill = _obj(col, "CardFill", _MESHES.get("disc") or _MESHES.setdefault("disc", _disc_mesh("Disc", [1.0] * 14, mat_flat("CardGold", "mid", 3.0))),
                parent=root, mat=mat_flat("CardFill", "scorch", 0.4))
    keys(fill, "afx_alpha", [(f0, 0.75)])
    parts.append(("fill", fill))
    parts.append(("rhombus", rh))
    needle = _obj(col, "CardNeedle", quad, parent=root, mat=white)
    parts.append(("needle", needle))
    for k in range(14):
        ob = _obj(col, "CardSpike", tri, parent=root, mat=ink)
        parts.append(("spike", ob))
    for j in range(frames):
        f = f0 + j
        jr = random.Random(seed * 101 + j)
        for kind, ob in parts:
            if kind == "streak":
                y = jr.uniform(-0.9, 0.9) * h
                ln = jr.uniform(0.25, 0.9) * w
                key_tf(ob, f, loc=(jr.uniform(-w, w), y, 0.002), rot=Quaternion(), scale=(ln, h * jr.uniform(0.006, 0.035), 1))
            elif kind == "rhombus":
                s = h * jr.uniform(0.3, 0.38)
                q = Quaternion((0, 0, 1), math.radians(jr.uniform(-6, 6)))
                key_tf(ob, f, loc=c + Vector((0, 0, 0.004)), rot=q, scale=(s * 1.45, s * 0.8, s))
                keys(ob, "afx_reveal", [(f, 1.0)])
            elif kind == "fill":
                s = h * 0.3
                key_tf(ob, f, loc=c + Vector((0, 0, 0.0035)), rot=Quaternion(), scale=(s * 1.35, s * 0.72, s))
            elif kind == "needle":
                key_tf(ob, f, loc=c + Vector((jr.uniform(-0.01, 0.01) * h, h * 0.7, 0.003)),
                       rot=Quaternion((0, 0, 1), math.pi / 2), scale=(h * 1.4, h * 0.012, 1))
            elif kind == "spike":
                a = jr.uniform(0, 2 * math.pi)
                d = h * jr.uniform(0.32, 0.5)
                key_tf(ob, f, loc=c + Vector((d * 1.45 * math.cos(a), d * 0.8 * math.sin(a), 0.003)),
                       rot=Quaternion((0, 0, 1), a - math.pi / 2), scale=(h * jr.uniform(0.03, 0.06), h * jr.uniform(0.12, 0.3), 1))
    root.rotation_quaternion = Quaternion()
    for kind, ob in parts:
        life(ob, f0, f0 + frames - 1)
        interp(ob, "CONSTANT")
    return root


def aura(col, cam, follow, sub, f_from, f_to, level, n=9, radius=1.7, height=2.6, n_motes=20, seed=0):
    """Upright crescents cycling round a figure on twos (each lives a third of a second, then comes back at a
    new angle), rising ink dots and white stars. level(frame) -> 0..1.5 sizes it; 0 hides it."""
    r = random.Random(seed)
    root = empty(col, "Aura")
    c = root.constraints.new("COPY_LOCATION")
    c.target, c.subtarget = follow, sub
    frames = list(range(f_from, f_to + 1, 2))
    for k in range(n):
        ob = _obj(col, "AuraCres", crescent_mesh(int(r.uniform(12, 21)) * 10, round(r.uniform(0.3, 0.46), 2)), parent=root,
                  seed=seed * 11 + k)
        p = int(r.uniform(0.3, 0.48) * FPS)
        off = r.randint(0, p)
        cyc, yaw, tilt, z0, turn = None, 0.0, 0.0, 0.0, 0.0
        for f in frames:
            lv = level(f)
            ci, ph = divmod(f - f_from + off, p)
            x = ph / p
            if ci != cyc:
                cyc = ci
                yaw, tilt = r.uniform(0, 2 * math.pi), math.radians(90 + r.uniform(-28, 28))
                z0, turn = r.uniform(-0.45, 0.55) * height, r.choice((1, -1)) * r.uniform(1.2, 2.2)
            q = Quaternion((0, 0, 1), yaw + turn * ease_out(x, 2)) @ Quaternion((1, 0, 0), tilt)
            s = radius * lv * r.uniform(0.85, 1.15) * (0.75 + 0.35 * x)
            key_tf(ob, f, loc=(0, 0, z0 + 0.4 * x), rot=q, scale=s if lv > 0.05 else 0.0)
            key(ob, "afx_reveal", f, min(1.0, x * 4 + 0.15))
            key(ob, "afx_erase", f, max(0.0, (x - 0.35) / 0.65))
            key(ob, "afx_dissolve", f, max(0.0, (x - 0.55) / 0.45) * 0.85)
            key(ob, "afx_glow", f, 1.8 if x < 0.15 else 1.0)
        life(ob, f_from, f_to)
        interp(ob, "CONSTANT")
    for k in range(n_motes):
        star = k % 3 == 0
        ob = _obj(col, "AuraStar" if star else "AuraDot", star_mesh() if star else dot_mesh(), parent=root, seed=seed * 5 + k)
        billboard(ob, cam)
        a0, r0, ph = r.uniform(0, 2 * math.pi), r.uniform(0.9, 2.3), r.uniform(0, 1)
        sz = r.uniform(0.12, 0.2) if star else r.uniform(0.06, 0.12)
        for f in frames:
            lv = level(f)
            u = ((f - 1) / FPS / 0.8 + ph) % 1.0
            key_tf(ob, f, loc=(r0 * math.cos(a0 + u), r0 * math.sin(a0 + u), -2.4 + 5.0 * u),
                   scale=sz * (1.0 if lv > 0.3 else 0.0) * (1 - u) * (1.0 if not star or (f // 2) % 2 else 0.6))
        life(ob, f_from, f_to)
        interp(ob, "CONSTANT")
    return root


# v7 pieces (vault: Anime/Refki VFX - domena ognia i czerwona kula (2026-12-02)) ---------------------------
ACCENT_BANDS = [(0.0, "acc_core", 3.2), (0.22, "acc_mid", 1.2), (0.6, "acc_edge", 1.3), (0.84, "ink", 0.0)]


def mat_accent():  # the sparse hot accent ribbon inside the gold (crimson and violet bands, black edge)
    if PREFIX + "Accent" in _MATS:
        return _MATS[PREFIX + "Accent"]
    m, nt, out = _new_mat("Accent")
    u, v, d, a = _ribbon_alpha(nt)
    col, s = _bands(nt, d, ACCENT_BANDS)
    return _finish(m, nt, out, col, s, a)


def mat_wisp():  # grey wind pulled in while the power gathers: flat greys, see-through
    if PREFIX + "Wisp" in _MATS:
        return _MATS[PREFIX + "Wisp"]
    m, nt, out = _new_mat("Wisp")
    u, v, d, a = _ribbon_alpha(nt, noise_scale=(5.0, 2.0, 1.0), edge_bias=0.45)
    col, s = _bands(nt, d, [(0.0, "smoke", 1.0), (0.55, "smoke_dark", 1.0)])
    return _finish(m, nt, out, col, s, _math(nt, "MULTIPLY", a, 0.5))


def _quad():
    if "quad" not in _MESHES:
        _MESHES["quad"] = _strip("Quad", [Vector((-0.5, 0, 0)), Vector((0.5, 0, 0))], [Vector((0, 1, 0))] * 2, [1.0, 1.0])
    return _MESHES["quad"]


def _tri():
    if "tri" not in _MESHES:
        _MESHES["tri"] = _strip("Tri", [Vector((0, 0, 0)), Vector((0, 1, 0))], [Vector((1, 0, 0))] * 2, [1.0, 0.0])
    return _MESHES["tri"]


def ring_mesh(width=0.08, seg=96):
    """A flat ring of radius 1 in the XY plane, constant band width; u runs once round from angle 0."""
    key = ("ring", width)
    if key not in _MESHES:
        pts, sides = [], []
        for i in range(seg + 1):
            a = 2 * math.pi * i / seg
            pts.append(Vector((math.cos(a), math.sin(a), 0)))
            sides.append(Vector((math.cos(a), math.sin(a), 0)))
        _MESHES[key] = _strip("Ring%d" % int(width * 100), pts, sides, [width] * (seg + 1))
    return _MESHES[key]


def star4_mesh(k, mat=None):
    """A ragged four-point star (the references' sparkle and card motif): long thin spikes, the side ones longer,
    concave flanks with small jags. Radius about 1."""
    key = ("star4", k, mat.name if mat else "")
    if key not in _MESHES:
        r = random.Random(1300 + k)
        tips = [r.uniform(0.85, 1.0), r.uniform(0.6, 0.8), r.uniform(0.85, 1.0), r.uniform(0.6, 0.8)]
        radii = []
        n = 96
        for i in range(n):
            a = 2 * math.pi * i / n
            q = (a / (math.pi / 2)) % 1.0  # 0 at a tip, 0.5 between
            tip = tips[int(round(a / (math.pi / 2))) % 4]
            body = abs(math.cos(math.pi * q)) ** 3.2  # fat, concave arms like the references' stars
            radii.append(0.17 + (tip - 0.17) * body + r.uniform(-0.02, 0.02) * (1 + 2.5 * body))
        _MESHES[key] = _disc_mesh("Star4_%d" % k, radii, mat or mat_flat("Glint", "star", 6.0))
    return _MESHES[key]


def spiky_mesh(k):
    """A jagged black starburst: many spikes of mixed length round a ragged body."""
    key = ("spiky", k)
    if key not in _MESHES:
        r = random.Random(1500 + k)
        n_sp = r.randint(15, 21)
        radii = []
        for i in range(n_sp):
            radii += [r.uniform(0.3, 0.45), r.uniform(0.62, 1.25) if r.random() > 0.25 else r.uniform(0.45, 0.6)]
        _MESHES[key] = _disc_mesh("Spiky%d" % k, radii, mat_flat("Ink", "ink", 0.0))
    return _MESHES[key]


def _card_root(col, cam, fov_deg, D=None):
    """Root for camera-attached cards. Children are laid out as if one unit in front of the camera; the root sits
    just past the near clip and is scaled down by the same factor, so the cards look the same but nothing in the
    scene (a sword flying next to the lens) can poke through them."""
    D = D or cam.data.clip_start * 1.5
    h = math.tan(math.radians(fov_deg) / 2)
    root = empty(col, "CardV7", (0, 0, -D), parent=cam)
    root.rotation_quaternion = Quaternion()
    root.scale = (D, D, D)
    return root, h, h * 16 / 9


def wipe(col, cam, t_cut, fov_deg, angle=-28.0, tone="gold", seed=0):
    """The cut made through the effect (the fire reference, 3.87-4.20 s): diagonal speed streaks along `angle`
    (degrees, the direction of the motion) sweep in over the old shot, two full cards (cream with gold streaks,
    then black with cream streaks) sit on the cut, and the streaks sweep off the new shot. t_cut is the first
    frame of the new shot. fov_deg: the wider of the two shots' vertical fields of view."""
    r = random.Random(seed)
    root, h, w = _card_root(col, cam, fov_deg)
    fc = frame(t_cut)
    ang = math.radians(angle)
    dvec, nvec = Vector((math.cos(ang), math.sin(ang), 0)), Vector((-math.sin(ang), math.cos(ang), 0))
    q = Quaternion((0, 0, 1), ang)
    energy = mat_accent() if tone == "accent" else mat_energy()
    cream, ink = mat_flat("WipeCream", "cream", 1.0), mat_flat("CardInk", "ink", 0.0)
    gold_flat = mat_flat("WipeGold", "mid", 1.0)
    span = math.hypot(w, h)
    # (frame, background, [(material, count, thickness range)], coverage along the normal: lo..hi of -1..1)
    plan = [(fc - 2, None, [(energy, 16, (0.012, 0.05)), (ink, 5, (0.004, 0.012))], (-1.0, 0.05)),
            (fc - 1, cream, [(gold_flat, 18, (0.02, 0.09)), (energy, 8, (0.02, 0.06)), (ink, 6, (0.004, 0.01))], (-1.0, 1.0)),
            (fc, ink, [(cream, 16, (0.02, 0.1)), (energy, 6, (0.015, 0.05))], (-1.0, 1.0)),
            (fc + 1, None, [(energy, 12, (0.012, 0.045)), (ink, 4, (0.004, 0.012))], (-0.05, 1.0))]
    for f, bg, layers, (lo, hi) in plan:
        if bg is not None:
            b = _obj(col, "WipeBg", _quad(), parent=root, mat=bg)
            key_tf(b, f, loc=(0, 0, -0.002), rot=Quaternion(), scale=(2.3 * w, 2.3 * h, 1))
            life(b, f, f)
        z = 0.0
        for m, cnt, (t0, t1) in layers:
            for _ in range(cnt):
                ob = _obj(col, "WipeStreak", _quad(), parent=root, mat=m, seed=r.randint(0, 999))
                off = r.uniform(lo, hi) * span * 0.55
                along = r.uniform(-0.6, 0.6) * span
                c = nvec * off + dvec * along
                z += 0.0001
                key_tf(ob, f, loc=(c.x, c.y, z), rot=q, scale=(span * r.uniform(0.5, 1.4), h * r.uniform(t0, t1), 1))
                life(ob, f, f)
    return root


def star_card(col, cam, t, fov_deg, seq=(("white", "ink", 2), ("ink", "white", 1), ("white", "gold", 2), ("white", "specks", 1)),
              seed=0):
    """Climax cards of ragged four-point stars (the fire reference, 6.13-6.40 s): a flat background with two or
    three big stars and a few small ones, re-dealt every frame, ending in sparse specks so the series dies out.
    seq: (background, stars, frames) with backgrounds white / ink and stars ink / white / gold / specks."""
    r = random.Random(seed)
    root, h, w = _card_root(col, cam, fov_deg)
    mats = dict(white=mat_flat("StarCardWhite", "cream", 1.0), ink=mat_flat("CardInk", "ink", 0.0),
                gold=mat_flat("StarCardGold", "mid", 1.0), edge=mat_flat("StarCardEdge", "edge", 1.0))
    f = frame(t)
    for bg, fg, n_f in seq:
        for j in range(n_f):
            b = _obj(col, "StarCardBg", _quad(), parent=root, mat=mats[bg])
            key_tf(b, f, loc=(0, 0, -0.002), rot=Quaternion(), scale=(2.3 * w, 2.3 * h, 1))
            life(b, f, f)
            if fg == "specks":
                bits = [(mats["ink"], r.uniform(0.008, 0.025), True) for _ in range(16)] + [(mats["ink"], r.uniform(0.06, 0.1), False)]
            else:
                m = mats[fg]
                bits = [(m, r.uniform(0.26, 0.5), False) for _ in range(r.randint(2, 3))]
                bits += [(m, r.uniform(0.05, 0.12), False) for _ in range(r.randint(2, 4))]
                bits += [(mats["edge" if fg != "gold" else "ink"], r.uniform(0.04, 0.12), True) for _ in range(5)]
            for k, (m, size, frag) in enumerate(bits):
                ob = _obj(col, "StarCardBit", _tri() if frag else star4_mesh(r.randint(0, 5), m), parent=root, mat=m)
                rot = Quaternion((0, 0, 1), r.uniform(0, 2 * math.pi) if frag else math.radians(r.uniform(-14, 14)))
                sx = size * h * (r.uniform(0.4, 1.0) if frag else 1.0)
                key_tf(ob, f, loc=(r.uniform(-0.85, 0.85) * w, r.uniform(-0.8, 0.8) * h, 0.0005 * (k + 1)), rot=rot,
                       scale=(sx * (1.25 if not frag else 1.0), size * h, 1))
                life(ob, f, f)
            f += 1
    return root


def gather(col, cam, follow, sub, offset, t0, t1, size=3.0, n_wisps=8, n_motes=26, core=0.35, glint_at=None, seed=0):
    """The power gathering (the fire reference, 0-2.8 s): grey wind ribbons spiral IN round the figure, gold
    motes are drawn to its chest, a white core there swells and flickers, and a four-point glint flashes for two
    frames at the end (glint_at: offset of the glint). Follows `follow`/`sub`; offset is in Blender units."""
    r = random.Random(seed)
    root = empty(col, "Gather")
    c = root.constraints.new("COPY_LOCATION")
    c.target, c.subtarget = follow, sub
    centre = empty(col, "GatherCore", Vector(offset), parent=root)
    f0, f1 = frame(t0), frame(t1)
    for k in range(n_wisps):  # wind ribbons, each a cycle of 0.35-0.5 s, closing in as they turn
        ob = _obj(col, "Wisp", crescent_mesh(int(r.uniform(9, 16)) * 10, round(r.uniform(0.18, 0.3), 2)), parent=centre,
                  mat=mat_wisp(), seed=seed * 7 + k)
        p = int(r.uniform(0.35, 0.5) * FPS)
        off = r.randint(0, p)
        cyc, yaw, tilt, turn = None, 0.0, 0.0, 1.0
        for f in range(f0, f1 + 1, 2):
            ramp = (f - f0) / max(1, f1 - f0)
            ci, ph = divmod(f - f0 + off, p)
            x = ph / p
            if ci != cyc:
                cyc = ci
                yaw, tilt = r.uniform(0, 2 * math.pi), math.radians(r.uniform(55, 125))
                turn = r.choice((1, -1)) * r.uniform(1.6, 2.6)
            q = Quaternion((0, 0, 1), yaw + turn * ease_out(x, 2)) @ Quaternion((1, 0, 0), tilt)
            rad = size * (1.25 - 0.95 * x ** 1.6) * (0.7 + 0.5 * ramp)
            key_tf(ob, f, loc=(0, 0, 0), rot=q, scale=rad)
            key(ob, "afx_reveal", f, min(1.0, x * 3.5 + 0.1))
            key(ob, "afx_erase", f, max(0.0, (x - 0.45) / 0.55))
            key(ob, "afx_dissolve", f, max(0.0, (x - 0.6) / 0.4) * 0.8)
        life(ob, f0, f1)
        interp(ob, "CONSTANT")
    gold = mat_flat("GatherGold", "mid", 2.2)
    for k in range(n_motes):  # gold motes drawn in, faster as they arrive
        star = k % 4 == 0
        ob = _obj(col, "GatherMote", star_mesh() if star else dot_mesh(), parent=centre, mat=None if star else gold, seed=seed * 3 + k)
        billboard(ob, cam)
        dirv = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()
        p = int(r.uniform(0.3, 0.55) * FPS)
        off = r.randint(0, p)
        sz = size * (r.uniform(0.035, 0.06) if star else r.uniform(0.02, 0.04))
        for f in range(f0, f1 + 1, 2):
            ph = ((f - f0 + off) % p) / p
            dist = size * r.uniform(1.0, 1.6) * (1 - ph ** 2.2)
            key_tf(ob, f, loc=dirv * dist, scale=sz * (0.4 + 0.6 * (1 - ph)) * (1.0 if f > f0 + 4 else 0.0))
        life(ob, f0, f1)
        interp(ob, "CONSTANT")
    halo = _obj(col, "GatherHalo", _MESHES.get("disc") or _MESHES.setdefault("disc", _disc_mesh("Disc", [1.0] * 14, mat_flat("CardGold", "mid", 3.0))),
                parent=centre, mat=mat_flat("GatherHalo", "mid", 1.6))
    hot = _obj(col, "GatherCoreDisc", _MESHES["disc"], parent=centre, mat=mat_flat("GatherHot", "core", 4.0))
    for ob, scale_k in ((halo, 1.0), (hot, 0.55)):
        billboard(ob, cam)
        for f in range(f0, f1 + 1, 2):
            x = (f - f0) / max(1, f1 - f0)
            fl = 1.0 if (f // 2) % 2 else 0.86
            key_tf(ob, f, scale=core * scale_k * (0.15 + 0.85 * x ** 1.5) * fl)
        if ob is halo:
            keys(ob, "afx_alpha", [(f0, 0.75)])
        life(ob, f0, f1)
        interp(ob, "CONSTANT")
    if glint_at is not None:  # the last signal before the blow
        g = _obj(col, "GatherGlint", star4_mesh(0), Vector(glint_at), parent=root)
        billboard(g, cam)
        for f, s_ in ((f1 - 1, size * 0.28), (f1, size * 0.38)):
            key_tf(g, f, scale=(s_ * 1.3, s_, s_))
        life(g, f1 - 1, f1)
        interp(g, "CONSTANT")
    return root


def ring_draw(col, cam, at, t0, t1, radius, width=0.08, start_angle=0.0, flare_at=None, implode_at=None,
              implode_frames=4, seed=0):
    """A ring traced on the ground round `at` by a bright point (the red-orb reference, 0.33-1.10 s): drawn from
    t0 to t1, flares at flare_at, then (implode_at) shrinks into its centre in implode_frames and is gone."""
    at = Vector(at)
    ob = _obj(col, "Ring", ring_mesh(width), at, mat=mat_line(), seed=seed)
    ob.rotation_quaternion = Quaternion((0, 0, 1), start_angle)
    f0, f1 = frame(t0), frame(t1)
    fe = frame(implode_at) + implode_frames if implode_at is not None else f1 + 30
    keys(ob, "afx_reveal", [(f0, 0.0), (f1, 1.0)])
    gl = [(f0, 1.3), (f1, 1.5)]
    if flare_at is not None:
        gl += [(frame(flare_at), 2.8)]
    keys(ob, "afx_glow", gl)
    key_tf(ob, f0, scale=radius)
    if implode_at is not None:
        fi = frame(implode_at)
        key_tf(ob, fi, scale=radius)
        key_tf(ob, fi + implode_frames, scale=radius * 0.02)
    life(ob, f0, fe - 1)
    interp(ob, "LINEAR")
    head = _obj(col, "RingHead", star4_mesh(1), at, seed=seed)  # the point drawing it
    billboard(head, cam)
    for f in range(f0, f1 + 1):
        u = (f - f0) / max(1, f1 - f0)
        a = start_angle + 2 * math.pi * u
        key_tf(head, f, loc=at + Vector((radius * math.cos(a), radius * math.sin(a), 0.3)),
               scale=radius * (0.09 if (f // 2) % 2 else 0.07))
    life(head, f0, f1)
    interp(head, "CONSTANT")
    return ob


def converge(col, cam, at, t, size=3.0, n=20, frames=4, seed=0):
    """Gold motes and black dots sucked into `at` in `frames` frames (the implosion before the blow)."""
    r = random.Random(seed)
    f0 = frame(t)
    gold = mat_flat("GatherGold", "mid", 2.2)
    for k in range(n):
        ink = k % 3 == 0
        ob = _obj(col, "Converge", dot_mesh(), at, mat=None if ink else gold, seed=seed * 5 + k)
        billboard(ob, cam)
        d = Vector((r.gauss(0, 1), r.gauss(0, 1), abs(r.gauss(0, 0.6)))).normalized() * size * r.uniform(0.6, 1.3)
        sz = size * r.uniform(0.02, 0.045)
        for j in range(frames + 1):
            x = j / frames
            key_tf(ob, f0 + j, loc=Vector(at) + d * (1 - x) ** 1.6, scale=sz * (1 - 0.7 * x))
        life(ob, f0, f0 + frames - 1)
        interp(ob, "CONSTANT")


def pillar(col, cam, at, t0, t_thin, t_end, height=60.0, width=10.0, seed=0):
    """A column of light rising from an impact that, as it dies, thins to a hairline and goes (the fire reference,
    6.4-8.6 s): rises in 5 frames, flickers, from t_thin narrows to 3% of its width, then erases upwards."""
    me = _MESHES.get("pillar")
    if me is None:
        pts = [Vector((0, 0, u)) for u in (0.0, 0.25, 0.5, 0.75, 1.0)]
        me = _MESHES["pillar"] = _strip("Pillar", pts, [Vector((1, 0, 0))] * 5, [1.0] * 5)
    ob = _obj(col, "Pillar", me, at, seed=seed)
    c = ob.constraints.new("LOCKED_TRACK")
    c.target, c.track_axis, c.lock_axis = cam, "TRACK_NEGATIVE_Y", "LOCK_Z"
    f0, ft, fe = frame(t0), frame(t_thin), frame(t_end)
    for f in range(f0, fe + 1, 2):
        if f < ft:
            wv = width * (0.6 + 0.4 * ease_out((f - f0) / 6.0)) * (1.0 if (f // 2) % 2 else 0.9)
        else:
            x = (f - ft) / max(1, fe - ft)
            wv = width * max(0.03, (1 - x) ** 2.2)
        key_tf(ob, f, scale=(wv, 1, height))
    keys(ob, "afx_reveal", [(f0, 0.0), (f0 + 5, 1.0)])
    keys(ob, "afx_erase", [(fe - 6, 0.0), (fe, 1.0)])
    keys(ob, "afx_glow", [(f0, 2.2), (f0 + 6, 1.1), (ft, 1.1), (fe - 6, 1.8)])
    life(ob, f0, fe)
    interp(ob, "CONSTANT", ("scale",))
    interp(ob, "LINEAR", ('["',))
    return ob


def black_burst(col, cam, at, t, size=3.0, frames=3, seed=0):
    """A black, spiky starburst with gold slashes through it, in colour over the shot (the red-orb reference,
    4.20-4.30 s): re-dealt and growing every frame for `frames` frames."""
    r = random.Random(seed)
    root = empty(col, "BlackBurst", at)
    billboard(root, cam)
    f0 = frame(t)
    for j in range(frames):
        f = f0 + j
        body = _obj(col, "BurstBody", spiky_mesh(r.randint(0, 4)), parent=root)
        s = size * (0.8 + 0.3 * j)
        key_tf(body, f, rot=Quaternion((0, 0, 1), r.uniform(0, 6.28)), scale=(s * r.uniform(1.0, 1.25), s, s))
        life(body, f, f)
        for k in range(r.randint(4, 6)):
            sl = _obj(col, "BurstSlash", _quad(), parent=root, mat=mat_energy() if k % 3 else mat_accent(), seed=r.randint(0, 999))
            a = r.uniform(0, math.pi)
            key_tf(sl, f, loc=(r.uniform(-0.3, 0.3) * s, r.uniform(-0.3, 0.3) * s, 0.01 + 0.001 * k), rot=Quaternion((0, 0, 1), a),
                   scale=(s * r.uniform(0.5, 1.1), s * r.uniform(0.05, 0.11), 1))
            life(sl, f, f)
    return root


def bloom(scene, threshold=2.6, strength=0.8, size=0.45):
    """The glow the style lives on: a compositor Bloom over the render (only bright, emissive whites pass)."""
    ng = bpy.data.node_groups.get(PREFIX + "Comp") or bpy.data.node_groups.new(PREFIX + "Comp", "CompositorNodeTree")
    for nd in list(ng.nodes):
        ng.nodes.remove(nd)
    if not any(s.in_out == "OUTPUT" for s in ng.interface.items_tree if getattr(s, "item_type", "") == "SOCKET"):
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ng.nodes.new("CompositorNodeRLayers")
    gl = ng.nodes.new("CompositorNodeGlare")
    gl.inputs["Type"].default_value = "Bloom"
    gl.inputs["Quality"].default_value = "High"
    gl.inputs["Threshold"].default_value = threshold
    gl.inputs["Strength"].default_value = strength
    gl.inputs["Size"].default_value = size
    out = ng.nodes.new("NodeGroupOutput")
    ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
    ng.links.new(gl.outputs["Image"], out.inputs[0])
    scene.compositing_node_group = ng
    scene.render.use_compositing = True
    return gl


def keep_colour(grade_prop="fx_grade"):
    """After comic_fx.comicify_all(): the effects skip the comic look while the scene's colour grade is on, so
    they keep their white, gold and black over a graded world (the style lives on those three tones)."""
    for m in _MATS.values():
        nt = m.node_tree
        mix = next((nd for nd in nt.nodes if nd.type == "MIX_SHADER" and nd.get("fx_alpha")), None)
        if mix is None or not mix.inputs[2].is_linked:
            continue
        g = mix.inputs[2].links[0].from_node
        if g.type != "GROUP" or not g.inputs["Shader"].is_linked:
            continue
        src = g.inputs["Shader"].links[0].from_socket
        a = nt.nodes.new("ShaderNodeAttribute")
        a.attribute_type, a.attribute_name = "VIEW_LAYER", grade_prop
        by = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(a.outputs["Fac"], by.inputs[0])
        nt.links.new(g.outputs["Shader"], by.inputs[1])
        nt.links.new(src, by.inputs[2])
        nt.links.new(by.outputs[0], mix.inputs[2])


def reset():
    _MATS.clear()
    _MESHES.clear()


# Gallery: one blow from the side, timed like the reference (0.5 s lines, 0.8 s contact, 2.47 s card) --------
def _gallery(frames_dir):
    scene = bpy.context.scene
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    reset()
    col = bpy.data.collections.new("AFX_Gallery")
    scene.collection.children.link(col)
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1920, 1080, 50
    scene.eevee.taa_render_samples = 16
    scene.view_settings.view_transform = "Standard"
    scene.render.fps = FPS
    world = bpy.data.worlds.new("AFX_World")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.06, 0.2, 1)
    ground = bpy.data.meshes.new("AFX_Ground")
    ground.from_pydata([(-80, -80, 0), (80, -80, 0), (80, 80, 0), (-80, 80, 0)], [], [(0, 1, 2, 3)])
    gm = bpy.data.materials.new("AFX_GroundMat")
    gm.diffuse_color = (0.02, 0.05, 0.16, 1)
    gm.use_nodes = True
    next(nd for nd in gm.node_tree.nodes if nd.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.02, 0.05, 0.16, 1)
    ground.materials.append(gm)
    g = bpy.data.objects.new("AFX_GroundOb", ground)
    col.objects.link(g)
    sun = bpy.data.objects.new("AFX_Sun", bpy.data.lights.new("AFX_Sun", "SUN"))
    col.objects.link(sun)
    sun.rotation_euler = (0.7, 0.2, 0.4)
    cam = bpy.data.objects.new("AFX_Cam", bpy.data.cameras.new("AFX_Cam"))
    col.objects.link(cam)
    scene.camera = cam
    cam.data.sensor_fit, cam.data.sensor_height = "VERTICAL", 24
    fov = 34.0
    cam.data.lens = 12 / math.tan(math.radians(fov) / 2)
    eye = Vector((6, -34, 5))
    cam.location = eye
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (Vector((0, 0, 3)) - eye).to_track_quat("-Z", "Y")
    hit = Vector((0, 0, 0))
    ground_lines(col, [Vector((26, 3, 0)), Vector((26, -1.5, 0)), Vector((26, 6, 0))], hit, 0.45, 0.8, width=2.0, t_flash=0.8,
                 burn_at=3.4, seed=1)
    swirl(col, hit + Vector((0, 0, 0.6)), 0.8, size=6.0, n=18, life_s=1.6, width=1.2, seed=1)
    swirl(col, hit + Vector((0, 0, 0.8)), 1.4, size=5.0, n=10, life_s=1.0, width=1.0, seed=3)
    swirl(col, hit + Vector((0, 0, 1.5)), 0.8, size=2.5, n=7, life_s=0.6, upright=True, seed=2)
    shards(col, hit, 0.85, size=1.0, n=16, seed=1)
    shards(col, hit, 1.5, size=0.8, n=10, seed=2)
    dome(col, hit, 1.3, size=8.0, dur=0.08)
    impact_card(col, cam, 2.47, fov, frames=3, centre=(-0.05, -0.15), seed=1)
    wave(col, hit, 2.57, size=10.0, direction=math.radians(-90), life_s=0.6, seed=1)
    wave(col, hit, 2.62, size=8.0, direction=math.radians(-30), life_s=0.55, seed=2)
    wave(col, hit, 2.6, size=8.5, direction=math.radians(-150), life_s=0.55, seed=3)
    halfrings(col, hit, 2.73, size=8.0, n=2, face=eye, seed=1)
    fountains(col, hit + Vector((0, 4, 0)), 3.0, size=12.0, n=6, face=eye, seed=1)
    smoke(col, cam, hit, 2.7, size=5.0, n=9, spread=1.6, seed=1)
    dots(col, cam, hit, 3.1, size=2.0, n=24, seed=1)
    bloom(scene)
    scene.frame_start, scene.frame_end = 1, frame(4.4)
    if frames_dir:
        import os
        os.makedirs(frames_dir, exist_ok=True)
        scene.render.image_settings.file_format = "PNG"
        for t in (0.6, 0.83, 0.97, 1.13, 1.33, 1.6, 2.43, 2.47, 2.5, 2.6, 2.7, 2.83, 3.03, 3.2, 3.4, 3.7, 4.1):
            scene.frame_set(frame(t))
            scene.render.filepath = os.path.join(frames_dir, "g_%04d.png" % frame(t))
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    _gallery(argv[argv.index("--frames") + 1] if "--frames" in argv else None)
