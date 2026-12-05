-- Destructible arena: a floor of anchored tiles over dark bedrock, plus structures built from cubes or of Blender models
-- that a hit cuts blocky holes into; a hit knocks out only the bricks it reaches. Broken floor is hidden (not destroyed) and
-- comes back after REGEN seconds. This is the engine of it, the props and the buildings they are made with; the Arena itself
-- is laid out in ArenaGround (heights, roads, mountains), ArenaWorld (what stands where), ArenaFarm and MilitaryBase.
local CollectionService = game:GetService("CollectionService")
local AssetService = game:GetService("AssetService")
local Debris = game:GetService("Debris")
local GeometryService = game:GetService("GeometryService")
local PhysicsService = game:GetService("PhysicsService")
local TweenService = game:GetService("TweenService")
local Sfx = require(game:GetService("ReplicatedStorage").Shared.Sfx)

local ArenaGround = require(script.Parent.ArenaGround)

local Map = {}
Map.ring = nil :: Model? -- the boxing ring (server/BoxingRing)
Map.meteor = nil :: Model? -- the crashed meteor that spits aliens (server/MeteorAliens)
Map.pads = { ARENA = {} } :: { [string]: { [string]: { CFrame } } } -- per map: where vehicles come out (server/PoliceCar.padSpot)

