-- Main menu: a full-screen comic page. Panels: STATS and SHOP, PLAY, MAP down the left, and the scene,
-- the whole right column: the player's avatar on a chair (MenuPuppet). Panels are real polygons:
-- seam lines are offset by half a gutter, intersected into corners, and each panel is cut to shape by nested CanvasGroups with a hard-stepped UIGradient per
-- slanted edge (cut()). Outlines are lines drawn corner to corner, so every edge meets its neighbour.
-- Shading: gradient fills, a tiled halftone (assets/fx/make_halftone.py), drop shadows, 3D lettering.
-- Motion: one render step drives spinning / streaming rays, bobbing titles, hover and the PLAY burst.
-- Menu.active is true until Play is pressed; the rest of the client ignores input while it is.
-- M in the game brings it back (Menu.reopen).
-- STATS and SHOP are their own pages under the menu: the menu page turns off by its corner (turn()).
local ContextActionService = game:GetService("ContextActionService")
local GuiService = game:GetService("GuiService")
local Lighting = game:GetService("Lighting")
local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local MenuPuppet = require(script.Parent:WaitForChild("MenuPuppet"))
local Shop = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Shop"))

local player = Players.LocalPlayer
local camera = workspace.CurrentCamera

local NAVY = Color3.fromRGB(44, 58, 94)
local WHITE = Color3.fromRGB(255, 255, 255)
local BLACK = Color3.fromRGB(20, 20, 24)
local GREEN = Color3.fromRGB(104, 146, 56)
local YELLOW = Color3.fromRGB(252, 200, 50)
local RED = Color3.fromRGB(232, 70, 56)
local BLUE = Color3.fromRGB(40, 70, 140)
local ORANGE = Color3.fromRGB(255, 170, 40)
local PURPLE = Color3.fromRGB(135, 70, 210)
local IDLE = Color3.fromRGB(228, 228, 228) -- panel tint at rest; hover lifts it to white
local FONT = Enum.Font.LuckiestGuy
local BURST_IMAGE = "rbxassetid://121244599706688" -- same starburst as Fx.pop
local HALFTONE_IMAGE = "rbxassetid://82675619059195" -- assets/fx/halftone.png, 64px tile
-- Setting: show the MODE tile beside MAP. Off: MAP fills the whole bottom-left and the mode stays SANDBOX.
local SHOW_MODES = false
-- ponytail: only the choice is kept (Menu.mode); the server has no modes yet, send it like the map once it does.
local MODES = { "SANDBOX", "REALISM", "ZOMBIES" }
local MAPS = { "ARENA", "TIMES SQUARE" } -- keys of SPAWNS on the server; "FACTORY" and "PORT" off (server MAP_ON), "CITY SQUARE" hidden while in development (see City.luau)
local POWS = { "POW!", "BAM!", "ZOOM!", "WHAM!", "BOOM!" }
local MARGIN = 16 -- px of white page round the panels
local GAP = 9 -- px, half the white gutter between panels
local INK = 4 -- px, outline thickness

-- Seam lines across the page, each through two points in page scale (extended to infinity), and the
-- panels between them: STATS, SHOP, MAP, PLAY, the scene, in that order.
-- The layout is a poster (docs/menu-concepts.md compares it with the two others tried): the scene is
-- the whole right column, with the avatar on its chair; PLAY keeps the
-- biggest panel on the left. The scene stays a plain rectangle (no slanted edge): its ViewportFrames do
-- not render inside a CanvasGroup. Each panel has one slanted edge at most (SHOP_SEAMS says why).
local SEAMS = {
	H1 = { Vector2.new(0, 0.27), Vector2.new(0.56, 0.27) }, -- under STATS and SHOP, over PLAY
	VS = { Vector2.new(0.56, 0), Vector2.new(0.56, 1) }, -- the left column | the scene
	V1 = { Vector2.new(0.31, 0), Vector2.new(0.25, 0.27) }, -- STATS | SHOP
	H2 = { Vector2.new(0, 0.68), Vector2.new(0.56, 0.75) }, -- PLAY over MAP (low, so PLAY gets the bigger panel)
	VM = { Vector2.new(0.31, 0.75), Vector2.new(0.29, 1) }, -- MAP | MODE
}
local SCENE = {
	avatar = { x = 0.5, y = 0.5, zoom = 1.6 / 1.2 }, -- where the avatar sits in the scene (MenuPuppet.new)
}
-- The shop page: rows of four, four and three. Only the top seam slants: a panel with two slanted edges nests
-- one CanvasGroup in another, and those came out plain white now and then (STATS did too). One cut
-- each always renders.
local SHOP_SEAMS = {
	R1 = { Vector2.new(0, 0.35), Vector2.new(1, 0.3) }, -- under the top row
	R2 = { Vector2.new(0, 0.7), Vector2.new(1, 0.7) }, -- over the bottom row (level: one slanted cut per panel at most)
	VA = { Vector2.new(0.25, 0), Vector2.new(0.25, 1) }, -- top row
	VB = { Vector2.new(0.49, 0), Vector2.new(0.49, 1) },
	VC = { Vector2.new(0.76, 0), Vector2.new(0.76, 1) },
	VD = { Vector2.new(0.23, 0), Vector2.new(0.23, 1) }, -- middle row
	VE = { Vector2.new(0.51, 0), Vector2.new(0.51, 1) },
	VF = { Vector2.new(0.74, 0), Vector2.new(0.74, 1) },
	VG = { Vector2.new(0.33, 0), Vector2.new(0.33, 1) }, -- bottom row
	VH = { Vector2.new(0.67, 0), Vector2.new(0.67, 1) },
}
-- The stats page: three columns between a top and a bottom row, tilted the other way from the shop;
-- one slanted edge per panel at most, like the shop (SHOP_SEAMS says why).
local STATS_SEAMS = {
	R1 = { Vector2.new(0, 0.3), Vector2.new(1, 0.24) }, -- under the top row
	V1 = { Vector2.new(0.44, 0), Vector2.new(0.44, 1) }, -- top row: left | right
	V2 = { Vector2.new(0.32, 0), Vector2.new(0.32, 1) }, -- middle: left | centre
	V3 = { Vector2.new(0.68, 0), Vector2.new(0.68, 1) }, -- middle: centre | right
	R2 = { Vector2.new(0, 0.73), Vector2.new(1, 0.73) }, -- over the bottom row
	V4 = { Vector2.new(0.52, 0), Vector2.new(0.52, 1) }, -- bottom row: left | right
}
for _, seams in { SEAMS, SHOP_SEAMS, STATS_SEAMS } do
	seams.TOP = { Vector2.new(0, 0), Vector2.new(1, 0) }
	seams.BOTTOM = { Vector2.new(0, 1), Vector2.new(1, 1) }
	seams.LEFT = { Vector2.new(0, 0), Vector2.new(0, 1) }
	seams.RIGHT = { Vector2.new(1, 0), Vector2.new(1, 1) }
end
local OUTER = { TOP = true, BOTTOM = true, LEFT = true, RIGHT = true }

-- A horizontal or vertical edge of a convex panel lies on its bounding box, so it needs no cut.
-- (Fewer CanvasGroups matters: over the texture budget, effects inside them stop rendering.)
local function slanted(seams, name: string): boolean
	local a, b = seams[name][1], seams[name][2]
	return a.X ~= b.X and a.Y ~= b.Y
end

-- One state table for every build of the menu: Menu.reopen runs a fresh copy of this module, and the
-- rest of the client keeps reading Menu.active off the table it required first.
local SHARED: any = shared
local Menu = SHARED.RagdollMenu or {}
SHARED.RagdollMenu = Menu
local source = SHARED.RagdollMenuSource or script -- the original, to copy from
SHARED.RagdollMenuSource = source
Menu.active = true
local mapIndex = Menu.mapIndex or 1 -- back from the game: the map it was on
local modeIndex = 1
local tickers: { (number) -> () } = {} -- run every frame with the time since the menu opened
local start = os.clock()

-- Sink walking input while the menu is up (no PlayerModule dependency).
ContextActionService:BindActionAtPriority("MenuSink", function()
	return Enum.ContextActionResult.Sink
end, false, Enum.ContextActionPriority.High.Value, Enum.KeyCode.W, Enum.KeyCode.A, Enum.KeyCode.S, Enum.KeyCode.D, Enum.KeyCode.Space, Enum.KeyCode.Up, Enum.KeyCode.Down, Enum.KeyCode.Left, Enum.KeyCode.Right)
camera.CameraType = Enum.CameraType.Scriptable

local blur = Instance.new("BlurEffect")
blur.Size = 16
blur.Parent = Lighting

local gui = Instance.new("ScreenGui")
gui.Name = "Menu"
gui.ResetOnSpawn = false
gui.IgnoreGuiInset = true
gui.DisplayOrder = 10
gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling -- ZIndex below is per parent
gui.Parent = player:WaitForChild("PlayerGui")

local function new(class: string, parent: Instance?, props): any
	local o = Instance.new(class)
	if o:IsA("GuiObject") then
		o.BorderSizePixel = 0
	end
	for k, v in props or {} do
		o[k] = v
	end
	o.Parent = parent
	return o
end

