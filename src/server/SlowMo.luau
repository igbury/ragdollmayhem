--!strict
-- SLOW MOTION (Z, client/SlowMo): the dummies, their cut-off limbs and the loose rubble run at `scale`
-- of real time, the players stay as fast as ever (and so do vehicles, monsters, grenades and rockets,
-- unless SLOW EVERYTHING is on: the SlowAll setting, shared/SlowTime). One for the whole server: whoever
-- turned it on sets how slow (their SLOW MOTION setting, SlowPower) and it ends with them.
-- workspace attribute "SlowMo" = the scale while it is on (nil: real time).
--
-- Roblox has no time scale, so a limp body is slowed the way the equations are: its velocity times k,
-- gravity and joint friction times k^2. Every collision and joint then plays out the same, only slower.
-- What a script adds to a body in between (blows, blasts, throws) is seen as the change in velocity
-- from the end of one physics step to the start of the next, and is slowed as it goes in.
-- What the world adds in real time (a player walking into it, the solver pushing overlapping limbs apart)
-- is slowed just after the step (tame). A dummy on its feet is the humanoid's: it walks slowly, but falls,
-- jumps and moves its limbs in real time, and enters slow motion as it goes limp.
-- A body a player holds moves with their hand at full speed; one they let go of is simulated by their
-- client, which slows the throw itself (client/SlowMo).
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Settings = require(ReplicatedStorage.Shared.Settings)
local SlowTime = require(ReplicatedStorage.Shared.SlowTime)

local SlowMo = { scale = 1, clock = SlowTime }

-- a dummy's timers (os.clock() stamps), and its brain's: pushed on as long as time is slow
local TIMERS = { "wakeAt", "risingUntil", "nextWander", "nextTalk", "nextTwitch", "nextImpact", "hurtUntil", "calmAt", "nextLook",
	"nextSwing", "nextReact", "scaredUntil", "goalUntil", "steerAt", "sideUntil", "drawAt", "nextCope", "nextBeg", "nextMoan", "nextHelpLook",
	"flatUntil", "jetUntil", "iceUntil" }
local BRAIN_TIMERS = { "swingAt", "busyUntil", "nextJump", "pathAt", "pathUntil", "nextTaunt", "nextDodge" }
local JERK = 0.3 -- studs/s a script has to change a part's speed by to count (resting bodies are left asleep)
local PUSH = 12 -- studs/s the world can add to a limp body at most: under what hurts it (Impact.SPEED), however deep they overlapped
local REACH = 10 -- studs: how near a faster body has to be to have hit this one

type Body = {
	parts: { BasePart }, last: { [BasePart]: Vector3 }, spin: { [BasePart]: Vector3 },
	inside: boolean, cap: number, limp: boolean?, light: boolean?, tracks: { [AnimationTrack]: { number } },
}
local dummies: { [Model]: any } = {}
local gibs: Instance
local rubble: { BasePart }
local bodies: { [Model]: Body } = {}
local loose: { [BasePart]: boolean } = {} -- limbs and rubble already slowed
local forces: { [BasePart]: VectorForce } = {}
local frictions: { [any]: number } = {}
local by: Player? = nil -- who turned it on
local conns: { RBXScriptConnection } = {}

local function newForce(part: BasePart): VectorForce
	local at = Instance.new("Attachment")
	at.Name = "SlowMo"
	local force = Instance.new("VectorForce")
	force.ApplyAtCenterOfMass, force.RelativeTo, force.Attachment0 = true, Enum.ActuatorRelativeTo.World, at
	force.Parent = at
	at.Parent = part
	return force
end

