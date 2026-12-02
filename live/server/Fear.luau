-- Kill memory: every dummy, the ones spawned later too, knows how many a player has killed lately
-- (player attribute "Fear", counted by the main script's kill()). Zombies and the tutorial's dummies
-- do not count. Nothing killed for FORGET_AFTER seconds and one kill is forgotten every FORGET_EVERY.
--  * CIVILIANS kills: anyone who sees the player runs from them, screaming;
--  * POLICE kills: the cops too. With PLAYER DAMAGE off (the default) they run like everyone else;
--    with it on they stand their ground but only shove the player off (the "shove" move), no blows.
-- Hooligans (bat) never run, nor do zombies; cops and soldiers sent by Wanted keep hunting.
local Players = game:GetService("Players")
local Settings = require(game:GetService("ReplicatedStorage").SharedLive.Settings)

local Fear = {}

local CIVILIANS, POLICE = 3, 5 -- kills
local FORGET_AFTER, FORGET_EVERY = 60, 10 -- seconds
Fear.SIGHT = 35 -- studs: how near a feared player has to be to send a dummy running

local LINES = {
	"AAAAH! It's THEM!", "RUN FOR YOUR LIVES!", "Not me! Please, not me!", "That's the one! RUN!",
	"I don't wanna be next!", "MOMMY!", "Somebody call the police!", "Stay away from me!",
}
local COP_LINES = { "I'm not paid enough for this!", "Backup! I need BACKUP!", "Nope! Not this one!", "Retreat! RETREAT!" }

local lastKill = {} -- [player] = os.clock()

function Fear.kill(player: Player)
	player:SetAttribute("Fear", (player:GetAttribute("Fear") or 0) + 1)
	lastKill[player] = os.clock()
end

-- How dummy `d` takes `player` now: nil (as it would anyway), "flee" or "shove" (a cop, PLAYER DAMAGE on).
function Fear.of(player: Player, d): string?
	if d.zombie or d.gear == "Bat" or d.hunt or d.ring or d.team then
		return nil
	end
	local kills = player:GetAttribute("Fear") or 0
	if not d.law then
		return if kills >= CIVILIANS then "flee" else nil
	end
	if kills < POLICE then
		return nil
	end
	return if Settings.get(player, "PlayerHarm") then "shove" else "flee"
end

-- Anyone feared at all: dummies only look for a player to run from when this is true.
function Fear.any(): boolean
	for _, player in Players:GetPlayers() do
		if (player:GetAttribute("Fear") or 0) >= CIVILIANS then
			return true
		end
	end
	return false
end

function Fear.line(d): string
	local lines = if d.law then COP_LINES else LINES
	return lines[math.random(#lines)]
end

Players.PlayerRemoving:Connect(function(player)
	lastKill[player] = nil
end)

task.spawn(function()
	while true do
		task.wait(FORGET_EVERY)
		for player, at in lastKill do
			if os.clock() - at > FORGET_AFTER then
				local n = (player:GetAttribute("Fear") or 0) - 1
				player:SetAttribute("Fear", math.max(n, 0))
				if n <= 0 then
					lastKill[player] = nil
				end
			end
		end
	end
end)

return Fear
