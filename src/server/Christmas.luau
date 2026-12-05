-- CHRISTMAS: the Arena's holiday look (dev build).
-- * the grass of every district turns to snow, and everything that stands gets snow on what faces the sky: a white
--   copy of the part, a little smaller and a little higher, welded to it (so it falls and breaks with it):
--   roofs, walls, hedges, fences, tree crowns, the tiers of firs (a small lift whitens each tier's top slope);
--   also what a map reset rebuilds. Roads, plazas and the snow-capped mountains are left as they are;
-- * a cold, bright grade on the light;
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
Christmas.spawn = nil :: CFrame? -- where Arena players appear while the tree stands on their old spot
-- the tutorial's spots while the tree stands in the middle of its cage (server/Tutorial: walls at +-20.5,
-- the tree's boughs reach 13 out): the player in one corner, the dummy in the next, both clear of it
Christmas.tutorial = nil :: { player: CFrame, dummy: Vector3 }?
local ON = true

local GRASS = { ["5DAE34"] = "EEF2F7", ["57A630"] = "E2EAF2", ["4B9230"] = "D6E0EA" } -- ArenaGround's greens -> snow, light to shade
local BULBS = { "FF2A3A", "2AFF6A", "3AA0FF", "FFD23A" }

local function snowy(p: Instance): boolean
	if p:IsA("BasePart") then
		local to = GRASS[p.Color:ToHex():upper()]
		if to then
			p.Color, p.Material = Color3.fromHex(to), Enum.Material.Snow
			return true
		end
	end
	return false
end

-- snow on top of things -------------------------------------------------------------
local CAP = Color3.fromHex("F4F8FC")
local SNOW_MAPS = { color = "", normal = "", roughness = "" } -- rbxassetid:// of assets/xmas/snow/*.png; "" = Roblox's own Snow
local INK = { ["000000"] = true } -- the kit's black outline shells: their copy stays black, so the snow has an outline too
local NO_SNOW = { "Peak", "Volcano", "Cliff", "Basalt", "Meteor", "Lava", "Pool", "Acid", "Road", "Paint", "Christmas", "Ring", "Helipad", "Fountain" }
local NO_MAT = { [Enum.Material.Neon] = true, [Enum.Material.Glass] = true, [Enum.Material.ForceField] = true, [Enum.Material.Snow] = true }
local LEVELS = { -10, 0, 15, 35 } -- ArenaGround's floors
local capParams = RaycastParams.new()
capParams.FilterType = Enum.RaycastFilterType.Include

local function skipModel(name: string): boolean
	for _, w in NO_SNOW do
		if name:find(w) then
			return true
		end
	end
	return false
end

local icicles: (BasePart, Model) -> ()

-- road signs (Map.Roads.Sign*): a raised copy of each board doubles its letters, so only the post gets snow, a
-- little heap on its top (the post is the kit's tall thin mesh)
local function tuft(p: BasePart)
	local s = p.Size
	if s.Y < 8 or math.max(s.X, s.Z) > 3 then
		return
	end
	local c = Instance.new("Part")
	c.Name, c.Shape = "Snowcap", Enum.PartType.Ball
	c:SetAttribute("Snowcap", true)
	c.Size = Vector3.new(s.X * 1.4, s.X * 0.7, s.Z * 1.4)
	c.Color, c.Material = CAP, Enum.Material.Snow
	c.CFrame = CFrame.new(p.Position + Vector3.new(0, s.Y / 2 + 0.05, 0))
	c.Anchored, c.CanCollide, c.CanQuery, c.CanTouch, c.Massless, c.CastShadow = false, false, false, false, true, false
	local weld = Instance.new("WeldConstraint")
	weld.Part0, weld.Part1 = p, c
	weld.Parent = c
	c.Parent = p
end

-- icicles along a roof's eaves: the top edges of a flat, level, building's top part (high up, wide, nothing over it)
-- that are open to the air beside and below. Thin ice sticks, longer and shorter, welded to the part.
local ICE = Color3.fromHex("CFE8FF")
local NO_ICE = { "Pine", "Tree", "Rock", "Steps", "Wall", "Hay", "Hedge", "Fence", "Sign", "Crate", "Bench", "Lamp", "Truck", "Tank" }
local MAX_ICICLES = 1600
local PER_BUILDING = 60 -- so the first big ones do not take them all
local iced = 0
local icedIn = {} -- [model] = icicles on it
local iceRng = Random.new(1224)
icicles = function(p: BasePart, model: Model)
	local s = p.Size
	local top = p.Position.Y + s.Y / 2
	if iced >= MAX_ICICLES or top < 9 or math.min(s.X, s.Z) < 4 or math.abs(p.CFrame.UpVector.Y) < 0.99
		or math.abs(p.Position.X) > 300 or math.abs(p.Position.Z) > 300 then
		return
	end
	for _, w in NO_ICE do
		if model.Name:find(w) then
			return
		end
	end
	local cf = p.CFrame * CFrame.new(0, s.Y / 2, 0) -- the top face's centre, the part's own axes (yaw only)
	for _, side in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
		local out = cf:VectorToWorldSpace(Vector3.new(side[1], 0, side[2]))
		local half = if side[1] ~= 0 then s.X / 2 else s.Z / 2 -- how far out the edge is
		local length = if side[1] ~= 0 then s.Z else s.X -- how long it runs
		local along = cf:VectorToWorldSpace(Vector3.new(side[2], 0, side[1]))
		local mid = cf.Position + out * half
		-- open beside (no wall going on up) and below (not a ledge: the drop is at least 4)
		local beside = workspace:Raycast(mid - Vector3.new(0, 0.6, 0) - out * 0.2, out * 2.5, capParams)
		local below = workspace:Raycast(mid + out * 0.6 - Vector3.new(0, 0.2, 0), Vector3.new(0, -4, 0), capParams)
		if not beside and not below then
			local n = math.floor(length / 1.4)
			for i = 1, n do
				if iced >= MAX_ICICLES or (icedIn[model] or 0) >= PER_BUILDING then
					return
				end
				local long = iceRng:NextNumber(0.6, 2.4) * (if i % 3 == 0 then 1.4 else 1)
				local at = mid + out * 0.12 + along * ((i - 0.5) / n - 0.5) * length * 0.96 - Vector3.new(0, long / 2, 0)
				local ice = Instance.new("Part")
				ice.Name = "Icicle"
				ice:SetAttribute("Snowcap", true)
				ice.Size = Vector3.new(0.32, long, 0.32)
				ice.CFrame = CFrame.lookAlong(at, out) * CFrame.Angles(0, math.rad(45), 0)
				ice.Color, ice.Material, ice.Transparency, ice.Reflectance = ICE, Enum.Material.Ice, 0.15, 0.1
				ice.Anchored, ice.CanCollide, ice.CanQuery, ice.CanTouch, ice.Massless, ice.CastShadow = false, false, false, false, true, false
				local weld = Instance.new("WeldConstraint")
				weld.Part0, weld.Part1 = p, ice
				weld.Parent = ice
				ice.Parent = p
				iced += 1
				icedIn[model] = (icedIn[model] or 0) + 1
			end
		end
	end
end

local function cap(p: BasePart)
	if p:GetAttribute("Snowcap") or p:FindFirstChild("Snowcap") or p.Transparency > 0.5 or NO_MAT[p.Material] or not p.Parent then
		return
	end
	local model = p:FindFirstAncestorWhichIsA("Model") -- loose parts are the ground: snow already or road
	if not model or skipModel(model.Name) then
		return
	end
	local sign = p:FindFirstAncestorWhichIsA("Model")
	while sign and not sign.Name:match("^Sign") do
		sign = sign:FindFirstAncestorWhichIsA("Model")
	end
	if sign then
		tuft(p)
		return
	end
	local s = p.Size
	local wide = math.max(s.X, s.Z)
	if wide < 1.2 or math.max(s.X, s.Y, s.Z) > 70 then
		return
	end
	if s.Y <= 1.2 and math.min(s.X, s.Z) >= 4 then -- a floor slab (plaza, path, deck) at one of the map's levels stays clear
		local y = p.Position.Y + s.Y / 2
		for _, level in LEVELS do
			if math.abs(y - level) < 1.3 then
				return
			end
		end
	end
	local top = p.Position.Y + math.max(s.X, s.Y, s.Z)
	local hit = workspace:Raycast(Vector3.new(p.Position.X, top + 60, p.Position.Z), Vector3.new(0, -(top + 60 - p.Position.Y), 0), capParams)
	if hit and hit.Instance ~= p and not hit.Instance:IsDescendantOf(model) then
		return -- something else is over it
	end
	local c = p:Clone()
	c:ClearAllChildren()
	for _, t in c:GetTags() do
		c:RemoveTag(t)
	end
	for k in c:GetAttributes() do
		c:SetAttribute(k, nil)
	end
	c.Name = "Snowcap"
	c:SetAttribute("Snowcap", true)
	local block = (p:IsA("Part") and (p :: Part).Shape == Enum.PartType.Block) or p:IsA("WedgePart") or p:IsA("CornerWedgePart")
	local up
	if block then -- a slab: the same box raised, a hair narrower so its sides do not flicker against the part's
		c.Size = Vector3.new(s.X - 0.04 - s.X * 0.01, s.Y, s.Z - 0.04 - s.Z * 0.01)
		up = math.min(0.25 * s.Y, 0.45)
	else -- meshes, balls: a slightly smaller copy lifted: its top shows over the part's top half
		c.Size = s * 0.985
		up = (if s.Y > 1.6 * wide then 0.035 else 0.12) * s.Y
	end
	if not INK[p.Color:ToHex():upper()] then
		c.Color, c.Material = CAP, Enum.Material.Snow -- XmasSnow when its maps are uploaded (below)
		if c:IsA("MeshPart") then
			(c :: MeshPart).TextureID = ""
		end
	end
	c.CFrame = p.CFrame + Vector3.new(0, up, 0)
	c.Anchored, c.CanCollide, c.CanQuery, c.CanTouch, c.Massless, c.CastShadow = false, false, false, false, true, false
	local weld = Instance.new("WeldConstraint")
	weld.Part0, weld.Part1 = p, c
	weld.Parent = c
	c.Parent = p
	if block then
		icicles(p, model)
	end
end

local queue = {}
local function later(p: Instance)
	if p:IsA("BasePart") and not snowy(p) and not p:GetAttribute("Snowcap") then
		table.insert(queue, p)
	end
end

-- the sleigh team: in the snowy clearing by the west forest, the reindeer pulling toward the plaza; first spot whose whole
-- footprint is flat snow (on crates or a podium it floated)
local SLEIGH = { { -166, -22, 0 }, { -150, -22, 0 }, { -182, -22, 0 }, { -222, 26, 180 } }
local ARCHES = {} -- on the loop road's centre line (about 12 wide, centre at +-104): one per side at most
for _, d in { -40, 0, 40, -70, 70 } do
	table.insert(ARCHES, { d, -104, 90, "N" })
	table.insert(ARCHES, { d, 104, 90, "S" })
	table.insert(ARCHES, { -104, d, 0, "W" })
	table.insert(ARCHES, { 104, d, 0, "E" })
end
local SNOWMEN = { { -30, 30, 200 }, { 22, 32, 160 }, { -70, 12, 250 }, { 60, -22, 120 }, { 136, 172, 180 }, { -130, 200, 210 }, { -60, -60, 30 } }
local CANES = { { -24, 84, 0 }, { 86, 40, 90 }, { -86, -26, 270 } } -- not at the road corners: the signs stand there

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
		if piece == "X_Tree" then
			p.CastShadow = false -- its boughs threw a dark blot over the plaza
		end
		p.Parent = model
	end
	model.Parent = folder
end

-- the sleigh team's footprint (sleigh at 0, reindeer to +x) all on snow at cf's height
local function snowFlat(cf: CFrame): boolean
	for _, lx in { -8, 0, 10, 20, 28 } do
		for _, lz in { -4, 4 } do
			local at = cf * CFrame.new(lx, 0, lz)
			local y, under = ground(at.X, at.Z)
			if not y or math.abs(y - cf.Y) > 0.4 or not under:IsA("BasePart") or under.Material ~= Enum.Material.Snow then
				return false
			end
		end
	end
	return true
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
		-- in front of it, not in it. On the +X side: the client turns a player arriving from the menu to -X (the menu
		-- camera's way), so they face the tree / the tutorial dummy
		Christmas.spawn = CFrame.lookAt(tree.Position + Vector3.new(24, 5, 0), tree.Position + Vector3.new(0, 5, 0))
		local base = tree.Position
		Christmas.tutorial = {
			player = CFrame.lookAt(base + Vector3.new(15, 5, 15), base + Vector3.new(-15, 5, 15)),
			dummy = base + Vector3.new(-15, 4, 15),
		}
		local glow = Instance.new("Part") -- warm light round the foot of the tree
		glow.Name, glow.Anchored, glow.Transparency, glow.CanCollide, glow.CanQuery, glow.CanTouch = "TreeGlow", true, 1, false, false, false
		glow.Size, glow.Position = Vector3.new(1, 1, 1), tree.Position + Vector3.new(0, 9, 0)
		local warm = Instance.new("PointLight")
		warm.Color, warm.Range, warm.Brightness, warm.Shadows = Color3.fromHex("FFD9A0"), 30, 1.4, false
		warm.Parent = glow
		glow.Parent = folder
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
		if cf and snowFlat(cf) and clear(cf * CFrame.new(10, 0, 0), Vector3.new(38, 12, 9)) then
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
	params.FilterType, overlap.FilterType = Enum.RaycastFilterType.Include, Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances, overlap.FilterDescendantsInstances = { map }, { map }
	capParams.FilterDescendantsInstances = { map }
	for _, p in map:GetDescendants() do
		later(p)
	end
	map.DescendantAdded:Connect(later)
	task.spawn(function() -- snow on top, a batch at a time (and what resets rebuild, a second later)
		while true do
			local n = 0
			while #queue > 0 and n < 400 do
				local p = table.remove(queue)
				cap(p)
				n += 1
			end
			task.wait(if #queue > 0 then 0 else 1)
		end
	end)
	-- our snow (assets/xmas/snow_texture.py, uploaded to the group): every Snow surface, the caps and the snowy grass
	if SNOW_MAPS.color ~= "" then
		local MaterialService = game:GetService("MaterialService")
		local v = Instance.new("MaterialVariant")
		v.Name, v.BaseMaterial, v.StudsPerTile = "XmasSnow", Enum.Material.Snow, 12
		v.ColorMap, v.NormalMap, v.RoughnessMap = SNOW_MAPS.color, SNOW_MAPS.normal, SNOW_MAPS.roughness
		v.Parent = MaterialService
		MaterialService:SetBaseMaterialOverride(Enum.Material.Snow, "XmasSnow")
	end
	local grade = Instance.new("ColorCorrectionEffect") -- winter light: a touch colder and brighter
	grade.Name, grade.TintColor, grade.Brightness, grade.Saturation = "XmasGrade", Color3.fromRGB(234, 241, 255), 0, 0.08
	grade.Parent = game:GetService("Lighting")
	folder = Instance.new("Folder")
	folder.Name = "Christmas"
	folder.Parent = workspace
	if not ReplicatedStorage:FindFirstChild("XmasKit") then
		warn("[Christmas] no ReplicatedStorage.XmasKit: snow and lights only (import assets/xmas/XmasKit.glb, then install.luau)")
	end
	decorate()
end

return Christmas
