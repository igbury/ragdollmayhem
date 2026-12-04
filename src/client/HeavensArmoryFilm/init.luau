--!strict
-- HEAVEN'S ARMORY's film from the Blender bake (stages 2 and 3 of the port, vault card "Finisher - deszcz mieczy"):
-- the camera, the two figures, every stage piece and every effect exactly as in assets/finisher/sword_rain.blend,
-- frame by frame. Look has the light, the sky and the whole-frame looks, Fx plays the effects, Cards the comic cards,
-- Score the music and the sound, Aura what burns round the player.
-- The data beside this module is generated (assets/finisher/bake_film.py, export_game.py, bake_fx.py; never edit it):
--   Camera, Figures, Actors1..n: tracks of samples, 12 numbers each: frame, flags (1 shown, 2 hold), x, y, z,
--     qx, qy, qz, qw, sx, sy, sz (Roblox axes, studs, the plaza's middle at the origin); a value between two
--     samples is their blend, unless the first holds.
--   Meshes: the pieces of each scene mesh, as imported in Studio from assets/finisher/upload/HeavensArmory.fbx
--     into ReplicatedStorage.HeavensArmory (Agor's import). Without that model there is no baked film: build
--     returns nil and client/HeavensArmory plays its animatic instead.
--   FxShapes, FxTracks1..n, FxCards: the effects (see Fx and Cards), their shapes imported the same way into
--     ReplicatedStorage.HeavensArmoryFx; without it the film has no effects and no sky.
-- The figures are copies of the player and the target with their joints kept (Motor6Ds, or on newer avatars
-- AnimationConstraints, which have the same C0, C1 and Transform): the root (HumanoidRootPart) is anchored
-- where the bake puts the LowerTorso and each joint's Transform is set every frame, so any avatar's
-- proportions and clothes play the same moves.
local ContentProvider = game:GetService("ContentProvider")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Look = require(script:WaitForChild("Look"))
local Fx = require(script:WaitForChild("Fx"))
local Cards = require(script:WaitForChild("Cards"))
local Score = require(script:WaitForChild("Score"))
local Aura = require(script:WaitForChild("Aura"))

local Film = {}

local FPS = 30
local WIDE = 16 / 9 -- the screen the film was shot for
local INK = Color3.fromRGB(20, 18, 26)
-- Roblox's 3D Importer turns the FBX half a turn about Y (an imported mesh's x and z are the scene's -x and -z;
-- Meshes.luau keeps the scene's axes), so every piece is turned back about its box centre
local IMPORT_TURN = CFrame.Angles(0, math.pi, 0)
-- what would throw a shadow v7 does not have: the sky's pieces onto the plaza, the houses right across it at dusk
local NO_SHADOW = { "SR_Portal", "SR_Rim", "SR_Rune", "SR_Gate", "SR_Cloud", "SR_House" }
local MATTE = { SR_PlazaMesh = true, SR_CraterMesh = true } -- (smooth plastic shines like water in the low sun)
-- The engine works out shadows and lamps round the camera's focus and takes some 130 frames over a new place, so it stays
-- where it is: over the plaza, which it has in reach, and as much of the colossus' fall as that allows. From the cut at
-- HOME on it is with the player on the map, or a hall would be without its lamps for seconds after the film (the last
-- three shots look the same without it).
local FOCUS = CFrame.new(0, 78, -4)
local HOME = 1065
local CLOUD = Color3.fromRGB(112, 94, 158)
local AWAY = CFrame.new(0, 6000, 0) -- (over the sky dome)
local FILL = 0.006 -- seconds a frame, in the dark before the film, for getting the effects' parts ready
local LIGHT_FAR = 11 -- studs round the plaza's middle where the light film keeps every sword
local LAWN = { 100, 130, 160, 190 } -- studs round the plaza's middle: the grass goes over to the field in rings
-- The colossus slides out of the gate, so what has not come through yet must not show above it: a cylinder in the
-- clouds' colour hides it, in the thundercloud that stands over the gate (in a silhouette on its own, white).
local SLEEVE = { from = 775, to = 964, bottom = Vector3.new(0, 181.5, 0), height = 150, radius = 22, colour = Look.neon(34, 22, 54) }

-- the last sample at or before `frame` (1-based sample number)
local function find(track: { number }, frame: number): number
	local lo, hi = 1, #track // 12
	if frame <= track[1] then
		return 1
	end
	while lo < hi do
		local mid = (lo + hi + 1) // 2
		if track[(mid - 1) * 12 + 1] <= frame then
			lo = mid
		else
			hi = mid - 1
		end
	end
	return lo
end

-- shown, place and turn, scale at `frame` (fractional)
local function pose(track: { number }, frame: number): (boolean, CFrame, Vector3)
	local i = (find(track, frame) - 1) * 12
	local flags = track[i + 2]
	local a = CFrame.new(track[i + 3], track[i + 4], track[i + 5], track[i + 6], track[i + 7], track[i + 8], track[i + 9])
	local s = Vector3.new(track[i + 10], track[i + 11], track[i + 12])
	local j = i + 12
	if flags // 2 % 2 == 1 or j >= #track or frame <= track[i + 1] then
		return flags % 2 == 1, a, s
	end
	local u = math.clamp((frame - track[i + 1]) / (track[j + 1] - track[i + 1]), 0, 1)
	local b = CFrame.new(track[j + 3], track[j + 4], track[j + 5], track[j + 6], track[j + 7], track[j + 8], track[j + 9])
	return flags % 2 == 1, a:Lerp(b, u), s:Lerp(Vector3.new(track[j + 10], track[j + 11], track[j + 12]), u)
end

-- the frames from which and till which (not included) it stays as it is at `frame`; the same two when it is on its way
local function still(track: { number }, frame: number): (number, number)
	local i = find(track, frame)
	local o = (i - 1) * 12
	local from = if i == 1 then -math.huge else track[o + 1]
	if i == #track // 12 then
		return from, math.huge
	end
	if track[o + 2] == 1 then -- shown and not held: the next sample must be the same
		for k = 3, 12 do
			if track[o + k] ~= track[o + 12 + k] then
				return frame, frame
			end
		end
	end
	return from, track[o + 13]
end

-- a joint the film turns: a Motor6D, or an avatar's AnimationConstraint (kinematic, it holds its Transform
-- like a Motor6D; not kinematic, physics would let the limbs hang)
local function isJoint(d: Instance): boolean
	return d:IsA("Motor6D") or d:IsA("AnimationConstraint")
end

-- A copy of a character for the film: no scripts or name tags, nothing that collides, its joints whole again
-- (a ragdolled dummy has them off), only the root anchored so the joints carry the rest.
local function figure(model: Model?): Model?
	if not model then
		return nil
	end
	local was = model.Archivable
	model.Archivable = true
	local ok, copy = pcall(model.Clone, model)
	model.Archivable = was
	if not ok or not copy then
		return nil
	end
	for _, d in copy:GetDescendants() do
		if d:IsA("LuaSourceContainer") or d:IsA("BillboardGui") or d:IsA("Sound") or d:IsA("Animator") or d:IsA("ParticleEmitter")
			or d:IsA("BallSocketConstraint") or d:IsA("HingeConstraint") or d:IsA("NoCollisionConstraint") then -- (the ragdoll's)
			d:Destroy()
		elseif isJoint(d) then
			local j = d :: any
			j.Enabled, j.Transform = true, CFrame.identity
			if d:IsA("AnimationConstraint") then
				d.IsKinematic = true
			end
		elseif d:IsA("BasePart") then
			d.Anchored = d.Name == "HumanoidRootPart"
			d.CanCollide, d.CanQuery, d.CanTouch = false, false, false
			d.LocalTransparencyModifier = 0
		elseif d:IsA("Humanoid") then
			d.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
			d.EvaluateStateMachine = false
			d.PlatformStand = true
		end
	end
	return copy :: Model
end

Film.pose, Film.figure, Film.isJoint, Film.IMPORT_TURN = pose, figure, isJoint, IMPORT_TURN -- (client/SignatureGloves plays its film the same way)

-- the generated data in pieces: name1, name2, ...
local function parts(name: string): { any }
	local out: { any } = {}
	local m = script:FindFirstChild(name .. 1)
	while m do
		local data = (require :: any)(m)
		table.insert(out, data)
		m = script:FindFirstChild(name .. #out + 1)
	end
	return out
end

-- the effects' shapes by number and by name
local function shapeBook(shapes: { Fx.Shape }): ((number) -> MeshPart?, (string) -> (MeshPart?, Vector3, Vector3))
	local model = ReplicatedStorage:FindFirstChild("HeavensArmoryFx")
	local made: { [number]: MeshPart } = {}
	local number: { [string]: number } = {}
	for i, s in shapes do
		number[s.name] = i
	end
	local function get(i: number): MeshPart?
		local src = not made[i] and model and model:FindFirstChild(shapes[i].name, true)
		if src and src:IsA("MeshPart") then
			local p = src:Clone()
			p.Material, p.Color, p.TextureID = Enum.Material.Neon, Color3.new(1, 1, 1), "" -- it shows its own vertex colours
			p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = true, false, false, false, false
			made[i] = p
		end
		return made[i]
	end
	return get, function(name)
		local i = number[name]
		return get(i), shapes[i].centre, shapes[i].size
	end
end

-- The pieces of a scene mesh, cloned from the import, each with its box in the mesh's space (place: origin * cframe *
-- CFrame.new(centre) * IMPORT_TURN). The glowing ones are Neon, in the film's colours.
type Piece = { part: BasePart, centre: Vector3, size: Vector3, neon: boolean, scale: Vector3?, shown: boolean? }
local book: { [string]: { { name: string, info: any } } }? = nil -- Meshes.luau by scene mesh
local function pieces(models: Instance, mesh: string): { Piece }
	local all = book or {}
	if not book then
		for name, info in require(script:WaitForChild("Meshes")) :: any do
			all[info.mesh] = all[info.mesh] or {}
			table.insert(all[info.mesh], { name = name, info = info })
		end
		book = all
	end
	local list: { Piece } = {}
	for _, piece in all[mesh] or {} do
		local src = models:FindFirstChild(piece.name, true)
		if src and src:IsA("BasePart") then
			local p = src:Clone()
			p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch = true, false, false, false
			if piece.info.neon then
				p.Material, p.Color = Enum.Material.Neon, Look.GLOW[piece.name:match("__(.+)$")] or piece.info.neon
				p.CastShadow = false
				if p:IsA("MeshPart") then
					p.TextureID = ""
				end
				for _, look in p:GetChildren() do -- the importer may have put the palette on as a SurfaceAppearance
					if look:IsA("SurfaceAppearance") then
						look:Destroy()
					end
				end
			end
			table.insert(list, { part = p, centre = piece.info.centre, size = piece.info.size, neon = piece.info.neon ~= nil })
		end
	end
	return list
end

-- One of the film's things for the map, `scale` times its size, its own origin (a sword's: the guard, the blade down) at
-- `at`; not parented yet. Empty without the imported meshes.
function Film.prop(mesh: string, at: CFrame, scale: number): { BasePart }
	local models = ReplicatedStorage:FindFirstChild("HeavensArmory")
	local out: { BasePart } = {}
	for _, pc in if models then pieces(models, mesh) else {} do
		pc.part.Size = pc.size * scale
		pc.part.CFrame = at * CFrame.new(pc.centre * scale) * IMPORT_TURN
		table.insert(out, pc.part)
	end
	return out
end

-- The meshes a player has not seen yet would turn up late, half way through a shot: asked for in good time, they are there.
-- The sounds too.
function Film.preload()
	ContentProvider:PreloadAsync({ ReplicatedStorage:FindFirstChild("HeavensArmory"), ReplicatedStorage:FindFirstChild("HeavensArmoryFx") } :: any)
	Score.preload()
	Aura.preload()
end
Film.fire = Score.fire -- the ult's own sound as it goes off

-- The stage and everything on it, built once per film at `origin`; nil without the imported meshes. `light`: for a slow
-- device, the same film with fewer swords in the ground, sparks, crumbs and less smoke.
-- Returns the folder (destroy it after), film(t), which puts everything where it is at second t, and leave(), which
-- gives the map its light back. Before the start (t < 0, in the dark) film(t) has every effect's shape drawn once, small,
-- before the lens: the engine only gets a mesh ready when it has to draw it, and would be late with it in the film.
function Film.build(player: Player, target: Model, overlay: Frame, origin: CFrame, light: boolean): (Folder?, ((number) -> ())?, (() -> ())?)
	local models = ReplicatedStorage:FindFirstChild("HeavensArmory")
	if not models then
		return nil, nil, nil
	end
	local Camera = require(script:WaitForChild("Camera")) :: any
	local Figures = require(script:WaitForChild("Figures")) :: any

	local folder = Instance.new("Folder")
	folder.Name = "HeavensArmoryStage"
	local function disc(radius: number, top: number): Part
		local p = Instance.new("Part")
		p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = true, false, false, false, false
		p.Shape, p.Material, p.Size = Enum.PartType.Cylinder, Enum.Material.Fabric, Vector3.new(1, radius * 2, radius * 2)
		p.CFrame = origin * CFrame.new(0, top - 0.5, 0) * CFrame.Angles(0, 0, math.pi / 2)
		p.Parent = folder
		return p
	end
	local rings = { disc(560, -0.3) }
	for k = #LAWN, 1, -1 do
		table.insert(rings, disc(LAWN[k], -0.05 * k))
	end
	for _, r in rings do
		r.Material = Enum.Material.Neon
	end
	local bed = disc(20.5, 0.03)
	bed.Color = Color3.fromRGB(34, 28, 28) -- under the plaza, for the joints between its slabs

	local sleeve = Instance.new("Part")
	sleeve.Anchored, sleeve.CanCollide, sleeve.CanQuery, sleeve.CanTouch, sleeve.CastShadow = true, false, false, false, false
	sleeve.Shape, sleeve.Material, sleeve.Color = Enum.PartType.Cylinder, Enum.Material.Neon, SLEEVE.colour
	sleeve.Size = Vector3.new(SLEEVE.height, SLEEVE.radius * 2, SLEEVE.radius * 2)
	sleeve.CFrame = origin * CFrame.new(SLEEVE.bottom + Vector3.yAxis * SLEEVE.height / 2) * CFrame.Angles(0, 0, math.pi / 2)
	sleeve.Transparency = 1
	sleeve.Parent = folder

	local colossus: { number }? = nil
	local actors: { { track: { number }, parts: { Piece }, mesh: string, name: string, from: number, till: number } } = {} -- (from, till: see `still`)
	local far, chips = 0, 0
	for _, chunk in parts("Actors") do
		for _, actor in chunk do
			if light and actor.name:match("^SR_Sword%d") then -- every other one that goes into the ground away from the dummy
				local n = #actor.track
				if Vector3.new(actor.track[n - 9], 0, actor.track[n - 7]).Magnitude > LIGHT_FAR then
					far += 1
					if far % 2 == 0 then
						continue
					end
				end
			elseif light and actor.name:sub(1, 7) == "SR_Chip" then
				chips += 1
				if chips % 2 == 0 then
					continue
				end
			end
			local list = pieces(models, actor.mesh)
			for _, pc in list do
				local p = pc.part
				p.Transparency = 1
				for _, name in NO_SHADOW do
					if actor.mesh:sub(1, #name) == name then
						p.CastShadow = false
					end
				end
				if not pc.neon then
					if MATTE[actor.mesh] then
						p.Material = Enum.Material.Fabric
					end
					if actor.mesh:sub(1, 8) == "SR_Cloud" and p:IsA("MeshPart") then -- (its own colour is nearly black)
						p.TextureID, p.Color, p.Material = "", CLOUD, Enum.Material.SmoothPlastic
					end
				end
				p.Parent = folder
			end
			if actor.mesh == "SR_ColBlade" then
				colossus = actor.track
			end
			if #list > 0 then
				table.insert(actors, { track = actor.track, parts = list, mesh = actor.mesh, name = actor.name, from = 0, till = 0 })
			end
		end
	end

	local figures = {}
	for _, cast in { { "Player", player.Character :: Model? }, { "Dummy", target :: Model? } } do
		local key, model = cast[1] :: string, cast[2] :: Model?
		local copy = figure(model)
		local data = Figures[key]
		local hrp = copy and copy:FindFirstChild("HumanoidRootPart") :: BasePart?
		local lower = copy and copy:FindFirstChild("LowerTorso")
		local root = lower and lower:FindFirstChild("Root") :: any
		if copy and data and hrp and root and isJoint(root) then
			local joints = {}
			for name in data do
				local m = copy:FindFirstChild(name, true)
				if name ~= "root" and m and isJoint(m) then
					joints[name] = m
				end
			end
			copy.Parent = folder
			local shape = Instance.new("Highlight") -- black in a silhouette, whatever light is still on it
			shape.FillColor, shape.FillTransparency, shape.OutlineTransparency = Color3.new(), 0, 1
			shape.DepthMode, shape.Enabled, shape.Adornee, shape.Parent = Enum.HighlightDepthMode.Occluded, false, copy, folder
			table.insert(figures, { key = key, shape = shape, model = copy, data = data, hrp = hrp, offset = root.C1 * root.C0:Inverse(), joints = joints, shown = true })
		elseif copy then
			copy:Destroy() -- not an R15 rig: it sits the film out
		end
	end

	folder.Parent = workspace

	local shapes = require(script:WaitForChild("FxShapes")) :: { Fx.Shape }
	local shape, named = shapeBook(shapes)
	local effects, fill = Fx.build(folder, origin, shapes, parts("FxTracks"), shape, IMPORT_TURN, Look.tint, light)
	local look, leave = Look.enter(folder, origin, overlay, function(name)
		local p, _, size = named(name .. "_0")
		return p, size
	end, function(lawnColour, fieldColour)
		for k, r in rings do
			r.Color = fieldColour:Lerp(lawnColour, (k - 1) / (#rings - 1))
		end
	end)
	local cards = Cards.build(overlay, require(script:WaitForChild("FxCards")), named, IMPORT_TURN)
	local fade = Instance.new("Frame") -- in (the figures take their first pose a frame late) and out, over the last 0.3 s
	fade.Size, fade.BorderSizePixel, fade.BackgroundColor3, fade.BackgroundTransparency, fade.ZIndex = UDim2.fromScale(1, 1), 0, INK, 1, 4
	fade.Parent = overlay

	local landings = {} -- where each sword of the rain goes into the ground, and when: the first sample where it is as it stays
	for _, a in actors do
		if a.name:match("^SR_Sword%d") then
			local stays = Vector3.zero
			for i = 0, #a.track - 1, 12 do
				if a.track[i + 2] % 2 == 1 then
					stays = Vector3.new(a.track[i + 3], a.track[i + 4], a.track[i + 5])
				end
			end
			for i = 0, #a.track - 1, 12 do
				local at = Vector3.new(a.track[i + 3], a.track[i + 4], a.track[i + 5])
				if a.track[i + 2] % 2 == 1 and (at.Y < 4 or (at - stays).Magnitude < 0.02) then
					local _, eye = pose(Camera.track, a.track[i + 1])
					table.insert(landings, { frame = a.track[i + 1], at = at, far = (eye.Position - at).Magnitude })
					break
				end
			end
		end
	end
	local sound = Score.build(folder, origin, landings)
	local aura = if figures[1] and figures[1].key == "Player" then Aura.build(folder, figures[1].model :: any, light) else function() end

	local warm: { MeshPart } = {}
	for i in shapes do
		local src = shape(i)
		if src then
			local p = src:Clone()
			p.Size, p.CFrame = Vector3.one * 0.2, origin * CFrame.new((i % 15 - 7) * 0.3, 1.6 + i // 15 * 0.25, -2)
			p.Parent = folder
			table.insert(warm, p)
		end
	end

	local kept: { string }? = nil -- `keep` a frame ago
	local camera = workspace.CurrentCamera
	local home = if player.Character then player.Character:GetPivot() else camera.CFrame
	local moved: { BasePart } = {}
	local frames: { CFrame } = {}
	local last = Camera.first + Camera.frames - 1
	local function film(t: number)
		if t >= 0 and warm[1] then
			for _, p in warm do
				p.CFrame = AWAY -- (kept, so what was got ready stays)
			end
			table.clear(warm)
		elseif t < 0 then
			fill(FILL)
		end
		local frame = math.clamp(Camera.first + t * FPS, Camera.first, last)
		local whole = math.floor(frame + 1e-6)

		local _, eye, view = pose(Camera.track, frame)
		camera.CFrame = origin * eye
		camera.Focus = if frame < HOME then origin * FOCUS else home
		local screen = overlay.AbsoluteSize -- (the camera's ViewportSize leaves a phone's notch out)
		local wide = screen.X / math.max(screen.Y, 1)
		local fov = view.X
		if wide < WIDE then -- a tablet: half of what it would lose at the sides it gets back, with a bit more above and below
			fov = math.deg(2 * math.atan(math.tan(math.rad(fov / 2)) * math.sqrt(WIDE / wide)))
		end
		camera.FieldOfView = fov
		local blade = CFrame.identity
		if colossus then
			local _, at = pose(colossus, frame)
			blade = at
		end
		local frameLook = look(frame, origin * eye, blade * Vector3.new(0, -90.5, 0))
		local keep = frameLook and frameLook.keep -- a silhouette: these and the figures, black on white
		local bare = if keep then 1 else 0
		bed.Transparency = bare
		for _, r in rings do
			r.Transparency = bare
		end
		sleeve.Transparency = if whole >= SLEEVE.from and whole <= SLEEVE.to then 0 else 1
		sleeve.Color = if keep then Look.neon(255, 255, 255) else SLEEVE.colour

		table.clear(moved)
		table.clear(frames)
		local same = keep == kept
		kept = keep
		for _, a in actors do -- (a tenth of them moves at most)
			if same and frame >= a.from and frame < a.till then
				continue
			end
			a.from, a.till = still(a.track, frame)
			local here, cf, s = pose(a.track, frame)
			if here and keep then
				here = false
				for _, name in keep do
					here = here or a.mesh:sub(1, #name) == name or a.name:sub(1, #name) == name
				end
			end
			for _, pc in a.parts do
				local shown = here and not (keep and pc.neon)
				if shown ~= pc.shown then
					pc.part.Transparency = if shown then 0 else 1
					pc.shown = shown
				end
				if shown then
					if s ~= pc.scale then
						pc.part.Size = pc.size * s
						pc.scale = s
					end
					table.insert(moved, pc.part)
					table.insert(frames, origin * cf * CFrame.new(pc.centre * s) * IMPORT_TURN)
				end
			end
		end
		workspace:BulkMoveTo(moved, frames, Enum.BulkMoveMode.FireCFrameChanged)

		for _, f in figures do
			local shown, cf = pose(f.data.root, frame)
			f.shape.Enabled = keep ~= nil
			if shown ~= f.shown then
				f.model.Parent = if shown then folder else nil
				f.shown = shown
			end
			if shown then
				f.hrp.CFrame = origin * cf * f.offset
				for name, m: any in f.joints do
					local _, turn = pose(f.data[name], frame)
					m.Transform = turn.Rotation
				end
			end
		end

		aura(frame, origin * eye, fov, keep ~= nil, wide)
		effects(frame, origin * eye, if not keep then nil elseif (frameLook :: any).fx then "sky" else "all")
		cards(if t < 0 then -1 else whole)
		sound(t)
		fade.BackgroundTransparency = math.min(1 - math.clamp((frame - (last - 9)) / 9, 0, 1), math.clamp((frame - Camera.first - 2) / 4, 0, 1))
	end
	return folder, film, leave
end

return Film
