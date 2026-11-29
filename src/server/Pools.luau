--!strict
-- The three garden pools in a row north of the launch ramp, between the ruins (assets/pool, put in the place by its
-- install.luau): jump them off the ramp, or throw someone in.
--  * Acid eats a dummy where it lies, greener and greener, and dissolves the body;
--  * Lava sets it alight and throws it back out; a dead body stays in and burns away;
--  * Electric holds it down jerking for as long as it lies in there; nothing gets up out of it by itself.
-- Players are thrown out of all three (init.server's hazard, so PLAYER DAMAGE off leaves them be).
-- They do not break: Map's blasts find nothing to knock out a folder deeper than a structure's bricks.
local Players = game:GetService("Players")
local ServerStorage = game:GetService("ServerStorage")

local Pools = {}

local ROW = {
	{ kind = "Acid", at = Vector3.new(-35, 0, -222), sign = "ACID POOL", color = Color3.fromRGB(170, 255, 80) },
	{ kind = "Lava", at = Vector3.new(0, 0, -222), sign = "LAVA POOL", color = Color3.fromRGB(255, 130, 60) },
	{ kind = "Electric", at = Vector3.new(35, 0, -222), sign = "ELECTRIC POOL", color = Color3.fromRGB(110, 190, 255) },
}
local TURN = CFrame.Angles(0, math.pi / 2, 0) -- long side along the ramp's flight
-- the liquid, in studs before install.luau's SCALE (the room between the walls, from its BED to the waterline)
local INSIDE = Vector3.new(10.86, 0.79, 5.86)
local MIDDLE = 1.107 + INSIDE.Y / 2
local STEP = 0.1 -- s between looks into the pools
local OUT_AFTER = 0.6 -- s out of the liquid before getting back in counts as a new splash

local ACID_DAMAGE, ACID_MELT, ACID_MELT_ZOMBIE = 9, 6, 10 -- a tick; ticks until a dead body / a zombie dissolves
local LAVA_DAMAGE, LAVA_MELT = 12, 5
local SHOCK_DAMAGE = 4
local MELT_TIME = 2 -- s the body takes to go (client Fx "Dissolve")
local GREEN = Color3.fromRGB(126, 214, 60)

local K -- init.server's helpers: dummies, harm, kill, knockDown, release, addInjury, hazard, fx, Sfx, sign
local rng = Random.new()

local function liftOut(power: number, side: number): Vector3
	local a = rng:NextNumber(0, math.pi) -- never north: the map ends right behind the pools
	return Vector3.new(math.cos(a) * side, power, math.sin(a) * side)
end

local function bodyParts(model: Model): { BasePart }
	local parts = {}
	for _, p in model:GetChildren() do
		if p:IsA("BasePart") then
			table.insert(parts, p)
		end
	end
	return parts
end

-- What is in a pool: one entry per body while it stays in.
type Visit = { seen: number, nextTick: number, melt: number, going: boolean }

-- The body goes: it fades on the clients, then it is gone (a zombie is killed first: nothing else here does).
local function dissolve(d, kind: string, visit: Visit)
	visit.going = true
	if d.state ~= "Dead" then
		K.kill(d, "Dead: dissolved")
	end
	if d.heldBy then
		K.release(d, Vector3.zero)
	end
	local model = d.model
	K.fx:FireAllClients("Dissolve", nil, model, kind, MELT_TIME)
	local torso = model:FindFirstChild("UpperTorso") :: BasePart?
	if torso then
		K.Sfx.play({ K.Sfx.BOIL_SIZZLE, 0.8, 0.8 }, torso.Position)
	end
	task.delay(MELT_TIME, model.Destroy, model)
end

local DUMMY = {} -- [kind] = fn(d, visit) -> seconds to the next tick
function DUMMY.Acid(d, visit: Visit): number
	K.addInjury(d, "acid burns")
	for _, part in bodyParts(d.model) do
		part.Color = part.Color:Lerp(GREEN, 0.16)
	end
	if d.state ~= "Dead" then
		K.harm(d, ACID_DAMAGE, "acid")
		if d.state == "Dead" then
			d.cause = "Dead: dissolved"
		end
	end
	if d.state == "Dead" or d.zombie then
		visit.melt += 1
		if visit.melt >= (if d.state == "Dead" then ACID_MELT else ACID_MELT_ZOMBIE) then
			dissolve(d, "Acid", visit)
		end
	end
	return 0.5
end
function DUMMY.Lava(d, visit: Visit): number
	if d.state ~= "Dead" then
		K.hazard(d.model, LAVA_DAMAGE, liftOut(88, 30), "fire")
	else
		K.harm(d, 0, "fire")
		visit.melt += 1
		if visit.melt >= LAVA_MELT then
			dissolve(d, "Lava", visit)
		end
	end
	return 0.8
end
function DUMMY.Electric(d): number
	if d.heldBy or d.looseOwner then -- the server jerks it about: it has to own it
		K.release(d, Vector3.zero)
	end
	if d.state ~= "Dead" then
		K.addInjury(d, "electric shock")
		K.harm(d, SHOCK_DAMAGE, "shock")
		if d.state == "Dead" then
			d.cause = "Dead: electrocuted"
		end
	end
	if d.state ~= "Dead" then
		K.knockDown(d, 2.5, "Knocked down")
	end
	for _, part in bodyParts(d.model) do
		part.AssemblyAngularVelocity = rng:NextUnitVector() * 12
		part.AssemblyLinearVelocity += rng:NextUnitVector() * 4
	end
	local torso = d.model:FindFirstChild("UpperTorso") :: BasePart?
	if torso then
		K.fx:FireAllClients("Tase", nil, torso, 0.4)
	end
	return 0.45
end

local PLAYER = { -- damage, up, sideways, kind, s until the next
	Acid = { 10, 85, 32, nil, 1.6 },
	Lava = { 15, 90, 34, "fire", 1.4 },
	Electric = { 10, 85, 32, "shock", 3.2 }, -- longer than the knock-down, so they get a chance to climb out
}

local SPLASH = {} :: { [string]: { any } }

-- The dummy or the player's character a part belongs to (it may be in an accessory or a tool of theirs).
local function ownerOf(part: BasePart): Model?
	local model = part:FindFirstAncestorWhichIsA("Model")
	while model and not K.dummies[model] and not Players:GetPlayerFromCharacter(model) do
		model = model:FindFirstAncestorWhichIsA("Model")
	end
	return model
end

local function touch(pool, model: Model, at: Vector3, now: number)
	local visit: Visit? = pool.visits[model]
	local d = K.dummies[model]
	if not visit or now - visit.seen > OUT_AFTER then
		local fresh: Visit = { seen = now, nextTick = 0, melt = 0, going = false }
		if visit then -- back in: no sooner than its last tick allows, and no fresher than it was
			fresh.nextTick, fresh.melt, fresh.going = visit.nextTick, visit.melt, visit.going
		end
		visit = fresh
		pool.visits[model] = fresh
		K.fx:FireAllClients("PoolSplash", nil, at, pool.kind)
		K.Sfx.play(SPLASH[pool.kind], at)
	end
	local v = visit :: Visit
	v.seen = now
	if v.going or now < v.nextTick then
		return
	end
	if d then
		local torso = model:FindFirstChild("UpperTorso")
		if not torso or torso:FindFirstChild("BossBite") then -- in a boss's jaws
			return
		end
		v.nextTick = now + DUMMY[pool.kind](d, v)
		return
	end
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	local hurt = PLAYER[pool.kind]
	v.nextTick = now + hurt[5]
	if humanoid and not humanoid.SeatPart then
		K.hazard(model, hurt[1], liftOut(hurt[2], hurt[3]), hurt[4])
	end
end

function Pools.start(helpers)
	K = helpers
	SPLASH.Acid = { K.Sfx.BOIL_SIZZLE, 1.1, 0.8 }
	SPLASH.Lava = { K.Sfx.BOIL_BLAST, 0.75, 0.8 }
	SPLASH.Electric = { K.Sfx.TASER_ZAP, 0.9, 0.9 }
	local kit = ServerStorage:FindFirstChild("Pools")
	local map = workspace:FindFirstChild("Map")
	if not kit or not map then
		warn("no ServerStorage.Pools: run assets/pool/install.luau in Edit and save the place")
		return
	end
	local pools = {}
	for _, spec in ROW do
		local model = kit:FindFirstChild(spec.kind):Clone() :: Model
		model.Name = spec.kind .. "Pool"
		local scale, pivot = model:GetScale(), CFrame.new(spec.at) * TURN
		model:PivotTo(pivot)
		model.Parent = map
		local liquid = model:FindFirstChild("Liquid", true)
		local loop = if spec.kind == "Acid" then K.Sfx.BOIL_SIZZLE elseif spec.kind == "Lava" then K.Sfx.FIRE_BURNING_LOOP else nil
		if liquid and loop then
			K.Sfx.loop(liquid, loop, 0.22, 60)
		end
		K.sign(spec.sign, spec.at + Vector3.yAxis * (if spec.kind == "Lava" then 28 else 20), spec.color) -- staggered: side by side they overlap
		table.insert(pools, {
			kind = spec.kind, middle = pivot * CFrame.new(0, MIDDLE * scale, 0), size = INSIDE * scale,
			visits = setmetatable({}, { __mode = "k" }),
		})
	end
	local params = OverlapParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	task.spawn(function()
		while true do
			task.wait(STEP)
			local include = { workspace:FindFirstChild("Dummies") :: Instance }
			for _, player in Players:GetPlayers() do
				table.insert(include, player.Character :: Instance)
			end
			params.FilterDescendantsInstances = include
			local now = os.clock()
			for _, pool in pools do
				local done = {}
				for _, part in workspace:GetPartBoundsInBox(pool.middle, pool.size, params) do
					local model = ownerOf(part)
					if model and not done[model] then
						done[model] = true
						touch(pool, model, part.Position, now)
					end
				end
			end
		end
	end)
end

return Pools
