--!strict
-- The UFO (assets/ufo, uploaded as a group model; its install.luau leaves it in ServerStorage.UFO): a kind of
-- server/PoliceCar, so the spawning, the T prompt, the pilot's seat and network ownership come from there, and
-- client/UFOClient flies it with the two movers on the chassis (off here: with no pilot it falls). It bounces off
-- what it meets unhurt; only blasts take its "Hp", at 0 it blows up like the helicopter (server/Chopper).
-- Its laser shines straight down for as long as the pilot holds the button (attribute "Beam"): the dummies in it
-- go limp and are sucked up under its belly, where they hang and go along until it goes out. Then they fall.
--
-- Model space: the asset's own, ground at y 0, front toward -Z, 1 stud = 0.28 m.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")

local Chopper = require(script.Parent.Chopper)
local Map = require(script.Parent.Map)
local PoliceCar = require(script.Parent.PoliceCar)
local SlowMo = require(script.Parent.SlowMo)

local UFO = {}

local box, weld = PoliceCar.parts.box, PoliceCar.parts.weld

-- Calibration knobs.
local CHASSIS = { size = Vector3.new(16, 4.8, 16), y = 6 }
local HULL = { -- what else collides, round: radius, height, middle's y
	{ "Rim", 21.2, 2.2, 6.07 }, { "Disc", 15.4, 4.8, 5.8 }, { "Belly", 9.2, 3.4, 1.7 }, { "Dome", 7.6, 5, 12.1 },
}
local PILOT = Vector3.new(0, 10.1, 0.2)
local EMITTER = Vector3.new(0, 1.2, 0) -- the laser's, in the belly's middle (client/UFOClient the same)
local RANGE = 150 -- studs the laser reaches down
local R0, WIDEN = 7, 0.12 -- its radius at the top, and how much wider it gets a stud (client/UFOClient the same)
local HANG = 7 -- studs under the emitter the bodies hang
local RISE = 34 -- studs/s they go up at most
local GATHER = 18 -- studs/s they are drawn to its middle at most
local SWIRL = 7 -- studs/s they circle in it
local GRIP = 7 -- how quickly they take to that speed, a second
local SCAN = 0.1 -- seconds between looks at who is in it
local LIMP = 1.5 -- seconds a body stays down after it
local HP = 100
local TOUGH = 0.4 -- how much of a blast gets through

local remote = Instance.new("RemoteEvent")
remote.Name = "UfoControl"
remote.Parent = ReplicatedStorage

local K: any -- the server's helpers (start): dummies, knockDown, release, act
type Beam = { scanAt: number, caught: { [any]: { limpAt: number, torso: BasePart, parts: { BasePart } } } }
local beams: { [Model]: Beam } = {}

