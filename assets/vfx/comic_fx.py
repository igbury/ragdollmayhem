"""Comic-style VFX for Blender previews of Ragdoll Mayhem cinematics (EEVEE, Blender 5.x).

Effects are built from code, like the scenes that use them (assets/finisher/sword_rain.py):

- Frame looks, switched per frame by scene custom properties that every comicified material reads:
  fx_thresh (black/white threshold), fx_neg (posterised colour negative), fx_sil (heroes as ink
  silhouettes on paper), fx_void (everything but the heroes goes black), fx_sketch (paper with ink
  contours only), fx_flash (paper: white, or black with fx_inv), fx_inv (swap paper and ink),
  fx_sepia (cream and brown palette), fx_level (threshold level), fx_grade (the whole picture tinted
  gold: the changed world after a climax). Materials with mat["fx_hero"] = 1 are heroes, mat["fx_ink"] = 1
  are outlines. key_fx(scene, t, fx_sil=1, ...) keys them: hard cut, or fade=True for a 5-7 frame ramp.
  impact_series() keys a burst of different cards (vault note "Referencje VFX Roblox - 3 TikToki").
  WHEN to use them is in the vault note "Impact frame'y w anime - kiedy i po co": only on a release of
  power, a contact or the one climax, sized to the blow (1-2 frames for small hits, 3-6 for big ones,
  6-27 for the climax), showing the same action as the shot around it.
- Toon materials (two flat tones) and inverted-hull ink outlines.
- Camera-locked manga speed lines (radial or parallel), redrawn every 2 frames.
- One-object effects that pop on a time: impact star, dust puff, spark burst, shock ring.

Run this file in Blender to build a test gallery (collection FXG):
  exec(open(PATH).read(), {"__name__": "__main__"})
  Blender -b -P assets/vfx/comic_fx.py -- --frames DIR
"""
import math
import random

import bpy
import bmesh
from mathutils import Vector

FPS = 30
PREFIX = "FX_"
FX_PROPS = {"fx_thresh": 0.0, "fx_inv": 0.0, "fx_sketch": 0.0, "fx_sepia": 0.0, "fx_flash": 0.0, "fx_level": 0.45,
            "fx_void": 0.0, "fx_sil": 0.0, "fx_neg": 0.0, "fx_grade": 0.0}
KEEP = ("fx_level", "fx_grade")  # scene-wide settings: impact cards leave them as they are
# fx_grade: a gradient map (luminance -> crimson shadows, amber mids, pale gold lights) over 65 % of the
# picture: the world after a climax, as anime switches the whole palette after the decisive blow
GRADE_STOPS = ((0.0, (0.02, 0.004, 0.008)), (0.12, (0.30, 0.05, 0.03)), (0.45, (1.0, 0.50, 0.10)), (1.0, (1.0, 0.93, 0.70)))
GRADE_MIX = 0.65
LOOK_VERSION = 5  # bump when the look group changes: materials are re-wrapped
PAPER, INK = (1.0, 1.0, 1.0), (0.0, 0.0, 0.0)
SEPIA_PAPER, SEPIA_INK = (0.87, 0.75, 0.52), (0.12, 0.06, 0.02)  # linear


def frame(t, fps=FPS):
    return int(math.floor(t * fps + 0.5 + 1e-6)) + 1  # half up, never half to even


def lin(c):  # sRGB 0-255 -> linear
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb(c):
    return tuple(lin(v) for v in c) if max(c) > 1.0 else tuple(c)


# Frame looks -------------------------------------------------------------------------------------------
def ensure_props(scene):
    for k, v in FX_PROPS.items():
        if k not in scene:
            scene[k] = v


def key_fx(scene, t, fps=FPS, fade=False, at_frame=None, **values):
    """Key frame-look properties at time t (seconds), or exactly at_frame; unnamed ones are keyed at their
    current value. Hard cut to the next key, or fade=True: a straight ramp to it (a flash that dies away)."""
    ensure_props(scene)
    f = at_frame if at_frame is not None else frame(t, fps)
    for k in FX_PROPS:
        if k in values:
            scene[k] = float(values[k])
        scene.keyframe_insert('["%s"]' % k, frame=f)
    for fc in _fcurves(scene):
        if fc.data_path.startswith('["fx_'):
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) == f:
                    kp.interpolation = "LINEAR" if fade else "CONSTANT"


def clear_fx(scene):
    """Drop every keyed frame look (call before keying a scene again)."""
    for fc in _fcurves(scene):
        if fc.data_path.startswith('["fx_'):
            fc.id_data.fcurves.remove(fc) if hasattr(fc.id_data, "fcurves") else None
    for fc in _fcurves(scene):  # slotted actions: remove through the channelbag
        if fc.data_path.startswith('["fx_'):
            for layer in scene.animation_data.action.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        if fc in list(bag.fcurves):
                            bag.fcurves.remove(fc)
    for k, v in FX_PROPS.items():
        scene[k] = v


def fx_frames(scene, spans, fps=FPS, **values):
    """Turn a look on for each (t0, t1) span and back to normal after it."""
    for t0, t1 in spans:
        key_fx(scene, t0, fps, **values)
        key_fx(scene, t1, fps, **{k: FX_PROPS[k] for k in values})


def _fcurves(idb):
    ad = idb.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])):
        return list(act.fcurves)
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                out += list(bag.fcurves)
    return out


