--!strict
-- The Arena's ground: four levels instead of a flat plate, and what closes the map in. Heights (the world's y):
--   -10 the crater in the north (boss arena) and the lake's bed, 0 the hub, the road, the forest, the industrial yard and the
--   stunt lane, +5 and +10 the farm's terrace and its hills, +15 the downtown plateau, +35 the mountains and the volcano.
-- x is east, -z north. The map is the square -256..256 and the stunt strip that sticks out west of it (STRIP).
-- What is built here goes into Map.Terrain and Map.Roads:
--   Ground / Surface: breakable floor tiles 4 thick (Map's), as big as their look allows (16 down to 4 studs);
--   Bedrock: what they lie on, which does not break, like the Slopes between the levels;
--   Walls, Mountains, Forest, Volcano: pieces of ReplicatedStorage.Arena2Kit (Blender, assets/arena2), over the plain boxes
--     they collide as (Arena2Solids). In a place without the kit those boxes show instead.
-- What stands on the ground: ArenaWorld. `height` tells it how high the ground is.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Solids = require(script.Parent.Arena2Solids)

local ArenaGround = {}

local BOSS, FARM, HILL, DOWNTOWN = -10, 5, 10, 15
local THICK = 4 -- of a floor tile
local FLOOR = -16 -- the bedrock's underside (the Baseplate's top)
local LAKE_TOP = -3 -- the water
local EDGE_HIGH, EDGE_CITY = 65, 140 -- the top of the invisible wall; higher behind the skyscrapers' roofs

local M = Enum.Material -- grass: Plaster, the one material that stays matt and flat (Grass is dark, SmoothPlastic mirrors the sun)
local function hex(s: string): Color3
	return Color3.fromHex(s)
end
local GRASS, GRASS_2, WOODS = hex("5DAE34"), hex("57A630"), hex("4B9230")
local CONCRETE, CONCRETE_2, STREET = hex("3A3E45"), hex("4C525C"), hex("262A30")
local ASPHALT, COBBLE, COBBLE_2, COBBLE_DARK = hex("3B3D45"), hex("F2E9D8"), hex("E2D8C4"), hex("A79F92")
local PAVING = hex("8A8C94")
local BASALT, BASALT_2, RUST, LAVA = hex("232528"), hex("2B2E33"), hex("8B3A2B"), hex("FF5A14")
local ASH, SAND, DIRT, CROP = hex("5B5650"), hex("E0BC78"), hex("80583A"), hex("7FB83E")
local ROCK_BED, CITY_BED = Color3.fromRGB(41, 38, 43), hex("33373E")
local SCREE = hex("434954") -- what the mountains stand on
local YELLOW, INK, LINE = hex("F7C52E"), hex("16171B"), hex("E9E4D6")

type Rect = { number } -- x0, x1, z0, z1
local function within(x: number, z: number, r: Rect): boolean
	return x > r[1] and x < r[2] and z > r[3] and z < r[4]
end
local function inAny(x: number, z: number, list: { Rect }): boolean
	for _, r in list do
		if within(x, z, r) then
			return true
		end
	end
	return false
end

local STRIP: Rect = { -432, -256, -80, 80 }
local CRATER: Rect = { -256, 96, -256, -128 }
local TERRACE: Rect = { -256, -96, 128, 256 } -- the farm's
local LAKE: Rect = { -80, 0, 208, 256 }
local PLATEAU: { Rect } = { { 112, 256, 32, 256 }, { 16, 112, 112, 256 }, { 176, 256, 16, 32 }, { 0, 16, 176, 256 } }
local YARD: Rect = { 112, 256, -256, 16 } -- the industrial compound's
-- the road loop is the ring 96..112 studs out from the middle, its corners quarters of a ring round (+-BEND, +-BEND)
local ROAD_IN, ROAD_OUT, BEND = 96, 112, 80

