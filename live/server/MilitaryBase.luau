--!strict
-- What stands round the military hangar on the arena's west extension (server/Map calls this from Map.build): the
-- fence and its gate, watchtowers, barracks, depot, fuel, radar. Every piece is a Map landmark, so it breaks and
-- mends like the rest of the map. Boxes of one piece touch (what nothing holds up falls) and never share a face
-- plane (it would flicker). The apron, the road and the hangar's gate stay clear: the tank drives out there.
type Add = (CFrame, Vector3, Color3, Enum.Material) -> BasePart
type Place = {
	landmark: (string, (Add) -> (), CFrame?) -> (),
	at: (string, number, number, number?) -> (),
	car: (string, number, number, number, Color3) -> (),
}

local OLIVE, OLIVE_DARK = Color3.fromRGB(104, 112, 62), Color3.fromRGB(72, 78, 46)
local TAN, SANDBAG = Color3.fromRGB(186, 160, 112), Color3.fromRGB(176, 146, 98)
local CONCRETE, CONCRETE_DARK = Color3.fromRGB(178, 168, 148), Color3.fromRGB(140, 130, 114)
local STEEL, DARK = Color3.fromRGB(112, 106, 94), Color3.fromRGB(44, 42, 38)
local RED, WHITE, YELLOW = Color3.fromRGB(200, 44, 38), Color3.fromRGB(236, 232, 222), Color3.fromRGB(236, 186, 44)
local GLASS, LAMP = Color3.fromRGB(70, 92, 96), Color3.fromRGB(255, 236, 190)
local WOOD = Color3.fromRGB(128, 92, 56)
local M = Enum.Material
local X0, X1, Z = -416, -260, 128 -- the fence
local GATE = 16 -- half the gate's width

local function maker(add: Add)
	return function(x: number, y: number, z: number, sx: number, sy: number, sz: number, color: Color3, material: Enum.Material?)
		return add(CFrame.new(x, y, z), Vector3.new(sx, sy, sz), color, material or M.SmoothPlastic)
	end
end

local function fence(span: number) -- along x, its middle at the origin
	return function(add: Add)
		local b = maker(add)
		b(0, 1, 0, span, 2, 1.2, CONCRETE, M.Concrete)
		for _, x in { -span / 2 + 0.3, span / 2 - 0.3 } do
			b(x, 6, 0, 0.5, 8, 0.5, DARK, M.Metal)
		end
		b(0, 5.8, 0, span - 1.1, 7.6, 0.15, STEEL, M.DiamondPlate).Transparency = 0.55
		b(0, 10.2, 0, span, 0.4, 0.4, DARK, M.Metal)
		for k = -1, 1 do -- barbed wire over the rail
			b(k * span / 3, 10.8, 0, 0.2, 0.8, 0.9, STEEL, M.Metal)
		end
		b(0, 11.3, 0, span, 0.2, 0.2, STEEL, M.Metal)
	end
end

local function corner(add: Add)
	local b = maker(add)
	b(0, 6, 0, 2, 12, 2, CONCRETE, M.Concrete)
	b(0, 12.3, 0, 2.6, 0.6, 2.6, CONCRETE_DARK, M.Concrete)
end

local function gatePost(add: Add)
	local b = maker(add)
	b(0, 8, 0, 4, 16, 4, CONCRETE, M.Concrete)
	b(0, 16.6, 0, 5, 1.2, 5, CONCRETE_DARK, M.Concrete)
	b(0, 18, 0, 2, 1.6, 2, LAMP, M.Neon)
	for k = 0, 3 do
		b(2.05, 2 + k * 3, 0, 0.3, 1.5, 3.9, if k % 2 == 0 then YELLOW else DARK)
	end
end

local function watchtower(add: Add) -- climbed by the ledges on its +z side, 6 apart
	local b = maker(add)
	for _, sx in { -1, 1 } do
		for _, sz in { -1, 1 } do
			b(sx * 4, 9, sz * 4, 1, 18, 1, WOOD, M.Wood)
			b(sx * 5.4, 22.5, sz * 5.4, 0.6, 7, 0.6, WOOD, M.Wood)
		end
		b(sx * 4, 8, 0, 0.5, 0.7, 7, WOOD, M.Wood)
		b(sx * 4, 14, 0, 0.5, 0.7, 7, WOOD, M.Wood)
		b(sx * 5.75, 20.6, 0, 0.5, 3.2, 10, OLIVE, M.WoodPlanks)
	end
	b(0, 18.5, 0, 12, 1, 12, WOOD, M.WoodPlanks)
	b(0, 20.6, -5.75, 11, 3.2, 0.5, OLIVE, M.WoodPlanks)
	b(-3.6, 20.6, 5.75, 4, 3.2, 0.5, OLIVE, M.WoodPlanks)
	b(3.6, 20.6, 5.75, 4, 3.2, 0.5, OLIVE, M.WoodPlanks)
	b(0, 26.4, 0, 14, 0.8, 14, OLIVE_DARK, M.Metal)
	b(0, 27.3, 0, 8, 1, 8, OLIVE_DARK, M.Metal)
	b(-2.6, 5.5, 5.5, 4, 1, 2.2, STEEL, M.DiamondPlate)
	b(2.6, 11.5, 5.5, 4, 1, 2.2, STEEL, M.DiamondPlate)
	b(0, 22.7, -5.7, 0.6, 1, 0.6, DARK, M.Metal) -- the searchlight on the rail
	b(0, 24, -5.9, 2, 1.8, 1.8, DARK, M.Metal)
	b(0, 24, -6.9, 1.6, 1.4, 0.3, LAMP, M.Neon)
