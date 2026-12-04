"""SIGNATURE move of the boxing gloves in the game, its effects, step 1 of 3 (the vault's card: "Plan przejscia do gry"): draws the
approved preview's effects alone, frame by frame, as the film's own lens sees them, with how far away each of them is.

Run in the open Blender through MCP with gloves_fx.blend in it (DARK), a few frames a call:
  exec(compile(open(P).read(), P, "exec"), {"__name__": "__main__", "__file__": P, "OUT": folder, "FRAMES": range(1, 247)})

Every frame gives up to four pictures in OUT: <f>_s the solid drawings, <f>_a the see-through air (both with alpha; on the impact cards <f>_c
alone, their rays and stars), and the same with a z, how far they are (red channel of an .exr, studs along the lens's axis), and bodies.json how far the two figures' gloves, chests and heads are in every
frame. They are WIDE pictures: the film's own frame with a margin, for screens wider
and taller than 16:9. The scene is put back afterwards and never saved. Then trace_fx.py.
"""
import json
import os

import bpy
from mathutils import Vector

TALL, WIDE = 1.16, 2.34  # the picture in heights of the film's own frame
HIGH = 1500  # pixels
AIR = ("AFX_Air", "AFX_AirThin", "AFX_AirDay", "AFX_Dome")
FULL = ("AFX_Strand",)  # nearly opaque: drawn opaque
FAR = 100.0
CARDS = range(191, 195)  # whole-frame cards: only what was drawn for them (_c)
LOOKS = ("fx_thresh", "fx_inv", "fx_sketch", "fx_sepia", "fx_flash", "fx_void", "fx_sil", "fx_neg", "fx_grade")


def card(o):
    return o.material_slots[0].material.name.startswith("SG_Card")


def curves(sc):
    act = sc.animation_data and sc.animation_data.action
    if not act:
        return []
    if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])):
        return list(act.fcurves)
    return [fc for la in act.layers for st in la.strips for bag in st.channelbags for fc in bag.fcurves]


