--!strict
-- Flying the helicopter (server/Chopper). While the local player sits at its controls: the rotor spools up,
-- then W/S fly forward and back, A/D turn, Space climbs, Left Shift goes down, with nothing held it hovers;
-- T gets out (Space does not). The mouse turns the sight freely, whichever way the nose points, the left button
-- (held) fires rockets at what it is on. Gamepad: the sticks, R2 / L2 up and down, A fires, B out; touch: buttons.
-- The pilot owns its physics (server/PoliceCar hands it over): a LinearVelocity and an AlignOrientation on the
-- chassis fly it. For every helicopter on every client: the rotors turn and are heard. Runs itself when required.
-- The attack helicopter flies the same way; what it fires is client/AttackHeli. So does the fighter jet (client/Jet),
-- faster and banking harder, and W/S move its throttle, which stays where it was left: S down to 0 and it hovers.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UIS = game:GetService("UserInputService")

local Sfx = require(ReplicatedStorage:WaitForChild("SharedLive"):WaitForChild("Sfx"))
local SlowTime = require(ReplicatedStorage:WaitForChild("SharedLive"):WaitForChild("SlowTime"))

local AttackHeli = require(script.Parent:WaitForChild("AttackHeli"))
local Jet = require(script.Parent:WaitForChild("Jet"))
local VehicleSight = require(script.Parent:WaitForChild("VehicleSight"))
local remote = ReplicatedStorage:WaitForChild("ChopperControl") :: RemoteEvent

local player = Players.LocalPlayer
local Chopper = { flying = false } -- client init holds the mouse in the middle meanwhile

-- Calibration knobs: try them in play.
local SPOOL = 1.6 -- seconds the rotor takes to full speed (server/Chopper SPIN_UP)
local KINDS = { -- forward: studs/s; land: studs under the cabin's middle that count as landed (the skids are 4.5 down, the wheels 6.2)
	-- dist, up: the camera's distance, and the studs the view is raised by (the helicopter stays under the sight)
	Chopper = { forward = 75, land = 5.6, dist = 36, up = 15 },
	AttackHeli = { forward = 95, land = 7.4, dist = 62, up = 21 },
	-- the jet's own: jet (a throttle), accel, climb/sink, turn (rad/s), roll (bank in a full turn), ceiling; hold: hovers while spooling;
	-- range: studs from the arena's middle past which it turns back by itself (the maps lie within ~900)
	Jet = { forward = 240, land = 7.6 * Jet.KIT.arms.SCALE, dist = 100 * Jet.KIT.arms.SCALE, up = 30 * Jet.KIT.arms.SCALE, jet = true, accel = 70, climb = 80, sink = 70, turn = 1.1, roll = math.rad(65), ceiling = 600, hold = true, range = 1300 },
}
-- what each armed one fires (client/AttackHeli.arm), its hint and touch buttons
local ARMED = {
	AttackHeli = { hint = AttackHeli.HINT, buttons = AttackHeli.BUTTONS },
	Jet = { hint = Jet.HINT, buttons = Jet.BUTTONS, kit = Jet.KIT },
}
local BACK = 30 -- studs/s
local CLIMB, SINK = 32, 24
local ACCEL = 34 -- studs/s² along
local CLIMB_ACCEL = 50
local TURN, TURN_ACCEL = 1.5, 4 -- rad/s, rad/s²
local PITCH, ROLL = math.rad(16), math.rad(20) -- nose down at full speed, bank in a full turn at speed
local POWER = 2.5 -- the pull it has at most, in its own weights
local AHEAD = 20 -- studs/s the wanted speed may run ahead of the real one (blocked: no wind-up)
local CEILING = 330 -- studs over the ground plane it climbs to
local RELOAD = 0.7 -- seconds between rockets (server/Chopper the same)
local session: (() -> ())? = nil -- stops the flight

local function step(now: number, want: number, rate: number): number
	return now + math.clamp(want - now, -rate, rate)
end

