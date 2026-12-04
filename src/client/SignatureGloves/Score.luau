--!strict
-- The film's sound (the gloves' SIGNATURE, see init), played by HEAVEN'S ARMORY's player (HeavensArmoryFilm/Score: how cues are written).
-- No music: the weave is the rhythm, its swings and low beats come closer and closer, the hooks take it over, then nothing but a
-- breath drawn in before the uppercut. The clips are the Creator Store's own libraries (Pro Sound Effects, APM) and the game's (shared/Sfx).
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Armory = require(script.Parent.Parent:WaitForChild("HeavensArmoryFilm"):WaitForChild("Score"))
local Sfx = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Sfx")) :: any

local Score = {}

local LAST = 258 -- the film's last frame and the way back to the player
local UPPERCUT = 190 -- it lands: what led to it is over
local LEAD = 1 -- frames each cue is early: in Studio's recordings sound comes two frames after its picture

-- id, the second its hit falls on, its peak (dB): measured in Studio's recordings
local CLIPS: { [string]: { any } } = {
	SwingA = { "9126229255", 0.17, -8 }, SwingB = { "9120629501", 0.2, -9 }, SwingC = { "9119691969", 0.11, -8 }, SwingLow = { Sfx.MELEE_SWING_HEAVY, 0.03, -1 },
	Snap = { Sfx.PUNCH, 0.09, -2 }, CrackA = { "9117971770", 0.19, -8 }, CrackB = { "9117972033", 0.2, -8 }, CrackC = { "9117971499", 0.19, -9 },
	Beef1 = { "9117969584", 0.1, -2 }, Beef2 = { "9117969687", 0.09, -2 }, Beef5 = { "9117969892", 0.12, -2 }, Beef6 = { "9117969990", 0.07, -2 },
	Beef7 = { "9117970193", 0.06, -2 }, Beef8 = { "9117970227", 0.06, -2 },
	Beat = { "1837830203", 0.04, -3 }, Rumble = { "9112775181", 0.16, -7 }, Swirl = { "9116408442", 2.35, -12 }, Glint = { "9119076916", 0.18, -13 },
	SuckShort = { "9119707271", 0.24, -16 }, Suck = { "9118159096", 0.86, -9 },
	SubPunch = { "100032818568787", 0.26, -3 }, DeepImpact = { "1843025542", 0.02, -5 }, TimeWarp = { "9126102254", 0.02, -2 }, SonicBoom = { "9120769331", 0.29, -1 },
	Wind = { Sfx.WIND_LOOP, 0, -1 }, Descent = { "9119380378", 2.65, -8 },
	BodyBig = { "9113524242", 0.82, -3 }, BodyDirt = { "9113469691", 0.54, -3 }, Thud = { Sfx.BODY_THUD, 0.06, 0 }, Debris = { "9114221327", 0.06, -16 },
}