-- Gravity on this part's assembly, down to k^2 of it. Again before every step: at a slow k the pull left is
-- a hundredth of gravity, so a mass that changed (a cast welds two parts into one, gear drops, a serum)
-- or a force left on a part that is no longer an assembly's root would send the body into the sky.
-- (A force made in PreSimulation pulls from that very step: measured, nothing to make up for.)
local function lift(part: BasePart)
	if part.Anchored then
		return -- its mass reads as infinite
	end
	local force = forces[part]
	if part.AssemblyRootPart ~= part then
		if force then
			force.Force = Vector3.zero
		end
		return
	end
	if not force then
		force = newForce(part)
		forces[part] = force
	end
	force.Force = Vector3.yAxis * workspace.Gravity * (1 - SlowMo.scale ^ 2) * part.AssemblyMass
end

local function slacken(c: any)
	local key = if c:IsA("HingeConstraint") then "MotorMaxTorque" elseif c:IsA("BallSocketConstraint") then "MaxFrictionTorque" else nil
	if key then
		frictions[c] = frictions[c] or c[key]
		c[key] = frictions[c] * SlowMo.scale ^ 2
	end
end

local function ours(part: BasePart): boolean -- simulated by the server
	local ok, owner = pcall(part.GetNetworkOwner, part)
	return ok and owner == nil
end

local function spedBy(part: BasePart, factor: number)
	part.AssemblyLinearVelocity *= factor
	part.AssemblyAngularVelocity *= factor
end

local function bodyOf(model: Model): Body
	local found = bodies[model]
	if found then
		return found
	end
	local b: Body = { parts = {}, last = {}, spin = {}, inside = false, cap = 0, tracks = {} }
	for _, p in model:GetChildren() do
		if p:IsA("BasePart") then
			table.insert(b.parts, p)
		end
	end
	bodies[model] = b
	return b
end

-- how fast the fastest point of a part can be going
local function tipSpeed(p: BasePart): number
	return p.AssemblyLinearVelocity.Magnitude + p.AssemblyAngularVelocity.Magnitude * p.Size.Magnitude * 0.5
end

-- the speed of time this body is at, and its speeds as the last step left them (impacts): a blow a script
-- has landed since is not slowed yet, and would read as 1 / k of itself
function SlowMo.of(model: Model): (number, { [BasePart]: Vector3 }?)
	local b = bodies[model]
	if b and b.inside then
		return SlowMo.scale, b.last
	end
	return 1, nil
end

-- ours to slow: not in a player's hand or on their client, not anchored by TIME STOP, not on a bike
local function free(d: any): boolean
	return not (d.heldBy or d.looseOwner or d.frozen or d.riding)
end

-- a limp body gets its gravity and joints once it moves: one lying still needs none of it
local function lighten(model: Model, d: any, b: Body)
	local limp = model:GetAttribute("Ragdolled") == true
	if limp ~= b.limp then
		b.limp = limp
		for _, p in b.parts do
			if forces[p] then
				forces[p].Enabled = limp
			end
		end
	end
	if not limp then
		return
	end
	if not b.light then
		local torso = model:FindFirstChild("UpperTorso") :: BasePart?
		if not (d.heldBy or d.looseOwner or (torso and torso.AssemblyLinearVelocity.Magnitude > JERK)) then
			return
		end
		b.light = true
		for _, c in model:GetDescendants() do
			if c:IsA("Constraint") then
				slacken(c)
			end
		end
	end
	for _, p in b.parts do
		if p.Parent == model then
			lift(p)
		end
	end
end

local function enter(p: Instance) -- a limb or a piece of rubble
	if p:IsA("BasePart") and not loose[p] and p.AssemblyRootPart == p and not p.Anchored
		and p.AssemblyLinearVelocity.Magnitude > 1 and ours(p) then
		loose[p] = true
		spedBy(p, SlowMo.scale)
		for _, q in p:GetConnectedParts(true) do -- cut off in one piece: one force for all of it
			if q ~= p and forces[q] then
				forces[q].Force = Vector3.zero
			end
		end
		lift(p)
		forces[p].Enabled = true
	end
end

