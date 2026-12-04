--!strict
-- The film's effects (the gloves' SIGNATURE, see init): flat drawings, one a frame of the film, as the approved preview had them
-- (assets/signature/bake_fx.py, trace_fx.py, mesh_fx.py). Many of them lie side by side in one mesh (Drawings): a mesh is moved so that
-- the wanted one stands before the lens the film had at its frame, with its neighbours far out of the picture. Their corners are as far
-- from the lens as the effects were, so bodies pass before and behind them. The meshes are Studio's import of
-- assets/signature/upload/SignatureGlovesFx.fbx, in ReplicatedStorage; without them the film has no effects.
local ContentProvider = game:GetService("ContentProvider")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Armory = require(script.Parent.Parent:WaitForChild("HeavensArmoryFilm"))

type Place = { number } -- which mesh, which drawing in it
type Drawings = { gap: number, row: number, meshes: { { name: string, air: boolean, centre: Vector3, size: Vector3 } }, solid: { [number]: Place }, air: { [number]: Place } }
local Drawings = require(script.Parent:WaitForChild("Drawings")) :: Drawings

local Effects = {}

local HELD_FROM = 195 -- from here on every drawing stands for two frames
local AIR = 0.75 -- how see-through one layer of air is (the drawings have up to three over one another)
local AWAY = Vector3.new(0, 0, 400) -- behind the lens

function Effects.preload()
	local model = ReplicatedStorage:FindFirstChild("SignatureGlovesFx")
	if model then
		ContentProvider:PreloadAsync({ model })
	end
end

-- Returns show(frame, lens: where the film's lens is at a whole frame, now: where it is), or nil: no meshes. `light`: without the air.
function Effects.build(folder: Instance, light: boolean): ((number, (number) -> CFrame, CFrame) -> ())?
	local model = ReplicatedStorage:FindFirstChild("SignatureGlovesFx")
	if not model then
		return nil
	end
	local parts: { [number]: MeshPart } = {}
	for i, mesh in Drawings.meshes do
		local source = model:FindFirstChild(mesh.name, true)
		if source and source:IsA("MeshPart") and not (light and mesh.air) then
			local p = source:Clone()
			p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = true, false, false, false, false
			p.Material, p.Color, p.Transparency, p.Size = Enum.Material.Neon, Color3.new(1, 1, 1), if mesh.air then AIR else 0, mesh.size
			p.Parent = folder
			parts[i] = p
		end
	end

	local up: { [any]: number? } = {} -- which mesh each kind has before the lens
	local at: { [any]: number? } = {} -- and for which frame
	return function(frame: number, lens: (number) -> CFrame, now: CFrame)
		if frame < 1 then -- behind the opening flash: each is drawn once, so that none comes late
			for i, p in parts do
				p.CFrame = now * CFrame.new(Drawings.meshes[i].centre) * Armory.IMPORT_TURN
			end
			at = {}
			up = {}
			return
		end
		local whole = math.floor(frame + 1e-6)
		if whole >= HELD_FROM then
			whole -= (whole - HELD_FROM) % 2
		end
		for _, kind in { Drawings.solid, Drawings.air } do
			if at[kind] == whole then
				continue
			end
			local first = at[kind] == nil
			at[kind] = whole
			local place = kind[whole]
			local was = up[kind]
			up[kind] = place and place[1]
			if was and was ~= up[kind] and parts[was] then
				parts[was].CFrame = now * CFrame.new(AWAY)
			end
			if first then
				for i, p in parts do
					if Drawings.meshes[i].air == (kind == Drawings.air) then
						p.CFrame = now * CFrame.new(AWAY)
					end
				end
			end
			local p = place and parts[place[1]]
			if place and p then
				local slot = Vector3.new(place[2] % Drawings.row, place[2] // Drawings.row, 0) * Drawings.gap
				p.CFrame = lens(whole) * CFrame.new(Drawings.meshes[place[1]].centre - slot) * Armory.IMPORT_TURN
			end
		end
	end
end

return Effects
