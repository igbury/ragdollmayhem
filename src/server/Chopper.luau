--!strict
-- The player's helicopter (assets/helicopter, uploaded as a group model; the army's own is Helicopter.luau):
-- a kind of server/PoliceCar, so the spawning, the T prompt, the pilot's seat and network ownership come
-- from there. client/ChopperClient flies it with the two movers on the chassis (off here: with no pilot it
-- falls) and spins the rotors. Three passenger seats. The blades and the nose hurt what they meet, blades
-- in a wall tear it and wear the machine out; hard landings, crashes and blasts take its "Hp", at 0 it blows up.
-- The pilot fires rockets out of the two pods, wherever the sight points (ChopperControl: the point aimed at).
--
-- Model space: the asset's own, ground at y 0, front toward -Z, 1 stud = 0.28 m.

local CollectionService = game:GetService("CollectionService")
local Debris = game:GetService("Debris")
local InsertService = game:GetService("InsertService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Map = require(script.Parent.Map)
local PoliceCar = require(script.Parent.PoliceCar)
local SlowMo = require(script.Parent.SlowMo)

local Chopper = {}

local box, weld = PoliceCar.parts.box, PoliceCar.parts.weld

-- Calibration knobs.
local ASSET = 106060470269067
local CABIN = { size = Vector3.new(5.6, 4.8, 9), at = Vector3.new(0, 4.5, -0.9) }
local TAIL = { size = Vector3.new(0.9, 1.4, 15), at = Vector3.new(0, 6, 11) }
local SKIDS = { size = Vector3.new(0.5, 0.5, 9), x = 3.3, y = 0.25, z = -0.4 }
local HUB = Vector3.new(0, 9.286, 0.179) -- helicopter.py HUB / TAIL: the rotors' pivots
local TAIL_HUB = Vector3.new(-0.964, 6.179, 17.321)
local PILOT = Vector3.new(-1.21, 2.5, -1.2)
local PASSENGERS = { Vector3.new(1.21, 2.5, -1.2), Vector3.new(-1.07, 2.5, 1.5), Vector3.new(1.07, 2.5, 1.5) }
local POD = Vector3.new(4.3, 3, -0.6) -- the right hand rocket pod's middle (the left one mirrors it)
local POD_LENGTH = 5
local RELOAD = 0.7 -- seconds between rockets (client/ChopperClient the same)
local AIM_RANGE = 1200 -- studs: a point aimed at farther off than this is not the client's
local HP = 100
local SPIN_UP = 1.6 -- seconds from getting in until the blades bite (client/ChopperClient SPOOL)
local TICK = 0.1
local BLADES = 13.4 -- studs from the hub to the tips
local BLADE_BITE = 2.6 -- studs above and below the disc that they still catch a torso
local WALL_WEAR = 2.5 -- Hp a tick with the blades in a wall
local RAM_SPEED = 18 -- studs/s from which the nose bowls things over
local HARD = 28 -- studs/s lost in a tick that start to hurt it (a hard landing)
local SMASHED = 48 -- and that destroy it at once
local BLAST_JOLT = 2 -- seconds after a blast that jolts are the blast's own: the rubble under it throws it, it drops into the crater

Chopper.explode = nil :: ((Vector3, Player?) -> ())? -- these two set by init.server
Chopper.hit = nil :: ((Player?, Vector3, number, number, Vector3) -> ())?
Chopper.rocket = nil :: ((Model, Vector3, Vector3, { Instance }) -> ())? -- pilot, from, direction, what it passes through

local remote = Instance.new("RemoteEvent")
remote.Name = "ChopperControl"
remote.Parent = ReplicatedStorage

-- the two rocket pods, on stub wings
local function pods(to: Model)
	for side = -1, 1, 2 do
		local function piece(size: Vector3, at: Vector3, color: Color3, shape: Enum.PartType?)
			local p = Instance.new("Part")
			p.Name, p.Size, p.Color, p.Material = "Pod", size, color, Enum.Material.Metal
			p.Shape = shape or Enum.PartType.Block
			p.Anchored, p.CanCollide, p.CanTouch = true, false, false
			p.CFrame = CFrame.new(at * Vector3.new(side, 1, 1)) * (if shape then CFrame.Angles(0, math.pi / 2, 0) else CFrame.identity)
			p.Parent = to
		end
		piece(Vector3.new(POD.X - 2, 0.3, 1.4), Vector3.new((POD.X + 2) / 2, POD.Y + 0.3, POD.Z), Color3.fromRGB(34, 36, 40))
		piece(Vector3.new(POD_LENGTH, 1.3, 1.3), POD, Color3.fromRGB(66, 72, 78), Enum.PartType.Cylinder)
		piece(Vector3.new(0.5, 1.05, 1.05), POD - Vector3.new(0, 0, POD_LENGTH / 2), Color3.fromRGB(150, 40, 34), Enum.PartType.Cylinder)
	end
end

local template: Model? = nil
local function kit(): Model?
	if not template then
		local ok, res = pcall(InsertService.LoadAsset, InsertService, ASSET)
		local body = ok and (res :: Model):FindFirstChild("Heli_Fuselage", true)
		if body then
			template = body.Parent :: Model
			local glass = (template :: Model):FindFirstChild("Heli_Glass") :: BasePart
			glass.Transparency = 0.5
			pods(template :: Model)
		else
			warn("helicopter asset", ASSET, res)
		end
	end
	return template
end
task.spawn(kit)

local function passenger(model: Model, chassis: BasePart, at: CFrame, exit: CFrame): Seat
	local seat = Instance.new("Seat")
	seat.Name = "PassengerSeat"
	seat.Size, seat.CFrame = Vector3.new(1.6, 0.4, 1.6), at
	seat.Transparency, seat.Massless, seat.CollisionGroup = 1, true, "CarBody"
	seat.CanCollide, seat.CanTouch = false, false -- CanTouch: nobody is seated by bumping into it
	seat.Parent = model
	weld(chassis, seat)
	local inside: Model? = nil
	local groupsWere = {}
	seat:GetPropertyChangedSignal("Occupant"):Connect(function()
		local left = inside
		inside = seat.Occupant and seat.Occupant.Parent :: Model
		if inside then
			groupsWere = PoliceCar.parts.driverGroup(inside)
		elseif left and left.Parent then
			PoliceCar.parts.driverGroup(left, groupsWere)
			local out = chassis.CFrame * exit
			task.defer(function() -- after the seat weld is gone
				left:PivotTo(CFrame.new(out.Position) * chassis.CFrame.Rotation)
			end)
		end
	end)
	return seat
end

local function build(model: Model, _spec, origin: CFrame): (BasePart, VehicleSeat, Vector3, CFrame)
	local source = kit()
	assert(source, "helicopter asset not loaded")
	local chassis = box("Chassis", CABIN.size, origin * CFrame.new(CABIN.at), model)
	chassis.CustomPhysicalProperties = PhysicalProperties.new(0.6, 0.6, 0)
	chassis.CollisionGroup = "CarBody"
	chassis.RootPriority = 10
	model.PrimaryPart = chassis
	local boom = box("Boom", TAIL.size, origin * CFrame.new(TAIL.at), model)
	boom.Massless, boom.CollisionGroup = true, "CarBody"
	weld(chassis, boom)
	for _, x in { -SKIDS.x, SKIDS.x } do
		local skid = box("Skid", SKIDS.size, origin * CFrame.new(x, SKIDS.y, SKIDS.z), model)
		skid.Massless, skid.CollisionGroup = true, "CarBody"
		skid.CustomPhysicalProperties = PhysicalProperties.new(0.5, 1.2, 0)
		weld(chassis, skid)
	end

	for _, part in source:GetChildren() do
		if not part:IsA("BasePart") then
			continue
		end
		local mesh = part:Clone()
		mesh.CFrame = origin * part.CFrame
		mesh.Anchored, mesh.CanCollide, mesh.CanTouch, mesh.CollisionGroup, mesh.Massless = false, false, false, "CarBody", true
		mesh.Parent = model
		local hub = if part.Name == "Heli_MainRotor" then HUB elseif part.Name == "Heli_TailRotor" then TAIL_HUB else nil
		if hub then -- turned about its pivot by every client (ChopperClient)
			mesh.CanQuery = false
			local pivot = origin * CFrame.new(hub)
			local spin = Instance.new("Weld")
			spin.Name = "Spin"
			spin.Part0, spin.Part1 = chassis, mesh
			spin.C0, spin.C1 = chassis.CFrame:ToObjectSpace(pivot), mesh.CFrame:ToObjectSpace(pivot)
			spin:SetAttribute("Base", spin.C0)
			spin.Parent = mesh
		else
			weld(chassis, mesh)
		end
	end

	local at = Instance.new("Attachment")
	at.Name = "Mover"
	at.Parent = chassis
	local lift = Instance.new("LinearVelocity")
	lift.Name, lift.Attachment0, lift.Enabled, lift.MaxForce = "Lift", at, false, 0
	lift.Parent = chassis
	local upright = Instance.new("AlignOrientation")
	upright.Name, upright.Attachment0, upright.Enabled = "Upright", at, false
	upright.Mode, upright.MaxTorque, upright.Responsiveness = Enum.OrientationAlignmentMode.OneAttachment, 1e7, 14
	upright.Parent = chassis
	local smoke = Instance.new("Smoke") -- shot up: it trails smoke
	smoke.Color, smoke.Size, smoke.RiseVelocity, smoke.Opacity, smoke.Enabled = Color3.fromRGB(60, 60, 62), 1.5, 5, 0.15, false
	smoke.Parent = chassis

	local seat = Instance.new("VehicleSeat")
	seat.Name = "DriveSeat"
	seat.Size, seat.CFrame = Vector3.new(1.6, 0.4, 1.6), origin * CFrame.new(PILOT)
	seat.Transparency, seat.Massless, seat.CanCollide, seat.CollisionGroup = 1, true, false, "CarBody"
	seat.CanTouch, seat.HeadsUpDisplay = false, false
	seat.Parent = model
	weld(chassis, seat)

	-- beside the cabin, clear of the skids; the right hand door is the passengers'
	local function exit(side: number, z: number): CFrame
		return CFrame.new(side * 6, 3.2 - CABIN.at.Y, z - CABIN.at.Z)
	end
	local seats = {}
	for _, p in PASSENGERS do
		table.insert(seats, passenger(model, chassis, origin * CFrame.new(p), exit(math.sign(p.X), p.Z)))
	end
	local door = Instance.new("Attachment")
	door.Name, door.Position = "PassengerDoor", Vector3.new(3.2, 0, 0.5)
	door.Parent = chassis
	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText, prompt.ObjectText = "Ride along", "Helicopter"
	prompt.KeyboardKeyCode, prompt.GamepadKeyCode = Enum.KeyCode.T, Enum.KeyCode.ButtonL3
	prompt.HoldDuration, prompt.MaxActivationDistance, prompt.RequiresLineOfSight = 0, 10, false
	prompt.Parent = door
	prompt.Triggered:Connect(function(player)
		local char = player.Character
		local hum = char and char:FindFirstChildOfClass("Humanoid")
		if not hum or hum.Health <= 0 or hum.SeatPart or (char :: Model):GetAttribute("Ragdolled") or model:GetAttribute("Wrecked") then
			return
		end
		for _, s in seats do
			if not s.Occupant then
				s:Sit(hum)
				return
			end
		end
	end)

	model:SetAttribute("Chopper", true) -- client/ChopperClient's, not client/Driving's
	model:SetAttribute("Hp", HP)
	model:SetAttribute("CrashAt", 1e9) -- its crashes are its own (below)
	return chassis, seat, Vector3.new(-3.2, 4.5, -0.4), exit(-1, PILOT.Z)
end

PoliceCar.KINDS.Chopper = {
	label = "Helicopter", action = "Fly", pad = "helipad", padOnly = true, fit = Vector3.new(27, 10.5, 38), build = build, eject = 45,
	preview = function(): Model -- a still copy for the Arsenal card, origin on the ground
		local source = kit()
		local m = if source then source:Clone() else Instance.new("Model")
		m.Name = "Chopper"
		for _, p in m:GetDescendants() do
			if p:IsA("BasePart") then
				p.Anchored = true
			end
		end
		return m
	end,
} :: any

local function pilot(model: Model): Player?
	local name = model:GetAttribute("Driver")
	return if name and name ~= "" then Players:FindFirstChild(name :: string) :: Player? else nil
end

local function wreck(model: Model)
	if model:GetAttribute("Wrecked") then
		return
	end
	local who = pilot(model)
	model:SetAttribute("Wrecked", true)
	for _, d in model:GetDescendants() do
		if d.Name == "SeatWeld" then
			d:Destroy() -- the Occupant handlers put them out (the pilot is thrown: eject)
		elseif d:IsA("ProximityPrompt") then
			d.Enabled = false
		end
	end
	local chassis = model.PrimaryPart :: BasePart
	local position, velocity = chassis.Position, chassis.AssemblyLinearVelocity / SlowMo.clock.all()
	task.defer(function()
		local smoke = chassis:FindFirstChildOfClass("Smoke")
		if smoke then
			smoke.Enabled = false
		end
		for _, p in model:GetDescendants() do -- the meshes fly apart, everything else goes
			if p:IsA("JointInstance") or p:IsA("WeldConstraint") then
				p:Destroy()
			elseif p:IsA("BasePart") and not p:IsA("MeshPart") then
				p.Anchored, p.CanCollide, p.CanQuery, p.Transparency = true, false, false, 1
			end
		end
		for _, p in model:GetChildren() do
			if p:IsA("MeshPart") then
				p.Massless, p.CanCollide, p.Material = false, true, Enum.Material.CorrodedMetal
				p.CustomPhysicalProperties = PhysicalProperties.new(0.2, 0.5, 0.1)
				if p:CanSetNetworkOwnership() then
					p:SetNetworkOwner(nil)
				end
				p.AssemblyLinearVelocity = velocity * 0.3 + Vector3.new(math.random(-25, 25), math.random(25, 45), math.random(-25, 25))
				p.AssemblyAngularVelocity = Vector3.new(math.random(-4, 4), math.random(-8, 8), math.random(-4, 4))
				SlowMo.thrown(p)
			end
		end
		Debris:AddItem(model, PoliceCar.parts.LOOSE_LIFE)
		if Chopper.explode then
			Chopper.explode(position, who)
		end
	end)
end

local function damage(model: Model, amount: number)
	local hp = ((model:GetAttribute("Hp") :: number?) or 0) - amount
	model:SetAttribute("Hp", math.max(hp, 0))
	local smoke = (model.PrimaryPart :: BasePart):FindFirstChildOfClass("Smoke")
	if smoke then
		smoke.Enabled = hp < HP * 0.4
	end
	if hp <= 0 then
		wreck(model)
	end
end

Chopper.damage = damage -- the UFO's too (server/UFO)

local function each(fn: (Model, BasePart) -> ())
	for _, car in CollectionService:GetTagged("Car") do
		if car:IsA("Model") and car:GetAttribute("Chopper") and car:IsDescendantOf(workspace) and car.PrimaryPart and not car:GetAttribute("Wrecked") then
			fn(car, car.PrimaryPart)
		end
	end
end

local blastAt: { [Model]: number } = setmetatable({} :: any, { __mode = "k" }) -- os.clock() of the last one

-- a blast that reaches the cabin or the boom (a rocket takes most of it, a bullet's chip a little)
table.insert(Map.blasted, function(position: Vector3, radius: number, power: number)
	each(function(model, chassis)
		for _, part in { chassis, model:FindFirstChild("Boom") :: BasePart } do
			local at = part.CFrame:PointToObjectSpace(position)
			local h = part.Size / 2
			local near = Vector3.new(math.clamp(at.X, -h.X, h.X), math.clamp(at.Y, -h.Y, h.Y), math.clamp(at.Z, -h.Z, h.Z))
			if (at - near).Magnitude <= radius then
				blastAt[model] = os.clock()
				damage(model, power * radius / 9)
				return
			end
		end
	end)
end)

-- a rocket, from the pods in turn, at the point the pilot's sight is on
local fired: { [Model]: number } = setmetatable({} :: any, { __mode = "k" })
local pod: { [Model]: number } = setmetatable({} :: any, { __mode = "k" })
remote.OnServerEvent:Connect(function(player, target)
	local char = player.Character
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	local seat = hum and hum.Health > 0 and hum.SeatPart
	local model = seat and seat:IsA("VehicleSeat") and seat.Parent :: Model?
	if not (char and model and model:GetAttribute("Chopper") and model.PrimaryPart) or model:GetAttribute("Wrecked") then
		return
	end
	local now = os.clock()
	if typeof(target) ~= "Vector3" or target ~= target or not Chopper.rocket or now - (fired[model] or 0) < RELOAD - 0.1 then
		return
	end
	local side = -(pod[model] or -1)
	local from = ((model.PrimaryPart :: BasePart).CFrame * CFrame.new(POD * Vector3.new(side, 1, 1) - CABIN.at)).Position
	local to = target - from
	if to.Magnitude < 1 or to.Magnitude > AIM_RANGE then
		return
	end
	fired[model], pod[model] = now, side
	local through: { Instance } = { model }
	for _, s in model:GetChildren() do
		local rider = (s:IsA("Seat") or s:IsA("VehicleSeat")) and s.Occupant and s.Occupant.Parent
		if rider then
			table.insert(through, rider)
		end
	end
	Chopper.rocket(char, from, to.Unit, through)
end)

type Flight = { v: Vector3, pilot: string, since: number }
local flights: { [Model]: Flight } = setmetatable({} :: any, { __mode = "k" })
local walls = OverlapParams.new()
walls.FilterType = Enum.RaycastFilterType.Include
local nextAt = 0

local function tick(model: Model, chassis: BasePart, now: number)
	local f = flights[model]
	local v = chassis.AssemblyLinearVelocity / SlowMo.clock.all()
	local who = (model:GetAttribute("Driver") :: string?) or ""
	if not f then
		f = { v = v, pilot = "", since = now }
		flights[model] = f
	end
	if f.pilot ~= who then
		f.pilot, f.since = who, now
	end
	local lost = (f.v - v).Magnitude
	f.v = v
	if lost > HARD and now - (blastAt[model] or 0) > BLAST_JOLT then
		damage(model, if lost > SMASHED then HP else (lost - HARD) * 3)
	end
	if model:GetAttribute("Wrecked") or who == "" or now - f.since < SPIN_UP then
		return
	end
	local player = pilot(model)
	local hub = chassis.CFrame * CFrame.new(HUB - CABIN.at)
	if Chopper.hit then
		local dummies = workspace:FindFirstChild("Dummies")
		for _, d in if dummies then dummies:GetChildren() else {} do
			local torso = d:FindFirstChild("UpperTorso") :: BasePart?
			local at = torso and hub:PointToObjectSpace(torso.Position)
			if torso and at and math.abs(at.Y) < BLADE_BITE and Vector2.new(at.X, at.Z).Magnitude < BLADES then
				local out = (torso.Position - hub.Position) * Vector3.new(1, 0, 1)
				Chopper.hit(player, torso.Position, 2.5, 60, (if out.Magnitude > 0.1 then out.Unit else hub.LookVector) * 70 + Vector3.yAxis * 25)
			end
		end
		if v.Magnitude > RAM_SPEED then
			Chopper.hit(player, chassis.Position + v.Unit * 4, 5, v.Magnitude * 0.6, v * 1.2 + Vector3.yAxis * 20)
		end
	end
	-- blades in a wall: it loses bricks, the machine loses Hp
	walls.FilterDescendantsInstances = { workspace:FindFirstChild("Map") :: Instance }
	local r = BLADES * 0.9
	for _, p in workspace:GetPartBoundsInBox(hub, Vector3.new(r * 2, 0.6, r * 2), walls) do
		local at, h = p.CFrame:PointToObjectSpace(hub.Position), p.Size / 2
		local near = p.CFrame:PointToWorldSpace(Vector3.new(math.clamp(at.X, -h.X, h.X), math.clamp(at.Y, -h.Y, h.Y), math.clamp(at.Z, -h.Z, h.Z)))
		if p.CanCollide and (near - hub.Position).Magnitude < r then -- in the disc, not just in the square round it
			Map.blast(near, 2.5, 30, nil, true)
			damage(model, WALL_WEAR)
			return
		end
	end
end

RunService.Heartbeat:Connect(function()
	local now = os.clock()
	if now >= nextAt then
		nextAt = now + TICK / SlowMo.clock.all()
		each(function(model, chassis)
			tick(model, chassis, now)
		end)
	end
end)

return Chopper
