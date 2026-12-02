-- The rift gun (shared/Weapons RiftGun; server/Specials hands its shots here). A click opens the cyan rift
-- (slot A), the right mouse the violet one (B), flat on the static wall, floor or ceiling the shot meets.
-- It slides over to fit where the surface runs out under it, or fizzles: a dummy, a loose thing, too
-- little flat surface, on top of our other rift. With both open, whatever goes into one comes out of the
-- other at the same speed, turned the way the exit faces (shared/Rift). Dummies and loose things go
-- through here; a player's body goes through on its own client (client/Rifts), which simulates it.
-- workspace.Rifts holds a Model per rift: attributes Owner (UserId) and Slot, its part Frame is the rift's
-- frame. A new rift of a slot closes the old one; leaving closes both. The character's RiftSlot attribute
-- is the slot fired last (clients colour the gun's glow with it).
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rift = require(ReplicatedStorage.SharedLive.Rift)

local Rifts = {}

local K -- the server's helpers (Specials passes them on)

local SIZE = Rift.SIZE
local LIFT = 0.06 -- studs the rift floats off its surface
local NUDGES, NUDGE = 8, 0.6 -- tries and studs per try to slide a rift onto enough surface
local CLEAR_DUMMY = 2.4 -- studs out of the exit a dummy's root comes out at least (a loose thing: its own size)
local MAX_MASS = 400 -- heavier loose assemblies (cars) stay where they are
local LINES = { "Where am I?!", "Whoa, that tickles!", "I came out the WALL?!", "Did anyone see that?", "Again! Again!" }
-- the oval's edge that must have surface behind it
local EDGE = {}
for k = 0, 7 do
	local a = k * math.pi / 4
	table.insert(EDGE, Vector2.new(math.cos(a), math.sin(a)) * 0.92)
end

local folder = workspace:FindFirstChild("Rifts") or Instance.new("Folder")
folder.Name = "Rifts"
folder.Parent = workspace
local open = {} -- [Player] = { A: Model?, B: Model? }
local lastThrough = setmetatable({}, { __mode = "k" }) -- [Model | BasePart] = os.clock()
local overlap = OverlapParams.new()
overlap.FilterType = Enum.RaycastFilterType.Exclude
overlap.FilterDescendantsInstances = { folder }

local function play(name: string, position: Vector3, pitch: number?, volume: number?)
	local id = K.Sfx[name]
	if id then
		K.Sfx.play({ id, pitch or 1, volume or 1 }, position)
	end
end

local function solid(inst: Instance): boolean
	return inst:IsA("Terrain") or inst:IsA("BasePart") and inst.Anchored and inst.CanCollide
end

-- true if the surface is there under this point of a rift, in its plane
local function backed(p: Vector3, n: Vector3, params: RaycastParams): boolean
	local hit = workspace:Raycast(p + n * 0.5, -n * 1.1, params)
	return hit ~= nil and solid(hit.Instance) and hit.Normal:Dot(n) > 0.95 and hit.Material ~= Enum.Material.Water
end

-- The rift's frame on the surface the shot hit, slid over until its whole edge has surface behind it.
local function place(hit: RaycastResult, dir: Vector3, params: RaycastParams): CFrame?
	local n = hit.Normal
	local up
	if math.abs(n.Y) < 0.7 then -- a wall: upright
		up = (Vector3.yAxis - n * n.Y).Unit
	else -- a floor or a ceiling: its top away from us, the way we shot
		local flat = dir - n * dir:Dot(n)
		up = if flat.Magnitude > 0.05 then flat.Unit else (Vector3.xAxis - n * n.X).Unit
	end
	local frame = CFrame.lookAlong(hit.Position + n * LIFT, n, up)
	for _ = 1, NUDGES do
		local away = Vector3.zero
		for _, e in EDGE do
			local off = frame.RightVector * e.X * SIZE.X / 2 + frame.UpVector * e.Y * SIZE.Y / 2
			if not backed(frame.Position + off, n, params) then
				away -= off
			end
		end
		if away.Magnitude < 1e-3 then
			return frame
		end
		frame += away.Unit * NUDGE
	end
	return nil
end

-- A flat glowing oval in front of the frame: `out` studs off it, `shrink` studs smaller.
local function oval(frame: CFrame, color: Color3, material: Enum.Material, out: number, shrink: number): Part
	local p = Instance.new("Part")
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = true, false, false, false, false
	p.Material, p.Color = material, color
	p.Size = Vector3.new(0.04, SIZE.Y - shrink, SIZE.X - shrink)
	p.CFrame = frame * CFrame.new(0, 0, -out) * CFrame.Angles(0, math.pi / 2, 0) -- its thin side (X) along the normal
	local mesh = Instance.new("SpecialMesh")
	mesh.MeshType = Enum.MeshType.Sphere -- a sphere mesh stretches to the part (a flat oval); a cylinder stays round
	mesh.Parent = p
	return p
end

local function build(player: Player, slot: string, frame: CFrame): Model
	local color = Rift.COLORS[slot]
	local m = Instance.new("Model")
	m.Name = `{player.Name}_{slot}`
	m:SetAttribute("Owner", player.UserId)
	m:SetAttribute("Slot", slot)
	local f = Instance.new("Part")
	f.Name = "Frame"
	f.Anchored, f.CanCollide, f.CanQuery, f.CanTouch, f.Transparency = true, false, false, false, 1
	f.Size, f.CFrame = Vector3.new(SIZE.X, SIZE.Y, 0.05), frame
	f.Parent = m
	oval(frame, color, Enum.Material.Neon, 0, 0).Parent = m -- the glowing rim...
	oval(frame, color:Lerp(Color3.new(0.03, 0.03, 0.08), 0.62), Enum.Material.SmoothPlastic, 0.02, 0.7).Parent = m -- ...round the dark inside
	local light = Instance.new("PointLight")
	light.Color, light.Range, light.Brightness = color, 12, 1.5
	light.Parent = f
	m.PrimaryPart = f
	m.Parent = folder
	return m
end

function Rifts.fire(weapon, player: Player, char: Model, origin: Vector3, dir: Vector3)
	local slot = if weapon.id == "RiftGunB" then "B" else "A"
	local params = RaycastParams.new()
	params.FilterDescendantsInstances = { char, folder }
	local hit = workspace:Raycast(origin, dir * weapon.range, params)
	local target = if hit then hit.Position else origin + dir * weapon.range
	local frame = hit and solid(hit.Instance) and hit.Material ~= Enum.Material.Water and place(hit, dir, params)
	local mine = open[player] or {}
	open[player] = mine
	local other = mine[if slot == "A" then "B" else "A"]
	if frame and other and other.Parent then -- not on top of our other rift
		local o = other.Frame.CFrame
		if o.LookVector:Dot(frame.LookVector) > 0.95 and (o.Position - frame.Position).Magnitude < SIZE.X then
			frame = nil
		end
	end
	K.fx:FireAllClients("Shot", char, weapon.id, origin, target, frame ~= nil, false)
	if not frame then
		return
	end
	if mine[slot] then
		mine[slot]:Destroy()
	end
	mine[slot] = build(player, slot, frame)
	char:SetAttribute("RiftSlot", slot)
	play("ROCKET_JUMP_POP", frame.Position, if slot == "A" then 1.6 else 1.2, 0.7)
end

-- Every part of a thing that goes through: a dummy's are their own assemblies (AnimationConstraints).
local function partsOf(model: Model): { BasePart }
	local out = {}
	for _, p in model:GetDescendants() do
		if p:IsA("BasePart") then
			table.insert(out, p)
		end
	end
	return out
end

-- Moves `parts` by `move` and carries their velocities `vs`, `ws` through (turned, MIN_OUT out of the exit).
local function carry(parts: { BasePart }, vs: { Vector3 }, ws: { Vector3 }, move: CFrame, to: CFrame)
	local turn = move.Rotation
	local cfs = table.create(#parts)
	for i, p in parts do
		cfs[i] = move * p.CFrame
	end
	workspace:BulkMoveTo(parts, cfs, Enum.BulkMoveMode.FireCFrameChanged)
	for i, p in parts do
		if not p.Anchored then
			p.AssemblyLinearVelocity = Rift.out(turn, to, vs[i])
			p.AssemblyAngularVelocity = turn * ws[i]
		end
	end
end

-- One thing near the rift `from`: through to `to` if it is over the oval, close enough and going in
-- (anything at all over a floor rift drops in, unless it is on its way out).
local function send(key: Instance, d, from: CFrame, to: CFrame)
	local now = os.clock()
	if now - (lastThrough[key] or 0) < Rift.AGAIN then
		return
	end
	local core, walk, clear
	if d then
		core = d.model:FindFirstChild("HumanoidRootPart") or d.model:FindFirstChild("UpperTorso")
		local hum = d.model:FindFirstChildOfClass("Humanoid")
		walk = hum and hum.MoveDirection * hum.WalkSpeed
		clear = CLEAR_DUMMY
	else
		local owner = key:FindFirstAncestorOfClass("Model")
		if owner and (Players:GetPlayerFromCharacter(owner) or owner:FindFirstChildWhichIsA("Seat", true)
			or owner:FindFirstChildWhichIsA("VehicleSeat", true)) then
			return -- a player's own client carries them; vehicles stay
		end
		core = key :: BasePart
		if core.AssemblyMass > MAX_MASS then
			return
		end
		clear = core.Size.Magnitude / 2 + 0.3
	end
	if not core then
		return
	end
	local depth, over = Rift.where(from, core.Position)
	local floor = from.LookVector.Y > 0.7
	if not over or depth > Rift.reach(from) or depth < -0.5
		or Rift.into(from, core.AssemblyLinearVelocity, walk) < (if floor then -0.5 else 0.5) then
		return
	end
	lastThrough[key] = now
	-- the speeds as they go in (knocking a dummy down stops its limbs)
	local parts = if d then partsOf(d.model) else { core }
	local vs, ws = table.create(#parts), table.create(#parts)
	for i, p in parts do
		vs[i], ws[i] = p.AssemblyLinearVelocity, p.AssemblyAngularVelocity
	end
	if d then
		if d.heldBy or d.looseOwner then
			K.release(d, Vector3.zero)
		end
		if d.state ~= "Dead" and d.state ~= "Out cold" then
			K.knockDown(d, 2, "Knocked down") -- whatever stood upright goes limp through the turn
		end
		K.setOwner(d.model, nil)
		if d.state ~= "Dead" and math.random() < 0.3 then
			K.say(d, LINES[math.random(#LINES)])
		end
	end
	local move = Rift.carry(from, to)
	local out = Rift.where(to, move * core.Position)
	if out < clear then -- out far enough not to stick in the exit's surface
		move += to.LookVector * (clear - out)
	end
	carry(parts, vs, ws, move, to)
	play("ROCKET_JUMP_POP", to.Position, 1.4, 0.5)
end

local function through(entry: Model, exit: Model)
	local from, to = (entry :: any).Frame.CFrame, (exit :: any).Frame.CFrame
	local depth = 3.9
	local seen = {}
	for _, part in workspace:GetPartBoundsInBox(from * CFrame.new(0, 0, 0.5 - depth / 2), Vector3.new(SIZE.X, SIZE.Y, depth), overlap) do
		if not part.Anchored then
			local d = K.dummyOf(part)
			local key = if d then d.model else part.AssemblyRootPart
			if key and not seen[key] then
				seen[key] = true
				send(key, d, from, to)
			end
		end
	end
end

function Rifts.init(deps)
	K = deps
	RunService.Heartbeat:Connect(function()
		for _, mine in open do
			if mine.A and mine.B and mine.A.Parent and mine.B.Parent then
				through(mine.A, mine.B)
				through(mine.B, mine.A)
			end
		end
	end)
	Players.PlayerRemoving:Connect(Rifts.clear)
end

-- `player`'s rifts close (they left, or reset the map: server/MapReset).
function Rifts.clear(player: Player)
	for _, m in open[player] or {} do
		m:Destroy()
	end
	open[player] = nil
end

return Rifts
