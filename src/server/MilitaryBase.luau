--!strict
-- The industrial compound in the Arena's north-east (server/ArenaWorld calls this): the military hangar with its back to
-- the mountains, the storage yard in front of it (a gantry crane, stacked containers, pallets, parked trucks, fuel), the
-- barracks at its south end, a fence round it all with the gate on the loop road. Every piece but the hangar is a Map
-- landmark, so it breaks and mends like the rest of the map. Boxes of one piece touch (what nothing holds up falls) and
-- never share a face plane (it would flicker). The apron and the way from it to the gate stay clear: the tank drives out
-- there.
type Add = (CFrame, Vector3, Color3, Enum.Material) -> BasePart
type Place = {
	landmark: (string, (Add) -> (), CFrame?) -> (),
	at: (string, number, number, number?) -> (),
	car: (string, number, number, number, Color3) -> (),
	hangar: (CFrame) -> (),
	sign: (string, Vector3, Color3) -> (),
	pads: { [string]: { [string]: { CFrame } } },
}

local OLIVE, OLIVE_DARK = Color3.fromRGB(104, 112, 62), Color3.fromRGB(72, 78, 46)
local TAN, SANDBAG = Color3.fromRGB(186, 160, 112), Color3.fromRGB(176, 146, 98)
local CONCRETE, CONCRETE_DARK = Color3.fromRGB(178, 168, 148), Color3.fromRGB(140, 130, 114)
local STEEL, DARK = Color3.fromRGB(112, 106, 94), Color3.fromRGB(44, 42, 38)
local RED, WHITE, YELLOW = Color3.fromRGB(200, 44, 38), Color3.fromRGB(236, 232, 222), Color3.fromRGB(236, 186, 44)
local GLASS, LAMP = Color3.fromRGB(70, 92, 96), Color3.fromRGB(255, 236, 190)
local WOOD = Color3.fromRGB(128, 92, 56)
local M = Enum.Material
local X0, X1, Z0, Z1 = 116, 252, -250, 10 -- the fence
local GATE, GATE_Z = 16, -61.5 -- half the gate's width, its middle on the fence's west side (three spans of 13 left out)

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

-- Containers stacked two wide and two or three high: what a hit leaves hanging falls.
local function stack(colors: { Color3 })
	return function(add: Add)
		for i, color in colors do
			local x, z = if i == 5 then 2 else (i % 2) * 1.2, if i == 5 then 0 else (if i % 2 == 0 then 4.4 else -4.4)
			container(color)(function(cf: CFrame, size: Vector3, c: Color3, material: Enum.Material)
				return add(CFrame.new(x, (i - 1) // 2 * 8, z) * cf, size, c, material)
			end)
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

	-- the hangar, parallel to the mountains behind it, its gate toward the yard; the fighter jet (server/Jet) hovers over the
	-- yard's west side, nose toward the gate and the road
	place.hangar(CFrame.new(184, 0, -203) * CFrame.Angles(0, math.pi, 0))
	place.pads.ARENA.jet = { CFrame.lookAt(Vector3.new(170, 17, -108), Vector3.new(0, 17, -108)) }
	place.sign("MILITARY HANGAR", Vector3.new(184, 46, -150), Color3.fromRGB(170, 200, 110))
	place.sign("INDUSTRIAL", Vector3.new(130, 34, GATE_Z), Color3.fromRGB(255, 190, 60))

	-- the fence: spans of 17 along the short sides, of 13 along the long ones, the gate on the west
	local short, long = fence(17), fence(13)
	for x = X0 + 8.5, X1 - 8.5, 17 do
		put("FenceShort", short, x, Z0)
		put("FenceShort", short, x, Z1)
	end
	for z = Z0 + 6.5, Z1 - 6.5, 13 do
		put("Fence", long, X1, z, 90)
		if math.abs(z - GATE_Z) > 15 then
			put("Fence", long, X0, z, 90)
		end
	end
	for _, x in { X0, X1 } do
		put("Corner", corner, x, Z0)
		put("Corner", corner, x, Z1)
	end
	for _, s in { -1, 1 } do
		put("GatePost", gatePost, X0, GATE_Z + s * (GATE + 1.3), 180)
		put("Booth", booth, X0 + 9, GATE_Z + s * (GATE + 8))
		put("Barrier", barrier, X0 + 5, GATE_Z + s * (GATE + 1.5))
		put("Sandbags", sandbags, X0 + 24, GATE_Z + s * 31, 180)
	end
	for k = 0, 5 do -- along the crater's edge, west of the fence
		put("Tooth", tooth, 101, -126 - k * 22)
	end

	-- watchtowers inside the corners, the ledges toward the yard; floodlights
	for _, x in { X0 + 12, X1 - 12 } do
		put("Watchtower", watchtower, x, Z0 + 12)
		put("Watchtower", watchtower, x, Z1 - 12, 180)
	end
	put("Flood", flood, 122, -148, 180)
	put("Flood", flood, 246, -148)
	put("Flood", flood, 122, -24, 180)
	put("Flood", flood, 246, -66)

	-- the storage yard: the gantry between two stacks of containers, pallets and barrels, trucks parked by the hangar
	local RUST, BLUE, TEAL = Color3.fromRGB(176, 84, 48), Color3.fromRGB(58, 122, 216), Color3.fromRGB(44, 140, 130)
	place.at("Gantry", 222, -94)
	put("StackEast", stack({ RUST, BLUE, OLIVE, TAN, RUST }), 224, -120)
	put("StackMiddle", stack({ TEAL, RUST, BLUE, YELLOW }), 224, -70)
	put("StackSouth", stack({ OLIVE, TAN, RUST }), 200, -38, 90)
	put("ContainerRust", container(RUST), 127, -176)
	place.at("Pallets", 144, -142)
	place.at("Pallets", 200, -104, 1)
	place.at("Pallets", 180, -50)
	place.at("Barrels", 124, -136, 1)
	place.at("Barrels", 204, -84)
	put("Crates", crates, 204, -122)
	put("Crates", crates, 150, -34, 90)
	put("Truck", truck, 239, -148, 180)
	put("Truck", truck, 241, -178, 180)
	put("Fuel", fuel, 136, -116)
	place.car("BaseJeep1", 150, -84, 1.4, OLIVE)
	place.car("BaseJeep2", 208, -54, 0.4, TAN)
	place.car("BaseJeep3", 168, -34, 2.6, OLIVE_DARK)

	-- the south end: barracks, their doors to the yard, the flag, tents; the radar west of the hangar
	put("Barracks", barracks, 161, -5, 180)
	put("Barracks", barracks, 206, -5, 180)
	put("Flag", flag, 184, -24)
	put("Tent", tent, 238, -32, 180)
	put("Tent", tent, 238, -50, 180)
	put("Radar", radar, 126, -206, 180)

	-- paint: hazard teeth across the hangar's gate, lines along the apron and the way out
	place.landmark("BasePaint", function(add)
		local b = maker(add)
		for i = 0, 18 do
			b(147 + i * 4, 0.06, -154, 4, 0.12, 2.4, if i % 2 == 0 then YELLOW else DARK)
		end
		for _, x in { 158, 192 } do
			b(x, 0.05, -112, 0.8, 0.1, 78, YELLOW)
		end
		for _, z in { -73, -50 } do
			b(137, 0.05, z, 38, 0.1, 0.8, YELLOW)
		end
		for x = 122, 152, 10 do
			b(x, 0.05, GATE_Z, 5, 0.1, 0.8, WHITE)
		end
	end)
end
