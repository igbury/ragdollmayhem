-- Run once in Studio, in EDIT mode, then save the place: takes the uploaded press (press.py -> HydraulicPress.fbx),
-- sets its collision and looks, and leaves it in ServerStorage.HydraulicPress, where server/HydraulicPress clones it from.
-- Model space at scale 1 (1 stud = 0.28 m): pivot on the ground under the middle, front toward -Z, the hose on -X.
--   Look   the frame's mesh and outline: they only show
--   Solid  invisible boxes: base, table with its bowl, columns, low rods, top beams, deck, cylinder (the mesh is
--          hollow to physics)
--   Ram    the moving head and its outline, pivot on the press plate's underside (y RAM): no collision at all,
--          or it would shove the bodies off the table instead of pressing them
-- All of it lies a folder deep, so Map's blasts leave it whole.
local MODEL_ID = 137358288188443
local M = 1 / 0.28 -- studs per metre (press.py builds in metres)
local RAM = 1.30 * M
local INK = Color3.fromRGB(17, 19, 24)

local kit = game:GetService("InsertService"):LoadAsset(MODEL_ID)
local source = kit:FindFirstChild("Press_Static_Frame", true).Parent

local press = Instance.new("Model")
press.Name = "HydraulicPress"
press.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
local look, solid, ram = Instance.new("Folder"), Instance.new("Folder"), Instance.new("Model")
look.Name, solid.Name, ram.Name = "Look", "Solid", "Ram"
look.Parent, solid.Parent, ram.Parent = press, press, press

local found = 0
for _, p in source:GetChildren() do
	local name = p.Name:gsub("%.%d+$", "")
	assert(name == "Press_Static_Frame" or name == "Press_Ram_Movable" or name == "Press_Outline_Static" or name == "Press_Outline_Ram",
		`unknown part {p.Name}`)
	found += 1
	p.Name = name
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch = true, false, false, false
	p.Material = Enum.Material.SmoothPlastic
	p.RenderFidelity = Enum.RenderFidelity.Precise
	p.DoubleSided = false
	if name:find("Outline") then
		p.Color, p.CastShadow = INK, false
	end
	p.Parent = if name:find("Ram") then ram else look
end
assert(found == 4, `{found} parts instead of 4`)
kit:Destroy()

-- (centre in metres: x, y, z as Roblox has them; size in metres)
local function box(name: string, centre: Vector3, size: Vector3)
	local p = Instance.new("Part")
	p.Name, p.Anchored, p.CanTouch, p.Transparency = name, true, false, 1
	p.Size, p.CFrame = size * M, CFrame.new(centre * M)
	p.Parent = solid
end
box("Base", Vector3.new(0, 0.17, 0), Vector3.new(2.2, 0.34, 1.8))
box("Flange", Vector3.new(0, 0.38, 0), Vector3.new(1.10, 0.08, 1.10))
-- the table's bowl (press.py's BOWL, rim at 0.58 m): a floor at its bottom, its wall in tilted slabs, the flat rim
-- between it and the table's square edge in boxes that leave no hole (checked by sampling: none past the bowl's
-- edge, at most 5 mm over it, none past the table)
box("Table", Vector3.new(0, 0.464, 0), Vector3.new(0.95, 0.088, 0.95)) -- top 0.508, the bowl's bottom
local BOWL = { { 0.43, 0.58 }, { 0.35, 0.546 }, { 0.27, 0.524 }, { 0.19, 0.512 }, { 0.11, 0.508 } }
local SIDES, EDGE = 16, 0.475
local half = math.pi / SIDES
local function obox(name: string, at: Vector3, right: Vector3, up: Vector3, size: Vector3)
	local p = Instance.new("Part")
	p.Name, p.Anchored, p.CanTouch, p.Transparency = name, true, false, 1
	p.Size, p.CFrame = size * M, CFrame.fromMatrix(at * M, right, up)
	p.Parent = solid
