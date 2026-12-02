--!strict
-- The COSMIC bike and scooter (assets/bike/cosmic_bike.py, assets/scooter/cosmic_scooter.py, each
-- uploaded as a group model): kinds of server/PoliceCar, so spawning (Toolbox SPAWN), the T prompt, the
-- seat, network ownership and Space to get off all come from there. Their physics: an invisible frame
-- box carrying the body mesh and the seat, the rear wheel on a motor hinge, the steering (<prefix>Steering)
-- on a servo hinge round the head tube carrying the front wheel, and an AlignOrientation ("Upright")
-- that holds it up. The bike's cranks turn on their own motor hinge; the scooter's rider stands on the
-- deck with both hands on the grips, its kickstand folds up while ridden and its lights are Neon. The
-- rider's client drives, steers and leans it (client/BikeClient).
--
-- Model space: the asset's own, ground at y 0, front toward -Z, 1 stud = 0.28 m (the assets are pre-scaled).

local InsertService = game:GetService("InsertService")

local PoliceCar = require(script.Parent.PoliceCar)

local Bike = {}

local parts = PoliceCar.parts
local box, weld = parts.box, parts.weld

-- per kind; stats/wheelBase/groundRay reach the client as model attributes. Calibration knobs.
local MODELS = {
	Bike = {
		asset = 75923488065842, prefix = "Bike_", body = "Bike_Frame",
		axis = Vector3.new(0, 0.921, 0.391).Unit, -- the head tube, up and back (cosmic_bike.py AXIS)
		seat = CFrame.new(0, 3.2, 1.0), -- on the saddle
		chassis = { size = Vector3.new(0.7, 1.0, 3.4), y = 1.7, density = 3 },
		wheel = Vector3.new(0.5, 2.66, 2.66), -- cylinder along X, the tyre's outer size
		stats = { MaxSpeed = 55, Torque = 2400 },
		wheelBase = 3.68, groundRay = 3.5,
		wheelie = true, -- Ctrl lifts the front (client/BikeClient)
		door = Vector3.new(-1.6, 2.4, 0.6), exit = CFrame.new(-2.8, 1.3, 0.6), -- prompt by the left pedal
	},
	Scooter = {
		asset = 98010042631862, prefix = "Scooter_", body = "Scooter_Body",
		scale = 1.15, -- grown in game (ScaleTo); every number below is the asset's own, scaled with it
		axis = Vector3.new(0, 0.978, 0.21).Unit, -- cosmic_scooter.py AXIS
		seat = CFrame.new(0, 0.507, 0.9), -- inside the deck, its top on the deck's top: the rider stands on it, back
		-- from the bars so the arms reach them (checked in play)
		stand = true,
		wheelie = true, -- Ctrl lifts the front (client/BikeClient)
		grip = Vector3.new(0.82, 4.29, -0.78), -- the right grip (the left one is at -X)
		chassis = { size = Vector3.new(0.8, 0.4, 2.6), y = 0.55, density = 8 },
		wheel = Vector3.new(0.32, 0.893, 0.893),
		stats = { MaxSpeed = 45, Torque = 950 }, -- an electric motor: small wheels, so less torque for the same push
		wheelBase = 3.29, groundRay = 2.4,
		door = Vector3.new(-1.3, 1.8, 0), exit = CFrame.new(-2.4, 1.3, 0),
	},
	Moto = { -- the classic motorcycle (assets/classicmoto): a real engine, so fast and loud
		asset = 114646234016548, prefix = "Moto_", body = "Moto_Frame",
		axis = Vector3.new(0, 0.891, 0.454).Unit, -- classic_moto.py AXIS
		seat = CFrame.new(0, 2.85, 0.9),
		chassis = { size = Vector3.new(0.8, 1.1, 3.8), y = 1.75, density = 4 },
		wheel = Vector3.new(0.5, 2.48, 2.48),
		stats = { MaxSpeed = 95, Torque = 3600 },
		wheelBase = 4.714, groundRay = 3.6,
		wheelie = true, engine = true,
		standFold = math.rad(75), -- the centre stand: how far it swings down from its modelled (folded) place
		door = Vector3.new(-1.8, 2.4, 0.6), exit = CFrame.new(-2.9, 1.3, 0.6),
	},
}
-- where the IK is aimed, off the grip (right side; x out, y down): the rig's ragdoll elbow limit (20 deg)
-- keeps the arms nearly straight, so the rider stands back far enough to reach and this lands the hand
-- on the grip (measured in play at scale 1.15)
local GRIP_AIM = Vector3.new(0.08, -0.32, 0)
local ELBOW = Vector3.new(1.3, -1.6, 0.6) -- upper torso space, right arm: elbows down and back, not up at the face
local KICK_DOWN = Vector3.new(0.45, -0.42, 0.79) -- parked: the kickstand leg out (x: away from the deck), down and back
local KICK_LEG = Vector3.zAxis -- folded: the leg along the deck, toward the back

