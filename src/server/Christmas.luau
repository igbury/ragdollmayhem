-- CHRISTMAS: the Arena's holiday look (dev build).
-- * the grass of every district turns to snow (also the bits a map reset rebuilds);
-- * props from ReplicatedStorage.XmasKit (assets/xmas, made in Blender), each only where the ground is flat and nothing stands,
--   so the map's own things win: the decorated tree with gifts on the plaza, a sleigh with two reindeer, MERRY XMAS arches
--   over the loop road, giant baubles round the plaza, snowmen, candy canes and snow piles scattered over the snow;
-- * fairy lights: round the plaza lamps, from them up to the tree's star, a spiral on the tree and on the road lamps
--   (neon bulbs tagged "XmasBulb"; client/Snow makes them twinkle), a warm light at the star;
-- * falling snow on clients (client/Snow), which reads Workspace attribute "Christmas".
-- Switch off: Workspace attribute Christmas = false in the place, or ON = false here.
local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Christmas = {}
local ON = true

local GRASS = { ["5DAE34"] = "EEF2F7", ["57A630"] = "E2EAF2", ["4B9230"] = "D6E0EA" } -- ArenaGround's greens -> snow, light to shade
local BULBS = { "FF2A3A", "2AFF6A", "3AA0FF", "FFD23A" }

local function snowy(p: Instance)
	if p:IsA("BasePart") then
		local to = GRASS[p.Color:ToHex():upper()]
		if to then
			p.Color, p.Material = Color3.fromHex(to), Enum.Material.Snow
		end
	end
end

local SLEIGH = { { -60, -20, 30 }, { 22, 40, 200 }, { -40, -60, 90 }, { 60, 10, 0 }, { -20, 50, 150 }, { 60, -60, 45 } }
local ARCHES = {} -- on the loop road's centre line (about 12 wide, centre at +-104): one per side at most
for _, d in { -40, 0, 40, -70, 70 } do
	table.insert(ARCHES, { d, -104, 90, "N" })
	table.insert(ARCHES, { d, 104, 90, "S" })
	table.insert(ARCHES, { -104, d, 0, "W" })
	table.insert(ARCHES, { 104, d, 0, "E" })
end
local SNOWMEN = { { -30, 30, 200 }, { 22, 32, 160 }, { -70, 12, 250 }, { 60, -22, 120 }, { 136, 172, 180 }, { -130, 200, 210 }, { -60, -60, 30 } }
local CANES = { { -24, 84, 0 }, { 24, -84, 180 }, { 82, -82, 135 }, { -79, 79, 315 }, { 86, 40, 90 }, { -86, -26, 270 } }

local params = RaycastParams.new()
local overlap = OverlapParams.new()
local folder: Folder

local function ground(x: number, z: number): (number?, Instance?)
	local hit = workspace:Raycast(Vector3.new(x, 400, z), Vector3.new(0, -800, 0), params)
	if not hit or hit.Normal.Y < 0.9 or hit.Position.Y > 37 then -- 37: above the highest level are only roofs
		return nil
	end
	return hit.Position.Y, hit.Instance
end

local taken = {} -- { x, z, radius } of the props already standing (their meshes do not take queries)
local function clear(cf: CFrame, size: Vector3): boolean
	local r = math.max(size.X, size.Z) / 2
	for _, t in taken do
		if (cf.X - t[1]) ^ 2 + (cf.Z - t[2]) ^ 2 < (r + t[3]) ^ 2 then
			return false
		end
	end
	if #workspace:GetPartBoundsInBox(cf * CFrame.new(0, size.Y / 2 + 0.6, 0), size, overlap) > 0 then
		return false
	end
	table.insert(taken, { cf.X, cf.Z, r })
	return true
end

local function put(piece: string, cf: CFrame)
	local kit = ReplicatedStorage:FindFirstChild("XmasKit")
	local looks = kit and kit:FindFirstChild(piece)
	if not looks then
		return
	end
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
end

-- the piece at x, z if the ground is flat there and a w x h x d box (turned by yaw) is empty
local function prop(piece: string, x: number, z: number, yaw: number, size: Vector3): CFrame?
	local y = ground(x, z)
	if not y then
		return nil
	end
	local cf = CFrame.new(x, y, z) * CFrame.Angles(0, math.rad(yaw), 0)
	if not clear(cf, size) then
		return nil
	end
	put(piece, cf)
	return cf