local function tween(o: Instance, t: number, goal, style: Enum.EasingStyle?, dir: Enum.EasingDirection?)
	local tw = TweenService:Create(o, TweenInfo.new(t, style or Enum.EasingStyle.Quad, dir or Enum.EasingDirection.Out), goal)
	tw:Play()
	return tw
end

local function stroke(parent: Instance, thickness: number, color: Color3?)
	return new("UIStroke", parent, { Thickness = thickness, Color = color or BLACK, LineJoinMode = Enum.LineJoinMode.Miter })
end

-- Top-to-bottom shading: light on top, deep (toward ink, default black) at the bottom.
local function shade(parent: Instance, color: Color3, rotation: number?, ink: Color3?)
	return new("UIGradient", parent, {
		Rotation = rotation or 90,
		Color = ColorSequence.new({
			ColorSequenceKeypoint.new(0, color:Lerp(WHITE, 0.3)),
			ColorSequenceKeypoint.new(0.55, color),
			ColorSequenceKeypoint.new(1, ink or color:Lerp(BLACK, 0.35)),
		}),
	})
end

-- Comic lettering: scaled text with a black outline.
local function letters(parent: Instance, text: string, props): TextLabel
	local l = new("TextLabel", parent, { BackgroundTransparency = 1, Font = FONT, Text = text, TextScaled = true, TextColor3 = WHITE })
	for k, v in props do
		l[k] = v
	end
	if l.TextColor3 ~= BLACK then -- black lettering on white needs no outline
		stroke(l, 3)
	end
	return l
end

-- 3D lettering: a black copy pushed down-right, then the shaded word on top. Returns both.
local function bigLetters(parent: Instance, text: string, color: Color3, props): (TextLabel, TextLabel)
	local back = letters(parent, text, props)
	back.TextColor3 = BLACK
	stroke(back, 3) -- same outline as the word, so TextScaled fits both the same
	back.Position += UDim2.fromOffset(5, 6)
	local word = letters(parent, text, props)
	word.ZIndex = back.ZIndex + 1
	shade(word, color)
	return word, back
end

-- Printed dot shading, dense toward the bottom-right.
local function halftone(parent: GuiObject, color: Color3, zIndex: number)
	local dots = new("ImageLabel", parent, {
		BackgroundTransparency = 1,
		Size = UDim2.fromScale(1, 1),
		Image = HALFTONE_IMAGE,
		ImageColor3 = color,
		ScaleType = Enum.ScaleType.Tile,
		TileSize = UDim2.fromOffset(13, 13),
		ZIndex = zIndex,
	})
	new("UIGradient", dots, {
		Rotation = 35,
		Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.4, 0.9),
			NumberSequenceKeypoint.new(1, 0.15),
		}),
	})
	return dots
end

-- Rays from a point (scale coords, inside a clipping panel): wide ones read as a sunburst, thin ones
-- as speed lines. spin turns them (deg/s), stream slides them in toward the centre (px/s).
-- Returns the centre frame, so a panel can move the burst onto its own centroid (layout()).
local function rays(parent: GuiObject, cx: number, cy: number, count: number, width: number, inner: number, color: Color3, transparency: number, spin: number, stream: number?): Frame
	local centre = new("Frame", parent, { BackgroundTransparency = 1, Position = UDim2.fromScale(cx, cy), ZIndex = 2 })
	local bars = {}
	for i = 1, count do
		local hub = new("Frame", centre, { BackgroundTransparency = 1 })
		local w = width * (1 + (i % 2) * 0.6)
		local bar = new("Frame", hub, { BackgroundColor3 = color, BackgroundTransparency = transparency, Size = UDim2.fromOffset(2000, w), Position = UDim2.fromOffset(inner + (i % 4) * 25, -w / 2) })
		bars[i] = { hub = hub, bar = bar, angle = i * 360 / count + (i % 3) * 2, w = w, phase = (i * 37) % 140 }
	end
	table.insert(tickers, function(t: number)
		for _, b in bars do
			b.hub.Rotation = b.angle + spin * t
			if stream then
				b.bar.Position = UDim2.fromOffset(inner + (b.phase - stream * t) % 140, -b.w / 2)
			end
		end
	end)
	return centre
end

-- Polygon geometry (page pixels) ---------------------------------------------------------------
-- A seam moved `off` px along its normal toward `inside`: returns a point, direction, inward normal.
local function offsetLine(seams, name: string, size: Vector2, inside: Vector2, off: number): (Vector2, Vector2, Vector2)
	local a, b = seams[name][1] * size, seams[name][2] * size
	local d = (b - a).Unit
	local n = Vector2.new(-d.Y, d.X)
	if (inside - a):Dot(n) < 0 then
		n = -n
	end
	return a + n * off, d, n
end

local function intersect(p: Vector2, d: Vector2, q: Vector2, e: Vector2): Vector2
	local cross = d.X * e.Y - d.Y * e.X
	local t = ((q.X - p.X) * e.Y - (q.Y - p.Y) * e.X) / cross
	return p + d * t
end

-- Cut a CanvasGroup of the given pixel size along a line (point a, inward normal n, both local):
-- the side n points to stays. UIGradient runs in pixels from the box centre, its 0..1 spanning
-- 2 * min(W / |cos r|, H / |sin r|) (measured in Studio).
-- Where the cut falls on the gradient (unclamped) and its antialiasing step; t outside
-- [soft, 1 - 2 * soft] means the gradient cannot reach the line from a box this size.
local function reach(size: Vector2, a: Vector2, n: Vector2): (number, number)
	local r = math.atan2(n.Y, n.X)
	local c, s = math.abs(math.cos(r)), math.abs(math.sin(r))
	local span = math.min(c > 1e-4 and size.X / c or math.huge, s > 1e-4 and size.Y / s or math.huge)
	local soft = 1.2 / span -- about a pixel of antialiasing
	return 0.5 + (a - size / 2):Dot(n) / span, soft
end

local function cut(gradient: UIGradient, size: Vector2, a: Vector2, n: Vector2)
	local r = math.atan2(n.Y, n.X)
	local t, soft = reach(size, a, n)
	local t0 = math.clamp(t, soft, 1 - soft * 2)
	gradient.Rotation = math.deg(r)
	gradient.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(t0, 1),
		NumberSequenceKeypoint.new(t0 + soft, 0),
		NumberSequenceKeypoint.new(1, 0),
	})
end

local function inside(poly: { Vector2 }, p: Vector2): boolean
	local sign = 0
	for i, a in poly do
		local b = poly[i % #poly + 1]
		local cross = (b.X - a.X) * (p.Y - a.Y) - (b.Y - a.Y) * (p.X - a.X)
		if cross ~= 0 then
			if sign ~= 0 and (cross > 0) ~= (sign > 0) then
				return false
			end
			sign = cross
		end
	end
	return true
end

-- Page -----------------------------------------------------------------------------------------
local back = new("Frame", gui, { Size = UDim2.fromScale(1, 1), BackgroundColor3 = WHITE })
shade(back, NAVY, 70)
halftone(back, BLACK, 1).ImageTransparency = 0.6
local PAGE_HOME = UDim2.fromScale(0.5, 0.5)
-- Each page lies on its own full-screen sheet; the menu's inner frame moves into a cutting
-- CanvasGroup while the page turns (turn()).
local function sheet(z: number): (Frame, Frame)
	local s = new("Frame", back, { BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), ZIndex = z })
	return s, new("Frame", s, { BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1) })
end
local menuSheet, menuInner = sheet(3)
-- A page under the menu (shop, stats), shown only while the menu turns off it or back onto it.
local function underPage(): (Frame, Frame)
	local s, inner = sheet(2)
	s.Visible = false
	new("Frame", inner, {
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.new(0.5, 14, 0.5, 16),
		Size = UDim2.fromScale(0.97, 0.95),
		BackgroundColor3 = BLACK,
		BackgroundTransparency = 0.5,
		ZIndex = 2,
	})
	return s, new("Frame", inner, { AnchorPoint = Vector2.new(0.5, 0.5), Position = PAGE_HOME, Size = UDim2.fromScale(0.97, 0.95), BackgroundColor3 = WHITE, ZIndex = 3 })
end
local shopSheet, shopPage = underPage()
local statsSheet, statsPage = underPage()
local pageShadow = new("Frame", menuInner, {
	AnchorPoint = Vector2.new(0.5, 0.5),
	Position = UDim2.new(0.5, 14, 1.6, 16),
	Size = UDim2.fromScale(0.97, 0.95),
	BackgroundColor3 = BLACK,
	BackgroundTransparency = 0.5,
	ZIndex = 2,
})
local page = new("Frame", menuInner, {
	AnchorPoint = Vector2.new(0.5, 0.5),
	Position = UDim2.fromScale(0.5, 1.6), -- slides up
	Size = UDim2.fromScale(0.97, 0.95),
	BackgroundColor3 = WHITE,
	ZIndex = 3,
})

