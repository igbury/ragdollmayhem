--!strict
-- The fighter jet (assets/stealth_jet, uploaded as a group model; its install.luau leaves it in ServerStorage.Jet): a
-- kind of server/Chopper, so it is got into, rams, takes blasts and wrecks like the helicopters; client/ChopperClient
-- flies it (fast, banking hard) and it waits for its pilot hovering over the road by the military base (Map.pads.jet; no landing gear).
-- Its weapons come over JetControl, what client/AttackHeli sends: "gun" (a shell out of the cannon, at the sight
-- when it is near the nose's line), "rocket" (a bomb out of the belly bay) and "missile" (one after what the pilot
-- locked on; the bay holds Jet.MISSILES, each back a while after it went). The numbers: shared/Jet.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local Arms = require(ReplicatedStorage.SharedLive.Jet)
local Sfx = require(ReplicatedStorage.SharedLive.Sfx)
local AttackHeli = require(script.Parent.AttackHeli)
local Chopper = require(script.Parent.Chopper)

local remote = Instance.new("RemoteEvent")
remote.Name = "JetControl"
remote.Parent = ReplicatedStorage

local UP, S = Arms.UP, Arms.SCALE

-- ServerStorage.Jet shrunk to Arms.SCALE, made once (its pivot is the origin the places below are measured from)
local small: Model? = nil

Chopper.kind("Jet", { label = "Fighter Jet", pad = "jet", fit = Vector3.new(48, 14, 74) * S, reach = 26 * S }, {
	source = function(): Model?
		if not small then
			local full = ServerStorage:FindFirstChild("Jet") :: Model?
			if full then
				small = full:Clone()
				small:ScaleTo(S)
			end
		end
		return small
	end,
	chassis = Arms.CHASSIS,
	solid = {
		{ "Boom", Vector3.new(44, 1.6, 20) * S, Vector3.new(0, 0.2, 19) * S + UP }, -- the wings (blasts there count like the body's)
		{ "Canards", Vector3.new(16, 0.8, 5) * S, Vector3.new(0, 1.3, -8) * S + UP },
		{ "Fins", Vector3.new(18, 7, 9) * S, Vector3.new(0, 5.5, 31) * S + UP },
		{ "Skid", Vector3.new(1, 3, 6) * S, Vector3.new(-7, 1.5, 28) * S, nil, 1.2 }, { "Skid", Vector3.new(1, 3, 6) * S, Vector3.new(7, 1.5, 28) * S, nil, 1.2 }, -- the ventral fins
		{ "Skid", Vector3.new(3, 2, 8) * S, Vector3.new(0, 2, -22) * S, nil, 1.2 }, -- under the cockpit: it sits on these three when landed
	},
	hub = UP, tailHub = UP, blades = 0,
	pilot = Vector3.new(0, -0.6, -18.6) * S + UP, passengers = {},
	door = Vector3.new(-4, 0, -18.6) * S + UP, out = 26 * S, ram = { 34 * S, 9 * S }, armor = 0.6, hold = true,
	crash = { 95, 150 }, -- (its hardest turn bends its velocity ~35 studs/s a tick, and at its speed the server sees jolts of ~70)
})

type State = { gun: number, bomb: number, missile: number }
local states: { [Model]: State } = setmetatable({} :: any, { __mode = "k" })

local function missile(player: Player, model: Model, chassis: BasePart, target: Vector3, through: { Instance }, lock: unknown): boolean
	local left = (model:GetAttribute("Missiles") :: number?) or Arms.MISSILES
	if left <= 0 then
		return false
	end
	model:SetAttribute("Missiles", left - 1)
	task.delay(Arms.MISSILE_BACK, function()
		if model.Parent and not model:GetAttribute("Wrecked") then
			model:SetAttribute("Missiles", math.min(((model:GetAttribute("Missiles") :: number?) or 0) + 1, Arms.MISSILES))
		end
	end)
	local from = (chassis.CFrame * CFrame.new(Arms.BAY - Arms.CHASSIS.at)).Position
	local seek = if typeof(lock) == "Instance" and lock:IsA("BasePart") and lock:IsDescendantOf(workspace) and not lock:IsDescendantOf(model)
		and (lock.Position - from).Magnitude < Arms.AIM_RANGE then lock else nil
	local to = target - from
	task.spawn(Chopper.rocket :: any, player.Character, from, if seek or to.Magnitude < 1 then chassis.CFrame.LookVector else to.Unit, through, seek)
	return true
end

remote.OnServerEvent:Connect(function(player, what, target, lock)
	local model, through = Chopper.flown(player, "Jet")
	local chassis = model and model.PrimaryPart
	if not (model and chassis) or typeof(target) ~= "Vector3" or not ((target - chassis.Position).Magnitude < Arms.AIM_RANGE) then -- (NaN neither)
		return
	end
	local s = states[model]
	if not s then
		s = { gun = 0, bomb = 0, missile = 0 }
		states[model] = s
	end
	local now = os.clock()
	if what == "gun" and now - s.gun > Arms.SHELL_EVERY - 0.03 and AttackHeli.shell then
		s.gun = now
		local from, dir = Arms.shot(chassis.CFrame, target)
		Sfx.play({ Sfx.MINIGUN_SHOT, 0.5, 1.2 }, from)
		remote:FireAllClients(model, AttackHeli.shell(player, from, dir, through))
	elseif what == "rocket" and now - s.bomb > Arms.SALVO_RELOAD - 0.1 and Chopper.rocket then
		s.bomb = now -- dropped: down, and on the way it was flying
		local v = chassis.AssemblyLinearVelocity * Vector3.new(1, 0, 1)
		local dir = (Vector3.new(0, -1, 0) + (if v.Magnitude > 1 then v.Unit * math.min(v.Magnitude / 200, 0.8) else Vector3.zero)).Unit
		task.spawn(Chopper.rocket :: any, player.Character, (chassis.CFrame * CFrame.new(Arms.BAY - Arms.CHASSIS.at)).Position, dir, through)
	elseif what == "missile" and now - s.missile > Arms.MISSILE_EVERY - 0.1 and missile(player, model, chassis, target, through, lock) then
		s.missile = now
	end
end)

return {}
