--!strict
-- The fighter jet's weapons (server/Jet): the attack helicopter's controls (client/AttackHeli.arm) with the jet's kit,
-- so the left button (held) fires the cannon, the right one drops a bomb, F sends a missile after what is marked.
-- client/ChopperClient flies it. On every client: its shells are seen.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Arms = require(ReplicatedStorage:WaitForChild("SharedLive"):WaitForChild("Jet"))
local AttackHeli = require(script.Parent:WaitForChild("AttackHeli"))
local remote = ReplicatedStorage:WaitForChild("JetControl") :: RemoteEvent

local SHELL_RANGE = require(ReplicatedStorage:WaitForChild("SharedLive"):WaitForChild("AttackHeli")).SHELL_RANGE -- (its shells: server/Jet)

local Jet = {}

Jet.KIT = { remote = remote, arms = Arms, salvo = "BOMB" } :: AttackHeli.Kit
Jet.HINT = "W/S  THROTTLE     A/D  TURN     SPACE  UP     SHIFT  DOWN     LMB  CANNON     RMB  BOMB     F  MISSILE     T  GET OUT"
Jet.BUTTONS = { { "UP", "up", 1, 2 }, { "DOWN", "down", 1, 1 }, { "EXIT", "", 2, 1 }, { "GUN", "fire", 2, 2 }, { "BOMB", "rocket", 2, 3 }, { "MSL", "missile", 3, 2 } }

remote.OnClientEvent:Connect(function(model, to)
	local chassis = typeof(model) == "Instance" and model:FindFirstChild("Chassis") :: BasePart?
	if chassis and typeof(to) == "Vector3" then
		AttackHeli.tracer((Arms.shot(chassis.CFrame, to)), to, SHELL_RANGE)
	end
end)

return Jet
