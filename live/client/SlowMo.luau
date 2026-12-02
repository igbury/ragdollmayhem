--!strict
-- SLOW MOTION on this client: Z turns it on and off (server/SlowMo does the slowing, workspace attribute
-- "SlowMo" = the speed of time while it is on). While it is: a blue glow round the edges of the screen,
-- a blue aura on every limp body on the move and a train of blue ghosts behind it, and the effects
-- (Fx.slow) as slow as the bodies. A body we throw is ours to simulate, so we slow it here.
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Fx = require(script.Parent:WaitForChild("Fx"))
local Menu = require(script.Parent:WaitForChild("Menu"))
local PerfMode = require(script.Parent:WaitForChild("PerfMode"))
local Sfx = require(ReplicatedStorage:WaitForChild("SharedLive"):WaitForChild("Sfx"))

local SlowMo = { scale = 1, body = nil :: Model? } -- body: the one we let go of and still simulate (init.client)

local BLUE = Color3.fromRGB(60, 150, 255)
local GHOST = Color3.fromRGB(15, 70, 215) -- deep: neon any lighter blooms into one white-blue blob
local TRAILED = 6 -- bodies with ghosts and an aura at once, the nearest
local GHOSTS = 7 -- behind each (fewer in performance mode)
local RANGE = 160 -- studs
local GAP = 2.4 -- studs the chest moves between two ghosts
local LIFE = 2 -- s a ghost takes to fade
local STILL = 1.5 -- s without moving and a body's aura goes
local FAINT = 0.55 -- a new ghost's transparency
local TICK = 1 / 20 -- s between two fades

local dummyFolder = workspace:WaitForChild("Dummies")
local action = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Action") :: RemoteEvent

-- The glow round the screen -----------------------------------------------------------
local gui = Instance.new("ScreenGui")
gui.Name, gui.IgnoreGuiInset, gui.ResetOnSpawn, gui.DisplayOrder = "SlowMo", true, false, -5
local edges = {}
for _, e in { { 0, 0, 1, 0.2, 90 }, { 0, 0.8, 1, 0.2, -90 }, { 0, 0, 0.14, 1, 0 }, { 0.86, 0, 0.14, 1, 180 } } do
	local f = Instance.new("Frame")
	f.Position, f.Size = UDim2.fromScale(e[1], e[2]), UDim2.fromScale(e[3], e[4])
	f.BackgroundColor3, f.BackgroundTransparency, f.BorderSizePixel = BLUE, 1, 0
	local g = Instance.new("UIGradient")
	g.Rotation, g.Transparency = e[5], NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.4, 0.6), NumberSequenceKeypoint.new(1, 1),
	})
	g.Parent = f
	f.Parent = gui
	table.insert(edges, f)
end
gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
local tint = Instance.new("ColorCorrectionEffect")
tint.Name, tint.Parent = "SlowMo", Lighting

