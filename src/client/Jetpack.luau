-- The jetpack's flight (shared/Weapons "Jetpack", server/Jetpack): with it out, jump held in the air thrusts up while
-- the fuel lasts ("JetFuel" on the character, 0..1, kept by the server; it fills back up on the ground). The keys steer
-- as in any jump (init.client's air control); init.client's double jump is off while it is out (jumpPressed). The
-- server hears each start and stop ("jetpack" action) and lights the nozzles. Runs itself (init.client requires it).
-- Also: right behind a standing dummy, its back lights up with a see-through pack on it and a prompt (P) that straps
-- a real one on ("jetpackDummy" action, server/Jetpack strap): it flies the dummy up until the fuel runs out.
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

-- The pack on a dummy's back --------------------------------------------------------------------------------------
local REACH = 7 -- studs from the dummy's torso, flat
local BEHIND = 0.4 -- how squarely behind it: the cosine against its back
local GHOST = Color3.fromRGB(102, 240, 255)
local SKIP = { BoxerRed = true, BoxerBlue = true } -- Kind: the boxing ring's two
local dummyFolder = workspace:WaitForChild("Dummies")

task.spawn(function()
	local kit = ReplicatedStorage:WaitForChild("ArmyKit"):WaitForChild("Jetpack") -- (server/Jetpack builds it)
	local ghost = Instance.new("Model")
	ghost.Name = "JetpackGhost"
	local parts, places = {}, {}
	for _, src in kit:GetChildren() do
		local p = src:Clone() :: BasePart
		p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = true, false, false, false, false
		p.Transparency = 0.55
		p.Parent = ghost
		table.insert(parts, p)
		table.insert(places, p:GetAttribute("Place"))
	end
	local glow = Instance.new("Highlight") -- the pack: a cyan shimmer
	glow.FillColor, glow.FillTransparency, glow.OutlineColor, glow.OutlineTransparency = GHOST, 0.55, Color3.new(1, 1, 1), 0
	glow.DepthMode = Enum.HighlightDepthMode.Occluded
	glow.Parent = ghost
	local back = Instance.new("Highlight") -- the back it goes on
	back.FillColor, back.FillTransparency, back.OutlineColor, back.OutlineTransparency = GHOST, 0.75, GHOST, 0.2
	back.DepthMode = Enum.HighlightDepthMode.Occluded
	back.Parent = ghost -- (not under the torso: streamed out, it would take the highlight with it)
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "JetpackPrompt"
	prompt.ActionText, prompt.ObjectText = "Put on jetpack", "Jetpack"
	prompt.KeyboardKeyCode, prompt.GamepadKeyCode = Enum.KeyCode.P, Enum.KeyCode.ButtonY
	prompt.HoldDuration, prompt.MaxActivationDistance, prompt.RequiresLineOfSight = 0, REACH + 4, false
	prompt.Parent = ghost:FindFirstChild("Core_Body") or parts[1]

	local target: Model? = nil
	local done = {} -- [model] = os.clock() it was strapped: not offered again while the server catches up
	prompt.Triggered:Connect(function()
		if target then
			done[target] = os.clock()
			actionRemote:FireServer("jetpackDummy", target)
			target = nil
		end
	end)

	local function behind(model: Model, mine: Vector3): number? -- flat distance, if right behind its back
		local torso = model:FindFirstChild("UpperTorso") :: BasePart?
		if not torso or model:GetAttribute("State") ~= "Awake" or model:GetAttribute("Ragdolled") or model:GetAttribute("TutorialFor")
			or model:GetAttribute("BikeRider") or SKIP[model:GetAttribute("Kind")] or os.clock() - (done[model] or -math.huge) < 2 then
			return nil
		end
		local rel = mine - torso.Position
		local flat = rel * Vector3.new(1, 0, 1)
		local look = torso.CFrame.LookVector * Vector3.new(1, 0, 1)
		if flat.Magnitude > REACH or math.abs(rel.Y) > 4 or flat.Magnitude < 0.1 or look.Magnitude < 0.1
			or flat.Unit:Dot(look.Unit) > -BEHIND then
			return nil
		end
		return flat.Magnitude
	end

	local nextLook = 0
	RunService.RenderStepped:Connect(function()
		local char = player.Character
		local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
		local humanoid = char and char:FindFirstChildOfClass("Humanoid")
		if os.clock() >= nextLook then -- who is in front of us, back turned: the nearest
			nextLook = os.clock() + 0.1
			local best, near = nil, math.huge
			if root and humanoid and humanoid.Health > 0 and not humanoid.SeatPart and not char:GetAttribute("Ragdolled")
				and char:GetAttribute("EquippedWeapon") == "Jetpack" then -- only with the JETPACK in hand
				if target and behind(target, root.Position) then -- keep it while it stays good: no flicker between two
					best = target
				else
					for _, model in dummyFolder:GetChildren() do
						local dist = model:IsA("Model") and behind(model, root.Position)
						if dist and dist < near then
							best, near = model, dist
						end
					end
				end
			end
			target = best
		end
		local torso = target and target:FindFirstChild("UpperTorso") :: BasePart?
		local att = torso and torso:FindFirstChild("BodyBackAttachment") :: Attachment?
		if not (torso and att) then
			ghost.Parent = nil
			return
		end
		local at = torso.CFrame * CFrame.new(att.Position)
		local cfs = table.create(#parts)
		for i, place in places do
			cfs[i] = at * place
		end
		workspace:BulkMoveTo(parts, cfs, Enum.BulkMoveMode.FireCFrameChanged)
		back.Adornee = torso
		ghost.Parent = workspace
	end)
end)

return {}