def _attr(nodes, name):
    a = nodes.new("ShaderNodeAttribute")
    a.attribute_type = "VIEW_LAYER"
    a.attribute_name = name
    return a.outputs["Fac"]


def _math(nodes, links, op, a, b=None):
    m = nodes.new("ShaderNodeMath")
    m.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            m.inputs[i].default_value = v
        else:
            links.new(v, m.inputs[i])
    return m.outputs[0]


def _mix_rgb(nodes, links, fac, a, b):
    m = nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    for sock, v in ((m.inputs[0], fac), (m.inputs[6], a), (m.inputs[7], b)):
        if isinstance(v, (int, float)):
            sock.default_value = v
        elif isinstance(v, tuple):
            sock.default_value = (*v, 1.0)
        else:
            links.new(v, sock)
    return m.outputs[2]


def _palette(nodes, links):
    """(paper, ink) colour sockets: white/black, or cream/brown with fx_sepia, swapped with fx_inv."""
    sep = _attr(nodes, "fx_sepia")
    paper = _mix_rgb(nodes, links, sep, PAPER, SEPIA_PAPER)
    ink = _mix_rgb(nodes, links, sep, INK, SEPIA_INK)
    inv = _attr(nodes, "fx_inv")
    return _mix_rgb(nodes, links, inv, paper, ink), _mix_rgb(nodes, links, inv, ink, paper)


def _emission(n, l, col):
    e = n.new("ShaderNodeEmission")
    if isinstance(col, tuple):
        e.inputs["Color"].default_value = (*col, 1.0)
    else:
        l.new(col, e.inputs["Color"])
    return e.outputs[0]


def _negative(n, l, colour_socket):
    """Posterised, saturated negative of a colour: 1 - c in 3 levels per channel."""
    inv = n.new("ShaderNodeInvert")
    l.new(colour_socket, inv.inputs["Color"])
    sep = n.new("ShaderNodeSeparateColor")
    l.new(inv.outputs["Color"], sep.inputs[0])
    comb = n.new("ShaderNodeCombineColor")
    for i in range(3):
        v = _math(n, l, "MULTIPLY", sep.outputs[i], 2.0)
        v = _math(n, l, "ROUND", v)
        l.new(_math(n, l, "DIVIDE", v, 2.0), comb.inputs[i])
    hs = n.new("ShaderNodeHueSaturation")
    hs.inputs["Saturation"].default_value = 1.8
    l.new(comb.outputs[0], hs.inputs["Color"])
    return hs.outputs["Color"]


def _grade(n, l, colour_socket):
    """The fx_grade colour: a gradient map of the colour's luminance, mixed over the colour itself."""
    bw = n.new("ShaderNodeRGBToBW")
    l.new(colour_socket, bw.inputs[0])
    ramp = n.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    while len(els) > 1:
        els.remove(els[-1])
    els[0].position, els[0].color = GRADE_STOPS[0][0], (*GRADE_STOPS[0][1], 1.0)
    for pos, col in GRADE_STOPS[1:]:
        e = els.new(pos)
        e.color = (*col, 1.0)
    l.new(bw.outputs[0], ramp.inputs["Fac"])
    return _mix_rgb(n, l, GRADE_MIX, colour_socket, ramp.outputs["Color"])


def _chain(n, l, base, looks):
    """base shader, then each (fac socket, shader) mixed over it in order."""
    out = base
    for fac, sh in looks:
        m = n.new("ShaderNodeMixShader")
        m["fx_look"] = 1
        if isinstance(fac, (int, float)):
            m.inputs[0].default_value = fac
        else:
            l.new(fac, m.inputs[0])
        l.new(out, m.inputs[1])
        l.new(sh, m.inputs[2])
        out = m.outputs[0]
    return out


def comic_group():
    """Shader group: Shader in -> the same shader or one of the frame looks (threshold, negative, sketch,
    silhouette, void, flash), chosen by the fx_* scene properties."""
    name = PREFIX + "ComicLook%d" % LOOK_VERSION
    ng = bpy.data.node_groups.get(name)
    if ng:
        return ng
    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    ng.interface.new_socket("Shader", in_out="INPUT", socket_type="NodeSocketShader")
    for sock in ("Ink", "Hero"):
        ng.interface.new_socket(sock, in_out="INPUT", socket_type="NodeSocketFloat").default_value = 0.0
    ng.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    n, l = ng.nodes, ng.links
    gin, gout = n.new("NodeGroupInput"), n.new("NodeGroupOutput")
    ink_in, hero_in = gin.outputs["Ink"], gin.outputs["Hero"]
    paper, ink = _palette(n, l)
    to_rgb = n.new("ShaderNodeShaderToRGB")  # the lit colour of this very shader
    l.new(gin.outputs["Shader"], to_rgb.inputs[0])
    bw = n.new("ShaderNodeRGBToBW")
    l.new(to_rgb.outputs["Color"], bw.inputs[0])
    not_hero = _math(n, l, "SUBTRACT", 1.0, hero_in)
    # scenery cuts higher than heroes: only glowing things go white, so softly lit ground cannot speckle
    level = _math(n, l, "ADD", _attr(n, "fx_level"), _math(n, l, "MULTIPLY", not_hero, 0.35))
    bright = _math(n, l, "GREATER_THAN", bw.outputs[0], level)
    bright = _math(n, l, "MINIMUM", bright, _math(n, l, "SUBTRACT", 1.0, ink_in))  # outlines stay ink
    looks = [
        (_attr(n, "fx_grade"), _emission(n, l, _grade(n, l, to_rgb.outputs["Color"]))),
        (_attr(n, "fx_thresh"), _emission(n, l, _mix_rgb(n, l, bright, ink, paper))),
        (_attr(n, "fx_neg"), _emission(n, l, _negative(n, l, to_rgb.outputs["Color"]))),
        (_attr(n, "fx_sketch"), _emission(n, l, _mix_rgb(n, l, ink_in, paper, ink))),
        (_attr(n, "fx_sil"), _emission(n, l, _mix_rgb(n, l, hero_in, paper, ink))),
        (_math(n, l, "MULTIPLY", _attr(n, "fx_void"), not_hero), _emission(n, l, (0.0, 0.0, 0.0))),
        (_attr(n, "fx_flash"), _emission(n, l, paper)),
    ]
    l.new(_chain(n, l, gin.outputs["Shader"], looks), gout.inputs["Shader"])
    return ng


