-- Performance mode: four levels of cuts, on this client only, each put back as it was when the level
-- goes down again. The "PerfMode" setting (shared/Settings, the toolbox SETTINGS page):
--  * "auto" (the default): the level follows the frame rate. Under LOW fps for two seconds in a row
--    it goes one level up; after RELAX seconds at the cap it tries one level down, and if that drops
--    the frame rate again it waits twice as long before the next try (up to RELAX_MAX). Phones and
--    tablets start at 1, the rest at 0. Paused while the game window is in the background.
--  * "on": level 3 always. "off": level 0 always.
-- What each level cuts (each one keeps the cuts of the levels under it):
--  1. the sun's shadows; bloom, sun rays and depth of field; lamps and muzzle-flash lights; half the
--     particles of every streaming emitter (a burst by :Emit is left alone); client/Fx: half the
--     detail pieces and no ink twins (PerfMode.active()).
--  2. particles to a quarter, Fx detail to a quarter, map details (<= 8 studs) past 300 studs hidden.
--  3. particles to a tenth, map details past 150 studs and mid-sized pieces (<= 24) past 400 hidden.
-- While HEAVEN'S ARMORY's film plays (PerfMode.film) the level stays as it is and the map is not culled: the film has its
-- own light, stage and lighter version (client/HeavensArmoryFilm), and its lamps are not cut.
-- (Terrain.Decoration, the grass, and the graphics quality cannot be set by a game script. Roblox's own
-- automatic graphics quality still works on top of this.)
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local Music = require(script.Parent:WaitForChild("Music")) -- the settings (shared/Settings)

local PerfMode = {}

local MAX_LEVEL = 3
local LOW = 55 -- fps: a second under this counts against the level
local GOOD = 58 -- fps: a second at or over this (the 60 cap, or more on an uncapped client) counts for it
local RELAX, RELAX_MAX = 20, 240 -- seconds at GOOD before trying a level down; doubled after each failed try
local SETTLE = 3 -- seconds after a change before the next one (let the cuts land)
local WARMUP = 8 -- seconds after joining, a map load or a respawn that are not judged (loading)

local POST = { BloomEffect = true, SunRaysEffect = true, DepthOfFieldEffect = true }
local LIGHT = { PointLight = true, SpotLight = true, SurfaceLight = true }
local PARTICLE_SHARE = { [0] = 1, 0.5, 0.25, 0.1 }
local FEW_SHARE = { [0] = 1, 0.5, 0.25, 0.25 } -- client/Fx detail pieces
-- map pieces hidden past these distances (studs) by size (largest side), per level; nil: never
local CULL_ROOTS = { Map = true, MythYard = true } -- workspace folders whose anchored parts are culled
local CULL = {
	[2] = { { 8, 300 } },
	[3] = { { 8, 150 }, { 24, 400 } },
}
local CULL_PER_FRAME = 400 -- parts checked each frame (the whole map in ~20 frames)

-- a phone or tablet, not a laptop with a touch screen
local TOUCH_DEVICE = UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled
local player = Players.LocalPlayer

local level = 0
local shadows = Lighting.GlobalShadows
-- (plain tables, pruned every PRUNE seconds: a weak-keyed table loses an Instance whose Lua handle is
-- collected while the Instance itself lives on, and then it would never be put back)
local PRUNE = 10
local tracked = {} :: { [Instance]: true } -- every light, post effect and emitter
local saved = {} :: { [Instance]: any } -- its own value while level > 0

-- one tracked instance to the current level
local function tune(o: Instance)
	if level == 0 then
		local v = saved[o]
		if v ~= nil then
			saved[o] = nil
			if o.Parent then
				if o:IsA("ParticleEmitter") then o.Rate = v else (o :: any).Enabled = v end
			end
		end
		return
	end
	local name = o.ClassName
	if saved[o] == nil then
		saved[o] = if name == "ParticleEmitter" then (o :: ParticleEmitter).Rate else (o :: any).Enabled
	end
	if name == "ParticleEmitter" then
		(o :: ParticleEmitter).Rate = saved[o] * PARTICLE_SHARE[level]
	else
		(o :: any).Enabled = false -- POST and LIGHT both go at level 1
	end
end

local function track(o: Instance)
	local name = o.ClassName
	if POST[name] or LIGHT[name] or name == "ParticleEmitter" then
		if o:FindFirstAncestor("HeavensArmoryStage") or o:FindFirstAncestor("SignatureStage") then
			return
		end
		tracked[o] = true
		if level > 0 then
			tune(o)
		end
	end
end

-- Map culling: a list of the map's anchored pieces, walked a slice per frame
local pieces: { BasePart } = {}
local hidden = {} :: { [BasePart]: true }
local cursor = 1
local function addPiece(o: Instance)
	if o:IsA("BasePart") and o.Anchored then
		local s = o.Size
		if math.max(s.X, s.Y, s.Z) <= 24 then
			table.insert(pieces, o)
		end
	end
end
local function watchRoot(root: Instance)
	if CULL_ROOTS[root.Name] then
		for _, o in root:GetDescendants() do
			addPiece(o)
		end
		root.DescendantAdded:Connect(addPiece)
	end
end
local function unhideAll()
	for p in hidden do
		p.LocalTransparencyModifier = 0
	end
	table.clear(hidden)
