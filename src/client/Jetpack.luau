-- The jetpack's flight (shared/Weapons "Jetpack", server/Jetpack): with it out, jump held in the air thrusts up while
-- the fuel lasts ("JetFuel" on the character, 0..1, kept by the server; it fills back up on the ground). The keys steer
-- as in any jump (init.client's air control); init.client's double jump is off while it is out (jumpPressed). The
-- server hears each start and stop ("jetpack" action) and lights the nozzles. Runs itself (init.client requires it).
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local actionRemote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Action")
local player = Players.LocalPlayer

local CLIMB = 30 -- studs/s up at most (calibration knobs)
local RISE = 70 -- studs/s² up on top of cancelling gravity: it brakes a fall first

local lastJumpRequest = -math.huge -- the touch jump button raises only JumpRequest, again and again while it is held
UserInputService.JumpRequest:Connect(function()
	lastJumpRequest = os.clock()
end)

local on = false
RunService.Heartbeat:Connect(function(dt)
	local char = player.Character
	local humanoid = char and char:FindFirstChildOfClass("Humanoid")
	local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
	local held = not UserInputService:GetFocusedTextBox() and (UserInputService:IsKeyDown(Enum.KeyCode.Space)
		or UserInputService:IsGamepadButtonDown(Enum.UserInputType.Gamepad1, Enum.KeyCode.ButtonA)
		or os.clock() - lastJumpRequest < 0.2)
	local want = held and char and humanoid and root and humanoid.Health > 0 and not humanoid.SeatPart
		and humanoid.FloorMaterial == Enum.Material.Air and (char:GetAttribute("JetFuel") or 0) > 0
		and not char:GetAttribute("Ragdolled") and char:GetAttribute("EquippedWeapon") == "Jetpack"
	if want then
		local v = root.AssemblyLinearVelocity
		if v.Y < CLIMB then
			root.AssemblyLinearVelocity = Vector3.new(v.X, math.min(v.Y + (workspace.Gravity + RISE) * dt, CLIMB), v.Z)
		end
	end
	if (want == true) ~= on then
		on = want == true
		actionRemote:FireServer("jetpack", on)
	end
end)

return {}