local templates: { [string]: Model } = {}
local function kit(cfg): Model?
	if not templates[cfg.body] then
		local ok, res = pcall(InsertService.LoadAsset, InsertService, cfg.asset)
		local body = ok and (res :: Model):FindFirstChild(cfg.body, true)
		if body then
			local model = body.Parent :: Model
			if cfg.scale then
				model.WorldPivot = CFrame.identity -- grow it about its ground point
				model:ScaleTo(cfg.scale)
			end
			templates[cfg.body] = model
		else
			warn("bike asset", cfg.asset, res)
		end
	end
	return templates[cfg.body]
end
for _, cfg in MODELS do
	local k = cfg.scale
	if k then
		cfg.seat = CFrame.new(cfg.seat.Position * k)
		cfg.chassis = { size = cfg.chassis.size * k, y = cfg.chassis.y * k, density = cfg.chassis.density }
		cfg.wheel, cfg.grip, cfg.door = cfg.wheel * k, cfg.grip * k, cfg.door * k
		cfg.wheelBase, cfg.groundRay, cfg.exit = cfg.wheelBase * k, cfg.groundRay * k, CFrame.new(cfg.exit.Position * k)
		cfg.stats = { MaxSpeed = cfg.stats.MaxSpeed, Torque = cfg.stats.Torque * k } -- bigger wheels: the same push
	end
	task.spawn(kit, cfg)
end

-- a hinge between a and b round `at`'s X axis (world)
local function hinge(name: string, a: BasePart, b: BasePart, at: CFrame, kind: Enum.ActuatorType): HingeConstraint
	local a0 = Instance.new("Attachment")
	a0.Name, a0.CFrame = name .. "0", a.CFrame:ToObjectSpace(at)
	a0.Parent = a
	local a1 = Instance.new("Attachment")
	a1.Name, a1.CFrame = name .. "1", b.CFrame:ToObjectSpace(at)
	a1.Parent = b
	local h = Instance.new("HingeConstraint")
	h.Name, h.Attachment0, h.Attachment1, h.ActuatorType = name, a0, a1, kind
	h.Parent = b
	return h
end

-- The scooter's rider stands: the seat weld lifts the root to standing height over the seat's top
-- (their client swaps the sit animation for idle), and an IKControl per arm holds each hand on its grip.
local function standUp(seat: VehicleSeat, fork: BasePart, grip: Vector3, origin: CFrame)
	local grips = {}
	for _, side in { "Left", "Right" } do
		local a = Instance.new("Attachment")
		a.Name = "Grip" .. side
		a.Parent = fork -- before WorldPosition: unparented, it is just Position
		local at = grip + GRIP_AIM
		a.WorldPosition = origin * Vector3.new(if side == "Left" then -at.X else at.X, at.Y, at.Z)
		grips[side] = a
	end
	local iks: { Instance } = {}
	seat.ChildAdded:Connect(function(w)
		local root = w:IsA("Weld") and w.Name == "SeatWeld" and w.Part1
		local hum = root and root.Parent and root.Parent:FindFirstChildOfClass("Humanoid") -- Occupant may not be set yet
		if not (hum and root) then
			return
		end
		w.C0 = CFrame.new(0, seat.Size.Y / 2, 0)
		w.C1 = CFrame.new(0, -(hum.HipHeight + root.Size.Y / 2), 0)
		local char = hum.Parent :: Model
		for side, target in grips do
			local upper, hand = char:FindFirstChild(side .. "UpperArm"), char:FindFirstChild(side .. "Hand")
			if upper and hand then
				local ik = Instance.new("IKControl")
				ik.Name, ik.Type, ik.Target = "Grip" .. side, Enum.IKControlType.Position, target
				ik.ChainRoot, ik.EndEffector, ik.SmoothTime = upper, hand, 0.1
				local torso = char:FindFirstChild("UpperTorso")
				if torso then
					local pole = Instance.new("Attachment")
					pole.Name = "RideElbow" .. side
					pole.Position = ELBOW * Vector3.new(if side == "Left" then -1 else 1, 1, 1)
					pole.Parent = torso
					ik.Pole = pole
					table.insert(iks, pole)
				end
				ik.Parent = hum
				table.insert(iks, ik)
			end
		end
	end)
	seat:GetPropertyChangedSignal("Occupant"):Connect(function()
		if not seat.Occupant then
			for _, ik in iks do
				ik:Destroy()
			end
			table.clear(iks)
		end
	end)
