-- The rocket boots' run on the client (shared/Weapons "RocketBoots", server/RocketBoots). init.client's click calls
-- fire(); while "RocketBoost" is on the character init.client runs at SPEED. Here: with no keys held the rockets push
-- on the way it last went; a wall ahead tells the server ("wall"), which breaks what is ahead for a while
-- ("RocketSmash"). Meanwhile the dummies ahead (the whole run) and the breakable map (the smash) let this player
-- through, on this machine only (client/ClearWay), while the server throws and breaks them.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local ClearWay = require(script.Parent:WaitForChild("ClearWay"))

local actionRemote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Action")
local player = Players.LocalPlayer

local Boots = {}
Boots.SPEED = 80 -- studs/s while the rockets burn (calibration knob)
local WALL = 3 -- studs ahead of the root a wall is met
local AHEAD = 0.3 -- seconds of running ahead that are cleared
local XZ = Vector3.new(1, 0, 1)

function Boots.fire()
	actionRemote:FireServer("rocketBoots")
end

local run: { dir: Vector3, wallAt: number?, fast: boolean, bodies: any, map: any, restore: () -> () }? = nil

local function finish()
	if run then
		run.restore()
		run = nil
	end
end

-- after the control script's own Move (Input priority): no keys held, keep running
RunService:BindToRenderStep("RocketBootsRun", Enum.RenderPriority.Input.Value + 1, function()
	local char = player.Character
	local humanoid = char and char:FindFirstChildOfClass("Humanoid")
	local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not (char and humanoid and root and char:GetAttribute("RocketBoost")) then
		finish()
		return
	end
	if not run then
		local bodies, back1 = ClearWay.new(char, false, "Held") -- "Held" does not meet "Players" (init.server)
		local map, back2 = ClearWay.new(char, true, "Held")
		run = { dir = (root.CFrame.LookVector * XZ).Unit, fast = false, bodies = bodies, map = map,
			restore = function() back1() back2() end }
	end
	local r = run :: any
	local move = humanoid.MoveDirection * XZ
	if move.Magnitude > 0.1 then
		r.dir = move.Unit
	else
		humanoid:Move(r.dir, false)
	end
	local far = Boots.SPEED * AHEAD + 2
	local box = CFrame.lookAt(root.Position + r.dir * (far / 2), root.Position + r.dir * far)
	local size = Vector3.new(6, 7, far)
	r.bodies(box, size)
	-- (the server's answer to "wall" is a moment away: don't stop dead meanwhile)
	if char:GetAttribute("RocketSmash") or (r.wallAt and os.clock() - r.wallAt < 0.5) then
		r.map(box, size)
	elseif not r.wallAt then
		-- a structure's wall square ahead (a model straight in the map or in one of its zones; not a kerb or the floor), or (a
		-- post caught on a shoulder) stopped short after being up to speed
		local speed = (root.AssemblyLinearVelocity * XZ).Magnitude
		local wall = r.fast and speed < Boots.SPEED * 0.4
		r.fast = r.fast or speed > Boots.SPEED * 0.7
		local map = workspace:FindFirstChild("Map") :: Instance
		local params = RaycastParams.new()
		params.FilterType = Enum.RaycastFilterType.Include
		params.FilterDescendantsInstances = { map }
		for _, y in { -1.5, 0, 1.5 } do -- the shins, the hips, the chest
			local hit = if wall then nil else workspace:Raycast(root.Position + Vector3.new(0, y, 0), r.dir * WALL, params)
			local top: Instance? = hit and hit.Instance
			while top and not (top:IsA("Model") and (top.Parent == map or (top.Parent :: Instance).Parent == map)) do
				top = if top == map then nil else top.Parent
			end
			wall = wall or (hit ~= nil and hit.Normal.Y < 0.6 and top ~= nil)
		end
		if wall then
			r.wallAt = os.clock()
			actionRemote:FireServer("rocketBoots", "wall")
			r.map(box, size)
		end
	end
end)

return Boots
