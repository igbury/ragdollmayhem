-- The comic set's own mechanics (shared/Weapons, after the Rocket). The weapon handler (init.server)
-- asks fire() before its generic gun / melee / thrown paths, and afterHit() once a generic blow has
-- landed on a dummy. Every helper of the server's it needs comes in through init() (K below).
--  * Flamethrower: a cone of fire; whoever is in it burns (harm "fire"), the floor it licks catches.
--  * Frostgun: an ice ray; a dummy it hits freezes solid (anchored, ice shells) for FREEZE seconds.
--  * Boilgun: a short spray of boiling water: knocks back and scalds for a while after (burns).
--  * Taser: two wires; the dummy drops and twitches.
--  * Lasso / Harpoon: a rope to the dummy that yanks it in; the lasso then drags it along behind.
--  * Grapple: the other way round: the hook bites and the line reels the shooter in (a dummy: a flying kick).
--  * Gravgun: a click with nothing held punts what is in front (a dummy flies, marked like a punt, so it
--    hits the first wall hard; a loose part gets knocked away). Pulling a body in and launching it is
--    the grab path (init.server grab "gravgun" / punt / release).
--  * BalloonGun: a balloon on a string tied to the limb it hits; 1 brakes a fall, 2 hover, 3+ lift.
--  * Balloon (item): the same balloon, tied by hand to the limb in reach that the crosshair is on.
--  * NailGun: every nail stays in the body it hits; with a wall or the floor close behind the limb it goes on
--    into that and the limb hangs nailed to it.
--  * ShrinkRay / GrowRay: each hit rescales the dummy for good (sizeRay). Blue takes RAY_SHRINK of its size at
--    its first hit off, down to RAY_MIN of it; red makes it RAY_GROW times its size now, RAY_GROWS times at most.
--  * RiftGun: two rifts (server/Rifts): whatever goes into one comes out of the other.
--  * LeafBlower: held, a cone of wind: dummies in it stagger back, BLOW_TOPPLE s of it knocks them down
--    and blows them away (marked like a punt: a wall they hit hurts); loose parts blow away too. Aimed
--    at the ground it lifts the one holding it (client useWeapon, weapon.thrust).
--  * Magnet: held, a cone that knocks the dummies in it down and pulls them in to hang just in front (pull);
--    right mouse (MagnetPush) blasts the held ones and those in a wide cone away (repel).
--  * WebShot: sticks the dummy to the wall behind it (or the floor) for a while.
--  * GroundSlam: the landing of the client's leap: a shockwave that throws the dummies round it.
--  * LaserVisor: worn on the head while it is out; held, short green laser bolts from its slit.
--  * FlameOn: the body burns while it is out (touch sets dummies alight); flight on the client; a fireball
--    or a burning fist on click, a flame beam on the right mouse (FlameBeam).
--  * Shield: thrown flat and spinning; it glances off walls and floors and always comes back to the hand.
--  * C4: click sticks a charge to what it hits (MAX_C4), right click sets all of them off.
--  * Landmine: placed on the floor ahead; armed after a moment, it blows when a dummy steps close.
--  * Spear: a long thrust that runs through up to SPEAR_PIERCE dummies in a line.
--  * Minigun: needs weapon.spinUp seconds of the trigger held before the first round (spinning()).
--  * Crowbar knocks a dummy's weapon out of its hands; the Sledgehammer's blow sends out a shockwave.
--  * Burning (alight): any fire (flamethrower, molotov, burning floor) sets a dummy alight: flames on
--    its body (client Fx, the "Burning" attribute), burns on for BURN s and catches the ones close by.
--    The BURNING DUMMIES setting (shared/Settings, the host's) turns it off.
--  * Boilgun: its water has them steaming (steamUp): they slow down, steam and bubbles come off,
--    and steamed dry it is a KO
local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Settings = require(ReplicatedStorage.SharedLive.Settings)
local Rifts = require(script.Parent.Rifts)

local Specials = {}

local K -- the server's helpers (init)

local UP = Vector3.yAxis
local FLAME_CONE = math.cos(math.rad(22))
local FREEZE = 4
local MAX_C4 = 3
local MAX_MINES = 4
local MINE_ARM = 1.5
local MINE_REACH = 4
local SPEAR_PIERCE = 3
local LASSO_DRAG = 4 -- s the lassoed dummy stays tied
local LASSO_LENGTH = 7 -- studs of rope it is dragged on
local ICE = Color3.fromRGB(170, 220, 255)
local ROPE = BrickColor.new("Brown")
local DISARM_LINES = { "Hey! That was mine!", "My weapon!", "Ow, my hand!", "Give that back!" }
local BURN = 6 -- s a dummy burns once alight; every new flame on it starts the count again
local BURN_TICK, BURN_DAMAGE = 0.5, 2.5
local SPREAD_REACH, SPREAD_CHANCE = 4.5, 0.3 -- a burning body catches a neighbour this close, per tick
local BURNT_OUT = 20 -- s after it burned that a neighbour cannot set it alight again (else a crowd keeps itself burning)
local BOIL_TICKS, BOIL_TICK = 10, 0.3 -- one blast boils for 3 s
local BOIL_LOSS = 8 -- of d.blood (100) that steams off per tick: one blast leaves it drowsy, two are a KO
local BOIL_DEAD = 10 -- what is left of it at a KO
-- The crowbar's hook: a hit has a RIP_CHANCE of hooking the claw into the nearest limb's sleeve, tugging
-- at the body for RIP_TUG s and then flinging the whole of it away, RIP_FLING studs/s.
local RIP_CHANCE = 0.8
local RIP_TUG, RIP_FLING = 3, 55
-- where the claw is, from the right hand: the grip attachment (init.client DEFAULT_GRIP when there is
-- none), HOLD.Crowbar.grip, then the claw's tip in the crowbar mesh (assets/weapons/comic_weapons.py)
local DEFAULT_GRIP = CFrame.new(0, -0.15, 0) * CFrame.Angles(math.rad(-90), 0, 0)
local CROWBAR_GRIP = CFrame.new(0, 0.05, 0)
local CLAW_TIP = CFrame.new(0, 1.37, -0.37) -- the hook's point, measured on src/client/WeaponMeshes/Crowbar (Fx.CLAW too)

local charges = {} -- [Player] = { BasePart }: stuck C4
local mines = {} -- [Player] = { BasePart }
local spin = {} -- [Player] = { since, last }: the minigun's spin-up
local nextPatch = {} -- [Player] = when the flamethrower may light the floor again
local lastSound = {} -- [Player] = { [weapon id] = os.clock() } (HUSH)

Specials.fires = {} -- burning patches on the floor (Specials.patch)

function Specials.init(deps)
	K = deps
	Rifts.init(deps)
	-- the Laser Visor goes on and off the head with the weapon out (wearVisor, below)
	local function watch(player: Player)
		player.CharacterAdded:Connect(function(char)
			char:GetAttributeChangedSignal("EquippedWeapon"):Connect(function()
				Specials.wearVisor(char)
				Specials.flameSuit(char)
			end)
		end)
	end
	Players.PlayerAdded:Connect(watch)
	for _, player in Players:GetPlayers() do
		watch(player)
	end
	task.spawn(Specials.flameTouch)
	Players.PlayerRemoving:Connect(function(player)
		Specials.clearPlayer(player)
		spin[player], nextPatch[player], lastSound[player] = nil, nil, nil
	end)
end

-- `player`'s C4 and mines go (they left, or reset the map: server/MapReset).
function Specials.clearPlayer(player: Player)
	for _, list in { charges[player], mines[player] } do
		for _, p in list do
			p:Destroy()
		end
	end
	charges[player], mines[player] = nil, nil
	player:SetAttribute("C4Out", nil)
end

-- A clip of shared/Sfx by name, at `position`; nothing while that clip is not uploaded / approved yet.
local function play(name: string, position: Vector3, pitch: number?, volume: number?)
	local id = K.Sfx[name]
	if id then
		K.Sfx.play({ id, pitch or 1, volume or 1 }, position)
	end
end

-- true while the weapon's fire sound would play again too soon (the flamethrower and the chainsaw
-- fire many times a second: one clip every Sfx.HUSH s instead). The client keeps the same rule (useWeapon).
function Specials.hushed(weapon, player: Player): boolean
	local every = K.Sfx.HUSH[weapon.id]
	if not every then
		return false
	end
	local mine = lastSound[player] or {}
	lastSound[player] = mine
	local now = os.clock()
	if now - (mine[weapon.id] or 0) < every then
		return true
	end
	mine[weapon.id] = now
	return false
end

-- Fire on a dummy: it burns for BURN s (each new flame restarts the count), takes BURN_DAMAGE every
-- BURN_TICK (harm "fire": chars the skin, floors it), and may set the ones next to it alight.
function Specials.alight(d)
	if d.burnTick or not d.model.Parent or not Settings.get(Settings.host(), "BurningDummies") then
		return
	end
	local now = os.clock()
	local already = d.burningUntil and d.burningUntil > now
	d.burningUntil = now + BURN
	if already then
		return
	end
	d.model:SetAttribute("Burning", true)
	local torso = d.model:FindFirstChild("UpperTorso")
	local crackle = torso and K.Sfx.FIRE_BURNING_LOOP and K.Sfx.loop(torso, K.Sfx.FIRE_BURNING_LOOP, 0.45, 120)
	task.spawn(function()
		while d.model.Parent and d.burningUntil and os.clock() < d.burningUntil do
			task.wait(BURN_TICK)
			d.burnTick = true -- its own burning does not restart the count (harm "fire" calls alight)
			K.harm(d, BURN_DAMAGE, "fire", nil)
			d.burnTick = nil
			local t = d.model:FindFirstChild("UpperTorso") :: BasePart?
			if t then
				for model, other in K.dummies do
					local ot = other ~= d and model:FindFirstChild("UpperTorso") :: BasePart?
					if ot and other.state ~= "Dead" and not (other.burningUntil and other.burningUntil > os.clock())
						and os.clock() >= (other.burntOut or 0)
						and (ot.Position - t.Position).Magnitude < SPREAD_REACH and math.random() < SPREAD_CHANCE then
						Specials.alight(other)
					end
				end
			end
		end
		d.burningUntil = nil
		d.burntOut = os.clock() + BURNT_OUT
		if crackle then
			crackle:Destroy()
		end
		if d.model.Parent then
			d.model:SetAttribute("Burning", nil)
		end
	end)
end

-- The boilgun's water has them steaming: BOIL_LOSS goes every tick for BOIL_TICKS (another blast adds
-- more), bubbles come off (client "Boil"), and at BOIL_DEAD it is a KO. A zombie does not mind.
local function steamUp(d, origin: Vector3)
	if d.zombie then
		return
	end
	if d.boiling then
		d.boiling += BOIL_TICKS // 2 -- hit again: it boils on longer
		return
	end
	d.boiling = BOIL_TICKS
	K.addInjury(d, "boiling mad")
	local torso = d.model:FindFirstChild("UpperTorso")
	local sizzle = torso and K.Sfx.BOIL_SIZZLE and K.Sfx.loop(torso, K.Sfx.BOIL_SIZZLE, 0.6, 100)
	task.spawn(function()
		while d.boiling and d.boiling > 0 and d.model.Parent do
			d.boiling -= 1
			d.blood = math.max(0, d.blood - BOIL_LOSS)
			K.fx:FireAllClients("Boil", nil, d.model)
			if d.state ~= "Dead" then
				if d.blood <= BOIL_DEAD then
					K.kill(d)
				else
					K.harm(d, 2, "boil", origin) -- on the floor while it boils
				end
			end
			K.sync(d)
			task.wait(BOIL_TICK)
		end
		d.boiling = nil
		if sizzle then
			sizzle:Destroy()
		end
	end)
