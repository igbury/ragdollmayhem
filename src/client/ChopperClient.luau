--!strict
-- Flying the helicopter (server/Chopper). While the local player sits at its controls: the rotor spools up,
-- then W/S fly forward and back, A/D turn, Space climbs, Left Shift goes down, with nothing held it hovers;
-- T gets out (Space does not). The mouse turns the sight freely, whichever way the nose points, the left button
-- (held) fires rockets at what it is on. Gamepad: the sticks, R2 / L2 up and down, A fires, B out; touch: buttons.
-- The pilot owns its physics (server/PoliceCar hands it over): a LinearVelocity and an AlignOrientation on the
-- chassis fly it. For every helicopter on every client: the rotors turn and are heard. Runs itself when required.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UIS = game:GetService("UserInputService")

local Sfx = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Sfx"))
local SlowTime = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("SlowTime"))

local VehicleBar = require(script.Parent:WaitForChild("VehicleBar"))
local remote = ReplicatedStorage:WaitForChild("ChopperControl") :: RemoteEvent

local player = Players.LocalPlayer
local Chopper = { flying = false } -- client init holds the mouse in the middle meanwhile

-- Calibration knobs: try them in play.
local SPOOL = 1.6 -- seconds the rotor takes to full speed (server/Chopper SPIN_UP)
local FORWARD, BACK = 75, 30 -- studs/s
local CLIMB, SINK = 32, 24
local ACCEL = 34 -- studs/s² along
local CLIMB_ACCEL = 50
local TURN, TURN_ACCEL = 1.5, 4 -- rad/s, rad/s²
local PITCH, ROLL = math.rad(16), math.rad(20) -- nose down at full speed, bank in a full turn at speed
local POWER = 2.5 -- the pull it has at most, in its own weights
local AHEAD = 20 -- studs/s the wanted speed may run ahead of the real one (blocked: no wind-up)
local CEILING = 330 -- studs over the ground plane it climbs to
local LAND_RAY = 5.6 -- studs under the cabin's middle that count as landed (the skids are 4.5 down)
local CAMERA_DIST = 36
local CAMERA_UP = 15 -- studs the view is raised by: the helicopter stays under the sight
local AIM_RANGE = 800
local RELOAD = 0.7 -- seconds between rockets (server/Chopper the same)
local SIGHT = 64 -- pixels
local GREEN = Color3.fromRGB(50, 230, 100)

local session: (() -> ())? = nil -- stops the flight

-- the sight: four corners and a cross, the same every way round (whole even pixels); it dims while the next
-- rocket loads
local function sight(gui: ScreenGui): Frame
	local frame = Instance.new("Frame")
	frame.Name = "Sight"
	frame.AnchorPoint, frame.Position = Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.5)
	frame.Size = UDim2.fromOffset(SIGHT, SIGHT)
	frame.BackgroundTransparency = 1
	local function line(x: number, y: number, long: number)
		for _, size in { UDim2.fromOffset(long, 2), UDim2.fromOffset(2, long) } do
			local l = Instance.new("Frame")
			l.AnchorPoint, l.Position, l.Size = Vector2.new(x, y), UDim2.fromScale(x, y), size
			l.BackgroundColor3, l.BorderSizePixel = GREEN, 0
			l.Parent = frame
		end
	end
	for _, x in { 0, 1 } do
		for _, y in { 0, 1 } do
			line(x, y, SIGHT / 4)
		end
	end
	line(0.5, 0.5, SIGHT / 4)
	frame.Parent = gui
	return frame
end

