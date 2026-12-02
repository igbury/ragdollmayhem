--!strict
-- Which of the place's copies of the code runs, one for the whole server. Dev is src/, what is being
-- worked on; Live is live/, the frozen copy the public gets (tools/promote.py makes it); Old is old/, the
-- public's copy until RELEASE, when Live takes over by itself: servers started from then on run Live, and
-- an Old server still running sends its players on to a new one. The two entry scripts of each copy ask
-- here first and stop when it is not their turn, so publishing the place never releases anything from src/.
-- Once RELEASE has passed and the place is published again, old/ and its project.json lines can go.
-- Outside Studio Dev runs only in a reserved server, and only TESTER gets into one: joining any public
-- server sends them on to a new one of their own. (A reserved server needs an access code that only this
-- script makes; a private server somebody bought has an owner, and is Live.)
-- To play the public's copy in Studio: set the attribute PublicBuild = true on Workspace before Play; it is
-- Old or Live by the clock, which a Workspace attribute Clock (unix seconds) stands in for there.
-- Check: python tools/test_whichbuild.py

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local StarterPlayer = game:GetService("StarterPlayer")
local TeleportService = game:GetService("TeleportService")

local TESTER = 2342995728 -- nxmv3 (the id: a name can change hands)
local TRIES = 5
local RELEASE = 1796396400 -- 2026-12-04 16:00 Polish time (CET = UTC+1, so 15:00 UTC)
local SUFFIX = { Dev = "", Live = "Live", Old = "Old" } -- of each copy's folders (Shared, Client)

if RunService:IsClient() and RunService:IsRunning() then -- the server decides, a client cannot tell reserved servers
	while script:GetAttribute("Build") == nil do
		script:GetAttributeChangedSignal("Build"):Wait()
	end
	local build = script:GetAttribute("Build")
	return function(copy: "Dev" | "Live" | "Old"): boolean
		return build == copy
	end
end

local now = if RunService:IsStudio() then workspace:GetAttribute("Clock") or os.time() else os.time()
local public = if now >= RELEASE then "Live" else "Old"
local build
if RunService:IsStudio() then
	build = if workspace:GetAttribute("PublicBuild") == true then public else "Dev"
else
	build = if game.PrivateServerId ~= "" and game.PrivateServerOwnerId == 0 then "Dev" else public
end
local live = build ~= "Dev"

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
	script:SetAttribute("Build", build)
	-- the other copies are not sent to the players
	for parent, name in { [ReplicatedStorage :: Instance] = "Shared", [StarterPlayer.StarterPlayerScripts :: Instance] = "Client" } do
		for copy, suffix in SUFFIX do
			local other = parent:FindFirstChild(name .. suffix)
			if copy ~= build and other then
				other:Destroy()
			end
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

		if build == "Old" then -- at RELEASE: everyone on to a new server, which runs Live (max players is 1)
			task.delay(RELEASE - os.time(), function()
				for _, player in Players:GetPlayers() do
					task.spawn(function()
						pcall(TeleportService.TeleportAsync, TeleportService, game.PlaceId, { player })
						task.wait(20) -- a teleport can also fail on the way
						if player.Parent then
							player:Kick("The update is out! Rejoin to play it.")
						end
					end)
				end
			end)
		end
	end
end

return function(copy: "Dev" | "Live" | "Old"): boolean
	return build == copy
end
