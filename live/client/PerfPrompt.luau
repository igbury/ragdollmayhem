-- On joining, over the menu: "performance mode?", with what this device looks like and the pick
-- recommended for it (phones and tablets ON, computers and consoles AUTO). Asked until a choice is
-- saved: the PerfMode setting (shared/Settings) is nil on the player until they pick one here or on
-- the toolbox SETTINGS page, so a returning player who chose is never asked again.
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Music = require(script.Parent:WaitForChild("Music")) -- the settings
local Sfx = require(game:GetService("ReplicatedStorage"):WaitForChild("SharedLive"):WaitForChild("Sfx"))

local player = Players.LocalPlayer
local INK = Color3.fromRGB(16, 15, 20)
local PAPER = Color3.fromRGB(255, 248, 228)
local YELLOW = Color3.fromRGB(252, 200, 50)
local RED = Color3.fromRGB(220, 50, 50)
local COMIC = Enum.Font.LuckiestGuy

-- what this is, and what it should run: { name, pick, why }
local function device(): (string, string, string)
	if GuiService:IsTenFootInterface() then
		return "CONSOLE", "auto", "Full graphics, cut back only when the game drops under 60 FPS."
	end
	if UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled then
		local view = workspace.CurrentCamera.ViewportSize
		local name = if math.min(view.X, view.Y) < 600 then "PHONE" else "TABLET"
		return name, "on", `A {string.lower(name)} runs smoothest with every effect cut, and stays cooler on battery.`
	end
	return "COMPUTER", "auto", "Full graphics, cut back only when the game drops under 60 FPS."
end

local CHOICES = {
	{ "on", "ON", "Everything cut: the smoothest" },
	{ "auto", "AUTO", "Cuts only when FPS drops" },
	{ "off", "OFF", "Full graphics, always" },
}

local function inked(parent: Instance, thickness: number)
	local line = Instance.new("UIStroke")
	line.Thickness, line.Color, line.LineJoinMode = thickness, INK, Enum.LineJoinMode.Miter
	line.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	line.Parent = parent
end
local function text(parent: Instance, value: string, x: number, y: number, w: number, h: number, font: Enum.Font, color: Color3): TextLabel
	local t = Instance.new("TextLabel")
	t.BackgroundTransparency = 1
	t.Position, t.Size = UDim2.fromOffset(x, y), UDim2.fromOffset(w, h)
	t.Font, t.Text, t.TextColor3, t.TextScaled, t.TextWrapped = font, value, color, true, true
	t.Parent = parent
	return t
end

local function ask()
	local name, pick, why = device()
	local gui = Instance.new("ScreenGui")
	gui.Name, gui.ResetOnSpawn, gui.IgnoreGuiInset, gui.DisplayOrder = "PerfPrompt", false, true, 30 -- over the menu (10)
	local backdrop = Instance.new("TextButton") -- takes the clicks the menu under it would get
	backdrop.Size, backdrop.Text, backdrop.AutoButtonColor = UDim2.fromScale(1, 1), "", false
	backdrop.BackgroundColor3, backdrop.BackgroundTransparency = Color3.new(0, 0, 0), 0.45
	backdrop.Selectable = false
	backdrop:SetAttribute("Quiet", true) -- no click sound (client/Music)
	backdrop.Parent = gui
	local card = Instance.new("Frame")
	card.AnchorPoint, card.Position, card.Size = Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.5), UDim2.fromOffset(560, 350)
	card.BackgroundTransparency, card.Rotation = 1, -1
	card.Parent = gui
	local pop = Instance.new("UIScale")
	pop.Scale = 0.6
	pop.Parent = card
	local shadow = Instance.new("Frame")
	shadow.Size, shadow.Position, shadow.BackgroundColor3, shadow.BorderSizePixel = UDim2.fromScale(1, 1), UDim2.fromOffset(8, 9), INK, 0
	shadow.Parent = card
	local paper = Instance.new("Frame")
	paper.Size, paper.BackgroundColor3, paper.BorderSizePixel = UDim2.fromScale(1, 1), PAPER, 0
	paper.Parent = card
	inked(paper, 4)
	text(paper, "PERFORMANCE MODE?", 20, 14, 520, 40, COMIC, INK)
	text(paper, `Looks like you're on a {name}`, 20, 58, 520, 22, Enum.Font.GothamBold, INK)
	local tip = text(paper, `Recommended: {string.upper(pick)}. {why}`, 30, 84, 500, 46, Enum.Font.GothamBold, Color3.fromRGB(70, 66, 80))
	tip.TextScaled, tip.TextSize = false, 19
	text(paper, "Change it any time in the Toolbox, SETTINGS page.", 20, 318, 520, 18, Enum.Font.GothamBold, Color3.fromRGB(110, 104, 120))

	local done = false
	local recommended: GuiObject? = nil
	for i, c in CHOICES do
		local best = c[1] == pick
		local b = Instance.new("TextButton")
		b.Name, b.Text, b.AutoButtonColor = c[2], "", true
		b.Position, b.Size = UDim2.fromOffset(28 + (i - 1) * 172, 150), UDim2.fromOffset(156, 140)
		b.BackgroundColor3, b.BorderSizePixel, b.Rotation = if best then YELLOW else Color3.new(1, 1, 1), 0, if i % 2 == 0 then 1.5 else -1.5
		b.Parent = paper
		inked(b, if best then 4 else 3)
		text(b, c[2], 8, 22, 140, 42, COMIC, INK) -- (under the RECOMMENDED tag)
		text(b, c[3], 10, 76, 136, 48, Enum.Font.GothamBold, INK)
		if best then
			recommended = b
			local tag = Instance.new("TextLabel")
			tag.AnchorPoint, tag.Position, tag.Size, tag.Rotation = Vector2.new(0.5, 0.5), UDim2.new(0.5, 0, 0, -4), UDim2.fromOffset(130, 24), -4
			tag.BackgroundColor3, tag.BorderSizePixel, tag.TextColor3 = RED, 0, Color3.new(1, 1, 1)
			tag.Font, tag.Text, tag.TextSize = COMIC, "RECOMMENDED", 16
			tag.ZIndex = 2
			tag.Parent = b
			inked(tag, 2.5)
		end
		b.Activated:Connect(function()
			if done then
				return
			end
			done = true
			Music.set("PerfMode", c[1]) -- saved with the progress: never asked again
			if GuiService.SelectedObject and GuiService.SelectedObject:IsDescendantOf(gui) then
				GuiService.SelectedObject = nil
			end
			local out = TweenService:Create(pop, TweenInfo.new(0.18, Enum.EasingStyle.Back, Enum.EasingDirection.In), { Scale = 0 })
			out:Play()
			TweenService:Create(backdrop, TweenInfo.new(0.18), { BackgroundTransparency = 1 }):Play()
			out.Completed:Once(function()
				gui:Destroy()
			end)
		end)
	end
	gui.Parent = player:WaitForChild("PlayerGui")
	Sfx.ui(Sfx.UI_NOTIFICATION, 0.6)
	TweenService:Create(pop, TweenInfo.new(0.3, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
	if UserInputService.GamepadEnabled then
		GuiService.SelectedObject = recommended -- a gamepad starts on the recommended pick
	end
end

task.spawn(function()
	while not player:GetAttribute("ProgressLoaded") do -- the saved choice comes with the progress
		player:GetAttributeChangedSignal("ProgressLoaded"):Wait()
	end
	if player:GetAttribute("PerfMode") == nil then
		ask()
	end
end)

return {}
