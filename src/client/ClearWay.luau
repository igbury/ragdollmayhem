--!strict
-- What moves on another machine is a post to the driver's: it would stop the vehicle dead. This lets the vehicle
-- through it, on this machine only, while the server's ram (or the player's own client) throws it: dummies, other
-- players and bikes; with `all` also every other vehicle and the bricks of whatever breaks (the server breaks them).
-- `group` (default THROUGH): the one they go in, which must not meet what is let through (client/RocketBoots: "Held").

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")

local THROUGH = "CarWheel" -- a group that meets neither "TruckBody" nor "CarDriver" (server/MonsterTruck, PoliceCar)

local ClearWay = {}

-- `clear(where, size)` opens the way in that box, `restore()` puts everything back.
function ClearWay.new(car: Model, all: boolean?, group: string?): ((CFrame, Vector3) -> (), () -> ())
	local into = group or THROUGH
	local through: { [BasePart]: string } = {}
	local params = OverlapParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	local map = workspace:FindFirstChild("Map")
	local function clear(where: CFrame, size: Vector3)
		local list: { Instance } = { workspace:FindFirstChild("Dummies") :: any }
		for _, other in Players:GetPlayers() do
			if other ~= Players.LocalPlayer and other.Character then
				table.insert(list, other.Character)
			end
		end
		for _, other in CollectionService:GetTagged("Car") do
			if other ~= car and (all or other:GetAttribute("Bike")) then
				table.insert(list, other)
			end
		end
		if all and map then
			table.insert(list, map)
		end
		params.FilterDescendantsInstances = list
		for _, p in workspace:GetPartBoundsInBox(where, size, params) do
			local parent = p.Parent :: Instance
			-- a structure (what breaks) is a model with an "Origin" (server/Map); what does not break, and the floor, has none
			local passable = not (map and p:IsDescendantOf(map)) or (parent:IsA("Model") and parent:GetAttribute("Origin") ~= nil)
			if passable and p.CollisionGroup ~= into then -- also what does not collide yet: a ragdoll's limbs do
				through[p] = p.CollisionGroup
				p.CollisionGroup = into
			end
		end
	end
	return clear, function()
		for p, was in through do
			if p.CollisionGroup == into then
				p.CollisionGroup = was
			end
		end
	end
end

return ClearWay
