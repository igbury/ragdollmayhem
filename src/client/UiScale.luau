-- The screen UI's size to the screen: one UIScale ("ScreenFit") on each of our ScreenGuis, 1 on a 1080p
-- desktop, smaller on phones and tablets, bigger from 1440p up. A UIScale under a ScreenGui shrinks
-- offsets, text and UIStroke thickness together and lays the gui out as if the screen were 1/scale as
-- big, so anchored things stay on their edges. Code turning screen pixels (AbsolutePosition, the
-- mouse, WorldToScreenPoint) into an Offset inside a scaled gui divides by UiScale.get().
local Players = game:GetService("Players")

local UiScale = {}

local REF = Vector2.new(1920, 1000) -- the screen (in points) the HUD is drawn for: scale 1
-- the square root softens it: a phone (~812x375) ~0.6, a 1366x768 laptop ~0.84, 1440p ~1.15
local MIN, MAX = 0.6, 1.5
-- left alone: Roblox's own, ours that fit themselves to the screen (Menu, Arsenal, AdminPanel,
-- TouchControls follows the jump button), and the ones that draw at projected screen pixels
local SKIP = {
	TouchGui = true, Freecam = true, ContextActionGui = true, ProximityPrompts = true, BubbleChat = true,
	Menu = true, Arsenal = true, AdminPanel = true, TouchControls = true,
	ComicFrames = true, Splatted = true, MoveFx = true, HeavensArmoryFilm = true, HeavensArmorySkip = true, SignatureFilm = true,
}

local current = 1
local fits = {} :: { [UIScale]: true } -- (not weak: a weak table can drop an Instance that still lives)

function UiScale.get(): number
	return current
end

local function measure()
	local view = workspace.CurrentCamera.ViewportSize
	if view.X < 1 or view.Y < 1 then
		return
	end
	current = math.clamp(math.sqrt(math.min(view.X / REF.X, view.Y / REF.Y)), MIN, MAX)
	for s in fits do
		if s.Parent then
			s.Scale = current
		else
			fits[s] = nil -- its gui is gone
		end
	end
end

local function fit(gui: Instance)
	if not gui:IsA("ScreenGui") or SKIP[gui.Name] or gui:FindFirstChild("ScreenFit") then
		return
	end
	local s = Instance.new("UIScale")
	s.Name, s.Scale = "ScreenFit", current
	s.Parent = gui
	fits[s] = true
end

local watching: RBXScriptConnection? = nil
local function watchCamera()
	if watching then
		watching:Disconnect()
	end
	watching = workspace.CurrentCamera:GetPropertyChangedSignal("ViewportSize"):Connect(measure)
	measure()
end
workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(watchCamera)
watchCamera()

local playerGui = Players.LocalPlayer:WaitForChild("PlayerGui")
playerGui.ChildAdded:Connect(fit) -- ours are all named before they are parented
for _, gui in playerGui:GetChildren() do
	fit(gui)
end

return UiScale
