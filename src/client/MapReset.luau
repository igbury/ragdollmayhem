-- Hold R (init.client; a tap still revives): the screen darkens while it is held, goes black, and the map
-- you are on goes back to how the server built it, as if you had just joined (server/MapReset); then it
-- fades back in. Let go early and it fades back with nothing done. A refusal comes as a Notice (Fx).
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local MapReset = {}

local HOLD = 1 -- s R has to be held
local HOLD_DARK = 0.45 -- how dark it gets while held (0..1), before it goes black
local TO_BLACK = 0.35
local FROM_BLACK = 0.9
local SETTLE = 0.8 -- s on black after the answer: the new character lands, the map streams in
local WAIT_MAX = 6 -- s on black at most if no answer comes

local player = Players.LocalPlayer
local busy = false
local black: Frame? = nil

local function screen(): Frame
	if black and black.Parent and black.Parent.Parent then
		return black
	end
	local gui = Instance.new("ScreenGui")
	gui.Name = "MapReset"
	gui.IgnoreGuiInset = true
	gui.ResetOnSpawn = false -- (the reset respawns the character while it is black)
	gui.DisplayOrder = 1000
	local frame = Instance.new("Frame")
	frame.Size = UDim2.fromScale(1, 1)
	frame.BackgroundColor3 = Color3.new(0, 0, 0)
	frame.BackgroundTransparency = 1
	frame.BorderSizePixel = 0
	frame.Parent = gui
	local label = Instance.new("TextLabel")
	label.Name = "Label"
	label.AnchorPoint = Vector2.new(0.5, 0.5)
	label.Position = UDim2.fromScale(0.5, 0.5)
	label.Size = UDim2.fromScale(0.6, 0.08)
	label.BackgroundTransparency = 1
	label.Font = Enum.Font.LuckiestGuy
	label.Text = "RESETTING THE MAP"
	label.TextScaled = true
	label.TextColor3 = Color3.new(1, 1, 1)
	label.TextTransparency = 1
	label.Parent = frame
	gui.Parent = player:WaitForChild("PlayerGui")
	black = frame
	return frame
end

-- The screen to `dark` (0 clear .. 1 black) over `dur`, the label with it.
local function fade(dark: number, dur: number, style: Enum.EasingStyle?)
	local frame = screen()
	local info = TweenInfo.new(dur, style or Enum.EasingStyle.Sine, Enum.EasingDirection.InOut)
	TweenService:Create(frame, info, { BackgroundTransparency = 1 - dark }):Play()
	TweenService:Create(frame.Label :: TextLabel, info, { TextTransparency = 1 - dark }):Play()
end

-- R went down (init.client): from here on it is timed by R staying down.
function MapReset.press()
	if busy or not player:GetAttribute("Map") then
		return
	end
	busy = true
	local start = os.clock()
	fade(HOLD_DARK, HOLD, Enum.EasingStyle.Linear)
	while os.clock() - start < HOLD do
		if not UserInputService:IsKeyDown(Enum.KeyCode.R) then
			fade(0, 0.25)
			busy = false
			return
		end
		task.wait()
	end
	fade(1, TO_BLACK)
	task.wait(TO_BLACK)
	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	local answer: boolean? = nil
	local listen = remotes:WaitForChild("Fx").OnClientEvent:Connect(function(id, _, ok)
		if id == "MapReset" then
			answer = ok == true
		end
	end)
	remotes:WaitForChild("Action"):FireServer("resetmap")
	local asked = os.clock()
	while answer == nil and os.clock() - asked < WAIT_MAX do
		task.wait()
	end
	listen:Disconnect()
	if answer then
		task.wait(SETTLE)
	end
	fade(0, FROM_BLACK)
	task.wait(FROM_BLACK)
	busy = false
end

return MapReset
