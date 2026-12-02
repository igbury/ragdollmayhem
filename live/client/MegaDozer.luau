--!strict
-- The mega dozer (server/MegaDozer) on the client: how it drives (client/Driving calls it for the car it is in), and
-- on every client the belts and wheels of every dozer.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local ClearWay = require(script.Parent:WaitForChild("ClearWay"))
local TrackDrive = require(script.Parent:WaitForChild("TrackDrive"))

local MegaDozer = {}

-- Driving feel. Calibration knobs: try them in play.
local TUNE: TrackDrive.Tune = {
	accel = 18, brake = 45, -- 0 to 40 in about 2.2 s
	turn = math.rad(58), turnFast = math.rad(40), turnAccel = math.rad(160), turnSlows = 0.15,
	push = 600, twist = 20, slip = 30, grip = 10, steady = 5, -- nothing holds it
	rays = { -9, 0, 9 }, ray = 8.5,
}
-- what it passes through: its own room and a bit, over what it just rolls over (server/MegaDozer sweeps the same)
local ROOM, ROOM_AT, AHEAD = Vector3.new(24.5, 20, 46), Vector3.new(0, 7, -2.3), 0.45
-- the model (assets/megadozer/wheels.json)
local TRACK_HALF, PHASES, PHASE = 6.25, 4, 1.2745 / 4

-- `step(dt)`, and what to call when the driver gets out
function MegaDozer.start(car: Model, seat: VehicleSeat, chassis: BasePart): ((number) -> (), () -> ())
	TrackDrive.free(car)
	local ray = RaycastParams.new()
	ray.FilterDescendantsInstances = { car, Players.LocalPlayer.Character :: Model }
	local step = TrackDrive.start(car, chassis, seat, ray, TUNE)
	local clear, restore = ClearWay.new(car, true)
	return function(dt: number)
		step(dt)
		local cf = chassis.CFrame
		local speed = chassis.AssemblyLinearVelocity:Dot(cf.LookVector)
		local far = math.abs(speed) * AHEAD + 3
		clear(cf * CFrame.new(ROOM_AT - Vector3.new(0, 0, math.sign(speed) * far / 2)), ROOM + Vector3.new(0, 0, far))
	end, restore
end

local rigs: { [Model]: TrackDrive.Belts } = setmetatable({} :: any, { __mode = "k" })
RunService.RenderStepped:Connect(function(dt)
	for _, car in CollectionService:GetTagged("Car") do
		if car:IsA("Model") and car:GetAttribute("Tracks") and car:IsDescendantOf(workspace) and car:FindFirstChild("DriveSeat") then
			local belts = rigs[car]
			if not belts then
				belts = TrackDrive.belts(car, "Dozer_Track_", PHASES, PHASE, TRACK_HALF)
				rigs[car] = belts
			end
			belts.roll(dt)
		end
	end
end)
CollectionService:GetInstanceRemovedSignal("Car"):Connect(function(car)
	rigs[car :: Model] = nil
end)

return MegaDozer
