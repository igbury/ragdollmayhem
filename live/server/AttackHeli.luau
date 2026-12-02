--!strict
-- The attack helicopter (assets/attack_heli, uploaded as a group model; its install.luau leaves it in
-- ServerStorage.AttackHeli): a kind of server/Chopper, so it flies, rams, cuts and wrecks like the other one; here
-- it gets its shape and its weapons. Where the pilot's sight is on comes over AttackHeliControl: "aim" (the gun and
-- the nose's sight turn there on every client: the attribute AimAt), "gun" (a shell out of the chin gun, as far as
-- it turns), "rocket" (a salvo out of the two pods) and "missile" (the next one off the racks, after what the pilot
-- locked on; a new one hangs there a while later). The numbers: shared/AttackHeli.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local Arms = require(ReplicatedStorage.SharedLive.AttackHeli)
local Sfx = require(ReplicatedStorage.SharedLive.Sfx)
local Chopper = require(script.Parent.Chopper)

local AttackHeli = {}

-- set by init.server: a shell from a point in a direction, what it passes through; where it landed
AttackHeli.shell = nil :: ((Player, Vector3, Vector3, { Instance }) -> Vector3)?

local remote = Instance.new("RemoteEvent")
remote.Name = "AttackHeliControl"
remote.Parent = ReplicatedStorage

local UNDER, CYLINDER = Arms.UNDER, Enum.PartType.Cylinder

Chopper.kind("AttackHeli", { label = "Attack Helicopter", fit = Vector3.new(14, 12, 42), reach = 16 }, { -- (its wheels are on the helipad, the nose and the tail over its net)
	source = function(): Model?
		return ServerStorage:FindFirstChild("AttackHeli") :: Model?
	end,
	chassis = Arms.CHASSIS,
	solid = {
		{ "Boom", Vector3.new(3, 3.4, 24), Vector3.new(0, 6.1, 24.5) + UNDER },
		{ "Nose", Vector3.new(3.6, 3.8, 7), Vector3.new(0, 5.1, -14.5) + UNDER },
		{ "Deck", Vector3.new(9, 3, 14), Vector3.new(0, 9.4, 4.5) + UNDER },
		{ "Wings", Vector3.new(18.4, 4.2, 6), Vector3.new(0, 4.6, 2) + UNDER },
		{ "Fin", Vector3.new(1, 8, 5), Vector3.new(0, 10.6, 33.5) + UNDER },
		{ "Wheel", Vector3.new(1, 2.57, 2.57), Vector3.new(-3.86, 1.285, -4.1) + UNDER, CYLINDER, 1.2 },
		{ "Wheel", Vector3.new(1, 2.57, 2.57), Vector3.new(3.86, 1.285, -4.1) + UNDER, CYLINDER, 1.2 },
		{ "Wheel", Vector3.new(0.8, 1.57, 1.57), Vector3.new(0, 0.785, 35) + UNDER, CYLINDER, 1.2 },
	},
	hub = Vector3.new(0, 12.857, 0) + UNDER, tailHub = Vector3.new(-2.143, 12, 33.286) + UNDER, blades = 26, -- assets/attack_heli/pivots.json
	pilot = Vector3.new(0, 6.2, -4) + UNDER, passengers = { Vector3.new(0, 5.1, -8.64) + UNDER },
	door = Vector3.new(-3.6, 5, -5) + UNDER, out = 7.5, ram = { 12, 7 }, armor = 0.5,
	join = function(chassis: BasePart, mesh: BasePart, origin: CFrame): boolean
		local joint = if mesh.Name == "Heli_ChinGun" then "Gun" elseif mesh.Name == "Heli_NoseTADS" then "Tads" else nil
		if joint then -- turned by every client (client/AttackHeli)
			Chopper.joint(joint, chassis, mesh, origin * CFrame.new(if joint == "Gun" then Arms.GUN else Arms.TADS))
		end
		return joint ~= nil
	end,
})

type State = { gun: number, rocket: number, missile: number, target: Vector3 }
local states: { [Model]: State } = setmetatable({} :: any, { __mode = "k" })

local function salvo(player: Player, model: Model, s: State, through: { Instance })
	for i = 1, Arms.SALVO do
		local chassis, char = model.PrimaryPart, player.Character
		if not (chassis and char) or model:GetAttribute("Wrecked") then
			return
		end
		local from = (chassis.CFrame * CFrame.new(Arms.POD * Vector3.new(if i % 2 == 1 then -1 else 1, 1, 1) - Arms.CHASSIS.at)).Position
		local to = s.target - from -- where the sight is by now
		if to.Magnitude > 1 then
			task.spawn(Chopper.rocket :: any, char, from, (to.Unit + Random.new():NextUnitVector() * 0.015).Unit, through)
		end
		task.wait(Arms.SALVO_GAP)
	end
end

local function missile(player: Player, model: Model, s: State, through: { Instance }, lock: unknown): boolean
	for i = 1, Arms.MISSILES do
		local rail = model:FindFirstChild("Missile" .. i) :: BasePart?
		if not rail or rail.Transparency > 0 then
			continue
		end
		local function hang(on: boolean)
			rail.Transparency = if on then 0 else 1
			model:SetAttribute("Missiles", ((model:GetAttribute("Missiles") :: number?) or Arms.MISSILES) + (if on then 1 else -1))
		end
		hang(false)
		task.delay(Arms.MISSILE_BACK, function()
			if rail.Parent and not model:GetAttribute("Wrecked") then
				hang(true)
			end
		end)
		local seek = if typeof(lock) == "Instance" and lock:IsA("BasePart") and lock:IsDescendantOf(workspace) and not lock:IsDescendantOf(model)
			and (lock.Position - rail.Position).Magnitude < Arms.AIM_RANGE then lock else nil
		local look = (model.PrimaryPart :: BasePart).CFrame.LookVector
		local to = s.target - rail.Position
		task.spawn(Chopper.rocket :: any, player.Character, rail.Position, if seek or to.Magnitude < 1 then look else to.Unit, through, seek)
		return true
	end
	return false
end

remote.OnServerEvent:Connect(function(player, what, target, lock)
	local model, through = Chopper.flown(player, "AttackHeli")
	local chassis = model and model.PrimaryPart
	if not (model and chassis) or typeof(target) ~= "Vector3" or not ((target - chassis.Position).Magnitude < Arms.AIM_RANGE) then -- (NaN neither)
		return
	end
	local s = states[model]
	if not s then
		s = { gun = 0, rocket = 0, missile = 0, target = target }
		states[model] = s
	end
	s.target = target
	model:SetAttribute("AimAt", target)
	local now = os.clock()
	if what == "gun" and now - s.gun > Arms.SHELL_EVERY - 0.04 and AttackHeli.shell then
		local yaw, pitch, on = Arms.aim(chassis.CFrame:PointToObjectSpace(target))
		local from = Arms.muzzle(chassis.CFrame, yaw, pitch)
		if on and (target - from).Magnitude > 1 then
			s.gun = now
			Sfx.play({ Sfx.MINIGUN_SHOT, 0.55, 1 }, from)
			remote:FireAllClients(model, AttackHeli.shell(player, from, (target - from).Unit, through))
		end
	elseif what == "rocket" and now - s.rocket > Arms.SALVO_RELOAD - 0.1 then
		s.rocket = now
		salvo(player, model, s, through)
	elseif what == "missile" and now - s.missile > Arms.MISSILE_EVERY - 0.1 and missile(player, model, s, through, lock) then
		s.missile = now
	end
end)

return AttackHeli
