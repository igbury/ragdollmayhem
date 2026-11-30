--!strict
-- Smooth driving, for a car with the "Smooth" attribute (server/RedCoupe): client/Driving calls `step` every
-- frame in place of its wheel motors and grip. Driven, the wheels have no friction: they carry the car and spin
-- for show, and the speed, the turn, the grip and the lean are worked out here, each eased, so nothing jerks.
-- A parked car has the server's wheels: friction, and the brakes on.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SlowTime = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("SlowTime"))

-- Calibration knobs: try them in play. Studs, seconds, radians.
local ACCEL, BRAKE = 48, 95
local REVERSE = 38 -- top speed backwards
local COAST, DRAG = 12, 0.12 -- slowing down with no pedal: always, and per stud/s
local PEDAL = 5 -- how fast the pedal goes down (per second)
local STEER = 8 -- how fast the wheels turn (per second)
local LOCK = math.rad(34)
local LATERAL = 110 -- studs/s² a full turn pulls: at speed the wheels turn only as far as that
local YAW = 12 -- how fast the body takes the turn up (per second)
local GRIP = 10 -- how fast a slide sideways dies out (per second)
local KEEP = 0.85 -- share of the speed lost to that which goes back into the way ahead
local DOWNFORCE = 0.25 -- per stud/s
local ROLL, PITCH = 0.35, 0.12 -- the body leans out of a turn, squats and dives
local ROLL_DAMP = 3
local AIR_LEVEL, AIR_DAMP = 25, 5 -- off the ground it levels itself and stops tumbling
local SPIN_TORQUE = 2000
local THROUGH = "CarWheel" -- a group that meets neither "TruckBody" nor "CarDriver" (server/MonsterTruck, PoliceCar)
local DRIVE_SIGN = -1 -- motor direction that rolls the car along its LookVector (client/Driving)

local SmoothDrive = {}

-- `step(dt, grounded)`, and what to call when the driver gets out
function SmoothDrive.start(car: Model, seat: VehicleSeat, chassis: BasePart, joints: { CylindricalConstraint }): ((number, boolean) -> (), () -> ())
	local radius = (car:GetAttribute("WheelRadius") :: number?) or 1.4
	local front, back = 0, 0
	local were: { [CylindricalConstraint]: { any } } = {}
	for _, d in joints do
		local z, wheel = (d.Attachment0 :: Attachment).Position.Z, d.Parent :: BasePart
		front, back = math.min(front, z), math.max(back, z)
		were[d] = { wheel, wheel.CustomPhysicalProperties, d.MotorMaxTorque }
		wheel.CustomPhysicalProperties = PhysicalProperties.new(wheel.CurrentPhysicalProperties.Density, 0, 0, 100, 1)
	end
	local wheelBase = back - front
	local pedal, steer = 0, 0

	-- dummies, other players and bikes move on other machines: to this one they are posts that would stop the
	-- car dead. It passes through them here, and the server's ram (or the player's own client) throws them.
	local through: { [BasePart]: string } = {}
	local people = OverlapParams.new()
	people.FilterType = Enum.RaycastFilterType.Include
	local function clearWay(speed: number)
		local list: { Instance } = { workspace:FindFirstChild("Dummies") :: any }
		for _, other in Players:GetPlayers() do
			if other ~= Players.LocalPlayer and other.Character then
				table.insert(list, other.Character)
			end
		end
		for _, bike in CollectionService:GetTagged("Car") do
			if bike:GetAttribute("Bike") then
				table.insert(list, bike)
			end
		end
		people.FilterDescendantsInstances = list
		for _, p in workspace:GetPartBoundsInRadius(chassis.Position, 16 + speed * 0.4, people) do
			if p.CollisionGroup ~= THROUGH then -- also what does not collide yet: a ragdoll's limbs do
				through[p] = p.CollisionGroup
				p.CollisionGroup = THROUGH -- (on this machine only)
			end
		end
	end

	local function step(dt: number, grounded: boolean)
		local cf = chassis.CFrame
		local look, up, right = cf.LookVector, cf.UpVector, cf.RightVector
		local v, w = chassis.AssemblyLinearVelocity, chassis.AssemblyAngularVelocity
		local forward, side = v:Dot(look), v:Dot(right)
		-- two keys at once come as 0.7 and 0.7: full pedal and full lock
		local throttle, turning = seat.ThrottleFloat, seat.SteerFloat
		local square = math.sqrt(throttle * throttle + turning * turning) / math.max(math.abs(throttle), math.abs(turning), 0.01)
		throttle, turning = throttle * square, turning * square
		pedal += (throttle - pedal) * (1 - math.exp(-PEDAL * dt))
		local lock = math.min(LOCK, math.atan(LATERAL * wheelBase / math.max(forward * forward, 1)))
		steer += (turning * lock - steer) * (1 - math.exp(-STEER * dt))
		if grounded then
			local pace = math.abs(forward)
			local way = math.sign(forward)
			local accel
			if throttle ~= 0 and (way == math.sign(throttle) or pace < 2) then
				local top = if throttle > 0 then seat.MaxSpeed else REVERSE
				accel = pedal * ACCEL * (1 - (pace / top) ^ 3)
			else -- slowing down: no further than to a stop
				accel = -way * math.min(if throttle ~= 0 then BRAKE else COAST + DRAG * pace, pace / dt)
			end
			-- the slide goes into the way ahead: a turn hardly costs speed
			local kept = side * math.exp(-GRIP * dt)
			local ahead = forward
			if pace > math.abs(side) then
				ahead += way * (math.sqrt(forward * forward + side * side - kept * kept) - pace) * KEEP
			end
			local pull = Vector3.yAxis * workspace.Gravity
			v += look * (ahead - forward + accel * dt) + right * (kept - side)
			v += (pull - up * pull:Dot(up)) * dt -- hills neither slow it down nor roll it away
			v -= up * DOWNFORCE * pace * dt
			local turn = -forward * math.tan(steer) / wheelBase
			w += up * (turn - w:Dot(up)) * (1 - math.exp(-YAW * dt))
			w += look * (turn * forward * ROLL * dt - look:Dot(w) * math.min(1, ROLL_DAMP * dt)) + right * accel * PITCH * dt
		else
			w = w * math.exp(-AIR_DAMP * dt) + up:Cross(Vector3.yAxis) * AIR_LEVEL * dt
		end
		chassis.AssemblyLinearVelocity, chassis.AssemblyAngularVelocity = v, w
		clearWay(math.abs(forward))
		local k = SlowTime.all()
		for _, d in joints do
			if d.Parent then
				d.AngularVelocity, d.MotorMaxTorque = DRIVE_SIGN * forward / radius * k, SPIN_TORQUE * k * k
				if d:GetAttribute("Steer") then
					local hub = d.Attachment0 :: Attachment
					hub.CFrame = (hub:GetAttribute("BaseCFrame") :: CFrame) * CFrame.Angles(-steer, 0, 0)
				end
			end
		end
	end

	return step, function()
		for d, was in were do
			was[1].CustomPhysicalProperties, d.MotorMaxTorque, d.AngularVelocity = was[2], was[3], 0
		end
		for p, group in through do
			if p.CollisionGroup == THROUGH then
				p.CollisionGroup = group
			end
		end
	end
end

return SmoothDrive
