--!strict
-- What stands on the Arena, zone by zone, each in its folder of Workspace.Map (the ground under it: ArenaGround). Server/Map
-- calls build() and lends its helpers (K). Structures and landmarks break brick by brick and mend; what K.fixed and
-- ArenaGround.place put up does not break. Plan, x east, -z north:
--   CentralHub   the octagonal plaza, the hydraulic press on its podium west of it and the boxing ring east, the little town
--                (NE), the chiller's garden (NW), the city park (SW), the building site (SE)
--   Roads        the loop round the hub, its signposts and lamps
--   BossArena    the crater in the north: the volcano, the Cyclops's and Talos's lairs, the meteor, two ruined temples
--   Industrial   the fenced compound in the north-east: the hangar and the yard in front of it (MilitaryBase)
--   Downtown     the plateau in the south-east: the skyline along its edges, the helipad, the rooftops to run over
--   Farm         the terrace in the south-west (ArenaFarm), the hedge labyrinth, the lake
--   HazardZone   the strip out west: the launch ramp, the three pools on their trestle, the sand to come down in
--   Terrain      the ground and the forest between the hub and that strip
-- Other modules put theirs in the same zones: HydraulicPress, Chiller, Pools, and Monsters round its lairs.
local ArenaGround = require(script.Parent.ArenaGround)

local ArenaWorld = {}

-- What HydraulicPress, BoxingRing (through Map) and Pools stand on.
ArenaWorld.PODIUM_HIGH = 2.15
ArenaWorld.PRESS = CFrame.new(-60, 0, 0) * CFrame.Angles(0, -math.pi / 2, 0) -- its front to the plaza
ArenaWorld.DECK = CFrame.new(-321, 0, 0) * CFrame.Angles(0, math.pi / 2, 0) -- the pools' trestle: the jump goes along its -Z, west

local M = Enum.Material
local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end
local YELLOW, INK, LINE = Color3.fromHex("F7C52E"), Color3.fromHex("16171B"), Color3.fromHex("E9E4D6")
local CONCRETE, STEEL = Color3.fromHex("8E929C"), Color3.fromHex("4E5664")
local WOOD, PLANK = rgb(128, 82, 52), rgb(150, 110, 70)
local MARBLE, STONE, ROOF = rgb(226, 222, 214), rgb(190, 182, 170), rgb(70, 60, 74)
local CITY = ArenaGround.height(160, 74)

type Add = (CFrame, Vector3, Color3, Enum.Material) -> BasePart

-- The signposts' boards: what each says and which way it points, degrees from east through north (the Blender ones are
-- made the same: assets/arena2/build.py signs).
local SIGNS: { [string]: { { any } } } = {
	SignNE = { { "INDUSTRIAL", 0 }, { "BOSS ARENA", 180 }, { "CENTRAL HUB", 225 } },
	SignSE = { { "DOWNTOWN", 0 }, { "INDUSTRIAL", 90 }, { "CENTRAL HUB", 180 } },
	SignS = { { "DOWNTOWN", 0 }, { "FARM", 180 }, { "CENTRAL HUB", 90 } },
	SignSW = { { "FARM", 225 }, { "HAZARD ZONE", 90 }, { "CENTRAL HUB", 45 } },
	SignW = { { "HAZARD ZONE", 180 }, { "FARM", 270 }, { "CENTRAL HUB", 0 } },
	SignN = { { "BOSS ARENA", 90 }, { "INDUSTRIAL", 0 }, { "HAZARD ZONE", 180 } },
}

