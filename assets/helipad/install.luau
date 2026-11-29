-- Run once in Studio, in EDIT mode, then save the place: takes the uploaded helipad (helipad.py -> Helipad.fbx),
-- sets its materials and builds its collision, and leaves it in ServerStorage.Helipad, where server/Map clones
-- it from. Model space: ground at y 0, front toward -Z, 1 stud = 0.28 m; Blender's (x, y, z) is (-x, z, y) here.
-- The meshes only show: what is bumped into, stood on and shot is Solid. Both lie one folder deep, so Map's
-- blasts, which break what sits straight in a model of Workspace.Map, leave the helipad whole.
local MODEL_ID = 135931697377132
local NET = "rbxassetid://126819616592881" -- Helipad_Net_256.png

-- helipad.py's numbers, metres
local M = 1 / 0.28
local PLATE, R = 1.6, 7.0
local STAIRS = { 236.25, 348.75 }
local GAP = 13
local BAYS = { { STAIRS[1] + GAP, STAIRS[2] - GAP, 9 }, { STAIRS[2] + GAP, STAIRS[1] + 360 - GAP, 24 } }
local NET_IN, NET_OUT = Vector2.new(6.96, 1.62), Vector2.new(8.85, 1.935) -- r, height
local STAIR_R, TREAD, SLOPE = 6.95, 0.36, (PLATE / 9) / 0.30
local RAIL, DOWN, RAIL_X, INNER = 0.95, 0.42, 0.95, 0.83

local kit = game:GetService("InsertService"):LoadAsset(MODEL_ID)
local source = kit:FindFirstChild("Helipad_Base", true).Parent

local pad = Instance.new("Model")
pad.Name = "Helipad"
pad.ModelStreamingMode = Enum.ModelStreamingMode.Atomic -- never seen before it can be stood on
local look, solid = Instance.new("Folder"), Instance.new("Folder")
look.Name, solid.Name = "Look", "Solid"
look.Parent, solid.Parent = pad, pad

for _, p in source:GetChildren() do
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch = true, false, false, false
	p.Material = Enum.Material.SmoothPlastic
	p.RenderFidelity = Enum.RenderFidelity.Precise
	if p.Name == "Helipad_Lights" then
		p.Material, p.Color, p.CastShadow = Enum.Material.Neon, Color3.fromRGB(255, 214, 110), false
	elseif p.Name == "Helipad_Outline" then
		p.Color, p.CastShadow, p.DoubleSided = Color3.new(), false, false
	elseif p.Name == "Helipad_SafetyNet" then
		p.DoubleSided, p.CastShadow = true, false
		local s = Instance.new("SurfaceAppearance")
		s.ColorMap, s.AlphaMode = NET, Enum.AlphaMode.Transparency
		s.Parent = p
	end
	p.Parent = look
end
kit:Destroy()

local function add(name: string, class: string, size: Vector3, cf: CFrame, material: Enum.Material): any
	local p = Instance.new(class)
	p.Name, p.Size, p.CFrame, p.Material = name, size, cf, material
	p.Anchored, p.Transparency, p.CastShadow = true, 1, false
	p.Color = Color3.fromRGB(58, 73, 89)
	p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	p.Parent = solid
	return p
end
-- looking straight out at Blender's polar angle: (side, up, -distance from the middle)
local function facing(deg: number): CFrame
	return CFrame.lookAt(Vector3.zero, Vector3.new(-math.cos(math.rad(deg)), 0, math.sin(math.rad(deg))))
end

local METAL, FABRIC = Enum.Material.Metal, Enum.Material.Fabric
local height = PLATE * M
add("Deck", "Part", Vector3.new(height, R * 2 * M, R * 2 * M), CFrame.new(0, height / 2, 0) * CFrame.Angles(0, 0, math.pi / 2),
	Enum.Material.Concrete).Shape = Enum.PartType.Cylinder

local run = PLATE / SLOPE -- the line over the treads' noses, down to the ground
local pitch = math.atan(SLOPE)
for _, deg in STAIRS do
	local f = facing(deg)
	local top = STAIR_R + TREAD -- where the steps start down
	add("Landing", "Part", Vector3.new(INNER * 2, PLATE, top - 6.6) * M, f * CFrame.new(Vector3.new(0, PLATE / 2, -(top + 6.6) / 2) * M), METAL)
	add("Ramp", "WedgePart", Vector3.new(INNER * 2, PLATE, run) * M, f * CFrame.new(Vector3.new(0, PLATE / 2, -(top + run / 2)) * M), METAL)
	for side = -1, 1, 2 do -- a stringer and the railing over it
		local tall, mid = RAIL + DOWN, (RAIL - DOWN) / 2
		add("Rail", "Part", Vector3.new(0.14, tall * math.cos(pitch), run / math.cos(pitch)) * M,
			f * CFrame.new(Vector3.new(side * RAIL_X, PLATE / 2 + mid, -(top + run / 2)) * M) * CFrame.Angles(-pitch, 0, 0), METAL)
		add("Rail", "Part", Vector3.new(0.14, tall, TREAD + 0.1) * M,
			f * CFrame.new(Vector3.new(side * RAIL_X, PLATE + mid, -(top - (TREAD + 0.1) / 2)) * M), METAL)
	end
end
for _, p in solid:GetChildren() do
	if p.Name == "Rail" then
		p.CanQuery = false -- open bars: shots go between them
	end
end

-- the net holds whoever goes over the edge
local span = NET_OUT - NET_IN
local tilt = math.atan2(span.Y, span.X)
for _, bay in BAYS do
	local step = (bay[2] - bay[1]) / bay[3]
	for i = 0.5, bay[3] - 0.5 do
		local at = (NET_IN + NET_OUT) / 2
		local half = math.cos(math.rad(step / 2)) -- a chord lies inside its arc
		add("Net", "Part", Vector3.new(2 * NET_OUT.X * math.sin(math.rad(step / 2)), 0.1, span.Magnitude) * M,
			facing(bay[1] + i * step) * CFrame.new(Vector3.new(0, at.Y, -at.X * half) * M) * CFrame.Angles(tilt, 0, 0) * CFrame.new(0, -0.05 * M, 0), FABRIC)
	end
end

pad.WorldPivot = CFrame.identity
local ServerStorage = game:GetService("ServerStorage")
local old = ServerStorage:FindFirstChild("Helipad")
if old then
	old:Destroy()
end
pad.Parent = ServerStorage
return #look:GetChildren() .. " meshes, " .. #solid:GetChildren() .. " collision parts"
