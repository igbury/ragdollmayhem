-- Destructible arena (Mayhem Park, see Map.build): a floor of anchored cubes over dark bedrock, plus structures built from
-- cubes (pillars, trees, walls, towers, arches, crates, rocks); a hit knocks out only the bricks it reaches.
-- Broken floor cubes are hidden (not destroyed) and come back after REGEN seconds. Everything above the
-- bedrock breaks: the grass rim round the arena is floor tiles too, and the landmarks on it are structures.
local CollectionService = game:GetService("CollectionService")
local Debris = game:GetService("Debris")
local PhysicsService = game:GetService("PhysicsService")
local TweenService = game:GetService("TweenService")
local Sfx = require(game:GetService("ReplicatedStorage").Shared.Sfx)

local Map = {}
Map.ring = nil :: Model? -- the boxing ring (server/BoxingRing)
Map.meteor = nil :: Model? -- the crashed meteor that spits aliens (server/MeteorAliens)
Map.pads = { ARENA = {} } :: { [string]: { [string]: { CFrame } } } -- per map: where vehicles come out (server/PoliceCar.padSpot)

local CUBE = 4 -- layout unit and floor depth
-- Both are only what a hit splits a block into (shatter): the map itself is whole CUBE blocks. ponytail: built
-- whole at these sizes it would be ~200k parts; split only where hit, a big blast makes a few thousand.
local TILE = CUBE / 4 -- floor columns and flying debris
local BRICK = CUBE / 4 -- structure bricks
local HALF = 80 -- arena is 2*HALF studs wide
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
local GRASS = { Color3.fromRGB(40, 170, 80), Color3.fromRGB(34, 150, 70) }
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
-- Called after every blast with (position, radius, power): things that break like the map but are not
-- part of it (server/PoliceCar: the sport car's panels).
Map.blasted = {} :: { (Vector3, number, number) -> () }
-- The grass round the arena (Map.build): floor tiles like the arena's, in a folder of their own that the
-- Myth Yard cuts its pits through (Monsters). Floor is whatever sits straight in `folder` or `rim`.
local rim = Instance.new("Folder")
rim.Name = "Rim"
rim.Parent = folder
local function isFloor(p: Instance): boolean
	return p.Parent == folder or p.Parent == rim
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
		local stay = {}
		local list = {}
		for _, c in cells do
			if not c[5] then
				table.insert(list, c)
				continue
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
-- bump into and stand on, until a hit reaches it. Then it turns in place into the model's own cubes and
-- from there breaks, settles and mends like any structure; built again, it is the model again. A place
-- without the kit gets the kind's old bricks (KINDS) instead. Two kits: ReplicatedStorage.ArmyKit
-- (assets/army: the vehicles, cubes in CarVoxels) and ReplicatedStorage.ArenaKit (assets/arena: Mayhem
-- Park's props and the boss lairs, cubes and boxes in ArenaVoxels).
-- Map.SKINS[kind] = { kit = "ArenaKit"? (default ArmyKit), pieces = { kit piece, ... }, paint = Color3?
--   (the stand-in PAINT colour), material = Enum.Material? (its bricks; default SmoothPlastic),
--   boxes = { { CFrame, Vector3 }, ... } }
local SKINS = {}
Map.SKINS = SKINS
local VOXELS = { ArmyKit = require(script.Parent.CarVoxels), ArenaKit = require(script.Parent.ArenaVoxels) }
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
local function arenaSkin(kind: string, piece: string, fallback: string, paint: Color3?, material: Enum.Material?)
	local b = VOXELS.ArenaKit[piece].boxes
	local list = {}
	for i = 1, #b, 6 do
		table.insert(list, { CFrame.new(b[i], b[i + 1], b[i + 2]), Vector3.new(b[i + 3], b[i + 4], b[i + 5]) })
	end
	SKINS[kind] = { kit = "ArenaKit", pieces = { piece }, paint = paint, material = material, boxes = list }
	KINDS[kind] = KINDS[kind] or KINDS[fallback]
end
Map.arenaSkin = arenaSkin

-- The room a whole structure takes ("Room", "RoomSize"), and waiting until no vehicle stands in it: one coming back
-- round a parked tank threw it on the roof.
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

local function buildSkin(kind: string, origin: CFrame, skin, kit: Instance, Voxels)
	local model = Instance.new("Model")
	model.Name = kind
	local total = 0
	for _, piece in skin.pieces do
		for _, mesh in kit[piece]:GetChildren() do
			local p = mesh:Clone() :: BasePart
			p.Anchored = true
			p.CFrame = origin * (p:GetAttribute("Place") or CFrame.identity)
			if p.Name == PAINT and skin.paint then
				p.Color = skin.paint
			end
			p.Parent = model
		end
		local data = Voxels[piece]
		total += #data.cells // 4 * (data.size or Voxels.size) ^ 3
	end
	for _, b in skin.boxes do
		local box = Instance.new("Part")
		box.Name = "SkinBox"
		box.Anchored, box.Transparency, box.CastShadow = true, 1, false
		box.Size, box.CFrame = b[2], origin * b[1]
		box:SetAttribute("SkinBox", true)
		box.Parent = model
	end
	model:SetAttribute("Origin", origin)
	model:SetAttribute("Total", total)
	model:SetAttribute("Skinned", true)
	local boxes = {}
	for _, p in model:GetChildren() do
		if p.Name == "SkinBox" then
			table.insert(boxes, p)
		end
	end
	roomOf(model, origin, boxes)
	model.Parent = folder
end

-- A skinned structure a hit reached: the model and its boxes give way to its cubes, joined up like bricks.
local function unskin(model: Model)
	local skin, kit, Voxels = skinned(model.Name)
	if not (skin and kit and model:GetAttribute("Skinned")) then
		return
	end
	model:SetAttribute("Skinned", nil)
	local origin = model:GetAttribute("Origin")
	local bricks, taken = {}, {}
	for _, piece in skin.pieces do
		local data, looks = Voxels[piece], kit[piece]
		local size, oy, cells = data.size or Voxels.size, data.oy or 0, data.cells
		for i = 1, #cells, 4 do
			local at = Vector3.new(cells[i] * size, cells[i + 1] * size + oy, cells[i + 2] * size)
			local key = slot(CFrame.identity, at)
			if taken[key] then
				continue -- two pieces meet here (the taxi sign on the roof)
			end
			taken[key] = true
			local hex = data.colours[cells[i + 3]]
			local look = looks:FindFirstChild(hex) :: BasePart?
			local neon = look and look.Material == Enum.Material.Neon
			local cube = block(Vector3.one * size, Vector3.zero, if hex == PAINT and skin.paint then skin.paint else Color3.fromHex(hex),
				if neon then Enum.Material.Neon else skin.material or Enum.Material.SmoothPlastic, nil)
			cube.CFrame = origin * CFrame.new(at)
			cube.Transparency = if look then look.Transparency else 0
			if size > BRICK then
				cube:SetAttribute("Piece", Vector3.one * BRICK)
			end
			table.insert(bricks, cube)
		end
	end
	link(bricks, origin)
	for _, child in model:GetChildren() do
		child:Destroy()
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
-- only the rest slide in.
local function buildStructure(kind: string, origin: CFrame, layered: boolean?, keep: { [string]: boolean }?)
	local skin, kit, voxels = skinned(kind)
	if skin and kit then -- a skin always comes back whole (a repair too)
		buildSkin(kind, origin, skin, kit, voxels)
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
		table.insert(bricks, cube)
		return cube
	end, Random.new(seed))
	model:SetAttribute("Origin", origin)
	model:SetAttribute("Total", bulk(bricks))
	link(bricks, origin)
	roomOf(model, origin, bricks)
	model.Parent = folder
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
		local target = cube.CFrame
		local delay = rank[layers[i]] * LAYER_DELAY + (origin:PointToObjectSpace(cube.Position).X - lowX) * WAVE
		last = math.max(last, delay)
		cube.CFrame = target - origin.RightVector * SLIDE
		cube.Transparency = 1
		cube.CanCollide, cube.CanQuery = false, false -- not hit or in the way while still sliding
		cube.Parent = model
		local tween = TweenService:Create(cube, TweenInfo.new(0.35, Enum.EasingStyle.Back, Enum.EasingDirection.Out, 0, false, delay), { CFrame = target, Transparency = 0 })
		tween.Completed:Once(function()
			cube.CanCollide, cube.CanQuery = true, true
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
	if model.Parent ~= folder or model:GetAttribute("Rebuilding") then
		return
	end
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
			buildStructure(model.Name, model:GetAttribute("Origin"), true)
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
	buildStructure(model.Name, origin, true, keep)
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
	for _, model in folder:GetChildren() do
		if model:IsA("Model") and model:GetAttribute("Origin") and not model:GetAttribute("Rebuilding")
			and bulk(model:GetChildren()) < (model:GetAttribute("Total") or 0) - 1 then
			repair(model)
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
	if lastHit[model] ~= stamp or model.Parent ~= folder or not model:GetAttribute("Origin") then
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
		elseif model and not isFloor(cube) and model.Parent == folder then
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

-- Mayhem Park ---------------------------------------------------------------------------------
-- The destructible arena (2*HALF square, x east, -z north) is split into themed zones round a
-- stone plaza: a statue to the north, a little town (NE), a park (NW), a boxing ring
-- (SW) and a building site (SE), joined by cobbled paths. Outside it, on the grass rim, the
-- landmarks: a launch ramp with the pools to land in (N), a parkour canyon (E), a military base (W,
-- past the forest, on the WEST extension),
-- a helipad (S) and rooftops (NW). All of it breaks; only the bedrock under it does not. Plan: the "Ragdoll Mayhem — nowa mapa" design.
local Players = game:GetService("Players")
local Lighting = game:GetService("Lighting")

local PLAZA = Color3.fromRGB(176, 170, 160)
local PLAZA_DARK = Color3.fromRGB(150, 144, 136)
local PATH = Color3.fromRGB(160, 150, 136)
local ASPHALT = Color3.fromRGB(78, 77, 86)
local PAVEMENT = Color3.fromRGB(132, 130, 138)
local PARK = { Color3.fromRGB(46, 140, 72), Color3.fromRGB(40, 126, 64) }
local SAND = Color3.fromRGB(200, 164, 110)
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

-- What the floor tile at (x, z) is made of.
-- Mayhem Park 2.0: the arena's props as Blender models (assets/arena/build.py, ReplicatedStorage.ArenaKit),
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

local function floorLook(x: number, z: number, ix: number, iz: number): (Color3, Enum.Material)
	local r = math.sqrt(x * x + z * z)
	if r < 20 then -- plaza: rings of stone
		return (r // 4) % 2 == 0 and PLAZA or PLAZA_DARK, Enum.Material.Cobblestone
	end
	if math.abs(x) < 3 or math.abs(z) < 3 then -- the four paths out of it
		return PATH, Enum.Material.Cobblestone
	end
	if x > 0 and z < 0 then -- town: a street between two rows of houses, pavement round them
		return math.abs(x - 52) < 4 and ASPHALT or PAVEMENT, math.abs(x - 52) < 4 and Enum.Material.Asphalt or Enum.Material.Pavement
	end
	if math.abs(x + 50) < 15 and math.abs(z - 51) < 15 then -- round the boxing ring
		return PAVEMENT, Enum.Material.Pavement
	end
	if x > 0 and z > 0 then -- building site
		return SAND, Enum.Material.Sand
	end
	if x < 0 and z < 0 then -- park
		return PARK[(ix // 6 + iz // 6) % 2 + 1], Enum.Material.Grass
	end
	return GRASS[(ix // 6 + iz // 6) % 2 + 1], Enum.Material.Grass
end

-- The rim's districts (Map.build, districts): what the ground is round them. Rects are { x0, x1, z0, z1 }
-- on the 16-stud rim grid, tested against a tile's centre.
local LAVA = Color3.fromRGB(255, 100, 30)
local BASALT = Color3.fromRGB(58, 54, 60)
local ASH = Color3.fromRGB(92, 86, 84)
local CROP = Color3.fromRGB(118, 164, 62)
local VOLCANO = Vector3.new(176, 0, -176) -- the lava fields (NE): a moat of lava 32..48 out from it
Map.CRATER = VOLCANO + Vector3.new(2, 26, -2) -- the top of its lava crater (the volcano disaster erupts it)
local WATER = { { 144, 240, -64, 64 }, { -64, -32, 208, 240 } } -- the lake (E) and the park's pond (S)
-- the lake's island (Talos's lair) and the causeway out to it from the west shore
local DRY = { { 160, 240, -32, 32 }, { 144, 160, -16, 16 } }
local WEST = { -432, -256, -144, 144 } -- past the rim's west edge: the military base (server/MilitaryBase)
local function within(x: number, z: number, r): boolean
	return x > r[1] and x < r[2] and z > r[3] and z < r[4]
end
local function wet(x: number, z: number): boolean
	return (within(x, z, WATER[1]) or within(x, z, WATER[2])) and not (within(x, z, DRY[1]) or within(x, z, DRY[2]))
end
-- The bosses' lairs, each where its boss belongs (Monsters digs the pits and builds round them): the pit's
-- centre on the ground, turned so its ramp (lair space +z) leads out toward the arena.
Map.LAIRS = {
	Cyclops = CFrame.new(176, 0, -96) * CFrame.Angles(0, -math.pi / 2, 0), -- a forge at the volcano's foot, out west
	Minotaur = CFrame.new(-61, 0, 140) * CFrame.Angles(0, math.pi, 0), -- behind the hedge labyrinth south-west, out north
	Talos = CFrame.new(200, 0, 0) * CFrame.Angles(0, -math.pi / 2, 0), -- the bronze island in the lake, out west over the causeway
}
-- Colour and material of the rim tile centred at (x, z), and whether it is lava.
local function rimLook(x: number, z: number): (Color3, Enum.Material, boolean?)
	local volcano = math.max(math.abs(x - VOLCANO.X), math.abs(z - VOLCANO.Z))
	if volcano == 40 then
		return LAVA, Enum.Material.CrackedLava, true
	elseif volcano < 40 then
		return BASALT, Enum.Material.Basalt
	elseif volcano < 64 then
		return ASH, Enum.Material.Ground
	end
	if x < -80 and x > -304 and math.abs(z) < 16 then -- the road from the arena through the forest to the hangar
		return Color3.fromRGB(104, 92, 72), Enum.Material.Asphalt -- warm: greys go navy in this light
	end
	if within(x, z, { -416, -256, -128, 128 }) then -- the base's yard
		return Color3.fromRGB(176, 154, 116), Enum.Material.Pavement
	end
	if within(x, z, DRY[2]) then -- the causeway to the island
		return PATH, Enum.Material.Cobblestone
	end
	if within(x, z, { 128, 256, -80, 80 }) then -- the lake's beach and island
		return SAND, Enum.Material.Sand
	end
	if x > 80 and z > 80 then -- downtown: streets every 64, pavement between
		local street = (x - 80) % 64 < 16 or (z - 80) % 64 < 16
		return if street then ASPHALT else PAVEMENT, if street then Enum.Material.Asphalt else Enum.Material.Pavement
	end
	if z > 160 and math.abs(x) < 80 then -- the park
		if (x > 0 and x < 16) or (z > 208 and z < 224) then
			return PATH, Enum.Material.Cobblestone
		end
		return PARK[((x + 256) // 16 + (z + 256) // 16) % 2 + 1], Enum.Material.Grass
	end
	if within(x, z, { -240, -160, 112, 192 }) then -- the farm's fields, in strips
		local dirt = (x + 256) // 16 % 2 == 0
		return if dirt then DIRT else CROP, if dirt then Enum.Material.Ground else Enum.Material.Grass
	end
	return GRASS[2], Enum.Material.Grass
end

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
-- `extra(add)` adds more boxes to it (balconies, a spire).
local GLASS = Color3.fromRGB(54, 74, 102)
local function building(name: string, x0: number, x1: number, z0: number, z1: number, h: number, color: Color3, extra: ((any) -> ())?)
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
	end)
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
	pad.Parent = folder
	Map.pads[map] = Map.pads[map] or {}
	Map.pads[map].helipad = { at * CFrame.new(0, scale * Map.HELIPAD_DECK, 0) }
end

-- A prop of plain parts that does not break, like the helipad: its parts a folder deeper than a structure's bricks.
local BARRIER_HIGH = 60 -- studs of invisible wall over the arena's edge barrier (Map.build): aircraft go over it
local function fixed(name: string, parts: { BasePart })
	local model = Instance.new("Model")
	model.Name = name
	local solid = Instance.new("Folder")
	solid.Name = "Solid"
	solid.Parent = model
	for _, p in parts do
		p.Parent = solid
	end
	model.Parent = folder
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
	house.Parent = folder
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
-- Round it, light damage: the rim tiles burnt where it hit and along a short furrow behind it (where it came from),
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
	local ground = Vector3.new(at.X, 0, at.Z)
	local ahead = (at.LookVector * Vector3.new(1, 0, 1)).Unit -- its glowing front
	local across = ahead:Cross(Vector3.yAxis)
	for _, tile in rim:GetChildren() do
		local d = Vector3.new(tile.Position.X, 0, tile.Position.Z) - ground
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
	rock.Parent = folder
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
	ring.Parent = folder
	Map.ring = ring
end

-- A parked car facing `yaw`: body, glass cabin, wheels, lights. Its own origin, so its bricks line up with it.
local function car(name: string, x: number, z: number, yaw: number, color: Color3)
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
	end, CFrame.new(x, 0, z) * CFrame.Angles(0, yaw, 0))
end

-- A landmark of plain boxes: { cframe, size, color, material } each, in world space.
local function boxes(name: string, list: { any })
	landmark(name, function(add)
		for _, b in list do
			add(b[1], b[2], b[3], b[4])
		end
	end)
end

-- Lava (rim tiles and the crater, the "Lava" attribute): every quarter second whoever stands on it, a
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

-- The rim round the arena, district by district (the ground under them: rimLook). `at` puts a cube-grid
-- structure on the ground at (x, z). Everything here is a structure or a landmark, so it all breaks.
local function districts(at: (string, number, number, number?) -> ())
	local SMOOTH, CONCRETE = Enum.Material.SmoothPlastic, Enum.Material.Concrete
	local function c(x: number, y: number, z: number): CFrame
		return CFrame.new(x, y, z)
	end

	-- NE: lava fields. A lopsided volcano in a square moat of lava (the rim tiles), crossed by two stone
	-- bridges; rocks round it. Columns of basalt on the 4-stud grid: the peak stands off centre, the slopes
	-- run out further on some sides than others, a crater of lava sits off the peak and spills down the
	-- north-east flank. Neighbouring columns differ by about a jump and a mantle, so it can be climbed.
	local v = VOLCANO
	landmark("Volcano", function(add)
		local rng = Random.new(31) -- the same volcano every time it is built (a repair finds bricks by slot)
		local peak, crater, flow = Vector2.new(-4, 3), Vector2.new(2, -2), Vector2.new(1, -1).Unit
		local DARK = Color3.fromRGB(40, 36, 42)
		local vent, best = nil, math.huge
		for i = -7, 7 do
			for k = -7, 7 do
				local p = Vector2.new(i * 4, k * 4)
				local rel = p - peak
				local a = math.atan2(rel.Y, rel.X)
				local reach = 25 + 12 * math.noise(math.cos(a) * 1.4 + 3.1, math.sin(a) * 1.4 + 7.3, 0.5)
				local h = 36 * (1 - rel.Magnitude / reach) + 6 * math.noise(i * 0.37 + 11, k * 0.37 + 5, 2.5) + rng:NextNumber(-1.5, 1.5)
				local toCrater = p - crater
				local along = toCrater:Dot(flow)
				local across = math.abs(toCrater.X * flow.Y - toCrater.Y * flow.X + 1.5 * math.sin(along * 0.2))
				local inCrater = toCrater.Magnitude < 7 + 2 * math.noise(i * 0.6, k * 0.6, 9.1)
				local inFlow = not inCrater and along > 0 and across < 3.2 and h > 3
				if inCrater then
					h = 24 + rng:NextInteger(0, 1) * 2
				elseif inFlow then
					h = 24 - along * 0.8 -- an even tongue from the crater's lip to the ground
				end
				h = math.round(h / 2) * 2
				if h < 2 then
					continue
				end
				local at = v + Vector3.new(p.X, 0, p.Y)
				if inCrater or inFlow then
					add(CFrame.new(at + Vector3.yAxis * (h - 1) / 2), Vector3.new(4, h - 1, 4), BASALT, Enum.Material.Basalt)
					local lava = add(CFrame.new(at + Vector3.yAxis * (h - 0.5)), Vector3.new(4, 1, 4), LAVA, Enum.Material.Neon)
					lava:SetAttribute("Lava", true)
					if inCrater and toCrater.Magnitude < best then
						vent, best = lava, toCrater.Magnitude
					end
				else
					local roll = rng:NextNumber()
					local color = if roll < 0.08 then DARK elseif h + rng:NextNumber(-6, 6) > 16 then BASALT else ASH
					add(CFrame.new(at + Vector3.yAxis * h / 2), Vector3.new(4, h, 4), shade(rng, color, 0.06), Enum.Material.Basalt)
				end
			end
		end
		local smoke = Instance.new("Smoke")
		smoke.Color, smoke.Size, smoke.RiseVelocity, smoke.Opacity = Color3.fromRGB(60, 56, 56), 14, 6, 0.15
		smoke.Parent = vent
		local glow = Instance.new("PointLight")
		glow.Color, glow.Range, glow.Brightness = LAVA, 40, 3
		glow.Parent = vent
	end)
	boxes("LavaBridges", {
		{ c(v.X - 40, 0.5, v.Z), Vector3.new(24, 1, 6), ROCK, Enum.Material.Slate },
		{ c(v.X, 0.5, v.Z + 40), Vector3.new(6, 1, 24), ROCK, Enum.Material.Slate },
	})
	at("Rock", 118, -112)
	at("Rock", 236, -118)
	at("Rock", 236, -236)
	at("Rock", 116, -238)
	sign("LAVA FIELDS", v + Vector3.yAxis * 52, Color3.fromRGB(255, 130, 60))

	-- E: the lake (water down to the bedrock), Talos's island and its causeway, a pier off the west shore, boats.
	for _, r in WATER do
		workspace.Terrain:FillBlock(CFrame.new((r[1] + r[2]) / 2, -CUBE / 2, (r[3] + r[4]) / 2), Vector3.new(r[2] - r[1], CUBE, r[4] - r[3]), Enum.Material.Water)
	end
	-- the island's and the causeway's own tiles stand in the water: clear it there again
	for _, r in DRY do
		workspace.Terrain:FillBlock(CFrame.new((r[1] + r[2]) / 2, -CUBE / 2, (r[3] + r[4]) / 2), Vector3.new(r[2] - r[1], CUBE, r[4] - r[3]), Enum.Material.Air)
	end
	landmark("Pier", function(add)
		add(c(158, 0.7, 40), Vector3.new(32, 0.6, 6), PLANK, Enum.Material.WoodPlanks)
		for _, x in { 146, 156, 166 } do
			for _, side in { -1, 1 } do
				add(c(x, -1.8, 40 + side * 2.4), Vector3.new(0.8, 4.4, 0.8), WOOD, Enum.Material.Wood) -- posts down to the bedrock
			end
		end
	end)
	for i, b in { { 206, 44, 0 }, { 168, -40, math.pi / 2 } } do
		SKINS[`Boat{i}`] = { pieces = { "Park_Boat" }, material = Enum.Material.WoodPlanks, boxes = {
			{ CFrame.new(0, 0.4, 0), Vector3.new(5, 1.6, 12) }, { CFrame.new(0, 1.4, 0), Vector3.new(4.6, 0.4, 1.4) },
		} }
		landmark(`Boat{i}`, function(add)
			add(CFrame.new(0, 0.4, 0), Vector3.new(5, 1.6, 12), Color3.fromRGB(196, 72, 52), Enum.Material.WoodPlanks)
			add(CFrame.new(0, 1.4, 0), Vector3.new(4.6, 0.4, 1.4), PLANK, Enum.Material.WoodPlanks) -- a seat
		end, CFrame.new(b[1], 0, b[2]) * CFrame.Angles(0, b[3], 0))
	end
	sign("LAKE", Vector3.new(196, 24, 50), Color3.fromRGB(110, 190, 255))

	-- SE: downtown, a 3 x 3 grid of blocks between streets (the rim tiles), a tower in the middle one.
	local TOWN = { Color3.fromRGB(184, 176, 164), Color3.fromRGB(132, 140, 156), Color3.fromRGB(170, 120, 96), Color3.fromRGB(96, 104, 120), Color3.fromRGB(200, 184, 150) }
	building("Office1", 102, 138, 102, 138, 34, TOWN[1])
	building("Office2", 164, 182, 100, 140, 56, TOWN[2])
	building("Office3", 186, 204, 100, 124, 26, TOWN[3])
	building("Office4", 228, 252, 100, 140, 20, TOWN[4])
	building("Skyscraper", 168, 200, 168, 200, 90, TOWN[4], function(add)
		add(c(184, 100, 184), Vector3.new(20, 20, 20), TOWN[2], CONCRETE) -- a setback crown
		add(c(184, 118, 184), Vector3.new(1, 16, 1), Color3.fromRGB(200, 200, 210), Enum.Material.Metal) -- the mast
	end)
	building("Office5", 228, 252, 164, 204, 44, TOWN[5])
	building("Office6", 100, 140, 228, 252, 24, TOWN[3])
	building("Office7", 164, 204, 228, 252, 30, TOWN[1])
	building("Office8", 228, 252, 228, 252, 62, TOWN[2])
	at("Fountain", 120, 184) -- the plaza block
	at("Bench", 120, 168)
	at("Bench", 120, 200, 2)
	at("Tree", 102, 166)
	at("Tree", 138, 202)
	for i, k in { { 190, 134, 0, Color3.fromRGB(210, 50, 50) }, { 200, 134, 0, Color3.fromRGB(60, 110, 210) }, { 152, 120, 0, Color3.fromRGB(240, 200, 60) },
		{ 216, 176, 0, Color3.new(0.92, 0.92, 0.92) }, { 120, 152, math.pi / 2, Color3.fromRGB(60, 160, 90) }, { 184, 216, math.pi / 2, Color3.fromRGB(30, 30, 34) } } do
		car(`Car{i}`, k[1], k[2], k[3], k[4])
	end
	sign("DOWNTOWN", Vector3.new(184, 132, 184), Color3.fromRGB(255, 220, 140))

	-- S: the city park (its pond is in WATER), trees round it, a gazebo, benches, flower beds; the
	-- Minotaur's hedge labyrinth beside the helipad.
	for _, t in { { -72, 176 }, { -40, 184 }, { -76, 214 }, { -24, 248 }, { 30, 180 }, { 60, 196 }, { 72, 244 }, { 26, 246 }, { -56, 248 }, { 44, 214 } } do
		at(t[1] % 3 == 0 and "Pine" or "Tree", t[1], t[2])
	end
	landmark("Gazebo", function(add)
		add(c(52, 0.3, 230), Vector3.new(12, 0.6, 12), PLAZA, Enum.Material.Slate)
		for _, sx in { -1, 1 } do
			for _, sz in { -1, 1 } do
				add(c(52 + sx * 5, 4.3, 230 + sz * 5), Vector3.new(1, 7.4, 1), MARBLE, Enum.Material.Marble)
			end
		end
		add(c(52, 8.5, 230), Vector3.new(13, 1, 13), ROOF, Enum.Material.Slate)
		add(c(52, 9.5, 230), Vector3.new(8, 1, 8), ROOF, Enum.Material.Slate)
	end)
	at("Bench", 24, 200, 1)
	at("Bench", -8, 232, 3)
	at("Bench", 40, 210)
	local FLOWERS = { Color3.fromRGB(230, 60, 90), Color3.fromRGB(250, 200, 50), Color3.fromRGB(150, 80, 220) }
	local beds = {}
	for i, f in { { -8, 192 }, { 24, 232 }, { -16, 204 }, { 36, 192 } } do
		table.insert(beds, { c(f[1], 0.5, f[2]), Vector3.new(6, 1, 3), DIRT, Enum.Material.Ground })
		table.insert(beds, { c(f[1], 1.2, f[2]), Vector3.new(5, 0.4, 2), FLOWERS[i % 3 + 1], SMOOTH })
	end
	boxes("FlowerBeds", beds)
	sign("CITY PARK", Vector3.new(8, 28, 216), Color3.fromRGB(140, 235, 150))
	-- the hedge labyrinth in front of the Minotaur's lair (Map.LAIRS: its pit x -83..-39, z 118..162, the gate
	-- at z 111): in at the north, a serpentine with dead ends, out at the gate. Hedges 6 high, butted, never
	-- overlapping (two faces in one place flicker); between the farm's silos (x < -90) and the helipad.
	local hedge = Color3.fromRGB(44, 112, 52)
	local maze = {}
	for _, w in { -- { x0, x1, z0, z1 }
		{ -89, -70, 86, 88 }, { -62, -34, 86, 88 }, -- the front, the way in between
		{ -89, -87, 88, 118 }, { -36, -34, 88, 118 }, -- the sides, up to the pit's corners
		{ -87, -48, 94, 96 }, { -74, -36, 102, 104 }, -- two rows: round the east end, then round the west
		{ -56, -54, 88, 94 }, { -80, -78, 96, 102 }, -- dead ends
	} do
		table.insert(maze, { c((w[1] + w[2]) / 2, 3, (w[3] + w[4]) / 2), Vector3.new(w[2] - w[1], 6, w[4] - w[3]), hedge, Enum.Material.Grass })
	end
	boxes("HedgeMaze", maze)

	-- SW: the farm, all in small pieces: a plank barn with a loft, stalls, sliding doors and a cupola; two
	-- silos of stacked rings; a windmill on a tapering tower; wheat, pumpkins and carrots on the field strips
	-- (the rim tiles); a fence with an open gate; hay, a tractor, a hen coop, a pig pen, a well, a scarecrow.
	local BARN = Color3.fromRGB(168, 46, 40)
	local BARN_DARK = Color3.fromRGB(140, 36, 32)
	local TRIM = Color3.new(0.95, 0.95, 0.95)
	local SHINGLE = { Color3.fromRGB(88, 60, 50), Color3.fromRGB(72, 50, 42) }
	local HAY = { Color3.fromRGB(222, 190, 96), Color3.fromRGB(206, 172, 80) }
	local TWINE = Color3.fromRGB(150, 116, 60)
	local IRON = Color3.fromRGB(70, 70, 76)
	local PLANKS, METAL, FABRIC = Enum.Material.WoodPlanks, Enum.Material.Metal, Enum.Material.Fabric
	-- box(add)(x, y, z, sx, sy, sz, color, material?): a box centred at (x, y, z), world space
	local function box(add)
		return function(x: number, y: number, z: number, sx: number, sy: number, sz: number, color: Color3, material: Enum.Material?)
			return add(c(x, y, z), Vector3.new(sx, sy, sz), color, material or PLANKS)
		end
	end
	-- a hay bale lying along x on the ground at (x, y0, z), two bands of twine round it
	local function bale(b, x: number, y0: number, z: number, color: Color3)
		b(x, y0 + 1.5, z, 6, 3, 4, color, FABRIC)
		for _, dx in { -1.6, 1.6 } do
			b(x + dx, y0 + 1.5, z, 0.3, 3.1, 4.1, TWINE, FABRIC)
		end
	end

	landmark("Barn", function(add)
		local b = box(add)
		local x0, x1, z0, z1, h = -140, -112, 120, 148, 12
		-- walls of 2-stud boards, two reds; the east wall has a door 10 wide and 9 high
		for i = 0, 13 do
			local u = x0 + 1 + i * 2
			local col = i % 2 == 0 and BARN or BARN_DARK
			b(u, h / 2, z0 + 0.5, 2, h, 1, col)
			b(u, h / 2, z1 - 0.5, 2, h, 1, col)
		end
		for i = 0, 12 do
			local w = z0 + 2 + i * 2
			local col = i % 2 == 0 and BARN_DARK or BARN
			b(x0 + 0.5, h / 2, w, 1, h, 2, col)
			if w > 128 and w < 140 then
				b(x1 - 0.5, 10.5, w, 1, 3, 2, col) -- over the door
			else
				b(x1 - 0.5, h / 2, w, 1, h, 2, col)
			end
		end
		for _, cx in { x0 - 0.2, x1 + 0.2 } do -- white corner posts
			for _, cz in { z0 - 0.2, z1 + 0.2 } do
				b(cx, h / 2, cz, 1.4, h, 1.4, TRIM, SMOOTH)
			end
		end
		-- the doorway's white frame, the doors slid open to either side on a rail
		b(-111.8, 9.3, 134, 0.4, 0.6, 11.2, TRIM, SMOOTH)
		b(-111.8, 4.5, 128.7, 0.4, 9, 0.6, TRIM, SMOOTH)
		b(-111.8, 4.5, 139.3, 0.4, 9, 0.6, TRIM, SMOOTH)
		b(-111.4, 9.8, 134, 0.4, 0.4, 24, IRON, METAL)
		for _, zc in { 125.4, 142.6 } do
			b(-111.8, 4.6, zc, 0.4, 9, 5.4, BARN_DARK)
			b(-111.4, 8.8, zc, 0.4, 0.6, 5.4, TRIM, SMOOTH)
			b(-111.4, 0.4, zc, 0.4, 0.6, 5.4, TRIM, SMOOTH)
			b(-111.4, 4.6, zc, 0.4, 0.6, 5.4, TRIM, SMOOTH)
			b(-111.4, 4.6, zc - 2.4, 0.4, 9, 0.6, TRIM, SMOOTH)
			b(-111.4, 4.6, zc + 2.4, 0.4, 9, 0.6, TRIM, SMOOTH)
			b(-111.4, 4.6, zc, 0.4, 9, 0.6, TRIM, SMOOTH)
		end
		-- windows on the long sides: a white frame, a dark pane, a white cross
		for _, side in { -1, 1 } do
			local face = if side < 0 then z0 else z1
			for _, wx in { -133, -119 } do
				b(wx, 6.5, face + side * 0.15, 3.8, 3.8, 0.3, TRIM, SMOOTH)
				b(wx, 6.5, face + side * 0.45, 3, 3, 0.3, GLASS, Enum.Material.Glass)
				b(wx, 6.5, face + side * 0.7, 0.3, 3, 0.2, TRIM, SMOOTH)
				b(wx, 6.5, face + side * 0.7, 3, 0.3, 0.2, TRIM, SMOOTH)
			end
		end
		-- gambrel roof: layers 2 high, narrowing, white edging on the gable ends
		for i, d in { 32, 29, 25, 20, 14, 8 } do
			local y = h + (i - 1) * 2 + 1
			b(-126, y, 134, 31, 2, d, SHINGLE[i % 2 + 1])
			b(-141.65, y, 134, 0.3, 2, d, TRIM, SMOOTH)
			b(-110.35, y, 134, 0.3, 2, d, TRIM, SMOOTH)
		end
		-- the loft door up the east gable, a hoist beam over it with a bale on the rope
		b(-110.3, 17, 134, 0.4, 6, 6, BARN_DARK)
		b(-110, 17, 134, 0.2, 6, 0.4, TRIM, SMOOTH)
		b(-110, 17, 134, 0.2, 0.4, 6, TRIM, SMOOTH)
		b(-108.5, 21, 134, 4, 0.8, 0.8, WOOD, Enum.Material.Wood)
		b(-107, 18.6, 134, 0.2, 4, 0.2, TWINE, FABRIC)
		b(-107, 16, 134, 2.4, 1.2, 1.6, HAY[1], FABRIC)
		-- cupola with louvres, a cap and a weather vane
		b(-126, 25.5, 134, 4, 3, 4, TRIM, SMOOTH)
		for _, y in { 25, 26.2 } do
			b(-126, y, 131.9, 3, 0.4, 0.2, IRON, SMOOTH)
			b(-126, y, 136.1, 3, 0.4, 0.2, IRON, SMOOTH)
			b(-128.1, y, 134, 0.2, 0.4, 3, IRON, SMOOTH)
			b(-123.9, y, 134, 0.2, 0.4, 3, IRON, SMOOTH)
		end
		b(-126, 27.4, 134, 5, 0.8, 5, SHINGLE[1])
		b(-126, 28.2, 134, 3, 0.8, 3, SHINGLE[2])
		b(-126, 30.1, 134, 0.3, 3, 0.3, IRON, METAL)
		b(-126, 30.4, 134, 2.4, 0.2, 0.2, IRON, METAL)
		b(-126, 30.4, 134, 0.2, 0.2, 2.4, IRON, METAL)
		b(-126, 31.4, 133.4, 0.2, 0.4, 2.6, IRON, METAL)
		b(-126, 31.4, 135, 0.2, 1, 0.6, IRON, METAL)
		-- inside: a loft over the west half on posts, a ladder up, bales on it; stalls with troughs
		b(-133, 7, 134, 12, 0.6, 26, Color3.fromRGB(150, 112, 74))
		for _, z in { 125, 134, 143 } do
			b(-127.5, 3.35, z, 1, 6.7, 1, WOOD, Enum.Material.Wood)
		end
		for _, z in { 131, 133 } do
			b(-126.8, 3.65, z, 0.4, 7.3, 0.4, WOOD, Enum.Material.Wood)
		end
		for y = 1.2, 6.2, 1.25 do
			b(-126.8, y, 132, 0.4, 0.3, 1.6, WOOD, Enum.Material.Wood)
		end
		bale(b, -135, 7.3, 124, HAY[1])
		bale(b, -135, 7.3, 128.2, HAY[2])
		bale(b, -135, 10.3, 126.1, HAY[1])
		bale(b, -134, 7.3, 144, HAY[2])
		for _, x in { -124, -118 } do
			b(x, 2.5, 143.5, 0.6, 5, 7, WOOD, Enum.Material.Wood)
		end
		for _, x in { -121, -115 } do
			b(x, 0.75, 146.2, 4, 1.5, 1.6, Color3.fromRGB(110, 74, 48))
		end
		-- the lean-to off the west end: posts, a roof, firewood stacked under it, a wheelbarrow
		for _, z in { 121.5, 128, 134.5 } do
			b(-147.5, 3.5, z, 1, 7, 1, WOOD, Enum.Material.Wood)
		end
		b(-144.5, 7.5, 128, 9, 1, 16, SHINGLE[1])
		for i = 0, 2 do
			for j = 0, 3 - i do
				b(-142, 0.5 + i, 123 + j * 1.1 + i * 0.55, 3, 1, 1, i % 2 == 0 and WOOD or Color3.fromRGB(100, 66, 40), Enum.Material.Wood)
			end
		end
		b(-144, 1.4, 131, 2, 1, 3, IRON, METAL)
		b(-144, 0.5, 129.4, 0.4, 1, 1, Color3.fromRGB(30, 30, 30), Enum.Material.Rubber)
		b(-144.8, 0.45, 132.4, 0.4, 0.9, 0.4, WOOD, Enum.Material.Wood)
		b(-143.2, 0.45, 132.4, 0.4, 0.9, 0.4, WOOD, Enum.Material.Wood)
	end)

	-- a silo of 2-stud columns round a circle, banded every 4, a stepped dome, a ladder on its east side
	local function silo(name: string, cx: number, cz: number, r: number, h: number, ladder: boolean)
		landmark(name, function(add)
			local b = box(add)
			local bands = { Color3.fromRGB(196, 198, 204), Color3.fromRGB(170, 174, 182), Color3.fromRGB(196, 198, 204), Color3.fromRGB(150, 60, 50) }
			for gx = -r + 1, r - 1, 2 do
				for gz = -r + 1, r - 1, 2 do
					local d = Vector2.new(gx, gz).Magnitude
					if d <= r and d > r - 2.3 then
						for y = 0, h - 4, 4 do
							b(cx + gx, y + 2, cz + gz, 2, 4, 2, bands[(y // 4) % #bands + 1], METAL)
						end
					end
				end
			end
			for k, rr in { r + 0.3, r - 1.5, math.max(r - 3, 1.5) } do
				for gx = -r + 1, r - 1, 2 do
					for gz = -r + 1, r - 1, 2 do
						if Vector2.new(gx, gz).Magnitude <= rr then
							b(cx + gx, h + (k - 1) * 1.5 + 0.75, cz + gz, 2, 1.5, 2, Color3.fromRGB(120, 124, 132), METAL)
						end
					end
				end
			end
			b(cx, h + 5, cz, 1, 1, 1, IRON, METAL) -- the vent
			if ladder then
				for _, dz in { -0.8, 0.8 } do
					b(cx + r + 0.2, h / 2, cz + dz, 0.4, h, 0.3, IRON, METAL)
				end
				for y = 1.5, h - 1, 1.5 do
					b(cx + r + 0.2, y, cz, 0.4, 0.25, 1.6, IRON, METAL)
				end
			end
		end)
	end
	silo("Silo", -104, 116, 5, 28, true)
	silo("Silo2", -94, 107, 4, 16, false)

	landmark("HayBales", function(add)
		local b = box(add)
		for row = 0, 2 do -- a pyramid of bales, three, two, one
			for k = 0, 2 - row do
				bale(b, -106 + k * 6.2 + row * 3.1, row * 3, 152, HAY[(k + row) % 2 + 1])
			end
		end
		bale(b, -103, 0, 157, HAY[2])
		bale(b, -107, 0, 126, HAY[1]) -- by the barn doors
		bale(b, -100, 0, 131, HAY[2])
	end)

	local fence = {}
	local function rail(x0: number, x1: number, z0: number, z1: number)
		for _, y in { 1.2, 2.4 } do
			table.insert(fence, { c((x0 + x1) / 2, y, (z0 + z1) / 2), Vector3.new(math.max(x1 - x0, 0.4), 0.4, math.max(z1 - z0, 0.4)), WOOD, Enum.Material.Wood })
		end
		local n = math.max(x1 - x0, z1 - z0) // 8
		for k = 0, n do
			local t = k / math.max(n, 1)
			table.insert(fence, { c(x0 + (x1 - x0) * t, 1.6, z0 + (z1 - z0) * t), Vector3.new(0.6, 3.2, 0.6), Color3.fromRGB(110, 72, 46), Enum.Material.Wood })
		end
	end
	rail(-240, -160, 112, 112)
	rail(-240, -160, 192, 192)
	rail(-240, -240, 112, 192)
	rail(-160, -160, 112, 144) -- the gate: open between z 144 and 160
	rail(-160, -160, 160, 192)
	for _, z in { 144, 160 } do -- its two leaves, swung out
		for _, y in { 0.8, 1.8, 2.8 } do
			table.insert(fence, { c(-155.7, y, z), Vector3.new(8, 0.4, 0.4), PLANK, PLANKS })
		end
		table.insert(fence, { c(-151.9, 1.6, z), Vector3.new(0.4, 3.2, 0.4), PLANK, PLANKS })
		table.insert(fence, { c(-155.7, 1.8, z), Vector3.new(0.4, 2.4, 0.4), PLANK, PLANKS })
	end
	boxes("Fence", fence)

	-- the field strips (rimLook): wheat on the green ones, pumpkins and carrots on the dirt
	landmark("Crops", function(add)
		local b = box(add)
		local rng = Random.new(5)
		local WHEAT, STALK = Color3.fromRGB(226, 196, 92), Color3.fromRGB(150, 168, 70)
		for _, sx in { -232, -200, -168 } do
			for _, dx in { -5, 0, 5 } do
				for z = 114.5, 190, 3 do
					local x = sx + dx + rng:NextNumber(-0.4, 0.4)
					local h = rng:NextNumber(2.2, 3.4)
					if (sx == -168 and z > 142 and z < 162) or (sx == -200 and dx == 0 and z > 167 and z < 177) then
						continue -- the way in from the gate, the scarecrow's spot
					end
					local p = b(x, h / 2, z, 1.2, h, 1.2, STALK:Lerp(WHEAT, rng:NextNumber(0.4, 1)), Enum.Material.Grass)
					p.CanCollide = false -- walk through the wheat
				end
			end
		end
		for _, dx in { -4, 4 } do
			for z = 116, 188, 6 do
				if rng:NextNumber() < 0.15 then
					continue
				end
				local x, s = -216 + dx + rng:NextNumber(-0.6, 0.6), rng:NextNumber(1.6, 2.6)
				b(x, s * 0.35, z, s, s * 0.7, s, Color3.fromRGB(230, 120, 30):Lerp(Color3.fromRGB(250, 160, 40), rng:NextNumber()), SMOOTH)
				b(x, s * 0.7 + 0.3, z, 0.4, 0.6, 0.4, Color3.fromRGB(90, 110, 40), SMOOTH)
				b(x + s * 0.5 + 0.7, 0.1, z + rng:NextNumber(-0.6, 0.6), 1.4, 0.2, 1.4, Color3.fromRGB(60, 130, 50), Enum.Material.Grass)
			end
		end
		for _, dx in { -4, 4 } do
			for z = 115, 190, 3 do
				local x = -184 + dx + rng:NextNumber(-0.3, 0.3)
				b(x, 0.2, z, 0.8, 0.4, 0.8, Color3.fromRGB(236, 120, 40), SMOOTH)
				local lh = rng:NextNumber(0.6, 1.2)
				local leaf = b(x, 0.4 + lh / 2, z, 0.5, lh, 0.5, Color3.fromRGB(70, 150, 50), Enum.Material.Grass)
				leaf.CanCollide = false
			end
		end
	end)

	landmark("Scarecrow", function(add)
		local b = box(add)
		b(-200, 3.5, 172, 0.6, 7, 0.6, WOOD, Enum.Material.Wood)
		b(-200, 5.3, 172, 5, 0.5, 0.5, WOOD, Enum.Material.Wood)
		b(-200, 4.8, 172, 2, 2.6, 1.2, Color3.fromRGB(60, 90, 160), FABRIC)
		b(-197.2, 5.3, 172, 0.6, 0.6, 0.6, HAY[1], FABRIC)
		b(-202.8, 5.3, 172, 0.6, 0.6, 0.6, HAY[1], FABRIC)
		b(-200, 7.8, 172, 1.6, 1.6, 1.6, Color3.fromRGB(200, 170, 120), FABRIC)
		b(-200, 8.75, 172, 2.8, 0.3, 2.8, Color3.fromRGB(120, 90, 50), FABRIC)
		b(-200, 9.4, 172, 1.6, 1, 1.6, Color3.fromRGB(120, 90, 50), FABRIC)
	end)

	landmark("Tractor", function(add) -- facing east
		local b = box(add)
		local RED, TYRE, HUB = Color3.fromRGB(200, 40, 36), Color3.fromRGB(30, 30, 32), Color3.fromRGB(240, 200, 50)
		for _, side in { -1, 1 } do
			b(-132, 2.2, 172 + side * 2.6, 4.4, 4.4, 1.4, TYRE, Enum.Material.Rubber)
			b(-132, 2.2, 172 + side * 3.4, 1.6, 1.6, 0.2, HUB, SMOOTH)
			b(-132, 4.6, 172 + side * 2.6, 4.6, 0.4, 1.6, RED, METAL)
			b(-126.5, 1.2, 172 + side * 2, 2.4, 2.4, 1, TYRE, Enum.Material.Rubber)
			b(-126.5, 1.2, 172 + side * 2.6, 1, 1, 0.2, HUB, SMOOTH)
		end
		b(-132, 2.2, 172, 0.8, 0.8, 6.6, IRON, METAL)
		b(-131.5, 3.4, 172, 3, 1.6, 3.8, RED, METAL)
		b(-127.5, 3.2, 172, 5, 2, 2.6, RED, METAL)
		b(-124.9, 3.2, 172, 0.2, 1.6, 2, IRON, METAL)
		b(-124.9, 3.8, 171.3, 0.2, 0.4, 0.4, HUB, Enum.Material.Neon)
		b(-124.9, 3.8, 172.7, 0.2, 0.4, 0.4, HUB, Enum.Material.Neon)
		b(-126.5, 5.7, 172.8, 0.4, 3, 0.4, IRON, METAL)
		b(-132.2, 4.9, 172, 1.4, 1.4, 1.4, Color3.fromRGB(40, 40, 44), FABRIC)
		b(-130.4, 5, 172, 0.3, 1.6, 0.3, IRON, METAL)
		b(-130.4, 5.9, 172, 1.2, 0.2, 1.2, IRON, METAL)
	end)

	landmark("Coop", function(add)
		local b = box(add)
		local WALL = Color3.fromRGB(214, 190, 150)
		for _, sx in { -1, 1 } do
			for _, sz in { -1, 1 } do
				b(-112 + sx * 2.6, 1, 200 + sz * 2.1, 0.6, 2, 0.6, WOOD, Enum.Material.Wood)
			end
		end
		b(-112, 4, 200, 6, 4, 5, WALL)
		b(-112, 6.3, 200, 7, 0.6, 6, SHINGLE[1])
		b(-112, 6.9, 200, 5, 0.6, 6, SHINGLE[2])
		b(-112, 7.5, 200, 3, 0.6, 6, SHINGLE[1])
		b(-108.9, 3, 200, 0.2, 1.6, 1.2, IRON, SMOOTH) -- the hatch, steps down from it
		for k = 0, 2 do
			local sh = (3 - k) * 0.7
			b(-108.6 + k * 0.8, sh / 2, 200, 0.8, sh, 1.2, PLANK)
		end
		-- the run: a low fence of posts and rails east of the coop
		for _, p in { { -106, 194 }, { -96, 194 }, { -96, 206 }, { -106, 206 }, { -101, 194 }, { -101, 206 }, { -96, 200 } } do
			b(p[1], 1, p[2], 0.4, 2, 0.4, WOOD, Enum.Material.Wood)
		end
		b(-101, 1.6, 194, 10, 0.2, 0.2, WOOD, Enum.Material.Wood)
		b(-101, 1.6, 206, 10, 0.2, 0.2, WOOD, Enum.Material.Wood)
		b(-96, 1.6, 200, 0.2, 0.2, 12, WOOD, Enum.Material.Wood)
		for i, h in { { -103, 198, 0 }, { -99, 202, 1 }, { -101, 196.5, 2 }, { -98, 198, 3 }, { -110, 204, 1 } } do
			local x, z, turn = h[1], h[2], h[3]
			local fx, fz = ({ 0, 1, 0, -1 })[turn + 1], ({ -1, 0, 1, 0 })[turn + 1]
			local white = if i % 2 == 0 then Color3.fromRGB(150, 90, 50) else Color3.new(0.95, 0.95, 0.93)
			b(x, 0.5, z, if fx ~= 0 then 1.4 else 1, 1, if fz ~= 0 then 1.4 else 1, white, SMOOTH)
			b(x + fx * 0.6, 1.3, z + fz * 0.6, 0.6, 0.6, 0.6, white, SMOOTH)
			b(x + fx * 0.6, 1.75, z + fz * 0.6, 0.2, 0.3, 0.2, Color3.fromRGB(220, 40, 40), SMOOTH)
			b(x + fx * 1, 1.3, z + fz * 1, 0.2, 0.2, 0.2, Color3.fromRGB(240, 160, 30), SMOOTH)
		end
	end)

	landmark("PigPen", function(add)
		local b = box(add)
		b(-146, 0.1, 214, 10, 0.2, 8, Color3.fromRGB(96, 66, 44), Enum.Material.Mud)
		for _, p in { { -152, 209 }, { -146, 209 }, { -140, 209 }, { -152, 219 }, { -146, 219 }, { -140, 219 }, { -152, 214 }, { -140, 214 } } do
			b(p[1], 1.3, p[2], 0.6, 2.6, 0.6, WOOD, Enum.Material.Wood)
		end
		for _, y in { 1, 2.1 } do
			b(-146, y, 209, 12, 0.4, 0.3, WOOD, Enum.Material.Wood)
			b(-146, y, 219, 12, 0.4, 0.3, WOOD, Enum.Material.Wood)
			b(-152, y, 214, 0.3, 0.4, 10, WOOD, Enum.Material.Wood)
			b(-140, y, 214, 0.3, 0.4, 10, WOOD, Enum.Material.Wood)
		end
		b(-146, 0.6, 217.6, 4, 1, 1.2, Color3.fromRGB(110, 74, 48))
		local PINK, SNOUT = Color3.fromRGB(240, 170, 170), Color3.fromRGB(220, 130, 140)
		for _, p in { { -148.5, 212.5, 1 }, { -143, 215, -1 } } do
			local x, z, f = p[1], p[2], p[3]
			for _, lx in { -0.7, 0.7 } do
				for _, lz in { -1, 1 } do
					b(x + lx, 0.2, z + lz, 0.5, 0.4, 0.5, PINK, SMOOTH)
				end
			end
			b(x, 1.2, z, 2.2, 1.6, 3.2, PINK, SMOOTH)
			b(x, 1.4, z + f * 2.1, 1.6, 1.4, 1, PINK, SMOOTH)
			b(x, 1.2, z + f * 2.75, 0.8, 0.6, 0.3, SNOUT, SMOOTH)
			b(x - 0.5, 2.3, z + f * 2.1, 0.4, 0.4, 0.2, SNOUT, SMOOTH)
			b(x + 0.5, 2.3, z + f * 2.1, 0.4, 0.4, 0.2, SNOUT, SMOOTH)
		end
	end)

	landmark("Well", function(add)
		local b = box(add)
		local rng = Random.new(9)
		for course = 0, 1 do
			for gx = -1, 1 do
				for gz = -1, 1 do
					if gx ~= 0 or gz ~= 0 then
						b(-172 + gx * 1.6, 0.8 + course * 1.6, 236 + gz * 1.6, 1.6, 1.6, 1.6, shade(rng, STONE, 0.15), Enum.Material.Cobblestone)
					end
				end
			end
		end
		b(-172, 2, 236, 1.6, 0.4, 1.6, Color3.fromRGB(50, 110, 170), Enum.Material.Glass)
		for _, dx in { -1.6, 1.6 } do
			b(-172 + dx, 4.7, 236, 0.5, 3, 0.5, WOOD, Enum.Material.Wood)
		end
		b(-172, 6.45, 236, 5.4, 0.5, 3, SHINGLE[1])
		b(-172, 6.95, 236, 3.8, 0.5, 2, SHINGLE[2])
		b(-172, 5.6, 236, 3.7, 0.3, 0.3, WOOD, Enum.Material.Wood)
		b(-172, 4.6, 236, 0.15, 1.7, 0.15, TWINE, FABRIC)
		b(-172, 3.35, 236, 0.8, 0.8, 0.8, Color3.fromRGB(110, 74, 48))
	end)

	landmark("Windmill", function(add)
		local b = box(add)
		local wx, wz = -200, 224
		for k, s in { 10, 9, 8, 7, 6, 5 } do -- a tower narrowing upward, stone at the foot
			local y = (k - 1) * 5
			b(wx, y + 2.5, wz, s, 5, s, if k == 1 then Color3.fromRGB(150, 146, 140) elseif k % 2 == 0 then Color3.fromRGB(226, 218, 200) else Color3.fromRGB(240, 234, 220), if k == 1 then Enum.Material.Cobblestone else PLANKS)
			if k > 1 then -- a window, round the tower from storey to storey
				local f = ({ { 0, -1 }, { 1, 0 }, { 0, 1 }, { -1, 0 } })[k % 4 + 1]
				b(wx + f[1] * (s / 2 + 0.1), y + 2.5, wz + f[2] * (s / 2 + 0.1), if f[1] ~= 0 then 0.2 else 1.4, 2, if f[2] ~= 0 then 0.2 else 1.4, GLASS, Enum.Material.Glass)
			end
		end
		b(wx, 2, wz - 5.1, 2.4, 4, 0.2, Color3.fromRGB(70, 46, 34)) -- the door
		for i, p in { { -203, 217.5 }, { -197.5, 217.8 }, { -196.4, 218.6 } } do -- flour sacks by it
			b(p[1], 0.7, p[2], 1.2, 1.4, 1, if i == 2 then Color3.fromRGB(220, 210, 190) else Color3.new(0.94, 0.93, 0.9), FABRIC)
		end
		-- a balcony round the third storey, a rail on posts
		b(wx, 15.3, wz, 12, 0.6, 12, PLANK)
		for _, sx in { -1, 1 } do
			for _, sz in { -1, 1 } do
				b(wx + sx * 5.8, 16.35, wz + sz * 5.8, 0.4, 1.5, 0.4, WOOD, Enum.Material.Wood)
			end
			b(wx + sx * 5.8, 17.2, wz, 0.3, 0.3, 12, WOOD, Enum.Material.Wood)
			b(wx, 17.2, wz + sx * 5.8, 12, 0.3, 0.3, WOOD, Enum.Material.Wood)
		end
		-- the cap
		b(wx, 31, wz, 7, 2, 7, SHINGLE[1])
		b(wx, 33, wz, 5, 2, 5, SHINGLE[2])
		b(wx, 35, wz, 3, 2, 3, SHINGLE[1])
		b(wx, 36.6, wz, 0.6, 1.2, 0.6, IRON, METAL)
		-- hub and four sails on the north face: a spar each, slats down one side of it, an edge rail
		b(wx, 27, 219.5, 2, 2, 4, WOOD, Enum.Material.Wood)
		local SAIL = Color3.new(0.95, 0.95, 0.95)
		local zs = 217.2
		b(wx, 34, zs, 1, 12, 0.6, SAIL) -- up, slats east
		b(wx, 20, zs, 1, 12, 0.6, SAIL) -- down, slats west
		b(wx + 7, 27, zs, 12, 1, 0.6, SAIL) -- east, slats down
		b(wx - 7, 27, zs, 12, 1, 0.6, SAIL) -- west, slats up
		for k = 0, 4 do
			local t = 30 + k * 2.2
			b(wx + 2, t, zs, 3, 0.3, 0.3, PLANK)
			b(wx - 2, 54 - t, zs, 3, 0.3, 0.3, PLANK)
			b(wx + t - 27 + 1, 25, zs, 0.3, 3, 0.3, PLANK)
			b(wx - (t - 27) - 1, 29, zs, 0.3, 3, 0.3, PLANK)
		end
		b(wx + 3.65, 34.4, zs, 0.3, 11, 0.3, PLANK)
		b(wx - 3.65, 19.6, zs, 0.3, 11, 0.3, PLANK)
		b(wx + 7.6, 23.35, zs, 11, 0.3, 0.3, PLANK)
		b(wx - 7.6, 30.65, zs, 11, 0.3, 0.3, PLANK)
	end)
	sign("FARM", Vector3.new(-170, 30, 150), Color3.fromRGB(255, 200, 120))

	-- W: the forest, trees and pines on a jittered grid round a log cabin with a campfire; rocks.
	local rng = Random.new(19)
	for gx = -244, -180, 16 do
		for gz = -80, 80, 16 do
			local x, z = gx + rng:NextInteger(-2, 2), gz + rng:NextInteger(-2, 2)
			if rng:NextNumber() < 0.3 or (x > -240 and x < -196 and z > 22 and z < 66) then
				continue -- a clearing, and the cabin's
			end
			local kind = rng:NextNumber() < 0.5 and "Pine" or "Tree"
			if math.abs(z) < 24 or (gx == -244 and math.abs(z) < 74) then
				continue -- the road to the military base, the sandbags at its gate
			end
			at(kind, x, z)
		end
	end
	for i, t in { { -110, -64 }, { -118, 62 }, { -100, 72 }, { -160, -34 }, { -146, 38 }, { -132, -44 }, { -164, 56 }, { -120, 32 }, { -148, -62 }, { -106, -36 } } do
		at(if i % 3 == 0 then "Pine" else "Tree", t[1], t[2]) -- thinning out toward the arena, either side of the road
	end
	landmark("Cabin", function(add)
		local logs = Color3.fromRGB(110, 72, 46)
		add(c(-222, 4, 38), Vector3.new(20, 8, 16), logs, Enum.Material.Wood)
		for i, d in { 18, 13, 8, 3 } do
			add(c(-222, 8 + i * 1.5 - 0.75, 38), Vector3.new(22, 1.5, d), Color3.fromRGB(70, 46, 34), Enum.Material.WoodPlanks)
		end
		add(c(-211.9, 3.5, 38), Vector3.new(0.2, 7, 4), Color3.fromRGB(56, 36, 26), Enum.Material.WoodPlanks) -- the door
		add(c(-233.5, 7, 42), Vector3.new(3, 14, 3), STONE, Enum.Material.Cobblestone) -- a chimney up the west end, off centre
		add(c(-216, 1, 47), Vector3.new(6, 2, 2), WOOD, Enum.Material.Wood) -- a woodpile
		add(c(-217, 2.5, 47), Vector3.new(3, 1, 2), WOOD, Enum.Material.Wood)
	end)
	landmark("Campfire", function(add)
		add(c(-204, 0.4, 52), Vector3.new(5, 0.8, 1), WOOD, Enum.Material.Wood)
		local log = add(c(-204, 0.4, 52), Vector3.new(1, 0.8, 5), WOOD, Enum.Material.Wood)
		local fire = Instance.new("Fire")
		fire.Size, fire.Heat = 5, 8
		fire.Parent = log
		local light = Instance.new("PointLight")
		light.Color, light.Range, light.Brightness = Color3.fromRGB(255, 160, 80), 22, 2
		light.Parent = log
	end)
	at("Rock", -190, -64)
	at("Rock", -244, 76)
	sign("FOREST", Vector3.new(-212, 32, -16), Color3.fromRGB(120, 200, 110))

	-- N, past the Myth Yard pits: the ruins of two temples, columns standing, broken and fallen.
	local function ruin(name: string, x0: number, x1: number, z0: number, z1: number, heights: { number })
		landmark(name, function(add)
			add(c((x0 + x1) / 2, 1, (z0 + z1) / 2), Vector3.new(x1 - x0, 2, z1 - z0), MARBLE, Enum.Material.Marble)
			local n = #heights
			for i, h in heights do
				local x = x0 + 4 + (x1 - x0 - 8) * (i - 1) / math.max(n - 1, 1)
				for _, z in { z0 + 4, z1 - 4 } do
					local hh = if z == z0 + 4 then h else heights[n - i + 1]
					if hh > 0 then
						add(c(x, 2 + hh / 2, z), Vector3.new(2.6, hh, 2.6), MARBLE, Enum.Material.Marble)
					end
				end
			end
			-- a lintel left on the first two columns of the front row, if they both still stand full height
			if heights[1] >= 16 and heights[2] >= 16 then
				local xa, xb = x0 + 4, x0 + 4 + (x1 - x0 - 8) / math.max(n - 1, 1)
				add(c((xa + xb) / 2, 19, z0 + 4), Vector3.new(xb - xa + 2.6, 2, 3), MARBLE, Enum.Material.Marble)
			end
			add(c((x0 + x1) / 2 + 6, 3.3, (z0 + z1) / 2), Vector3.new(14, 2.6, 2.6), MARBLE, Enum.Material.Marble) -- a fallen column
		end)
	end
	ruin("TempleWest", -120, -60, -246, -216, { 16, 16, 9, 16, 4, 16 })
	ruin("TempleEast", 54, 106, -246, -218, { 16, 6, 16, 11, 16 })
	sign("RUINS", Vector3.new(-90, 32, -231), Color3.fromRGB(240, 220, 170))

	-- NW, behind the rooftops: a water tower on four legs (shoot a leg out and it comes down) and cars.
	landmark("WaterTower", function(add)
		for _, sx in { -1, 1 } do
			for _, sz in { -1, 1 } do
				add(c(-215 + sx * 5, 12, -226 + sz * 5), Vector3.new(1.6, 24, 1.6), Color3.fromRGB(110, 70, 50), Enum.Material.Metal)
			end
		end
		add(c(-215, 29, -226), Vector3.new(14, 10, 14), Color3.fromRGB(150, 160, 170), Enum.Material.Metal)
		add(c(-215, 35, -226), Vector3.new(10, 2, 10), Color3.fromRGB(110, 118, 128), Enum.Material.Metal)
	end)
	car("Car7", -180, -230, 0.4, Color3.fromRGB(240, 140, 40))
	car("Car8", -172, -214, -0.3, Color3.fromRGB(80, 80, 90))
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
	add("Atmosphere", { Density = 0.28, Offset = 0.12, Color = Color3.fromRGB(255, 214, 170), Decay = Color3.fromRGB(120, 92, 112), Glare = 0.35, Haze = 1.4 })
	add("BloomEffect", { Intensity = 0.55, Size = 24, Threshold = 1.5 })
	add("SunRaysEffect", { Intensity = 0.06, Spread = 0.55 })
	add("ColorCorrectionEffect", { Saturation = 0.15, Contrast = 0.08, TintColor = Color3.fromRGB(255, 248, 240) })
end

-- `hurt(model, damage, velocity, kind?)`: the server's hazard (lava burns players and dummies through it).
function Map.build(hurt: (Model, number, Vector3, string?) -> ())
	lighting()
	local bedrock = workspace:FindFirstChild("Baseplate") :: BasePart?
	if bedrock then -- crater floor: sits one cube below the grass
		bedrock.Position = Vector3.new(0, -CUBE - bedrock.Size.Y / 2, 0)
		bedrock.Color = Color3.fromRGB(41, 38, 43)
	end
	-- floor = CUBE tiles (1.6k parts) that split into thin TILE columns where hit, so craters still
	-- come out round, full depth so they stay deep
	local count = math.round(HALF * 2 / CUBE)
	local column = Vector3.new(TILE, CUBE, TILE)
	for ix = 0, count - 1 do
		for iz = 0, count - 1 do
			local position = Vector3.new(-HALF + (ix + 0.5) * CUBE, -CUBE / 2, -HALF + (iz + 0.5) * CUBE)
			local color, material = floorLook(position.X, position.Z, ix * 3, iz * 3)
			-- nothing under the floor to shade, and thousands of shadow casters cost the client every frame
			Map.tile(Vector3.new(CUBE, CUBE, CUBE), position, color, material, column).CastShadow = false
		end
	end
	-- the grass round the arena out to the edge of the 512 baseplate: floor tiles like the arena's (into
	-- `rim`), 16 studs and 2-stud columns where hit
	local function rimTile(x: number, z: number)
		local position = Vector3.new(x + 8, -CUBE / 2, z + 8)
		local color, material, lava = rimLook(position.X, position.Z)
		local p = block(Vector3.new(16, CUBE, 16), position, color, material, rim)
		p:SetAttribute("Piece", Vector3.new(TILE * 2, CUBE, TILE * 2))
		p:SetAttribute("Lava", lava) -- standing on it burns (lavaLoop); its pieces keep it
		p.CastShadow = false
	end
	for x = -256, 240, 16 do
		for z = -256, 240, 16 do
			if math.abs(x + 8) < HALF and math.abs(z + 8) < HALF then
				continue -- the arena's own floor
			end
			if wet(x + 8, z + 8) then
				continue -- the lake and the pond: water down to the bedrock (districts fills it)
			end
			rimTile(x, z)
		end
	end
	for x = WEST[1], WEST[2] - 16, 16 do
		for z = WEST[3], WEST[4] - 16, 16 do
			rimTile(x, z)
		end
	end
	if bedrock then -- under it too; a folder deeper than what blasts break, as the hangar
		local under = Instance.new("Folder")
		under.Name = "WestBedrock"
		local height = bedrock.Size.Y
		block(Vector3.new(WEST[2] - WEST[1], height, WEST[4] - WEST[3]), Vector3.new((WEST[1] + WEST[2]) / 2, -CUBE - height / 2, 0),
			bedrock.Color, bedrock.Material, under)
		under.Parent = folder
	end

	local function at(kind: string, x: number, z: number, turns: number?)
		buildStructure(kind, CFrame.new(x, 0, z) * CFrame.Angles(0, (turns or 0) * math.pi / 2, 0))
	end
	-- Mayhem Park 2.0 (the props are Blender models, see arenaSkin). Plaza: a ring of lamps, the hero
	-- statue at its north end facing the spawn, advertising columns on the diagonals as cover
	for i = 1, 8 do
		local angle = (i + 0.5) / 8 * math.pi * 2
		at("Lamp", math.round(math.cos(angle) * 20 / 2) * 2, math.round(math.sin(angle) * 20 / 2) * 2)
	end
	at("Statue", 0, -40, 2)
	-- (the SW one a step further out, 8 clear of the hydraulic press's east side)
	for _, d in { { 24, 24 }, { -20, 28 }, { 24, -24 }, { -24, -24 } } do
		at("AdColumn", d[1], d[2])
	end
	-- park gates on the four paths out
	at("ParkGate", 0, 72)
	at("ParkGate", 0, -72)
	at("ParkGate", 72, 0, 1)
	at("ParkGate", -72, 0, 1)
	-- town (NE): houses and a corner cafe either side of the street at x = 52, doors onto it
	at("HouseA", 38, -36, 3)
	at("Shop", 38, -64, 3)
	at("HouseB", 66, -36, 1)
	at("HouseC", 66, -64, 1)
	-- park (NW): the fountain, benches round it, oaks in two greens and an autumn one, a pine, an ice-cream kiosk
	at("Fountain", -48, -48)
	at("Bench", -48, -34, 2)
	at("Bench", -34, -48, 1)
	at("Bench", -62, -48, 3)
	for i, t in { { -38, -24 }, { -68, -28 }, { -28, -70 }, { -70, -70 }, { -52, -72 }, { -74, -58 } } do
		at(if i == 4 then "ParkPine" else ({ "OakA", "OakB", "OakC" })[i % 3 + 1], t[1], t[2])
	end
	at("Kiosk", -28, -38, 1)
	-- the boxing ring (SW), cover beside it: the wall on its west side and the oak in the corner past it, so
	-- the hydraulic press north of the ring has room to walk round (10 behind it, 8 at its sides)
	boxingRing(CFrame.new(-50, 0, 51))
	at("Wall", -70, 47, 1) -- x -76..-68, z 33..61
	at("Rock", -30, 72)
	at("OakB", -72, 72)
	-- building site (SE): two scaffolds, a tower crane swinging its load over them, a cement mixer, crates
	at("Scaffold", 44, 56)
	at("Scaffold", 66, 34, 1)
	at("Crane", 70, 70)
	at("Mixer", 50, 72)
	at("Crates", 30, 40)
	at("Tower", 30, 70)
	at("Rock", 40, 26)
	-- movement: flats at the town's west end (an alley to the houses, a step up from their roofs), steps up
	-- east of the plaza toward the scaffold's top deck. (The walled alley west of the plaza made way for the
	-- hydraulic press, server/HydraulicPress.)
	at("Apartment", 18, -64) -- east of the north gate
	at("Steps", 46, 14) -- x 24..68, clear of the pillar and the east arch; top 16, 9 short of the scaffold's 26 deck

	-- the landmarks on the rim: structures too (landmark), they break like the rest ------------------
	-- N: launch ramp, 30 up over 70, its top facing the pools further north. It does not break (fixed): the cars
	-- drive up it. The plate's top runs from the ground at its foot (no lip for a wheel to crash into) to 30 up.
	local rise, run = 30, 70
	local tilt = math.atan2(rise, run)
	local plate = block(Vector3.new(30, 2, math.sqrt(rise * rise + run * run)), Vector3.zero, Color3.fromRGB(240, 122, 58),
		Enum.Material.DiamondPlate, nil :: any)
	plate.CFrame = CFrame.new(0, rise / 2, -110 - run / 2) * CFrame.Angles(tilt, 0, 0) * CFrame.new(0, -1, 0)
	local legs = {}
	for _, x in { -12, 12 } do
		table.insert(legs, block(Vector3.new(3, rise - 2, 3), Vector3.new(x, (rise - 2) / 2, -110 - run + 2),
			Color3.fromRGB(110, 60, 30), Enum.Material.Metal, nil :: any))
	end
	fixed("LaunchRamp", { plate, table.unpack(legs) })
	sign("LAUNCH RAMP", Vector3.new(0, 40, -150), Color3.fromRGB(255, 160, 90))
	-- E: a crashed meteor where the parkour canyon's north walls stood (the canyon is gone), nose down in the grass,
	-- clear of the way between the arena and the causeway to Talos's island (z -20..20)
	meteor(CFrame.new(112, METEOR_Y, -50) * CFrame.Angles(0, 2.0, 0) * CFrame.Angles(-0.2, 0, 0.12)) -- front toward the spawn
	-- W, past the forest: the military hangar in its base, its gate toward the arena (x -300), its back at x -392
	hangar(CFrame.new(-346, 0, 0) * CFrame.Angles(0, -math.pi / 2, 0))
	-- the fighter jet (server/Jet) hovers over the road just out of the base's gate, nose toward the arena, over the pines
	-- either side (16 high; the gate posts and the hangar's roof are in the way nearer the base)
	Map.pads.ARENA.jet = { CFrame.lookAt(Vector3.new(-200, 17, 0), Vector3.new(0, 17, 0)) }
	sign("MILITARY HANGAR", Vector3.new(-300, 46, 0), Color3.fromRGB(170, 200, 110))
	-- NW: rooftops, west of the Myth Yard pits (they reach x = -134). Roofs stepping up westward 6 at
	-- a time (a jump and a mantle each, 8 apart); two long blocks with a 10-stud alley between them to
	-- run wall to wall; a tower behind them, 50 up, climbed by balconies 6 apart, to jump off.
	local CONCRETE = { Color3.fromRGB(176, 166, 150), Color3.fromRGB(150, 118, 102), Color3.fromRGB(120, 128, 142), Color3.fromRGB(196, 152, 112) }
	for i, h in { 10, 16, 22, 28 } do -- 18 x 18, west from x = -143
		local x1 = -143 - (i - 1) * 26
		building(`Roof{i}`, x1 - 18, x1, -124, -106, h, CONCRETE[i])
	end
	landmark("Dumpster", function(add) -- to vault onto the first roof
		add(CFrame.new(-140, 2, -115), Vector3.new(4, 4, 8), Color3.fromRGB(52, 110, 74), Enum.Material.Metal)
	end)
	building("AlleyNorth", -240, -150, -146, -134, 26, Color3.fromRGB(140, 96, 84)) -- the alley, z -156..-146
	building("AlleySouth", -240, -150, -168, -156, 26, Color3.fromRGB(128, 120, 112))
	building("RoofTower", -205, -185, -195, -175, 50, Color3.fromRGB(112, 118, 134), function(add)
		for i, top in { 32, 38, 44 } do -- balconies on its alley side, zigzag
			add(CFrame.new(i % 2 == 1 and -199 or -191, top - 0.5, -173.5), Vector3.new(6, 1, 3), Color3.fromRGB(60, 62, 72), Enum.Material.DiamondPlate)
		end
	end)
	sign("ROOFTOPS", Vector3.new(-192, 62, -150), Color3.fromRGB(255, 170, 120))
	-- the rest of the rim: lava fields, the lake, downtown, the park and the maze, the farm, the forest, ruins
	districts(at)
	require(script.Parent.MilitaryBase)({ landmark = landmark, at = at, car = car } :: any)
	lavaLoop(hurt)
	-- round the whole of it, on the edge of the ground (the rim and the base's strip out west): a low concrete barrier,
	-- and over it an invisible wall BARRIER_HIGH up, so nobody (driving, flung, flying low) goes off into the void
	local barrier = {}
	for _, r in { { 254, 256, -256, 256 }, { -256, 256, -256, -254 }, { -256, 256, 254, 256 }, { -256, -254, -256, -142 },
		{ -256, -254, 142, 256 }, { -432, -254, -144, -142 }, { -432, -254, 142, 144 }, { -432, -430, -144, 144 } } do
		local size, mid = Vector3.new(r[2] - r[1], 0, r[4] - r[3]), Vector3.new((r[1] + r[2]) / 2, 0, (r[3] + r[4]) / 2)
		table.insert(barrier, block(size + Vector3.yAxis * 4, mid + Vector3.yAxis * 2, Color3.fromRGB(196, 186, 168), Enum.Material.Concrete, nil :: any))
		table.insert(barrier, block(size + Vector3.new(0.2, 1, 0.2), mid + Vector3.yAxis * 4.5, Color3.fromRGB(255, 196, 40), Enum.Material.SmoothPlastic, nil :: any))
		local wall = block(size + Vector3.yAxis * BARRIER_HIGH, mid + Vector3.yAxis * (5 + BARRIER_HIGH / 2), Color3.new(), Enum.Material.SmoothPlastic, nil :: any)
		wall.Transparency, wall.CanQuery, wall.CanTouch, wall.CastShadow = 1, false, false, false
		table.insert(barrier, wall)
	end
	fixed("Barrier", barrier)
	-- S: the helipad, stairs toward the arena and west; clear of the Minotaur's dungeon
	Map.helipad(CFrame.new(8, 0, 137), 1, "ARENA")
	sign("HELIPAD", Vector3.new(8, 30, 137), Color3.fromRGB(255, 200, 30))
	-- zone names inside the arena
	sign("TOWN", Vector3.new(52, 22, -50), Color3.fromRGB(255, 150, 120))
	sign("PARK", Vector3.new(-48, 22, -48), Color3.fromRGB(130, 230, 140))
	sign("BOXING RING", Vector3.new(-50, 16, 51), Color3.fromRGB(255, 110, 130))
	sign("BUILDING SITE", Vector3.new(52, 34, 52), Color3.fromRGB(255, 190, 70))
	landmarks.Parent = workspace
	folder.Parent = workspace
end

return Map
