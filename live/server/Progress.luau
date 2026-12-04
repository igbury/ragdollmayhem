-- Cash, bought weapons and kill counters behind the weapon progression (shared/Progression has the
-- rules). They live on the player as attributes (Cash, Own<id>, Kills, RangedKills, ThrownKills), so the
-- client sees its locks change at once, and are saved in a DataStore: loaded on joining, written on leaving, every SAVE_EVERY while they
-- change, and when the server shuts down. Without DataStore access (Studio with API access off) they
-- only last the session.
local DataStoreService = game:GetService("DataStoreService")
local GroupService = game:GetService("GroupService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Progression = require(ReplicatedStorage.SharedLive.Progression)
local Shop = require(ReplicatedStorage.SharedLive.Shop)
local Settings = require(ReplicatedStorage.SharedLive.Settings)
local Stickers = require(ReplicatedStorage.SharedLive.Stickers)
local Funnels = require(script.Parent.Funnels)

local Progress = {}
-- Settings (shared/Settings; the toolbox SETTINGS page): attribute = its type. Saved as they are.
Progress.Funnels = Funnels -- reached through here by the main server script (its locals limit)
Progress.Stickers = Stickers -- the same
local GRACE = 300 -- seconds of play (StatPlaytime) before dummies hit a new player back

-- A player still in their first minutes: nothing hits them back yet (main script: hit, tomato).
function Progress.isNew(who: any): boolean
	return typeof(who) == "Instance" and who:IsA("Player") and (who:GetAttribute("StatPlaytime") or 0) < GRACE
end
Progress.Settings = Settings -- for the main server script, which is at Luau's 200-locals limit
Progress.SETTINGS = {}
for name, default in Settings.DEFAULTS do
	Progress.SETTINGS[name] = type(default)
end

local SAVE_EVERY = 60
local KEPT = "PacksKept" -- Progress.keepOld is done with them (saved as `packs`)
local KEEP = { Minigun = { "AllGuns", "AllWeapons" }, Rocket = { "AllExplosives", "AllWeapons" } } -- [weapon] = the passes that used to unlock it
local GROUP_CHECK = 15 -- seconds between membership checks for those not in the group yet
local GROUP_ID = if game.CreatorType == Enum.CreatorType.Group then game.CreatorId else 0
local ok, store = pcall(DataStoreService.GetDataStore, DataStoreService, "WeaponProgress1")
if not ok then
	warn("Progress: no DataStore, kills last this session only:", store)
	store = nil
end
-- The menu's STATS page (client/Menu), kept and saved with the counters. "add" stats sum up, "best"
-- ones keep the highest. StatThrow and StatWalked are in studs, StatPlaytime in seconds.
local STATS = { StatBones = "add", StatThrown = "add", StatWalked = "add", StatThrow = "best", StatPlaytime = "add" }
local PLAYTIME_STEP = 10
local WALK_STEP = 0.5 -- seconds between position samples for StatWalked
local WALK_MAX = 30 -- studs per sample above which it was not walking (a teleport, a respawn, a fling)
-- ponytail: the old kill-count unlocks, only to hand saves from before the cash (no `owned` in them)
-- the weapons they had; drop once those players have all been back
local LEGACY = {
	Handgun = { "kills", 1 }, Crowbar = { "kills", 5 }, Axe = { "kills", 10 }, Tomato = { "kills", 10 },
	Sledgehammer = { "kills", 15 }, BoxingGloves = { "kills", 20 }, Lasso = { "kills", 20 }, Pan = { "kills", 25 },
	Spear = { "kills", 40 }, Lightsaber = { "kills", 60 }, Chainsaw = { "kills", 80 }, Katana = { "kills", 100 },
	Bow = { "ranged", 15 }, Knife = { "ranged", 25 }, Revolver = { "ranged", 30 }, Taser = { "ranged", 40 },
	Rifle = { "ranged", 50 }, Harpoon = { "ranged", 60 }, Shotgun = { "ranged", 100 }, Boilgun = { "ranged", 120 },
	Sniper = { "ranged", 150 }, Flamethrower = { "ranged", 150 }, Minigun = { "ranged", 200 }, Rocket = { "ranged", 250 },
	Grenade = { "thrown", 15 }, Molotov = { "thrown", 25 }, TNT = { "thrown", 30 }, C4 = { "thrown", 40 },
	Landmine = { "thrown", 45 },
}
-- The daily reward: cash on the first visit of each (UTC) day after the tutorial, more for each day in
-- a row (day 1..7, then day 7's again); a missed day starts the streak over. Kept as DailyDay (the day
-- number it was last paid) and DailyStreak, saved; DailyCash / DailyNext are this session's pay and
-- tomorrow's, for the client's pop-up (client/TutorialHud).
local DAILY = { 20, 30, 40, 50, 60, 80, 100 }
local lastAt = {} -- [player] = where their root was at the last walk sample
local loaded = {} -- [player] = true once their saved counters are in (no save before that: it would wipe them)
local dirty = {} -- [player] = true: changed since the last save
local receipts = {} -- [player] = the last cash-pack receipt ids paid (Progress.grantCash), saved

-- The dev build saves apart ("Dev_"): live's load drops what live does not sell, and its next save would
-- lose it for good. The first dev visit starts from the public save (load).
local DEV = ReplicatedStorage.WhichBuild:GetAttribute("Build") == "Dev"
local function key(player: Player): string
	return (if DEV then "Dev_" else "") .. player.UserId
end

local function snapshot(player: Player)
	local data = {}
	for counter, attribute in Progression.ATTRIBUTE do
		data[counter] = player:GetAttribute(attribute) or 0
	end
	data.cash = player:GetAttribute(Progression.CASH) or 0
	data.owned = {}
	for id in Progression.PRICE do
		if player:GetAttribute(Progression.own(id)) then
			table.insert(data.owned, id)
		end
	end
	for id in Shop.PASS_ONLY do -- theirs from before its pack: they keep it
		if player:GetAttribute(Progression.own(id)) then
			table.insert(data.owned, id)
		end
	end
	data.stats = {}
	for stat in STATS do
		data.stats[stat] = player:GetAttribute(stat) or 0
	end
	data.tutorial = player:GetAttribute("Tutorial") == false -- done (server/Tutorial)
	data.hints = player:GetAttribute("HintsDone") == true -- the controls hints too
	data.ultFree = player:GetAttribute("UltFreeUsed") == true -- HEAVEN'S ARMORY's free use spent (server/HeavensArmory)
	data.settings = {}
	for name in Progress.SETTINGS do
		data.settings[name] = player:GetAttribute(name)
	end
	data.funnels = Funnels.save(player)
	data.daily = { day = player:GetAttribute("DailyDay"), streak = player:GetAttribute("DailyStreak") }
	data.stickers = {}
	for _, sticker in Stickers.LIST do
		if player:GetAttribute(Stickers.attribute(sticker.id)) then
			table.insert(data.stickers, sticker.id)
		end
	end
	data.packs = player:GetAttribute(KEPT) == true
	data.receipts = receipts[player]
	return data
end

local function save(player: Player)
	if not (store and loaded[player] and dirty[player]) then
		return
	end
	dirty[player] = nil
	local data = snapshot(player)
	local done, err = pcall(store.SetAsync, store, key(player), data)
	if not done then
		dirty[player] = true -- try again next round
		warn("Progress: save failed for", player.Name, err)
	end
end

-- The streak after a visit on `day` when the last paid one was `last` (nil: never): nil = paid today already.
local function streakAfter(last: number?, streak: number?, day: number): number?
	if last == day then
		return nil
	end
	return if last == day - 1 then (streak or 0) + 1 else 1
end

-- Pays today's daily reward if it is due (and the tutorial is done: it waits for that).
function Progress.daily(player: Player)
	if player:GetAttribute("Tutorial") ~= false or not player:GetAttribute("ProgressLoaded") then
		return
	end
	local day = os.time() // 86400
	local streak = streakAfter(player:GetAttribute("DailyDay"), player:GetAttribute("DailyStreak"), day)
	if not streak then
		return
	end
	local cash = DAILY[math.min(streak, #DAILY)]
	player:SetAttribute("DailyDay", day)
	player:SetAttribute("DailyStreak", streak)
	player:SetAttribute("DailyNext", DAILY[math.min(streak + 1, #DAILY)])
	player:SetAttribute(Progression.CASH, (player:GetAttribute(Progression.CASH) or 0) + cash)
	player:SetAttribute("DailyCash", cash) -- last: the client shows the pop-up on this one
	dirty[player] = true
end

-- once loaded: the daily reward now, or as soon as the tutorial is done
local function watchDaily(player: Player)
	player:GetAttributeChangedSignal("Tutorial"):Connect(function()
		Progress.daily(player)
	end)
	Progress.daily(player)
end

-- A save from before the packs took these out of the passes: whoever owns the pass when they first come
-- back gets the weapon as their own. `owns(pass id)` may fail: then not marked, tried again next visit.
function Progress.keepOld(player: Player, owns: (number) -> boolean)
	local theirs = {}
	for id, keys in KEEP do
		for _, pass in keys do
			local done, has = pcall(owns, Shop.item(pass).pass)
			if not done then
				warn("Progress: pass check failed for", player.Name, pass, has)
				return
			end
			theirs[id] = theirs[id] or has
		end
	end
	for id, has in theirs do
		if has then
			player:SetAttribute(Progression.own(id), true)
		end
	end
	player:SetAttribute(KEPT, true)
	dirty[player] = true
end

local function load(player: Player)
	receipts[player] = {}
	for _, attribute in Progression.ATTRIBUTE do
		player:SetAttribute(attribute, player:GetAttribute(attribute) or 0)
	end
	for stat in STATS do
		player:SetAttribute(stat, player:GetAttribute(stat) or 0)
	end
	player:SetAttribute(Progression.CASH, player:GetAttribute(Progression.CASH) or 0)
	if not store then
		loaded[player] = true
		player:SetAttribute("Tutorial", true) -- nothing saved: every session starts with it
		player:SetAttribute("HintsDone", false)
		player:SetAttribute("ProgressLoaded", true)
		Funnels.load(player, nil)
		watchDaily(player)
		return
	end
	local done, data = pcall(store.GetAsync, store, key(player))
	if done and data == nil and DEV then
		done, data = pcall(store.GetAsync, store, tostring(player.UserId))
	end
	if not done then
		warn("Progress: load failed for", player.Name, data) -- not marked loaded: this session never saves over it
		player:SetAttribute("Tutorial", true)
		player:SetAttribute("HintsDone", false)
		player:SetAttribute("ProgressLoaded", true) -- the client stops waiting for it all the same
		Funnels.load(player, nil) -- this session's only: it is never saved
		watchDaily(player)
		return
	end
	if player.Parent and type(data) == "table" then
		for counter, attribute in Progression.ATTRIBUTE do
			-- kills made while loading add to the saved ones
			player:SetAttribute(attribute, (player:GetAttribute(attribute) or 0) + (tonumber(data[counter]) or 0))
		end
		player:SetAttribute(Progression.CASH, player:GetAttribute(Progression.CASH) + (tonumber(data.cash) or 0))
		if type(data.owned) == "table" then
			for _, id in data.owned do
				if Progression.PRICE[id] or Shop.PASS_ONLY[id] then
					player:SetAttribute(Progression.own(id), true)
				end
			end
		else -- a save from the kill-count unlocks: keep what it had unlocked
			for id, rule in LEGACY do
				if (tonumber(data[rule[1]]) or 0) >= rule[2] then
					player:SetAttribute(Progression.own(id), true)
				end
			end
			dirty[player] = true
		end
		if type(data.receipts) == "table" then
			for _, id in data.receipts do
				if type(id) == "string" then
					table.insert(receipts[player], id)
				end
			end
		end
		if type(data.daily) == "table" and tonumber(data.daily.day) and tonumber(data.daily.streak) then
			player:SetAttribute("DailyDay", tonumber(data.daily.day))
			player:SetAttribute("DailyStreak", tonumber(data.daily.streak))
		end
		if type(data.stickers) == "table" then
			for _, id in data.stickers do
				if type(id) == "string" and Stickers.get(id) then
					player:SetAttribute(Stickers.attribute(id), true)
				end
			end
		end
		local saved = type(data.stats) == "table" and data.stats or {}
		for stat, how in STATS do
			local have, old = player:GetAttribute(stat) or 0, tonumber(saved[stat]) or 0
			player:SetAttribute(stat, if how == "add" then have + old else math.max(have, old))
		end
	end
	player:SetAttribute("Tutorial", not (type(data) == "table" and data.tutorial == true))
	player:SetAttribute("HintsDone", type(data) == "table" and data.hints == true)
	if type(data) == "table" and data.ultFree == true then
		player:SetAttribute("UltFreeUsed", true)
	end
	local settings = type(data) == "table" and type(data.settings) == "table" and data.settings or {}
	for name, kind in Progress.SETTINGS do
		if type(settings[name]) == kind and player:GetAttribute(name) == nil then -- not changed while loading
			player:SetAttribute(name, settings[name])
		end
	end
	if type(data) == "table" and not data.packs then
		task.spawn(Progress.keepOld, player, function(pass: number)
			return game:GetService("MarketplaceService"):UserOwnsGamePassAsync(player.UserId, pass)
		end)
	else
		player:SetAttribute(KEPT, true) -- done, or a new player: nothing to keep
	end
	loaded[player] = true
	player:SetAttribute("ProgressLoaded", true)
	Funnels.load(player, type(data) == "table" and data.funnels)
	watchDaily(player)
end

-- `player` killed a dummy of `kind` (its Kind attribute; `share`: its Spawned attribute, the part of the
-- cash a Toolbox one pays, Shop.SANDBOX.spawnCash) with `weapon` (a Weapons id; nil, "Body" or "Ability"
-- count as a plain kill). Pays Progression.cash(weapon, kind, share), Shop.KO_WORTH times that with 2X KO,
-- plus the KILL COMBO bonus (Progression.COMBO), rounded to whole cash; the counters take the real kill.
-- Returns the cash paid and the kill's place in the streak (1: no combo).
local streaks = {} -- [Player] = { n = kills in the streak, at = os.clock() of the last }
function Progress.credit(player: Player, weapon: string?, kind: string?, share: number?): (number, number)
	local now, last = os.clock(), streaks[player]
	local streak = if last and now - last.at <= Progression.COMBO.window then last.n + 1 else 1
	streaks[player] = { n = streak, at = now }
	local paid = math.round(Progression.cash(weapon, kind, share) * (1 + Progression.comboBonus(streak))
		* (Shop.owns(player, "DoubleKO") and Shop.KO_WORTH or 1))
	player:SetAttribute(Progression.CASH, (player:GetAttribute(Progression.CASH) or 0) + paid)
	for _, counter in Progression.counters(weapon) do
		local attribute = Progression.ATTRIBUTE[counter]
		player:SetAttribute(attribute, (player:GetAttribute(attribute) or 0) + 1)
	end
	Funnels.kill(player, weapon)
	if paid > 0 then
		Funnels.first(player, "FirstReward")
	end
	dirty[player] = true
	local kills = player:GetAttribute(Progression.ATTRIBUTE.kills) or 0
	if kills >= 10 then
		Progress.sticker(player, "ko10")
	end
	if kills >= 100 then
		Progress.sticker(player, "ko100")
	end
	return paid, streak
end

-- `player` did what sticker `id` (shared/Stickers) asks: the first time (and not in the tutorial) it is
-- theirs, with its cash. The client sees the "Sticker<id>" attribute come in and shows it.
function Progress.sticker(player: Player?, id: string)
	local sticker = Stickers.get(id)
	if typeof(player) ~= "Instance" or not player:IsA("Player") or not sticker or player:GetAttribute("Tutorial") ~= false then
		return
	end
	local attribute = Stickers.attribute(id)
	if player:GetAttribute(attribute) then
		return
	end
	player:SetAttribute(attribute, true)
	player:SetAttribute(Progression.CASH, (player:GetAttribute(Progression.CASH) or 0) + sticker.cash)
	local count = 0
	for _, each in Stickers.LIST do
		if player:GetAttribute(Stickers.attribute(each.id)) then
			count += 1
		end
	end
	Funnels.sticker(player, id, count)
	dirty[player] = true
end

-- One more of a summed stat (StatBones, StatThrown).
function Progress.add(player: Player, stat: string, amount: number?)
	player:SetAttribute(stat, (player:GetAttribute(stat) or 0) + (amount or 1))
	dirty[player] = true
end

-- A new record for a "best" stat (StatThrow), if it beats the old one.
function Progress.best(player: Player, stat: string, value: number)
	if value > (player:GetAttribute(stat) or 0) then
		player:SetAttribute(stat, value)
		dirty[player] = true
	end
end

-- Something to save has changed for `player` (the tutorial done).
function Progress.touch(player: Player)
	dirty[player] = true
end

-- Whether `player` has weapon `id` unlocked (the server's check on equipping it).
function Progress.has(player: Player, id: string): boolean
	return Progression.missing(player, id) == nil
end

-- `player` buys weapon `id` (the client's "buy" action, so anything may come in): true when it is theirs now.
function Progress.buy(player: Player, id: any): boolean
	local price = type(id) == "string" and Progression.PRICE[id]
	local cash = player:GetAttribute(Progression.CASH) or 0
	local waits = type(id) == "string" and require(game:GetService("ReplicatedStorage").SharedLive.Release).waits(id)
	if not price or waits or not player:GetAttribute("ProgressLoaded") or Progression.missing(player, id) == nil or cash < price then
		return false -- not for sale, saves not in yet, already theirs, or too poor
	end
	player:SetAttribute(Progression.CASH, cash - price)
	player:SetAttribute(Progression.own(id), true)
	dirty[player] = true
	Funnels.bought(player, id, price)
	Progress.sticker(player, "buy") -- not the tutorial's pistol: Progress.sticker skips the tutorial
	return true
end

-- A cash pack bought (server/Shop's ProcessReceipt): true once `cash` for `receipt` is saved, so Roblox
-- may stop retrying; false = not yet (saves not in, or the save failed: Roblox asks again later).
-- The receipt ids paid go in the save too, so a retry after a save that did go through pays nothing.
local RECEIPTS_KEPT = 50
function Progress.grantCash(player: Player, cash: number, receipt: string): boolean
	if not loaded[player] then
		if game:GetService("RunService"):IsStudio() and player:GetAttribute("ProgressLoaded") then
			-- Studio's load fails without API access, and its test purchases are free: this session's only
			player:SetAttribute(Progression.CASH, (player:GetAttribute(Progression.CASH) or 0) + cash)
			return true
		end
		return false -- not loaded (or the load failed): nothing here may be saved, Roblox retries later
	end
	local paid = receipts[player]
	if not table.find(paid, receipt) then
		table.insert(paid, receipt)
		if #paid > RECEIPTS_KEPT then
			table.remove(paid, 1)
		end
		player:SetAttribute(Progression.CASH, (player:GetAttribute(Progression.CASH) or 0) + cash)
		dirty[player] = true
	end
	if not store then
		return true -- Studio without API access: this session's only
	end
	save(player)
	return not dirty[player]
end

-- InGroup (shared/Progression's group rule): GetGroupsAsync, not IsInGroup, which caches a "no"
-- for the whole session and would miss someone joining mid-game.
local function checkGroup(player: Player)
	local ok, groups = pcall(GroupService.GetGroupsAsync, GroupService, player.UserId)
	if not ok then
		return
	end
	for _, g in groups do
		if g.Id == GROUP_ID then
			player:SetAttribute(Progression.GROUP_ATTRIBUTE, true)
			return
		end
	end
end

function Progress.start()
	Funnels.changed = Progress.touch
	for _, player in Players:GetPlayers() do
		task.spawn(load, player)
	end
	Players.PlayerAdded:Connect(load)
	Players.PlayerRemoving:Connect(function(player)
		save(player)
		loaded[player], dirty[player], lastAt[player], receipts[player], streaks[player] = nil, nil, nil, nil, nil
		Funnels.forget(player)
	end)
	game:BindToClose(function()
		for _, player in Players:GetPlayers() do
			task.spawn(save, player)
		end
		task.wait(2)
	end)
	task.spawn(function()
		-- ponytail: polls non-members every GROUP_CHECK s; a client remote after the join prompt if 15 s feels slow
		while GROUP_ID ~= 0 do
			for _, player in Players:GetPlayers() do
				if not player:GetAttribute(Progression.GROUP_ATTRIBUTE) then
					task.spawn(checkGroup, player)
				end
			end
			task.wait(GROUP_CHECK)
		end
	end)
	task.spawn(function() -- distance walked: on foot on the ground in a map (not ragdolled, seated or flying)
		while true do
			task.wait(WALK_STEP)
			for _, player in Players:GetPlayers() do
				local char = player.Character
				local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
				local humanoid = char and char:FindFirstChildOfClass("Humanoid")
				local was = lastAt[player]
				lastAt[player] = root and root.Position
				if not (root and humanoid and was and player:GetAttribute("ProgressLoaded") and player:GetAttribute("Map")) then
					continue
				end
				if humanoid.Sit or humanoid.FloorMaterial == Enum.Material.Air or char:GetAttribute("Ragdolled") then
					continue
				end
				local step = ((root.Position - was) * Vector3.new(1, 0, 1)).Magnitude
				if step > 0.2 and step < WALK_MAX then
					Progress.add(player, "StatWalked", step)
				end
			end
		end
	end)
	task.spawn(function() -- playtime counts only in a map, not in the menu
		while true do
			task.wait(PLAYTIME_STEP)
			for _, player in Players:GetPlayers() do
				if player:GetAttribute("ProgressLoaded") and player:GetAttribute("Map") then
					Progress.add(player, "StatPlaytime", PLAYTIME_STEP)
				end
			end
		end
	end)
	task.spawn(function()
		while true do
			task.wait(SAVE_EVERY)
			for player in dirty do
				save(player)
			end
		end
	end)
end

return Progress
