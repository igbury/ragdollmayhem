--!strict
-- A launch ramp throws what is driven up it: any ride of ours, however slow, leaves the top at the same speed, enough to
-- clear the three pools and come down on the sand. The ramp is a part with "Launch" (studs/s at its top), up along its
-- -Z (server/ArenaWorld's). We own our ride's physics, so we push it here. Runs itself when required.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local SlowTime = require(game:GetService("ReplicatedStorage"):WaitForChild("Shared"):WaitForChild("SlowTime"))

local player = Players.LocalPlayer

local REACH = 12 -- studs under the seat that still count as on the ramp
local FOOT = 0.4 -- share of the launch speed at the ramp's foot, rising to all of it at the top
local GOING = 12 -- studs/s up the ramp: slower, backing down or parked on it, it is left alone

local params = RaycastParams.new()
RunService.Heartbeat:Connect(function()
	local char = player.Character
	local humanoid = char and char:FindFirstChildOfClass("Humanoid")
	local seat = humanoid and humanoid.SeatPart
	local car = seat and seat.Parent
	if not (seat and car and CollectionService:HasTag(car, "Car")) or car:GetAttribute("Chopper") or car:GetAttribute("Ufo") then
		return
	end
	params.FilterDescendantsInstances = { car :: Instance, char :: Instance }
	local hit = workspace:Raycast(seat.Position, Vector3.yAxis * -REACH, params)
	local launch = hit and hit.Instance:GetAttribute("Launch")
	local root = seat.AssemblyRootPart
	if not (hit and launch and root) then
		return
	end
	local plate = hit.Instance :: BasePart
	local up = plate.CFrame.LookVector
	local k = SlowTime.all()
	local speed = root.AssemblyLinearVelocity:Dot(up)
	local share = math.clamp(0.5 - plate.CFrame:PointToObjectSpace(hit.Position).Z / plate.Size.Z, 0, 1) -- 0 its foot, 1 its top
	local want = launch * (FOOT + (1 - FOOT) * math.min(1, share * 1.15)) * k
	if speed > GOING * k and speed < want then
		root.AssemblyLinearVelocity += up * (want - speed)
	end
end)

return nil
