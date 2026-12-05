# Exports the Christmas props (build.py, run first in the same Blender through the MCP) the arena2 way:
# XmasKit.glb + manifest.json (one mesh per colour, "<Piece>__<HEX>"), install.luau (files them in ReplicatedStorage.XmasKit), xmas.blend.
# All pieces are scenery (no collision boxes, no voxels). Reuses assets/arena2/export.py.
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
_s = open(os.path.join(REPO, "assets", "arena2", "export.py"), encoding="utf-8").read()
_head = _s.split("# ---------------------------------------------------------------- what they collide as")[0]
_inst = _s[_s.index("# ---------------------------------------------------------------- the installer"):]
_src = (_head + _inst).replace('KIT = "Arena2Kit"', 'KIT = "XmasKit"').replace('bpy.data.scenes["Arena2"]', 'bpy.data.scenes["Xmas"]')
_src = _src.replace('"assets/arena2/export.py"', '"assets/xmas/export.py"').replace('"assets/arena2/"', '"assets/xmas/"')
_src = _src.replace('workspace:FindFirstChild("Arena2") or', 'workspace:FindFirstChild("Xmas") or').replace("named Arena2Kit, Arena2 or Scene", "named XmasKit, Xmas or Scene")
_src = _src.replace('"arena2.blend"', '"xmas.blend"')
_src = _src.replace('NEON = {"FFE29A", "FF3B00", "FF9A1E"}', 'NEON = {"FFE29A", "FF3B00", "FF9A1E", "FF2A3A", "2AFF6A", "3AA0FF", "FFD23A"}')  # build.py's BULBS
exec(compile(_src, "arena2/export.py", "exec"), {"__file__": __file__, "__name__": "__main__", "MESH_JSON": None})
