--!strict
-- Which of the place's two copies of the code runs, one for the whole server. Dev is src/, what is being
-- worked on; Live is live/, the frozen copy the public gets (tools/promote.py makes it). The two entry
-- scripts of each copy ask here first and stop when it is not their turn, so publishing the place never
-- releases anything from src/.
-- Outside Studio Dev runs only in a reserved server, and only TESTER gets into one: joining any public
-- server sends them on to a new one of their own. (A reserved server needs an access code that only this
-- script makes; a private server somebody bought has an owner, and is Live.)
-- To play the public's copy in Studio: set the attribute PublicBuild = true on Workspace before Play.
-- Check: python tools/test_whichbuild.py

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local StarterPlayer = game:GetService("StarterPlayer")
local TeleportService = game:GetService("TeleportService")

local TESTER = 2342995728 -- nxmv3 (the id: a name can change hands)
local TRIES = 5

if RunService:IsClient() and RunService:IsRunning() then -- the server decides, a client cannot tell reserved servers
	while script:GetAttribute("Build") == nil do
		script:GetAttributeChangedSignal("Build"):Wait()
	end
	local build = script:GetAttribute("Build")
	return function(copy: "Dev" | "Live"): boolean
		return build == copy
	end
end

local live
if RunService:IsStudio() then
	live = workspace:GetAttribute("PublicBuild") == true
else
	live = not (game.PrivateServerId ~= "" and game.PrivateServerOwnerId == 0)
end

local function toDev(player: Player)
	local options = Instance.new("TeleportOptions")
	for _ = 1, TRIES do
		local ok, err = pcall(function()
			if options.ReservedServerAccessCode == "" then
				options.ReservedServerAccessCode = (TeleportService:ReserveServerAsync(game.PlaceId))
			end
			TeleportService:TeleportAsync(game.PlaceId, { player }, options)
		end)
		if not ok then
			warn("WhichBuild: no dev server:", err)
		end
		task.wait(if ok then 20 else 3) -- a teleport that failed on the way leaves them here: again
		if not player.Parent then
			return
		end
	end
end

if RunService:IsServer() and RunService:IsRunning() then
	script:SetAttribute("Build", if live then "Live" else "Dev")
	-- the other copy is not sent to the players
	local suffix = if live then "" else "Live"
	for parent, name in { [ReplicatedStorage :: Instance] = "Shared", [StarterPlayer.StarterPlayerScripts :: Instance] = "Client" } do
		local other = parent:FindFirstChild(name .. suffix)
		if other then
			other:Destroy()
		end
	end

	if not RunService:IsStudio() then
		local function onJoin(player: Player)
			if live and player.UserId == TESTER then
				task.spawn(toDev, player)
			elseif not live and player.UserId ~= TESTER then
				player:Kick("This server is closed.")
			end
		end
		Players.PlayerAdded:Connect(onJoin)
		for _, player in Players:GetPlayers() do
			onJoin(player)
		end
	end
end

return function(copy: "Dev" | "Live"): boolean
	return live == (copy == "Live")
end
