--!strict
-- The film's light and picture (the gloves' SIGNATURE, see init): the map in its own light at first, darkening over the weave
-- (frames 56 to 82), the dark stage for the wind-up, the hooks and the uppercut, whole-frame cards at its blow, then the map again.
-- The map's own post effects and air are away meanwhile, as in HEAVEN'S ARMORY's film (HeavensArmoryFilm/Look): the effects'
-- colours are exact only under its picture (the Retro tonemapper, nothing else).
local Lighting = game:GetService("Lighting")

local Armory = require(script.Parent.Parent:WaitForChild("HeavensArmoryFilm"):WaitForChild("Look"))
local neon = Armory.neon

local Look = {}

-- The dark: the reference's, an olive haze at the top of the picture, black from its middle down (share of the height from the
-- bottom, colour on screen).
local HAZE = { { 0, 7, 7, 8 }, { 0.34, 9, 9, 9 }, { 0.46, 19, 20, 16 }, { 0.58, 37, 36, 26 }, { 0.78, 66, 65, 43 }, { 0.92, 90, 88, 61 }, { 1, 106, 105, 76 } }
local FAR = 200 -- studs from the lens to it

-- The map goes dark behind the two of them: see-through sheets behind one another, so that the floor has no edge in it.
local DIM_FROM, DIM_TO, DIM = 56, 82, 0.36 -- each sheet's share
local SHEETS = { 1.6, 4.5, 9, 18 } -- studs behind the further of the two
local SHEET = neon(24, 24, 17)
local FOG = 9 -- studs past the two of them at which the floor is gone by then
-- At night (the world has its own hour, server/Sky) the map stays a night, but the two of them must be seen.
local MOON = Color3.fromRGB(176, 174, 190)

-- The dark part's sun by its shots (its hour and latitude): from the lens's upper left, a little before them, so the bodies have form.
type Light = { at: number, clock: number, latitude: number }
local rgb = Color3.fromRGB
local LIGHTS: { Light } = {
	{ at = 1, clock = 10, latitude = 15 }, -- (these two only where the whole film plays in the dark)
	{ at = 53, clock = 10.5, latitude = 5 },
	{ at = 83, clock = 10.75, latitude = -10 },
	{ at = 115, clock = 9.75, latitude = 0 },
	{ at = 128, clock = 10.25, latitude = 55 },
	{ at = 176, clock = 8.75, latitude = 52 },
}
local SUN, SUN_TINT, SHADE = 2.6, rgb(70, 60, 42), rgb(98, 92, 82)
local NEGATIVE = { [5] = true, [7] = true, [10] = true } -- the opening blow
-- the uppercut's cards: the figures' colour, the paper's
local INK, WHITE = rgb(8, 5, 7), rgb(255, 253, 248)
local CARDS = { [191] = { INK, WHITE }, [192] = { INK, WHITE }, [193] = { WHITE, INK }, [194] = { INK, rgb(222, 18, 32) } }

local KEPT = { "Ambient", "OutdoorAmbient", "Brightness", "ColorShift_Top", "ColorShift_Bottom", "EnvironmentDiffuseScale", "EnvironmentSpecularScale",
	"ExposureCompensation", "GeographicLatitude", "ClockTime", "FogColor", "FogStart", "FogEnd", "GlobalShadows" }

local function sheet(name: string, folder: Instance): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = true, false, false, false, false
	p.Material, p.Size = Enum.Material.Neon, Vector3.new(1, 1, 0.05)
	p.Parent = folder
	return p
end

