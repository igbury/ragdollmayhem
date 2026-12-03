"""HEAVEN'S ARMORY's aura (client/HeavensArmoryFilm/Aura): its pictures, painted from noise into upload/aura/*.png.

    python3 assets/finisher/aura_images.py        (numpy, scipy, pillow; no Blender)

The look is the anime aura Agor showed (2026-12-03), in the film's gold: a thin bright rim and a soft glow along the
figure, dark smoke behind, black ink that breaks up into dots with a burning edge, thin strands of smoke.

  ink0..3   2 x 2 stages of one blot: whole, then breaking up into dots from the outside in (own colours)
  fog       2 x 2 puffs of smoke (grey on alpha: the game tints them)
  wisp      4 strands of smoke side by side (white on alpha)
  veil      what is behind him in the close-up instead of the evening sky: dark smoke in upright streaks (own colours)
  glow      the soft light round a limb, full to half way out (white on alpha)
"""
import os

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates, zoom

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "upload", "aura")
HOT, GOLD, AMBER, EMBER, INK = [np.array(c, float) for c in ((255, 247, 220), (255, 196, 66), (236, 124, 26), (190, 78, 18), (11, 7, 12))]


def fbm(n, cells, seed, octaves=5, gain=0.5, aspect=1.0):
    """0..1 noise, n x n; `cells` across at the coarsest, `aspect` > 1 stretches it upright."""
    r = np.random.default_rng(seed)
    out, amp, tot = np.zeros((n, n)), 1.0, 0.0
    for k in range(octaves):
        c = cells * 2 ** k
        cy = max(2, int(round(c / aspect)))
        g = r.random((cy + 4, c + 4))
        yy, xx = np.mgrid[0:n, 0:n] / n
        out += amp * map_coordinates(g, [yy * cy + 1.5, xx * c + 1.5], order=3, mode="nearest")
        tot += amp
        amp *= gain
    out /= tot
    lo, hi = np.percentile(out, (1, 99))
    return np.clip((out - lo) / (hi - lo), 0, 1)


def warp(a, seed, by, cells=3):
    n = a.shape[0]
    dx, dy = fbm(n, cells, seed) - 0.5, fbm(n, cells, seed + 1) - 0.5
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    return map_coordinates(a, [yy + dy * by * n, xx + dx * by * n], order=1, mode="nearest")


def smooth(a, lo, hi):
    x = np.clip((a - lo) / (hi - lo), 0, 1)
    return x * x * (3 - 2 * x)


def over(rgb, a, col, b):  # (premultiplied) paint `col` with alpha b on top
    return rgb * (1 - b[..., None]) + col * b[..., None], a + b - a * b


def dots(n, step, size, seed):
    """Round dots on a jittered grid, as big as `size` (0..1, n x n) says there: the ink's broken edge."""
    r = np.random.default_rng(seed)
    out = np.zeros((n, n))
    for gy in range(0, n, step):
        for gx in range(0, n, step):
            x, y = gx + r.uniform(0, step), gy + r.uniform(0, step)
            s = size[min(n - 1, int(y)), min(n - 1, int(x))]
            if s <= 0.04:
                continue
            rad = step * (0.16 + 0.42 * s) * r.uniform(0.7, 1.25)
            x0, x1, y0, y1 = int(max(0, x - rad - 2)), int(min(n, x + rad + 3)), int(max(0, y - rad - 2)), int(min(n, y + rad + 3))
            yy, xx = np.mgrid[y0:y1, x0:x1]
            d = np.hypot(xx - x, yy - y)
            out[y0:y1, x0:x1] = np.maximum(out[y0:y1, x0:x1], np.clip(rad - d + 0.5, 0, 1))
    return out


