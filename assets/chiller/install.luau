-- Run once in Studio, in EDIT mode, then save the place: takes the uploaded chiller (chiller.py -> CryoChiller.fbx),
-- sets its collision and looks, and leaves it in ServerStorage.CryoChiller, where server/Chiller clones it from.
-- Model space at scale 1 (1 stud = 0.28 m): pivot on the ground under the middle, front toward -Z, the ice on -X
-- (the viewer's right).
--   Look    body, ice and outline meshes: they only show
--   Screen  the flat screen plane (its SurfaceGui is built by server/Chiller)
--   Solid   invisible boxes: base, sides, back, floor, the screen's block (the mesh is hollow to physics)
--   Door    a model, pivot on the hinge (front left seen from the front): its mesh, outline and an invisible box
-- All of it lies a folder deep, so Map's blasts leave it whole.
local MODEL_ID = 75046821940381
local M = 1 / 0.28 -- studs per metre (chiller.py builds in metres)
local INK = Color3.fromRGB(13, 16, 20)

local kit = game:GetService("InsertService"):LoadAsset(MODEL_ID)
local source = kit:FindFirstChild("Chiller_Body", true).Parent

local chiller = Instance.new("Model")
chiller.Name = "CryoChiller"
chiller.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
local look, solid, door = Instance.new("Folder"), Instance.new("Folder"), Instance.new("Model")
look.Name, solid.Name, door.Name = "Look", "Solid", "Door"
look.Parent, solid.Parent, door.Parent = chiller, chiller, chiller

local NAMES = { Chiller_Body = look, Chiller_IceFrost = look, Chiller_Outline = look, Chiller_ScreenFace = chiller,
	Chiller_Door = door, Chiller_Door_Outline = door }
local found = 0
for _, p in source:GetChildren() do
	local name = p.Name:gsub("%.%d+$", "")
	assert(NAMES[name], `unknown part {p.Name}`)
	found += 1
	p.Name = if name == "Chiller_ScreenFace" then "Screen" else name
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch = true, false, false, false
	p.Material = Enum.Material.SmoothPlastic
	p.RenderFidelity = Enum.RenderFidelity.Precise
	p.DoubleSided = false
	for _, sa in p:GetChildren() do
		if sa:IsA("SurfaceAppearance") then
			sa:Destroy()
		end
	end
	if name:find("Outline") then
		p.Color, p.CastShadow = INK, false
	elseif name == "Chiller_ScreenFace" then
		p.Color, p.TextureID = Color3.fromRGB(10, 13, 20), ""
	end
	p.Parent = NAMES[name]
end
assert(found == 6, `{found} parts instead of 6`)
kit:Destroy()

-- (in chiller.py's metres and axes: x right seen from the front, y back, z up; Roblox has (-x, z, y))
local function box(name: string, parent: Instance, x: { number }, y: { number }, z: { number })
	local p = Instance.new("Part")
	p.Name, p.Anchored, p.CanTouch, p.Transparency = name, true, false, 1
	p.Size = Vector3.new(x[2] - x[1], z[2] - z[1], y[2] - y[1]) * M
	p.CFrame = CFrame.new(Vector3.new(-(x[1] + x[2]) / 2, (z[1] + z[2]) / 2, (y[1] + y[2]) / 2) * M)
	p.Parent = parent
	return p
end
local HW, WALL, H = 0.34, 0.05, 1.65
local IN = HW - WALL
box("Base", solid, { -HW, HW }, { -HW, HW }, { 0, 0.06 })
box("Side", solid, { IN, HW }, { -HW, HW }, { 0.06, H })
box("Side", solid, { -HW, -IN }, { -HW, HW }, { 0.06, H })
box("Back", solid, { -IN, IN }, { IN, HW }, { 0.06, H })
box("Floor", solid, { -IN, IN }, { -HW, IN }, { 0.06, 0.12 })
box("Top", solid, { -IN, IN }, { -HW, IN }, { 1.14, H })
box("DoorSolid", door, { -IN + 0.005, IN - 0.005 }, { -HW, -IN }, { 0.125, 1.135 })

chiller.WorldPivot = CFrame.identity
door.WorldPivot = CFrame.new(Vector3.new(IN, 0.125, -HW) * M) -- the hinge: Blender (-0.29, -0.34, 0.125)
local ServerStorage = game:GetService("ServerStorage")
local old = ServerStorage:FindFirstChild("CryoChiller")
if old then
	old:Destroy()
end
chiller.Parent = ServerStorage
local report = {}
for _, p in chiller:GetDescendants() do
	if p:IsA("MeshPart") then
		table.insert(report, `{p:GetFullName()} {p.Position} {p.Size} texture {p.TextureID}`)
	end
end
return table.concat(report, "\n")
