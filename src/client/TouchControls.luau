-- Touch screen controls, the basics only: round buttons around Roblox's jump button (ATTACK held like
-- the mouse, AIM a toggle, GRAB), with the thumbstick, the jump and WeaponBar's backpack. Always the
-- easy set: aim assist (shots bend to a dummy just off the crosshair, the view drifts onto it while
-- attacking or aiming), always running, and the plain jump only: no double jump, wall run, cling,
-- slide or slam (init.client asks mv.simple()). No dash, view or run buttons.
-- The buttons press init.client's own input handlers (mv.began / mv.ended) with a stand-in input,
-- so a touch does exactly what the mouse and keys do. Roblox's own action buttons for those moves
-- (ContextActionService) are hidden: these take their place.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local ContextActionService = game:GetService("ContextActionService")

local Menu = require(script.Parent:WaitForChild("Menu"))

local TouchControls = {}

-- Playing by touch: a phone or tablet, or a hybrid laptop whose last input was the screen. Only a
-- touch, the keyboard, the mouse or a gamepad decide; anything else (window focus, the gyro) keeps it.
local touching = UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled
local function judge(kind: Enum.UserInputType)
	local name = kind.Name
	if name == "Touch" then
		touching = true
	elseif name == "Keyboard" or name:find("Mouse") or name:find("Gamepad") then
		touching = false
	end
end
judge(UserInputService:GetLastInputType())
UserInputService.LastInputTypeChanged:Connect(judge)
function TouchControls.active(): boolean
	return touching
