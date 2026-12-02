--!strict
-- Flying the UFO (server/UFO). While the local player sits in it, it flies freely: W/S and A/D in the directions
-- of the view, Space up, Left Shift down, all at once; with nothing held it hovers where it is. The left button
-- (held) shines its laser straight down, T gets out (Space does not). Gamepad: the sticks, R2 / L2 up and down,
-- A the laser, B out; touch: buttons. The pilot owns its physics (server/PoliceCar hands it over): a LinearVelocity
-- and an AlignOrientation on the chassis fly it. For every UFO on every client: its lights pulse, it hums, and
-- its laser (the attribute "Beam") is drawn. Runs itself when required.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UIS = game:GetService("UserInputService")

local Sfx = require(ReplicatedStorage:WaitForChild("SharedLive"):WaitForChild("Sfx"))
local SlowTime = require(ReplicatedStorage:WaitForChild("SharedLive"):WaitForChild("SlowTime"))

local VehicleSight = require(script.Parent:WaitForChild("VehicleSight"))
local remote = ReplicatedStorage:WaitForChild("UfoControl") :: RemoteEvent

local player = Players.LocalPlayer
local UFO = { flying = false } -- client init holds the mouse in the middle meanwhile

-- Calibration knobs: try them in play.
local SPOOL = 0.6 -- seconds from getting in until it takes off
local SPEED, CLIMB = 95, 60 -- studs/s along and up or down
local ACCEL, BRAKE = 110, 150 -- studs/s²
local AHEAD = 40 -- studs/s the wanted speed may run ahead of the real one (blocked: no wind-up)
local LEAN = math.rad(14) -- at full speed
local POWER = 6 -- the pull it has at most, in its own weights
local CEILING = 330 -- studs over the ground plane it climbs to
local LAND_RAY = 7.2 -- studs under the chassis's middle that count as landed (the belly is 6 down)
local CAMERA_DIST, CAMERA_UP = 72, 20
local EMITTER = Vector3.new(0, 1.2 - 6, 0) -- the laser's, in the chassis's space (server/UFO the same)
local RANGE = 150
local R0, WIDEN = 7, 0.12 -- the laser's radius at the top, and how much wider it gets a stud (server/UFO the same)
local session: (() -> ())? = nil -- stops the flight