-- The new props (ReplicatedStorage.Arena2Kit) as kinds of structure; the bricks of the kind named last without the kit.
local function kinds(K: any)
	for name, boards in SIGNS do
		K.KINDS[name] = function(add: any)
			add(CFrame.new(0, 0.6, 0), Vector3.new(6, 1.2, 6), CONCRETE, M.Concrete)
			local top = 9.2 + 5 * #boards
			add(CFrame.new(0, 1.2 + top / 2, 0), Vector3.new(1.6, top, 1.6), STEEL, M.Metal)
			for i, b in boards do
				local board = add(CFrame.new(0, top + 3.4 - i * 5, 0) * CFrame.Angles(0, math.rad(b[2]), 0) * CFrame.new(7, 0, 0), Vector3.new(17, 4, 1),
					if i == 1 then YELLOW else LINE, M.SmoothPlastic)
				for _, face in { Enum.NormalId.Front, Enum.NormalId.Back } do
					local gui = Instance.new("SurfaceGui")
					gui.Face, gui.CanvasSize, gui.LightInfluence = face, Vector2.new(680, 160), 1
					local label = Instance.new("TextLabel")
					label.Size, label.BackgroundTransparency = UDim2.fromScale(1, 1), 1
					label.Font, label.TextScaled, label.TextColor3 = Enum.Font.LuckiestGuy, true, INK
					label.Text = b[1]
					label.Parent = gui
					gui.Parent = board
				end
			end
		end
		K.skin(name, "A2_" .. name, name, nil, M.SmoothPlastic, "Arena2Kit")
		K.soft[name] = true
	end
	K.skin("RoadLamp", "A2_RoadLamp", "Post", nil, M.Metal, "Arena2Kit")
	K.skin("Gantry", "A2_Gantry", "Scaffold", nil, M.Metal, "Arena2Kit")
	K.skin("Pallets", "A2_Pallets", "Crates", nil, M.WoodPlanks, "Arena2Kit")
	K.skin("Barrels", "A2_Barrels", "Crates", nil, M.Metal, "Arena2Kit")
	K.skin("Hut", "A2_Hut", "House", nil, M.WoodPlanks, "Arena2Kit")
	K.skin("Basalt", "A2_Basalt", "Rock", nil, M.Basalt, "Arena2Kit")
end

-- A folder of things that do not break, in `zone`.
local function solidFolder(K: any, zone: string, name: string): Folder
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = K.zone(zone)
	return f
end

local function hub(K: any)
	K.into("CentralHub")
	local at = K.at
	-- the plaza: a thick dark frame round its eight sides, a ring of lamps, the hero statue north of it, facing the spawn,
	-- advertising columns on its corners
	K.landmark("PlazaFrame", function(add: Add)
		for i = 0, 7 do
			local side = CFrame.Angles(0, i * math.pi / 4, 0)
			local long = 2 * 32 * math.tan(math.pi / 8)
			add(side * CFrame.new(0, 0.1, -32.6), Vector3.new(long + 1.2, 0.2, 3.4), INK, M.SmoothPlastic)
			if i % 2 == 1 then -- the hazard teeth on the four slanting sides
				for k = -3, 3, 2 do
					add(side * CFrame.new(k * 3, 0.16, -32.6), Vector3.new(3, 0.3, 2.2), YELLOW, M.SmoothPlastic)
				end
			end
		end
	end)
	for i = 1, 8 do
		local angle = (i + 0.5) / 8 * math.pi * 2
		at("Lamp", math.round(math.cos(angle) * 29.5 / 2) * 2, math.round(math.sin(angle) * 29.5 / 2) * 2)
	end
	at("Statue", 0, -44, 2)
	for _, d in { { 29, 29 }, { -29, 29 }, { 29, -29 }, { -29, -29 } } do
		at("AdColumn", d[1], d[2])
	end
	-- park gates on the four ways in from the loop
	at("ParkGate", 0, -86)
	at("ParkGate", 0, 86)
	at("ParkGate", -90, 0, 1)
	at("ParkGate", 90, 0, 1)

	-- west: the hydraulic press (server/HydraulicPress) on its podium, under its open steel roof; east: the boxing ring on one
	local podiums = solidFolder(K, "CentralHub", "Podiums")
	ArenaGround.place("A2_Podium", ArenaWorld.PRESS, podiums)
	ArenaGround.place("A2_Shelter", ArenaWorld.PRESS + Vector3.yAxis * ArenaWorld.PODIUM_HIGH, podiums)
	ArenaGround.place("A2_Podium", CFrame.new(60, 0, 0), podiums)
	K.boxingRing(CFrame.new(60, ArenaWorld.PODIUM_HIGH, 0))
	K.sign("BOXING RING", Vector3.new(60, 22, 0), rgb(255, 110, 130))

	-- NE, the little town: houses and a corner cafe either side of the street at x = 52, doors onto it; flats at its west end
	at("HouseA", 38, -42, 3)
	at("Shop", 38, -70, 3)
	at("HouseB", 66, -42, 1)
	at("HouseC", 66, -70, 1)
	at("Apartment", 18, -70)
	K.sign("TOWN", Vector3.new(52, 30, -56), rgb(255, 150, 120))

	-- NW: the cryo chiller's garden (server/Chiller: at -64, -58, its block slides out east), the old wall, oaks
	for i, t in { { -46, -38 }, { -22, -50 }, { -28, -78 }, { -52, -80 }, { -78, -80 }, { -84, -42 }, { -86, -62 }, { -66, -36 } } do
		at(if i == 4 then "ParkPine" else ({ "OakA", "OakB", "OakC" })[i % 3 + 1], t[1], t[2])
	end
	at("Kiosk", -18, -34, 1)
	at("Wall", -40, -90)

	-- SW: the city park between the plaza and the farm: the fountain where its paths cross, benches toward it, a gazebo
	at("Fountain", -48, 56)
	at("Bench", -57, 42, 2)
	at("Bench", -39, 42, 2)
	at("Bench", -57, 70)
	at("Bench", -39, 70)
	for i, t in { { -30, 44 }, { -20, 76 }, { -38, 80 }, { -70, 38 }, { -84, 44 }, { -86, 57 }, { -60, 86 }, { -66, 74 }, { -72, 90 } } do
		at(if i == 9 then "ParkPine" else ({ "OakA", "OakB", "OakC" })[i % 3 + 1], t[1], t[2])
	end
	K.landmark("Gazebo", function(add: Add)
		add(CFrame.new(0, 0.3, 0), Vector3.new(12, 0.6, 12), rgb(176, 170, 160), M.Slate)
		for _, sx in { -1, 1 } do
			for _, sz in { -1, 1 } do
				add(CFrame.new(sx * 5, 4.3, sz * 5), Vector3.new(1, 7.4, 1), MARBLE, M.Marble)
			end
		end
		add(CFrame.new(0, 8.5, 0), Vector3.new(13, 1, 13), ROOF, M.Slate)
		add(CFrame.new(0, 9.5, 0), Vector3.new(8, 1, 8), ROOF, M.Slate)
	end, CFrame.new(-18, 0, 60))
	local flowers = { rgb(230, 60, 90), rgb(250, 200, 50), rgb(150, 80, 220) }
	local beds = {}
	for i, f in { { -34, 49 }, { -62, 49 }, { -34, 63 }, { -62, 63 } } do
		table.insert(beds, { CFrame.new(f[1], 0.5, f[2]), Vector3.new(6, 1, 3), rgb(120, 85, 60), M.Ground })
		table.insert(beds, { CFrame.new(f[1], 1.2, f[2]), Vector3.new(5, 0.4, 2), flowers[i % 3 + 1], M.SmoothPlastic })
	end
	K.boxes("FlowerBeds", beds)
	K.sign("CITY PARK", Vector3.new(-48, 26, 56), rgb(140, 235, 150))

	-- SE, the building site: two scaffolds, a tower crane swinging its load over them, a cement mixer, crates, steps up
	-- toward the scaffold's top deck
	at("Scaffold", 40, 58)
	at("Scaffold", 62, 44, 1)
	at("Crane", 72, 76)
	at("Mixer", 54, 78)
	at("Crates", 24, 46)
	at("Tower", 24, 74)
	at("Rock", 84, 62)
	at("Steps", 58, 30)
	K.sign("BUILDING SITE", Vector3.new(52, 34, 58), rgb(255, 190, 70))
