--!strict
-- The cryo chiller on the rim north of the park, west of the launch ramp (assets/chiller, put in the place by its install.luau): a big
-- frosted fridge, two dummies fit inside with room to spare. E at its door opens it; E again shuts it and starts the
-- freeze: the screen counts FREEZING 3, 2, 1, the temperature drops to absolute zero and holds there HOLD s, then the
-- door swings open by itself and one block of ice slides out with every dummy that was inside frozen in it. The
-- block shatters after ICE_LIFE s and lets them go. A player inside when the door shuts is thrown out (init.server's
-- hazard): the door would lock them in. It does not break: Map's blasts find nothing a folder deeper than a structure.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local PhysicsService = game:GetService("PhysicsService")
local ServerStorage = game:GetService("ServerStorage")

local ChillerScreen = require(script.Parent.ChillerScreen)

local Chiller = {}

-- the kit is in studs at 1 stud = 0.28 m; at SCALE 3.2 a metre of chiller.py is 11.4 studs: 7.8 wide, 18.9 high, inside
-- 6.6 x 11.7 x 6.6 (a dummy is 3.5 x 5.3 arms out)
local SCALE = 3.2
local S = SCALE / 0.28
-- on the rim north of the park (past its gate's z -72), its front facing east toward the ramp (x -15..15), the block's
-- 15-stud slide clear
local AT = CFrame.new(-49, 0, -115) * CFrame.Angles(0, -math.pi / 2, 0)
local INSIDE = CFrame.new(0, 0.63 * S, 0) -- the hollow's middle and size, in the chiller's own space
local INSIDE_SIZE = Vector3.new(0.58, 1.02, 0.58) * S
local OPEN_ANGLE = math.rad(-108) -- about the hinge (chiller.py checks it clears the ice up to 110)
local OPENING, SHUTTING, POPPING = 0.6, 0.45, 0.3 -- seconds for the door
local HOLD, ICE_LIFE = 3, 15
local COLD = -273 -- the screen's bottom line, in °C
local LAUNCH = 26 -- studs/s the block slides out with
local PLAYER_FLING = 45
local ICE = Color3.fromRGB(176, 226, 255)

local K -- init.server's helpers: dummies, knockDown, release, hazard, fx, Sfx, sign
local rng = Random.new()

-- The dummy or the player's character a part belongs to (it may be in an accessory or a tool of theirs).
local function ownerOf(part: BasePart): Model?
	local model = part:FindFirstAncestorWhichIsA("Model")
	while model and not K.dummies[model] and not Players:GetPlayerFromCharacter(model) do
		model = model:FindFirstAncestorWhichIsA("Model")
	end
	return model
end

-- Who is inside: dummies (not in a boss's jaws) and player characters.
local function inside(box: CFrame): ({ any }, { Model })
	local params = OverlapParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	local include = { workspace:FindFirstChild("Dummies") :: Instance }
	for _, player in Players:GetPlayers() do
		table.insert(include, player.Character :: Instance)
	end
	params.FilterDescendantsInstances = include
	local seen, dummies, players = {}, {}, {}
	for _, part in workspace:GetPartBoundsInBox(box, INSIDE_SIZE, params) do
		local model = ownerOf(part)
		if model and not seen[model] then
			seen[model] = true
			local d = K.dummies[model]
			local torso = model:FindFirstChild("UpperTorso")
			if d and torso and not torso:FindFirstChild("BossBite") and not d.iceUntil then
				table.insert(dummies, d)
			elseif not d then
				table.insert(players, model)
			end
		end
	end
	return dummies, players
end

-- One block of ice round all of `caught` (lying in the hollow `box`), welded to them, sliding out along `out`.
local function encase(caught: { any }, box: CFrame, out: Vector3)
	local lo, hi = Vector3.one * math.huge, -Vector3.one * math.huge
	local parts = {}
	for _, d in caught do
		if d.heldBy or d.looseOwner then -- the server moves it: it has to own it
			K.release(d, Vector3.zero)
		end
		K.knockDown(d, ICE_LIFE + 1, "Knocked down")
		for _, p in d.model:GetDescendants() do
			if p:IsA("BasePart") and p.Transparency < 1 then -- (its corners, turned as it lies)
				local rel = box:ToObjectSpace(p.CFrame)
				local half = (rel.XVector * p.Size.X):Abs() / 2 + (rel.YVector * p.Size.Y):Abs() / 2
					+ (rel.ZVector * p.Size.Z):Abs() / 2
				lo, hi = lo:Min(rel.Position - half), hi:Max(rel.Position + half)
			end
			if p:IsA("BasePart") then
				table.insert(parts, p)
			end
		end
	end
	-- round every body whole, however it lies: the block may stick out of the hollow, it passes through the chiller
	-- ("IceBlock" never meets "ChillerBody", see Chiller.start) and only lands on the ground
	lo, hi = lo - Vector3.one * 0.4, hi + Vector3.one * 0.4
	local cube = Instance.new("Part")
	cube.Name = "IceBlock"
	cube.Size = (hi - lo):Max(Vector3.one * 2)
	cube.CFrame = box * CFrame.new((lo + hi) / 2)
	cube.Material, cube.Color, cube.Transparency, cube.Reflectance = Enum.Material.Ice, ICE, 0.45, 0.1
	cube.TopSurface, cube.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	cube.RootPriority, cube.CanTouch, cube.CollisionGroup = 10, false, "IceBlock"
	-- the bodies ride in the block without touching anything: their Humanoids put CanCollide back on the limbs, and arms
	-- sticking out of the block wedged it against the hollow's walls, so a collision group, not CanCollide
	if not PhysicsService:IsCollisionGroupRegistered("IceCargo") then
		PhysicsService:RegisterCollisionGroup("IceCargo")
	end
	for _, group in PhysicsService:GetRegisteredCollisionGroups() do -- (again each time: groups made later too)
		PhysicsService:CollisionGroupSetCollidable("IceCargo", group.name, false)
	end
	local kept = {}
	for _, p in parts do
		kept[p] = { p.CollisionGroup, p.Massless }
		p.CollisionGroup = "IceCargo"
		p.Anchored = false
		p.AssemblyLinearVelocity, p.AssemblyAngularVelocity = Vector3.zero, Vector3.zero
		p.Massless = true
		local weld = Instance.new("WeldConstraint")
		weld.Name = "IceWeld"
		weld.Part0, weld.Part1 = cube, p
		weld.Parent = cube
	end
	-- in the first one's model (a folder deep, out of the loops over its limbs): E grabs it as a part of that body,
	-- carried, thrown and owned like one (init.server's grab), and it goes with the body if that is despawned
	local holder = Instance.new("Folder")
	holder.Name = "Ice"
	holder.Parent = caught[1].model
	cube.Parent = holder
	cube:SetNetworkOwner(nil)
	cube.AssemblyLinearVelocity = out * LAUNCH + Vector3.yAxis * 10
	-- the tumble only once it is out
	task.delay(0.3, function()
		if cube.Parent then
			cube.AssemblyAngularVelocity += rng:NextUnitVector() * 1.5
		end
	end)
	local untilAt = os.clock() + ICE_LIFE
	for _, d in caught do
		d.iceUntil = untilAt -- (server/SlowMo stretches it with the rest of a dummy's timers)
		d.model:SetAttribute("Frozen", true)
	end
	K.Sfx.play({ K.Sfx.ICE_FREEZE, 0.8, 1 }, cube.Position)
	task.spawn(function()
		repeat
			task.wait(0.25)
			local live = false
			for _, d in caught do
				live = live or (d.model.Parent ~= nil and os.clock() < (d.iceUntil or 0))
			end
		until not live or not cube.Parent
		local at = cube.Position
		holder:Destroy() -- the block and its welds with it
		for p, was in kept do
			if p.Parent then
				p.Massless = was[2]
				if p.CollisionGroup == "IceCargo" then -- (not if init.server moved it on meanwhile: died, a corpse)
					p.CollisionGroup = was[1]
				end
			end
		end
		for _, d in caught do
			d.iceUntil = nil
			if d.model.Parent then
				d.model:SetAttribute("Frozen", nil)
			end
		end
		K.fx:FireAllClients("Thaw", nil, at)
		K.Sfx.play({ K.Sfx.ICE_SHATTER, 1, 1 }, at)
	end)
end

function Chiller.start(helpers)
	K = helpers
	local kit = ServerStorage:FindFirstChild("CryoChiller") :: Model?
	local map = workspace:FindFirstChild("Map")
	if not kit or not map then
		warn("no ServerStorage.CryoChiller: run assets/chiller/install.luau in Edit and save the place")
		return
	end
	local chiller = kit:Clone()
	-- the ice block slides out through the cabinet and the door: a body lying across the hollow makes it wider than
	-- the doorway (and the open door's hinge edge stands half a stud into it)
	for _, group in { "ChillerBody", "IceBlock" } do
		if not PhysicsService:IsCollisionGroupRegistered(group) then
			PhysicsService:RegisterCollisionGroup(group)
		end
	end
	PhysicsService:CollisionGroupSetCollidable("ChillerBody", "IceBlock", false)
	for _, p in chiller:GetDescendants() do
		if p:IsA("BasePart") then
			p.CollisionGroup = "ChillerBody"
		end
	end
	chiller:ScaleTo(SCALE)
	chiller:PivotTo(AT)
	local door = chiller:FindFirstChild("Door") :: Model
	local hinge = door:GetPivot()
	local box = AT * INSIDE
	local out = AT.LookVector
	local screen = ChillerScreen.build(chiller:FindFirstChild("Screen") :: BasePart)
	screen.set("-18°C", "freeze")
	screen.power(2)

	-- the prompt in front of the door's middle, on the chiller's base (it does not swing away with the door)
	local spot = Instance.new("Attachment")
	spot.Parent = (chiller:FindFirstChild("Solid") :: Folder):FindFirstChild("Base") :: BasePart
	spot.WorldPosition = AT * Vector3.new(0, 0.6 * S, -0.36 * S)
	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText, prompt.ObjectText = "OPEN", "Cryo Chiller"
	prompt.KeyboardKeyCode, prompt.GamepadKeyCode = Enum.KeyCode.E, Enum.KeyCode.ButtonX
	prompt.HoldDuration, prompt.MaxActivationDistance, prompt.RequiresLineOfSight = 0, 14, false
	prompt.Parent = spot
	chiller.Parent = map
	K.sign("CRYO CHILLER", AT * Vector3.new(0, 1.65 * S + 6, 0), Color3.fromRGB(150, 225, 255))

	local angle = 0
	local function swing(to: number, seconds: number)
		local from = angle
		local t = 0
		while t < seconds do
			t += RunService.Heartbeat:Wait()
			local a = math.min(t / seconds, 1)
			angle = from + (to - from) * a * a * (3 - 2 * a)
			door:PivotTo(hinge * CFrame.Angles(0, angle, 0))
		end
	end

	local busy, open = false, false
	local function freeze()
		-- a player in there is thrown out before the door locks them in
		local _, players = inside(box)
		for _, model in players do
			local humanoid = model:FindFirstChildOfClass("Humanoid")
			if humanoid and humanoid.Health > 0 and not humanoid.SeatPart then
				K.hazard(model, 0, out * PLAYER_FLING + Vector3.yAxis * 25)
			end
		end
		K.Sfx.play({ K.Sfx.CAR_DOOR, 0.7, 1 }, box.Position)
		swing(0, SHUTTING)
		open = false
		screen.set("FREEZING", "freeze")
		task.wait(1)
		for n = 3, 1, -1 do
			screen.set(tostring(n), "alarm")
			K.Sfx.play({ K.Sfx.C4_BEEP, 1, 1 }, box.Position)
			task.wait(0.8)
		end
		-- the temperature falls, fast then slow, the LEDs fill up, the fan turns
		screen.spin(true)
		K.Sfx.play({ K.Sfx.ICE_FREEZE, 0.6, 1 }, box.Position)
		local t, FALL = 0, 2.4
		while t < FALL do
			t += task.wait(0.06)
			local a = math.min(t / FALL, 1)
			screen.set(`{math.round(20 + (COLD - 20) * (1 - (1 - a) ^ 2))}°C`, "freeze")
			screen.power(math.ceil(a * 8))
		end
		for k = 1, HOLD * 4 do -- held at the bottom, blinking
			screen.set(if k % 2 == 0 then `{COLD}°C` else "MAX COLD", "freeze")
			task.wait(0.25)
		end
		screen.spin(false)
		local caught = inside(box)
		screen.set(if #caught > 0 then "DONE!" else "EMPTY", if #caught > 0 then "ready" else "alarm")
		screen.power(0)
		K.Sfx.play({ K.Sfx.CAR_DOOR, 1.2, 1 }, box.Position)
		swing(OPEN_ANGLE, POPPING)
		open = true
		if #caught > 0 then
			encase(caught, box, out)
		end
		task.delay(2, function()
			if open and not busy then
				screen.set("-18°C", "freeze")
				screen.power(2)
			end
		end)
	end

	prompt.Triggered:Connect(function()
		if busy then
			return
		end
		busy, prompt.Enabled = true, false
		if open then
			freeze()
		else
			K.Sfx.play({ K.Sfx.CAR_DOOR, 1, 1 }, box.Position)
			screen.set("LOAD ME!", "ready")
			swing(OPEN_ANGLE, OPENING)
			open = true
		end
		prompt.ActionText = if open then "CLOSE & FREEZE" else "OPEN"
		busy, prompt.Enabled = false, true
	end)
end

return Chiller
