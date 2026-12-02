--!strict
-- Riding the bike or the scooter (server/Bike.luau). While the local player sits on one: W pedals (the rear wheel's
-- motor), S brakes and then backs up slowly, A/D turn the fork (a servo round the head tube) and lean
-- the bike round and into the turn (its Upright AlignOrientation), the cranks turn with the back wheel while
-- pedalling, the camera sits behind, Space gets off. The rider owns its physics while seated
-- (server/PoliceCar hands it over), so the constraint targets set here are the ones that count. On the
-- scooter ("Stand") the rider stands: the seat's sit animation is swapped for the idle one (the server
-- lifts the root and holds the hands on the grips).
-- Wheelie ("Wheelie", the bike and the scooter): holding Ctrl while rolling pulls the front up, letting go lets it drop; past
-- the balance point it tips back on its own, so it is held up by tapping Ctrl. Too far (WHEELIE_FLIP) and
-- the rider goes off the back, ragdolled. A meter beside it shows the angle and the sweet spot
-- (the Toolbox SETTINGS page turns it off: WheelieMeter).
-- Runs itself when required.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UIS = game:GetService("UserInputService")
local Settings = require(ReplicatedStorage:WaitForChild("SharedLive"):WaitForChild("Settings"))
local SlowTime = require(ReplicatedStorage:WaitForChild("SharedLive"):WaitForChild("SlowTime"))

local player = Players.LocalPlayer