def comicify(mat):
    """Route a material's surface through the comic look group (once per LOOK_VERSION).
    mat['fx_ink'] = 1 marks outlines, mat['fx_hero'] = 1 the heroes (silhouettes, kept in the void)."""
    if not mat.use_nodes or mat.get("fx_done") == LOOK_VERSION:
        return
    nt = mat.node_tree
    outn = next((nd for nd in nt.nodes if nd.type == "OUTPUT_MATERIAL" and nd.is_active_output), None)
    if outn is None or not outn.inputs["Surface"].is_linked:
        return
    dest = outn.inputs["Surface"]
    src = dest.links[0].from_socket
    if src.node.type == "MIX_SHADER" and src.node.get("fx_alpha"):  # an anime_fx effect: the look goes inside its
        dest = src.node.inputs[2]                                   # alpha, so cards keep the effect's shape
        src = dest.links[0].from_socket
    if src.node.type == "GROUP" and src.node.node_tree and src.node.node_tree.name.startswith(PREFIX + "ComicLook"):
        src = src.node.inputs["Shader"].links[0].from_socket  # an older wrap: replace it
    g = nt.nodes.new("ShaderNodeGroup")
    g.node_tree = comic_group()
    g.inputs["Ink"].default_value = float(mat.get("fx_ink", 0.0))
    g.inputs["Hero"].default_value = float(mat.get("fx_hero", 0.0))
    nt.links.new(src, g.inputs["Shader"])
    nt.links.new(g.outputs["Shader"], dest)
    mat["fx_done"] = LOOK_VERSION


def comicify_world(world):
    if world.get("fx_done") == LOOK_VERSION:
        return
    nt = world.node_tree
    n, l = nt.nodes, nt.links
    outn = next(nd for nd in n if nd.type == "OUTPUT_WORLD")
    src = outn.inputs["Surface"].links[0].from_socket
    while src.node.type == "MIX_SHADER" and src.node.get("fx_look"):
        src = src.node.inputs[1].links[0].from_socket  # unwrap an older version
    bgn = src.node if src.node.type == "BACKGROUND" else None
    if bgn is not None and bgn.inputs["Color"].is_linked:
        sky = bgn.inputs["Color"].links[0].from_socket
    else:
        rgbn = n.new("ShaderNodeRGB")
        rgbn.outputs[0].default_value = tuple(bgn.inputs["Color"].default_value) if bgn else (0.05, 0.05, 0.1, 1)
        sky = rgbn.outputs[0]
    paper, ink = _palette(n, l)

    def bg(col):
        b = n.new("ShaderNodeBackground")
        if isinstance(col, tuple):
            b.inputs["Color"].default_value = (*col, 1.0)
        else:
            l.new(col, b.inputs["Color"])
        return b.outputs[0]

    lum = n.new("ShaderNodeRGBToBW")
    l.new(sky, lum.inputs[0])
    bright = _math(n, l, "GREATER_THAN", lum.outputs[0], _attr(n, "fx_level"))
    looks = [
        (_attr(n, "fx_grade"), bg(_grade(n, l, sky))),
        (_attr(n, "fx_thresh"), bg(_mix_rgb(n, l, bright, ink, paper))),
        (_attr(n, "fx_neg"), bg(_negative(n, l, sky))),
        (_attr(n, "fx_sketch"), bg(paper)),
        (_attr(n, "fx_sil"), bg(paper)),
        (_attr(n, "fx_void"), bg((0.0, 0.0, 0.0))),
        (_attr(n, "fx_flash"), bg(paper)),
    ]
    l.new(_chain(n, l, src, looks), outn.inputs["Surface"])
    world["fx_done"] = LOOK_VERSION


def comicify_all(scene):
    ensure_props(scene)
    for m in bpy.data.materials:
        comicify(m)
    if scene.world and scene.world.use_nodes:
        comicify_world(scene.world)


# Materials ---------------------------------------------------------------------------------------------
def flat_material(name, colour, strength=1.0, ink=False):
    """Unlit flat colour (effects, speed lines). ink=True: black outline role."""
    m = bpy.data.materials.get(PREFIX + name) or bpy.data.materials.new(PREFIX + name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    if "fx_done" in m:
        del m["fx_done"]  # rebuilt: wrap it again
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*rgb(colour), 1.0)
    e.inputs["Strength"].default_value = strength
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(e.outputs[0], o.inputs["Surface"])
    m["fx_ink"] = 1.0 if ink else 0.0
    m.use_backface_culling = ink
    return m


