--!strict
-- The mega dozer (assets/megadozer, uploaded as a group model; its install.luau leaves it in ServerStorage.MegaDozer):
-- a kind of server/PoliceCar, so the spawning, the T prompt, the seat and network ownership come from there, and
-- client/Driving with client/MegaDozer drives it. Nothing stops it: its stamina never ends, nothing hurts it, and all
-- that breaks in the room it takes up, and a little ahead of it, is swept away (the loop at the bottom), the dummies
-- and the other vehicles thrown. The driver's client goes through all that meanwhile (client/ClearWay), so it does
-- not even slow down. Only what does not break at all (the hangar, the helipad, the bedrock) is as solid to it.
--
-- Model space: the asset's own, ground at y 0, front toward -Z, 1 stud = 0.28 m.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")

local Map = require(script.Parent.Map)
require(script.Parent.MonsterTruck) -- its collision groups: no tripping over rubble
local PoliceCar = require(script.Parent.PoliceCar)
local SlowTime = require(ReplicatedStorage.SharedLive.SlowTime)

local MegaDozer = {}
MegaDozer.ram = nil :: ((Player?, Vector3, number, Vector3, number) -> ())? -- set by init.server: who, where, radius, way, speed

local box, weld = PoliceCar.parts.box, PoliceCar.parts.weld

-- Calibration knobs.
local MAX_SPEED, BACK_SPEED = 40, 26 -- studs/s
local CHASSIS = { size = Vector3.new(16, 5, 28), y = 5.2, density = 1.2 }
local HULL = { -- what else collides: the hood and the deck, the cab, the blade
	{ "Upper", Vector3.new(14, 7, 28), Vector3.new(0, 11, 2) },
	{ "Cab", Vector3.new(8, 6, 7.6), Vector3.new(0, 17, -1) },
	{ "Blade", Vector3.new(22.6, 9, 4), Vector3.new(0, 6.6, -19.5) },
}
local SEAT = Vector3.new(0, 14.4, 0.2) -- in the cab
-- the physics under it: 5 invisible rollers a side on springs
local ROLLER_R, ROLLER_X, ROLLERS = 2.4, 6.25, { -9, -4.5, 0, 4.5, 9 }
local LIFT, DROP, REST, FREE_LENGTH, STIFFNESS, DAMPING = -0.5, -2.3, 1.5, 2.2, 76000, 6700
-- the room it takes up, in the chassis's space, over what it just rolls over
local ROOM, ROOM_AT = Vector3.new(23.6, 20, 42), Vector3.new(0, 6.6, -2.3)
local AHEAD = 0.35 -- seconds of driving ahead of the blade that it sweeps: the driver's machine is that far ahead of ours
local TICK = 0.1 -- seconds between sweeps
local RAM_TICK = 0.25 -- and between its blows at what is alive
local FRONT, FRONT_R = 20, 12 -- studs from its middle to the blade, and the ball round it that is rammed
local SIDE_R = 11 -- round its middle: what the tracks and the turning tail meet
local BOOT = 0.6 -- seconds a vehicle it has hit flies on its own, whoever was driving it

type State = { seat: VehicleSeat, blow: number, rammed: number }
local dozers: { [Model]: State } = {}
local booted: { [Instance]: number } = setmetatable({} :: any, { __mode = "k" })

local function build(model: Model, _spec, origin: CFrame): (BasePart, VehicleSeat, Vector3, CFrame)
	local source = ServerStorage:FindFirstChild("MegaDozer")
	assert(source, "ServerStorage.MegaDozer is missing (assets/megadozer/install.luau)")
	local function body(name: string, size: Vector3, at: Vector3): Part
		local p = box(name, size, origin * CFrame.new(at), model)
		p.CollisionGroup, p.Massless = "TruckBody", name ~= "Chassis"
		p.CustomPhysicalProperties = PhysicalProperties.new(CHASSIS.density, 0.1, 0.1)
		return p
	end
	local chassis = body("Chassis", CHASSIS.size, Vector3.new(0, CHASSIS.y, 0))
	chassis.RootPriority = 10
	model.PrimaryPart = chassis
	for _, h in HULL do
		weld(chassis, body(h[1] :: any, h[2] :: any, h[3] :: any))
	end

	for _, part in source:GetChildren() do -- the meshes only show
		local mesh = part:Clone() :: BasePart
		mesh.CFrame = origin * mesh.CFrame
		mesh.Anchored, mesh.CollisionGroup = false, "TruckBody"
		mesh.Parent = model
		if mesh.Name == "Wheel" then
			local spin = Instance.new("Weld") -- (a Motor6D the seat would drive: server/Tank)
			spin.Name = "Spin"
			spin.Part0, spin.Part1 = chassis, mesh
			spin.C0, spin.C1 = chassis.CFrame:ToObjectSpace(mesh:GetPivot()), mesh.CFrame:ToObjectSpace(mesh:GetPivot())
			spin:SetAttribute("Base", spin.C0)
			spin.Parent = mesh
		else
			weld(chassis, mesh)
		end
	end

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
			roller.CustomPhysicalProperties = PhysicalProperties.new(1.5, 0.25, 0, 100, 1)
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
			cyl.MotorMaxTorque, cyl.AngularVelocity = 3e6, 0 -- parked: brakes on
			cyl.Parent = roller
			local spring = Instance.new("SpringConstraint")
			spring.Attachment0, spring.Attachment1 = hub, axle
			spring.Stiffness, spring.Damping, spring.FreeLength = STIFFNESS, DAMPING, FREE_LENGTH
			spring.Parent = roller
		end
	end

	local seat = Instance.new("VehicleSeat")
	seat.Name = "DriveSeat"
	seat.Size = Vector3.new(1.6, 0.4, 1.6)
	seat.CFrame = origin * CFrame.new(SEAT)
	seat.Transparency, seat.Massless, seat.CanCollide, seat.CollisionGroup = 1, true, false, "TruckBody"
	seat.CanTouch, seat.MaxSpeed, seat.HeadsUpDisplay = false, MAX_SPEED, false
	seat.Parent = model
	weld(chassis, seat)

	model:SetAttribute("Tracks", true) -- client/MegaDozer moves it
	model:SetAttribute("MaxSpeed", MAX_SPEED)
	model:SetAttribute("BackSpeed", BACK_SPEED)
	model:SetAttribute("CameraDist", 62)
	model:SetAttribute("Stamina", 100)
	model:SetAttribute("Endless", true) -- its stamina is never used up
	model:SetAttribute("CrashAt", 1e9) -- it goes through what it hits (below)
	dozers[model] = { seat = seat, blow = 0, rammed = 0 }
	model.Destroying:Connect(function()
		dozers[model] = nil
	end)
	-- the prompt in its middle, reached from anywhere round it; out on the ground beside the left track
	return chassis, seat, Vector3.new(0, 5, 0), CFrame.new(-14, 3 - CHASSIS.y, 0)