local function fly(model: Model, seat: VehicleSeat, humanoid: Humanoid)
	local chassis = model:WaitForChild("Chassis") :: BasePart
	local lift = chassis:WaitForChild("Lift") :: LinearVelocity
	local upright = chassis:WaitForChild("Upright") :: AlignOrientation
	humanoid:SetStateEnabled(Enum.HumanoidStateType.Jumping, false) -- Space climbs, it does not get out
	local function getOut()
		humanoid.Sit = false
	end
	local gui, fill, held = VehicleSight.hud("WASD  FLY     SPACE  UP     SHIFT  DOWN     LMB  TRACTOR LASER     T  GET OUT",
		{ { "UP", "up", 1, 2 }, { "DOWN", "down", 1, 1 }, { "EXIT", "", 2, 1 }, { "LASER", "fire", 2, 2 } }, getOut)
	local ray = RaycastParams.new()
	ray.FilterDescendantsInstances = { model, player.Character :: Model }
	ray.RespectCanCollide = true
	local since = os.clock()
	local look = chassis.CFrame.LookVector
	local heading = math.atan2(-look.X, -look.Z)
	local going = Vector3.zero
	local shining = false
	local conns = {}
	UFO.flying = true
	local _, endCamera = VehicleSight.camera(chassis, ray, CAMERA_DIST, CAMERA_UP)
	table.insert(conns, UIS.InputBegan:Connect(function(input) -- (processed or not: a prompt may have taken the T)
		if not UIS:GetFocusedTextBox() and (input.KeyCode == Enum.KeyCode.T or input.KeyCode == Enum.KeyCode.ButtonB) and os.clock() - since > 0.5 then
			getOut()
		elseif input.KeyCode == Enum.KeyCode.ButtonA then
			held.fire = true
		end
	end))
	table.insert(conns, UIS.InputEnded:Connect(function(input)
		if input.KeyCode == Enum.KeyCode.ButtonA then
			held.fire = false
		end
	end))
	table.insert(conns, RunService.Heartbeat:Connect(SlowTime.drive(model, function(dt)
		fill(((model:GetAttribute("Hp") :: number?) or 0) / 100)
		-- (a click with the mouse let go is for a menu)
		local trigger = held.fire == true
			or (UIS.MouseBehavior == Enum.MouseBehavior.LockCenter and UIS:IsMouseButtonPressed(Enum.UserInputType.MouseButton1))
		if trigger ~= shining then
			shining = trigger
			remote:FireServer(shining)
		end
		local flying = seat.Parent ~= nil and not model:GetAttribute("Wrecked") and os.clock() - since > SPOOL
		lift.Enabled, upright.Enabled = flying, flying
		if not flying then
			return
		end
		local keys = UIS:GetFocusedTextBox() == nil
		local up = (keys and UIS:IsKeyDown(Enum.KeyCode.Space)) or UIS:IsGamepadButtonDown(Enum.UserInputType.Gamepad1, Enum.KeyCode.ButtonR2) or held.up
		local down = (keys and UIS:IsKeyDown(Enum.KeyCode.LeftShift)) or UIS:IsGamepadButtonDown(Enum.UserInputType.Gamepad1, Enum.KeyCode.ButtonL2) or held.down
		local eye = workspace.CurrentCamera.CFrame
		local right = eye.RightVector -- (level: the view does not roll)
		local ahead = Vector3.yAxis:Cross(right)
		local wish = ahead * seat.ThrottleFloat + right * seat.SteerFloat
		if wish.Magnitude > 1 then
			wish = wish.Unit
		end
		local climb = (if up then CLIMB else 0) - (if down then CLIMB else 0)
		local ground = workspace:Raycast(chassis.Position, Vector3.new(0, -LAND_RAY, 0), ray)
		if ground and not up then -- on the ground: it neither slides nor grinds into it
			wish, climb = Vector3.zero, math.max(climb, -6)
		end
		climb = math.min(climb, math.max(CEILING - chassis.Position.Y, 0))
		local want = wish * SPEED + Vector3.yAxis * climb
		local step = want - going
		local most = (if want.Magnitude < going.Magnitude then BRAKE else ACCEL) * dt
		going += if step.Magnitude > most then step.Unit * most else step
		local v = chassis.AssemblyLinearVelocity
		local off = going - v
		going = v + (if off.Magnitude > AHEAD then off.Unit * AHEAD else off)
		heading = math.atan2(-ahead.X, -ahead.Z)
		local k = SlowTime.all()
		lift.MaxForce = chassis.AssemblyMass * workspace.Gravity * POWER * k * k
		lift.VectorVelocity = going * k
		local flat = Vector3.new(going.X, 0, going.Z)
		local lean = if flat.Magnitude > 1 then CFrame.fromAxisAngle(Vector3.yAxis:Cross(flat.Unit), LEAN * math.min(flat.Magnitude / SPEED, 1)) else CFrame.identity
		upright.CFrame = lean * CFrame.Angles(0, heading, 0)
	end)))
	session = function()
		for _, c in conns do
			c:Disconnect()
		end
		endCamera()
		UFO.flying = false
		lift.Enabled, upright.Enabled = false, false -- this client may still own it: it falls like on the server
		gui:Destroy()
		humanoid:SetStateEnabled(Enum.HumanoidStateType.Jumping, true)
	end
end

local function onSeat(humanoid: Humanoid?)
	if session then
		session()
		session = nil
	end
	local part = humanoid and humanoid.SeatPart
	local model = part and part.Parent
	if humanoid and part and part:IsA("VehicleSeat") and model and model:IsA("Model") and model:GetAttribute("Ufo") then
		fly(model, part, humanoid)
	end
end

local function onCharacter(char: Model)
	onSeat(nil)
	local humanoid = char:WaitForChild("Humanoid") :: Humanoid
	humanoid:GetPropertyChangedSignal("SeatPart"):Connect(function()
		onSeat(humanoid)
	end)
	onSeat(humanoid)
end
player.CharacterAdded:Connect(onCharacter)
if player.Character then
	task.spawn(onCharacter, player.Character)
end

-- every UFO: the laser, the lights, the hum ----------------------------------------------------------

