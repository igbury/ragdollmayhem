--!strict
-- The red coupe (assets/redcoupe, uploaded as a group model, ServerStorage.RedCoupe in the place): a kind of
-- server/PoliceCar, so the spawning, the T prompt, the seat, network ownership and the crash blast all come
-- from there. It is "Smooth": the driver's client works out its speed, turn and grip (client/SmoothDrive), the
-- sprung wheels only carry it. At speed it bowls dummies over (the loop at the bottom). It does not break.
--
-- Model space: the asset's own, ground at y 0, front toward -Z (install.luau has already scaled it).

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")

local PoliceCar = require(script.Parent.PoliceCar)
require(script.Parent.MonsterTruck) -- its collision groups: no tripping over rubble
local SlowMo = require(script.Parent.SlowMo)

local RedCoupe = {}
RedCoupe.ram = nil :: ((Player?, Vector3, Vector3, number) -> ())? -- set by init.server

local box, weld = PoliceCar.parts.box, PoliceCar.parts.weld

-- Calibration knobs.
local CHASSIS = { size = Vector3.new(7, 1.6, 17), y = 2 }
local CABIN = { size = Vector3.new(6.2, 2, 8.4), at = Vector3.new(0, 3.8, 1.4) }
local SEAT = Vector3.new(-1.35, 0.5, 1.1)
-- the wheel rests REST under its hub, where the spring carries its share (chassis and driver: about 145 mass)
local REST, LIFT, DROP = 1.3, 0.3, 0.45
local STIFFNESS, DAMPING, FREE_LENGTH = 6000, 600, 2.5
local TREAD = 0.4 -- studs of a wheel that touch the ground: a wide flat one would keep the body from leaning
local MAX_SPEED = 115
local RAM_SPEED = 10 -- studs/s from which it bowls dummies over
local REACH = 9.5 -- studs from its middle to the bumper
local TICK = 0.06 -- seconds between blows