def ink_material(name="Ink"):
    return flat_material(name, (0, 0, 0), 1.0, ink=True)


def toon_material(name, colour, shade=0.55, cut=0.32, rim=0.0):
    """Two flat tones: lit colour and a darker shade below `cut` of the diffuse light."""
    m = bpy.data.materials.get(PREFIX + name) or bpy.data.materials.new(PREFIX + name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    if "fx_done" in m:
        del m["fx_done"]  # rebuilt: wrap it again
    d = nt.nodes.new("ShaderNodeBsdfDiffuse")
    d.inputs["Color"].default_value = (1, 1, 1, 1)
    to_rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(d.outputs[0], to_rgb.inputs[0])
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(to_rgb.outputs["Color"], bw.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    c = rgb(colour)
    ramp.color_ramp.elements[0].color = (*[v * shade for v in c], 1)
    ramp.color_ramp.elements[1].position = cut
    ramp.color_ramp.elements[1].color = (*c, 1)
    nt.links.new(bw.outputs[0], ramp.inputs["Fac"])
    e = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(ramp.outputs["Color"], e.inputs["Color"])
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(e.outputs[0], o.inputs["Surface"])
    m["fx_ink"] = 0.0
    return m


def add_outline(ob, thickness=0.06, ink=None):
    """Inverted hull: a Solidify shell with flipped normals in the ink material (backface culled)."""
    ink = ink or ink_material()
    if ink.name not in [m.name for m in ob.data.materials if m]:
        ob.data.materials.append(ink)
    idx = [m.name if m else "" for m in ob.data.materials].index(ink.name)
    mod = ob.modifiers.new("FX_Outline", "SOLIDIFY")
    mod.thickness = thickness
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.use_rim = False
    mod.material_offset = idx
    mod.material_offset_rim = idx
    return mod


# Mesh helpers ------------------------------------------------------------------------------------------
def _mesh(name, verts, faces, mats, mat_idx=None):
    me = bpy.data.meshes.new(PREFIX + name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    for m in mats:
        me.materials.append(m)
    if mat_idx:
        for p, i in zip(me.polygons, mat_idx):
            p.material_index = i
    return me


def _object(name, me, coll, loc=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(PREFIX + name, me)
    ob.location = loc
    if parent:
        ob.parent = parent
    coll.objects.link(ob)
    return ob


def _key_scale(ob, keys, fps=FPS, interp="BEZIER"):
    """keys: [(t, s)] with s a number or a 3-tuple; a 0 before the first key keeps it hidden."""
    for t, s in keys:
        ob.scale = (s, s, s) if isinstance(s, (int, float)) else s
        ob.keyframe_insert("scale", frame=frame(t, fps))
    for fc in _fcurves(ob):
        for kp in fc.keyframe_points:
            kp.interpolation = interp


def _show_spans(ob, spans, fps=FPS):
    ob.hide_render = ob.hide_viewport = True
    ob.keyframe_insert("hide_render", frame=1)
    ob.keyframe_insert("hide_viewport", frame=1)
    for f0, f1 in spans:
        for f, h in ((f0, False), (f1, True)):
            ob.hide_render = ob.hide_viewport = h
            ob.keyframe_insert("hide_render", frame=f)
            ob.keyframe_insert("hide_viewport", frame=f)


def _ring_verts(r_in, r_out, n, z=0.0):
    v = []
    for i in range(n):
        a = 2 * math.pi * i / n
        v += [(r_in * math.cos(a), r_in * math.sin(a), z), (r_out * math.cos(a), r_out * math.sin(a), z)]
    f = [(2 * i, 2 * i + 1, (2 * i + 3) % (2 * n), (2 * i + 2) % (2 * n)) for i in range(n)]
    return v, f


# Camera-locked speed lines -----------------------------------------------------------------------------
def speed_lines(cam, coll, name, spans, colour=(0, 0, 0), style="radial", n=70, inner=(0.45, 0.85),
                width=(0.012, 0.045), direction=(0.0, -1.0), fov=None, variants=3, seed=1, fps=FPS):
    """Manga speed lines in front of the camera, redrawn every 2 frames while each (t0, t1) span lasts.

    radial: thin wedges from beyond the frame edge in to a ring (inner = radius range, 1 = frame half-height).
    parallel: thin tapered streaks along `direction` (screen x, y) across the whole frame.
    """
    rng = random.Random(seed)
    mat = flat_material(name + "Mat", colour, 1.0)
    fov = fov if fov is not None else cam.data.angle_y
    d = max(cam.data.clip_start * 4, 0.5)
    h = d * math.tan(fov / 2)
    obs = []
    for k in range(variants):
        verts, faces = [], []
        for i in range(n):
            if style == "radial":
                a = 2 * math.pi * (i + rng.uniform(-0.4, 0.4)) / n
                r0, r1, w = rng.uniform(*inner), 2.3, rng.uniform(*width)
                c, s = math.cos(a), math.sin(a)
                tip = (r0 * c, r0 * s)
                b1 = (r1 * c - w * s * r1, r1 * s + w * c * r1)
                b2 = (r1 * c + w * s * r1, r1 * s - w * c * r1)
                base = len(verts)
                verts += [(*tip, 0), (*b1, 0), (*b2, 0)]
                faces.append((base, base + 1, base + 2))
            else:
                dx, dy = direction
                ln = math.hypot(dx, dy) or 1.0
                dx, dy = dx / ln, dy / ln
                px, py = -dy, dx
                off = rng.uniform(-1.9, 1.9)
                along = rng.uniform(-1.6, 1.6)
                length = rng.uniform(0.4, 1.6)
                w = rng.uniform(*width) * 0.6
                cx, cy = px * off + dx * along, py * off + dy * along
                head = (cx + dx * length / 2, cy + dy * length / 2)
                tail = (cx - dx * length / 2, cy - dy * length / 2)
                base = len(verts)
                verts += [(head[0] + px * w, head[1] + py * w, 0), (head[0] - px * w, head[1] - py * w, 0), (*tail, 0)]
                faces.append((base, base + 1, base + 2))
        me = _mesh("%s%d" % (name, k), verts, faces, [mat])
        ob = _object("%s%d" % (name, k), me, coll, (0, 0, -d), cam)
        ob.scale = (h, h, h)
        obs.append(ob)
    for k, ob in enumerate(obs):
        own = []
        for t0, t1 in spans:
            f, f1 = frame(t0, fps), frame(t1, fps)
            step = 0
            while f < f1:
                if step % variants == k:
                    own.append((f, min(f + 2, f1)))
                f += 2
                step += 1
        _show_spans(ob, own, fps)
    return obs


# One-object effects ------------------------------------------------------------------------------------
_MESHES = {}  # (kind, variant) -> mesh: hundreds of effects share a handful of meshes


def _cached(kind, seed, build, variants=4):
    key = (kind, seed % variants)
    me = _MESHES.get(key)
    if me is None or me.name not in bpy.data.meshes:
        me = _MESHES[key] = build(random.Random(1000 * len(kind) + seed % variants))
    return me


def impact_star(coll, cam, loc, t, size=1.0, colours=((255, 255, 255), (255, 214, 60)), spikes=11, inner=(0.32, 0.45),
                seed=1, fps=FPS):
    """A spiky comic 'hit' star facing the camera: ink rim, colour star, white core; pops in 7 frames.
    spikes=4, inner=(0.12, 0.16): a four-point sparkle."""
    rng = random.Random(seed)

    def build(r):
        radii = [r.uniform(0.85, 1.0) if i % 2 == 0 else r.uniform(*inner) for i in range(spikes * 2)]
        mats = [ink_material(), flat_material("StarColour", colours[1], 1.4), flat_material("StarCore", colours[0], 2.0)]
        verts, faces, idx = [], [], []
        for layer, (scale, z) in enumerate(((1.16, -0.02), (1.0, 0.0), (0.55, 0.02))):
            base = len(verts)
            verts.append((0, 0, z))
            for i, rad in enumerate(radii):
                a = math.pi * i / spikes
                verts.append((scale * rad * math.cos(a), scale * rad * math.sin(a), z))
            m = len(radii)
            for i in range(m):
                faces.append((base, base + 1 + i, base + 1 + (i + 1) % m))
                idx.append(layer)
        return _mesh("Star", verts, faces, mats, idx)

    ob = _object("Star", _cached("star%d" % spikes, seed, build), coll, loc)
    ob.rotation_euler.z = rng.uniform(0, math.pi)
    con = ob.constraints.new("TRACK_TO")
    con.target, con.track_axis, con.up_axis = cam, "TRACK_Z", "UP_Y"
    f = 1 / fps
    _key_scale(ob, [(0, 0), (t - f, 0), (t, 0.7 * size), (t + f, 1.2 * size), (t + 3 * f, 1.0 * size),
                    (t + 6 * f, 0.75 * size), (t + 7 * f, 0)], fps, "LINEAR")
    return ob


def dust_puff(coll, loc, t, size=1.0, colour=(246, 238, 220), balls=7, life=0.8, rise=1.2, seed=1, fps=FPS):
    """A comic dust cloud: toon balls with an ink outline that burst out, drift up and shrink away."""
    def build(r):
        bm = bmesh.new()
        for i in range(balls):
            a = 2 * math.pi * i / balls + r.uniform(-0.3, 0.3)
            rad = r.uniform(0.45, 0.8)
            c = Vector((math.cos(a) * rad, math.sin(a) * rad, r.uniform(0.15, 0.6)))
            res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r.uniform(0.38, 0.6))
            bmesh.ops.translate(bm, vec=c, verts=res["verts"])
        me = bpy.data.meshes.new(PREFIX + "Dust")
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(toon_material("Dust", colour, shade=0.7))
        return me

    ob = _object("Dust", _cached("dust", seed, build), coll, loc)
    ob.rotation_euler.z = random.Random(seed).uniform(0, 2 * math.pi)
    add_outline(ob, 0.06)
    f = 1 / fps
    _key_scale(ob, [(0, 0), (t - f, 0), (t, 0.35 * size), (t + 0.12, 1.0 * size), (t + life * 0.6, 0.85 * size),
                    (t + life, 0)], fps)
    z0 = loc[2]
    for tt, z in ((t, z0), (t + life, z0 + rise * size)):
        ob.location.z = z
        ob.keyframe_insert("location", index=2, frame=frame(tt, fps))
    return ob


def spark_burst(coll, loc, t, size=1.0, n=14, colour=(255, 236, 160), up=0.6, life=0.35, seed=1, fps=FPS):
    """Sparks flying out as one object: thin diamonds on rays, scaled out from the centre, then gone."""
    rng = random.Random(seed)

    def build(r):
        verts, faces = [], []
        for i in range(n):
            d = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-0.2, 1) + up)).normalized()
            side = d.cross(Vector((0, 0, 1)))
            side = (side if side.length > 1e-3 else Vector((1, 0, 0))).normalized() * r.uniform(0.03, 0.06)
            r0, r1 = r.uniform(0.3, 0.6), r.uniform(0.9, 1.4)
            mid = d * (r0 + r1) / 2
            base = len(verts)
            verts += [d * r0, mid + side, d * r1, mid - side]
            faces.append((base, base + 1, base + 2, base + 3))
        return _mesh("Sparks", verts, faces, [flat_material("Spark", colour, 2.5)])

    ob = _object("Sparks", _cached("sparks", seed, build), coll, loc)
    ob.rotation_euler.z = rng.uniform(0, math.pi)
    f = 1 / fps
    _key_scale(ob, [(0, 0), (t - f, 0), (t, 0.4 * size), (t + life * 0.5, 1.3 * size), (t + life, 1.8 * size),
                    (t + life + f, 0)], fps, "LINEAR")
    return ob