-- Panels ---------------------------------------------------------------------------------------
-- Each panel: its boundary seams in order round the polygon, a point inside it (page scale), its
-- colours, and the page-scale box its title sits in.
type Panel = {
	edges: { string },
	inside: Vector2,
	color: Color3,
	ink: Color3,
	inset: number?,
	art: Frame?, -- background silhouettes, kept on the bounding box (layoutPage)
	burst: Frame?, -- rays centre, kept on the polygon's centroid -- share of the bounding box the overlay (titles) covers, centred on the panel
	outer: GuiObject?,
	clip: Frame?,
	groups: { CanvasGroup }?,
	cuts: { string }?, -- the slanted edge each group cuts, steepest first
	gradients: { UIGradient }?,
	content: CanvasGroup?,
	lines: { Frame }?,
	overlay: Frame?,
	poly: { Vector2 }?,
	words: { TextLabel }?,
	wordScales: { UIScale }?,
	onClick: (() -> ())?,
	word: string?, -- what the click's POW says (random when nil)
	page: Frame?,
	seams: any,
}
local PANELS: { Panel } = {
	{ edges = { "TOP", "V1", "H1", "LEFT" }, inside = Vector2.new(0.12, 0.13), color = PURPLE, ink = Color3.fromRGB(45, 15, 90) },
	{ edges = { "TOP", "VS", "H1", "V1" }, inside = Vector2.new(0.43, 0.13), color = GREEN, ink = Color3.fromRGB(30, 70, 25) }, -- SHOP: green, money's colour (not yellow: PLAY below it is)
	{ edges = { "H2", SHOW_MODES and "VM" or "VS", "BOTTOM", "LEFT" }, inside = Vector2.new(0.15, 0.9), color = RED, ink = Color3.fromRGB(140, 15, 30) }, -- MAP, bottom left
	{ edges = { "H1", "VS", "H2", "LEFT" }, inside = Vector2.new(0.28, 0.47), color = YELLOW, ink = Color3.fromRGB(235, 105, 25) }, -- PLAY, in the middle
	{ edges = { "TOP", "RIGHT", "BOTTOM", "VS" }, inside = Vector2.new(0.8, 0.5), color = BLUE, ink = Color3.fromRGB(10, 20, 60), inset = 1 }, -- the scene
}
if SHOW_MODES then
	table.insert(PANELS, { edges = { "H2", "VS", "BOTTOM", "VM" }, inside = Vector2.new(0.45, 0.88), color = GREEN, ink = Color3.fromRGB(30, 70, 25) }) -- MODE, beside MAP
end
local SKY = Color3.fromRGB(60, 140, 225)
local LIME = Color3.fromRGB(110, 190, 60)
local SHOP_PANELS: { Panel } = {
	{ edges = { "TOP", "VA", "R1", "LEFT" }, inside = Vector2.new(0.12, 0.15), color = SKY, ink = Color3.fromRGB(15, 50, 120) },
	{ edges = { "TOP", "VB", "R1", "VA" }, inside = Vector2.new(0.38, 0.15), color = YELLOW, ink = Color3.fromRGB(235, 105, 25) },
	{ edges = { "TOP", "VC", "R1", "VB" }, inside = Vector2.new(0.62, 0.15), color = RED, ink = Color3.fromRGB(140, 15, 30) },
	{ edges = { "TOP", "RIGHT", "R1", "VC" }, inside = Vector2.new(0.88, 0.15), color = LIME, ink = Color3.fromRGB(30, 90, 25) },
	{ edges = { "R1", "VD", "R2", "LEFT" }, inside = Vector2.new(0.12, 0.5), color = LIME, ink = Color3.fromRGB(30, 90, 25) },
	{ edges = { "R1", "VE", "R2", "VD" }, inside = Vector2.new(0.38, 0.5), color = RED, ink = Color3.fromRGB(140, 15, 30) },
	{ edges = { "R1", "VF", "R2", "VE" }, inside = Vector2.new(0.62, 0.5), color = SKY, ink = Color3.fromRGB(15, 50, 120) },
	{ edges = { "R1", "RIGHT", "R2", "VF" }, inside = Vector2.new(0.88, 0.5), color = YELLOW, ink = Color3.fromRGB(235, 105, 25) },
	{ edges = { "R2", "VG", "BOTTOM", "LEFT" }, inside = Vector2.new(0.17, 0.85), color = SKY, ink = Color3.fromRGB(15, 50, 120) }, -- BACK
	{ edges = { "R2", "VH", "BOTTOM", "VG" }, inside = Vector2.new(0.5, 0.85), color = YELLOW, ink = Color3.fromRGB(235, 105, 25) },
	{ edges = { "R2", "RIGHT", "BOTTOM", "VH" }, inside = Vector2.new(0.83, 0.85), color = LIME, ink = Color3.fromRGB(30, 90, 25) },
}
local STATS_PANELS: { Panel } = {
	{ edges = { "TOP", "V1", "R1", "LEFT" }, inside = Vector2.new(0.2, 0.12), color = RED, ink = Color3.fromRGB(140, 15, 30) },
	{ edges = { "TOP", "RIGHT", "R1", "V1" }, inside = Vector2.new(0.75, 0.1), color = SKY, ink = Color3.fromRGB(15, 50, 120) },
	{ edges = { "R1", "V2", "R2", "LEFT" }, inside = Vector2.new(0.15, 0.5), color = YELLOW, ink = Color3.fromRGB(235, 105, 25) },
	{ edges = { "R1", "V3", "R2", "V2" }, inside = Vector2.new(0.5, 0.5), color = LIME, ink = Color3.fromRGB(30, 90, 25) },
	{ edges = { "R1", "RIGHT", "R2", "V3" }, inside = Vector2.new(0.85, 0.5), color = RED, ink = Color3.fromRGB(140, 15, 30) },
	{ edges = { "R2", "V4", "BOTTOM", "LEFT" }, inside = Vector2.new(0.25, 0.88), color = SKY, ink = Color3.fromRGB(15, 50, 120) },
	{ edges = { "R2", "RIGHT", "BOTTOM", "V4" }, inside = Vector2.new(0.8, 0.88), color = YELLOW, ink = Color3.fromRGB(235, 105, 25) },
}

