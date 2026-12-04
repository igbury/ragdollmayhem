-- Weapon models without any uploaded asset: the geometry lives in the sibling data modules
-- (exported from assets/weapons/weapons.blend by assets/weapons/export.py) and is turned into
-- MeshParts here with EditableMesh. Colours are per face, so the part itself stays white SmoothPlastic.
--
-- A Play client may only keep 8 EditableMeshes alive (whatever their size), and a MeshPart goes
-- blank when its EditableMesh is destroyed. So:
--  * create(id): one EditableMesh per weapon, shared by every part made from it, freed once the
--    last of those parts is destroyed (callers must :Destroy() what they stop using);
--  * icon(id): every weapon in a few atlas EditableMeshes (weapons stacked SPACING apart on Y,
--    ATLAS_CAP triangles per atlas), for ViewportFrames, where the camera only frames one of them.
-- What the player holds comes first (create's `keep`): the rest (disasters, dummies' guns, throws, others'
-- gloves) gets a mesh only while the atlases and HAND more would still fit, and if the client is refused
-- one all the same, the least important of the rest gives up its own (evict).
local AssetService = game:GetService("AssetService")

local WeaponMeshes = {}

local SPACING = 12
local GLOW = { Lightsaber = Color3.fromRGB(110, 200, 255) } -- weapons that give off light (create)
-- Items that share another's mesh with some of its moving pieces recoloured: id = { data module, piece -> colour }.
-- The syringes' serum is the "Liquid" piece of Syringe (assets/weapons/comic_weapons.py).
local VARIANTS = {
	DeathSyringe = { data = "Syringe", tint = { Liquid = Color3.fromRGB(150, 40, 230) } },
	HealSyringe = { data = "Syringe", tint = { Liquid = Color3.fromRGB(255, 70, 110) } },
	SleepSyringe = { data = "Syringe", tint = { Liquid = Color3.fromRGB(70, 90, 220) } },
	SpeedSyringe = { data = "Syringe", tint = { Liquid = Color3.fromRGB(190, 240, 40) } },
	JellySyringe = { data = "Syringe", tint = { Liquid = Color3.fromRGB(255, 130, 210) } },
	HeliumSyringe = { data = "Syringe", tint = { Liquid = Color3.fromRGB(140, 225, 255) } },
	ShrinkSyringe = { data = "Syringe", tint = { Liquid = Color3.fromRGB(250, 235, 60) } },
	GiantSyringe = { data = "Syringe", tint = { Liquid = Color3.fromRGB(255, 150, 30) } },
	FireSyringe = { data = "Syringe", tint = { Liquid = Color3.fromRGB(255, 70, 0) } },
	ExplosiveSyringe = { data = "Syringe", tint = { Liquid = Color3.fromRGB(40, 40, 40) } },
	ZombieSyringe = { data = "Syringe", tint = { Liquid = Color3.fromRGB(90, 255, 60) } },
}
-- Textured weapons uploaded as meshes (assets/weapons/export_textured.py): they cost no EditableMesh.
-- lo, hi: the mesh's box round its origin (the grip), which is also the part's CFrame. pieces: parts
-- carried along (no texture: neon in `glow`, or `glass` with its transparency and `color`), `at` their pivot, moved by
-- pose(); `centre`: their middle when the pivot is not (pieceCentre).
local UPLOADED = {
	Railgun = {
		mesh = 80180966818959, texture = 98600310581954,
		lo = Vector3.new(-0.193, -0.268, -2.589), hi = Vector3.new(0.193, 0.964, 1.804),
		pieces = { Core = { mesh = 136931411125307, glow = Color3.fromRGB(255, 30, 142), at = Vector3.zero } },
	},
	GrenadeLauncher = {
		mesh = 83231353962072, texture = 133691906450402,
		lo = Vector3.new(-0.392, -0.232, -2.089), hi = Vector3.new(0.392, 1.164, 1.089),
		pieces = { Drum = { mesh = 83951934685776, texture = 133691906450402, at = Vector3.new(0, 0.482, -0.946) } },
	},
	NailGun = { -- (the gauge with it: nothing on it moves)
		mesh = 135348629640878, texture = 111872334439149,
		lo = Vector3.new(-0.2, -0.638, -0.977), hi = Vector3.new(0.2, 0.607, 0.334),
	},
	-- one model (assets/raygun), two textures; the glow: lens, power ring, side cores (assets 74232153221044, 114053130841845)
	ShrinkRay = {
		mesh = 93352988859677, texture = 98070557457272,
		lo = Vector3.new(-0.572, -0.307, -1.609), hi = Vector3.new(0.572, 1.372, 1.214),
		pieces = {
			Lens = { mesh = 121061974885512, glow = Color3.fromRGB(56, 182, 255), at = Vector3.zero },
			Ring = { mesh = 124692385134342, glow = Color3.fromRGB(210, 240, 255), at = Vector3.zero },
			Core = { mesh = 104962676958909, glow = Color3.fromRGB(127, 230, 255), at = Vector3.zero },
		},
	},
	GrowRay = {
		mesh = 93352988859677, texture = 85826863646072,
		lo = Vector3.new(-0.572, -0.307, -1.609), hi = Vector3.new(0.572, 1.372, 1.214),
		pieces = {
			Lens = { mesh = 121061974885512, glow = Color3.fromRGB(255, 74, 46), at = Vector3.zero },
			Ring = { mesh = 124692385134342, glow = Color3.fromRGB(255, 217, 200), at = Vector3.zero },
			Core = { mesh = 104962676958909, glow = Color3.fromRGB(255, 180, 58), at = Vector3.zero },
		},
	},
	-- assets/riftgun, group asset 116418481141941: the glow is recoloured to the rift fired last (client/Rifts),
	-- the glass is see-through (`glass`: its transparency)
	RiftGun = {
		mesh = 100594215449139, texture = 74958012305015,
		lo = Vector3.new(-0.5, -0.201, -2.086), hi = Vector3.new(0.503, 0.732, 0.661),
		pieces = {
			Glow = { mesh = 113029940075425, glow = Color3.fromRGB(28, 232, 255), at = Vector3.zero },
			Glass = { mesh = 90855464820468, glass = 0.65, at = Vector3.zero },
		},
	},
	Extinguisher = {
		mesh = 76753302653779, texture = 92290113214980,
		lo = Vector3.new(-0.866, -1.85, -0.359), hi = Vector3.new(0.303, 0.296, 0.359),
	},
	Binoculars = {
		mesh = 72798429279573, texture = 108458434290001,
		lo = Vector3.new(-0.435, -0.162, -0.385), hi = Vector3.new(0.435, 0.162, 0.383),
	},
	Magnet = { -- (assets/magnet, group model 123295098153923): origin at the bend's bottom, poles up
		mesh = 121810891091394, texture = 72177756967472,
		lo = Vector3.new(-0.593, -0.022, -0.2), hi = Vector3.new(0.593, 1.379, 0.2),
	},
	-- the comic packs (assets/firearms, melee, specials) in place of the old weapons.blend ones; the pieces are client/Inspect's
	Handgun = {
		mesh = 90567409012146, texture = 76276215329832,
		lo = Vector3.new(-0.129, -0.363, -1.047), hi = Vector3.new(0.129, 0.531, 0.303),
		pieces = {
			Slide = { mesh = 127196819466446, texture = 76276215329832, at = Vector3.new(0, 0.471, 0.207), centre = Vector3.new(0, 0.489, -0.411) },
			Mag = { mesh = 128927924801000, texture = 76276215329832, at = Vector3.new(0, 0.205, -0.06), centre = Vector3.new(0, -0.064, 0.039) },
		},
	},
	Rifle = {
		mesh = 139866183646572, texture = 111751678482986,
		lo = Vector3.new(-0.171, -0.563, -2.605), hi = Vector3.new(0.108, 0.559, 1.143),
	},
	Revolver = {
		mesh = 87207673431025, texture = 89946271119422,
		lo = Vector3.new(-0.091, -0.264, -1.291), hi = Vector3.new(0.091, 0.453, 0.188),
		pieces = { Cylinder = { mesh = 134566877678133, texture = 89946271119422, at = Vector3.new(0, 0.265, -0.375) } },
	},
	Shotgun = {
		mesh = 78216096206209, texture = 98718980133759,
		lo = Vector3.new(-0.091, -0.325, -2.639), hi = Vector3.new(0.091, 0.377, 1.089),
		pieces = { Pump = { mesh = 127958527775856, texture = 98718980133759, at = Vector3.new(0, 0.091, -1.689) } },
	},
	Sniper = {
		mesh = 95407333618252, texture = 85662744504296,
		lo = Vector3.new(-0.271, -0.35, -3.801), hi = Vector3.new(0.158, 0.792, 1.302),
	},
	Axe = {
		mesh = 75783581522835, texture = 131217259434548,
		lo = Vector3.new(-0.072, -0.67, -0.518), hi = Vector3.new(0.072, 2.35, 0.463),
	},
	Bat = {
		mesh = 104929368559853, texture = 116392608815315,
		lo = Vector3.new(-0.154, -0.585, -0.154), hi = Vector3.new(0.154, 2.907, 0.154),
	},
	Spear = {
		mesh = 134951904035777, texture = 133614586295276,
		lo = Vector3.new(-0.064, -2.057, -0.145), hi = Vector3.new(0.064, 3.333, 0.145),
	},
	Katana = {
		mesh = 131003035468882, texture = 136847497911535,
		lo = Vector3.new(-0.166, -0.629, -0.18), hi = Vector3.new(0.166, 3.752, 0.18),
	},
	Bow = {
		mesh = 94179878049110, texture = 111651201660908,
		lo = Vector3.new(-0.08, -1.547, -0.833), hi = Vector3.new(0.191, 1.547, 1.286),
	},
	Harpoon = {
		mesh = 81959953480857, texture = 91654569198895,
		lo = Vector3.new(-0.22, -0.584, -2.736), hi = Vector3.new(0.22, 1.346, 0.619),
	},
	Boilgun = { -- the toy water gun: its tank is see-through purple
		mesh = 113536934315972, texture = 79386708716498,
		lo = Vector3.new(-0.243, -0.348, -1.134), hi = Vector3.new(0.243, 0.83, 0.761),
		pieces = { Tank = { mesh = 97273832818093, glass = 0.35, color = Color3.fromRGB(175, 55, 225), at = Vector3.new(0, 0.401, 0.088) } },
	},
	Frostgun = {
		mesh = 71920167779002, texture = 123101929194694,
		lo = Vector3.new(-0.287, -0.455, -2.023), hi = Vector3.new(0.287, 1.292, 0.601),
	},
}
local uploaded = {} -- [id] = the built part, kept for cloning | true (being built)
local copies = setmetatable({}, { __mode = "k" }) -- [a part made from UPLOADED] = its id

