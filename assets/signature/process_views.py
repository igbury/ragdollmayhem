# raw Blender looks of the gloves' film for process clips (TikTok): grey shapes, wireframe, the bodies put together part by part;
# run through Blender MCP with gloves_fx.blend open, drawn by the viewport itself (nothing is saved: the file is opened again afterwards)
import bpy, math, os
from mathutils import Vector, Quaternion
OUT = globals().get("OUT") or os.path.join(os.path.expanduser("~"), "sg_process", "")  # (hand it over on exec, with a slash at its end)
sc = bpy.context.scene
K = bpy.data.objects["SG_Camera"]
PARTS = [o for o in bpy.data.objects if o.name.startswith(("SG_Player", "SG_Dummy"))]
MAP = list(bpy.data.collections["SG_Map"].objects)
FX = list(bpy.data.collections["SG_Effects"].objects)
WIN = bpy.context.window_manager.windows[0]
AREA = next(a for a in WIN.screen.areas if a.type == "VIEW_3D")
SP = AREA.spaces.active
REG = next(r for r in AREA.regions if r.type == "WINDOW")

B = bpy.data.objects.get("BTS_Cam")
if not B:
    B = bpy.data.objects.new("BTS_Cam", bpy.data.cameras.new("BTS_Cam"))
    sc.collection.objects.link(B)
    B.rotation_mode = "QUATERNION"
    B.data.sensor_fit, B.data.sensor_height, B.data.clip_start, B.data.clip_end = "VERTICAL", 24, 0.1, 1000

KEYS = [  # film frame, eye, what it looks at, vertical field of view
    (-60, (15.5, -8, 8.5), (0, 1.0, 2.6), 38), (1, (12.5, -5.5, 6), (0.3, 0.7, 2.7), 43), (30, (13.4, -3.6, 5.8), (0, -0.6, 3.0), 55), (52, (13.4, -2.6, 5.6), (0, -0.9, 3.0), 57),
    (83, (12, -3.0, 5), (0, 0.9, 2.8), 44), (112, (11.5, -3.4, 4.6), (0.3, 0.9, 2.7), 44), (127, (11.2, -0.6, 6.4), (-1.4, 1.5, 2.5), 43),
    (160, (10.8, 0.6, 6.6), (-2.0, 1.5, 2.4), 42), (188, (10.6, 1.4, 6.2), (-2.0, 1.3, 2.7), 44), (201, (15, -1.5, 5), (-2, -1.8, 6), 57),
    (215, (16.8, -3.4, 5), (-2.5, -3.2, 6.2), 59), (230, (19.4, -4.6, 5.4), (-2, -4.2, 4.4), 59), (246, (20.4, -5.2, 5.2), (-2, -4.3, 4.0), 59)]

def hermite(f):
    n = len(KEYS)
    i = max(0, min(n - 2, sum(1 for k in KEYS if k[0] <= f) - 1))
    a, b = KEYS[i], KEYS[i + 1]
    flat = lambda k: [*k[1], *k[2], k[3]]
    def slope(j):
        if j in (0, n - 1):
            return [0] * 7
        p, q = KEYS[j - 1], KEYS[j + 1]
        return [(y - x) / (q[0] - p[0]) for x, y in zip(flat(p), flat(q))]
    h = b[0] - a[0]
    t = max(0, min(1, (f - a[0]) / h))
    h0, h1, h2, h3 = 2*t**3 - 3*t*t + 1, t**3 - 2*t*t + t, -2*t**3 + 3*t*t, t**3 - t*t
    return [h0*x + h1*h*m + h2*y + h3*h*k for x, y, m, k in zip(flat(a), flat(b), slope(i), slope(i + 1))]

def bts(f):
    v = hermite(f)
    e, t = Vector(v[:3]), Vector(v[3:6])
    B.location, B.rotation_quaternion = e, (t - e).to_track_quat("-Z", "Y")
    B.data.lens = 12 / math.tan(math.radians(v[6]) / 2)

