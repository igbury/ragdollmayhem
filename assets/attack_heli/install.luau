-- Run once in Studio, in EDIT mode, then save the place: takes the uploaded attack helicopter (attack_heli.py ->
-- AttackHeli_Game.fbx), sets its materials, hangs a missile at every missile_* point of pivots.json and leaves it in
-- ServerStorage.AttackHeli, where server/AttackHeli clones it from. Model space: ground at y 0, front toward -Z,
-- 1 stud = 0.28 m, the origin midway between the wheels (the asset's own is under the rotor: UNDER is there).
local MODEL_ID = 109871086624638
local UNDER = Vector3.new(0, 0, -15.5) -- shared/AttackHeli the same

local NEON = { Heli_Light_Red = "FF3B2E", Heli_Light_Green = "2EE66B", Heli_Light_White = "FFF6DE" }

local kit = game:GetService("InsertService"):LoadAsset(MODEL_ID)
local source = kit:FindFirstChild("Heli_Fuselage", true).Parent
local heli = Instance.new("Model")
heli.Name = "AttackHeli"
heli.WorldPivot = CFrame.identity

for _, p in source:GetChildren() do
	p.Name = p.Name:gsub("%.%d+$", "")
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.Massless = true, false, false, false, true
	p.Material = Enum.Material.Plastic -- (SmoothPlastic shines, and the sky turns it blue)
	p.RenderFidelity = Enum.RenderFidelity.Precise
	p.CFrame += UNDER
	if NEON[p.Name] then
		p.Material, p.Color, p.CastShadow = Enum.Material.Neon, Color3.fromHex(NEON[p.Name]), false
	elseif p.Name == "Heli_Outline" then
		p.Color, p.CastShadow, p.DoubleSided = Color3.new(), false, false
	elseif p.Name == "Heli_Canopy_Glass" then
		local s = Instance.new("SurfaceAppearance")
		s.ColorMap, s.AlphaMode = p.TextureID, Enum.AlphaMode.Transparency
		s.Parent = p
		p.CastShadow, p.DoubleSided = false, true
	end
	p.Parent = heli
end
kit:Destroy()

-- outer low rails last; left and right in turn, so that a pair leaves after a pair
local one = heli:FindFirstChild("Heli_Missile")
local middle = one.Position - UNDER -- the mesh's middle from its own origin, which hangs on the rail
local n = 0
for _, at in { { 5.107, 3.929 }, { 6.464, 3.929 }, { 5.107, 2.857 }, { 6.464, 2.857 } } do
	for side = -1, 1, 2 do
		n += 1
		local m = one:Clone()
		m.Name = "Missile" .. n
		m.CFrame = one.CFrame - one.Position + middle + UNDER + Vector3.new(side * at[1], at[2], 2.429)
		m.Parent = heli
	end
end
one:Destroy()

local ServerStorage = game:GetService("ServerStorage")
local old = ServerStorage:FindFirstChild("AttackHeli")
if old then
	old:Destroy()
end
heli.Parent = ServerStorage
return #heli:GetChildren() .. " meshes, " .. tostring(heli:GetExtentsSize())
