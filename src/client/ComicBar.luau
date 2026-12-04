--!strict
-- The HUD of the special attacks, a quiet piece of the game's comic look: a small inked paper panel like the key chips (client/init)
-- with the yellow key, the name and a slim bar. Nothing on it moves by itself, it is only a notice (Agor, 2026-12-04: the first one,
-- tilted, with the menu's starburst beating on it, was too loud). The ult's bar (client/HeavensArmory) and the SIGNATURE moves'
-- running out (client/Signature) are both new(); chip() is the film's SKIP. A touch screen has no bars, only badge(), the round
-- button by the thumb (client/TouchControls), and word() for what the bar would say.
local GuiService = game:GetService("GuiService")
local TweenService = game:GetService("TweenService")

local ComicBar = {}

local FONT = Enum.Font.LuckiestGuy
local WHITE = Color3.new(1, 1, 1)
local INK = Color3.fromRGB(15, 15, 20)
local PAPER = Color3.fromRGB(250, 246, 232)
local KEY = Color3.fromRGB(255, 212, 45) -- the key chips' yellow (client/init)
local ASLEEP = Color3.fromRGB(205, 201, 190) -- the key while there is nothing to press yet
local SOFT = Color3.fromRGB(105, 100, 98) -- small print on paper
ComicBar.GOLD, ComicBar.RED = Color3.fromRGB(240, 180, 48), Color3.fromRGB(208, 66, 56)

local WIDTH, HEIGHT = 240, 34
local LEFT = 38 -- where the key ends on the panel
local SAY = 2 -- s a message stands in the name's place
local POP = TweenInfo.new(0.25, Enum.EasingStyle.Quad)
local FILL = TweenInfo.new(0.35, Enum.EasingStyle.Quad)

local function new(class: string, parent: Instance?, props: { [string]: any }): any
	local o = Instance.new(class) :: any
	for k, v in props do
		o[k] = v
	end
	o.Parent = parent
	return o
end

local function round(parent: Instance, radius: UDim)
	new("UICorner", parent, { CornerRadius = radius })
end

local function ink(parent: Instance, thickness: number, color: Color3?, transparency: number?): UIStroke
	return new("UIStroke", parent, { Thickness = thickness, Color = color or INK, Transparency = transparency or 0, LineJoinMode = Enum.LineJoinMode.Round,
		ApplyStrokeMode = Enum.ApplyStrokeMode.Border })
end

-- The panel: its shadow and its face, `dark` = black with a thin paper rim. Returns the face.
local function panel(parent: Instance, dark: boolean): Frame
	round(new("Frame", parent, { Position = UDim2.fromOffset(2, 3), Size = UDim2.fromScale(1, 1), BackgroundColor3 = INK, BackgroundTransparency = 0.6, ZIndex = 1 }),
		UDim.new(0, 8))
	local face = new("Frame", parent, { Size = UDim2.fromScale(1, 1), BackgroundColor3 = if dark then Color3.new() else PAPER, BackgroundTransparency = if dark then 0 else 0.06, ZIndex = 2 })
	round(face, UDim.new(0, 8))
	ink(face, if dark then 1.5 else 2, if dark then PAPER else INK, if dark then 0.5 else 0)
	return face
end

-- The key cap at the panel's left end: key(its text, or a pad button's KeyCode for Roblox's own picture of it).
export type Key = string | Enum.KeyCode
local function cap(face: Frame): (TextLabel, (Key) -> ())
	local label = new("TextLabel", nil, { AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, 5, 0.5, 0), AutomaticSize = Enum.AutomaticSize.X,
		Size = UDim2.fromOffset(24, 24), BackgroundColor3 = KEY, TextColor3 = INK, Font = FONT, TextSize = 16, Text = "", ZIndex = 3 })
	new("UIPadding", label, { PaddingLeft = UDim.new(0, 5), PaddingRight = UDim.new(0, 5), PaddingTop = UDim.new(0, 3) }) -- LuckiestGuy sits high
	round(label, UDim.new(0, 6))
	ink(label, 2)
	local picture = new("ImageLabel", label, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.45), BackgroundTransparency = 1,
		Size = UDim2.fromOffset(20, 20), ImageColor3 = INK, ZIndex = 4, Visible = false })
	label.Parent = face
	return label, function(key: Key)
		local image = if typeof(key) == "EnumItem" then game:GetService("UserInputService"):GetImageForKeyCode(key) else ""
		label.Text = if image ~= "" then "" elseif typeof(key) == "EnumItem" then key.Name else key
		picture.Image, picture.Visible = image, image ~= ""
	end
