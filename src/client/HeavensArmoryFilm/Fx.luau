--!strict
--!native
-- HEAVEN'S ARMORY's effects: plays assets/finisher/bake_fx.py's bake (FxShapes: the shapes, FxTracks1..n: where each
-- effect is, which of its shapes it shows and how see-through; their headers describe the binary) as Neon
-- MeshParts. An effect keeps a part from its shape's pool while it lives; what is free waits far above the stage.
local Fx = {}

local AWAY = CFrame.new(0, 6000, 0) -- (over the sky dome)

export type Shape = { name: string, centre: Vector3, size: Vector3 }

-- at `origin`, under `folder`. `template(i)` is shape i's MeshPart to clone (nil: not imported, its effects are missing),
-- `turn` what an imported mesh needs turning back by.
-- Returns play(frame, eye, bare): everything where it is at that (fractional) film frame, seen from eye; `bare`: without
-- the sky and the land (a silhouette). `tint(name, frame)` is the colour of a piece of the sky or the land.
function Fx.build(folder: Instance, origin: CFrame, shapes: { Shape }, tracks: { { count: number, data: string } },
	template: (number) -> MeshPart?, turn: CFrame, tint: (string, number) -> Color3): (number, CFrame, boolean?) -> ()
	local bufs: { buffer } = {}
	local at: { number }, first: { number }, from: { number }, to: { number }, flags: { number }, count: { number } = {}, {}, {}, {}, {}, {}
	for _, t in tracks do
		local b = game:GetService("EncodingService"):Base64Decode(buffer.fromstring(t.data))
		local o = 0
		for _ = 1, t.count do
			local n = buffer.readu16(b, o + 7)
			table.insert(bufs, b)
			table.insert(first, buffer.readu16(b, o) + 1)
			table.insert(from, buffer.readu16(b, o + 2))
			table.insert(to, buffer.readu16(b, o + 4))
			table.insert(flags, buffer.readu8(b, o + 6))
			table.insert(count, n)
			table.insert(at, o + 9)
			o += 9 + n * 24
		end
	end

	type Held = { part: MeshPart, shape: number, size: Vector3, alpha: number }
	local free: { { Held } } = {}
	local held: { [number]: Held } = {}
	local cursor = table.create(#at, 0) -- the sample each effect was last at
	local moved: { BasePart }, frames: { CFrame } = {}, {}

	local function take(shape: number): Held?
		local pool = free[shape]
		if pool and #pool > 0 then
			return table.remove(pool)
		end
		local src = template(shape)
		if not src then
			return nil
		end
		local p = src:Clone()
		p.CFrame = AWAY
		p.Parent = folder
		return { part = p, shape = shape, size = Vector3.zero, alpha = -1 }
	end
	local function drop(i: number)
		local h = held[i]
		if h then
			held[i] = nil
			free[h.shape] = free[h.shape] or {}
			table.insert(free[h.shape], h)
			table.insert(moved, h.part)
			table.insert(frames, AWAY)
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

	return function(frame: number, eye: CFrame, bare: boolean?)
		table.clear(moved)
		table.clear(frames)
		local whole = math.floor(frame + 1e-6)
		for i in held do
			if whole < from[i] or whole > to[i] or bare and flags[i] >= 4 then
				drop(i)
			end
		end
		local up = eye.UpVector
		for i = 1, #at do
			if from[i] > whole then
				break -- (they are in order of their first frame)
			end
			if to[i] < whole or bare and flags[i] >= 4 then
				continue
			end
			local f = if flags[i] // 2 % 2 == 1 then from[i] + (whole - from[i]) // 2 * 2 else math.min(frame, to[i])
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
			local h = held[i]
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
			local cf, s, alpha = read(b, o)
			local f0 = buffer.readu16(b, o)
			if k < n - 1 and f > f0 then
				local cf2, s2, alpha2 = read(b, o + 24)
				local u = (f - f0) / (buffer.readu16(b, o + 24) - f0)
				cf, s, alpha = cf:Lerp(cf2, u), s:Lerp(s2, u), alpha + (alpha2 - alpha) * u
			end
			cf = origin * cf
			if flags[i] % 2 == 1 then -- a flat shape lies in x and z: its y faces the lens, its -z is up the screen
				local toEye = (eye.Position - cf.Position).Unit
				cf = CFrame.fromMatrix(cf.Position, up:Cross(toEye).Unit, toEye)
			end
			local info = shapes[shape]
			if flags[i] >= 4 then
				h.part.Color = tint(info.name, whole)
			end
			if not h.size:FuzzyEq(s, 1e-3) then
				h.size = s
				h.part.Size = info.size * s
			end
			if math.abs(alpha - h.alpha) > 0.01 then
				h.alpha = alpha
				h.part.Transparency = 1 - alpha
			end
			table.insert(moved, h.part)
			table.insert(frames, cf * CFrame.new(info.centre * s) * turn)
		end
		workspace:BulkMoveTo(moved, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end
end

return Fx
