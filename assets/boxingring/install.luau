-- Run once in Studio, in EDIT mode, then save the place: takes the uploaded ring (boxing_ring.py -> BoxingRing.fbx),
-- sets its materials and builds its collision, and leaves it in ServerStorage.BoxingRing, where server/Map clones it
-- from. Model space: ground at y 0, 1 stud = 0.28 m; Blender's (x, y, z) is (-x, z, y) here, so the red corner is at
-- +X -Z and the blue one at -X +Z. The meshes only show, what is bumped into is Solid: both one folder deep, where
-- Map's blasts find nothing to break. The ropes are four low walls that throw back; vehicles go through them
-- (server/BoxingRing: the "Ropes" collision group).
local MODEL_ID = 128718010546677

-- boxing_ring.py's numbers, metres
local M = 1 / 0.28
local MAT, MAT_T, BEAM, ROPE, ROPE_TOP, POST_TOP = 3.075, 0.04, 2.94, 2.60, 1.31, 1.45
local PAD = BEAM - 0.42 * math.sqrt(0.5) -- a corner pad's middle, along each axis

local kit = game:GetService("InsertService"):LoadAsset(MODEL_ID)
local source = kit:FindFirstChild("Ring_Mat", true).Parent

local ring = Instance.new("Model")
ring.Name = "BoxingRing"
local look, solid = Instance.new("Folder"), Instance.new("Folder")
look.Name, solid.Name = "Look", "Solid"
look.Parent, solid.Parent = ring, ring

for _, p in source:GetChildren() do
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch = true, false, false, false
	p.Material = Enum.Material.Plastic
	p.RenderFidelity = Enum.RenderFidelity.Precise
	if p.Name:match("_Outline$") then
		p.Color, p.CastShadow, p.DoubleSided = Color3.new(), false, false
	end
	p.Parent = look
end
kit:Destroy()

local function add(name: string, size: Vector3, cf: CFrame): Part
	local p = Instance.new("Part")
	p.Name, p.Size, p.CFrame, p.Material = name, size, cf, Enum.Material.Fabric
	p.Anchored, p.Transparency, p.CastShadow = true, 1, false
	p.Color = Color3.fromRGB(244, 76, 109) -- the mat's, for what is chipped off it
	p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	p.Parent = solid
	return p
end

add("Mat", Vector3.new(MAT * 2, MAT_T, MAT * 2) * M, CFrame.new(0, MAT_T / 2 * M, 0))
for i = 0, 3 do
	local turn = CFrame.Angles(0, i * math.pi / 2, 0)
	local rope = add("Rope", Vector3.new(ROPE * 2, ROPE_TOP, 0.14) * M, turn * CFrame.new(Vector3.new(0, ROPE_TOP / 2, -ROPE) * M))
	rope.CustomPhysicalProperties = PhysicalProperties.new(0.7, 0.2, 0.9, 1, 10)
	rope.CanQuery = false -- shots and the camera go between the ropes
	add("Beam", Vector3.new(BEAM * 2, 0.15, 0.12) * M, turn * CFrame.new(Vector3.new(0, 0.075, -BEAM) * M)).Material = Enum.Material.Metal
	add("Post", Vector3.new(0.55, POST_TOP, 0.55) * M, turn * CFrame.new(Vector3.new(PAD, POST_TOP / 2, PAD) * M) * CFrame.Angles(0, math.pi / 4, 0))
end

ring.WorldPivot = CFrame.identity
local ServerStorage = game:GetService("ServerStorage")
local old = ServerStorage:FindFirstChild("BoxingRing")
if old then
	old:Destroy()
end
ring.Parent = ServerStorage
return #look:GetChildren() .. " meshes, " .. #solid:GetChildren() .. " collision parts, " .. tostring(ring:GetExtentsSize())
