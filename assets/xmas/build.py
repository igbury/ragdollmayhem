# Christmas props for the Arena: run in Agor's Blender through the MCP (never headless), then export.py.
# Reuses the arena2 kit's toolkit (Piece, fir, extrude, ink shells), so the props look like the rest of the map.
# Pieces: X_Tree (the big decorated fir for the plaza), X_Gifts (three boxes), X_Snowman, X_CandyCane.
import math
import os
import random

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
_src = open(os.path.join(REPO, "assets", "arena2", "build.py"), encoding="utf-8").read().split("\nPIECES = [")[0]
exec(compile(_src.replace('KIT = "Arena2Kit"', 'KIT = "XmasKit"'), "arena2/build.py", "exec"))

RED, GOLD, BLUE, SNOW, GREEN, STAR = "D8402F", "F7C52E", "3A7AD8", "EEF2F7", "3E9A3A", "FFE29A"
COAL, CARROT, WHITE = "121214", "F08A24", "F6F0E2"


def star(p, y, size, depth):
    pts = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        r = size if i % 2 == 0 else size * 0.45
        pts.append((r * math.cos(a), r * math.sin(a)))
    extrude(p, pts, -depth / 2, depth / 2, STAR, place(0, y, 0))


def tree():
    rng = random.Random(12)
    p = Piece("X_Tree", exact=True, outline=0.24)
    h, r = 46, 13
    fir(p, rng, (0, 0), h, r, 6)
    colours = (RED, GOLD, BLUE, WHITE)
    for i in range(30):  # baubles on the cone's skin, low to high
        t = 0.2 + 0.68 * (i / 30)
        y = h * t
        rad = r * (1 - (t - 0.14) / 0.86 * 0.84) * 0.98
        a = i * 2.39996
        p.ball((1.6, 1.6, 1.6), (rad * math.cos(a), y, rad * math.sin(a)), colours[i % 4], segs=7, rings=5)
    star(p, h + 2.4, 3.6, 1.0)
    finish(p, True)


def gifts():
    p = Piece("X_Gifts", exact=True, outline=0.14)
    for (x, z), size, box, rib in (((0, 0), (4, 4, 4), RED, GOLD), ((5.2, 1), (3, 2.6, 5), BLUE, WHITE), ((-4, 2.5), (2.6, 3.4, 2.6), GREEN, RED)):
        sx, sy, sz = size
        p.box(size, (x, sy / 2, z), box)
        p.box((sx + 0.12, sy + 0.12, 0.5), (x, sy / 2, z), rib)
        p.box((0.5, sy + 0.12, sz + 0.12), (x, sy / 2, z), rib)
        p.ball((1.1, 0.8, 0.8), (x - 0.5, sy + 0.35, z), rib, segs=6, rings=4)
        p.ball((1.1, 0.8, 0.8), (x + 0.5, sy + 0.35, z), rib, segs=6, rings=4)
    finish(p, True)


def snowman():
    p = Piece("X_Snowman", exact=True, outline=0.14)
    for d, y in ((6, 3), (4.4, 7.4), (3.2, 10.6)):
        p.ball((d, d, d), (0, y, 0), SNOW, segs=9, rings=6)
    for x in (-0.6, 0.6):
        p.ball((0.45, 0.45, 0.45), (x, 11.0, -1.45), COAL, segs=5, rings=3)
    for y in (6.6, 7.6, 8.4):
        p.ball((0.45, 0.45, 0.45), (0, y, -2.15), COAL, segs=5, rings=3)
    p.cyl(0.55, 1.8, (0, 10.6, -2.3), CARROT, segs=6, d2=0.02, rot=(90, 0, 0))
    p.cyl(3.6, 0.4, (0, 9.2, 0), RED, segs=10)
    p.box((0.9, 2.4, 0.3), (1.0, 8.1, -1.6), RED)
    p.cyl(2.6, 0.3, (0, 12.1, 0), COAL, segs=10)
    p.cyl(1.8, 1.8, (0, 13.1, 0), COAL, segs=10)
    finish(p, True)


def candy_cane():
    p = Piece("X_CandyCane", exact=True, outline=0.12)
    n, seg = 9, 1.1
    for i in range(n):  # the straight pole, red and white bands
        p.cyl(1.2, seg, (0, seg / 2 + i * seg, 0), RED if i % 2 == 0 else WHITE, segs=8)
    top, R = n * seg, 1.6
    for i in range(6):  # the hook: an arc over to one side
        a0 = math.pi * i / 6
        a = a0 + math.pi / 12
        x, y = R - R * math.cos(a), top + R * math.sin(a)
        p.cyl(1.2, R * math.pi / 6 + 0.1, (x, y, 0), WHITE if i % 2 == 0 else RED, segs=8, rot=(0, 0, -math.degrees(a)))
    finish(p, True)


PIECES = [tree, gifts, snowman, candy_cane]


def main():
    sc = bpy.data.scenes.get("Xmas") or bpy.data.scenes.new("Xmas")
    bpy.context.window.scene = sc
    sc.view_settings.view_transform = "Standard"
    col = bpy.data.collections.get(KIT)
    if col:
        for ob in list(col.objects):
            bpy.data.objects.remove(ob)
    for f in PIECES:
        f()
    sc["solids"] = "{}"
    sc["look_only"] = repr(sorted(o.name for o in bpy.data.collections[KIT].objects))
    x = 0
    for ob in sorted(bpy.data.collections[KIT].objects, key=lambda o: o.name):
        tris = sum(len(q.vertices) - 2 for q in ob.data.polygons)
        ob.location = (x + ob.dimensions.x / 2, 0, 0)
        x += ob.dimensions.x + 8
        print(f"{ob.name}: {tris} tris, {len(ob.data.materials)} colours, " + " x ".join(f"{d:.1f}" for d in (ob.dimensions.x, ob.dimensions.z, ob.dimensions.y)))


main()
