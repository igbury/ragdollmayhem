--!strict
-- The player's helicopter (assets/helicopter, uploaded as a group model; the army's own is Helicopter.luau):
-- a kind of server/PoliceCar, so the spawning, the T prompt, the pilot's seat and network ownership come
-- from there. client/ChopperClient flies it with the two movers on the chassis (off here: with no pilot it
-- falls) and spins the rotors. Three passenger seats. The blades and the nose hurt what they meet, blades
-- in a wall tear it and wear the machine out; hard landings, crashes and blasts take its "Hp", at 0 it blows up.
-- The pilot fires rockets out of the two pods, wherever the sight points (ChopperControl: the point aimed at).
-- The other helicopter a player flies, the attack helicopter, is made here too (Chopper.kind): server/AttackHeli.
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

-- what a helicopter is made of, per kind (the model's name); the origin is the ground under it, front toward -Z
export type Spec = {
	source: () -> Model?, -- its meshes; those called Heli_MainRotor and Heli_TailRotor turn
	chassis: { size: Vector3, at: Vector3 }, -- the cabin: the only part with mass
	solid: { { any } }, -- what else collides: name, size, middle, shape, friction ("Boom" takes blasts like the cabin)
	hub: Vector3, tailHub: Vector3, -- the rotors' pivots
	blades: number, -- studs from the hub to the tips (0: none, the jet)
	pilot: Vector3, passengers: { Vector3 }, -- the seats
	door: Vector3, -- the pilot's prompt
	out: number, -- studs to the side they get out
	ram: { number }, -- what its nose bowls over: studs ahead of the cabin's middle, radius
	armor: number, -- share of a blast that gets through
	join: ((BasePart, BasePart, CFrame) -> boolean)?, -- holds a mesh in its own way (chassis, mesh, origin): true, it did
	hold: boolean?, -- hovers where it came out until its first pilot gets in (the jet: no landing gear)
	crash: { number }?, -- its own HARD and SMASHED (the jet: a hard turn at its speed bends its velocity more than HARD a tick)
}
local specs: { [string]: Spec } = {}

-- Calibration knobs.
local ASSET = 106060470269067
local CABIN = { size = Vector3.new(5.6, 4.8, 9), at = Vector3.new(0, 4.5, -0.9) }
local SKID = Vector3.new(0.5, 0.5, 9)
local POD = Vector3.new(4.3, 3, -0.6) -- the right hand rocket pod's middle (the left one mirrors it)
local POD_LENGTH = 5
local RELOAD = 0.7 -- seconds between rockets (client/ChopperClient the same)
local AIM_RANGE = 1200 -- studs: a point aimed at farther off than this is not the client's
local HP = 100
local SPIN_UP = 1.6 -- seconds from getting in until the blades bite (client/ChopperClient SPOOL)
local TICK = 0.1
local BLADE_BITE = 2.6 -- studs above and below the disc that they still catch a torso
local WALL_WEAR = 2.5 -- Hp a tick with the blades in a wall
local RAM_SPEED = 18 -- studs/s from which the nose bowls things over
local HARD = 28 -- studs/s lost in a tick that start to hurt it (a hard landing)
local SMASHED = 48 -- and that destroy it at once
local BLAST_JOLT = 2 -- seconds after a blast that jolts are the blast's own: the rubble under it throws it, it drops into the crater

Chopper.explode = nil :: ((Vector3, Player?) -> ())? -- these two set by init.server
Chopper.hit = nil :: ((Player?, Vector3, number, number, Vector3) -> ())?
-- pilot, from, direction, what it passes through, what it homes on
Chopper.rocket = nil :: ((Model, Vector3, Vector3, { Instance }, BasePart?) -> ())?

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

-- A joint at `pivot` that clients move by its C0 ("Base": at rest). A plain Weld: a VehicleSeat drives Motor6Ds (server/Tank).
function Chopper.joint(name: string, chassis: BasePart, mesh: BasePart, pivot: CFrame)
	local w = Instance.new("Weld")
	w.Name = name
	w.Part0, w.Part1 = chassis, mesh
	w.C0, w.C1 = chassis.CFrame:ToObjectSpace(pivot), mesh.CFrame:ToObjectSpace(pivot)
	w:SetAttribute("Base", w.C0)
	w.Parent = mesh
end

local function build(model: Model, _, origin: CFrame): (BasePart, VehicleSeat, Vector3, CFrame)
	local spec = specs[model.Name]
	local source = spec.source()
	assert(source, "helicopter asset not loaded: " .. model.Name)
	local chassis = box("Chassis", spec.chassis.size, origin * CFrame.new(spec.chassis.at), model)
	chassis.CustomPhysicalProperties = PhysicalProperties.new(0.6, 0.6, 0)
	chassis.CollisionGroup = "CarBody"
	chassis.RootPriority = 10
	model.PrimaryPart = chassis
	for _, s in spec.solid do
		local p = box(s[1], s[2], origin * CFrame.new(s[3]), model)
		p.Shape = s[4] or Enum.PartType.Block
		p.Massless, p.CollisionGroup = true, "CarBody"
		if s[5] then
			p.CustomPhysicalProperties = PhysicalProperties.new(0.5, s[5], 0)
		end
		weld(chassis, p)
	end

	for _, part in source:GetChildren() do
		if not part:IsA("BasePart") then
			continue
		end
		local mesh = part:Clone()
		mesh.CFrame = origin * part.CFrame
		mesh.Anchored, mesh.CanCollide, mesh.CanTouch, mesh.CollisionGroup, mesh.Massless = false, false, false, "CarBody", true
		mesh.Parent = model
		local hub = if part.Name == "Heli_MainRotor" then spec.hub elseif part.Name == "Heli_TailRotor" then spec.tailHub else nil
		if hub then -- turned about its pivot by every client (ChopperClient)
			mesh.CanQuery = false
			Chopper.joint("Spin", chassis, mesh, origin * CFrame.new(hub))
		elseif not (spec.join and spec.join(chassis, mesh, origin)) then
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
	if spec.hold then -- (once a pilot is in, it is theirs to fly: client/ChopperClient)
		lift.Enabled, upright.Enabled, lift.MaxForce, lift.VectorVelocity = true, true, math.huge, Vector3.zero
		upright.CFrame = origin.Rotation
		local wait: RBXScriptConnection
		wait = model:GetAttributeChangedSignal("Driver"):Connect(function()
			if (model:GetAttribute("Driver") or "") ~= "" then
				wait:Disconnect()
				lift.Enabled, upright.Enabled = false, false
			end
		end)
	end

	local seat = Instance.new("VehicleSeat")
	seat.Name = "DriveSeat"
	seat.Size, seat.CFrame = Vector3.new(1.6, 0.4, 1.6), origin * CFrame.new(spec.pilot)
	seat.Transparency, seat.Massless, seat.CanCollide, seat.CollisionGroup = 1, true, false, "CarBody"
	seat.CanTouch, seat.HeadsUpDisplay = false, false
	seat.Parent = model
	weld(chassis, seat)
	-- Space climbs, it does not get out: not here either (client/ChopperClient has it off only on the pilot's machine,
	-- and now and then the server runs the pilot's Humanoid itself)
	local inside: Humanoid? = nil
	seat:GetPropertyChangedSignal("Occupant"):Connect(function()
		if inside then
			inside:SetStateEnabled(Enum.HumanoidStateType.Jumping, true)
		end
		inside = seat.Occupant
		if inside then
			inside:SetStateEnabled(Enum.HumanoidStateType.Jumping, false)
		end
	end)

	-- beside the cabin, clear of the skids; the right hand door is the passengers'
	local function exit(side: number, z: number): CFrame
		return CFrame.new(side * spec.out, 3.2 - spec.chassis.at.Y, z - spec.chassis.at.Z)
	end
	local seats = {}
	for _, p in spec.passengers do
		table.insert(seats, passenger(model, chassis, origin * CFrame.new(p), exit(if p.X < 0 then -1 else 1, p.Z)))
	end
	local door = Instance.new("Attachment")
	door.Name, door.Position = "PassengerDoor", spec.door * Vector3.new(-1, 1, 1) - spec.chassis.at
	door.Parent = if #seats > 0 then chassis else nil -- (none: no prompt)
	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText, prompt.ObjectText = "Ride along", PoliceCar.KINDS[model.Name].label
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
	return chassis, seat, spec.door, exit(-1, spec.pilot.Z)
end

-- `name` becomes a kind of vehicle: `spec` says what it is made of, `kind` is the rest of its PoliceCar.KINDS entry.
function Chopper.kind(name: string, kind: any, spec: Spec)
	specs[name] = spec
	kind.action, kind.pad, kind.padOnly, kind.build, kind.eject = "Fly", kind.pad or "helipad", true, build, 45
	function kind.preview(): Model -- a still copy for the Arsenal card, origin on the ground
		local source = spec.source()
		local m = if source then source:Clone() else Instance.new("Model")
		m.Name = name
		for _, p in m:GetDescendants() do
			if p:IsA("BasePart") then
				p.Anchored = true
			end
		end
		return m
	end
	PoliceCar.KINDS[name] = kind
end

Chopper.kind("Chopper", { label = "Helicopter", fit = Vector3.new(27, 10.5, 38) }, {
	source = kit, chassis = CABIN,
	solid = {
		{ "Boom", Vector3.new(0.9, 1.4, 15), Vector3.new(0, 6, 11) },
		{ "Skid", SKID, Vector3.new(-3.3, 0.25, -0.4), nil, 1.2 }, { "Skid", SKID, Vector3.new(3.3, 0.25, -0.4), nil, 1.2 },
	},
	hub = Vector3.new(0, 9.286, 0.179), tailHub = Vector3.new(-0.964, 6.179, 17.321), blades = 13.4, -- helicopter.py HUB / TAIL
	pilot = Vector3.new(-1.21, 2.5, -1.2),
	passengers = { Vector3.new(1.21, 2.5, -1.2), Vector3.new(-1.07, 2.5, 1.5), Vector3.new(1.07, 2.5, 1.5) },
	door = Vector3.new(-3.2, 4.5, -0.4), out = 6, ram = { 4, 5 }, armor = 1,
})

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
			if p.Name == "Heli_Outline" then -- (one shell round all of it)
				p:Destroy()
			elseif p:IsA("JointInstance") or p:IsA("WeldConstraint") then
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
				damage(model, power * radius / 9 * specs[model.Name].armor)
				return
			end
		end
	end)
end)

