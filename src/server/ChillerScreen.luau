--!strict
-- The cryo chiller's live display (server/Chiller): a SurfaceGui on its flat screen plane (440 x 210, Front), built
-- from code so every value can change in game; set on the server, it replicates.
--   local screen = ChillerScreen.build(chiller.Screen)
--   screen.set("-18°C", "freeze")   -- states: freeze, ready, alarm (colour of the big text)
--   screen.power(3)                 -- 0..8 LED segments lit, 4 each side of the fan icon
--   screen.spin(true)               -- turn the fan icon while the machine runs

local RunService = game:GetService("RunService")

local ChillerScreen = {}

local STATE_COLOR = {
	freeze = Color3.fromHex("#66E8FF"),
	ready = Color3.fromHex("#5CFF8A"),
	alarm = Color3.fromHex("#FF4A4A"),
}
local LED_OFF, LED_ON = Color3.fromHex("#232B38"), Color3.fromHex("#7AEFFF")
local RING = Color3.fromHex("#A8D8EE")
local BG = Color3.fromHex("#0B0E15")
local SEGMENTS = 4 -- per side

local function make(class: string, props: { [string]: any }, parent: Instance?): any
	local obj = Instance.new(class)
	for k, v in props do
		(obj :: any)[k] = v
	end
	obj.Parent = parent
	return obj
end

local function corner(parent: Instance, px: number)
	make("UICorner", { CornerRadius = UDim.new(0, px) }, parent)
end

local function circle(parent: Instance, props: { [string]: any }, size: number): Frame
	props.Size = UDim2.fromOffset(size, size)
	props.AnchorPoint = props.AnchorPoint or Vector2.new(0.5, 0.5)
	local f = make("Frame", props, parent)
	corner(f, size // 2)
	return f
end

-- glyph: a text character (one the font has), or nil for the power sign drawn from frames
local function icon(parent: Instance, y: number, glyph: string?)
	local ring = circle(parent, { Position = UDim2.fromScale(0.5, y), BackgroundTransparency = 1 }, 46)
	make("UIStroke", { Color = RING, Thickness = 2.5 }, ring)
	if glyph then
		make("TextLabel", {
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			Text = glyph,
			TextColor3 = RING,
			TextScaled = true,
			Font = Enum.Font.GothamBold,
		}, ring)
		return
	end
	-- power: an open ring (its top cut out by a background-coloured bar), the stroke through the gap
	local arc = circle(ring, { Position = UDim2.fromScale(0.5, 0.55), BackgroundTransparency = 1 }, 24)
	make("UIStroke", { Color = RING, Thickness = 2.5 }, arc)
	make("Frame", {
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.3),
		Size = UDim2.fromOffset(10, 9),
		BackgroundColor3 = BG,
		BorderSizePixel = 0,
		ZIndex = 2,
	}, ring)
	make("Frame", {
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.fromScale(0.5, 0.2),
		Size = UDim2.fromOffset(3, 14),
		BackgroundColor3 = RING,
		BorderSizePixel = 0,
		ZIndex = 3,
	}, ring)
end

-- the cooling cycle: two arcs (a ring with its top and bottom faded out) round a dot, each arc ending in a head
local function fanIcon(parent: Instance, order: number): Frame
	local fan = make("Frame", { LayoutOrder = order, Size = UDim2.fromOffset(40, 40), BackgroundTransparency = 1 }, parent)
	local ring = circle(fan, { Position = UDim2.fromScale(0.5, 0.5), BackgroundTransparency = 1 }, 30)
	local stroke = make("UIStroke", { Color = RING, Thickness = 3 }, ring)
	make("UIGradient", { -- (along X: the faded bands where the ring crosses the middle, top and bottom)
		Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0),
			NumberSequenceKeypoint.new(0.12, 0),
			NumberSequenceKeypoint.new(0.18, 1),
			NumberSequenceKeypoint.new(0.82, 1),
			NumberSequenceKeypoint.new(0.88, 0),
			NumberSequenceKeypoint.new(1, 0),
		}),
	}, stroke)
	for _, side in { -1, 1 } do
		make("Frame", { -- the arrow heads: small squares turned 45 degrees at the arcs' ends
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.new(0.5, side * 4, 0.5, side * -15),
			Size = UDim2.fromOffset(7, 7),
			Rotation = 45,
			BackgroundColor3 = RING,
			BorderSizePixel = 0,
		}, fan)
	end
	circle(fan, { Position = UDim2.fromScale(0.5, 0.5), BackgroundColor3 = RING, BorderSizePixel = 0 }, 7)
	return fan
