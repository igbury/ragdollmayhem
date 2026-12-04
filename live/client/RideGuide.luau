-- A ride we just spawned (server/PoliceCar sets Owner): lit through walls, its distance over it, and a trail of
-- green chevrons on the ground from us to it, crawling towards it. Gone once we sit in it, it is wrecked or gone,
-- or after LIFE seconds.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local player = Players.LocalPlayer
local LIFE = 60
local GREEN = Color3.fromRGB(120, 255, 90)
local CHEVRONS, GAP, SPEED = 14, 5, 10 -- how many, studs apart, studs/s they crawl
local NEAR = 10 -- no chevrons this close to the ride
local LIFT = 1 -- studs above the ground

local gui = Instance.new("ScreenGui")
gui.Name = "RideGuide"
gui.ResetOnSpawn = false
gui.Parent = player:WaitForChild("PlayerGui")

local current: { stop: () -> () }? = nil

local function seatedIn(model: Model): boolean
	local hum = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	return hum ~= nil and hum.SeatPart ~= nil and hum.SeatPart:IsDescendantOf(model)
end

local function arm(parent: Instance): BasePart
	local p = Instance.new("Part")
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = true, false, false, false, false
	p.Material = Enum.Material.Neon
	p.Color = GREEN
	p.Size = Vector3.new(0.45, 0.15, 2)
	p.Parent = parent
	return p
end

local function guide(model: Model)
	if current then
		current.stop() -- only the newest ride
	end
	local glow = Instance.new("Highlight")
	glow.DepthMode = Enum.HighlightDepthMode.AlwaysOnTop -- seen through walls
	glow.FillColor, glow.FillTransparency = GREEN, 0.75
	glow.OutlineColor, glow.OutlineTransparency = GREEN, 0
	glow.Parent = model

	local mark = Instance.new("BillboardGui")
	mark.AlwaysOnTop = true
	mark.Size = UDim2.fromOffset(160, 40)
	mark.StudsOffsetWorldSpace = Vector3.new(0, 9, 0)
	mark.Adornee = model.PrimaryPart or model:FindFirstChildWhichIsA("BasePart", true)
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(1, 1)
	label.Font = Enum.Font.FredokaOne
	label.TextScaled = true
	label.TextColor3 = GREEN
	label.TextStrokeTransparency = 0
	label.Parent = mark
	mark.Parent = gui

	-- the trail: a ">" of two neon arms each, this client's only
	local trail = Instance.new("Folder")
	trail.Name = "RideTrail"
	trail.Parent = workspace
	local arms = {}
	for i = 1, CHEVRONS do
		arms[i] = { arm(trail), arm(trail) }
	end
	local ray = RaycastParams.new()
	ray.FilterType = Enum.RaycastFilterType.Exclude

	local conn: RBXScriptConnection
	local born = os.clock()
	local me = {}
	function me.stop()
		conn:Disconnect()
		glow:Destroy()
		mark:Destroy()
		trail:Destroy()
		if current == me then
			current = nil
		end
	end
	current = me
	conn = RunService.RenderStepped:Connect(function()
		if not model.Parent or model:GetAttribute("Wrecked") or seatedIn(model) or os.clock() - born > LIFE then
			me.stop()
			return
		end
		local at = model:GetPivot().Position
		label.Text = `YOUR RIDE {math.floor(player:DistanceFromCharacter(at))}m`
		local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
		local flat = if root then (at - root.Position) * Vector3.new(1, 0, 1) else Vector3.zero
		local long = flat.Magnitude
		local dir = if long > 0.1 then flat / long else Vector3.zAxis
		ray.FilterDescendantsInstances = { player.Character :: Instance, model, trail }
		local crawl = (os.clock() * SPEED) % GAP
		for i, pair in arms do
			local along = 3 + crawl + (i - 1) * GAP
			local show = root ~= nil and along < long - NEAR
			for _, a in pair do
				a.Transparency = if show then 0 else 1 -- opaque: Glass (the tutorial cage) hides see-through parts behind it
			end
			if show then
				local spot = (root :: BasePart).Position + dir * along
				local hit = workspace:Raycast(spot + Vector3.new(0, 4, 0), Vector3.new(0, -14, 0), ray)
				-- hovering a bit: the terrain's grass blades hide anything flat on the lawn
				local floor = Vector3.new(spot.X, if hit then hit.Position.Y + LIFT else spot.Y - 2, spot.Z)
				local tip = CFrame.lookAt(floor, floor + dir)
				-- the arms meet at the tip and spread back, 45 degrees each side
				pair[1].CFrame = tip * CFrame.new(0.7, 0, 0.7) * CFrame.Angles(0, math.rad(45), 0)
				pair[2].CFrame = tip * CFrame.new(-0.7, 0, 0.7) * CFrame.Angles(0, math.rad(-45), 0)
			end
		end
	end)
end

local function added(model: Instance)
	if model:IsA("Model") and model:GetAttribute("Owner") == player.UserId then
		guide(model)
	end
end
CollectionService:GetInstanceAddedSignal("Car"):Connect(added)

return {}
