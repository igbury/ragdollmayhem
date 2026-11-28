--!strict
-- The update's release time: until then its new weapons, powers, serums, medic tools and rides stay
-- locked (shared/Progression), Downtown's cyclists stay home (server/BikeRiders) and a countdown shows
-- (client/ReleaseCountdown). Server and client read the same clock (GetServerTimeNow), so the place
-- can be published early and everything opens on its own at the same second everywhere.

local Release = {}

Release.AT = 1795885200 -- 2026-11-28 18:00 Polish time (17:00 UTC)
Release.LOCKED_TEXT = "18:00 UPDATE"

-- what the update adds that waits for Release.AT (weapon ids, rides)
Release.NEW = {}
for _, id in {
	"Balloon", "BalloonGun", "Bandage", "Cast", "CosmicPower", "DeathSyringe", "ExplosiveSyringe", "FireSyringe",
	"FlameBeam", "FlameOn", "GiantSyringe", "Grapple", "Gravgun", "GroundSlam", "HealSyringe", "HeliumSyringe",
	"JellySyringe", "LaserVisor", "LeafBlower", "Shield", "ShrinkSyringe", "SleepSyringe", "SpeedSyringe",
	"WebShot", "ZombieSyringe", "Bike", "Scooter",
} do
	Release.NEW[id] = true
end

-- seconds until the release (0 once it is out)
function Release.left(): number
	return math.max(0, Release.AT - workspace:GetServerTimeNow())
end

function Release.out(): boolean
	return Release.left() <= 0
end

-- whether `id` still waits for the release
function Release.waits(id: string): boolean
	return Release.NEW[id] == true and not Release.out()
end

return Release
