--!strict
-- The tank (server/Tank) on the client. While the local player sits in one: W/S drive, A/D turn it (on the spot
-- when there is no throttle), through the seat, so the stick and touch work as well; the mouse turns the sight
-- freely (client/VehicleSight, the helicopter's), the turret and gun come round to it at their own rates with a
-- ring marking where they point meanwhile, and the left button (held) fires: a click is kept until the gun
-- is loaded and on. T gets out (Space does not). Gamepad: A fires, B out; touch: buttons. For every tank on every
-- client: wheels and tracks go with their side's speed, the roof gun follows the sight, the gun kicks back and
-- flashes when it fires, the engine, tracks and turret are heard. Runs itself when required.

local CollectionService = game:GetService("CollectionService")
local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UIS = game:GetService("UserInputService")

local Sfx = require(ReplicatedStorage:WaitForChild("SharedLive"):WaitForChild("Sfx"))
local SlowTime = require(ReplicatedStorage:WaitForChild("SharedLive"):WaitForChild("SlowTime"))

local TrackDrive = require(script.Parent:WaitForChild("TrackDrive"))
local VehicleSight = require(script.Parent:WaitForChild("VehicleSight"))
local UiScale = require(script.Parent:WaitForChild("UiScale")) -- the hud's scale: screen pixels / get() = offsets
local remote = ReplicatedStorage:WaitForChild("TankControl") :: RemoteEvent

local player = Players.LocalPlayer
local Tank = { driving = false } -- client init holds the mouse in the middle meanwhile

-- Driving feel. Calibration knobs: try them in play.
local TUNE: TrackDrive.Tune = {
	accel = 26, brake = 50, -- 0 to 42 in about 1.6 s
	turn = math.rad(80), turnFast = math.rad(50), turnAccel = math.rad(320), turnSlows = 0.2,
	push = 200, twist = 16, slip = 12, grip = 10, steady = 5,
	rays = { -9, 0, 9 }, ray = 6.5,
}
local RIGHT_AFTER = 1.5 -- seconds on its side before it is put back on its tracks
local CAMERA_DIST = 36
local CAMERA_UP = 13 -- studs the view is raised by: the tank stays under the sight
local SEND_EVERY = 0.06 -- seconds between aim updates to the server
local ON = math.rad(2.5) -- the gun this near the sight fires
local KEEP = 1.2 -- seconds a click waits for the gun
-- the model
local TRACK_HALF = 4.7 -- studs from the middle to each track
local PHASE, PHASES = 0.636 / 4, 4 -- studs of track between its phases (assets/k2pl/k2pl.py PHASES)
local TRUNNIONS = Vector3.new(0, 1.285, -4.465) -- from the turret's pivot
local KICK = 1.3

-- every tank: its joints, found once
type Rig = { chassis: BasePart, yawM: Weld, pitchM: Weld, mount: Weld, rcwsYaw: Weld, rcwsPitch: Weld, gun: BasePart, belts: TrackDrive.Belts,
	kick: number, firedAt: number, aim: Vector2, lastYaw: CFrame?, loops: { Sound }?, speed: number, crashAt: number }
local rigs: { [Model]: Rig } = {}

local function rigOf(model: Model): Rig?
	local known = rigs[model]
	if known then
		return known
	end
	if model:GetAttribute("Wrecked") or not model:FindFirstChild("DriveSeat") then
		return nil
	end
	local function at(part: string, joint: string): Weld
		return ((model:FindFirstChild(part) :: Instance):FindFirstChild(joint) :: any) :: Weld
	end
	local rig: Rig = {
		chassis = model:FindFirstChild("Chassis") :: BasePart, gun = model:FindFirstChild("Gun") :: BasePart,
		yawM = at("Turret", "Yaw"), pitchM = at("Gun", "Pitch"), mount = at("K2PL_MainGun", "Mount"),
		rcwsYaw = at("K2PL_RCWS_Base", "RcwsYaw"), rcwsPitch = at("K2PL_RCWS_Weapon", "RcwsPitch"),
		belts = TrackDrive.belts(model, "K2PL_Track_", PHASES, PHASE, TRACK_HALF),
		kick = 0, firedAt = -99, aim = Vector2.zero, speed = 0, crashAt = 0,
	}
	rigs[model] = rig
	return rig
end

local function stat(model: Model, name: string): number
	return (model:GetAttribute(name) :: number?) or 0
end

local function turned(m: Weld, cf: CFrame)
	m.C0 = (m:GetAttribute("Base") :: CFrame) * cf
end

local function wrap(angle: number): number
	return (angle + math.pi) % (2 * math.pi) - math.pi
end

---------------------------------------------------------------------------------- driving it
local session: (() -> ())? = nil -- stops the drive
local shake = 0 -- camera shake left (seconds), set by our own shot

local function drive(model: Model, seat: VehicleSeat, humanoid: Humanoid)
	local rig = rigOf(model)
	if not rig then
		return
	end
	local chassis = rig.chassis
	local camera = workspace.CurrentCamera
	local ray = RaycastParams.new()
	ray.FilterDescendantsInstances = { model, player.Character :: Model }
	TrackDrive.free(model)
	humanoid:SetStateEnabled(Enum.HumanoidStateType.Jumping, false) -- Space does not get out
	local function getOut()
		humanoid.Sit = false
	end
	local gui, fill, held = VehicleSight.hud("W A S D  DRIVE     LMB  FIRE     T  GET OUT", { { "FIRE", "fire", 2, 2 }, { "EXIT", "", 2, 1 } }, getOut)
	local dim = VehicleSight.new(gui)
	local mark = Instance.new("Frame") -- where the gun points while it comes round to the sight
	mark.Name, mark.AnchorPoint, mark.Size, mark.BackgroundTransparency = "Gun", Vector2.new(0.5, 0.5), UDim2.fromOffset(16, 16), 1
	Instance.new("UICorner", mark).CornerRadius = UDim.new(1, 0)
	local ring = Instance.new("UIStroke", mark)
	ring.Color, ring.Thickness = Color3.fromRGB(50, 230, 100), 2
	mark.Parent = gui
	local target, endCamera = VehicleSight.camera(chassis, ray, CAMERA_DIST, CAMERA_UP)
	local since, sentAt, clicked = os.clock(), 0, -KEEP
	local _, yaw = (rig.yawM:GetAttribute("Base") :: CFrame):ToObjectSpace(rig.yawM.C0):ToEulerAnglesYXZ()
	local pitch = (rig.pitchM:GetAttribute("Base") :: CFrame):ToObjectSpace(rig.pitchM.C0):ToEulerAnglesYXZ()
	local step = TrackDrive.start(model, chassis, seat, ray, TUNE)
	local tipped = 0
	Tank.driving = true

	local function trigger(): boolean -- (a click with the mouse let go is for a menu)
		return UIS.MouseBehavior == Enum.MouseBehavior.LockCenter and UIS:IsMouseButtonPressed(Enum.UserInputType.MouseButton1)
	end
	local conns = {}
	table.insert(conns, UIS.InputBegan:Connect(function(input) -- (processed or not: a prompt may have taken the T)
		if not UIS:GetFocusedTextBox() and (input.KeyCode == Enum.KeyCode.T or input.KeyCode == Enum.KeyCode.ButtonB) and os.clock() - since > 0.5 then
			getOut()
		elseif input.KeyCode == Enum.KeyCode.ButtonA then
			held.fire = true
		elseif input.UserInputType == Enum.UserInputType.MouseButton1 and UIS.MouseBehavior == Enum.MouseBehavior.LockCenter then
			clicked = os.clock()
		end
	end))
	table.insert(conns, UIS.InputEnded:Connect(function(input)
		if input.KeyCode == Enum.KeyCode.ButtonA then
			held.fire = false
		end
	end))

	-- after the camera and its raise: the turret and gun toward what the sight is on, the shot, our shot's shake
	RunService:BindToRenderStep("TankAim", Enum.RenderPriority.Camera.Value + 3, function(dt)
		if model:GetAttribute("Wrecked") then
			return
		end
		fill(stat(model, "Hp") / 100)
		local at = target()
		local l = (rig.yawM:GetAttribute("Base") :: CFrame):PointToObjectSpace(chassis.CFrame:PointToObjectSpace(at))
		local wantYaw = math.atan2(-l.X, -l.Z)
		local up = math.atan2(l.Y - TRUNNIONS.Y, math.max(math.sqrt(l.X * l.X + l.Z * l.Z) + TRUNNIONS.Z, 1))
		local wantPitch = math.clamp(up, math.rad(stat(model, "PitchMin")), math.rad(stat(model, "PitchMax")))
		local k = SlowTime.all() * dt
		local yr, pr = math.rad(stat(model, "YawRate")) * k, math.rad(stat(model, "PitchRate")) * k
		yaw = wrap(yaw + math.clamp(wrap(wantYaw - yaw), -yr, yr))
		pitch += math.clamp(wantPitch - pitch, -pr, pr)
		turned(rig.yawM, CFrame.Angles(0, yaw, 0))
		turned(rig.pitchM, CFrame.Angles(pitch, 0, 0))
		rig.aim = Vector2.new(wantYaw, up)
		if os.clock() - sentAt > SEND_EVERY then
			sentAt = os.clock()
			remote:FireServer("aim", wantYaw, up)
		end
		local on = math.abs(wrap(wantYaw - yaw)) < ON and math.abs(wantPitch - pitch) < ON
		local loaded = os.clock() - rig.firedAt >= stat(model, "Reload")
		dim(not (on and loaded))
		if on and loaded and (held.fire or trigger() or os.clock() - clicked < KEEP) then
			clicked, rig.firedAt = -KEEP, os.clock()
			remote:FireServer("fire", at)
		end
		mark.Visible = not on
		if not on then
			local gun = chassis.CFrame * rig.yawM.C0 * CFrame.new(TRUNNIONS) * CFrame.Angles(pitch, 0, 0)
			local from = gun.Position + gun.LookVector * stat(model, "Muzzle")
			local far = math.max((at - from).Magnitude, 20)
			local hit = workspace:Raycast(from, gun.LookVector * far, ray)
			local screen, inFront = camera:WorldToViewportPoint(if hit then hit.Position else from + gun.LookVector * far)
			mark.Visible = inFront
			mark.Position = UDim2.fromOffset(screen.X / UiScale.get(), screen.Y / UiScale.get())
		end
		if shake > 0 then -- (a shift only: the default camera would build on a turn)
			shake -= dt
			camera.CFrame += Vector3.new(math.random() - 0.5, math.random() - 0.5, math.random() - 0.5) * math.max(shake, 0) * 1.6
		end
	end)

	-- the drive itself, on the machine that owns its physics (us)
	table.insert(conns, RunService.Heartbeat:Connect(SlowTime.drive(model, function(dt)
		if not seat.Parent or model:GetAttribute("Wrecked") then
			return
		end
		step(dt)
		local cf = chassis.CFrame
		local still = chassis.AssemblyLinearVelocity.Magnitude < 4
		tipped = if cf.UpVector.Y < 0.4 and still then tipped + dt else 0
		if tipped > RIGHT_AFTER then
			tipped = 0
			local look = cf.LookVector * Vector3.new(1, 0, 1)
			local up = cf.Position + Vector3.new(0, 6, 0)
			model:PivotTo(CFrame.lookAt(up, up + (if look.Magnitude > 0.1 then look else Vector3.zAxis)))
			chassis.AssemblyLinearVelocity, chassis.AssemblyAngularVelocity = Vector3.zero, Vector3.zero
		end
	end)))

	session = function()
		for _, c in conns do
			c:Disconnect()
		end
		RunService:UnbindFromRenderStep("TankAim")
		endCamera()
		Tank.driving = false
		gui:Destroy()
		humanoid:SetStateEnabled(Enum.HumanoidStateType.Jumping, true)
		if model:GetAttribute("Wrecked") and humanoid.Parent and not humanoid.SeatPart then
			-- out beside the wreck: the server's own PivotTo is lost, it comes while we still simulate the two as one
			local out = chassis.CFrame * (model:GetAttribute("Out") :: Vector3);
			(humanoid.Parent :: Model):PivotTo(CFrame.new(out) * chassis.CFrame.Rotation)
		end
	end
end

local function onSeat(humanoid: Humanoid?)
	if session then
		session()
		session = nil
	end
	local part = humanoid and humanoid.SeatPart
	local model = part and part:IsA("VehicleSeat") and part.Parent
	if humanoid and model and model:IsA("Model") and model:GetAttribute("Tank") then
		drive(model, part :: VehicleSeat, humanoid)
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

---------------------------------------------------------------------------------- every tank
-- A shot (any tank): flash and smoke at the muzzle, the barrel kicks back, the clank of the reload.
-- Our own: the camera shakes and the hull rocks back on its tracks.
remote.OnClientEvent:Connect(function(what, model: Model)
	if what ~= "fired" or typeof(model) ~= "Instance" then
		return
	end
	local rig = rigOf(model)
	if not rig then
		return
	end
	rig.kick = 1
	local muzzle = rig.gun.CFrame * CFrame.new(0, 0, -stat(model, "Muzzle"))
	local puff = Instance.new("Part")
	puff.Anchored, puff.CanCollide, puff.CanQuery, puff.CanTouch, puff.Transparency = true, false, false, false, 1
	puff.Size, puff.CFrame = Vector3.one, muzzle
	local light = Instance.new("PointLight")
	light.Color, light.Range, light.Brightness = Color3.fromRGB(255, 190, 90), 30, 6
	light.Parent = puff
	local flash = Instance.new("ParticleEmitter")
	flash.Texture = "rbxasset://textures/particles/sparkles_main.dds"
	flash.Color = ColorSequence.new(Color3.fromRGB(255, 230, 150), Color3.fromRGB(255, 120, 30))
	flash.LightEmission, flash.Lifetime, flash.Speed = 1, NumberRange.new(0.08, 0.15), NumberRange.new(30, 60)
	flash.Size = NumberSequence.new(5, 1)
	flash.SpreadAngle, flash.EmissionDirection, flash.Enabled = Vector2.new(25, 25), Enum.NormalId.Front, false
	flash.Parent = puff
	local smoke = Instance.new("ParticleEmitter")
	smoke.Texture = "rbxasset://textures/particles/smoke_main.dds"
	smoke.Color = ColorSequence.new(Color3.fromRGB(205, 200, 190))
	smoke.Lifetime, smoke.Speed, smoke.Drag = NumberRange.new(0.6, 1.1), NumberRange.new(8, 22), 3
	smoke.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 2), NumberSequenceKeypoint.new(1, 7) })
	smoke.Transparency = NumberSequence.new(0.4, 1)
	smoke.SpreadAngle, smoke.EmissionDirection, smoke.Enabled = Vector2.new(70, 70), Enum.NormalId.Front, false
	smoke.Parent = puff
	puff.Parent = workspace
	flash:Emit(16)
	smoke:Emit(18)
	task.delay(0.12, function()
		light.Enabled = false
	end)
	Debris:AddItem(puff, 2)
	task.delay(0.8, function()
		if rig.chassis.Parent then
			Sfx.playLocal({ Sfx.RELOAD_RIFLE, 0.6, 0.9 }, rig.chassis.Position)
		end
	end)
	if session and model:GetAttribute("Driver") == player.Name then
		shake = 0.45
		local chassis = rig.chassis
		chassis.AssemblyAngularVelocity += rig.gun.CFrame.RightVector * 0.9 * SlowTime.all() -- rocks back, whichever way the gun points
		chassis.AssemblyLinearVelocity -= rig.gun.CFrame.LookVector * Vector3.new(4, 0, 4) * SlowTime.all()
	end