end
local function cullStep()
	local rules = CULL[level]
	if not rules then
		return
	end
	local at = workspace.CurrentCamera.CFrame.Position
	local n = #pieces
	for _ = 1, math.min(CULL_PER_FRAME, n) do
		if cursor > n then -- a sweep done: drop the pieces that are gone or came loose (a blast)
			local keep = {}
			for _, p in pieces do
				if p.Parent and p.Anchored then
					table.insert(keep, p)
				elseif hidden[p] then
					hidden[p] = nil
					p.LocalTransparencyModifier = 0
				end
			end
			pieces, cursor, n = keep, 1, #keep
			if n == 0 then
				return
			end
		end
		local p = pieces[cursor]
		cursor += 1
		local s = p.Size
		local side, far = math.max(s.X, s.Y, s.Z), math.huge
		for _, rule in rules do
			if side <= rule[1] then
				far = rule[2]
				break
			end
		end
		local hide = (p.Position - at).Magnitude > far
		if hide ~= (hidden[p] == true) then
			hidden[p] = hide or nil
			p.LocalTransparencyModifier = if hide then 1 else 0
		end
	end
end

local function prune()
	for o in tracked do
		if not o.Parent then
			tracked[o], saved[o] = nil, nil
		end
	end
end

local function setLevel(to: number)
	to = math.clamp(to, 0, MAX_LEVEL)
	if to == level then
		return
	end
	local was = level
	level = to
	if was == 0 then
		shadows = Lighting.GlobalShadows
	end
	Lighting.GlobalShadows = if level == 0 then shadows else false
	for o in tracked do
		tune(o)
	end
	if not CULL[level] then
		unhideAll()
	end
	player:SetAttribute("PerfLevel", level) -- (the toolbox shows it; tests read it)
end

function PerfMode.wanted(): boolean
	return Music.get("PerfMode") ~= "off"
end

-- 0 (nothing cut) to 3
function PerfMode.level(): number
	return level
end

-- level 1 or more: client/Fx and client/SlowMo leave out their extra pieces
function PerfMode.active(): boolean
	return level > 0
end

-- client/Fx: how many of `n` detail pieces to make
function PerfMode.few(n: number): number
	return if level == 0 then n else math.max(1, math.ceil(n * FEW_SHARE[level]))
end

-- the frame-rate governor ("auto")
local mode = Music.get("PerfMode")
local focused, filming = true, false
local frames, clock = 0, 0
local low, good = 0, 0
local changedAt, relaxedAt, relax = -math.huge, -math.huge, RELAX
local floor = if TOUCH_DEVICE then 1 else 0
local startedAt = os.clock()
local prunedAt = os.clock()

local function applyMode()
	mode = Music.get("PerfMode")
	low, good, relax = 0, 0, RELAX
	if mode == "on" then
		setLevel(MAX_LEVEL)
	elseif mode == "off" then
		setLevel(0)
	else
		setLevel(math.max(level, floor))
	end
end

local function judge(fps: number)
	local now = os.clock()
	if mode ~= "auto" or not focused or filming or now - startedAt < WARMUP then
		return
	end
	low = if fps < LOW then low + 1 else 0
	good = if fps >= GOOD then good + 1 else 0
	if now - changedAt < SETTLE then
		return
	end
	if low >= 2 and level < MAX_LEVEL then
		if now - relaxedAt < SETTLE + 15 then -- the last step down was too much: wait longer next time
			relax = math.min(relax * 2, RELAX_MAX)
		end
		setLevel(level + 1)
		changedAt, low, good = now, 0, 0
	elseif good >= relax and level > 0 then
		setLevel(level - 1)
		changedAt, relaxedAt, low, good = now, now, 0, 0
	end
end

local function warmUp()
	startedAt, low, good = os.clock(), 0, 0
end
player:GetAttributeChangedSignal("Map"):Connect(warmUp) -- a map loading in
player.CharacterAdded:Connect(warmUp)
UserInputService.WindowFocused:Connect(function()
	focused = true
	frames, clock, low, good = 0, 0, 0, 0
end)
UserInputService.WindowFocusReleased:Connect(function()
	focused = false
end)
RunService.RenderStepped:Connect(function(dt)
	frames += 1
	clock += dt
	if clock >= 1 then
		judge(frames / clock)
		frames, clock = 0, 0
		if os.clock() - prunedAt > PRUNE then
			prunedAt = os.clock()
			prune()
		end
	end
	if not filming then
		cullStep()
	end
end)

-- a film is on or over (client/HeavensArmory, client/Signature)
function PerfMode.film(on: boolean)
	filming = on
	warmUp()
end

-- what turns up later: the map's effects (server/Map), weapon fire, new dummies' gear
for _, o in Lighting:GetDescendants() do
	track(o)
end
for _, o in workspace:GetDescendants() do
	track(o)
end
Lighting.DescendantAdded:Connect(track)
workspace.DescendantAdded:Connect(track)
for _, root in workspace:GetChildren() do
	watchRoot(root)
end
workspace.ChildAdded:Connect(watchRoot)
Music.changed:Connect(function(name)
	if name == "PerfMode" then
		applyMode()
	end
end)
applyMode()

return PerfMode
