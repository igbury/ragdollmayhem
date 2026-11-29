-- Run once in Studio, in EDIT mode, then save the place: takes the uploaded K2PL (k2pl.py -> K2PL_Game.fbx), sets
-- its materials, stands the wheels at their stations and leaves it in ServerStorage.K2PL, where server/Tank
-- clones it from. Model space: ground at y 0, front toward -Z, 1 stud = 0.28 m; Blender's (x, y, z) is (-x, z, y)
-- here. Every mesh's pivot is its object's origin: the turret's ring, the gun's trunnions, a wheel's hub.
local MODEL_ID = 113960508132859

-- k2pl_model.py's numbers, metres
local M = 1 / 0.28
local TRACK_X = 1.315
local STATIONS = { -- mesh, z, height
	{ "Road", -2.13, 0.40 }, { "Road", -1.27, 0.40 }, { "Road", -0.41, 0.40 }, { "Road", 0.45, 0.40 }, { "Road", 1.31, 0.40 }, { "Road", 2.17, 0.40 },
	{ "Idler", -3.02, 0.76 }, { "Sprocket", 2.90, 0.80 },
}
local NEON = { Headlights = "FFF2C4", Amber = "FF9D1E", Tail = "E0261E" }

local kit = game:GetService("InsertService"):LoadAsset(MODEL_ID)
local source = kit:FindFirstChild("K2PL_Hull", true).Parent
local tank = Instance.new("Model")
tank.Name = "K2PL"
tank.WorldPivot = CFrame.identity

for _, p in source:GetChildren() do
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.Massless = true, false, false, false, true
	p.Material = Enum.Material.Plastic -- (SmoothPlastic shines, and the sky turns it blue)
	p.RenderFidelity = Enum.RenderFidelity.Precise
	local light = NEON[p.Name:match("^K2PL_Lights_Optics_(%a+)$")]
	if light then
		p.Material, p.Color, p.CastShadow = Enum.Material.Neon, Color3.fromHex(light), false
	elseif p.Name:match("_Outline$") then
		p.Color, p.CastShadow, p.DoubleSided = Color3.new(), false, false
	elseif p.Name == "K2PL_SlatArmor" or p.Name == "K2PL_RackNet" then
		local s = Instance.new("SurfaceAppearance")
		s.ColorMap, s.AlphaMode = p.TextureID, Enum.AlphaMode.Transparency
		s.Parent = p
		p.DoubleSided = true
	elseif p.Name:match("^K2PL_Track_%a[123]$") then
		p.Transparency = 1 -- the tracks' other phases: client/TankClient shows them in turn
	end
	p.Parent = tank
end
kit:Destroy()

for _, s in STATIONS do
	local wheel = tank:FindFirstChild("K2PL_Wheel_" .. s[1])
	for side = -1, 1, 2 do -- the mesh is a left one: the right one is turned half round
		local w = wheel:Clone()
		w.Name, w.CastShadow = "Wheel", false
		w:SetAttribute("Side", side)
		w:SetAttribute("Radius", (if s[1] == "Road" then 0.33 elseif s[1] == "Idler" then 0.28 else 0.30) * M)
		w:PivotTo(CFrame.new(Vector3.new(side * TRACK_X, s[3], s[2]) * M) * CFrame.Angles(0, if side > 0 then math.pi else 0, 0))
		w.Parent = tank
	end
end
for _, name in { "Road", "Idler", "Sprocket" } do
	tank["K2PL_Wheel_" .. name]:Destroy()
end

local ServerStorage = game:GetService("ServerStorage")
local old = ServerStorage:FindFirstChild("K2PL")
if old then
	old:Destroy()
end
tank.Parent = ServerStorage
return #tank:GetChildren() .. " meshes"
