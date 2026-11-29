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
	"nextSwing", "nextReact", "scaredUntil", "goalUntil", "steerAt", "sideUntil", "drawAt", "nextCope", "nextBeg", "nextMoan", "nextHelpLook" }
local BRAIN_TIMERS = { "swingAt", "busyUntil", "nextJump", "pathAt", "pathUntil", "nextTaunt", "nextDodge" }
local JERK = 0.3 -- studs/s a script has to change a part's speed by to count (resting bodies are left asleep)

type Body = {
	parts: { BasePart }, last: { [BasePart]: Vector3 }, spin: { [BasePart]: Vector3 },
	inside: boolean, limp: boolean?, light: boolean?, tracks: { [AnimationTrack]: { number } },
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

-- gravity on this part's assembly, down to k^2 of it. `dt`: a force made this step only pulls from the next
-- one on, so a part of ours gets this step's share as speed (or the first frame eats a slow body's throw).
local function lift(part: BasePart, dt: number?)
	local force = forces[part]
	if not force then
		force = newForce(part)
		forces[part] = force
	end
	local up = Vector3.yAxis * workspace.Gravity * (1 - SlowMo.scale ^ 2)
	force.Force = up * part.AssemblyMass
	if dt then
		part.AssemblyLinearVelocity += up * dt
	end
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
	local b: Body = { parts = {}, last = {}, spin = {}, inside = false, tracks = {} }
	for _, p in model:GetChildren() do
		if p:IsA("BasePart") then
			table.insert(b.parts, p)
		end
	end
	bodies[model] = b
	return b
end

-- a limp body gets its gravity and joints once it moves: one lying still needs none of it
local function lighten(model: Model, d: any, b: Body, dt: number)
	local limp = model:GetAttribute("Ragdolled") == true
	if limp ~= b.limp then
		b.limp = limp
		for _, p in b.parts do
			if forces[p] then
				forces[p].Enabled = limp
			end
		end
	end
	if not limp or b.light then
		return
	end
	local torso = model:FindFirstChild("UpperTorso") :: BasePart?
	if d.heldBy or d.looseOwner or (torso and torso.AssemblyLinearVelocity.Magnitude > JERK) then
		b.light = true
		for _, p in b.parts do
			if p.Parent == model and p.AssemblyRootPart == p then
				lift(p, if d.heldBy or d.looseOwner or p.Anchored then nil else dt)
			end
		end
		for _, c in model:GetDescendants() do
			if c:IsA("Constraint") then
				slacken(c)
			end
		end
	end
end

local function enter(p: Instance, dt: number) -- a limb or a piece of rubble
	if p:IsA("BasePart") and not loose[p] and p.AssemblyRootPart == p and not p.Anchored
		and p.AssemblyLinearVelocity.Magnitude > 1 and ours(p) then
		loose[p] = true
		spedBy(p, SlowMo.scale)
		lift(p, dt)
	end
end

local function before(dt: number) -- just before each physics step
	local k = SlowMo.scale
	for model, d in dummies do
		local b = bodyOf(model)
		if d.heldBy or d.frozen or d.riding then
			b.inside = false
			lighten(model, d, b, dt)
			continue
		elseif d.looseOwner then
			b.inside = true -- its thrower's client slowed it already
			lighten(model, d, b, dt)
			continue
		end
		for _, p in b.parts do
			if p.Parent ~= model or p.AssemblyRootPart ~= p or p.Anchored then
				continue
			end
			local was, v, w = b.last[p], p.AssemblyLinearVelocity, p.AssemblyAngularVelocity
			if not b.inside then
				if v.Magnitude > JERK then
					spedBy(p, k)
				end
			elseif was then
				if (v - was).Magnitude > JERK then
					p.AssemblyLinearVelocity = was + (v - was) * k
				end
				local spun = b.spin[p]
				if (w - spun).Magnitude > JERK then
					p.AssemblyAngularVelocity = spun + (w - spun) * k
				end
			end
		end
		b.inside = true
		lighten(model, d, b, dt)
	end
	for _, p in rubble do
		enter(p, dt)
	end
	for _, gib in gibs:GetChildren() do
		for _, p in gib:GetChildren() do
			enter(p, dt)
		end
	end
end

local function after() -- just after it: what the next change is measured from
	for model, b in bodies do
		local d = dummies[model]
		if not d then
			bodies[model] = nil
		elseif not b.inside or d.heldBy or d.looseOwner or d.frozen or d.riding then
			table.clear(b.last)
		else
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
		if d and b.inside and not (d.heldBy or d.looseOwner or d.frozen or d.riding) then
			for _, p in b.parts do
				if p.Parent == model and p.AssemblyRootPart == p and not p.Anchored and p.AssemblyLinearVelocity.Magnitude > 0.05 then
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
		for p in forces do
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