def run(out, frames):
    sc, vl = bpy.context.scene, bpy.context.view_layer
    cam = sc.camera
    col = bpy.data.collections["SG_Effects"]
    r, im = sc.render, sc.render.image_settings
    keep = [(r, k, getattr(r, k)) for k in ("resolution_x", "resolution_y", "resolution_percentage", "film_transparent", "use_motion_blur", "use_compositing", "filepath",
                                            "filter_size", "use_file_extension")]
    keep += [(im, k, getattr(im, k)) for k in ("file_format", "color_mode", "color_depth")]
    keep += [(cam.data, "sensor_height", cam.data.sensor_height), (sc.eevee, "taa_render_samples", sc.eevee.taa_render_samples)]
    was_frame = sc.frame_current
    others = [bpy.data.collections[n] for n in ("SG_Map", "SG_Player", "SG_Dummy")]
    keep += [(c, "hide_render", c.hide_render) for c in others + [col]]
    solid, air = [], []
    for o in col.objects:
        if o.type == "MESH":
            (air if o.material_slots and o.material_slots[0].material.name.split(".")[0] in AIR else solid).append(o)
    mats = {s.material for o in solid + air for s in o.material_slots}
    undo = []
    groups = {}
    for k, obs in (("s", [o for o in solid if not card(o)]), ("a", air), ("c", [o for o in solid if card(o)])):
        groups[k] = c = bpy.data.collections.new("BK_" + k)  # (an object's own hiding is keyed: groups are shown and hidden whole)
        sc.collection.children.link(c)
        for o in obs:
            c.objects.link(o)
    looks = [fc for fc in curves(sc) if fc.data_path.startswith('["fx_')]
    try:
        for c in others + [col]:
            c.hide_render = True
        for fc in looks:
            fc.mute = True
        for k in LOOKS:
            keep.append((sc, k, sc[k]))
            sc[k] = 0.0
        os.makedirs(out, exist_ok=True)
        cam.data.sensor_height *= TALL
        r.resolution_y, r.resolution_x, r.resolution_percentage = HIGH, round(HIGH * WIDE / TALL), 100
        r.film_transparent, r.use_motion_blur, r.use_compositing, r.filter_size = True, False, False, 0.0
        sc.eevee.taa_render_samples = 1  # pure colours up to the edge: they are traced
        # the looks of the cards and the negatives are the game's own business
        for m in mats:
            nt = m.node_tree
            if m.name.split(".")[0] in FULL:
                mix = next(n for n in nt.nodes if n.type == "MIX_SHADER" and "fx_alpha" in n)
                gt = nt.nodes.new("ShaderNodeMath")
                gt.operation, gt.inputs[1].default_value = "GREATER_THAN", 0.4
                src = mix.inputs[0].links[0].from_socket
                nt.links.new(src, gt.inputs[0])
                nt.links.new(gt.outputs[0], mix.inputs[0])
                undo.append(("link", nt, src, mix.inputs[0], gt))
        depth = {}
        for m in mats:
            nt = m.node_tree
            em = next(n for n in nt.nodes if n.type == "EMISSION")
            cd = nt.nodes.new("ShaderNodeCameraData")
            dv = nt.nodes.new("ShaderNodeMath")
            dv.operation, dv.inputs[1].default_value = "DIVIDE", FAR
            nt.links.new(cd.outputs["View Z Depth"], dv.inputs[0])
            ci, si = em.inputs["Color"], em.inputs["Strength"]
            depth[m] = (nt, em, dv, ci.links[0].from_socket if ci.is_linked else tuple(ci.default_value), si.links[0].from_socket if si.is_linked else si.default_value)
            undo.append(("nodes", nt, cd, dv))

        def as_depth(on):
            for nt, em, dv, c, s in depth.values():
                ci, si = em.inputs["Color"], em.inputs["Strength"]
                for i, v in ((ci, c), (si, s)):
                    if i.is_linked:
                        nt.links.remove(i.links[0])
                if on:
                    nt.links.new(dv.outputs[0], ci)
                    si.default_value = 1.0
                else:
                    for i, v in ((ci, c), (si, s)):
                        if hasattr(v, "links"):
                            nt.links.new(v, i)
                        else:
                            i.default_value = v
        for f in frames:
            sc.frame_set(f)
            live = {k: sum(not o.hide_render for o in c.objects) for k, c in groups.items()}
            for what in (("c",) if f in CARDS else ("s", "a")):
                if not live[what]:
                    continue
                for k, c in groups.items():
                    c.hide_render = k != what
                for z in (False, True):
                    as_depth(z)
                    im.file_format = "OPEN_EXR" if z else "PNG"
                    im.color_mode, im.color_depth = "RGBA", "32" if z else "8"
                    r.filepath = os.path.join(out, "%04d_%s%s%s" % (f, what, "z" if z else "", ".exr" if z else ".png"))
                    bpy.ops.render.render(write_still=True)
                as_depth(False)
            print(f, live, end="; ")
    finally:
        for c in groups.values():
            bpy.data.collections.remove(c)
        for fc in looks:
            fc.mute = False
        for u in undo:
            if u[0] == "link":
                u[1].links.new(u[2], u[3])
                u[1].nodes.remove(u[4])
            else:
                u[1].nodes.remove(u[2])
                u[1].nodes.remove(u[3])
        for o, k, v in keep:
            if k in LOOKS:
                o[k] = v
            else:
                setattr(o, k, v)
        sc.frame_set(was_frame)


def bodies(out):
    sc = bpy.context.scene
    was, far = sc.frame_current, {}
    for f in range(sc.frame_start, sc.frame_end + 1):
        sc.frame_set(f)
        inv = sc.camera.matrix_world.inverted()
        obs = [bpy.data.objects["SG_" + n] for n in ("PlayerRightHand", "PlayerLeftHand", "PlayerUpperTorso", "PlayerHead", "DummyUpperTorso", "DummyHead")]
        far[f] = [round(-(inv @ o.matrix_world @ (sum((Vector(c) for c in o.bound_box), Vector()) / 8)).z, 3) for o in obs if not o.hide_render]
    sc.frame_set(was)
    with open(os.path.join(out, "bodies.json"), "w") as fh:
        json.dump(far, fh)


if __name__ == "__main__":
    run(globals()["OUT"], globals()["FRAMES"])
    bodies(globals()["OUT"])