local function fly(model: Model, seat: VehicleSeat, humanoid: Humanoid)
	local chassis = model:WaitForChild("Chassis") :: BasePart
	local lift = chassis:WaitForChild("Lift") :: LinearVelocity
	local upright = chassis:WaitForChild("Upright") :: AlignOrientation
	humanoid:SetStateEnabled(Enum.HumanoidStateType.Jumping, false) -- Space climbs, it does not get out
	local function getOut()
		humanoid.Sit = false
	end
	local kind = KINDS[model.Name]
	local attack = ARMED[model.Name]
	local gui, fill, held = VehicleSight.hud(if attack then attack.hint else "SPACE  UP     SHIFT  DOWN     LMB  ROCKETS     T  GET OUT",
		if attack then attack.buttons else { { "UP", "up", 1, 2 }, { "DOWN", "down", 1, 1 }, { "EXIT", "", 2, 1 }, { "FIRE", "fire", 2, 2 } }, getOut)
	local dim = VehicleSight.new(gui)
	local firedAt = -RELOAD
	local ray = RaycastParams.new()
	ray.FilterDescendantsInstances = { model, player.Character :: Model }
	local since = os.clock()
	local look = chassis.CFrame.LookVector
	local heading = math.atan2(-look.X, -look.Z)
	local along, climb, turn, lever = 0, 0, 0, 0 -- lever: the jet's throttle, 0..1
	local conns = {}
	Chopper.flying = true
	local target, endCamera = VehicleSight.camera(chassis, ray, kind.dist, kind.up)
	local arms, disarm
	if attack then
		arms, disarm = AttackHeli.arm(model, gui, ray, held, attack.kit)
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
		-- (a click with the mouse let go is for a menu)
		local trigger = held.fire
			or (UIS.MouseBehavior == Enum.MouseBehavior.LockCenter and UIS:IsMouseButtonPressed(Enum.UserInputType.MouseButton1))
		if model:GetAttribute("Wrecked") then
			-- nothing to fire
		elseif arms then
			dim(not arms(trigger, target()))
		else
			if trigger and os.clock() - firedAt >= RELOAD then
				firedAt = os.clock()
				remote:FireServer(target())
			end
			dim(os.clock() - firedAt < RELOAD)
		end
		local flying = seat.Parent ~= nil and not model:GetAttribute("Wrecked") and os.clock() - since > SPOOL
		local hold = not flying and kind.hold and seat.Parent ~= nil and not model:GetAttribute("Wrecked") -- (spooling up where it hovered)
		lift.Enabled, upright.Enabled = flying or hold, flying or hold
		if hold then
			lift.MaxForce, lift.VectorVelocity = chassis.AssemblyMass * workspace.Gravity * POWER, Vector3.zero
		end
		if not flying then
			return
		end
		local keys = UIS:GetFocusedTextBox() == nil
		local up = (keys and UIS:IsKeyDown(Enum.KeyCode.Space)) or UIS:IsGamepadButtonDown(Enum.UserInputType.Gamepad1, Enum.KeyCode.ButtonR2) or held.up
		local down = (keys and UIS:IsKeyDown(Enum.KeyCode.LeftShift)) or UIS:IsGamepadButtonDown(Enum.UserInputType.Gamepad1, Enum.KeyCode.ButtonL2) or held.down
		local cf, v = chassis.CFrame, chassis.AssemblyLinearVelocity
		local ground = workspace:Raycast(chassis.Position, Vector3.new(0, -kind.land, 0), ray)
		local landed = ground ~= nil and not up
		local throttle = if landed then 0 else seat.ThrottleFloat
		local turnRate = kind.turn or TURN
		local steer = -seat.SteerFloat
		local flat = chassis.Position * Vector3.new(1, 0, 1)
		if kind.range and flat.Magnitude > kind.range then -- too far out: back toward the middle
			local back = (math.atan2(flat.X, flat.Z) - math.atan2(-cf.LookVector.X, -cf.LookVector.Z) + math.pi) % (2 * math.pi) - math.pi
			steer = math.clamp(back * 2, -1, 1)
		end
		turn = step(turn, if landed then 0 else steer * turnRate, TURN_ACCEL * dt)
		-- the heading may not run away from the nose (the tail against a wall)
		local now = math.atan2(-cf.LookVector.X, -cf.LookVector.Z)
		local off = (heading + turn * dt - now + math.pi) % (2 * math.pi) - math.pi
		heading = now + math.clamp(off, -0.5, 0.5)
		local dir = Vector3.new(-math.sin(heading), 0, -math.cos(heading))
		local speed = dir:Dot(v)
		local accel = kind.accel or ACCEL
		if kind.jet then
			lever = if landed then math.min(lever, 0) else math.clamp(lever + throttle * dt * 0.6, 0, 1)
			along = math.clamp(step(along, lever * kind.forward, accel * dt), speed - AHEAD * 2, speed + AHEAD * 2)
		else
			along = math.clamp(step(along, throttle * (if throttle > 0 then kind.forward else BACK), accel * dt), speed - AHEAD, speed + AHEAD)
		end
		climb = step(climb, (if up then kind.climb or CLIMB else 0) - (if down then kind.sink or SINK else 0), CLIMB_ACCEL * dt)
		climb = math.min(climb, math.max((kind.ceiling or CEILING) - chassis.Position.Y, 0))
		if ground and climb < 0 then
			climb = math.max(climb, -8) -- the last studs down gently
		end
		local k = SlowTime.all()
		lift.MaxForce = chassis.AssemblyMass * workspace.Gravity * POWER * k * k
		lift.VectorVelocity = (dir * along + Vector3.yAxis * climb) * k
		local lean = if landed then 0 else along / kind.forward
		local pitch = if kind.jet then math.atan2(climb, math.max(along, 60)) else -PITCH * lean -- the jet: the nose where it goes
		upright.CFrame = CFrame.Angles(0, heading, 0) * CFrame.Angles(pitch, 0, turn / turnRate * (kind.roll or ROLL) * math.min(math.abs(lean) + 0.25, 1))
	end)))
	session = function()
		for _, c in conns do
			c:Disconnect()
		end
		endCamera()
		if disarm then
			disarm()
		end
		Chopper.flying = false
		lift.Enabled, upright.Enabled = false, false -- this client may still own it: it falls like on the server
		gui:Destroy()
		humanoid:SetStateEnabled(Enum.HumanoidStateType.Jumping, true)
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
		local sound = r.sound or Sfx.loop(chassis, if car.Name == "Jet" then Sfx.JET_ENGINE_LOOP else Sfx.HELICOPTER_ROTOR_LOOP, 0, 400)
		r.sound = sound
		sound.Volume, sound.PlaybackSpeed = 0.6 * r.power, 0.5 + 0.5 * r.power
	end
end)

return Chopper
