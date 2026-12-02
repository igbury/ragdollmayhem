--!strict
-- The crashed meteor east of the arena (server/Map meteor) spits out COUNT aliens when a player walks up to it, at most
-- once every COOLDOWN seconds (one clock for everyone). They fly out of its top limp, land, get up and go for you
-- (KINDS.Alien is Berserk).

local Players = game:GetService("Players")

local MeteorAliens = {}

-- Calibration knobs.
local NEAR = 70 -- studs from the meteor's middle (on the ground) that set it off
local COOLDOWN = 30 -- seconds between two bursts
local COUNT = 3
local GAP = 0.35 -- seconds between two aliens of a burst
local MOUTH = Vector3.new(0, 20, 0) -- where they come out, from the meteor's pivot (its top, scale 2.2)
local SPEED, UP, SPREAD = 38, 55, 0.5 -- studs/s toward the player, up, and radians of scatter
local LIMP = 1.6 -- seconds they lie before they get up
local SAFE = 3 -- seconds of flight and landing that hurt no one (they fall ~38 studs)

-- K: spawn (init.server spawnDummy), trim (trimDummies), knockDown, fx (the Fx remote), Sfx
function MeteorAliens.start(K: any, meteor: Model?)
	if not meteor then
		return
	end
	local pivot = meteor:GetPivot()
	local ground = Vector3.new(pivot.X, 0, pivot.Z)
	local mouth = pivot.Position + MOUTH

	local function nearest(): Vector3?
		for _, player in Players:GetPlayers() do
			local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
			if root and player:GetAttribute("Map") == "ARENA" and player:GetAttribute("Tutorial") ~= true
				and (root.Position * Vector3.new(1, 0, 1) - ground).Magnitude < NEAR then
				return root.Position
			end
		end
		return nil
	end

	local function spit(target: Vector3)
		local flat = (target - mouth) * Vector3.new(1, 0, 1)
		local toward = if flat.Magnitude > 1 then flat.Unit else pivot.LookVector
		K.Sfx.play({ K.Sfx.ROCKET_JUMP_POP, 0.6, 1.6 }, mouth)
		for _ = 1, COUNT do
			K.trim()
			local dir = CFrame.Angles(0, (math.random() - 0.5) * 2 * SPREAD, 0):VectorToWorldSpace(toward)
			local d = K.spawn(CFrame.lookAt(mouth, mouth + dir), nil, "Alien")
			K.fx:FireAllClients("Poof", nil, mouth)
			K.knockDown(d, LIMP, "Knocked down")
			d.nextImpact = os.clock() + SAFE -- init.server landImpact: the landing does not hurt (it broke bones, killed some)
			for _, part in d.model:GetDescendants() do
				if part:IsA("BasePart") then
					part.AssemblyLinearVelocity = dir * SPEED + Vector3.yAxis * UP
				end
			end
			task.wait(GAP)
		end
	end

	task.spawn(function()
		local last = -math.huge
		while true do
			task.wait(0.5)
			local target = os.clock() - last >= COOLDOWN and nearest()
			if target then
				last = os.clock()
				spit(target)
			end
		end
	end)
end

return MeteorAliens
