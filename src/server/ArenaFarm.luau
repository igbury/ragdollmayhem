--!strict
-- The farm on the Arena's south-west terrace (server/ArenaWorld calls this), all in small pieces: a plank barn with a loft,
-- stalls, sliding doors and a cupola; two silos of stacked rings; a windmill on a tapering tower, on its own hill; wheat,
-- pumpkins and carrots on the field strips (ArenaGround's tiles); a fence with an open gate; hay, a tractor, a hen coop, a
-- pig pen, a well, a scarecrow. Each piece is a Map landmark: it breaks and mends like the rest.
-- The boxes keep the coordinates the farm was first built at, on flat ground; AT moves each piece to where it stands now.
local ArenaGround = require(script.Parent.ArenaGround)

type Add = (CFrame, Vector3, Color3, Enum.Material) -> BasePart
type Kit = { landmark: (string, (Add) -> (), CFrame?) -> (), shade: (Random, Color3, number) -> Color3 }

local AT: { [string]: { number } } = { -- x, z of the move, then a spot it stands on: the height is the ground there
	Barn = { 0, 16, -126, 150 }, Silo = { -50.7, 22, -154.7, 138 }, Silo2 = { -60.7, 41.5, -154.7, 148.5 }, HayBales = { -6, 28, -110, 180 },
	Fence = { 0, 16, -200, 168 }, Crops = { 0, 16, -200, 168 }, Scarecrow = { 0, 16, -200, 188 }, Tractor = { 0, 16, -130, 188 },
	Coop = { -2, -1, -114, 199 }, PigPen = { 0, -13, -146, 201 }, Well = { 10, 0, -162, 236 }, Windmill = { 0, 14, -200, 238 },
}
local PLANK, WOOD = Color3.fromRGB(150, 110, 70), Color3.fromRGB(128, 82, 52)
local GLASS, STONE = Color3.fromRGB(54, 74, 102), Color3.fromRGB(190, 182, 170)

return function(K: Kit)
	local SMOOTH, shade = Enum.Material.SmoothPlastic, K.shade
	local function c(x: number, y: number, z: number): CFrame
		return CFrame.new(x, y, z)
	end
	local function landmark(name: string, make: (Add) -> ())
		local a = AT[name]
		K.landmark(name, make, CFrame.new(a[1], ArenaGround.height(a[3], a[4]), a[2]))
	end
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
		bale(b, -102.5, 0, 136.5, HAY[1]) -- by the barn doors
		bale(b, -102.5, 0, 140.7, HAY[2])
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
	landmark("Fence", function(add)
		for _, b in fence do
			add(b[1], b[2], b[3], b[4])
		end
	end)

	-- the field strips (ArenaGround): wheat on the green ones, pumpkins and carrots on the dirt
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
end