end

-- comes in a little bigger, once
local function pop(scale: UIScale)
	scale.Scale = if GuiService.ReducedMotionEnabled then 1 else 1.1
	TweenService:Create(scale, POP, { Scale = 1 }):Play()
end

-- a press dips it
local function answer(button: GuiButton, scale: UIScale)
	local function to(size: number)
		return function()
			TweenService:Create(scale, TweenInfo.new(0.1), { Scale = size }):Play()
		end
	end
	button.MouseButton1Down:Connect(to(0.95))
	button.MouseButton1Up:Connect(to(1))
	button.MouseLeave:Connect(to(1))
end

export type Bar = {
	root: TextButton,
	key: (Key) -> (),
	name: (string) -> (),
	note: (string) -> (), -- small, at the right end
	set: (share: number, now: boolean?) -> (), -- 0..1; `now`: without the slide
	lit: (boolean) -> (), -- there is something to press: the key goes yellow, on a dark bar white
	say: (string) -> (), -- in the name's place for a moment
}

-- `at`: its middle. `dark`: a black panel and a white key.
function ComicBar.new(parent: Instance, at: UDim2, color: Color3, dark: boolean): Bar
	local root = new("TextButton", parent, { AnchorPoint = Vector2.new(0.5, 0.5), Position = at, Size = UDim2.fromOffset(WIDTH, HEIGHT),
		BackgroundTransparency = 1, Text = "", AutoButtonColor = false })
	local scale = new("UIScale", root, {})
	answer(root, scale)
	local face = panel(root, dark)
	local keycap, key = cap(face)
	local words = if dark then PAPER else INK
	local function line(size: number, right: boolean, tint: Color3): TextLabel
		return new("TextLabel", face, { Position = UDim2.fromOffset(LEFT, 6), Size = UDim2.new(1, -LEFT - 10, 0, 14), BackgroundTransparency = 1, Font = FONT,
			TextSize = size, TextColor3 = tint, TextXAlignment = if right then Enum.TextXAlignment.Right else Enum.TextXAlignment.Left, ZIndex = 3, Text = "" })
	end
	local title, note = line(14, false, words), line(12, true, if dark then PAPER else SOFT)

	local track = new("Frame", face, { AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, LEFT, 1, -6), Size = UDim2.new(1, -LEFT - 10, 0, 6),
		BackgroundColor3 = words, BackgroundTransparency = 0.8, ZIndex = 3 })
	round(track, UDim.new(0.5, 0))
	local fill = new("Frame", track, { BackgroundColor3 = color, Size = UDim2.fromScale(0, 1), ZIndex = 4, Visible = false })
	round(fill, UDim.new(0.5, 0))
	local least = 6 / (WIDTH - LEFT - 10) -- the fill is never narrower than its round ends

	local name, said, lit = "", 0, false
	local self = { root = root, key = key } :: Bar
	function self.name(text: string)
		name = text
		if said == 0 then
			title.Text = text
		end
	end
	function self.note(text: string)
		note.Text = text
	end
	function self.set(share: number, now: boolean?)
		local to = UDim2.fromScale(math.clamp(share, least, 1), 1)
		fill.Visible = share > 0
		if now or share <= 0 then
			fill.Size = to
		else
			TweenService:Create(fill, FILL, { Size = to }):Play()
		end
	end
	function self.lit(on: boolean)
		if on and not lit then
			pop(scale)
		end
		lit = on
		keycap.BackgroundColor3 = if not on then ASLEEP elseif dark then WHITE else KEY
		note.TextColor3 = if on or dark then words else SOFT
	end
	function self.say(text: string)
		said += 1
		local mine = said
		title.Text, note.Visible = text, false
		task.delay(SAY, function()
			if said == mine then
				said = 0
				title.Text, note.Visible = name, true
			end
		end)
	end
	self.lit(false)
	return self
