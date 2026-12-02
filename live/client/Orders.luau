-- The command wheel: walk up to a dummy, press its prompt (C / tap) and pick an order: run, stay
-- here, dance, act dead, follow me (stop following, when it already follows you) or fight. The
-- server (server/Orders) checks it and makes the dummy do it.
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UIS = game:GetService("UserInputService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Sfx = require(ReplicatedStorage:WaitForChild("SharedLive"):WaitForChild("Sfx"))
local UiScale = require(script.Parent:WaitForChild("UiScale")) -- the gui's own scale

local Orders = {}

local player = Players.LocalPlayer
local RANGE = 14 -- studs: walk further than this and the wheel closes (the server allows 16)
-- Comic look, as the main menu (client/Menu): black ink outlines, shaded fills, halftone dots, a drop
-- shadow down-right, outlined lettering, the red starburst in the middle.
local FONT = Enum.Font.LuckiestGuy
local INK = Color3.fromRGB(20, 20, 24)
local WHITE = Color3.new(1, 1, 1)
local YELLOW = Color3.fromRGB(252, 200, 50)
local NAVY = Color3.fromRGB(44, 58, 94)
local BURST_IMAGE = "rbxassetid://121244599706688" -- assets/fx/burst.png, as Fx.pop and the menu
local BURST_ASPECT = 1232 / 772
local HALFTONE_IMAGE = "rbxassetid://82675619059195" -- assets/fx/halftone.png
local NOT_ORDERED = { Zombie = true, BoxerRed = true, BoxerBlue = true } -- Kind: they do not listen
-- clockwise from the top: order, label, colour, tilt (deg)
local BUTTONS = {
	{ "follow", "FOLLOW", Color3.fromRGB(135, 70, 210), -6 },
	{ "stay", "STAY\nHERE", Color3.fromRGB(50, 120, 230), 5 },
	{ "dance", "DANCE", Color3.fromRGB(236, 84, 168), -4 },
	{ "dead", "ACT\nDEAD", Color3.fromRGB(104, 146, 56), 7 },
	{ "run", "RUN!", Color3.fromRGB(255, 150, 30), -7 },
	{ "fight", "FIGHT!", Color3.fromRGB(232, 70, 56), 4 },
}
local POP = TweenInfo.new(0.28, Enum.EasingStyle.Back, Enum.EasingDirection.Out)
local HOVER = TweenInfo.new(0.12, Enum.EasingStyle.Back, Enum.EasingDirection.Out)

local remote: RemoteEvent
local gui: ScreenGui
local centre: Frame
local badges: { { holder: Frame, scale: UIScale, tilt: number } } = {}
local followLabel: TextLabel
local followShadow: TextLabel
local followButton: TextButton
local current: Model? = nil
local watch: RBXScriptConnection? = nil

local function new(class: string, parent: Instance, props): any
	local o = Instance.new(class)
	for k, v in props do
		o[k] = v
	end
	o.Parent = parent
	return o
end

-- Thick comic ink. `thickness` is in px on the full-size (440 px) wheel; fit() scales them to the
-- wheel's real size, so a phone's smaller wheel gets lines in proportion.
local inks: { { stroke: UIStroke, base: number } } = {}
local function ink(parent: Instance, thickness: number)
	local stroke = new("UIStroke", parent, { Color = INK, Thickness = thickness, LineJoinMode = Enum.LineJoinMode.Round })
	table.insert(inks, { stroke = stroke, base = thickness })
end

-- Outlined lettering with a black copy pushed down-right under it (the menu's 3D lettering).
local function letters(parent: Instance, text: string, size: UDim2, colour: Color3?): (TextLabel, TextLabel)
	local props = { BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5),
		Size = size, Font = FONT, Text = text, TextScaled = true, TextColor3 = INK, ZIndex = 4 }
	local back = new("TextLabel", parent, props)
	back.Position += UDim2.fromOffset(3, 4)
	ink(back, 4.5)
	local word = new("TextLabel", parent, props)
	word.TextColor3, word.ZIndex = WHITE, 5
	ink(word, 4.5)
	if colour then -- shaded lettering: light on top, the colour under it
		new("UIGradient", word, { Rotation = 90, Color = ColorSequence.new(colour:Lerp(WHITE, 0.55), colour) })
	end
	return word, back
end

-- One order: a tilted round badge, shaded, dotted, inked, with its shadow.
local function badge(parent: Instance, at: UDim2, colour: Color3, text: string, tilt: number): (TextButton, TextLabel, TextLabel, Frame)
	local holder = new("Frame", parent, { BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5), Position = at,
		Size = UDim2.fromScale(0.27, 0.27), Rotation = tilt })
	local scale = new("UIScale", holder, {})
	table.insert(badges, { holder = holder, scale = scale, tilt = tilt })
	local shadow = new("Frame", holder, { BackgroundColor3 = INK, AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.new(0.5, 7, 0.5, 8), Size = UDim2.fromScale(1, 1), ZIndex = 1 })
	new("UICorner", shadow, { CornerRadius = UDim.new(0.5, 0) })
	local button = new("TextButton", holder, { Text = "", AutoButtonColor = false, BackgroundColor3 = colour,
		Size = UDim2.fromScale(1, 1), ZIndex = 2 })
	new("UICorner", button, { CornerRadius = UDim.new(0.5, 0) })
	ink(button, 7)
	button.UIStroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border -- on a TextButton it would ink the (empty) text
	new("UIGradient", button, { Rotation = 90, -- multiplies the colour: lit on top, deep at the bottom
		Color = ColorSequence.new({ ColorSequenceKeypoint.new(0, WHITE), ColorSequenceKeypoint.new(0.55, Color3.new(0.85, 0.85, 0.85)),
			ColorSequenceKeypoint.new(1, Color3.new(0.6, 0.6, 0.6)) }) })
	local dots = new("ImageLabel", button, { BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), Image = HALFTONE_IMAGE,
		ImageColor3 = INK, ScaleType = Enum.ScaleType.Tile, TileSize = UDim2.fromOffset(9, 9), ZIndex = 3 })
	new("UICorner", dots, { CornerRadius = UDim.new(0.5, 0) })
	new("UIGradient", dots, { Rotation = 45, Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.45, 0.92), NumberSequenceKeypoint.new(1, 0.55) }) })
	local word, back = letters(button, text, UDim2.fromScale(0.78, 0.46))
	button.MouseEnter:Connect(function() -- leans in, straight and a size up
		TweenService:Create(holder, HOVER, { Rotation = 0 }):Play()
		TweenService:Create(scale, HOVER, { Scale = 1.12 }):Play()
	end)
	button.MouseLeave:Connect(function()
		TweenService:Create(holder, HOVER, { Rotation = tilt }):Play()
		TweenService:Create(scale, HOVER, { Scale = 1 }):Play()
	end)
	return button, word, back, holder
