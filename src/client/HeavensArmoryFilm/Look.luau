--!strict
-- HEAVEN'S ARMORY's light, sky and frame looks, by v7's film frames (assets/finisher/sword_rain.py; the frames are
-- listed in the vault card, "Osie czasu v7"). The map's own picture (its post effects and air, which blow the film's
-- neons up into flares) is put away while the film runs and given back by leave().
--
-- The Neon material shows a colour through a steep curve: neon(255, 176, 50) is the part colour that comes out as that
-- on screen, measured in Studio with this module's picture (Retro tonemapper, nothing else). White is 0.53; a neon only
-- halos above about 0.6.
local Lighting = game:GetService("Lighting")

local Look = {}

-- part colour -> screen (0-255), per channel; assets/finisher/bake_fx.py has the same list
local CURVE = { { 0, 0 }, { 0.0715, 1.5 }, { 0.107, 5 }, { 0.143, 14 }, { 0.179, 27 }, { 0.214, 43 }, { 0.25, 58 }, { 0.286, 75 }, { 0.321, 93 },
	{ 0.357, 117 }, { 0.393, 143 }, { 0.429, 171 }, { 0.464, 203 }, { 0.5, 234 }, { 0.53, 255 } }
local function channel(v: number): number
	for i = 2, #CURVE do
		local a, b = CURVE[i - 1], CURVE[i]
		if v <= b[2] then
			return a[1] + (b[1] - a[1]) * (v - a[2]) / (b[2] - a[2])
		end
	end
	return CURVE[#CURVE][1]
end
function Look.neon(r: number, g: number, b: number): Color3
	return Color3.new(channel(r), channel(g), channel(b))
end
local neon = Look.neon

-- the stage's glowing pieces, by the material in their name ("SR_SwordMesh__SR_Glow"), read off v7's render
Look.GLOW = {
	SR_Glow = neon(255, 246, 140),
	SR_GlowWhite = Color3.new(0.66, 0.65, 0.6),
	SR_PortalRim = neon(255, 236, 57),
	SR_PortalInner = neon(255, 250, 124),
	SR_PortalHalo = neon(255, 176, 50),
	SR_Window = neon(255, 238, 150),
} :: { [string]: Color3 }

-- what the sky's and the land's own colours (baked in their meshes) are multiplied by, per part-colour channel
local WHOLE, DEEP = Color3.new(1, 1, 1), Color3.new(0.66, 0.64, 0.7)
function Look.tint(name: string, frame: number): Color3
	if name == "SR_SKY_Nebula_0" then -- it stays over the gate and the fall, gone dark
		return WHOLE:Lerp(DEEP, math.clamp((frame - 728) / 8, 0, 1))
	elseif name == "SR_SKY_RidgesDusk_0" then -- (a peak's lit side had the very colour of the sky behind it)
		return Color3.new(0.95, 0.9, 0.96)
	end
	return WHOLE
end

-- from film frame `at` on (`ease`: this many frames from the light before it). The sun stands where v7's light comes
-- from: low behind the houses at dusk, then overhead, the dome's gold; after the slam on the lens's side.
type Light = {
	at: number, ease: number?, sky: string, clock: number, latitude: number, brightness: number, sun: Color3, ambient: Color3,
	lawn: Color3, field: Color3, -- the grass by the houses and beyond them (Neon, like the sky: exactly this colour)
	tint: Color3?, saturation: number?, contrast: number?,
	points: { [string]: number }?, -- brightness of the lamps below
}
local rgb = Color3.fromRGB
local NIGHT_LAWN, NIGHT_FIELD, GOLD_LAWN, GOLD_FIELD = neon(9, 13, 11), neon(7, 8, 14), neon(78, 94, 58), neon(34, 37, 30)
local LIGHTS: { Light } = {
	-- (no lamp here: the engine takes some three seconds over a place it has just come to)
	{ at = 1, sky = "SkyDusk", clock = 8.7, latitude = -48, brightness = 6, sun = rgb(255, 120, 20), ambient = rgb(164, 106, 94), lawn = neon(86, 66, 46), field = neon(84, 64, 50) },
	-- seen from the sun's side from here on: what lit the plaza along would burn the houses out
	{ at = 67, sky = "SkyDusk", clock = 8.7, latitude = -48, brightness = 1.6, sun = rgb(120, 50, 16), ambient = rgb(138, 86, 82), lawn = neon(72, 58, 45), field = neon(78, 60, 48) },
	{ at = 112, sky = "SkyDusk", clock = 8.7, latitude = -48, brightness = 1.6, sun = rgb(120, 50, 16), ambient = rgb(150, 98, 92), lawn = neon(72, 58, 45), field = neon(78, 60, 48),
		points = { Face = 0.75 } },
	-- the aura lights up, the world goes dark behind him (see Aura)
	{ at = 127, ease = 10, sky = "SkyDusk", clock = 8.7, latitude = -48, brightness = 0.6, sun = rgb(160, 80, 10), ambient = rgb(104, 62, 48), lawn = neon(72, 58, 45), field = neon(78, 60, 48),
		points = { Face = 0.3 } },
	{ at = 150, sky = "SkyDusk", clock = 8.7, latitude = -48, brightness = 1.6, sun = rgb(120, 50, 16), ambient = rgb(138, 86, 82), lawn = neon(72, 58, 45), field = neon(78, 60, 48) },
	-- from here the light is gold (the beam, the circles, the swords) and the shadows are the sky's violet
	{ at = 160, sky = "SkyNight", clock = 12, latitude = 30, brightness = 0.1, sun = rgb(40, 60, 160), ambient = rgb(32, 28, 66), lawn = NIGHT_LAWN, field = NIGHT_FIELD,
		points = { Aura = 0.8 } },
	{ at = 232, ease = 30, sky = "SkyNight", clock = 12, latitude = 8, brightness = 4.6, sun = rgb(150, 102, 6), ambient = rgb(76, 58, 92), lawn = GOLD_LAWN, field = GOLD_FIELD,
		points = { Aura = 0.4 } },
	{ at = 402, sky = "SkyNight", clock = 12, latitude = 8, brightness = 4.6, sun = rgb(150, 102, 6), ambient = rgb(84, 64, 98), lawn = GOLD_LAWN, field = GOLD_FIELD,
		points = { Aura = 0.4, Hero = 1.6 } },
	{ at = 500, ease = 40, sky = "SkyNight", clock = 12, latitude = 8, brightness = 4.6, sun = rgb(150, 102, 6), ambient = rgb(76, 58, 92), lawn = GOLD_LAWN, field = GOLD_FIELD,
		points = { Plaza = 0.4 } },
	{ at = 589, sky = "SkyNight", clock = 12, latitude = 8, brightness = 4.2, sun = rgb(150, 102, 6), ambient = rgb(72, 54, 96), lawn = GOLD_LAWN, field = GOLD_FIELD,
		points = { Plaza = 0.35, Rim = 0.5 } },
	{ at = 742, ease = 9, sky = "SkyNight", clock = 12, latitude = -40, brightness = 0.6, sun = rgb(110, 76, 60), ambient = rgb(46, 38, 64), lawn = NIGHT_LAWN, field = NIGHT_FIELD },
	-- the gate, too high up for a lamp (see the film's FOCUS): the sun lights the clouds' tops round it
	{ at = 776, sky = "SkyNight", clock = 12, latitude = -40, brightness = 2.4, sun = rgb(150, 96, 20), ambient = rgb(86, 64, 98), lawn = NIGHT_LAWN, field = NIGHT_FIELD },
	{ at = 812, sky = "SkyNight", clock = 12, latitude = -40, brightness = 3.4, sun = rgb(160, 104, 16), ambient = rgb(112, 82, 92), lawn = NIGHT_LAWN, field = NIGHT_FIELD,
		points = { Tip = 0.5 } },
	{ at = 865, sky = "SkyNight", clock = 12, latitude = -40, brightness = 1.2, sun = rgb(140, 90, 24), ambient = rgb(66, 52, 78), lawn = NIGHT_LAWN, field = NIGHT_FIELD,
		points = { Tip = 0.5 } },
	-- the tip over the dummy: violet from behind, and more and more gold from above till it strikes
	{ at = 934, ease = 14, sky = "SkyNight", clock = 12, latitude = 30, brightness = 0.3, sun = rgb(60, 50, 120), ambient = rgb(38, 33, 62), lawn = NIGHT_LAWN, field = NIGHT_FIELD,
		points = { Plaza = 0.3, Over = 0.9, Rim = 0.7 } },
	{ at = 964, ease = 22, sky = "SkyNight", clock = 12, latitude = 30, brightness = 0.3, sun = rgb(60, 50, 120), ambient = rgb(46, 36, 60), lawn = NIGHT_LAWN, field = NIGHT_FIELD,
		points = { Plaza = 0.4, Over = 1.7, Rim = 0.7 } },
	{ at = 967, sky = "SkyNight", clock = 12, latitude = -10, brightness = 1.4, sun = rgb(130, 76, 10), ambient = rgb(70, 48, 44), lawn = NIGHT_LAWN, field = NIGHT_FIELD,
		points = { Embers = 0.5 } },
	{ at = 976, sky = "SkyGold", clock = 12, latitude = -10, brightness = 2.8, sun = rgb(140, 86, 14), ambient = rgb(100, 50, 48), lawn = neon(46, 20, 22), field = neon(34, 12, 19),
		tint = rgb(255, 240, 214), contrast = 0.04, saturation = -0.12, points = { Embers = 0.5 } },
}
-- light that flares up on a blow and dies away: lamp, its first frame, how bright on top, over how many frames
local PULSES: { { lamp: string, at: number, by: number, over: number } } = {
	{ lamp = "Embers", at = 966, by = 2, over = 46 },
}
for at, by in { [514] = 1.2, [591] = 0.8, [601] = 0.8, [609] = 0.8, [618] = 1.3, [625] = 0.8, [634] = 0.7, [640] = 0.7, [651] = 1.2, [656] = 0.8, [666] = 0.8, [673] = 0.8,
	[687] = 1.4 } do -- the swords going into the dummy (never on a silhouette's frames: a lamp would show in them)
	table.insert(PULSES, { lamp = "Hit", at = at, by = by, over = 8 })
end

-- studs from the plaza's middle; Tip: from the colossus' point, which it comes down with (the engine only keeps up with it
-- while it is slow: Over stands where the point stops over the dummy)
local POINTS: { [string]: { at: Vector3, colour: Color3, range: number } } = {
	Plaza = { at = Vector3.new(-2, 9, -4), colour = rgb(255, 214, 140), range = 36 },
	Aura = { at = Vector3.new(0, 27, -4), colour = rgb(255, 205, 120), range = 24 },
	Face = { at = Vector3.new(-3, 33, -0.5), colour = rgb(255, 198, 160), range = 14 },
	Hero = { at = Vector3.new(-7, 32, -4), colour = rgb(255, 214, 160), range = 18 },
	Over = { at = Vector3.new(-3, 12, -10), colour = rgb(255, 206, 120), range = 28 },
	Hit = { at = Vector3.new(0, 4.5, -2.5), colour = rgb(255, 216, 146), range = 26 },
	Rim = { at = Vector3.new(4, 7, 9), colour = rgb(172, 96, 255), range = 24 }, -- behind the dummy, as the lens mostly sees it
	Tip = { at = Vector3.new(-2, 8, -11), colour = rgb(255, 206, 120), range = 26 },
	Embers = { at = Vector3.new(-2, 9, -13), colour = rgb(255, 186, 96), range = 40 },
}

-- whole-frame looks: a flat card, the picture turned (negative, black and white), or black shapes on white
-- (`keep`: what of the stage stays, by its mesh's or its own name; the figures always do; `paper`: how far off the white is)
type Shot = { from: number, to: number, card: Color3?, see: number?, saturation: number?, contrast: number?, brightness: number?, keep: { string }?, fx: boolean?, paper: number? }
local INK, WHITE, LIT = rgb(14, 9, 6), Color3.new(1, 1, 1), rgb(255, 250, 236)
local FRAMES: { Shot } = {
	{ from = 147, to = 147, card = INK }, { from = 965, to = 965, card = INK },
	{ from = 546, to = 546, card = WHITE }, { from = 681, to = 681, card = WHITE }, { from = 810, to = 810, card = WHITE }, { from = 966, to = 966, card = WHITE },
	{ from = 148, to = 149, keep = {} }, -- (these: see `crush`)
	{ from = 513, to = 513, keep = { "SR_Sword", "SR_Medium", "SR_Rock" }, fx = true },
	-- the dummy and only the swords in it: in v7's thicket it could not be made out
	{ from = 650, to = 650, keep = { "SR_Stuck", "SR_Burst07" } },
	{ from = 682, to = 683, keep = { "SR_Stuck" } },
	{ from = 805, to = 805, keep = { "SR_Gate" } }, { from = 827, to = 827, keep = { "SR_Gate" } },
	{ from = 870, to = 870, keep = { "SR_Gate", "SR_Col" }, paper = 750 },
	{ from = 547, to = 548, saturation = -1, contrast = 12, brightness = -0.3 }, { from = 684, to = 685, saturation = -1, contrast = 12 },
	{ from = 150, to = 150, contrast = -2 }, { from = 549, to = 549, contrast = -2 }, { from = 686, to = 686, contrast = -2 }, { from = 811, to = 811, contrast = -2 },
}
for _, f in { 591, 601, 609, 625, 634, 640, 656, 666, 673 } do -- a hit lights the whole picture up
	table.insert(FRAMES, { from = f, to = f, card = LIT, see = 0.65 })
end

-- A silhouette wants no lamp on anything, and the engine is a few frames late with them: they go out this long before
-- one. The picture is also cut to black and white, so high that only the white behind stays white.
local LAMPS_OUT = 4
local crush = { saturation = -1, contrast = 12, brightness = -0.42 }

local LIGHTING = { "Ambient", "OutdoorAmbient", "Brightness", "ColorShift_Top", "ColorShift_Bottom", "EnvironmentDiffuseScale",
	"EnvironmentSpecularScale", "ExposureCompensation", "GeographicLatitude", "FogColor", "FogStart", "FogEnd" }

-- `overlay` takes the cards, `sky(name)` gives a sky dome's part and its size for a radius of 1 stud, `paint(lawn, field)`
-- colours the ground.
-- Returns apply(frame, eye, tip: the colossus' point) -> the look whose silhouette rules the stage must follow, or nil; and leave().
function Look.enter(folder: Instance, origin: CFrame, overlay: Frame, sky: (string) -> (MeshPart?, Vector3),
	paint: (Color3, Color3) -> ()): ((number, CFrame, Vector3) -> Shot?, () -> ())
	local was: { [string]: any } = {}
	for _, p in LIGHTING do
		was[p] = (Lighting :: any)[p]
	end
	local off: { any }, air: { Atmosphere } = {}, {}
	for _, place in { Lighting :: Instance, workspace.CurrentCamera :: Instance } do
		for _, e in place:GetChildren() do
			if e:IsA("PostEffect") and e.Enabled then
				e.Enabled = false
				table.insert(off, e)
			elseif e:IsA("Atmosphere") then
				table.insert(air, e)
				e.Parent = nil
			end
		end
	end
	local weather = {} -- client/Disasters' rain, snow or ash, which comes down round the camera wherever that is
	for _, e in (workspace:FindFirstChild("Weather", true) or folder):GetDescendants() do
		if e:IsA("ParticleEmitter") then
			e.LocalTransparencyModifier = 1
			table.insert(weather, e)
		end
	end
	Lighting.EnvironmentDiffuseScale, Lighting.EnvironmentSpecularScale, Lighting.ExposureCompensation = 0, 0, 0
	Lighting.FogColor, Lighting.FogStart, Lighting.FogEnd, Lighting.ColorShift_Bottom = Color3.new(), 1e6, 1e7, Color3.new()
	local grading = Instance.new("ColorGradingEffect")
	grading.TonemapperPreset = Enum.TonemapperPreset.Retro
	grading.Parent = Lighting
	local cc = Instance.new("ColorCorrectionEffect")
	cc.Parent = Lighting

	local lamps: { [string]: PointLight } = {}
	for name, p in POINTS do
		local a = Instance.new("Part")
		a.Anchored, a.CanCollide, a.CanQuery, a.CanTouch, a.Transparency, a.Size = true, false, false, false, 1, Vector3.one
		a.CFrame = origin * CFrame.new(p.at)
		local l = Instance.new("PointLight")
		l.Color, l.Range, l.Brightness, l.Shadows = p.colour, p.range, 0, false
		l.Parent = a
		a.Parent = folder
		lamps[name] = l
	end
	local paper = Instance.new("Part") -- behind a silhouette
	paper.Anchored, paper.CanCollide, paper.CanQuery, paper.CanTouch, paper.CastShadow = true, false, false, false, false
	paper.Material, paper.Color, paper.Size = Enum.Material.Neon, neon(255, 255, 255), Vector3.new(2000, 1400, 1)
	paper.Parent = nil
	local card = Instance.new("Frame")
	card.Size, card.BorderSizePixel, card.Visible, card.ZIndex = UDim2.fromScale(1, 1), 0, false, 3
	card.Parent = overlay

	local dome: MeshPart?, domeName = nil, ""
	local last = -1
	local frameLook: Shot? = nil
	local function apply(frame: number, eye: CFrame, tip: Vector3): Shot?
		local whole = math.floor(frame + 1e-6)
		local i = 1
		while i < #LIGHTS and LIGHTS[i + 1].at - (LIGHTS[i + 1].ease or 0) <= whole do
			i += 1
		end
		local l = LIGHTS[i]
		Lighting.ClockTime = l.clock -- every frame: client/Disasters turns its own sky's hour back in
		local lamp = lamps.Tip.Parent :: BasePart
		lamp.CFrame = origin * CFrame.new(tip + POINTS.Tip.at)
		if domeName ~= l.sky then
			domeName = l.sky
			local src, size = sky(l.sky)
			if src then
				if dome then
					dome:Destroy()
				end
				dome = src:Clone()
				local d = dome :: MeshPart
				d.Size = size * 900
				d.CFrame = origin
				d.Parent = folder
			end
		end
		if whole == last then
			return frameLook
		end
		last = whole

		frameLook = nil
		for _, f in FRAMES do
			if whole >= f.from and whole <= f.to then
				frameLook = f
			end
		end
		local p, u = l, 1 -- eased in from the light before
		if l.ease and whole < l.at then
			p, u = LIGHTS[i - 1], (whole - (l.at - l.ease)) / l.ease
		end
		local sil = frameLook and frameLook.keep
		Lighting.GeographicLatitude = l.latitude
		Lighting.Brightness = if sil then 0 else p.brightness + (l.brightness - p.brightness) * u
		Lighting.ColorShift_Top = p.sun:Lerp(l.sun, u)
		local ambient = if sil then Color3.new() else p.ambient:Lerp(l.ambient, u)
		Lighting.Ambient, Lighting.OutdoorAmbient = ambient, ambient
		paint(p.lawn:Lerp(l.lawn, u), p.field:Lerp(l.field, u))
		for name, lamp in lamps do
			local a, b = p.points and p.points[name] or 0, l.points and l.points[name] or 0
			local light = a + (b - a) * u
			for _, q in PULSES do
				if q.lamp == name and whole >= q.at and whole < q.at + q.over then
					light += q.by * (1 - (whole - q.at) / q.over) ^ 2
				end
			end
			for _, q in FRAMES do
				if q.keep and whole >= q.from - LAMPS_OUT and whole <= q.to then
					light = 0
				end
			end
			lamp.Brightness, lamp.Enabled = light, light > 0
		end
		cc.TintColor = l.tint or Color3.new(1, 1, 1)
		local grade: any = if sil then crush else frameLook or {}
		cc.Saturation, cc.Contrast, cc.Brightness = grade.saturation or l.saturation or 0, grade.contrast or l.contrast or 0, grade.brightness or 0
		paper.Parent = if sil then folder else nil
		paper.CFrame = eye * CFrame.new(0, 0, -(frameLook and frameLook.paper or 350))
		if dome then
			dome.Transparency = if sil then 1 else 0
		end
		card.Visible = frameLook ~= nil and frameLook.card ~= nil
		if frameLook and frameLook.card then
			card.BackgroundColor3, card.BackgroundTransparency = frameLook.card, frameLook.see or 0
		end
		return frameLook
	end

	return apply, function()
		grading:Destroy()
		cc:Destroy()
		paper:Destroy()
		for k, v in was do
			(Lighting :: any)[k] = v
		end
		for _, e in off do
			e.Enabled = true
		end
		for _, a in air do
			a.Parent = Lighting
		end
		for _, e in weather do
			e.LocalTransparencyModifier = 0
		end
	end
end

return Look
