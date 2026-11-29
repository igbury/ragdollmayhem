--!strict
-- Which of the place's two copies of the code runs. Dev is src/, what is being worked on; Live is live/,
-- the frozen copy the public gets (tools/promote.py makes it). The two entry scripts of each copy ask here
-- first and stop when it is not their turn, so publishing the place never releases anything from src/.
-- To play the public's copy in Studio: set the attribute PublicBuild = true on Workspace before Play.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local StarterPlayer = game:GetService("StarterPlayer")

-- outside Studio always Live: nothing can switch the public to Dev
local live = not RunService:IsStudio() or workspace:GetAttribute("PublicBuild") == true

if RunService:IsServer() and RunService:IsRunning() then -- the other copy is not sent to the players
	local suffix = if live then "" else "Live"
	for parent, name in { [ReplicatedStorage :: Instance] = "Shared", [StarterPlayer.StarterPlayerScripts :: Instance] = "Client" } do
		local other = parent:FindFirstChild(name .. suffix)
		if other then
			other:Destroy()
		end
	end
end

return function(copy: "Dev" | "Live"): boolean
	return live == (copy == "Live")
end