end

-- The kickstand turns round its hinge: down while parked, folded along the deck while ridden.
-- `swing`: instead of the scooter's side leg, a centre stand that swings down by this angle about the
-- bike's X (whichever way lowers it).
local function kickstand(seat: VehicleSeat, chassis: BasePart, kick: BasePart, origin: CFrame, swing: number?)
	local hingeAt = CFrame.new(kick:GetPivot().Position) * origin.Rotation
	local out = math.sign(origin:PointToObjectSpace(hingeAt.Position).X)
	local down = (KICK_DOWN * Vector3.new(out, 1, 1)).Unit
	local fold = CFrame.fromAxisAngle(KICK_LEG:Cross(down).Unit, math.acos(KICK_LEG:Dot(down)))
	if swing then
		local leg = hingeAt:PointToObjectSpace(kick.Position)
		local way, other = CFrame.Angles(swing, 0, 0), CFrame.Angles(-swing, 0, 0)
		fold = if (way * leg).Y < (other * leg).Y then way else other
	end
	local w = Instance.new("Weld")
	w.Name, w.Part0, w.Part1 = "Kickstand", chassis, kick
	w.C1 = kick.CFrame:ToObjectSpace(hingeAt)
	local base = chassis.CFrame:ToObjectSpace(hingeAt)
	local function set()
		w.C0 = if seat.Occupant then base else base * fold
	end
	set()
	w.Parent = kick
	seat:GetPropertyChangedSignal("Occupant"):Connect(set)
end