end

local function barracks(add: Add) -- 40 x 18, its door toward +z
	local b = maker(add)
	b(0, 0.4, 0, 42, 0.8, 20, CONCRETE_DARK, M.Concrete)
	b(0, 5.3, 0, 40, 9, 18, OLIVE, M.Metal)
	for i, d in { 20, 16, 11, 6 } do -- a rounded roof in steps
		b(0, 9.8 + (i - 0.5) * 1.5, 0, 41 - i * 0.2, 1.5, d, if i % 2 == 0 then OLIVE else OLIVE_DARK, M.Metal)
	end
	b(0, 4.1, 9.1, 4, 6.6, 0.4, DARK, M.Metal)
	b(0, 8, 10, 6, 0.4, 2.2, OLIVE_DARK, M.Metal)
	for _, x in { -15, -8, 8, 15 } do
		b(x, 6, 9.1, 4, 2.6, 0.4, GLASS, M.Glass)
		b(x, 6, -9.1, 4, 2.6, 0.4, GLASS, M.Glass)
		b(x, 4.5, 9.2, 4.6, 0.4, 0.7, TAN)
	end
	b(14, 13.5, 4, 1.6, 6, 1.6, DARK, M.Metal) -- the stove's chimney
end

local function booth(add: Add)
	local b = maker(add)
	b(0, 0.3, 0, 7, 0.6, 7, CONCRETE_DARK, M.Concrete)
	b(0, 2.35, 0, 6, 3.5, 6, OLIVE, M.Metal)
	b(0, 5.6, 0, 5.6, 3, 5.6, GLASS, M.Glass)
	b(0, 7.5, 0, 8, 0.8, 8, OLIVE_DARK, M.Metal)
	b(0, 8.2, 0, 1.4, 0.6, 1.4, RED, M.Neon)
end

local function barrier(add: Add) -- a raised boom beside the gate
	local b = maker(add)
	b(0, 2, 0, 1.8, 4, 1.8, YELLOW, M.Metal)
	for i = 0, 5 do
		b(0, 5.25 + i * 2.5, 0, 0.5, 2.5, 0.5, if i % 2 == 0 then RED else WHITE)
	end
end

local function sandbags(add: Add) -- a half ring open toward -x, with a gun over it
	local b = maker(add)
	for row = 0, 2 do
		local y, off = 0.55 + row * 1.1, if row % 2 == 0 then 0 else 0.35
		for k = -2, 2 do
			b(5, y, k * 2.2 + off, 1.8, 1.1, 2.2, if (row + k) % 2 == 0 then SANDBAG else TAN, M.Fabric)
		end
		for _, s in { -1, 1 } do
			for k = 0, 2 do
				b(2.8 - k * 2.2 - off, y, s * 6.5, 2.2, 1.1, 1.8, if (row + k) % 2 == 0 then TAN else SANDBAG, M.Fabric)
			end
		end
	end
	b(5, 3.8, 0, 0.6, 1, 0.6, DARK, M.Metal)
	b(5.4, 4.6, 0, 3, 0.7, 0.8, DARK, M.Metal)
	b(8.4, 4.6, 0, 3, 0.3, 0.3, DARK, M.Metal)
end

local function container(color: Color3)
	return function(add: Add) -- 20 x 8 x 8, long along x
		local b = maker(add)
		b(0, 4, 0, 20, 8, 8, color) -- not Metal: its roof blinds in the low sun
		for x = -8, 8, 4 do
			b(x, 4, 0, 0.8, 7, 8.4, color:Lerp(DARK, 0.25), M.Metal)
		end
		b(10.1, 4, 0, 0.3, 7, 7, color:Lerp(DARK, 0.35), M.Metal)
		for _, z in { -1.6, 1.6 } do
			b(10.35, 4, z, 0.3, 6.4, 0.3, STEEL, M.Metal)
		end
	end