end

local function roads(K: any)
	K.into("Roads")
	local at = K.at
	at("SignNE", 88, -88)
	at("SignSE", 91, 46)
	at("SignS", -30, 90)
	at("SignSW", -85, 85)
	at("SignW", -91, -32)
	at("SignN", 30, -90)
	for _, l in { { -66, -93, 0 }, { 56, -93, 0 }, { -54, 93, 2 }, { 50, 93, 2 }, { -93, -58, 1 }, { -93, 46, 1 }, { 93, -44, 3 }, { 93, 70, 3 } } do
		at("RoadLamp", l[1], l[2], l[3])
	end
	-- the dashes along the run-up to the launch ramp, its arrows at the foot
	K.landmark("RunUpPaint", function(add: Add)
		for x = -118, -186, -14 do
			add(CFrame.new(x, 0.08, 0), Vector3.new(7, 0.16, 0.9), LINE, M.SmoothPlastic)
		end
		for k = 0, 2 do
			for _, s in { -1, 1 } do
				add(CFrame.new(-196 - k * 6, 0.08, s * 3.2) * CFrame.Angles(0, s * math.rad(-40), 0), Vector3.new(9, 0.16, 1.8), YELLOW, M.SmoothPlastic)
			end
		end
	end)
end

local function bossArena(K: any)
	K.into("BossArena")
	local at = K.at
	local floor = ArenaGround.height(0, -220)
	local METEOR_Y = 10 -- of the rock's middle over the ground (server/Map METEOR_Y)
	K.meteor(CFrame.new(0, floor + METEOR_Y, -214) * CFrame.Angles(0, math.pi + 0.25, 0) * CFrame.Angles(-0.2, 0, 0.12)) -- front toward the way down
	-- two stone bridges over the lava in the cracks
	K.boxes("LavaBridges", {
		{ CFrame.new(-44, floor + 0.5, -180), Vector3.new(18, 1, 8), rgb(120, 122, 130), M.Slate },
		{ CFrame.new(-92, floor + 0.5, -210.5), Vector3.new(8, 1, 16), rgb(120, 122, 130), M.Slate },
		{ CFrame.new(58, floor + 0.5, -211), Vector3.new(8, 1, 16), rgb(120, 122, 130), M.Slate },
	} :: { any }, nil)
	-- the ruins of two temples under the mountains, columns standing, broken and fallen
	local function ruin(name: string, x0: number, x1: number, z0: number, z1: number, heights: { number })
		K.landmark(name, function(add: Add)
			local mid = (z0 + z1) / 2
			add(CFrame.new((x0 + x1) / 2, 1, mid), Vector3.new(x1 - x0, 2, z1 - z0), MARBLE, M.Marble)
			local n = #heights
			for i, h in heights do
				local x = x0 + 4 + (x1 - x0 - 8) * (i - 1) / math.max(n - 1, 1)
				for _, z in { z0 + 4, z1 - 4 } do
					local tall = if z == z0 + 4 then h else heights[n - i + 1]
					if tall > 0 then
						add(CFrame.new(x, 2 + tall / 2, z), Vector3.new(2.6, tall, 2.6), MARBLE, M.Marble)
					end
				end
			end
			-- a lintel left on the first two columns of the back row, if they both still stand full height
			if heights[1] >= 16 and heights[2] >= 16 then
				local xa, xb = x0 + 4, x0 + 4 + (x1 - x0 - 8) / math.max(n - 1, 1)
				add(CFrame.new((xa + xb) / 2, 19, z0 + 4), Vector3.new(xb - xa + 2.6, 2, 3), MARBLE, M.Marble)
			end
			add(CFrame.new((x0 + x1) / 2 + 6, 3.3, mid), Vector3.new(14, 2.6, 2.6), MARBLE, M.Marble) -- a fallen column
		end, CFrame.new(0, floor, 0))
	end
	ruin("TempleWest", -126, -66, -251, -223, { 16, 16, 9, 16, 4, 16 })
	ruin("TempleEast", 32, 84, -251, -223, { 16, 6, 16, 11, 16 })
	for i, b in { { -132, -150, 0 }, { -60, -146, 1 }, { 28, -180, 2 }, { 22, -150, 3 }, { 90, -241, 1 }, { -52, -234, 2 }, { 8, -251, 0 }, { -134, -238, 3 }, { 84, -158, 2 }, { -40, -247, 1 } } do
		at(if i % 4 == 0 then "Rock" else "Basalt", b[1], b[2], b[3])
	end
	K.sign("BOSS ARENA", Vector3.new(0, 24, -150), rgb(255, 110, 60))
	K.sign("VOLCANO", ArenaGround.LAVA + Vector3.yAxis * 34, rgb(255, 130, 60))
