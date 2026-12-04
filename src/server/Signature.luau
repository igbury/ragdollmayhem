--!strict
-- SIGNATURE moves on the server (rules and numbers: shared/Signature). init's hit() asks here at every KO it is about to deal
-- (`ko`): one by a move's weapon and no other, and the chance is rolled. Won, the KO is held back while the key is up: the dummy
-- lies there, nothing that player does with that weapon finishes it, and unused, the KO comes as the key goes (`settle`). On "go"
-- the dummy and the player are held where they are, a spot for the film is picked (`place`: the nearest open one) and the film
-- plays on the player's client. Just before the dummy comes down the real body takes over: it is put where the film will have it
-- ("lift"), let go at `drop` as a limp body and knocked out, and as the film ends the player stands where the film left them.
local PathfindingService = game:GetService("PathfindingService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Signature = require(ReplicatedStorage.Shared.Signature)
local Bodies = require(ReplicatedStorage.Shared.SignatureBodies) :: { [string]: { parts: { [string]: CFrame }, velocity: Vector3 } }

local Server = {}

type Offer = { d: any, move: string, till: number, dead: boolean } -- dead: the KO held back was for good, not just out cold
type Run = { d: any, move: string, origin: CFrame?, char: Model, root: BasePart, wasGod: any, at: number, held: { BasePart }, lifted: boolean, thrown: boolean }

local K: any -- start's helpers: dummies, kill, down (init's knockDown), own (init's setOwner), remotes
local remote: RemoteEvent
local offers: { [Player]: Offer } = {}
local running: { [Player]: Run } = {}
local readyAt: { [Player]: number } = {}
local rolledAt: { [Model]: number } = setmetatable({}, { __mode = "k" }) :: any -- (each KO once, whoever's it is)
local otherAt: { [Model]: { [string]: number } } = setmetatable({}, { __mode = "k" }) :: any -- [move] = when a weapon not its own last hit the dummy

-- what the film takes on the map, in its own space (middle, size): its first shots, the last blow seen from the side, the body going up
local SHOTS: { { CFrame | Vector3 } } = {
	{ CFrame.new(-0.75, 3.8, -0.75), Vector3.new(6.5, 5.8, 12.5) },
	{ CFrame.new(4.75, 3.8, -3), Vector3.new(15.5, 6.2, 16) },
	{ CFrame.new(0, 11.6, -3), Vector3.new(5, 9.2, 10) },
}
-- where the lens looks past the two of them (from, way), and how far it wants to see there before a wall
local VIEWS = { { Vector3.new(0, 4, 3), Vector3.new(0.35, -0.02, 1) }, { Vector3.new(-1, 4, -1), Vector3.new(-1, 0.1, 0) }, { Vector3.new(-1, 6, -2), Vector3.new(-0.8, 0.6, -0.3) } }
local OPEN = 26
local TURNS = 12 -- ways round tried at each spot
local RINGS = { 0, 6, 12, 18, 26, 36, 48, 62, 78 } -- studs from the dummy
local HIGH = 15 -- studs clear over a spot: the body goes up
local STEP = 0.35 -- studs the ground may differ under the two of them
local NEAR, FAR = Vector3.new(0, 0, 3), Vector3.new(0, 0, -9) -- where the player stands, where the body comes down
local GOOD, BAD = 1.2, 6 -- a spot at most so costly is taken at once; one over this is none at all
local COLD = 8 -- s out cold (init's hit)
local SLICE = 0.006 -- s of looking for a place in one frame

local function playerOf(who: any): Player?
	return if typeof(who) == "Instance" and who:IsA("Player") then who else nil
end

local function fit(d: any): boolean -- one a move can be played on
	local model = d.model
	return d.state ~= "Dead" and d.state ~= "Held" and not d.zombie and not d.boxer and not d.ring and not d.riding and not d.heldBy and not d.frozen
		and not d.ultBy and not model:GetAttribute("TutorialFor") and model:IsDescendantOf(workspace) and math.abs(model:GetScale() - 1) < 0.05
end

-- A player or a dummy (its data) in a film: init's other dummies leave them alone till it is over.
function Server.busy(who: any): boolean
	if typeof(who) == "Instance" then
		return running[who] ~= nil
	end
	return who.signature == true
end

local function withdraw(player: Player)
	offers[player] = nil
	if player.Parent then
		player:SetAttribute(Signature.OFFERED, nil)
	end
end

-- The key is gone, unused: the KO it held back comes after all (unless the dummy was helped up, or has its KO from elsewhere).
local function settle(player: Player, offer: Offer)
	if offers[player] == offer then
		withdraw(player)
	end
	local d = offer.d
	if not d.model.Parent or d.state == "Dead" or d.signature or d.ultBy then
		return
	end
	if offer.dead and d.hp <= 1 then
		d.ultBy, d.ultWith = player, offer.move
		K.kill(d)
		d.ultBy, d.ultWith = nil, nil
	elseif not offer.dead and d.daze > 0 then
		K.down(d, COLD, "Out cold")
	end
end

-- init's hit(): a player's blow on `d` with `weapon`, whatever it does.
function Server.blow(who: any, d: any, weapon: string?)
	if not playerOf(who) or weapon == "Fists" then
		return
	end
	for name, move in Signature.MOVES do
		if not (weapon and move.by[weapon]) then
			local at = otherAt[d.model] or {}
			otherAt[d.model] = at
			at[name] = os.clock()
		end
	end
end

-- init's hit(): `d` is about to be knocked out, for good (`dead`) or out cold; `who` answers for it, with `weapon`, at `since`
-- (their blow: a fall or a wall after it counts as theirs too). True: not now, the move is on offer for it.
function Server.ko(who: any, d: any, weapon: string?, since: number, dead: boolean): boolean
	local player = playerOf(who)
	local id: string? = nil
	for name, move in Signature.MOVES do
		if weapon and move.by[weapon] then
			id = name
		end
	end
	local now = os.clock()
	local offer: Offer? = nil
	for owner, o in offers do
		if o.d == d then
			if owner == player and o.move == id and now < o.till then
				offer = o
			else
				withdraw(owner) -- someone else's KO, or another weapon's
			end
		end
	end
	if not offer then
		local char = player and player.Character
		if not (player and id and char) or offers[player] or char:GetAttribute("EquippedWeapon") ~= id or not fit(d) or player:GetAttribute(Signature.ACTIVE)
			or now - since > Signature.AFTER or now - ((otherAt[d.model] or {})[id] or -math.huge) < Signature.ONLY then
			return false
		end
		if player:GetAttribute(Signature.ALWAYS) ~= true then
			if now < (readyAt[player] or 0) or now - (rolledAt[d.model] or -math.huge) < Signature.ONCE then
				return false
			end
			rolledAt[d.model] = now
			if math.random() >= Signature.CHANCE then
				return false
			end
		end
		local new: Offer = { d = d, move = id, till = now + Signature.OFFER + 0.4, dead = dead } -- (a little slack for the press on its way)
		offer = new
		offers[player] = new
		readyAt[player] = now + Signature.COOLDOWN
		player:SetAttribute(Signature.OFFERED, id)
		task.delay(Signature.OFFER + 0.4, function()
			if offers[player] == new then
				settle(player, new)
			end
		end)
	end
	if dead then
		(offer :: Offer).dead, d.hp = true, 1
	end
	K.down(d, Signature.OFFER + 1, "Knocked down") -- it lies there meanwhile
	return true
end

-- The film's place on the map: the floor under its middle, turned its way round. The nearest spot to the dummy where the two
-- stand on even ground, nothing is in the shots and the lens sees some way past them; the one they stand on now first, the way
-- they stand. One out of their sight only if there is a way to it on foot (never into a locked room). nil: nowhere near is any
-- good, and the whole film plays on its dark stage. Yields.
local function place(player: Player, root: BasePart, body: BasePart): CFrame?
	local out: { Instance } = {}
	for _, inst in { workspace:FindFirstChild("Dummies"), workspace:FindFirstChild("Gibs") } :: { any } do
		table.insert(out, inst)
	end
	for _, p in Players:GetPlayers() do
		if p.Character then
			table.insert(out, p.Character)
		end
	end
	local ray = RaycastParams.new()
	ray.FilterType, ray.FilterDescendantsInstances = Enum.RaycastFilterType.Exclude, out
	local box = OverlapParams.new()
	box.FilterType, box.FilterDescendantsInstances, box.MaxParts = Enum.RaycastFilterType.Exclude, out, 40
	local function floor(at: Vector3): Vector3?
		local hit = workspace:Raycast(at + Vector3.new(0, 2.5, 0), Vector3.new(0, -16, 0), ray)
		return if hit and hit.Normal.Y > 0.9 and hit.Instance.Anchored and hit.Material ~= Enum.Material.Water then hit.Position else nil
	end
	-- how bad the place is: what stands in the shots, uneven ground, a wall right behind them
	local function cost(cf: CFrame, limit: number): number
		local near, far = floor(cf * NEAR), floor(cf * FAR)
		if not near or math.abs(near.Y - cf.Y) > STEP or not far or math.abs(far.Y - cf.Y) > 1.5 then
			return math.huge
		end
		local sum = math.abs(far.Y - cf.Y)
		for _, view in VIEWS do
			local hit = workspace:Raycast(cf * view[1], cf:VectorToWorldSpace(view[2].Unit) * OPEN, ray)
			sum += if hit then (1 - hit.Distance / OPEN) * 1.5 else 0
		end
		for i, shot in SHOTS do
			if sum >= limit then
				break
			end
			for _, p in workspace:GetPartBoundsInBox(cf * (shot[1] :: CFrame), shot[2] :: Vector3, box) do
				if p.Transparency < 1 and p.Position.Y + p.Size.Y / 2 > cf.Y + 0.6 then
					sum += if i == 1 then 4 else 3
				end
			end
		end
		return sum
	end

	local at = body.Position
	local toward = (root.Position - at) * Vector3.new(1, 0, 1)
	toward = if toward.Magnitude > 0.5 then toward.Unit else Vector3.zAxis
	local facing = math.atan2(toward.X, toward.Z) -- the player stands at +Z
	local best: CFrame?, least = nil, BAD
	local hiddenBest: CFrame?, hiddenLeast = nil, BAD -- out of sight of where they are
	local since = os.clock()
	for _, r in RINGS do
		local spots = if r == 0 then 1 elseif r < 20 then 8 else 12
		for k = 0, spots - 1 do
			local a = facing + (if k % 2 == 0 then k // 2 else -(k // 2 + 1)) / spots * math.pi * 2
			local spot = at + Vector3.new(math.sin(a), 0, math.cos(a)) * r
			local ground = floor(spot)
			if not ground or workspace:Raycast(ground + Vector3.yAxis, Vector3.yAxis * HIGH, ray) then
				continue
			end
			local seen = r == 0 or not workspace:Raycast(at, ground + Vector3.yAxis * 3 - at, ray)
			for t = 0, TURNS - 1 do
				local turn = (if t % 2 == 0 then t // 2 else -(t // 2 + 1)) / TURNS * math.pi * 2
				local cf = CFrame.new(ground) * CFrame.Angles(0, facing + turn, 0)
				local c = cost(cf, if seen then least else hiddenLeast) + (if r == 0 then math.abs(turn) * 0.1 else 0)
				if seen and c < least then
					best, least = cf, c
				elseif not seen and c < hiddenLeast then
					hiddenBest, hiddenLeast = cf, c
				end
				if c < GOOD then
					break
				end
			end
			if os.clock() - since > SLICE then
				task.wait()
				since = os.clock()
			end
			if least < GOOD then
				return best
			end
		end
		if best and r >= 18 then
			return best -- not perfect, but near
		end
		if hiddenBest and r >= 18 then
			local path = PathfindingService:CreatePath({ AgentRadius = 1.5, AgentHeight = 5 })
			local ok = pcall(path.ComputeAsync, path, root.Position, (hiddenBest :: CFrame).Position + Vector3.yAxis * 2)
			if ok and path.Status == Enum.PathStatus.Success then
				return hiddenBest
			end
			hiddenBest, hiddenLeast = nil, BAD
			since = os.clock()
		end
	end
	return best
end

local function hold(d: any): { BasePart }
	local held: { BasePart } = {}
	for _, p in d.model:GetDescendants() do
		if p:IsA("BasePart") and not p.Anchored then
			p.Anchored = true
			table.insert(held, p)
		end
	end
	return held
end

-- The body is let go on its way down and is knocked out.
local function throw(player: Player, run: Run)
	if run.thrown then
		return
	end
	run.thrown = true
	local d = run.d
	for _, p in run.held do
		p.Anchored = false
	end
	d.signature = nil
	if d.model.Parent then
		K.kill(d)
		K.own(d.model, nil)
		if run.lifted and run.origin then
			local velocity = run.origin:VectorToWorldSpace(Bodies[run.move].velocity)
			for _, p in d.model:GetDescendants() do
				if p:IsA("BasePart") then
					p.AssemblyLinearVelocity = velocity
				end
			end
		end
	end
	d.ultBy, d.ultWith = nil, nil
end

local function finish(player: Player)
	local run = running[player]
	if not run then
		return
	end
	running[player] = nil
	throw(player, run) -- (the film never got that far: the dummy goes down all the same)
	readyAt[player] = os.clock() + Signature.COOLDOWN
	if run.root.Parent then
		run.root.Anchored = false
	end
	if run.char.Parent then
		run.char:SetAttribute("God", run.wasGod)
	end
	if player.Parent then
		player:SetAttribute(Signature.ACTIVE, nil)
	end
end

local function go(player: Player)
	local offer = offers[player]
	local char = player.Character
	local humanoid = char and char:FindFirstChildOfClass("Humanoid")
	local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not offer or running[player] or os.clock() > offer.till or player:GetAttribute(Signature.ACTIVE) then
		return
	end
	local d = offer.d
	local body = d.model:FindFirstChild("UpperTorso") :: BasePart?
	if not (char and humanoid and root and body and humanoid.Health > 0) or humanoid.SeatPart or char:GetAttribute("Ragdolled")
		or char:GetAttribute("EquippedWeapon") ~= offer.move or not fit(d) or (body.Position - root.Position).Magnitude > Signature.RANGE then
		settle(player, offer)
		return
	end
	withdraw(player)
	local move = Signature.MOVES[offer.move]
	local run: Run = { d = d, move = offer.move, origin = nil, char = char, root = root, wasGod = char:GetAttribute("God"), at = os.clock(), held = hold(d),
		lifted = false, thrown = false }
	running[player] = run
	d.signature = true -- init's Heartbeat leaves it alone
	d.ultBy, d.ultWith = player, offer.move -- init's blameOf: the KO is theirs, with this weapon
	player:SetAttribute(Signature.ACTIVE, true)
	char:SetAttribute("God", true)
	root.Anchored = true
	run.origin = place(player, root, body)
	if running[player] ~= run then
		return -- left meanwhile
	end
	remote:FireClient(player, "film", offer.move, d.model, run.origin)
	task.delay(Signature.LOAD + move.length + Signature.GRACE, function()
		if running[player] == run then
			finish(player)
		end
	end)
end

-- the client's film is at `lift`: the real body goes to where the film will have it at `drop`, and down from there
local function lift(player: Player)
	local run = running[player]
	local move = run and Signature.MOVES[run.move]
	if not run or not move or run.lifted or os.clock() - run.at < move.lift * 0.8 then
		return
	end
	run.lifted = true
	local d = run.d
	if d.model.Parent then
		K.down(d, math.huge, "Knocked down")
		for name, cf in Bodies[run.move].parts do
			local p = d.model:FindFirstChild(name)
			if run.origin and p and p:IsA("BasePart") then
				p.CFrame = run.origin * cf
			end
		end
	end
	-- the player too, where the film ends (hidden behind it on their own screen)
	if run.origin and run.root.Parent then
		local hips = run.root.Size.Y / 2 + ((run.char:FindFirstChildOfClass("Humanoid") :: any).HipHeight or 2)
		run.root.CFrame = run.origin * CFrame.new(move.player + Vector3.new(0, hips, 0))
	end
	task.delay(math.max(move.drop - move.lift - player:GetNetworkPing(), 0.1), throw, player, run) -- (it is seen a ping late)
end

-- deps: dummies (init's [Model] = data), kill (init's kill), down (init's knockDown), own (init's setOwner), remotes (the folder)
function Server.start(deps: any)
	K = deps
	remote = Instance.new("RemoteEvent")
	remote.Name = "Signature"
	remote.Parent = deps.remotes
	remote.OnServerEvent:Connect(function(player: Player, what: any)
		if what == "go" then
			go(player)
		elseif what == "lift" then
			lift(player)
		elseif what == "done" then
			local run = running[player]
			if run and run.thrown then
				finish(player)
			end
		end
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		finish(player)
		if offers[player] then
			settle(player, offers[player])
		end
		readyAt[player] = nil
	end)
end

return Server
