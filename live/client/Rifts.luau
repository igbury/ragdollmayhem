-- The rift gun on this client (server/Rifts opens the rifts and carries dummies and loose things). Our own
-- body goes through here, since this client simulates it: over a rift's oval, close enough and going in
-- (walking into a wall counts; standing on a floor rift drops you in), it comes out of the other rift of
-- the pair at the same speed, turned the way the exit faces, and the view turns with it. Upright, you come
-- out upright (only the heading turns); ragdolled, the whole body turns. Any player's pair takes anyone.
-- The gun's glow takes the colour of the rift its holder opened last (character attribute RiftSlot).
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rift = require(ReplicatedStorage:WaitForChild("SharedLive"):WaitForChild("Rift"))

local player = Players.LocalPlayer
local camera = workspace.CurrentCamera
local FLAT = Vector3.new(1, 0, 1)
local GLOW_EVERY = 0.25 -- s between glow colour checks

local last, glowAt = 0, 0

-- The open pairs: { { A frame, B frame } } of every owner with both rifts open.
local function pairsOpen(): { { CFrame } }
	local folder = workspace:FindFirstChild("Rifts")
	local byOwner, out = {}, {}
	for _, m in if folder then folder:GetChildren() else {} do
		local owner, slot, frame = m:GetAttribute("Owner"), m:GetAttribute("Slot"), m:FindFirstChild("Frame")
		if owner and (slot == "A" or slot == "B") and frame then
			byOwner[owner] = byOwner[owner] or {}
			byOwner[owner][slot] = (frame :: BasePart).CFrame
		end
	end
	for _, two in byOwner do
		if two.A and two.B then
			table.insert(out, { two.A, two.B })
		end
	end
	return out
end

local function yaw(look: Vector3): number
	return math.atan2(-look.X, -look.Z)
end

-- How far out of the exit the root must come: off a floor at standing height, under a ceiling a body below it.
local function clearOf(to: CFrame): number
	return if to.LookVector.Y > 0.7 then 3.2 elseif to.LookVector.Y < -0.7 then 2.8 else 1.8
end

local function go(char: Model, root: BasePart, hum: Humanoid, from: CFrame, to: CFrame)
	local move = Rift.carry(from, to)
	local turn = move.Rotation
	local rootTo = move * root.CFrame
	if not char:GetAttribute("Ragdolled") then -- upright: only the heading turns
		local look = (turn * root.CFrame.LookVector) * FLAT
		if look.Magnitude < 0.1 then -- out of a floor or a ceiling: the way the rift's top points
			look = to.UpVector * FLAT
		end
		if look.Magnitude < 0.1 then
			look = root.CFrame.LookVector * FLAT
		end
		rootTo = CFrame.lookAlong(rootTo.Position, look.Unit)
	end
	local out = Rift.where(to, rootTo.Position)
	local need = clearOf(to)
	if out < need then
		rootTo += to.LookVector * (need - out)
	end
	local shift = rootTo * root.CFrame:Inverse()
	local parts, cfs, vs = {}, {}, {}
	for _, p in char:GetDescendants() do
		if p:IsA("BasePart") then
			table.insert(parts, p)
			table.insert(cfs, shift * p.CFrame)
			table.insert(vs, p.AssemblyLinearVelocity)
		end
	end
	local before = root.CFrame.LookVector
	workspace:BulkMoveTo(parts, cfs, Enum.BulkMoveMode.FireCFrameChanged)
	for i, p in parts do
		if not p.Anchored then
			p.AssemblyLinearVelocity = Rift.out(turn, to, vs[i])
		end
	end
	if not char:GetAttribute("Ragdolled") then
		hum:ChangeState(Enum.HumanoidStateType.Freefall) -- Running would snap the speed away on the spot
	end
	-- the camera builds each frame from its own CFrame: turned here, it stays turned
	local dYaw = yaw(rootTo.LookVector) - yaw(before)
	local cam = camera.CFrame
	camera.CFrame = CFrame.new(shift * cam.Position) * CFrame.Angles(0, dYaw, 0) * cam.Rotation
end

local function glow()
	for _, other in Players:GetPlayers() do
		local char = other.Character
		local slot = char and char:GetAttribute("RiftSlot")
		local color = slot and Rift.COLORS[slot]
		if color then
			local where = if other == player then { char, camera } else { char }
			for _, root in where do
				for _, p in root:GetDescendants() do
					if p.Name == "Glow" and p:IsA("BasePart") and p.Parent and p.Parent.Name == "RiftGun" and p.Color ~= color then
						p.Color = color
					end
				end
			end
		end
	end
end

RunService.Heartbeat:Connect(function()
	local now = os.clock()
	if now - glowAt > GLOW_EVERY then
		glowAt = now
		glow()
	end
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	if not (root and hum) or hum.Health <= 0 or hum.SeatPart or now - last < Rift.AGAIN then
		return
	end
	for _, two in pairsOpen() do
		for i = 1, 2 do
			local from, to = two[i], two[3 - i]
			local depth, over = Rift.where(from, root.Position)
			local floor = from.LookVector.Y > 0.7
			if over and depth >= -0.5 and depth <= Rift.reach(from)
				and Rift.into(from, root.AssemblyLinearVelocity, hum.MoveDirection * hum.WalkSpeed) >= (if floor then -0.5 else 0.5) then
				last = now
				go(char :: Model, root, hum, from, to)
				return
			end
		end
	end
end)

return {}
