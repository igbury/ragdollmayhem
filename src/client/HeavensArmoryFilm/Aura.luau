--!strict
-- HEAVEN'S ARMORY's aura round the player, painted the way anime does it (Agor's reference): a thin burning line right
-- on his outline and its glow behind him, fog that swells up round him, black ink that breaks into dots with a burning
-- edge, thin strands of smoke; he goes dark himself, and in the close-up the world behind him gives way to dark smoke.
-- His face is left alone: everyone has another. The pictures are painted by assets/finisher/aura_images.py (assets/finisher/upload/aura).
-- All of it stands on planes that face the lens, just behind him, and is worked out from the film frame alone; the
-- painted part changes on twos, what clings to the body goes with it every frame.
local Aura = {}

-- the pictures; cells: how many stages or kinds one has across and down, px: a cell's size in it
local SHEETS: { [string]: { x: number, y: number, px: Vector2 } } = {
	ink0 = { x = 2, y = 2, px = Vector2.new(512, 512) }, ink1 = { x = 2, y = 2, px = Vector2.new(512, 512) },
	ink2 = { x = 2, y = 2, px = Vector2.new(512, 512) }, ink3 = { x = 2, y = 2, px = Vector2.new(512, 512) },
	fog = { x = 2, y = 2, px = Vector2.new(512, 512) },
	wisp = { x = 4, y = 1, px = Vector2.new(256, 1024) },
}
Aura.IMAGES = { -- uploaded from assets/finisher/upload/aura
	ink0 = Content.fromUri("rbxassetid://76059493220494"), ink1 = Content.fromUri("rbxassetid://106500268676517"),
	ink2 = Content.fromUri("rbxassetid://125431802386737"), ink3 = Content.fromUri("rbxassetid://91775434114935"),
	fog = Content.fromUri("rbxassetid://100356449893869"), wisp = Content.fromUri("rbxassetid://105805104966580"),
	veil = Content.fromUri("rbxassetid://135717942194382"), glow = Content.fromUri("rbxassetid://119569121623775"),
} :: { [string]: Content }
function Aura.preload()
	local labels = {}
	for _, c in Aura.IMAGES do
		local l = Instance.new("ImageLabel") -- (by its id alone an image is not fetched)
		l.ImageContent = c
		table.insert(labels, l)
	end
	game:GetService("ContentProvider"):PreloadAsync(labels)
end

-- how strong it burns, by film frame: it lights up in the close-up, bursts out with the beam and once more as he points
local LEVEL = { { 116, 0 }, { 118, 1.35 }, { 124, 0.85 }, { 142, 1 }, { 146, 1.5 }, { 150, 1.7 }, { 168, 1 }, { 455, 1 }, { 459, 1.35 }, { 472, 1 }, { 493, 0 } }
local CLOSE = { from = 112, to = 146 } -- the close-up
local VEIL = { from = 117, over = 9 } -- the smoke closes in behind him

local BACK = 1.6 -- studs behind him: the plane it is painted on
local CANVAS = 22 -- studs, that plane's side
local rgb = Color3.fromRGB
local HOT, GOLD, AMBER, PLUM = rgb(255, 240, 200), rgb(255, 180, 66), rgb(220, 114, 22), rgb(34, 18, 26)

-- the light round every limb: so many times its size (the picture is full to half way out), from the dim wide one to the
-- white one on the line itself
local GLOWS = { { by = 3.2, alpha = 0.21, z = 2, colour = AMBER }, { by = 1.95, alpha = 0.72, z = 3, colour = rgb(255, 160, 40) }, { by = 1.42, alpha = 0.95, z = 6, colour = HOT } }

local function hash(a: number, b: number): number -- 0..1, always the same for the same two
	local v = math.sin(a * 127.1 + b * 311.7) * 43758.5453
	return v - math.floor(v)
end
local function level(frame: number): number
	for i = 2, #LEVEL do
		local a, b = LEVEL[i - 1], LEVEL[i]
		if frame <= b[1] then
			return a[2] + (b[2] - a[2]) * math.clamp((frame - a[1]) / (b[1] - a[1]), 0, 1)
		end
	end
	return 0
end

local function plane(folder: Instance, adornee: Instance, side: number): BillboardGui
	local g = Instance.new("BillboardGui")
	g.Size, g.LightInfluence, g.Brightness, g.ClipsDescendants = UDim2.fromScale(side, side), 0, 1, false
	g.ResetOnSpawn, g.Enabled = false, false
	g.Adornee = adornee :: any
	g.Parent = folder
	return g
end
local function sprite(parent: Instance, name: string, z: number): ImageLabel
	local l = Instance.new("ImageLabel")
	l.BackgroundTransparency, l.BorderSizePixel, l.AnchorPoint, l.ZIndex, l.Visible = 1, 0, Vector2.one / 2, z, false
	if Aura.IMAGES[name] then
		l.ImageContent = Aura.IMAGES[name]
	end
	local s = SHEETS[name]
	if s then
		l.ImageRectSize = s.px
	end
	l.Parent = parent
	return l
end
local function cell(l: ImageLabel, name: string, i: number)
	local s = SHEETS[name]
	l.ImageRectOffset = Vector2.new(i % s.x, i // s.x) * s.px
end

-- One thing that drifts up from the body, over and over: each time (`turn`) from another place. From hash(slot, turn):
type Drift = { image: string, n: number, life: number, z: number, seed: number, size: { number }, up: { number }, out: number, grow: number, alpha: number }
local FOG: Drift = { image = "fog", n = 14, life = 46, z = 1, seed = 1, size = { 3.2, 5.2 }, up = { 0.7, 2.4 }, out = 1.1, grow = 0.7, alpha = 0.8 }
local INKS: Drift = { image = "ink", n = 16, life = 30, z = 5, seed = 2, size = { 1.7, 3.2 }, up = { 0.8, 2 }, out = 0.6, grow = 0.25, alpha = 1 }
local WISPS: Drift = { image = "wisp", n = 5, life = 40, z = 7, seed = 3, size = { 3.6, 6 }, up = { 1, 2.6 }, out = 0.4, grow = 0.35, alpha = 0.6 }

-- `figure` is the player's copy in the film; `light`: less smoke (a slow device). Returns show(frame, eye, fov, bare, aspect):
-- `bare`, nothing of it (a silhouette); `aspect`, the screen's width over its height.
function Aura.build(folder: Instance, figure: Model, light: boolean): (number, CFrame, number, boolean, number) -> ()
	local torso = figure:FindFirstChild("UpperTorso") :: BasePart?
	if not torso then
		return function() end
	end
	local line = Instance.new("Highlight")
	line.FillColor, line.OutlineColor, line.DepthMode, line.Enabled = rgb(34, 14, 6), HOT, Enum.HighlightDepthMode.Occluded, false
	line.Adornee, line.Parent = figure, folder

	local canvas = plane(folder, torso, CANVAS)
	local limbs: { { part: BasePart, glows: { ImageLabel }, size: Vector3 } } = {}
	for _, p in figure:GetDescendants() do -- hair and hats too (not wings or a cape: their box would be one big patch of light)
		if p:IsA("BasePart") and p.Transparency < 1 and #limbs < 24 and (p.Name ~= "Handle" or math.max(p.Size.X, p.Size.Y, p.Size.Z) < 2.6) then
			local glows = {}
			for _, g in GLOWS do
				local l = sprite(canvas, "glow", g.z)
				l.ImageColor3, l.Visible = g.colour, true
				table.insert(glows, l)
			end
			table.insert(limbs, { part = p, glows = glows, size = p.Size * (if p.Name == "Handle" then 0.9 else 1) }) -- (hair does not fill its box)
		end
	end
	local drifts: { { kind: Drift, list: { ImageLabel } } } = {}
	for _, kind in { FOG, INKS, WISPS } do
		local list = {}
		for i = 1, if light then math.ceil(kind.n * 0.6) else kind.n do
			table.insert(list, sprite(canvas, if kind.image == "ink" then "ink" .. i % 4 else kind.image, kind.z))
		end
		table.insert(drifts, { kind = kind, list = list })
	end

	local far = Instance.new("Part") -- what the smoke behind him hangs on: it goes with the lens
	far.Anchored, far.CanCollide, far.CanQuery, far.CanTouch, far.CastShadow, far.Transparency, far.Size = true, false, false, false, false, 1, Vector3.one * 0.1
	far.Parent = folder
	local veil = plane(folder, far, 1)
	local smoke = sprite(veil, "veil", 1)
	smoke.Position, smoke.ScaleType, smoke.Visible = UDim2.fromScale(0.5, 0.5), Enum.ScaleType.Crop, true

	local painted = -1
	return function(frame: number, eye: CFrame, fov: number, bare: boolean, aspect: number)
		local whole = math.floor(frame + 1e-6)
		local on = level(whole)
		local lit = on > 0 and not bare
		local close = whole >= CLOSE.from and whole <= CLOSE.to
		canvas.Enabled, line.Enabled = lit, lit
		local shut = if close and not bare then math.clamp((frame - VEIL.from) / VEIL.over, 0, 1) else 0
		veil.Enabled = shut > 0

		if not lit then
			return
		end

		line.FillTransparency = 1 - (if close then 0.3 else 0.5) * math.min(on, 1)
		line.OutlineTransparency = math.clamp(1 - on, 0, 1)

		-- a place (x, y, z) as the lens sees it, w by h studs there, painted on the plane behind him
		local at = eye:PointToObjectSpace(torso.Position)
		local depth = math.max(-at.Z, 1)
		canvas.StudsOffset = Vector3.new(0, 0, -BACK)
		local function put(l: GuiObject, x: number, y: number, z: number, w: number, h: number)
			local s = (depth + BACK) / math.max(-z, 0.5)
			l.Position = UDim2.fromScale(0.5 + (x * s - at.X) / CANVAS, 0.5 - (y * s - at.Y) / CANVAS)
			l.Size = UDim2.fromScale(w * s / CANVAS, h * s / CANVAS)
		end
		for i, limb in limbs do
			local cf, size = limb.part.CFrame, limb.size
			local p, x, y, z = eye:PointToObjectSpace(cf.Position), eye:VectorToObjectSpace(cf.RightVector), eye:VectorToObjectSpace(cf.UpVector), eye:VectorToObjectSpace(cf.LookVector)
			local along = Vector2.new(y.X, y.Y)
			along = if along.Magnitude > 0.2 then along.Unit else Vector2.yAxis -- up the limb as it is seen, and across it
			local wide = math.abs(x.X * along.Y - x.Y * along.X) * size.X + math.abs(z.X * along.Y - z.Y * along.X) * size.Z
			local tall = math.abs(y.X * along.X + y.Y * along.Y) * size.Y + math.abs(z.X * along.X + z.Y * along.Y) * size.Z
			local turn = math.deg(math.atan2(along.X, along.Y))
			local beat = 0.85 + 0.3 * hash(i, whole // 2)
			for k, l in limb.glows do
				local g = GLOWS[k]
				local by = 1 + (g.by - 1) * on * (if k == 1 then 1 else beat) * (if close then 1 else 1.35)
				put(l, p.X, p.Y + (if k == 1 and not close then 0.14 * (by - 1) * size.Y else 0), p.Z, wide * by, tall * by) -- (from afar the wide one burns upwards)
				l.Rotation = turn
				l.ImageTransparency = 1 - math.min(g.alpha * on, 1)
			end
		end

		if shut > 0 then
			local gone = depth + 3.5
			far.CFrame = eye * CFrame.new(0, 0, -gone)
			local h = 2 * gone * math.tan(math.rad(fov / 2)) * 1.06
			veil.Size = UDim2.fromScale(h * aspect, h)
			local swell = 1.04 + 0.1 * (frame - VEIL.from) / 30
			smoke.Size = UDim2.fromScale(swell, swell)
			smoke.ImageTransparency = 1 - shut
		end

		local step = whole // 2 * 2
		if step == painted then
			return
		end
		painted = step
		-- from afar it is bigger, stands higher over him and burns lighter, to be seen
		local big, high, dark = if close then 1 else 1.4, if close then 1 else 2.4, if close then 0.5 else 0.2
		for _, group in drifts do
			local kind = group.kind
			for i, l in group.list do
				local t = step + (i - 1) / #group.list * kind.life + 1000
				local turn, u = t // kind.life, t % kind.life / kind.life
				if step - u * kind.life < LEVEL[1][1] - (if kind == FOG then 12 else 8) then
					l.Visible = false -- (it would have started before the aura did)
					continue
				end
				local function r(n: number): number
					return hash(i + kind.seed * 100, turn * 7 + n)
				end
				local side = if (i + turn) % 2 == 0 then 1 else -1
				local x = side * (0.35 + 1.5 * r(1)) * (if close then 1 + kind.out * u else 1.3 - 0.7 * u)
				local y = -2.2 + 4.2 * r(2) + (kind.up[1] + (kind.up[2] - kind.up[1]) * r(3)) * u * high
				local s = (kind.size[1] + (kind.size[2] - kind.size[1]) * r(4)) * (0.75 + kind.grow * u) * (if kind == INKS then math.min(on, 1.1) else on) * big
				local a = kind.alpha * math.min(u / 0.16, (1 - u) / 0.45, 1) * math.min(on, 1)
				local w = s
				if kind == FOG then
					cell(l, "fog", math.floor(r(5) * 4))
					l.Rotation = r(6) * 360 + side * 25 * u
					local c = r(7)
					l.ZIndex = if c < dark then 4 else kind.z -- (the dark lies over the light)
					l.ImageColor3 = if c < dark then PLUM elseif c < 0.8 then AMBER else GOLD
					a *= if c < dark then 0.85 elseif c < 0.8 then (if close then 0.5 else 0.72) else 0.35
				elseif kind == INKS then
					cell(l, "ink" .. i % 4, math.min(math.floor(u * 4.2), 3))
					l.Rotation = r(6) * 360
				else
					cell(l, "wisp", math.floor(r(5) * 4))
					w = s / 4
					l.Rotation = side * (4 + 14 * r(6))
					l.ImageColor3 = rgb(255, 226, 178)
				end
				put(l, at.X + x, at.Y + y, at.Z, w, s)
				l.ImageTransparency = 1 - a
				l.Visible = a > 0.02
			end
		end
	end
end

return Aura
