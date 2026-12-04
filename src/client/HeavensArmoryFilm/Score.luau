--!strict
-- HEAVEN'S ARMORY's sound (stage 4 of the port): the film's music and effects on its film frames.
-- Like the picture, everything follows from the film's second: what should be heard at t plays from the place in the
-- clip it should have got to, so SKIP, a late clip and a held frame (UltHold) all come out right.
-- The clips are the Creator Store's own libraries (APM, Pro Sound Effects, Roblox's) and the game's (shared/Sfx).
local ContentProvider = game:GetService("ContentProvider")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")

local Music = require(script.Parent.Parent:WaitForChild("Music")) :: any
local Sfx = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Sfx")) :: any

local Score = {}

local FPS = 30
local LAST = 1223 -- the film's last frame
local LATE = 0.1 -- s: a clip later than this (SKIP, or it came late) plays from where it should have got to
-- Everything that began before one of these frames ends on it: the blow the rain stops on, and the colossus held over
-- its target (SKIP lands there too), so that the hit after it comes out of silence.
local CUTS = { 681, 943 }

-- id, the second its hit falls on, its peak (dB), as measured in Studio with an AudioAnalyzer. Every clip is brought to the
-- same peak (LEVEL), so a cue's volume says how loud it is in the film.
local LEVEL = -6
type Clips = { [string]: { any } }
local CLIPS: Clips = {
	Divine = { "9043171221", 0, LEVEL }, -- the music: "Battle Divine" (APM), 75 beats a minute, orchestra and choir

	StepA = { "9114523345", 0, -21 }, StepB = { "9114523358", 0, -21 }, StepC = { "9114523629", 0, -20 },
	Land = { Sfx.LAND_HARD, 0, -2 },
	Wind = { Sfx.WIND_LOOP, 0, -1 }, Rumble = { "9112775181", 0.16, -7 }, Avalanche = { "9113221683", 0.49, -18 },
	Choir = { "9125603319", 0, -22 }, Chimes = { "9116390863", 0, -18 }, AuraA = { "9116389876", 0, -14 }, AuraB = { "9125636618", 0, -10 },

	SonicBoom = { "9120769331", 0.29, -1 }, Rise = { "9043174233", 4.87, -8 }, Swirl = { "9116408442", 2.35, -21 },
	Swoosh = { "9125620110", 0.5, -6 }, PassBy = { "9126229255", 0.17, -6 }, Comet = { "9125445726", 0.8, -9 },
	Descent = { "9119380378", 2.64, -15 }, JetRise = { "1837834486", 8.89, -7 }, Backwards = { "9043343896", 2.05, -11 },
	SuckLong = { "9120767439", 2.95, -13 }, SuckShort = { "9119707271", 0.24, -16 }, Surge = { "1837830879", 3.45, -5 },
	Spell = { "108306323478967", 0.28, -2 },

	TimeWarp = { "9126102254", 0.02, -2 }, SubPunch = { "100032818568787", 0.26, -3 }, SubBoom = { "1837830084", 0.03, -3 },
	Brute = { "103410515538241", 0.1, -4 }, PowerDeep = { "134785366676981", 0.26, -4 }, DeepImpact = { "1843025542", 0.02, -5 },
	GlassBoom = { "9114588980", 0.47, -1 }, QuakeA = { "9114224354", 0.02, -8 }, QuakeB = { "9114224800", 0.02, -7 },
	MetalHit = { "1837829133", 0.01, -5 }, MetalThump = { "1837830954", 2.3, -6 },
	BraamPunch = { "1837831684", 0.02, -3 }, BraamReso = { "1837831782", 0, -4 }, BraamDark = { "9043342495", 0.06, -5 },
	BraamDust = { "140528689236462", 1.08, -6 }, Gong = { "1836376248", 0.37, -9 },

	BurstBigA = { "9116384485", 0.12, -5 }, BurstBigB = { "9116384473", 0.26, -6 }, BurstBigC = { "9116384483", 0.27, -8 },
	Burst1 = { "9116384757", 0.06, -15 }, Burst2 = { "9116384799", 0.06, -14 }, Burst3 = { "9116385056", 0.06, -13 }, Burst4 = { "9116385079", 0.05, -16 },
	Dust = { "9114369623", 0.2, -18 }, Shimmer = { "9116420454", 1.07, -22 },

	ShingA = { "9119076600", 0.2, -8 }, ShingB = { "9119076918", 0.15, -9 }, ShingC = { "9119076916", 0.18, -13 },
	SwishA = { "9119749145", 0.05, -9 }, SwishB = { "9119691969", 0.12, -12 }, SwishC = { "9126013644", 0.13, -11 },
	SwordHit = { "9119746592", 0.16, -3 }, SwordHitB = { "9119747138", 0.06, -6 },
	StabA = { Sfx.SPEAR_STAB, 0.06, -1 }, StabB = { Sfx.KNIFE_HIT, 0, -3 }, StabC = { Sfx.KATANA_HIT, 0.07, -2 }, StabD = { "9116197520", 0.02, -13 },
	WhizA = { "9119122925", 0.05, -1 }, WhizB = { "9119122918", 0.04, -1 }, WhizC = { "9119123175", 0.05, -1 },
	StoneA = { "9113225486", 0.01, -7 }, StoneB = { "9118617342", 0.08, -5 }, StoneC = { "9113225186", 0.01, -6 }, StoneD = { "9113225488", 0.02, -7 }, -- an axe in concrete (A, C, D), a big rock
	ThudA = { "9114036511", 0.14, -9 }, ThudB = { "9113805428", 0.09, -8 }, ThudC = { "9113806733", 0.1, -11 }, -- something heavy on earth

	ThunderA = { "9116282544", 1.85, -7 }, ThunderB = { "9120016037", 0.42, -10 }, ThunderC = { "9120016021", 0.3, -16 },
	ThunderD = { "9120016256", 0.14, -13 }, ThunderE = { "9120028291", 0.3, -12 }, Sparks = { "9126069487", 0.24, -15 },
	Rocks = { "9118693443", 0.7, -3 }, Debris = { "9114221327", 0.06, -16 }, Scrape = { "9116892492", 0.4, -4 },
}