end

-- A chip of its own to press, the dark one (over a film): the key cap, then what it does. Its anchor is the bottom right.
function ComicBar.chip(parent: Instance, at: UDim2, text: string): (TextButton, (Key) -> ())
	local root = new("TextButton", parent, { AnchorPoint = Vector2.new(1, 1), Position = at, Size = UDim2.fromOffset(88, HEIGHT), BackgroundTransparency = 1,
		Text = "", AutoButtonColor = false })
	answer(root, new("UIScale", root, {}))
	local face = panel(root, true)
	local _, key = cap(face)
	new("TextLabel", face, { Position = UDim2.fromOffset(LEFT, 2), Size = UDim2.new(1, -LEFT, 1, -2), BackgroundTransparency = 1, Font = FONT, TextSize = 17,
		TextColor3 = PAPER, TextXAlignment = Enum.TextXAlignment.Left, Text = text, ZIndex = 3 })
	return root, key
end

-- What the touch screen says instead of the bar's say() (there is no bar on it), gone after a moment.
function ComicBar.word(parent: Instance, at: UDim2): (string) -> ()
	local label = new("TextLabel", parent, { AnchorPoint = Vector2.new(0.5, 0.5), Position = at, Size = UDim2.fromOffset(500, 30), BackgroundTransparency = 1,
		Font = FONT, TextSize = 24, TextColor3 = PAPER, Visible = false })
	new("UIStroke", label, { Thickness = 2, Color = INK, LineJoinMode = Enum.LineJoinMode.Round })
	local said = 0
	return function(text: string)
		said += 1
		local mine = said
		label.Text, label.Visible = text, true
		task.delay(SAY, function()
			label.Visible = label.Visible and said ~= mine
		end)
	end
end

-- The round button by the thumb (client/TouchControls.extra's, its rim): all a touch screen has of the bar. Returns set(share, lit):
-- not lit it is a button like the others with `color` risen in it to `share`; lit, there is something to press, it is `color` all
-- over with an inked rim, and dark down to `share` (time running out).
function ComicBar.badge(button: TextButton, rim: UIStroke, color: Color3): (number, boolean) -> ()
	local text, half = button.Text, UDim.new(0.5, 0)
	local rimWas, rimColor, backWas = rim.Transparency, rim.Color, button.BackgroundTransparency
	button.Text = ""
	local scale = new("UIScale", button, {})
	local function level(fill: Color3, z: number, above: number, below: number): (number) -> ()
		local disc = new("Frame", button, { Size = UDim2.fromScale(1, 1), BackgroundColor3 = fill, ZIndex = z })
		round(disc, half)
		local cut = new("UIGradient", disc, { Rotation = 90 })
		return function(share: number)
			local at = math.clamp(1 - share, 0.001, 0.998)
			disc.Visible = if above < below then share < 1 else share > 0
			cut.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, above), NumberSequenceKeypoint.new(at, above),
				NumberSequenceKeypoint.new(at + 0.001, below), NumberSequenceKeypoint.new(1, below) })
		end
	end
	local risen = level(color, 1, 1, 0.55)
	local face = new("Frame", button, { Size = UDim2.fromScale(1, 1), BackgroundColor3 = color, BackgroundTransparency = 0.06, ZIndex = 2, Visible = false })
	round(face, half)
	local gone = level(INK, 3, 0.5, 1)
	local word = new("TextLabel", button, { Position = UDim2.fromOffset(0, 1), Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Font = FONT,
		Text = text, TextSize = if #text > 4 then 16 else 18, TextColor3 = WHITE, ZIndex = 4 })
	local edge = new("UIStroke", word, { Thickness = 1.5, Color = INK, LineJoinMode = Enum.LineJoinMode.Round })
	local lit = false
	return function(share: number, on: boolean)
		if on and not lit then
			pop(scale)
		end
		lit, face.Visible = on, on
		button.BackgroundTransparency = if on then 1 else backWas
		rim.Color, rim.Transparency = if on then INK else rimColor, if on then 0 else rimWas
		word.TextTransparency, edge.Transparency = if on then 0 else 0.3, if on then 0.2 else 1
		risen(if on then 0 else share)
		gone(if on then share else 1)
	end
end

return ComicBar