local function build(model: Model, _spec, origin: CFrame): (BasePart, VehicleSeat, Vector3, CFrame)
	local source = ServerStorage:FindFirstChild("UFO")
	assert(source, "ServerStorage.UFO is missing (assets/ufo/install.luau)")
	local chassis = box("Chassis", CHASSIS.size, origin * CFrame.new(0, CHASSIS.y, 0), model)
	chassis.CustomPhysicalProperties = PhysicalProperties.new(0.6, 0.6, 0)
	chassis.CollisionGroup = "CarBody"
	chassis.RootPriority = 10
	model.PrimaryPart = chassis
	for _, h in HULL do
		local p = box(h[1] :: string, Vector3.new(h[3] :: number, (h[2] :: number) * 2, (h[2] :: number) * 2),
			origin * CFrame.new(0, h[4] :: number, 0) * CFrame.Angles(0, 0, math.pi / 2), model)
		p.Shape = Enum.PartType.Cylinder
		p.Massless, p.CollisionGroup = true, "CarBody"
		weld(chassis, p)
	end
	for _, part in source:GetChildren() do
		if part:IsA("BasePart") then
			local mesh = part:Clone()
			mesh.CFrame = origin * part.CFrame
			mesh.Anchored, mesh.CollisionGroup = false, "CarBody"
			mesh.Parent = model
			weld(chassis, mesh)
		end
	end

	local at = Instance.new("Attachment")
	at.Name = "Mover"
	at.Parent = chassis
	local lift = Instance.new("LinearVelocity")
	lift.Name, lift.Attachment0, lift.Enabled, lift.MaxForce = "Lift", at, false, 0
	lift.Parent = chassis
	local upright = Instance.new("AlignOrientation")
	upright.Name, upright.Attachment0, upright.Enabled = "Upright", at, false
	upright.Mode, upright.MaxTorque, upright.Responsiveness = Enum.OrientationAlignmentMode.OneAttachment, 1e8, 10
	upright.Parent = chassis
	local smoke = Instance.new("Smoke") -- shot up: it trails smoke
	smoke.Color, smoke.Size, smoke.RiseVelocity, smoke.Opacity, smoke.Enabled = Color3.fromRGB(60, 60, 62), 3, 5, 0.15, false
	smoke.Parent = chassis

	local seat = Instance.new("VehicleSeat")
	seat.Name = "DriveSeat"
	seat.Size, seat.CFrame = Vector3.new(1.6, 0.4, 1.6), origin * CFrame.new(PILOT)
	seat.Transparency, seat.Massless, seat.CanCollide, seat.CollisionGroup = 1, true, false, "CarBody"
	seat.CanTouch, seat.HeadsUpDisplay = false, false
	seat.Parent = model
	weld(chassis, seat)

	model:SetAttribute("Ufo", true) -- client/UFOClient's, not client/Driving's
	model:SetAttribute("Hp", HP)
	model:SetAttribute("CrashAt", 1e9) -- it knocks nothing down by itself
	-- in from any side of it; out just past its rim, on the helipad's deck when it stands there
	return chassis, seat, Vector3.new(0, 4, 0), CFrame.new(-22.4, 3.2 - CHASSIS.y, 0)
end

PoliceCar.KINDS.UFO = {
	label = "UFO", action = "Fly", pad = "helipad", padOnly = true, fit = Vector3.new(32, 15, 32), reach = 30, build = build, eject = 45,
	preview = function(): Model -- a still copy for the Arsenal card, origin on the ground
		local source = ServerStorage:FindFirstChild("UFO")
		local m = if source then source:Clone() :: Model else Instance.new("Model")
		m.Name = "UFO"
		return m
	end,
} :: any

local function pilot(model: Model): Player?
	local name = model:GetAttribute("Driver")
	return if name and name ~= "" then Players:FindFirstChild(name :: string) :: Player? else nil
end

-- a blast that reaches the saucer
table.insert(Map.blasted, function(position: Vector3, radius: number, power: number)
	for _, car in CollectionService:GetTagged("Car") do
		local chassis = car:IsA("Model") and car:GetAttribute("Ufo") and car:IsDescendantOf(workspace) and car.PrimaryPart
		if chassis and not car:GetAttribute("Wrecked") then
			local at = chassis.CFrame:PointToObjectSpace(position)
			local flat = Vector3.new(at.X, 0, at.Z)
			local r, h = HULL[1][2] :: number, CHASSIS.size.Y / 2
			local near = (if flat.Magnitude > r then flat.Unit * r else flat) + Vector3.yAxis * math.clamp(at.Y, -h, h)
			if (at - near).Magnitude <= radius then
				Chopper.damage(car, power * radius / 9 * TOUGH)
			end
		end
	end
end)

-- The laser ------------------------------------------------------------------------------------------

remote.OnServerEvent:Connect(function(player, on)
	local char = player.Character
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	local seat = hum and hum.Health > 0 and hum.SeatPart
	local model = seat and seat:IsA("VehicleSeat") and seat.Parent :: Model?
	if not (model and model:GetAttribute("Ufo")) or model:GetAttribute("Wrecked") then
		return
	end
	if on == true and not beams[model] then
		beams[model] = { scanAt = 0, caught = {} }
		model:SetAttribute("Beam", true)
	elseif on == false and beams[model] then
		beams[model] = nil
		model:SetAttribute("Beam", nil)
	end
end)