local function build(pg: Frame, seams, panels: { Panel })
	for _, p in panels do
		p.page, p.seams = pg, seams
		-- A clipping frame the size of the bounding box does the straight edges; inside it, one nested
		-- CanvasGroup per slanted edge does the cuts. The groups are a square as wide as the box's
		-- diagonal: a UIGradient only reaches min(W/|cos|, H/|sin|) round its centre and clamps past
		-- that, so on a long flat box a seam through a corner (V1 on STATS) was out of its reach and the
		-- cut fell short, leaving a white strip. A panel with no slanted edge is just the clipping frame
		-- (the scene's ViewportFrame stays out of CanvasGroups that way).
		-- Only a group whose cut needs it is that big square (layout() checks); the rest are the bare
		-- box. Steep cuts go outermost, so the square wraps the box and not the other way round. All
		-- squares made the menu ~8 Mpx of group textures: over the budget, and STATS / SHOP flashed white.
		local clip = new("Frame", pg, { BackgroundTransparency = 1, ClipsDescendants = true, ZIndex = 2 })
		local cuts = {}
		for _, edge in p.edges do
			if slanted(seams, edge) then
				table.insert(cuts, edge)
			end
		end
		local function steep(edge: string): number
			local d = seams[edge][2] - seams[edge][1]
			return math.abs(d.Y / d.X)
		end
		table.sort(cuts, function(a, b)
			return steep(a) > steep(b)
		end)
		local groups, parent = {}, clip
		for _ in cuts do
			local g = new("CanvasGroup", parent, { BackgroundTransparency = 1, GroupColor3 = #groups == 0 and IDLE or WHITE, ZIndex = 2 })
			new("UIGradient", g, {})
			table.insert(groups, g)
			parent = g
		end
		p.clip, p.groups, p.cuts, p.content, p.outer = clip, groups, cuts, parent, groups[1] or clip
		local fill = new("Frame", parent, { Size = UDim2.fromScale(1, 1), BackgroundColor3 = WHITE })
		p.gradients = { shade(fill, p.color, 60, p.color:Lerp(p.ink, 0.5)), halftone(parent, p.ink, 3):FindFirstChildOfClass("UIGradient") :: UIGradient }
		p.lines = {}
		for i = 1, #p.edges do
			p.lines[i] = new("Frame", pg, { AnchorPoint = Vector2.new(0.5, 0.5), BackgroundColor3 = BLACK, ZIndex = 4 })
		end
		p.overlay = new("Frame", pg, { BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5), ZIndex = 5 }) -- placed by layout()
	end
end
build(page, SEAMS, PANELS)
build(shopPage, SHOP_SEAMS, SHOP_PANELS)
build(statsPage, STATS_SEAMS, STATS_PANELS)

-- Engine quirk: a UIGradient deep in nested CanvasGroups can render stale (a blue panel came out
-- grey) until it changes; flicking Enabled once makes the group redraw it.
local function kick(p: Panel)
	for _, g in p.gradients :: { UIGradient } do
		g.Enabled = false
	end
	task.defer(function()
		for _, g in p.gradients :: { UIGradient } do
			g.Enabled = true
		end
	end)
end

-- Recompute every polygon from the page's pixel size (on open and on any resize).
local function layoutPage(pg: Frame, panels: { Panel })
	local size = pg.AbsoluteSize
	if size.X < 1 or size.Y < 1 then
		return
	end
	for _, p in panels do
		local inner = p.inside * size
		local lines = {}
		for i, edge in p.edges do
			local a, d, n = offsetLine(p.seams, edge, size, inner, OUTER[edge] and MARGIN or GAP)
			lines[i] = { a = a, d = d, n = n, edge = edge }
		end
		local poly = {}
		for i, line in lines do
			local nextLine = lines[i % #lines + 1]
			poly[i] = intersect(line.a, line.d, nextLine.a, nextLine.d) -- corner where this edge meets the next
		end
		p.poly = poly
		local lo, hi = poly[1], poly[1]
		for _, v in poly do
			lo, hi = lo:Min(v), hi:Max(v)
		end
		lo, hi = Vector2.new(math.floor(lo.X), math.floor(lo.Y)), Vector2.new(math.ceil(hi.X), math.ceil(hi.Y))
		local box = hi - lo
		local clip = p.clip :: Frame
		clip.Position = UDim2.fromOffset(lo.X, lo.Y)
		clip.Size = UDim2.fromOffset(box.X, box.Y)
		-- each group: the bare box if its gradient reaches its cut from there, else the square
		local byEdge = {}
		for _, line in lines do
			byEdge[line.edge] = line
		end
		local side = math.ceil(box.Magnitude)
		local squareAt = lo + Vector2.new(math.floor((box.X - side) / 2), math.floor((box.Y - side) / 2))
		local origin = lo -- page position of the content's frame
		for i, g in p.groups :: { CanvasGroup } do
			local line = byEdge[(p.cuts :: { string })[i]]
			local at, size = lo, box
			local t, soft = reach(box, line.a - lo, line.n)
			if t < soft or t > 1 - soft * 2 then
				at, size = squareAt, Vector2.new(side, side)
			end
			g.Position = UDim2.fromOffset(at.X - origin.X, at.Y - origin.Y)
			g.Size = UDim2.fromOffset(size.X, size.Y)
			cut(g:FindFirstChildOfClass("UIGradient") :: UIGradient, size, line.a - at, line.n)
			origin = at
		end
		if p.art then
			p.art.Position = UDim2.fromOffset(lo.X - origin.X, lo.Y - origin.Y)
			p.art.Size = UDim2.fromOffset(box.X, box.Y)
		end
		-- titles sit on the polygon's area centroid (a plain mean of the corners leans toward
		-- corners that bunch up, like SHOP's two at the bottom-left)
		local area, centre = 0, Vector2.zero
		for i, a in poly do
			local b = poly[i % #poly + 1]
			local cross = a.X * b.Y - b.X * a.Y
			area += cross
			centre += (a + b) * cross
		end
		centre /= 3 * area
		local overlay = p.overlay :: Frame
		overlay.Position = UDim2.fromOffset(centre.X, centre.Y)
		overlay.Size = UDim2.fromOffset(box.X * (p.inset or 0.72), box.Y * (p.inset or 0.72))
		if p.burst then
			p.burst.Position = UDim2.fromOffset(centre.X - origin.X, centre.Y - origin.Y)
		end
		-- outlines run corner to corner plus half a stroke past each end, so corners close up
		for i, a in poly do
			local b = poly[i % #poly + 1]
			local along = b - a
			local frame = (p.lines :: { Frame })[i]
			local mid = (a + b) / 2
			frame.Position = UDim2.fromOffset(mid.X, mid.Y)
			frame.Size = UDim2.fromOffset(along.Magnitude + INK, INK)
			frame.Rotation = math.deg(math.atan2(along.Y, along.X))
		end
		kick(p)
	end
end
-- ADMIN: a red rubber stamp over STATS's bottom-right corner, admins only (server/Admin sets the
-- attribute). It opens the admin panel (client/AdminPanel), whose own top-left button hides while
-- the menu is up, so the corner under Roblox's top bar stays clear.
local stamp = new("Frame", page, { BackgroundTransparency = 1, AnchorPoint = Vector2.new(1, 0.5), Size = UDim2.fromScale(0.09, 0.07), Rotation = -6, ZIndex = 6, Visible = false })
new("Frame", stamp, { Size = UDim2.fromScale(1, 1), Position = UDim2.fromOffset(4, 5), BackgroundColor3 = BLACK })
local stampFace = new("Frame", stamp, { Size = UDim2.fromScale(1, 1), BackgroundColor3 = Color3.fromRGB(224, 40, 40) })
stroke(stampFace, 3)
letters(stampFace, "ADMIN", { Position = UDim2.fromScale(0.1, 0.18), Size = UDim2.fromScale(0.8, 0.64) })
local stampScale = new("UIScale", stamp, {})
local function placeStamp()
	local corner = PANELS[1].poly and (PANELS[1].poly :: { Vector2 })[2] -- where V1 meets H1
	if corner then
		stamp.Position = UDim2.fromOffset(corner.X - 12, corner.Y)
	end
end
function Menu.setAdminVisible(on: boolean)
	stamp.Visible = on
end
local function adminChanged()
	Menu.setAdminVisible(player:GetAttribute("Admin") == true)
end
adminChanged()
player:GetAttributeChangedSignal("Admin"):Connect(adminChanged)
local adminPanel = nil -- client/AdminPanel, once it has loaded (it waits for the server's remote)
task.spawn(function()
	adminPanel = require(script.Parent:WaitForChild("AdminPanel")) :: any
	adminPanel.button.Visible = not Menu.active
end)

local function layout()
	layoutPage(page, PANELS)
	layoutPage(shopPage, SHOP_PANELS)
	layoutPage(statsPage, STATS_PANELS)
	placeStamp()
end
page:GetPropertyChangedSignal("AbsoluteSize"):Connect(layout)
layout()

-- The page facing the player: the menu, or the shop once the page has turned.
local current = { frame = page, panels = PANELS }
local MENU_FACE = current
local SHOP_FACE = { frame = shopPage, panels = SHOP_PANELS, sheet = shopSheet }
local STATS_FACE = { frame = statsPage, panels = STATS_PANELS, sheet = statsSheet }

-- Click feedback: a comic word in a starburst at the mouse, and the page jolts.
local function pow(word: string?)
	local at = UserInputService:GetMouseLocation()
	local holder = new("Frame", gui, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(at.X, at.Y), Size = UDim2.fromOffset(190, 120), BackgroundTransparency = 1, Rotation = math.random(-15, 15), ZIndex = 40 })
	new("ImageLabel", holder, { BackgroundTransparency = 1, Image = BURST_IMAGE, Size = UDim2.fromScale(1, 1), ZIndex = 40 })
	local text = letters(holder, word or POWS[math.random(#POWS)], { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.48), Size = UDim2.fromScale(0.62, 0.42), ZIndex = 41 })
	shade(text, YELLOW)
	local scale = new("UIScale", holder, { Scale = 0.2 })
	tween(scale, 0.18, { Scale = 1 }, Enum.EasingStyle.Back)
	task.delay(0.35, function()
		tween(scale, 0.15, { Scale = 0 }, Enum.EasingStyle.Back, Enum.EasingDirection.In)
		task.wait(0.16)
		holder:Destroy()
	end)
	local pg = current.frame
	pg.Position = PAGE_HOME + UDim2.fromOffset(math.random(-9, 9), math.random(-7, 7))
	tween(pg, 0.4, { Position = PAGE_HOME }, Enum.EasingStyle.Elastic)
end

-- Panel contents -------------------------------------------------------------------------------
local titles = {} -- { word, shadow, phase } bobbing in the render step

-- A panel's title and an optional value line in the panel's overlay (n staggers the title bob).
local function title(p: Panel, n: number, text: string, color: Color3, withValue: boolean): TextLabel?
	local o = p.overlay :: Frame
	local word, wordBack = bigLetters(o, text, color, { Position = UDim2.fromScale(0.1, withValue and 0.02 or 0.15), Size = UDim2.fromScale(0.8, withValue and 0.56 or 0.7), Rotation = -5, ZIndex = 2 })
	table.insert(titles, { word, wordBack, n * 1.7 })
	p.words = { word, wordBack }
	if not withValue then
		return nil
	end
	local at = UDim2.fromScale(0.5, 0.8)
	new("Frame", o, { AnchorPoint = Vector2.new(0.5, 0.5), Position = at + UDim2.fromOffset(5, 6), Size = UDim2.fromScale(0.62, 0.26), BackgroundColor3 = BLACK, Rotation = 2, ZIndex = 3 }) -- box shadow
	local box = new("Frame", o, { AnchorPoint = Vector2.new(0.5, 0.5), Position = at, Size = UDim2.fromScale(0.62, 0.26), BackgroundColor3 = WHITE, Rotation = 2, ZIndex = 3 })
	stroke(box, 3)
	new("UIScale", box, {})
	return letters(box, "", { Position = UDim2.fromScale(0.04, 0.1), Size = UDim2.fromScale(0.92, 0.8), TextColor3 = BLACK, ZIndex = 4 })
end

local statP, shopP, mapP, playP, sceneP = PANELS[1], PANELS[2], PANELS[3], PANELS[4], PANELS[5]

-- Background art: flat silhouettes a shade darker than the panel, over its rays. Each sits
-- in a square (scale 0..1 inside it) so the shapes keep their proportions on any screen.
local function icon(art: Frame, x: number, y: number, size: number, rotation: number): Frame
	local f = new("Frame", art, { BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(x, y), Size = UDim2.fromScale(size, size), Rotation = rotation })
	new("UIAspectRatioConstraint", f, { DominantAxis = Enum.DominantAxis.Height })
	return f
end
local function blob(parent: Instance, c: Color3, x: number, y: number, w: number, h: number, round: number?, rotation: number?): Frame
	local f = new("Frame", parent, { BackgroundColor3 = c, Position = UDim2.fromScale(x, y), Size = UDim2.fromScale(w, h), Rotation = rotation or 0 })
	if round then
		new("UICorner", f, { CornerRadius = UDim.new(round, 0) })
	end
	return f
end
local function ring(parent: Instance, c: Color3, x: number, y: number, w: number, h: number, width: number)
	local f = new("Frame", parent, { BackgroundTransparency = 1, Position = UDim2.fromScale(x, y), Size = UDim2.fromScale(w, h) })
	new("UICorner", f, { CornerRadius = UDim.new(0.5, 0) })
	local s = new("UIStroke", f, { Color = c })
	local function fit()
		s.Thickness = (f.Parent :: GuiObject).AbsoluteSize.X * width
	end
	f:GetPropertyChangedSignal("AbsoluteSize"):Connect(fit)
	fit()
end
local function sparkle(parent: Instance, c: Color3, x: number, y: number, s: number)
	blob(parent, c, x - s * 0.08, y - s / 2, s * 0.16, s, 0.5)
	blob(parent, c, x - s / 2, y - s * 0.08, s, s * 0.16, 0.5)
end
local function glyph(parent: Instance, c: Color3, text: string, x: number, y: number, s: number)
	new("TextLabel", parent, { BackgroundTransparency = 1, Font = FONT, Text = text, TextScaled = true, TextColor3 = c, Position = UDim2.fromScale(x, y), Size = UDim2.fromScale(s, s) })
end
local function dashes(parent: Instance, c: Color3, points: { Vector2 })
	for i = 1, #points - 1 do
		local a, b = points[i], points[i + 1]
		local n = math.max(1, math.floor((b - a).Magnitude / 0.075))
		for k = 0, n - 1 do
			local at = a:Lerp(b, (k + 0.5) / n)
			new("Frame", parent, { BackgroundColor3 = c, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(at.X, at.Y), Size = UDim2.fromScale(0.04, 0.018), Rotation = math.deg(math.atan2(b.Y - a.Y, b.X - a.X)) })
		end
	end
end
local function artOf(p: Panel): (Frame, Color3)
	p.art = new("Frame", p.content, { BackgroundTransparency = 1, ZIndex = 3 }) -- over the rays, which washed it out
	return p.art :: Frame, p.color:Lerp(p.ink, 0.35)
end
do -- STATS: a bar chart bottom-left, a trophy top-right
	local art, c = artOf(statP)
	local chart = icon(art, 0.16, 0.72, 0.5, -6)
	for i, h in { 0.35, 0.6, 0.45, 0.85 } do
		blob(chart, c, 0.04 + (i - 1) * 0.24, 0.92 - h, 0.17, h)
	end
	blob(chart, c, 0, 0.92, 1, 0.06)
	local cup = icon(art, 0.82, 0.3, 0.5, 10)
	ring(cup, c, 0.06, 0.1, 0.3, 0.3, 0.07)
	ring(cup, c, 0.64, 0.1, 0.3, 0.3, 0.07)
	blob(cup, c, 0.2, 0.04, 0.6, 0.22)
	blob(cup, c, 0.2, 0.1, 0.6, 0.42, 0.45)
	blob(cup, c, 0.44, 0.48, 0.12, 0.24)
	blob(cup, c, 0.3, 0.7, 0.4, 0.1)
	blob(cup, c, 0.22, 0.8, 0.56, 0.14, 0.15)
end
do -- SHOP: a shopping bag bottom-left, a shining coin top-right
	local art, c = artOf(shopP)
	local bag = icon(art, 0.2, 0.7, 0.55, -8)
	ring(bag, c, 0.34, 0.06, 0.32, 0.4, 0.035) -- a thin handle (a thick one read as a padlock)
	blob(bag, c, 0.1, 0.3, 0.8, 0.66, 0.06)
	blob(bag, shopP.color, 0.1, 0.4, 0.8, 0.025) -- the folded top
	blob(bag, shopP.color, 0.31, 0.33, 0.05, 0.05, 0.5) -- where the handle goes in
	blob(bag, shopP.color, 0.64, 0.33, 0.05, 0.05, 0.5)
	local coin = icon(art, 0.84, 0.3, 0.42, 8)
	blob(coin, c, 0.12, 0.12, 0.76, 0.76, 0.5)
	ring(coin, c, 0.02, 0.02, 0.96, 0.96, 0.03)
	glyph(coin, shopP.color, "$", 0.25, 0.22, 0.5)
	sparkle(coin, c, 1.08, 0.08, 0.3)
	sparkle(coin, c, -0.1, 0.9, 0.22)
	sparkle(coin, c, 1.15, 0.72, 0.18)
end
do -- MAP: a tilted map grid, a dashed route to an X, a compass on the left
	local art, c = artOf(mapP)
	local grid = new("Frame", art, { BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1.3, 1.6), Rotation = -6 })
	local faint = mapP.color:Lerp(mapP.ink, 0.15) -- the grid stays behind the route and compass
	for i = 1, 13 do
		blob(grid, faint, i / 14, 0, 0.004, 1)
	end
	for i = 1, 7 do
		blob(grid, faint, 0, i / 8, 1, 0.008)
	end
	local route = icon(art, 0.84, 0.55, 0.85, 0)
	dashes(route, c, { Vector2.new(0.05, 0.85), Vector2.new(0.3, 0.55), Vector2.new(0.55, 0.72), Vector2.new(0.78, 0.3) })
	blob(route, c, 0.74, 0.14, 0.24, 0.06, nil, 45)
	blob(route, c, 0.74, 0.14, 0.24, 0.06, nil, -45)
	local compass = icon(art, 0.1, 0.42, 0.6, -10)
	ring(compass, c, 0.12, 0.12, 0.76, 0.76, 0.05)
	blob(compass, c, 0.46, 0.02, 0.08, 0.96, 0.5)
	blob(compass, c, 0.22, 0.47, 0.56, 0.06, 0.5)
	blob(compass, c, 0.4, 0.4, 0.2, 0.2, nil, 45)
	glyph(compass, c, "N", 0.6, -0.12, 0.3)
end
statP.burst = rays(statP.content :: GuiObject, 0.5, 0.5, 22, 60, 0, Color3.fromRGB(185, 130, 245), 0.3, 14) -- light purple
title(statP, 1, "STATS", YELLOW, false) -- yellow on purple
shopP.burst = rays(shopP.content :: GuiObject, 0.5, 0.5, 22, 60, 0, Color3.fromRGB(150, 205, 80), 0.3, 14) -- light green
title(shopP, 2, "SHOP", YELLOW, false) -- yellow on green
mapP.burst = rays(mapP.content :: GuiObject, 0.5, 0.5, 18, 70, 0, Color3.fromRGB(255, 120, 100), 0.35, -10)
local mapValue = title(mapP, 3, "MAP", WHITE, true) :: TextLabel -- white on red
-- The map picker: a yellow arrow each side of the name banner (the half of the panel clicked picks
-- the way, mapP.onClick), a dot per map under it.
local ARROW_X = { 0.07, 0.93 }
local function arrow(side: number, text: string): Frame
	local holder = new("Frame", mapP.overlay, { BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(ARROW_X[side], 0.8), Size = UDim2.fromScale(0.3, 0.3), Rotation = side == 1 and -6 or 6, ZIndex = 3 })
	new("UIAspectRatioConstraint", holder, { DominantAxis = Enum.DominantAxis.Height })
	new("Frame", holder, { Size = UDim2.fromScale(1, 1), Position = UDim2.fromOffset(4, 5), BackgroundColor3 = BLACK, ZIndex = 3 })
	local face = new("Frame", holder, { Size = UDim2.fromScale(1, 1), BackgroundColor3 = Color3.fromRGB(255, 212, 38), ZIndex = 3 })
	stroke(face, 3)
	letters(face, text, { Position = UDim2.fromScale(0.15, 0.12), Size = UDim2.fromScale(0.7, 0.8), TextColor3 = BLACK, ZIndex = 3 })
	return holder
end
local mapArrows = { arrow(1, "<"), arrow(2, ">") }
local dotRow = new("Frame", mapP.overlay, { BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0.99), Size = UDim2.fromScale(0.5, 0.1), ZIndex = 3 })
new("UIListLayout", dotRow, { FillDirection = Enum.FillDirection.Horizontal, HorizontalAlignment = Enum.HorizontalAlignment.Center, VerticalAlignment = Enum.VerticalAlignment.Center, Padding = UDim.new(0, 8) })
local mapDots = {}
for i in MAPS do
	mapDots[i] = new("Frame", dotRow, { SizeConstraint = Enum.SizeConstraint.RelativeYY, BackgroundColor3 = BLACK, ZIndex = 3 })
	new("UICorner", mapDots[i], { CornerRadius = UDim.new(0.5, 0) })
	new("UIStroke", mapDots[i], { Thickness = 2, Color = BLACK }) -- round joins: a mitred stroke squares the dot
end
local modeP: Panel? = PANELS[6]
local modeValue: TextLabel? = nil
if modeP then
	modeP.burst = rays(modeP.content :: GuiObject, 0.5, 0.5, 18, 70, 0, Color3.fromRGB(150, 205, 80), 0.35, 10)
	modeValue = title(modeP, 6, "MODE", YELLOW, true) -- yellow on green
end

playP.burst = rays(playP.content :: GuiObject, 0.5, 0.5, 22, 60, 0, ORANGE, 0.3, 14)
local playO = playP.overlay :: Frame
playO.ZIndex = 6 -- over the other panels' outlines and titles: the burst breaks out of its frame
local burst = new("ImageLabel", playO, {
	BackgroundTransparency = 1,
	Image = BURST_IMAGE,
	AnchorPoint = Vector2.new(0.5, 0.5),
	Position = UDim2.fromScale(0.5, 0.5),
	Size = UDim2.fromScale(1.1, 1.5),
	ScaleType = Enum.ScaleType.Fit,
})
for i, deg in { -32, -12, 10, 30, 148, 168, 190, 212 } do -- action sparks off the burst's sides (top and bottom would cross SHOP and MAP)
	local a = math.rad(deg)
	local spark = new("Frame", burst, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5 + math.cos(a) * 0.5, 0.5 + math.sin(a) * 0.5), Size = UDim2.new(0.05 + (i % 2) * 0.03, 0, 0, 6), Rotation = deg, BackgroundColor3 = BLACK })
	new("UICorner", spark, { CornerRadius = UDim.new(0.5, 0) })
end
local playBoost = 1 -- the burst's hover lift, eased in the idle step
local burstScale = new("UIScale", burst, {})
local playText, playTextBack = bigLetters(playO, "PLAY!", YELLOW, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.48), Size = UDim2.fromScale(0.55, 0.5), Rotation = -4, ZIndex = 2 })
playP.words = { playText, playTextBack }

-- Shop page: the game passes (shared/Shop), one per panel in list order, BACK bottom-left.
-- A pass not on sale yet (id 0, or off sale in Creator Hub) says SOON!, an owned one OWNED; a click on the rest opens the purchase.
local SHOP_BACK = 9 -- bottom-left, like BACK on the stats page
local SHOP_SLOTS = { 1, 2, 3, 4, 5, 6, 7, 8, 10, 11 }
local SHOP_TITLE = { YELLOW, RED, YELLOW, YELLOW, YELLOW, YELLOW, YELLOW, RED, WHITE, RED, YELLOW } -- per panel, against its colour
for n, item in Shop.PASSES do
	local i = SHOP_SLOTS[n]
	if not i then
		break
	end
	local p = SHOP_PANELS[i]
	p.burst = rays(p.content :: GuiObject, 0.5, 0.5, 22, 60, 0, p.color:Lerp(WHITE, 0.35), 0.3, i % 2 == 0 and 14 or -14)
	local price = title(p, i, item.name, SHOP_TITLE[i], true) :: TextLabel
	local robux, onSale = item.price, item.pass > 0
	local function show()
		local owned = Shop.owns(player, item.key)
		price.Text = if owned then "OWNED" elseif onSale then "R$ " .. robux else "SOON!"
		p.word = if owned then "OWNED!" elseif onSale then nil else "SOON!"
	end
	show()
	player:GetAttributeChangedSignal(Shop.attribute(item.key)):Connect(show)
	if item.pass > 0 then
		task.spawn(function() -- the real price, as set in Creator Hub
			local ok, info = pcall(MarketplaceService.GetProductInfo, MarketplaceService, item.pass, Enum.InfoType.GamePass)
			if ok and info then
				robux, onSale = info.PriceInRobux or robux, info.IsForSale
				show()
			end
		end)
	end
	p.onClick = function()
		if onSale and not Shop.owns(player, item.key) then
			MarketplaceService:PromptGamePassPurchase(player, item.pass)
		end
	end
end
do
	local p = SHOP_PANELS[SHOP_BACK]
	p.burst = rays(p.content :: GuiObject, 0.5, 0.5, 22, 60, 0, p.color:Lerp(WHITE, 0.35), 0.3, -14)
	title(p, SHOP_BACK, "< BACK", WHITE, false)
	p.word = "BACK!"
end

-- Stats page: one number per panel, BACK bottom-left like on the shop. The numbers are the
-- player's attributes, kept and saved by server/Progress; `show` turns one into its text.
local STUD_METRES = 0.28
local STATS = {
	{ name = "KILLS", attribute = "Kills", show = tostring, color = YELLOW },
	{ name = "BONES BROKEN", attribute = "StatBones", show = tostring, color = YELLOW },
	{ name = "DUMMIES THROWN", attribute = "StatThrown", show = tostring, color = RED },
	{ name = "DISTANCE WALKED", attribute = "StatWalked", show = function(n) return string.format("%.2f km", n * STUD_METRES / 1000) end, color = YELLOW },
	{ name = "LONGEST THROW", attribute = "StatThrow", show = function(n) return math.floor(n * STUD_METRES) .. " m" end, color = YELLOW },
	"BACK",
	{ name = "PLAYTIME", attribute = "StatPlaytime", show = function(n)
		local minutes = math.floor(n / 60)
		return if minutes >= 60 then `{minutes // 60} h {minutes % 60} min` else `{minutes} min`
	end, color = RED },
}
for i, stat in STATS do
	local p = STATS_PANELS[i]
	p.burst = rays(p.content :: GuiObject, 0.5, 0.5, 22, 60, 0, p.color:Lerp(WHITE, 0.35), 0.3, i % 2 == 0 and -14 or 14)
	if stat == "BACK" then
		title(p, i, "< BACK", WHITE, false)
		p.word = "BACK!"
		continue
	end
	local value = title(p, i, stat.name, stat.color, true) :: TextLabel
	local function show()
		value.Text = stat.show(math.floor(tonumber(player:GetAttribute(stat.attribute)) or 0))
	end
	show()
	player:GetAttributeChangedSignal(stat.attribute):Connect(show)
end

layout() -- again, now the bursts exist

-- The player scene: speed lines behind the avatar on its chair, name in a caption box.
rays(sceneP.content :: GuiObject, 0.5, 0.45, 40, 4, 120, WHITE, 0.45, 0, 160)
for _, g in { { 0.95, 0.03, 0.7 }, { 0.8, 0.07, 0.75 }, { 0.6, 0.11, 0.75 }, { 0.38, 0.14, 0.75 } } do -- the spotlight on the floor under the chair: stacked, so it fades out top and bottom too
	local glow = new("Frame", sceneP.content, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.78), Size = UDim2.fromScale(g[1], g[2]), BackgroundColor3 = Color3.fromRGB(150, 210, 255), ZIndex = 3 })
	new("UICorner", glow, { CornerRadius = UDim.new(0.5, 0) })
	new("UIGradient", glow, { Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.5, g[3]), NumberSequenceKeypoint.new(1, 1) }) })
