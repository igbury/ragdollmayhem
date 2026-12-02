-- R held (client/MapReset): the map the player is on goes back to how the server built it, as if they had
-- just joined. The map's damage is mended at once (Map.reset), its dummies and bodies go and the start ones
-- come back (restock), the player's own rides, built blocks, C4, mines and rifts go, the stars are cleared,
-- and the player respawns at the map's spawn. Not while someone else plays that map (it is theirs too),
-- in the tutorial, or while a disaster holds the map. The client fades to black around it.
local Players = game:GetService("Players")

local MapReset = {}

local COOLDOWN = 5 -- s between two resets of one player

local K: any -- MapReset.start
local last: { [Player]: number } = {}

-- The map a spot is on: the one whose spawn is nearest (the maps lie hundreds of studs apart).
local function mapAt(position: Vector3): string?
	local best, bestDistance = nil, math.huge
	for name, cf in K.spawns do
		local distance = (cf.Position - position).Magnitude
		if distance < bestDistance then
			best, bestDistance = name, distance
		end
	end
	return best
end

-- nil once done, else why not (shown to the player).
function MapReset.run(player: Player): string?
	local map = player:GetAttribute("Map")
	if not map or not K.spawns[map] then
		return "Pick a map first."
	elseif player:GetAttribute("Tutorial") then
		return "Finish the tutorial first."
	elseif K.Map.holds > 0 then
		return "Wait for the disaster to end."
	elseif os.clock() - (last[player] or -math.huge) < COOLDOWN then
		return "Wait a moment."
	end
	for _, other in Players:GetPlayers() do
		if other ~= player and other:GetAttribute("Map") == map then
			return `{other.DisplayName} is on this map too.`
		end
	end
	last[player] = os.clock()
	-- theirs: rides, blocks, C4 and mines, rifts, stars
	K.clearPlayer(player)
	-- the map's dummies and bodies (not the boxers or Downtown's cyclists: their modules keep them)
	for model, d in table.clone(K.dummies) do
		local torso = model:FindFirstChild("UpperTorso") :: BasePart?
		if not d.ring and not d.riding and not model:GetAttribute("TutorialFor")
			and mapAt(if torso then torso.Position else model:GetPivot().Position) == map then
			model:Destroy()
		end
	end
	for _, gib in K.gibs:GetChildren() do
		local at = if gib:IsA("BasePart") then gib.Position elseif gib:IsA("Model") then gib:GetPivot().Position else nil
		if at and mapAt(at) == map then
			gib:Destroy()
		end
	end
	K.Map.reset()
	K.restock(map)
	player:LoadCharacter() -- (init.server CharacterAdded puts it at the map's spawn)
	return nil
end

-- K = {
--   spawns: { [map]: CFrame }, dummies: { [Model]: d }, gibs: Folder, Map: the Map module,
--   clearPlayer: (Player) -> () (their rides, blocks, C4, mines, rifts, stars),
--   restock: (map) -> () (the dummies the server puts on that map at start),
-- }
function MapReset.start(deps)
	K = deps
	Players.PlayerRemoving:Connect(function(player)
		last[player] = nil
	end)
end

return MapReset
