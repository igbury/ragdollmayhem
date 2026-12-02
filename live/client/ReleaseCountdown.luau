-- The update's countdown (shared/Release): "NEW UPDATE IN 2:34:10" at the top of the screen until its
-- time, then "NEW UPDATE IS OUT!" for a few seconds and gone. Nothing at all once the update is out.
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local Release = require(game:GetService("ReplicatedStorage"):WaitForChild("SharedLive"):WaitForChild("Release"))

local ReleaseCountdown = {}

local YELLOW = Color3.fromRGB(255, 214, 40)
local INK = Color3.fromRGB(20, 18, 26)
local OUT_FOR = 8 -- seconds the "is out" line stays

local function clock(s: number): string
	s = math.ceil(s)
	return string.format("%d:%02d:%02d", s // 3600, s % 3600 // 60, s % 60)
end

function ReleaseCountdown.start()
	if Release.out() then
		return
	end
	local gui = Instance.new("ScreenGui")
	gui.Name = "ReleaseCountdown"
	gui.ResetOnSpawn = false
	gui.DisplayOrder = 4
	local label = Instance.new("TextLabel")
	label.AnchorPoint = Vector2.new(0.5, 0)
	label.Position = UDim2.new(0.5, 0, 0, 6)
	label.Size = UDim2.fromOffset(460, 34)
	label.BackgroundTransparency = 1
	label.Font = Enum.Font.FredokaOne
	label.TextScaled = true
	label.TextColor3 = YELLOW
	label.Parent = gui
	local stroke = Instance.new("UIStroke")
	stroke.Color, stroke.Thickness = INK, 2.5
	stroke.Parent = label
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	task.spawn(function()
		while not Release.out() do
			label.Text = "NEW UPDATE IN " .. clock(Release.left())
			task.wait(0.25)
		end
		label.Text = "NEW UPDATE IS OUT! OPEN THE ARSENAL (Q)"
		label.Size = UDim2.fromOffset(620, 40)
		TweenService:Create(label, TweenInfo.new(0.35, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Size = UDim2.fromOffset(560, 36) }):Play()
		task.wait(OUT_FOR)
		gui:Destroy()
	end)
end

return ReleaseCountdown
