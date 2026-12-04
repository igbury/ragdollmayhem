"""SIGNATURE move of the boxing gloves in the game, its effects, step 2 of 3: the pictures of bake_fx.py into flat shapes.

  python trace_fx.py PICTURES OUT.npz          (numpy, opencv-python, mapbox_earcut, OpenEXR)

Solid drawings are cut into the palette's colours, from the outermost (ink) to the innermost (white): a colour's shape also lies under the
ones drawn over it, so there are no seams. The see-through air becomes up to three shapes over one another, each as see-through as the next.
A picture is cut by distance at the figures' gloves, chests and heads, and each piece stands flat before the lens at its near end: bodies
hide the effects as they did, the ground never does. Every corner has its place on the lens (x to the right, y up, in half heights of the
film's own frame) and how far it is. Then mesh_fx.py.
"""
import glob
import json
import os
import sys
from multiprocessing import Pool

import cv2
import mapbox_earcut as earcut
import numpy as np
import OpenEXR

TALL, WIDE, FAR = 1.16, 2.34, 100.0  # bake_fx.py's
PALETTE = np.array([(10, 6, 8), (64, 62, 60), (108, 2, 18), (162, 10, 28), (240, 28, 42), (255, 160, 36), (134, 131, 122), (176, 173, 162),
                    (252, 206, 196), (236, 232, 216), (253, 252, 247)], np.float32)
SMOKE = (6, 7)
AIR = (0.10, 0.36, 0.53)  # how much light the air adds (alpha times its tone) at which the next of its shapes begins
EPS, SMALL = 1.3, 18  # pixels: how far the outline may be off, what is too small to be drawn
BUSY, BUSY_EPS, BUSY_SMALL = 195, 1.8, 60  # from this frame (the launch, a hundred things at once) coarser, and a drawing every second frame
CUT, CUT_COLOURS = ("0126", "0127"), (0, 2, 3, 4, 8, 9)  # the smeared leather over the whole picture
CALM_COLOURS = (0, 1, 2, 3, 4, 5, 6, 7, 9, 10)  # before the launch nothing is peach: pale lines only come near it
NEAREST = 0.5  # studs from the lens
APART = 0.4  # studs: two bodies nearer than that to one another are one cut
BEFORE = 0.8  # studs: so far before the nearest body stands what is before them all
K2 = np.ones((2, 2), np.uint8)