-- The `kind` of helicopter that `player` is flying now, and what its shots pass through: it and who is in it.
function Chopper.flown(player: Player, kind: string): (Model?, { Instance })
	local char = player.Character
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	local seat = hum and hum.Health > 0 and hum.SeatPart
	local model = seat and seat:IsA("VehicleSeat") and seat.Parent :: Model?
	if not (model and model:GetAttribute("Chopper") and model.Name == kind and model.PrimaryPart) or model:GetAttribute("Wrecked") then
		return nil, {}
	end
	local through: { Instance } = { model }
	for _, s in model:GetChildren() do
		local rider = (s:IsA("Seat") or s:IsA("VehicleSeat")) and s.Occupant and s.Occupant.Parent
		if rider then
			table.insert(through, rider)
		end
	end
	return model, through
end

-- a rocket, from the pods in turn, at the point the pilot's sight is on
local fired: { [Model]: number } = setmetatable({} :: any, { __mode = "k" })
local pod: { [Model]: number } = setmetatable({} :: any, { __mode = "k" })
remote.OnServerEvent:Connect(function(player, target)
	local model, through = Chopper.flown(player, "Chopper")
	local now = os.clock()
	if not model or typeof(target) ~= "Vector3" or target ~= target or not Chopper.rocket or now - (fired[model] or 0) < RELOAD - 0.1 then
		return
	end
	local side = -(pod[model] or -1)
	local from = ((model.PrimaryPart :: BasePart).CFrame * CFrame.new(POD * Vector3.new(side, 1, 1) - CABIN.at)).Position
	local to = target - from
	if to.Magnitude < 1 or to.Magnitude > AIM_RANGE then
		return
	end
	fired[model], pod[model] = now, side
	Chopper.rocket(player.Character :: Model, from, to.Unit, through)
end)

