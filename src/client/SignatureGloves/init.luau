--!strict
-- SIGNATURE of the boxing gloves: the film (the move's rules: shared/Signature; the prompt and the run of it: client/Signature).
-- Motion and camera are the Blender preview's, frame by frame (assets/signature/gloves.py, baked by bake_game.py into Camera and
-- Figures beside this module, in HEAVEN'S ARMORY's format: see client/HeavensArmoryFilm), played by copies of the player and the
-- dummy; the real ones are out of sight on this screen meanwhile. The wind-up and the hooks, where the map has gone dark, are
-- played high over it, so nothing of the map can stand in the lens's way; the rest at the `origin` the server picked on the map.
-- Without one (no open place anywhere near) all of it plays up there in the dark.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Armory = require(script.Parent:WaitForChild("HeavensArmoryFilm"))
local Gloves = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("BoxingGloves"))
local WeaponMeshes = require(script.Parent:WaitForChild("WeaponMeshes"))
local Look = require(script:WaitForChild("Look"))
local Effects = require(script:WaitForChild("Effects"))
local Score = require(script:WaitForChild("Score"))
local Camera = require(script:WaitForChild("Camera")) :: any
local Figures = require(script:WaitForChild("Figures")) :: any

local Film = {}

local FPS = 30
local WIDE = 16 / 9 -- the screen the film was shot for
local STAGE = CFrame.new(0, 2600, 0) -- the dark part's place
local DARK_FROM, DARK_TO = 83, 194 -- its frames
local TAKEN = 226 -- from here on the real body may take over (shared/Signature: drop)
local LANDED = 231
local GLOVE = { [1] = "BoxingGloves", [-1] = "BoxingGloveLeft" }
local IN_LINE = CFrame.new(0, 0, 0.35) -- the film's gloves sit in line with the forearm, the game's further out on the hand
local NEAR = 40 -- studs round the film in which the other dummies are out of sight
-- a standard R15 body's joints: how far apart they are on Y, limb by limb (the film was made for it)
local REACH = {
	UpperTorso = { "Waist", "Neck", 1.6 },
	LeftUpperArm = { "LeftShoulder", "LeftElbow", 0.578 }, LeftLowerArm = { "LeftElbow", "LeftWrist", 0.745 },
	RightUpperArm = { "RightShoulder", "RightElbow", 0.578 }, RightLowerArm = { "RightElbow", "RightWrist", 0.746 },
	LeftUpperLeg = { "LeftHip", "LeftKnee", 0.959 }, LeftLowerLeg = { "LeftKnee", "LeftAnkle", 0.568 },
	RightUpperLeg = { "RightHip", "RightKnee", 0.959 }, RightLowerLeg = { "RightKnee", "RightAnkle", 0.569 },
}
-- what the first and the last shots take of the map (middle, size, in the film's space): what stands in there is out of sight
local CLEAR = {
	{ CFrame.new(-0.75, 4.2, -0.75), Vector3.new(7, 6, 13) },
	{ CFrame.new(4.75, 4.2, -3), Vector3.new(16, 6.4, 16) },
	{ CFrame.new(0, 11, -3), Vector3.new(6, 9, 11) },
}

local ARM = 0.64 -- studs: how thick a forearm fits into the glove's wrist

type Glove = { weld: Weld, at: CFrame, roll: string }
type Figure = { key: string, model: Model, data: any, hrp: BasePart, offset: CFrame, joints: { [string]: any }, shown: boolean }

-- a joint's place on its first (0) or second (1) part; `set`: a new one
local function place(joint: any, side: number, set: Vector3?): CFrame
	if joint:IsA("Motor6D") then
		if set then
			joint[`C{side}`] = CFrame.new(set) * joint[`C{side}`].Rotation
		end
		return joint[`C{side}`]
	end
	local at = joint[`Attachment{side}`] :: Attachment
	if set then
		at.Position = set
	end
	return at.CFrame
end

local function parts(joint: any): (Instance?, Instance?)
	if joint:IsA("Motor6D") then
		return joint.Part0, joint.Part1
	end
	return joint.Attachment0 and joint.Attachment0.Parent, joint.Attachment1 and joint.Attachment1.Parent
end

-- Avatars come long and short: each limb is drawn out to a standard body's, so the fists land where the film has them.
local function fit(model: Model, joints: { [string]: any })
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.AutomaticScalingEnabled = false
	end
	for name, reach in REACH do
		local part, a, b = model:FindFirstChild(name), joints[reach[1]], joints[reach[2]]
		if not (part and part:IsA("BasePart") and a and b) then
			continue
		end
		local long = math.abs(place(a, 1).Y - place(b, 0).Y)
		local by = Vector3.new(1, (reach[3] :: number) / long, 1)
		if long < 0.05 or math.abs(by.Y - 1) < 0.02 then
			continue
		end
		part.Size *= by
		for _, j in joints do
			local p0, p1 = parts(j)
			if p0 == part then
				place(j, 0, place(j, 0).Position * by)
			elseif p1 == part then
				place(j, 1, place(j, 1).Position * by)
			end
		end
	end
end

local function cast(key: string, model: Model?, folder: Instance): Figure?
	local copy = Armory.figure(model)
	local data = Figures[key]
	local hrp = copy and copy:FindFirstChild("HumanoidRootPart") :: BasePart?
	local lower = copy and copy:FindFirstChild("LowerTorso")
	local root = lower and lower:FindFirstChild("Root") :: any
	if not (copy and hrp and root and Armory.isJoint(root)) then
		if copy then
			copy:Destroy()
		end
		return nil -- not an R15 rig: it sits the film out
	end
	local joints = {}
	for name in data do
		local m = copy:FindFirstChild(name, true)
		if name ~= "root" and m and Armory.isJoint(m) then
			joints[name] = m
		end
	end
	fit(copy, joints)
	-- the film has the middle between the hip joints
	local l, r = joints.LeftHip, joints.RightHip
	local hips = if l and r then (place(l, 0).Position + place(r, 0).Position) / 2 else Vector3.new(0, -0.328, 0)
	local offset = CFrame.new(-hips) * place(root, 1) * place(root, 0):Inverse()
	copy.Parent = folder
	return { key = key, model = copy, data = data, hrp = hrp, offset = offset, joints = joints, shown = true }
end

-- The player's copy wears the gloves' meshes, in line with the forearm, which is no thicker than they are inside. The film turns
-- them about it (Figures' LeftRoll and RightRoll): the palms in, the thumbs up. Yields at most once: they are the ones in hand.
local function glove(model: Model): { Glove }
	local old = model:FindFirstChild("BoxingGloves")
	local made: { Glove } = {}
	for side, id in GLOVE do
		local name = if side > 0 then "Right" else "Left"
		local hand = model:FindFirstChild(name .. "Hand") :: BasePart?
		local mesh = hand and WeaponMeshes.create(id, nil, true)
		if hand and mesh then
			mesh.Anchored, mesh.CanCollide, mesh.CanQuery, mesh.CanTouch, mesh.Massless = false, false, false, false, true
			local weld = Instance.new("Weld")
			weld.Part0, weld.Part1 = hand, mesh
			local at = Gloves.grip(hand) * Gloves.origin(side) * IN_LINE
			weld.C0 = at
			weld.Parent = mesh
			mesh.Parent = model
			hand.Transparency = 1 -- (it would show at the cuff)
			local arm = model:FindFirstChild(name .. "LowerArm") :: BasePart?
			if arm then
				arm.Size = Vector3.new(math.min(arm.Size.X, ARM), arm.Size.Y, math.min(arm.Size.Z, ARM))
			end
			table.insert(made, { weld = weld, at = at, roll = name .. "Roll" })
		end
	end
	if old and #made == 2 then
		old:Destroy()
	end
	return made
end

-- Keeps things of the world out of sight on this screen, for as long as it is called every frame; back(): all as it was.
local function curtain()
	local faded: { [any]: boolean } = {}
	local off: { [any]: boolean } = {}
	local function hide(thing: Instance)
		for _, d in { thing, table.unpack(thing:GetDescendants()) } do
			local i = d :: any
			if d:IsA("BasePart") or d:IsA("Decal") or d:IsA("ParticleEmitter") or d:IsA("Beam") or d:IsA("Trail") then
				if i.LocalTransparencyModifier < 1 then
					i.LocalTransparencyModifier = 1
				end
				faded[i] = true
			elseif (d:IsA("LayerCollector") or d:IsA("Highlight") or d:IsA("Light")) and i.Enabled then
				i.Enabled = false
				off[i] = true
			end
		end
	end
	return hide, function(thing: Instance?)
		for i in faded do
			if not thing or i:IsDescendantOf(thing) then
				i.LocalTransparencyModifier = 0
				faded[i] = nil
			end
		end
		for i in off do
			if not thing or i:IsDescendantOf(thing) then
				i.Enabled = true
				off[i] = nil
			end
		end
	end
end

-- The film's meshes and sounds are there before the first one: called when the weapon is in hand. Yields.
function Film.preload()
	Effects.preload()
	Score.preload()
end

-- Everything the film shows, built once per film at `origin`; nil where a figure cannot be had. Returns the folder (destroy it
-- after), film(t), which puts everything where it is at second t (past its end: the last picture, while the sound dies away), and
-- leave(), which gives the map its looks back.
-- `landed(position, drawn)`: called once, as the body hits the ground; drawn: the film has its own effects for it.
function Film.build(player: Player, target: Model, overlay: Frame, on: CFrame?, light: boolean, landed: (Vector3, boolean) -> ()):
	(Folder?, ((number) -> ())?, (() -> ())?)
	local origin = on or STAGE
	local folder = Instance.new("Folder")
	folder.Name = "SignatureStage"
	local me, them = cast("Player", player.Character, folder), cast("Dummy", target, folder)
	if not (me and them) then
		folder:Destroy()
		return nil, nil, nil
	end
	local gloves = glove(me.model)
	folder.Parent = workspace
	local figures = { me, them }

	local hide, back = curtain()
	local params = OverlapParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { folder, target, player.Character :: Instance, workspace.CurrentCamera :: Instance }
	local function clear() -- now and then: something may drive in
		for _, box in CLEAR do
			for _, p in workspace:GetPartBoundsInBox(origin * (box[1] :: CFrame), box[2] :: Vector3, params) do
				if p.Size.Magnitude < 400 and (not p.Anchored or origin:PointToObjectSpace(p.Position).Y + p.Size.Y / 2 > 0.6) then
					hide(p)
				end
			end
		end
	end
	for _, d in workspace:GetDescendants() do
		if d:IsA("BillboardGui") then
			hide(d) -- the map's signs: names over its places
		end
	end
	local dummies = workspace:FindFirstChild("Dummies")
	local real = target:FindFirstChild("LowerTorso") :: BasePart?
	local taken, down = false, false -- the real body has taken over; it has hit the ground

	local look, leave = Look.enter(folder, overlay, { me.model, them.model })
	local effects = Effects.build(folder, light)
	local sound = Score.build(folder)
	local camera = workspace.CurrentCamera
	local last = Camera.first + Camera.frames - 1
	local tick = 0
	local function isDark(whole: number): boolean
		return not on or whole >= DARK_FROM and whole <= DARK_TO
	end
	local function lens(whole: number): CFrame
		local _, eye = Armory.pose(Camera.track, whole)
		return (if isDark(whole) then STAGE else origin) * eye
	end
	local function film(t: number)
		local frame = math.clamp(Camera.first + t * FPS, Camera.first, last)
		local whole = math.floor(frame + 1e-6)
		local dark = isDark(whole)
		local base = if dark then STAGE else origin

		local _, eye, view = Armory.pose(Camera.track, frame)
		camera.CFrame = base * eye
		camera.Focus = origin * CFrame.new(0, 0, 2) -- the map's light is worked out round it: it stays there (and never near the lens: first person)
		local screen = overlay.AbsoluteSize
		local wide = screen.X / math.max(screen.Y, 1)
		local fov = view.X
		if wide < WIDE then -- a tablet: half of what it would lose at the sides it gets back
			fov = math.deg(2 * math.atan(math.tan(math.rad(fov / 2)) * math.sqrt(WIDE / wide)))
		end
		camera.FieldOfView = fov
		local behind = 0
		for _, f in figures do
			local shown, cf = Armory.pose(f.data.root, frame)
			if f == them and on and not taken and frame >= TAKEN and real and real.Parent and not real.Anchored then
				local gap = (base * cf):PointToObjectSpace(real.Position).Magnitude
				taken = real.Position.Y <= (base * cf).Y + 0.8 or gap < 1.5 or frame > LANDED + 8
				if taken then
					back(target)
				end
			end
			shown = shown and not (f == them and taken)
			if shown ~= f.shown then
				f.model.Parent = if shown then folder else nil
				f.shown = shown
			end
			if shown then
				behind = math.max(behind, -(eye:PointToObjectSpace(cf.Position).Z))
				f.hrp.CFrame = base * cf * f.offset
				for name, m in f.joints do
					local _, turn = Armory.pose(f.data[name], frame)
					m.Transform = turn.Rotation
				end
				for _, g in if f == me then gloves else {} do
					local _, turn = Armory.pose(f.data[g.roll], frame)
					g.weld.C0 = g.at * turn.Rotation
				end
			end
		end
		look(frame, base * eye, dark, behind)
		if effects then
			effects(if t < 0 then 0 else frame, lens, base * eye)
		end
		if frame >= LANDED and not down then
			down = true
			landed(if taken and real then real.Position else (origin * CFrame.new(0, 0.5, -9)).Position, effects ~= nil)
		end

		sound(t)
		if player.Character then
			hide(player.Character)
		end
		if not taken then
			hide(target)
		end
		if tick % 10 == 0 and on and dummies then
			clear()
			for _, d in dummies:GetChildren() do
				local body = d ~= target and d:FindFirstChild("UpperTorso") :: BasePart?
				if body and (body.Position - origin.Position).Magnitude < NEAR then
					hide(d)
				end
			end
		end
		tick += 1
	end
	return folder, film, function()
		back()
		leave()
	end
end

return Film