end
local viewport = new("ViewportFrame", sceneP.content, {
	BackgroundTransparency = 1,
	Size = UDim2.fromScale(1, 1),
	Ambient = Color3.fromRGB(150, 150, 165),
	LightColor = Color3.fromRGB(255, 245, 230),
	LightDirection = Vector3.new(-0.6, -1, 0.5),
	ZIndex = 4,
})
local caption = new("Frame", sceneP.overlay, { Position = UDim2.fromOffset(6, 6), Size = UDim2.new(0.5, 0, 0, 40), BackgroundColor3 = YELLOW, Rotation = -2 })
stroke(caption, 3)
letters(caption, player.DisplayName, { Position = UDim2.fromScale(0.05, 0.12), Size = UDim2.fromScale(0.9, 0.76), TextColor3 = BLACK })
-- a standing "like the game" sticker, bottom-right of the scene: no popup, seen on every visit
-- (client/LikePrompt asks in the game; nothing is given for a like, Roblox forbids that)
local likeSticker = new("Frame", sceneP.overlay, { AnchorPoint = Vector2.new(1, 1), Position = UDim2.new(1, -6, 1, -6), Size = UDim2.new(0.55, 0, 0, 58), Rotation = 4, BackgroundTransparency = 1, ZIndex = 5 })
new("Frame", likeSticker, { Size = UDim2.fromScale(1, 1), Position = UDim2.fromOffset(4, 5), BackgroundColor3 = BLACK, ZIndex = 5 })
local likeFace = new("Frame", likeSticker, { Size = UDim2.fromScale(1, 1), BackgroundColor3 = YELLOW, ZIndex = 5 })
stroke(likeFace, 3)
letters(likeFace, "👍 LIKE = MORE WEAPONS!", { Position = UDim2.fromScale(0.05, 0.06), Size = UDim2.fromScale(0.9, 0.56), TextColor3 = BLACK, ZIndex = 5 })
letters(likeFace, "NEW ONES IN EVERY UPDATE", { Position = UDim2.fromScale(0.1, 0.62), Size = UDim2.fromScale(0.8, 0.3), TextColor3 = BLACK, ZIndex = 5 })
local likeScale = new("UIScale", likeSticker, {})
table.insert(tickers, function(t: number)
	likeScale.Scale = 1 + 0.04 * math.sin(t * 3) -- a slow pulse, so the eye finds it
end)
local puppet = nil
task.spawn(function()
	local char = player.Character or player.CharacterAdded:Wait()
	if not player:HasAppearanceLoaded() then
		player.CharacterAppearanceLoaded:Wait()
	end
	local ok, made = pcall(MenuPuppet.new, viewport, char, nil, SCENE.avatar) -- no boss behind the avatar (pass a ViewportFrame to bring it back)
	if ok then
		puppet = made
	else
		warn("menu puppet:", made)
	end
end)
table.insert(tickers, function(t: number)
	if puppet then
		puppet:step(t)
	end
end)
local function squash(label: TextLabel)
	local scale = (label.Parent :: Instance):FindFirstChildOfClass("UIScale")
	if scale then
		scale.Scale = 1.35
		tween(scale, 0.35, { Scale = 1 }, Enum.EasingStyle.Back)
	end