local function build(cfg)
	return function(model: Model, _spec, origin: CFrame): (BasePart, VehicleSeat, Vector3, CFrame)
		local source = kit(cfg)
		assert(source, "bike asset not loaded")
		local function piece(name: string): MeshPart
			local p = (source:FindFirstChild(cfg.prefix .. name) :: MeshPart):Clone()
			p.CFrame = origin * p.CFrame
			p.Anchored, p.CanCollide, p.CanTouch, p.CollisionGroup = false, false, false, "CarBody"
			p.Parent = model
			return p
		end

		local c = cfg.chassis
		local chassis = box("Chassis", c.size, origin * CFrame.new(0, c.y, 0), model)
		chassis.CustomPhysicalProperties = PhysicalProperties.new(c.density, 0.3, 0.3)
		chassis.CollisionGroup = "CarBody"
		chassis.RootPriority = 10 -- the root even with a rider on: sitting must not swing the bike round to the rider
		model.PrimaryPart = chassis
		local body = (source:FindFirstChild(cfg.body) :: MeshPart):Clone()
		body.CFrame = origin * body.CFrame
		body.Anchored, body.CanCollide, body.CanTouch, body.CollisionGroup = false, false, false, "CarBody"
		body.Massless = true
		body.Parent = model
		weld(chassis, body)

		local function wheel(name: string, mesh: MeshPart): BasePart
			local w = box(name, cfg.wheel, mesh:GetPivot(), model)
			w.Shape = Enum.PartType.Cylinder
			w.CustomPhysicalProperties = PhysicalProperties.new(1, 1.5, 0.2, 100, 1)
			w.CollisionGroup = "CarWheel"
			mesh.Massless = true
			weld(w, mesh)
			return w
		end
		local rear = wheel("WheelRear", piece("Wheel_Rear"))
		local drive = hinge("Drive", chassis, rear, rear.CFrame, Enum.ActuatorType.Motor)
		drive.MotorMaxTorque, drive.AngularVelocity = 60, 0

		-- the fork turns round the head tube: X of the hinge frame along the steering axis
		local fork = piece("Steering")
		local axis = origin:VectorToWorldSpace(cfg.axis)
		local steer = hinge("Steer", chassis, fork, CFrame.fromMatrix(fork:GetPivot().Position, axis, origin.RightVector), Enum.ActuatorType.Servo)
		steer.ServoMaxTorque, steer.AngularSpeed = 4e4, 8
		steer.LimitsEnabled, steer.LowerAngle, steer.UpperAngle = true, -45, 45
		local front = wheel("WheelFront", piece("Wheel_Front"))
		hinge("Axle", fork, front, front.CFrame, Enum.ActuatorType.None)

		if source:FindFirstChild("Bike_Crankset") then
			local cranks = piece("Crankset")
			local turn = hinge("Cranks", chassis, cranks, CFrame.new(cranks:GetPivot().Position) * origin.Rotation, Enum.ActuatorType.Motor)
			turn.MotorMaxTorque, turn.AngularVelocity = 1e4, 0
		end
		if source:FindFirstChild(cfg.prefix .. "Lights") then
			local lights = piece("Lights")
			lights.Massless, lights.Material = true, Enum.Material.Neon
			weld(chassis, lights)
		end

		-- held up, facing its heading; the rider's client steers and leans the target (client/BikeClient)
		local up = Instance.new("Attachment")
		up.Name = "UprightAxis"
		up.Parent = chassis
		local align = Instance.new("AlignOrientation")
		align.Name, align.Mode = "Upright", Enum.OrientationAlignmentMode.OneAttachment
		align.Attachment0, align.CFrame = up, origin.Rotation
		align.MaxTorque, align.Responsiveness = 4e4, 25
		align.Parent = chassis

		local seat = Instance.new("VehicleSeat")
		seat.Name = "DriveSeat"
		seat.Size = Vector3.new(1, 0.2, 1.2)
		seat.CFrame = origin * cfg.seat
		seat.Transparency, seat.Massless, seat.CanCollide, seat.CollisionGroup = 1, true, false, "CarBody"
		seat.MaxSpeed, seat.Torque, seat.HeadsUpDisplay = cfg.stats.MaxSpeed, cfg.stats.Torque, false
		seat.Parent = model
		weld(chassis, seat)
		-- parked: stand facing wherever the rider left it (their client's target never reached here). Got on:
		-- held up whatever let it go (server/BikeRiders drops a thrown-off cyclist's bike with Upright off)
		seat:GetPropertyChangedSignal("Occupant"):Connect(function()
			local look = chassis.CFrame.LookVector * Vector3.new(1, 0, 1)
			if seat.Occupant then
				align.Enabled = true
			elseif look.Magnitude > 0.1 then
				align.CFrame = CFrame.lookAt(Vector3.zero, look)
			end
		end)
		if cfg.stand then
			standUp(seat, fork, cfg.grip, origin)
		end
		if source:FindFirstChild(cfg.prefix .. "Kickstand") then
			local kick = piece("Kickstand")
			kick.Massless = true
			kickstand(seat, chassis, kick, origin)
		end
		if cfg.engine then -- the motorcycle's own pieces
			local stand = piece("Stand")
			stand.Massless = true
			kickstand(seat, chassis, stand, origin, cfg.standFold)
			for name, to in { Light_Head = fork, Light_Tail = chassis } :: { [string]: BasePart } do
				local light = piece(name)
				light.Massless, light.Material = true, Enum.Material.Neon
				weld(to, light)
			end
		end

		model:SetAttribute("Bike", true)
		model:SetAttribute("Engine", cfg.engine == true) -- client/Driving sounds it
		model:SetAttribute("Stand", cfg.stand == true)
		model:SetAttribute("Wheelie", cfg.wheelie == true)
		model:SetAttribute("CrashAt", 1e9) -- no car crash blasts: a bike just stops
		model:SetAttribute("WheelRadius", cfg.wheel.Y / 2)
		model:SetAttribute("WheelBase", cfg.wheelBase)
		model:SetAttribute("GroundRay", cfg.groundRay)
		return chassis, seat, cfg.door, cfg.exit
	end
end

-- a still copy for the Toolbox's stage, origin on the ground (empty if the asset did not load)
local function preview(name: string, cfg): () -> Model
	return function()
		local source = kit(cfg)
		local m = if source then source:Clone() else Instance.new("Model")
		m.Name = name
		for _, p in m:GetDescendants() do
			if p:IsA("BasePart") then
				p.Anchored = true
			end
		end
		return m
	end
end

for name, cfg in MODELS do
	PoliceCar.KINDS[name].build = build(cfg)
	PoliceCar.KINDS[name].preview = preview(name, cfg)
end

return Bike