local function hud(getOut: () -> ()): (ScreenGui, (number) -> (), { [string]: boolean })
	local held = {}
	local gui = Instance.new("ScreenGui")
	gui.Name, gui.IgnoreGuiInset, gui.ResetOnSpawn = "ChopperHud", true, false
	local fill = VehicleBar.new(gui)
	if UIS.TouchEnabled then
		for i, b in { { "UP", "up" }, { "DOWN", "down" }, { "EXIT", "" }, { "FIRE", "fire" } } do
			local button = Instance.new("TextButton")
			button.AnchorPoint, button.Size = Vector2.new(1, 1), UDim2.fromOffset(84, 84)
			button.Position = UDim2.new(1, if i >= 3 then -130 else -30, 1, if i == 1 or i == 4 then -130 else -30)
			button.BackgroundColor3 = if i >= 3 then Color3.fromRGB(220, 60, 40) else Color3.fromRGB(40, 110, 220)
			button.Font, button.Text, button.TextSize, button.TextColor3 = Enum.Font.FredokaOne, b[1], 24, Color3.new(1, 1, 1)
			Instance.new("UICorner", button).CornerRadius = UDim.new(1, 0)
			Instance.new("UIStroke", button).Thickness = 3
			button.Parent = gui
			if i == 3 then
				button.Activated:Connect(getOut)
			else
				button.InputBegan:Connect(function()
					held[b[2]] = true
				end)
				button.InputEnded:Connect(function()
					held[b[2]] = false
				end)
			end
		end
	else
		local keys = Instance.new("TextLabel")
		keys.BackgroundTransparency, keys.Font, keys.TextSize = 1, Enum.Font.FredokaOne, 20
		keys.Text, keys.TextColor3 = "SPACE  UP     SHIFT  DOWN     LMB  ROCKETS     T  GET OUT", Color3.new(1, 1, 1)
		keys.AnchorPoint, keys.Position, keys.Size = Vector2.new(0.5, 1), UDim2.new(0.5, 0, 1, -134), UDim2.fromOffset(600, 24)
		Instance.new("UIStroke", keys).Thickness = 2
		keys.Parent = gui
	end
	gui.Parent = player:WaitForChild("PlayerGui")
	return gui, fill, held
end

local function step(now: number, want: number, rate: number): number
	return now + math.clamp(want - now, -rate, rate)
end