end

local function refresh()
	mapValue.Text = MAPS[mapIndex]
	for i, dot in mapDots do
		local on = i == mapIndex
		dot.Size = UDim2.fromScale(on and 1 or 0.6, on and 1 or 0.6)
		dot.BackgroundColor3 = on and YELLOW or BLACK
	end
	Menu.mapIndex = mapIndex
	if modeValue then
		modeValue.Text = "< " .. MODES[modeIndex] .. " >"
	end
	Menu.mode = MODES[modeIndex]
end
refresh()

-- Actions --------------------------------------------------------------------------------------
local leaving = false
local skipped = false -- a click, tap or Space during the walk-off cuts straight to the game
local SKIP_AFTER = 0.5
local SKIP_KEYS = { [Enum.KeyCode.Space] = true, [Enum.KeyCode.Return] = true, [Enum.KeyCode.ButtonA] = true }
local skipConn = UserInputService.InputBegan:Connect(function(input: InputObject)
	-- not gameProcessed-gated: MenuSink sinks Space while the menu is up
	if leaving and SKIP_KEYS[input.KeyCode] then
		skipped = true
	end
end)
-- The cut to the game, on the frame the menu camera reaches the back of the avatar's head: the game
-- camera is put at the same spot behind the real character (the server has moved it to the map
-- by now) and first person takes it from there.
local function firstSession(name: string) -- server/Funnels FirstSession (new players only; it checks)
	if script.Name ~= "MenuAgain" then
		ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Action"):FireServer("fs", name)
	end