end

local function crates(add: Add)
	local b = maker(add)
	for i, c in { { -2.6, 1.5, -1.8 }, { 2.6, 1.5, -1.8 }, { 0, 1.5, 1.8 }, { 0.4, 4.5, -1.4 } } do
		b(c[1], c[2], c[3], 4.8, 3, 3.2, if i % 2 == 0 then OLIVE else WOOD, M.WoodPlanks)
		b(c[1], c[2], c[3] + 1.6, 1.2, 1, 0.3, YELLOW)
	end
end

local function fuel(add: Add) -- two tanks on cradles, long along x
	local b = maker(add)
	b(0, 0.3, 0, 30, 0.6, 24, CONCRETE_DARK, M.Concrete)
	for _, z in { -6, 6 } do
		for _, x in { -8, 8 } do
			b(x, 1.6, z, 1.6, 2, 7, STEEL, M.Metal)
		end
		b(0, 6.4, z, 24, 4, 9, TAN, M.Metal) -- a barrel in three slabs
		b(0, 3.5, z, 23.8, 1.8, 6.4, TAN, M.Metal)
		b(0, 9.3, z, 23.8, 1.8, 6.4, TAN, M.Metal)
		b(0, 6.4, z, 2, 4.2, 9.2, RED)
		b(5, 10.7, z, 2, 1, 2, DARK, M.Metal)
	end
end

local function radar(add: Add)
	local b = maker(add)
	b(0, 4, 0, 18, 8, 16, CONCRETE, M.Concrete)
	b(0, 8.5, 0, 19, 1, 17, CONCRETE_DARK, M.Concrete)
	b(0, 3.2, 8.1, 4, 6.4, 0.4, DARK, M.Metal)
	b(0, 11, 0, 3, 4, 3, STEEL, M.Metal)
	b(0.5, 15.5, 0, 5, 5, 3.2, OLIVE_DARK, M.Metal)
	for y = 0, 4 do -- the dish: a square bowl, its rim forward (+x)
		for z = -2, 2 do
			local rimmed = math.max(math.abs(y - 2), math.abs(z))
			b(3.1 + rimmed * 0.7, 11.5 + y * 2.8, z * 3.4, 1.2, 2.8, 3.4, if rimmed == 2 then OLIVE else TAN, M.Metal)
		end
	end
	b(6, 17.1, 0, 5, 0.4, 0.4, DARK, M.Metal)
	b(8.6, 17.1, 0, 1, 1, 1, RED, M.Neon)
	b(-6, 22, 0, 1.2, 26, 1.2, STEEL, M.Metal) -- the mast behind it
	for i, w in { 9, 7, 5 } do
		b(-6, 18 + i * 5, 0, 0.6, 0.6, w, STEEL, M.Metal)
	end
	b(-6, 35.6, 0, 1.4, 1.2, 1.4, RED, M.Neon)
end

local function truck(add: Add) -- nose toward -z
	local b = maker(add)
	b(0, 2.4, 0, 5.4, 1, 20, DARK, M.Metal)
	b(0, 4.9, -6.4, 6.6, 4, 5, OLIVE, M.Metal)
	b(0, 3.9, -10, 5.8, 2, 2.4, OLIVE, M.Metal)
	b(0, 8.1, -6.2, 6, 2.4, 4, GLASS, M.Glass)
	b(0, 9.6, -6.2, 6.8, 0.6, 4.8, OLIVE_DARK, M.Metal)
	b(0, 3.4, 3.2, 7.4, 1, 13.4, OLIVE_DARK, M.Metal)
	b(0, 7, 3.2, 7, 6.2, 13, TAN, M.Fabric)
	b(0, 10.5, 3.2, 5, 0.8, 12.6, TAN, M.Fabric)
	for _, sx in { -1, 1 } do
		for _, z in { -7, 1.4, 6.4 } do
			b(sx * 2.8, 1.6, z, 1.4, 3.2, 3.2, Color3.fromRGB(34, 32, 30), M.Rubber)
		end
		b(sx * 2, 4, -11.3, 1, 0.8, 0.3, LAMP, M.Neon)
	end
end

local function tent(add: Add)
	local b = maker(add)
	for i, d in { 14, 11, 8, 5, 2 } do
		b(0, (i - 0.5) * 2, 0, 18 - i * 0.2, 2, d, if i % 2 == 0 then OLIVE else TAN, M.Fabric)
	end
	b(9, 2.5, 0, 0.4, 5, 4, DARK, M.Fabric)
end