local function build(model: Model, _spec, origin: CFrame): (BasePart, VehicleSeat, Vector3, CFrame)
	local source = ServerStorage:FindFirstChild("RedCoupe")
	assert(source, "no ServerStorage.RedCoupe: run assets/redcoupe/install.luau in Edit and save the place")
	local chassis = box("Chassis", CHASSIS.size, origin * CFrame.new(0, CHASSIS.y, 0), model)
	chassis.CustomPhysicalProperties = PhysicalProperties.new(0.7, 0.05, 0.1, 100, 1) -- scrapes along a wall, does not stick to it
	chassis.CollisionGroup = "TruckBody"
	chassis.RootPriority = 10
	model.PrimaryPart = chassis
	local cabin = box("Cabin", CABIN.size, origin * CFrame.new(CABIN.at), model)
	cabin.CustomPhysicalProperties = chassis.CustomPhysicalProperties
	cabin.Massless, cabin.CollisionGroup = true, "TruckBody"
	weld(chassis, cabin)

	local function dress(mesh: BasePart, to: BasePart)
		mesh.CFrame = origin * mesh.CFrame
		mesh.Anchored, mesh.CollisionGroup = false, "TruckBody"
		mesh.CanQuery = true -- weapons hit it
		mesh.Parent = model
		weld(to, mesh)
	end

	local seat = Instance.new("VehicleSeat")
	seat.Name = "DriveSeat"
	seat.Size = Vector3.new(1.6, 0.4, 1.6)
	seat.CFrame = origin * CFrame.new(SEAT)
	seat.Transparency, seat.Massless, seat.CanCollide, seat.CollisionGroup = 1, true, false, "TruckBody"
	seat.MaxSpeed, seat.HeadsUpDisplay = MAX_SPEED, false
	seat.Parent = model
	weld(chassis, seat)

	-- the hub / axle attachments as in PoliceCar.carBody: hub X up (the slide), axle X along the wheel
	local slide = CFrame.fromMatrix(Vector3.zero, Vector3.yAxis, Vector3.xAxis)
	for _, part in source:GetChildren() do
		if not part:IsA("BasePart") then
			continue
		end
		local mesh = part:Clone()
		if not part.Name:match("^Wheel_") then
			dress(mesh, chassis) -- ponytail: the calipers ride with the body, not with the wheels' travel
			continue
		end
		local at, size = part.Position, part.Size
		local hub = Instance.new("Attachment")
		hub.Name = "Hub" .. part.Name
		hub.CFrame = chassis.CFrame:ToObjectSpace(origin * CFrame.new(at + Vector3.new(0, REST, 0))) * slide
		hub:SetAttribute("BaseCFrame", hub.CFrame)
		hub.Parent = chassis
		local wheel = box(part.Name, Vector3.new(TREAD, size.Y, size.Z), origin * CFrame.new(at), model)
		wheel.Shape = Enum.PartType.Cylinder
		wheel.CustomPhysicalProperties = PhysicalProperties.new(1.6, 1.5, 0, 100, 1) -- about 4 mass each: a light one, on a damper this hard, flies apart
		wheel.CollisionGroup = "TruckWheel"
		dress(mesh, wheel)
		local axle = Instance.new("Attachment")
		axle.Name = "Axle"
		axle.Parent = wheel
		local cyl = Instance.new("CylindricalConstraint")
		cyl.Name = "Suspension"
		cyl.Attachment0, cyl.Attachment1 = hub, axle
		cyl.InclinationAngle = 90
		cyl.LimitsEnabled, cyl.UpperLimit, cyl.LowerLimit = true, LIFT - REST, -DROP - REST
		cyl.AngularActuatorType = Enum.ActuatorType.Motor
		cyl.MotorMaxTorque, cyl.AngularVelocity = 1e5, 0 -- parked: brakes on
		cyl:SetAttribute("Steer", at.Z < 0)
		cyl.Parent = wheel
		local spring = Instance.new("SpringConstraint")
		spring.Attachment0, spring.Attachment1 = hub, axle
		spring.Stiffness, spring.Damping, spring.FreeLength = STIFFNESS, DAMPING, FREE_LENGTH
		spring.Parent = wheel
	end
	model:SetAttribute("Smooth", true)
	model:SetAttribute("WheelRadius", (source :: any).Wheel_FL.Size.Y / 2)
	model:SetAttribute("GroundRay", CHASSIS.y + DROP + 0.4)
	model:SetAttribute("CameraDist", 26)
	-- the prompt in its middle, reached from anywhere round it; out beside the left door
	return chassis, seat, Vector3.new(0, 3, 0), CFrame.new(-6.8, 3 - CHASSIS.y, 1)
end

PoliceCar.KINDS.RedCoupe = {
	label = "Sports car", reach = 14, fit = Vector3.new(8.8, 5, 19), build = build,
	preview = function(): Model -- a still copy for the Arsenal card, origin on the ground
		local source = ServerStorage:FindFirstChild("RedCoupe")
		return if source then source:Clone() else Instance.new("Model")
	end,
} :: any

-- Driven at speed: the dummies at whichever end leads go flying.
local rammed: { [Instance]: number } = setmetatable({} :: any, { __mode = "k" })
RunService.Heartbeat:Connect(function()
	local now, k = os.clock(), SlowMo.clock.all()
	for _, car in CollectionService:GetTagged("Car") do
		local chassis = car.Name == "RedCoupe" and car:IsDescendantOf(workspace) and (car :: Model).PrimaryPart
		local driver = chassis and car:GetAttribute("Driver")
		if not chassis or not driver or driver == "" or now < (rammed[car] or 0) then
			continue
		end
		local speed = chassis.AssemblyLinearVelocity:Dot(chassis.CFrame.LookVector) / k
		if RedCoupe.ram and math.abs(speed) > RAM_SPEED then
			rammed[car] = now + TICK / k
			local dir = chassis.CFrame.LookVector * math.sign(speed)
			RedCoupe.ram(Players:FindFirstChild(driver :: string) :: Player?, chassis.Position + dir * REACH, dir, math.abs(speed))
		end
	end
end)

return RedCoupe