local function before() -- just before each physics step
	local k = SlowMo.scale
	for model, d in dummies do
		local b = bodyOf(model)
		local limp = model:GetAttribute("Ragdolled") == true
		local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
		if not free(d) then
			b.inside = d.looseOwner ~= nil and limp -- its thrower's client slowed it already
		elseif not limp then -- on its feet: only a shove a script gives it is slowed
			local was = root and not b.inside and b.last[root]
			if root and was and (root.AssemblyLinearVelocity - was).Magnitude > JERK then
				root.AssemblyLinearVelocity = was + (root.AssemblyLinearVelocity - was) * k
			end
			b.inside = false
		else
			-- gone limp: what it walked at was slow already, the rest (its fall, its limbs, the blow) was not
			local walk = (root and not b.inside and b.last[root] or Vector3.zero) * Vector3.new(1, 0, 1)
			walk = if walk.Magnitude > 0.01 then walk.Unit * math.min(walk.Magnitude, d.humanoid.WalkSpeed) else Vector3.zero
			local top, changed = 0, not b.inside
			for _, p in b.parts do
				if p.Parent ~= model or p.AssemblyRootPart ~= p or p.Anchored then
					continue
				end
				local was, v, w = b.last[p], p.AssemblyLinearVelocity, p.AssemblyAngularVelocity
				if not b.inside then
					if v.Magnitude > JERK then
						p.AssemblyLinearVelocity = walk + (v - walk) * k
						p.AssemblyAngularVelocity = w * k
					end
				elseif was then
					if (v - was).Magnitude > JERK then
						p.AssemblyLinearVelocity = was + (v - was) * k
						changed = true
					end
					local spun = b.spin[p]
					if (w - spun).Magnitude > JERK then
						p.AssemblyAngularVelocity = spun + (w - spun) * k
						changed = true
					end
				else
					changed = true -- back from the client that simulated it
				end
				top = math.max(top, tipSpeed(p))
			end
			if changed then
				b.cap = math.max(b.cap, top)
			end
			b.inside = true
		end
		lighten(model, d, b)
	end
	for _, p in rubble do
		enter(p)
	end
	for _, gib in gibs:GetChildren() do
		for _, p in gib:GetChildren() do
			enter(p)
		end
	end
end

-- The fastest a body could have come out of this step (`cap`): what it was going at, a step of slow
-- gravity and whatever slow body hit it. Faster than that, something in real time pushed it: that part of
-- its speed goes in at k, and only a slow gravity's worth of it a step adds up.
local function tame(b: Body, model: Model, dt: number)
	local k = SlowMo.scale
	local cap, top, asked = b.cap + workspace.Gravity * k ^ 2 * dt, 0, false
	for _, p in b.parts do
		if p.Parent ~= model or p.AssemblyRootPart ~= p or p.Anchored then
			continue
		end
		local tip = tipSpeed(p)
		if tip > cap + JERK and not asked then
			asked = true
			for other, o in bodies do
				local torso = o ~= b and o.inside and o.cap > cap and other:FindFirstChild("UpperTorso") :: BasePart?
				if torso and (torso.Position - p.Position).Magnitude < REACH then
					cap = o.cap
				end
			end
		end
		if tip > cap + JERK then
			spedBy(p, (cap + math.min(tip - cap, PUSH) * k) / tip)
		end
		top = math.max(top, math.min(tip, cap))
	end
	b.cap = top
end

local function after(dt: number) -- just after it: what the next change is measured from
	for model, b in bodies do
		local d = dummies[model]
		if not d then
			bodies[model] = nil
		elseif not free(d) then
			table.clear(b.last)
		elseif not b.inside then
			table.clear(b.last)
			local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
			if root then
				b.last[root] = root.AssemblyLinearVelocity
			end
		else
			tame(b, model, dt)
			for _, p in b.parts do
				b.last[p], b.spin[p] = p.AssemblyLinearVelocity, p.AssemblyAngularVelocity
			end
		end
	end
end

