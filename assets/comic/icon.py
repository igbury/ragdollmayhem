# Game pass icon: one model from its .blend on a drawn comic background, 512x512, kept inside the circle Roblox crops to.
# blender -b ufo/ufo.blend -P comic/icon.py -- ufo      (or k2pl/k2pl.blend ... -- k2pl) -> <model dir>/icon.png
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector as V

N, OUT = 1024, 512  # render size, saved size
STYLE = {
    # camera direction, tilt (deg about X, Y), key/rim light colours, background
    "ufo": dict(look=(1.0, -1.15, 0.55), tilt=(8, -10), fill=0.40, centre=(0.0, 0.06),
                rim=(0.62, 0.8, 1.0), top="#12082E", bottom="#3B1677", ray="#4A1F8F", glow="#8C5CFF", beam="#7CFF9A"),
    "k2pl": dict(look=(0.42, -1.0, 0.30), tilt=(0, 0), fill=0.47, centre=(0.0, 0.0),
                 core=("K2PL_Hull", "K2PL_Turret", "K2PL_Tracks", "K2PL_Wheels"),  # the gun and masts stick out
                 rim=(1.0, 0.72, 0.35), top="#7A2A10", bottom="#3A1206", ray="#F08A24", glow="#FFD45C", beam=None),
}


def hexc(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def render(st, path):
    sc = bpy.context.scene
    objs = [o for o in sc.objects if o.type == "MESH"]
    co = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in objs])
    core = np.concatenate([np.full(len(o.data.vertices), o.name in st.get("core", (o.name,))) for o in objs])
    mid = V(((co.min(0) + co.max(0)) / 2).tolist())
    tilt = Matrix.Translation(mid) @ Matrix.Rotation(math.radians(st["tilt"][0]), 4, "X") \
        @ Matrix.Rotation(math.radians(st["tilt"][1]), 4, "Y") @ Matrix.Translation(-mid)
    for o in objs:
        o.matrix_world = tilt @ o.matrix_world
    co = np.array([tilt @ V(p) for p in co])

    sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x = sc.render.resolution_y = N
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = "RGBA"
    w = bpy.data.worlds.new("Icon")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (*st["rim"], 1), 0.5
    look = V(st["look"]).normalized()
    for name, energy, col, d in (("Key", 2.4, (1, 0.97, 0.92), V((0.5, -0.9, 1.0))),
                                 ("Rim", 3.0, st["rim"], V((-0.6, 1.0, 0.45)))):
        L = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
        L.data.energy, L.data.color = energy, col
        L.rotation_euler = d.to_track_quat("Z", "Y").to_euler()  # light shines along -Z, from d
        sc.collection.objects.link(L)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens, cam.data.sensor_fit = 40, "HORIZONTAL"
    cam.rotation_euler = (-look).to_track_quat("-Z", "Y").to_euler()
    R = cam.rotation_euler.to_matrix()
    right, up = R @ V((1, 0, 0)), R @ V((0, 1, 0))
    f = cam.data.lens / cam.data.sensor_width  # image half-width 0.5 at depth 1 -> x/z*f
    dist = float(np.linalg.norm(co.max(0) - co.min(0)))
    for _ in range(12):  # fit: every vertex inside a circle of radius `fill`, centred on `centre`
        cam.location = mid + look * dist
        rel = co - np.array(cam.location)
        z = rel @ -np.array(look)  # depth in front of the camera
        x, y = (rel @ np.array(right)) / z * f, (rel @ np.array(up)) / z * f
        cx, cy = (x[core].min() + x[core].max()) / 2, (y[core].min() + y[core].max()) / 2  # centre on the body
        cam.data.shift_x, cam.data.shift_y = cx - st["centre"][0], cy - st["centre"][1]
        reach = np.sqrt((x - cx) ** 2 + (y - cy) ** 2).max()
        dist *= reach / st["fill"]
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def blur(a, r):
    for ax in (0, 1):
        c = np.cumsum(np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(2)], mode="edge"), axis=ax)
        a = (np.take(c, range(2 * r + 1, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * r - 1), axis=ax)) / (2 * r + 1)
    return a


def background(st, a):
    yy, xx = np.mgrid[0:N, 0:N] / N  # Blender pixels start at the bottom: yy is height
    cx, cy = 0.5, 0.5 + st["centre"][1] * 0.5
    dx, dy = xx - cx, yy - cy
    r, ang = np.hypot(dx, dy), np.arctan2(dy, dx)
    img = hexc(st["bottom"]) + (hexc(st["top"]) - hexc(st["bottom"])) * yy[..., None]
    rays = (np.sin(ang * 14) > 0).astype(float) * np.clip(1.2 - r * 1.6, 0, 1)
    img = img + (hexc(st["ray"]) - img) * (rays * 0.55)[..., None]
    img = img + (hexc(st["glow"]) - img) * (np.exp(-(r / 0.30) ** 2) * 0.85)[..., None]
    if st["beam"]:  # a tractor beam under the saucer, and stars
        rng = np.random.default_rng(7)
        for sx, sy, s in zip(rng.random(90), rng.random(90), rng.random(90)):
            img = img + (np.exp(-((xx - sx) ** 2 + (yy - sy) ** 2) / (0.0012 + 0.0025 * s) ** 2) * (0.4 + 0.6 * s))[..., None]
    img = img * (1 - np.clip((r - 0.42) / 0.35, 0, 1) ** 1.5 * 0.65)[..., None]  # vignette
    if st["beam"]:
        width = 0.10 + (cy - yy) * 0.55
        beam = np.clip(1 - np.abs(dx) / np.maximum(width, 1e-3), 0, 1) ** 0.4 * (yy < cy) * np.clip(yy / 0.45, 0, 1)
        img = img + (hexc(st["beam"]) - img) * (beam * 0.7)[..., None]
    shadow = np.roll(blur(a, 18), (-26, 10), axis=(0, 1))  # soft drop shadow, down and right
    img = img * (1 - shadow * 0.45)[..., None]
    ink = np.clip(blur(a, 5) * 6, 0, 1)  # a thick ink line around the silhouette
    return img * (1 - ink)[..., None] + np.array([0.04, 0.05, 0.06]) * ink[..., None]


def main():
    name = sys.argv[sys.argv.index("--") + 1]
    st = STYLE[name]
    here = os.path.dirname(bpy.data.filepath)
    raw = os.path.join(bpy.app.tempdir, "icon_raw.png")
    render(st, raw)
    im = bpy.data.images.load(raw)
    px = np.array(im.pixels[:]).reshape(N, N, 4)
    a = px[..., 3]
    out = background(st, a) * (1 - a[..., None]) + px[..., :3] * a[..., None]
    out = np.clip(out, 0, 1).reshape(OUT, N // OUT, OUT, N // OUT, 3).mean((1, 3))
    save = bpy.data.images.new("Icon", OUT, OUT, alpha=False)
    save.pixels[:] = np.dstack([out, np.ones((OUT, OUT))]).ravel()
    save.filepath_raw, save.file_format = os.path.join(here, "icon.png"), "PNG"
    save.save()
    print("ICON", save.filepath_raw)


main()