end

local function downtown(K: any)
	K.into("Downtown")
	local at, building = K.at, K.building
	local TOWN = { rgb(184, 176, 164), rgb(132, 140, 156), rgb(170, 120, 96), rgb(96, 104, 120), rgb(200, 184, 150) }
	local function tower(name: string, x0: number, x1: number, z0: number, z1: number, h: number, color: Color3, extra: ((any) -> ())?)
		building(name, x0, x1, z0, z1, h, color, extra, CITY)
	end
	-- the skyline, an L along the map's east and south edges, the skyscraper where they meet
	tower("Office5", 228, 252, 36, 76, 44, TOWN[5])
	tower("Office2", 230, 252, 82, 122, 56, TOWN[2])
	tower("Office8", 228, 252, 128, 152, 62, TOWN[2])
	tower("Office4", 228, 252, 158, 198, 36, TOWN[4])
	tower("Skyscraper", 226, 254, 226, 254, 90, TOWN[4], function(add: any)
		add(CFrame.new(240, 100, 240), Vector3.new(20, 20, 20), TOWN[2], M.Concrete) -- a setback crown
		add(CFrame.new(240, 118, 240), Vector3.new(1, 16, 1), rgb(200, 200, 210), M.Metal) -- the mast
	end)
	tower("Office11", 190, 218, 228, 252, 70, TOWN[3])
	tower("Office10", 150, 182, 228, 252, 38, TOWN[1])
	tower("Office9", 114, 142, 228, 252, 54, TOWN[5])
	tower("Office7", 66, 106, 228, 252, 30, TOWN[1])
	tower("Office6", 18, 58, 228, 252, 24, TOWN[3])
	-- the block in the middle: two lower offices and a little square with the fountain
	tower("Office1", 132, 168, 132, 168, 34, TOWN[1])
	tower("Office3", 186, 204, 132, 156, 26, TOWN[3])
	at("Fountain", 150, 190)
	at("Bench", 136, 190, 3)
	at("Bench", 164, 190, 1)
	for _, t in { { 134, 176 }, { 134, 203 }, { 172, 178 }, { 172, 203 }, { 196, 172 }, { 196, 196 } } do
		at("OakB", t[1], t[2])
	end
	K.landmark("DowntownBeds", function(add: Add)
		for _, p in { { 184, 184, 14, 4 }, { 178, 150, 4, 24 } } do
			add(CFrame.new(p[1], 0.7, p[2]), Vector3.new(p[3], 1.4, p[4]), INK, M.SmoothPlastic)
			add(CFrame.new(p[1], 1.6, p[2]), Vector3.new(p[3] - 1, 0.6, p[4] - 1), rgb(70, 150, 60), M.Grass)
		end
	end, CFrame.new(0, CITY, 0))
	for i, k in { { 125, 58, 0, rgb(210, 50, 50) }, { 125, 150, 0, rgb(60, 110, 210) }, { 168, 125, 1, rgb(240, 200, 60) },
		{ 211, 178, 0, Color3.new(0.92, 0.92, 0.92) }, { 64, 211, 1, rgb(60, 160, 90) }, { 190, 211, 1, rgb(30, 30, 34) } } do
		K.car(`Car{i}`, k[1], k[2], k[3] * math.pi / 2, k[4])
	end
	for _, l in { { 129, 92, 1 }, { 129, 144, 1 }, { 207, 56, 3 }, { 207, 144, 3 }, { 96, 207, 2 }, { 40, 207, 2 }, { 176, 207, 2 } } do
		at("RoadLamp", l[1], l[2], l[3])
	end
	-- the streets' dashes, yellow and black kerbs round the two blocks between them
	K.landmark("StreetPaint", function(add: Add)
		local function dashes(x0: number, x1: number, z0: number, z1: number)
			local along = if x1 > x0 then Vector3.xAxis else Vector3.zAxis
			for d = 5, math.max(x1 - x0, z1 - z0) - 5, 13 do
				add(CFrame.new(Vector3.new(x0, 0.08, z0) + along * d), along * 6 + Vector3.new(0.9, 0.16, 0.9) - along * 0.9, LINE, M.SmoothPlastic)
			end
		end
		dashes(120, 120, 34, 208)
		dashes(216, 216, 34, 208)
		dashes(128, 208, 120, 120)
		dashes(18, 208, 216, 216)
		dashes(178, 208, 24, 24)
		dashes(8, 8, 178, 208)
		for _, b in { { 128, 208, 32, 112 }, { 128, 208, 128, 208 } } do
			for k = 0, 9 do
				local color, u = if k % 2 == 0 then YELLOW else INK, (k + 0.5) * 8
				add(CFrame.new(b[1] + 0.5, 0.25, b[3] + u), Vector3.new(1, 0.5, 8), color, M.SmoothPlastic)
				add(CFrame.new(b[2] - 0.5, 0.25, b[3] + u), Vector3.new(1, 0.5, 8), color, M.SmoothPlastic)
				if k > 0 and k < 9 then
					add(CFrame.new(b[1] + u, 0.25, b[4] - 0.5), Vector3.new(8, 0.5, 1), color, M.SmoothPlastic)
					if b[3] > 100 then
						add(CFrame.new(b[1] + u, 0.25, b[3] + 0.5), Vector3.new(8, 0.5, 1), color, M.SmoothPlastic)
					end
				end
			end
		end
	end, CFrame.new(0, CITY, 0))
	K.sign("DOWNTOWN", Vector3.new(168, CITY + 60, 150), rgb(255, 220, 140))
	-- the helipad on its terrace, stairs down to the street west of it
	K.helipad(CFrame.new(166, CITY, 73), 1, "ARENA")
	K.sign("HELIPAD", Vector3.new(166, CITY + 30, 73), rgb(255, 200, 30))

	-- the rooftops to run over, along the plateau's north edge: roofs stepping up westward 6 at a time (a jump and a mantle
	-- each, 7 apart); two long blocks with a 10-stud alley between them to run wall to wall; a tower behind them, 50 up,
	-- climbed by balconies 6 apart, to jump off
	local WALLS = { rgb(176, 166, 150), rgb(150, 118, 102), rgb(120, 128, 142), rgb(196, 152, 112) }
	for i, h in { 10, 16, 22, 28 } do
		local x1 = 110 - (i - 1) * 25
		tower(`Roof{i}`, x1 - 18, x1, 117, 135, h, WALLS[i])
	end
	K.landmark("Dumpster", function(add: Add) -- to vault onto the first roof
		add(CFrame.new(0, 2, 0), Vector3.new(8, 4, 4), rgb(52, 110, 74), M.Metal)
	end, CFrame.new(101, CITY, 138))
	tower("AlleyNorth", 18, 108, 142, 154, 26, rgb(140, 96, 84)) -- the alley, z 154..164
	tower("AlleySouth", 18, 108, 164, 176, 26, rgb(128, 120, 112))
	tower("RoofTower", 52, 72, 183, 203, 50, rgb(112, 118, 134), function(add: any)
		for i, top in { 32, 38, 44 } do -- balconies on its alley side, zigzag
			add(CFrame.new(if i % 2 == 1 then 58 else 66, top - 0.5, 181.5), Vector3.new(6, 1, 3), rgb(60, 62, 72), M.DiamondPlate)
		end
	end)
	K.sign("ROOFTOPS", Vector3.new(62, CITY + 62, 150), rgb(255, 170, 120))