end
-- The ATTACK button's left edge (FINISH's, left of it, while that shows) in screen pixels while they show, else nil (client/WeaponBar keeps the
-- hotbar left of it: on a narrow phone the Anime Pack's bar would run under it). Set by start().
function TouchControls.attackLeft(): number?
	return nil
end
-- One more round button of LAYOUT, for a module of its own (after start()): hidden till that shows it. The button and its
-- rim, or nil without a touch screen.
function TouchControls.extra(_name: string, _pressed: () -> ()): (TextButton?, UIStroke?)
	return nil, nil
end

local INK = Color3.fromRGB(16, 15, 20)
local ASSIST_CONE = math.cos(math.rad(7)) -- a shot bends to a dummy this close to the crosshair
local MAGNET_CONE = math.cos(math.rad(12)) -- the view drifts onto one this close
local MAGNET_RANGE = 120
local MAGNET_PULL = 3 -- share of the gap closed per second
local JUMP_SIZE = 70 -- the phone's jump button: the layout below is drawn for it and scales with it
-- name = { x, y from the jump button's centre, size, label }. At most 184 px above it: a 381 px tall
-- phone has the jump centre ~210 px under Roblox's top bar.
local LAYOUT = {
	Attack = { -90, -15, 80, "ATTACK" },
	Aim = { -10, -95, 56, "AIM" },
	Grab = { -95, -100, 54, "GRAB" },
	Ult = { -53, -153, 54, "ULT" }, -- client/HeavensArmory's: fills, and lights up once it is charged
	Signature = { -178, 8, 66, "FINISH" }, -- client/Signature's, only while the move is on offer (left of ATTACK: the hit dummy's card is over it)
}
local CAS_ACTIONS = { "Sprint", "Dash", "Slam" } -- init.client's bind()

local function fake(kind: Enum.UserInputType, key: Enum.KeyCode?): any
	return { UserInputType = kind, KeyCode = key or Enum.KeyCode.Unknown }
end
local M1 = fake(Enum.UserInputType.MouseButton1)
local M2 = fake(Enum.UserInputType.MouseButton2)
local E = fake(Enum.UserInputType.Keyboard, Enum.KeyCode.E)

-- mv: init.client's movement table (began, ended, dash, armSlam, sprintToggle, crouchHeld, and the
-- hooks this fills: simple, assist, magnet). aiming(): the right mouse is down.
function TouchControls.start(mv, dummyFolder: Folder, aiming: () -> boolean)
	if not UserInputService.TouchEnabled then
		return
	end
	local player = Players.LocalPlayer
	local camera = workspace.CurrentCamera
	local hud = player:WaitForChild("PlayerGui"):WaitForChild("RagdollHud") :: ScreenGui
	local function simple(): boolean
		return touching
	end
	mv.simple = simple

	-- the dummy nearest the line `dir` from `origin` within `cone` and `range`, seen from there
	local params = RaycastParams.new()
	local function target(origin: Vector3, dir: Vector3, cone: number, range: number): Vector3?
		params.FilterDescendantsInstances = { player.Character, camera }
		local best, bestDot = nil, cone
		for _, m in dummyFolder:GetChildren() do
			local p = m:FindFirstChild("UpperTorso") or (m:IsA("Model") and m.PrimaryPart)
			local to = p and p.Position - origin
			if to and to.Magnitude <= range and to.Unit:Dot(dir) > bestDot then
				local hit = workspace:Raycast(origin, to, params)
				if not hit or hit.Instance:IsDescendantOf(m) then
					best, bestDot = to.Unit, to.Unit:Dot(dir)
				end
			end
		end
		return best
	end
	local attackHeld = false
	mv.assist = function(origin: Vector3, dir: Vector3, range: number): Vector3?
		return simple() and target(origin, dir.Unit, ASSIST_CONE, range) or nil
	end
	mv.magnet = function(dt: number)
		if not (simple() and (attackHeld or aiming())) then
			return
		end
		local cf = camera.CFrame
		local to = target(cf.Position, cf.LookVector, MAGNET_CONE, MAGNET_RANGE)
		if to then
			local look = cf.LookVector:Lerp(to, math.min(dt * MAGNET_PULL, 1))
			camera.CFrame = CFrame.lookAt(cf.Position, cf.Position + look)
		end
	end

	local gui = Instance.new("ScreenGui")
	gui.Name = "TouchControls"
	gui.ResetOnSpawn = false
	gui.DisplayOrder = 1 -- over the hit dummy's card (init's RagdollHud): ULT has to be seen lighting up
	gui.IgnoreGuiInset = true
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.Parent = player.PlayerGui
	local root = Instance.new("Frame") -- sits on the jump button's centre; UIScale follows its size
	root.BackgroundTransparency = 1
	root.Size = UDim2.fromOffset(0, 0)
	root.Parent = gui
	local scale = Instance.new("UIScale")
	scale.Parent = root

	local buttons = {}
	local function button(name: string): TextButton
		local spec = LAYOUT[name]
		local b = Instance.new("TextButton")
		b.Name = name
		b.AnchorPoint = Vector2.new(0.5, 0.5)
		b.Position = UDim2.fromOffset(spec[1], spec[2])
		b.Size = UDim2.fromOffset(spec[3], spec[3])
		b.BackgroundColor3 = INK
		b.BackgroundTransparency = 0.35
		b.AutoButtonColor = false
		b.Font = Enum.Font.GothamBlack
		b.Text = spec[4]
		b.TextSize = spec[3] >= 70 and 15 or 12
		b.TextColor3 = Color3.new(1, 1, 1)
		local c = Instance.new("UICorner")
		c.CornerRadius = UDim.new(0.5, 0)
		c.Parent = b
		local s = Instance.new("UIStroke")
		s.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
		s.Color, s.Thickness, s.Transparency = Color3.new(1, 1, 1), 2, 0.4
		s.Parent = b
		b.Parent = root
		buttons[name] = { button = b, stroke = s }
		return b
	end
	local function lit(name: string, on: boolean)
		local s = buttons[name].stroke
		s.Color = on and Color3.fromRGB(255, 200, 60) or Color3.new(1, 1, 1)
		s.Transparency = on and 0 or 0.4
	end

	-- ATTACK: held like the left mouse button, let go when that finger leaves the screen
	local attackTouch: InputObject? = nil
	local attack = button("Attack")
	function TouchControls.attackLeft(): number?
		local finish = buttons.Signature and buttons.Signature.button
		return if not root.Visible then nil elseif finish and finish.Visible then finish.AbsolutePosition.X else attack.AbsolutePosition.X
	end
	attack.InputBegan:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.Touch and not attackTouch then
			attackTouch, attackHeld = input, true
			lit("Attack", true)
			mv.began(M1, false)
		end
	end)
	-- that finger dragged while held draws an aimed swing's line (init.client swingUi), as the mouse does
	UserInputService.InputChanged:Connect(function(input)
		if input == attackTouch then
			mv.swingDrag(input.Delta)
		end
	end)
	UserInputService.InputEnded:Connect(function(input)
		if input == attackTouch then
			attackTouch, attackHeld = nil, false
			lit("Attack", false)
			mv.ended(M1)
		end
	end)
	local aimOn = false
	local function setAim(on: boolean)
		if on == aimOn then
			return
		end
		aimOn = on
		lit("Aim", on)
		if on then mv.began(M2, false) else mv.ended(M2) end
	end
	button("Aim").Activated:Connect(function()
		setAim(not aimOn)
	end)
	button("Grab").Activated:Connect(function()
		mv.began(E, false)
	end)
	function TouchControls.extra(name: string, pressed: () -> ()): (TextButton?, UIStroke?)
		local b = button(name)
		b.Visible = false
		b.Activated:Connect(pressed)
		return b, buttons[name].stroke
	end

	-- placed on Roblox's jump button (bigger on a tablet: the layout scales with it); Roblox's own
	-- move buttons kept hidden (it can make them again on a respawn)
	local function place()
		local touchGui = player.PlayerGui:FindFirstChild("TouchGui")
		local jump = touchGui and touchGui:FindFirstChild("JumpButton", true) :: GuiObject?
		local centre, size
		if jump and jump.AbsoluteSize.X > 0 then
			centre, size = jump.AbsolutePosition + jump.AbsoluteSize / 2, jump.AbsoluteSize.X
		else
			centre, size = gui.AbsoluteSize - Vector2.new(60, 55), JUMP_SIZE
		end
		centre -= gui.AbsolutePosition
		root.Position = UDim2.fromOffset(centre.X, centre.Y)
		scale.Scale = size / JUMP_SIZE
		for _, name in CAS_ACTIONS do
			local b = ContextActionService:GetButton(name)
			if b then
				b.Visible = false
			end
		end
	end
	task.spawn(function()
		while gui.Parent do
			place()
			task.wait(0.5)
		end
	end)
	RunService.RenderStepped:Connect(function()
		local hum = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
		local show = touching and not Menu.active
			and not hud:GetAttribute("WeaponPickerOpen") and hum ~= nil and hum.Health > 0
		root.Visible = show
		if not show then
			if attackTouch then
				attackTouch, attackHeld = nil, false
				lit("Attack", false)
				mv.ended(M1)
			end
			setAim(false)
		end
	end)
end

return TouchControls
