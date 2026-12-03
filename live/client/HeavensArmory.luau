--!strict
-- HEAVEN'S ARMORY on the client (rules: shared/HeavensArmory, server/HeavensArmory): the bar above the
-- weapon bar with its ULT button, U on the keyboard, down on the pad, a round button by the thumb on a touch screen while it is
-- charged (client/TouchControls), and the film.
--
-- The film is one timeline on one clock: every value on screen (camera, stand-ins, swords, cards) is
-- worked out from the film's second `t`, so SKIP can jump to SKIP_TO and a capture can hold any second
-- (Studio only: workspace attribute "UltHold" = the second to hold). It plays far above the map on a
-- stage built here, with stand-in copies of the player and the target; the real character waits where
-- it stood (anchored and untouchable, the server's) and the real dummy is knocked out on the map when
-- the film ends ("done"), where the sword field (FIELD_FOR s) then marks the spot.
--
-- The film itself is client/HeavensArmoryFilm, the Blender bake with its effects (stages 2 and 3 of the port, vault
-- card "Finisher - deszcz mieczy", "Plan przejścia do gry") and its sound (stage 4); without its imported meshes the
-- animatic of v7's beats below (stage 1, built from Parts) plays instead, silent.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local ContextActionService = game:GetService("ContextActionService")
local MarketplaceService = game:GetService("MarketplaceService")
local TweenService = game:GetService("TweenService")
local Lighting = game:GetService("Lighting")

local Shared = ReplicatedStorage:WaitForChild("SharedLive")
local Ult = require(Shared:WaitForChild("HeavensArmory"))
local Shop = require(Shared:WaitForChild("Shop"))
local Baked = require(script.Parent:WaitForChild("HeavensArmoryFilm")) -- the film from the Blender bake
local Music = require(script.Parent:WaitForChild("Music"))
local PerfMode = require(script.Parent:WaitForChild("PerfMode"))
local TouchControls = require(script.Parent:WaitForChild("TouchControls"))

local HeavensArmory = {}

local GOLD = Color3.fromRGB(255, 196, 60)
local LIT = Color3.fromRGB(255, 214, 110) -- the swords on the map as they go
local CREAM = Color3.fromRGB(255, 243, 212)
local INK = Color3.fromRGB(20, 18, 26)

local STAGE = Vector3.new(0, 2600, 0) -- the film's plaza: far above every map
local DUMMY_AT = STAGE + Vector3.new(0, 3, 0)
local PLAYER_AT = STAGE + Vector3.new(0, 3, 14)

-- camera keys: film second, eye, target, field of view. Keys 1/20 s apart make a cut.
local CAMERA = {
	{ 0.0, STAGE + Vector3.new(10, 6, 30), STAGE + Vector3.new(0, 3, 7), 60 },
	{ 2.2, STAGE + Vector3.new(3, 5, 20), PLAYER_AT + Vector3.new(0, 1, 0), 45 },
	{ 4.85, STAGE + Vector3.new(2, 4.5, 18.5), PLAYER_AT + Vector3.new(0, 1.5, 0), 35 },
	{ 4.9, STAGE + Vector3.new(0, 2, 34), PLAYER_AT + Vector3.new(0, 6, 0), 70 },
	{ 7.0, STAGE + Vector3.new(0, 2, 34), STAGE + Vector3.new(0, 60, 0), 80 },
	{ 15.1, STAGE + Vector3.new(0, 12, 62), STAGE + Vector3.new(0, 60, 0), 80 },
	{ 15.15, STAGE + Vector3.new(25, 8, 25), DUMMY_AT, 60 },
	{ 31.4, STAGE + Vector3.new(18, 4, 18), DUMMY_AT + Vector3.new(0, 10, 0), 55 },
	{ 32.13, STAGE + Vector3.new(18, 4, 18), DUMMY_AT + Vector3.new(0, 6, 0), 55 },
	{ 32.2, STAGE + Vector3.new(14, 3, 14), DUMMY_AT, 65 },
	{ Ult.LENGTH, STAGE + Vector3.new(60, 45, 60), DUMMY_AT, 50 },
}
-- full-screen cards: from, to, colour (no name card after the slam: Agor had it taken out)
local CARDS = {
	{ 4.83, 4.87, INK },
	{ 4.87, 4.93, Color3.new(1, 1, 1) },
	{ 15.10, 15.13, CREAM },
	{ 32.13, 32.17, INK },
	{ 32.17, 32.2, Color3.new(1, 1, 1) },
}
local LOAD_WAIT = 3 -- at most this long in the dark for meshes that are not there yet (the server gives the film about 5 s over)
local WARM_UP = 0.8
-- The engine works out the lamps of a place only once the camera looks at it, so the FACTORY hall came back piece by piece
-- (far walls, then the roof, up to 6 s). There the dark of the film's end stays for HALL_FRAMES more (HALL_DARK s at most)
-- and goes in HALL_FADE s, and an ambient light stands in for the lamps still missing, down to the hall's own in HALL_EASE s.
local HALL_FRAMES, HALL_DARK, HALL_FADE, HALL_EASE = 45, 1.2, 0.5, 8
local HALL_AMBIENT = Color3.fromRGB(220, 220, 220)
local LIGHT_FROM = 2 -- client/PerfMode's level from which the lighter film plays
local NIGHT_AT = 5.3 -- the sky goes dark as the power is let loose
local PORTALS, PORTAL_FROM, PORTAL_TO = 80, 7.2, 14.5
local SWORDS, RAIN_FROM, RAIN_TO, FALL = 120, 15.2, 31.2, 0.5
-- the sword field, by the film's meshes: how many (`light`: for a slow device), how far from the target and from each
-- other, how many times their size, and from the guard (their origin) down to the point and up to the pommel, in studs
local FIELD = {
	{ mesh = "SR_SwordMesh", count = 26, light = 13, near = 2, far = 16, apart = 1.7, small = 0.85, big = 1.25, point = 5.25, pommel = 1.85 },
	{ mesh = "SR_MediumMesh", count = 3, light = 3, near = 12, far = 22, apart = 7, small = 0.24, big = 0.34, point = 40.3, pommel = 14.2 },
}
local FIELD_UP = 10 -- studs over the target the floor is looked for from: its own storey, not the decks and roofs over it
local FIELD_CLEAR = 4 -- none this close to the player: not in his face as the film lets him go
local FIELD_GROUPS, FIELD_GO = 6, 0.22 -- they go in so many groups, so many s apart
local AIM_CONE = math.rad(12) -- radians off the crosshair that still count as aimed at

local function smooth(a: number): number
	return a * a * (3 - 2 * a)
end

local function part(props: { [string]: any }, parent: Instance): BasePart
	local p = Instance.new("Part")
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = true, false, false, false, false
	p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	for k, v in props do
		(p :: any)[k] = v
	end
	p.Parent = parent
	return p
end

-- a still copy of `model` for the stage: no scripts, no name tag, every part anchored
local function standIn(model: Model): Model?
	local was = model.Archivable
	model.Archivable = true
	local ok, copy = pcall(model.Clone, model)
	model.Archivable = was
	if not ok or not copy then
		return nil
	end
	for _, d in copy:GetDescendants() do
		if d:IsA("LuaSourceContainer") or d:IsA("BillboardGui") or d:IsA("Sound") then
			d:Destroy()
		elseif d:IsA("BasePart") then
			d.Anchored, d.CanCollide, d.CanQuery, d.CanTouch = true, false, false, false
		elseif d:IsA("Humanoid") then
			d.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
		end
	end
	return copy
end

local function pivotOf(model: Model): CFrame
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
	return if root then root.CFrame else model:GetPivot()
end

-- The stage and everything on it, built once per film. `film(t)` puts it all where it is at second t.
local function build(player: Player, target: Model, overlay: Frame)
	local folder = Instance.new("Folder")
	folder.Name = "HeavensArmoryStage"
	local rng = Random.new(7)

	part({ Name = "Plaza", Shape = Enum.PartType.Cylinder, Size = Vector3.new(1, 140, 140), Material = Enum.Material.Slate,
		Color = Color3.fromRGB(176, 150, 112), CFrame = CFrame.new(STAGE) * CFrame.Angles(0, 0, math.pi / 2) }, folder)
	for i = 1, 10 do -- a ring of houses round the plaza
		local a = i / 10 * math.pi * 2
		local at = STAGE + Vector3.new(math.cos(a) * 82, 0, math.sin(a) * 82)
		local face = CFrame.lookAt(at, STAGE)
		part({ Size = Vector3.new(18, 14, 14), Material = Enum.Material.WoodPlanks, Color = Color3.fromRGB(150, 110, 80),
			CFrame = face * CFrame.new(0, 7, 0) }, folder)
		part({ Size = Vector3.new(20, 6, 16), Material = Enum.Material.Slate, Color = Color3.fromRGB(150, 60, 45),
			CFrame = face * CFrame.new(0, 17, 0) }, folder)
		part({ Size = Vector3.new(3, 3, 0.4), Material = Enum.Material.Neon, Color = Color3.fromRGB(255, 214, 120),
			CFrame = face * CFrame.new(0, 8, -7.1) }, folder)
	end

	local me = if player.Character then standIn(player.Character) else nil
	local them = standIn(target)
	if me then
		me.Parent = folder
	end
	if them then
		them:PivotTo(CFrame.lookAt(DUMMY_AT, PLAYER_AT))
		them.Parent = folder
	end
	local mePivot = if me then pivotOf(me) else CFrame.identity
	local meOffset = if me then mePivot:ToObjectSpace(me:GetPivot()) else CFrame.identity

	local core = part({ Name = "Core", Shape = Enum.PartType.Ball, Size = Vector3.one, Material = Enum.Material.Neon, Color = GOLD,
		Transparency = 1 }, folder)

	local portals = {}
	for i = 1, PORTALS do
		local a = rng:NextNumber() * math.pi * 2
		local up = math.rad(rng:NextNumber(35, 80))
		local at = STAGE + Vector3.new(math.cos(a) * math.cos(up), math.sin(up), math.sin(a) * math.cos(up)) * 75
		local p = part({ Shape = Enum.PartType.Cylinder, Size = Vector3.new(0.4, 7, 7), Material = Enum.Material.Neon, Color = GOLD,
			CFrame = CFrame.lookAt(at, STAGE) * CFrame.Angles(0, math.pi / 2, 0), Transparency = 1 }, folder)
		table.insert(portals, { part = p, at = at, from = PORTAL_FROM + (i - 1) / PORTALS * (PORTAL_TO - PORTAL_FROM) })
	end

	local swords, swordParts = {}, {}
	for k = 1, SWORDS do
		local portal = portals[(k * 7) % PORTALS + 1]
		local r, a = rng:NextNumber(4, 34), rng:NextNumber() * math.pi * 2
		local land = Vector3.new(DUMMY_AT.X + math.cos(a) * r, STAGE.Y + 1, DUMMY_AT.Z + math.sin(a) * r) -- the tip a stud into the plaza
		local p = part({ Size = Vector3.new(0.5, 8, 1.4), Material = Enum.Material.Metal, Color = Color3.fromRGB(230, 200, 120),
			Transparency = 1, CFrame = CFrame.new(portal.at) }, folder)
		table.insert(swords, { part = p, from = portal.at, land = land, at = RAIN_FROM + (k - 1) / SWORDS * (RAIN_TO - RAIN_FROM) })
		table.insert(swordParts, p)
	end
	local swordFrames = table.create(SWORDS) :: { CFrame }

	local colossus = part({ Name = "Colossus", Size = Vector3.new(6, 120, 16), Material = Enum.Material.Metal,
		Color = Color3.fromRGB(240, 205, 120), Transparency = 1 }, folder)
	local ring = part({ Shape = Enum.PartType.Cylinder, Size = Vector3.new(0.2, 1, 1), Material = Enum.Material.Neon, Color = GOLD,
		Transparency = 1 }, folder)

	folder.Parent = workspace

	local card = Instance.new("Frame")
	card.Size, card.BorderSizePixel, card.Visible = UDim2.fromScale(1, 1), 0, false
	card.Parent = overlay

	local camera = workspace.CurrentCamera
	local function film(t: number)
		-- camera
		local i = 1
		while i < #CAMERA - 1 and CAMERA[i + 1][1] <= t do
			i += 1
		end
		local k0, k1 = CAMERA[i], CAMERA[i + 1]
		local a = smooth(math.clamp((t - k0[1]) / (k1[1] - k0[1]), 0, 1))
		local eye, at = (k0[2] :: Vector3):Lerp(k1[2], a), (k0[3] :: Vector3):Lerp(k1[3], a)
		if t >= 31.4 and t < 32.13 then -- the hold: the blade trembles above
			eye += Vector3.new(math.sin(t * 90) * 0.05, math.cos(t * 70) * 0.05, 0)
		end
		camera.CFrame = CFrame.lookAt(eye, at)
		camera.FieldOfView = k0[4] + (k1[4] - k0[4]) * a

		-- the player: the power gathers, then they rise into the sky
		if me then
			local rise = smooth(math.clamp((t - 4.9) / 2.1, 0, 1))
			local spot = PLAYER_AT:Lerp(STAGE + Vector3.new(0, 45, 8), rise)
			me:PivotTo(CFrame.lookAt(spot, Vector3.new(DUMMY_AT.X, spot.Y, DUMMY_AT.Z)) * meOffset)
		end
		local glow = if t >= 2.2 and t < 4.85 then (t - 2.2) / 2.65 else 0
		core.Transparency = if glow > 0 then 0.1 else 1
		core.Size = Vector3.one * (0.4 + glow * 1.6)
		core.CFrame = CFrame.new(PLAYER_AT + Vector3.new(0, 1, -0.8))

		Lighting.ClockTime = if t < NIGHT_AT then 17.4 else 0

		for _, p in portals do
			p.part.Transparency = if t >= p.from then 0.15 else 1
		end
		for n, s in swords do
			local f = (t - s.at) / FALL
			local pos = if f <= 0 then s.from elseif f >= 1 then s.land else s.from:Lerp(s.land, f * f)
			local down = (s.land - s.from).Unit:Lerp(Vector3.new(0, -1, 0), 0.65).Unit
			swordFrames[n] = CFrame.lookAt(pos - down * 3, pos) * CFrame.Angles(math.pi / 2, 0, 0)
			s.part.Transparency = if f <= 0 then 1 else 0
		end
		workspace:BulkMoveTo(swordParts, swordFrames, Enum.BulkMoveMode.FireCFrameChanged)

		-- the colossus: down out of the sky, held over the target, then the blow
		local y
		if t < 29.5 then
			y = nil
		elseif t < 31.4 then
			y = 300 - 220 * smooth((t - 29.5) / 1.9)
		elseif t < 32.13 then
			y = 80
		else
			y = 57
		end
		colossus.Transparency = if y then 0 else 1
		if y then
			colossus.CFrame = CFrame.new(DUMMY_AT + Vector3.new(0, y, 0))
		end
		local grow = math.clamp((t - 31.4) / 0.4, 0, 1)
		local shrink = math.clamp((32.13 - t) / 0.13, 0, 1)
		local r = 36 * smooth(grow) * shrink
		ring.Transparency = if t >= 31.4 and t < 32.13 then 0 else 1
		ring.Size = Vector3.new(0.2, math.max(r, 0.1), math.max(r, 0.1))
		ring.CFrame = CFrame.new(STAGE + Vector3.new(0, 0.7, 0)) * CFrame.Angles(0, 0, math.pi / 2)
		if them then
			local down = t >= 32.2
			them:PivotTo(if down then CFrame.new(DUMMY_AT + Vector3.new(0, -2, 0)) * CFrame.Angles(-math.pi / 2, 0, 0)
				else CFrame.lookAt(DUMMY_AT, PLAYER_AT))
		end

		-- the cards
		card.Visible = false
		for _, c in CARDS do
			if t >= c[1] and t < c[2] then
				card.Visible, card.BackgroundColor3, card.BackgroundTransparency = true, c[3], 0
			end
		end
		if t >= Ult.LENGTH - 0.3 then -- the fade out
			card.Visible, card.BackgroundColor3 = true, INK
			card.BackgroundTransparency = 1 - math.clamp((t - (Ult.LENGTH - 0.3)) / 0.3, 0, 1)
		end
	end

	return folder, film
end

-- The sword field where the target fell: the film's swords stuck in the floor round `at`, a few big ones behind them
-- wherever they have room. After FIELD_FOR s they turn to light, one after another, and are gone.
local function field(at: Vector3, light: boolean)
	local folder = Instance.new("Folder")
	folder.Name = "HeavensArmoryField"
	local me = Players.LocalPlayer.Character
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local skipped: { Instance } = {}
	for _, inst in { me :: Instance?, workspace:FindFirstChild("Dummies") } do
		if inst then
			table.insert(skipped, inst)
		end
	end
	params.FilterDescendantsInstances = skipped
	local roof = workspace:Raycast(at, Vector3.yAxis * FIELD_UP, params)
	local up = if roof then math.max(roof.Distance - 0.5, 0) else FIELD_UP
	local root = me and me:FindFirstChild("HumanoidRootPart") :: BasePart?
	local rng = Random.new()
	local groups: { Model } = {}
	for i = 1, FIELD_GROUPS do
		groups[i] = Instance.new("Model")
		groups[i].Parent = folder
	end
	local spots: { Vector3 } = {}
	local function free(spot: Vector3, apart: number): boolean
		if root and ((root.Position - spot) * Vector3.new(1, 0, 1)).Magnitude < FIELD_CLEAR then
			return false
		end
		for _, other in spots do
			if (other - spot).Magnitude < apart then
				return false
			end
		end
		return true
	end
	for _, kind in FIELD do
		local left = if light then kind.light else kind.count
		for _ = 1, left * 5 do -- (some spots are no good)
			if left == 0 then
				break
			end
			local a, r = rng:NextNumber() * math.pi * 2, rng:NextNumber(kind.near, kind.far)
			local hit = workspace:Raycast(at + Vector3.new(math.cos(a) * r, up, math.sin(a) * r), Vector3.new(0, -up - 20, 0), params)
			local scale = rng:NextNumber(kind.small, kind.big)
			local out = kind.point * scale * rng:NextNumber(0.62, 0.78) -- the guard, so far over the floor
			if not hit or not (hit.Instance :: BasePart).Anchored -- no floor, or something that can move from under it
				or not free(hit.Position, kind.apart)
				or workspace:Raycast(hit.Position + Vector3.yAxis * 0.1, Vector3.yAxis * (out + kind.pommel * scale), params) then -- no room
				continue
			end
			left -= 1
			table.insert(spots, hit.Position)
			local lean = CFrame.Angles(0, rng:NextNumber() * math.pi * 2, 0) * CFrame.Angles(rng:NextNumber(0.06, 0.4), 0, 0)
			for _, p in Baked.prop(kind.mesh, CFrame.new(hit.Position) * lean * CFrame.new(0, out, 0), scale) do
				p.CastShadow = p.CastShadow and not light
				p.Parent = groups[#spots % FIELD_GROUPS + 1]
			end
		end
	end
	folder.Parent = workspace
	task.delay(Ult.FIELD_FOR, function()
		for _, group in groups do
			local glow = Instance.new("Highlight") -- (Neon in the place of their texture shows them black for a moment)
			glow.FillColor, glow.FillTransparency, glow.OutlineTransparency, glow.DepthMode = LIT, 1, 1, Enum.HighlightDepthMode.Occluded
			glow.Parent = group
			TweenService:Create(glow, TweenInfo.new(0.25), { FillTransparency = 0 }):Play()
			task.delay(0.3, function() -- all light, they draw in to a line and are gone (half see-through, their ink would show)
				for _, p in group:GetChildren() do
					if p:IsA("BasePart") then
						TweenService:Create(p, TweenInfo.new(0.35, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Size = Vector3.new(0.05, p.Size.Y, 0.05) }):Play()
					end
				end
				task.wait(0.4)
				group:Destroy()
			end)
			task.wait(FIELD_GO)
		end
		task.wait(1)
		folder:Destroy()
	end)
end

function HeavensArmory.start()
	local player = Players.LocalPlayer
	local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("HeavensArmory") :: RemoteEvent
	local camera = workspace.CurrentCamera

	-- the HUD: a bar and the ULT button, above the weapon bar
	local gui = Instance.new("ScreenGui")
	gui.Name = "HeavensArmory"
	gui.ResetOnSpawn = false
	gui.DisplayOrder = 6
	gui.Parent = player:WaitForChild("PlayerGui")

	local hud = Instance.new("Frame")
	hud.Name = "Bar"
	hud.AnchorPoint = Vector2.new(0.5, 1)
	hud.Position = UDim2.new(0.5, 0, 1, -94)
	hud.Size = UDim2.fromOffset(240, 44)
	hud.BackgroundTransparency = 1
	hud.Parent = gui
	local button = Instance.new("TextButton")
	button.Name = "Ult"
	button.Size = UDim2.fromOffset(44, 44)
	button.BackgroundColor3 = INK
	button.BackgroundTransparency = 0.25
	button.AutoButtonColor = false
	button.Font = Enum.Font.GothamBlack
	button.TextSize = 13
	button.TextColor3 = Color3.new(1, 1, 1)
	button.Text = "ULT"
	button.Parent = hud
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.5, 0)
	corner.Parent = button
	local ring = Instance.new("UIStroke")
	ring.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	ring.Thickness, ring.Color, ring.Transparency = 2, Color3.new(1, 1, 1), 0.4
	ring.Parent = button
	local label = Instance.new("TextLabel")
	label.Position = UDim2.fromOffset(52, 2)
	label.Size = UDim2.new(1, -52, 0, 18)
	label.BackgroundTransparency = 1
	label.Font = Enum.Font.GothamBlack
	label.TextSize = 13
	label.TextXAlignment = Enum.TextXAlignment.Left
	label.TextColor3 = Color3.new(1, 1, 1)
	label.TextStrokeTransparency = 0.5
	label.Text = Ult.NAME
	label.Parent = hud
	local track = Instance.new("Frame")
	track.Position = UDim2.fromOffset(52, 24)
	track.Size = UDim2.new(1, -52, 0, 12)
	track.BackgroundColor3 = INK
	track.BackgroundTransparency = 0.15
	track.BorderSizePixel = 0
	track.ClipsDescendants = true
	track.Parent = hud
	local rim = Instance.new("UIStroke")
	rim.Color, rim.Thickness, rim.Transparency = Color3.new(1, 1, 1), 1.5, 0.35
	rim.Parent = track
	local trackCorner = Instance.new("UICorner")
	trackCorner.CornerRadius = UDim.new(0.5, 0)
	trackCorner.Parent = track
	local fill = Instance.new("Frame")
	fill.Size = UDim2.fromScale(0, 1)
	fill.BackgroundColor3 = GOLD
	fill.BorderSizePixel = 0
	fill.Parent = track
	local fillCorner = Instance.new("UICorner")
	fillCorner.CornerRadius = UDim.new(0.5, 0)
	fillCorner.Parent = fill

	local toast = Instance.new("TextLabel") -- "NO TARGET IN RANGE" and the like, over the bar
	toast.AnchorPoint = Vector2.new(0.5, 1)
	toast.Position = UDim2.new(0.5, 0, 0, -6)
	toast.Size = UDim2.fromOffset(260, 20)
	toast.BackgroundTransparency = 1
	toast.Font = Enum.Font.GothamBlack
	toast.TextSize = 14
	toast.TextColor3 = GOLD
	toast.TextStrokeTransparency = 0.3
	toast.Text = ""
	toast.Parent = hud
	local toastAt = 0
	local function say(text: string)
		toast.Text = text
		toastAt = os.clock()
		task.delay(2, function()
			if os.clock() - toastAt >= 1.9 then
				toast.Text = ""
			end
		end)
	end

	local thumb: TextButton?, thumbRim: UIStroke? = nil, nil -- the touch screen's own button
	local playing = false
	local function full(): boolean
		local c = player:GetAttribute(Ult.CHARGE)
		return type(c) == "number" and c >= Ult.FULL
	end
	local loaded, loading = false, false
	local function load() -- the film's meshes and sounds, once
		if not loading then
			loading = true
			task.spawn(function()
				Baked.preload()
				loaded = true
			end)
		end
	end
	local function show()
		local c = player:GetAttribute(Ult.CHARGE)
		local share = math.clamp((if type(c) == "number" then c else 0) / Ult.FULL, 0, 1)
		if share > 0.5 then
			load() -- well before it can play
		end
		fill.Size = UDim2.fromScale(share, 1)
		hud.Visible = player:GetAttribute("Map") ~= nil and not playing
		local ready = share >= 1
		ring.Color = if ready then GOLD else Color3.new(1, 1, 1)
		ring.Transparency = if ready then 0 else 0.4
		local pad = UserInputService:GetLastInputType().Name:find("Gamepad") ~= nil
		label.Text = if not ready then Ult.NAME elseif TouchControls.active() then "TAP ULT!" elseif pad then "D-PAD DOWN!" else "PRESS U!"
		label.TextColor3 = if ready then GOLD else Color3.new(1, 1, 1)
		if thumb and thumbRim then
			thumb.Visible = ready
			thumbRim.Color, thumbRim.Transparency = GOLD, 0
		end
	end
	player:GetAttributeChangedSignal(Ult.CHARGE):Connect(show)
	player:GetAttributeChangedSignal("Map"):Connect(show)
	UserInputService.LastInputTypeChanged:Connect(function()
		task.defer(show) -- after TouchControls has judged the new input
	end)
	show()
	RunService.Heartbeat:Connect(function() -- the ready button pulses
		if full() and hud.Visible then
			ring.Thickness = 2 + (math.sin(os.clock() * 6) + 1) * 1.5
			if thumbRim then
				thumbRim.Thickness = ring.Thickness
			end
		elseif ring.Thickness ~= 2 then
			ring.Thickness = 2
		end
	end)

	-- the dummy under the crosshair (touch) or the mouse, like init's aim
	local dummies = workspace:WaitForChild("Dummies")
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local function aimed(): Model?
		local char = player.Character
		params.FilterDescendantsInstances = { char :: Instance }
		local touch = UserInputService:GetLastInputType() == Enum.UserInputType.Touch
		local at = if touch then camera.ViewportSize / 2 else UserInputService:GetMouseLocation()
		local ray = camera:ViewportPointToRay(at.X, at.Y)
		local hit = workspace:Raycast(ray.Origin, ray.Direction * (Ult.RANGE + 20), params)
		local inst: Instance? = hit and hit.Instance
		while inst and inst.Parent ~= dummies do
			inst = inst.Parent
		end
		if inst then
			return inst :: Model
		end
		-- missed by a little (over the head, between the legs): the one nearest the view's middle
		local best, bestDot = nil, math.cos(AIM_CONE)
		local me = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
		for _, model in dummies:GetChildren() do
			local r = model:FindFirstChild("HumanoidRootPart") :: BasePart?
			if r and me and (r.Position - me.Position).Magnitude <= Ult.RANGE then
				local dot = ray.Direction.Unit:Dot((r.Position - ray.Origin).Unit)
				if dot > bestDot then
					best, bestDot = model, dot
				end
			end
		end
		return best :: Model?
	end

	local function fire()
		if playing or player:GetAttribute("Map") == nil then
			return
		end
		if not full() then
			say("NOT CHARGED YET")
			return
		end
		remote:FireServer("fire", aimed())
	end
	button.Activated:Connect(fire)
	thumb, thumbRim = TouchControls.extra("Ult", fire)
	show()
	UserInputService.InputBegan:Connect(function(input, processed)
		if (input.KeyCode == Enum.KeyCode.U or input.KeyCode == Enum.KeyCode.DPadDown) and not processed and not UserInputService:GetFocusedTextBox() then
			fire()
		end
	end)

	-- the film
	local filmGui = Instance.new("ScreenGui")
	filmGui.Name = "HeavensArmoryFilm"
	filmGui.ResetOnSpawn = false
	filmGui.ScreenInsets = Enum.ScreenInsets.None -- the whole screen, under a phone's notch too
	filmGui.DisplayOrder = 50
	filmGui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	filmGui.Enabled = false
	filmGui.Parent = player.PlayerGui
	local overlay = Instance.new("Frame")
	overlay.Size, overlay.BackgroundTransparency = UDim2.fromScale(1, 1), 1
	overlay.Active = true -- clicks on the film do not reach the weapons
	overlay.Parent = filmGui
	local skipGui = Instance.new("ScreenGui") -- clear of the notch
	skipGui.Name = "HeavensArmorySkip"
	skipGui.ResetOnSpawn = false
	skipGui.ScreenInsets = Enum.ScreenInsets.DeviceSafeInsets
	skipGui.DisplayOrder = 51
	skipGui.Enabled = false
	skipGui.Parent = player.PlayerGui
	local skip = Instance.new("TextButton")
	skip.AnchorPoint = Vector2.new(1, 1)
	skip.Position = UDim2.new(1, -24, 1, -24)
	skip.Size = UDim2.fromOffset(120, 44)
	skip.BackgroundColor3 = INK
	skip.BackgroundTransparency = 0.3
	skip.Font = Enum.Font.GothamBlack
	skip.TextSize = 16
	skip.TextColor3 = Color3.new(1, 1, 1)
	skip.Text = "SKIP  ▶"
	skip.Modal = true
	skip.Parent = skipGui
	local skipCorner = Instance.new("UICorner")
	skipCorner.CornerRadius = UDim.new(0.3, 0)
	skipCorner.Parent = skip

	local ease: Tween? = nil -- the light standing in for the hall's lamps, on its way down
	local hallOwn = Lighting.Ambient
	player:GetAttributeChangedSignal("Map"):Connect(function() -- off to another map, which sets its own (client/init)
		if ease then
			ease:Cancel()
			ease = nil
		end
	end)
	local laid = false -- this film's sword field is on the map
	local function lay(at: Vector3)
		if not laid then
			laid = true
			field(at, PerfMode.level() >= LIGHT_FROM)
		end
	end
	local function play(target: Model)
		if playing then
			return
		end
		playing, laid = true, false
		if ease then -- still on from the last film: the hall's own light at once, or this film would give back the stand-in
			ease:Cancel()
			ease, Lighting.Ambient = nil, hallOwn
		end
		-- the game's keys and pad buttons do nothing in the film (M: the menu, R: the map's reset); what was held before it
		-- may still be let go. SKIP's own B comes through: InputBegan hears every key, sunk ones as `processed`.
		ContextActionService:BindActionAtPriority("HeavensArmorySink", function(_, state)
			return if state == Enum.UserInputState.End or state == Enum.UserInputState.Cancel then Enum.ContextActionResult.Pass else Enum.ContextActionResult.Sink
		end, false, Enum.ContextActionPriority.High.Value + 1000, Enum.UserInputType.Keyboard, Enum.UserInputType.MouseWheel, Enum.UserInputType.Gamepad1)
		show()
		local hidden = {} -- the other HUDs, back on afterwards
		local function hide() -- every frame: some turn themselves on again
			for _, g in player.PlayerGui:GetChildren() do
				if g:IsA("ScreenGui") and g ~= filmGui and g ~= skipGui and g.Enabled then
					g.Enabled = false
					if not table.find(hidden, g) then
						table.insert(hidden, g)
					end
				end
			end
		end
		hide()
		local clockWas, fovWas, viewWas = Lighting.ClockTime, camera.FieldOfView, camera.CFrame
		filmGui.Enabled, skipGui.Enabled = true, true
		skip.Visible = false
		skip.Text = if UserInputService:GetLastInputType().Name:find("Gamepad") then "SKIP  (B)" else "SKIP  ▶"
		overlay.BackgroundColor3, overlay.BackgroundTransparency = INK, 0
		Music.film(true)
		PerfMode.film(true)
		Baked.fire()
		load()
		local since = os.clock()
		while not loaded and os.clock() - since < LOAD_WAIT do
			task.wait()
		end
		local folder, film, leave = Baked.build(player, target, overlay, CFrame.new(STAGE), PerfMode.level() >= LIGHT_FROM)
		if not folder or not film then -- the meshes are not imported yet: the animatic
			folder, film = build(player, target, overlay)
		end
		camera.CameraType = Enum.CameraType.Scriptable
		if leave then -- the baked film warms up in the dark
			since = os.clock()
			while os.clock() - since < WARM_UP do
				film(-1)
				RunService.RenderStepped:Wait()
			end
		end
		overlay.BackgroundTransparency = 1
		local started = os.clock()
		local offset = 0
		local skipped = false
		local function jump()
			local t = os.clock() - started + offset
			if t < Ult.SKIP_TO then
				offset += Ult.SKIP_TO - t
				skipped = true
			end
		end
		local conn = skip.Activated:Connect(jump)
		local padConn = UserInputService.InputBegan:Connect(function(input)
			if input.KeyCode == Enum.KeyCode.ButtonB then
				jump()
			end
		end)
		local finished = false
		RunService:BindToRenderStep("HeavensArmory", Enum.RenderPriority.Last.Value, function()
			local t = os.clock() - started + offset
			local hold = RunService:IsStudio() and workspace:GetAttribute("UltHold")
			if type(hold) == "number" then
				t = hold
			end
			hide()
			skip.Visible = t < Ult.SKIP_TO and not skipped
			-- the game holds the mouse in the middle in first person: free, for SKIP
			UserInputService.MouseBehavior, UserInputService.MouseIconEnabled = Enum.MouseBehavior.Default, true
			film(math.min(t, Ult.LENGTH))
			if t >= Ult.LENGTH and not finished then
				finished = true
			end
		end)
		repeat
			task.wait()
		until finished or not player.Parent
		RunService:UnbindFromRenderStep("HeavensArmory")
		local body = (target:FindFirstChild("HumanoidRootPart") or target:FindFirstChild("UpperTorso")) :: BasePart?
		if body and target:IsDescendantOf(workspace) then
			lay(body.Position) -- still in the dark, so it stands there as the map comes back
		end
		conn:Disconnect()
		padConn:Disconnect()
		folder:Destroy()
		for _, c in overlay:GetChildren() do
			c:Destroy()
		end
		local hall = player:GetAttribute("Map") == "FACTORY" and PerfMode.level() == 0 -- (the levels above put its lamps out)
		overlay.BackgroundColor3, overlay.BackgroundTransparency = INK, if hall then 0 else 1
		filmGui.Enabled, skipGui.Enabled = hall, false
		if leave then
			leave()
		end
		Music.film(false)
		PerfMode.film(false)
		Lighting.ClockTime, camera.FieldOfView, camera.CFrame = clockWas, fovWas, viewWas
		local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
		camera.CameraType = Enum.CameraType.Custom
		if humanoid then
			camera.CameraSubject = humanoid
		end
		if hall then
			hallOwn = Lighting.Ambient
			Lighting.Ambient = HALL_AMBIENT
			local since, frames = os.clock(), 0
			while frames < HALL_FRAMES and os.clock() - since < HALL_DARK do
				hide()
				RunService.RenderStepped:Wait()
				frames += 1
			end
			local fade = TweenService:Create(overlay, TweenInfo.new(HALL_FADE), { BackgroundTransparency = 1 })
			fade.Completed:Once(function()
				filmGui.Enabled = playing
			end)
			fade:Play()
			if player:GetAttribute("Map") == "FACTORY" then
				local back = TweenService:Create(Lighting, TweenInfo.new(HALL_EASE, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Ambient = hallOwn })
				back.Completed:Once(function()
					if ease == back then
						ease = nil
					end
				end)
				ease = back
				back:Play()
			end
		end
		for _, g in hidden do
			if g.Parent then
				g.Enabled = true
			end
		end
		ContextActionService:UnbindAction("HeavensArmorySink")
		playing = false
		show()
		remote:FireServer("done")
	end

	remote.OnClientEvent:Connect(function(what: string, arg: any)
		if what == "film" and typeof(arg) == "Instance" and arg:IsA("Model") then
			task.spawn(play, arg)
		elseif what == "field" and typeof(arg) == "Vector3" then
			lay(arg) -- the target was not here to see: where the server had it last
		elseif what == "none" then
			say("NO TARGET IN RANGE")
		elseif what == "busy" then
			say("NOT NOW")
		elseif what == "offer" then
			local item = Shop.item(Ult.PASS)
			if item and item.pass > 0 then
				MarketplaceService:PromptGamePassPurchase(player, item.pass)
			else
				say("FREE USE SPENT")
			end
		end
	end)
end

return HeavensArmory