-- The slopes: a wedge from `low` up to `high` along `up` (x or z, 1 or -1). `over`: it stands on floor tiles; under the
-- others there are none.
type Slope = { r: Rect, axis: string, up: number, low: number, high: number, color: Color3, material: Enum.Material, over: boolean? }
local SLOPES: { Slope } = {
	{ r = { 112, 176, 16, 32 }, axis = "x", up = 1, low = 0, high = DOWNTOWN, color = STREET, material = M.Asphalt }, -- downtown's ways down to the loop
	{ r = { 0, 16, 112, 176 }, axis = "z", up = 1, low = 0, high = DOWNTOWN, color = STREET, material = M.Asphalt },
	{ r = { -16, 16, -172, -128 }, axis = "z", up = 1, low = BOSS, high = 0, color = BASALT_2, material = M.Basalt, over = true }, -- into the crater
	{ r = { -256, -112, 112, 128 }, axis = "z", up = 1, low = 0, high = FARM, color = GRASS, material = M.Plaster }, -- up to the farm
	{ r = { -112, -96, 112, 128 }, axis = "z", up = 1, low = 0, high = FARM, color = DIRT, material = M.Ground }, -- its track
	{ r = { -96, -80, 128, 256 }, axis = "x", up = -1, low = 0, high = FARM, color = GRASS, material = M.Plaster },
	{ r = { -80, 0, 208, 224 }, axis = "z", up = -1, low = BOSS, high = 0, color = SAND, material = M.Sand }, -- the beach
}
local CORNERS: { { r: Rect, low: number, high: number, x: number, z: number, color: Color3, over: boolean? } } = { -- x, z: the corner that is up
	{ r = { -96, -80, 112, 128 }, low = 0, high = FARM, x = -1, z = 1, color = GRASS },
}
-- the farm's two hills: their tops, each with slopes down its north, west and east (south of them the map ends)
local HILLS: { { top: Rect, run: number } } = {
	{ top = { -216, -184, 220, 256 }, run = 10 }, -- the windmill's
	{ top = { -140, -108, 218, 256 }, run = 12 }, -- the bull's, with the little helipad
}
for _, hill in HILLS do
	local t, n = hill.top, hill.run
	table.insert(SLOPES, { r = { t[1], t[2], t[3] - n, t[3] }, axis = "z", up = 1, low = FARM, high = HILL, color = GRASS, material = M.Plaster, over = true })
	table.insert(SLOPES, { r = { t[1] - n, t[1], t[3], t[4] }, axis = "x", up = 1, low = FARM, high = HILL, color = GRASS, material = M.Plaster, over = true })
	table.insert(SLOPES, { r = { t[2], t[2] + n, t[3], t[4] }, axis = "x", up = -1, low = FARM, high = HILL, color = GRASS, material = M.Plaster, over = true })
	table.insert(CORNERS, { r = { t[1] - n, t[1], t[3] - n, t[3] }, low = FARM, high = HILL, x = 1, z = 1, color = GRASS, over = true })
	table.insert(CORNERS, { r = { t[2], t[2] + n, t[3] - n, t[3] }, low = FARM, high = HILL, x = -1, z = 1, color = GRASS, over = true })
end

-- The level of the floor tile at (x, z), nil where there is none, and the top of the bedrock under it.
local function level(x: number, z: number): (number?, number)
	if within(x, z, LAKE) then
		return nil, BOSS
	end
	for _, s in SLOPES do
		if not s.over and within(x, z, s.r) then
			return nil, s.low
		end
	end
	for _, c in CORNERS do
		if not c.over and within(x, z, c.r) then
			return nil, c.low
		end
	end
	local y = if within(x, z, CRATER) then BOSS elseif within(x, z, TERRACE) then FARM elseif inAny(x, z, PLATEAU) then DOWNTOWN else 0
	return y, y - THICK
end

-- How high the ground is at (x, z), the slopes and hills too (a lake's bed).
function ArenaGround.height(x: number, z: number): number
	for _, hill in HILLS do
		if within(x, z, hill.top) then
			return HILL
		end
	end
	for _, s in SLOPES do
		if within(x, z, s.r) then
			local a, b, at = s.r[1], s.r[2], x
			if s.axis == "z" then
				a, b, at = s.r[3], s.r[4], z
			end
			local t = (at - a) / (b - a)
			return s.low + (s.high - s.low) * (if s.up > 0 then t else 1 - t)
		end
	end
	for _, c in CORNERS do
		if within(x, z, c.r) then
			local tx, tz = (x - c.r[1]) / (c.r[2] - c.r[1]), (z - c.r[3]) / (c.r[4] - c.r[3])
			return c.low + (c.high - c.low) * math.min(if c.x > 0 then tx else 1 - tx, if c.z > 0 then tz else 1 - tz)
		end
	end
	local y, bed = level(x, z)
	return y or bed
end

-- The ways between the levels, for those who walk straight at where they are going (server/Monsters): the ends of a ramp, a
-- few studs out on the flat, and what lies at its foot.
local RAMPS = {
	{ low = "crater", high = "ground", foot = Vector3.new(0, BOSS, -184), head = Vector3.new(0, 0, -116) },
	{ low = "ground", high = "city", foot = Vector3.new(103, 0, 24), head = Vector3.new(188, DOWNTOWN, 24) },
	{ low = "ground", high = "city", foot = Vector3.new(8, 0, 103), head = Vector3.new(8, DOWNTOWN, 188) },
}
local function region(p: Vector3): string
	return if within(p.X, p.Z, CRATER) then "crater" elseif inAny(p.X, p.Z, PLATEAU) then "city" else "ground"
end
local FLAT = Vector3.new(1, 0, 1)
-- Where to walk first to get from `at` to `goal`: an end of a ramp, nil when nothing but flat ground and gentle slopes lies
-- between them. Reaching that end, ask again.
function ArenaGround.way(at: Vector3, goal: Vector3): Vector3?
	local from, to = region(at), region(goal)
	if from == to then
		return nil
	end
	local best: Vector3?, far = nil, math.huge
	for _, r in RAMPS do
		local enter, leave = r.foot, r.head
		if from == r.high and from ~= "ground" or (from == "ground" and to == r.low) then
			enter, leave = r.head, r.foot
		elseif from ~= r.low or (from == "ground" and to ~= r.high) then
			continue
		end
		local there = ((at - enter) * FLAT).Magnitude
		local long = there + ((leave - goal) * FLAT).Magnitude
		if long < far then
			best, far = if there < 6 then leave else enter, long
		end
	end
	return best
end

-- The crater's cracks full of lava: lines of tiles that burn (Map's lavaLoop), rust along them.
local CRACKS = {
	{ Vector2.new(-142, -212), Vector2.new(-120, -209), Vector2.new(-62, -212), Vector2.new(-46, -198), Vector2.new(-42, -164), Vector2.new(-34, -142) },
	{ Vector2.new(34, -214), Vector2.new(56, -211), Vector2.new(84, -212) },
}
local function toCrack(x: number, z: number): number
	local p, best = Vector2.new(x, z), math.huge
	for _, line in CRACKS do
		for i = 1, #line - 1 do
			local a, ab = line[i], line[i + 1] - line[i]
			local t = math.clamp((p - a):Dot(ab) / ab:Dot(ab), 0, 1)
			best = math.min(best, (p - a - ab * t).Magnitude)
		end
	end
	return best