local function dataOf(id: string): ModuleScript?
	local variant = VARIANTS[id]
	return script:FindFirstChild(if variant then variant.data else id) :: ModuleScript?
end

-- noOutline: skip the comic outline shell (the pure black faces), which doubles every weapon's
-- triangles; each icon atlas must stay under the 20k cap.
-- tint: piece name -> colour for that piece's faces (VARIANTS); its outline stays black.
local function fill(mesh: EditableMesh, data, offset: Vector3, noOutline: boolean?, tint: { [string]: Color3 }?)
	local v, n, c = {}, {}, {}
	local tinted = {} -- vertex id -> the colour id its piece is tinted with
	for name, color in tint or {} do
		local id = mesh:AddColor(color, 1)
		for _, i in (data.p and data.p[name] or { v = {} }).v do
			tinted[i] = id
		end
	end
	local black = {}
	for i = 1, #data.c, 3 do
		black[(i + 2) // 3] = data.c[i] == 0 and data.c[i + 1] == 0 and data.c[i + 2] == 0
	end
	for i = 1, #data.v, 3 do
		table.insert(v, mesh:AddVertex(Vector3.new(data.v[i], data.v[i + 1], data.v[i + 2]) + offset))
	end
	for i = 1, #data.n, 3 do
		table.insert(n, mesh:AddNormal(Vector3.new(data.n[i], data.n[i + 1], data.n[i + 2])))
	end
	for i = 1, #data.c, 3 do
		table.insert(c, mesh:AddColor(Color3.new(data.c[i], data.c[i + 1], data.c[i + 2]), 1))
	end
	local shaded = {} -- [colour index * 100 + shade] = a colour id: data.t, the folds' shade per vertex (assets/weapons/glove.py)
	local function shade(color: number, vertex: number): number
		local t = data.t[vertex]
		local key = color * 100 + t
		if not shaded[key] then
			local at = color * 3 - 2
			shaded[key] = mesh:AddColor(Color3.new(data.c[at] * t / 16, data.c[at + 1] * t / 16, data.c[at + 2] * t / 16), 1)
		end
		return shaded[key]
	end
	local f = data.f
	for i = 1, #f, 7 do
		if noOutline and black[f[i + 6]] then
			continue
		end
		local face = mesh:AddTriangle(v[f[i]], v[f[i + 1]], v[f[i + 2]])
		mesh:SetFaceNormals(face, { n[f[i + 3]], n[f[i + 4]], n[f[i + 5]] })
		local color = if black[f[i + 6]] then c[f[i + 6]] else tinted[f[i]] or c[f[i + 6]]
		if data.t and not black[f[i + 6]] then
			mesh:SetFaceColors(face, { shade(f[i + 6], f[i]), shade(f[i + 6], f[i + 1]), shade(f[i + 6], f[i + 2]) })
		else
			mesh:SetFaceColors(face, { color, color, color })
		end
	end
	return v, n
end

-- The moving pieces of a built mesh: [name] = { verts = {{id, pos}}, normals = {{id, n}}, centre }.
local function pieces(data, v, n)
	local out = {}
	for name, p in data.p or {} do
		local piece = { verts = {}, normals = {}, centre = Vector3.zero }
		local lo, hi = Vector3.one * math.huge, -Vector3.one * math.huge
		for _, i in p.v do
			local pos = Vector3.new(data.v[i * 3 - 2], data.v[i * 3 - 1], data.v[i * 3])
			table.insert(piece.verts, { v[i], pos })
			lo, hi = lo:Min(pos), hi:Max(pos)
		end
		for _, i in p.n do
			table.insert(piece.normals, { n[i], Vector3.new(data.n[i * 3 - 2], data.n[i * 3 - 1], data.n[i * 3]) })
		end
		piece.centre = (lo + hi) / 2
		out[name] = piece
	end
	return out
end

local function bounds(data): (Vector3, Vector3)
	local lo, hi = Vector3.one * math.huge, -Vector3.one * math.huge
	for i = 1, #data.v, 3 do
		local p = Vector3.new(data.v[i], data.v[i + 1], data.v[i + 2])
		lo, hi = lo:Min(p), hi:Max(p)
	end
	return lo, hi
end

local function meshPart(mesh: EditableMesh, name: string): MeshPart
	local part = AssetService:CreateMeshPartAsync(Content.fromObject(mesh), { CollisionFidelity = Enum.CollisionFidelity.Box })
	part.Name = name
	part.Material = Enum.Material.SmoothPlastic
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	return part
end

-- The weapon's bounding box (min, max corners) relative to its origin (the grip), in the mesh's
-- own space; a part from create() has its CFrame at that origin, not at the box centre.
local boxes = {}
function WeaponMeshes.bounds(id: string): (Vector3?, Vector3?)
	if UPLOADED[id] then
		return UPLOADED[id].lo, UPLOADED[id].hi
	end
	local data = dataOf(id)
	if not data then
		return nil, nil
	end
	boxes[id] = boxes[id] or { bounds(require(data)) }
	return boxes[id][1], boxes[id][2]
end

-- [id] = { part, mesh, users, kept (the users that are the player's own), extra (not a weapon) } | true (being built); nil again after a failure, so a later call retries (the 8-mesh budget may have freed up)
local live = {}

local BUDGET = 8 -- EditableMeshes a client may keep alive
local HAND = 1 -- kept free for the weapon in hand
local atlasCount = 3 -- the icon atlases (kept free for them until they are built)

-- whether someone else's weapon or a disaster may take a mesh now
local function room(): boolean
	local all, own = 1, 0
	for id, entry in live do
		all += 1
		if entry ~= true and entry.kept > 0 and id ~= "BoxingGloves" and id ~= "BoxingGloveLeft" then
			own += 1 -- part of HAND already
		end
	end
	return all + atlasCount + math.max(0, HAND - own) <= BUDGET
end

local function free(id: string)
	local entry = live[id]
	live[id] = nil
	entry.part:Destroy()
	entry.mesh:Destroy()
end

-- Takes the mesh of something that is not the player's own, disasters first; false when there is none.
local function evict(): boolean
	local victim
	for id, entry in live do
		if entry ~= true and entry.kept == 0 and (not victim or entry.extra) then
			victim = id
		end
	end
	if victim then
		free(victim) -- (the parts made from it go blank)
	end
	return victim ~= nil
end

-- `build(mesh)` with a new EditableMesh, or nil and why not; `first`: others' meshes make way for it. Yields.
local function withMesh(first: boolean, build: (EditableMesh) -> ()): (EditableMesh?, any)
	while true do
		local mesh
		local ok, err = pcall(function()
			mesh = AssetService:CreateEditableMesh() -- may be refused: an error, or nil
			build(assert(mesh, "no EditableMesh left"))
		end)
		if ok then
			return mesh, nil
		end
		if mesh then
			mesh:Destroy()
		end
		if not first or not evict() then
			return nil, err
		end
	end
end

-- The UPLOADED weapon as a new part, its pieces welded to it (they follow its size and transparency). Yields.
local function copyUploaded(id: string): MeshPart?
	while uploaded[id] == true do
		task.wait()
	end
	local spec = UPLOADED[id]
	if not uploaded[id] then
		uploaded[id] = true
		local ok, result = pcall(function()
			local function build(piece, name: string): MeshPart
				local part = AssetService:CreateMeshPartAsync(Content.fromAssetId(piece.mesh), { CollisionFidelity = Enum.CollisionFidelity.Box })
				part.Name = name
				part.Material = if piece.glow then Enum.Material.Neon elseif piece.glass then Enum.Material.Glass else Enum.Material.SmoothPlastic
				part.Color = piece.glow or piece.color or if piece.glass then Color3.fromRGB(189, 246, 255) else Color3.new(1, 1, 1)
				part.Transparency = piece.glass or 0
				if piece.texture then
					part.TextureContent = Content.fromAssetId(piece.texture)
				end
				part.Anchored, part.CanCollide, part.CanQuery, part.CanTouch, part.CastShadow = true, false, false, false, false
				return part
			end
			local body = build(spec, id)
			for name, piece in spec.pieces or {} do
				local part = build(piece, name)
				part.Massless = true
				part.CFrame = CFrame.new(piece.at)
				local weld = Instance.new("Weld")
				weld.Part0, weld.Part1, weld.C0 = body, part, CFrame.new(piece.at)
				weld.Parent = part
				part.Parent = body
				part.Anchored = false
			end
			return body
		end)
		uploaded[id] = if ok then result else nil
		if not ok then
			warn(`WeaponMeshes: {id} failed to load: {result}`)
			return nil
		end
	end
	local body = uploaded[id]:Clone()
	copies[body] = id
	local full = body.Size.X
	body:GetPropertyChangedSignal("Size"):Connect(function()
		local scale = body.Size.X / full
		for _, part in body:GetChildren() do
			local weld = part:IsA("MeshPart") and part:FindFirstChildOfClass("Weld")
			if weld then
				part.Size = uploaded[id][part.Name].Size * scale
				weld.C0 = CFrame.new(spec.pieces[part.Name].at * scale)
			end
		end
	end)
	for _, property in { "Transparency", "LocalTransparencyModifier" } do
		body:GetPropertyChangedSignal(property):Connect(function()
			for _, part in body:GetChildren() do
				if part:IsA("MeshPart") then
					local piece = spec.pieces and spec.pieces[part.Name]
					local glass = property == "Transparency" and piece and piece.glass
					;(part :: any)[property] = if glass then math.max(glass, body.Transparency) else (body :: any)[property]
				end
			end
		end)
	end
	return body
end

-- Returns a new anchored, non-colliding MeshPart for the weapon, or nil if this client can't
-- build one (callers keep their block fallback). The part's origin is the modelled origin (the
-- grip), not the bounding-box centre. Destroy it when done. Yields. `module`: a data module kept
-- elsewhere (client/DisasterMeshes), for a model that is not a weapon (no icon); default: script[id].
-- `keep`: the player's own, in hand: it always gets its mesh, before anything else.
function WeaponMeshes.create(id: string, module: ModuleScript?, keep: boolean?): MeshPart?
	if UPLOADED[id] then
		return copyUploaded(id)
	end
	local data = module or dataOf(id)
	if not data then
		return nil
	end
	while live[id] == true do
		task.wait()
	end
	if live[id] == nil then
		if not keep and not room() then
			return nil
		end
		live[id] = true
		local part, moving
		local mesh, err = withMesh(keep == true, function(mesh)
			local d = require(data)
			moving = pieces(d, fill(mesh, d, Vector3.zero, false, VARIANTS[id] and VARIANTS[id].tint))
			part = meshPart(mesh, id)
		end)
		if not mesh then
			warn(`WeaponMeshes: {id} failed, using blocks: {err}`)
			live[id] = nil
			return nil
		end
		live[id] = { part = part, mesh = mesh, users = 0, kept = 0, extra = module ~= nil, pieces = moving }
	end
	local entry = live[id]
	if not entry then
		return nil
	end
	local clone = entry.part:Clone()
	if GLOW[id] then -- the lightsaber's blade lights up whatever is round it
		local light = Instance.new("PointLight")
		light.Color, light.Range, light.Brightness = GLOW[id], 9, 2
		light.Parent = clone
	end
	entry.users += 1
	entry.kept += if keep then 1 else 0
	clone.Destroying:Once(function()
		entry.users -= 1
		entry.kept -= if keep then 1 else 0
		if entry.users == 0 and live[id] == entry then
			free(id)
		end
	end)
	return clone
end

-- The centre of a moving piece (mesh space), if the weapon's live mesh has one by that name.
function WeaponMeshes.pieceCentre(id: string, name: string): Vector3?
	if UPLOADED[id] then
		local piece = UPLOADED[id].pieces and UPLOADED[id].pieces[name]
		return piece and (piece.centre or piece.at)
	end
	local entry = live[id]
	local piece = type(entry) == "table" and entry.pieces[name]
	return piece and piece.centre or nil
end

-- Moves a piece of the weapon's live mesh (every part made from it) to off * rest, mesh space;
-- CFrame.identity puts it back. Cheap to call every frame: an unchanged pose writes nothing.
function WeaponMeshes.pose(id: string, name: string, off: CFrame)
	if UPLOADED[id] then
		for body, made in copies do
			local part = made == id and body:FindFirstChild(name)
			local weld = part and part:FindFirstChildOfClass("Weld")
			if weld then
				local rest = off * CFrame.new(UPLOADED[id].pieces[name].at)
				weld.C0 = rest.Rotation + rest.Position * (part.Size.X / uploaded[id][name].Size.X)
			end
		end
		return
	end
	local entry = live[id]
	local piece = type(entry) == "table" and entry.pieces[name]
	if not piece or (piece.off and piece.off:FuzzyEq(off, 1e-4)) then
		return
	end
	piece.off = off
	local mesh = entry.mesh
	for _, pair in piece.verts do
		mesh:SetPosition(pair[1], off * pair[2])
	end
	for _, pair in piece.normals do
		mesh:SetNormal(pair[1], off:VectorToWorldSpace(pair[2]))
	end
end

-- The icon atlases: { parts = { MeshPart }, at = { [id] = { part = index, centre, size } } } | true
-- (being built) | false (failed). The weapons are packed first-fit decreasing into atlases of up to ATLAS_CAP triangles (an EditableMesh
-- holds 20k), outline shells left out.
local ATLAS_CAP = 19900
local atlas

-- The triangles fill() adds with noOutline (the pure black ones are the outline shell).
local function visibleTris(data): number
	local black = {}
	for i = 1, #data.c, 3 do
		black[(i + 2) // 3] = data.c[i] == 0 and data.c[i + 1] == 0 and data.c[i + 2] == 0
	end
	local n = 0
	for i = 7, #data.f, 7 do
		if not black[data.f[i]] then
			n += 1
		end
	end
	return n
end

-- A MeshPart for a ViewportFrame, placed so the weapon's bounding-box centre is at the origin,
-- plus that box's size; the rest of the atlas sits SPACING studs and more above / below it. Yields.
function WeaponMeshes.icon(id: string): (MeshPart?, Vector3?)
	if UPLOADED[id] then
		local body = copyUploaded(id)
		if not body then
			return nil
		end
		local lo, hi = UPLOADED[id].lo, UPLOADED[id].hi
		body.CFrame = CFrame.new(-(lo + hi) / 2)
		for name, piece in UPLOADED[id].pieces or {} do -- no physics in a ViewportFrame to carry them
			local part = body:FindFirstChild(name) :: MeshPart
			part:ClearAllChildren()
			part.Anchored = true
			part.CFrame = body.CFrame * CFrame.new(piece.at)
		end
		return body, hi - lo
	end
	while atlas == true do
		task.wait()
	end
	if atlas == nil then
		atlas = true
		local parts, at, meshes = {}, {}, {}
		local ok, result = pcall(function()
			local entries = {} -- { icon id, data module, tint }
			for _, data in script:GetChildren() do
				if data.Name ~= "BoxingGloveLeft" and data.Name ~= "Baton" and data.Name ~= "Syringe" then -- never an icon (the glove's mirror, the cops' baton, the variants' base)
					table.insert(entries, { data.Name, data })
				end
			end
			for id, variant in VARIANTS do
				table.insert(entries, { id, script[variant.data], variant.tint })
			end
			-- first-fit decreasing: the biggest weapons first, each into the first atlas with room, so
			-- the set packs into as few atlases as it can (every atlas is one of the client's 8 meshes)
			-- ponytail: ~57k tris fill 3 atlases with ~2.6k spare; past that a 4th atlas starts
			for _, entry in entries do
				entry.data = require(entry[2])
				entry.tris = visibleTris(entry.data)
			end
			table.sort(entries, function(a, b)
				return a.tris > b.tris
			end)
			local bins = {} -- { used, members }
			for _, entry in entries do
				local bin
				for _, b in bins do
					if b.used + entry.tris <= ATLAS_CAP then
						bin = b
						break
					end
				end
				if not bin then
					bin = { used = 0, members = {} }
					table.insert(bins, bin)
				end
				bin.used += entry.tris
				table.insert(bin.members, entry)
			end
			for index, bin in bins do
				local mesh, err = withMesh(true, function(mesh)
					for k, entry in bin.members do
						local offset = Vector3.new(0, k * SPACING, 0)
						local lo, hi = bounds(entry.data)
						fill(mesh, entry.data, offset, true, entry[3])
						at[entry[1]] = { part = index, centre = offset + (lo + hi) / 2, size = hi - lo }
					end
					parts[index] = meshPart(mesh, "WeaponAtlas")
				end)
				meshes[index] = assert(mesh, err)
			end
			atlasCount = #bins
			return { parts = parts, at = at }
		end)
		if not ok then
			warn(`WeaponMeshes: atlas failed, icons use blocks: {result}`)
			for _, mesh in meshes do
				mesh:Destroy() -- half a set shows nothing and would cost the hand its mesh
			end
			atlasCount = 0
		end
		atlas = ok and result or false
	end
	local spot = atlas and atlas.at[id]
	if not spot then
		return nil
	end
	local part = atlas.parts[spot.part]:Clone()
	part.Name = id
	part.CFrame = CFrame.new(-spot.centre)
	return part, spot.size
end

return WeaponMeshes