end

PoliceCar.KINDS.MegaDozer = {
	label = "Mega dozer", pad = "hangar", reach = 24, fit = Vector3.new(23, 12, 41), build = build,
	preview = function(): Model -- a still copy for the Arsenal card, origin on the ground
		local source = ServerStorage:FindFirstChild("MegaDozer")
		local m = if source then source:Clone() else Instance.new("Model")
		for _, p in m:GetChildren() do
			if p:IsA("BasePart") and p.Transparency == 1 then
				p:Destroy() -- the belts' other phases
			end
		end
		return m
	end,
} :: any

-- A vehicle in its way flies off, and breaks if it can. Whoever drives it has it back a moment later.
local function boot(car: Model, dir: Vector3, speed: number)
	local body = car.PrimaryPart
	if not body or os.clock() < (booted[car] or 0) or not body:CanSetNetworkOwnership() then
		return
	end
	booted[car] = os.clock() + BOOT
	body:SetNetworkOwner(nil)
	body.AssemblyLinearVelocity = dir * (speed * 1.3 + 20) + Vector3.new(0, 30, 0)
	body.AssemblyAngularVelocity = Random.new():NextUnitVector() * 3
	Map.blast(body.Position, 6, 60, nil, true)
	task.delay(BOOT, function()
		local driver = Players:FindFirstChild((car:GetAttribute("Driver") :: string?) or "") :: Player?
		if body:IsDescendantOf(workspace) and body:CanSetNetworkOwnership() then
			if driver then
				body:SetNetworkOwner(driver)
			else
				body:SetNetworkOwnershipAuto()
			end
		end
	end)
end

RunService.Heartbeat:Connect(function()
	local now, k = os.clock(), SlowTime.all()
	for model, t in table.clone(dozers) do
		local chassis = model.PrimaryPart
		local driver = t.seat.Occupant and Players:GetPlayerFromCharacter(t.seat.Occupant.Parent)
		if not (chassis and driver and model:IsDescendantOf(workspace)) or now < t.blow then
			continue
		end
		local cf = chassis.CFrame
		local look = cf.LookVector
		local speed = chassis.AssemblyLinearVelocity:Dot(look) / k
		local throttle, steer = t.seat.ThrottleFloat, t.seat.SteerFloat
		if math.abs(speed) < 2 and throttle == 0 and steer == 0 then
			continue
		end
		t.blow = now + TICK / k
		local way = if math.abs(speed) < 2 then math.sign(throttle) else math.sign(speed)
		local pace = math.max(math.abs(speed), 10)
		local dir = look * way
		local far = if way ~= 0 then pace * AHEAD + 2 else 0
		local room = cf * CFrame.new(ROOM_AT - Vector3.new(0, 0, way * far / 2))
		local size = ROOM + Vector3.new(0, 0, far)
		Map.sweep(room, size, dir * (pace + 20))
		for _, car in CollectionService:GetTagged("Car") do
			local body = car ~= model and not dozers[car :: Model] and car:IsDescendantOf(workspace) and (car :: Model).PrimaryPart
			local at = body and room:PointToObjectSpace(body.Position)
			if at and math.abs(at.X) < size.X / 2 + 3 and math.abs(at.Y) < size.Y / 2 + 4 and math.abs(at.Z) < size.Z / 2 + 4 then
				boot(car :: Model, dir, pace)
			end
		end
		if MegaDozer.ram and now > t.rammed then
			t.rammed = now + RAM_TICK / k
			MegaDozer.ram(driver, cf.Position + dir * FRONT, FRONT_R, dir, pace)
			MegaDozer.ram(driver, cf.Position, SIDE_R, dir, pace)
		end
	end
end)

return MegaDozer