end

local function farm(K: any)
	K.into("Farm")
	local at = K.at
	require(script.Parent.ArenaFarm)(K)
	at("Hut", -245, 222, 3)
	at("Hut", -245, 244, 3)
	at("Tree", -166, 218)
	at("Tree", -102, 190)
	K.sign("FARM", Vector3.new(-178, 40, 168), rgb(255, 200, 120))
	-- the hill over the farm: the bronze bull looking out to the hub, a small helipad behind it
	at("BullStatue", -124, 223)
	K.helipad(CFrame.new(-124, ArenaGround.height(-124, 240), 241.5), 0.38, "ARENA")
	-- the hedge labyrinth in front of the Minotaur's lair (Map.LAIRS: its pit x -73..-29, z 148..192): in at the north, a
	-- serpentine with dead ends, out at the gate. Hedges 6 high, butted, never overlapping (two faces in one place flicker).
	local hedge = rgb(62, 140, 56)
	local maze = {}
	for _, w in { -- { x0, x1, z0, z1 } from its north-west corner
		{ 0, 19, 0, 2 }, { 27, 55, 0, 2 }, -- the front, the way in between
		{ 0, 2, 2, 32 }, { 53, 55, 2, 32 }, -- the sides, up to the pit's corners
		{ 2, 41, 8, 10 }, { 15, 53, 16, 18 }, -- two rows: round the east end, then round the west
		{ 33, 35, 2, 8 }, { 9, 11, 10, 16 }, -- dead ends
	} do
		table.insert(maze, { CFrame.new((w[1] + w[2]) / 2, 3, (w[3] + w[4]) / 2), Vector3.new(w[2] - w[1], 6, w[4] - w[3]), hedge, M.Grass })
	end
	K.boxes("HedgeMaze", maze, CFrame.new(-79, 0, 116))
	K.sign("LABYRINTH", Vector3.new(-51, 22, 132), rgb(150, 230, 120))
	for _, t in { { -10, 124 }, { -14, 146 }, { -8, 170 }, { -16, 194 } } do
		at(if t[2] == 146 then "Pine" else "Tree", t[1], t[2])
	end
	-- the lake south of it (ArenaGround fills it): a beach, a pier, two boats
	K.landmark("Pier", function(add: Add)
		add(CFrame.new(0, 0.7, 0), Vector3.new(6, 0.6, 34), PLANK, M.WoodPlanks)
		for _, z in { -14, -2, 12 } do
			for _, side in { -1, 1 } do
				add(CFrame.new(side * 2.4, -4.8, z), Vector3.new(0.8, 10.4, 0.8), WOOD, M.Wood) -- posts down to the bed
			end
		end
	end, CFrame.new(-40, 0, 225))
	for i, b in { { -20, 238, 0.3 }, { -62, 242, 1.4 } } do
		K.SKINS[`Boat{i}`] = { pieces = { "Park_Boat" }, material = M.WoodPlanks, boxes = {
			{ CFrame.new(0, 0.4, 0), Vector3.new(5, 1.6, 12) }, { CFrame.new(0, 1.4, 0), Vector3.new(4.6, 0.4, 1.4) },
		} }
		K.landmark(`Boat{i}`, function(add: Add)
			add(CFrame.new(0, 0.4, 0), Vector3.new(5, 1.6, 12), rgb(196, 72, 52), M.WoodPlanks)
			add(CFrame.new(0, 1.4, 0), Vector3.new(4.6, 0.4, 1.4), PLANK, M.WoodPlanks) -- a seat
		end, CFrame.new(b[1], ArenaGround.WATER, b[2]) * CFrame.Angles(0, b[3], 0))
	end
	K.sign("LAKE", Vector3.new(-40, 18, 236), rgb(110, 190, 255))
