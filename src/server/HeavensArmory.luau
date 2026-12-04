--!strict
-- HEAVEN'S ARMORY on the server (rules: shared/HeavensArmory). Fills each player's bar from their hits
-- and knock-outs (init's hit and kill call `hit` and `ko`), and on the client's "fire" checks the bar,
-- the free use or the pass, and picks the target: the dummy they aimed at if it is alive and in RANGE,
-- else the nearest one in RANGE. The film then plays on their client (client/HeavensArmory) while the
-- character waits where it stood, anchored and untouchable (the "God" attribute, init's knockPlayer).
-- On "done" (or when the film should long be over) the target is knocked out on the map, credited to
-- the player like a kill, and the client lays the sword field where it fell.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Ult = require(ReplicatedStorage.Shared.HeavensArmory)
local Shop = require(ReplicatedStorage.Shared.Shop)

local HeavensArmory = {}

type Run = { d: any, char: Model, root: BasePart, wasGod: any, at: number }

local K: any -- start's helpers: dummies, kill, touch (Progress.touch), remote
local lastHit: { [Player]: number } = {}
local running: { [Player]: Run } = {}

local function charge(player: Player, amount: number)
	if not player.Parent or player:GetAttribute(Ult.ACTIVE) then
		return -- nothing fills the bar while its film plays
	end
	local now = player:GetAttribute(Ult.CHARGE)
	player:SetAttribute(Ult.CHARGE, math.min(Ult.FULL, (if type(now) == "number" then now else 0) + amount))
end

-- init's hit(): `who` is the culprit of a blow on a dummy (a Player, false or nil)
function HeavensArmory.hit(who: any)
	if typeof(who) ~= "Instance" or not who:IsA("Player") then
		return
	end
	local t = os.clock()
	if t - (lastHit[who] or 0) < Ult.HIT_GAP then
		return
	end
	lastHit[who] = t
	charge(who, Ult.HIT)
end

-- init's kill(): `by` knocked a dummy out
function HeavensArmory.ko(by: any)
	if typeof(by) == "Instance" and by:IsA("Player") then
		charge(by, Ult.KO)
	end
end

-- the free first use, else the pass
local function allowed(player: Player): boolean
	return player:GetAttribute(Ult.FREE_USED) ~= true or Shop.owns(player, Ult.PASS)
end

local function alive(d: any): boolean
	return d ~= nil and d.state ~= "Dead" and d.model.Parent ~= nil and not d.model:GetAttribute("TutorialFor")
end

local function rootOf(model: Model): BasePart?
	return (model:FindFirstChild("HumanoidRootPart") or model:FindFirstChild("UpperTorso")) :: BasePart?
end

local function pickTarget(from: Vector3, aimed: any): any
	if typeof(aimed) == "Instance" and aimed:IsA("Model") then
		local d = K.dummies[aimed]
		local r = d and rootOf(d.model)
		if alive(d) and r and (r.Position - from).Magnitude <= Ult.RANGE + 5 then -- a little slack for lag
			return d
		end
	end
	local best, bestDist = nil, Ult.RANGE
	for model, d in K.dummies do
		local r = rootOf(model)
		if r and alive(d) then
			local dist = (r.Position - from).Magnitude
			if dist < bestDist then
				best, bestDist = d, dist
			end
		end
	end
	return best
end

local function finish(player: Player)
	local run = running[player]
	if not run then
		return
	end
	running[player] = nil
	local d = run.d
	local body = rootOf(d.model)
	local at = if body then body.Position else run.root.Position
	if alive(d) then
		K.kill(d)
	end
	d.ultBy = nil
	if run.root.Parent then
		run.root.Anchored = false
	end
	if run.char.Parent then
		run.char:SetAttribute("God", run.wasGod)
	end
	if player.Parent then
		player:SetAttribute(Ult.ACTIVE, nil)
		K.remote:FireClient(player, "field", at)
	end
end

local function fire(player: Player, aimed: any)
	if running[player] or player:GetAttribute(Ult.ACTIVE) then -- (the latter: a SIGNATURE move's film too, server/Signature)
		return
	end
	local full = player:GetAttribute(Ult.CHARGE)
	if type(full) ~= "number" or full < Ult.FULL then
		return
	end
	local char = player.Character
	local humanoid = char and char:FindFirstChildOfClass("Humanoid")
	local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not (char and humanoid and root and humanoid.Health > 0) or humanoid.SeatPart then
		K.remote:FireClient(player, "busy") -- dead, or in a vehicle
		return
	end
	if not allowed(player) then
		K.remote:FireClient(player, "offer") -- the free use is spent: the client offers the pass
		return
	end
	local d = pickTarget(root.Position, aimed)
	if not d then
		K.remote:FireClient(player, "none") -- nobody near: the bar stays full
		return
	end
	if not Shop.owns(player, Ult.PASS) and player:GetAttribute(Ult.FREE_USED) ~= true then
		player:SetAttribute(Ult.FREE_USED, true)
		K.touch(player) -- saved (server/Progress)
	end
	player:SetAttribute(Ult.CHARGE, 0)
	player:SetAttribute(Ult.ACTIVE, true)
	local run: Run = { d = d, char = char, root = root, wasGod = char:GetAttribute("God"), at = os.clock() }
	running[player] = run
	d.ultBy = player -- init's blameOf: the KO is theirs even if something on the map is quicker than the film
	char:SetAttribute("God", true)
	root.Anchored = true
	K.remote:FireClient(player, "film", d.model)
	task.delay(Ult.LENGTH + Ult.GRACE, function()
		if running[player] == run then
			finish(player)
		end
	end)
end

-- deps: dummies (init's [Model] = data), kill (init's kill), touch (Progress.touch), remotes (the folder)
function HeavensArmory.start(deps: any)
	K = deps
	local remote = Instance.new("RemoteEvent")
	remote.Name = "HeavensArmory"
	remote.Parent = deps.remotes
	K.remote = remote
	remote.OnServerEvent:Connect(function(player: Player, what: any, arg: any)
		if what == "fire" then
			fire(player, arg)
		elseif what == "done" then
			local run = running[player]
			-- the film can be skipped to SKIP_TO, never shorter than what is left after that
			if run and os.clock() - run.at >= (Ult.LENGTH - Ult.SKIP_TO) * 0.8 then
				finish(player)
			end
		end
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		local run = running[player]
		if run then
			run.d.ultBy = nil
		end
		running[player] = nil
		lastHit[player] = nil
	end)
end

return HeavensArmory
