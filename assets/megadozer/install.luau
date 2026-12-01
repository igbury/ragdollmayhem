-- Run once in Studio, in EDIT mode, then save the place: takes the uploaded dozer (megadozer.py -> MegaDozer_Game.fbx),
-- sets its materials, stands the wheels at their stations (wheels.json) and leaves it in ServerStorage.MegaDozer, where
-- server/MegaDozer clones it from. Model space: ground at y 0, front toward -Z, 1 stud = 0.28 m; Blender's (x, y, z) is
-- (-x, z, y) here. A wheel's pivot is its hub, the blade's its arms' rear joint.
local MODEL_ID = 130033972135013

local X = 6.25
local STATIONS = { -- mesh, height, z, radius
	{ "sprocket", 8.0357, 2.3214, 1.9643 }, { "idler_f", 3.0893, -9.7857, 2.3393 }, { "idler_r", 2.8571, 10, 2.1964 },
	{ "roller", 1.4464, -6.6429, 0.8571 }, { "roller", 1.4464, -4.6939, 0.8571 }, { "roller", 1.4464, -2.7449, 0.8571 }, { "roller", 1.4464, -0.7959, 0.8571 },
	{ "roller", 1.4464, 1.1531, 0.8571 }, { "roller", 1.4464, 3.102, 0.8571 }, { "roller", 1.4464, 5.051, 0.8571 }, { "roller", 1.4464, 7, 0.8571 },
	{ "carrier", 5.7513, -7.6487, 0.5893 }, { "carrier", 7.5947, -2.7408, 0.5893 }, { "carrier", 7.3758, 5.8889, 0.5893 }, { "carrier", 5.377, 9.0182, 0.5893 },
}
local NEON = { Dozer_Lights_Neon = "FFF2D0", Dozer_Lights_Neon_Beacon = "FF9D1E" }

local kit = game:GetService("InsertService"):LoadAsset(MODEL_ID)
local source = kit:FindFirstChild("Dozer_Chassis_Body", true).Parent
local dozer = Instance.new("Model")
dozer.Name = "MegaDozer"
dozer.WorldPivot = CFrame.identity

for _, p in source:GetChildren() do
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.Massless = true, false, false, false, true
	p.Material = Enum.Material.Plastic -- (SmoothPlastic shines, and the sky turns it blue)
	p.RenderFidelity = Enum.RenderFidelity.Precise
	if NEON[p.Name] then
		p.Material, p.Color, p.CastShadow = Enum.Material.Neon, Color3.fromHex(NEON[p.Name]), false
	elseif p.Name:match("_Outline$") then
		p.Color, p.CastShadow, p.DoubleSided = Color3.new(), false, false
	elseif p.Name == "Dozer_Glass" then
		local s = Instance.new("SurfaceAppearance")
		s.ColorMap, s.AlphaMode = p.TextureID, Enum.AlphaMode.Transparency
		s.Parent = p
		p.CastShadow, p.DoubleSided = false, true
	elseif p.Name:match("^Dozer_Track_%a[123]$") then
		p.Transparency = 1 -- the belts' other phases: client/TrackDrive shows them in turn
	end
	p.Parent = dozer
end
kit:Destroy()

for _, s in STATIONS do
	local wheel = dozer:FindFirstChild("Dozer_Wheel_" .. s[1])
	for side = -1, 1, 2 do -- the mesh is a left one: the right one is turned half round
		local w = wheel:Clone()
		w.Name, w.CastShadow = "Wheel", false
		w:SetAttribute("Side", side)
		w:SetAttribute("Radius", s[4])
		w:PivotTo(CFrame.new(side * X, s[2], s[3]) * CFrame.Angles(0, if side > 0 then math.pi else 0, 0))
		w.Parent = dozer
	end
end
for _, name in { "sprocket", "idler_f", "idler_r", "roller", "carrier" } do
	dozer["Dozer_Wheel_" .. name]:Destroy()
end

local ServerStorage = game:GetService("ServerStorage")
local old = ServerStorage:FindFirstChild("MegaDozer")
if old then
	old:Destroy()
end
dozer.Parent = ServerStorage
return #dozer:GetChildren() .. " meshes, " .. tostring(dozer:GetExtentsSize())
