--!strict
-- The monster truck (assets/monstertruck, uploaded as a group model): a kind of server/PoliceCar, so the
-- spawning, the T prompt, the seat, network ownership and the crash blast all come from there, and
-- client/Driving drives it (all four sprung wheels pull, the front ones steer). It runs dummies over and
-- goes through walls: at speed whatever is ahead of the bumper is smashed before it gets there (the
-- loop at the bottom), and client/Driving keeps its speed through it. That takes "Stamina", which comes back
-- by itself; at 0 it is "Stalled": it stops and breaks nothing until it is full again. It does not break.
--
-- Model space: the asset's own, ground at y 0, front toward -Z, 1 stud = 0.28 m.

local CollectionService = game:GetService("CollectionService")
local InsertService = game:GetService("InsertService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local Map = require(script.Parent.Map)
local PoliceCar = require(script.Parent.PoliceCar)
local SlowMo = require(script.Parent.SlowMo)

local MonsterTruck = {}

local box, weld = PoliceCar.parts.box, PoliceCar.parts.weld

-- Calibration knobs.
local ASSET = 122498102032494
local CHASSIS = { size = Vector3.new(5.6, 2.4, 15), y = 4.8 }
local CABIN = { size = Vector3.new(9, 4.6, 18), at = Vector3.new(0, 8.9, -0.3) }
local RADIUS, WIDTH = 2.95, 3.6
local UPPER, LOWER, FREE_LENGTH, STIFFNESS, DAMPING = -0.6, -2.4, 3.1, 4600, 300 -- as PoliceCar's: resting at 1.5
local REST_DROP = 1.5
local MAX_SPEED, TORQUE = 70, 9000
local RAM_SPEED = 14 -- studs/s from which it bowls things over
local WALL_SPEED = 8 -- and knocks the wall ahead down
local STAMINA = 100
local PIECE_COST, BLAST_COST = 0.3, 10 -- stamina for a piece knocked out, and at most for one blow
local REGEN, RECOVER = 10, 25 -- stamina a second: driving on, and stalled
local TICK = 0.1 -- seconds between blows
local AHEAD = 0.3 -- seconds of driving ahead of the bumper that it breaks
local BLAST_RADIUS = 10.5 -- the truck's cross section (13.2 x 11) fits in it
local REACH = 9.5 -- studs from its middle to the bumper
local WHEELS = { Truck_Wheel_FL = true, Truck_Wheel_FR = true, Truck_Wheel_RL = true, Truck_Wheel_RR = true }

-- as the cars' groups (PoliceCar), but it does not trip over the rubble it makes
PoliceCar.parts.groups()
for _, g in { "TruckBody", "TruckWheel" } do
	workspace:RegisterCollisionGroup(g)
	for _, with in { "TruckWheel", "CarWheel", "CarDriver", "Debris" } do
		if workspace:IsCollisionGroupRegistered(with) then
			workspace:CollisionGroupSetCollidable(g, with, false)
		end
	end
end
workspace:CollisionGroupSetCollidable("TruckWheel", "CarBody", false)
workspace:CollisionGroupSetCollidable("TruckBody", "TruckWheel", false)

MonsterTruck.ram = nil :: ((Player?, Vector3, Vector3, number) -> ())? -- set by init.server
MonsterTruck.ploughing = false

local template: Model? = nil
local function kit(): Model?
	if not template then
		local ok, res = pcall(InsertService.LoadAsset, InsertService, ASSET)
		local body = ok and (res :: Model):FindFirstChild("Truck_Body", true)
		if body then
			template = body.Parent :: Model
		else
			warn("monster truck asset", ASSET, res)
		end
	end
	return template
end
task.spawn(kit)

local function build(model: Model, _spec, origin: CFrame): (BasePart, VehicleSeat, Vector3, CFrame)
	local source = kit()
	assert(source, "monster truck asset not loaded")
	local chassis = box("Chassis", CHASSIS.size, origin * CFrame.new(0, CHASSIS.y, 0), model)
	chassis.CustomPhysicalProperties = PhysicalProperties.new(0.7, 0.3, 0.3)
	chassis.CollisionGroup = "TruckBody"
	chassis.RootPriority = 10
	model.PrimaryPart = chassis
	local cabin = box("Cabin", CABIN.size, origin * CFrame.new(CABIN.at), model)
	cabin.Massless, cabin.CollisionGroup = true, "TruckBody"
	weld(chassis, cabin)

	local function dress(mesh: BasePart, to: BasePart)
		mesh.CFrame = origin * mesh.CFrame
		mesh.Anchored, mesh.CanCollide, mesh.CanTouch, mesh.CollisionGroup, mesh.Massless = false, false, false, "TruckBody", true
		if mesh.Name:match("^Truck_Lights") then
			mesh.Material = Enum.Material.Neon
		end
		mesh.Parent = model
		weld(to, mesh)
	end

	local seat = Instance.new("VehicleSeat")
	seat.Name = "DriveSeat"
	seat.Size = Vector3.new(1.6, 0.4, 1.6)
	seat.CFrame = origin * CFrame.new(0, 6.5, 0)
	seat.Transparency, seat.Massless, seat.CanCollide, seat.CollisionGroup = 1, true, false, "TruckBody"
	seat.MaxSpeed, seat.Torque, seat.HeadsUpDisplay = MAX_SPEED, TORQUE, false
	seat.Parent = model
	weld(chassis, seat)

	-- the hub / axle attachments as in PoliceCar.carBody: hub X up (the slide), axle X along the wheel
	local slide = CFrame.fromMatrix(Vector3.zero, Vector3.yAxis, Vector3.xAxis)
	for _, part in source:GetChildren() do
		if not part:IsA("BasePart") then
			continue
		end
		local mesh = part:Clone()
		if not WHEELS[part.Name] then
			dress(mesh, chassis) -- ponytail: the axles ride with the frame, not with the wheels' travel
			continue
		end
		local at = part.Position
		local front = at.Z < 0
		local hub = Instance.new("Attachment")
		hub.Name = "Hub" .. part.Name
		hub.CFrame = chassis.CFrame:ToObjectSpace(origin * CFrame.new(at + Vector3.new(0, REST_DROP, 0))) * slide
		hub:SetAttribute("BaseCFrame", hub.CFrame)
		hub.Parent = chassis
		local wheel = box("Wheel" .. part.Name, Vector3.new(WIDTH, RADIUS * 2, RADIUS * 2), origin * CFrame.new(at), model)
		wheel.Shape = Enum.PartType.Cylinder
		wheel.CustomPhysicalProperties = PhysicalProperties.new(0.35, 1.5, 0.1, 100, 1)
		wheel.CollisionGroup = "TruckWheel"
		dress(mesh, wheel)
		local axle = Instance.new("Attachment")
		axle.Name = "Axle"
		axle.Parent = wheel
		local cyl = Instance.new("CylindricalConstraint")
		cyl.Name = "Suspension"
		cyl.Attachment0, cyl.Attachment1 = hub, axle
		cyl.InclinationAngle = 90
		cyl.LimitsEnabled, cyl.UpperLimit, cyl.LowerLimit = true, UPPER, LOWER
		cyl.AngularActuatorType = Enum.ActuatorType.Motor
		cyl.MotorMaxTorque, cyl.AngularVelocity = 2500, 0
		cyl:SetAttribute("Drive", true)
		cyl:SetAttribute("Steer", front)
		cyl.Parent = wheel
		local spring = Instance.new("SpringConstraint")
		spring.Attachment0, spring.Attachment1 = hub, axle
		spring.Stiffness, spring.Damping, spring.FreeLength = STIFFNESS, DAMPING, FREE_LENGTH
		spring.Parent = wheel
	end
	model:SetAttribute("WheelRadius", RADIUS)
	model:SetAttribute("GroundRay", 7)
	model:SetAttribute("CameraDist", 36)
	model:SetAttribute("CrashAt", 20)
	model:SetAttribute("Stamina", STAMINA)
	return chassis, seat, Vector3.new(-5.5, 4, 0), CFrame.new(-9, 3 - CHASSIS.y, 0)
end

PoliceCar.KINDS.MonsterTruck = {
	label = "Monster truck", fit = Vector3.new(13.2, 9, 20), build = build,
	preview = function(): Model -- a still copy for the Arsenal card, origin on the ground
		local source = kit()
		local m = if source then source:Clone() else Instance.new("Model")
		m.Name = "MonsterTruck"
		for _, p in m:GetDescendants() do
			if p:IsA("BasePart") then
				p.Anchored = true
			end
		end
		return m
	end,
} :: any

-- Driven at speed: whatever is ahead of it goes flying, a wall there comes down.
local around = OverlapParams.new()
-- `car`, going `dir` at `speed`, breaks the nearest standing thing in the room it is about to take up (13.4 x 9.8,
-- `lift` over its chassis), on its own line; how much broke. `reach`: from its middle, or `middle`, to the bumper.
-- `AHEAD` seconds early: the driver's machine is that far ahead of ours, and has to see it go first
function MonsterTruck.plough(car: Model, dir: Vector3, speed: number, reach: number, lift: number, middle: Vector3?): number
	local chassis = car.PrimaryPart :: BasePart
	local start = middle or chassis.Position
	local length = reach + 2 + speed * AHEAD
	around.FilterDescendantsInstances = { car, workspace:FindFirstChild("Dummies") or car }
	local room = CFrame.lookAlong(start + dir * (length / 2), dir, chassis.CFrame.UpVector) * CFrame.new(0, lift, 0)
	local nearest: number? = nil
	for _, p in workspace:GetPartBoundsInBox(room, Vector3.new(13.4, 9.8, length), around) do
		if p.Anchored and p.CanCollide then
			local at, h = p.CFrame:PointToObjectSpace(start), p.Size / 2
			local near = p.CFrame:PointToWorldSpace(Vector3.new(math.clamp(at.X, -h.X, h.X), math.clamp(at.Y, -h.Y, h.Y), math.clamp(at.Z, -h.Z, h.Z)))
			nearest = math.min(nearest or math.huge, (near - start):Dot(dir))
		end
	end
	if not nearest then
		return 0
	end
	local at = start + dir * (math.max(nearest, 2) + 3) + chassis.CFrame.UpVector
	MonsterTruck.ploughing = true -- (server/Tank: these do not hurt a tank)
	local broken = Map.blast(at, BLAST_RADIUS, math.max(speed, 30), nil, true) -- structures only
	MonsterTruck.ploughing = false
	return broken
end

local rammed: { [Model]: number } = setmetatable({} :: any, { __mode = "k" })
local stamina: { [Model]: number } = setmetatable({} :: any, { __mode = "k" }) -- the attribute is it in whole points
local function setStamina(car: Model, to: number)
	stamina[car] = math.clamp(to, 0, STAMINA)
	car:SetAttribute("Stamina", math.floor(stamina[car]))
	if to <= 0 then
		car:SetAttribute("Stalled", true)
	elseif to >= STAMINA then
		car:SetAttribute("Stalled", nil)
	end
end
RunService.Heartbeat:Connect(function(dt)
	local now, k = os.clock(), SlowMo.clock.all()
	dt *= k
	for _, car in CollectionService:GetTagged("Car") do
		local chassis = car.Name == "MonsterTruck" and car:IsDescendantOf(workspace) and (car :: Model).PrimaryPart
		if chassis and (stamina[car :: Model] or STAMINA) < STAMINA then
			setStamina(car :: Model, stamina[car :: Model] + (if car:GetAttribute("Stalled") then RECOVER else REGEN) * dt)
		end
		local driver = chassis and car:GetAttribute("Driver")
		if not chassis or not driver or driver == "" or car:GetAttribute("Stalled") or now < (rammed[car :: Model] or 0) then
			continue
		end
		local look = chassis.CFrame.LookVector
		local speed = chassis.AssemblyLinearVelocity:Dot(look) / k
		local seat = car:FindFirstChild("DriveSeat") :: VehicleSeat?
		local throttle = if seat then seat.ThrottleFloat else 0
		if math.abs(speed) < WALL_SPEED and throttle == 0 then
			continue
		end
		rammed[car :: Model] = now + TICK / k
		-- held up (a wall, a bench under a wheel) it goes for what is in the way of the pedal
		local dir = look * (if math.abs(speed) < WALL_SPEED then math.sign(throttle) else math.sign(speed))
		if MonsterTruck.ram and math.abs(speed) > RAM_SPEED then
			local bumper = chassis.Position + dir * REACH
			MonsterTruck.ram(Players:FindFirstChild(driver :: string) :: Player?, bumper - chassis.CFrame.UpVector * 2, dir, math.abs(speed))
		end
		local broken = MonsterTruck.plough(car :: Model, dir, math.abs(speed), REACH, 1.3)
		if broken > 0 then
			setStamina(car :: Model, (stamina[car :: Model] or STAMINA) - math.min(broken * PIECE_COST, BLAST_COST))
		end
	end
end)

return MonsterTruck