local GLOW = "rbxasset://textures/particles/sparkles_main.dds" -- a soft round glow
local DEEP, VIOLET, PALE = Color3.fromRGB(122, 40, 220), Color3.fromRGB(166, 61, 255), Color3.fromRGB(243, 219, 255)
local RINGS, RING_SPEED = 5, 0.55 -- rings on their way up, trips a second
local OPEN = 0.18 -- seconds it takes to reach the ground

type Laser = { part: BasePart, foot: BasePart, beams: { { any } }, pool: CylinderHandleAdornment, rings: { CylinderHandleAdornment },
	dust: ParticleEmitter, glow: PointLight, at: number, params: RaycastParams }
type Saucer = { lights: BasePart?, hum: Sound?, laser: Laser? }

local function newLaser(car: Model): Laser
	local function anchor(name: string): BasePart
		local p = Instance.new("Part")
		p.Name, p.Size, p.Transparency = name, Vector3.one, 1
		p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = true, false, false, false, false
		p.Parent = workspace
		return p
	end
	local part, foot = anchor("UfoLaser"), anchor("UfoLaserFoot")
	local top, bottom = Instance.new("Attachment"), Instance.new("Attachment")
	top.Parent, bottom.Parent = part, foot
	local beams = {}
	-- cones of plain light one in another, as a comic draws one: widths at the top and the foot (share of its own), colour, how clear at both ends
	for i, b in { { 1, 1, DEEP, 0.55, 0.75 }, { 0.72, 0.72, VIOLET, 0.55, 0.75 }, { 0.4, 0.4, VIOLET, 0.5, 0.7 }, { 0.16, 0.16, PALE, 0.2, 0.45 } } do
		local beam = Instance.new("Beam")
		beam.Attachment0, beam.Attachment1 = top, bottom
		beam.Color, beam.Transparency = ColorSequence.new(b[3]), NumberSequence.new(b[4], b[5])
		beam.Brightness, beam.LightEmission, beam.LightInfluence, beam.ZOffset = 1.5, 0.6, 0, i * 0.05
		beam.FaceCamera, beam.Segments = true, 1
		beam.Parent = part
		table.insert(beams, { beam, b[1], b[2] })
	end
	local function disc(inside: number, clear: number): CylinderHandleAdornment
		local a = Instance.new("CylinderHandleAdornment")
		a.Adornee, a.Height, a.Radius, a.InnerRadius = foot, 0.15, 1, inside
		a.Color3, a.Transparency, a.AlwaysOnTop, a.ZIndex = VIOLET, clear, false, 0
		a.Parent = foot
		return a
	end
	local rings = {}
	for _ = 1, RINGS do
		table.insert(rings, disc(0.9, 0.4))
	end
	local dust = Instance.new("ParticleEmitter") -- what it lifts off the ground
	dust.Texture, dust.LightEmission, dust.LightInfluence, dust.Brightness = GLOW, 1, 0, 2
	dust.Color = ColorSequence.new(PALE, VIOLET)
	dust.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.15, 1.1), NumberSequenceKeypoint.new(1, 0.2) })
	dust.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.1), NumberSequenceKeypoint.new(0.8, 0.3), NumberSequenceKeypoint.new(1, 1) })
	dust.Shape, dust.ShapeStyle, dust.ShapeInOut = Enum.ParticleEmitterShape.Cylinder, Enum.ParticleEmitterShapeStyle.Volume, Enum.ParticleEmitterShapeInOut.Outward
	dust.EmissionDirection, dust.SpreadAngle = Enum.NormalId.Top, Vector2.zero
	dust.Rate, dust.Rotation, dust.RotSpeed = 60, NumberRange.new(0, 360), NumberRange.new(-120, 120)
	dust.Parent = foot
	local spot = Instance.new("SpotLight")
	spot.Face, spot.Angle, spot.Range, spot.Brightness, spot.Color, spot.Shadows = Enum.NormalId.Bottom, 45, 60, 6, VIOLET, false
	spot.Parent = part
	local glow = Instance.new("PointLight")
	glow.Range, glow.Brightness, glow.Color, glow.Shadows = 30, 3, VIOLET, false
	glow.Parent = foot
	local sound = Sfx.loop(part, Sfx.ROCKET_FLIGHT_LOOP, 0.5, 300)
	sound.PlaybackSpeed = 0.55
	Sfx.playLocal({ Sfx.TASER_ZAP or Sfx.HANDGUN, 0.5, 1 }, (car:FindFirstChild("Chassis") :: BasePart).Position)
	local params = RaycastParams.new()
	params.RespectCanCollide = true
	return { part = part, foot = foot, beams = beams, pool = disc(0, 0.75), rings = rings, dust = dust, glow = glow, at = os.clock(), params = params }