local CUBE = 4 -- layout unit and floor depth
-- Both are only what a hit splits a block into (shatter): the map itself is whole CUBE blocks. ponytail: built
-- whole at these sizes it would be ~200k parts; split only where hit, a big blast makes a few thousand.
local TILE = CUBE / 4 -- floor columns and flying debris
local BRICK = CUBE / 4 -- structure bricks
local REGEN = 25
-- the floor breaks 5x harder than structures: a hit's full width, but only this deep (5 hits go through)
local FLOOR_DIG = CUBE / 5
local LOOSE_LIFE = 6 -- knocked-out structure bricks are swept after this
local REBUILD_AT = 0.1 -- a structure comes back (REGEN later) only once 90% of its bricks are gone
local IDLE_REPAIR = 45 -- or, damaged at all, once nothing has hit it for this long: the missing bricks slide back
local LAYER_DELAY = 0.15 -- rebuilt structures rise one brick layer at a time
local WAVE = 0.04 -- s per stud along a layer: its bricks slide in one after another, as a wave
local SLIDE = 8 -- studs a rebuilt brick slides in from
local MAX_CHUNKS = 140 -- flying cubes per blast
local MAX_DEBRIS = 250 -- loose cubes alive at once across all blasts, past it the oldest are removed
local MAX_FLYING = 160 -- loose bricks one hit throws out of split blocks (shatter)
-- Bricks one sweep (the tsunami's face, every 0.2 s) throws; the rest of what it breaks just goes. It
-- broke ~370 a sweep, past MAX_DEBRIS each was swept a moment after flying: 17k bricks unanchored,
-- replicated and destroyed per wave, most of its lag.
local SWEEP_FLYING = 40
local SWALLOW = 6 -- studs (bounding radius): a block this small that a sweep reaches goes whole (shatter)
local DIRT = Color3.fromRGB(120, 85, 60)
local STONE = Color3.fromRGB(190, 182, 170)
local WOOD = Color3.fromRGB(128, 82, 52)
local LEAF = Color3.fromRGB(30, 125, 55)
local BRICK_RED = Color3.fromRGB(170, 95, 80)
local CRATE = Color3.fromRGB(196, 150, 92)
local ROCK = Color3.fromRGB(120, 122, 130)
local GATE = Color3.fromRGB(200, 50, 45)

-- Loose cubes pass through each other: a pile of hundreds colliding pairwise drops physics to
-- ~10 fps, and nobody can tell in the chaos. They still hit the floor, players and dummies.
PhysicsService:RegisterCollisionGroup("Debris")
PhysicsService:CollisionGroupSetCollidable("Debris", "Debris", false)

local folder = Instance.new("Folder")
folder.Name = "Map"
Map.folder = folder

-- Zones: folders in `folder` the Arena is sorted into (Map.ArenaWorld: CentralHub, Downtown, ...). A structure is a Model
-- with an "Origin" straight in a zone, or straight in `folder` (the other maps'); it comes back where it stood. What
-- does not break lies a folder deeper. Map.into(zone): what is built from now on goes there (nil: `folder`).
local zones: { [Instance]: boolean } = { [folder] = true }
local here: Instance = folder
function Map.zone(name: string): Folder
	local zone = folder:FindFirstChild(name) :: Folder?
	if not zone then
		zone = Instance.new("Folder");
		(zone :: Folder).Name = name;
		(zone :: Folder).Parent = folder
		zones[zone :: Folder] = true
	end
	return zone :: Folder
end
function Map.into(name: string?)
	here = if name then Map.zone(name) else folder
end
-- Called after every blast with (position, radius, power): things that break like the map but are not
-- part of it (server/PoliceCar: the sport car's panels).
Map.blasted = {} :: { (Vector3, number, number) -> () }
-- Floor is whatever sits straight in `folder` (the other maps' tiles) or in one of these: the Arena's ground and its
-- roads (ArenaGround), folders of nothing but tiles.
local floors: { [Instance]: boolean } = { [folder] = true }
function Map.floorFolder(zone: string, name: string): Folder
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = Map.zone(zone)
	floors[f] = true
	return f
end
local function isFloor(p: Instance): boolean
	return p.Parent ~= nil and floors[p.Parent :: Instance] == true
end
local function isStructure(o: Instance?): boolean
	return o ~= nil and o.Parent ~= nil and zones[o.Parent :: Instance] == true and o:IsA("Model")
end
local params = OverlapParams.new()
params.FilterType = Enum.RaycastFilterType.Include
params.FilterDescendantsInstances = { folder }

-- Player-built blocks (the server's Toolbox "build"): blasts and hits break them like structure cubes,
-- brick by brick, and what breaks off never comes back. What is left stands only while it still
-- reaches something solid (dropUnbuilt).
local built: Instance? = nil
local builtParams = OverlapParams.new() -- built parts only: what a built part touches of its own kind
builtParams.FilterType = Enum.RaycastFilterType.Include
local worldParams = OverlapParams.new() -- everything else: the world a built part can rest on
worldParams.FilterType = Enum.RaycastFilterType.Exclude
function Map.breakable(f: Instance)
	built = f
	params.FilterDescendantsInstances = { folder, f }
	builtParams.FilterDescendantsInstances = { f }
	worldParams.FilterDescendantsInstances = { f }
end

-- Plastic parts get the classic brick look: studs on top, weld on every other face.
local function studs(p: BasePart)
	if p.Material ~= Enum.Material.Plastic then
		return
	end
	p.TopSurface = Enum.SurfaceType.Studs
	for _, face in { "BottomSurface", "FrontSurface", "BackSurface", "LeftSurface", "RightSurface" } do
		p[face] = Enum.SurfaceType.Weld
	end
end
Map.studs = studs

local function block(size: Vector3, position: Vector3, color: Color3, material: Enum.Material, parent: Instance)
	local p = Instance.new("Part")
	p.Anchored = true
	p.Size = size
	p.Position = position
	p.Color = color
	p.Material = material
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	studs(p)
	p.Parent = parent
	return p
end

-- Disasters on (server/Disasters holds it while one runs): nothing mends (later) and twice the loose
-- cubes stay (track). A count, not a flag: two maps can have one each.
Map.holds = 0

-- fn() `seconds` from now, but not while a disaster holds the map: then once it is over, each at a
-- random moment in the next few seconds, so the whole map does not snap back in one frame.
-- Every fn still owed sits in `owed` until it runs: Map.reset runs them all at once.
local owed: { [() -> ()]: boolean } = {}
local function later(seconds: number, fn: () -> ())
	local function once()
		if owed[once] then
			owed[once] = nil
			fn()
		end
	end
	owed[once] = true
	task.delay(seconds, function()
		if Map.holds > 0 then
			repeat
				task.wait(1)
			until Map.holds == 0
			task.wait(math.random() * 6)
		end
		once()
	end)
end

local loose = {} -- live loose cubes, oldest first
Map.loose = loose -- (server/SlowMo)
local function track(p: BasePart)
	table.insert(loose, p)
	p.Destroying:Once(function()
		local i = table.find(loose, p)
		if i then
			table.remove(loose, i)
		end
	end)
	if #loose > MAX_DEBRIS * (if Map.holds > 0 then 2 else 1) then
		table.remove(loose, 1):Destroy() -- newest always shows, the oldest makes room
	end
end

local function chunk(source: BasePart, size: number, velocity: Vector3)
	local p = Instance.new("Part")
	p.Size = Vector3.one * size
	p.Color = math.random() < 0.3 and DIRT or source.Color
	p.Material = source.Material
	studs(p)
	p.CFrame = source.CFrame + Vector3.new(0, CUBE / 2, 0)
	p.CollisionGroup = "Debris"
	track(p)
	p.Parent = workspace
	p.AssemblyLinearVelocity = velocity
	p.AssemblyAngularVelocity = Vector3.new(math.random(-12, 12), math.random(-12, 12), math.random(-12, 12))
	task.delay(4.5, function()
		TweenService:Create(p, TweenInfo.new(0.5), { Size = Vector3.one * 0.1 }):Play()
	end)
	Debris:AddItem(p, 5)
end

-- Big blocks and floor tiles stay one part until a hit reaches them; then they split into their small
-- pieces in place (shatter), so the map has few parts but still breaks into small cubes. The "Piece"
-- attribute holds the size of the pieces a whole part splits into (an attribute, not a weak table:
-- Instance keys nothing else in Luau holds get collected).

-- Total size of what is left of a structure (split pieces count by volume, like the block they came from).
local function bulk(parts: { Instance }): number
	local v = 0
	for _, b in parts do
		if b:IsA("BasePart") then
			v += b.Size.X * b.Size.Y * b.Size.Z
		end
	end
	return v
end

-- Each kind lists its cubes through add(x, y, z, color, material, size?), in cube-grid units
-- relative to the structure's origin on the ground. Other maps (Factory) add their own kinds.
local KINDS = {}
Map.KINDS = KINDS

-- Lopsided shapes: a kind fills a set of cube-grid cells (put), then `grow` adds only the cells joined face to
-- face to the one at the origin, so a shape trimmed at random has no floating cubes.
local FACES = { { 1, 0, 0 }, { -1, 0, 0 }, { 0, 1, 0 }, { 0, -1, 0 }, { 0, 0, 1 }, { 0, 0, -1 } }
local SIDES = { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } }

local function put(cells, x: number, y: number, z: number, color: Color3, material: Enum.Material, keep: boolean?)
	local key = `{x},{y},{z}`
	if keep and cells[key] then
		return -- leaves never cover the trunk
	end
	cells[key] = { x, y, z, color, material }
end

local function grow(add, cells)
	local seen, queue = {}, { "0,0,0" }
	seen["0,0,0"] = cells["0,0,0"] and true
	while #queue > 0 do
		local c = cells[table.remove(queue)]
		if c then
			add(c[1], c[2], c[3], c[4], c[5])
			for _, f in FACES do
				local key = `{c[1] + f[1]},{c[2] + f[2]},{c[3] + f[3]}`
				if cells[key] and not seen[key] then
					seen[key] = true
					table.insert(queue, key)
				end
			end
		end
	end
end

-- a colour a little lighter or darker than `base`
local function shade(rng: Random, base: Color3, amount: number): Color3
	local t = rng:NextNumber(-amount, amount)
	return if t < 0 then base:Lerp(Color3.new(0, 0, 0), -t) else base:Lerp(Color3.new(1, 1, 1), t)
end

-- a broken column: four stacks of stone, each its own height, maybe a block knocked off beside it
function KINDS.Pillar(add, rng)
	local tall = rng:NextInteger(1, 4)
	for i, c in { { -0.5, -0.5 }, { 0.5, -0.5 }, { -0.5, 0.5 }, { 0.5, 0.5 } } do
		local h = if i == tall then 7 else rng:NextInteger(3, 6)
		for y = 0, h - 1 do
			add(c[1], y, c[2], shade(rng, STONE, 0.12), Enum.Material.Slate)
		end
	end
	if rng:NextNumber() < 0.6 then
		local s = SIDES[rng:NextInteger(1, 4)]
		add(s[1] * 1.5 + (s[2] ~= 0 and rng:NextInteger(0, 1) - 0.5 or 0), 0, s[2] * 1.5 + (s[1] ~= 0 and rng:NextInteger(0, 1) - 0.5 or 0), shade(rng, STONE, 0.15), Enum.Material.Slate)
	end
end

local LEAVES = { LEAF, Color3.fromRGB(56, 150, 50), Color3.fromRGB(84, 128, 40), Color3.fromRGB(24, 104, 64) }

-- an oak: a trunk two or three high, a 3 x 3 x 2 crown on it, a few leaf cubes stuck on top and on one side,
-- maybe a stub of a branch; each tree only a little different from the next
function KINDS.Tree(add, rng)
	local tint = LEAVES[rng:NextInteger(1, #LEAVES)]
	local trunk = rng:NextInteger(2, 3)
	for y = 0, trunk - 1 do
		add(0, y, 0, WOOD, Enum.Material.Wood)
	end
	if rng:NextNumber() < 0.6 then -- a stub of a branch off the trunk
		local s = SIDES[rng:NextInteger(1, 4)]
		add(s[1], trunk - 2, s[2], WOOD, Enum.Material.Wood)
	end
	for x = -1, 1 do
		for y = trunk, trunk + 1 do
			for z = -1, 1 do
				add(x, y, z, shade(rng, tint, 0.06), Enum.Material.Grass)
			end
		end
	end
	local top = {}
	for _ = 1, rng:NextInteger(1, 3) do -- on top: one to three cubes
		local x, z = rng:NextInteger(-1, 1), rng:NextInteger(-1, 1)
		if not top[`{x},{z}`] then
			top[`{x},{z}`] = true
			add(x, trunk + 2, z, shade(rng, tint, 0.06), Enum.Material.Grass)
		end
	end
	if rng:NextNumber() < 0.4 then -- one sticking out of a side
		local s = SIDES[rng:NextInteger(1, 4)]
		local along = rng:NextInteger(-1, 1)
		add(s[1] * 2 + s[2] * along, trunk + rng:NextInteger(0, 1), s[2] * 2 + s[1] * along, shade(rng, tint, 0.06), Enum.Material.Grass)
	end
end

-- a low wall, its top stones knocked off here and there
function KINDS.Wall(add, rng)
	for x = -3, 3 do
		local h = 3 - (rng:NextNumber() < 0.35 and 1 or 0) - (rng:NextNumber() < 0.12 and 1 or 0)
		for y = 0, h - 1 do
			add(x, y, 0, shade(rng, (x + y) % 2 == 0 and BRICK_RED or STONE, 0.1), Enum.Material.Brick)
		end
	end
	if rng:NextNumber() < 0.5 then -- a buttress on one face
		add(rng:NextInteger(-3, 3), 0, rng:NextNumber() < 0.5 and 1 or -1, shade(rng, STONE, 0.1), Enum.Material.Brick)
	end
end

function KINDS.Tower(add, rng) -- hollow, so it caves in on itself; a ruin, each corner worn down its own way
	local gap = rng:NextInteger(1, 8)
	local n = 0
	for x = -1, 1 do
		for z = -1, 1 do
			if x ~= 0 or z ~= 0 then
				n += 1
				local h = 6 - (rng:NextNumber() < 0.5 and rng:NextInteger(1, 3) or 0)
				for y = 0, h - 1 do
					if not (n == gap and y == 2) then -- a window
						add(x, y, z, shade(rng, y % 2 == 0 and STONE or ROCK, 0.1), Enum.Material.Cobblestone)
					end
				end
			end
		end
	end
end

-- a wooden gate, its beam sticking out further on one side, a board nailed up crooked on top
function KINDS.Arch(add, rng)
	for y = 0, 3 do
		add(-2, y, 0, shade(rng, GATE, 0.08), Enum.Material.Wood)
		add(2, y, 0, shade(rng, GATE, 0.08), Enum.Material.Wood)
	end
	local long = rng:NextNumber() < 0.5 and 1 or -1
	for x = -3, 3 do
		add(x, 4, 0, shade(rng, GATE, 0.08), Enum.Material.Wood)
	end
	add(long * 4, 4, 0, shade(rng, GATE, 0.08), Enum.Material.Wood)
	add(rng:NextInteger(-2, 1) + 0.5, 5, 0, CRATE, Enum.Material.WoodPlanks, 2)
	if rng:NextNumber() < 0.5 then
		add(-long * 2, 4, rng:NextNumber() < 0.5 and 1 or -1, shade(rng, GATE, 0.1), Enum.Material.Wood) -- a brace
	end
end

-- a heap of crates dropped where they fell, a couple of small ones on top
function KINDS.Crates(add, rng)
	local heights = {}
	for _ = 1, rng:NextInteger(4, 8) do
		local x, z = rng:NextInteger(-1, 1), rng:NextInteger(-1, 1)
		local key = `{x},{z}`
		local h = heights[key] or 0
		if h < 3 and (h == 0 or rng:NextNumber() < 0.7) then
			add(x, h, z, shade(rng, CRATE, 0.15), Enum.Material.WoodPlanks)
			heights[key] = h + 1
		end
	end
	heights["0,0"] = heights["0,0"] or (add(0, 0, 0, shade(rng, CRATE, 0.15), Enum.Material.WoodPlanks) and 1)
	for _ = 1, rng:NextInteger(0, 2) do
		local x, z = rng:NextInteger(-1, 1), rng:NextInteger(-1, 1)
		local h = heights[`{x},{z}`]
		if h then
			add(x + rng:NextInteger(-1, 1) * 0.25, h, z + rng:NextInteger(-1, 1) * 0.25, shade(rng, CRATE, 0.2), Enum.Material.WoodPlanks, 2)
		end
	end
end

-- a boulder: columns of stone in a lopsided oval, taller on one side, maybe moss on top, pebbles about
function KINDS.Rock(add, rng)
	local ax, az = rng:NextNumber(1.2, 2.6), rng:NextNumber(1.2, 2.6)
	local tilt = Vector2.new(rng:NextNumber(-0.4, 0.4), rng:NextNumber(-0.4, 0.4))
	local high = rng:NextNumber(1.5, 3.2)
	local moss = rng:NextNumber() < 0.35
	local cells, tops = {}, {}
	for x = -2, 2 do
		for z = -2, 2 do
			local d = math.sqrt((x / ax) ^ 2 + (z / az) ^ 2)
			local h = math.floor((1.25 - d) * high + x * tilt.X + z * tilt.Y + rng:NextNumber(0, 0.9))
			if x == 0 and z == 0 then
				h = math.max(h, 1)
			end
			for y = 0, h - 1 do
				put(cells, x, y, z, if moss and y == h - 1 then Color3.fromRGB(78, 120, 64) else shade(rng, ROCK, 0.12), Enum.Material.Slate)
			end
			if h > 0 then
				table.insert(tops, { x, h, z })
			end
		end
	end
	grow(add, cells)
	for _ = 1, rng:NextInteger(0, 2) do
		local t = tops[rng:NextInteger(1, #tops)]
		add(t[1] + rng:NextInteger(-1, 1) * 0.25, t[2], t[3] + rng:NextInteger(-1, 1) * 0.25, shade(rng, ROCK, 0.15), Enum.Material.Slate, 2)
	end
end

-- Which bricks touch face to face, and which stand on the ground: a brick with no path of touching
-- bricks down to the ground falls (settle). Positions are in `origin` space; structures only turn
-- in quarter turns, so brick sizes line up with its axes.
-- Pairs are found through a grid of cells as big as the biggest brick, so only bricks in
-- neighbouring cells get compared.
local neighbours = setmetatable({}, { __mode = "k" }) -- [brick] = { touching bricks }
local grounded = setmetatable({}, { __mode = "k" }) -- [brick] = true when it stands on the ground
-- Joins a and b if they share a face; `d` is a - b in origin space.
local function pair(a: BasePart, b: BasePart, d: Vector3)
	local h = (a.Size + b.Size) / 2
	local x, y, z = math.abs(d.X), math.abs(d.Y), math.abs(d.Z)
	if x <= h.X + 0.05 and y <= h.Y + 0.05 and z <= h.Z + 0.05 then
		-- overlapping on two axes = sharing a face, not just an edge or a corner
		local shared = (x < h.X - 0.05 and 1 or 0) + (y < h.Y - 0.05 and 1 or 0) + (z < h.Z - 0.05 and 1 or 0)
		if shared >= 2 then
			table.insert(neighbours[a], b)
			table.insert(neighbours[b], a)
		end
	end
end

-- A brick that is gone has to be taken out by hand: weak keys do not help, as each brick is also in its
-- neighbours' lists, and Luau never collects such a ring (every brick ever broken stayed in memory).
local function unlink(brick: BasePart)
	for _, n in neighbours[brick] or {} do
		local list = neighbours[n]
		local i = list and table.find(list, brick)
		if i then
			table.remove(list, i)
		end
	end
	neighbours[brick] = nil
end

-- The whole structure goes.
local function discard(model: Model)
	for _, b in model:GetChildren() do
		neighbours[b] = nil -- they only touch each other
	end
	model:Destroy()
end

local function link(bricks: { BasePart }, origin: CFrame)
	local at, cellSize = {}, 0
	for i, b in bricks do
		at[i] = origin:PointToObjectSpace(b.Position)
		neighbours[b] = {}
		grounded[b] = at[i].Y - b.Size.Y / 2 < 0.1 or nil
		cellSize = math.max(cellSize, b.Size.X, b.Size.Y, b.Size.Z)
	end
	local cells, cellOf = {}, {}
	for i in bricks do
		local c = at[i] / cellSize
		cellOf[i] = { math.floor(c.X), math.floor(c.Y), math.floor(c.Z) }
		local key = table.concat(cellOf[i], ",")
		cells[key] = cells[key] or {}
		table.insert(cells[key], i)
	end
	for i, a in bricks do
		local cx, cy, cz = table.unpack(cellOf[i])
		for dx = -1, 1 do
			for dy = -1, 1 do
				for dz = -1, 1 do
					for _, j in cells[`{cx + dx},{cy + dy},{cz + dz}`] or {} do
						if j <= i then
							continue
						end
						pair(a, bricks[j], at[i] - at[j])
					end
				end
			end
		end
	end
end

-- A brick's place in its structure (origin space, to a tenth of a stud): finds the same brick again.
local function slot(origin: CFrame, position: Vector3): string
	local at = origin:PointToObjectSpace(position)
	return `{math.round(at.X * 10)},{math.round(at.Y * 10)},{math.round(at.Z * 10)}`
end

-- Textures on a block (server/TimesSquare) stay where they were in the world on its pieces, so what is left of a
-- wall looks just as it did. Roblox starts a face's image at the face's top-left corner (as seen from outside) and
-- runs it right and down: per face, those two directions in the part's own axes (Studio-checked 2026-12-03; Bottom
-- unchecked, nothing textures it). A piece's face starts elsewhere than the block's, so its offsets move by that much.
local FACE_UV = {
	[Enum.NormalId.Front] = { -Vector3.xAxis, -Vector3.yAxis },
	[Enum.NormalId.Back] = { Vector3.xAxis, -Vector3.yAxis },
	[Enum.NormalId.Right] = { -Vector3.zAxis, -Vector3.yAxis },
	[Enum.NormalId.Left] = { Vector3.zAxis, -Vector3.yAxis },
	[Enum.NormalId.Top] = { -Vector3.xAxis, -Vector3.zAxis },
	[Enum.NormalId.Bottom] = { -Vector3.xAxis, Vector3.zAxis },
}
Map.FACE_UV = FACE_UV
local function faceCorner(cf: CFrame, size: Vector3, face: Enum.NormalId): Vector3
	local uv = FACE_UV[face]
	return cf:PointToWorldSpace((Vector3.FromNormalId(face) - uv[1] - uv[2]) * size / 2)
end
Map.faceCorner = faceCorner
-- A glowing screen (server/TimesSquare): a SurfaceGui (attribute UV) whose image shows the part `r` of itself on
-- its face, u0, v0 to u1, v1 with v up, through a clipping frame.
local function showRect(gui: SurfaceGui, r: Rect)
	gui:SetAttribute("UV", r)
	local image = gui:FindFirstChild("Image", true) :: ImageLabel
	local w, h = r.Max.X - r.Min.X, r.Max.Y - r.Min.Y
	image.Size = UDim2.fromScale(1 / w, 1 / h)
	image.Position = UDim2.fromScale(-r.Min.X / w, -(1 - r.Max.Y) / h)
end
Map.showRect = showRect

-- `p` was the box `cf`, `size` (same turn) when its textures were lined up.
local function retexture(p: BasePart, cf: CFrame, size: Vector3)
	for _, t in p:GetChildren() do
		local r = t:GetAttribute("UV")
		if t:IsA("Texture") then
			local uv = FACE_UV[t.Face]
			local d = faceCorner(p.CFrame, p.Size, t.Face) - faceCorner(cf, size, t.Face)
			t.OffsetStudsU += d:Dot(cf:VectorToWorldSpace(uv[1]))
			t.OffsetStudsV += d:Dot(cf:VectorToWorldSpace(uv[2]))
		elseif r then -- a screen: the piece's share of the face, as fractions of it (b down from the top)
			local face = (t :: SurfaceGui).Face
			local uv = FACE_UV[face]
			local w, h = math.abs(uv[1]:Dot(size)), math.abs(uv[2]:Dot(size))
			local d = faceCorner(p.CFrame, p.Size, face) - faceCorner(cf, size, face)
			local a, b = d:Dot(cf:VectorToWorldSpace(uv[1])) / w, d:Dot(cf:VectorToWorldSpace(uv[2])) / h
			local a1, b1 = a + math.abs(uv[1]:Dot(p.Size)) / w, b + math.abs(uv[2]:Dot(p.Size)) / h
			local du, dv = r.Max.X - r.Min.X, r.Max.Y - r.Min.Y
			showRect(t :: SurfaceGui, Rect.new(r.Min.X + du * a, r.Max.Y - dv * b1, r.Min.X + du * a1, r.Max.Y - dv * b))
		end
	end
end

-- Cutting a skinned model (unskin): each of its unseen cubes that breaks off is cut out of the model's meshes ("Look") with
-- GeometryService, so the model keeps its look round a blocky hole. A model's cuts go one batch at a time (a batch is
-- ~0.3-1 s, off the main thread); what breaks off meanwhile goes in the next. A mesh CSG cannot cut (overlapping boxes:
-- re-made whole in KitFix, see buildSkin) or cuts badly (thin plates) keeps its shape.
local CUTS_AT_ONCE = 16 -- CSG calls running at once, the whole server (they run off the main thread)
local CUT = { CollisionFidelity = Enum.CollisionFidelity.Box, RenderFidelity = Enum.RenderFidelity.Precise, SplitApart = false }
local cutsRunning = 0
local carving: { [Instance]: { { any } } } = {} -- [model] = cuts waiting: { cframe, size }

local function bounds(cf: CFrame, size: Vector3): (Vector3, Vector3)
	local h = size / 2
	local x, y, z = cf.RightVector * h.X, cf.UpVector * h.Y, cf.LookVector * h.Z
	local e = Vector3.new(math.abs(x.X) + math.abs(y.X) + math.abs(z.X), math.abs(x.Y) + math.abs(y.Y) + math.abs(z.Y),
		math.abs(x.Z) + math.abs(y.Z) + math.abs(z.Z))
	return cf.Position - e, cf.Position + e
end

local function snap(v: Vector3): Vector3
	return Vector3.new(math.round(v.X * 100) / 100, math.round(v.Y * 100) / 100, math.round(v.Z * 100) / 100)
end

-- Boxes ({ lo, hi } in the model's space) joined along x, then z, then y wherever they touch or overlap with the same
-- cross-section: a blast's hundreds of bricks make a few dozen tools.
local function join(boxes: { { Vector3 } }): { { Vector3 } }
	for _, axis in { Vector3.xAxis, Vector3.zAxis, Vector3.yAxis } do
		local rest = Vector3.one - axis
		local rows = {}
		for _, b in boxes do
			local key = tostring(b[1] * rest) .. tostring(b[2] * rest)
			rows[key] = rows[key] or {}
			table.insert(rows[key], b)
		end
		boxes = {}
		for _, row in rows do
			table.sort(row, function(a, b)
				return a[1]:Dot(axis) < b[1]:Dot(axis)
			end)
			local open = row[1]
			for i = 2, #row do
				local b = row[i]
				if b[1]:Dot(axis) <= open[2]:Dot(axis) + 0.01 then
					open = { open[1], open[2] * rest + axis * math.max(open[2]:Dot(axis), b[2]:Dot(axis)) }
				else
					table.insert(boxes, open)
					open = b
				end
			end
			table.insert(boxes, open)
		end
	end
	return boxes
end

-- A copy of a kit mesh CSG takes (it refuses some as "non-manifold": the export leaves vertices split, parts that touch
-- sharing an edge, faces the wrong way round, slivers, and one colour's faces of a many-coloured part as open bits). The
-- copy is welded, split into shells where more than two faces meet at an edge, each shell turned one way and outwards, an
-- open bit thickened into a thin closed slab (THIN, inwards). It lives only for the first cut: what CSG makes, CSG cuts.
-- `only`: just these shells (by number). Returns the part and the EditableMesh behind it (destroy both after) and how many
-- shells the mesh has; nil if the mesh cannot be read.
local THIN = 0.03
local function mended(mesh: MeshPart, only: { number }?): (MeshPart?, EditableMesh?, number)
	local read, src = pcall(AssetService.CreateEditableMeshAsync, AssetService, mesh.MeshContent)
	if not read then
		return nil, nil, 0
	end
	local at, ids, pos, n = {}, {}, {}, 0
	for _, v in src:GetVertices() do
		local p = src:GetPosition(v)
		local key = `{math.round(p.X * 1000)},{math.round(p.Y * 1000)},{math.round(p.Z * 1000)}`
		if not ids[key] then
			n += 1
			ids[key], pos[n] = n, p
		end
		at[v] = ids[key]
	end
	local tris = {}
	for _, f in src:GetFaces() do
		local t = src:GetFaceVertices(f)
		local a, b, c = at[t[1]], at[t[2]], at[t[3]]
		if a ~= b and b ~= c and a ~= c then
			table.insert(tris, { a, b, c })
		end
	end
	src:Destroy()
	local function edge(a: number, b: number): number
		return if a < b then a * 1e7 + b else b * 1e7 + a
	end
	local faces = {} -- [edge] = the triangles on it
	for i, t in tris do
		for k = 1, 3 do
			local e = edge(t[k], t[k % 3 + 1])
			faces[e] = faces[e] or {}
			table.insert(faces[e], i)
		end
	end
	-- shells: triangles joined across edges exactly two share, each turned to run the shared edge the other way
	local shellOf, shells = {}, {}
	for start in tris do
		if shellOf[start] then
			continue
		end
		local shell = { start }
		table.insert(shells, shell)
		shellOf[start] = shell
		local stack = { start }
		while #stack > 0 do
			local t = tris[table.remove(stack)]
			for k = 1, 3 do
				local a, b = t[k], t[k % 3 + 1]
				local on = faces[edge(a, b)]
				local j = if #on ~= 2 then nil elseif tris[on[1]] == t then on[2] else on[1]
				if j and not shellOf[j] then
					local u = tris[j]
					for m = 1, 3 do
						if u[m] == a and u[m % 3 + 1] == b then
							u[1], u[2] = u[2], u[1]
							break
						end
					end
					shellOf[j] = shell
					table.insert(shell, j)
					table.insert(stack, j)
				end
			end
		end
	end
	local em = AssetService:CreateEditableMesh()
	local picked: { [number]: boolean }? = if only then {} else nil
	for _, s in only or {} do
		(picked :: any)[s] = true
	end
	for si, shell in shells do
		if picked and not picked[si] then
			continue
		end
		local used, normals = {}, {}
		for _, i in shell do
			local t = tris[i]
			local normal = (pos[t[2]] - pos[t[1]]):Cross(pos[t[3]] - pos[t[1]])
			for k = 1, 3 do
				local e = edge(t[k], t[k % 3 + 1])
				used[e] = (used[e] or 0) + 1
				normals[t[k]] = (normals[t[k]] or Vector3.zero) + normal
			end
		end
		-- its triangles as corners { vertex, back? }: the shell's own, and for an open bit its back and rim
		local out = {}
		for _, i in shell do
			local t = tris[i]
			table.insert(out, { { t[1] }, { t[2] }, { t[3] } })
		end
		local open = 0
		for _, i in shell do
			local t = tris[i]
			for k = 1, 3 do
				local a, b = t[k], t[k % 3 + 1]
				if used[edge(a, b)] == 1 then
					open += 1
					table.insert(out, { { b }, { a }, { a, true } })
					table.insert(out, { { b }, { a, true }, { b, true } })
				end
			end
		end
		if open > 0 then
			for _, i in shell do
				local t = tris[i]
				table.insert(out, { { t[1], true }, { t[3], true }, { t[2], true } })
			end
		end
		-- an open bit also draws in a hair towards its middle: CSG welds points that coincide, and two bits that met at an
		-- edge would meet there again as slabs (more than two faces on an edge)
		local middle = Vector3.zero
		if open > 0 then
			local count = 0
			for v in normals do
				middle += pos[v]
				count += 1
			end
			middle /= count
		end
		local function at(c): Vector3
			local p, n = pos[c[1]], normals[c[1]]
			local d = middle - p
			if open > 0 and d.Magnitude > 0 then
				p += d.Unit * math.min(THIN, d.Magnitude / 2)
			end
			return if c[2] and n.Magnitude > 0 then p - n.Unit * THIN else p
		end
		local volume = 0
		for _, t in out do
			volume += at(t[1]):Dot(at(t[2]):Cross(at(t[3])))
		end
		local made = {}
		local function vertex(c): number
			local key = if c[2] then -c[1] else c[1]
			made[key] = made[key] or em:AddVertex(at(c))
			return made[key]
		end
		for _, t in out do
			if volume < 0 then -- inside out: turned
				em:AddTriangle(vertex(t[1]), vertex(t[3]), vertex(t[2]))
			else
				em:AddTriangle(vertex(t[1]), vertex(t[2]), vertex(t[3]))
			end
		end
	end
	local made, part = pcall(AssetService.CreateMeshPartAsync, AssetService, Content.fromObject(em))
	if not made then
		em:Destroy()
		return nil, nil, #shells
	end
	-- (a part made from an EditableMesh keeps the mesh's own origin, not its middle: a few shells sit where they were)
	part.Size, part.CFrame, part.Anchored = part.MeshSize * mesh.Size / mesh.MeshSize, mesh.CFrame, true
	part.Color, part.Material, part.Transparency, part.CastShadow = mesh.Color, mesh.Material, mesh.Transparency, mesh.CastShadow
	return part, em, #shells
end

-- Kit meshes CSG refused as they are, by MeshId: the shell groups (mended `only`) it took them in, cut as parts of their
-- own; false where even MAX_GROUPS did not do (the kit's shop trim, overlapping boxes: 75), so the mesh stays whole and
-- nothing cuts it.
local MAX_GROUPS = 8
local groupsOf: { [string]: { { number } | false } | false } = {} -- (a group false: all of the mesh)
local OUTLINE = "000000" -- the black inverted-hull outline: inside out on purpose, so CSG never takes it; it goes instead

-- `mesh` (a kit mesh), mended and cut in shell groups: the groups found, or nil. ponytail: the first search for a mesh
-- costs up to ~2 x MAX_GROUPS CSG calls; it is remembered for the server's life.
local function cutInGroups(mesh: MeshPart, tools: { BasePart }, result: { BasePart }): { { number } | false }?
	local known = groupsOf[mesh.MeshId]
	local found: { { number } | false } = {}
	local function cut(only: { number }?): boolean
		local copy, em, count = mended(mesh, only)
		if not (copy and em) then
			return false
		end
		local ok, parts = pcall(GeometryService.SubtractAsync, GeometryService, copy, tools, CUT)
		copy:Destroy()
		em:Destroy()
		if ok then
			table.move(parts, 1, #parts, #result + 1, result)
			table.insert(found, only or false)
			return true
		end
		local all = only or {}
		if not only then
			for s = 1, count do
				all[s] = s
			end
		end
		if known or #all < 2 or #found + 2 > MAX_GROUPS then
			return false
		end
		local half = #all // 2
		return cut(table.move(all, 1, half, 1, {})) and cut(table.move(all, half + 1, #all, 1, {}))
	end
	if known then
		for _, only in known do
			if not cut(only or nil) then
				return nil
			end
		end
		return known
	end
	return if cut(nil) then found else nil
end

-- A kit mesh still whole in a cut model: the engine culls a mesh made in game (CSG) inside an uploaded mesh, seen from
-- close by (the shop's trim and brick lines hid its cut walls). A hair of transparency makes it no occluder; "Was" keeps
-- its own for the cut parts made of it later.
local function keepWhole(mesh: BasePart)
	if mesh:GetAttribute("Was") == nil then
		mesh:SetAttribute("Was", mesh.Transparency)
		mesh.Transparency = math.max(mesh.Transparency, 0.02)
	end
end

-- Thinner than this a mesh stays whole: CSG shades a thin plate (shutters, posters) near black.
local THIN_PLATE = 0.25
-- How much wider a mesh's cut is per smaller mesh in its model ("Layer", buildSkin). ponytail: linear in the rank, so a
-- 20-mesh model's biggest mesh is cut ~0.2 studs wider each side; rank only overlapping meshes if that ever shows.
local LAYER_GAP = 0.02

-- A thin kit mesh's plates (shutters, brick lines) as boxes { centre, size } in mesh space, by MeshId; false where one is
-- not an upright box (every corner on its box's edges), e.g. a tilted awning strip: that mesh stays whole.
local platesOf: { [string]: { { Vector3 } } | false } = {}
local function plates(mesh: MeshPart): { { Vector3 } } | false
	local known = platesOf[mesh.MeshId]
	if known ~= nil then
		return known
	end
	platesOf[mesh.MeshId] = false
	local read, em = pcall(AssetService.CreateEditableMeshAsync, AssetService, mesh.MeshContent)
	if not read then
		return false
	end
	-- welded points joined by triangles (union-find), one shell a plate
	local key, root, pos = {}, {}, {}
	local function find(a: number): number
		while root[a] ~= a do
			root[a] = root[root[a]]
			a = root[a]
		end
		return a
	end
	local at = {}
	for _, v in em:GetVertices() do
		local p = em:GetPosition(v)
		local k = `{math.round(p.X * 1000)},{math.round(p.Y * 1000)},{math.round(p.Z * 1000)}`
		if not key[k] then
			local n = #pos + 1
			key[k], pos[n], root[n] = n, p, n
		end
		at[v] = key[k]
	end
	for _, f in em:GetFaces() do
		local t = em:GetFaceVertices(f)
		local a = find(at[t[1]])
		for i = 2, 3 do
			local b = find(at[t[i]])
			if a ~= b then
				root[b] = a
			end
		end
	end
	em:Destroy()
	local box = {}
	for i, p in pos do
		local r = find(i)
		local b = box[r] or { p, p }
		box[r] = { b[1]:Min(p), b[2]:Max(p) }
	end
	local TOL = 0.12 -- the kit's bevels are under this
	for i, p in pos do
		local b = box[find(i)]
		local lo, hi = p - b[1], b[2] - p
		if math.min(lo.X, hi.X) > TOL or math.min(lo.Y, hi.Y) > TOL or math.min(lo.Z, hi.Z) > TOL then
			return false
		end
	end
	local list = {}
	for _, b in box do
		table.insert(list, { (b[1] + b[2]) / 2, b[2] - b[1] })
	end
	platesOf[mesh.MeshId] = list
	return list
end

-- Cut `tools` out of `mesh`, in its place in `look`. A kit mesh CSG refuses goes through cutInGroups.
local function cutMesh(mesh: BasePart, tools: { BasePart }, look: Instance)
	if mesh.Name == OUTLINE then
		mesh:Destroy() -- left whole it would stand round the hole as a black ghost of what went
		return
	end
	local id = if mesh:IsA("MeshPart") and not mesh:GetAttribute("Cut") then mesh.MeshId else nil -- a kit mesh, uncut
	if id and math.min(mesh.Size.X, mesh.Size.Y, mesh.Size.Z) < THIN_PLATE then
		-- CSG shades a thin mesh black, but not a plain block: the plates become blocks, and those the tools reach are cut
		local list = plates(mesh :: MeshPart)
		if not list or mesh.Parent ~= look then
			return -- stays whole
		end
		local scale = mesh.Size / (mesh :: MeshPart).MeshSize
		local left = 0
		for _, b in list do
			local part = Instance.new("Part")
			part.Size, part.CFrame = b[2] * scale, mesh.CFrame * CFrame.new(b[1] * scale)
			part.Anchored, part.CanCollide, part.CanQuery, part.CanTouch = true, false, false, false
			part.Color, part.Material, part.CastShadow = mesh.Color, mesh.Material, mesh.CastShadow
			part.Transparency = mesh:GetAttribute("Was") or mesh.Transparency
			part.TopSurface, part.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
			part.Name = mesh.Name
			part:SetAttribute("Layer", mesh:GetAttribute("Layer"))
			part.Parent = look
			local lo, hi = bounds(part.CFrame, part.Size)
			local mine = {}
			for _, t in tools do
				local tlo, thi = bounds(t.CFrame, t.Size)
				if tlo.X <= hi.X and thi.X >= lo.X and tlo.Y <= hi.Y and thi.Y >= lo.Y and tlo.Z <= hi.Z and thi.Z >= lo.Z then
					table.insert(mine, t)
				end
			end
			if #mine > 0 then
				left += 1
				task.spawn(function()
					cutMesh(part, mine, look)
					left -= 1
				end)
			end
		end
		mesh:Destroy()
		while left > 0 do
			task.wait()
		end
		return
	end
	if id and groupsOf[id] == false then
		return -- stays whole
	end
	while cutsRunning >= CUTS_AT_ONCE do
		task.wait()
	end
	cutsRunning += 1
	local ok, result = false, {}
	if not (id and groupsOf[id]) then
		ok, result = pcall(GeometryService.SubtractAsync, GeometryService, mesh, tools, CUT)
	end
	if not ok and id then
		result = {}
		local groups = cutInGroups(mesh :: MeshPart, tools, result)
		ok = groups ~= nil
		if groupsOf[id] == nil then
			groupsOf[id] = groups or false
		end
	end
	cutsRunning -= 1
	if not ok or mesh.Parent ~= look or not look.Parent then -- (mended or fallen meanwhile)
		for _, p in result do
			p:Destroy()
		end
		return
	end
	for _, p in result do
		p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch = true, false, false, false
		p.Color, p.Material, p.CastShadow = mesh.Color, mesh.Material, mesh.CastShadow
		p.Transparency = mesh:GetAttribute("Was") or mesh.Transparency
		p.Name = mesh.Name
		p:SetAttribute("Cut", true)
		p:SetAttribute("Layer", mesh:GetAttribute("Layer"))
		p.Parent = look
	end
	mesh:Destroy()
end

-- CSG's first cut of a mesh asset takes ~0.3 s (it loads the asset), later ones ~10-60 ms: each kit mesh is cut once in
-- the background when its first model is built, so the first hit's hole is not late (and refused ones are mended then).
local warmed: { [string]: boolean } = {}
local function warm(mesh: BasePart)
	local id = mesh:IsA("MeshPart") and (mesh :: MeshPart).MeshId
	if not id or warmed[id] then
		return
	end
	warmed[id] = true
	local copy, aside, tool = mesh:Clone(), Instance.new("Folder"), Instance.new("Part")
	copy.Parent = aside -- (aside is in no place: cutMesh drops what it makes)
	tool.Size, tool.CFrame = Vector3.one, mesh.CFrame * CFrame.new(mesh.Size / 2)
	task.spawn(function()
		while cutsRunning >= CUTS_AT_ONCE / 2 do -- the other half stays free for hits
			task.wait()
		end
		cutMesh(copy, { tool }, aside)
		aside:Destroy()
		tool:Destroy()
	end)
end

-- Cut the box `cf`, `size` out of the look of `model` (a no-op for anything else).
local function carve(model: Instance?, cf: CFrame, size: Vector3)
	local look = model and model:IsA("Model") and model:FindFirstChild("Look")
	if not look then
		return
	end
	local m = model :: Model
	local queue = carving[m]
	if queue then
		table.insert(queue, { cf, size })
		return
	end
	queue = { { cf, size } }
	carving[m] = queue
	task.defer(function()
		local origin = m:GetAttribute("Origin") :: CFrame
		while #queue > 0 and m.Parent and look.Parent == m do
			local boxes = {}
			for _, c in queue do
				local at = origin:ToObjectSpace(c[1])
				local lo, hi = bounds(at, c[2])
				table.insert(boxes, { snap(lo), snap(hi) })
			end
			table.clear(queue)
			local cubes = {}
			for _, b in join(boxes) do
				local cf, size = origin * CFrame.new((b[1] + b[2]) / 2), b[2] - b[1] + Vector3.one * 0.02 -- a hair over: no faces left flush with the mesh's
				local lo, hi = bounds(cf, size)
				table.insert(cubes, { cf, size, lo, hi })
			end
			local left = 0
			local meshes = look:GetChildren()
			table.sort(meshes, function(a: any, b: any) -- the biggest first: its hole shows first
				return (a:GetAttribute("Layer") or 0) > (b:GetAttribute("Layer") or 0)
			end)
			for _, mesh in meshes do
				if not mesh:IsA("BasePart") then
					continue
				end
				local lo, hi = bounds(mesh.CFrame, mesh.Size)
				local grow = Vector3.one * LAYER_GAP * (mesh:GetAttribute("Layer") or 0)
				local mine = {}
				for _, c in cubes do
					if c[3].X <= hi.X and c[4].X >= lo.X and c[3].Y <= hi.Y and c[4].Y >= lo.Y and c[3].Z <= hi.Z and c[4].Z >= lo.Z then
						local tool = Instance.new("Part")
						tool.Size, tool.CFrame = c[2] + grow, c[1]
						tool.Color, tool.Material = mesh.Color, mesh.Material -- the faces a cut makes take the tool's
						table.insert(mine, tool)
					end
				end
				if #mine > 0 then
					left += 1
					task.spawn(function()
						cutMesh(mesh, mine, look)
						for _, tool in mine do
							tool:Destroy()
						end
						left -= 1
					end)
				end
			end
			while left > 0 do
				task.wait()
			end
			for _, mesh in look:GetChildren() do
				if mesh:IsA("BasePart") and not mesh:GetAttribute("Cut") then
					keepWhole(mesh)
				end
			end
		end
		carving[m] = nil
	end)
end

-- Split every whole block/tile among `hits` into its pieces and return what the hit breaks: the
-- untouched parts of `hits` plus the pieces in reach. Only the pieces that stay or fly are made:
--  * `reach(cf, size, floor)`: a piece there is broken by the hit.
--  * floor pieces in reach lose their top FLOOR_DIG (gone once nothing is left): the tile comes back
--    whole REGEN later, in place of its pieces; a tile wholly in reach (`inside`) is not split at all,
--    just dug as one. Its pieces ("Dug") are never split again, a later hit digs them in place.
--  * of the structure pieces in reach only MAX_FLYING per hit are made (and fly); the rest just go,
--    MAX_DEBRIS would sweep them at once anyway. Making them all stalled the server ~200 ms a blast.
-- `standing`: leave the floor whole.
-- A structure block is not cut into all its pieces: it is halved along its longest side, again and again,
-- only where the hit reaches, so a 90-stud wall turns into a few big blocks plus the bricks round the
-- hole (all of it at once would be tens of thousands of parts). The big blocks keep their "Piece" and
-- split the same way when a later hit reaches them.
-- `swallow(cf, size)` (optional, the sweep): that box goes whole. It is not split (no pieces left to
-- clone and relink, only to be cut again by the next sweep 0.2 s later): a few random bricks of it fly.
local function shatter(hits: { BasePart }, standing: boolean?, inside: (BasePart) -> boolean, reach: (CFrame, Vector3, boolean) -> boolean, flyCap: number?, swallow: ((CFrame, Vector3) -> boolean)?): { BasePart }
	local out, plans, flying = {}, {}, 0
	for _, whole in hits do
		local piece, parent = whole:GetAttribute("Piece"), whole.Parent
		local floor = parent ~= nil and isFloor(whole)
		if not parent or (floor and standing) or not (piece or floor) then
			table.insert(out, whole)
			continue
		end
		if floor and whole:GetAttribute("Dug") then -- a piece of a tile already hit: dig it in place
			if reach(whole.CFrame, whole.Size, true) then
				local height = whole.Size.Y - FLOOR_DIG
				if height <= 0.05 then
					whole.Parent = nil -- the tile's own REGEN destroys it
				else
					local cf, size = whole.CFrame, whole.Size
					whole.Size = Vector3.new(whole.Size.X, height, whole.Size.Z)
					whole.CFrame *= CFrame.new(0, -FLOOR_DIG / 2, 0)
					retexture(whole, cf, size)
				end
				table.insert(out, whole)
			end
			continue
		end
		local n = piece and Vector3.new(math.round(whole.Size.X / piece.X), math.round(whole.Size.Y / piece.Y), math.round(whole.Size.Z / piece.Z)) or Vector3.one
		local unit = whole.Size / n
		local cells = {} -- { cframe, hit, size, pieces in it }
		if floor and (not piece or inside(whole)) then
			if not reach(whole.CFrame, whole.Size, true) then
				continue
			end
			table.insert(cells, { whole.CFrame, true, whole.Size, Vector3.one })
		elseif floor then
			for x = 1, n.X do
				for y = 1, n.Y do
					for z = 1, n.Z do
						local cf = whole.CFrame * CFrame.new((Vector3.new(x, y, z) - (n + Vector3.one) / 2) * unit)
						table.insert(cells, { cf, reach(cf, unit, true), unit, Vector3.one })
					end
				end
			end
		elseif not reach(whole.CFrame, whole.Size, false) then
			continue -- its bounding box was in range, the block itself is not
		else
			local function split(cf: CFrame, count: Vector3)
				local size = count * unit
				local total = count.X * count.Y * count.Z
				if swallow and total > 1 and swallow(cf, size) then
					table.insert(cells, { cf, true, size, count, true }) -- [5]: goes whole, bricks picked below
					flying += total
					return
				end
				local hit = reach(cf, size, false)
				if not hit or total == 1 then
					table.insert(cells, { cf, hit, size, count })
					flying += hit and 1 or 0
					return
				end
				local axis = if count.X >= count.Y and count.X >= count.Z then Vector3.xAxis elseif count.Y >= count.Z then Vector3.yAxis else Vector3.zAxis
				local along = count:Dot(axis)
				local a = math.floor(along / 2)
				local b = along - a
				local step = unit:Dot(axis)
				split(cf * CFrame.new(-axis * b * step / 2), count - axis * b)
				split(cf * CFrame.new(axis * a * step / 2), count - axis * a)
			end
			split(whole.CFrame, n)
		end
		table.insert(plans, { whole, parent, floor, cells })
	end
	local keep = math.min(1, (flyCap or MAX_FLYING) / math.max(flying, 1))
	for _, plan in plans do
		local whole, parent, floor, cells = table.unpack(plan)
		local piece = whole:GetAttribute("Piece")
		local ghost = whole:GetAttribute("Ghost") ~= nil -- a skinned model's unseen cube: what goes is cut out of its look
		local stay = {}
		local list = {}
		for _, c in cells do
			if not c[5] then
				table.insert(list, c)
				continue
			end
			if ghost then
				carve(parent, c[1], c[3])
			end
			-- swallowed whole: as many of its bricks as `keep` lets fly, from random spots in it
			local count = c[4]
			local unit = c[3] / count
			local total = count.X * count.Y * count.Z
			local picked = {}
			for _ = 1, math.floor(total * keep + math.random()) do
				local x, y, z = math.random(count.X), math.random(count.Y), math.random(count.Z)
				local key = x + (y - 1) * count.X + (z - 1) * count.X * count.Y
				if not picked[key] then
					picked[key] = true
					local cf = c[1] * CFrame.new((Vector3.new(x, y, z) - (count + Vector3.one) / 2) * unit)
					table.insert(list, { cf, true, unit, Vector3.one, false, true }) -- [6]: already picked to fly
				end
			end
		end
		for _, c in list do
			local size = c[3]
			if c[2] and floor then
				size -= Vector3.new(0, FLOOR_DIG, 0)
				if size.Y <= 0.05 then
					continue
				end
			elseif c[2] and not c[6] and math.random() >= keep then
				if ghost then
					carve(parent, c[1], c[3]) -- (one that flies is cut when it is knocked out)
				end
				continue
			end
			local p = whole:Clone() -- keeps colour, material, surfaces, shadow
			for _, child in p:GetChildren() do
				if not child:IsA("Texture") and not child:GetAttribute("UV") then
					child:Destroy() -- a sign's text is the whole block's, not every piece's (a screen's light too)
				end
			end
			local count = c[4]
			p:SetAttribute("Piece", if count.X * count.Y * count.Z > 1 then piece else nil)
			p:SetAttribute("Dug", floor or nil)
			p.Size = size
			p.CFrame = c[1] * CFrame.new(0, (size.Y - c[3].Y) / 2, 0) -- a dug floor piece keeps its bottom
			retexture(p, whole.CFrame, whole.Size) -- its share of the block's textures, where they were
			p.Parent = parent
			if c[2] then
				table.insert(out, p)
			end
			if floor or not c[2] then
				table.insert(stay, p) -- floor: all of it goes when the tile comes back
			end
		end
		whole.Parent = nil
		if floor then
			later(REGEN, function()
				for _, p in stay do
					p:Destroy()
				end
				whole.Parent = parent
			end)
		elseif parent == built then
			whole:Destroy() -- its pieces that stay just stay: nothing settles built blocks
		else
			-- link only the pieces that stay: to each other and to what the block touched (relinking
			-- the whole structure is ~100 ms once it is full of small bricks)
			local origin = parent:GetAttribute("Origin") or CFrame.identity
			local around = neighbours[whole] or {}
			for _, p in stay do
				neighbours[p] = {}
				grounded[p] = origin:PointToObjectSpace(p.Position).Y - p.Size.Y / 2 < 0.1 or nil
			end
			for i, p in stay do
				for j = i + 1, #stay do
					pair(p, stay[j], origin:VectorToObjectSpace(p.Position - stay[j].Position))
				end
				for _, nb in around do
					if nb.Parent == parent then
						pair(p, nb, origin:VectorToObjectSpace(p.Position - nb.Position))
					end
				end
			end
			unlink(whole)
			whole:Destroy()
		end
	end
	return out
end

-- Skins: a kind can stand as a Blender model instead of its bricks: the model plus invisible boxes to
-- bump into and stand on, until a hit reaches it. Then the boxes give way to the model's own cubes, unseen behind
-- the model, and from there it breaks, settles and mends like any structure: a cube that breaks off shows and flies,
-- and is cut out of the model (carve), which keeps its look round the hole. Built again, it is whole again. A place
-- without the kit gets the kind's old bricks (KINDS) instead. Three kits: ReplicatedStorage.ArmyKit
-- (assets/army: the vehicles, cubes in CarVoxels), ReplicatedStorage.ArenaKit (assets/arena: Clash
-- Park's props and the boss lairs, cubes and boxes in ArenaVoxels) and ReplicatedStorage.Arena2Kit (assets/arena2: the
-- rebuilt Arena's signs, gantry, huts..., Arena2Voxels; its terrain pieces do not break, see ArenaGround).
-- Map.SKINS[kind] = { kit = "ArenaKit"? (default ArmyKit), pieces = { kit piece, ... }, paint = Color3?
--   (the stand-in PAINT colour), material = Enum.Material? (its bricks; default SmoothPlastic),
--   boxes = { { CFrame, Vector3 }, ... } }
local SKINS = {}
Map.SKINS = SKINS
local VOXELS = {
	ArmyKit = require(script.Parent.CarVoxels), ArenaKit = require(script.Parent.ArenaVoxels), Arena2Kit = require(script.Parent.Arena2Voxels),
}
local PAINT = "FE01FE"

local function skinned(kind: string)
	local skin = SKINS[kind]
	local name = skin and skin.kit or "ArmyKit"
	local kit = skin and game:GetService("ReplicatedStorage"):FindFirstChild(name)
	local voxels = VOXELS[name]
	if not kit then
		return nil, nil, nil
	end
	for _, piece in skin.pieces do
		if not kit:FindFirstChild(piece) or not voxels[piece] then
			return nil, nil, nil
		end
	end
	return skin, kit, voxels
end

-- An arena kit piece as a kind: its boxes from ArenaVoxels, its bricks without the kit those of
-- `fallback` (a kind of KINDS).
local function arenaSkin(kind: string, piece: string, fallback: string, paint: Color3?, material: Enum.Material?, kitName: string?)
	local from = kitName or "ArenaKit"
	local b = VOXELS[from][piece].boxes
	local list = {}
	for i = 1, #b, 6 do
		table.insert(list, { CFrame.new(b[i], b[i + 1], b[i + 2]), Vector3.new(b[i + 3], b[i + 4], b[i + 5]) })
	end
	SKINS[kind] = { kit = from, pieces = { piece }, paint = paint, material = material, boxes = list }
	KINDS[kind] = KINDS[kind] or KINDS[fallback]
end
Map.arenaSkin = arenaSkin

-- The room a whole structure takes ("Room", "RoomSize"), and waiting until no vehicle stands in it: one coming back
-- round a parked tank threw it on the roof.
-- What nobody bumps into, though it is hit and breaks like anything else: fences, lamps, benches, signs (true), and a
-- tree's crown ("leaves"). Its bricks collide once they are knocked loose (knock).
local SOFT: { [string]: any } = {
	Tree = "leaves", Pine = "leaves", OakA = "leaves", OakB = "leaves", OakC = "leaves", ParkPine = "leaves",
	Fence = true, Bench = true, Lamp = true, Post = true, RoadLamp = true, BaseFence = true, BaseFenceShort = true,
}
Map.SOFT = SOFT
local function soften(kind: string, origin: CFrame, p: BasePart)
	local soft = SOFT[kind]
	if soft == "leaves" then
		local at = origin:PointToObjectSpace(p.Position)
		soft = p.Material == Enum.Material.Grass or Vector2.new(at.X, at.Z).Magnitude > 2.6 -- all but the trunk
	end
	if soft then
		p.CanCollide = false
	end
end
local function roomOf(model: Model, origin: CFrame, pieces: { BasePart })
	local lo, hi = Vector3.one * math.huge, Vector3.one * -math.huge
	for _, p in pieces do
		local at = origin:PointToObjectSpace(p.Position)
		lo, hi = lo:Min(at - p.Size / 2), hi:Max(at + p.Size / 2)
	end
	model:SetAttribute("Room", origin * CFrame.new((lo + hi) / 2))
	model:SetAttribute("RoomSize", (hi - lo - Vector3.one):Max(Vector3.one)) -- what only touches it does not count
end
local cars = OverlapParams.new()
cars.FilterType = Enum.RaycastFilterType.Include
local function vehicleIn(model: Model): boolean
	cars.FilterDescendantsInstances = CollectionService:GetTagged("Car")
	local at = model:GetAttribute("Room") :: CFrame?
	return at ~= nil and #workspace:GetPartBoundsInBox(at, model:GetAttribute("RoomSize") :: Vector3, cars) > 0
end

local function buildSkin(kind: string, origin: CFrame, skin, kit: Instance, Voxels, zone: Instance)
	local model = Instance.new("Model")
	model.Name = kind
	-- the meshes in a folder of their own: bricks (bulk, settle, knock) are the model's own parts, and only they are hit
	local look = Instance.new("Folder")
	look.Name = "Look"
	-- ReplicatedStorage.KitFix[piece][colour]: a kit mesh re-made so CSG cuts it (assets/arena/union_colour.py: the
	-- shop's trim), beside the old one, which live/ still uses (the place file is shared)
	local fixes = game:GetService("ReplicatedStorage"):FindFirstChild("KitFix")
	for _, piece in skin.pieces do
		local fix = fixes and fixes:FindFirstChild(piece)
		for _, mesh in kit[piece]:GetChildren() do
			local p = (fix and fix:FindFirstChild(mesh.Name) or mesh):Clone() :: BasePart
			p.Anchored, p.CanQuery, p.CanTouch = true, false, false
			p.CFrame = origin * (p:GetAttribute("Place") or CFrame.identity)
			if p.Name == PAINT and skin.paint then
				p.Color = skin.paint
			end
			warm(p)
			p.Parent = look
		end
	end
	-- meshes that overlap (a wall and its bricks, a frame and its door) are cut by the same cubes, and their cut faces
	-- would fall in one plane and flicker: "Layer" (how many meshes are smaller) makes carve cut a bigger one deeper
	local meshes = look:GetChildren()
	table.sort(meshes, function(a: any, b: any)
		return a.Size.X * a.Size.Y * a.Size.Z < b.Size.X * b.Size.Y * b.Size.Z
	end)
	for i, p in meshes do
		p:SetAttribute("Layer", i - 1)
	end
	look.Parent = model
	local boxes = {}
	for _, b in skin.boxes do
		local box = Instance.new("Part")
		box.Name = "SkinBox"
		box.Anchored, box.Transparency, box.CastShadow = true, 1, false
		box.Size, box.CFrame = b[2], origin * b[1]
		box:SetAttribute("SkinBox", true)
		soften(kind, origin, box)
		box.Parent = model
		table.insert(boxes, box)
	end
	model:SetAttribute("Origin", origin)
	model:SetAttribute("Total", bulk(boxes))
	model:SetAttribute("Skinned", true)
	roomOf(model, origin, boxes)
	model.Parent = zone
end

-- A skinned structure a hit reached: its boxes give way to its cubes, joined up like bricks. The cubes stay unseen
-- ("Ghost": the transparency they show with) behind the meshes, which keep the model's look; a cube shows once it is
-- knocked out, and what goes is cut out of the meshes (carve).
local function unskin(model: Model)
	local skin, kit, Voxels = skinned(model.Name)
	if not (skin and kit and model:GetAttribute("Skinned")) then
		return
	end
	model:SetAttribute("Skinned", nil)
	local origin = model:GetAttribute("Origin")
	local look = model:FindFirstChild("Look")
	local bricks, taken = {}, {}
	for _, piece in skin.pieces do
		local data, swatches = Voxels[piece], kit[piece]
		local size, oy, cells = data.size or Voxels.size, data.oy or 0, data.cells
		for i = 1, #cells, 4 do
			local at = Vector3.new(cells[i] * size, cells[i + 1] * size + oy, cells[i + 2] * size)
			local key = slot(CFrame.identity, at)
			if taken[key] then
				continue -- two pieces meet here (the taxi sign on the roof)
			end
			taken[key] = true
			local hex = data.colours[cells[i + 3]]
			local swatch = swatches:FindFirstChild(hex) :: BasePart?
			local neon = swatch and swatch.Material == Enum.Material.Neon
			local cube = block(Vector3.one * size, Vector3.zero, if hex == PAINT and skin.paint then skin.paint else Color3.fromHex(hex),
				if neon then Enum.Material.Neon else skin.material or Enum.Material.SmoothPlastic, nil)
			cube.CFrame = origin * CFrame.new(at)
			cube.Transparency = if look then 1 else (if swatch then swatch.Transparency else 0)
			cube:SetAttribute("Ghost", if look then (if swatch then swatch.Transparency else 0) else nil)
			soften(model.Name, origin, cube)
			if size > BRICK then
				cube:SetAttribute("Piece", Vector3.one * BRICK)
			end
			table.insert(bricks, cube)
		end
	end
	link(bricks, origin)
	for _, child in model:GetChildren() do
		if child ~= look then
			child:Destroy()
		end
	end
	for _, cube in bricks do
		cube.Parent = model
	end
	model:SetAttribute("Total", bulk(bricks))
end

-- Kinds put back whole and at once instead of sliding in layer by layer: big pieces people stand on
-- (Map.build's landmarks), where a roof going see-through under someone would drop them through it.
local INSTANT = {}

-- `keep` (a repair): bricks in these slots are still standing, so they are put straight back and
-- only the rest slide in. `zone`: the folder it goes in (default: Map.into's).
local function buildStructure(kind: string, origin: CFrame, layered: boolean?, keep: { [string]: boolean }?, zone: Instance?)
	local into = zone or here
	local skin, kit, voxels = skinned(kind)
	if skin and kit then -- a skin always comes back whole (a repair too)
		buildSkin(kind, origin, skin, kit, voxels, into)
		return
	end
	local model = Instance.new("Model")
	model.Name = kind
	local bricks = {}
	layered = layered and not INSTANT[kind] and not Map.resetting -- (Map.reset: all of it back at once)
	-- add(x, y, z, color, material, size?): a cube of `size` (default CUBE) on the cube grid.
	-- add(cframe, size, color, material): a box of any Vector3 size, placed in origin space. Returns the part.
	-- The second argument, a Random seeded by where the structure stands: the same spot always builds the
	-- same shape (a repair finds its bricks by slot), two trees elsewhere come out different.
	local seed = math.round(origin.X) * 7919 + math.round(origin.Z) * 104729
	KINDS[kind](function(x, y, z, color, material, size)
		local cube
		if typeof(x) == "CFrame" then
			local box: Vector3 = y
			cube = block(box, Vector3.zero, z, color, nil)
			cube.CFrame = origin * x
			local n = Vector3.new(math.max(1, math.round(box.X / BRICK)), math.max(1, math.round(box.Y / BRICK)), math.max(1, math.round(box.Z / BRICK)))
			if n.X * n.Y * n.Z > 1 then
				cube:SetAttribute("Piece", box / n)
			end
		else
			size = size or CUBE
			-- one part per block; a hit splits it into BRICK-sized bricks (shatter) so it still breaks small
			cube = block(Vector3.one * size, Vector3.zero, color, material, nil)
			cube.CFrame = origin * CFrame.new(x * CUBE, y * CUBE + size / 2, z * CUBE)
			local n = math.round(size / BRICK)
			if n > 1 then
				cube:SetAttribute("Piece", Vector3.one * (size / n))
			end
		end
		soften(kind, origin, cube)
		table.insert(bricks, cube)
		return cube
	end, Random.new(seed))
	model:SetAttribute("Origin", origin)
	model:SetAttribute("Total", bulk(bricks))
	link(bricks, origin)
	roomOf(model, origin, bricks)
	model.Parent = into
	if not layered then
		for _, cube in bricks do
			cube.Parent = model
		end
		return
	end
	-- rebuild from the ground up: each layer slides in from the side, as a wave along the structure
	model:SetAttribute("Rebuilding", true)
	if keep then
		local missing = {}
		for _, cube in bricks do
			if keep[slot(origin, cube.Position)] then
				cube.Parent = model
			else
				table.insert(missing, cube)
			end
		end
		bricks = missing
	end
	local layers, lowX = {}, math.huge
	for _, cube in bricks do
		local at = origin:PointToObjectSpace(cube.Position)
		lowX = math.min(lowX, at.X)
		table.insert(layers, math.round(at.Y * 10))
	end
	local ys = {}
	for _, y in layers do
		ys[y] = true
	end
	local order = {}
	for y in ys do
		table.insert(order, y)
	end
	table.sort(order)
	local rank = {}
	for i, y in order do
		rank[y] = i - 1
	end
	local last = 0
	for i, cube in bricks do
		local target, solid = cube.CFrame, cube.CanCollide
		local delay = rank[layers[i]] * LAYER_DELAY + (origin:PointToObjectSpace(cube.Position).X - lowX) * WAVE
		last = math.max(last, delay)
		cube.CFrame = target - origin.RightVector * SLIDE
		cube.Transparency = 1
		cube.CanCollide, cube.CanQuery = false, false -- not hit or in the way while still sliding
		cube.Parent = model
		local tween = TweenService:Create(cube, TweenInfo.new(0.35, Enum.EasingStyle.Back, Enum.EasingDirection.Out, 0, false, delay), { CFrame = target, Transparency = 0 })
		tween.Completed:Once(function()
			cube.CanCollide, cube.CanQuery = solid, true
		end)
		tween:Play()
	end
	task.delay(last + 0.4, model.SetAttribute, model, "Rebuilding", nil)
end
Map.structure = buildStructure

-- A breakable floor/deck tile: blasts hide it, it comes back after REGEN.
-- `piece`: split into columns this size when hit (a big tile that still breaks small).
function Map.tile(size: Vector3, position: Vector3, color: Color3, material: Enum.Material, piece: Vector3?)
	local p = block(size, position, color, material, folder)
	p:SetAttribute("Piece", piece)
	return p
end

-- Knock one brick out of its structure: only what the hit reaches breaks off.
Map.broken = 0 -- bricks knocked out since the server started (server/Disasters counts a disaster's)
local flyLeft: number? = nil -- set by Map.sweep: how many more knocked bricks may fly; past it they just go
local function knock(cube: BasePart, from: Vector3, power: number)
	Map.broken += 1
	local offset = cube.Position - from
	local ghost = cube:GetAttribute("Ghost")
	if ghost then -- out of a skinned model (unskin): it shows, and leaves its hole in the model
		cube:SetAttribute("Ghost", nil)
		cube.Transparency = ghost
		carve(cube.Parent, cube.CFrame, cube.Size)
	end
	unlink(cube)
	if flyLeft then
		if flyLeft <= 0 then
			cube:Destroy()
			return
		end
		flyLeft -= 1
	end
	cube.Parent = workspace -- out of the structure (and out of later blasts)
	cube.CollisionGroup = "Debris"
	cube.CanCollide = true -- (a crown's leaves, a fence: soft while they stand)
	cube.Anchored = false
	track(cube)
	local out = offset.Magnitude > 0.1 and offset.Unit or Vector3.yAxis
	cube.AssemblyLinearVelocity = out * power * math.clamp(1.2 - offset.Magnitude / 24, 0.2, 1)
	cube.AssemblyAngularVelocity = Vector3.new(math.random(-6, 6), math.random(-6, 6), math.random(-6, 6))
	Debris:AddItem(cube, LOOSE_LIFE)
end
Map.knock = knock -- the cars' cubes fly off the same way (server/PoliceCar)

-- Once 90% of a structure is gone the rest falls and it rebuilds REGEN later, bottom up.
local function damaged(model: Model)
	if not isStructure(model) or model:GetAttribute("Rebuilding") then
		return
	end
	local zone = model.Parent :: Instance
	local left = model:GetChildren()
	if bulk(left) > (model:GetAttribute("Total") or 0) * REBUILD_AT then
		return
	end
	model.Parent = nil
	for _, cube in left do
		if cube:IsA("BasePart") then
			knock(cube, cube.Position + Vector3.yAxis, 5)
		end
	end
	later(REGEN, function()
		while vehicleIn(model) do
			task.wait(1)
		end
		discard(model)
		if model:GetAttribute("Origin") then
			buildStructure(model.Name, model:GetAttribute("Origin"), true, nil, zone)
		end
	end)
end

-- Gravity: bricks no longer joined to the ground through touching bricks drop, and count as destroyed.
local function settle(model: Model)
	local held, stack = {}, {}
	for _, b in model:GetChildren() do
		if grounded[b] then
			held[b] = true
			table.insert(stack, b)
		end
	end
	while #stack > 0 do
		for _, n in neighbours[table.remove(stack)] or {} do
			if not held[n] and n.Parent == model then
				held[n] = true
				table.insert(stack, n)
			end
		end
	end
	for _, b in model:GetChildren() do
		if not held[b] and b:IsA("BasePart") then
			knock(b, b.Position, 0)
		end
	end
end

-- Break sound by material; anything not listed (slate, cobble, marble, concrete, grass...) sounds like stone.
local BREAK_SOUND = {
	[Enum.Material.Brick] = Sfx.BRICK,
	[Enum.Material.Wood] = Sfx.WOOD,
	[Enum.Material.WoodPlanks] = Sfx.WOOD,
	[Enum.Material.Metal] = Sfx.METAL,
	[Enum.Material.DiamondPlate] = Sfx.METAL,
	[Enum.Material.CorrodedMetal] = Sfx.METAL,
	[Enum.Material.Foil] = Sfx.METAL,
}

-- One sound per material among the broken cubes, at the hit.
local function breakSounds(cubes: { BasePart }, at: Vector3)
	local played = {}
	for _, cube in cubes do
		local id = BREAK_SOUND[cube.Material] or Sfx.STONE
		if not played[id] then
			played[id] = true
			Sfx.play(id, at)
		end
	end
end

-- Put back what is missing from a structure that is still standing (the bricks left stay as they are).
local function repair(model: Model)
	local origin = model:GetAttribute("Origin")
	local keep = {}
	for _, b in model:GetChildren() do
		if b:IsA("BasePart") then
			keep[slot(origin, b.Position)] = true
		end
	end
	buildStructure(model.Name, origin, true, keep, model.Parent)
	discard(model) -- same frame as the new one appears: the bricks that stayed never blink
end

-- The whole map as the server built it, now (server/MapReset, R held): every tile and fallen structure owed
-- comes back, every damaged one is mended, the loose bricks go. Whole at once, no sliding in.
Map.resetting = false
function Map.reset()
	Map.resetting = true
	for once in table.clone(owed) do
		task.spawn(once) -- (a fallen structure waits there while a car is still in its room)
	end
	for zone in zones do
		for _, model in zone:GetChildren() do
			if model:IsA("Model") and model:GetAttribute("Origin") and not model:GetAttribute("Rebuilding")
				and bulk(model:GetChildren()) < (model:GetAttribute("Total") or 0) - 1 then
				repair(model)
			end
		end
	end
	Map.resetting = false
	for _, p in table.clone(loose) do
		p:Destroy()
	end
end

-- Each hit restarts the structure's clock; IDLE_REPAIR after the last one it mends itself.
local lastHit = setmetatable({}, { __mode = "k" }) -- [model] = os.clock() of its latest hit
local function idleCheck(model: Model, stamp: number)
	if lastHit[model] ~= stamp or not isStructure(model) or not model:GetAttribute("Origin") then
		return -- hit again since, or fell down whole (it rebuilds on its own)
	end
	if model:GetAttribute("Rebuilding") or Map.holds > 0 or vehicleIn(model) then -- a disaster on: mend after it
		task.delay(1, idleCheck, model, stamp)
		return
	end
	if bulk(model:GetChildren()) < (model:GetAttribute("Total") or 0) - 1 then
		repair(model)
	end
end

-- Structure bricks among `hits` break off, what they held up falls, then each structure hit is checked for a rebuild.
-- Returns the bricks knocked out.
local function hitStructures(hits: { BasePart }, from: Vector3, power: number): { BasePart }
	local models, knocked = {}, {}
	for _, cube in hits do
		local model = cube.Parent
		if cube:GetAttribute("SkinBox") then
			if model then -- (gone already when an earlier box of the same model unskinned it)
				unskin(model :: Model) -- its cubes break from the next hit on
			end
		elseif model == built then
			knock(cube, from, power) -- a built brick: no structure to settle or rebuild
			table.insert(knocked, cube)
		elseif model and not isFloor(cube) and isStructure(model) then
			models[model] = true
			knock(cube, from, power)
			table.insert(knocked, cube)
		end
	end
	local now = os.clock()
	for model in models do
		settle(model)
		damaged(model)
		lastHit[model] = now
		task.delay(IDLE_REPAIR, idleCheck, model, now)
	end
	return knocked
end

-- Built parts near `position` that no longer reach anything anchored of the world, through built
-- parts touching each other, fall. Touching counts edges and corners too (a hair of padding).
-- ponytail: a search stops after MAX_SUPPORT_WALK parts and calls that build held up; raise it (or
-- cache support per build) if huge hanging builds should come down whole.
local MAX_SUPPORT_WALK = 1500
local TOUCH = Vector3.one * 0.2
local function resting(p: BasePart): boolean
	for _, o in workspace:GetPartBoundsInBox(p.CFrame, p.Size + TOUCH, worldParams) do
		if o.Anchored then -- the map, terrain, a structure (loose debris, bodies and hidden tiles are not)
			return true
		end
	end
	return false
end
local function dropUnbuilt(position: Vector3, radius: number)
	if not built then
		return
	end
	local held = {} -- [part] = whether it stands, once its group is known
	for _, seed in workspace:GetPartBoundsInRadius(position, radius + BRICK * 1.5, builtParams) do
		if held[seed] ~= nil then
			continue
		end
		local group, stack, seen, stands = { seed }, { seed }, { [seed] = true }, false
		while #stack > 0 do
			local p = table.remove(stack)
			if held[p] or resting(p) or #group > MAX_SUPPORT_WALK then
				stands = true
				break
			end
			for _, n in workspace:GetPartBoundsInBox(p.CFrame, p.Size + TOUCH, builtParams) do
				if not seen[n] then
					seen[n] = true
					table.insert(group, n)
					table.insert(stack, n)
				end
			end
		end
		for _, p in group do
			held[p] = stands
			if not stands then
				knock(p, p.Position, 0) -- just drops
			end
		end
	end
end
Map.dropUnbuilt = dropUnbuilt

-- Carve a crater. `inner` leaves an untouched island in the middle (ring crater). `standing`: only
-- break structures (walls, pillars), not the floor tiles in reach. Returns how many pieces it broke.
function Map.blast(position: Vector3, radius: number, power: number, inner: number?, standing: boolean?): number
	local function inside(tile: BasePart): boolean
		local d, h = ((tile.Position - position) * Vector3.new(1, 0, 1)).Magnitude, tile.Size.X * 0.71
		return d + h <= radius and d - h >= (inner or 0)
	end
	local function reach(cf: CFrame, size: Vector3, floor: boolean): boolean
		if floor then
			local d = ((cf.Position - position) * Vector3.new(1, 0, 1)).Magnitude
			return d <= radius and d >= (inner or 0)
		end
		local at = cf:PointToObjectSpace(position) -- nearest point of the piece to the centre
		local h = size / 2
		local near = Vector3.new(math.clamp(at.X, -h.X, h.X), math.clamp(at.Y, -h.Y, h.Y), math.clamp(at.Z, -h.Z, h.Z))
		return (at - near).Magnitude <= radius
	end
	for _, p in workspace:GetPartBoundsInRadius(position, radius, params) do
		if p:GetAttribute("SkinBox") and p.Parent then
			unskin(p.Parent :: Model) -- a model in reach turns into its cubes, which this blast then breaks
		end
	end
	local hits = shatter(workspace:GetPartBoundsInRadius(position, radius, params), standing, inside, reach)
	local broken = hitStructures(hits, position, power)
	local chance = math.min(1, MAX_CHUNKS / math.max(#hits, 1))
	for _, cube in hits do
		if not cube:GetAttribute("Dug") then -- the floor shatter dug (it is in reach)
			continue
		end
		local offset = (cube.Position - position) * Vector3.new(1, 0, 1)
		table.insert(broken, cube)
		if math.random() < chance then
			local out = offset.Magnitude > 0.1 and offset.Unit or Vector3.zero
			local velocity = (out * (0.3 + math.random() * 0.5) + Vector3.yAxis * (0.6 + math.random() * 0.6)) * power
			chunk(cube, TILE * (0.7 + math.random() * 0.6), velocity)
		end
	end
	dropUnbuilt(position, radius)
	breakSounds(broken, position)
	for _, f in Map.blasted do
		f(position, radius, power)
	end
	return #broken
end

-- Rip a rectangular slab out of the floor and throw it up as cubes.
function Map.flip(cf: CFrame, size: Vector3, velocity: Vector3)
	local function inside(tile: BasePart): boolean
		local at, h = cf:PointToObjectSpace(tile.Position), tile.Size.X * 0.71
		return math.abs(at.X) + h <= size.X / 2 and math.abs(at.Z) + h <= size.Z / 2
	end
	local function reach(piece: CFrame, extent: Vector3, _floor: boolean): boolean
		local at, h = cf:PointToObjectSpace(piece.Position), extent * 0.87 -- roughly: its box overlaps the slab
		return math.abs(at.X) <= size.X / 2 + h.X and math.abs(at.Y) <= size.Y / 2 + h.Y and math.abs(at.Z) <= size.Z / 2 + h.Z
	end
	local hits = shatter(workspace:GetPartBoundsInBox(cf, size, params), nil, inside, reach)
	local broken = hitStructures(hits, cf.Position, velocity.Magnitude)
	local chance = math.min(1, MAX_CHUNKS * 1.5 / math.max(#hits, 1))
	for _, cube in hits do
		if not cube:GetAttribute("Dug") then
			continue
		end
		table.insert(broken, cube)
		if math.random() < chance then
			chunk(cube, TILE * (0.9 + math.random() * 0.5), velocity * (0.7 + math.random() * 0.6))
		end
	end
	dropUnbuilt(cf.Position, size.Magnitude / 2)
	breakSounds(broken, cf.Position)
end

-- Knock down every structure brick in a box and throw the bricks along `velocity` (the tsunami's
-- face, server/Disasters): the floor stays, built blocks and skinned models go too.
function Map.sweep(cf: CFrame, size: Vector3, velocity: Vector3)
	local function reach(piece: CFrame, extent: Vector3, _floor: boolean): boolean
		local at, h = cf:PointToObjectSpace(piece.Position), extent * 0.87
		return math.abs(at.X) <= size.X / 2 + h.X and math.abs(at.Y) <= size.Y / 2 + h.Y and math.abs(at.Z) <= size.Z / 2 + h.Z
	end
	for _, p in workspace:GetPartBoundsInBox(cf, size, params) do
		if p:GetAttribute("SkinBox") and p.Parent then
			unskin(p.Parent :: Model) -- a model in reach turns into its cubes, which this sweep then breaks
		end
	end
	-- within the wave's width and height, and small (it is gone a moment early, at most this far ahead)
	local function swallow(piece: CFrame, extent: Vector3): boolean
		local at, r = cf:PointToObjectSpace(piece.Position), extent.Magnitude / 2 -- (its bounding sphere)
		return r <= SWALLOW and math.abs(at.X) + r <= size.X / 2 and math.abs(at.Y) + r <= size.Y / 2
	end
	local hits = shatter(workspace:GetPartBoundsInBox(cf, size, params), true, function()
		return false
	end, reach, SWEEP_FLYING, swallow)
	flyLeft = SWEEP_FLYING
	local broken = hitStructures(hits, cf.Position, 0)
	flyLeft = nil
	for _, cube in broken do
		if cube.Parent then -- (not one that just went)
			cube.AssemblyLinearVelocity = velocity * (0.6 + math.random() * 0.6) + Vector3.yAxis * math.random() * 18
		end
	end
	dropUnbuilt(cf.Position, size.Magnitude / 2)
	breakSounds(broken, cf.Position)
end

-- The Arena's props ---------------------------------------------------------------------------
local Players = game:GetService("Players")
local Lighting = game:GetService("Lighting")

local PLAZA = Color3.fromRGB(176, 170, 160)
local PLAZA_DARK = Color3.fromRGB(150, 144, 136)
local MARBLE = Color3.fromRGB(226, 222, 214)
local WATER = Color3.fromRGB(70, 150, 220)
local ROOF = Color3.fromRGB(70, 60, 74)
local STEEL = Color3.fromRGB(224, 160, 48)
local PLANK = Color3.fromRGB(150, 110, 70)

-- the statue on its plinth, facing +Z (the plaza): a stone dummy, fists on its hips
function KINDS.Statue(add)
	for x = -1, 1 do
		for z = -1, 1 do
			add(x, 0, z, PLAZA_DARK, Enum.Material.Slate) -- plinth
		end
	end
	for y = 1, 2 do -- legs
		add(-0.5, y, 0, MARBLE, Enum.Material.Marble)
		add(0.5, y, 0, MARBLE, Enum.Material.Marble)
	end
	for y = 3, 4 do -- body
		add(-0.5, y, 0, MARBLE, Enum.Material.Marble)
		add(0.5, y, 0, MARBLE, Enum.Material.Marble)
	end
	add(-1.5, 4, 0, MARBLE, Enum.Material.Marble) -- a fist on its hip, the other punched up at the sky
	add(-1.5, 3, 0, MARBLE, Enum.Material.Marble)
	add(1.5, 4, 0, MARBLE, Enum.Material.Marble)
	add(1.5, 5, 0, MARBLE, Enum.Material.Marble)
	add(1.5, 6, 0, MARBLE, Enum.Material.Marble, 2)
	add(-0.25, 5, 0, MARBLE, Enum.Material.Marble) -- head, cocked to one side
end

-- a brick house with a flat roof, the door on its +X side
function KINDS.House(add)
	for y = 0, 1 do
		for x = -2, 2 do
			for z = -2, 1 do
				local edge = x == -2 or x == 2 or z == -2 or z == 1
				local door = x == 2 and z == 0 -- 4 wide, 8 high
				local window = y == 1 and (z == -2 or z == 1) and x == 0
				if edge and not door and not window then
					add(x, y, z, (x + z + y) % 3 == 0 and STONE or BRICK_RED, Enum.Material.Brick)
				end
			end
		end
	end
	for x = -2, 2 do
		for z = -2, 1 do
			add(x, 2, z, ROOF, Enum.Material.Slate)
		end
	end
end

-- a round basin of marble with water standing in it and a column in the middle
function KINDS.Fountain(add)
	for x = -4, 4 do
		for z = -4, 4 do
			if math.max(math.abs(x), math.abs(z)) == 4 then
				add(x * 0.5, 0, z * 0.5, MARBLE, Enum.Material.Marble, 2)
			elseif math.abs(x) > 0 or math.abs(z) > 0 then
				add(x * 0.5, -0.1, z * 0.5, WATER, Enum.Material.Glass, 2)
			end
		end
	end
	for y = 0, 2 do
		add(0, y, 0, MARBLE, Enum.Material.Marble)
	end
end

function KINDS.Bench(add)
	for x = -1, 1 do
		add(x * 0.5, 0.5, 0, WOOD, Enum.Material.WoodPlanks, 2)
		add(x * 0.5, 1, 0.5, WOOD, Enum.Material.WoodPlanks, 2) -- the back
	end
	add(-0.5, 0, 0, ROCK, Enum.Material.Metal, 2)
	add(0.5, 0, 0, ROCK, Enum.Material.Metal, 2)
end

-- scaffolding: four poles and two plank decks (12 and 24 studs up), crates stacked into steps
function KINDS.Scaffold(add)
	for k = 0, 13 do
		for _, c in { { -1.5, -1.5 }, { 1.5, -1.5 }, { -1.5, 1.5 }, { 1.5, 1.5 } } do
			add(c[1], k * 0.5, c[2], STEEL, Enum.Material.Metal, 2)
		end
	end
	for _, y in { 3, 6 } do
		for x = -3, 3 do
			for z = -3, 3 do
				if math.abs(x) < 3 or math.abs(z) < 3 then
					add(x * 0.5, y, z * 0.5, PLANK, Enum.Material.WoodPlanks, 2)
				end
			end
		end
	end
	for step = 0, 2 do -- the way up: one crate, two, three
		for h = 0, step do
			add(-4.5 + step, h, 0, CRATE, Enum.Material.WoodPlanks)
		end
	end
end

-- a short stone post (the plaza ring)
function KINDS.Post(add)
	for y = 0, 2 do
		add(0, y * 0.5, 0, PLAZA_DARK, Enum.Material.Slate, 2)
	end
	add(0, 1.5, 0, MARBLE, Enum.Material.Marble, 2)
end

-- Movement pieces. Laid out for the client's moves: a jump clears about 6 studs up and 17 across at a
-- sprint, a mantle takes a ledge up to about 5 over the hips (so a 14-stud top from the ground, 12
-- more from a roof), a wall run goes 3.5 s at 32, and running from one wall to the one facing it
-- starts the clock again.
-- a block of flats: five storeys of brick round a hollow middle, the door on -X (the path), the windows
-- on that side only so the +X face (the alley to the houses) is one unbroken wall to run along; roof
-- at 24, one mantle up from a house roof
function KINDS.Apartment(add)
	for y = 0, 4 do
		for x = -1, 1 do
			for z = -3, 2 do
				local edge = x ~= 0 or z == -3 or z == 2
				local door = x == -1 and z == 0 and y <= 1
				local window = x == -1 and y % 2 == 1 and (z == -2 or z == 1)
				if edge and not door and not window then
					add(x, y, z, y == 4 and STONE or (x + z + y) % 3 == 0 and STONE or BRICK_RED, Enum.Material.Brick)
				end
			end
		end
	end
	for x = -1, 1 do
		for z = -3, 2 do
			add(x, 5, z, ROOF, Enum.Material.Slate)
		end
	end
end

-- a pine: a trunk under three to five layers of needles, each narrower and drifting off the one under it
function KINDS.Pine(add, rng)
	local needles = shade(rng, Color3.fromRGB(26, 96, 56), 0.12)
	local cells = {}
	local trunk = rng:NextInteger(1, 2)
	for y = 0, trunk - 1 do
		put(cells, 0, y, 0, WOOD, Enum.Material.Wood)
	end
	local n, r0 = rng:NextInteger(3, 5), rng:NextNumber(1.4, 2.3)
	local cx, cz = 0, 0
	for i = 0, n - 1 do
		local r = r0 * (1 - i / n) + 0.5
		for x = -3, 3 do
			for z = -3, 3 do
				local d = math.sqrt((x - cx) ^ 2 + (z - cz) ^ 2)
				if d <= r and (d < r - 0.7 or rng:NextNumber() > 0.25) then
					put(cells, x, trunk + i, z, shade(rng, needles, 0.06), Enum.Material.Grass)
				end
			end
		end
		put(cells, math.round(cx), trunk + i, math.round(cz), needles, Enum.Material.Grass) -- the core, so each layer holds the next
		cx = math.clamp(cx + rng:NextNumber(-0.45, 0.45), -1, 1)
		cz = math.clamp(cz + rng:NextNumber(-0.45, 0.45), -1, 1)
	end
	put(cells, math.round(cx), trunk + n, math.round(cz), needles, Enum.Material.Grass)
	grow(add, cells)
end

-- four 8-stud blocks 12 apart, each 4 higher than the last (4 to 16): hop up them
function KINDS.Steps(add)
	for s = 0, 3 do
		for y = 0, s do
			for dx = -0.5, 0.5 do
				for dz = -0.5, 0.5 do
					add(s * 3 - 4.5 + dx, y, dz, y == s and PLAZA or PLAZA_DARK, Enum.Material.Slate)
				end
			end
		end
	end
end

-- Clash Park 2.0: the arena's props as Blender models (assets/arena/build.py, ReplicatedStorage.ArenaKit),
-- each breaking into its own cubes; without the kit the old bricks of the kind named last stand in.
-- One house or oak model makes a street or a park: each kind paints the stand-in colour its own way.
arenaSkin("Statue", "Arena_Statue", "Statue", nil, Enum.Material.Marble)
arenaSkin("Lamp", "Arena_Lamp", "Post", nil, Enum.Material.Metal)
arenaSkin("Bench", "Arena_Bench", "Bench", nil, Enum.Material.WoodPlanks)
arenaSkin("Fountain", "Arena_Fountain", "Fountain", nil, Enum.Material.Marble)
arenaSkin("AdColumn", "Arena_AdColumn", "Pillar")
arenaSkin("ParkGate", "Arena_Gate", "Arch", nil, Enum.Material.Brick)
for kind, paint in { HouseA = Color3.fromRGB(244, 214, 140), HouseB = Color3.fromRGB(150, 200, 214), HouseC = Color3.fromRGB(236, 160, 150) } do
	arenaSkin(kind, "Arena_House", "House", paint)
end
arenaSkin("Shop", "Arena_Shop", "House", Color3.fromRGB(236, 226, 200))
arenaSkin("Kiosk", "Arena_Kiosk", "Crates")
for kind, paint in { OakA = Color3.fromRGB(70, 160, 70), OakB = Color3.fromRGB(116, 180, 64), OakC = Color3.fromRGB(230, 150, 58) } do
	arenaSkin(kind, "Arena_Oak", "Tree", paint)
end
arenaSkin("ParkPine", "Arena_Pine", "Pine")
arenaSkin("Mixer", "Arena_Mixer", "Crates", nil, Enum.Material.Metal)
arenaSkin("Crane", "Arena_Crane", "Tower", nil, Enum.Material.Metal)
-- the bosses' lairs (Monsters puts them up round the pits)
arenaSkin("ForgeGate", "Arena_ForgeGate", "Arch", nil, Enum.Material.Basalt)
arenaSkin("Forge", "Arena_Forge", "Tower", nil, Enum.Material.Slate)
arenaSkin("Anvil", "Arena_Anvil", "Rock", nil, Enum.Material.Metal)
arenaSkin("BullGate", "Arena_BullGate", "Arch", nil, Enum.Material.Marble)
arenaSkin("BullStatue", "Arena_BullStatue", "Statue", nil, Enum.Material.Metal)
arenaSkin("TalosGate", "Arena_TalosGate", "Arch")
arenaSkin("TalosHead", "Arena_TalosHead", "Rock", nil, Enum.Material.Metal)
arenaSkin("Brazier", "Arena_Brazier", "Post", nil, Enum.Material.Metal)
arenaSkin("MinoanColumn", "Arena_Column", "Pillar")

-- The bosses' lairs, each where its boss belongs (Monsters digs the pits and builds round them): the pit's
-- centre on the ground, turned so its ramp (lair space +z) leads out.
Map.LAIRS = {
	Cyclops = CFrame.new(-94, -10, -180), -- the crater, at the volcano's foot, out south
	Talos = CFrame.new(54, -10, -180), -- the crater's east half
	Minotaur = CFrame.new(-51, 0, 170) * CFrame.Angles(0, math.pi, 0), -- behind the hedge labyrinth, out north
}
Map.CRATER = ArenaGround.LAVA -- the volcano's lava (the volcano disaster erupts it)
Map.VOLCANO = ArenaGround.VOLCANO -- its foot

-- What is not part of the map itself: the signs' anchors.
local landmarks = Instance.new("Folder")
landmarks.Name = "Landmarks"
local function solid(size: Vector3, cf: CFrame, color: Color3, material: Enum.Material?, shape: Enum.PartType?): Part
	local p = Instance.new("Part")
	p.Anchored = true
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Material = material or Enum.Material.SmoothPlastic
	p.Shape = shape or Enum.PartType.Block
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = landmarks
	return p
end

-- A zone name floating over it, readable from across the arena.
local function sign(text: string, position: Vector3, color: Color3)
	local anchor = solid(Vector3.one, CFrame.new(position), color)
	anchor.Transparency = 1
	anchor.CanCollide, anchor.CanQuery, anchor.CanTouch = false, false, false
	local gui = Instance.new("BillboardGui")
	gui.Size = UDim2.fromScale(18, 4)
	gui.MaxDistance = 170
	gui.LightInfluence = 0
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.Font = Enum.Font.FredokaOne
	label.TextScaled = true
	label.Text = text
	label.TextColor3 = color
	label.TextStrokeTransparency = 0
	label.TextStrokeColor3 = Color3.fromRGB(20, 18, 26)
	label.Parent = gui
	gui.Parent = anchor
end
Map.sign = sign -- server/Pools names its own

-- A landmark: a structure (it breaks brick by brick, what nothing holds up falls, it mends itself) made of
-- boxes of any size, `boxes(add)` calling add(cframe, size, color, material) in `origin` space (world
-- space when left out). Put back whole and at once (INSTANT): people stand on these.
local function landmark(name: string, boxes: (any) -> (), origin: CFrame?)
	KINDS[name] = boxes
	INSTANT[name] = true
	buildStructure(name, origin or CFrame.identity)
end
Map.landmark = landmark -- (server/TimesSquare: every building and prop)

-- A block with a flat roof cap and a band of windows per storey (rooftops, downtown): a landmark.
-- `extra(add)` adds more boxes to it (balconies, a spire); heights are from its ground, `y`.
local GLASS = Color3.fromRGB(54, 74, 102)
local function building(name: string, x0: number, x1: number, z0: number, z1: number, h: number, color: Color3, extra: ((any) -> ())?, y: number?)
	local w, d = x1 - x0, z1 - z0
	local mid = Vector3.new((x0 + x1) / 2, 0, (z0 + z1) / 2)
	landmark(name, function(add)
		add(CFrame.new(mid + Vector3.yAxis * (h - 1) / 2), Vector3.new(w, h - 1, d), color, Enum.Material.Concrete)
		add(CFrame.new(mid + Vector3.yAxis * (h - 0.5)), Vector3.new(w, 1, d), color:Lerp(Color3.new(0, 0, 0), 0.25), Enum.Material.Concrete)
		-- a band of windows per 6-stud storey on every face, a hair proud of it (flush: the faces still run)
		for y = 4.5, h - 4, 6 do
			for _, face in { { Vector3.xAxis, d }, { -Vector3.xAxis, d }, { Vector3.zAxis, w }, { -Vector3.zAxis, w } } do
				local n, len = face[1], face[2]
				local out = mid + Vector3.new(n.X * (w / 2 + 0.1), y, n.Z * (d / 2 + 0.1))
				local size = n.X ~= 0 and Vector3.new(0.2, 2.6, len - 4) or Vector3.new(len - 4, 2.6, 0.2)
				add(CFrame.new(out), size, GLASS, Enum.Material.Glass).Reflectance = 0.15
			end
		end
		if extra then
			extra(add)
		end
	end, CFrame.new(0, y or 0, 0))
end

-- The helipad (assets/helipad, put in the place by its install.luau): meshes over invisible solid parts. It does
-- not break: its parts are a folder deeper than a structure's bricks, where blasts find nothing to knock out.
-- 69 x 66 studs at scale 1 (Times Square has a smaller one); aircraft come out on the middle of its deck on `map`.
Map.HELIPAD_DECK = 1.6 / 0.28 -- the deck's height at scale 1 (helipad.py PLATE, in studs)
function Map.helipad(at: CFrame, scale: number, map: string)
	local kit = game:GetService("ServerStorage"):FindFirstChild("Helipad") :: Model?
	if not kit then
		warn("no ServerStorage.Helipad: run assets/helipad/install.luau in Edit and save the place")
		return
	end
	local pad = kit:Clone()
	pad:ScaleTo(scale)
	pad:PivotTo(at)
	pad.Parent = here
	Map.pads[map] = Map.pads[map] or {}
	local pads = Map.pads[map].helipad or {} -- the first one put up is where an aircraft comes out while it is free
	table.insert(pads, at * CFrame.new(0, scale * Map.HELIPAD_DECK, 0))
	Map.pads[map].helipad = pads
end

-- A prop of plain parts that does not break, like the helipad: its parts a folder deeper than a structure's bricks.
local function fixed(name: string, parts: { BasePart })
	local model = Instance.new("Model")
	model.Name = name
	local solid = Instance.new("Folder")
	solid.Name = "Solid"
	solid.Parent = model
	for _, p in parts do
		p.Parent = solid
	end
	model.Parent = here
end

-- The military hangar (assets/hangar, put in the place by its install.luau): like the helipad, it does not break.
-- 86 wide, 93 deep, its gate 75 x 23 toward -Z of `at`. Off the ground by a hair: its floor would flicker in the grass.
local function hangar(at: CFrame)
	local kit = game:GetService("ServerStorage"):FindFirstChild("MilitaryHangar") :: Model?
	if not kit then
		warn("no ServerStorage.MilitaryHangar: run assets/hangar/install.luau in Edit and save the place")
		return
	end
	local house = kit:Clone()
	house:PivotTo(at + Vector3.yAxis * 0.1)
	house.Parent = here
	local bays = {} -- six, nose toward the gate, the middle of the back row first: a body on the floor takes up only one
	for _, z in { 12, -22 } do
		for _, x in { 0, 22, -22 } do
			table.insert(bays, house:GetPivot() * CFrame.new(x, 0, z))
		end
	end
	Map.pads.ARENA.hangar = bays
end

-- The meteor (assets/meteor, put in the place by its install.luau): like the helipad, it does not break. Its pivot is
-- the rock's centre of mass, so METEOR_Y says how deep it sits in the ground at METEOR_SCALE (21 studs long at 1).
-- Round it, light damage: the ground's tiles burnt where it hit and along a short furrow behind it (where it came from),
-- earth thrown up round it (most in front, where it ploughed), a few chips of it and embers, a glow on the ground.
local METEOR_SCALE, METEOR_Y = 2.2, 10
local BURNT, SCORCHED = Color3.fromRGB(52, 40, 34), Color3.fromRGB(96, 76, 52)
local EARTH = { Color3.fromRGB(104, 76, 50), Color3.fromRGB(78, 58, 42) }
local function meteor(at: CFrame)
	local kit = game:GetService("ServerStorage"):FindFirstChild("Meteor") :: Model?
	if not kit then
		warn("no ServerStorage.Meteor: run assets/meteor/install.luau in Edit and save the place")
		return
	end
	local rock = kit:Clone()
	rock:ScaleTo(METEOR_SCALE)
	rock:PivotTo(at)
	local ground = Vector3.new(at.X, at.Y - METEOR_Y, at.Z)
	local ahead = (at.LookVector * Vector3.new(1, 0, 1)).Unit -- its glowing front
	local across = ahead:Cross(Vector3.yAxis)
	for _, tile in (Map.zone("Terrain") :: any).Ground:GetChildren() do
		local d = (tile.Position - ground) * Vector3.new(1, 0, 1)
		local back, side = -d:Dot(ahead), math.abs(d:Dot(across))
		if d.Magnitude < 22 or (back > 0 and back < 40 and side < 9) then
			tile.Color, tile.Material = BURNT, Enum.Material.Ground
		elseif d.Magnitude < 34 or (back > 0 and back < 56 and side < 14) then
			tile.Color, tile.Material = SCORCHED, Enum.Material.Ground
		end
	end
	local debris = Instance.new("Folder") -- a folder deep, like Solid and Look: blasts leave it
	debris.Name = "Debris"
	local rng = Random.new(7)
	local function put(size: Vector3, cf: CFrame, color: Color3, material: Enum.Material, collide: boolean): Part
		local p = Instance.new("Part")
		p.Anchored, p.CanTouch, p.CanCollide, p.CanQuery = true, false, collide, collide
		p.Size, p.CFrame, p.Color, p.Material = size, cf, color, material
		p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
		p.Parent = debris
		return p
	end
	for i = 1, 14 do -- thrown-up earth on an oval round it, leaning outward, biggest in front
		local a = (i - 0.5) / 14 * math.pi * 2 + rng:NextNumber(-0.15, 0.15)
		local front = math.max(math.cos(a), 0)
		local out = ahead * math.cos(a) + across * math.sin(a)
		local spot = ground + ahead * math.cos(a) * (26 + 4 * front) + across * math.sin(a) * 19
		local size = Vector3.new(rng:NextNumber(5, 9), rng:NextNumber(2, 3) + 3 * front, rng:NextNumber(3, 5))
		put(size, CFrame.lookAt(spot, spot + out) * CFrame.Angles(math.rad(rng:NextNumber(18, 38)), 0, math.rad(rng:NextNumber(-12, 12))),
			EARTH[i % 2 + 1], Enum.Material.Ground, true)
	end
	for i = 1, 9 do -- chips of the meteor, some still glowing
		local a = rng:NextNumber(-math.pi, math.pi)
		local spot = ground + (ahead * math.cos(a) + across * math.sin(a)) * rng:NextNumber(30, 48)
		local s = rng:NextNumber(1.5, 3.2)
		local chip = put(Vector3.new(s, s * 0.7, s * 0.9), CFrame.new(spot + Vector3.yAxis * s * 0.2)
			* CFrame.Angles(rng:NextNumber(0, 6), rng:NextNumber(0, 6), rng:NextNumber(0, 6)), Color3.fromRGB(42, 46, 59), Enum.Material.Basalt, false)
		if i % 3 == 0 then
			put(Vector3.one * s * 0.45, chip.CFrame * CFrame.new(0, s * 0.2, 0), Color3.fromRGB(255, 110, 20), Enum.Material.Neon, false).CastShadow = false
		end
	end
	-- lights just outside the rock (inside it one tints the whole rock): orange on the ground in front, violet over
	-- its top (seen from all round), green out of its flanks, low: an alien glow on it and the ground round it
	for _, l in {
		{ ahead * 22 + Vector3.yAxis * 3, Color3.fromRGB(255, 120, 30), 26, 1.5 },
		{ Vector3.yAxis * 30, Color3.fromRGB(170, 60, 255), 50, 4 },
		{ across * 21 + Vector3.yAxis * 6, Color3.fromRGB(60, 255, 120), 34, 1.6 },
		{ -across * 21 + Vector3.yAxis * 6, Color3.fromRGB(60, 255, 120), 34, 1.6 },
	} do
		local glow = put(Vector3.one, CFrame.new(ground + l[1]), Color3.new(), Enum.Material.SmoothPlastic, false)
		glow.Transparency = 1
		local light = Instance.new("PointLight")
		light.Color, light.Range, light.Brightness, light.Shadows = l[2], l[3], l[4], false
		light.Parent = glow
	end
	debris.Parent = rock
	rock.Parent = here
	Map.meteor = rock
end

-- The boxing ring (assets/boxingring, put in the place by its install.luau): like the helipad, it does not break.
-- Who fights in it: server/BoxingRing.
local function boxingRing(at: CFrame)
	local kit = game:GetService("ServerStorage"):FindFirstChild("BoxingRing") :: Model?
	if not kit then
		warn("no ServerStorage.BoxingRing: run assets/boxingring/install.luau in Edit and save the place")
		return
	end
	local ring = kit:Clone()
	ring:PivotTo(at + Vector3.yAxis * 0.05) -- off the ground by a hair: its floor would flicker in it
	ring.Parent = here
	Map.ring = ring
end

-- A parked car facing `yaw`: body, glass cabin, wheels, lights. Its own origin, so its bricks line up with it.
local function car(name: string, x: number, z: number, yaw: number, color: Color3)
	local y = ArenaGround.height(x, z)
	SKINS[name] = { pieces = { "Park_Car" }, paint = color, boxes = {
		{ CFrame.new(0, 1.7, 0), Vector3.new(4.4, 1.8, 9) }, { CFrame.new(0, 3.3, 0.5), Vector3.new(4, 1.4, 4.4) },
		{ CFrame.new(0, 0.4, 0), Vector3.new(4.6, 0.8, 7.4) },
	} }
	landmark(name, function(add)
		add(CFrame.new(0, 1.7, 0), Vector3.new(4.4, 1.8, 9), color, Enum.Material.SmoothPlastic)
		add(CFrame.new(0, 3.3, 0.5), Vector3.new(4, 1.4, 5), GLASS, Enum.Material.Glass)
		for _, sx in { -1, 1 } do
			for _, sz in { -1, 1 } do
				add(CFrame.new(sx * 1.9, 0.8, sz * 2.9), Vector3.new(0.8, 1.6, 1.6), Color3.fromRGB(24, 24, 28), Enum.Material.Rubber)
			end
			add(CFrame.new(sx * 1.4, 1.9, -4.55), Vector3.new(0.9, 0.5, 0.1), Color3.fromRGB(255, 244, 200), Enum.Material.Neon)
		end
	end, CFrame.new(x, y, z) * CFrame.Angles(0, yaw, 0))
end

-- A landmark of plain boxes: { cframe, size, color, material } each, in `origin` space (default: the world's).
local function boxes(name: string, list: { any }, origin: CFrame?)
	landmark(name, function(add)
		for _, b in list do
			add(b[1], b[2], b[3], b[4])
		end
	end, origin)
end

-- Lava (the crater's cracks and the volcano's, the "Lava" attribute): every quarter second whoever stands on it, a
-- player or a dummy, is burned and thrown up through `hurt` (the server's hazard: Factory machines too).
local function lavaLoop(hurt: (Model, number, Vector3, string?) -> ())
	local down = RaycastParams.new()
	down.FilterType = Enum.RaycastFilterType.Include
	down.FilterDescendantsInstances = { folder }
	local burnt = setmetatable({}, { __mode = "k" }) -- [model] = os.clock() of its last burn
	task.spawn(function()
		while true do
			task.wait(0.25)
			local now = os.clock()
			local bodies = {}
			for _, player in Players:GetPlayers() do
				table.insert(bodies, player.Character)
			end
			local dummies = workspace:FindFirstChild("Dummies")
			for _, model in dummies and dummies:GetChildren() or {} do
				table.insert(bodies, model)
			end
			for _, model in bodies do
				local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
				if root and now - (burnt[model] or 0) > 0.8 then
					local under = workspace:Raycast(root.Position, Vector3.yAxis * -5, down)
					if under and under.Instance:GetAttribute("Lava") then
						burnt[model] = now
						hurt(model, 12, Vector3.new(math.random(-20, 20), 75, math.random(-20, 20)), "fire")
					end
				end
			end
		end
	end)
end

local function lighting()
	Lighting.ClockTime = 16.6 -- golden hour: long shadows, warm light, every frame a thumbnail
	Lighting.GeographicLatitude = 30
	Lighting.Brightness = 2.6
	Lighting.OutdoorAmbient = Color3.fromRGB(118, 108, 122)
	Lighting.EnvironmentDiffuseScale = 0.6
	Lighting.EnvironmentSpecularScale = 0.6
	local function add(class: string, props: { [string]: any })
		local effect = Lighting:FindFirstChild("Map" .. class) or Instance.new(class)
		effect.Name = "Map" .. class
		for k, v in props do
			(effect :: any)[k] = v
		end
		effect.Parent = Lighting
	end
	add("Atmosphere", { Density = 0.28, Offset = 0.2, Color = Color3.fromRGB(255, 214, 170), Decay = Color3.fromRGB(120, 92, 112), Glare = 0.35, Haze = 1.4 })
	add("BloomEffect", { Intensity = 0.55, Size = 24, Threshold = 1.5 })
	add("SunRaysEffect", { Intensity = 0.08, Spread = 0.55 })
	add("ColorCorrectionEffect", { Saturation = 0.22, Contrast = 0.12, TintColor = Color3.fromRGB(255, 248, 240) })
end

-- `hurt(model, damage, velocity, kind?)`: the server's hazard (lava burns players and dummies through it).
function Map.build(hurt: (Model, number, Vector3, string?) -> ())
	lighting()
	local K = {
		block = block, zone = Map.zone, into = Map.into, floorFolder = Map.floorFolder, KINDS = KINDS, SKINS = SKINS, skin = arenaSkin, soft = SOFT, shade = shade,
		landmark = landmark, building = building, boxes = boxes, car = car, fixed = fixed, sign = sign, pads = Map.pads,
		helipad = Map.helipad, hangar = hangar, meteor = meteor, boxingRing = boxingRing,
		-- a cube-grid structure on the ground at (x, z), or at height `y`
		at = function(kind: string, x: number, z: number, turns: number?, y: number?)
			buildStructure(kind, CFrame.new(x, y or ArenaGround.height(x, z), z) * CFrame.Angles(0, (turns or 0) * math.pi / 2, 0))
		end,
	}
	ArenaGround.build(K :: any, workspace:FindFirstChild("Baseplate") :: BasePart?)
	require(script.Parent.ArenaWorld).build(K)
	Map.into(nil) -- what other maps build goes straight in the folder
	lavaLoop(hurt)
	landmarks.Parent = workspace
	folder.Parent = workspace
end

return Map