end)

local function silence(rig: Rig)
	for _, s in rig.loops or {} do
		s:Destroy()
	end
	rig.loops = nil
end

-- Per frame for every tank: wheels and tracks, the roof gun, the barrel coming back from its kick, and the
-- sounds: diesel idling into a drive roar, the track clatter by speed, the turret's whine while it turns,
-- a crunch when it stops dead.
RunService.RenderStepped:Connect(function(dt)
	local now = os.clock()
	for _, car in CollectionService:GetTagged("Car") do
		if not (car:IsA("Model") and car:GetAttribute("Tank") and car:IsDescendantOf(workspace)) then
			continue
		end
		local rig = rigOf(car)
		if not rig then
			continue
		end
		if car:GetAttribute("Wrecked") then
			silence(rig)
			rig.belts.rest()
			rigs[car] = nil
			continue
		end
		local chassis = rig.chassis
		local cf = chassis.CFrame
		local v = chassis.AssemblyLinearVelocity
		local forward = cf.LookVector:Dot(v)
		local wy = cf.UpVector:Dot(chassis.AssemblyAngularVelocity)
		rig.belts.roll(dt)
		local driven = (car:GetAttribute("Driver") or "") ~= ""
		if not (session and car:GetAttribute("Driver") == player.Name) then
			rig.aim = Vector2.new(stat(car, "AimYaw"), stat(car, "AimPitch"))
		end
		local _, yaw = (rig.yawM:GetAttribute("Base") :: CFrame):ToObjectSpace(rig.yawM.C0):ToEulerAnglesYXZ()
		local ease = 1 - math.exp(-14 * dt)
		rig.rcwsYaw.C0 = rig.rcwsYaw.C0:Lerp((rig.rcwsYaw:GetAttribute("Base") :: CFrame) * CFrame.Angles(0, rig.aim.X - yaw, 0), ease)
		rig.rcwsPitch.C0 = rig.rcwsPitch.C0:Lerp((rig.rcwsPitch:GetAttribute("Base") :: CFrame) * CFrame.Angles(math.clamp(rig.aim.Y, -0.05, 0.7), 0, 0), ease)
		if rig.kick > 0 then
			rig.kick = math.max(0, rig.kick - dt * 2.2)
			turned(rig.mount, CFrame.new(0, 0, rig.kick ^ 2 * KICK)) -- snaps back fast, eases home
		end
		if driven and not rig.loops then
			Sfx.playLocal({ Sfx.CAR_DOOR, 0.7, 0.8 }, chassis.Position)
			rig.loops = {
				Sfx.loop(chassis, Sfx.CAR_ENGINE_IDLE_LOOP, 0, 180),
				Sfx.loop(chassis, Sfx.CAR_ENGINE_DRIVE_LOOP, 0, 180),
				Sfx.loop(chassis, Sfx.HEAVY_GATE_SLIDE, 0, 160),
				Sfx.loop(chassis, Sfx.HEAVY_GATE_SLIDE, 0, 80),
			}
		elseif not driven and rig.loops then
			silence(rig)
			Sfx.playLocal({ Sfx.CAR_DOOR, 0.7, 0.8 }, chassis.Position)
		end
		local loops = rig.loops
		if loops then
			local t = math.clamp(math.max(math.abs(forward), math.abs(wy) * TRACK_HALF) / stat(car, "MaxSpeed"), 0, 1)
			loops[1].Volume, loops[1].PlaybackSpeed = 0.7 * (1 - t) + 0.2, 0.55
			loops[2].Volume, loops[2].PlaybackSpeed = 0.1 + 0.6 * t, 0.5 + 0.35 * t
			loops[3].Volume, loops[3].PlaybackSpeed = 0.7 * t, 0.9 + 0.5 * t
			local yawC0 = rig.yawM.C0
			local turning = rig.lastYaw and yawC0.LookVector:Dot(rig.lastYaw.LookVector) < 0.99999
			rig.lastYaw = yawC0
			loops[4].Volume = if turning then 0.35 else math.max(0, loops[4].Volume - dt * 2)
			loops[4].PlaybackSpeed = 2.2
		end
		if rig.speed - v.Magnitude > 12 and now > rig.crashAt then -- rammed into something
			rig.crashAt = now + 0.8
			Sfx.playLocal({ Sfx.CAR_CRASH, 0.6, 1 }, chassis.Position)
		end
		rig.speed = v.Magnitude
	end
end)
CollectionService:GetInstanceRemovedSignal("Car"):Connect(function(car)
	local rig = rigs[car :: Model]
	if rig then
		silence(rig)
		rigs[car :: Model] = nil
	end
end)

return Tank