end

local function hazard(K: any)
	K.into("HazardZone")
	local at = K.at
	-- the launch ramp at the end of the run-up from the loop, 30 up over 70, its top over the launch side of the pools'
	-- trestle. It does not break (fixed): the cars drive up it. The plate's top runs from the ground at its foot (no lip
	-- for a wheel to crash into) to 30 up.
	local rise, run = 30, 70
	local foot = CFrame.new(-216, 0, 0) * CFrame.Angles(0, math.pi / 2, 0) -- up along its -Z, west
	local long = math.sqrt(rise * rise + run * run)
	local top = foot * CFrame.new(0, rise / 2, -run / 2) * CFrame.Angles(math.atan2(rise, run), 0, 0)
	local parts = {}
	local function part(size: Vector3, cf: CFrame, color: Color3, material: Enum.Material)
		local p = K.block(size, Vector3.zero, color, material, nil)
		p.CFrame = cf
		table.insert(parts, p)
		return p
	end
	local plate = part(Vector3.new(30, 2, long), top * CFrame.new(0, -1, 0), Color3.fromHex("FF7A1C"), M.SmoothPlastic)
	plate:SetAttribute("Launch", 120) -- client/LaunchRamp: whatever goes up it leaves the top this fast, over the pools onto the sand
	for i = -2, 2 do -- arrows up the plate
		for _, side in { -1, 1 } do
			local s = part(Vector3.new(9, 0.1, 2.2), top * CFrame.new(side * 3.6, 0.05, -i * 13) * CFrame.Angles(0, side * -0.6, 0), Color3.fromHex("FFD23A"), M.Neon)
			s.CanCollide, s.CanQuery = false, false
		end
	end
	for i = 0, 9 do -- hazard stripes down both edges
		for _, side in { -1, 1 } do
			local s = part(Vector3.new(2, 0.1, long / 10), top * CFrame.new(side * 14, 0.05, (i - 4.5) * long / 10), if i % 2 == 0 then YELLOW else INK, M.SmoothPlastic)
			s.CanCollide, s.CanQuery = false, false
		end
	end
	for _, x in { -12, 12 } do
		part(Vector3.new(3, 25.4, 3), foot * CFrame.new(x, 12.7, -run + 6), Color3.fromHex("A8480F"), M.SmoothPlastic)
		part(Vector3.new(2.4, 12.4, 2.4), foot * CFrame.new(x, 6.2, -run / 2 + 1), Color3.fromHex("A8480F"), M.SmoothPlastic)
	end
	part(Vector3.new(24, 2, 2), foot * CFrame.new(0, 14, -run + 6), Color3.fromHex("A8480F"), M.SmoothPlastic)
	K.fixed("LaunchRamp", parts)
	K.sign("LAUNCH RAMP", Vector3.new(-250, 44, 0), rgb(255, 160, 90))
	-- the trestle the three pools (server/Pools) stand in, its catwalks and stairs
	ArenaGround.place("A2_PoolDeck", ArenaWorld.DECK, solidFolder(K, "HazardZone", "PoolDeck"))
	K.sign("HAZARD ZONE", Vector3.new(-321, 40, 0), rgb(255, 220, 60))
	-- the sand past them: what to come down on and smash
	for i, o in { { -378, 0 }, { -392, -20 }, { -392, 20 }, { -408, 2 }, { -372, 44 }, { -374, -46 }, { -418, -40 }, { -418, 40 } } do
		at(if i % 3 == 0 then "Barrels" elseif i == 5 then "Pallets" else "Crates", o[1], o[2], i % 4)
	end
	at("Barrels", -366, -22, 1)
	at("Pallets", -404, -60)
	at("Wall", -424, 0, 1)
	K.landmark("LandingTarget", function(add: Add) -- a ring on the sand
		for i = 0, 11 do
			add(CFrame.Angles(0, i * math.pi / 6, 0) * CFrame.new(0, 0.1, -13), Vector3.new(7, 0.2, 2.4), if i % 2 == 0 then rgb(220, 60, 46) else LINE, M.SmoothPlastic)
		end
	end, CFrame.new(-378, 0, 0))
