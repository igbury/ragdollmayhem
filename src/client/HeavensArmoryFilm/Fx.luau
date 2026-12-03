--!strict
--!native
-- HEAVEN'S ARMORY's effects: plays assets/finisher/bake_fx.py's bake (FxShapes: the shapes, FxTracks1..n: where each
-- effect is, which of its shapes it shows and how see-through; their headers describe the binary) as Neon
-- MeshParts. An effect keeps a part from its shape's pool while it lives; what is free waits far above the stage.
-- Up to 600 live at once, so a frame only touches what changes: a sample is unpacked once, what stands still is left
-- alone, and the sky's slow pieces take turns (see LAZY).
local Fx = {}

-- where a free part waits, over the sky dome: each has its own place (a thousand in one spot, the engine took 10 us to get one out)
local function berth(n: number): CFrame
	return CFrame.new(n % 50 * 24 - 600, 6000 + n // 2500 * 24, n // 50 % 50 * 24 - 600)
end
-- the pieces of the sky move one in so many at a time; all of them when the lens jumps (a cut), or they would face the old one
local LAZY, LAZY_LIGHT = 2, 4
local JUMP, JUMP_TURN = 12, math.cos(math.rad(6))
-- the light film leaves these out: one in so many is left, of none of the 0s
local THIN: { [string]: number } = { SR_SKY_Mote = 0, SR_SKY_Spark = 2, Shard = 2, E130_16 = 2, E130_22 = 2, E185_16 = 2, E185_22 = 2 }

export type Shape = { name: string, centre: Vector3, size: Vector3 }

-- at `origin`, under `folder`. `template(i)` is shape i's MeshPart to clone (nil: not imported, its effects are missing),
-- `turn` what an imported mesh needs turning back by. `light`: fewer of the small ones (a slow device).
-- Returns play(frame, eye, hide): everything where it is at that (fractional) film frame, seen from eye; `hide`, in a
-- silhouette: "sky" without the sky and the land, "all" nothing of it; and fill(seconds): for that long, gets parts ready
-- that the film will need.
-- `tint(name, frame)` is the colour of a piece of the sky or the land.
function Fx.build(folder: Instance, origin: CFrame, shapes: { Shape }, tracks: { { count: number, data: string } },
	template: (number) -> MeshPart?, turn: CFrame, tint: (string, number) -> Color3, light: boolean): ((number, CFrame, string?) -> (), (number) -> ())
	local bufs: { buffer } = {}
	local at: { number }, first: { number }, from: { number }, to: { number }, flags: { number }, count: { number } = {}, {}, {}, {}, {}, {}
	local thin: { [number]: string }, seen: { [string]: number } = {}, {} -- by shape: its name in THIN
	if light then
		for i, s in shapes do
			for name in THIN do
				if s.name:sub(1, #name) == name then
					thin[i] = name
				end
			end
		end
	end
	for _, t in tracks do
		local b = game:GetService("EncodingService"):Base64Decode(buffer.fromstring(t.data))
		local o = 0
		for _ = 1, t.count do
			local n, shape = buffer.readu16(b, o + 7), buffer.readu16(b, o) + 1
			local name = thin[shape]
			local keep = true
			if name then
				seen[name] = (seen[name] or 0) + 1
				keep = THIN[name] > 0 and seen[name] % THIN[name] == 0
			end
			if keep then
				table.insert(bufs, b)
				table.insert(first, shape)
				table.insert(from, buffer.readu16(b, o + 2))
				table.insert(to, buffer.readu16(b, o + 4))
				table.insert(flags, buffer.readu8(b, o + 6))
				table.insert(count, n)
				table.insert(at, o + 9)
			end
			o += 9 + n * 24
		end
	end

	-- k: the sample it is at (-1: none yet), f0 and f1 that one's frame and the next one's; cf, s, alpha at the first and cf2, s2,
	-- alpha2 at the second, or `still` when they are the same; f: the frame it was last put at; hid: put away for a silhouette
	type Held = { part: MeshPart, away: CFrame, shape: number, size: Vector3, shown: number, colour: Color3?, k: number, f: number, f0: number, f1: number, still: boolean, hid: boolean,
		cf: CFrame, s: Vector3, alpha: number, cf2: CFrame, s2: Vector3, alpha2: number }
	local free: { { Held } } = {}
	local held: { [number]: Held } = {}
	local cursor = table.create(#at, 0) -- the sample each effect was last at
	local moved: { BasePart }, frames: { CFrame } = {}, {}

	local made = 0
	local function make(shape: number): Held?
		local src = template(shape)
		if not src then
			return nil
		end
		local p = src:Clone()
		made += 1
		local away = berth(made)
		p.CFrame = away
		p.Parent = folder
		return { part = p, away = away, shape = shape, size = Vector3.zero, shown = -1, k = -1, f = -1, f0 = 0, f1 = 0, still = false, hid = false,
			cf = CFrame.identity, s = Vector3.one, alpha = 1, cf2 = CFrame.identity, s2 = Vector3.one, alpha2 = 1 }
	end
	local function take(shape: number): Held?
		local pool = free[shape]
		if pool and #pool > 0 then
			local h = table.remove(pool) :: Held
			h.k, h.hid = -1, false
			return h
		end
		return make(shape)
	end
	local function drop(i: number)
		local h = held[i]
		if h then
			held[i] = nil
			free[h.shape] = free[h.shape] or {}
			table.insert(free[h.shape], h)
			table.insert(moved, h.part)
			table.insert(frames, h.away)
		end
	end
	local function read(b: buffer, o: number): (CFrame, Vector3, number)
		local f16 = buffer.readi16
		local cf = CFrame.new(f16(b, o + 4) / 40, f16(b, o + 6) / 40, f16(b, o + 8) / 40,
			f16(b, o + 10) / 32767, f16(b, o + 12) / 32767, f16(b, o + 14) / 32767, f16(b, o + 16) / 32767)
		local u16 = buffer.readu16
		local s = Vector3.new(math.exp(u16(b, o + 18) / 3000 - 10), math.exp(u16(b, o + 20) / 3000 - 10), math.exp(u16(b, o + 22) / 3000 - 10))
		return cf, s, buffer.readu8(b, o + 3) / 255
	end

	-- how many of each shape are up at once at the most: cloned one by one as they turn up, a salvo's would cost a frame
	local wanted: { { shape: number, n: number } } = {}
	do
		local change: { [number]: { [number]: number } } = {}
		local function add(shape: number, frame: number, by: number)
			local c = change[shape]
			if not c then
				c = {}
				change[shape] = c
			end
			c[frame] = (c[frame] or 0) + by
		end
		for i = 1, #at do
			local b, base, n = bufs[i], at[i], count[i]
			local shape, since = first[i] + buffer.readu8(b, base + 2), from[i]
			for k = 1, n - 1 do
				local o = base + k * 24
				local next = first[i] + buffer.readu8(b, o + 2)
				if next ~= shape then
					local f = math.clamp(buffer.readu16(b, o), from[i], to[i])
					add(shape, since, 1)
					add(shape, f + 1, -1)
					shape, since = next, f
				end
			end
			add(shape, since, 1)
			add(shape, to[i] + 1, -1)
		end
		for shape, c in change do
			local times: { number } = {}
			for f in c do
				table.insert(times, f)
			end
			table.sort(times)
			local n, most = 0, 0
			for _, f in times do
				n += c[f]
				most = math.max(most, n)
			end
			table.insert(wanted, { shape = shape, n = most })
		end
	end
	local function fill(seconds: number)
		local since = os.clock()
		while #wanted > 0 and os.clock() - since < seconds do
			local w = wanted[#wanted]
			local h = if w.n > 0 then make(w.shape) else nil
			if h then
				free[w.shape] = free[w.shape] or {}
				table.insert(free[w.shape], h)
				w.n -= 1
			else
				table.remove(wanted)
			end
		end
	end

	local tick, lastFrame, lastEye = 0, -1, CFrame.identity
	return function(frame: number, eye: CFrame, hide: string?)
		table.clear(moved)
		table.clear(frames)
		local whole = math.floor(frame + 1e-6)
		for i, h in held do
			if whole < from[i] or whole > to[i] then
				drop(i)
			elseif hide and (hide == "all" or flags[i] >= 4) and not h.hid then -- (it keeps its part: it is back a frame or two later)
				h.hid = true
				table.insert(moved, h.part)
				table.insert(frames, h.away)
			end
		end
		tick += 1
		local step = frame - lastFrame
		local cut = step < 0 or step > 3 or (eye.Position - lastEye.Position).Magnitude > JUMP or eye.LookVector:Dot(lastEye.LookVector) < JUMP_TURN
		local turns = if cut then 1 elseif step < 0.75 then (if light then LAZY_LIGHT else LAZY) elseif light then 2 else 1 -- (a device that is slow anyway: fewer)
		lastFrame, lastEye = frame, eye
		local up, lens = eye.UpVector, eye.Position
		for i = 1, #at do
			if from[i] > whole or hide == "all" then
				break -- (they are in order of their first frame)
			end
			local flag = flags[i]
			if to[i] < whole or hide and flag >= 4 then
				continue
			end
			local h = held[i]
			local back = h ~= nil and h.hid
			if h and flag >= 4 and turns > 1 and not back and (i + tick) % turns ~= 0 then
				continue
			end
			local f = if flag // 2 % 2 == 1 then from[i] + (whole - from[i]) // 2 * 2 else math.min(frame, to[i])
			local faces = flag % 2 == 1
			if h and h.f == f and h.k >= 0 and not faces and not back then
				continue
			end
			local b, base, n = bufs[i], at[i], count[i]
			local k = cursor[i]
			if buffer.readu16(b, base + k * 24) > f then
				k = 0
			end
			while k < n - 1 and buffer.readu16(b, base + (k + 1) * 24) <= f do
				k += 1
			end
			cursor[i] = k
			local o = base + k * 24
			local shape = first[i] + buffer.readu8(b, o + 2)
			if h and h.shape ~= shape then
				drop(i)
				h = nil :: any
			end
			if not h then
				local new = take(shape)
				if not new then
					continue
				end
				h = new
				held[i] = h
			end
			if h.k ~= k then
				h.k = k
				h.cf, h.s, h.alpha = read(b, o)
				h.f0 = buffer.readu16(b, o)
				h.still = k >= n - 1
				if not h.still then
					h.cf2, h.s2, h.alpha2 = read(b, o + 24)
					h.f1 = buffer.readu16(b, o + 24)
					h.still = h.cf == h.cf2 and h.s == h.s2 and h.alpha == h.alpha2
				end
			elseif h.still and not faces and not back and flag < 4 then
				h.f = f
				continue
			end
			h.f, h.hid = f, false
			local cf, s, alpha = h.cf, h.s, h.alpha
			if not h.still and f > h.f0 then
				local u = (f - h.f0) / (h.f1 - h.f0)
				cf, s, alpha = cf:Lerp(h.cf2, u), s:Lerp(h.s2, u), alpha + (h.alpha2 - alpha) * u
			end
			cf = origin * cf
			if faces then -- a flat shape lies in x and z: its y faces the lens, its -z is up the screen
				local toEye = (lens - cf.Position).Unit
				cf = CFrame.fromMatrix(cf.Position, up:Cross(toEye).Unit, toEye)
			end
			local info = shapes[shape]
			if flag >= 4 then
				local c = tint(info.name, whole)
				if c ~= h.colour then
					h.colour = c
					h.part.Color = c
				end
			end
			if not h.size:FuzzyEq(s, 1e-3) then
				h.size = s
				h.part.Size = info.size * s
			end
			if math.abs(alpha - h.shown) > 0.01 then
				h.shown = alpha
				h.part.Transparency = 1 - alpha
			end
			table.insert(moved, h.part)
			table.insert(frames, cf * CFrame.new(info.centre * s) * turn)
		end
		workspace:BulkMoveTo(moved, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end, fill
end

return Fx
