-- Weapon list shared by server (rules) and client (HUD, viewmodel, cooldowns). The order is the
-- order on the hotbar and round the weapon wheel (hold Q), grouped MELEE, RANGED, EXPLOSIVES (keep it so);
-- Q / F / the mouse wheel step through it.
-- kind: gun/melee = instant ray, knife = ray with travel time, thrown = physical projectile,
-- rocket = a flying warhead that blows up on the first thing it meets.
-- dmg scales the body-zone damage of a punch, push is the knockback speed,
-- chip is the radius of map knocked out where it lands.
-- hurt is the kind of injury it leaves on a dummy (see hit() on the server): blunt = bruises and
-- broken bones, bullet = wounds and shattered bones, blade = deep cuts; a blade with
-- dmg >= 4 (the axe, the katana) takes limbs off; a bullet with dmg >= 4 is a heavy round.
-- pellets / spread: a shotgun fires that many rays, each turned off the aim by up to `spread`.
-- hip: from the hip a shot leaves within this many radians of the crosshair; aiming (right
-- mouse) takes it away entirely.
-- tag: the group on the hotbar and wheel (colour), short: the word on a small slot.
-- aimSwing: hold the attack button to pick the swing on a circle: the line's direction is where
-- the blow goes, its length the power (the server scales damage and knockback by it).
return {
	-- the comic set (Crowbar on, in each group): each has its own mechanic in server/Specials (the flamethrower's fire, the
	-- frostgun's freeze, the taser's shock, the lasso's and the harpoon's rope, C4, mines, ...);
	-- knockdown: every blow that lands floors the dummy for that long; spinUp: s of trigger before
	-- the first round; Specials ignores `kind` for the rays it fires itself, the client still uses it.
	-- MELEE
	{ id = "Fists", name = "FISTS", tag = "melee", short = "FIST" },
	{ id = "BoxingGloves", name = "BOXING GLOVES", tag = "melee", short = "BOX", kind = "melee", hurt = "blunt", auto = true, cd = 0.30, range = 9, dmg = 1.6, push = 48,
		-- left click with the block up (right mouse): a heavy left that floors whatever it lands on
		heavy = { id = "BoxingHeavy", equipId = "BoxingGloves", cooldownGroup = "BoxingHeavy", kind = "melee", hurt = "blunt", cd = 0.9, range = 9, dmg = 2, push = 80, knockdown = 2.5 } },
	{ id = "Bat", name = "BASEBALL BAT", tag = "melee", short = "BAT", kind = "melee", aimSwing = true, hurt = "blunt", cd = 0.55, range = 11, dmg = 2.5, push = 90, chip = 2.5 },
	{ id = "Pan", name = "FRYING PAN", tag = "melee", short = "PAN", kind = "melee", aimSwing = true, hurt = "blunt", cd = 0.6, range = 10, dmg = 2, push = 120, chip = 1.5 },
	{ id = "Katana", name = "KATANA", tag = "melee", short = "KTN", kind = "melee", aimSwing = true, hurt = "blade", cd = 0.45, range = 12, dmg = 4, push = 40, chip = 2.5 },
	{ id = "Axe", name = "AXE", tag = "melee", short = "AXE", kind = "melee", aimSwing = true, hurt = "blade", cd = 0.8, range = 11, dmg = 4, push = 45, chip = 3.5 },
	{ id = "Knife", name = "KNIFE", tag = "melee", short = "KNF", kind = "knife", hurt = "blade", cd = 0.6, range = 140, speed = 160, dmg = 3, push = 30,
		slash = { id = "KnifeSlash", equipId = "Knife", cooldownGroup = "Knife", kind = "melee", hurt = "blade", cd = 0.35, range = 9, dmg = 2, push = 24 } },
	{ id = "Crowbar", name = "CROWBAR", tag = "melee", short = "CRW", kind = "melee", aimSwing = true, hurt = "blunt", cd = 0.45, range = 10, dmg = 2, push = 60, chip = 1.5 },
	{ id = "Sledgehammer", name = "SLEDGEHAMMER", tag = "melee", short = "SLDG", kind = "melee", aimSwing = true, hurt = "blunt", cd = 1.1, range = 11, dmg = 4, push = 130, chip = 3.5, knockdown = 2.5 },
	{ id = "Spear", name = "SPEAR", tag = "melee", short = "SPR", kind = "melee", hurt = "blade", cd = 0.75, range = 15, dmg = 3, push = 45 },
	{ id = "Lightsaber", name = "ENERGY SWORD", tag = "melee", short = "ESWD", kind = "melee", aimSwing = true, hurt = "blade", cd = 0.4, range = 12, dmg = 4, push = 30, chip = 1.5 },
	{ id = "Chainsaw", name = "CHAINSAW", tag = "melee", short = "CHNS", kind = "melee", auto = true, hurt = "blade", cd = 0.12, range = 9, dmg = 1.2, push = 6, knockdown = 1 },
	{ id = "Lasso", name = "LASSO", tag = "melee", short = "LSO", kind = "thrown", cd = 1.5, range = 45 },
	-- slavic shield: thrown flat and spinning, it flies `range` studs at `speed`, glances off what it meets
	-- (up to 3 times) and always comes back to the hand; dummies on the way out and back take dmg / push
	-- (server/Specials shieldThrow, client Fx Shield). kind "shield": no generic swing or throw on the client
	{ id = "Shield", name = "SLAVIC SHIELD", tag = "power", short = "SHLD", kind = "shield", cd = 0.4, range = 80, speed = 95, dmg = 2.5, push = 70 },
	-- RANGED
	{ id = "Handgun", name = "HANDGUN", tag = "gun", short = "PSTL", kind = "gun", hurt = "bullet", cd = 0.2, range = 300, dmg = 1.5, push = 22, chip = 1 },
	{ id = "Bow", name = "HUNTER BOW", tag = "gun", short = "BOW", kind = "bow", hurt = "blade", cd = 0.7, range = 260, dmg = 4, push = 35, speed = 190 },
	{ id = "Revolver", name = "REVOLVER", tag = "gun", short = "REV", kind = "gun", hurt = "bullet", cd = 0.75, range = 300, dmg = 4.5, push = 75, chip = 2.2 },
	{ id = "Shotgun", name = "SHOTGUN", tag = "gun", short = "SHTG", kind = "gun", hurt = "bullet", cd = 0.95, range = 110, dmg = 1.3, push = 34, chip = 1.2, pellets = 8, spread = 0.09 },
	{ id = "Rifle", name = "RIFLE", tag = "gun", short = "RFL", kind = "gun", hurt = "bullet", auto = true, cd = 0.09, range = 400, dmg = 1, push = 16, chip = 1 },
	{ id = "Sniper", name = "HEAVY SNIPER", tag = "gun", short = "SNPR", kind = "gun", hurt = "bullet", cd = 1.6, range = 700, dmg = 21, push = 390, chip = 2.5, torsoKill = true }, -- the head bursts (dmg >= 4), the chest or stomach kills outright
	-- railgun: the trigger held for `spinUp` charges it, then one beam goes through everything in line (dummies,
	-- up to 4 walls, each with a hole of `chip` studs) and the charge starts over (server/Specials railgun)
	{ id = "Railgun", name = "RAILGUN", tag = "gun", short = "RAIL", kind = "gun", auto = true, spinUp = 1.1, single = true, cd = 0.1, range = 500, dmg = 12, push = 200, chip = 3 },
	{ id = "Taser", name = "TASER", tag = "gun", short = "TSR", kind = "gun", hurt = "blunt", cd = 1.2, range = 35, dmg = 1, push = 5 },
	{ id = "Frostgun", name = "FROST GUN", tag = "gun", short = "FRST", kind = "gun", cd = 0.8, range = 120, dmg = 1 },
	{ id = "Boilgun", name = "BOIL GUN", tag = "gun", short = "BOIL", kind = "gun", cd = 0.9, range = 30, dmg = 1, push = 35 },
	{ id = "Flamethrower", name = "FLAMETHROWER", tag = "gun", short = "FLAM", kind = "gun", auto = true, cd = 0.1, range = 18, dmg = 2.5 },
	{ id = "Minigun", name = "MINIGUN", tag = "gun", short = "MINI", kind = "gun", auto = true, spinUp = 0.5, hurt = "bullet", cd = 0.06, range = 350, dmg = 0.9, push = 12, chip = 0.8 },
	{ id = "Harpoon", name = "HARPOON", tag = "gun", short = "HARP", kind = "gun", cd = 1.4, range = 120, dmg = 4, speed = 160 },
	-- grapple: the hook bites and reels the shooter in; on a dummy the ride ends in a flying kick (dmg, push)
	{ id = "Grapple", name = "GRAPPLE GUN", tag = "gun", short = "GRPL", kind = "gun", cd = 1.0, range = 160, dmg = 2.5, push = 85, speed = 200 },
	-- gravity gun: click punts what is in front (range, push); right click pulls a body in from `reach` and
	-- holds it at the claws; a click then launches it at `launch` studs/s (server/Specials, client gravity)
	{ id = "Gravgun", name = "GRAVITY GUN", tag = "gun", short = "GRAV", kind = "gun", cd = 0.5, range = 24, dmg = 1.2, push = 120, reach = 70, launch = 170 },
	-- balloon gun: each hit ties a balloon to the limb it struck (server/Specials): one slows a fall,
	-- two hold the body where it is, three and more carry it up
	{ id = "BalloonGun", name = "BALLOON GUN", tag = "gun", short = "BLN", kind = "gun", cd = 0.45, range = 220 },
	-- nail gun: its nails stay in the body; near a wall or the floor they nail the limb to it (server/Specials)
	{ id = "NailGun", name = "NAIL GUN", tag = "gun", short = "NAIL", kind = "gun", hurt = "bullet", auto = true, cd = 0.16, range = 160, dmg = 0.7, push = 10 },
	-- shrink ray (blue) / grow ray (red): no harm; each hit rescales the dummy for good (server/Specials sizeRay):
	-- blue takes a quarter of its first size off (down to a quarter), red adds half its size now (4 times at most)
	{ id = "ShrinkRay", name = "SHRINK RAY", tag = "gun", short = "SHRK", kind = "gun", cd = 0.6, range = 200 },
	{ id = "GrowRay", name = "GROW RAY", tag = "gun", short = "GROW", kind = "gun", cd = 0.6, range = 200 },
	-- rift gun: click opens the cyan rift, right click the violet one, on a flat wall, floor or ceiling; whatever goes
	-- into one comes out of the other at the same speed, turned to face out of it (server/Rifts, client/Rifts).
	-- `alt` is the right mouse's shot (client mouse button 2, server weaponById)
	{ id = "RiftGun", name = "RIFT GUN", tag = "gun", short = "RIFT", kind = "gun", cd = 0.3, range = 400,
		alt = { id = "RiftGunB", equipId = "RiftGun", cooldownGroup = "RiftGun", kind = "gun", cd = 0.3, range = 400 } },
	-- leaf blower: held, a wind cone out to `range` that topples dummies and blows them away at up to
	-- `push` studs/s (server/Specials blow); aimed down, `thrust` studs/s a tick lifts you (client useWeapon)
	{ id = "LeafBlower", name = "LEAF BLOWER", tag = "gun", short = "BLOW", kind = "gun", auto = true, cd = 0.1, range = 24, push = 60, thrust = 24 },
	-- fire extinguisher: held, a cone of foam puts out fires (burning dummies and the floor), and a dummy that
	-- stands in it slips and goes down (server/Specials foam); right mouse + click swings the tank itself
	{ id = "Extinguisher", name = "FIRE EXTINGUISHER", tag = "gun", short = "FOAM", kind = "gun", auto = true, cd = 0.1, range = 20, push = 26,
		heavy = { id = "ExtinguisherBash", equipId = "Extinguisher", cooldownGroup = "ExtinguisherBash", kind = "melee", hurt = "blunt", cd = 0.9, range = 9, dmg = 3, push = 100, chip = 1.5, knockdown = 2 } },
	-- binoculars: right mouse raises them and zooms as the sniper's scope does (client/BinocularView); a click
	-- spots the dummy under the cross: everyone sees it through walls for `spot` s (server/Specials spot)
	{ id = "Binoculars", name = "BINOCULARS", tag = "gun", short = "BINO", kind = "scope", cd = 0.5, range = 900, spot = 15 },
	-- magnet (assets/magnet): held, a cone out to `range` that drops the dummies in it and pulls them in to the
	-- holder at up to `push` studs/s; they hang a few studs in front until it is let go (server/Specials pull)
	{ id = "Magnet", name = "MAGNET", tag = "gun", short = "MAG", kind = "gun", auto = true, cd = 0.1, range = 70, push = 55,
		alt = { id = "MagnetPush", equipId = "Magnet", cooldownGroup = "MagnetPush", kind = "gun", cd = 0.8, range = 40, push = 110 } },
	-- cosmic power: an ability, no weapon in hand: held, a beam of comic cosmic energy from the palm that
	-- holds on the dummy under the crosshair (server/Specials cosmic, client Fx Cosmic)
	{ id = "CosmicPower", name = "COSMIC POWER", tag = "power", short = "CSMC", kind = "gun", auto = true, cd = 0.1, range = 70, dmg = 0.5, push = 20 },
	-- web shot: an ability, no weapon in hand: the web sticks the dummy to the wall behind it (server/Specials web, client Fx Web)
	{ id = "WebShot", name = "WEB SHOT", tag = "power", short = "WEB", kind = "gun", cd = 0.6, range = 90, dmg = 1, push = 0 },
	-- ground slam: an ability: a leap and a hard landing that throws everyone round it (client useWeapon leap, server/Specials groundSlam, client Fx GroundSlam)
	-- laser visor: a power: the silver visor goes on your head while it is out (server/Specials wearVisor); held,
	-- short green laser bolts from its slit that knock and scorch the dummy under the crosshair (server/Specials visorLaser, client Fx Laser)
	{ id = "LaserVisor", name = "LASER VISOR", tag = "power", short = "LZR", kind = "gun", auto = true, cd = 1, range = 150, dmg = 6, push = 40, burn = 2 },
	-- super nova (id FlameOn): a power: you burn all over while it is out (server/Specials flameSuit), and what you touch
	-- catches fire. Double jump: fly, Superman style (client/FlameFlight); double jump again: land.
	-- Click: a dummy within `punch` studs in front is struck with a burning fist, else a fireball flies
	-- at `speed` (a fiery blast of `blast` studs where it lands, knocking `crater` studs of blocks apart);
	-- flying it is always the fireball. Right mouse, held: a
	-- flame beam from the right hand (`beam`) that leaves scorch marks for 30 s where it licks. (server/Specials flameOn / flameBeam, client Fx Fireball / FlameBeam)
	{ id = "FlameOn", name = "SUPER NOVA", tag = "power", short = "NOVA", kind = "gun", cd = 0.4, range = 200, speed = 110, dmg = 3, push = 60, punch = 9, blast = 6, crater = 4,
		beam = { id = "FlameBeam", equipId = "FlameOn", cooldownGroup = "FlameBeam", kind = "gun", auto = true, cd = 0.1, range = 60, dmg = 1.2, push = 10 } },
	{ id = "GroundSlam", name = "GROUND SLAM", tag = "power", short = "SLAM", kind = "gun", cd = 1.6, range = 14, dmg = 20, push = 55, leap = 75 },
	-- jetpack (assets/jetpack_industrial): on the back while it is out, the fists free (no kind); jump held in the air
	-- thrusts up for `fuel` s, filled back `refill` times as fast on the ground; ragdolled while flying it blows
	-- up (server/Jetpack, client/Jetpack). A gadget (client/Arsenal MISC) with its own game pass (shared/Shop)
	{ id = "Jetpack", name = "JETPACK", tag = "gun", short = "JET", fuel = 4, refill = 2 },
	-- rocket boots (assets/rocket_boots): on the feet while they are out, the fists free (no kind) but the click lights
	-- the heel rockets: a run at full tilt that throws every dummy in the way sky high, dead; into a wall it breaks
	-- through for a moment, then stops (server/RocketBoots, client/RocketBoots). A gadget (client/Arsenal MISC)
	{ id = "RocketBoots", name = "ROCKET BOOTS", tag = "gun", short = "BOOT" },
	-- EXPLOSIVES
	{ id = "Grenade", name = "GRENADE", tag = "thrown", short = "GRND", kind = "thrown", cd = 1.5, speed = 70 },
	{ id = "Molotov", name = "MOLOTOV", tag = "thrown", short = "MOLO", kind = "thrown", cd = 1.5, speed = 60 },
	{ id = "Tomato", name = "TOMATO", tag = "thrown", short = "TMT", kind = "thrown", cd = 0.35, speed = 95 },
	{ id = "TNT", name = "TNT", tag = "thrown", short = "TNT", kind = "thrown", cd = 2.5, speed = 45 },
	{ id = "C4", name = "C4", tag = "thrown", short = "C4", kind = "thrown", cd = 0.6, speed = 45 },
	{ id = "Landmine", name = "LANDMINE", tag = "thrown", short = "MINE", kind = "thrown", cd = 1.0 },
	{ id = "Rocket", name = "ROCKET LAUNCHER", tag = "heavy", short = "RPG", kind = "rocket", cd = 2.2, range = 500, speed = 140 },
	-- grenade launcher: lobs a grenade that goes off on the first thing it meets (a blast of `blast`); `mag`
	-- shots, then `reload` s (the same count on the client and the server) (server/Specials lob)
	{ id = "GrenadeLauncher", name = "GRENADE LAUNCHER", tag = "heavy", short = "GL", kind = "rocket", cd = 0.55, mag = 6, reload = 2.6, speed = 105, blast = 0.7 },
	-- TOOLS
	-- bandage: aim at a purple body part (within `range`) and click: it is patched up
	-- (server Body.playerBandage; client MedicAim lights up the part)
	{ id = "Bandage", name = "BANDAGE", tag = "tool", short = "BNDG", kind = "bandage", cd = 0.8, range = 10 },
	-- cast: aim at an arm or a leg with a broken bone and click: it goes in a plaster cast (server
	-- Body.playerCast; client MedicAim lights up the limb)
	{ id = "Cast", name = "PLASTER CAST", tag = "tool", short = "CAST", kind = "cast", cd = 1.2, range = 10 },
	-- balloons: aim at a dummy's limb within `range` and click: a balloon is tied to it, the Balloon Gun's
	-- (server Specials tieByHand): 1 slows a fall, 2 hover, 3+ lift
	{ id = "Balloon", name = "BALLOONS", tag = "tool", short = "BLNS", kind = "balloon", cd = 0.5, range = 10 },
	-- syringes: aim at a dummy within `range` and click (server Body.playerSyringe); one mesh, the serum's
	-- colour set per id (client/WeaponMeshes VARIANTS)
	{ id = "DeathSyringe", name = "KO SYRINGE", tag = "tool", short = "KO", kind = "syringe", cd = 1.5, range = 9 },
	{ id = "HealSyringe", name = "HEALING SYRINGE", tag = "tool", short = "HEAL", kind = "syringe", cd = 1.5, range = 9 },
	-- the serums (server/Serums)
	{ id = "SleepSyringe", name = "SLEEP SYRINGE", tag = "tool", short = "ZZZ", kind = "syringe", cd = 1.5, range = 9 },
	{ id = "SpeedSyringe", name = "ADRENALINE", tag = "tool", short = "ADR", kind = "syringe", cd = 1.5, range = 9 },
	{ id = "JellySyringe", name = "JELLY SYRINGE", tag = "tool", short = "JLY", kind = "syringe", cd = 1.5, range = 9 },
	{ id = "HeliumSyringe", name = "HELIUM SYRINGE", tag = "tool", short = "HE", kind = "syringe", cd = 1.5, range = 9 },
	{ id = "ShrinkSyringe", name = "SHRINK SYRINGE", tag = "tool", short = "MINI", kind = "syringe", cd = 1.5, range = 9 },
	{ id = "GiantSyringe", name = "GIANT SYRINGE", tag = "tool", short = "BIG", kind = "syringe", cd = 1.5, range = 9 },
	{ id = "FireSyringe", name = "FIRE SYRINGE", tag = "tool", short = "FIRE", kind = "syringe", cd = 1.5, range = 9 },
	{ id = "ExplosiveSyringe", name = "BOMB SYRINGE", tag = "tool", short = "BOMB", kind = "syringe", cd = 1.5, range = 9 },
	{ id = "ZombieSyringe", name = "ZOMBIE SYRINGE", tag = "tool", short = "ZMB", kind = "syringe", cd = 1.5, range = 9 },
}
