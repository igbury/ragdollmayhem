-- Run once in Studio, in EDIT mode, then save the place: takes the uploaded coupe (red_coupe.py -> RedCoupe.fbx),
-- sets its materials and leaves it in ServerStorage.RedCoupe, where server/RedCoupe clones it from. Model space:
-- ground at y 0, front toward -Z. The real size is 1 stud = 0.28 m; it stands SCALE times that, because a seated
-- R15 is as tall as the car. A wheel's pivot is its hub.
local MODEL_ID = 116534752369931
local SCALE = 1.15
local NEON = { Car_Lights_Front = "FFF4D6", Car_Lights_Rear = "E0261E", Car_SideMarkers = "FF9D1E" }

local kit = game:GetService("InsertService"):LoadAsset(MODEL_ID)
local source = kit:FindFirstChild("Car_Body", true).Parent
local car = Instance.new("Model")
car.Name = "RedCoupe"
car.WorldPivot = CFrame.identity

for _, p in source:GetChildren() do
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.Massless = true, false, false, false, true
	p.Material = Enum.Material.Plastic -- (SmoothPlastic shines, and the sky turns it blue)
	p.RenderFidelity = Enum.RenderFidelity.Precise
	if NEON[p.Name] then
		p.Material, p.Color, p.CastShadow = Enum.Material.Neon, Color3.fromHex(NEON[p.Name]), false
	elseif p.Name == "Car_Outline" then
		p.Color, p.CastShadow, p.DoubleSided = Color3.new(), false, false
	elseif p.Name == "Car_Glass" then
		local s = Instance.new("SurfaceAppearance")
		s.ColorMap, s.AlphaMode = p.TextureID, Enum.AlphaMode.Transparency
		s.Parent = p
		p.CastShadow = false
	end
	p.Parent = car
end
kit:Destroy()
car:ScaleTo(SCALE)

local ServerStorage = game:GetService("ServerStorage")
local old = ServerStorage:FindFirstChild("RedCoupe")
if old then
	old:Destroy()
end
car.Parent = ServerStorage
return #car:GetChildren() .. " meshes"
