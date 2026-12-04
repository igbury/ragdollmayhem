"""Reads CMU motion capture (mocap.cs.cmu.edu, .asf skeleton + .amc motion) into joint positions.

Needs numpy. `load(dir, "14_01")` -> Clip: fps, P[name] = (frames, 3) end point of each bone in metres
(Y up), R[name] = (frames, 3, 3) world rotation of each bone, "root" among them. The data may be used
in the game but not passed on, so the files stay out of git (assets/signature/mocap).
"""
import os
import re
from types import SimpleNamespace

import numpy as np

UNIT = 0.0254 / 0.45  # the skeleton's length unit in metres


def _axis(a, i):
    c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
    m = np.zeros(np.shape(a) + (3, 3))
    j, k = (i + 1) % 3, (i + 2) % 3
    m[..., i, i] = 1
    m[..., j, j], m[..., j, k], m[..., k, j], m[..., k, k] = c, -s, s, c
    return m


def euler(x, y, z):
    return _axis(z, 2) @ _axis(y, 1) @ _axis(x, 0)


def skeleton(path):
    t = open(path).read().replace("\r", "")
    bones = {}
    for b in re.findall(r"begin\n(.*?)\n\s*end", t.split(":bonedata")[1].split(":hierarchy")[0], re.S):
        f = {l.split()[0]: l.split()[1:] for l in b.split("\n") if l.split()}
        bones[f["name"][0]] = SimpleNamespace(
            dir=np.array(f["direction"], float), length=float(f["length"][0]) * UNIT,
            axis=euler(*map(float, f["axis"][:3])), dof=f.get("dof", []))
    order = []
    for l in t.split(":hierarchy")[1].split("\n"):
        w = l.split()
        if len(w) > 1:
            order += [(c, w[0]) for c in w[1:]]
    return bones, order


def load(folder, name, fps=120):
    bones, order = skeleton(os.path.join(folder, name.split("_")[0] + ".asf"))
    data = {}
    for l in open(os.path.join(folder, name + ".amc")):
        w = l.split()
        if len(w) > 1 and not w[0].startswith(("#", ":")):
            data.setdefault(w[0], []).append([float(x) for x in w[1:]])
    data = {k: np.array(v) for k, v in data.items()}
    root = data["root"]
    P, R = {"root": root[:, :3] * UNIT}, {"root": euler(root[:, 3], root[:, 4], root[:, 5])}
    for child, parent in order:
        b, v = bones[child], data.get(child)
        a = {d: v[:, i] for i, d in enumerate(b.dof)} if v is not None else {}
        zero = np.zeros(len(root))
        m = euler(a.get("rx", zero), a.get("ry", zero), a.get("rz", zero))
        R[child] = R[parent] @ (b.axis @ m @ b.axis.T)
        P[child] = P[parent] + R[child] @ (b.dir * b.length)
    return SimpleNamespace(fps=fps, n=len(root), P=P, R=R, bones=bones)
