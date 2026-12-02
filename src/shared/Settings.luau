-- The player settings (the toolbox SETTINGS page, client/Toolbox + client/Music), kept as player
-- attributes and saved with the progress (server/Progress). One list for client and server.
-- DEFAULTS: what an attribute that was never set means. RANGE: a number setting's min and max.
-- World settings (GRAVITY, RAGDOLL DAMAGE, BURNING DUMMIES) follow the host: the player who joined
-- the server first (Settings.host). DAMAGE and BONES follow whoever lands the blow.
local Players = game:GetService("Players")

local Settings = {}

Settings.DEFAULTS = {
	MusicOff = false,
	MusicVolume = 1,
	SfxVolume = 1,
	NeverWanted = true, -- WANTED STARS off (server/Wanted): off unless the player turns them on
	PlayerHarm = false, -- PLAYER DAMAGE: off = the player cannot be hurt, thrown or knocked over (server knockPlayer, client onCharacter)
	RagdollDamage = true, -- falls, throws and slams hurt (server landImpact)
	BurningDummies = true, -- fire sets dummies alight and it spreads between them (server/Specials)
	BoneScale = 1, -- how easily bones break
	Gravity = 1, -- times the normal workspace gravity
	DamageScale = 1, -- times the HP a blow takes
	SlowAll = false, -- SLOW EVERYTHING: slow motion slows vehicles, monsters, grenades and rockets too (shared/SlowTime)
	SlowPower = 0.7, -- SLOW MOTION (Z, server/SlowMo): the share of its speed time loses
	Wardrobe = "", -- the Toolbox WARDROBE style (shared/Wardrobe)
	PerfMode = "auto", -- performance mode (client/PerfMode): "auto" = follows the frame rate, "on" = everything cut, "off"
	TouchSimple = true, -- unused by src (touch is always the basic set, client/TouchControls); live/ still reads it
	-- SCREEN SHAKE: times the camera shake (client/Fx). Never set + the device's Reduce Motion on = 0.3.
	ShakeScale = 1,
	WheelieMeter = true, -- WHEELIE METER: the balance bar beside the bike or scooter in a wheelie (client/BikeClient)
	Flashes = true, -- FLASHES: off = no impact frames, softer lightning and blasts (client/Fx, client/Disasters)
	-- the Toolbox WEATHER tab, all four follow the host: server/Sky keeps the hour, client/Disasters draws the sky
	TimeOfDay = "Golden", -- the hour picked (Settings.CLOCK); with DAY CYCLE on, time runs on from it
	Weather = "Clear",
	DayCycle = true, -- DAY CYCLE: off = the clock stands still
	WeatherCycle = true, -- WEATHER CYCLE: the weather changes by itself every few minutes
}

-- TimeOfDay's hours (Lighting.ClockTime; server/Map's own light is Golden)
Settings.CLOCK = { Golden = 16.6, Noon = 12.5, Sunset = 17.9, Night = 0.5 }

-- a text setting's only values, in the order its SETTINGS button cycles them
Settings.CHOICES = {
	PerfMode = { "auto", "on", "off" },
	TimeOfDay = { "Golden", "Noon", "Sunset", "Night" },
	Weather = { "Clear", "Rain", "Snow", "Fog" },
}

Settings.RANGE = {
	MusicVolume = { 0, 1 },
	SfxVolume = { 0, 1 },
	BoneScale = { 0.5, 5 },
	Gravity = { 0.5, 2 },
	DamageScale = { 0.5, 10 },
	SlowPower = { 0.2, 0.9 },
	ShakeScale = { 0, 1 },
}

function Settings.get(player: Player?, name: string): any
	local v = player and player:GetAttribute(name)
	if v == nil then
		v = Settings.DEFAULTS[name]
	end
	return v
end

-- The player whose world settings apply: the first one still here (GetPlayers is in join order).
function Settings.host(): Player?
	return Players:GetPlayers()[1]
end

return Settings
