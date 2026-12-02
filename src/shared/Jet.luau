--!strict
-- What the server (server/Jet) and the clients (client/Jet) both know of the fighter jet: its places and its weapons.
-- Model space: studs, front toward -Z, ground at y 0 under the ventral fins' tips (assets/stealth_jet/pivots.json has
-- the origin mid-fuselage: `UP` over them, its install.luau the same).

-- The whole jet is built at this fraction of the model (assets/stealth_jet): server/Jet shrinks its copy of
-- ServerStorage.Jet about the origin, and every place here and there is in the full-size model's studs times it.
local SCALE = 0.45
local UP = Vector3.new(0, 6.2, 0) * SCALE

local Jet = {
	SCALE = SCALE,
	UP = UP,
	CHASSIS = { size = Vector3.new(8, 5, 64) * SCALE, at = Vector3.new(0, 0, -2) * SCALE + UP },
	GUN = Vector3.new(-2.2, 0.8, -26) * SCALE + UP, -- the cannon's muzzle, by the cockpit on the left
	BAY = Vector3.new(0, -3.1, 1.6) * SCALE + UP, -- the weapon bay under the belly: bombs and missiles drop out here

	-- Calibration knobs.
	SHELL_EVERY = 0.09, -- seconds between the cannon's shells
	CONE = math.rad(14), -- the cannon fires at the sight within this far of the nose, else straight ahead
	SALVO_RELOAD = 1.4, -- seconds between bombs (client/AttackHeli calls them the salvo)
	MISSILES = 4, -- in the bays
	MISSILE_EVERY = 0.6, -- seconds between two of them
	MISSILE_BACK = 10, -- seconds until a fired one is back in the bay
	AIM_RANGE = 1500, -- studs: a point aimed at farther off than this is not the client's
}

-- client/AttackHeli's question of a gun (yaw, pitch, can it fire): the cannon is fixed and always fires (Jet.shot aims it).
function Jet.aim(_: Vector3): (number, number, boolean)
	return 0, 0, true
end

-- The muzzle (world) of the jet whose chassis is at `cf`, and the way a shell goes: at `target` when it is near the nose's line.
function Jet.shot(cf: CFrame, target: Vector3): (Vector3, Vector3)
	local from = (cf * CFrame.new(Jet.GUN - Jet.CHASSIS.at)).Position
	local to = target - from
	return from, if to.Magnitude > 1 and to.Unit:Dot(cf.LookVector) > math.cos(Jet.CONE) then to.Unit else cf.LookVector
end

return Jet