def shock_ring(coll, loc, t, r1=8.0, dur=0.35, colour=(255, 255, 255), facing=None, seed=1, fps=FPS):
    """A flat ring wave: colour band with an ink edge, growing from 0 to r1. facing=None lies flat (Blender Z up)."""
    v1, f1 = _ring_verts(0.9, 1.0, 48)
    v2, f2 = _ring_verts(1.0, 1.06, 48, -0.002)
    faces = f1 + [tuple(i + len(v1) for i in fc) for fc in f2]
    me = _mesh("Ring", v1 + v2, faces, [flat_material("RingBand", colour, 2.0), ink_material()],
               [0] * len(f1) + [1] * len(f2))
    ob = _object("Ring", me, coll, loc)
    if facing is not None:
        ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = Vector(facing).to_track_quat("Z", "Y")
    f = 1 / fps
    _key_scale(ob, [(0, 0), (t - f, 0), (t, (0.15 * r1,) * 2 + (1,)), (t + dur, (r1, r1, 1)), (t + dur + f, 0)], fps, "LINEAR")
    for fc in _fcurves(ob):  # ease out: fast start
        for kp in fc.keyframe_points:
            kp.interpolation, kp.easing = "EXPO", "EASE_OUT"
    return ob


def step_keys(ob, every=2, fps=FPS):
    """Animate 'on twos': resample every fcurve of ob as held (constant) keys every `every` frames."""
    for fc in _fcurves(ob):
        if len(fc.keyframe_points) < 2:
            continue
        f0, f1 = int(fc.keyframe_points[0].co.x), int(fc.keyframe_points[-1].co.x)
        samples = [(f, fc.evaluate(f)) for f in range(f0, f1 + 1, every)] + [(f1, fc.evaluate(f1))]
        while len(fc.keyframe_points):
            fc.keyframe_points.remove(fc.keyframe_points[0])
        for f, v in samples:
            kp = fc.keyframe_points.insert(f, v)
            kp.interpolation = "CONSTANT"