end
local function handOff()
	firstSession(if skipped then "IntroSkipped" else "IntroCompleted")
	RunService:UnbindFromRenderStep("MenuCamera")
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
	local head = char and char:FindFirstChild("Head") :: BasePart?
	if root and head then
		local look = root.CFrame.LookVector * Vector3.new(1, 0, 1)
		local fwd = if look.Magnitude > 0.01 then look.Unit else Vector3.new(0, 0, -1)
		camera.CFrame = MenuPuppet.chaseCamera(head.Position, fwd, MenuPuppet.headBack(head), 0)
	end
	Menu.active = false
	if adminPanel then
		adminPanel.button.Visible = true
	end
	camera.CameraType = Enum.CameraType.Custom
	player.CameraMode = Enum.CameraMode.LockFirstPerson
	ContextActionService:UnbindAction("MenuSink")
	skipConn:Disconnect()
	blur:Destroy()
	gui:Destroy()
end

-- As the camera starts chasing the avatar the whole screen floods blue with the scene's halftone
-- and speed lines (over the page), and the avatar's viewport grows from its panel to full screen
-- on top. It all stays until handOff cuts to the game.
local function zoom()
	local c = sceneP.content :: GuiObject
	local flood = new("CanvasGroup", gui, { Size = UDim2.fromScale(1, 1), BackgroundColor3 = BLUE, GroupTransparency = 1, ZIndex = 29 })
	halftone(flood, Color3.fromRGB(30, 55, 115), 1)
	rays(flood, 0.5, 0.45, 40, 4, 120, WHITE, 0.45, 0, 160)
	tween(flood, 0.25, { GroupTransparency = 0 })
	local stage = new("Frame", gui, {
		BackgroundTransparency = 1,
		Position = UDim2.fromOffset(c.AbsolutePosition.X - gui.AbsolutePosition.X, c.AbsolutePosition.Y - gui.AbsolutePosition.Y),
		Size = UDim2.fromOffset(c.AbsoluteSize.X, c.AbsoluteSize.Y),
		ZIndex = 30,
	})
	viewport.Parent = stage
	tween(stage, 0.8, { Position = UDim2.fromScale(0, 0), Size = UDim2.fromScale(1, 1) }, Enum.EasingStyle.Quad, Enum.EasingDirection.InOut)
end

-- PLAY: the avatar hops off its chair, turns and walks off; the camera follows him into the game.
-- Timed on the menu clock, the same one the avatar runs on, so the cut lands on the right frame.
local function play()
	leaving = true
	firstSession("PlayClicked")
	ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Action"):FireServer("map", MAPS[mapIndex])
	tween(burstScale, 0.3, { Scale = 3 })
	tween(blur, 0.7, { Size = 0 })
	if not puppet then
		return handOff()
	end
	puppet:leave()
	local playAt = os.clock() - start
	local zoomed = false
	local skipHint: TextLabel? = nil
	table.insert(tickers, function(t: number)
		local e = t - playAt
		-- skippable once the server has had time to put the character on the map (the cut aims at it)
		if not skipHint and e >= SKIP_AFTER then
			skipHint = new("TextLabel", gui, {
				AnchorPoint = Vector2.new(0.5, 1),
				Position = UDim2.new(0.5, 0, 1, -24),
				Size = UDim2.fromOffset(260, 34),
				BackgroundColor3 = BLACK,
				BackgroundTransparency = 0.35,
				Text = if UserInputService.TouchEnabled then "TAP TO SKIP" else "CLICK OR SPACE TO SKIP",
				TextColor3 = WHITE,
				Font = FONT,
				TextSize = 20,
				ZIndex = 40,
			})
			new("UICorner", skipHint, { CornerRadius = UDim.new(0.5, 0) })
		end
		if not zoomed and e >= MenuPuppet.ZOOM_AT then
			zoomed = true
			zoom()
		end
		-- a skip waits for the server to have put the character on the map (the cut aims at it)
		if (e >= MenuPuppet.LEAVE_TIME or (skipped and e >= SKIP_AFTER and player:GetAttribute("Map"))) and gui.Parent then
			handOff()
		end
	end)
end

mapP.onClick = function()
	local box = mapValue.Parent :: Frame
	local side = if UserInputService:GetMouseLocation().X < box.AbsolutePosition.X + box.AbsoluteSize.X / 2 then 1 else 2
	mapIndex = (mapIndex - 1 + (side == 1 and -1 or 1)) % #MAPS + 1
	local a, home = mapArrows[side], UDim2.fromScale(ARROW_X[side], 0.8)
	a.Position = home + UDim2.fromOffset(side == 1 and -12 or 12, 0)
	tween(a, 0.18, { Position = home }, Enum.EasingStyle.Back)
	refresh()
	squash(mapValue)
end
if modeP then
	modeP.onClick = function()
		modeIndex = modeIndex % #MODES + 1
		refresh()
		squash(modeValue :: TextLabel)
	end
end
playP.onClick = play
sceneP.onClick = function()
	if puppet then
		puppet:wave()
	end
end

-- One invisible button over the page; the polygon under the mouse decides hover and click.
local hovered: Panel? = nil
local function panelAt(screen: Vector2): Panel?
	local at = screen - GuiService:GetGuiInset() - current.frame.AbsolutePosition -- mouse counts the top bar, AbsolutePosition does not
	for _, p in current.panels do
		if p.poly and inside(p.poly, at) then
			return p
		end
	end
	return nil
end
local function hover(p: Panel, on: boolean)
	if (p.outer :: GuiObject):IsA("CanvasGroup") then
		tween(p.outer :: GuiObject, 0.12, { GroupColor3 = on and WHITE or IDLE })
	end
	if not p.wordScales then
		p.wordScales = {}
		for _, word in p.words or {} do
			table.insert(p.wordScales :: { UIScale }, new("UIScale", word, {}))
		end
	end
	for _, s in p.wordScales :: { UIScale } do
		tween(s, 0.2, { Scale = on and 1.15 or 1 }, Enum.EasingStyle.Back)
	end
end

-- Turning the page: the hand grabs the menu's bottom-right corner and carries it over to the top-left.
-- The fold is the line halfway between where the corner was and where it is now; the menu stays on
-- the far side of it (cut by a gradient on a CanvasGroup it is moved into for the turn), the part
-- past it shows its back, mirrored over the fold, and the shop underneath gets a shadow along it.
-- Back to the menu is the same run backwards: the corner comes back down onto the shop.
local turning = false
local turnGroup = new("CanvasGroup", back, { BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), Visible = false, ZIndex = 4 })
local turnCut = new("UIGradient", turnGroup, {})
local flapGroup = new("CanvasGroup", back, { BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), Visible = false, ZIndex = 5 })
local flapCut = new("UIGradient", flapGroup, {})
local flap = new("Frame", flapGroup, { AnchorPoint = Vector2.new(0.5, 0.5), BackgroundColor3 = Color3.fromRGB(235, 236, 242) })
stroke(flap, 3)
halftone(flap, Color3.fromRGB(170, 175, 195), 1)
local fall = new("Frame", back, { AnchorPoint = Vector2.new(0.5, 0.5), BackgroundColor3 = BLACK, Visible = false, ZIndex = 3 })
new("UIGradient", fall, { Transparency = NumberSequence.new(0.4, 1) })