-- Calibration knobs: try them in play.
local STEER = 32 -- degrees of fork at a standstill
local TURN_RATE = 2.4 -- rad/s: a full turn never yaws faster than this, whatever the speed (same feel slow and fast)
local STEER_RATE = 240 -- degrees/s the bars turn
local LEAN = math.rad(24) -- into a full turn at LEAN_SPEED and over
local LEAN_SPEED = 24 -- studs/s
local PUSH_TIME = 0.7 -- seconds the pedalling takes from 0 to full
local STEER_SPEED = 8 -- rad/s, the Steer servo's (server/Bike)
local COAST_TORQUE = 60 -- rolling drag with no pedal
local ENGINE_BRAKE = 500 -- the same with an engine (the motorcycle)
local BRAKE_TORQUE = 2500
local BACK_SPEED = 6 -- studs/s backing up on S
local ENGINE = 40 -- studs/s²: the motorcycle's ("Engine") push past what its small wheel puts down (~50 studs/s)
local GRIP = 9 -- per second: how fast a sideways slide is taken out (on the ground)
local TURN_TORQUE = 1e6 -- the Upright's pull while riding: it sets the heading, the wheels only roll
local AHEAD = 0.45 -- radians the steered heading may run ahead of the bike (against a wall: no wind-up)
local WHEELBASE = 3.68 -- studs between the hubs (a model's WheelBase attribute wins)
local GROUND_RAY = 3.5 -- studs under the frame box that still count as on the ground (GroundRay attribute wins)
local CRANK_RATIO = 0.45 -- crank turns per wheel turn
local DRIVE_SIGN = -1 -- hinge direction that rolls it along its LookVector (checked in play)
local STEER_SIGN = 1 -- fork direction that turns it right on D (checked in play)
local CAMERA_DIST = 14
local RIGHT_AFTER = 1.2 -- seconds on its side and still before it is stood back up
-- the wheelie, an upside-down pendulum on the back wheel (radians, per second squared)
local WHEELIE_LIFT = 4 -- Ctrl held: the pull up
local WHEELIE_DROP = 4.5 -- let go: the front's weight down
local WHEELIE_TIP = 3 -- times the angle: the further back, the slower it drops
local WHEELIE_DAMP = 3 -- per second
local WHEELIE_FLIP = math.rad(62) -- over this: off the back
local WHEELIE_SWEET = { math.rad(22), math.rad(45) } -- the meter's green band
local WHEELIE_SPEED = 3 -- studs/s forward to start one

local riding: RBXScriptConnection? = nil
local saved: { any }? = nil
local standing: AnimationTrack? = nil
local meter: BillboardGui? = nil
local release: (() -> ())? = nil -- off the bike: its motor let go (this client may still own it)

local function stop()
	if riding then
		riding:Disconnect()
		riding = nil
	end
	if release then
		release()
		release = nil
	end
	if standing then
		standing:Stop(0.2)
		standing = nil
	end
	if meter then
		meter:Destroy()
		meter = nil
	end
	if saved then
		player.CameraMode, player.CameraMinZoomDistance, player.CameraMaxZoomDistance = table.unpack(saved)
		saved = nil
	end
end

local function ride(bike: Model, seat: VehicleSeat)
	local chassis = bike:FindFirstChild("Chassis") :: BasePart
	local drive = bike:FindFirstChild("Drive", true) :: HingeConstraint
	local steer = bike:FindFirstChild("Steer", true) :: HingeConstraint
	local cranks = bike:FindFirstChild("Cranks", true) :: HingeConstraint? -- the bike's; the scooter has none
	local upright = chassis:FindFirstChild("Upright") :: AlignOrientation
	local rear = drive.Parent :: BasePart
	local maxW = seat.MaxSpeed / ((bike:GetAttribute("WheelRadius") :: number?) or 1.33)
	local wheelBase = (bike:GetAttribute("WheelBase") :: number?) or WHEELBASE
	local groundRay = (bike:GetAttribute("GroundRay") :: number?) or GROUND_RAY
	local char = player.Character :: Model
	local animator = char and char:FindFirstChild("Animator", true) :: Animator?
	local animate = char and char:FindFirstChild("Animate")
	local idle = animate and animate:FindFirstChild("idle")
	local stand = idle and idle:FindFirstChildOfClass("Animation")
	if bike:GetAttribute("Stand") and animator and stand then
		task.delay(0.1, function() -- after Animate has started the sit
			if riding and not standing then
				for _, t in animator:GetPlayingAnimationTracks() do
					t:Stop(0.15)
				end
				standing = animator:LoadAnimation(stand)
				local track = standing :: AnimationTrack
				track.Looped, track.Priority = true, Enum.AnimationPriority.Idle
				track:Play(0.15)
			end
		end)
	end
	release = function()
		drive.AngularVelocity, drive.MotorMaxTorque = 0, COAST_TORQUE
	end
	local ray = RaycastParams.new()
	ray.FilterDescendantsInstances = { bike, player.Character :: Model }
	local push, fork, tipped = 0, 0, 0
	local wheelie, wheelieVel = 0, 0
	local bar: Frame? = nil -- the meter's needle
	if bike:GetAttribute("Wheelie") then
		-- the meter: a bar beside the rider, green over the sweet spot, the needle at the angle
		local gui = Instance.new("BillboardGui")
		gui.Name, gui.Size, gui.StudsOffset, gui.AlwaysOnTop, gui.Enabled = "WheelieMeter", UDim2.fromOffset(18, 120), Vector3.new(2.5, 3, 0), true, false
		local back = Instance.new("Frame")
		back.Size, back.BackgroundColor3, back.BorderSizePixel, back.Parent = UDim2.fromScale(1, 1), Color3.fromRGB(15, 15, 20), 0, gui
		local stroke = Instance.new("UIStroke")
		stroke.Color, stroke.Thickness, stroke.Parent = Color3.new(1, 1, 1), 2, back
		local lo, hi = WHEELIE_SWEET[1] / WHEELIE_FLIP, WHEELIE_SWEET[2] / WHEELIE_FLIP
		local sweet = Instance.new("Frame")
		sweet.BackgroundColor3, sweet.BorderSizePixel = Color3.fromRGB(80, 220, 90), 0
		sweet.Position, sweet.Size, sweet.Parent = UDim2.fromScale(0, 1 - hi), UDim2.fromScale(1, hi - lo), back
		local needle = Instance.new("Frame")
		needle.AnchorPoint, needle.Size, needle.BackgroundColor3, needle.BorderSizePixel = Vector2.new(0.5, 0.5), UDim2.new(1.6, 0, 0, 6), Color3.fromRGB(255, 220, 40), 0
		needle.Position, needle.Parent = UDim2.fromScale(0.5, 1), back
		gui.Adornee, gui.Parent = chassis, player:WaitForChild("PlayerGui")
		meter, bar = gui, needle
	end
	-- the front came over too far: off the back, ragdolled (the server's "fall", as C)
	local function wipeOut()
		local hum = char and char:FindFirstChildOfClass("Humanoid")
		if not hum then
			return
		end
		hum.Sit = false
		local root = char:FindFirstChild("HumanoidRootPart") :: BasePart?
		task.delay(0.1, function() -- after the server has put them off beside it
			if root then
				root.AssemblyLinearVelocity = -chassis.CFrame.LookVector * 18 + Vector3.new(0, 14, 0)
			end
			if not char:GetAttribute("Ragdolled") then
				(ReplicatedStorage:WaitForChild("Remotes") :: any).Action:FireServer("fall")
			end
		end)
	end
	local heading = math.atan2(-chassis.CFrame.LookVector.X, -chassis.CFrame.LookVector.Z)
	-- stood on its wheels, facing the way it points, at rest
	local function standUp()
		local flat = chassis.CFrame.LookVector * Vector3.new(1, 0, 1)
		local at = chassis.Position + Vector3.new(0, 2, 0)
		bike:PivotTo(CFrame.lookAt(at, at + (if flat.Magnitude > 0.1 then flat else Vector3.zAxis)))
		chassis.AssemblyLinearVelocity, chassis.AssemblyAngularVelocity = Vector3.zero, Vector3.zero
		heading = math.atan2(-chassis.CFrame.LookVector.X, -chassis.CFrame.LookVector.Z)
	end
	upright.Enabled, upright.MaxTorque = true, TURN_TORQUE -- on even if it was let go (the server turns it on too)
	if chassis.CFrame.UpVector.Y < 0.9 then -- got on one lying down: up at once, not after RIGHT_AFTER
		standUp()
	end
	saved = { player.CameraMode, player.CameraMinZoomDistance, player.CameraMaxZoomDistance }
	player.CameraMode = Enum.CameraMode.Classic
	player.CameraMaxZoomDistance, player.CameraMinZoomDistance = CAMERA_DIST, CAMERA_DIST
	riding = RunService.Heartbeat:Connect(SlowTime.drive(bike, function(dt)
		if not (seat.Parent and chassis.Parent) then
			return
		end
		local cf = chassis.CFrame
		local v = chassis.AssemblyLinearVelocity
		local speed = v:Dot(cf.LookVector)
		local throttle, turn = seat.ThrottleFloat, seat.SteerFloat
		-- pedals: ease in; S brakes while rolling forward, then backs up
		push = if throttle > 0 then math.min(1, push + dt / PUSH_TIME) else 0
		if throttle > 0 then
			drive.AngularVelocity, drive.MotorMaxTorque = DRIVE_SIGN * push * maxW, seat.Torque
		elseif throttle < 0 and speed > 2 then
			drive.AngularVelocity, drive.MotorMaxTorque = 0, BRAKE_TORQUE
		elseif throttle < 0 then
			drive.AngularVelocity, drive.MotorMaxTorque = -DRIVE_SIGN * BACK_SPEED * maxW / seat.MaxSpeed, seat.Torque * 0.5
		else
			drive.AngularVelocity, drive.MotorMaxTorque = 0, if bike:GetAttribute("Engine") then ENGINE_BRAKE else COAST_TORQUE
		end
		local k = SlowTime.all()
		drive.AngularVelocity *= k
		drive.MotorMaxTorque *= k * k
		steer.AngularSpeed = STEER_SPEED * k
		-- bars: less lock the faster it goes, so a full turn yaws at TURN_RATE at most
		local lock = math.min(STEER, math.deg(math.atan(TURN_RATE * wheelBase / math.max(math.abs(speed), 0.1))))
		local want = turn * lock
		fork += math.clamp(want - fork, -STEER_RATE * dt, STEER_RATE * dt)
		steer.TargetAngle = STEER_SIGN * fork
		-- arcade steering: the heading turns as the fork points (yaw rate = speed * tan(fork) / wheelbase,
		-- fork + turns right), the Upright holds it there leaned into the turn; pitch follows the ground
		-- under it (in the air: wherever it is), never its own last pitch, which would freeze it
		local look = cf.LookVector
		local ground = if cf.UpVector.Y > 0.6 then workspace:Raycast(chassis.Position, -cf.UpVector * groundRay, ray) else nil
		local now = math.atan2(-look.X, -look.Z)
		heading -= speed * math.tan(math.rad(fork)) / wheelBase * dt
		heading = now + math.clamp((heading - now + math.pi) % (2 * math.pi) - math.pi, -AHEAD, AHEAD)
		local lean = math.clamp(fork / lock, -1, 1) * LEAN * math.clamp(math.abs(speed) / LEAN_SPEED, 0, 1)
		local along = if ground then look - ground.Normal * look:Dot(ground.Normal) else look
		local pitch = math.asin(math.clamp(along.Unit.Y, -1, 1))
		if bar then
			local held = UIS:IsKeyDown(Enum.KeyCode.LeftControl) and not UIS:GetFocusedTextBox()
				and (wheelie > 0 or (ground ~= nil and speed > WHEELIE_SPEED))
			wheelieVel += ((if held then WHEELIE_LIFT else -WHEELIE_DROP) + WHEELIE_TIP * wheelie) * dt
			wheelieVel *= 1 - math.min(1, WHEELIE_DAMP * dt)
			wheelie += wheelieVel * dt
			if wheelie <= 0 then
				wheelie, wheelieVel = 0, 0 -- both wheels down
			elseif wheelie > WHEELIE_FLIP then
				wheelie, wheelieVel = 0, 0
				wipeOut()
			end
			bar.Position = UDim2.fromScale(0.5, 1 - wheelie / WHEELIE_FLIP)
			bar.BackgroundColor3 = if wheelie > WHEELIE_SWEET[2] then Color3.fromRGB(235, 50, 40) else Color3.fromRGB(255, 220, 40)
			if meter then
				meter.Enabled = wheelie > 0 and Settings.get(player, "WheelieMeter")
			end
		end
		upright.CFrame = CFrame.Angles(0, heading, 0) * CFrame.Angles(pitch + wheelie, 0, 0) * CFrame.Angles(0, 0, -lean)
		-- cranks: turn with the back wheel while pedalling, freewheel otherwise
		if cranks then
			local spin = (rear.AssemblyAngularVelocity - chassis.AssemblyAngularVelocity):Dot(drive.Attachment0.WorldAxis)
			cranks.AngularVelocity = if push > 0 then spin * CRANK_RATIO * k else 0
		end
		-- grip: on the ground a bike rolls, it does not slide sideways
		if ground then
			local side = cf.RightVector:Dot(v)
			v -= cf.RightVector * side * math.min(1, GRIP * dt)
			if bike:GetAttribute("Engine") and throttle > 0 and speed < seat.MaxSpeed then
				v += look * math.min(ENGINE * push * dt, seat.MaxSpeed - speed)
			end
			chassis.AssemblyLinearVelocity = v
		end
		-- down and nearly still for a moment: stood back up
		tipped = if cf.UpVector.Y < 0.5 and v.Magnitude < 4 then tipped + dt else 0
		if tipped > RIGHT_AFTER then
			tipped = 0
			standUp()
		end
	end))
end

local function onSeat(part: BasePart?)
	stop()
	local bike = part and part:IsA("VehicleSeat") and part.Parent
	if bike and bike:IsA("Model") and bike:GetAttribute("Bike") and CollectionService:HasTag(bike, "Car") then
		ride(bike, part :: VehicleSeat)
	end
end

local function onCharacter(char: Model)
	stop()
	local hum = char:WaitForChild("Humanoid") :: Humanoid
	hum:GetPropertyChangedSignal("SeatPart"):Connect(function()
		onSeat(hum.SeatPart)
	end)
	onSeat(hum.SeatPart)
end

player.CharacterAdded:Connect(onCharacter)
if player.Character then
	task.spawn(onCharacter, player.Character)
end

return {}