end

-- What the ground is at (x, z): colour, material, whether it is the loop's road, whether it is lava.
local function look(x: number, z: number): (Color3, Enum.Material, boolean?, boolean?)
	local ax, az = math.abs(x), math.abs(z)
	local cell = ((x + 512) // 16 + (z + 512) // 16) % 2 -- two shades of one colour, 16 studs a square
	local grass = if cell == 0 then GRASS else GRASS_2
	if within(x, z, CRATER) then
		local crack = toCrack(x, z)
		if crack < 2.6 then
			return LAVA, M.Neon, false, true
		elseif crack < 6.5 then
			return RUST, M.Basalt
		end
		return if cell == 0 then BASALT else BASALT_2, M.Basalt
	elseif inAny(x, z, PLATEAU) then
		local street = (x > 112 and x < 128 and z > 32 and z < 224) or (x > 208 and x < 224 and z < 224) or (z > 112 and z < 128 and x > 112 and x < 224)
			or (z > 208 and z < 224 and x < 224) or (x < 16 and z < 224) or z < 32
		if street then
			return STREET, M.Asphalt
		end
		return if cell == 0 then CONCRETE else CONCRETE_2, M.Concrete
	elseif within(x, z, TERRACE) then
		if within(x, z, { -240, -160, 128, 208 }) then -- the field, in strips (ArenaFarm sows them)
			local dirt = (x + 256) // 16 % 2 == 0
			return if dirt then DIRT else CROP, if dirt then M.Ground else M.Plaster
		end
		if (x > -112 and z < 184) or within(x, z, { -160, -112, 168, 184 }) then -- the track, past the barn to the field's gate
			return DIRT, M.Ground
		end
		return grass, M.Plaster
	elseif within(x, z, YARD) then
		return if cell == 0 then CONCRETE else CONCRETE_2, M.Concrete
	elseif within(x, z, STRIP) then
		if x < -352 then -- where the jumps come down
			return SAND, M.Sand
		end
		return if az < 16 then ASPHALT elseif cell == 0 then CONCRETE else CONCRETE_2, if az < 16 then M.Asphalt else M.Concrete
	end
	-- the loop
	local far, near = math.max(ax, az), math.min(ax, az)
	if near > BEND and far < ROAD_OUT then
		local r = Vector2.new(ax - BEND, az - BEND).Magnitude
		if r > ROAD_IN - BEND and r < ROAD_OUT - BEND then
			return ASPHALT, M.Asphalt, true
		end
	elseif far > ROAD_IN and far < ROAD_OUT and near < BEND then
		return ASPHALT, M.Asphalt, true
	end
	if far < ROAD_IN then -- inside it: the hub
		if ax < 32 and az < 32 and ax + az < 45.3 then
			local r = math.max(ax, az, (ax + az) * 0.7071)
			return if r < 8 then COBBLE_DARK elseif (r // 8) % 2 == 0 then COBBLE else COBBLE_2, M.Cobblestone
		elseif ax < 8 then -- the avenues, north and south
			return if ax < 4 then COBBLE else COBBLE_DARK, M.Cobblestone
		elseif az < 28 and ax > 28 then -- round the press and the ring
			return PAVING, M.Pavement
		elseif x > 0 and z < 0 then -- the little town
			return if math.abs(x - 52) < 4 then ASPHALT else PAVING, if math.abs(x - 52) < 4 then M.Asphalt else M.Pavement
		elseif x > 0 then -- the building site
			return SAND, M.Sand
		elseif z < 0 then -- the garden round the chiller
			return if math.abs(z + 58) < 4 and x > -56 then COBBLE_2 else grass, if math.abs(z + 58) < 4 and x > -56 then M.Cobblestone else M.Plaster
		end
		local path = math.abs(x + 48) < 4 or math.abs(z - 56) < 4 -- the city park, its paths crossing at the fountain
		return if path then COBBLE_2 else grass, if path then M.Cobblestone else M.Plaster
	end
	if x > 96 and z < -112 or (x > 112 and z < 32) then
		return if cell == 0 then CONCRETE else CONCRETE_2, M.Concrete
	elseif z < -112 then -- scorched along the crater's edge
		return if ax < 8 then COBBLE_DARK else ASH, if ax < 8 then M.Cobblestone else M.Ground
	elseif x < -112 and az < 16 then -- the run-up to the stunt ramp
		return ASPHALT, M.Asphalt
	elseif x < -96 and x > -112 and z > 96 then -- the farm's track leaves the loop
		return DIRT, M.Ground
	elseif x < -112 then
		return WOODS, M.Plaster
	elseif z > 192 then
		return SAND, M.Sand
	end
	return grass, M.Plaster
end

type Kit = { -- what server/Map lends
	block: (Vector3, Vector3, Color3, Enum.Material, Instance?) -> BasePart,
	zone: (string) -> Folder,
	into: (string?) -> (),
	floorFolder: (string, string) -> Folder,
	landmark: (string, ((CFrame, Vector3, Color3, Enum.Material) -> BasePart) -> (), CFrame?) -> (),
}

-- What stands for a piece of the kit in a place without it: its solid boxes in this colour; the pieces that are only to
-- be looked at (no boxes) as a few blocks of their own.
local PLAIN = {
	A2_WallPanel = hex("7E828C"), A2_WallPillar = hex("8E929C"), A2_CliffA = BASALT_2, A2_CliffB = BASALT, A2_Volcano = BASALT_2,
	A2_Podium = hex("8E929C"), A2_Shelter = hex("4E5664"), A2_PoolDeck = hex("7E828C"),
}
local function fir(h: number, r: number): { { any } }
	return {
		{ Vector3.new(2.4, h * 0.25, 2.4), Vector3.new(0, h * 0.12, 0), hex("6E4A2E") },
		{ Vector3.new(r * 2, h * 0.3, r * 2), Vector3.new(0, h * 0.33, 0), hex("1E5A38") },
		{ Vector3.new(r * 1.4, h * 0.28, r * 1.4), Vector3.new(0, h * 0.6, 0), hex("2A7046") },
		{ Vector3.new(r * 0.7, h * 0.28, r * 0.7), Vector3.new(0, h * 0.86, 0), hex("3C8A54") },
	}
end
local function peak(w: number, d: number, h: number): { { any } }
	local list = {}
	for i, s in { 1, 0.74, 0.5, 0.28 } do
		table.insert(list, { Vector3.new(w * s, h / 4, d * s), Vector3.new(0, h * (i - 0.5) / 4, 0), if i == 4 then hex("E9EDF2") else hex("5A6070"):Lerp(hex("3C414E"), i / 4) })
	end
	return list
end
local SHAPES: { [string]: { { any } } } = {
	A2_PeakA = peak(80, 46, 47), A2_PeakB = peak(82, 46, 46), A2_PeakC = peak(72, 36, 36),
	A2_FirA = fir(34, 7), A2_FirB = fir(25, 6), A2_FirClump = fir(36, 11),
}

-- A piece of the kit that does not break, at `cf`: its meshes only show, its boxes are what is bumped into and shot at.
-- `scale`: only for pieces without boxes.
local function place(piece: string, cf: CFrame, parent: Instance, scale: number?)
	local kit = ReplicatedStorage:FindFirstChild("Arena2Kit")
	local looks = kit and kit:FindFirstChild(piece)
	local s = scale or 1
	if looks then
		for _, mesh in looks:GetChildren() do
			local p = mesh:Clone() :: BasePart
			local at = p:GetAttribute("Place") :: CFrame? or CFrame.identity
			p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch = true, false, false, false
			p.Size *= s
			p.CFrame = cf * (at.Rotation + at.Position * s)
			p.Parent = parent
		end
	elseif SHAPES[piece] then
		for _, b in SHAPES[piece] do
			local p = Instance.new("Part")
			p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch = true, false, false, false
			p.Size, p.CFrame, p.Color, p.Material = b[1] * s, cf * CFrame.new(b[2] * s), b[3], M.SmoothPlastic
			p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
			p.Parent = parent
		end
	end
	local list = (Solids :: { [string]: { number } })[piece] or {}
	for i = 1, #list, 15 do
		local p = Instance.new("Part")
		p.Name = "Solid"
		p.Anchored = true
		p.Size = Vector3.new(list[i], list[i + 1], list[i + 2])
		p.CFrame = cf * CFrame.new(table.unpack(list, i + 3, i + 14))
		p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
		p.CastShadow = looks == nil
		p.Transparency = if looks then 1 else 0
		p.Color, p.Material = PLAIN[piece] or CONCRETE, M.Concrete
		p.Parent = parent
	end
end
ArenaGround.place = place

-- The floor tiles: each 16-stud square as one tile, four, or sixteen where its look changes inside it. In the hub they
-- are at most 8 wide and come apart in 1-stud columns (round craters), elsewhere in 2-stud ones.
local function tiles(K: Kit)
	local ground, surface = K.floorFolder("Terrain", "Ground"), K.floorFolder("Roads", "Surface")
	local function tile(x: number, z: number, size: number, y: number)
		local color, material, road, lava = look(x, z)
		local p = K.block(Vector3.new(size, THICK, size), Vector3.new(x, y - THICK / 2, z), color, material, if road then surface else ground)
		local n = if math.abs(x) < ROAD_IN and math.abs(z) < ROAD_IN then 1 else 2
		p:SetAttribute("Piece", Vector3.new(n, THICK, n))
		p:SetAttribute("Lava", lava or nil) -- standing on it burns; its pieces keep it
		p.CastShadow = false -- nothing under it to shade
	end
	-- whether the square of `size` round (x, z) looks the same all over
	local function plain(x: number, z: number, size: number): boolean
		local first: string? = nil
		for dx = 2 - size / 2, size / 2 - 2, 4 do
			for dz = 2 - size / 2, size / 2 - 2, 4 do
				local color, material, road, lava = look(x + dx, z + dz)
				local key = `{color:ToHex()}{material.Name}{road}{lava}`
				first = first or key
				if key ~= first then
					return false
				end
			end
		end
		return true
	end
	local function square(x: number, z: number, size: number, y: number, most: number)
		if size <= most and (size == 4 or plain(x, z, size)) then
			tile(x, z, size, y)
			return
		end
		local h = size / 4
		for _, d in { { -h, -h }, { h, -h }, { -h, h }, { h, h } } do
			square(x + d[1], z + d[2], size / 2, y, most)
		end
	end

	-- the bedrock, the squares at one height joined into big blocks
	local bedrock = Instance.new("Folder")
	bedrock.Name = "Bedrock"
	local taken: { [string]: boolean } = {}
	local function bedOf(x: number, z: number): string?
		if x > 256 or z > 256 or x < STRIP[1] or (x < -256 and math.abs(z) > STRIP[4]) or taken[`{x},{z}`] then
			return nil
		end
		local y, top = level(x, z)
		return `{top},{y == DOWNTOWN}`
	end
	for x = STRIP[1] + 8, 248, 16 do
		for z = -248, 248, 16 do
			if x < -256 and math.abs(z) > STRIP[4] then
				continue
			end
			local y = level(x, z)
			if y then
				square(x, z, 16, y, if math.abs(x) < ROAD_IN and math.abs(z) < ROAD_IN then 8 else 16)
			end
			local key = bedOf(x, z)
			if not key then
				continue
			end
			local z1 = z
			while z1 + 16 <= 248 and bedOf(x, z1 + 16) == key do
				z1 += 16
			end
			local x1, whole = x, true
			while whole and x1 + 16 <= 248 do
				for k = z, z1, 16 do
					if bedOf(x1 + 16, k) ~= key then
						whole = false
						break
					end
				end
				if whole then
					x1 += 16
				end
			end
			for i = x, x1, 16 do
				for k = z, z1, 16 do
					taken[`{i},{k}`] = true
				end
			end
			local _, top = level(x, z)
			local city = top > 0 and y == DOWNTOWN
			K.block(Vector3.new(x1 - x + 16, top - FLOOR, z1 - z + 16), Vector3.new((x + x1) / 2, (top + FLOOR) / 2, (z + z1) / 2),
				if city then CITY_BED elseif within(x, z, LAKE) then hex("8A7448") else ROCK_BED, if city then M.Concrete else M.Slate, bedrock)
		end
	end
	-- the ground the mountains and the woods stand on, past the map's edge
	for _, v in { -- x0, x1, z0, z1, top, colour
		{ -330, 96, -334, -256, BOSS, SCREE }, { 96, 334, -334, -256, -4, SCREE }, { -330, -256, -256, -128, BOSS, SCREE },
		{ 256, 334, -256, 334, -4, SCREE }, { 0, 256, 256, 334, -4, SCREE },
		{ -304, 0, 256, 304, FARM, WOODS }, { -304, -256, 128, 256, FARM, WOODS }, { -304, -256, 80, 128, 0, WOODS }, { -330, -256, -128, -80, 0, WOODS },
		{ -476, -330, -124, -80, 0, WOODS }, { -476, -304, 80, 124, 0, WOODS }, { -476, -432, -80, 80, 0, WOODS },
	} do
		local top = v[5] :: number
		K.block(Vector3.new(v[2] - v[1], top - FLOOR, v[4] - v[3]), Vector3.new((v[1] + v[2]) / 2, (top + FLOOR) / 2, (v[3] + v[4]) / 2),
			v[6] :: any, M.Ground, bedrock)
	end
	bedrock.Parent = K.zone("Terrain")
end

local function slopes(K: Kit)
	local folder = Instance.new("Folder")
	folder.Name = "Slopes"
	local function wedge(class: string, size: Vector3, cf: CFrame, color: Color3, material: Enum.Material)
		local p = Instance.new(class) :: BasePart
		p.Anchored, p.Size, p.CFrame, p.Color, p.Material = true, size, cf, color, material
		p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
		p.Parent = folder
	end
	for _, s in SLOPES do
		local r, h = s.r, s.high - s.low
		local w, d = r[2] - r[1], r[4] - r[3]
		local middle = CFrame.new((r[1] + r[2]) / 2, (s.low + s.high) / 2, (r[3] + r[4]) / 2)
		if s.axis == "z" then -- a WedgePart is high at its back (+z)
			wedge("WedgePart", Vector3.new(w, h, d), middle * CFrame.Angles(0, if s.up > 0 then 0 else math.pi, 0), s.color, s.material)
		else
			wedge("WedgePart", Vector3.new(d, h, w), middle * CFrame.Angles(0, s.up * math.pi / 2, 0), s.color, s.material)
		end
	end
	for _, c in CORNERS do -- a CornerWedgePart is high at its right front corner (+x, -z)
		local r = c.r
		local turn = if c.x > 0 then (if c.z > 0 then -math.pi / 2 else 0) else (if c.z > 0 then math.pi else math.pi / 2)
		wedge("CornerWedgePart", Vector3.new(r[2] - r[1], c.high - c.low, r[4] - r[3]),
			CFrame.new((r[1] + r[2]) / 2, (c.low + c.high) / 2, (r[3] + r[4]) / 2) * CFrame.Angles(0, turn, 0), c.color, M.Plaster)
	end
	for _, hill in HILLS do
		local t = hill.top
		K.block(Vector3.new(t[2] - t[1], HILL - FARM, t[4] - t[3]), Vector3.new((t[1] + t[2]) / 2, (HILL + FARM) / 2, (t[3] + t[4]) / 2), GRASS, M.Plaster, folder)
	end
	-- a kerb down the open side of downtown's two ramps, yellow with black blocks
	for _, side in { { Vector3.new(112, 0, 16.8), Vector3.new(176, DOWNTOWN, 16.8) }, { Vector3.new(0.8, 0, 112), Vector3.new(0.8, DOWNTOWN, 176) } } do
		local a, b = side[1], side[2]
		local long = (b - a).Magnitude
		local run = CFrame.lookAt(a, b)
		for i = 0, 15 do
			local p = K.block(Vector3.new(1.6, 2.6, long / 16), Vector3.zero, if i % 2 == 0 then YELLOW else INK, M.SmoothPlastic, folder)
			p.CFrame = run * CFrame.new(0, 0.7, -(i + 0.5) * long / 16)
		end
	end
	folder.Parent = K.zone("Terrain")
end

-- The plateau's retaining walls and the crater's cliffs: pieces 16 wide along an edge (x0, z0)-(x1, z1), facing `out`,
-- their backs sunk in the ground behind them.
local function edges(K: Kit)
	local folder = Instance.new("Folder")
	folder.Name = "Walls"
	local function along(pieces: { string }, x0: number, x1: number, z0: number, z1: number, out: Vector3, y: number, sunk: number)
		local n = math.round(math.max(x1 - x0, z1 - z0) / 16)
		for i = 0, n - 1 do
			local t = (i + 0.5) / n
			local at = Vector3.new(x0 + (x1 - x0) * t, y, z0 + (z1 - z0) * t) - out * sunk
			place(pieces[i % #pieces + 1], CFrame.lookAt(at, at + out), folder)
		end
	end
	local north, west, east = -Vector3.zAxis, -Vector3.xAxis, Vector3.xAxis
	local WALL = { "A2_WallPanel" }
	along(WALL, 112, 176, 32, 32, north, 0, 1.6)
	along(WALL, 176, 256, 16, 16, north, 0, 1.6)
	along(WALL, 112, 112, 32, 112, west, 0, 1.6)
	along(WALL, 16, 112, 112, 112, north, 0, 1.6)
	along(WALL, 16, 16, 112, 176, west, 0, 1.6)
	along(WALL, 0, 0, 176, 256, west, 0, 1.6)
	for _, p in { { 113, 33 }, { 177, 17 }, { 113, 113 }, { 17, 113 }, { 255, 17 }, { 1, 255 } } do
		place("A2_WallPillar", CFrame.new(p[1], 0, p[2]), folder)
	end
	local CLIFF = { "A2_CliffA", "A2_CliffB" }
	along(CLIFF, -256, -16, -128, -128, north, BOSS, 1.5)
	along(CLIFF, 16, 96, -128, -128, north, BOSS, 1.5)
	along(CLIFF, 96, 96, -256, -128, west, BOSS, 1.5)
	along(CLIFF, 0, 0, 208, 256, west, BOSS, 1.5) -- the lake's banks
	along(CLIFF, -80, -80, 208, 256, east, BOSS, 1.5)
	-- the plateau's outer edge: a plain wall between the skyscrapers, with a thick dark cap
	for _, r in { { 254.4, 256, 16, 256 }, { 0, 254.4, 254.4, 256 } } do
		local size, mid = Vector3.new(r[2] - r[1], 0, r[4] - r[3]), Vector3.new((r[1] + r[2]) / 2, DOWNTOWN, (r[3] + r[4]) / 2)
		K.block(size + Vector3.yAxis * 12, mid + Vector3.yAxis * 6, hex("7E828C"), M.Concrete, folder)
		K.block(size + Vector3.new(0.4, 1.4, 0.4), mid + Vector3.yAxis * 12.5, INK, M.SmoothPlastic, folder)
	end
	folder.Parent = K.zone("Terrain")

	-- nobody walks, drives or is flung off the edge: an invisible wall all round; aircraft go over it
	local edge = Instance.new("Folder")
	edge.Name = "Edge"
	for _, r in {
		{ -258, 258, -258, -256, EDGE_HIGH }, { 256, 258, -256, 16, EDGE_HIGH }, { 256, 258, 16, 258, EDGE_CITY }, { 0, 256, 256, 258, EDGE_CITY },
		{ -258, 0, 256, 258, EDGE_HIGH }, { -258, -256, 80, 256, EDGE_HIGH }, { -258, -256, -256, -80, EDGE_HIGH },
		{ -432, -256, 80, 82, EDGE_HIGH }, { -432, -256, -82, -80, EDGE_HIGH }, { -434, -432, -82, 82, EDGE_HIGH },
	} do
		local p = K.block(Vector3.new(r[2] - r[1], r[5] - FLOOR, r[4] - r[3]), Vector3.new((r[1] + r[2]) / 2, (r[5] + FLOOR) / 2, (r[3] + r[4]) / 2),
			Color3.new(), M.SmoothPlastic, edge)
		p.Transparency, p.CanQuery, p.CanTouch, p.CastShadow = 1, false, false, false
	end
	edge.Parent = K.zone("Terrain")
end

-- Mountains north and east (and behind the skyline), firs west and south-west: only to be looked at, behind the edge. The
-- mountains are there for everyone from the start, however far (the rest of the map streams in).
local function horizon(K: Kit)
	local rng = Random.new(12)
	local range, n = Instance.new("Folder"), 0
	range.Name = "Mountains"
	local function peaks(x0: number, z0: number, x1: number, z1: number, count: number, out: Vector3, y: number, scale: number)
		for i = 0, count - 1 do
			n += 1
			local model = Instance.new("Model")
			model.Name = "Peak"
			model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
			local t = i / (count - 1)
			local at = Vector3.new(x0 + (x1 - x0) * t + rng:NextNumber(-5, 5), y + rng:NextNumber(-3, 0), z0 + (z1 - z0) * t + rng:NextNumber(-3, 3))
			local turn = CFrame.Angles(0, rng:NextNumber(-0.18, 0.18) + (if rng:NextNumber() < 0.5 then math.pi else 0), 0)
			place(({ "A2_PeakA", "A2_PeakB", "A2_PeakC", "A2_PeakB", "A2_PeakA" })[n % 5 + 1], CFrame.lookAt(at, at + out) * turn, model, scale)
			model.Parent = range
		end
	end
	local south, west, east, north = Vector3.zAxis, -Vector3.xAxis, Vector3.xAxis, -Vector3.zAxis
	peaks(-300, -284, 300, -284, 14, south, -14, 1) -- two rows, the one behind filling the gaps
	peaks(-276, -310, 310, -310, 12, south, -18, 1.12)
	peaks(284, -246, 284, 280, 12, west, -12, 1)
	peaks(310, -290, 310, 310, 12, west, -14, 1.12)
	peaks(24, 284, 262, 284, 6, north, -12, 1)
	peaks(34, 310, 290, 310, 5, north, -14, 1.12)
	peaks(-284, -258, -284, -152, 4, east, -16, 1)
	peaks(-308, -290, -308, -160, 3, east, -18, 1.12)
	range.Parent = K.zone("Terrain")

	local woods = Instance.new("Folder")
	woods.Name = "Forest"
	local function firs(x0: number, z0: number, x1: number, z1: number, out: Vector3, y: number)
		local long = math.max(math.abs(x1 - x0), math.abs(z1 - z0))
		local count = math.max(1, math.round(long / 24))
		for i = 0, count - 1 do
			local t = (i + 0.5) / count
			local at = Vector3.new(x0 + (x1 - x0) * t + rng:NextNumber(-2, 2), y - rng:NextNumber(0, 1), z0 + (z1 - z0) * t + rng:NextNumber(-2, 2))
			place("A2_FirClump", CFrame.lookAt(at, at + out) * CFrame.Angles(0, if rng:NextNumber() < 0.5 then math.pi else 0, 0), woods, rng:NextNumber(0.9, 1.12))
			do -- a single one behind, taller
				local back = at - out * rng:NextNumber(17, 24) + out:Cross(Vector3.yAxis) * rng:NextNumber(4, 14)
				place(if i % 2 == 0 then "A2_FirA" else "A2_FirB", CFrame.new(back) * CFrame.Angles(0, rng:NextNumber(0, 6), 0), woods, rng:NextNumber(1.1, 1.4))
			end
		end
	end
	firs(-271, -128, -271, -84, east, 0)
	firs(-271, 84, -271, 128, east, 0)
	firs(-271, 128, -271, 270, east, FARM)
	firs(-256, 271, -4, 271, north, FARM)
	firs(-432, -95, -272, -95, south, 0)
	firs(-432, 95, -272, 95, north, 0)
	firs(-447, -88, -447, 88, east, 0)
	woods.Parent = K.zone("Terrain")
end

-- The volcano in the north-west corner: its lava burns (ArenaGround.LAVA: the crater's middle), it smokes and spits.
ArenaGround.LAVA = Vector3.new(-196, 27, -196)
ArenaGround.VOLCANO = Vector3.new(-196, BOSS, -196)
local function volcano(K: Kit)
	local folder = Instance.new("Folder")
	folder.Name = "Volcano"
	place("A2_Volcano", CFrame.new(ArenaGround.VOLCANO), folder)
	local lava = K.block(Vector3.new(2, 24, 24), Vector3.zero, LAVA, M.Neon, folder) :: Part
	lava.Name = "Lava"
	lava.Shape = Enum.PartType.Cylinder
	lava.CFrame = CFrame.new(ArenaGround.LAVA - Vector3.yAxis * 1.1) * CFrame.Angles(0, 0, math.pi / 2)
	lava:SetAttribute("Lava", true)
	local vent = K.block(Vector3.new(16, 1, 16), ArenaGround.LAVA + Vector3.yAxis, Color3.new(), M.SmoothPlastic, folder)
	vent.Name = "Vent"
	vent.Transparency, vent.CanCollide, vent.CanQuery, vent.CanTouch, vent.CastShadow = 1, false, false, false, false
	local function emit(name: string, props: { [string]: any })
		local e = Instance.new("ParticleEmitter")
		e.Name = name
		for k, v in props do
			(e :: any)[k] = v
		end
		e.Parent = vent
	end
	emit("Smoke", {
		Texture = "rbxasset://textures/particles/smoke_main.dds", Rate = 9, Lifetime = NumberRange.new(7, 10), Speed = NumberRange.new(13, 19),
		SpreadAngle = Vector2.new(9, 9), Acceleration = Vector3.new(1.5, 0.6, 1), Rotation = NumberRange.new(0, 360), RotSpeed = NumberRange.new(-12, 12),
		Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 12), NumberSequenceKeypoint.new(0.5, 30), NumberSequenceKeypoint.new(1, 46) }),
		Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.9), NumberSequenceKeypoint.new(0.12, 0.35), NumberSequenceKeypoint.new(0.7, 0.6), NumberSequenceKeypoint.new(1, 1) }),
		Color = ColorSequence.new({ ColorSequenceKeypoint.new(0, hex("6E3A26")), ColorSequenceKeypoint.new(0.15, hex("3A3638")), ColorSequenceKeypoint.new(1, hex("5A5658")) }),
		LightInfluence = 0.6,
	})
	emit("Fire", {
		Texture = "rbxasset://textures/particles/fire_main.dds", Rate = 16, Lifetime = NumberRange.new(0.8, 1.5), Speed = NumberRange.new(10, 20),
		SpreadAngle = Vector2.new(16, 16), Rotation = NumberRange.new(0, 360), RotSpeed = NumberRange.new(-60, 60),
		Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 9), NumberSequenceKeypoint.new(1, 2) }),
		Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.25), NumberSequenceKeypoint.new(1, 1) }),
		Color = ColorSequence.new(hex("FFC04A"), hex("FF4A12")), LightEmission = 0.8, LightInfluence = 0,
	})
	emit("Embers", {
		Texture = "rbxasset://textures/particles/sparkles_main.dds", Rate = 12, Lifetime = NumberRange.new(1.6, 2.8), Speed = NumberRange.new(34, 56),
		SpreadAngle = Vector2.new(24, 24), Acceleration = Vector3.new(0, -38, 0), Size = NumberSequence.new(1.6, 0.4),
		Color = ColorSequence.new(hex("FFB03A"), hex("FF3B00")), LightEmission = 1, LightInfluence = 0,
	})
	local glow = Instance.new("PointLight")
	glow.Color, glow.Range, glow.Brightness = LAVA, 60, 3
	glow.Parent = vent
	folder.Parent = K.zone("Terrain")
