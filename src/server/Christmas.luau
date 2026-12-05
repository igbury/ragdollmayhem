-- CHRISTMAS: the Arena's holiday look (dev build).
-- * the grass of every district turns to snow (also the bits a map reset rebuilds);
-- * the decorated tree with gifts, snowmen and candy canes from ReplicatedStorage.XmasKit (assets/xmas, made in Blender);
--   a prop goes only where the ground is flat and nothing stands, so the map's own things win;
-- * falling snow on clients (client/Snow), which reads Workspace attribute "Christmas".
-- Switch off: Workspace attribute Christmas = false in the place, or ON = false here.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Christmas = {}
local ON = true

local GRASS = { ["5DAE34"] = "EEF2F7", ["57A630"] = "E2EAF2", ["4B9230"] = "D6E0EA" } -- ArenaGround's greens -> snow, light to shade

local function snowy(p: Instance)
	if p:IsA("BasePart") then
		local to = GRASS[p.Color:ToHex():upper()]
		if to then
			p.Color, p.Material = Color3.fromHex(to), Enum.Material.Snow
		end
	end
end

-- x, z, yaw; the first spot of TREE that is free gets the tree, then gifts around it
local TREE = { { 0, 0 }, { -48, 30 }, { -20, 20 }, { 20, -20 } }
local SNOWMEN = { { -30, 30, 200 }, { 22, 32, 160 }, { -70, 12, 250 }, { 60, -22, 120 }, { 136, 172, 180 }, { -130, 200, 210 }, { -60, -60, 30 } }
local CANES = { { -24, 84, 0 }, { 24, -84, 180 }, { 82, -82, 135 }, { -79, 79, 315 }, { 86, 40, 90 }, { -86, -26, 270 }, { 10, 84, 0 }, { -10, -84, 180 } }

local params = RaycastParams.new()
local overlap = OverlapParams.new()

local function prop(folder: Instance, piece: string, x: number, z: number, yaw: number, w: number, h: number): CFrame?
	local kit = ReplicatedStorage:FindFirstChild("XmasKit")
	local looks = kit and kit:FindFirstChild(piece)
	if not looks then
		return nil
	end
	local hit = workspace:Raycast(Vector3.new(x, 400, z), Vector3.new(0, -800, 0), params)
	if not hit or hit.Normal.Y < 0.9 then
		return nil
	end
	local y = hit.Position.Y
	if #workspace:GetPartBoundsInBox(CFrame.new(x, y + h / 2 + 0.6, z), Vector3.new(w, h, w), overlap) > 0 then
		return nil
	end
	local cf = CFrame.new(x, y, z) * CFrame.Angles(0, math.rad(yaw), 0)
	local model = Instance.new("Model")
	model.Name = piece
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	for _, mesh in looks:GetChildren() do
		local p = mesh:Clone() :: BasePart
		p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch = true, false, false, false
		p.CFrame = cf * (p:GetAttribute("Place") :: CFrame? or CFrame.identity)
		p.Parent = model
	end
	model.Parent = folder
	return cf
end

function Christmas.start()
	if not ON or workspace:GetAttribute("Christmas") == false then
		return
	end
	workspace:SetAttribute("Christmas", true)
	local map = workspace:FindFirstChild("Map")
	if map then
		for _, p in map:GetDescendants() do
			snowy(p)
		end
		map.DescendantAdded:Connect(snowy)
		params.FilterType, overlap.FilterType = Enum.RaycastFilterType.Include, Enum.RaycastFilterType.Include
		params.FilterDescendantsInstances, overlap.FilterDescendantsInstances = { map }, { map }
	end
	local folder = Instance.new("Folder")
	folder.Name = "Christmas"
	folder.Parent = workspace
	if not ReplicatedStorage:FindFirstChild("XmasKit") then
		warn("[Christmas] no ReplicatedStorage.XmasKit: snow only (import assets/xmas/XmasKit.glb, then install.luau)")
		return
	end
	for _, t in TREE do
		local cf = prop(folder, "X_Tree", t[1], t[2], 0, 24, 50)
		if cf then
			local trunk = Instance.new("Part") -- what is bumped into: the trunk and the lowest boughs
			trunk.Name, trunk.Anchored, trunk.Transparency = "TreeTrunk", true, 1
			trunk.Shape, trunk.Size, trunk.CFrame = Enum.PartType.Cylinder, Vector3.new(14, 10, 10), cf * CFrame.new(0, 7, 0) * CFrame.Angles(0, 0, math.pi / 2)
			trunk.Parent = folder
			for i, a in { 30, 150, 260 } do
				local r = math.rad(a)
				prop(folder, "X_Gifts", t[1] + math.cos(r) * 15, t[2] + math.sin(r) * 15, a + 90 * i, 13, 5)
			end
			break
		end
	end
	for _, s in SNOWMEN do
		prop(folder, "X_Snowman", s[1], s[2], s[3], 7, 14)
	end
	for _, c in CANES do
		prop(folder, "X_CandyCane", c[1], c[2], c[3], 5, 12)
	end
end

return Christmas