local sight = RaycastParams.new()
sight.RespectCanCollide = true

-- who is in it now: in the cone, with nothing solid between them and the emitter
local function scan(model: Model, beam: Beam, from: Vector3, now: number)
	local who = pilot(model)
	sight.FilterDescendantsInstances = { model, workspace:FindFirstChild("Dummies") :: Instance, workspace:FindFirstChild("Gibs") :: Instance, who and who.Character :: any }
	for body, d in K.dummies do
		local torso = body:FindFirstChild("UpperTorso") :: BasePart?
		local off = torso and torso.Position - from
		local caught = beam.caught[d]
		local inside = false
		if torso and off and off.Y < 4 and off.Y > -RANGE and not (d.heldBy or torso.Anchored or body:GetAttribute("TutorialFor")) then
			local wide = R0 - off.Y * WIDEN + (if caught then 4 else 0)
			inside = (off * Vector3.new(1, 0, 1)).Magnitude < wide and (caught ~= nil or workspace:Raycast(from, off, sight) == nil)
		end
		if not (inside and torso) then
			beam.caught[d] = nil
			continue
		end
		if not caught then
			local parts = {}
			for _, p in body:GetChildren() do
				if p:IsA("BasePart") then
					table.insert(parts, p)
				end
			end
			caught = { limpAt = 0, torso = torso, parts = parts }
			beam.caught[d] = caught
		end
		if d.looseOwner then
			K.release(d, Vector3.zero) -- the server moves it: it has to own it
		end
		if d.state ~= "Dead" and now >= caught.limpAt then
			caught.limpAt = now + 1
			d.blame, d.blameAt, d.blameWeapon = who or false, os.clock(), "UFO" -- the fall is on the pilot
			K.knockDown(d, LIMP, "Knocked down")
		end
	end
end

RunService.Heartbeat:Connect(function(dt)
	local now = os.clock()
	for model, beam in beams do
		local chassis = model.PrimaryPart
		if not chassis or not model:IsDescendantOf(workspace) or model:GetAttribute("Wrecked") or not pilot(model) then
			beams[model] = nil
			model:SetAttribute("Beam", nil)
			continue
		end
		local from = chassis.CFrame:PointToWorldSpace(EMITTER - Vector3.yAxis * CHASSIS.y)
		if now >= beam.scanAt then
			beam.scanAt = now + SCAN
			scan(model, beam, from, now)
		end
		local along = chassis.AssemblyLinearVelocity / SlowMo.clock.all()
		local grip = 1 - math.exp(-GRIP * dt)
		for d, c in beam.caught do
			if not c.torso.Parent or d.heldBy then
				beam.caught[d] = nil
				continue
			end
			local to = from - Vector3.yAxis * HANG - c.torso.Position
			local side = to * Vector3.new(1, 0, 1)
			local k = SlowMo.of(d.model) -- (what a script adds to a body is slowed as it goes in: server/SlowMo)
			local want = side * math.min(2.2, GATHER / math.max(side.Magnitude, 0.1))
				+ Vector3.yAxis * math.clamp(to.Y * 2.5, -RISE, RISE) + along
			if side.Magnitude > 1 then
				want += Vector3.yAxis:Cross(side.Unit) * SWIRL * math.min(side.Magnitude / 6, 1)
			end
			local lift = Vector3.yAxis * workspace.Gravity * dt * k
			for _, p in c.parts do
				if p.Parent then
					local v = p.AssemblyLinearVelocity
					p.AssemblyLinearVelocity = v + (want * k - v) * grip + lift
				end
			end
		end
	end
end)

-- init.server's, once the dummies are there
function UFO.start(helpers: any)
	K = helpers
end

return UFO