def spike_crown(coll, loc, frames, radius=3.0, height=3.0, n=22,
                palettes=(((40, 80, 255), (0, 0, 0)), ((60, 255, 90), (0, 0, 0)), ((255, 230, 40), (220, 20, 30)),
                          ((60, 240, 255), (255, 255, 255)), ((255, 255, 255), (20, 20, 60))), seed=1, fps=FPS):
    """A ring of flat spikes round an impact, shown for single frames (or short runs) in a new flat palette
    each time. frames: [(t, n_frames)]. Blender Z up, spikes point up and out."""
    rng = random.Random(seed)
    objs = []
    for k, (fill, rim) in enumerate(palettes):
        verts, faces, idx = [], [], []
        for i in range(n):
            a = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / n
            w = rng.uniform(0.18, 0.32)
            h = height * rng.uniform(0.45, 1.0)
            c, sn = math.cos(a), math.sin(a)
            lean = rng.uniform(0.25, 0.6)
            for layer, (grow, off) in enumerate(((1.18, -0.03), (1.0, 0.0))):
                base = len(verts)
                ww, hh = w * grow, h * grow
                verts += [(radius * c - ww * sn, radius * sn + ww * c, 0),
                          (radius * c + ww * sn, radius * sn - ww * c, 0),
                          ((radius + lean * hh) * c + off * c, (radius + lean * hh) * sn + off * sn, hh)]
                faces.append((base, base + 1, base + 2))
                idx.append(layer)
        mats = [flat_material("CrownRim%d" % k, rim, 1.2), flat_material("CrownFill%d" % k, fill, 1.6)]
        ob = _object("Crown%d" % k, _mesh("Crown%d" % k, verts, faces, mats, idx), coll, loc)
        ob.rotation_euler.z = rng.uniform(0, math.pi)
        objs.append(ob)
    spans = [[] for _ in objs]
    for j, (t, nf) in enumerate(frames):
        spans[j % len(objs)].append((frame(t, fps), frame(t, fps) + nf))
    for ob, sp in zip(objs, spans):
        _show_spans(ob, sp, fps)
    return objs


