-- Run once in Studio, in EDIT mode, then save the place: takes the uploaded meteor (meteor.py -> Meteor.fbx), sets its
-- collision and materials, and leaves it in ServerStorage.Meteor, where server/Map clones it from.
-- Model space: pivot at the rock's centre of mass, its glowing front toward -Z, 1 stud = 0.28 m.
-- The rock blocks (Hull), the magma and the outline only show. All lie one folder deep, so Map's blasts leave it whole.
local MODEL_ID = 130471044785496
local MAGMA = Color3.fromRGB(255, 138, 30)

local kit = game:GetService("InsertService"):LoadAsset(MODEL_ID)
local source = kit:FindFirstChild("Meteor_Rock", true).Parent

local meteor = Instance.new("Model")
meteor.Name = "Meteor"
meteor.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
local look, solid = Instance.new("Folder"), Instance.new("Folder")
look.Name, solid.Name = "Look", "Solid"
look.Parent, solid.Parent = meteor, meteor

local found = 0
for _, p in source:GetChildren() do
	local name = p.Name:gsub("%.%d+$", "")
	assert(name == "Meteor_Rock" or name == "Meteor_Magma_Neon" or name == "Meteor_Outline", `unknown part {p.Name}`)
	found += 1
	p.Name = name
	local rock = name == "Meteor_Rock"
	p.Anchored, p.CanTouch = true, false
	p.CanCollide, p.CanQuery = rock, rock
	p.CollisionFidelity = if rock then Enum.CollisionFidelity.Hull else Enum.CollisionFidelity.Box
	p.Material = Enum.Material.SmoothPlastic
	p.RenderFidelity = Enum.RenderFidelity.Precise
	p.DoubleSided = false
	if name == "Meteor_Magma_Neon" then
		-- the importer gives it a SurfaceAppearance (from the emission in Blender), which turns Neon off and shows grey:
		-- its colour map goes to TextureID instead, so Neon glows with the painted gradient. No PointLight here: from
		-- inside the rock it turned the whole rock brown (server/Map puts one on the ground in front).
		local sa = p:FindFirstChildOfClass("SurfaceAppearance")
		assert(sa and sa.ColorMap ~= "", "no magma texture")
		p.TextureID = sa.ColorMap
		sa:Destroy()
		p.Material, p.Color, p.CastShadow = Enum.Material.Neon, MAGMA, false
	elseif name == "Meteor_Outline" then
		p.Color, p.CastShadow = Color3.fromRGB(13, 14, 20), false
	end
	p.Parent = if rock then solid else look
end
assert(found == 3, `{found} parts instead of 3`)
kit:Destroy()

meteor.WorldPivot = CFrame.identity
local ServerStorage = game:GetService("ServerStorage")
local old = ServerStorage:FindFirstChild("Meteor")
if old then
	old:Destroy()
end
meteor.Parent = ServerStorage
local report = {}
for _, p in meteor:GetDescendants() do
	if p:IsA("MeshPart") then
		table.insert(report, `{p.Name} {p.Position} {p.Size} {p.CollisionFidelity.Name} texture {p.TextureID}`)
	end
end
return table.concat(report, "\n")
