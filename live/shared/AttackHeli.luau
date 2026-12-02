--!strict
-- What the server (server/AttackHeli) and the clients (client/AttackHeli) both know of the attack helicopter: its
-- places and its weapons. Model space: studs, ground at y 0, front toward -Z, the origin midway between its wheels
-- (assets/attack_heli/pivots.json has it under the rotor: `UNDER` is there).

local UNDER = Vector3.new(0, 0, -15.5) -- assets/attack_heli/install.luau the same

local AttackHeli = {
	UNDER = UNDER,
	CHASSIS = { size = Vector3.new(6, 6.4, 24), at = Vector3.new(0, 6.2, 1) + UNDER },
	GUN = Vector3.new(0, 2.5, -8.393) + UNDER, -- the chin gun's joint
	MUZZLE = Vector3.new(0, -0.714, -6.43), -- from that joint, the gun straight ahead
	TADS = Vector3.new(0, 5.071, -16.071) + UNDER, -- the sight on the nose
	POD = Vector3.new(8.286, 3.893, -1) + UNDER, -- the right hand rocket pod's mouth (the left one mirrors it)

	-- Calibration knobs.
	SHELL_EVERY = 0.13, -- seconds between the gun's shells
	SHELL_RANGE = 700, -- studs
	SALVO = 4, -- rockets a pull, from the two pods in turn
	SALVO_GAP = 0.14, -- seconds between them
	SALVO_RELOAD = 2.6, -- and from one salvo to the next
	MISSILES = 8, -- on its racks
	MISSILE_EVERY = 0.7, -- seconds between two of them
	MISSILE_BACK = 12, -- seconds until a new one hangs where one was fired
	AIM_RANGE = 1200, -- studs: a point aimed at farther off than this is not the client's
}

local GUN_YAW, GUN_DOWN, GUN_UP = math.rad(84), math.rad(-30), math.rad(10) -- how far the gun turns
local BEND = math.rad(20) -- a shell goes at what the sight is on if the gun points this near it
local GUN = AttackHeli.GUN - AttackHeli.CHASSIS.at

-- The gun's yaw and pitch toward `at` (the chassis's space), as far as it turns, and whether it can fire there.
function AttackHeli.aim(at: Vector3): (number, number, boolean)
	local to = at - GUN
	local yaw, pitch = math.atan2(-to.X, -to.Z), math.atan2(to.Y, math.sqrt(to.X * to.X + to.Z * to.Z))
	local y, p = math.clamp(yaw, -GUN_YAW, GUN_YAW), math.clamp(pitch, GUN_DOWN, GUN_UP)
	return y, p, math.abs(yaw - y) < BEND and math.abs(pitch - p) < BEND
end

-- Where the muzzle is (world) with the gun of the helicopter whose chassis is at `cf` turned like that.
function AttackHeli.muzzle(cf: CFrame, yaw: number, pitch: number): Vector3
	return (cf * CFrame.new(GUN) * CFrame.Angles(0, yaw, 0) * CFrame.Angles(pitch, 0, 0) * CFrame.new(AttackHeli.MUZZLE)).Position
end

return AttackHeli