end

local function setCursor(on: boolean)
	local hud = player.PlayerGui:FindFirstChild("RagdollHud")
	local toolbox = hud and hud:FindFirstChild("Toolbox") :: GuiObject?
	if hud and not (toolbox and toolbox.Visible) then -- the toolbox open has the cursor already
		hud:SetAttribute("WeaponPickerOpen", on) -- frees the cursor and stops attacks (client init, WeaponBar)
	end
	UIS.MouseIconEnabled = on or (hud ~= nil and hud:GetAttribute("WeaponPickerOpen") == true)
end

local function hide()
	if current then -- opened again meanwhile
		return
	end
	gui.Enabled = false
	ProximityPromptService.Enabled = true
	setCursor(false)
end

local function close()
	if not current then
		return
	end
	current = nil
	if watch then
		watch:Disconnect()
		watch = nil
	end
	hide()
end

local function listens(model: Model): boolean
	return model:GetAttribute("State") == "Awake" and not model:GetAttribute("Ragdolled")
		and not NOT_ORDERED[model:GetAttribute("Kind")] and not model:GetAttribute("TutorialFor") and not model:GetAttribute("Team") and not model:GetAttribute("BikeRider")
end

local function open(model: Model)
	current = model
	local following = model:GetAttribute("Leader") == player.UserId
	followLabel.Text = following and "STOP\nFOLLOWING" or "FOLLOW"
	followShadow.Text = followLabel.Text
	followButton.BackgroundColor3 = following and NAVY or BUTTONS[1][3]
	gui.Enabled = true
	ProximityPromptService.Enabled = false -- no prompts over the wheel
	setCursor(true)
	Sfx.ui(Sfx.UI_OPEN, 0.5)
	for i, b in badges do -- they pop in one after another, the burst first
		b.scale.Scale = 0
		b.holder.Rotation = b.tilt
		task.delay(i * 0.035, function()
			TweenService:Create(b.scale, POP, { Scale = 1 }):Play()
		end)
	end
	watch = RunService.Heartbeat:Connect(function() -- walked off, or it got knocked over: the wheel goes
		local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
		local mine = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
		if not model.Parent or not root or not mine or (root.Position - mine.Position).Magnitude > RANGE or not listens(model) then
			close()
			return
		end
		centre.Rotation = -6 + math.sin(os.clock() * 3) * 3 -- the burst wobbles
	end)
end

-- The root streams in late, and out and back in again (StreamingEnabled): a prompt each time it comes.
local function addPrompt(model: Model, root: Instance)
	if root.Name ~= "HumanoidRootPart" or root:FindFirstChild("OrdersPrompt") then
		return
	end
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "OrdersPrompt"
	prompt.ActionText = "Orders"
	prompt.ObjectText = ""
	prompt.KeyboardKeyCode, prompt.GamepadKeyCode = Enum.KeyCode.C, Enum.KeyCode.DPadRight
	prompt.MaxActivationDistance = 9
	prompt.RequiresLineOfSight = false
	prompt.Style = Enum.ProximityPromptStyle.Default
	prompt.Enabled = listens(model)
	prompt.Triggered:Connect(function()
		local was = current
		close()
		if was ~= model then
			open(model)
		end
	end)
	prompt.Parent = root