-- Animations played once (a blow, getting up) run at k; the looped ones (walks) already follow the speed.
local function slowTracks(d: any, b: Body)
	local animator = d.humanoid:FindFirstChildOfClass("Animator")
	for _, track in animator and animator:GetPlayingAnimationTracks() or {} do
		local t = b.tracks[track]
		if not track.Looped and (not t or t[2] ~= track.Speed) then -- new, or played again since
			local speed = track.Speed
			track:AdjustSpeed(speed * SlowMo.scale)
			b.tracks[track] = { speed, track.Speed }
		end
	end
end

-- SLOW EVERYTHING: what is thrown, and the vehicles, on SlowTime's clock ------------------------------
local paces: { [BasePart]: number } = setmetatable({} :: any, { __mode = "k" }) -- the speed of time a thrown thing is at
local lifts: { [BasePart]: VectorForce } = setmetatable({} :: any, { __mode = "k" })
type Car = { parts: { BasePart }, springs: { [any]: { [string]: number } }, at: number, taken: boolean }
local cars: { [Model]: Car } = setmetatable({} :: any, { __mode = "k" })
local RATES: { [string]: { [string]: number } } = { -- what of a vehicle's constraints goes with time, to which power of it
	SpringConstraint = { Stiffness = 2, Damping = 1 },
	CylindricalConstraint = { MotorMaxTorque = 2 },
	AlignOrientation = { Responsiveness = 1 },
}

local function lighter(part: BasePart, k: number)
	local force = lifts[part]
	if k < 1 then
		if not (force and force.Parent) then
			force = newForce(part)
			lifts[part] = force
		end
		force.Force = Vector3.yAxis * workspace.Gravity * (1 - k ^ 2) * part.AssemblyMass
	elseif force then
		if force.Parent then
			force.Parent:Destroy()
		end
		lifts[part] = nil
	end
end

local function pace(part: BasePart, k: number)
	local was = paces[part]
	if was ~= k and not part.Anchored and ours(part) then
		SlowTime.speed({ part }, k / was)
		lighter(part, k)
		paces[part] = k
	end
end

-- a grenade or the like, just thrown: server-owned, its velocity set
function SlowMo.thrown(part: BasePart)
	paces[part] = 1
	pace(part, SlowTime.all())
end

-- A vehicle's gravity and springs (the driver's client has the same constraints). Its speed is its owner's
-- business: the driver's client (SlowTime.drive), or ours, who take it over while nobody drives it.
local function paceCar(model: Model, k: number)
	local chassis = model.PrimaryPart
	if not chassis then
		return
	end
	local car = cars[model]
	if not car then
		car = { parts = SlowTime.parts(model), springs = {}, at = 1, taken = false }
		for _, c in model:GetDescendants() do
			local rates = RATES[c.ClassName]
			if rates then
				car.springs[c] = {}
				for key in rates do
					car.springs[c][key] = (c :: any)[key]
				end
			end
		end
		cars[model] = car
	end
	if model:GetAttribute("Driver") == "" and not chassis.Anchored and chassis:CanSetNetworkOwnership() then
		if k < 1 and chassis:GetNetworkOwnershipAuto() then
			chassis:SetNetworkOwner(nil)
			car.taken = true
		end
		if car.at ~= k and ours(chassis) then
			SlowTime.speed(car.parts, k / car.at)
		end
		if k == 1 and car.taken then
			chassis:SetNetworkOwnershipAuto()
		end
	end
	for _, p in car.parts do
		lighter(p, k) -- every time: a rider adds weight
	end
	if car.at ~= k then
		for c, real in car.springs do
			for key, value in real do
				c[key] = value * k ^ RATES[c.ClassName][key]
			end
		end
	end
	car.at = k
	if k == 1 then
		cars[model] = nil
	end
end

local function setAll(k: number)
	local was = SlowTime.all()
	if k ~= was then
		local t = workspace:GetServerTimeNow()
		local lag = t - SlowTime.now()
		workspace:SetAttribute("SlowAllAt", t)
		workspace:SetAttribute("SlowAllLag", lag)
		workspace:SetAttribute("SlowAll", if k < 1 then k else nil)
		for p in paces do
			if p:IsDescendantOf(workspace) then
				pace(p, k)
			end
		end
	end
	if k < 1 or was < 1 then
		for _, model in CollectionService:GetTagged("Car") do
			if model:IsA("Model") and model:IsDescendantOf(workspace) then
				paceCar(model, k)
			end
		end
	end