end

local function drawLaser(l: Laser, car: Model, chassis: BasePart, t: number)
	local from = chassis.CFrame:PointToWorldSpace(EMITTER)
	l.params.FilterDescendantsInstances = { car, workspace:FindFirstChild("Dummies") :: Instance, workspace:FindFirstChild("Gibs") :: Instance, player.Character :: any }
	local hit = workspace:Raycast(from, Vector3.new(0, -RANGE, 0), l.params)
	local long = math.max((if hit then hit.Distance else RANGE) * math.min((os.clock() - l.at) / OPEN, 1), 0.5)
	local wide = R0 + long * WIDEN
	l.part.CFrame = CFrame.new(from)
	l.foot.CFrame = CFrame.new(from - Vector3.yAxis * long)
	local flicker = 1 + 0.06 * math.sin(t * 31) + 0.04 * math.sin(t * 53)
	for _, b in l.beams do
		b[1].Width0, b[1].Width1 = 2 * R0 * b[2] * flicker, 2 * wide * b[3] * flicker
	end
	local flat = CFrame.Angles(math.pi / 2, 0, 0)
	l.pool.Radius, l.pool.CFrame = wide, CFrame.new(0, 0.15, 0) * flat
	for i, r in l.rings do
		local a = (t * RING_SPEED + i / RINGS) % 1 -- 0 on the ground, 1 at the emitter
		r.Radius = wide + (R0 - wide) * a
		r.InnerRadius = r.Radius - 0.5
		r.Transparency = 0.25 + 0.75 * math.abs(a * 2 - 1) ^ 3
		r.CFrame = CFrame.new(0, 0.2 + long * a, 0) * flat
	end
	l.foot.Size = Vector3.new(wide * 1.6, 0.4, wide * 1.6)
	local speed = math.max(long, 10) / 1.1
	l.dust.Lifetime, l.dust.Speed = NumberRange.new(0.7, 1), NumberRange.new(speed * 0.8, speed)
	l.glow.Range = math.min(wide * 2.2, 60)
end

local function drop(l: Laser)
	l.part:Destroy()
	l.foot:Destroy()
end

local saucers: { [Model]: Saucer } = {}
RunService.RenderStepped:Connect(function()
	for car, s in saucers do
		if not car:IsDescendantOf(workspace) then
			if s.laser then
				drop(s.laser)
			end
			saucers[car] = nil
		end
	end
	for _, car in CollectionService:GetTagged("Car") do
		local chassis = car:IsA("Model") and car:GetAttribute("Ufo") and car:IsDescendantOf(workspace) and car:FindFirstChild("Chassis") :: BasePart?
		if not chassis then
			continue
		end
		local s = saucers[car :: Model]
		if not s then
			s = { lights = car:FindFirstChild("UFO_Lights_Purple_Accents") :: BasePart? }
			saucers[car :: Model] = s
		end
		local t = SlowTime.now()
		local on = (car:GetAttribute("Driver") or "") ~= "" and not car:GetAttribute("Wrecked")
		if s.lights then
			s.lights.Color = if on then VIOLET:Lerp(PALE, 0.35 + 0.35 * math.sin(t * 5)) else DEEP
		end
		if on and not s.hum then
			s.hum = Sfx.loop(chassis, Sfx.WIND_LOOP, 0.5, 300)
		elseif not on and s.hum then
			s.hum:Destroy()
			s.hum = nil
		end
		if s.hum then
			s.hum.PlaybackSpeed = 1.2 + math.min(chassis.AssemblyLinearVelocity.Magnitude / SPEED, 1) * 0.8
		end
		if car:GetAttribute("Beam") and on then
			s.laser = s.laser or newLaser(car :: Model)
			drawLaser(s.laser :: Laser, car :: Model, chassis, t)
		elseif s.laser then
			drop(s.laser)
			s.laser = nil
		end
	end
end)

return UFO