end

local function forest(K: any)
	K.into("Terrain")
	local at = K.at
	-- trees and pines on a jittered grid either side of the run-up, round a log cabin with a campfire; rocks
	local ROCKS = { { -190, -64 }, { -246, 92 }, { -146, 34 } }
	local rng = Random.new(19)
	for x = -246, -126, 15 do
		for z = -104, 104, 16 do
			local tx, tz = x + rng:NextInteger(-3, 3), z + rng:NextInteger(-3, 3)
			if math.abs(z) < 28 or rng:NextNumber() < 0.28 or (x > -246 and x < -194 and z > 22 and z < 72) or (x < -200 and z < -60 and z > -104) then
				continue -- the run-up; a clearing here and there; the cabin's, the water tower's
			end
			local clear = true
			for _, r in ROCKS do
				clear = clear and (math.abs(tx - r[1]) > 15 or math.abs(tz - r[2]) > 13)
			end
			if clear then
				at(if rng:NextNumber() < 0.6 then "Pine" else "Tree", tx, tz)
			end
		end
	end
	K.landmark("Cabin", function(add: Add)
		local logs = rgb(110, 72, 46)
		add(CFrame.new(0, 4, 0), Vector3.new(20, 8, 16), logs, M.Wood)
		for i, d in { 18, 13, 8, 3 } do
			add(CFrame.new(0, 8 + i * 1.5 - 0.75, 0), Vector3.new(22, 1.5, d), rgb(70, 46, 34), M.WoodPlanks)
		end
		add(CFrame.new(10.1, 3.5, 0), Vector3.new(0.2, 7, 4), rgb(56, 36, 26), M.WoodPlanks) -- the door
		add(CFrame.new(-11.5, 7, 4), Vector3.new(3, 14, 3), STONE, M.Cobblestone) -- a chimney up the west end, off centre
		add(CFrame.new(6, 1, 9), Vector3.new(6, 2, 2), WOOD, M.Wood) -- a woodpile
		add(CFrame.new(5, 2.5, 9), Vector3.new(3, 1, 2), WOOD, M.Wood)
	end, CFrame.new(-224, 0, 48))
	K.landmark("Campfire", function(add: any)
		add(CFrame.new(0, 0.4, 0), Vector3.new(5, 0.8, 1), WOOD, M.Wood)
		local log = add(CFrame.new(0, 0.4, 0), Vector3.new(1, 0.8, 5), WOOD, M.Wood)
		local fire = Instance.new("Fire")
		fire.Size, fire.Heat = 5, 8
		fire.Parent = log
		local light = Instance.new("PointLight")
		light.Color, light.Range, light.Brightness = rgb(255, 160, 80), 22, 2
		light.Parent = log
	end, CFrame.new(-203, 0, 56))
	K.landmark("WaterTower", function(add: Add) -- on four legs: shoot one out and it comes down
		for _, sx in { -1, 1 } do
			for _, sz in { -1, 1 } do
				add(CFrame.new(sx * 5, 12, sz * 5), Vector3.new(1.6, 24, 1.6), rgb(110, 70, 50), M.Metal)
			end
		end
		add(CFrame.new(0, 29, 0), Vector3.new(14, 10, 14), rgb(150, 160, 170), M.Metal)
		add(CFrame.new(0, 35, 0), Vector3.new(10, 2, 10), rgb(110, 118, 128), M.Metal)
	end, CFrame.new(-236, 0, -84))
	K.car("Car7", -214, -76, 0.4, rgb(240, 140, 40))
	K.car("Car8", -218, -96, -0.3, rgb(80, 80, 90))
	for _, r in ROCKS do
		at("Rock", r[1], r[2])
	end
	K.sign("FOREST", Vector3.new(-180, 34, -66), rgb(120, 200, 110))
end

function ArenaWorld.build(K: any)
	kinds(K)
	hub(K)
	roads(K)
	bossArena(K)
	downtown(K)
	farm(K)
	hazard(K)
	forest(K)
	K.into("Industrial")
	require(script.Parent.MilitaryBase)(K)
	K.into(nil)
end

return ArenaWorld