-- Keep the side of a full-screen group that n points to; hide it all once the line has left it.
local function fold(group: CanvasGroup, gradient: UIGradient, a: Vector2, n: Vector2)
	local size = back.AbsoluteSize
	local t, soft = reach(size, a, n)
	group.GroupTransparency = if t > 1 - soft * 2 then 1 else 0
	cut(gradient, size, a, n)
end

local function turnTo(v: number) -- 0 = menu on top, 1 = turned all the way to the shop
	local lo = page.AbsolutePosition - back.AbsolutePosition
	local size = page.AbsoluteSize
	local corner = lo + size -- bottom-right
	local grab = corner - size * 2.05 * math.max(v, 0.001) -- carried past the top-left, so the menu is all gone
	local mid = (corner + grab) / 2
	local n = (corner - grab).Unit -- points into the turned-over part
	fold(turnGroup, turnCut, mid, -n)
	fold(flapGroup, flapCut, mid, -n) -- the flap lies over what is left of the menu
	local centre = lo + size / 2
	centre -= 2 * (centre - mid):Dot(n) * n -- the page mirrored over the fold
	local x = Vector2.new(1, 0) - 2 * n.X * n
	flap.Position = UDim2.fromOffset(centre.X, centre.Y)
	flap.Size = UDim2.fromOffset(size.X, size.Y)
	flap.Rotation = math.deg(math.atan2(x.Y, x.X))
	local shadow = 40 * math.sin(math.pi * v)
	local at = mid + n * shadow / 2
	fall.Position = UDim2.fromOffset(at.X, at.Y)
	fall.Size = UDim2.fromOffset(shadow, 4000)
	fall.Rotation = math.deg(math.atan2(n.Y, n.X))
end
local function turn(to)
	local forward = to ~= MENU_FACE -- the menu turns off onto `to`; back: it comes down over the current page
	local under = (if forward then to else current).sheet
	turning = true
	if hovered then
		hover(hovered, false)
		hovered = nil
	end
	menuInner.Parent = turnGroup
	turnGroup.Visible, flapGroup.Visible, fall.Visible, under.Visible = true, true, true, true
	layout() -- also kicks the gradients: a group that was hidden can come back grey
	turnTo(forward and 0 or 1)
	local value = new("NumberValue", nil, { Value = forward and 0 or 1 })
	value.Changed:Connect(turnTo)
	tween(value, 0.9, { Value = forward and 1 or 0 }, Enum.EasingStyle.Quad, Enum.EasingDirection.InOut).Completed:Wait()
	value:Destroy()
	menuInner.Parent = menuSheet
	turnGroup.Visible, flapGroup.Visible, fall.Visible = false, false, false
	-- only the page facing up renders: both at once is a lot of CanvasGroup texture
	menuSheet.Visible, under.Visible = not forward, forward
	current = to
	turning = false
end
shopP.onClick = function()
	task.spawn(turn, SHOP_FACE)
	ReplicatedStorage.Remotes.Action:FireServer("opened", "Shop") -- the Menus funnel (server/Funnels)
end
statP.onClick = function()
	task.spawn(turn, STATS_FACE)
	ReplicatedStorage.Remotes.Action:FireServer("opened", "Stats")
end
local function backToMenu()
	task.spawn(turn, MENU_FACE)
end
SHOP_PANELS[SHOP_BACK].onClick = backToMenu
STATS_PANELS[6].onClick = backToMenu

local function overStamp(screen: Vector2): boolean
	if not stamp.Visible or current ~= MENU_FACE or turning then
		return false
	end
	local at = screen - GuiService:GetGuiInset() - stamp.AbsolutePosition -- same offsets as panelAt
	return at.X >= 0 and at.Y >= 0 and at.X <= stamp.AbsoluteSize.X and at.Y <= stamp.AbsoluteSize.Y
end
local stampHot = false
local hit = new("TextButton", back, { Text = "", AutoButtonColor = false, BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), ZIndex = 10 })
-- Press squish: the hovered title (or the stamp) squashes on the way down, springs back up.
local function press(down: boolean)
	if stampHot then
		tween(stampScale, down and 0.08 or 0.18, { Scale = down and 0.94 or 1.08 }, Enum.EasingStyle.Back)
	elseif hovered and hovered.wordScales then
		for _, s in hovered.wordScales :: { UIScale } do
			tween(s, down and 0.08 or 0.18, { Scale = down and 0.94 or 1.15 }, Enum.EasingStyle.Back)
		end
	end
end
hit.MouseButton1Down:Connect(function()
	press(true)
end)
hit.MouseButton1Up:Connect(function()
	press(false)
end)
hit.Activated:Connect(function()
	if leaving then
		skipped = true
		return
	end
	if Menu.active and overStamp(UserInputService:GetMouseLocation()) then
		pow("ADMIN!")
		if adminPanel then
			adminPanel.setOpen(true)
		end
		return
	end
	local p = panelAt(UserInputService:GetMouseLocation())
	if p and p.onClick and Menu.active and not leaving and not turning then
		pow(p.word)
		;(p.onClick :: () -> ())()
	end
end)
table.insert(tickers, function()
	local mouse = UserInputService:GetMouseLocation()
	local onStamp = overStamp(mouse)
	if onStamp ~= stampHot then
		stampHot = onStamp
		tween(stampScale, 0.18, { Scale = onStamp and 1.08 or 1 }, Enum.EasingStyle.Back)
		tween(stamp, 0.18, { Rotation = onStamp and -8 or -6 }, Enum.EasingStyle.Back)
	end
	local p = if turning or onStamp then nil else panelAt(mouse)
	if p and not p.onClick then
		p = nil -- the scene is not a button
	end
	if p ~= hovered then
		if hovered then
			hover(hovered, false)
		end
		if p then
			hover(p, true)
		end
		hovered = p
	end
end)

-- Intro: the page slams up, black outlines first, then the panels fill in one after another.
tween(page, 0.7, { Position = PAGE_HOME }, Enum.EasingStyle.Back)
tween(pageShadow, 0.7, { Position = UDim2.new(0.5, 14, 0.5, 16) }, Enum.EasingStyle.Back)
for i, p in PANELS do
	local outer = p.outer :: any
	local overlayScale = new("UIScale", p.overlay, { Scale = 0 })
	local grouped = outer:IsA("CanvasGroup")
	if not grouped then
		outer.Visible = false
	else
		outer.GroupTransparency = 1
	end
	task.delay(0.35 + i * 0.09, function()
		if not grouped then
			outer.Visible = true
		else
			tween(outer, 0.3, { GroupTransparency = 0 }).Completed:Connect(function()
				kick(p)
			end)
		end
		tween(overlayScale, 0.45, { Scale = 1 }, Enum.EasingStyle.Back)
	end)
end

-- Idle motion: titles bob, the PLAY burst throbs and rocks.
table.insert(tickers, function(t: number)
	for _, entry in titles do
		local r = -5 + math.sin(t * 2.2 + entry[3]) * 2.5
		entry[1].Rotation = r
		entry[2].Rotation = r
	end
	burst.Rotation = math.sin(t * 1.6) * 6
	playBoost += ((hovered == playP and 1.08 or 1) - playBoost) * 0.25
	burstScale.Scale = (1 + math.abs(math.sin(t * 3)) * 0.08) * playBoost
	playText.Rotation = -4 + math.sin(t * 3) * 3
	playTextBack.Rotation = playText.Rotation
end)

-- Camera hidden behind the page; kept scriptable so the default camera shows no fists. -----------
RunService:BindToRenderStep("MenuCamera", Enum.RenderPriority.Camera.Value + 1, function()
	camera.CameraType = Enum.CameraType.Scriptable -- the default camera script resets it on spawn
	camera.CFrame = CFrame.lookAt(Vector3.new(60, 24, 0), Vector3.new(0, 4, 0))
	camera.Focus = camera.CFrame * CFrame.new(0, 0, -100) -- far focus: not first person, no fists
	local t = os.clock() - start
	for _, tick in tickers do
		tick(t)
	end
end)

-- Back to the menu from the game (M, client/init): the server takes the character off the map
-- ("menu") and this builds the whole menu again from a fresh copy of the module.
function Menu.reopen()
	if Menu.active then
		return
	end
	ReplicatedStorage.Remotes.Action:FireServer("opened", "Menu") -- the Menus funnel (server/Funnels)
	if SHARED.RagdollMenuCopy then -- the last copy has run; nothing needs the instance any more
		SHARED.RagdollMenuCopy:Destroy()
	end
	local copy = source:Clone()
	copy.Name = "MenuAgain"
	copy.Parent = source.Parent
	SHARED.RagdollMenuCopy = copy
	local _ = require(copy)
end

-- Everyone gets the menu first. A first-time player used to skip it straight into the tutorial once
-- the saved progress was in, but that wait had a time limit, so whether the menu showed depended on
-- how fast the DataStore answered. PLAY takes them to the tutorial anyway: the server sends anyone
-- still in it to the arena ("map").
gui.Enabled = true
firstSession("MenuLoaded")

return Menu
