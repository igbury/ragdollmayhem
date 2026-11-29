-- Run once in Studio, in EDIT mode, then save the place: takes the uploaded pool (pool.py -> Pool.fbx) and leaves
-- three filled copies in ServerStorage.Pools (Acid, Lava, Electric), where server/Pools clones them from.
-- Model space: ground at y 0, front toward -Z, 1 stud = 0.28 m; Blender's (x, y, z) is (-x, z, y) here.
-- The meshes only show: what is bumped into, stood on and shot is Solid. Both lie one folder deep, so Map's
-- blasts, which break what sits straight in a model of Workspace.Map, leave the pools whole.
local MODEL_ID = 137353990560677
local LIQUID_ID = 96671540757787 -- Pool_Liquid.fbx: the surface as a sheet skinned to a grid of bones, for client/Fx's waves
local SCALE = 4 -- the whole pool, over its 1:1 size; server/Pools and client/Fx read it off the model
local KINDS = { -- pool.py LIQUIDS: the liquid's texture, the atlas (no light off it: the white walls would bloom)
	Acid = { "90767769034426", "130941302101594" },
	Lava = { "120488653438143", "80496834252839" },
	Electric = { "77090041650190", "78055108727238" },
}

-- pool.py's numbers, metres
local M = 1 / 0.28
local HX, HY, THICK, FLOOR, TOP, LIP, WATER = 1.6, 0.9, 0.08, 0.31, 0.70, 0.02, 0.53 -- FLOOR: the solid bed, above the drawn one (0.04), so the rim is a jump away
local BUTT_W, BUTT_H, BUTT_OUT = 0.26, 0.46, 0.26

local kit = game:GetService("InsertService"):LoadAsset(MODEL_ID)
local source = kit:FindFirstChild("Pool_Body", true).Parent
local sheetKit = game:GetService("InsertService"):LoadAsset(LIQUID_ID)
local sheet = sheetKit:FindFirstChildWhichIsA("MeshPart", true)
sheet.Name = "Pool_Liquid"
local pools = Instance.new("Folder")
pools.Name = "Pools"

for kind, look in KINDS do
	local pool = Instance.new("Model")
	pool.Name = kind
	pool.ModelStreamingMode = Enum.ModelStreamingMode.Atomic -- never seen before it can be stood on
	pool:SetAttribute("Pool", kind)
	pool:AddTag("HazardPool") -- client/Fx bubbles, sparks and arcs over it
	local meshes, solid = Instance.new("Folder"), Instance.new("Folder")
	meshes.Name, solid.Name = "Look", "Solid"
	meshes.Parent, solid.Parent = pool, pool

	for _, name in { "Pool_Body", "Pool_Buttresses", "Pool_Outline", "Pool_Liquid" } do
		local p = (if name == "Pool_Liquid" then sheet else source:FindFirstChild(name)):Clone()
		p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch = true, false, false, false
		p.Material = Enum.Material.SmoothPlastic
		p.RenderFidelity = Enum.RenderFidelity.Precise
		if name == "Pool_Outline" then
			p.Color, p.CastShadow, p.DoubleSided = Color3.fromRGB(26, 31, 38), false, false
		elseif name == "Pool_Liquid" then
			p.CFrame = CFrame.new(0, WATER * M, 0)
			p.Name, p.CastShadow, p.DoubleSided, p.Color = "Liquid", false, true, Color3.new(1, 1, 1)
			local texture = "rbxassetid://" .. look[1]
			p.TextureID = ""
			local s = Instance.new("SurfaceAppearance")
			s.ColorMap = texture
			s.AlphaMode = if kind == "Lava" then Enum.AlphaMode.Overlay else Enum.AlphaMode.Transparency
			s.Parent = p
		else
			p.TextureID, p.Color = "rbxassetid://" .. look[2], Color3.new(1, 1, 1)
		end
		p.Parent = meshes
	end

	local function add(name: string, class: string, size: Vector3, cf: CFrame)
		local p = Instance.new(class) :: any
		p.Name, p.Size, p.CFrame = name, size * M, cf
		p.Anchored, p.Transparency, p.CastShadow = true, 1, false
		p.Material, p.Color = Enum.Material.SmoothPlastic, Color3.fromRGB(242, 246, 250)
		p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
		p.Parent = solid
	end
	add("Floor", "Part", Vector3.new(HX * 2 - THICK * 2, FLOOR, HY * 2 - THICK * 2), CFrame.new(0, FLOOR / 2 * M, 0))
	for side = 0, 3 do
		local turn = CFrame.Angles(0, side * math.pi / 2, 0)
		local long = side % 2 == 0
		local half, out = if long then HX else HY, if long then HY else HX
		-- the long walls take the corners, so no two walls share a face
		add("Wall", "Part", Vector3.new(half * 2 + (if long then LIP * 2 else -THICK * 2), TOP, THICK + LIP),
			turn * CFrame.new(Vector3.new(0, TOP / 2, -(out + (LIP - THICK) / 2)) * M))
		for _, s in if long then { -0.8, 0, 0.8 } else { 0 } do
			add("Wedge", "WedgePart", Vector3.new(BUTT_W, BUTT_H, BUTT_OUT),
				turn * CFrame.new(Vector3.new(s, BUTT_H / 2, -(out + BUTT_OUT / 2)) * M))
		end
	end
	pool.WorldPivot = CFrame.identity
	pool:ScaleTo(SCALE)
	pool.Parent = pools
end
kit:Destroy()
sheetKit:Destroy()

local ServerStorage = game:GetService("ServerStorage")
local old = ServerStorage:FindFirstChild("Pools")
if old then
	old:Destroy()
end
pools.Parent = ServerStorage
local report = {}
for _, pool in pools:GetChildren() do
	local cf, size = pool:GetBoundingBox()
	table.insert(report, `{pool.Name}: {#pool.Solid:GetChildren()} solid, box {size} at {cf.Position}`)
end
return table.concat(report, "\n")
