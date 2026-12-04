--!strict
-- The hydraulic press where the walled parkour alley stood, west of the plaza (assets/press, put in the place by its
-- install.luau), its open front on the path to the west gate. Throw dummies into the shallow bowl on its table (its
-- rim at the old table top, TABLE) and press the red button (Y): the ram slams down onto the rim, the bowl's shape
-- under it filling the bowl, flattens everything under it like a cartoon ("flat as a pancake": short and
-- wide), holds, then rises again. The flat ones
-- live: they get up once it is up and walk about flat for FLAT_TIME, then pop back into shape. A player
-- caught under it is thrown out (init.server's hazard). The ram never collides: it would shove the bodies off the
-- table instead of pressing them, so what it catches is decided by a box when it lands.
-- It does not break: Map's blasts find nothing to knock out a folder deeper than a structure's bricks.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")

local SlowTime = require(ReplicatedStorage.Shared.SlowTime)

local HydraulicPress = {}

-- Three bodies still lie side by side on its table: a dummy is 3.5 x 5.3 studs (arms out), the table 11.2 square,
-- its bowl 10.1 across, the plate 10.4 (the crush box takes the whole table), 8.5 studs from the rim up to the
-- plate (7.6 to the bottom of the dome under it).
-- 15% under 3.9, where they had room to spare.
local SCALE = 3.3
-- the kit faces -Z: front on the path to the west gate (z -3..3), back 14 short of the boxing ring; 10 clear of the
-- gate's pillar (W) and the advertising column (E), which Map keeps out of its way, like the ring's wall and oak
local AT = CFrame.new(-46, 0, 14.2)
-- the kit at scale 1, in studs (press.py's metres / 0.28)
local M = 1 / 0.28
local REST = 1.30 * M -- the ram's pivot (the press plate's underside) at rest
local TABLE = 0.58 * M -- the table's top
local FLAT = 0.003 * M -- where the plate stops over the bowl's rim: shut, the dome under it fills the bowl whole
local PLATE, TABLE_SIDE = 0.88 * M, 0.95 * M -- the plate's side, the table's
local HALF_WIDTH, COLUMN_Z, TOP = 1.1 * M, 0.68 * M, 3.6 * M
-- the button's post, on the plaza's side (+X) beside the front columns: scaled studs from the pivot
local BUTTON = Vector3.new(HALF_WIDTH * SCALE + 2.2, 0, -COLUMN_Z * SCALE - 0.5)
-- seconds (slow motion stretches them)
local SLAM, HOLD, RISE, REST_TIME = 0.32, 1.3, 2.6, 0.5
-- a flat body: THIN of its height, SPREAD as wide and deep (paper-thin along the way it lay read as a normal dummy
-- from the front); FLAT_TIME s on its feet like that (server/SlowMo stretches d.flatUntil)
local THIN, SPREAD, FLAT_TIME = 0.3, 1.4, 20
local FLAT_LINES = { "I'm FLAT!", "Ow... my everything.", "Pancake mode!", "Did anyone get that plate's number?" }
local PLAYER_DAMAGE, PLAYER_FLING = 30, 60
local YELLOW, RED, DARK = Color3.fromRGB(255, 209, 26), Color3.fromRGB(230, 40, 40), Color3.fromRGB(40, 42, 48)

local K -- init.server's helpers: dummies, knockDown, release, addInjury, say, hazard, fx, Sfx, sign
local rng = Random.new()

-- Model:ScaleTo, but by `s` along each part's own axes (an R15 body's parts all line up with its torso as it
-- stands, so it is the body's width, height and depth), the joints and attachments with it.
local function stretch(model: Model, s: Vector3)
	for _, x in model:GetDescendants() do
		if x:IsA("BasePart") then
			x.Size *= s
		elseif x:IsA("Attachment") then -- the ragdoll's own joints and bones too
			x.Position *= s
		elseif x:IsA("JointInstance") then
			x.C0 = CFrame.new(x.C0.Position * s) * x.C0.Rotation
			x.C1 = CFrame.new(x.C1.Position * s) * x.C1.Rotation
		elseif x:IsA("SpecialMesh") then
			x.Offset *= s
			if x.MeshType == Enum.MeshType.FileMesh then -- the others follow the part's size
				x.Scale *= s
			end
		elseif x:IsA("Humanoid") then
			x.HipHeight *= s.Y
		end
	end
end

-- Presses dummy `d` flat, lets it up once the ram is, and pops it back after FLAT_TIME (pressed again meanwhile:
-- only the clock runs again).
local function flatten(d, torso: BasePart, getUp: number)
	local model = d.model
	if d.state ~= "Dead" then
		K.knockDown(d, getUp, "Knocked down")
		task.delay(getUp + 0.5, function()
			if model.Parent and d.state ~= "Dead" then
				K.say(d, FLAT_LINES[rng:NextInteger(1, #FLAT_LINES)])
			end
		end)
	end
	local first = not d.flatUntil
	d.flatUntil = os.clock() + FLAT_TIME
	if not first then
		return
	end
	local s = Vector3.new(SPREAD, THIN, SPREAD)
	stretch(model, s)
	task.spawn(function()
		while model.Parent and os.clock() < d.flatUntil do
			task.wait(0.5)
		end
		d.flatUntil = nil
		if not model.Parent then
			return
		end
		local humanoid = model:FindFirstChildOfClass("Humanoid")
		local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
		local stand = if humanoid and root then humanoid.HipHeight + root.Size.Y / 2 else 0
		stretch(model, Vector3.one / s)
		if humanoid and root and not model:GetAttribute("Ragdolled") then -- on its feet: up out of the ground
			model:PivotTo(model:GetPivot() + Vector3.yAxis * (humanoid.HipHeight + root.Size.Y / 2 - stand))
		end
		K.Sfx.play({ K.Sfx.ROCKET_JUMP_POP, 0.8, 1 }, (root or torso).Position)
		if d.state ~= "Dead" then
			K.say(d, "Phew, back in shape!")
		end
	end)
end

-- The dummy or the player's character a part belongs to (it may be in an accessory or a tool of theirs).
local function ownerOf(part: BasePart): Model?
	local model = part:FindFirstAncestorWhichIsA("Model")
	while model and not K.dummies[model] and not Players:GetPlayerFromCharacter(model) do
		model = model:FindFirstAncestorWhichIsA("Model")
	end
	return model
end

local function block(parent: Instance, size: Vector3, cf: CFrame, color: Color3, material: Enum.Material?, shape: Enum.PartType?): Part
	local p = Instance.new("Part")
	p.Anchored, p.CanTouch, p.TopSurface, p.BottomSurface = true, false, Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	p.Size, p.CFrame, p.Color, p.Material = size, cf, color, material or Enum.Material.SmoothPlastic
	p.Shape = shape or Enum.PartType.Block
	p.Parent = parent
	return p
end

-- What the ram caught as it landed: dummies are flattened (getting up `getUp` s on), players thrown out sideways.
local function crush(centre: Vector3, box: CFrame, size: Vector3, half: number, getUp: number)
	local params = OverlapParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	local include = { workspace:FindFirstChild("Dummies") :: Instance }
	for _, player in Players:GetPlayers() do
		table.insert(include, player.Character :: Instance)
	end
	params.FilterDescendantsInstances = include
	local caught = {}
	for _, part in workspace:GetPartBoundsInBox(box, size, params) do
		local model = ownerOf(part)
		if model then
			caught[model] = true
		end
	end
	local crushed = 0
	for model in caught do
		local d = K.dummies[model]
		if d then
			local torso = model:FindFirstChild("UpperTorso") :: BasePart?
			if not torso or torso:FindFirstChild("BossBite") then -- in a boss's jaws
				continue
			end
			if d.heldBy or d.looseOwner then -- the server presses it: it has to own it
				K.release(d, Vector3.zero)
			end
			crushed += 1
			K.addInjury(d, "flat as a pancake")
			flatten(d, torso, getUp)
			for _, p in model:GetDescendants() do -- stays where it lies, under the plate
				if p:IsA("BasePart") then
					p.AssemblyLinearVelocity, p.AssemblyAngularVelocity = Vector3.zero, Vector3.zero
				end
			end
		else
			local humanoid = model:FindFirstChildOfClass("Humanoid")
			local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
			if humanoid and root and humanoid.Health > 0 and not humanoid.SeatPart then
				local away = (root.Position - centre) * Vector3.new(1, 0, 1)
				away = if away.Magnitude > 0.5 then away.Unit else rng:NextUnitVector() * Vector3.new(1, 0, 1)
				K.hazard(model, PLAYER_DAMAGE, away.Unit * PLAYER_FLING + Vector3.yAxis * 30)
			end
		end
	end
	K.fx:FireAllClients("PressSlam", nil, centre, half, crushed)
	K.Sfx.play({ K.Sfx.FACTORY_PRESS_SLAM, 0.7, 1 }, centre)
	if crushed > 0 then
		K.Sfx.play({ K.Sfx.BODY_THUD, 0.8, 1 }, centre)
	end
end

function HydraulicPress.start(helpers)
	K = helpers
	local kit = ServerStorage:FindFirstChild("HydraulicPress") :: Model?
	local map = workspace:FindFirstChild("Map")
	if not kit or not map then
		warn("no ServerStorage.HydraulicPress: run assets/press/install.luau in Edit and save the place")
		return
	end
	local press = kit:Clone()
	press:ScaleTo(SCALE)
	press:PivotTo(AT)
	local ram = press:FindFirstChild("Ram") :: Model
	local parts: { BasePart } = {}
	local offsets: { CFrame } = {}
	local home = AT * CFrame.new(0, REST * SCALE, 0)
	for _, p in ram:GetChildren() do
		if p:IsA("BasePart") then
			table.insert(parts, p)
			table.insert(offsets, home:ToObjectSpace(p.CFrame))
		end
	end

	-- the button: a yellow post with a red knob, on the plaza's side of the front
	local controls = Instance.new("Folder")
	controls.Name = "Button"
	controls.Parent = press
	local base = AT * CFrame.new(BUTTON)
	block(controls, Vector3.new(2.4, 3.4, 2.4), base * CFrame.new(0, 1.7, 0), YELLOW)
	block(controls, Vector3.new(2.8, 0.5, 2.8), base * CFrame.new(0, 3.6, 0), DARK, Enum.Material.Metal)
	local knob = block(controls, Vector3.new(0.6, 1.8, 1.8), base * CFrame.new(0, 4.1, 0) * CFrame.Angles(0, 0, math.pi / 2), RED,
		Enum.Material.Neon, Enum.PartType.Cylinder)
	knob.CanCollide = false
	local up = knob.CFrame
	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText, prompt.ObjectText = "CRUSH!", "Hydraulic Press"
	prompt.KeyboardKeyCode, prompt.GamepadKeyCode = Enum.KeyCode.Y, Enum.KeyCode.ButtonY
	prompt.HoldDuration, prompt.MaxActivationDistance, prompt.RequiresLineOfSight = 0, 12, false
	prompt.Parent = knob
	press.Parent = map
	K.sign("HYDRAULIC PRESS", AT * Vector3.new(0, TOP * SCALE + 6, 0), YELLOW)

	-- the box it presses: the whole table top (what hangs off it under the plate's rim too), from just under it up to
	-- the plate at rest
	local tableTop, bottom = TABLE * SCALE, (TABLE + FLAT) * SCALE
	local centre = AT * Vector3.new(0, tableTop, 0)
	local height = (REST - TABLE) * SCALE + 1
	local box = AT * CFrame.new(0, tableTop + height / 2 - 1, 0)
	local size = Vector3.new(TABLE_SIDE * SCALE + 1, height, TABLE_SIDE * SCALE + 1)

	local phase, t = "up", 0
	local function place(y: number)
		local cf = AT * CFrame.new(0, y, 0)
		local cfs = table.create(#parts)
		for i, o in offsets do
			cfs[i] = cf * o
		end
		workspace:BulkMoveTo(parts, cfs, Enum.BulkMoveMode.FireCFrameChanged)
	end
	prompt.Triggered:Connect(function()
		if phase ~= "up" then
			return
		end
		phase, t = "slam", 0
		prompt.Enabled = false
		knob.CFrame, knob.Color = up * CFrame.new(-0.35, 0, 0), Color3.fromRGB(120, 20, 20)
		K.Sfx.play({ K.Sfx.UI_CLICK, 0.6, 1 }, knob.Position)
	end)
	RunService.Heartbeat:Connect(function(dt)
		if phase == "up" then
			return
		end
		t += dt * SlowTime.all()
		local top, low = REST * SCALE, bottom
		if phase == "slam" then
			local a = math.min(t / SLAM, 1)
			place(top + (low - top) * a * a) -- speeds up all the way down
			if a >= 1 then
				phase, t = "hold", 0
				crush(centre, box, size, PLATE * SCALE / 2, HOLD + RISE) -- up once the plate is
			end
		elseif phase == "hold" then
			if t >= HOLD then
				phase, t = "rise", 0
			end
		elseif phase == "rise" then
			local a = math.min(t / RISE, 1)
			place(low + (top - low) * a * a * (3 - 2 * a))
			if a >= 1 then
				phase, t = "rest", 0
			end
		elseif t >= REST_TIME then
			phase = "up"
			prompt.Enabled = true
			knob.CFrame, knob.Color = up, RED
		end
	end)
end

return HydraulicPress