end

local function exclude(...): RaycastParams
	local params = RaycastParams.new()
	params.FilterDescendantsInstances = { ... }
	return params
end

local function bodyParts(d): { BasePart }
	local out = {}
	for _, part in d.model:GetChildren() do
		if part:IsA("BasePart") then
			table.insert(out, part)
		end
	end
	return out
end

-- Free the body for the server to move: nobody holding it, nobody else simulating it.
local function takeOver(d)
	if d.heldBy or d.looseOwner then
		K.release(d, Vector3.zero)
	end
end

local function setVelocity(d, velocity: Vector3, spinBy: number?)
	local spinV = spinBy and Random.new():NextUnitVector() * spinBy
	for _, part in bodyParts(d) do
		part.AssemblyLinearVelocity = velocity
		if spinV then
			part.AssemblyAngularVelocity = spinV
		end
	end
end

-- A rope between the shooter's hand and the dummy's torso, `length` studs at most.
local function rope(char: Model, d, length: number): RopeConstraint?
	local hand = char:FindFirstChild("RightHand") or char:FindFirstChild("HumanoidRootPart")
	local torso = d.model:FindFirstChild("UpperTorso")
	if not hand or not torso then
		return nil
	end
	local a0 = Instance.new("Attachment")
	a0.Name = "RopeEnd"
	a0.Parent = hand
	local a1 = Instance.new("Attachment")
	a1.Name = "RopeEnd"
	a1.Parent = torso
	local r = Instance.new("RopeConstraint")
	r.Attachment0, r.Attachment1 = a0, a1
	r.Visible, r.Thickness, r.Color = true, 0.12, ROPE
	r.Length = length
	r.Parent = torso
	r.Destroying:Once(function()
		a0:Destroy()
		a1:Destroy()
	end)
	return r
end

-- Yank the dummy towards the shooter for `seconds`.
local function reel(d, char: Model, speed: number, seconds: number)
	local root = char:FindFirstChild("HumanoidRootPart") :: BasePart?
	local t0 = os.clock()
	while os.clock() - t0 < seconds and root and root.Parent and d.model.Parent do
		local torso = d.model:FindFirstChild("UpperTorso") :: BasePart?
		if not torso then
			break
		end
		local to = root.Position - torso.Position
		if to.Magnitude < 4 then
			break
		end
		setVelocity(d, to.Unit * speed + UP * 8)
		task.wait(0.05)
	end
end

-- One ray; a monster takes it on its own, a dummy is returned with the part and the point.
local function shoot(char: Model, origin: Vector3, dir: Vector3, range: number, weapon, player: Player)
	local result = workspace:Raycast(origin, dir * range, exclude(char))
	local target = result and result.Position or origin + dir * range
	local d = result and K.dummyOf(result.Instance)
	if result and not d and K.Monsters.damage(result.Instance, (weapon.dmg or 1) * 10, dir, player) then
		return nil, result, target
	end
	return d, result, target
end

-- ---- the weapons ----