-- `figures`: their models. Returns apply(frame, eye: the lens, dark: on the dark stage, behind: studs from the lens to the
-- further of the two) and leave().
function Look.enter(folder: Instance, overlay: Frame, figures: { Model }): ((number, CFrame, boolean, number) -> (), () -> ())
	local was: { [string]: any } = {}
	for _, p in KEPT do
		was[p] = (Lighting :: any)[p]
	end
	local off: { any }, air: { Atmosphere } = {}, {}
	for _, where in { Lighting :: Instance, workspace.CurrentCamera :: Instance } do
		for _, e in where:GetChildren() do
			if e:IsA("PostEffect") and e.Enabled then
				e.Enabled = false
				table.insert(off, e)
			elseif e:IsA("Atmosphere") then
				table.insert(air, e)
				e.Parent = nil
			end
		end
	end
	local weather = {} -- client/Disasters' rain, snow or ash, which comes down round the camera wherever that is
	for _, e in (workspace:FindFirstChild("Weather", true) or folder):GetDescendants() do
		if e:IsA("ParticleEmitter") then
			e.LocalTransparencyModifier = 1
			table.insert(weather, e)
		end
	end
	local grading = Instance.new("ColorGradingEffect")
	grading.TonemapperPreset = Enum.TonemapperPreset.Retro
	grading.Parent = Lighting
	local cc = Instance.new("ColorCorrectionEffect")
	cc.Parent = Lighting

	local back = sheet("Back", folder) -- behind everything on the dark stage: the haze, or a card's paper
	back.Color = Color3.new() -- (its picture comes a frame late after a jump: black till then, not the sky)
	local surface = Instance.new("SurfaceGui")
	surface.Face, surface.SizingMode, surface.CanvasSize = Enum.NormalId.Back, Enum.SurfaceGuiSizingMode.FixedSize, Vector2.new(64, 512)
	surface.LightInfluence, surface.Brightness, surface.MaxDistance = 0, 1, 10000
	local fill = Instance.new("Frame")
	fill.Size, fill.BorderSizePixel, fill.BackgroundColor3 = UDim2.fromScale(1, 1), 0, Color3.new(1, 1, 1)
	local points = {}
	for _, h in HAZE do
		table.insert(points, ColorSequenceKeypoint.new(h[1], rgb(h[2], h[3], h[4])))
	end
	local gradient = Instance.new("UIGradient")
	gradient.Color, gradient.Rotation = ColorSequence.new(points), -90 -- (from the bottom up)
	gradient.Parent = fill
	fill.Parent = surface
	surface.Parent = back
	local dim = {}
	for _ in SHEETS do
		local p = sheet("Dim", folder)
		p.Color, p.Transparency = SHEET, 1
		table.insert(dim, p)
	end
	local shapes = {} -- the figures, in one colour on a card
	for _, model in figures do
		local h = Instance.new("Highlight")
		h.FillTransparency, h.OutlineTransparency, h.DepthMode, h.Enabled, h.Adornee = 0, 1, Enum.HighlightDepthMode.Occluded, false, model
		h.Parent = folder
		table.insert(shapes, h)
	end

	local camera = workspace.CurrentCamera
	local function apply(frame: number, eye: CFrame, dark: boolean, behind: number)
		local whole = math.floor(frame + 1e-6)
		local up = 2 * math.tan(math.rad(camera.FieldOfView / 2)) -- the picture's height, a stud from the lens
		local screen = overlay.AbsoluteSize
		local wide = up * (screen.X / math.max(screen.Y, 1) + 0.1)
		local card = CARDS[whole]
		gradient.Enabled = card == nil
		fill.BackgroundColor3 = if card then card[2] else Color3.new(1, 1, 1)
		back.Size = Vector3.new(wide * FAR, up * FAR, 0.05)
		back.CFrame = eye * CFrame.new(0, 0, if dark then -FAR else FAR) -- (behind the lens, on: it is ready when the dark comes)
		for _, h in shapes do
			h.Enabled = card ~= nil
			if card then
				h.FillColor = card[1]
			end
		end

		local u = if dark or whole < DIM_FROM or whole > DIM_TO then 0 else (frame - DIM_FROM) / (DIM_TO - DIM_FROM)
		u = u * u * (3 - 2 * u)
		for i, p in dim do
			local far = behind + SHEETS[i]
			p.Transparency = 1 - DIM * u
			p.Size, p.CFrame = Vector3.new(wide * far, up * far, 0.05), eye * CFrame.new(0, 0, -far)
		end

		if dark then
			local l = LIGHTS[1]
			for _, other in LIGHTS do
				if whole >= other.at then
					l = other
				end
			end
			Lighting.ClockTime, Lighting.GeographicLatitude = l.clock, l.latitude -- every frame: client/Disasters turns its own hour back in
			Lighting.Brightness, Lighting.ColorShift_Top, Lighting.ColorShift_Bottom = SUN, SUN_TINT, Color3.new()
			Lighting.Ambient, Lighting.OutdoorAmbient = SHADE, SHADE
			Lighting.EnvironmentDiffuseScale, Lighting.EnvironmentSpecularScale, Lighting.ExposureCompensation = 0, 0, 0
			Lighting.FogStart, Lighting.FogEnd, Lighting.GlobalShadows = 1e6, 1e7, false
		else
			for k, v in was do
				(Lighting :: any)[k] = v
			end
			local night = math.clamp((math.abs((was.ClockTime - 12)) - 5.2) / 1.2, 0, 1) -- 17:12 to 18:24, and the same in the morning
			Lighting.Ambient = was.Ambient:Lerp(MOON, night)
			Lighting.OutdoorAmbient = was.OutdoorAmbient:Lerp(MOON, night)
			if u > 0 then
				Lighting.FogColor, Lighting.FogStart, Lighting.FogEnd = SHEET, behind + 0.5, behind + FOG / u ^ 2
			end
		end
		cc.Contrast = if NEGATIVE[whole] then -2 else 0
	end

	return apply, function()
		grading:Destroy()
		cc:Destroy()
		for k, v in was do
			(Lighting :: any)[k] = v
		end
		for _, e in off do
			e.Enabled = true
		end
		for _, a in air do
			a.Parent = Lighting
		end
		for _, e in weather do
			e.LocalTransparencyModifier = 0
		end
	end
end

return Look