-- film frame the hit falls on, clip, volume, and what is not as usual: pitch; hit, the second of the clip it falls on; from, the
-- clip's second it starts at (0); till, the frame it ends on; fadeIn and fadeOut, seconds
type Cue = { any }
local CUES: { Cue } = {
	-- the music: one piece, three parts of it (its drums already fall on the film's: take-off, the dome, the arm comes down)
	{ 1, "Divine", 0.3, { hit = 22.465, from = 22.465, fadeIn = 0.6 } },
	{ 733, "Divine", 0.3, { hit = 81.446, from = 81.446, fadeIn = 2.6 } },
	{ 966, "Divine", 0.42, { hit = 97.6, from = 97.6 } },

	-- the walk, the take-off, the power gathered
	{ 1, "Wind", 0.2, { till = 100, fadeIn = 0.6, fadeOut = 1 } },
	{ 13, "StepA", 0.5, { pitch = 0.8 } }, { 25, "StepB", 0.52, { pitch = 0.78 } }, { 37, "StepC", 0.54, { pitch = 0.82 } },
	{ 49, "StepA", 0.57, { pitch = 0.76 } }, { 61, "StepB", 0.6, { pitch = 0.8 } },
	{ 71, "SonicBoom", 0.55 }, { 71, "Land", 0.45, { pitch = 0.6 } }, { 72, "Debris", 0.3 },
	{ 147, "Rise", 0.28, { from = 2.2 } }, { 142, "Swirl", 0.16 }, { 145, "ShingC", 0.3, { pitch = 1.15 } },

	-- it is let loose; the portals
	{ 147, "TimeWarp", 0.8, { till = 225, fadeOut = 1.8 } }, { 147, "SubPunch", 0.6 }, { 147, "BurstBigA", 0.5 },
	{ 147, "AuraA", 0.13, { till = 493, fadeIn = 0.5, fadeOut = 2.5 } },
	{ 160, "BraamDust", 0.22 },
	{ 197, "Spell", 0.32 }, { 197, "AuraB", 0.12, { till = 493, fadeIn = 1.5, fadeOut = 2.5 } },
	{ 205, "Burst1", 0.22, { pitch = 0.8 } }, { 210, "Burst2", 0.22, { pitch = 0.85 } }, { 214, "Burst3", 0.23, { pitch = 0.9 } },
	{ 218, "Burst4", 0.23, { pitch = 0.95 } }, { 221, "Burst1", 0.24 }, { 224, "Burst2", 0.24, { pitch = 1.05 } },
	{ 227, "Burst3", 0.25, { pitch = 1.1 } }, { 230, "Burst4", 0.25, { pitch = 1.16 } }, { 233, "Burst1", 0.26, { pitch = 1.22 } },
	{ 236, "Burst2", 0.26, { pitch = 1.3 } },
	{ 325, "BraamReso", 0.4, { till = 430, fadeOut = 1.5 } },

	-- the arm comes down, the first sword
	{ 455, "Backwards", 0.4 }, { 455, "Swoosh", 0.6 },
	{ 460, "ShingA", 0.55 }, { 460, "BurstBigB", 0.5 }, { 461, "SwishA", 0.5 },
	{ 466, "SwishB", 0.35 }, { 471, "SwishC", 0.35, { pitch = 0.9 } }, { 476, "SwishA", 0.32, { pitch = 1.1 } }, { 483, "SwishB", 0.3, { pitch = 0.85 } },
	{ 489, "Comet", 0.42, { till = 513 } }, { 505, "PassBy", 0.4, { pitch = 0.8 } },
	{ 513, "StabA", 0.75 }, { 513, "StabB", 0.4, { pitch = 0.8 } }, { 513, "SubBoom", 0.65 }, { 513, "MetalHit", 0.35, { till = 560, fadeOut = 1 } }, { 513, "SwordHit", 0.45 },

	-- the rain
	{ 544, "PassBy", 0.75 }, { 546, "Surge", 0.25, { from = 2.5, till = 590, fadeOut = 0.6 } }, { 546, "GlassBoom", 0.4, { from = 0.4, till = 610, fadeOut = 1.2 } },

	-- the last blow of the rain, the quiet over the field of swords, the portals shut
	{ 681, "DeepImpact", 0.95 }, { 681, "Brute", 0.8 }, { 681, "StabC", 0.75 }, { 681, "SwordHit", 0.6 }, { 681, "MetalHit", 0.4 },
	{ 689, "Gong", 0.2 }, { 697, "Choir", 0.16, { till = 800, fadeIn = 1.2, fadeOut = 2 } }, { 691, "Wind", 0.22, { till = 800, fadeIn = 0.8, fadeOut = 2 } },
	{ 717, "SuckShort", 0.35 }, { 719, "SuckShort", 0.3, { pitch = 1.2 } }, { 722, "SuckShort", 0.3, { pitch = 0.85 } }, { 725, "SuckShort", 0.25, { pitch = 1.35 } },

	-- the storm, the gate, the colossus comes through and falls
	{ 775, "SuckLong", 0.4, { from = 1.55, fadeIn = 0.5 } }, { 733, "Rumble", 0.24, { fadeIn = 5 } }, { 775, "BraamDark", 0.25 },
	{ 805, "ThunderB", 0.28 }, { 827, "ThunderD", 0.28 }, { 870, "ThunderA", 0.33, { from = 1.6 } }, { 905, "ThunderC", 0.28 }, { 939, "ThunderE", 0.3 },
	{ 810, "QuakeB", 0.3, { till = 900, fadeOut = 1.5 } }, { 810, "PowerDeep", 0.6 }, { 810, "MetalThump", 0.25, { from = 1.2, fadeIn = 0.4 } },
	{ 815, "Scrape", 0.17, { pitch = 0.6, till = 915, fadeIn = 0.6, fadeOut = 1 } },
	{ 845, "ShingA", 0.4, { pitch = 0.7 } }, { 865, "BraamPunch", 0.33, { till = 930, fadeOut = 1 } }, { 916, "SubBoom", 0.28 },
	{ 942.9, "JetRise", 0.42, { from = 7.2, fadeIn = 1.4 } },

	-- held over him: almost nothing, then nothing
	{ 943, "Chimes", 0.15, { hit = 3, till = 958, fadeOut = 0.2 } }, { 961, "Backwards", 0.35, { pitch = 1.1 } },

	-- the slam
	{ 966, "SubPunch", 1 }, { 966, "TimeWarp", 1 }, { 966, "QuakeA", 0.8 }, { 966, "DeepImpact", 0.8 }, { 966, "MetalHit", 0.75 },
	{ 966, "GlassBoom", 0.6 }, { 966, "Gong", 0.35 }, { 970, "Sparks", 0.45 },
	{ 975, "Avalanche", 0.35, { till = 1126, fadeOut = 2 } }, { 985, "Rocks", 0.4 }, { 994, "Debris", 0.3 },
	{ 998, "ThunderC", 0.25, { pitch = 0.8 } }, { 1005, "SubBoom", 0.45 }, { 1014, "Shimmer", 0.15, { till = 1092, fadeOut = 1 } },
	{ 1065, "Swoosh", 0.4 }, { 1086, "ThunderD", 0.15, { pitch = 0.75 } }, { 1092, "Dust", 0.2 }, { 1101, "ThunderE", 0.14, { pitch = 0.75 } },

	-- after it; they land
	{ 1126, "Wind", 0.2, { fadeIn = 1.5 } }, { 1168, "Descent", 0.2, { from = 1.4, fadeIn = 0.4 } },
	{ 1173, "Land", 0.45, { pitch = 0.85 } }, { 1173, "StepA", 0.4, { pitch = 0.7 } }, { 1174, "Debris", 0.2 },
}
-- the swords that go into him, one after another (the last, 681, is above): a stab, steel and a body's weight each, harder
-- as they go, two of them with a boom
local BLOWS = { 591, 601, 609, 618, 625, 634, 640, 650, 656, 666, 673 }
local STABS, STEEL, BOOMS = { "StabA", "StabC", "StabB", "StabD" }, { "SwordHit", "ShingB", "SwordHitB" }, { [618] = true, [650] = true }
for k, at in BLOWS do
	local hard = 0.45 + 0.25 * k / #BLOWS
	table.insert(CUES, { at, STABS[(k - 1) % #STABS + 1], hard, { pitch = 0.9 + (k * 7 % 5) * 0.05 } })
	table.insert(CUES, { at, STEEL[(k - 1) % #STEEL + 1], hard * 0.6, { pitch = 0.85 + (k * 5 % 4) * 0.08, till = at + 12 } })
	table.insert(CUES, { at, "Land", hard * 0.8, { pitch = 0.55 } })
	if BOOMS[at] then
		table.insert(CUES, { at, "Brute", 0.7, { till = at + 18, fadeOut = 0.4 } })
		table.insert(CUES, { at, "MetalHit", 0.3, { till = at + 18, fadeOut = 0.4 } })
	end
end

-- the rain's swords flying past, from the first volley to the last blow
for k, at in { 516, 528, 540, 552, 562, 573, 584, 597, 612, 628, 643, 660 } do
	table.insert(CUES, { at, ({ "WhizA", "WhizB", "WhizC" })[(k - 1) % 3 + 1], if at < BLOWS[1] then 0.3 else 0.18, { pitch = 0.75 + (k * 5 % 7) * 0.06 } })
end

-- the rain's swords going into the ground: 3D, at the nearest of those that land within LANDING_GAP frames. Each is a thud and,
-- slowed down, the crack of the stone, both short and with room between them: bright ticks close together are toothpicks, not swords.
local LANDING_GAP = 8
local STONES, THUDS = { "StoneA", "StoneB", "StoneC", "StoneD" }, { "ThudA", "ThudB", "ThudC" }
local LANDING_VOLUME, LANDING_UNDER, NEAR, FAR = 0.14, 0.09, 14, 160 -- (UNDER: under the blows, so that those stand out)

-- the film's own two volumes: the effects, held under a ceiling, and the music, which makes way for them
local function group(name: string, compressor: { [string]: any }): (SoundGroup, CompressorSoundEffect)
	local g, c = Instance.new("SoundGroup"), Instance.new("CompressorSoundEffect")
	for k, v in compressor do
		(c :: any)[k] = v
	end
	g.Name, c.Parent, g.Parent = name, g, SoundService
	return g, c
end
local effects = group("FilmEffects", { Threshold = -8, Ratio = 12, Attack = 0.001, Release = 0.12, GainMakeup = 0 })
local music = group("FilmMusic", { Threshold = -20, Ratio = 2.5, Attack = 0.01, Release = 0.35, GainMakeup = 0, SideChain = effects })

local function clip(clips: Clips, name: string): Sound
	local s = Instance.new("Sound")
	s.Name, s.SoundId = name, "rbxassetid://" .. clips[name][1]
	s.SoundGroup = if name == "Divine" then music else effects -- (before it has a parent: client/Music takes those without)
	return s
end

local function volumes()
	effects.Volume = Music.get("SfxVolume")
	music.Volume = if Music.get("MusicOff") then 0 else Music.get("MusicVolume")
end

local ready: { [Clips]: { Sound } } = {} -- one of each, kept: a clip that has come once is there at once

-- Asks for every clip (of another film, for its Score) in good time; waits until they are there.
function Score.preload(of: Clips?)
	local clips = of or CLIPS
	local all = ready[clips] or {}
	if not ready[clips] then
		ready[clips] = all
		for name in clips do
			table.insert(all, clip(clips, name))
		end
	end
	ContentProvider:PreloadAsync(all :: any)
end

-- the ult goes off: over the dark before the film
function Score.fire()
	volumes()
	for _, name in { "Gong", "Spell" } do
		local s = clip(CLIPS, name)
		s.Volume = 0.25 * 10 ^ ((LEVEL - CLIPS[name][3]) / 20)
		s.Parent = SoundService
		s.Ended:Connect(function()
			s:Destroy()
		end)
		s:Play()
	end
end

-- A film's sound, for the other films too (client/SignatureGloves/Score): its clips, its last frame and its CUTS. Returns add(the
-- frame the hit falls on, the clip, volume, what is not as usual (see CUES), where it goes) and play(t), to call every frame with the film's second.
function Score.player(clips: Clips, final: number, cuts: { number }): ((number, string, number, { [string]: number }, Instance) -> Sound, (number) -> ())
	volumes()
	type Playing = { sound: Sound, volume: number, pitch: number, from: number, start: number, stop: number, fadeIn: number, fadeOut: number, on: boolean }
	local cues: { Playing } = {}
	local function add(at: number, name: string, volume: number, o: { [string]: number }, parent: Instance): Sound
		local before, after = 1, final
		for _, cut in cuts do
			if cut <= at then
				before = cut
			elseif after == final then
				after = cut
			end
		end
		local hit, pitch, from = o.hit or clips[name][2], o.pitch or 1, o.from or 0
		local start = (at - 1) / FPS - (hit - from) / pitch
		local open = (before - 1) / FPS
		if start < open then -- it would begin before the cut (or the film): from further in
			from += (open - start) * pitch
			start = open
		end
		local stop = math.min(o.till or final, after)
		local s = clip(clips, name)
		s.PlaybackSpeed, s.Volume = pitch, 0
		s.Parent = parent
		table.insert(cues, { sound = s, volume = volume * 10 ^ ((LEVEL - clips[name][3]) / 20), pitch = pitch, from = from, start = start, stop = (stop - 1) / FPS,
			fadeIn = o.fadeIn or 0, fadeOut = o.fadeOut or (if stop == final then 0.4 else 0.05), on = false })
		return s
	end

	local last = -1
	return add, function(t: number)
		local held = t <= last -- one frame held, or an earlier one: quiet, and from there on again when it runs
		last = t
		for _, c in cues do
			if held or t < c.start or t >= c.stop then
				if c.on then
					c.on = false
					c.sound:Stop()
				end
				continue
			end
			if not c.on and c.sound.IsLoaded then
				c.on = true
				local late = t - c.start -- a frame or two: from its start all the same, a blow is in a clip's first hundredth of a second
				local at = c.from + (if late > LATE then late * c.pitch else 0)
				if at < c.sound.TimeLength then
					c.sound.TimePosition = at
					c.sound:Play()
				end
			end
			if c.on then
				c.sound.Volume = c.volume * math.min(1, if c.fadeIn > 0 then (t - c.start) / c.fadeIn else 1, (c.stop - t) / c.fadeOut)
			end
		end
	end
end

-- `landings`: where a sword of the rain goes into the ground and when, with how far that is from the camera
-- Returns play(t), to call every frame with the film's second. Its sounds are in `folder` and go with it.
function Score.build(folder: Folder, origin: CFrame, landings: { { frame: number, at: Vector3, far: number } }): (number) -> ()
	local add, play = Score.player(CLIPS, LAST, CUTS)
	for _, c in CUES do
		add(c[1], c[2], c[3], c[4] or {}, folder)
	end

	local nearest: { [number]: { frame: number, at: Vector3, far: number } } = {}
	for _, l in landings do
		local slot = l.frame // LANDING_GAP
		if not nearest[slot] or l.far < nearest[slot].far then
			nearest[slot] = l
		end
	end
	local ground: Part? = nil
	for slot, l in nearest do
		local holder = ground
		if not holder then
			holder = Instance.new("Part")
			holder.Name, holder.Anchored, holder.CanCollide, holder.CanQuery, holder.CanTouch, holder.Transparency = "Landings", true, false, false, false, 1
			holder.CFrame, holder.Parent = origin, folder
			ground = holder
		end
		local spot = Instance.new("Attachment")
		spot.Position, spot.Parent = l.at, holder
		local volume = if l.frame < BLOWS[1] - 5 or l.frame > 681 then LANDING_VOLUME else LANDING_UNDER
		for _, s in {
			add(l.frame, STONES[slot % #STONES + 1], volume, { pitch = 0.65 + (slot * 7 % 11) * 0.018, till = l.frame + 7, fadeOut = 0.22 }, spot),
			add(l.frame, THUDS[slot % #THUDS + 1], volume * 2, { pitch = 1.2 + (slot * 5 % 7) * 0.04, till = l.frame + 10, fadeOut = 0.25 }, spot),
		} do
			s.RollOffMode, s.RollOffMinDistance, s.RollOffMaxDistance = Enum.RollOffMode.InverseTapered, NEAR, FAR
		end
	end
	return play
end

return Score