end

-- The loop's paint: white lines along its edges and dashes down the middle, yellow and black round its four bends.
-- Breakable, thin enough to drive over.
local function paint(K: Kit)
	K.into("Roads")
	local function strip(add, a: Vector3, b: Vector3, wide: number, color: Color3)
		add(CFrame.lookAt((a + b) / 2, b), Vector3.new(wide, 0.16, (b - a).Magnitude), color, M.SmoothPlastic)
	end
	-- the way round: `turn` 0 to 3 is the side of the square, u runs along it, r out from the middle
	local function at(turn: number, u: number, r: number): Vector3
		return (CFrame.Angles(0, turn * math.pi / 2, 0) * CFrame.new(u, 0.08, -r)).Position
	end
	-- where others join it: { side (0 N, 1 W, 2 S, 3 E), from, to along it, the inner edge, the outer one }
	local OPEN = {
		{ 0, -8, 8, true, true }, { 2, -8, 8, true, false }, { 2, -16, 0, false, true }, { 1, -16, 16, false, true }, { 3, 16, 32, false, true }, { 3, -78, -44, false, true },
	}
	for side = 0, 3 do
		K.landmark(`RoadPaint{side}`, function(add)
			for _, edge in { { ROAD_IN + 0.9, 4 }, { ROAD_OUT - 0.9, 5 } } do
				local cuts = { -BEND, BEND }
				for _, o in OPEN do
					if o[1] == side and o[edge[2]] then
						table.insert(cuts, o[2] :: number)
						table.insert(cuts, o[3] :: number)
					end
				end
				table.sort(cuts)
				for i = 1, #cuts - 1, 2 do
					strip(add, at(side, cuts[i], edge[1]), at(side, cuts[i + 1], edge[1]), 0.9, LINE)
				end
			end
			for u = -BEND + 6, BEND - 6, 12 do
				strip(add, at(side, u - 3, 104), at(side, u + 3, 104), 0.9, LINE)
			end
			local centre = at(side, BEND, BEND)
			for _, ring in { { ROAD_IN - BEND, 8 }, { ROAD_OUT - BEND, 12 }, { 104 - BEND, 4 } } do -- the bend after this side
				local r, count = ring[1], ring[2]
				for i = 0, count - 1 do
					local function on(t: number): Vector3
						local a = t / count * math.pi / 2
						return centre + (CFrame.Angles(0, side * math.pi / 2 - a, 0) * CFrame.new(0, 0, -r)).Position
					end
					if r == 104 - BEND then
						strip(add, on(i + 0.25), on(i + 0.75), 0.9, LINE)
					else -- wide: they cover the stepped edge of the tiles
						strip(add, on(i), on(i + 1), 3.2, if i % 2 == 0 then YELLOW else INK)
					end
				end
			end
		end)
	end
end

-- `baseplate`: the place's own, let down under everything.
function ArenaGround.build(K: Kit, baseplate: BasePart?)
	if baseplate then
		baseplate.Position = Vector3.new(0, FLOOR - baseplate.Size.Y / 2, 0)
		baseplate.Color = ROCK_BED
	end
	tiles(K)
	slopes(K)
	edges(K)
	horizon(K)
	volcano(K)
	workspace.Terrain:FillBlock(CFrame.new((LAKE[1] + LAKE[2]) / 2, (BOSS + LAKE_TOP) / 2, (LAKE[3] + LAKE[4]) / 2),
		Vector3.new(LAKE[2] - LAKE[1], LAKE_TOP - BOSS, LAKE[4] - LAKE[3]), Enum.Material.Water)
	paint(K)
end
ArenaGround.WATER = LAKE_TOP

return ArenaGround
