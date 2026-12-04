-- The jetpack (shared/Weapons "Jetpack"; the model is assets/jetpack_industrial, cut by its game_export.py into the
-- core and the two thrusters, uploaded as group asset ASSET): on the back while it is the weapon out, for everyone to
-- see. The client flies it (client/Jetpack: jump held in the air) and says when it thrusts ("jetpack" action,
-- Server.thrust); here the nozzles burn and the fuel runs down ("JetFuel" on the character, 0..1, for the client),
-- each thruster's gauge going dark a step at a time, and fills back up on the ground. Ragdolled within BURST_AFTER s
-- of thrusting, it bursts: the core and both thrusters fly apart and the red tank blows up (Server.explode, set by
-- init.server), and it is gone for BROKEN s. Its pieces also go to ReplicatedStorage.ArmyKit.Jetpack, each with its
-- "Place" on the back, for the hotbar icon (client/WeaponBar KIT_ICON).
-- A dummy can be given one too (client/Jetpack: from behind it, its back shows a ghost pack and a prompt; the
-- "jetpackDummy" action, Server.strap): it goes limp and the pack carries it straight up for FLIGHT s, then the
-- fuel is out, the engine dies, it drops and the pack blows up where it lands.
local Debris = game:GetService("Debris")
local InsertService = game:GetService("InsertService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Sfx = require(Shared.Sfx)

local WEAPON
for _, w in require(Shared.Weapons) do
	if w.id == "Jetpack" then
		WEAPON = w
	end
end

local ASSET = 131128346702843
local SCALE = 1 -- calibration knob: the model's own size is the brief's 0.84 m wide at 0.28 m a stud
local TICK = 0.1
local BURST_AFTER = 1.5
local BROKEN = 8
-- pack space at SCALE 1: the origin is the middle of the flat face on the back (BodyBackAttachment), +Z away from
-- the back, +Y up, +X the wearer's right (jetpack_industrial.py, Blender (x, y, z) m -> (-x, z, y) / 0.28)
local NOZZLES = { Vector3.new(-1.17, -1.46, 0.86), Vector3.new(1.17, -1.46, 0.86) } -- under each exhaust ring
local TANK = Vector3.new(0, 1.125, 0.68)
-- the gauge's painted steps, bottom (Gauge1, the last to go out) to top (game_export.py prints them)
local STEPS = { Color3.fromRGB(255, 58, 30), Color3.fromRGB(255, 111, 47), Color3.fromRGB(254, 167, 86),
	Color3.fromRGB(246, 234, 216), Color3.fromRGB(214, 252, 255), Color3.fromRGB(164, 248, 255), Color3.fromRGB(102, 240, 255) }
local EMPTY = Color3.fromRGB(38, 42, 50)
local FLAME = ColorSequence.new({
	ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 244, 170)),
	ColorSequenceKeypoint.new(0.35, Color3.fromRGB(255, 160, 40)),
	ColorSequenceKeypoint.new(1, Color3.fromRGB(230, 50, 20)),
})

-- a dummy's flight (calibration knobs): seconds of fuel, studs/s up, how hard it keeps the torso upright, how far
-- behind it the player may stand
local FLIGHT, CLIMB, UPRIGHT, STRAP_RANGE = 5, 26, 6, 12
local LIFT_LINES = { "Hey, what's on my back?!", "WHEEEE!", "I can fly!", "Wait, wait, WAIT!" }
local DRY_LINES = { "Uh oh...", "Out of gas?!", "Not again...", "Gravity, my old friend." }

local Server = {}
Server.explode = nil :: ((Vector3, string, number?) -> ())?
-- init.server's helpers for the dummies: dummies, knockDown, release, say
Server.dummies = nil :: any

local kit: Folder? -- the pieces at SCALE, each with its "Place" in pack space
local packs = {} -- [character] = { model, torso, back, fuel, want, on, lit, gauge, burners, sound, lastThrust }
local brokenUntil = {} -- [character] = os.clock() until which it cannot be worn again

local function remove(char: Model)
	local s = packs[char]
	if not s then
		return
	end
	packs[char] = nil
	s.model:Destroy()
	for _, a in s.burners do
		a:Destroy()
	end
	char:SetAttribute("JetFuel", nil)
end

local function light(p: BasePart, on: boolean)
	local step = STEPS[tonumber(string.match(p.Name, "Gauge(%d)$"))]
	p.Color = if on then step else EMPTY
	p.Material = if on then Enum.Material.Neon else Enum.Material.SmoothPlastic