def slash_arc(coll, loc, t, radius=3.0, rot=(0.0, 0.0, 0.0), sweep=200.0, width=0.35,
              colours=((255, 255, 255), (255, 190, 40)), life=0.27, seed=1, fps=FPS):
    """A crescent slash: white core, colour edge, tapered ends; snaps open over 2 frames, holds, thins out.
    rot: Euler (radians) of the crescent plane."""
    rng = random.Random(seed)

    def build(r):
        verts, faces, idx = [], [], []
        seg = 28
        for layer, (wmul, z) in enumerate(((1.0, -0.01), (0.45, 0.0))):
            base = len(verts)
            for i in range(seg + 1):
                u = i / seg
                a = math.radians(-sweep / 2 + sweep * u)
                taper = math.sin(math.pi * u) ** 0.8
                w = width * wmul * taper
                verts += [((1 - w) * math.cos(a), (1 - w) * math.sin(a), z), ((1 + w * 0.4) * math.cos(a), (1 + w * 0.4) * math.sin(a), z)]
            for i in range(seg):
                faces.append((base + 2 * i, base + 2 * i + 1, base + 2 * i + 3, base + 2 * i + 2))
                idx.append(layer)
        mats = [flat_material("SlashEdge", colours[1], 2.0), flat_material("SlashCore", colours[0], 3.0)]
        return _mesh("Slash", verts, faces, mats, idx)

    ob = _object("Slash", _cached("slash", seed, build), coll, loc)
    ob.rotation_euler = rot
    f = 1 / fps
    _key_scale(ob, [(0, 0), (t - f, 0), (t, (radius * 0.6,) * 2 + (1,)), (t + 2 * f, (radius,) * 2 + (1,)),
                    (t + life * 0.7, (radius * 1.08,) * 2 + (1,)), (t + life, (radius * 1.12, radius * 1.12, 0.05)),
                    (t + life + f, 0)], fps, "LINEAR")
    return ob