end

local function watchDummy(model: Instance)
	if model:IsA("Model") then
		model.ChildAdded:Connect(function(child)
			addPrompt(model, child)
		end)
		model.AttributeChanged:Connect(function() -- knocked down, dead, turned: the prompt goes
			local root = model:FindFirstChild("HumanoidRootPart")
			local prompt = root and root:FindFirstChild("OrdersPrompt") :: ProximityPrompt?
			if prompt then
				prompt.Enabled = listens(model)
			end
		end)
		for _, child in model:GetChildren() do
			addPrompt(model, child)
		end
	end
end

function Orders.start(dummyFolder: Folder)
	remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Order") :: RemoteEvent
	gui = Instance.new("ScreenGui")
	gui.Name = "OrderWheel"
	gui.ResetOnSpawn = false
	gui.Enabled = false
	gui.DisplayOrder = 20
	gui.Parent = player:WaitForChild("PlayerGui")

	local wheel = new("Frame", gui, { BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.6, 0.6) })
	new("UIAspectRatioConstraint", wheel, { AspectRatio = 1 })
	new("UISizeConstraint", wheel, { MaxSize = Vector2.new(440, 440) })

	-- the middle: the red starburst, "WHAT NOW?" on it; a click on it closes the wheel
	centre = new("Frame", wheel, { BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.6, 0.6 / BURST_ASPECT), Rotation = -6 })
	table.insert(badges, 1, { holder = centre, scale = new("UIScale", centre, {}), tilt = -6 })
	-- a black copy, a size up and pushed down-right: a thick ink rim round the spikes and its shadow
	new("ImageLabel", centre, { BackgroundTransparency = 1, Image = BURST_IMAGE, ImageColor3 = INK, AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.new(0.5, 4, 0.5, 5), Size = UDim2.fromScale(1.1, 1.14), ZIndex = 1 })
	local burst = new("ImageButton", centre, { BackgroundTransparency = 1, Image = BURST_IMAGE, Size = UDim2.fromScale(1, 1), ZIndex = 2 })
	letters(burst, "WHAT\nNOW?", UDim2.fromScale(0.46, 0.5), YELLOW)
	burst.Activated:Connect(function()
		Sfx.ui(Sfx.UI_CLOSE, 0.5)
		close()
	end)

	for i, b in BUTTONS do
		local angle = math.rad(-90 + (i - 1) * 360 / #BUTTONS)
		local at = UDim2.fromScale(0.5 + 0.37 * math.cos(angle), 0.5 + 0.37 * math.sin(angle))
		local button, word, back, holder = badge(wheel, at, b[3], b[2], b[4])
		if b[1] == "follow" then
			followButton, followLabel, followShadow = button, word, back
		end
		button.Activated:Connect(function()
			local model = current
			if not model then
				return
			end
			Sfx.ui(Sfx.UI_CLICK, 0.5)
			remote:FireServer(model, b[1])
			close()
			gui.Enabled = true -- a moment longer: the picked one punches out, then it all goes
			local scale = holder:FindFirstChildOfClass("UIScale") :: UIScale
			TweenService:Create(scale, HOVER, { Scale = 1.35 }):Play()
			task.delay(0.18, hide)
		end)
	end

	local function fit() -- the ink in proportion to the wheel (designed at 440 px)
		local k = math.max(wheel.AbsoluteSize.X / UiScale.get() / 440, 0.5) -- (the gui's UIScale already scales the ink)
		for _, s in inks do
			s.stroke.Thickness = s.base * k
		end
	end
	wheel:GetPropertyChangedSignal("AbsoluteSize"):Connect(fit)
	fit()

	-- a click or tap off the wheel closes it (death and walking off close it in open()'s Heartbeat)
	UIS.InputBegan:Connect(function(input, processed)
		if processed or not current then
			return
		end
		local t = input.UserInputType
		if t ~= Enum.UserInputType.MouseButton1 and t ~= Enum.UserInputType.Touch then
			return
		end
		local mid = wheel.AbsolutePosition + wheel.AbsoluteSize / 2
		if (Vector2.new(input.Position.X, input.Position.Y) - mid).Magnitude > wheel.AbsoluteSize.X / 2 then
			Sfx.ui(Sfx.UI_CLOSE, 0.5)
			close()
		end
	end)

	for _, model in dummyFolder:GetChildren() do
		watchDummy(model)
	end
	dummyFolder.ChildAdded:Connect(watchDummy)
end

return Orders
