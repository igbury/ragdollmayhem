-- Run once in Studio, in EDIT mode, then save the place: takes the uploaded UFO (ufo.py -> UFO.fbx), sets its
-- materials and leaves it in ServerStorage.UFO, where server/UFO clones it from. Model space: ground at y 0 (the
-- mesh's own origin is in the saucer's middle, 6.0714 up), front toward -Z, 1 stud = 0.28 m.
local MODEL_ID = 74150164581855

local NEON = { UFO_Lights_Purple_Core = "B44DFF", UFO_Lights_Purple_Accents = "A63DFF" }

local kit = game:GetService("InsertService"):LoadAsset(MODEL_ID)
local source = kit:FindFirstChild("UFO_Hull", true).Parent
local ufo = Instance.new("Model")
ufo.Name = "UFO"
ufo.WorldPivot = CFrame.identity

for _, p in source:GetChildren() do
	p.Name = p.Name:gsub("%.%d+$", "") -- (the FBX has ".001" on the lights)
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.Massless = true, false, false, false, true
	p.Material = Enum.Material.Plastic -- (SmoothPlastic shines, and the sky turns it blue)
	p.RenderFidelity = Enum.RenderFidelity.Precise
	p.CFrame += Vector3.yAxis * 1.7 / 0.28
	if NEON[p.Name] then
		p.Material, p.Color, p.CastShadow = Enum.Material.Neon, Color3.fromHex(NEON[p.Name]), false
	elseif p.Name:match("_Outline$") then
		p.Color, p.CastShadow, p.DoubleSided = Color3.new(), false, false
	elseif p.Name == "UFO_Dome" then
		local s = Instance.new("SurfaceAppearance")
		s.ColorMap, s.AlphaMode = p.TextureID, Enum.AlphaMode.Transparency
		s.Parent = p
		p.CastShadow, p.DoubleSided = false, true
	end
	p.Parent = ufo
end
kit:Destroy()

local ServerStorage = game:GetService("ServerStorage")
local old = ServerStorage:FindFirstChild("UFO")
if old then
	old:Destroy()
end
ufo.Parent = ServerStorage
return #ufo:GetChildren() .. " meshes, " .. tostring(ufo:GetExtentsSize())