def look(outside, kind, floor=None):
    sh, ov = SP.shading, SP.overlay
    sh.type = "WIREFRAME" if kind == "wire" else "SOLID"
    if kind == "wire":
        sh.show_xray_wireframe = True
        sh.xray_alpha_wireframe = 0.0
        sh.wireframe_color_type = "OBJECT"
    else:
        sh.light, sh.color_type, sh.single_color = "STUDIO", "OBJECT", (0.8, 0.8, 0.8)
        sh.show_cavity, sh.cavity_type, sh.show_shadows, sh.shadow_intensity, sh.show_object_outline = True, "BOTH", True, 0.35, True
        sh.show_backface_culling = True
    sh.background_type = "THEME"
    ov.show_overlays = True
    for k, v in dict(show_floor=outside, show_axis_x=outside, show_axis_y=outside, show_extras=outside, show_cursor=False, show_outline_selected=False,
                     show_object_origins=False, show_relationship_lines=False, show_text=False, show_stats=False, show_motion_paths=outside, show_bones=False).items():
        if hasattr(ov, k):
            setattr(ov, k, v)
    SP.show_gizmo = False

def shot(path, cam, w, h):
    sc.camera = cam
    SP.region_3d.view_perspective = "CAMERA"
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.image_settings.file_format = "JPEG"
    r.image_settings.quality = 94
    r.filepath = path
    with bpy.context.temp_override(window=WIN, screen=WIN.screen, area=AREA, region=REG, space_data=SP):
        bpy.ops.render.opengl(animation=False, write_still=True, view_context=True)

def show(obs, on):
    for o in obs:
        o.hide_viewport = not on


LIGHTS = [o for o in bpy.data.objects if o.type in ("LIGHT", "EMPTY")]
def paint(wire=False):
    for o in PARTS:
        o.color = (0.75, 0.86, 1, 1) if wire else (0.66, 0.66, 0.66, 1)
    for o in MAP:
        o.color = (0.28, 0.31, 0.36, 1) if wire else (0.42, 0.42, 0.42, 1)
    for o in FX:
        o.color = (0.97, 0.97, 0.97, 1)
def thin(on):  # the gloves and bodies have many small faces: fewer, for the wire look only
    for o in PARTS:
        m = o.modifiers.get("Thin")
        if on and not m and len(o.data.polygons) > 300:
            m = o.modifiers.new("Thin", "DECIMATE")
            m.ratio = 0.16 if "Hand" in o.name and "Player" in o.name else 0.4
        if m:
            m.show_viewport = on

SS = 2
TOP, BOTTOM = (1080, 1308), (1080, 608)
names = ["LeftFoot", "RightFoot", "LeftLowerLeg", "RightLowerLeg", "LeftUpperLeg", "RightUpperLeg", "LowerTorso", "UpperTorso",
         "LeftUpperArm", "RightUpperArm", "LeftLowerArm", "RightLowerArm", "LeftHand", "RightHand", "Head"]
ORDER = []
for who in ("SG_Dummy", "SG_Player"):
    for n in names:
        o = bpy.data.objects[who + n]
        ORDER.append([o] + list(o.children))
MAPORDER = [o for k in ("floor", "grid", "block", "panes", "roofs") for o in sorted(MAP, key=lambda o: o.name) if o.name.startswith("SG_" + k)]

def born(i, n, a=-52, b=-10):
    return a + (b - a) * i / (n - 1)

def assemble(g):
    for i, obs in enumerate(ORDER):
        t = g - born(i, len(ORDER))
        for k, o in enumerate(obs):
            o.hide_viewport = t < 0
            o.display_type = "WIRE" if t < 6 else "TEXTURED"
            if k == 0:
                q = max(0, 1 - t / 6)
                o.scale = [1 + 0.35 * q * q] * 3
    for i, o in enumerate(MAPORDER):
        t = g - born(i, len(MAPORDER), -50, -20)
        o.hide_viewport = t < 0
        o.display_type = "WIRE" if t < 8 else "TEXTURED"

def whole():
    for o in PARTS + MAP:
        o.display_type = "TEXTURED"
    for obs in ORDER:
        obs[0].scale = (1, 1, 1)