local function flood(add: Add) -- a floodlight mast, lamps toward -x
	local b = maker(add)
	b(0, 1, 0, 3, 2, 3, CONCRETE, M.Concrete)
	b(0, 14, 0, 0.9, 24.2, 0.9, STEEL, M.Metal)
	b(-0.2, 26.4, 0, 1, 0.8, 8, DARK, M.Metal)
	for _, z in { -3, 0, 3 } do
		b(-0.6, 25, z, 1.2, 2, 2, DARK, M.Metal)
		b(-1.3, 25, z, 0.3, 1.6, 1.6, LAMP, M.Neon)
	end
end

local function flag(add: Add)
	local b = maker(add)
	b(0, 0.5, 0, 5, 1, 5, CONCRETE, M.Concrete)
	b(0, 16, 0, 0.6, 30, 0.6, WHITE, M.Metal)
	b(4.2, 28.5, 0, 8, 2.5, 0.3, WHITE, M.Fabric)
	b(4.2, 26, 0, 8, 2.5, 0.3, RED, M.Fabric)
end

local function tooth(add: Add) -- an anti-tank block
	local b = maker(add)
	for i, s in { 5, 3.8, 2.6 } do
		b(0, (i - 0.5) * 1.6, 0, s, 1.6, s, if i % 2 == 0 then CONCRETE else CONCRETE_DARK, M.Concrete)
	end
end

return function(place: Place)
	local function put(name: string, make: (Add) -> (), x: number, z: number, degrees: number?, y: number?)
		place.landmark("Base" .. name, make, CFrame.new(x, y or 0, z) * CFrame.Angles(0, math.rad(degrees or 0), 0))
	end

	-- the fence: long sides in spans of 13, the short ones in 16, a gap at the gate
	local long, short = fence(13), fence(16)
	for x = X0 + 6.5, X1 - 6.5, 13 do
		put("FenceLong", long, x, -Z)
		put("FenceLong", long, x, Z)
	end
	for z = -Z + 8, Z - 8, 16 do
		put("Fence", short, X0, z, 90)
		if math.abs(z) > GATE then
			put("Fence", short, X1, z, 90)
		end
	end
	for _, s in { -1, 1 } do
		put("Corner", corner, X0, s * Z)
		put("Corner", corner, X1, s * Z)
		-- the gate
		put("GatePost", gatePost, X1, s * (GATE + 1.9))
		put("Booth", booth, X1 - 8, s * (GATE + 8))
		put("Barrier", barrier, X1 + 5, s * (GATE + 1.5))
		put("Sandbags", sandbags, X1 + 14, s * 30)
		for k = 0, 2 do
			put("Tooth", tooth, X1 + 8, s * (46 + k * 9))
		end
	end

	-- watchtowers inside the corners, the ledges toward the yard; floodlights
	for _, s in { -1, 1 } do
		local turn = if s < 0 then 0 else 180
		put("Watchtower", watchtower, X1 - 12, s * (Z - 12), turn)
		put("Watchtower", watchtower, X0 + 12, s * (Z - 12), turn)
		put("Flood", flood, -272, s * 56)
		put("Flood", flood, -402, s * 62, 180)
	end

	-- north yard: barracks, the flag, tents
	put("Barracks", barracks, -306, -98)
	put("Barracks", barracks, -352, -98)
	put("Tent", tent, -388, -82)
	put("Tent", tent, -388, -99)
	put("Flag", flag, -329, -76)
	put("Crates", crates, -304, -76)
	put("Crates", crates, -362, -76, 90)
	place.car("BaseJeep1", -284, -70, 0.3, OLIVE)
	place.car("BaseJeep2", -342, -70, 1.4, TAN)

	-- south yard: trucks, containers, fuel, radar
	put("Truck", truck, -288, 96, 180)
	put("Truck", truck, -300, 96, 180)
	put("ContainerOlive", container(OLIVE), -324, 110)
	put("ContainerTan", container(TAN), -324, 100)
	put("ContainerRust", container(Color3.fromRGB(156, 84, 52)), -326, 76, 90)
	put("Fuel", fuel, -358, 100)
	put("Radar", radar, -390, 88)
	put("Crates", crates, -342, 74, 90)
	put("Crates", crates, -302, 70)
	place.car("BaseJeep3", -284, 66, 2.6, OLIVE_DARK)

	-- paint: lines on the apron, dashes along the road
	place.landmark("BasePaint", function(add)
		local b = maker(add)
		for _, z in { -12, 12 } do
			b(-281, 0.05, z, 34, 0.1, 0.8, YELLOW)
		end
		for x = -248, -96, 16 do
			b(x, 0.05, 0, 7, 0.1, 0.8, WHITE)
		end
	end)

	-- a belt of pines outside the fence, along the map's new edge
	for z = -120, 120, 24 do
		place.at("Pine", -424, z)
	end
	for x = -404, -276, 32 do
		place.at("Pine", x, -137)
		place.at("Pine", x, 137)
	end
end