end

function ChillerScreen.build(face: BasePart)
	local gui = make("SurfaceGui", {
		Name = "ChillerDisplay",
		Adornee = face,
		Face = Enum.NormalId.Front,
		SizingMode = Enum.SurfaceGuiSizingMode.FixedSize,
		CanvasSize = Vector2.new(440, 210),
		LightInfluence = 0,
		Brightness = 1.4,
		ResetOnSpawn = false,
	}, face)

	local bg = make("Frame", {
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = BG,
		ClipsDescendants = true,
	}, gui)
	corner(bg, 18)
	make("UIStroke", { Color = Color3.fromHex("#2A3446"), Thickness = 3 }, bg)
	make("Frame", { -- the glass's diagonal gleam
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.62, 0.3),
		Size = UDim2.fromOffset(70, 420),
		Rotation = 30,
		BackgroundColor3 = Color3.new(1, 1, 1),
		BackgroundTransparency = 0.92,
		BorderSizePixel = 0,
	}, bg)

	-- left: the two touch icons
	local left = make("Frame", { Size = UDim2.fromScale(0.22, 1), BackgroundTransparency = 1 }, bg)
	icon(left, 0.3, nil)
	icon(left, 0.7, "❄")

	-- right: the big text over the fan and LED row
	local right = make("Frame", {
		Position = UDim2.fromScale(0.22, 0),
		Size = UDim2.fromScale(0.78, 1),
		BackgroundTransparency = 1,
	}, bg)
	local main = make("TextLabel", {
		Name = "MainDisplayText",
		Position = UDim2.fromScale(0.04, 0.08),
		Size = UDim2.fromScale(0.92, 0.5),
		BackgroundTransparency = 1,
		Text = "-18°C",
		TextColor3 = Color3.fromHex("#E8FCFF"),
		TextScaled = true,
		Font = Enum.Font.Arcade,
	}, right)
	make("UIStroke", { Color = Color3.fromHex("#05070B"), Thickness = 2 }, main)

	local row = make("Frame", {
		Position = UDim2.fromScale(0.04, 0.64),
		Size = UDim2.fromScale(0.92, 0.26),
		BackgroundTransparency = 1,
	}, right)
	make("UIListLayout", {
		FillDirection = Enum.FillDirection.Horizontal,
		HorizontalAlignment = Enum.HorizontalAlignment.Center,
		VerticalAlignment = Enum.VerticalAlignment.Center,
		Padding = UDim.new(0, 6),
		SortOrder = Enum.SortOrder.LayoutOrder,
	}, row)
	local leds = {}
	local fan
	for i = 1, SEGMENTS * 2 + 1 do
		if i == SEGMENTS + 1 then
			fan = fanIcon(row, i)
		else
			local led = make("Frame", {
				LayoutOrder = i,
				Size = UDim2.fromOffset(26, 14),
				BackgroundColor3 = LED_OFF,
				BorderSizePixel = 0,
			}, row)
			corner(led, 3)
			table.insert(leds, led)
		end
	end

	local spinning: RBXScriptConnection? = nil
	local api = {}

	function api.set(text: string, state: string?)
		main.Text = text
		main.TextColor3 = state and STATE_COLOR[state] or Color3.fromHex("#E8FCFF")
	end

	function api.power(level: number)
		for i, led in leds do
			led.BackgroundColor3 = if i <= level then LED_ON else LED_OFF
		end
	end

	function api.spin(on: boolean)
		if spinning then
			spinning:Disconnect()
			spinning = nil
		end
		if on then
			spinning = RunService.Heartbeat:Connect(function(dt)
				fan.Rotation = (fan.Rotation + 240 * dt) % 360
			end)
		end
	end

	gui.Destroying:Connect(function()
		api.spin(false)
	end)
	return api
end

return ChillerScreen
