-- The view through the binoculars (Weapons "Binoculars"; zoomed by init.client's scope, as the sniper's): two
-- overlapping circles, the rest black, with the range to what the cross is on and the zoom under it.
local RunService = game:GetService("RunService")

local BinocularView = {}

local METRES = 0.28 -- a stud
local BLACK = Color3.new(0, 0, 0)
local LENS, OVERLAP = 0.86, 0.24 -- a circle's size (of the screen's height); how much of it crosses the middle

-- Returns show(on, studs to what the cross is on or nil, zoom step); call it every frame.
function BinocularView.start(gui: Instance): (boolean, number?, number) -> ()
	local view = Instance.new("Frame")
	view.Name = "BinocularView"
	view.Size = UDim2.fromScale(1, 1)
	view.BackgroundTransparency = 1
	view.Visible = false
	view.Parent = gui
	-- each half of the screen clips its own circle: where they overlap there is no ring between them
	for side = 0, 1 do
		local half = Instance.new("Frame")
		half.Position, half.Size = UDim2.fromScale(side / 2, 0), UDim2.fromScale(0.5, 1)
		half.BackgroundTransparency, half.ClipsDescendants = 1, true
		half.Parent = view
		local lens = Instance.new("Frame")
		lens.AnchorPoint = Vector2.new(if side == 0 then 1 - OVERLAP else OVERLAP, 0.5)
		lens.Position = UDim2.fromScale(1 - side, 0.5)
		lens.Size, lens.SizeConstraint = UDim2.fromScale(LENS, LENS), Enum.SizeConstraint.RelativeYY
		lens.BackgroundTransparency = 1
		lens.Parent = half
		local round = Instance.new("UICorner")
		round.CornerRadius = UDim.new(0.5, 0)
		round.Parent = lens
		local dark = Instance.new("UIStroke")
		dark.Thickness, dark.Color = 3000, BLACK
		dark.Parent = lens
	end
	for _, size in { UDim2.fromOffset(28, 2), UDim2.fromOffset(2, 28) } do
		local line = Instance.new("Frame")
		line.AnchorPoint, line.Position = Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.5)
		line.Size, line.BackgroundColor3, line.BorderSizePixel = size, BLACK, 0
		line.Parent = view
	end
	local readout = Instance.new("TextLabel")
	readout.AnchorPoint, readout.Position = Vector2.new(0.5, 0), UDim2.new(0.5, 0, 0.5, 40)
	readout.Size, readout.BackgroundTransparency = UDim2.fromOffset(260, 30), 1
	readout.Font, readout.TextSize = Enum.Font.LuckiestGuy, 24
	readout.TextColor3, readout.TextStrokeTransparency = Color3.fromRGB(255, 226, 80), 0
	readout.Parent = view

	return function(on: boolean, studs: number?, zoom: number)
		view.Visible = on
		if on then
			readout.Text = `{if studs then math.round(studs * METRES) .. " m" else "-- m"}  ·  x{if zoom == 2 then 8 else 4}`
		end
	end
end

-- A spotted dummy (Fx "Spot"): outlined through walls, with the range to it overhead, for `time` s.
function BinocularView.mark(model: Model, time: number)
	local old = model:FindFirstChild("SpotMark")
	if old then
		old:Destroy()
	end
	local head = model:FindFirstChild("Head") :: BasePart?
	if not head then
		return
	end
	local glow = Instance.new("Highlight")
	glow.Name = "SpotMark"
	glow.DepthMode = Enum.HighlightDepthMode.AlwaysOnTop
	glow.FillColor, glow.FillTransparency = Color3.fromRGB(255, 60, 40), 0.7
	glow.OutlineColor = Color3.fromRGB(255, 226, 80)
	glow.Adornee = model
	local tag = Instance.new("BillboardGui")
	tag.Size, tag.StudsOffsetWorldSpace, tag.AlwaysOnTop = UDim2.fromOffset(120, 44), Vector3.new(0, 2.6, 0), true
	tag.Adornee = head
	tag.Parent = head
	local label = Instance.new("TextLabel")
	label.Size, label.BackgroundTransparency = UDim2.fromScale(1, 1), 1
	label.Font, label.TextSize = Enum.Font.LuckiestGuy, 20
	label.TextColor3, label.TextStrokeTransparency = Color3.fromRGB(255, 226, 80), 0
	label.Parent = tag
	local camera = workspace.CurrentCamera
	local tick = RunService.RenderStepped:Connect(function()
		label.Text = `{math.round((camera.CFrame.Position - head.Position).Magnitude * METRES)} m\n▼`
	end)
	glow.Destroying:Once(function()
		tick:Disconnect()
		tag:Destroy()
	end)
	glow.Parent = model
	game:GetService("Debris"):AddItem(glow, time)
end

return BinocularView