end

-- The pack on `torso`'s back, flames out: { model, torso, back, gauge, burners, sound, lit } (model not parented)
local function build(torso: BasePart, att: Attachment)
	local back = CFrame.new(att.Position)
	local model = Instance.new("Model")
	model.Name = "Jetpack"
	for _, src in (kit :: Folder):GetChildren() do
		local p = src:Clone() :: BasePart
		p.CFrame = torso.CFrame * back * p:GetAttribute("Place")
		p.Parent = model
	end
	-- each piece holds on to its own chunk's body (Core_, L_, R_), each body to the torso: a burst cuts only those
	local gauge = {}
	for _, p in model:GetChildren() do
		local body = model:FindFirstChild(string.match(p.Name, "^%a+") .. "_Body") :: BasePart
		local weld = Instance.new("WeldConstraint")
		weld.Name = if p == body then "ToTorso" else "ToBody"
		weld.Part0, weld.Part1, weld.Parent = if p == body then torso else body, p :: BasePart, p
		if string.find(p.Name, "Gauge", 1, true) then
			table.insert(gauge, p)
		end
	end
	local burners = {}
	for _, at in NOZZLES do
		local a = Instance.new("Attachment")
		a.Name = "JetpackNozzle"
		a.Position = att.Position + at * SCALE
		local fire = Instance.new("ParticleEmitter")
		fire.Texture = "rbxasset://textures/particles/fire_main.dds"
		fire.Color, fire.LightEmission = FLAME, 1
		fire.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.7 * SCALE), NumberSequenceKeypoint.new(1, 0.1) })
		fire.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.1), NumberSequenceKeypoint.new(1, 1) })
		fire.Lifetime, fire.Speed, fire.Rate = NumberRange.new(0.15, 0.3), NumberRange.new(18, 26), 90
		fire.EmissionDirection, fire.SpreadAngle = Enum.NormalId.Bottom, Vector2.new(8, 8)
		fire.Enabled = false
		fire.Parent = a
		local glow = Instance.new("PointLight")
		glow.Color, glow.Range, glow.Brightness, glow.Enabled = Color3.fromRGB(255, 150, 50), 9, 2, false
		glow.Parent = a
		a.Parent = torso
		table.insert(burners, a)
	end
	local sound = Sfx.loop(model:FindFirstChild("Core_Body") :: BasePart, Sfx.ROCKET_FLIGHT_LOOP, 0.5, 120)
	sound:Stop()
	return { model = model, torso = torso, back = back, gauge = gauge, burners = burners, sound = sound, lit = #STEPS, on = false }
end

local function fire(s, on: boolean)
	if on == s.on then
		return
	end
	s.on = on
	for _, a in s.burners do
		(a:FindFirstChildOfClass("ParticleEmitter") :: ParticleEmitter).Enabled = on;
		(a:FindFirstChildOfClass("PointLight") :: PointLight).Enabled = on
	end
	if on then s.sound:Play() else s.sound:Stop() end
end

local function gaugeTo(s, full: number) -- 0..1: the steps go dark from the top
	local lit = math.ceil(full * #STEPS - 1e-6)
	if lit ~= s.lit then
		s.lit = lit
		for _, p in s.gauge do
			light(p, tonumber(string.match(p.Name, "Gauge(%d)$")) <= lit)
		end
	end
end

-- The core and both thrusters fly apart and the red tank blows up (`scale` of a grenade's blast). s.model becomes a
-- stand-in: the wreck goes in its own time.
local function shatter(s, scale: number)
	local tank = s.torso.CFrame * s.back * (TANK * SCALE)
	local model = s.model
	s.sound:Destroy()
	for _, p in model:GetChildren() do
		local cut = p:FindFirstChild("ToTorso")
		if cut then -- a chunk's body: off the back and away from the tank, its pieces with it
			local part = p :: BasePart
			cut:Destroy()
			part.Massless, part.CanCollide = false, true
			pcall(part.SetNetworkOwner, part, nil) -- it was part of the player's (client owned) body
			local away = part.Position - tank
			away = if away.Magnitude > 0.01 then away.Unit else Vector3.yAxis
			part.AssemblyLinearVelocity = away * (35 + math.random() * 30) + Vector3.yAxis * 25
			part.AssemblyAngularVelocity = Vector3.new(math.random() - 0.5, math.random() - 0.5, math.random() - 0.5) * 30
		end
	end
	model.Parent = workspace
	s.model = Instance.new("Model")
	Debris:AddItem(model, 6)
	for _, a in s.burners do
		a:Destroy()
	end
	if Server.explode then
		Server.explode(tank, Sfx.GRENADE_BOOM, scale)
	end
end

local function wear(char: Model)
	if not kit or packs[char] or (brokenUntil[char] or 0) > os.clock() or char:GetAttribute("EquippedWeapon") ~= "Jetpack" then
		return
	end
	local torso = char:FindFirstChild("UpperTorso") :: BasePart?
	local att = torso and torso:FindFirstChild("BodyBackAttachment") :: Attachment?
	if not (torso and att) then
		return
	end
	local s = build(torso, att)
	s.model.Parent = char
	s.fuel, s.want, s.lastThrust = WEAPON.fuel, false, -math.huge
	packs[char] = s
	char:SetAttribute("JetFuel", 1)
end

local function burst(char: Model)
	local s = packs[char]
	if not s then
		return
	end
	brokenUntil[char] = os.clock() + BROKEN
	task.delay(BROKEN + 0.1, wear, char) -- a new one, if it is still the weapon out
	shatter(s, 0.6)
	remove(char)
end

-- The "jetpackDummy" action: `player` straps one on dummy `model`'s back from behind it. Up for FLIGHT s (a timer
-- server/SlowMo stretches: d.jetUntil), then it falls and the pack blows up where it lands (or after FLIGHT more s).
function Server.strap(player: Player, model: Model)
	local K = Server.dummies
	local d = K and K.dummies[model]
	local torso = d and model:FindFirstChild("UpperTorso") :: BasePart?
	local att = torso and torso:FindFirstChild("BodyBackAttachment") :: Attachment?
	local mine = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not (kit and torso and att and mine) or player.Character:GetAttribute("EquippedWeapon") ~= "Jetpack" or d.jetUntil or d.state ~= "Awake" or d.ring or d.riding or d.heldBy
		or model:GetAttribute("Ragdolled") or model:GetAttribute("TutorialFor") then
		return
	end
	local rel = (mine.Position - torso.Position) * Vector3.new(1, 0, 1)
	if rel.Magnitude > STRAP_RANGE or rel:Dot(torso.CFrame.LookVector) > 0 then -- too far, or in front of it
		return
	end
	if d.looseOwner then -- the server flies it: it has to own it
		K.release(d, Vector3.zero)
	end
	local s = build(torso, att)
	s.model.Parent = model
	d.jetUntil = os.clock() + FLIGHT
	d.blame, d.blameAt, d.blameWeapon = player, os.clock(), "Jetpack"
	K.knockDown(d, FLIGHT * 2 + 3, "Knocked down") -- limp under it, up a while after the crash
	K.say(d, LIFT_LINES[math.random(#LIFT_LINES)])
	fire(s, true)
	local falling, dropping = false, false
	local conn: RBXScriptConnection
	local function done(boom: boolean)
		conn:Disconnect()
		d.jetUntil = nil
		if boom and model.Parent then
			shatter(s, 0.8)
		else
			s.model:Destroy()
			for _, a in s.burners do
				a:Destroy()
			end
		end
	end
	conn = RunService.Heartbeat:Connect(function()
		if not (model.Parent and torso.Parent and d.jetUntil) then
			done(false)
			return
		end
		local k = workspace:GetAttribute("SlowMo") or 1 -- (velocities written at k pass server/SlowMo unchanged)
		local left = d.jetUntil - os.clock()
		local v = torso.AssemblyLinearVelocity
		if not falling then
			if left > 0 and not d.heldBy then
				torso.AssemblyLinearVelocity = Vector3.new(v.X * 0.97, CLIMB * k, v.Z * 0.97)
				torso.AssemblyAngularVelocity = torso.CFrame.UpVector:Cross(Vector3.yAxis) * UPRIGHT * k
				gaugeTo(s, left / FLIGHT)
				return
			end
			falling = true -- out of fuel (or grabbed): the engine dies
			fire(s, false)
			gaugeTo(s, 0)
			Sfx.play({ Sfx.DRY_FIRE_CLICK, 0.6, 0.7 }, torso.Position)
			K.say(d, DRY_LINES[math.random(#DRY_LINES)])
		end
		if d.heldBy then -- someone caught it: no crash
			if left < -FLIGHT then done(false) end
			return
		end
		if v.Y < -15 * k then
			dropping = true
		elseif (dropping and v.Y > -3 * k) or left < -FLIGHT then -- hit the ground (or never came down)
			done(true)
		end
	end)
end

-- The client's "jetpack" action: it holds jump in the air (true) or let go (false). Only stored here;
-- the tick below lights the nozzles, so spamming it costs nothing.
function Server.thrust(player: Player, on: boolean)
	local s = player.Character and packs[player.Character]
	if s then
		s.want = on
	end
end

local function watch(player: Player)
	player.CharacterAdded:Connect(function(char)
		char:GetAttributeChangedSignal("EquippedWeapon"):Connect(function()
			if char:GetAttribute("EquippedWeapon") ~= "Jetpack" then
				remove(char)
			else
				task.delay(0.15, wear, char) -- scrolled past on the hotbar: not built and thrown away at once
			end
		end)
		char:GetAttributeChangedSignal("Ragdolled"):Connect(function()
			local s = packs[char]
			if char:GetAttribute("Ragdolled") and s and os.clock() - s.lastThrust < BURST_AFTER then
				burst(char)
			end
		end)
	end)
	player.CharacterRemoving:Connect(function(char)
		remove(char)
		brokenUntil[char] = nil
	end)
end
Players.PlayerAdded:Connect(watch)
for _, player in Players:GetPlayers() do
	watch(player)
end

task.spawn(function() -- the model, once per server
	local ok, res = pcall(InsertService.LoadAsset, InsertService, ASSET)
	local body = ok and (res :: Model):FindFirstChild("Core_Body", true) :: BasePart?
	if not body then
		warn("jetpack asset", ASSET, res)
		return
	end
	local origin = body:GetPivot() -- every piece's pivot is the file's origin
	local folder = Instance.new("Folder")
	folder.Name = "Jetpack"
	for _, p in (body.Parent :: Instance):GetChildren() do
		if not p:IsA("MeshPart") then
			continue
		end
		local place = origin:ToObjectSpace(p.CFrame)
		p:SetAttribute("Place", place.Rotation + place.Position * SCALE)
		p.Size *= SCALE
		p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.Massless = false, false, false, false, true
		local kind = string.match(p.Name, "_(%a+)")
		p.CastShadow = kind == "Body"
		-- the upload turned the atlas the gauges and the rocker were painted on into a SurfaceAppearance, which
		-- hides the Neon and the colours set here
		local look = p:FindFirstChildOfClass("SurfaceAppearance")
		if look then
			look:Destroy()
		end
		if kind == "Outline" then
			p.Color, p.Material = Color3.fromRGB(13, 16, 20), Enum.Material.SmoothPlastic
		elseif kind == "Lights" then
			p.Color, p.Material = Color3.fromRGB(102, 240, 255), Enum.Material.Neon
		elseif kind == "Gauge" then
			light(p, true)
		elseif kind == "Rocker" then
			p.Color, p.Material = Color3.fromRGB(255, 59, 42), Enum.Material.SmoothPlastic
		else
			p.Color, p.Material = Color3.new(1, 1, 1), Enum.Material.SmoothPlastic
		end
		p.Parent = folder
	end
	res:Destroy()
	local army = ReplicatedStorage:FindFirstChild("ArmyKit") or Instance.new("Folder")
	army.Name = "ArmyKit"
	folder.Parent = army
	army.Parent = ReplicatedStorage
	kit = folder
	for _, player in Players:GetPlayers() do -- out before it had loaded
		if player.Character then
			wear(player.Character)
		end
	end
end)

task.spawn(function()
	while true do
		task.wait(TICK)
		for char, s in packs do
			local humanoid = char:FindFirstChildOfClass("Humanoid")
			if not (char.Parent and humanoid and s.model.Parent) then
				remove(char)
				continue
			end
			local grounded = humanoid.FloorMaterial ~= Enum.Material.Air
			local on = s.want and s.fuel > 0 and not char:GetAttribute("Ragdolled")
			if on then
				s.fuel = math.max(0, s.fuel - TICK)
				s.lastThrust = os.clock()
			elseif grounded then
				s.fuel = math.min(WEAPON.fuel, s.fuel + TICK * WEAPON.refill)
			end
			char:SetAttribute("JetFuel", s.fuel / WEAPON.fuel) -- (unchanged: not sent again)
			fire(s, on)
			gaugeTo(s, s.fuel / WEAPON.fuel)
		end
	end
end)

return Server