local function fly(model: Model, seat: VehicleSeat, humanoid: Humanoid)
	local chassis = model:WaitForChild("Chassis") :: BasePart
	local lift = chassis:WaitForChild("Lift") :: LinearVelocity
	local upright = chassis:WaitForChild("Upright") :: AlignOrientation
	local saved = { player.CameraMode, player.CameraMinZoomDistance, player.CameraMaxZoomDistance }
	player.CameraMode = Enum.CameraMode.Classic
	player.CameraMaxZoomDistance, player.CameraMinZoomDistance = CAMERA_DIST, CAMERA_DIST
	humanoid:SetStateEnabled(Enum.HumanoidStateType.Jumping, false) -- Space climbs, it does not get out
	local function getOut()
		humanoid.Sit = false
	end
	local gui, fill, held = hud(getOut)
	local cross = sight(gui)
	local firedAt = -RELOAD
	local ray = RaycastParams.new()
	ray.FilterDescendantsInstances = { model, player.Character :: Model }
	local since = os.clock()
	local look = chassis.CFrame.LookVector
	local heading = math.atan2(-look.X, -look.Z)
	local along, climb, turn = 0, 0, 0
	local conns = {}
	Chopper.flying = true
	-- what the camera orbits: on the seat itself Roblox's vehicle camera would pull the sight back behind the tail
	local camera = workspace.CurrentCamera
	local focus = Instance.new("Part")
	focus.Name = "ChopperCameraFocus"
	focus.Anchored, focus.CanCollide, focus.CanQuery, focus.CanTouch, focus.Transparency = true, false, false, false, 1
	focus.Size = Vector3.one * 0.2
	focus.Parent = workspace
	RunService:BindToRenderStep("ChopperFocus", Enum.RenderPriority.Camera.Value - 2, function()
		focus.Position = chassis.Position
	end)
	local function subject() -- (not in a render step: the vehicle camera, still the current one there, asserts)
		if camera.CameraSubject ~= focus and camera.CameraType ~= Enum.CameraType.Scriptable then
			camera.CameraSubject = focus
		end
	end
	table.insert(conns, camera:GetPropertyChangedSignal("CameraSubject"):Connect(subject))
	table.insert(conns, camera:GetPropertyChangedSignal("CameraType"):Connect(subject))
	focus.Position = chassis.Position
	subject()
	local ahead = (look * Vector3.new(1, 0, 1)).Unit * CAMERA_DIST
	camera.CFrame = CFrame.lookAt(chassis.Position - ahead + Vector3.new(0, 8, 0), chassis.Position) -- along the nose to begin with
	-- After the camera (and client init's MoveCamera): raised, as far as nothing is in the way. A shift alone
	-- does not turn the view, so the default camera does not build on it.
	RunService:BindToRenderStep("ChopperSight", Enum.RenderPriority.Camera.Value + 2, function()
		if camera.CameraType == Enum.CameraType.Scriptable then
			return
		end
		local up = camera.CFrame.UpVector
		local roof = workspace:Raycast(camera.CFrame.Position, up * (CAMERA_UP + 1), ray)
		camera.CFrame += up * (if roof then math.max(roof.Distance - 1, 0) else CAMERA_UP)
	end)
	-- what the sight is on: from level with the helicopter on, so nothing behind it counts
	local function target(): Vector3
		local cf = camera.CFrame
		local from = cf.Position + cf.LookVector * math.max((chassis.Position - cf.Position):Dot(cf.LookVector), 0)
		local hit = workspace:Raycast(from, cf.LookVector * AIM_RANGE, ray)
		return if hit then hit.Position else from + cf.LookVector * AIM_RANGE
	end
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
		for _, l in cross:GetChildren() do
			(l :: Frame).BackgroundTransparency = if os.clock() - firedAt < RELOAD then 0.35 else 0
		end
		-- (a click with the mouse let go is for a menu)
		local trigger = held.fire
			or (UIS.MouseBehavior == Enum.MouseBehavior.LockCenter and UIS:IsMouseButtonPressed(Enum.UserInputType.MouseButton1))
		if trigger and os.clock() - firedAt >= RELOAD and not model:GetAttribute("Wrecked") then
			firedAt = os.clock()
			remote:FireServer(target())
		end
		local flying = seat.Parent ~= nil and not model:GetAttribute("Wrecked") and os.clock() - since > SPOOL
		lift.Enabled, upright.Enabled = flying, flying
		if not flying then
			return
		end
		local keys = UIS:GetFocusedTextBox() == nil
		local up = (keys and UIS:IsKeyDown(Enum.KeyCode.Space)) or UIS:IsGamepadButtonDown(Enum.UserInputType.Gamepad1, Enum.KeyCode.ButtonR2) or held.up
		local down = (keys and UIS:IsKeyDown(Enum.KeyCode.LeftShift)) or UIS:IsGamepadButtonDown(Enum.UserInputType.Gamepad1, Enum.KeyCode.ButtonL2) or held.down
		local cf, v = chassis.CFrame, chassis.AssemblyLinearVelocity
		local ground = workspace:Raycast(chassis.Position, Vector3.new(0, -LAND_RAY, 0), ray)
		local landed = ground ~= nil and not up
		local throttle = if landed then 0 else seat.ThrottleFloat
		turn = step(turn, if landed then 0 else -seat.SteerFloat * TURN, TURN_ACCEL * dt)
		-- the heading may not run away from the nose (the tail against a wall)
		local now = math.atan2(-cf.LookVector.X, -cf.LookVector.Z)
		local off = (heading + turn * dt - now + math.pi) % (2 * math.pi) - math.pi
		heading = now + math.clamp(off, -0.5, 0.5)
		local dir = Vector3.new(-math.sin(heading), 0, -math.cos(heading))
		local speed = dir:Dot(v)
		along = math.clamp(step(along, throttle * (if throttle > 0 then FORWARD else BACK), ACCEL * dt), speed - AHEAD, speed + AHEAD)
		climb = step(climb, (if up then CLIMB else 0) - (if down then SINK else 0), CLIMB_ACCEL * dt)
		climb = math.min(climb, math.max(CEILING - chassis.Position.Y, 0))
		if ground and climb < 0 then
			climb = math.max(climb, -8) -- the last studs down gently
		end
		local k = SlowTime.all()
		lift.MaxForce = chassis.AssemblyMass * workspace.Gravity * POWER * k * k
		lift.VectorVelocity = (dir * along + Vector3.yAxis * climb) * k
		local lean = if landed then 0 else along / FORWARD
		upright.CFrame = CFrame.Angles(0, heading, 0) * CFrame.Angles(-PITCH * lean, 0, turn / TURN * ROLL * math.min(math.abs(lean) + 0.25, 1))
	end)))
	session = function()
		for _, c in conns do
			c:Disconnect()
		end
		RunService:UnbindFromRenderStep("ChopperFocus")
		RunService:UnbindFromRenderStep("ChopperSight")
		focus:Destroy()
		camera.CameraSubject = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
		Chopper.flying = false
		lift.Enabled, upright.Enabled = false, false -- this client may still own it: it falls like on the server
		gui:Destroy()
		humanoid:SetStateEnabled(Enum.HumanoidStateType.Jumping, true)
		player.CameraMode, player.CameraMinZoomDistance, player.CameraMaxZoomDistance = saved[1], saved[2], saved[3]
	end