local function look(on: boolean)
	local how = TweenInfo.new(0.35, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	for _, f in edges do
		TweenService:Create(f, how, { BackgroundTransparency = if on then 0.4 else 1 }):Play()
	end
	TweenService:Create(tint, how, {
		TintColor = if on then Color3.fromRGB(205, 228, 255) else Color3.new(1, 1, 1),
		Saturation = if on then -0.15 else 0,
	}):Play()
end

-- The ghosts --------------------------------------------------------------------------
type Ghost = { parts: { [string]: BasePart }, at: number }
type Trail = { ghosts: { Ghost }, next: number, last: Vector3, movedAt: number, aura: Highlight }
local trails: { [Model]: Trail } = {}
local folder = Instance.new("Folder")
folder.Name, folder.Parent = "SlowMoGhosts", workspace

local function ghostOf(model: Model): Ghost
	local parts: { [string]: BasePart } = {}
	for _, limb in model:GetChildren() do
		if not limb:IsA("BasePart") or limb.Name == "HumanoidRootPart" or limb.Transparency >= 1 then
			continue
		end
		local was = limb.Archivable
		limb.Archivable = true
		local copy = limb:Clone() :: BasePart
		limb.Archivable = was
		copy:ClearAllChildren() -- no joints, faces, clothes or sounds
		copy.Anchored, copy.CanCollide, copy.CanQuery, copy.CanTouch, copy.CastShadow = true, false, false, false, false
		if copy:IsA("MeshPart") then
			copy.TextureID = ""
		end
		copy.Material, copy.Color, copy.Transparency = Enum.Material.Neon, GHOST, 1
		copy.Size = limb.Size * 1.03 -- a hair bigger: no z-fighting
		copy.Parent = folder
		parts[limb.Name] = copy
	end
	return { parts = parts, at = -math.huge }
end

local function forget(model: Model)
	local t = trails[model]
	if t then
		for _, g in t.ghosts do
			for _, p in g.parts do
				p:Destroy()
			end
		end
		t.aura:Destroy()
		trails[model] = nil
	end
end

local function chest(model: Instance): BasePart?
	return model:FindFirstChild("UpperTorso") :: BasePart?
end

-- the nearest limp bodies that are moving get a trail, while there are trails left
local function pick()
	local from = workspace.CurrentCamera.CFrame.Position
	local free = TRAILED
	for _ in trails do
		free -= 1
	end
	if free <= 0 then
		return
	end
	local near = {}
	for _, child in dummyFolder:GetChildren() do
		local model = child :: Model
		local torso = not trails[model] and model:GetAttribute("Ragdolled") and chest(model) or nil
		if torso then
			local far = (torso.Position - from).Magnitude
			if far < RANGE and torso.AssemblyLinearVelocity.Magnitude > 3 * SlowMo.scale then
				table.insert(near, { model = model, far = far, at = torso.Position })
			end
		end
	end
	table.sort(near, function(a, b)
		return a.far < b.far
	end)
	for i = 1, math.min(#near, free) do
		local aura = Instance.new("Highlight")
		aura.DepthMode, aura.FillColor, aura.OutlineColor = Enum.HighlightDepthMode.Occluded, BLUE, Color3.fromRGB(130, 200, 255)
		aura.FillTransparency, aura.Adornee, aura.Parent = 0.75, near[i].model, folder
		trails[near[i].model] = { ghosts = {}, next = 1, last = near[i].at, movedAt = os.clock(), aura = aura }
	end
end

local function leave(model: Model, t: Trail, now: number) -- a ghost where the body is
	local g = t.ghosts[t.next]
	if not g then
		g = ghostOf(model)
		t.ghosts[t.next] = g
	end
	t.next = t.next % (if PerfMode.active() then 3 else GHOSTS) + 1
	g.at = now
	for name, p in g.parts do
		local limb = model:FindFirstChild(name) :: BasePart?
		if limb then
			p.CFrame, p.Transparency = limb.CFrame, FAINT
		else -- cut off since
			p:Destroy()
			g.parts[name] = nil
		end
	end
end

local sinceTick = 0
local function step(dt: number)
	local now = os.clock()
	for model, t in trails do
		local torso = chest(model)
		if not model.Parent or not torso then
			forget(model)
		elseif SlowMo.scale < 1 and model:GetAttribute("Ragdolled") and (torso.Position - t.last).Magnitude > GAP then
			t.last, t.movedAt = torso.Position, now
			leave(model, t, now)
		end
	end
	sinceTick += dt
	if sinceTick < TICK then
		return
	end
	sinceTick = 0
	if SlowMo.scale < 1 then
		pick()
	end
	for model, t in trails do
		for _, g in t.ghosts do
			local a = (now - g.at) / LIFE
			if a < 1.2 then -- past 1: the last step takes it to fully clear
				for _, p in g.parts do
					p.Transparency = FAINT + (1 - FAINT) * math.min(a, 1)
				end
			end
		end
		local idle = now - t.movedAt
		t.aura.Enabled = SlowMo.scale < 1 and idle < STILL
		if idle > math.max(STILL, LIFE + 0.2) then
			forget(model)
		end
	end
end

-- Time --------------------------------------------------------------------------------
-- a body of ours (held or thrown) to `factor` of its speed
function SlowMo.speed(body: Model, factor: number)
	for _, p in body:GetDescendants() do
		if p:IsA("BasePart") and p.AssemblyRootPart == p and not p.Anchored then
			p.AssemblyLinearVelocity *= factor
			p.AssemblyAngularVelocity *= factor
		end
	end
end

local stepping: RBXScriptConnection? = nil
local function changed()
	local was, now = SlowMo.scale, workspace:GetAttribute("SlowMo") or 1
	SlowMo.scale, Fx.slow = now, now
	local body = SlowMo.body
	if body and now ~= was then
		SlowMo.speed(body, now / was)
	end
	if (was < 1) ~= (now < 1) then
		look(now < 1)
		Sfx.ui(Sfx.DASH_WHOOSH, 0.6, if now < 1 then 0.45 else 0.9)
	end
	if now < 1 and not stepping then
		stepping = RunService.RenderStepped:Connect(step)
	elseif now == 1 and stepping then
		task.delay(LIFE, function() -- once the last ghosts have faded out
			if SlowMo.scale == 1 and stepping then
				stepping:Disconnect()
				stepping = nil
				for model in table.clone(trails) do
					forget(model)
				end
			end
		end)
	end
end
workspace:GetAttributeChangedSignal("SlowMo"):Connect(changed)
changed()

UserInputService.InputBegan:Connect(function(input, processed)
	if input.KeyCode == Enum.KeyCode.Z and not processed and not Menu.active and not UserInputService:GetFocusedTextBox() then
		action:FireServer("slow")
	end
end)

return SlowMo