def ink(seed, n=512, ss=2):
    N = n * ss
    yy, xx = np.mgrid[0:N, 0:N] / N * 2 - 1
    r = np.random.default_rng(seed)
    disc = smooth(1 - np.hypot(xx, yy) - 0.16 * (fbm(N, 4, seed + 3) - 0.5), 0.0, 0.45)
    # crooked thin crests, broken up, with ragged patches hanging on them
    base = warp(fbm(N, 3, seed + 9, 3, 0.5), seed + 30, 0.18, 5)
    fine = fbm(N, 22, seed + 21, 5, 0.65)
    part = warp(fbm(N, 5, seed + 22, 5, 0.6), seed + 33, 0.08, 8)
    level = np.median(base[disc > 0.5])
    crest = np.exp(-(np.abs(base - level) / 0.03) ** 1.2) * smooth(part, 0.2, 0.62)
    side = smooth(base - level, -0.02, 0.02)  # the dots are strewn to this side of a crest
    field = disc * np.maximum(crest * (0.25 + 0.95 * part), side * np.exp(-np.abs(base - level) / 0.09) * smooth(part, 0.55, 0.95)) * (0.62 + 0.62 * fine)
    strew = disc * (0.25 + 0.75 * side) * np.exp(-np.abs(base - level) / 0.13) * (0.25 + 1.0 * fbm(N, 8, seed + 23, 4, 0.6))
    sheet = np.zeros((n * 2, n * 2, 4), np.uint8)
    for stage in range(4):
        t = (0.40, 0.47, 0.56, 0.68)[stage]
        solid = smooth(field, t, t + 0.035)
        loose = smooth(field, t - 0.2, t)
        scatter = smooth(strew, 0.20 + 0.035 * stage, 0.85)
        speck = np.maximum.reduce([dots(N, 8, loose * 0.8, seed * 10 + stage), dots(N, 11, scatter * 0.85, seed * 10 + 4), dots(N, 20, scatter * 0.75, seed * 10 + 5)])
        black = np.maximum(solid, speck)
        body = gaussian_filter(solid, 4 * ss)
        lit = smooth(body - np.roll(body, (5 * ss, 2 * ss), (0, 1)), 0.015, 0.2)  # it burns along the top and left
        edge = np.clip(gaussian_filter(solid, 2.0 * ss) * 2.2 - solid * 1.5, 0, 1)
        mist = np.clip(gaussian_filter(black, 11 * ss) * 1.5 + gaussian_filter(black, 26 * ss) * 1.3, 0, 1) * (0.3 + 0.8 * part)
        rgb, a = np.zeros((N, N, 3)), np.zeros((N, N))
        rgb, a = over(rgb, a, AMBER, np.clip(mist * 0.45, 0, 1))
        rgb, a = over(rgb, a, GOLD, np.clip(gaussian_filter(solid, 6 * ss) * 1.4, 0, 1) * (0.25 + 0.7 * fine))
        rgb, a = over(rgb, a, HOT, np.clip(edge * (0.3 + 1.3 * lit), 0, 1))
        rgb, a = over(rgb, a, INK, black * 0.96)
        fleck = dots(N, 9, smooth(fbm(N, 16, seed + 77), 0.66, 0.95) * smooth(field, t - 0.12, t + 0.05), seed * 10 + 8) * 0.85
        rgb, a = over(rgb, a, np.where((fbm(N, 9, seed + 78) > 0.45)[..., None], GOLD, EMBER), fleck)
        m = lambda q: q.reshape(n, ss, n, ss, -1).mean((1, 3))
        A = m(a)[..., 0]
        sheet[(stage // 2) * n:(stage // 2 + 1) * n, (stage % 2) * n:(stage % 2 + 1) * n] = np.clip(np.dstack([m(rgb) / np.maximum(A, 1e-4)[..., None], A * 255]), 0, 255)
    return sheet


def fog(n=512):
    sheet = np.zeros((n * 2, n * 2, 4), np.uint8)
    yy, xx = np.mgrid[0:n, 0:n] / n * 2 - 1
    for k in range(4):
        a = warp(fbm(n, 3, 100 + k, 5, 0.55), 110 + k * 3, 0.22)
        b = warp(fbm(n, 5, 130 + k, 4, 0.5), 140 + k * 3, 0.3)
        mask = smooth(1 - np.hypot(xx * 1.05, yy * 0.98) - 0.28 * (b - 0.5), 0.02, 0.62)
        alpha = mask * (0.25 + 0.95 * smooth(a, 0.22, 0.85))
        grey = 0.42 + 0.58 * smooth(a * 0.6 + b * 0.5, 0.25, 0.95)
        img = np.dstack([grey * 255] * 3 + [np.clip(alpha, 0, 1) * 255])
        sheet[(k // 2) * n:(k // 2 + 1) * n, (k % 2) * n:(k % 2 + 1) * n] = img
    return sheet


def wisp(h=1024, w=256):
    sheet = np.zeros((h, w * 4, 4), np.uint8)
    for k in range(4):
        r = np.random.default_rng(300 + k)
        yy, xx = np.mgrid[0:h, 0:w].astype(float)
        y, total = yy / h, np.zeros((h, w))
        for s in range(3):
            ph, ph2 = r.uniform(0, 6.28), r.uniform(0, 6.28)
            f1, f2 = r.uniform(1.1, 1.9), r.uniform(2.6, 4.2)
            c = w * (0.5 + 0.2 * np.sin(y * 6.28 * f1 / 2 + ph) * (0.35 + 0.65 * (1 - y)) + 0.07 * np.sin(y * 6.28 * f2 / 2 + ph2))
            d = (xx - c) * (1 if s % 2 else -1)
            thin, wide = w * r.uniform(0.008, 0.014), w * r.uniform(0.10, 0.2)
            line = np.where(d < 0, np.exp(-(d / thin) ** 2), 0.55 * np.exp(-np.abs(d) / thin / 2) + 0.45 * np.exp(-d / wide) ** 1.4)
            on = smooth(np.sin(y * 3.14159 * r.uniform(1.0, 1.6) + r.uniform(0, 1.2)), 0.05, 0.9)
            total = total + line * on * (1.0, 0.65, 0.5)[s]
        ends = smooth(y, 0.0, 0.3) * smooth(1 - y, 0.0, 0.2) * smooth(1 - np.abs(xx / w * 2 - 1), 0.0, 0.25)
        a = np.clip(gaussian_filter(total, 1.1) * ends, 0, 1)
        sheet[:, k * w:(k + 1) * w] = np.dstack([np.full((h, w, 3), 255.0), a * 255])
    return sheet


def veil(n=1024):
    yy, xx = np.mgrid[0:n, 0:n] / n * 2 - 1
    streak = gaussian_filter(fbm(n, 14, 400, 4, 0.55, aspect=9), (9, 2))
    cloud = gaussian_filter(warp(fbm(n, 4, 410, 5, 0.55), 411, 0.25), 5)
    mid = np.exp(-((xx / 0.62) ** 2 + ((yy - 0.1) / 0.95) ** 2) ** 1.1)
    dark, smoke, warm = np.array((13, 9, 14.0)), np.array((66, 55, 58.0)), np.array((96, 50, 18.0))
    rgb = dark + (smoke - dark) * np.clip(0.62 * streak * (0.4 + 0.8 * cloud), 0, 1)[..., None] * (0.35 + 0.65 * smooth(np.abs(xx), 0.2, 0.8))[..., None]
    rgb = rgb + (warm - dark) * (mid * (0.06 + 0.7 * cloud ** 1.8))[..., None]
    rgb += (np.random.default_rng(1).random((n, n, 1)) - 0.5) * 3  # no bands in the dark
    return np.dstack([np.clip(rgb, 0, 255), np.full((n, n), 255.0)]).astype(np.uint8)


def glow(n=256):
    yy, xx = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1
    d = (np.abs(xx) ** 2.7 + np.abs(yy) ** 2.7) ** (1 / 2.7)  # (a limb's box with its corners rounded off)
    t = np.clip((1 - d) / 0.5, 0, 1)
    return np.dstack([np.full((n, n, 3), 255.0), 255 * t ** 2.2]).astype(np.uint8)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    made = {"fog": fog(), "wisp": wisp(), "veil": veil(), "glow": glow()}
    for k in range(4):
        made[f"ink{k}"] = ink(11 + k)
    for name, a in made.items():
        Image.fromarray(a, "RGBA").save(os.path.join(OUT, name + ".png"))
        print(name, a.shape)
