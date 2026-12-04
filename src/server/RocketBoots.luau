-- The rocket boots (shared/Weapons "RocketBoots"; the model is assets/rocket_boots, uploaded as group asset ASSET): on
-- the feet while they are the weapon out, for everyone to see. A click (client/RocketBoots, "rocketBoots" action,
-- Server.fire) lights the heel rockets for BOOST s: the player runs at client/RocketBoots' SPEED ("RocketBoost" on the
-- character) and every dummy in the way flies sky high, dead (Server.ram, set by init.server). Running into a wall
-- (the client says so: "rocketBoots" "wall", Server.wall) the run goes on through it and whatever breaks behind it
-- for SMASH s ("RocketSmash"), then the rockets die. The pieces also go to ReplicatedStorage.ArmyKit.RocketBoots, each
-- with its "Place" in the pair's space, for the hotbar icon (client/WeaponBar KIT_ICON).
local InsertService = game:GetService("InsertService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Sfx = require(Shared.Sfx)
local Map = require(script.Parent.Map)

local ASSET = 92324856340428
local SCALE = 1 -- calibration knob: the model's own size is the brief's (0.66 m long with the nozzle) at 0.28 m a stud
-- calibration knobs: seconds of run, of smashing after a wall, before the next click; the ram's ball (studs) ahead of
-- the root; seconds of running ahead of the server's copy of the root that the smash breaks (the client is that far on)
local BOOST, SMASH, COOLDOWN = 3, 1.5, 1
local RAM_R, AHEAD, TICK = 4.5, 0.35, 0.1
local ROOM = Vector3.new(7, 9, 0) -- the smash box: wide, high (its length is the run's)
-- the boot named R stands on Blender's +X, which a wearer facing the toes (-Y) has on the left (rocket_boots.py)
local FOOT = { RocketBoot_R = "LeftFoot", RocketBoot_L = "RightFoot" }
local CORE_OFF, CORE_ON = Color3.fromRGB(70, 40, 30), Color3.fromRGB(255, 170, 60)
local FLAME = ColorSequence.new({
	ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 244, 170)),
	ColorSequenceKeypoint.new(0.35, Color3.fromRGB(255, 160, 40)),
	ColorSequenceKeypoint.new(1, Color3.fromRGB(230, 50, 20)),
})

local Server = {}
Server.ram = nil :: ((Player, Vector3, number, Vector3, number) -> ())?

local kit: Folder?
-- [character] = { model, cores, burners, sound, boostUntil?, smashUntil?, readyAt }
local worn = {}

local function remove(char: Model)
	local s = worn[char]
	if s then
		worn[char] = nil
		s.model:Destroy()
		char:SetAttribute("RocketBoost", nil)
		char:SetAttribute("RocketSmash", nil)
	end
end

local function fire(s, on: boolean)
	for _, p in s.cores do
		p.Color = if on then CORE_ON else CORE_OFF
	end
	for _, e in s.burners do
		e.Enabled = on
	end
	if on then s.sound:Play() else s.sound:Stop() end
end

local function wear(char: Model)
	if not kit or worn[char] or char:GetAttribute("EquippedWeapon") ~= "RocketBoots" then
		return
	end
	local model = Instance.new("Model")
	model.Name = "RocketBoots"
	local cores, burners = {}, {}
	for _, src in (kit :: Folder):GetChildren() do
		local foot = char:FindFirstChild(FOOT[string.match(src.Name, "^RocketBoot_%a")] or "") :: BasePart?
		local ankle = foot and foot:FindFirstChild(string.gsub(foot.Name, "Foot", "Ankle") .. "RigAttachment") :: Attachment?
		if not (foot and ankle) then
			model:Destroy()
			return
		end
		local p = src:Clone() :: BasePart
		-- the boot's origin (its pivot) is under the middle of the ankle opening, on the sole
		local sole = foot.CFrame * CFrame.new(ankle.Position.X, -foot.Size.Y / 2, ankle.Position.Z)
		p.CFrame = sole * p.PivotOffset:Inverse()
		local weld = Instance.new("WeldConstraint")
		weld.Part0, weld.Part1, weld.Parent = foot, p, p
		p.Parent = model
		if string.find(p.Name, "CoreNeon", 1, true) then
			table.insert(cores, p)
			local a = Instance.new("Attachment") -- facing back out of the nozzle: the flame goes out its Front
			a.Parent = p
			a.WorldCFrame = CFrame.lookAt(p.Position, p.Position - foot.CFrame.LookVector)
			local flame = Instance.new("ParticleEmitter")
			flame.Texture = "rbxasset://textures/particles/fire_main.dds"
			flame.Color, flame.LightEmission = FLAME, 1
			flame.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.55 * SCALE), NumberSequenceKeypoint.new(1, 0.1) })
			flame.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.1), NumberSequenceKeypoint.new(1, 1) })
			flame.Lifetime, flame.Speed, flame.Rate = NumberRange.new(0.12, 0.25), NumberRange.new(14, 20), 80
			flame.EmissionDirection, flame.SpreadAngle = Enum.NormalId.Front, Vector2.new(10, 10)
			flame.Enabled = false
			flame.Parent = a
			table.insert(burners, flame)
		end
	end
	model.Parent = char
	local s = { model = model, cores = cores, burners = burners, readyAt = 0,
		sound = Sfx.loop(cores[1] or model:FindFirstChildWhichIsA("BasePart") :: BasePart, Sfx.ROCKET_FLIGHT_LOOP, 0.45, 120) }
	fire(s, false)
	worn[char] = s
end