end
for k = 0, SIDES - 1 do
	local phi = (k + 0.5) * 2 * half
	local u, t = Vector3.new(math.cos(phi), 0, math.sin(phi)), Vector3.new(-math.sin(phi), 0, math.cos(phi))
	-- the wall: two bands (rim to middle, middle to bottom), each slab's top on the chord plane of its facet and as wide
	-- as its outer chord (the bowl is convex: a slab's overhang stays under its neighbours)
	for _, band in { { BOWL[1], BOWL[3] }, { BOWL[3], BOWL[5] } } do
		local outer, inner = band[1], band[2]
		local a, b = outer[1] * math.cos(half), inner[1] * math.cos(half)
		local slope = u * (a - b) + Vector3.yAxis * (outer[2] - inner[2])
		local n = t:Cross(slope.Unit)
		n = if n.Y < 0 then -n else n
		local mid = u * (a + b) / 2 + Vector3.yAxis * (outer[2] + inner[2]) / 2
		obox("Bowl", mid - n * 0.02, t, n, Vector3.new(2 * outer[1] * math.sin(half), 0.04, slope.Magnitude))
	end
	-- the rim just outside this facet
	obox("Rim", u * (BOWL[1][1] * math.cos(half) + 0.0195) + Vector3.yAxis * 0.54, t, Vector3.yAxis,
		Vector3.new(2 * BOWL[1][1] * math.sin(half) + 0.06, 0.08, 0.039))
end
for _, s in { { 1, 1 }, { 1, -1 }, { -1, 1 }, { -1, -1 } } do -- the rim's corners, a staircase round the bowl
	for _, step in { { 0.41, 0.12 }, { 0.38, 0.20 }, { 0.34, 0.26 }, { 0.305, 0.305 }, { 0.26, 0.34 }, { 0.20, 0.38 }, { 0.12, 0.41 } } do
		box("Rim", Vector3.new(s[1] * (step[1] + EDGE) / 2, 0.54, s[2] * (step[2] + EDGE) / 2),
			Vector3.new(EDGE - step[1], 0.08, EDGE - step[2]))
	end
end
for _, s in { 1, -1 } do -- and its sides
	box("Rim", Vector3.new(s * (0.425 + EDGE) / 2, 0.54, 0), Vector3.new(EDGE - 0.425, 0.08, 2 * EDGE))
	box("Rim", Vector3.new(0, 0.54, s * (0.425 + EDGE) / 2), Vector3.new(2 * EDGE, 0.08, EDGE - 0.425))
end
for _, sx in { -1, 1 } do
	for _, sz in { -1, 1 } do
		box("Column", Vector3.new(sx * 0.88, 1.44, sz * 0.68), Vector3.new(0.24, 2.2, 0.24))
	end
	box("Rod", Vector3.new(sx * 0.88, 0.56, 0), Vector3.new(0.11, 0.11, 1.16))
	box("Beam", Vector3.new(0, 2.23, sx * 0.68), Vector3.new(1.52, 0.32, 0.20))
	box("Beam", Vector3.new(sx * 0.88, 2.23, 0), Vector3.new(0.20, 0.32, 1.12))
end
box("Deck", Vector3.new(0, 2.24, 0), Vector3.new(0.72, 0.26, 1.16))
box("Cylinder", Vector3.new(0, 2.95, 0), Vector3.new(0.40, 1.12, 0.40))

press.WorldPivot = CFrame.identity
ram.WorldPivot = CFrame.new(0, RAM, 0)
local ServerStorage = game:GetService("ServerStorage")
local old = ServerStorage:FindFirstChild("HydraulicPress")
if old then
	old:Destroy()
end
press.Parent = ServerStorage
local report = {}
for _, p in press:GetDescendants() do
	if p:IsA("MeshPart") then
		table.insert(report, `{p:GetFullName()} {p.Position} {p.Size} texture {p.TextureID}`)
	end
end
return table.concat(report, "\n")
