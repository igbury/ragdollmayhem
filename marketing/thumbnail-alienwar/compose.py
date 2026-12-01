# Alien vs soldier thumbnail: Studio captures on a magenta backdrop, keyed out, over the blurred map.
import math
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

W, H = 1920, 1080
HERE = __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0] if ("\\" in __file__ or "/" in __file__) else "."


def path(n):
    return f"{HERE}/{n}"


def cutout(name):
    a = np.asarray(Image.open(path(name)).convert("RGB")).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    key = np.minimum(r, b) - g  # magenta: R and B far above G
    ratio = key / np.maximum(np.maximum(r, b), 110)  # floor: dark outlines with a purple cast stay solid  # relative, so the lit/glared backdrop keys too
    alpha = np.clip(1 - (ratio - 0.15) / 0.2, 0, 1)
    # despill the edges: pull R and B back toward G where the backdrop bled in
    spill = np.clip(key, 0, None) * (alpha < 0.999)
    a[..., 0] -= spill * 0.8
    a[..., 2] -= spill * 0.8
    a = np.clip(a, 0, 255)
    img = Image.fromarray(np.dstack([a, alpha * 255]).astype(np.uint8), "RGBA")
    m = img.getchannel("A").filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    img.putalpha(m)
    img = img.crop(img.getbbox())
    pad = Image.new("RGBA", (img.width + 120, img.height + 120), (0, 0, 0, 0))  # room for the glow
    pad.paste(img, (60, 60))
    return pad


def glow(img, color, radius):
    a = img.getchannel("A").filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(radius))
    g = Image.new("RGBA", img.size, color + (0,))
    g.putalpha(a.point(lambda v: min(255, int(v * 1.6))))
    return g


# background: the map, cover-fit, blurred, darkened at the edges
bg = Image.open(path("map.jpg")).convert("RGB")
s = max(W / bg.width, H / bg.height) * 1.08
bg = bg.resize((int(bg.width * s), int(bg.height * s)), Image.LANCZOS)
bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width - W) // 2 + W, (bg.height - H) // 2 + H))
bg = bg.filter(ImageFilter.GaussianBlur(9))
arr = np.asarray(bg).astype(np.float32)
yy, xx = np.mgrid[0:H, 0:W]
d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
arr *= np.clip(1.15 - 0.55 * d, 0.35, 1.1)[..., None]
# tint: green on the alien's side, purple on the soldier's
t = (xx / W)[..., None]
tint = (1 - t) * np.array([40, 255, 60]) + t * np.array([170, 60, 255])
arr = arr * 0.72 + tint * 0.28 * np.clip(d, 0.2, 1)[..., None]
canvas = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")

# speed lines out of the centre
lines = Image.new("RGBA", (W, H), (0, 0, 0, 0))
dr = ImageDraw.Draw(lines)
rng = np.random.default_rng(7)
for i in range(90):
    ang = rng.uniform(0, 2 * math.pi)
    r0, r1 = rng.uniform(260, 520), rng.uniform(1100, 1400)
    w = rng.uniform(0.006, 0.02)
    cx, cy = W / 2, H / 2
    pts = [(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)),
           (cx + r1 * math.cos(ang - w), cy + r1 * math.sin(ang - w)),
           (cx + r1 * math.cos(ang + w), cy + r1 * math.sin(ang + w))]
    dr.polygon(pts, fill=(255, 255, 255, int(rng.uniform(25, 70))))
canvas.alpha_composite(lines.filter(ImageFilter.GaussianBlur(1.5)))


def place(name, height, x, y, color, flip=False):
    img = cutout(name)
    if flip:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    k = height / img.height
    height = int(height)
    img = img.resize((int(img.width * k), int(img.height * k)), Image.LANCZOS)
    g = glow(img, color, 22)
    for part in (g, img):  # canvas.alpha_composite takes no negative offsets: go through a full layer
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        layer.paste(part, (x, y))
        canvas.alpha_composite(layer)
    return img.size


aw, ah = place("alien.jpg", 730 * 1.574, -340, 26, (60, 255, 90))  # chest-up: content bottom = frame bottom
sw, sh = place("soldier.jpg", 675 * 1.62, 1090, 84, (255, 190, 40))

# title: the game's UI font (Luckiest Guy), thick black outline, hard drop shadow, a slight tilt
from PIL import ImageFont

title = Image.new("RGBA", (W, H), (0, 0, 0, 0))
td = ImageDraw.Draw(title)
for text, size, cy, fill in (("ALIEN", 250, 430, (120, 255, 60)), ("WAR", 300, 670, (190, 80, 255))):
    font = ImageFont.truetype(path("LuckiestGuy-Regular.ttf"), size)
    for dx, dy, col in ((14, 16, (0, 0, 0, 255)), (0, 0, fill + (255,))):
        td.text((W / 2 + dx, cy + dy), text, font=font, fill=col, anchor="mm",
                stroke_width=16, stroke_fill=(0, 0, 0, 255))
title = title.rotate(4, resample=Image.BICUBIC, center=(W / 2, 550))
canvas.alpha_composite(title)

canvas = canvas.convert("RGB")
canvas.save(path("thumbnail.png"))
canvas.resize((256, 144), Image.LANCZOS).save(path("thumbnail-256.png"))
print("ok", (aw, ah), (sw, sh))