def shapes(mask, small, eps=EPS):
    """Outlines of a mask, with their holes: [(points, ring ends)], in its pixels."""
    big = cv2.dilate(cv2.resize(mask, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), K2)
    cs, hier = cv2.findContours(big, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    out = []
    if hier is None:
        return out
    hier = hier[0]
    for i, c in enumerate(cs):
        if hier[i][3] >= 0 or cv2.contourArea(c) < small * 4:
            continue
        rings = [c]
        k = hier[i][2]
        while k >= 0:
            if cv2.contourArea(cs[k]) >= small * 4:
                rings.append(cs[k])
            k = hier[k][0]
        pts, ends = [], []
        for r in rings:
            a = cv2.approxPolyDP(r, eps * 2, True)[:, 0, :].astype(np.float64) / 2
            if len(a) < 3:
                if not ends:
                    break
                continue
            pts.append(a)
            ends.append(sum(len(p) for p in pts))
        if pts:
            out.append((np.concatenate(pts), np.array(ends, np.uint32)))
    return out


def far(path):
    with OpenEXR.File(path.replace(".png", "z.exr")) as f:
        z = f.channels()["RGBA"].pixels
    return z[:, :, 0] / np.maximum(z[:, :, 3], 1e-3) * FAR


def pieces(path, depth, on):
    """The picture by distance: [(mask, how far it stands)]."""
    with open(os.path.join(os.path.dirname(path), "bodies.json")) as fh:
        far_ = sorted(json.load(fh)[str(int(os.path.basename(path)[:4]))])
    cuts = []
    for d in far_:
        if not cuts or d - cuts[-1] > APART:
            cuts.append(d)
    round_it = cv2.erode(np.where(on, depth, 1e6).astype(np.float32), np.ones((7, 7), np.uint8))  # (so that a hair of it keeps its own)
    where = np.searchsorted(cuts, np.where(on, depth, round_it).ravel()).reshape(depth.shape).astype(np.uint8)
    where = np.where(on, cv2.medianBlur(where, 5), 255)
    return [(where == i, max(cuts[0] - BEFORE, NEAREST) if i == 0 else cuts[i - 1] + 0.05) for i in range(len(cuts) + 1) if (where == i).sum() >= SMALL]


def lay(layers, w, h):
    """[(a mask's shapes, colour, how far, how many shapes it lies over)] into corners (x, y, distance), triangles and their colours."""
    V, T, C, n = [], [], [], 0
    for polys, colour, far_, over in layers:
        for pts, ends in polys:
            tri = earcut.triangulate_float64(pts, ends)
            if len(tri) == 0:
                continue
            x = (pts[:, 0] + 0.25 - w / 2) / (h / 2) * TALL  # half heights of the film's own frame
            y = (h / 2 - pts[:, 1] - 0.25) / (h / 2) * TALL
            V.append(np.stack([x, y, np.full(len(pts), far_ * (1 - 0.002 * over))], 1))
            T.append(tri.reshape(-1, 3).astype(np.int32) + n)
            C.append(np.full(len(tri) // 3, colour, np.int8))
            n += len(pts)
    if not V:
        return None
    return np.concatenate(V).astype(np.float32), np.concatenate(T), np.concatenate(C)


def solid(path):
    frame = os.path.basename(path)[:4]
    eps, small = (BUSY_EPS, BUSY_SMALL) if int(frame) >= BUSY else (EPS, SMALL)
    im = cv2.cvtColor(cv2.imread(path, cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA)
    on = im[:, :, 3] > 110
    if on.sum() < small:
        return None
    h, w = on.shape
    cls = np.full((h, w), 255, np.uint8)
    use = np.array(CUT_COLOURS if frame in CUT else CALM_COLOURS if int(frame) < BUSY else range(len(PALETTE)), np.uint8)
    cls[on] = use[((im[on][:, None, :3].astype(np.float32) - PALETTE[use][None]) ** 2).sum(2).argmin(1)]
    smoke = np.isin(cls, SMOKE)
    if smoke.any() and frame not in CUT:  # its blotches: only the larger ones
        tone = cv2.medianBlur(np.where(cls == SMOKE[1], 255, np.where(smoke, 0, 128)).astype(np.uint8), 25)
        cls[smoke] = np.where(tone[smoke] > 127, SMOKE[1], SMOKE[0])
    if frame in CUT:
        cls = cv2.medianBlur(cls, 13)
    elif int(frame) >= BUSY:  # (hairs between two colours)
        inside = cv2.erode(on.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        cls = np.where(inside, cv2.medianBlur(cls, 5), cls)
    layers = []
    for mask, stands in pieces(path, far(path), on):
        here, over = np.where(mask, cls, 255), 0
        for k in range(len(PALETTE)):
            own = (here == k).astype(np.uint8)
            if own.sum() < small:
                continue
            m = ((here >= k) & (here < 255)).astype(np.uint8)
            n, lab = cv2.connectedComponents(m, connectivity=4)
            has = np.bincount(lab[own > 0], minlength=n) >= small  # only where this colour shows
            has[0] = False
            layers.append((shapes(has[lab].astype(np.uint8), small * (8 if k in SMOKE else 1), eps), k, stands, over))
            over += 1
    return lay(layers, w, h)


def air(path):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
    a = im[:, :, 3]
    if (a > 0.05).sum() < SMALL:
        return None
    v = a * im[:, :, :3].mean(2)
    h, w = a.shape
    round_ = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    layers = []
    for mask, stands in pieces(path, far(path), a > 0.05):
        for i, t in enumerate(AIR):
            m = cv2.morphologyEx((mask & (v > t)).astype(np.uint8), cv2.MORPH_CLOSE, round_)  # (the gaps between its hairs)
            layers.append((shapes(cv2.morphologyEx(m, cv2.MORPH_OPEN, K2), SMALL * 5, 1.7), i, stands, i))
    return lay(layers, w, h)


def one(path):
    name = os.path.basename(path)[:-4]
    return name, (air if name.endswith("a") else solid)(path)


if __name__ == "__main__":
    src, out = sys.argv[1:3]
    paths = sorted(p for p in glob.glob(os.path.join(src, "*.png")) if int(os.path.basename(p)[:4]) < BUSY or int(os.path.basename(p)[:4]) % 2 == BUSY % 2)
    data, total, frames = {}, 0, {}
    with Pool(8) as pool:
        for name, r in pool.imap_unordered(one, paths):
            if r is None:
                continue
            for k, v in zip("vtc", r):
                data[name + "_" + k] = v
            frames[name] = len(r[1])
            total += len(r[1])
    np.savez_compressed(out, **data)
    print(len(frames), "drawings,", total, "triangles; most:", sorted(frames.items(), key=lambda x: -x[1])[:12])