def screen_card(cam, coll, name, spans, colour=(200, 20, 40), halftone=None, dots=60, fov=None, fps=FPS):
    """A flat full-screen colour card just in front of the lens (hides the scene) for the given spans.
    halftone=(r, g, b): comic dots of that colour over it, `dots` across the frame height."""
    m = bpy.data.materials.get(PREFIX + name) or bpy.data.materials.new(PREFIX + name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    if "fx_done" in m:
        del m["fx_done"]  # rebuilt: wrap it again
    n, l = nt.nodes, nt.links
    col = n.new("ShaderNodeRGB")
    col.outputs[0].default_value = (*rgb(colour), 1)
    out_col = col.outputs[0]
    if halftone is not None:
        tc = n.new("ShaderNodeTexCoord")
        mp = n.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (dots * 16 / 9, dots, 1)
        l.new(tc.outputs["Window"], mp.inputs["Vector"])
        fr = n.new("ShaderNodeVectorMath")
        fr.operation = "FRACTION"
        l.new(mp.outputs[0], fr.inputs[0])
        sub = n.new("ShaderNodeVectorMath")
        sub.operation = "SUBTRACT"
        sub.inputs[1].default_value = (0.5, 0.5, 0.0)
        l.new(fr.outputs[0], sub.inputs[0])
        ln = n.new("ShaderNodeVectorMath")
        ln.operation = "LENGTH"
        l.new(sub.outputs[0], ln.inputs[0])
        sep = n.new("ShaderNodeSeparateXYZ")
        l.new(tc.outputs["Window"], sep.inputs[0])
        rad = _math(n, l, "MULTIPLY", sep.outputs["Y"], 0.55)  # dots grow down the frame
        dot = _math(n, l, "LESS_THAN", ln.outputs["Value"], rad)
        out_col = _mix_rgb(n, l, dot, col.outputs[0], rgb(halftone))
    e = n.new("ShaderNodeEmission")
    l.new(out_col, e.inputs["Color"])
    o = n.new("ShaderNodeOutputMaterial")
    l.new(e.outputs[0], o.inputs["Surface"])
    m["fx_done"] = LOOK_VERSION  # a card is its own look
    fov = fov if fov is not None else cam.data.angle_y
    d = max(cam.data.clip_start * 3, 0.4)
    h = d * math.tan(fov / 2) * 1.3
    ob = _object(name, _mesh(name, [(-2 * h, -h, 0), (2 * h, -h, 0), (2 * h, h, 0), (-2 * h, h, 0)], [(0, 1, 2, 3)], [m]),
                 coll, (0, 0, -d), cam)
    _show_spans(ob, [(frame(a, fps), frame(b, fps)) for a, b in spans], fps)
    return ob


def impact_series(scene, t, cards, fps=FPS):
    """A burst of impact cards from time t: cards = [(n_frames, {look props}), ...], one after another,
    each a hard cut; ends back on the normal look. A card dict may hold 'fade': True to ramp into the next.
    Example (a 6-frame burst): [(1, dict(fx_flash=1, fx_inv=1)), (2, dict(fx_sil=1)), (1, dict(fx_neg=1)),
    (2, dict(fx_thresh=1, fx_inv=1))]."""
    f = frame(t, fps)  # whole frames from here on: seconds would round two cards onto one frame
    for nf, look in cards:
        vals = {k: 0.0 for k in FX_PROPS if k not in KEEP}
        vals.update({k: v for k, v in look.items() if k != "fade"})
        key_fx(scene, 0, fps, fade=bool(look.get("fade")), at_frame=f, **vals)
        f += nf
    key_fx(scene, 0, fps, at_frame=f, **{k: 0.0 for k in FX_PROPS if k not in KEEP})
    return (f - 1) / fps


# Test gallery ------------------------------------------------------------------------------------------
def gallery():
    """Every effect and frame look side by side, for look renders. Frames 1-75 at 30 fps."""
    scene = bpy.data.scenes.get("FXG") or bpy.data.scenes.new("FXG")  # its own scene: other work stays untouched
    if bpy.context.window:
        bpy.context.window.scene = scene
    for ob in [o for o in bpy.data.objects if o.name.startswith(PREFIX) or o.name.startswith("FXG_")]:
        bpy.data.objects.remove(ob)
    coll = bpy.data.collections.get("FXG") or bpy.data.collections.new("FXG")
    if coll.name not in scene.collection.children:
        scene.collection.children.link(coll)
    scene.frame_start, scene.frame_end = 1, 75
    scene.render.fps = FPS
    cam = bpy.data.objects.new("FXG_Camera", bpy.data.cameras.new("FXG_Camera"))
    coll.objects.link(cam)
    cam.location = (0, -14, 3.2)
    cam.rotation_euler = (math.radians(84), 0, 0)
    cam.data.lens = 30
    scene.camera = cam
    sun = bpy.data.objects.new("FXG_Sun", bpy.data.lights.new("FXG_Sun", "SUN"))
    coll.objects.link(sun)
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(30))
    sun.data.energy = 3.0
    if not scene.world or scene.world.name != "FXG_World":
        scene.world = bpy.data.worlds.get("FXG_World") or bpy.data.worlds.new("FXG_World")
    scene.world.use_nodes = True
    bg = next(nd for nd in scene.world.node_tree.nodes if nd.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (*rgb((40, 46, 90)), 1)
    ground = _object("Ground", _mesh("Ground", [(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [(0, 1, 2, 3)],
                                     [toon_material("Ground", (170, 150, 120))]), coll)
    for i, (x, c) in enumerate(((-4.5, (40, 160, 170)), (0, (230, 200, 160)), (4.5, (255, 180, 40)))):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.6)
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.12, segments=2, affect="EDGES")
        me = bpy.data.meshes.new("FXG_Block%d" % i)
        bm.to_mesh(me)
        bm.free()
        cube = bpy.data.objects.new("FXG_Block%d" % i, me)
        cube.location, cube.scale = (x, 2, 1.6), (1, 1, 2)
        coll.objects.link(cube)
        cube.data.materials.append(toon_material("Block%d" % i, c))
        if i == 1:  # the middle block plays the hero (silhouette, kept in the void)
            cube.data.materials[0]["fx_hero"] = 1.0
            add_outline(cube, 0.08, flat_material("HeroInk", (0, 0, 0), 1.0, ink=True))
            cube.data.materials[-1]["fx_hero"] = 1.0
            continue
        add_outline(cube, 0.08)
    step_keys(dust_puff(coll, (-4.5, 0.5, 0), 0.10, 1.6, seed=3))
    spark_burst(coll, (0, 0.5, 2.0), 0.10, 2.2, seed=4)
    impact_star(coll, cam, (4.5, 0.2, 2.6), 0.10, 1.6, seed=5)
    impact_star(coll, cam, (2.2, 0.0, 4.2), 0.30, 0.9, spikes=4, inner=(0.12, 0.16), seed=6)
    shock_ring(coll, (0, 1, 0.05), 0.10, 7.0, 0.5)
    spike_crown(coll, (0, 2, 0), [(0.20, 2), (0.40, 1), (0.60, 3), (0.80, 1)], radius=2.2, height=2.6)
    for k in range(3):
        slash_arc(coll, (0, 1.8, 2.0), 0.15 + 0.08 * k, 2.6 + 0.4 * k, (math.radians(70 + 25 * k), math.radians(-30 + 30 * k), 0), seed=k)
    speed_lines(cam, coll, "Radial", [(0.0, 0.5)], (0, 0, 0))
    speed_lines(cam, coll, "Streaks", [(0.5, 1.0)], (255, 255, 255), style="parallel", n=40, direction=(0.3, -1.0), seed=2)
    screen_card(cam, coll, "Card", [(1.80, 1.90)], (200, 20, 40), halftone=(255, 210, 40))
    comicify_all(scene)
    clear_fx(scene)
    key_fx(scene, 0.0)
    impact_series(scene, 1.0, [(1, dict(fx_flash=1, fx_inv=1)), (2, dict(fx_sil=1)), (1, dict(fx_neg=1)),
                               (2, dict(fx_thresh=1, fx_inv=1)), (3, dict(fx_void=1)), (2, dict(fx_sketch=1)),
                               (2, dict(fx_sketch=1, fx_sepia=1)), (2, dict(fx_sil=1, fx_inv=1))])
    key_fx(scene, 2.0, fx_flash=1, fade=True)  # a white that clears over 6 frames
    key_fx(scene, 2.2, fx_flash=0)
    try:
        scene.render.engine = "BLENDER_EEVEE"
    except TypeError:
        pass
    scene.view_settings.view_transform = "Standard"
    print("comic fx gallery built:", len(coll.objects), "objects")


if __name__ == "__main__":
    gallery()
