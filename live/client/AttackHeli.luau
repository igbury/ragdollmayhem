--!strict
-- The attack helicopter's weapons (server/AttackHeli); client/ChopperClient flies it. While the local player does:
-- the left button (held) fires the chin gun, which turns to the sight as far as it goes (dim: it cannot), the right
-- one a salvo of rockets, F a missile after what is marked (the dummy, vehicle or monster nearest the sight in plain
-- view). Gamepad: A, X and Y; touch: buttons. On every client, for every attack helicopter: its gun and its nose's
-- sight turn to where its pilot aims (the attribute AimAt), its shells are seen.

local CollectionService = game:GetService("CollectionService")
local ContextActionService = game:GetService("ContextActionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UIS = game:GetService("UserInputService")

local Arms = require(ReplicatedStorage:WaitForChild("SharedLive"):WaitForChild("AttackHeli"))
local Fx = require(script.Parent:WaitForChild("Fx"))
local UiScale = require(script.Parent:WaitForChild("UiScale")) -- the hud's scale: screen pixels / get() = offsets
local remote = ReplicatedStorage:WaitForChild("AttackHeliControl") :: RemoteEvent

local AttackHeli = {}

-- Calibration knobs.
local LOCK_RANGE, LOCK_ANGLE = 320, math.rad(7) -- how far off, and how far from the sight, the missiles find something
local LOOK_EVERY = 0.1 -- seconds between looks for it, and between two "aim"s
local TURN = 9 -- how quickly the gun comes round, a second
local TRACER = Color3.fromRGB(255, 214, 110)
local RED = Color3.fromRGB(255, 70, 50)

local KEYS: { [any]: string } = {
	[Enum.UserInputType.MouseButton2] = "rocket", [Enum.KeyCode.F] = "missile",
	[Enum.KeyCode.ButtonX] = "rocket", [Enum.KeyCode.ButtonY] = "missile",
}
AttackHeli.HINT = "LMB  GUN     RMB  ROCKETS     F  MISSILE     SPACE  UP     SHIFT  DOWN     T  GET OUT"
AttackHeli.BUTTONS = { { "UP", "up", 1, 2 }, { "DOWN", "down", 1, 1 }, { "EXIT", "", 2, 1 }, { "GUN", "fire", 2, 2 }, { "RKT", "rocket", 2, 3 }, { "MSL", "missile", 3, 2 } }

local mine: { model: Model, at: Vector3 }? = nil -- the one the local player flies, and what the sight is on

-- what the missiles would go after now
local function look(model: Model, chassis: BasePart, ray: RaycastParams): BasePart?
	local cf = workspace.CurrentCamera.CFrame
	local best: BasePart?, bestDot = nil, math.cos(LOCK_ANGLE)
	local function try(body: Instance, part: Instance?)
		if not (part and part:IsA("BasePart")) or (part.Position - chassis.Position).Magnitude > LOCK_RANGE then
			return
		end
		local dot = (part.Position - cf.Position).Unit:Dot(cf.LookVector)
		if dot > bestDot then
			local hit = workspace:Raycast(chassis.Position, part.Position - chassis.Position, ray)
			if not hit or hit.Instance:IsDescendantOf(body) then
				best, bestDot = part, dot
			end
		end
	end
	local dummies, monsters = workspace:FindFirstChild("Dummies"), workspace:FindFirstChild("Monsters")
	for _, d in if dummies then dummies:GetChildren() else {} do
		if d:GetAttribute("Status") ~= "Dead" then
			try(d, d:FindFirstChild("UpperTorso"))
		end
	end
	for _, m in if monsters then monsters:GetChildren() else {} do
		if m:IsA("Model") then
			try(m, m.PrimaryPart or m:FindFirstChildWhichIsA("BasePart"))
		end
	end
	for _, car in CollectionService:GetTagged("Car") do
		if car:IsA("Model") and car ~= model and not car:GetAttribute("Wrecked") then
			try(car, car.PrimaryPart)
		end
	end
	return best
end

AttackHeli.look = look -- the fighter jet's missiles too (client/Jet)

-- what a machine's weapons are: its remote (the server's "aim" / "gun" / "rocket" / "missile"), its numbers (as
-- shared/AttackHeli's: aim, SHELL_EVERY, SALVO_RELOAD, MISSILES, MISSILE_EVERY) and what its salvo is called
export type Kit = { remote: RemoteEvent, arms: any, salvo: string }
local OWN: Kit = { remote = remote, arms = Arms, salvo = "ROCKETS" }

-- The local player flies `model`: what comes back runs every frame (the trigger pulled or not, what the sight is on;
-- gives back whether the gun can fire there), and ends it. `held`: the touch buttons. `kit`: another machine's (the jet).
function AttackHeli.arm(model: Model, gui: ScreenGui, ray: RaycastParams, held: { [string]: boolean }, kit: Kit?): ((boolean, Vector3) -> boolean, () -> ())
	local k = kit or OWN
	local Arms, remote = k.arms, k.remote
	local chassis = model:WaitForChild("Chassis") :: BasePart
	local status = Instance.new("TextLabel")
	status.Name, status.BackgroundTransparency, status.Font, status.TextSize = "Weapons", 1, Enum.Font.FredokaOne, 22
	status.RichText, status.TextColor3 = true, Color3.new(1, 1, 1)
	status.AnchorPoint, status.Position, status.Size = Vector2.new(0.5, 1), UDim2.new(0.5, 0, 1, -164), UDim2.fromOffset(600, 26)
	Instance.new("UIStroke", status).Thickness = 2
	status.Parent = gui
	local mark = Instance.new("Frame") -- round what the missiles are locked on
	mark.Name, mark.AnchorPoint, mark.Size = "Lock", Vector2.new(0.5, 0.5), UDim2.fromOffset(46, 46)
	mark.BackgroundTransparency, mark.Rotation, mark.Visible = 1, 45, false
	local edge = Instance.new("UIStroke", mark)
	edge.Color, edge.Thickness = RED, 3
	mark.Parent = gui

	local gunAt, rocketAt, missileAt, lookAt = 0, -Arms.SALVO_RELOAD, -Arms.MISSILE_EVERY, 0
	local lock: BasePart? = nil
	ContextActionService:BindActionAtPriority("AttackHeliArms", function(_, state, input)
		local what = KEYS[input.KeyCode] or KEYS[input.UserInputType]
		-- (unbinding calls this too, with no key; a click with the mouse let go is for a menu)
		if not what or state == Enum.UserInputState.Begin and input.UserInputType == Enum.UserInputType.MouseButton2 and UIS.MouseBehavior ~= Enum.MouseBehavior.LockCenter then
			return Enum.ContextActionResult.Pass
		end
		held[what] = state == Enum.UserInputState.Begin
		return Enum.ContextActionResult.Sink
	end, false, Enum.ContextActionPriority.High.Value, Enum.UserInputType.MouseButton2, Enum.KeyCode.F, Enum.KeyCode.ButtonX, Enum.KeyCode.ButtonY)

	local function step(trigger: boolean, at: Vector3): boolean
		local now = os.clock()
		mine = { model = model, at = at }
		local _, _, on = Arms.aim(chassis.CFrame:PointToObjectSpace(at))
		local left = (model:GetAttribute("Missiles") :: number?) or Arms.MISSILES
		if now - lookAt > LOOK_EVERY then
			lookAt = now
			lock = look(model, chassis, ray)
			remote:FireServer("aim", at)
		end
		if trigger and on and now - gunAt >= Arms.SHELL_EVERY then
			gunAt = now
			remote:FireServer("gun", at)
		end
		if held.rocket and now - rocketAt >= Arms.SALVO_RELOAD then
			rocketAt = now
			remote:FireServer("rocket", at)
		end
		if held.missile and left > 0 and now - missileAt >= Arms.MISSILE_EVERY then
			missileAt = now
			remote:FireServer("missile", at, lock)
		end
		local wait = Arms.SALVO_RELOAD - (now - rocketAt)
		status.Text = (if wait > 0 then `<font color="#999999">{k.salvo}  {string.format("%.1f", wait)}</font>` else `{k.salvo}  READY`)
			.. `     MISSILES  {string.rep("I", left)}<font color="#777777">{string.rep("I", Arms.MISSILES - left)}</font>`
		mark.Visible = false
		if lock and lock.Parent and left > 0 then
			local screen, inFront = workspace.CurrentCamera:WorldToViewportPoint(lock.Position)
			mark.Visible, mark.Position = inFront, UDim2.fromOffset(screen.X / UiScale.get(), screen.Y / UiScale.get())
		end
		return on
	end
	return step, function()
		ContextActionService:UnbindAction("AttackHeliArms")
		mine = nil
	end
end

-- every attack helicopter: where its gun and its nose's sight point, eased
local turned: { [Model]: { yaw: number, pitch: number } } = setmetatable({} :: any, { __mode = "k" })
RunService.RenderStepped:Connect(function(dt)
	for _, car in CollectionService:GetTagged("Car") do
		local chassis = car.Name == "AttackHeli" and not car:GetAttribute("Wrecked") and car:FindFirstChild("Chassis") :: BasePart?
		local at = if mine and mine.model == car then mine.at else car:GetAttribute("AimAt")
		if not chassis or not at or (car:GetAttribute("Driver") or "") == "" then
			continue -- as its pilot left it
		end
		local t = turned[car]
		if not t then
			t = { yaw = 0, pitch = 0 }
			turned[car] = t
		end
		local yaw, pitch = Arms.aim(chassis.CFrame:PointToObjectSpace(at))
		local k = 1 - math.exp(-TURN * dt)
		t.yaw += (yaw - t.yaw) * k
		t.pitch += (pitch - t.pitch) * k
		for _, w in { car:FindFirstChild("Gun", true), car:FindFirstChild("Tads", true) } do
			if w:IsA("Weld") then
				local turn = CFrame.Angles(0, t.yaw, 0)
				w.C0 = (w:GetAttribute("Base") :: CFrame) * (if w.Name == "Gun" then turn * CFrame.Angles(t.pitch, 0, 0) else turn)
			end
		end
	end
end)

-- a shell from `from` that landed at `to` (out of reach: `range` off): the flash at the muzzle, its streak, the burst
function AttackHeli.tracer(from: Vector3, to: Vector3, range: number)
	Fx.glint(from, 3, TRACER, 0.06)
	local streak = Instance.new("Part")
	streak.Anchored, streak.CanCollide, streak.CanQuery, streak.CanTouch, streak.CastShadow = true, false, false, false, false
	streak.Material, streak.Color = Enum.Material.Neon, TRACER
	local far = (to - from).Magnitude
	local long = math.min(far, 22)
	streak.Size = Vector3.new(0.22, 0.22, long)
	streak.Parent = workspace
	local aim, gone = CFrame.lookAt(from, to), long / 2
	while gone < far do
		streak.CFrame = aim * CFrame.new(0, 0, -gone)
		gone += RunService.RenderStepped:Wait() * 900
	end
	streak:Destroy()
	if far < range - 1 then
		Fx.burst(to, 0.6, 2.6, 0.16, TRACER, 0.1)
		Fx.sparks(to, 5, 4, TRACER, nil, 0.25)
		Fx.dust(to, 2, 2, 1.4)
	end
end

remote.OnClientEvent:Connect(function(model, to)
	local chassis = typeof(model) == "Instance" and model:FindFirstChild("Chassis") :: BasePart?
	if chassis then
		local yaw, pitch = Arms.aim(chassis.CFrame:PointToObjectSpace(to))
		AttackHeli.tracer(Arms.muzzle(chassis.CFrame, yaw, pitch), to, Arms.SHELL_RANGE)
	end
end)

return AttackHeli