type Cue = { any }
local CUES: { Cue } = {
	-- the opening blow; time drags
	{ 4, "SuckShort", 0.3 }, { 4, "Snap", 0.6, { pitch = 0.85 } }, { 4, "Beef8", 0.9 }, { 4, "CrackA", 0.6 }, { 4, "SubPunch", 0.4, { till = 40, fadeOut = 0.6 } },
	{ 5, "TimeWarp", 0.28, { till = 50, fadeOut = 1 } },

	-- side to side behind the dummy: each time he crosses, and a low beat each time he is down
	{ 23, "SwingA", 0.22, { pitch = 0.7 } }, { 38, "SwingB", 0.25, { pitch = 0.75 } }, { 52, "SwingA", 0.22, { pitch = 0.78 } },
	{ 60, "SwingB", 0.27, { pitch = 0.85 } }, { 68, "SwingA", 0.25, { pitch = 0.9 } }, { 76, "SwingB", 0.32, { pitch = 1 } },
	{ 17, "Beat", 0.28, { till = 30, fadeOut = 0.3 } }, { 31, "Beat", 0.34, { till = 45, fadeOut = 0.3 } }, { 47, "Beat", 0.4, { till = 57, fadeOut = 0.2 } },
	{ 57, "Beat", 0.45, { till = 65, fadeOut = 0.15 } }, { 65, "Beat", 0.5, { till = 73, fadeOut = 0.15 } }, { 73, "Beat", 0.55, { till = 81, fadeOut = 0.15 } },
	{ 81, "Beat", 0.6, { till = 89, fadeOut = 0.15 } },
	{ 50, "Rumble", 0.22, { hit = 0, till = 128, fadeIn = 1.6, fadeOut = 0.1 } }, -- the map goes dark

	-- the dark: the fist drawn back, the air winding into it
	{ 83, "DeepImpact", 0.5, { till = 114, fadeOut = 0.8 } }, { 90, "SwingB", 0.3, { pitch = 0.6 } }, { 101, "SwingA", 0.28, { pitch = 0.5 } },
	{ 114, "Swirl", 0.3, { from = 1.2, till = 118, fadeIn = 0.4 } }, { 112, "Glint", 0.35, { pitch = 1.25 } },
	{ 118, "SwingLow", 0.5, { pitch = 0.8 } }, { 126, "Suck", 0.55, { from = 0.35, till = 128, fadeIn = 0.1 } },

	-- as low as he goes: a breath in
	{ 189, "Suck", 0.6, { from = 0.42, pitch = 0.95, fadeIn = 0.12 } }, { 188, "SwingLow", 0.55, { pitch = 0.65 } },

	-- the uppercut, held; the body goes up
	{ 190, "Beef7", 1 }, { 190, "Beef8", 0.9, { pitch = 0.85 } }, { 190, "CrackB", 1 }, { 190, "CrackA", 0.9, { pitch = 0.85 } }, { 190, "Thud", 0.9, { pitch = 0.7 } },
	{ 190, "Snap", 0.7, { pitch = 0.7 } }, { 190, "DeepImpact", 0.75, { till = 225, fadeOut = 0.6 } }, { 190, "SubPunch", 0.75 },
	{ 191, "TimeWarp", 0.4, { till = 208, fadeOut = 0.4 } },
	{ 195, "SonicBoom", 0.6, { till = 222, fadeOut = 0.6 } }, { 196, "SwingA", 0.75, { pitch = 0.65 } }, { 199, "SwingB", 0.6, { pitch = 0.75 } }, { 196, "Debris", 0.4 },
	{ 200, "Wind", 0.18, { till = 231, fadeIn = 0.4 } }, { 231, "Descent", 0.4, { from = 1.8, till = 231, fadeIn = 0.3 } },

	-- and comes down
	{ 231, "BodyBig", 0.85 }, { 231, "BodyDirt", 0.7 }, { 231, "Thud", 0.45, { pitch = 0.65 } }, { 231, "SubPunch", 0.4 }, { 233, "Debris", 0.4, { pitch = 0.85 } },
}
-- the hooks: a swing, then skin, bone and weight in one, harder each time
local SWINGS, CRACKS = { "SwingC", "SwingB", "SwingA" }, { "CrackC", "CrackA", "CrackB" }
for k, at in { 132, 141, 150, 159, 168 } do
	local hard = 0.5 + 0.055 * k
	table.insert(CUES, { at - 3, SWINGS[(k - 1) % 3 + 1], 0.45, { pitch = 0.95 + 0.06 * k, till = at + 1 } })
	table.insert(CUES, { at, ({ "Beef1", "Beef6", "Beef2", "Beef8", "Beef5" })[k], hard, { pitch = 1.06 - 0.03 * k } })
	table.insert(CUES, { at, "Snap", hard * 0.6, { pitch = 0.95 + (k * 2 % 5) * 0.04 } })
	table.insert(CUES, { at, CRACKS[(k - 1) % 3 + 1], hard * 0.75 })
	table.insert(CUES, { at, "Beat", hard * 0.6, { till = at + 8, fadeOut = 0.15 } })
	if k == 5 then
		table.insert(CUES, { at, "SubPunch", 0.55, { till = at + 14, fadeOut = 0.3 } })
	end
end

function Score.preload()
	Armory.preload(CLIPS)
end

-- Returns play(t), to call every frame with the film's second. Its sounds are in `folder` and go with it.
function Score.build(folder: Instance): (number) -> ()
	local add, play = Armory.player(CLIPS, LAST, { UPPERCUT - LEAD })
	for _, c in CUES do
		add(c[1] - LEAD, c[2], c[3], c[4] or {}, folder)
	end
	return play
end

return Score
