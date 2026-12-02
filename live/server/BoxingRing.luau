--!strict
-- The boxing ring (assets/boxingring, stood on the arena by server/Map where the bowling was) and the two dummies
-- that always fight in it: a red and a blue one, gloves on, each after the other and nobody else (`d.foe`, read by
-- init.server behave; a blow from someone else they still return). Once one of them is dead or gone (carried off,
-- cleared), PAUSE seconds later two fresh ones stand in their corners: round after round, as long as someone is
-- near enough to see it. One that is thrown over the ropes gets back in by itself.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local BoxingGloves = require(ReplicatedStorage.SharedLive.BoxingGloves)

local BoxingRing = {}

-- Calibration knobs.
local HALF = 9.3 -- studs from the middle to the ropes (boxing_ring.py ROPE)
local CORNER = 5.5 -- studs from the middle they start at, along each axis
local BOXERS = { { kind = "BoxerRed", name = "Red Randy", x = 1 }, { kind = "BoxerBlue", name = "Blue Bruno", x = -1 } }
local SEEN = 240 -- studs a player has to be within for a new round to start
local PAUSE = 5 -- seconds from the end of a round to the next
local READY = 2 -- seconds they stand in their corners before it starts
local ROUND = 90 -- seconds at most: both too broken to go on is a draw
local OUT = 2 -- seconds over the ropes, on its feet, until it is back in
local LOST = 60 -- studs from the ring a boxer is no longer one
local WIN_LINES = { "I'm the champ!", "Who's next?!", "Down you go!", "Float like a brick!", "And STAY down!" }
local START_LINES = { "You're going DOWN!", "Come here, you!", "Ding ding!", "Put 'em up!" }

type Boxer = { d: any, corner: CFrame, outSince: number? }

-- The ropes stop bodies, not vehicles: they drive on through (the mega dozer most of all).
local function ropesGroup(ring: Model)
	if not workspace:IsCollisionGroupRegistered("Ropes") then
		workspace:RegisterCollisionGroup("Ropes")
	end
	for _, name in { "CarBody", "CarWheel", "CarDriver", "TruckBody", "TruckWheel" } do
		if not workspace:IsCollisionGroupRegistered(name) then
			workspace:RegisterCollisionGroup(name)
		end
		workspace:CollisionGroupSetCollidable("Ropes", name, false)
	end
	for _, p in ring:GetDescendants() do
		if p:IsA("BasePart") and p.Name ~= "Mat" then
			p.CollisionGroup = "Ropes"
		end
	end
end

-- K: dummies, spawn, say, stop (the end of a fight), bell (a sound at a point)
function BoxingRing.start(K: any, ring: Model?)
	if not ring then
		return
	end
	ropesGroup(ring)
	local middle = ring:GetPivot()

	local function seen(): boolean
		for _, player in Players:GetPlayers() do
			if player:GetAttribute("Map") == "ARENA" and player:GetAttribute("Tutorial") ~= true
				and player:DistanceFromCharacter(middle.Position) < SEEN and player.Character then
				return true
			end
		end
		return false
	end

	local function bell(times: number)
		for _ = 1, times do
			K.bell(middle.Position + Vector3.yAxis * 4)
			task.wait(0.25)
		end
	end

	-- still the one that was put there: alive or not, in the ring or near it
	local function here(b: Boxer): boolean
		return K.dummies[b.d.model] == b.d and (b.d.model:GetPivot().Position - middle.Position).Magnitude < LOST
	end

	local function leave(b: Boxer)
		if K.dummies[b.d.model] == b.d then
			b.d.ring, b.d.foe = nil, nil -- from now on an ordinary dummy (init.server trimDummies), one that nobody takes the place of
			b.d.trait = "Tough"
		end
	end

	local pair: { Boxer } = {}

	local function round()
		for _, b in pair do
			if here(b) and not b.d.heldBy then
				b.d.model:Destroy()
			else
				leave(b)
			end
		end
		pair = {}
		for _, boxer in BOXERS do
			local at = middle * CFrame.new(boxer.x * CORNER, 3.4, -boxer.x * CORNER)
			local corner = CFrame.lookAt(at.Position, middle.Position + Vector3.yAxis * at.Y)
			local d = K.spawn(corner, boxer.name, boxer.kind, "Berserk") -- one that never gives up
			d.ring, d.boxer = true, true
			d.home, d.nextWander = middle.Position, math.huge
			d.humanoid.UseJumpPower, d.humanoid.JumpHeight = false, 0 -- they do not hop out over the ropes
			BoxingGloves.attach(d.model)
			table.insert(pair, { d = d, corner = corner })
		end
		task.wait(READY)
		task.spawn(bell, 1)
		for i, b in pair do
			b.d.foe = pair[3 - i].d
		end
		K.say(pair[math.random(2)].d, START_LINES[math.random(#START_LINES)], "shout")
		local ends = os.clock() + ROUND
		while os.clock() < ends and here(pair[1]) and here(pair[2]) and pair[1].d.state ~= "Dead" and pair[2].d.state ~= "Dead" do
			task.wait(0.5)
			for _, b in pair do
				local d = b.d
				local at = middle:PointToObjectSpace(d.model:GetPivot().Position)
				local outside = math.max(math.abs(at.X), math.abs(at.Z)) > HALF
				if not outside or d.heldBy or d.looseOwner or d.state ~= "Awake" or d.model:GetAttribute("Ragdolled") then
					b.outSince = nil
				elseif not b.outSince then
					b.outSince = os.clock()
				elseif os.clock() - b.outSince > OUT then
					b.outSince = nil
					d.model:PivotTo(b.corner)
				end
			end
		end
		task.spawn(bell, 3)
		for _, b in pair do
			local d = b.d
			d.foe = nil
			if here(b) and d.state ~= "Dead" then
				d.trait = "Calm" -- it won: no looking for someone else to fight
				K.stop(d)
				if d.state == "Awake" then
					K.say(d, WIN_LINES[math.random(#WIN_LINES)], "shout")
				end
			end
		end
	end

	task.spawn(function()
		while true do
			task.wait(0.5)
			if seen() then
				local ok, err = pcall(round)
				if not ok then
					warn("BoxingRing", err)
				end
				task.wait(PAUSE)
			end
		end
	end)
end

return BoxingRing