def top(g, path):  # the place seen from outside, with the film's camera in it
    sc.frame_set(max(1, g))
    show(FX, False); show(LIGHTS, False); show(PARTS, True)
    if g < 1:
        assemble(g)
    show(MAP, False)
    K.hide_viewport = g < -8
    bts(g)
    look(True, "solid")
    K.select_set(g >= -8)
    bpy.context.view_layer.objects.active = K
    SP.overlay.show_outline_selected = True
    shot(path, B, *TOP)
    K.select_set(False)
    K.hide_viewport = False

def bottom(g, path):  # what that camera sees
    sc.frame_set(max(1, g))
    show(FX, False); show(LIGHTS, False); show(MAP, True)
    if g < 1:
        assemble(g)
    look(False, "solid")
    shot(path, K, BOTTOM[0] * SS, BOTTOM[1] * SS)

import numpy as np
STRIPS = bpy.app.driver_namespace.setdefault("sg_strips", {})  # the shapes as the file has them, kept between calls
def strips():  # every ribbon as two edges, sorted along it (its own mesh each)
    if STRIPS:
        return
    for o in FX:
        if "afx_reveal" not in o or o.type != "MESH" or not o.data.uv_layers:
            continue
        if o.data.users > 1:
            o.data = o.data.copy()
        me = o.data
        n = len(me.vertices)
        co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
        vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi)
        u = np.zeros(n); v = np.zeros(n); u[vi] = uv[:, 0]; v[vi] = uv[:, 1]
        L, R = np.where(v < 0.25)[0], np.where(v > 0.75)[0]
        if len(L) + len(R) != n or len(L) != len(R) or len(L) < 4:
            continue
        L, R = L[np.argsort(u[L])], R[np.argsort(u[R])]
        if np.abs(u[L] - u[R]).max() > 0.02 or np.diff(u[L]).min() < 1e-5:
            continue
        STRIPS[o.name] = (co, u, L, R)
    print("strips", len(STRIPS), "of", len(FX))

def wipe():  # shown between erase and reveal only, and thinner as it goes: what the shader does in the film
    for name, (co, u, L, R) in STRIPS.items():
        o = bpy.data.objects[name]
        lo, hi = max(0.0, o["afx_erase"]), min(1.0, o["afx_reveal"])
        if hi <= lo + 0.004 or o["afx_alpha"] < 0.08 or o["afx_dissolve"] > 0.9:
            o.data.vertices.foreach_set("co", np.repeat(co[:1], len(co), 0).astype(np.float32).ravel())  # (hidden, it would not come back)
            o.data.update()
            continue
        c = np.clip(u[L], lo, hi)
        left = np.stack([np.interp(c, u[L], co[L][:, k]) for k in range(3)], 1)
        right = np.stack([np.interp(c, u[R], co[R][:, k]) for k in range(3)], 1)
        mid = (left + right) / 2
        ends = np.clip(np.minimum((c - lo) / 0.10, (hi - c) / 0.05 + 0.15), 0, 1)  # both ends come to a point
        w = (ends * max(0.0, 1 - o["afx_dissolve"]))[:, None]
        new = co.copy()
        new[L], new[R] = mid + (left - mid) * w, mid + (right - mid) * w
        o.data.vertices.foreach_set("co", new.astype(np.float32).ravel())
        o.data.update()

def tidy_fx():
    for o in FX:
        k = o.name.split("_")[1]
        if k in ("Dome", "CardRays", "CardDots", "GloveCard") or k.startswith("CardV"):
            o.hide_viewport = True

def shapes(f, path, ss=None):  # bodies and the effects' shapes, all grey
    sc.frame_set(f)
    show(LIGHTS, False); show(MAP, True); tidy_fx(); wipe()
    look(False, "solid")
    SP.shading.show_backface_culling = False
    k = ss or SS
    shot(path, K, BOTTOM[0] * k, BOTTOM[1] * k)

def wires(f, path):
    sc.frame_set(f)
    show(LIGHTS, False); show(MAP, True); show(FX, False)
    look(False, "wire")
    shot(path, K, *BOTTOM)

for o in PARTS:
    if o.modifiers.get("Outline"):
        o.modifiers["Outline"].show_viewport = False
K.data.display_size = 1.4
