-- Weapon progression, shared by the server (server/Progress: it pays for kills and sells weapons) and
-- the client (WeaponBar / Arsenal: locks, prices, buying). A player starts with START; every kill pays
-- KILL_CASH by kind (2X CASH doubles it), and every other weapon is bought for its PRICE, in any order. Bought
-- weapons are kept as "Own<id>" attributes, the balance as "Cash", both saved by server/Progress.
-- GROUP weapons are not for sale: only joining the game's group unlocks them (InGroup, server/Progress).
-- The kill counters below (Kills, RangedKills, ThrownKills) stay as stats and for the analytics funnels.
local Weapons = require(script.Parent:WaitForChild("Weapons"))
local Shop = require(script.Parent:WaitForChild("Shop")) -- ALL WEAPONS and the other passes unlock too
local Release = require(script.Parent:WaitForChild("Release")) -- the update's new things wait for its time

local Progression = {}

-- the bat and the tomato too, so the first minutes have more than fists to play with (2026-11-23);
-- everything else is bought, the pistol too (the tutorial's kill pays for it and teaches buying)
Progression.START = { Fists = true, Bat = true, Tomato = true }
Progression.CASH = "Cash"
-- cash a kill pays, by what it took (counters below): melee is the hardest, an explosive can take several;
-- anime: an ability (the Anime Pack; its kills come in as "Ability", main server script)
Progression.KILL_CASH = { kills = 15, ranged = 10, thrown = 5, anime = 10 }
-- times that for a dummy of this Kind (the hooligans fight back with a bat); paid rounded to whole cash
Progression.KIND_CASH = { Hooligan = 1.1 }
-- (a dummy put down with the Toolbox pays only a share of it, Shop.SANDBOX.spawnCash: Progression.cash)
-- KILL COMBO: kills that pay within `window` s of the last one make a streak (server/Progress.credit); the
-- 2nd kill on pays `bonus` more per kill before it, up to `max` of them: x2 +25% .. x5 and on +100%
Progression.COMBO = { window = 4, bonus = 0.25, max = 4 }
-- [weapon id] = cash. A pacing sim (cheapest first, 3 kills/min with fists up to 8 with the top weapons,
-- ~11$ a kill) gave: a buy every 1-4 min for the first 20 min, everything in ~5 h, ~2.5 h with 2X CASH.
-- The cheap melee weapons were then pushed up between the early guns and explosives, so the first buys
-- alternate ranged / melee / explosive (2026-11-22; the sim not rerun: the first buys take about twice as long).
-- Then mid game (Lasso..Shotgun) went up ~1.5x and late game (Boilgun..Rocket) 2x, so the cash packs
-- (shared/Shop) have something to shorten. End game (Boilgun..Rocket) then went to 5000-6000: more than
-- the 2500 pack, so short of cash they open the 6000 one. Everything ~12 h now, ~6 h with 2X CASH (2026-11-25, not rerun).
-- 2026-12-01: the items with their own game pass (shared/Shop) went to 5000+ so the pass is the quick way in.
-- 2026-12-04: weapons (not the rides) cheaper with the KILL COMBO: the first 18 hand-set so a new player buys
-- 2 in the first minute and one every ~2 min at 10 min (~45-60$/min); the rest x0.6 (pass items 3000+).
-- ponytail: kill rates are guesses; retune once Analytics shows real kills per minute
Progression.PRICE = {
	Handgun = 5,
	Bat = 30,
	Tomato = 60,
	Crowbar = 25,
	Bow = 50,
	Axe = 60,
	Grenade = 70,
	Spear = 80,
	Knife = 100,
	Revolver = 110,
	Sledgehammer = 120,
	Molotov = 140,
	BoxingGloves = 170,
	Lightsaber = 3000,
	TNT = 200,
	Lasso = 420,
	Taser = 450,
	Pan = 480,
	Chainsaw = 510,
	C4 = 540,
	Landmine = 600,
	Katana = 630,
	Rifle = 690,
	Harpoon = 720,
	Grapple = 780,
	Gravgun = 900,
	BalloonGun = 540,
	NailGun = 960,
	ShrinkRay = 1320,
	GrowRay = 1440,
	Balloon = 180,
	LeafBlower = 660,
	Shotgun = 870,
	Boilgun = 3900,
	Sniper = 4200,
	Flamethrower = 4200,
	Extinguisher = 480,
	Binoculars = 240,
	Magnet = 840,
	RocketBoots = 1200,
	GrenadeLauncher = 4800,
	-- the serum syringes (server/Serums): utility toys, priced like the balloons; the zombie and the bomb
	-- (a kill and a blast) at the top (2026-11-27)
	SleepSyringe = 90,
	SpeedSyringe = 150,
	JellySyringe = 220,
	HeliumSyringe = 270,
	ShrinkSyringe = 420,
	GiantSyringe = 480,
	FireSyringe = 660,
	ExplosiveSyringe = 840,
	ZombieSyringe = 960,
	-- the rides (client/Arsenal RIDES, server/Bike): bought like a weapon, then spawned from their card
	Scooter = 500,
	Bike = 900,
	Moto = 2500,
	RedCoupe = 4000,
	MonsterTruck = 8000,
	Chopper = 9000,
	MegaDozer = 30000, -- nothing stops it: the dearest thing there is
}
Progression.GROUP = { Frostgun = true } -- only for joining the group
-- [weapon id] = kills (the Kills attribute, saved): the MEDIC tools that were free unlock by kill count, not cash
Progression.KILLS = { Bandage = 10, Cast = 25, HealSyringe = 50, DeathSyringe = 100 }

function Progression.own(id: string): string
	return "Own" .. id
end

-- the player attribute each counter is kept in, and how a lock names it
Progression.ATTRIBUTE = { kills = "Kills", ranged = "RangedKills", thrown = "ThrownKills" }
Progression.GROUP_ATTRIBUTE = "InGroup"
Progression.GROUP_NEED = "JOIN THE GROUP"

local RANGED = { gun = true, bow = true, knife = true }
local EXPLOSIVE = { thrown = true, rocket = true } -- the rocket launcher is an explosive, as in the Arsenal
local kindOf = {} -- [weapon id, its slash / heavy too] = kind
local tagOf = {} -- [weapon id] = its shop tag (Shop.UNLOCKS)
for _, w in Weapons do
	kindOf[w.id] = w.kind
	tagOf[w.id] = w.tag
	for _, sub in { w.slash, w.heavy, w.beam } do
		if sub then
			kindOf[sub.id] = sub.kind
		end
	end
end

-- The counters a kill with `weapon` (a Weapons id, or nil / "Body" / an ability) adds to.
function Progression.counters(weapon: string?): { string }
	local kind = weapon and kindOf[weapon]
	local out = { "kills" }
	if kind and RANGED[kind] then
		table.insert(out, "ranged")
	elseif kind and EXPLOSIVE[kind] then
		table.insert(out, "thrown")
	end
	return out
end

-- What a kill with `weapon` of a dummy of `kind` (its Kind attribute) pays, 2X CASH aside and unrounded:
-- by the counter it adds to besides "kills", an ability by its own rate; `share`: the part a Toolbox one pays.
function Progression.cash(weapon: string?, kind: string?, share: number?): number
	local counters = Progression.counters(weapon)
	local base = if weapon == "Ability" then Progression.KILL_CASH.anime else Progression.KILL_CASH[counters[2] or "kills"]
	return base * (Progression.KIND_CASH[kind or ""] or 1) * (share or 1)
end

-- the extra share of a kill's cash the `streak`-th kill in a row pays (1: none)
function Progression.comboBonus(streak: number): number
	return math.clamp(streak - 1, 0, Progression.COMBO.max) * Progression.COMBO.bonus
end

-- nil when `player` may use weapon `id`, else what it still takes ("1000$", "25 KILLS" or GROUP_NEED).
function Progression.missing(player: Player, id: string): string?
	if Release.waits(id) then
		return Release.LOCKED_TEXT -- the update's new things open at Release.AT, for everyone
	end
	if Shop.unlocks(player, id) then
		return nil -- its own pass, or the VEHICLE PACK
	end
	if Progression.GROUP[id] then
		return if player:GetAttribute(Progression.GROUP_ATTRIBUTE) then nil else Progression.GROUP_NEED
	end
	local pass = Shop.PASS_ONLY[id]
	if pass then
		return if Shop.locked(player, pass) and not player:GetAttribute(Progression.own(id)) then Shop.item(pass).name else nil -- (theirs from before the pack: kept, Progress.keepOld)
	end
	local kills = Progression.KILLS[id]
	if kills then
		local short = not Shop.owns(player, "AllWeapons") and kills - (player:GetAttribute(Progression.ATTRIBUTE.kills) or 0)
		return if short and short > 0 then `{kills} KILLS` else nil
	end
	local price = Progression.PRICE[id]
	if not price or Progression.START[id] or player:GetAttribute(Progression.own(id)) then
		return nil -- not part of the progression (abilities), or theirs
	end
	local tagPass = tagOf[id] and Shop.UNLOCKS[tagOf[id]]
	if Shop.owns(player, "AllWeapons") or (tagPass and Shop.owns(player, tagPass)) then
		return nil
	end
	return `{price}$`
end

return Progression