end

-- fairy lights
local bulbs = 0
local function bulb(at: Vector3)
	bulbs += 1
	local p = Instance.new("Part")
	p.Name, p.Shape, p.Size = "Bulb", Enum.PartType.Ball, Vector3.new(0.7, 0.7, 0.7)
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = true, false, false, false, false
	p.Material, p.Color = Enum.Material.Neon, Color3.fromHex(BULBS[bulbs % 4 + 1])
	p.Position = at
	p:SetAttribute("B", bulbs % 4)
	CollectionService:AddTag(p, "XmasBulb")
	p.Parent = folder
end

local function strand(a: Vector3, b: Vector3, sag: number, n: number)
	for i = 1, n do
		local t = i / (n + 1)
		bulb(a:Lerp(b, t) - Vector3.new(0, sag * 4 * t * (1 - t), 0))
	end
end

local function spiral(x: number, z: number, y0: number, y1: number, radius: (number) -> number, turns: number, n: number)
	for i = 0, n - 1 do
		local t = i / (n - 1)
		local a = t * turns * math.pi * 2
		local r = radius(t)
		bulb(Vector3.new(x + math.cos(a) * r, y0 + (y1 - y0) * t, z + math.sin(a) * r))
	end
end

-- the top of what stands at x, z (a lamp), or ground + `tall` if the ray misses it
local function top(x: number, z: number, tall: number): Vector3?
	params.FilterDescendantsInstances = { workspace:FindFirstChild("Map") }
	local hit = workspace:Raycast(Vector3.new(x, 400, z), Vector3.new(0, -800, 0), params)
	if not hit then
		return nil
	end
	local g = ground(x + 3, z + 3) or hit.Position.Y
	return Vector3.new(x, if hit.Position.Y - g > 4 then hit.Position.Y - 0.4 else g + tall, z)
end

