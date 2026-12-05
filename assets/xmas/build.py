# Christmas props for the Arena: run in Agor's Blender through the MCP (never headless), then export.py.
# Reuses the arena2 kit's toolkit (Piece, fir, extrude, ink shells), so the props look like the rest of the map.
# Pieces: X_Tree (the big decorated fir for the plaza), X_Gifts, X_Snowman, X_CandyCane, X_Sleigh, X_Reindeer,
# X_Arch (a candy arch over the road, MERRY XMAS, bulbs), X_Baubles (giant ornaments), X_SnowPile.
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


BROWN, BROWN_D, BELLY, ANTLER, GOLD_D = "8A5A36", "6E4A2E", "B98250", "D0A068", "C8962A"
BULBS = ("FF2A3A", "2AFF6A", "3AA0FF", "FFD23A")  # neon (export.py's NEON)


def runner(p, z):
    p.cyl(0.5, 14, (0, 0.4, z), GOLD, axis="x", segs=6)
    for i in range(4):  # the curl at the front
        a = math.radians(20 + i * 40)
        p.cyl(0.5, 1.4, (7 + 1.1 * math.sin(a), 0.4 + 1.1 - 1.1 * math.cos(a) + 0.6 * i / 3, z), GOLD, segs=6, rot=(0, 0, -math.degrees(a) + 90))
    for x in (-4, 3):
        p.cyl(0.4, 1.6, (x, 1.2, z), GOLD_D, segs=6)


def sleigh():
    p = Piece("X_Sleigh", exact=True, outline=0.16)
    side = [(-6, 2), (5, 2), (6.6, 3.2), (7.4, 5.6), (6.4, 6.3), (5.4, 4.6), (-2.6, 4.6), (-4.6, 7.8), (-6.6, 7.8), (-7, 4.6)]
    extrude(p, side, -2.8, 2.8, RED)
    extrude(p, [(-6.2, 4.4), (5.2, 4.4), (5.2, 4.9), (-6.2, 4.9)], -2.95, 2.95, GOLD)  # trim
    p.box((3.4, 0.6, 5.0), (-4.2, 5.0, 0), "5E3C24")  # seat
    runner(p, -2.2)
    runner(p, 2.2)
    p.ball((4, 3.6, 3.4), (-0.6, 6.0, 0), BROWN, segs=8, rings=5)  # the sack
    p.box((1.8, 1.8, 1.8), (0.9, 7.4, -0.6), GREEN, rot=(0, 25, 0))
    p.box((1.5, 1.5, 1.5), (-0.4, 8.0, 0.8), BLUE, rot=(0, -15, 10))
    p.box((1.3, 1.3, 1.3), (1.6, 6.6, 1.3), GOLD, rot=(0, 40, 0))
    finish(p, True)


def reindeer():
    p = Piece("X_Reindeer", exact=True, outline=0.12)
    p.ball((5.6, 3.0, 2.6), (0, 5.2, 0), BROWN, segs=9, rings=6)
    p.ball((3.6, 1.6, 2.2), (0.2, 4.4, 0), BELLY, segs=8, rings=5)
    for x in (-1.9, 1.9):
        for z in (-0.75, 0.75):
            p.cyl(0.7, 4.0, (x, 2.2, z), BROWN_D, segs=6)
            p.cyl(0.8, 0.5, (x, 0.25, z), COAL, segs=6)
    p.cyl(1.3, 3.2, (3.1, 7.0, 0), BROWN, segs=7, rot=(0, 0, -40))
    p.ball((2.6, 1.6, 1.6), (4.6, 8.6, 0), BROWN, segs=8, rings=5)
    p.ball((0.8, 0.8, 0.8), (5.95, 8.5, 0), RED, segs=7, rings=4)
    for z in (-0.55, 0.55):
        p.ball((0.35, 0.35, 0.35), (5.0, 9.1, z), COAL, segs=5, rings=3)
        p.ball((0.9, 0.4, 0.5), (3.8, 9.3, z * 2), BROWN_D, segs=5, rings=3)
        p.cyl(0.32, 2.6, (4.0, 10.4, z * 1.6), ANTLER, segs=5, rot=(z * 30, 0, 10))
        p.cyl(0.26, 1.4, (3.5, 11.3, z * 2.4), ANTLER, segs=5, rot=(z * 40, 0, 50))
        p.cyl(0.26, 1.2, (4.5, 11.4, z * 2.1), ANTLER, segs=5, rot=(z * 30, 0, -30))
    p.ball((0.9, 0.9, 0.9), (-2.9, 6.0, 0), WHITE, segs=6, rings=4)
    p.cyl(3.0, 0.5, (1.4, 5.2, 0), RED, segs=10, rot=(0, 0, 90))  # harness band with a bell
    p.ball((0.7, 0.7, 0.7), (1.4, 3.6, 0), GOLD, segs=6, rings=4)
    finish(p, True)


