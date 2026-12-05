# Seamless snow textures for the Christmas Arena's MaterialVariant "XmasSnow" (server/Christmas).
# Writes assets/xmas/snow/{color,normal,roughness}.png, 1024 px, tiling (all noise is periodic: FFT-filtered).
#   color:     soft white, hollows a touch blue, sparse sparkle grains (the part's Color tints it)
#   normal:    gentle wind-blown lumps + fine grain, from one height field
#   roughness: matte snow, the sparkle grains glossy so they catch the light
# Run: python3 assets/xmas/snow_texture.py   (needs numpy and pillow)
import os

import numpy as np
from PIL import Image

N = 1024
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "snow")
rng = np.random.default_rng(1225)


def noise(lo: float, hi: float, stretch: float = 1.0) -> np.ndarray:
    """periodic band-limited noise, frequencies lo..hi cycles per tile; stretch < 1 squashes along y (wind)"""
    f = np.fft.fftfreq(N) * N
    fx, fy = np.meshgrid(f, f)
    r = np.sqrt(fx ** 2 + (fy / stretch) ** 2)
    band = np.exp(-(((np.log(r + 1e-9) - np.log((lo * hi) ** 0.5)) / np.log(hi / lo) * 2) ** 2))
    n = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * band))
    return (n - n.mean()) / n.std()


h = 1.0 * noise(2, 6) + 0.55 * noise(6, 16, 0.6) + 0.25 * noise(16, 40) + 0.08 * noise(80, 250)
h = (h - h.min()) / (h.max() - h.min())

# sparkles: single grains, a few per thousand pixels
spark = (rng.random((N, N)) > 0.9965).astype(np.float32)
spark = np.maximum(spark, 0.6 * (np.roll(spark, 1, 0) + np.roll(spark, 1, 1)) * (rng.random((N, N)) > 0.5))
spark = np.clip(spark, 0, 1)

# colour: 0.86..0.97 white, a cold blue in the hollows
shade = 0.86 + 0.11 * h
col = np.stack([shade - 0.035 * (1 - h), shade - 0.015 * (1 - h), shade + 0.02 * (1 - h)], -1)
col = col + 0.008 * noise(120, 400)[..., None]
col = np.clip(col * (1 - spark[..., None]) + spark[..., None] * 1.0, 0, 1)

# normal (OpenGL, +Y up, as Roblox reads it) from the height field
strength = 5.0
dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * N / 2 / 255 * strength
dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * N / 2 / 255 * strength
nrm = np.stack([-dx, dy, np.ones_like(h)], -1)
nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)

rough = np.clip(0.72 + 0.12 * (1 - h) - 0.55 * spark, 0, 1)

os.makedirs(OUT, exist_ok=True)
Image.fromarray((col * 255).astype(np.uint8)).save(os.path.join(OUT, "color.png"))
Image.fromarray(((nrm * 0.5 + 0.5) * 255).astype(np.uint8)).save(os.path.join(OUT, "normal.png"))
Image.fromarray((rough * 255).astype(np.uint8)).save(os.path.join(OUT, "roughness.png"))
print("wrote", OUT)