local function decorate()
	-- the tree, gifts under it, its lights and the plaza's strands up to its star
	local tree
	for _, t in { { 0, 0 }, { -48, 30 }, { -20, 20 }, { 20, -20 } } do
		tree = prop("X_Tree", t[1], t[2], 0, Vector3.new(24, 50, 24))
		if tree then
			break
		end
	end
	if tree then
		local trunk = Instance.new("Part") -- what is bumped into: the trunk and the lowest boughs
		trunk.Name, trunk.Anchored, trunk.Transparency = "TreeTrunk", true, 1
		trunk.Shape, trunk.Size, trunk.CFrame = Enum.PartType.Cylinder, Vector3.new(14, 10, 10), tree * CFrame.new(0, 7, 0) * CFrame.Angles(0, 0, math.pi / 2)
		trunk.Parent = folder
		for i, a in { 30, 150, 260 } do
			local r = math.rad(a)
			prop("X_Gifts", tree.X + math.cos(r) * 15, tree.Z + math.sin(r) * 15, a + 90 * i, Vector3.new(13, 5, 7))
		end
		spiral(tree.X, tree.Z, tree.Y + 7, tree.Y + 44, function(t)
			local h = (7 + 37 * t) / 46
			return 13 * (1 - (h - 0.14) / 0.86 * 0.84) + 0.6
		end, 4.5, 80)
		local star = Instance.new("Part")
		star.Name, star.Anchored, star.Transparency, star.CanCollide, star.CanQuery = "StarLight", true, 1, false, false
		star.Size, star.Position = Vector3.new(1, 1, 1), tree.Position + Vector3.new(0, 49, 0)
		local light = Instance.new("PointLight")
		light.Color, light.Range, light.Brightness = Color3.fromHex("FFE29A"), 40, 2
		light.Parent = star
		star.Parent = folder
		local tops = {}
		for i = 1, 8 do -- ArenaWorld's ring of plaza lamps
			local a = (i + 0.5) / 8 * math.pi * 2
			tops[i] = top(math.round(math.cos(a) * 29.5 / 2) * 2, math.round(math.sin(a) * 29.5 / 2) * 2, 11)
		end
		for i = 1, 8 do
			local a, b = tops[i], tops[i % 8 + 1]
			if a and b then
				strand(a, b, 2, 12)
			end
			if a then
				strand(a, tree.Position + Vector3.new(0, 40, 0), 1.2, 22)
			end
		end
	end
	-- road lamps along the loop (ArenaWorld): a spiral up the post
	for _, l in { { -66, -93 }, { 56, -93 }, { -54, 93 }, { 50, 93 }, { -93, -58 }, { -93, 46 }, { 93, -44 }, { 93, 70 } } do
		local y = ground(l[1] + 3, l[2] + 3)
		if y then
			spiral(l[1], l[2], y + 1.5, y + 13, function()
				return 0.95
			end, 5, 20)
		end
	end
	-- the sleigh and its reindeer: one box for the team
	for _, s in SLEIGH do
		local y = ground(s[1], s[2])
		local cf = y and CFrame.new(s[1], y, s[2]) * CFrame.Angles(0, math.rad(s[3]), 0)
		if cf and clear(cf * CFrame.new(10, 0, 0), Vector3.new(38, 12, 9)) then
			put("X_Sleigh", cf)
			put("X_Reindeer", cf * CFrame.new(13, 0, -2.2))
			put("X_Reindeer", cf * CFrame.new(13, 0, 2.2))
			put("X_Reindeer", cf * CFrame.new(23, 0, -2.2))
			put("X_Reindeer", cf * CFrame.new(23, 0, 2.2))
			break
		end
	end
	-- arches over the road: only their two posts need room
	local sides = {}
	for _, s in ARCHES do
		local y = ground(s[1], s[2])
		local cf = y and CFrame.new(s[1], y, s[2]) * CFrame.Angles(0, math.rad(s[3]), 0)
		if not sides[s[4]] and cf and clear(cf * CFrame.new(-8, 0, 0), Vector3.new(2.6, 14, 2.6)) and clear(cf * CFrame.new(8, 0, 0), Vector3.new(2.6, 14, 2.6)) then
			put("X_Arch", cf)
			sides[s[4]] = true
		end
	end
	-- giant baubles and candy canes round the plaza, outside the lamps
	for i = 0, 15 do
		local a = math.rad(i * 22.5 + 11)
		local x, z = math.cos(a) * 38, math.sin(a) * 38
		if i % 4 == 1 then
			prop("X_Baubles", x, z, -i * 22.5, Vector3.new(14, 7, 8))
		elseif i % 2 == 0 then
			prop("X_CandyCane", x, z, -i * 22.5 + 90, Vector3.new(5, 12, 3))
		end
	end
	for _, c in CANES do
		prop("X_CandyCane", c[1], c[2], c[3], Vector3.new(5, 12, 3))
	end
	for _, s in SNOWMEN do
		prop("X_Snowman", s[1], s[2], s[3], Vector3.new(7, 14, 7))
	end
	-- scattered over the snow: more snowmen and snow piles
	local rng = Random.new(25)
	local men, piles = 0, 0
	for _ = 1, 400 do
		local x, z = rng:NextNumber(-240, 240), rng:NextNumber(-240, 240)
		local y, under = ground(x, z)
		if y and under and under:IsA("BasePart") and under.Material == Enum.Material.Snow then
			if men < 8 and rng:NextNumber() < 0.25 then
				if prop("X_Snowman", x, z, rng:NextNumber(0, 360), Vector3.new(7, 14, 7)) then
					men += 1
				end
			elseif piles < 45 then
				if prop("X_SnowPile", x, z, rng:NextNumber(0, 360), Vector3.new(12, 2.5, 7)) then
					piles += 1
				end
			end
		end
	end
	local count = {}
	for _, m in folder:GetChildren() do
		count[m.Name] = (count[m.Name] or 0) + 1
	end
	print("[Christmas]", game:GetService("HttpService"):JSONEncode(count))
end

function Christmas.start()
	if not ON or workspace:GetAttribute("Christmas") == false then
		return
	end
	workspace:SetAttribute("Christmas", true)
	local map = workspace:FindFirstChild("Map")
	if not map then
		return
	end
	for _, p in map:GetDescendants() do
		snowy(p)
	end
	map.DescendantAdded:Connect(snowy)
	params.FilterType, overlap.FilterType = Enum.RaycastFilterType.Include, Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances, overlap.FilterDescendantsInstances = { map }, { map }
	folder = Instance.new("Folder")
	folder.Name = "Christmas"
	folder.Parent = workspace
	if not ReplicatedStorage:FindFirstChild("XmasKit") then
		warn("[Christmas] no ReplicatedStorage.XmasKit: snow and lights only (import assets/xmas/XmasKit.glb, then install.luau)")
	end
	decorate()
end

return Christmas
