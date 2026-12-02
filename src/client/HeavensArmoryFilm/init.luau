--!strict
-- HEAVEN'S ARMORY's film from the Blender bake (stage 2 of the port, vault card "Finisher - deszcz mieczy"):
-- the camera, the two figures and every stage piece exactly as in assets/finisher/sword_rain.blend, frame by frame.
-- The data beside this module is generated (assets/finisher/bake_film.py, export_game.py; never edit it):
--   Camera, Figures, Actors1..n: tracks of samples, 12 numbers each: frame, flags (1 shown, 2 hold), x, y, z,
--     qx, qy, qz, qw, sx, sy, sz (Roblox axes, studs, the plaza's middle at the origin); a value between two
--     samples is their blend, unless the first holds.
--   Meshes: the pieces of each scene mesh, as imported in Studio from assets/finisher/upload/HeavensArmory.fbx
--     into ReplicatedStorage.HeavensArmory (Agor's import). Without that model there is no baked film: build
--     returns nil and client/HeavensArmory plays its animatic instead.
-- The figures are copies of the player and the target with their joints kept (Motor6Ds, or on newer avatars
-- AnimationConstraints, which have the same C0, C1 and Transform): the root (HumanoidRootPart) is anchored
-- where the bake puts the LowerTorso and each joint's Transform is set every frame, so any avatar's
-- proportions and clothes play the same moves.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Lighting = game:GetService("Lighting")

local Film = {}

local FPS = 30
local INK = Color3.fromRGB(20, 18, 26)
local CREAM = Color3.fromRGB(255, 243, 212)
local WHITE = Color3.new(1, 1, 1)
-- stand-ins for v7's comic cards until stage 3 ports them (film frames, from v7's review): the first blow's
-- black and white, the four cuts through the effect (cream, then black), the slam's black and white (no name
-- card after it: Agor had it taken out)
local CARDS = {
	{ 147, 147, INK }, { 148, 150, WHITE },
	{ 454, 454, CREAM }, { 455, 455, INK }, { 585, 585, CREAM }, { 586, 586, INK },
	{ 732, 732, CREAM }, { 733, 733, INK }, { 1064, 1064, CREAM }, { 1065, 1065, INK },
	{ 965, 965, INK }, { 966, 966, WHITE },
}
local NIGHT_FROM = 160 -- the sky goes dark as the power is let loose
-- Roblox's 3D Importer turns the FBX half a turn about Y (an imported mesh's x and z are the scene's -x and -z;
-- Meshes.luau keeps the scene's axes), so every piece is turned back about its box centre
local IMPORT_TURN = CFrame.Angles(0, math.pi, 0)
local GROUND = Color3.fromRGB(46, 58, 34)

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
	return copy
end

-- The stage and everything on it, built once per film at `origin`; nil without the imported meshes.
-- Returns the folder (destroy it after) and film(t), which puts everything where it is at second t.
function Film.build(player: Player, target: Model, overlay: Frame, origin: CFrame): (Folder?, ((number) -> ())?)
	local models = ReplicatedStorage:FindFirstChild("HeavensArmory")
	if not models then
		return nil, nil
	end
	local Meshes = require(script:WaitForChild("Meshes")) :: any
	local Camera = require(script:WaitForChild("Camera")) :: any
	local Figures = require(script:WaitForChild("Figures")) :: any
	local pieces: { [string]: { { name: string, info: any } } } = {}
	for name, info in Meshes do
		pieces[info.mesh] = pieces[info.mesh] or {}
		table.insert(pieces[info.mesh], { name = name, info = info })
	end

	local folder = Instance.new("Folder")
	folder.Name = "HeavensArmoryStage"
	local ground = Instance.new("Part")
	ground.Anchored, ground.CanCollide, ground.CanQuery, ground.CanTouch = true, false, false, false
	ground.Size, ground.Material, ground.Color = Vector3.new(800, 1, 800), Enum.Material.Grass, GROUND
	ground.CFrame = origin * CFrame.new(0, -0.5, 0)
	ground.Parent = folder

	type Piece = { part: BasePart, centre: Vector3, size: Vector3, scale: Vector3?, shown: boolean? }
	local actors: { { track: { number }, parts: { Piece } } } = {}
	local chunks = {}
	for _, m in script:GetChildren() do
		if m.Name:match("^Actors%d+$") then
			table.insert(chunks, m)
		end
	end
	table.sort(chunks, function(a, b)
		return (tonumber(a.Name:sub(7)) or 0) < (tonumber(b.Name:sub(7)) or 0)
	end)
	for _, chunk in chunks do
		for _, actor in require(chunk) :: any do
			local list: { Piece } = {}
			for _, piece in pieces[actor.mesh] or {} do
				local src = models:FindFirstChild(piece.name, true)
				if src and src:IsA("BasePart") then
					local p = src:Clone()
					p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch = true, false, false, false
					p.Transparency = 1
					if piece.info.neon then
						p.Material, p.Color = Enum.Material.Neon, piece.info.neon
						if p:IsA("MeshPart") then
							p.TextureID = ""
						end
						for _, look in p:GetChildren() do -- the importer may have put the palette on as a SurfaceAppearance
							if look:IsA("SurfaceAppearance") then
								look:Destroy()
							end
						end
					end
					p.Parent = folder
					table.insert(list, { part = p, centre = piece.info.centre, size = piece.info.size })
				end
			end
			if #list > 0 then
				table.insert(actors, { track = actor.track, parts = list })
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
			table.insert(figures, { model = copy, data = data, hrp = hrp, offset = root.C1 * root.C0:Inverse(), joints = joints, shown = true })
		elseif copy then
			copy:Destroy() -- not an R15 rig: it sits the film out
		end
	end

	folder.Parent = workspace

	local card = Instance.new("Frame")
	card.Size, card.BorderSizePixel, card.Visible = UDim2.fromScale(1, 1), 0, false
	card.Parent = overlay

	local camera = workspace.CurrentCamera
	local moved: { BasePart } = {}
	local frames: { CFrame } = {}
	local last = Camera.first + Camera.frames - 1
	local function film(t: number)
		local frame = math.clamp(Camera.first + t * FPS, Camera.first, last)
		local whole = math.floor(frame + 1e-6)

		local _, eye, view = pose(Camera.track, frame)
		camera.CFrame = origin * eye
		camera.FieldOfView = view.X

		table.clear(moved)
		table.clear(frames)
		for _, a in actors do
			local shown, cf, s = pose(a.track, frame)
			for _, pc in a.parts do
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

		Lighting.ClockTime = if whole < NIGHT_FROM then 17.4 else 0
		card.Visible = false
		for _, c in CARDS do
			if whole >= c[1] and whole <= c[2] then
				card.Visible, card.BackgroundColor3, card.BackgroundTransparency = true, c[3], 0
			end
		end
		if whole >= last - 9 then -- the fade out over the last 0.3 s
			card.Visible, card.BackgroundColor3 = true, INK
			card.BackgroundTransparency = 1 - math.clamp((frame - (last - 9)) / 9, 0, 1)
		end
	end
	return folder, film
end

return Film
