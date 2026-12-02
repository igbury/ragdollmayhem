-- Run once in Studio, in EDIT mode, then save the place: takes the uploaded hangar (hangar.py -> Hangar.fbx), sets
-- its collision and materials, and leaves it in ServerStorage.MilitaryHangar, where server/Map clones it from.
-- Model space: floor at y 0, gate toward -Z, 1 stud = 0.28 m; Blender's (x, y, z) is (-x, z, y) here.
-- What blocks is one convex mesh each (Solid), the rest only shows (Look). Both lie one folder deep, so Map's
-- blasts, which break what sits straight in a model of Workspace.Map, leave the hangar whole.
local MODEL_ID = 138437439959369
local BOX, HULL = Enum.CollisionFidelity.Box, Enum.CollisionFidelity.Hull
local SOLID = {
	Hangar_Floor = BOX, Hangar_Wall_Left = BOX, Hangar_Wall_Right = BOX, Hangar_Front_Pillar_Left = BOX,
	Hangar_Front_Pillar_Right = BOX, Hangar_Wall_Back = HULL, Hangar_Front_Header = HULL, Hangar_Roof_Left = HULL,
	Hangar_Roof_Right = HULL,
}
local LOOK = { Hangar_SteelFrame = true, Hangar_Details = true, Hangar_Lights_Neon = true, Hangar_Outline = true }

local kit = game:GetService("InsertService"):LoadAsset(MODEL_ID)
local source = kit:FindFirstChild("Hangar_Floor", true).Parent

local hangar = Instance.new("Model")
hangar.Name = "MilitaryHangar"
hangar.ModelStreamingMode = Enum.ModelStreamingMode.Atomic -- never seen before it can be stood on
local look, solid = Instance.new("Folder"), Instance.new("Folder")
look.Name, solid.Name = "Look", "Solid"
look.Parent, solid.Parent = hangar, hangar

local found = 0
for _, p in source:GetChildren() do
	local fidelity = SOLID[p.Name]
	assert(fidelity or LOOK[p.Name], `unknown part {p.Name}`)
	found += 1
	p.Anchored, p.CanTouch = true, false
	p.CanCollide, p.CanQuery = fidelity ~= nil, fidelity ~= nil
	p.CollisionFidelity = fidelity or BOX
	p.Material = Enum.Material.SmoothPlastic
	p.RenderFidelity = Enum.RenderFidelity.Precise
	p.DoubleSided = false
	if p.Name == "Hangar_Floor" then
		p.Reflectance = 0.06 -- the polished concrete
	elseif p.Name == "Hangar_Lights_Neon" then
		p.Material, p.Color, p.CastShadow = Enum.Material.Neon, Color3.fromRGB(255, 226, 160), false
		-- one light per lamp, or the walls are black inside; cones, as a PointLight burns out the white panels
		for _, x in { -6 / 0.28, 0, 6 / 0.28 } do
			for _, z in { -9.3 / 0.28, -3.1 / 0.28, 3.1 / 0.28, 9.3 / 0.28 } do
				local at = Instance.new("Attachment")
				at.Name, at.CFrame = "Lamp", p.CFrame:ToObjectSpace(CFrame.new(x, 25, z))
				local light = Instance.new("SpotLight")
				light.Face, light.Angle, light.Range = Enum.NormalId.Bottom, 120, 40
				light.Brightness, light.Color, light.Shadows = 0.4, Color3.fromRGB(255, 238, 208), false
				light.Parent = at
				at.Parent = p
			end
		end
	elseif p.Name == "Hangar_Outline" then
		p.Color, p.CastShadow = Color3.fromRGB(17, 20, 24), false
	end
	p.Parent = if fidelity then solid else look
end
assert(found == 13, `{found} parts instead of 13`)
kit:Destroy()

hangar.WorldPivot = CFrame.identity
local ServerStorage = game:GetService("ServerStorage")
local old = ServerStorage:FindFirstChild("MilitaryHangar")
if old then
	old:Destroy()
end
hangar.Parent = ServerStorage
local report = {}
for _, p in hangar:GetDescendants() do
	if p:IsA("MeshPart") then
		table.insert(report, `{p.Name} {p.Position} {p.Size} {p.CollisionFidelity.Name} texture {p.TextureID}`)
	end
end
return table.concat(report, "\n")
