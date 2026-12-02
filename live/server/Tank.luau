--!strict
-- The tank, a K2PL (assets/k2pl, uploaded as a group model; its install.luau leaves it in ServerStorage.K2PL): a
-- kind of server/PoliceCar, so the spawning, the T prompt, the seat and network ownership come from there.
-- The driver's client drives it and aims (client/TankClient); here the server keeps the turret honest (turn
-- rates, elevation limits), fires the gun, runs dummies over, goes through walls like the monster truck, and
-- takes the "Hp" that blasts cost it (armour: a quarter of what they do to a helicopter). At 0 it blows up:
-- the turret shoots up tumbling, the wheels and tracks come off, the hull burns, the driver flies out.
--
-- Model space: the asset's own, ground at y 0, front toward -Z, 1 stud = 0.28 m. The turret turns on a joint
-- "Yaw" round TURRET, the gun on "Pitch" round GUN (the trunnions), the barrel hangs on "Mount" so that clients
-- can kick it back, the roof gun's "RcwsYaw" and "RcwsPitch" and the wheels' "Spin" are clients' too. The joints
-- are plain Welds moved by their C0: a VehicleSeat drives every Motor (and Motor6D) in its assembly when
-- steering, and that tore the tank apart (NaN) on the first A/D.

local CollectionService = game:GetService("CollectionService")
local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")

local Map = require(script.Parent.Map)
local MonsterTruck = require(script.Parent.MonsterTruck)
local PoliceCar = require(script.Parent.PoliceCar)
local SlowMo = require(script.Parent.SlowMo)
local Sfx = require(ReplicatedStorage.SharedLive.Sfx)
local SlowTime = require(ReplicatedStorage.SharedLive.SlowTime)

local Tank = {}

local box, weld = PoliceCar.parts.box, PoliceCar.parts.weld

local TURRET = Vector3.new(0, 5.786, -0.714) -- the model's pivots (assets/k2pl/pivots.json)
local GUN = Vector3.new(0, 7.071, -5.179)
local MUZZLE = 19.8 -- studs from the trunnions to the muzzle along the gun
-- what collides: the hull, its upper part (longer: the chassis stays clear of what the front rollers climb), the turret
local CHASSIS = { size = Vector3.new(11.8, 2.6, 23), y = 3.6, density = 1.7 }
local UPPER = { size = Vector3.new(12.4, 1.6, 25.6), y = 5.3 }
local TOP = { size = Vector3.new(9, 3, 10), at = Vector3.new(0, 7.8, -0.714) }
-- the physics under it: 5 invisible rollers a side on springs
local ROLLER_R, ROLLER_X, ROLLERS = 1.9, 4.7, { -8.4, -4.2, 0, 4.2, 8.4 }
local LIFT, DROP, REST, FREE_LENGTH, STIFFNESS, DAMPING = -0.5, -2.3, 1.5, 2.2, 33900, 3000
local REACH, SIDE = 13.2, 6.4 -- studs from its middle to its nose and its tail, and to its sides