def arch():
    p = Piece("X_Arch", exact=True, outline=0.16)
    span, h = 8, 15  # the loop road is about 12 wide: posts at its edges
    for x in (-span, span):
        for i in range(10):
            p.cyl(1.6, h / 10, (x, h / 20 + i * h / 10, 0), RED if i % 2 == 0 else WHITE, segs=8)
        p.cyl(2.6, 0.8, (x, 0.4, 0), "3A3E45", segs=8)
    n = 14
    for i in range(n):  # the half circle over the road, candy bands
        a = math.pi * (i + 0.5) / n
        x, y = -span * math.cos(a), h + span * math.sin(a) * 0.55
        p.cyl(1.6, span * math.pi / n * 0.95 + 0.2, (x, y, 0), RED if i % 2 == 0 else WHITE, segs=8,
              rot=(0, 0, math.degrees(math.atan2(span * 0.55 * math.cos(a), span * math.sin(a))) + 90))
        p.ball((0.8, 0.8, 0.8), (x, y - 1.2, 0), BULBS[i % 4], segs=6, rings=4)
    p.box((13, 3.2, 0.6), (0, h + 6.2, 0), GREEN)
    p.box((13.6, 0.5, 0.8), (0, h + 4.5, 0), GOLD)
    p.box((13.6, 0.5, 0.8), (0, h + 7.9, 0), GOLD)
    lettering(p, "MERRY XMAS", 11.8, 2.3, 0.5, place(0, h + 6.2, -0.4), WHITE)
    lettering(p, "MERRY XMAS", 11.8, 2.3, 0.5, place(0, h + 6.2, 0.4), WHITE, back=True)
    star(p, h + 10.6, 1.8, 0.6)
    finish(p, True)


def baubles():
    p = Piece("X_Baubles", exact=True, outline=0.14)
    for (x, z), d, c in (((0, 0), 6, RED), ((5.2, 1.6), 4.6, BLUE), ((-4.4, 2.2), 3.8, GOLD)):
        p.ball((d, d, d), (x, d / 2, z), c, segs=12, rings=8)
        p.cyl(d * 1.01, d * 0.12, (x, d / 2, z), GOLD if c != GOLD else RED, segs=12)
        p.cyl(d * 0.3, d * 0.16, (x, d + 0.05, z), GOLD_D, segs=8)
        p.cyl(d * 0.16, d * 0.08, (x, d + 0.3, z), GOLD_D, axis="x", segs=8)
    finish(p, True)


def snow_pile():
    p = Piece("X_SnowPile", exact=True, outline=0.1)
    for (x, z), (w, hh, d), c in (((0, 0), (8, 2.2, 6), SNOW), ((3.6, 1.4), (5, 1.6, 4), "E2EAF2"), ((-3.4, -0.8), (4.4, 1.4, 3.6), "E2EAF2")):
        p.ball((w, hh * 2, d), (x, 0, z), c, segs=9, rings=6)
    finish(p, True)


PIECES = [tree, gifts, snowman, candy_cane, sleigh, reindeer, arch, baubles, snow_pile]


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