end

local hidden: ProximityPrompt? = nil -- the passengers' prompt, while we are on board
local function onSeat(humanoid: Humanoid?)
	if session then
		session()
		session = nil
	end
	if hidden then
		local from = hidden:FindFirstAncestorOfClass("Model") -- nil: the helicopter is gone
		hidden.Enabled = from ~= nil and not from:GetAttribute("Wrecked")
		hidden = nil
	end
	local part = humanoid and humanoid.SeatPart
	local model = part and part.Parent
	if not (humanoid and model and model:IsA("Model") and model:GetAttribute("Chopper")) then
		return
	end
	local door = model:FindFirstChild("PassengerDoor", true)
	hidden = door and door:FindFirstChildOfClass("ProximityPrompt")
	if hidden then
		hidden.Enabled = false
	end
	if part and part:IsA("VehicleSeat") then
		fly(model, part :: VehicleSeat, humanoid)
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

-- every helicopter: the rotors, spooling up and running down with the pilot
type Rotor = { power: number, angle: number, spins: { Weld }, sound: Sound? }
local rotors: { [Model]: Rotor } = setmetatable({} :: any, { __mode = "k" })
RunService.RenderStepped:Connect(function(dt)
	for _, car in CollectionService:GetTagged("Car") do
		local chassis = car:IsA("Model") and car:GetAttribute("Chopper") and car:FindFirstChild("Chassis") :: BasePart?
		if not chassis then
			continue
		end
		local r = rotors[car :: Model]
		if not r then
			r = { power = 0, angle = 0, spins = {} }
			for _, d in car:GetDescendants() do -- (atomic streaming: all of it is here at once)
				if d:IsA("Weld") and d.Name == "Spin" then
					table.insert(r.spins, d)
				end
			end
			rotors[car :: Model] = r
		end
		local on = (car:GetAttribute("Driver") or "") ~= "" and not car:GetAttribute("Wrecked")
		r.power = math.clamp(r.power + (if on then dt / SPOOL else -dt / (SPOOL * 2)), 0, 1)
		if car:GetAttribute("Wrecked") then
			r.power = 0
		end
		if r.power <= 0 then
			if r.sound then
				r.sound:Destroy()
				r.sound = nil
			end
			continue
		end
		r.angle += r.power * 22 * dt * SlowTime.all() -- rad/s: slow enough that the five blades do not seem to stand still
		for _, w in r.spins do
			local base = w:GetAttribute("Base") :: CFrame
			local main = w.Parent and w.Parent.Name == "Heli_MainRotor"
			w.C0 = base * (if main then CFrame.Angles(0, r.angle, 0) else CFrame.Angles(r.angle * 1.7, 0, 0))
		end
		local sound = r.sound or Sfx.loop(chassis, Sfx.HELICOPTER_ROTOR_LOOP, 0, 400)
		r.sound = sound
		sound.Volume, sound.PlaybackSpeed = 0.6 * r.power, 0.5 + 0.5 * r.power
	end
end)

return Chopper