-- Gameplay numbers (the client reads them off the model's attributes). Calibration knobs.
local STATS = {
	MaxSpeed = 42, -- studs/s
	BackSpeed = 22,
	YawRate = 100, -- turret, degrees/s
	PitchRate = 60,
	PitchMin = -8, -- gun elevation, degrees
	PitchMax = 18,
	Reload = 1.5, -- seconds
	Muzzle = MUZZLE,
}
local SHELL_SPEED = 420 -- studs/s, dead straight
local SHELL_LIFE = 2.5 -- seconds a shell flies before it bursts in the air
local BEND = math.cos(math.rad(14)) -- a shell goes at what the sight is on, if the gun points this near it
local AIM_RANGE = 1200 -- studs: a point aimed at farther off than this is not the client's
local BLAST_SCALE = 1.5 -- of a grenade's (explode)
local HP = 100
local ARMOR = 0.25 -- share of a blast that gets through (another tank's shell: a quarter of its Hp)
local CHIP = 1.5 -- Hp: what would do less (bullets) does nothing
local RAM_SPEED = 6 -- studs/s from which it bowls dummies over
local WALL_SPEED = 4 -- and from which it breaks what is in its way, slower only with the throttle down
local TICK = 0.1 -- seconds between its blows at the wall ahead
local HELD_UP, HELD_RATE = 0.25, 0.65 -- after these seconds of turning slower than this (rad/s) it knocks down what the nose and the tail are against
local CHARRED = Color3.fromRGB(38, 36, 35)

type State = { yaw: number, pitch: number, wantYaw: number, wantPitch: number, fired: number, rammed: number, blow: number, turning: number,
	seat: VehicleSeat, gun: BasePart, yawM: Weld, pitchM: Weld }
local tanks: { [Model]: State } = {}
local shelling: Model? = nil -- whose shell is bursting right now: its own do not hurt it
local remote = Instance.new("RemoteEvent")
remote.Name = "TankControl"
remote.Parent = ReplicatedStorage

-- set by init.server: explode(position, sound, scale), ram(player, position, direction, speed)
Tank.explode = nil :: ((Vector3, string, number?) -> ())?
Tank.ram = nil :: ((Player?, Vector3, Vector3, number) -> ())?
Tank.act = nil :: ((Player?) -> ())? -- Wanted.act(player, "Tank") for this thread

local function joint(name: string, a: BasePart, b: BasePart, pivot: CFrame): Weld
	local m = Instance.new("Weld")
	m.Name = name
	m.Part0, m.Part1 = a, b
	m.C0, m.C1 = a.CFrame:ToObjectSpace(pivot), b.CFrame:ToObjectSpace(pivot)
	m:SetAttribute("Base", m.C0)
	m.Parent = b
	return m
end

local function build(model: Model, _spec, origin: CFrame): (BasePart, VehicleSeat, Vector3, CFrame)
	local source = ServerStorage:FindFirstChild("K2PL")
	assert(source, "ServerStorage.K2PL is missing (assets/k2pl/install.luau)")
	local function body(name: string, size: Vector3, at: Vector3): Part
		local p = box(name, size, origin * CFrame.new(at), model)
		p.CollisionGroup, p.Massless = "TruckBody", name ~= "Chassis" -- it does not trip over the rubble it makes
		return p
	end
	local chassis = body("Chassis", CHASSIS.size, Vector3.new(0, CHASSIS.y, 0))
	chassis.CustomPhysicalProperties = PhysicalProperties.new(CHASSIS.density, 0.3, 0.1)
	chassis.RootPriority = 10
	model.PrimaryPart = chassis
	weld(chassis, body("Upper", UPPER.size, Vector3.new(0, UPPER.y, 0)))
	local ring = body("Turret", TOP.size, TOP.at)
	local yawM = joint("Yaw", chassis, ring, origin * CFrame.new(TURRET))
	local gun = body("Gun", Vector3.one, GUN)
	gun.CanCollide, gun.CanQuery, gun.CanTouch = false, false, false
	local pitchM = joint("Pitch", ring, gun, origin * CFrame.new(GUN))

	-- the meshes only show
	local meshes: { [string]: BasePart } = {}
	for _, part in source:GetChildren() do
		local mesh = part:Clone() :: BasePart
		mesh.CFrame = origin * mesh.CFrame
		mesh.Anchored, mesh.CollisionGroup = false, "TruckBody"
		mesh.Parent = model
		if mesh.Name == "Wheel" then
			joint("Spin", chassis, mesh, mesh:GetPivot())
		else
			meshes[mesh.Name] = mesh
		end
	end
	local barrel, base, weapon = meshes.K2PL_MainGun, meshes.K2PL_RCWS_Base, meshes.K2PL_RCWS_Weapon
	joint("Mount", gun, barrel, gun.CFrame)
	joint("RcwsYaw", ring, base, base:GetPivot())
	joint("RcwsPitch", base, weapon, weapon:GetPivot())
	local on: { [string]: BasePart } = {
		K2PL_Gun_Outline = barrel, K2PL_Lights_Optics_RCWS = weapon,
		K2PL_Turret = ring, K2PL_Turret_Outline = ring, K2PL_TurretRoof = ring, K2PL_RackNet = ring, K2PL_Lights_Optics_Turret = ring,
	}
	for name, mesh in meshes do
		if mesh ~= barrel and mesh ~= base and mesh ~= weapon then
			weld(on[name] or chassis, mesh)
		end
	end

	-- the rollers it rides on (invisible; the server's copy brakes them, the driver's client frees them)
	local slide = CFrame.fromMatrix(Vector3.zero, Vector3.yAxis, Vector3.xAxis)
	for side = -1, 1, 2 do
		for _, z in ROLLERS do
			local at = Vector3.new(side * ROLLER_X, ROLLER_R, z)
			local hub = Instance.new("Attachment")
			hub.Name = "Hub"
			hub.CFrame = chassis.CFrame:ToObjectSpace(origin * CFrame.new(at + Vector3.new(0, REST, 0))) * slide
			hub.Parent = chassis
			local roller = box("Roller", Vector3.new(2, ROLLER_R * 2, ROLLER_R * 2), origin * CFrame.new(at), model)
			roller.Shape = Enum.PartType.Cylinder
			roller.CustomPhysicalProperties = PhysicalProperties.new(1, 0.25, 0, 100, 1)
			roller.CollisionGroup = "TruckWheel"
			local axle = Instance.new("Attachment")
			axle.Name = "Axle"
			axle.Parent = roller
			local cyl = Instance.new("CylindricalConstraint")
			cyl.Name = "Suspension"
			cyl.Attachment0, cyl.Attachment1 = hub, axle
			cyl.InclinationAngle = 90
			cyl.LimitsEnabled, cyl.UpperLimit, cyl.LowerLimit = true, LIFT, DROP
			cyl.AngularActuatorType = Enum.ActuatorType.Motor
			cyl.MotorMaxTorque, cyl.AngularVelocity = 1e6, 0 -- parked: brakes on
			cyl.Parent = roller
			local spring = Instance.new("SpringConstraint")
			spring.Attachment0, spring.Attachment1 = hub, axle
			spring.Stiffness, spring.Damping, spring.FreeLength = STIFFNESS, DAMPING, FREE_LENGTH
			spring.Parent = roller
		end
	end

	local smoke = Instance.new("Smoke") -- shot up: it trails smoke
	smoke.Color, smoke.Size, smoke.RiseVelocity, smoke.Opacity, smoke.Enabled = Color3.fromRGB(60, 60, 62), 2, 6, 0.15, false
	smoke.Parent = ring

	-- the driver sits low in the hull, out of sight
	local seat = Instance.new("VehicleSeat")
	seat.Name = "DriveSeat"
	seat.Size = Vector3.new(1.6, 0.4, 1.6)
	seat.CFrame = origin * CFrame.new(0, 2, -1)
	seat.Transparency, seat.Massless, seat.CanCollide, seat.CollisionGroup = 1, true, false, "TruckBody"
	seat.CanTouch, seat.MaxSpeed, seat.HeadsUpDisplay = false, STATS.MaxSpeed, false
	seat.Parent = model
	weld(chassis, seat)

	model:SetAttribute("Tank", true) -- client/TankClient's, not client/Driving's
	model:SetAttribute("Hp", HP)
	model:SetAttribute("CrashAt", 1e9) -- it goes through what it hits (below)
	for k, v in STATS do
		model:SetAttribute(k, v)
	end
	tanks[model] = { yaw = 0, pitch = 0, wantYaw = 0, wantPitch = 0, fired = 0, rammed = 0, blow = 0, turning = 0, seat = seat, gun = gun, yawM = yawM, pitchM = pitchM }
	model.Destroying:Connect(function()
		tanks[model] = nil
	end)
	-- the prompt in its middle, reached from anywhere round it; out on the ground beside the left track
	local out = CFrame.new(-8.8, 3 - CHASSIS.y, -1)
	model:SetAttribute("Out", out.Position) -- of a wreck the driver's client gets out itself
	return chassis, seat, Vector3.new(0, 5, 0), out
end

PoliceCar.KINDS.Tank = {
	label = "Tank", pad = "hangar", reach = 17.5, fit = Vector3.new(13.2, 9, 28), build = build, eject = 90,
	preview = function(): Model -- a still copy for the Arsenal card, origin on the ground
		local source = ServerStorage:FindFirstChild("K2PL")
		local m = if source then source:Clone() else Instance.new("Model")
		m.Name = "Tank"
		for _, p in m:GetChildren() do
			if p:IsA("BasePart") and p.Transparency == 1 then
				p:Destroy() -- the tracks' other phases
			end
		end
		return m
	end,
} :: any

-- What is left of it lies about for a while: nothing here is the "Tank" any more.
local function fallApart(model: Model, who: Player?)
	local chassis, ring = model.PrimaryPart :: BasePart, model:FindFirstChild("Turret") :: BasePart
	local cf = chassis.CFrame
	local loose: { BasePart } = {}
	local function throw(p: BasePart, velocity: Vector3, spin: Vector3)
		p.Massless, p.CanCollide = false, true
		p.AssemblyLinearVelocity, p.AssemblyAngularVelocity = velocity, spin
		table.insert(loose, p)
	end
	for _, p in model:GetChildren() do
		if p.Name == "Roller" or p.Name == "K2PL_SlatArmor" or p.Name == "K2PL_RackNet" or (p:IsA("MeshPart") and p.Transparency == 1) then
			p:Destroy()
		elseif p:IsA("MeshPart") then
			local side = if cf:PointToObjectSpace(p.Position).X < 0 then -1 else 1
			if p.Name == "Wheel" then
				(p:FindFirstChild("Spin") :: Instance):Destroy()
				throw(p, cf.RightVector * side * math.random(20, 45) + Vector3.new(0, math.random(20, 50), 0), cf.LookVector * -side * math.random(2, 9))
			elseif p.Name:match("^K2PL_Track_") then
				p:BreakJoints()
				throw(p, cf.RightVector * side * 18 + Vector3.new(0, 12, 0), cf.LookVector * -side * 2)
			elseif p.TextureID ~= "" then
				p.TextureID, p.Color = "", CHARRED
			end
		end
	end
	(ring:FindFirstChild("Yaw") :: Instance):Destroy()
	throw(ring, chassis.AssemblyLinearVelocity * 0.5 + Vector3.new(math.random(-10, 10), 85, math.random(-10, 10)),
		Vector3.new(math.random(-6, 6), math.random(-8, 8), math.random(-6, 6)))
	local fire = Instance.new("Fire")
	fire.Size, fire.Heat = 14, 12
	fire.Parent = chassis
	if chassis:CanSetNetworkOwnership() then
		chassis:SetNetworkOwner(nil)
	end
	for _, p in loose do
		if p:CanSetNetworkOwnership() then
			p:SetNetworkOwner(nil)
		end
		SlowMo.thrown(p)
	end
	Debris:AddItem(model, PoliceCar.parts.LOOSE_LIFE + 4)
	if Tank.act then
		Tank.act(who)
	end
	if Tank.explode then
		Tank.explode(cf.Position, Sfx.RPG_BOOM, 1.2)
	end
end

local function damage(model: Model, amount: number)
	local hp = ((model:GetAttribute("Hp") :: number?) or 0) - amount
	model:SetAttribute("Hp", math.max(hp, 0));
	((model:FindFirstChild("Turret") :: Instance):FindFirstChildOfClass("Smoke") :: Smoke).Enabled = hp < HP * 0.4
	if hp > 0 then
		return
	end
	local who = Players:FindFirstChild((model:GetAttribute("Driver") :: string?) or "") :: Player?
	model:SetAttribute("Wrecked", true)
	tanks[model] = nil
	for _, d in model:GetDescendants() do
		if d.Name == "SeatWeld" then
			d:Destroy() -- the Occupant handler throws the driver out (eject)
		elseif d:IsA("ProximityPrompt") then
			d.Enabled = false
		end
	end
	task.defer(fallApart, model, who) -- once the driver is clear of it
end

table.insert(Map.blasted, function(position: Vector3, radius: number, power: number)
	local amount = power * radius / 9 * ARMOR
	if amount < CHIP or MonsterTruck.ploughing then
		return
	end
	for model in table.clone(tanks) do
		for _, name in if model ~= shelling then { "Chassis", "Upper", "Turret" } else {} do
			local part = model:FindFirstChild(name) :: BasePart
			local at, h = part.CFrame:PointToObjectSpace(position), part.Size / 2
			local near = Vector3.new(math.clamp(at.X, -h.X, h.X), math.clamp(at.Y, -h.Y, h.Y), math.clamp(at.Z, -h.Z, h.Z))
			if (at - near).Magnitude <= radius then
				damage(model, amount)
				break
			end
		end
	end
end)

-- A shell, from the muzzle at `target` (along the gun when that does not point near it): flown by hand, raycast
-- every step so it never tunnels, a big blast where it lands.
local function fire(model: Model, t: State, player: Player, target: Vector3)
	t.fired = os.clock()
	local muzzle = t.gun.CFrame * CFrame.new(0, 0, -MUZZLE)
	local to = target - muzzle.Position
	local velocity = (if to.Magnitude > 1 and to.Unit:Dot(muzzle.LookVector) > BEND then to.Unit else muzzle.LookVector) * SHELL_SPEED
	remote:FireAllClients("fired", model)
	Sfx.play({ Sfx.RPG_BOOM, 0.55, 1 }, muzzle.Position)
	Sfx.play({ Sfx.SNIPER_SHOT, 0.5, 1 }, muzzle.Position)
	local params = RaycastParams.new()
	params.FilterDescendantsInstances = { model, player.Character :: Instance }
	task.spawn(function()
		if Tank.act then
			Tank.act(player) -- whatever the blast does is on the gunner (Wanted)
		end
		local position = t.gun.Position
		local hit = workspace:Raycast(position, muzzle.Position - position, params) -- the barrel may poke through a wall
		position = if hit then hit.Position else muzzle.Position
		if not hit then
			local shell = Instance.new("Part")
			shell.Name = "Shell"
			shell.Size = Vector3.new(0.7, 0.7, 2.4)
			shell.Color, shell.Material = Color3.fromRGB(255, 214, 120), Enum.Material.Neon
			shell.Anchored, shell.CanCollide, shell.CanQuery, shell.CanTouch, shell.CastShadow = true, false, false, false, false
			local a0, a1 = Instance.new("Attachment"), Instance.new("Attachment")
			a0.Position, a1.Position = Vector3.new(0.35, 0, 1), Vector3.new(-0.35, 0, 1)
			a0.Parent, a1.Parent = shell, shell
			local trail = Instance.new("Trail")
			trail.Attachment0, trail.Attachment1 = a0, a1
			trail.Lifetime, trail.LightEmission, trail.FaceCamera = 0.3, 0.8, true
			trail.Color = ColorSequence.new(Color3.fromRGB(255, 220, 140), Color3.fromRGB(255, 120, 40))
			trail.Transparency = NumberSequence.new(0.1, 1)
			trail.WidthScale = NumberSequence.new(1, 0.3)
			trail.Parent = shell
			shell.CFrame = CFrame.lookAt(position, position + velocity)
			shell.Parent = workspace
			local age = 0
			while age < SHELL_LIFE do
				local dt = RunService.Heartbeat:Wait() * SlowTime.all()
				age += dt
				local step = velocity * dt
				hit = workspace:Raycast(position, step, params)
				if hit then
					position = hit.Position - step.Unit * 0.3
					break
				end
				position += step
				shell.CFrame = CFrame.lookAt(position, position + velocity)
			end
			shell:Destroy()
		end
		if Tank.explode then
			shelling = model
			Tank.explode(position, Sfx.RPG_BOOM, BLAST_SCALE)
			shelling = nil
		end
	end)
end

-- "aim": the turret's yaw and the gun's elevation asked for; "fire": the point the driver's sight is on
remote.OnServerEvent:Connect(function(player, action, a, b)
	local char = player.Character
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	local seat = hum and hum.Health > 0 and hum.SeatPart
	local model = seat and seat:IsA("VehicleSeat") and seat.Parent :: Model?
	local t = model and tanks[model]
	if not (model and t) then
		return
	end
	if action == "aim" and typeof(a) == "number" and typeof(b) == "number" and math.abs(a) < 10 and math.abs(b) < 10 then -- (not NaN either)
		t.wantYaw = a
		t.wantPitch = math.clamp(b, math.rad(STATS.PitchMin), math.rad(STATS.PitchMax))
		model:SetAttribute("AimYaw", a) -- the roof gun follows the sight at once (client/TankClient)
		model:SetAttribute("AimPitch", b)
	elseif action == "fire" and typeof(a) == "Vector3" and (a - t.gun.Position).Magnitude < AIM_RANGE and os.clock() - t.fired >= STATS.Reload - 0.15 then
		fire(model, t, player, a)
	end
end)

-- Every frame: the turret and gun turn toward what the driver asked at their rates (so a cheat can neither snap
-- them round nor point the gun out of its range; the joints replicate). A tank going along bowls over the
-- dummies in front of it and breaks the walls.
RunService.Heartbeat:Connect(function(dt)
	local now, k = os.clock(), SlowTime.all()
	dt *= k
	for model, t in table.clone(tanks) do
		local turn = (t.wantYaw - t.yaw + math.pi) % (2 * math.pi) - math.pi
		local yr, pr = math.rad(STATS.YawRate) * dt, math.rad(STATS.PitchRate) * dt
		t.yaw = (t.yaw + math.clamp(turn, -yr, yr)) % (2 * math.pi)
		t.pitch += math.clamp(t.wantPitch - t.pitch, -pr, pr)
		t.yawM.C0 = (t.yawM:GetAttribute("Base") :: CFrame) * CFrame.Angles(0, t.yaw, 0)
		t.pitchM.C0 = (t.pitchM:GetAttribute("Base") :: CFrame) * CFrame.Angles(t.pitch, 0, 0)
		local chassis = model.PrimaryPart
		local driver = t.seat.Occupant and Players:GetPlayerFromCharacter(t.seat.Occupant.Parent)
		if not (chassis and driver and model.Parent) then
			continue
		end
		local look = chassis.CFrame.LookVector
		local speed = chassis.AssemblyLinearVelocity:Dot(look) / k
		local throttle = t.seat.ThrottleFloat
		-- held up (a wall, a bench under a track) it goes for what is in the way of the pedal
		local dir = look * (if math.abs(speed) < WALL_SPEED and throttle ~= 0 then math.sign(throttle) else math.sign(speed))
		if math.abs(speed) > RAM_SPEED and Tank.ram and now > t.rammed then
			t.rammed = now + 0.25 / k
			Tank.ram(driver, chassis.Position + dir * REACH - chassis.CFrame.UpVector, dir, math.abs(speed))
		end
		if now > t.blow and (math.abs(speed) > WALL_SPEED or throttle ~= 0) then
			t.blow = now + TICK / k
			MonsterTruck.plough(model, dir, math.abs(speed) * 1.6, REACH, 2.3) -- looks farther ahead than the truck: nothing bounces it over what is left
		end
		local steer = t.seat.SteerFloat
		if steer == 0 or math.abs(chassis.AssemblyAngularVelocity.Y) / k > HELD_RATE * math.abs(steer) then
			t.turning = now
		elseif now - t.turning > HELD_UP / k then
			t.turning = now
			local right = chassis.CFrame.RightVector * math.sign(steer)
			MonsterTruck.plough(model, right, 0, SIDE, 2.3, chassis.Position + look * 8)
			MonsterTruck.plough(model, -right, 0, SIDE, 2.3, chassis.Position - look * 8)
		end
	end
end)

-- a tank leaving takes its state
CollectionService:GetInstanceRemovedSignal("Car"):Connect(function(car)
	tanks[car :: Model] = nil
end)

return Tank