local function flame(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	K.fx:FireAllClients("Flame", char, origin, dir, weapon.range)
	local params = exclude(char)
	for model, d in K.dummies do
		local torso = model:FindFirstChild("UpperTorso") :: BasePart?
		local to = torso and torso.Position - origin
		if to and to.Magnitude < weapon.range and to.Unit:Dot(dir) > FLAME_CONE then
			local seen = workspace:Raycast(origin, to, params)
			if not seen or seen.Instance:IsDescendantOf(model) then
				K.harm(d, weapon.dmg, "fire", origin)
			end
		end
	end
	local ray = workspace:Raycast(origin, dir * weapon.range, params)
	local tip = ray and ray.Position or origin + dir * weapon.range
	K.Monsters.blast(tip, 5, weapon.dmg * 3, player)
	if ray and not K.dummyOf(ray.Instance) and os.clock() > (nextPatch[player] or 0) then
		nextPatch[player] = os.clock() + 0.8
		task.spawn(function() -- the floor it licks burns for a few seconds (no holes: not a molotov)
			K.fx:FireAllClients("Fire", nil, ray.Position, 4, 3)
			Specials.patch(ray.Position, 5, 6, function()
				K.smash(ray.Position, 5, 3, Vector3.zero, 0, "fire")
			end)
		end)
	end
end

local function thaw(d, ice, anchored)
	d.frozenUntil = nil
	for _, shell in ice do
		shell:Destroy()
	end
	for _, part in anchored do
		if part.Parent then
			part.Anchored = false
		end
	end
	if d.model.Parent then
		d.model:SetAttribute("Frozen", nil)
		K.fx:FireAllClients("Thaw", nil, d.model:GetPivot().Position)
		play("ICE_SHATTER", d.model:GetPivot().Position)
	end
end

local function freeze(d)
	local now = os.clock()
	if d.frozenUntil then
		d.frozenUntil = now + FREEZE -- frozen again: longer
		return
	end
	takeOver(d)
	d.frozenUntil = now + FREEZE
	local ice, anchored = {}, {}
	for _, part in bodyParts(d) do
		if part.Transparency < 1 then
			local shell = Instance.new("Part")
			shell.Name = "Ice"
			shell.Size = part.Size + Vector3.one * 0.35
			shell.CFrame = part.CFrame
			shell.Material = Enum.Material.Ice
			shell.Color = ICE
			shell.Transparency = 0.35
			shell.Anchored, shell.CanCollide, shell.CanQuery, shell.CanTouch = true, false, false, false
			shell.Parent = workspace
			table.insert(ice, shell)
		end
		if not part.Anchored then
			part.AssemblyLinearVelocity = Vector3.zero
			part.Anchored = true
			table.insert(anchored, part)
		end
	end
	d.model:SetAttribute("Frozen", true)
	play("ICE_FREEZE", d.model:GetPivot().Position)
	d.burningUntil = nil -- ice puts the fire out
	task.spawn(function()
		while d.frozenUntil and os.clock() < d.frozenUntil and d.model.Parent do
			task.wait(0.2)
		end
		thaw(d, ice, anchored)
	end)
end

Specials.freeze = freeze -- the blizzard's (server/Disasters, through init.server)

local function frost(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local d, result, target = shoot(char, origin, dir, weapon.range, weapon, player)
	K.fx:FireAllClients("Shot", char, weapon.id, origin, target, result ~= nil, true)
	if d and result and result.Instance.Parent then
		K.hit(d, result.Instance, dir, weapon.dmg, 0, "blunt", target, origin)
		if d.state ~= "Dead" then
			freeze(d)
		end
	end
end

local function boil(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local rng = Random.new()
	local scalded = {}
	local right = dir:Cross(UP)
	right = right.Magnitude > 0.01 and right.Unit or Vector3.xAxis
	local up = right:Cross(dir).Unit
	for pellet = 1, 7 do
		local aim = (dir + right * rng:NextNumber(-1, 1) * 0.13 + up * rng:NextNumber(-1, 1) * 0.13).Unit
		local d, result, target = shoot(char, origin, aim, weapon.range, weapon, player)
		K.fx:FireAllClients("Shot", char, weapon.id, origin, target, result ~= nil, pellet == 1)
		if d and result and result.Instance.Parent and not scalded[d] then
			scalded[d] = true
			K.hit(d, result.Instance, aim, weapon.dmg, weapon.push, "blunt", target, origin)
		end
	end
	for d in scalded do -- the blood in it starts to boil
		steamUp(d, origin)
	end
end

local function tase(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local d, result, target = shoot(char, origin, dir, weapon.range, weapon, player)
	K.fx:FireAllClients("Shot", char, weapon.id, origin, target, result ~= nil, true)
	if not (d and result and result.Instance.Parent) then
		return
	end
	takeOver(d)
	K.hit(d, result.Instance, dir, weapon.dmg, weapon.push, "blunt", target, origin)
	if d.state == "Dead" then
		return
	end
	K.knockDown(d, 3.5, "Knocked down")
	K.fx:FireAllClients("Tase", char, result.Instance, 1.6)
	task.spawn(function() -- twitching on the floor while the current runs
		for _ = 1, 10 do
			task.wait(0.15)
			if not d.model.Parent or d.heldBy then
				return
			end
			for _, part in bodyParts(d) do
				part.AssemblyAngularVelocity = Random.new():NextUnitVector() * 6 -- a twitch, not a roll away
			end
		end
	end)
end

-- Each player's lassoed dummies, oldest first: { d, rope }. A tie comes off when its time is up or
-- when the right mouse lets it go (Specials.lassoCut), whichever is first.
local tied = {} :: { [Player]: { { d: any, rope: Instance } } }
local function untie(player: Player, tie)
	local list = tied[player]
	local i = list and table.find(list, tie)
	if not i then return end -- already let go
	table.remove(list, i)
	if #list == 0 then tied[player] = nil end
	tie.rope:Destroy()
	local d = tie.d
	d.lassoed = nil
	if d.model.Parent and not d.heldBy then
		K.release(d, Vector3.zero, player) -- the thrower keeps it until it settles, then the server
	end
end
game:GetService("Players").PlayerRemoving:Connect(function(player)
	for _, tie in table.clone(tied[player] or {}) do untie(player, tie) end
end)

local function lasso(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local result = workspace:Spherecast(origin, 1.2, dir * weapon.range, exclude(char))
	local target = result and result.Position or origin + dir * weapon.range
	local d = result and K.dummyOf(result.Instance)
	K.fx:FireAllClients("Shot", char, weapon.id, origin, target, d ~= nil, true)
	if not d or d.lassoed or d.state == "Dead" then
		return
	end
	d.lassoed = true
	takeOver(d)
	K.knockDown(d, LASSO_DRAG + 1, "Knocked down")
	local torso = d.model:FindFirstChild("UpperTorso") :: BasePart?
	local r = torso and rope(char, d, (torso.Position - origin).Magnitude + 1)
	if not r then
		d.lassoed = nil
		return
	end
	K.say(d, "Whoa, whoa!")
	play("HARPOON_REEL", origin, 0.8, 0.7)
	reel(d, char, 50, 0.6)
	r.Length = LASSO_LENGTH -- now it trails behind on the rope; the thrower simulates it, so it drags smoothly
	K.setOwner(d.model, player)
	local tie = { d = d, rope = r }
	local list = tied[player] or {}
	tied[player] = list
	table.insert(list, tie)
	task.delay(LASSO_DRAG, untie, player, tie)
end

-- Right mouse with the lasso: lets go of the dummy caught last (the next one before it on the next click).
function Specials.lassoCut(player: Player)
	local list = tied[player]
	local tie = list and list[#list]
	if tie then untie(player, tie) end
end

local function harpoon(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local d, result, target = shoot(char, origin, dir, weapon.range, weapon, player)
	K.fx:FireAllClients("Shot", char, weapon.id, origin, target, result ~= nil, d ~= nil)
	task.wait((target - origin).Magnitude / weapon.speed) -- the spear's flight (the client draws it)
	if not (d and result and result.Instance.Parent) then
		if result and not d then
			K.Map.blast(target, 1.2, 25)
		end
		return
	end
	K.hit(d, result.Instance, dir, weapon.dmg, 0, "blade", target, origin)
	if d.state == "Dead" or d.lassoed then
		return
	end
	takeOver(d)
	K.knockDown(d, 2.5, "Knocked down")
	local r = rope(char, d, (target - origin).Magnitude + 2)
	play("HARPOON_REEL", origin)
	reel(d, char, 75, 0.8)
	if r then
		r:Destroy()
	end
end

-- Grapple: the hook bites into whatever it meets and the line reels the SHOOTER in. The shooter's own
-- client moves its character along the line (Fx "Grapple"); the server only watches where they get to.
-- Bitten into a dummy, the ride ends in a flying kick that floors it once they reach it.
local GRAPPLE_PULL = 140 -- studs/s the line reels in (client Fx GRAPPLE_PULL)
local GRAPPLE_KICK = 7 -- studs from the dummy's torso that count as arrived

local function grapple(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local d, result, target = shoot(char, origin, dir, weapon.range, weapon, player)
	K.fx:FireAllClients("Shot", char, weapon.id, origin, target, result ~= nil, d ~= nil)
	if not result then
		return -- nothing in reach: the hook flies out and the line winds it back
	end
	task.wait((target - origin).Magnitude / weapon.speed) -- the hook's flight (the client draws it)
	local torso = d and d.model:FindFirstChild("UpperTorso") :: BasePart?
	local ride = (target - origin).Magnitude / GRAPPLE_PULL + 0.7 -- + slack for curving in on WASD
	K.fx:FireAllClients("Grapple", char, target, ride, torso)
	play("HARPOON_REEL", origin, 1.25)
	if not (d and torso) then
		return
	end
	local root = char:FindFirstChild("HumanoidRootPart") :: BasePart?
	local t0 = os.clock()
	while os.clock() - t0 < ride + 0.3 do
		task.wait(0.05)
		if not (root and root.Parent and torso.Parent) or d.state == "Dead" then
			return
		end
		local gap = torso.Position - root.Position
		if gap.Magnitude < GRAPPLE_KICK then
			takeOver(d)
			local flat = gap * Vector3.new(1, 0, 1)
			local push = if flat.Magnitude > 0.1 then flat.Unit else dir
			K.hit(d, torso, push, weapon.dmg, weapon.push, "blunt", torso.Position, root.Position)
			if d.state ~= "Dead" then
				K.knockDown(d, 2.5, "Knocked down")
			end
			K.fx:FireAllClients("GrappleKick", char, torso.Position)
			return
		end
	end
end

local GRAV_PUNT_TIME = 3 -- s a punted body lands its first hits hard (init.server PUNT_TIME)
local GRAV_PUNT_BLAST, GRAV_PUNT_POWER = 3.5, 70 -- radius / power of the dent a punt leaves in the map

local function gravPunt(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local result = workspace:Spherecast(origin, 1.5, dir * weapon.range, exclude(char))
	local target = result and result.Position or origin + dir * weapon.range
	local d = result and K.dummyOf(result.Instance)
	K.fx:FireAllClients("Shot", char, weapon.id, origin, target, result ~= nil, d ~= nil)
	if not result then
		return
	end
	if d then
		takeOver(d)
		K.hit(d, result.Instance, dir, weapon.dmg, 0, "blunt", target, origin)
		if d.state ~= "Dead" then
			K.knockDown(d, 2.5, "Knocked down")
		end
		setVelocity(d, dir * weapon.push + UP * 35, 4) -- lifted, or it only skids along the floor
		d.punt = { by = player, untilTime = os.clock() + GRAV_PUNT_TIME }
	elseif not K.Monsters.damage(result.Instance, weapon.dmg * 10, dir, player) then
		local p = result.Instance
		if p:IsA("BasePart") and not p.Anchored then
			p:ApplyImpulse(dir * weapon.push * p.AssemblyMass)
		else -- a wall or the floor: the shove caves it in (Map.blast: chunks fly off)
			K.Map.blast(target, GRAV_PUNT_BLAST, GRAV_PUNT_POWER)
		end
	end
end

local function placeC4(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3, aimed: boolean)
	local list = charges[player] or {}
	charges[player] = list
	if aimed then -- the detonator: every charge of ours goes off
		charges[player] = {}
		player:SetAttribute("C4Out", nil) -- clients drop the detonator from the left hand
		play("C4_BEEP", origin)
		for i, p in list do
			if p.Parent then
				local position = p.Position
				p:Destroy()
				task.delay(i * 0.12, K.explode, position, K.Sfx.GRENADE_BOOM, 1.2)
			end
		end
		return
	end
	if #list >= MAX_C4 then
		table.remove(list, 1):Destroy() -- the oldest fizzles out
	end
	local p = Instance.new("Part")
	p.Name = weapon.id
	p.Shape = Enum.PartType.Ball
	p.Size = Vector3.one * 0.7
	p.Color = Color3.fromRGB(220, 210, 180)
	p.Position = origin + dir * 2.5
	p:SetAttribute("Projectile", true) -- clients dress it in the C4 mesh
	p.Parent = workspace
	p:SetNetworkOwner(nil)
	p.AssemblyLinearVelocity = dir * weapon.speed + UP * 10
	require(script.Parent.SlowMo).thrown(p)
	table.insert(list, p)
	player:SetAttribute("C4Out", #list) -- clients put the detonator in the left hand
	p.Destroying:Once(function() -- fizzled out, timed out or set off
		local now = charges[player]
		local i = now and table.find(now, p)
		if i then
			table.remove(now, i)
			player:SetAttribute("C4Out", if #now > 0 then #now else nil)
		end
	end)
	local stuck = false
	p.Touched:Connect(function(other)
		if stuck or other:IsDescendantOf(char) or not other.CanCollide and not K.dummyOf(other) then
			return
		end
		-- the real surface it hit, back along the flight: the charge goes flat on it, putty side down
		-- (the mesh's base is 0.13 under its origin), not left hanging where the ball first touched
		local v = p.AssemblyLinearVelocity
		local along = if v.Magnitude > 1 then v.Unit else (other.Position - p.Position).Unit
		local params = exclude(char, p, table.unpack(list))
		local hit = workspace:Raycast(p.Position - along * 1.5, along * 3, params)
			or workspace:Raycast(p.Position + UP, -UP * 3, params)
		if not hit then
			return -- brushed something the rays can't find (an invisible trigger): keep flying
		end
		other = hit.Instance
		stuck = true
		local n = hit.Normal
		local side = n:Cross(along)
		side = if side.Magnitude > 0.05 then side.Unit else n:Cross(Vector3.xAxis).Unit
		p.AssemblyLinearVelocity, p.AssemblyAngularVelocity = Vector3.zero, Vector3.zero
		p.CFrame = CFrame.fromMatrix(hit.Position + n * 0.13, side, n)
		play("C4_STICK", p.Position)
		if other.Anchored then
			p.Anchored = true
		else
			local weld = Instance.new("WeldConstraint")
			weld.Part0, weld.Part1 = p, other
			weld.Parent = p
		end
		p.CanCollide = false
	end)
	Debris:AddItem(p, 90)
end

local function placeMine(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local flatDir = dir * Vector3.new(1, 0, 1)
	flatDir = flatDir.Magnitude > 0.05 and flatDir.Unit or Vector3.zAxis
	local down = workspace:Raycast(origin + flatDir * 4 + UP, -UP * 12, exclude(char))
	if not down then
		return
	end
	local list = mines[player] or {}
	mines[player] = list
	if #list >= MAX_MINES then
		table.remove(list, 1):Destroy()
	end
	local p = Instance.new("Part")
	p.Name = weapon.id
	p.Size = Vector3.new(1, 0.3, 1)
	p.Transparency = 1
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch = true, false, false, false
	p.CFrame = CFrame.lookAlong(down.Position + UP * 0.08, flatDir)
	p:SetAttribute("Projectile", true) -- clients dress it in the landmine mesh
	p.Parent = workspace
	table.insert(list, p)
	if K.Sfx.LANDMINE_ARM then
		play("LANDMINE_ARM", p.Position)
	else
		K.Sfx.play({ K.Sfx.UI_CLICK, 0.6, 1 }, p.Position)
	end
	task.spawn(function()
		task.wait(MINE_ARM)
		local placed = os.clock()
		while p.Parent and os.clock() - placed < 180 do
			for model in K.dummies do
				local torso = model:FindFirstChild("UpperTorso") :: BasePart?
				local off = torso and torso.Position - p.Position
				if off and Vector3.new(off.X, 0, off.Z).Magnitude < MINE_REACH and math.abs(off.Y) < 6 then
					local position = p.Position
					p:Destroy()
					K.explode(position, K.Sfx.GRENADE_BOOM, 1)
					return
				end
			end
			task.wait(0.1)
		end
		p:Destroy()
	end)
end

local function spear(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local skip = { char }
	local first, landed = nil, 0
	local from = origin
	local left = weapon.range
	while landed < SPEAR_PIERCE and left > 0 do
		local result = workspace:Raycast(from, dir * left, exclude(table.unpack(skip)))
		if not result then
			break
		end
		first = first or result.Position
		local d = K.dummyOf(result.Instance)
		if not d then
			K.Monsters.damage(result.Instance, weapon.dmg * 10, dir, player)
			break -- a wall or a monster stops it
		end
		K.hit(d, result.Instance, dir, weapon.dmg, weapon.push, "blade", result.Position, origin)
		landed += 1
		table.insert(skip, d.model)
		left -= (result.Position - from).Magnitude
		from = result.Position
	end
	local to = first or origin + dir * weapon.range
	K.fx:FireAllClients("Shot", char, weapon.id, origin, to, landed > 0, true)
	local sounds = K.Sfx.WEAPON[weapon.id] or {}
	if landed > 0 and sounds.hit then
		K.Sfx.play(sounds.hit, to, player)
	elseif landed == 0 and sounds.swing then
		K.Sfx.play(sounds.swing, origin, player)
	end
end

-- Balloon gun: every hit ties a balloon on a string to the limb it struck. What the balloons do to the
-- body depends on how many it has: one brakes its fall to BALLOON_FALL studs/s (and can never lift
-- it), two hold it at the height it had when the count became two, three and more carry it up,
-- BALLOON_RISE studs/s for each one past two. The lift is a VectorForce on each tied limb, so the body
-- hangs from the limbs that were hit; the balloon itself only floats at the end of its string. Each
-- balloon pops after BALLOON_LIFE s (the oldest first when a body gets more than BALLOON_MAX), so a
-- lifted body comes back down: hovering, then gently.
local BALLOON_LIFE = 25
local BALLOON_MAX = 6
local BALLOON_STRING = 5 -- studs
local BALLOON_FALL = 7 -- studs/s the last balloon lets it sink at
local BALLOON_RISE = 6 -- studs/s per balloon past two
local BALLOON_COLOURS = {
	Color3.fromRGB(235, 40, 50), Color3.fromRGB(40, 120, 235), Color3.fromRGB(250, 200, 30),
	Color3.fromRGB(60, 200, 90), Color3.fromRGB(240, 90, 200), Color3.fromRGB(255, 140, 30),
}
local BALLOON_LINES = { "Hey! Put me down!", "Whoa, whoa, WHOA!", "I'm floating?!", "Not the balloons!" }
-- [d] = { balloons = { { part, force, a0, born } }, mass, count (last seen), holdY, nextKnock }
local lifted = {}
local liftLoop: RBXScriptConnection? = nil
local balloonFolder: Folder? = nil

local function popBalloon(b, quiet: boolean?)
	if not quiet and b.part.Parent then
		play("ROCKET_JUMP_POP", b.part.Position, 2.2, 0.8)
	end
	b.part:Destroy() -- its string goes with it
	b.force:Destroy()
	b.a0:Destroy()
end

local function liftStep()
	local now = os.clock()
	local g = workspace.Gravity
	for d, L in lifted do
		local torso = d.model:FindFirstChild("UpperTorso") :: BasePart?
		for i = #L.balloons, 1, -1 do
			local b = L.balloons[i]
			if not d.model.Parent or not torso or now - b.born > BALLOON_LIFE or not b.a0.Parent or not b.a0.Parent.Parent then
				popBalloon(b, not d.model.Parent)
				table.remove(L.balloons, i)
			end
		end
		local n = #L.balloons
		if n == 0 or not torso then
			lifted[d] = nil
			continue
		end
		local v = torso.AssemblyLinearVelocity
		if n ~= L.count then
			L.count = n
			L.holdY = if n == 2 then torso.Position.Y else nil -- two hold it right where it is now
		end
		local up, most
		if n == 1 then -- a brake, never a lift: up to 0.95 g once it sinks no faster than BALLOON_FALL
			up = g + 4 * (-BALLOON_FALL - v.Y)
			most = if v.Y < -BALLOON_FALL then 1.8 else 0.95
		elseif n == 2 then -- hover: a spring to the height it had, damped
			up = g + 6 * (L.holdY - torso.Position.Y) - 3 * v.Y
			most = 2.2
		else
			up = g + 4 * (BALLOON_RISE * (n - 2) - v.Y)
			most = 3
		end
		local lift = math.clamp(L.mass * up, 0, most * L.mass * g)
		local drag = -Vector3.new(v.X, 0, v.Z) * L.mass * 0.8 -- air drag: hanging, not swinging off
		local each = (Vector3.yAxis * lift + drag) / n
		for _, b in L.balloons do
			b.force.Force = each
		end
		if d.state ~= "Dead" and now > L.nextKnock then -- limp the whole ride, or it tries to stand in the air
			L.nextKnock = now + 1
			K.knockDown(d, 1.5, "Knocked down")
		end
	end
	if next(lifted) == nil and liftLoop then
		liftLoop:Disconnect()
		liftLoop = nil
	end
end

-- The limb of the body that `inst` belongs to (a hat or hair: the head).
local function limbOf(d, inst: Instance): BasePart?
	while inst.Parent and inst.Parent ~= d.model do
		inst = inst.Parent
	end
	if inst:IsA("BasePart") and inst.Name ~= "HumanoidRootPart" then
		return inst
	end
	return d.model:FindFirstChild(if inst:IsA("Accessory") then "Head" else "UpperTorso") :: BasePart?
end

local function tieBalloon(d, limb: BasePart, at: Vector3)
	local L = lifted[d]
	if not L then
		L = { balloons = {}, mass = 0, count = 0, nextKnock = 0 }
		lifted[d] = L
	end
	if #L.balloons >= BALLOON_MAX then
		popBalloon(table.remove(L.balloons, 1))
	end
	if not (balloonFolder and balloonFolder.Parent) then
		balloonFolder = Instance.new("Folder")
		balloonFolder.Name = "Balloons"
		balloonFolder.Parent = workspace
	end
	local mass = 0
	for _, part in bodyParts(d) do
		mass += part:GetMass()
	end
	L.mass = mass
	local a0 = Instance.new("Attachment")
	a0.Name = "BalloonString"
	a0.Position = limb.CFrame:PointToObjectSpace(at)
	a0.Parent = limb
	local force = Instance.new("VectorForce")
	force.Name = "BalloonLift"
	force.RelativeTo = Enum.ActuatorRelativeTo.World
	force.ApplyAtCenterOfMass = false -- pulls at the knot: the body hangs from where it was hit
	force.Force = Vector3.zero
	force.Attachment0 = a0
	force.Parent = limb
	local balloon = Instance.new("Part")
	balloon.Name = "Balloon"
	balloon.Size = Vector3.new(2.2, 2.2, 2.2)
	balloon.Color = BALLOON_COLOURS[math.random(#BALLOON_COLOURS)]
	balloon.Material = Enum.Material.SmoothPlastic
	balloon.Reflectance = 0.15
	balloon.CanCollide, balloon.CanQuery, balloon.CanTouch = false, false, false
	balloon.CustomPhysicalProperties = PhysicalProperties.new(0.01, 0, 0)
	balloon.CFrame = CFrame.new(at + UP * BALLOON_STRING)
	local shape = Instance.new("SpecialMesh")
	shape.MeshType = Enum.MeshType.Sphere
	shape.Scale = Vector3.new(1, 1.22, 1) -- an egg, not a ball
	shape.Parent = balloon
	local knot = Instance.new("Attachment")
	knot.Position = Vector3.new(0, -1.35, 0)
	knot.Parent = balloon
	local float = Instance.new("VectorForce") -- its own weight and a little more: the string stays taut
	float.RelativeTo = Enum.ActuatorRelativeTo.World
	float.Force = UP * balloon:GetMass() * workspace.Gravity * 1.5
	float.Attachment0 = knot
	float.Parent = balloon
	local line = Instance.new("RopeConstraint")
	line.Attachment0, line.Attachment1 = a0, knot
	line.Length = BALLOON_STRING
	line.Visible, line.Thickness, line.Color = true, 0.06, BrickColor.new("Institutional white")
	line.Parent = balloon
	balloon.Parent = balloonFolder
	table.insert(L.balloons, { part = balloon, force = force, a0 = a0, born = os.clock() })
	if not liftLoop then
		liftLoop = RunService.Heartbeat:Connect(liftStep)
	end
end

-- Pop the balloon `part` (a shot, a swing or a blast got it): out of its body's list, the lift recounts.
local function popPart(part: BasePart): boolean
	for _, L in lifted do
		for i, b in L.balloons do
			if b.part == part then
				table.remove(L.balloons, i)
				K.fx:FireAllClients("BalloonPop", nil, part.Position, part.Color)
				popBalloon(b)
				return true
			end
		end
	end
	return false
end

-- Every weapon use goes through here first (init.server): balloons on the line of a shot (or within a
-- swing's reach) pop, unless something solid is in between. The shot itself carries on as before: a
-- bullet goes through a balloon. Thrown things and rockets pop them with their blast (popNear).
function Specials.popBalloons(weapon, char: Model, origin: Vector3, dir: Vector3)
	if not (balloonFolder and balloonFolder.Parent) or #balloonFolder:GetChildren() == 0 then
		return
	end
	local melee = weapon.kind == "melee"
	if not (melee or weapon.kind == "gun" or weapon.kind == "knife" or weapon.kind == "bow") then
		return
	end
	local only = RaycastParams.new()
	only.FilterType = Enum.RaycastFilterType.Include
	only.FilterDescendantsInstances = { balloonFolder }
	local reach = (weapon.range or 10) + (if melee then 2 else 0)
	local walls = exclude(char)
	local from = origin
	for _ = 1, 4 do -- a line can pass through a few balloons in a bunch
		local left = reach - (from - origin).Magnitude
		if left <= 0 then
			break
		end
		-- the hit test needs CanQuery: on only for this cast (no other ray ever sees a balloon)
		for _, p in balloonFolder:GetChildren() do
			p.CanQuery = true
		end
		local r = if melee then workspace:Spherecast(from, 2, dir * left, only) else workspace:Raycast(from, dir * left, only)
		for _, p in balloonFolder:GetChildren() do
			p.CanQuery = false
		end
		if not r then
			break
		end
		local blocked = workspace:Raycast(origin, r.Position - origin, walls)
		if blocked and (blocked.Position - origin).Magnitude < (r.Position - origin).Magnitude - 1.2 and not melee then
			break
		end
		popPart(r.Instance :: BasePart)
		from = r.Position + dir * 0.1
	end
end

-- A blast pops every balloon within `radius` of `position`.
function Specials.popNear(position: Vector3, radius: number)
	if not (balloonFolder and balloonFolder.Parent) then
		return
	end
	for _, p in balloonFolder:GetChildren() do
		if p:IsA("BasePart") and (p.Position - position).Magnitude < radius + 1.1 then
			popPart(p)
		end
	end
end

local function balloonGun(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local d, result, target = shoot(char, origin, dir, weapon.range, weapon, player)
	K.fx:FireAllClients("Shot", char, weapon.id, origin, target, result ~= nil, true)
	local limb = d and result and result.Instance.Parent and limbOf(d, result.Instance)
	if not limb then
		return
	end
	takeOver(d)
	if d.state ~= "Dead" then
		K.knockDown(d, 2, "Knocked down")
		if math.random() < 0.4 then
			K.say(d, BALLOON_LINES[math.random(#BALLOON_LINES)])
		end
	end
	tieBalloon(d, limb, target)
end

-- The Balloon item: the same balloon, tied by hand to the limb the crosshair is on, within reach.
local function tieByHand(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local result = workspace:Raycast(origin, dir * weapon.range, exclude(char))
	local d = result and K.dummyOf(result.Instance)
	local limb = d and limbOf(d, result.Instance)
	if not limb or d.model:GetAttribute("TutorialFor") then
		return
	end
	takeOver(d)
	if d.state ~= "Dead" then
		K.knockDown(d, 2, "Knocked down")
		if math.random() < 0.4 then
			K.say(d, BALLOON_LINES[math.random(#BALLOON_LINES)])
		end
	end
	tieBalloon(d, limb, result.Position)
end

-- Nail gun: a nail that meets a body stays in it for good, on the limb it hit, wherever the body goes. One that
-- has a wall or the floor within NAIL_REACH behind the limb goes on into that too: the limb is held there, the
-- rest hangs from it. A living body is let go after NAIL_HOLD s (every new nail starts it again), a dead one
-- stays up; being picked up, anything that tears it NAIL_TORN studs off, or the wall breaking frees the limb.
local NAIL_LONG, NAIL_IN = 1.5, 0.7 -- studs, and how much of it is in the body
local NAIL_REACH = 3
local NAIL_HOLD = 10
local NAIL_TORN = 3.5
local NAIL_MAX = 180 -- nails there are at once, the oldest go
local NAIL_PINS = 40 -- limbs nailed up at once, the oldest are let go
local NAIL_LINES = { "OW! A nail?!", "I'm not a picture frame!", "Get it OUT!", "That's going to rust!", "I'm stuck!" }
local nails: { { BasePart } } = {} -- shank, head
local nailPins: { any } = {} -- { d, limb, wall, a0, a1, align, untilTime }
local nailLoop = false

local function nailPart(size: Vector3, color: Color3): Part
	local p = Instance.new("Part")
	p.Name, p.Size, p.Color, p.Material = "Nail", size, color, Enum.Material.Metal
	p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow, p.Massless = false, false, false, false, true
	p.RootPriority = -127 -- the body's parts lead, never a nail
	return p
end

local function pullNail(i: number)
	for _, p in table.remove(nails, i) :: { BasePart } do
		p:Destroy()
	end
end

local function stickNail(limb: BasePart, at: Vector3, dir: Vector3)
	local shank = nailPart(Vector3.new(0.13, 0.13, NAIL_LONG), Color3.fromRGB(150, 156, 166))
	shank.CFrame = CFrame.lookAlong(at - dir * (NAIL_LONG / 2 - NAIL_IN), dir)
	local head = nailPart(Vector3.new(0.12, 0.42, 0.42), Color3.fromRGB(196, 201, 210))
	head.Shape = Enum.PartType.Cylinder
	head.CFrame = shank.CFrame * CFrame.new(0, 0, NAIL_LONG / 2) * CFrame.Angles(0, math.pi / 2, 0)
	for _, p in { shank, head } do -- both the limb's own (sever): they go wherever it does, cut off too
		local weld = Instance.new("WeldConstraint")
		weld.Part0, weld.Part1 = limb, p
		weld.Parent = p
		p.Parent = limb
	end
	table.insert(nails, { shank, head })
	for i = #nails, 1, -1 do
		if not nails[i][1]:IsDescendantOf(workspace) then
			pullNail(i)
		end
	end
	if #nails > NAIL_MAX then
		pullNail(1)
	end
end

local function unpin(i: number)
	local pin = table.remove(nailPins, i)
	pin.align:Destroy()
	pin.a0:Destroy()
	pin.a1:Destroy()
end

local function watchPins()
	if nailLoop then
		return
	end
	nailLoop = true
	task.spawn(function()
		while #nailPins > 0 do
			task.wait(0.2)
			local now = os.clock()
			for i = #nailPins, 1, -1 do
				local pin = nailPins[i]
				local d = pin.d
				if not (pin.limb:IsDescendantOf(workspace) and pin.wall:IsDescendantOf(workspace) and pin.wall.Anchored) or d.heldBy
					or (d.state ~= "Dead" and now > pin.untilTime and pin.limb:IsDescendantOf(d.model))
					or (pin.a0.WorldPosition - pin.a1.WorldPosition).Magnitude > NAIL_TORN then
					unpin(i)
				end
			end
		end
		nailLoop = false
	end)
end

local function pinLimb(d, limb: BasePart, at: Vector3, wall: BasePart, spot: Vector3)
	takeOver(d)
	if d.state ~= "Dead" then
		K.knockDown(d, NAIL_HOLD, "Knocked down")
	end
	local hangs = false
	for _, pin in nailPins do
		if pin.d == d then
			pin.untilTime = os.clock() + NAIL_HOLD -- nailed again: longer, by every nail in it
			hangs = hangs or pin.limb == limb
		end
	end
	if hangs then
		return
	end
	local mass = 0
	for _, part in bodyParts(d) do
		mass += part:GetMass()
	end
	local a0, a1 = Instance.new("Attachment"), Instance.new("Attachment")
	a0.Name, a1.Name = "Nailed", "Nailed"
	a0.Parent, a1.Parent = limb, wall
	a0.WorldPosition, a1.WorldPosition = at, spot
	local align = Instance.new("AlignPosition")
	align.Name = "Nailed"
	align.Attachment0, align.Attachment1 = a0, a1
	align.MaxForce, align.MaxVelocity, align.Responsiveness = mass * workspace.Gravity * 8, 40, 60
	align.Parent = workspace.Terrain -- (in the body, sever would take the wall for its next limb)
	table.insert(nailPins, { d = d, limb = limb, wall = wall, a0 = a0, a1 = a1, align = align, untilTime = os.clock() + NAIL_HOLD })
	if #nailPins > NAIL_PINS then
		unpin(1)
	end
	watchPins()
end

local function nailGun(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local d, result, target = shoot(char, origin, dir, weapon.range, weapon, player)
	K.fx:FireAllClients("Shot", char, weapon.id, origin, target, result ~= nil, d ~= nil)
	if not (d and result) then
		return -- (a nail in a wall is the client's: Fx)
	end
	local limb = limbOf(d, result.Instance)
	if limb then
		stickNail(limb, target, dir)
		play("ARROW_HIT_BODY", target, 1.5, 0.7)
	end
	K.hit(d, result.Instance, dir, weapon.dmg, weapon.push, weapon.hurt, target, origin)
	if not (limb and limb:IsDescendantOf(d.model)) or d.frozenUntil or d.webbedUntil or d.model:GetAttribute("TutorialFor") then
		return
	end
	local params = exclude(char, workspace:FindFirstChild("Dummies") or d.model, workspace:FindFirstChild("Gibs") or d.model)
	params.RespectCanCollide = true
	local back = workspace:Raycast(target, dir * NAIL_REACH, params)
	if back and back.Instance:IsA("BasePart") and back.Instance.Anchored then
		pinLimb(d, limb, target, back.Instance, back.Position + back.Normal * 0.45)
		play("ARROW_HIT_WALL", back.Position, 1.4, 0.8)
		if d.state ~= "Dead" and math.random() < 0.35 then
			K.say(d, NAIL_LINES[math.random(#NAIL_LINES)])
		end
	end
end

-- The shrink and grow rays (see the top). The size changes over RAY_STEPS frames about the floor under the
-- body (ScaleTo itself scales about the model's pivot: a grown body would sink into the floor). It takes
-- d.serumSize as its token too: a ray cancels a serum's resize (server/Serums) and its way back to 1.
local RAY_SHRINK, RAY_MIN = 0.25, 0.25 -- shares of the size at the first ray hit
local RAY_GROW, RAY_GROWS = 1.5, 4
local RAY_STEPS = 8
local SHRINK_RAY_LINES = { "Hey! Down here!", "Everything got huge!", "Don't step on me!", "My voice feels smaller!" }
local GROW_RAY_LINES = { "I AM HUGE!", "Who's laughing now?!", "Tiny people everywhere!", "Mind the ceiling!" }

local function sizeRay(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local d, result, target = shoot(char, origin, dir, weapon.range, weapon, player)
	K.fx:FireAllClients("Shot", char, weapon.id, origin, target, result ~= nil, d ~= nil)
	local model = d and d.model
	local root = model and (model:FindFirstChild("HumanoidRootPart") or model:FindFirstChild("UpperTorso")) :: BasePart?
	if not (model and root and model.Parent) then
		return
	end
	d.rayBase = d.rayBase or model:GetScale()
	-- the size the last ray is taking it to (still on the way there), unless a serum resized it since
	local now = if d.rayToken and d.serumSize == d.rayToken then d.rayScale else model:GetScale()
	local to = now
	if weapon.id == "ShrinkRay" then
		to = math.max(now - d.rayBase * RAY_SHRINK, d.rayBase * RAY_MIN)
	elseif (d.rayGrows or 0) < RAY_GROWS then
		d.rayGrows = (d.rayGrows or 0) + 1
		to = now * RAY_GROW
	end
	if math.abs(to - now) < 1e-4 then
		return -- as small (or as often grown) as it goes
	end
	local token = os.clock()
	d.serumSize, d.rayToken, d.rayScale = token, token, to
	play("ROCKET_JUMP_POP", target, if to < now then 1.8 else 0.6, 0.8)
	if d.state ~= "Dead" and math.random() < 0.5 then
		K.say(d, if to < now then SHRINK_RAY_LINES[math.random(#SHRINK_RAY_LINES)] else GROW_RAY_LINES[math.random(#GROW_RAY_LINES)])
	end
	local floor = workspace:Raycast(root.Position, Vector3.new(0, -8 * now, 0), exclude(model))
	local feet = if floor then floor.Position else root.Position
	task.spawn(function()
		local from = model:GetScale()
		for i = 1, RAY_STEPS do
			if not model.Parent or d.serumSize ~= token then
				return
			end
			local before, pivot = model:GetScale(), model:GetPivot()
			local after = from + (to - from) * i / RAY_STEPS
			model:ScaleTo(after)
			-- ScaleTo kept the pivot still; move the body so the floor point stays still instead
			model:PivotTo(model:GetPivot() + (feet - pivot.Position) * (1 - after / before))
			task.wait(0.04)
		end
	end)
end

-- The leaf blower (see the top). One call per cd while the trigger is held.
local BLOW_CONE = math.cos(math.rad(25))
local BLOW_TOPPLE = 0.35 -- s of steady wind that takes a dummy off its feet
local BLOW_PARTS = 25 -- loose parts it moves per tick at most
local blown = setmetatable({}, { __mode = "k" }) -- [dummy] = { since, last }

local function blow(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	K.fx:FireAllClients("Blow", char, origin, dir, weapon.range)
	local now = os.clock()
	local params = exclude(char)
	for model, d in K.dummies do
		local torso = model:FindFirstChild("UpperTorso") :: BasePart?
		local to = torso and torso.Position - origin
		if to and to.Magnitude < weapon.range and to.Unit:Dot(dir) > BLOW_CONE then
			local seen = workspace:Raycast(origin, to, params)
			if not seen or seen.Instance:IsDescendantOf(model) then
				local b = blown[d]
				if not b or now - b.last > 0.3 then -- a new gust: it has to stand in it a moment first
					b = { since = now, last = now }
					blown[d] = b
				end
				b.last = now
				local gust = weapon.push * (1 - 0.6 * to.Magnitude / weapon.range) -- weaker at the far end
				if now - b.since < BLOW_TOPPLE then
					torso.AssemblyLinearVelocity += dir * gust * 0.15 -- leaning into it, sliding back
				else
					takeOver(d)
					if d.state ~= "Dead" then
						K.knockDown(d, 1.5, "Knocked down")
					end
					local flat = Vector3.new(dir.X, math.max(dir.Y, 0), dir.Z)
					setVelocity(d, flat * gust + UP * gust * 0.3, 1.5)
					d.punt = { by = player, untilTime = now + 1 }
				end
			end
		end
	end
	-- loose parts in the stream (map debris, balloons, props): shoved along by the gust, not the floor
	local overlap = OverlapParams.new()
	overlap.FilterDescendantsInstances = { char, workspace:FindFirstChild("Dummies") or char }
	overlap.FilterType = Enum.RaycastFilterType.Exclude
	overlap.MaxParts = 80
	local moved = 0
	for _, p in workspace:GetPartBoundsInRadius(origin + dir * weapon.range / 2, weapon.range / 2, overlap) do
		local to = p.Position - origin
		if not p.Anchored and to.Magnitude > 0.1 and to.Unit:Dot(dir) > BLOW_CONE and not K.dummyOf(p) then
			p:ApplyImpulse((dir * weapon.push * 0.35 + UP * 6) * math.min(p.AssemblyMass, 40))
			moved += 1
			if moved >= BLOW_PARTS then
				break
			end
		end
	end
end

-- Railgun: the server lets a shot through once the charge is up (Specials.spinning, weapon.single: the charge
-- starts over after it). The beam goes through every dummy and monster in line and RAIL_WALLS walls, each
-- with a hole blown in it.
local RAIL_WALLS, RAIL_BODIES = 4, 8
local function railgun(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	spin[player] = nil
	local skip = { char }
	local from, left, walls, bodies = origin, weapon.range, 0, 0
	local landed = false
	while left > 0 and bodies < RAIL_BODIES do
		local result = workspace:Spherecast(from, 0.35, dir * left, exclude(table.unpack(skip)))
		if not result then
			break
		end
		landed = true
		local gone = math.max((result.Position - from):Dot(dir), 0)
		local d = K.dummyOf(result.Instance)
		if d then
			bodies += 1
			table.insert(skip, d.model)
			K.hit(d, result.Instance, dir, weapon.dmg, weapon.push, "bullet", result.Position, origin)
		elseif K.Monsters.damage(result.Instance, weapon.dmg * 10, dir, player) then
			bodies += 1
			table.insert(skip, result.Instance:FindFirstAncestorOfClass("Model") or result.Instance)
		else
			table.insert(skip, result.Instance)
			K.Map.blast(result.Position, weapon.chip, 60)
			walls += 1
			if walls > RAIL_WALLS then
				left = gone -- stopped here
				break
			end
		end
		K.fx:FireAllClients("RailHit", char, result.Position)
		from += dir * gone
		left -= gone
	end
	K.fx:FireAllClients("Shot", char, weapon.id, origin, from + dir * math.max(left, 0), landed, true)
end

-- Grenade launcher: the server flies the grenade (the client's throw arc is the same path) until it meets
-- something, then it goes off there.
local function lob(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	K.fx:FireAllClients("Shot", char, weapon.id, origin, origin + dir * 8, false, true)
	task.spawn(function()
		local p = Instance.new("Part")
		p.Name = "LauncherGrenade"
		p.Size = Vector3.new(0.45, 0.45, 0.9)
		p.Color = Color3.fromRGB(70, 92, 52)
		p.Material = Enum.Material.Metal
		p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch = true, false, false, false
		local smoke = Instance.new("Smoke")
		smoke.Size, smoke.RiseVelocity, smoke.Opacity = 0.6, 0.5, 0.25
		smoke.Color = Color3.fromRGB(210, 206, 200)
		smoke.Parent = p
		local params = exclude(char)
		local position, velocity = origin + dir * 2.5, dir * weapon.speed + UP * 12
		local wall = workspace:Raycast(origin, dir * 2.5, params) -- something right at the muzzle
		p.CFrame = CFrame.lookAlong(position, velocity)
		p.Parent = workspace
		local t = 0
		while not wall and t < 5 do
			local dt = RunService.Heartbeat:Wait() * require(script.Parent.SlowMo).clock.all()
			t += dt
			local nextVelocity = velocity - UP * workspace.Gravity * dt
			local step = (velocity + nextVelocity) / 2 * dt
			wall = workspace:Raycast(position, step, params)
			position += step
			velocity = nextVelocity
			p.CFrame = CFrame.lookAlong(position, velocity) * CFrame.Angles(0, 0, t * 12)
		end
		p:Destroy()
		if wall then
			position = wall.Position + wall.Normal * 0.3
		end
		require(script.Parent.Wanted).act(player, weapon.id) -- whatever this does is the shooter's
		K.explode(position, K.Sfx.GRENADE_BOOM, weapon.blast)
	end)
end

-- Fire extinguisher: one call per cd while the trigger is held. Dummies in the cone stop burning, are
-- pushed back, and after FOAM_SLIP s of it slip and go down; fires on the floor there go out (Specials.patch).
local FOAM_SLIP = 0.6
local foamed = setmetatable({}, { __mode = "k" }) -- [dummy] = { since, last }
local FOAM_LINES = { "My eyes!", "I can't see!", "It's everywhere!", "Cold! COLD!" }
local function foam(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local now = os.clock()
	local params = exclude(char)
	K.fx:FireAllClients("Foam", char, origin, dir, weapon.range)
	for model, d in K.dummies do
		local torso = model:FindFirstChild("UpperTorso") :: BasePart?
		local to = torso and torso.Position - origin
		if to and to.Magnitude < weapon.range and to.Unit:Dot(dir) > FLAME_CONE then
			local seen = workspace:Raycast(origin, to, params)
			if not seen or seen.Instance:IsDescendantOf(model) then
				if d.burningUntil then
					d.burningUntil = now -- its burn loop ends at the next tick
					model:SetAttribute("Burning", nil)
				end
				local f = foamed[d]
				if not f or now - f.last > 0.4 then
					f = { since = now, last = now }
					foamed[d] = f
					if d.state == "Awake" then
						K.say(d, FOAM_LINES[math.random(#FOAM_LINES)], "shout")
					end
				end
				f.last = now
				local flat = dir * Vector3.new(1, 0, 1)
				if now - f.since < FOAM_SLIP then
					torso.AssemblyLinearVelocity += flat * weapon.push * 0.12
				else
					takeOver(d)
					if d.state ~= "Dead" then
						K.knockDown(d, 1.8, "Knocked down")
					end
					setVelocity(d, flat * weapon.push * (1 - 0.5 * to.Magnitude / weapon.range), 2)
					d.punt = { by = player, untilTime = now + 1 }
				end
			end
		end
	end
	local wall = workspace:Raycast(origin, dir * weapon.range, params)
	local tip = if wall then wall.Position else origin + dir * weapon.range
	for _, fire in Specials.fires do
		if not fire.out and (fire.position - tip).Magnitude < fire.radius + 3 then
			fire.out = true
			K.fx:FireAllClients("Douse", nil, fire.position)
		end
	end
end

-- A burning patch on the floor: `tick` runs every 0.5 s, `times` times, unless foam puts it out. Yields.
function Specials.patch(position: Vector3, radius: number, times: number, tick: () -> ())
	local fire = { position = position, radius = radius, out = false }
	table.insert(Specials.fires, fire)
	for _ = 1, times do
		if fire.out then
			break
		end
		tick()
		task.wait(0.5)
	end
	table.remove(Specials.fires, table.find(Specials.fires, fire))
end

-- Cosmic Power (an ability, bare hands): held, a beam from the right palm to the dummy under the
-- crosshair, or the one nearest it within COSMIC_CONE (the beam sticks to a body you sweep across).
-- One call per cd while the button is held: the dummy stays down, jolts and takes a little harm.
local COSMIC_CONE = math.cos(math.rad(9))
-- The dummy in sight whose torso is nearest the aim within `cone` (a cosine) and `range` studs.
local function inCone(char: Model, origin: Vector3, dir: Vector3, range: number, cone: number)
	local best, params, found, torsoOf = cone, exclude(char), nil, nil
	for model, other in K.dummies do
		local torso = model:FindFirstChild("UpperTorso") :: BasePart?
		local to = torso and torso.Position - origin
		if to and to.Magnitude < range and to.Unit:Dot(dir) > best then
			local seen = workspace:Raycast(origin, to, params)
			if not seen or seen.Instance:IsDescendantOf(model) then
				best, found, torsoOf = to.Unit:Dot(dir), other, torso
			end
		end
	end
	return found, torsoOf
end

local function cosmic(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local hand = char:FindFirstChild("RightHand") :: BasePart?
	local d, result, target = shoot(char, origin, dir, weapon.range, weapon, player)
	local hitPart = d and result and result.Instance
	if not d then
		local torso
		d, torso = inCone(char, origin, dir, weapon.range, COSMIC_CONE)
		if torso then
			hitPart, target = torso, torso.Position
		end
	end
	K.fx:FireAllClients("Cosmic", char, if hand then hand.Position else origin, target, hitPart)
	if not d or not hitPart then
		return
	end
	takeOver(d)
	if d.state ~= "Dead" then
		K.knockDown(d, 0.8, "Knocked down")
	end
	K.harm(d, weapon.dmg, "shock", origin)
	local rng = Random.new()
	for _, part in bodyParts(d) do -- the jolt: every limb kicks a different way, the whole body shoved a little
		part.AssemblyAngularVelocity = rng:NextUnitVector() * 9
		part.AssemblyLinearVelocity += rng:NextUnitVector() * 3 + dir * weapon.push * 0.1
	end
end

-- Web Shot: the web sticks the dummy it hits to the wall behind it (or the floor under it) for WEB_HOLD
-- s: moved flat against it and anchored, like the ice of the frostgun. A miss leaves a splat.
local WEB_HOLD = 5
local WEB_REACH = 12 -- studs behind the dummy a wall still catches it
local WEB_LIFT = 1.5 -- studs it hangs above the web's hit point on a wall
local function web(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local hand = char:FindFirstChild("RightHand") :: BasePart?
	local from = if hand then hand.Position else origin
	local d, result, target = shoot(char, origin, dir, weapon.range, weapon, player)
	if not (d and result and result.Instance.Parent) then
		K.fx:FireAllClients("Web", char, from, target, result and result.Normal, nil, 0)
		return
	end
	takeOver(d)
	K.hit(d, result.Instance, dir, weapon.dmg, 0, "blunt", target, origin)
	local params = exclude(char, workspace:FindFirstChild("Dummies") or d.model)
	local back = workspace:Raycast(target, dir * WEB_REACH, params) or workspace:Raycast(target, -UP * 12, params)
	local torso = d.model:FindFirstChild("UpperTorso") :: BasePart?
	if not back or not torso or d.frozenUntil then
		K.fx:FireAllClients("Web", char, from, target, nil, d.model, 0)
		return
	end
	K.fx:FireAllClients("Web", char, from, back.Position, back.Normal, d.model, WEB_HOLD)
	if d.state ~= "Dead" then
		K.knockDown(d, WEB_HOLD + 0.5, "Knocked down") -- it comes round after the web lets go, not stuck on it
	end
	if d.webbedUntil then -- already stuck: longer
		d.webbedUntil = os.clock() + WEB_HOLD
		return
	end
	d.webbedUntil = os.clock() + WEB_HOLD
	-- on a wall it hangs a little above where the web hit, feet off the ground
	local lift = if math.abs(back.Normal.Y) < 0.5 then UP * WEB_LIFT else Vector3.zero
	d.model:PivotTo(d.model:GetPivot() + (back.Position + back.Normal * 0.6 + lift - torso.Position))
	setVelocity(d, -back.Normal * 25) -- the limbs slap flat against it, then it sets
	task.spawn(function()
		task.wait(0.06)
		local anchored = {}
		for _, part in bodyParts(d) do
			if not part.Anchored then
				part.AssemblyLinearVelocity = Vector3.zero
				part.Anchored = true
				table.insert(anchored, part)
			end
		end
		while d.webbedUntil and os.clock() < d.webbedUntil and d.model.Parent and not d.heldBy do
			task.wait(0.2)
		end
		d.webbedUntil = nil
		for _, part in anchored do
			if part.Parent then
				part.Anchored = false
			end
		end
	end)
end

-- Ground Slam: the client leaps and comes down hard (init.client useWeapon, weapon.leap); this is the
-- landing: a shockwave off the ground under it that throws every dummy in weapon.range up and away.
local function groundSlam(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local ground = workspace:Raycast(origin, -UP * 12, exclude(char))
	local at = if ground then ground.Position else origin - UP * 4.5
	K.fx:FireAllClients("GroundSlam", char, at, weapon.range)
	K.smash(at, weapon.range, weapon.dmg, Vector3.zero, weapon.push)
end

-- Laser Visor (a power): the silver visor (assets/visor, uploaded into ReplicatedStorage.ArmyKit.LaserVisor)
-- sits on the head while it is the weapon out, for everyone to see; held, every cd a short laser bolt
-- leaves its slit for the point under the crosshair (the ray itself is the crosshair's, from the head):
-- a dummy it hits is knocked like a light hit and scorched a little.
local VISOR_AT = CFrame.new(0, 0.1, -0.11) -- the visor on the head: up to the eyes, out past the face
local VISOR_EYE = VISOR_AT * CFrame.new(0, 0.027, -0.47) -- the middle of its slit (the lens), in the head's space
local function wearVisor(char: Model)
	local head = char:FindFirstChild("Head") :: BasePart?
	if not head then
		return
	end
	for _, p in head:GetChildren() do
		if p.Name == "LaserVisor" then
			p:Destroy()
		end
	end
	local kit = ReplicatedStorage:FindFirstChild("ArmyKit")
	local piece = kit and kit:FindFirstChild("LaserVisor")
	if not piece or char:GetAttribute("EquippedWeapon") ~= "LaserVisor" then
		return -- taken off; or a place without the kit (the lasers still fire, from the face)
	end
	for _, mesh in piece:GetChildren() do
		local p = mesh:Clone() :: BasePart
		p.CFrame = head.CFrame * VISOR_AT * (p:GetAttribute("Place") or CFrame.identity)
		K.Body.stick(head, p, "LaserVisor")
	end
end

local function visorLaser(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local head = char:FindFirstChild("Head") :: BasePart?
	local eye = if head then (head.CFrame * VISOR_EYE).Position else origin
	local d, result, target = shoot(char, origin, dir, weapon.range, weapon, player)
	K.fx:FireAllClients("Laser", char, eye, target, result ~= nil)
	if not (d and result and result.Instance.Parent) then
		return
	end
	takeOver(d)
	K.hit(d, result.Instance, dir, weapon.dmg, weapon.push, "blunt", target, origin)
	K.harm(d, weapon.burn, "fire", origin) -- scorched: the skin chars where the bolts land
end

-- Flame On (a power): while it is out the body burns (flameSuit: an orange glow for everyone, the
-- "Aflame" attribute the client's flames run on) and a dummy that touches it catches fire (the loop in
-- init). The client flies (client/FlameFlight) and says so ("flameFly" action, the "Flying" attribute).
-- Click: on the ground a dummy within weapon.punch in front takes a burning fist; otherwise (and always
-- in the air) a fireball flies down the aim and bursts in flame where it lands. Right mouse: flameBeam.
local FLAME_TOUCH = 4 -- studs from the root to a dummy's part that set it alight
local FLAME_PUNCH_CONE = math.cos(math.rad(50))
local FLAME_BEAM_CONE = math.cos(math.rad(6))
local SUIT_FILL, SUIT_EDGE = Color3.fromRGB(255, 110, 20), Color3.fromRGB(255, 215, 90)
local function flameSuit(char: Model)
	local on = char:GetAttribute("EquippedWeapon") == "FlameOn"
	char:SetAttribute("Aflame", on or nil)
	if not on then
		char:SetAttribute("Flying", nil)
	end
	local glow = char:FindFirstChild("FlameSuit")
	if on and not glow then
		glow = Instance.new("Highlight")
		glow.Name = "FlameSuit"
		glow.FillColor, glow.FillTransparency = SUIT_FILL, 0.3
		glow.OutlineColor, glow.OutlineTransparency = SUIT_EDGE, 0.15
		glow.DepthMode = Enum.HighlightDepthMode.Occluded
		glow.Parent = char
	elseif not on and glow then
		glow:Destroy()
	end
end

-- A dummy that touches a burning body catches fire (run once, from init).
function Specials.flameTouch()
	while true do
		task.wait(0.15)
		for _, player in Players:GetPlayers() do
			local char = player.Character
			local root = char and char:GetAttribute("Aflame") and char:FindFirstChild("HumanoidRootPart") :: BasePart?
			if not root then
				continue
			end
			for model, d in K.dummies do
				local torso = model:FindFirstChild("UpperTorso") :: BasePart?
				if torso and (torso.Position - root.Position).Magnitude < 12 then -- near: then each part
					for _, part in bodyParts(d) do
						if (part.Position - root.Position).Magnitude < FLAME_TOUCH then
							Specials.alight(d)
							break
						end
					end
				end
			end
		end
	end
end

local function flameOn(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local hand = char:FindFirstChild("RightHand") :: BasePart?
	local from = if hand then hand.Position else origin
	if not char:GetAttribute("Flying") then
		local d, torso = inCone(char, origin, dir, weapon.punch, FLAME_PUNCH_CONE)
		if d and torso then
			takeOver(d)
			K.fx:FireAllClients("FirePunch", char, torso.Position)
			K.hit(d, torso, dir, weapon.dmg, weapon.push, "blunt", torso.Position, origin)
			K.harm(d, weapon.dmg, "fire", origin) -- alight (harm "fire" calls Specials.alight)
			return
		end
	end
	local result = workspace:Raycast(origin, dir * weapon.range, exclude(char))
	local target = if result then result.Position else origin + dir * weapon.range
	local travel = (target - from).Magnitude / weapon.speed
	K.fx:FireAllClients("Fireball", char, from, target, travel)
	task.delay(travel, function()
		K.fx:FireAllClients("Fire", nil, target, 3, 1.5)
		if result then
			K.Map.blast(target, weapon.crater, 50) -- knocks the blocks it lands on apart
		end
		K.smash(target, weapon.blast, weapon.dmg, Vector3.zero, weapon.push, "fire")
	end)
end

local function flameBeam(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local hand = char:FindFirstChild("RightHand") :: BasePart?
	local d, result, target = shoot(char, origin, dir, weapon.range, weapon, player)
	if not d then
		local torso
		d, torso = inCone(char, origin, dir, weapon.range, FLAME_BEAM_CONE)
		if torso then
			target = torso.Position
		end
	end
	-- on a wall or the floor it leaves a scorch mark (client Fx FlameBeam)
	local normal = if not d and result and not K.dummyOf(result.Instance) then result.Normal else nil
	K.fx:FireAllClients("FlameBeam", char, if hand then hand.Position else origin, target, d ~= nil, normal)
	if d then
		takeOver(d)
		K.harm(d, weapon.dmg, "fire", origin)
		setVelocity(d, dir * weapon.push)
	elseif result and os.clock() > (nextPatch[player] or 0) then
		nextPatch[player] = os.clock() + 0.8 -- the floor it licks burns a moment, as the flamethrower's
		K.fx:FireAllClients("Fire", nil, result.Position, 3, 2)
		K.smash(result.Position, 4, 2, Vector3.zero, 0, "fire")
	end
end

-- Slavic shield: thrown flat, it glances off what it meets and always comes home. The flight out is
-- worked out at the throw from sphere casts (straight legs between glances); the way back homes on the
-- thrower's hand every frame, through anything. The client draws the same from the points and the hand
-- (Fx Shield). While it is out the hand is empty (the "ShieldOut" attribute) and it cannot be thrown again.
-- A dummy it passes takes a blunt blow and goes down, once on the way out and once on the way back.
local SHIELD_RADIUS = 1.3 -- studs: how near a wall or the floor its centre gets before it glances off
local SHIELD_REACH = 3 -- studs from its centre a dummy's body part is struck
local SHIELD_BOUNCES = 3 -- glances before it turns home
local SHIELD_AFTER_BOUNCE = 35 -- studs it flies on after the first glance
local SHIELD_CATCH = 3 -- studs from the hand it is caught
local SHIELD_MAX = 7 -- s in the air at most: then it is back whatever happened

local function shieldPath(char: Model, origin: Vector3, dir: Vector3, range: number): ({ Vector3 }, { Vector3 }, { number })
	local skip = { char }
	for model in K.dummies do
		table.insert(skip, model)
	end
	for _, p in Players:GetPlayers() do
		if p.Character then
			table.insert(skip, p.Character)
		end
	end
	local params = exclude(table.unpack(skip))
	local points, contacts, glances = { origin }, {}, {}
	local pos, left = origin, range
	while left > 0.5 and #glances < SHIELD_BOUNCES do
		local hit = workspace:Spherecast(pos, SHIELD_RADIUS, dir * left, params)
		if not hit then
			table.insert(points, pos + dir * left)
			break
		end
		pos += dir * hit.Distance
		table.insert(points, pos)
		table.insert(contacts, hit.Position)
		table.insert(glances, #points)
		dir = (dir - 2 * dir:Dot(hit.Normal) * hit.Normal).Unit
		left = if #glances == 1 then SHIELD_AFTER_BOUNCE else left - hit.Distance
	end
	return points, contacts, glances
end

local function shieldThrow(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local root = char:FindFirstChild("HumanoidRootPart") :: BasePart?
	if char:GetAttribute("ShieldOut") or not root then
		return
	end
	local points, contacts, glances = shieldPath(char, origin, dir, weapon.range)
	char:SetAttribute("ShieldOut", true)
	K.fx:FireAllClients("Shield", char, points, weapon.speed, glances)
	local overlap = OverlapParams.new()
	overlap.FilterType = Enum.RaycastFilterType.Exclude
	overlap.FilterDescendantsInstances = { char }
	local struck, seen = {}, {}
	local function strike(pos: Vector3, flying: Vector3)
		for _, part in workspace:GetPartBoundsInRadius(pos, SHIELD_REACH, overlap) do
			if seen[part] then
				continue
			end
			seen[part] = true
			local d = K.dummyOf(part)
			if d then
				if not struck[d] and d.state ~= "Dead" then
					struck[d] = true
					takeOver(d)
					K.hit(d, part, flying, weapon.dmg, weapon.push, "blunt", pos, pos - flying * 3)
					if d.state ~= "Dead" then
						K.knockDown(d, 2, "Knocked down")
					end
				end
			else
				local model = part:FindFirstAncestorOfClass("Model")
				if model and not struck[model] and K.Monsters.damage(part, weapon.dmg * 10, flying, player) then
					struck[model] = true
				end
			end
		end
	end
	local t0 = os.clock()
	local pos, flying, seg, nextGlance = origin, dir, 1, 1
	while seg < #points and os.clock() - t0 < SHIELD_MAX do -- out, along the legs
		local step = weapon.speed * task.wait()
		while step > 0 and seg < #points do
			local to = points[seg + 1] - pos
			if to.Magnitude > step then
				flying = to.Unit
				pos += flying * step
				break
			end
			step -= to.Magnitude
			pos = points[seg + 1]
			seg += 1
			if glances[nextGlance] == seg then -- it rings off the wall and knocks a chip out of it
				play("BULLET_HIT_METAL", contacts[nextGlance], 0.55, 1.2)
				K.Map.blast(contacts[nextGlance], 1.2, 25)
				nextGlance += 1
			end
		end
		strike(pos, flying)
	end
	table.clear(struck)
	table.clear(seen)
	while os.clock() - t0 < SHIELD_MAX and char.Parent and root.Parent do -- home to the hand
		local step = weapon.speed * task.wait()
		local hand = (char:FindFirstChild("RightHand") or root) :: BasePart
		local to = hand.Position - pos
		if to.Magnitude < SHIELD_CATCH + step then
			break
		end
		flying = to.Unit
		pos += flying * step
		strike(pos, flying)
	end
	char:SetAttribute("ShieldOut", nil)
end

-- The binoculars: the dummy the line passes closest to, its head or chest in plain sight, is marked for everyone
-- (client/BinocularView mark). No cast along the line: across the map a dummy is a few pixels wide, and a bike
-- or a post would swallow a fat one.
local SPOT_OFF = 3 -- studs off the line
local function spot(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local params = exclude(char)
	local best, bestOff = nil, SPOT_OFF
	for model in K.dummies do
		for _, name in { "UpperTorso", "Head" } do
			local part = model:FindFirstChild(name) :: BasePart?
			local to = if part then part.Position - origin else Vector3.zero
			local along = to:Dot(dir)
			local off = (to - dir * along).Magnitude
			if along > 0 and along < weapon.range and off < bestOff then
				local seen = workspace:Raycast(origin, to, params)
				if not seen or seen.Instance:IsDescendantOf(model) then
					best, bestOff = model, off
				end
			end
		end
	end
	if best then
		K.fx:FireAllClients("Spot", char, best, weapon.spot)
		play("UI_NOTIFICATION", origin)
	end
end

-- Magnet: held, the dummies in a cone in front are knocked down and pulled in to a spot PULL_HOLD studs in
-- front of the holder, where they hang while it is held; one caught keeps coming even out of the cone
-- (pulled: the last tick that had it). The client draws the field (Fx Magnet) from the torsos it sends.
local PULL_CONE = math.cos(math.rad(30))
local PULL_HOLD = 6 -- studs in front of the holder's root where the bodies end up
local PULL_KEEP = 0.35 -- s: a body caught this recently is still pulled wherever it is
local PULL_MAX = 8 -- bodies at once
local pulled: { [any]: { by: Player, last: number } } = setmetatable({}, { __mode = "k" }) :: any
local PUSH_FREE = 1 -- s a body thrown off (repel) is let go of by the pull, even with the trigger still held
local pushed: { [any]: number } = setmetatable({}, { __mode = "k" }) :: any -- [d] = os.clock() of the throw
local function pull(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local root = char:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return
	end
	local now = os.clock()
	local flat = Vector3.new(dir.X, 0, dir.Z)
	local spot = root.Position + (if flat.Magnitude > 0.05 then flat.Unit else root.CFrame.LookVector) * PULL_HOLD + UP * 1.5
	local params = exclude(char)
	local caught, torsos = 0, {}
	for model, d in K.dummies do
		local torso = model:FindFirstChild("UpperTorso") :: BasePart?
		local to = torso and torso.Position - origin
		if not to or caught >= PULL_MAX then
			continue
		end
		if now - (pushed[d] or -math.huge) < PUSH_FREE then
			continue
		end
		local p = pulled[d]
		local held = p and p.by == player and now - p.last < PULL_KEEP and to.Magnitude < weapon.range * 1.3
		if not held then
			if to.Magnitude > weapon.range or to.Magnitude < 0.1 or to.Unit:Dot(dir) < PULL_CONE then
				continue
			end
			local seen = workspace:Raycast(origin, to, params)
			if seen and not seen.Instance:IsDescendantOf(model) then
				continue
			end
		end
		pulled[d] = { by = player, last = now }
		caught += 1
		table.insert(torsos, torso)
		takeOver(d)
		if d.state ~= "Dead" then
			K.knockDown(d, 1.5, "Knocked down")
		end
		local way = spot - (torso :: BasePart).Position
		local speed = math.min(weapon.push, way.Magnitude * 5) -- full speed far off, easing into the spot
		-- (+ a little lift: the velocity is set once a tick, gravity pulls it down in between)
		setVelocity(d, (if way.Magnitude > 0.05 then way.Unit * speed else Vector3.zero) + UP * workspace.Gravity * 0.05)
	end
	K.fx:FireAllClients("Magnet", char, origin, dir, weapon.range, torsos)
end

-- Magnet, right mouse (MagnetPush): the poles flipped. Whatever it holds, and whatever is in a wide cone in
-- front, is blasted away from the holder, lifted, and lands its first hits hard (a punt, like the gravity gun's).
local PUSH_CONE = math.cos(math.rad(50))
local function repel(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local root = char:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return
	end
	local now = os.clock()
	local params = exclude(char)
	local torsos = {}
	local ahead = Vector3.new(dir.X, 0, dir.Z)
	ahead = if ahead.Magnitude > 0.05 then ahead.Unit else root.CFrame.LookVector
	for model, d in K.dummies do
		local torso = model:FindFirstChild("UpperTorso") :: BasePart?
		local to = torso and torso.Position - origin
		if not to or to.Magnitude < 0.1 then
			continue
		end
		local p = pulled[d]
		if not (p and p.by == player and now - p.last < 1) then -- not ours just now: only in range, in the cone, in sight
			if to.Magnitude > weapon.range or to.Unit:Dot(dir) < PUSH_CONE then
				continue
			end
			local seen = workspace:Raycast(origin, to, params)
			if seen and not seen.Instance:IsDescendantOf(model) then
				continue
			end
		end
		pulled[d], pushed[d] = nil, now
		table.insert(torsos, torso)
		takeOver(d)
		if d.state ~= "Dead" then
			K.knockDown(d, 2.5, "Knocked down")
		end
		local away = Vector3.new(to.X, 0, to.Z)
		away = if away.Magnitude > 0.05 then away.Unit + ahead else ahead -- out from us, bent along the aim
		away = if away.Magnitude > 0.05 then away.Unit else ahead
		-- the closer, the harder (a held body sits ~6 studs out: full power)
		local power = weapon.push * math.clamp(1.3 - to.Magnitude / weapon.range, 0.5, 1)
		setVelocity(d, away * power + UP * 40, 4)
		d.punt = { by = player, untilTime = now + GRAV_PUNT_TIME }
	end
	K.fx:FireAllClients("MagnetPush", char, origin, dir, torsos)
end

local HANDLERS = {
	FlameOn = flameOn,
	FlameBeam = flameBeam,
	Shield = shieldThrow,
	LaserVisor = visorLaser,
	WebShot = web,
	GroundSlam = groundSlam,
	CosmicPower = cosmic,
	LeafBlower = blow,
	Magnet = pull,
	MagnetPush = repel,
	Railgun = railgun,
	GrenadeLauncher = lob,
	Extinguisher = foam,
	Binoculars = spot,
	Flamethrower = flame,
	Frostgun = frost,
	Boilgun = boil,
	Taser = tase,
	Lasso = lasso,
	Harpoon = harpoon,
	Grapple = grapple,
	Gravgun = gravPunt,
	BalloonGun = balloonGun,
	NailGun = nailGun,
	ShrinkRay = sizeRay,
	GrowRay = sizeRay,
	RiftGun = function(...) Rifts.fire(...) end,
	RiftGunB = function(...) Rifts.fire(...) end,
	Balloon = tieByHand,
	C4 = placeC4,
	Landmine = placeMine,
	Spear = spear,
}

-- The minigun: true while its barrels are still spinning up (no round yet). A trigger let go for
-- more than 0.3 s starts the count again; the client sends a use every cd while it is held.
function Specials.spinning(weapon, player: Player): boolean
	if not weapon.spinUp then
		return false
	end
	local now = os.clock()
	local s = spin[player]
	if not s or now - s.last > 0.3 then
		s = { since = now, last = now }
		spin[player] = s
		local head = player.Character and player.Character:FindFirstChild("Head") :: BasePart?
		if head then
			play("MINIGUN_SPIN_UP", head.Position, weapon.single and 1.7 or 1)
			if weapon.single then
				K.fx:FireAllClients("Charge", player.Character, weapon.spinUp)
			end
		end
	end
	s.last = now
	return now - s.since < weapon.spinUp
end

-- true: the weapon was used here (the caller stops), false: on to the generic paths.
Specials.wearVisor = wearVisor
Specials.flameSuit = flameSuit

function Specials.fire(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3, aimed: boolean): boolean
	local handler = HANDLERS[weapon.id]
	if not handler then
		return false
	end
	handler(weapon, player, char, origin, dir, aimed)
	return true
end

-- The crowbar's claw in the world (the attacker's right hand, the crowbar as it is held).
local function clawOf(char: Model): (BasePart?, CFrame?)
	local hand = char:FindFirstChild("RightHand") :: BasePart?
	if not hand then
		return nil, nil
	end
	local grip = hand:FindFirstChild("RightGripAttachment") :: Attachment?
	return hand, hand.CFrame * (grip and grip.CFrame or DEFAULT_GRIP) * CROWBAR_GRIP * CLAW_TIP
end

-- The claw hooks the sleeve nearest the blow, tugs at it (RIP_TUG) and flings the whole body away.
-- The attacker's client simulates the body meanwhile (setOwner), so the tug follows its hand smoothly.
local RIP_LINES = { "Hey! Let go of my sleeve!", "This is my good shirt!", "Do you mind?" }
-- the limb a body part belongs to, by its top part, the one hooked (nil: the torso or the head)
local LIMB_ROOT = {
	LeftHand = "LeftUpperArm", LeftLowerArm = "LeftUpperArm", LeftUpperArm = "LeftUpperArm",
	RightHand = "RightUpperArm", RightLowerArm = "RightUpperArm", RightUpperArm = "RightUpperArm",
	LeftFoot = "LeftUpperLeg", LeftLowerLeg = "LeftUpperLeg", LeftUpperLeg = "LeftUpperLeg",
	RightFoot = "RightUpperLeg", RightLowerLeg = "RightUpperLeg", RightUpperLeg = "RightUpperLeg",
}
local function ripArm(d, player: Player, char: Model, hitPart: Instance)
	if d.ripping or d.frozenUntil then
		return
	end
	local rootName = LIMB_ROOT[hitPart.Name]
	local arm = rootName and d.model:FindFirstChild(rootName) :: BasePart?
	if not arm and hitPart:IsA("BasePart") then -- the torso or the head: the limb nearest the blow
		local best = math.huge
		for _, name in { "LeftUpperArm", "RightUpperArm", "LeftUpperLeg", "RightUpperLeg" } do
			local limb = d.model:FindFirstChild(name) :: BasePart?
			local gap = limb and (limb.Position - hitPart.Position).Magnitude
			if gap and gap < best then
				arm, best = limb, gap
			end
		end
	end
	local hand, claw = clawOf(char)
	if not arm or not hand or not claw then
		return
	end
	d.ripping = true
	takeOver(d)
	setVelocity(d, Vector3.zero) -- the claw holds it: no flying off with the blow's shove
	K.knockDown(d, RIP_TUG + 3, "Knocked down")
	K.setOwner(d.model, player)
	-- standing on or right by the body, the pinned limb dragged it under the attacker's feet; it lifted
	-- them, the claw rose with them, the body chased it and shot them into the sky. It passes through
	-- players while it hangs on the claw.
	K.setGroup(d.model, "Held")
	-- The claw is IN the limb: the top of it (where the claw went in) is pinned to the claw's point and
	-- turned with it, stiffly, so the limb rides the crowbar and the body hangs off the limb. Only the
	-- limb is driven (no reaction force), so the attacker's arm feels none of the body's weight.
	local tip = Instance.new("Attachment")
	tip.Name = "Claw"
	tip.CFrame = hand.CFrame:ToObjectSpace(claw)
	tip.Parent = hand
	local hook = Instance.new("Attachment")
	hook.Name = "Claw"
	-- the limb keeps the angle it had to the claw as it went in
	hook.CFrame = CFrame.new(0, arm.Size.Y * 0.4, 0) * arm.CFrame.Rotation:ToObjectSpace(claw.Rotation)
	hook.Parent = arm
	local pull = Instance.new("AlignPosition")
	pull.Attachment0, pull.Attachment1 = hook, tip
	-- capped speed: when the claw dips into a wall or the floor the limb can't chase it at any speed
	-- and build up a launch
	pull.MaxForce, pull.MaxVelocity, pull.Responsiveness = math.huge, 45, 200
	pull.Parent = arm
	local turn = Instance.new("AlignOrientation")
	turn.Attachment0, turn.Attachment1 = hook, tip
	turn.MaxTorque, turn.MaxAngularVelocity, turn.Responsiveness = math.huge, 25, 200
	turn.Parent = arm
	K.fx:FireAllClients("Hook", char, hook.WorldPosition)
	play("CROWBAR_HIT", hook.WorldPosition, 0.8)
	K.say(d, RIP_LINES[math.random(#RIP_LINES)])
	task.spawn(function()
		-- the tug: the body hangs off the pinned limb and swings with the crowbar's heaves (the attacker's
		-- client plays them and owns the body, so it moves smoothly); nothing spins it any more (that was
		-- the flailing)
		local t0 = os.clock()
		while os.clock() - t0 < RIP_TUG and arm.Parent == d.model do
			task.wait(0.1)
		end
		turn:Destroy()
		pull:Destroy()
		hook:Destroy()
		local function settle()
			-- the server takes the body back and stills it: whatever speed the tug left in it on the
			-- attacker's client was flinging it off as it let go
			K.release(d, Vector3.zero)
			for _, part in bodyParts(d) do
				part.AssemblyLinearVelocity, part.AssemblyAngularVelocity = Vector3.zero, Vector3.zero
			end
			task.delay(0.6, function()
				if not d.dragging and d.model.Parent then
					K.setGroup(d.model, "Default")
				end
			end)
		end
		tip:Destroy()
		settle()
		d.ripping = nil
		local torso = d.model:FindFirstChild("UpperTorso") :: BasePart?
		if torso and hand.Parent and arm.Parent == d.model then -- the yank: off it goes
			local away = (torso.Position - hand.Position) * Vector3.new(1, 0, 1)
			away = away.Magnitude > 0.1 and away.Unit or Vector3.zAxis
			setVelocity(d, away * RIP_FLING + UP * RIP_FLING * 0.5)
			K.fx:FireAllClients("Rip", char, torso.Position)
			play("CROWBAR_HIT", torso.Position, 0.6)
		end
	end)
end

-- A generic blow (init.server's ray loop) has just landed on dummy `d` at `target`; `swing` is the
-- aimed swing (x, y on the circle, z the charge) when there was one.
function Specials.afterHit(weapon, d, target: Vector3, swing: Vector3?, player: Player?, char: Model?, hitPart: Instance?)
	if weapon.id == "Crowbar" and player and char and hitPart and math.random() < RIP_CHANCE then
		ripArm(d, player, char, hitPart) -- hooked, and flung
	end
	if weapon.id == "Crowbar" and d.gear and d.state ~= "Dead" then
		K.setGear(d, nil)
		K.say(d, DISARM_LINES[math.random(#DISARM_LINES)])
	elseif weapon.id == "Sledgehammer" then
		K.fx:FireAllClients("Slam", nil, target, 7)
		K.smash(target, 7, 12, Vector3.zero, 35)
	end
end

return Specials