local function stop(char: Model, s)
	s.boostUntil, s.smashUntil, s.readyAt = nil, nil, os.clock() + COOLDOWN
	char:SetAttribute("RocketBoost", nil)
	char:SetAttribute("RocketSmash", nil)
	fire(s, false)
end

-- The click: the rockets light, the run starts.
function Server.fire(player: Player)
	local char = player.Character
	local s = char and worn[char]
	local humanoid = char and char:FindFirstChildOfClass("Humanoid")
	if not (s and humanoid) or s.boostUntil or os.clock() < s.readyAt or humanoid.Health <= 0 or humanoid.SeatPart
		or char:GetAttribute("Ragdolled") then
		return
	end
	s.boostUntil = os.clock() + BOOST
	char:SetAttribute("RocketBoost", true)
	fire(s, true)
	local root = char:FindFirstChild("HumanoidRootPart") :: BasePart?
	if root then
		Sfx.play({ Sfx.ROCKET_JUMP_POP, 1.1, 0.8 }, root.Position)
	end
end

-- The client ran into a wall mid-run: SMASH s of breaking through, then the run is over.
function Server.wall(player: Player)
	local char = player.Character
	local s = char and worn[char]
	if not (s and s.boostUntil) or s.smashUntil then
		return
	end
	s.smashUntil = os.clock() + SMASH
	s.boostUntil = s.smashUntil
	char:SetAttribute("RocketSmash", true)
	local root = char:FindFirstChild("HumanoidRootPart") :: BasePart?
	if root then
		Sfx.play({ Sfx.CAR_CRASH, 1, 0.9 }, root.Position)
	end
end

local function watch(player: Player)
	player.CharacterAdded:Connect(function(char)
		char:GetAttributeChangedSignal("EquippedWeapon"):Connect(function()
			if char:GetAttribute("EquippedWeapon") ~= "RocketBoots" then
				remove(char)
			else
				task.delay(0.15, wear, char) -- scrolled past on the hotbar: not built and thrown away at once
			end
		end)
	end)
	player.CharacterRemoving:Connect(remove)
end
Players.PlayerAdded:Connect(watch)
for _, player in Players:GetPlayers() do
	watch(player)
end

task.spawn(function() -- the model, once per server
	local ok, res = pcall(InsertService.LoadAsset, InsertService, ASSET)
	local boot = ok and (res :: Model):FindFirstChild("RocketBoot_R", true) :: BasePart?
	if not boot then
		warn("rocket boots asset", ASSET, res)
		return
	end
	local folder = Instance.new("Folder")
	folder.Name = "RocketBoots"
	for _, p in (boot.Parent :: Instance):GetChildren() do
		if not p:IsA("MeshPart") then
			continue
		end
		p:SetAttribute("Place", CFrame.new(p.Position * SCALE) * p.CFrame.Rotation) -- the pair's space: the file's origin
		p.Size *= SCALE
		p.PivotOffset = p.PivotOffset.Rotation + p.PivotOffset.Position * SCALE
		p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.Massless = false, false, false, false, true
		local look = p:FindFirstChildOfClass("SurfaceAppearance") -- would hide the Neon and the colours set here
		if look then
			look:Destroy()
		end
		if string.find(p.Name, "Outline", 1, true) then
			p.Color, p.Material, p.CastShadow = Color3.fromRGB(13, 14, 18), Enum.Material.SmoothPlastic, false
		elseif string.find(p.Name, "CoreNeon", 1, true) then
			p.Material, p.CastShadow = Enum.Material.Neon, false
		else
			p.Color, p.Material = Color3.new(1, 1, 1), Enum.Material.SmoothPlastic
		end
		p.Parent = folder
	end
	res:Destroy()
	local army = ReplicatedStorage:FindFirstChild("ArmyKit") or Instance.new("Folder")
	army.Name = "ArmyKit"
	folder.Parent = army
	army.Parent = ReplicatedStorage
	kit = folder
	for _, player in Players:GetPlayers() do -- out before it had loaded
		if player.Character then
			wear(player.Character)
		end
	end
end)

-- every frame for the ram (at full tilt a TICK is 8 studs: a dummy fits in the gap), every TICK for the smash
local nextTick = 0
RunService.Heartbeat:Connect(function()
	local now = os.clock()
	local sweep = now >= nextTick
	if sweep then
		nextTick = now + TICK
	end
	for char, s in worn do
		if not s.boostUntil then
			continue
		end
		local humanoid = char:FindFirstChildOfClass("Humanoid")
		local root = char:FindFirstChild("HumanoidRootPart") :: BasePart?
		local player = Players:GetPlayerFromCharacter(char)
		if not (root and humanoid and player and char.Parent) or now > s.boostUntil or humanoid.Health <= 0
			or char:GetAttribute("Ragdolled") or humanoid.SeatPart then
			stop(char, s)
			continue
		end
		local flat = root.AssemblyLinearVelocity * Vector3.new(1, 0, 1)
		local speed = flat.Magnitude
		local dir = if speed > 1 then flat.Unit else root.CFrame.LookVector * Vector3.new(1, 0, 1)
		if speed > 15 and Server.ram then
			Server.ram(player, root.Position + dir * 1.5, RAM_R, dir, speed)
		end
		if s.smashUntil and sweep then
			local far = math.max(speed, 20) * AHEAD + 4
			local box = CFrame.lookAt(root.Position + dir * (far / 2 - 1), root.Position + dir * far)
			Map.sweep(box, ROOM + Vector3.new(0, 0, far), dir * (speed + 20))
		end
	end
end)

return Server