end

local function set(scale: number)
	local was = SlowMo.scale
	if scale == was then
		return
	end
	SlowMo.scale = scale
	workspace:SetAttribute("SlowMo", if scale < 1 then scale else nil)
	for p in loose do
		if p.Parent and not p.Anchored and ours(p) then
			spedBy(p, scale / was)
		end
	end
	for model, b in bodies do
		local d = dummies[model]
		if d and b.inside and free(d) then
			b.cap *= scale / was
			for _, p in b.parts do
				-- as fast as counts on the way in: what a resting body trembles at is no speed to multiply
				if p.Parent == model and p.AssemblyRootPart == p and not p.Anchored and p.AssemblyLinearVelocity.Magnitude > JERK then
					spedBy(p, scale / was)
					b.last[p], b.spin[p] = p.AssemblyLinearVelocity, p.AssemblyAngularVelocity
				end
			end
		end
		for track, t in b.tracks do
			if track.IsPlaying then
				track:AdjustSpeed(t[1] * scale)
				t[2] = track.Speed
			end
		end
	end
	for c in frictions do
		slacken(c) -- back to all of it at 1
	end
	if scale < 1 then
		for p in loose do
			if p.Parent then
				lift(p)
			end
		end
		if #conns == 0 then
			conns = { RunService.PreSimulation:Connect(before), RunService.PostSimulation:Connect(after) }
		end
		return
	end
	by = nil
	setAll(1)
	for _, c in conns do
		c:Disconnect()
	end
	for _, f in forces do
		if f.Parent then
			f.Parent:Destroy()
		end
	end
	table.clear(conns)
	table.clear(forces)
	table.clear(frictions)
	table.clear(bodies)
	table.clear(loose)
end

local function wanted(player: Player): number
	local range = Settings.RANGE.SlowPower
	return 1 - math.clamp(Settings.get(player, "SlowPower"), range[1], range[2])
end

-- Z: on, or off again whoever turned it on
function SlowMo.toggle(player: Player)
	if by then
		set(1)
	elseif player:GetAttribute("Map") and not player:GetAttribute("Tutorial") then
		by = player
		set(wanted(player))
	end
end

local function pushOn(t: any, keys: { string }, now: number, behind: number)
	for _, key in keys do
		if t[key] and t[key] > now then
			t[key] += behind
		end
	end
end

function SlowMo.start(allDummies: { [Model]: any }, gibFolder: Instance, loosePieces: { BasePart })
	dummies, gibs, rubble = allDummies, gibFolder, loosePieces
	RunService.Heartbeat:Connect(function(dt)
		local who = by
		if not who then
			return
		elseif not who.Parent or not who:GetAttribute("Map") then -- left, or back in the menu
			set(1)
			return
		end
		set(wanted(who)) -- SETTINGS changed meanwhile
		setAll(if Settings.get(who, "SlowAll") then SlowMo.scale else 1)
		local now, behind = os.clock(), dt * (1 - SlowMo.scale)
		for p in loose do
			if not p:IsDescendantOf(workspace) then
				loose[p], forces[p] = nil, nil
			end
		end
		for model, d in dummies do
			if d.frozen then
				continue
			end
			pushOn(d, TIMERS, now, behind)
			for key, untilTime in d.limpJoints do
				if untilTime > now then
					d.limpJoints[key] = untilTime + behind
				end
			end
			if d.brain then
				pushOn(d.brain, BRAIN_TIMERS, now, behind)
				if d.brain.movedAt then
					d.brain.movedAt += behind -- "stuck": it walks slower
				end
			end
			if not model:GetAttribute("Ragdolled") then
				slowTracks(d, bodyOf(model))
			end
		end
	end)
end

return SlowMo
