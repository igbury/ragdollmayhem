-- Run once in Studio, in EDIT mode, then save the place: takes the uploaded stealth jet (stealth_jet.py -> StealthJet.fbx),
-- sets its materials and leaves it in ServerStorage.Jet, where server/Jet clones it from. Model space: front toward -Z,
-- 1 stud = 0.28 m, ground at y 0 under its lowest points (the ventral fins' tips; the asset's own origin is mid-fuselage,
-- UP over them: shared/Jet the same).
local MODEL_ID = 73089931179521
local UP = Vector3.new(0, 6.2, 0)

local NEON = {
	Jet_Afterburner_Neon = "7FD4FF",
	Jet_Details_Lights_Red = "FF3B2E", Jet_Details_Lights_Green = "2EE66B", Jet_Details_Lights_White = "FFF6DE",
}
local GLASS = { Jet_Canopy_Glass = 0.35, Jet_Cockpit_HUD = 0.4 }

local kit = game:GetService("InsertService"):LoadAsset(MODEL_ID)
local source = kit:FindFirstChild("Jet_Fuselage_Wings", true).Parent
local jet = Instance.new("Model")
jet.Name = "Jet"
jet.WorldPivot = CFrame.identity

for _, p in source:GetChildren() do
	if not p:IsA("BasePart") then
		continue
	end
	p.Name = p.Name:gsub("%.%d+$", "")
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.Massless = true, false, false, false, true
	p.Material = Enum.Material.Plastic -- (SmoothPlastic shines, and the sky turns it blue)
	p.RenderFidelity = Enum.RenderFidelity.Precise
	p.CFrame += UP
	if NEON[p.Name] then -- (no SurfaceAppearance: it kills Neon)
		p.Material, p.Color, p.CastShadow, p.TextureID = Enum.Material.Neon, Color3.fromHex(NEON[p.Name]), false, ""
	elseif p.Name:find("^Jet_Outline") then
		p.Color, p.CastShadow, p.DoubleSided = Color3.new(), false, false
	elseif GLASS[p.Name] then
		local s = Instance.new("SurfaceAppearance")
		s.ColorMap, s.AlphaMode = p.TextureID, Enum.AlphaMode.Transparency
		s.Parent = p
		p.Transparency, p.CastShadow, p.DoubleSided = GLASS[p.Name], false, true
	end
	p.Parent = jet
end
kit:Destroy()

local ServerStorage = game:GetService("ServerStorage")
local old = ServerStorage:FindFirstChild("Jet")
if old then
	old:Destroy()
end
jet.Parent = ServerStorage
return #jet:GetChildren() .. " meshes, " .. tostring(jet:GetExtentsSize())