type Flight = { v: Vector3, p: Vector3, pilot: string, since: number }
local flights: { [Model]: Flight } = setmetatable({} :: any, { __mode = "k" })
local walls = OverlapParams.new()
walls.FilterType = Enum.RaycastFilterType.Include
local nextAt = 0

local function tick(model: Model, chassis: BasePart, now: number)
	local f = flights[model]
	local v = chassis.AssemblyLinearVelocity / SlowMo.clock.all()
	local who = (model:GetAttribute("Driver") :: string?) or ""
	if not f then
		f = { v = v, p = chassis.Position, pilot = "", since = now }
		flights[model] = f
	end
	-- not a hair moved at speed: the pilot's client went quiet (lag), it did not hit anything; judge it when it is back
	local moved = (chassis.Position - f.p).Magnitude
	f.p = chassis.Position
	if moved < 0.01 and f.v.Magnitude > 20 then
		return
	end
	if f.pilot ~= who then
		f.pilot, f.since = who, now
	end
	local lost = (f.v - v).Magnitude
	f.v = v
	local crash = specs[model.Name].crash
	local hard, smashed = if crash then crash[1] else HARD, if crash then crash[2] else SMASHED
	if lost > hard and now - (blastAt[model] or 0) > BLAST_JOLT then
		damage(model, if lost > smashed then HP else (lost - hard) * 3)
	end
	if model:GetAttribute("Wrecked") or who == "" or now - f.since < SPIN_UP then
		return
	end
	local player = pilot(model)
	local spec = specs[model.Name]
	if spec.blades <= 0 then -- no rotor: only the nose rams
		if Chopper.hit and v.Magnitude > RAM_SPEED then
			Chopper.hit(player, chassis.Position + v.Unit * spec.ram[1], spec.ram[2], v.Magnitude * 0.6, v * 1.2 + Vector3.yAxis * 20)
		end
		return
	end
	local hub = chassis.CFrame * CFrame.new(spec.hub - spec.chassis.at)
	if Chopper.hit then
		local dummies = workspace:FindFirstChild("Dummies")
		for _, d in if dummies then dummies:GetChildren() else {} do
			local torso = d:FindFirstChild("UpperTorso") :: BasePart?
			local at = torso and hub:PointToObjectSpace(torso.Position)
			if torso and at and math.abs(at.Y) < BLADE_BITE and Vector2.new(at.X, at.Z).Magnitude < spec.blades then
				local out = (torso.Position - hub.Position) * Vector3.new(1, 0, 1)
				Chopper.hit(player, torso.Position, 2.5, 60, (if out.Magnitude > 0.1 then out.Unit else hub.LookVector) * 70 + Vector3.yAxis * 25)
			end
		end
		if v.Magnitude > RAM_SPEED then
			Chopper.hit(player, chassis.Position + v.Unit * spec.ram[1], spec.ram[2], v.Magnitude * 0.6, v * 1.2 + Vector3.yAxis * 20)
		end
	end
	-- blades in a wall: it loses bricks, the machine loses Hp
	walls.FilterDescendantsInstances = { workspace:FindFirstChild("Map") :: Instance }
	local r = spec.blades * 0.9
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
