--!strict
-- SIGNATURE moves on the client (rules: shared/Signature, server/Signature): while one is on offer, a red bar running out
-- (client/ComicBar) stands in the ult's place with its key (T; left on the pad), on a touch screen a red button by the thumb and no
-- bar, and the move's film runs when the server says so. A move's film is a module of its own (FILMS): build(player, dummy,
-- overlay, origin, light, landed) -> folder, film(t), leave.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local ContextActionService = game:GetService("ContextActionService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Rules = require(Shared:WaitForChild("Signature"))
local ComicBar = require(script.Parent:WaitForChild("ComicBar"))
local HitFeel = require(script.Parent:WaitForChild("HitFeel"))
local Music = require(script.Parent:WaitForChild("Music"))
local PerfMode = require(script.Parent:WaitForChild("PerfMode"))
local TouchControls = require(script.Parent:WaitForChild("TouchControls"))
local FILMS = { BoxingGloves = require(script.Parent:WaitForChild("SignatureGloves")) }

local Signature = {}

local INK = Color3.fromRGB(16, 13, 18)
local KEY, PAD = Enum.KeyCode.T, Enum.KeyCode.DPadLeft
local LIGHT_FROM = 2 -- client/PerfMode's level from which the lighter film plays
local WARM_UP = 0.22 -- s of the flash the move begins with; the film gets ready behind it
local IN_HEAD = 4 -- studs from the player's eyes at which their figure is out of the way then
local HOME = 0.4 -- s the camera takes back to the player after the film

function Signature.start()
	local player = Players.LocalPlayer
	local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Signature") :: RemoteEvent
	local camera = workspace.CurrentCamera
	local playing = false
	local offeredAt = 0

	local function offered(): string?
		local id = player:GetAttribute(Rules.OFFERED)
		return if type(id) == "string" and Rules.MOVES[id] and not playing and not player:GetAttribute(Rules.ACTIVE) then id else nil
	end
	local function press()
		if offered() then
			remote:FireServer("go")
		end
	end
	local gui = Instance.new("ScreenGui")
	gui.Name, gui.ResetOnSpawn, gui.DisplayOrder = "SignaturePrompt", false, -1 -- (as the ult's bar)
	gui.Parent = player:WaitForChild("PlayerGui")
	local bar = ComicBar.new(gui, UDim2.new(0.5, 0, 1, -104), ComicBar.RED, true) -- where the ult's bar is (client/HeavensArmory puts it away meanwhile)
	bar.root.Name, bar.root.Visible = "Bar", false
	bar.root.Activated:Connect(press)
	local thumb, thumbRim = TouchControls.extra("Signature", press)
	local badge = if thumb and thumbRim then ComicBar.badge(thumb, thumbRim, ComicBar.RED) else nil
	player:GetAttributeChangedSignal(Rules.OFFERED):Connect(function()
		offeredAt = os.clock()
		local id = offered()
		if id then
			local pad = UserInputService:GetLastInputType().Name:find("Gamepad") ~= nil
			bar.name(Rules.MOVES[id].name)
			bar.key(if pad then PAD else KEY.Name)
		end
		bar.lit(id ~= nil)
	end)
	RunService.RenderStepped:Connect(function()
		local left = if offered() then 1 - (os.clock() - offeredAt) / Rules.OFFER else 0
		bar.root.Visible = left > 0 and not TouchControls.active()
		if left > 0 then
			bar.set(left, true)
		end
		if thumb and badge then
			thumb.Visible = left > 0
			badge(math.max(left, 0), left > 0)
		end
	end)
	UserInputService.InputBegan:Connect(function(input, processed)
		if (input.KeyCode == KEY or input.KeyCode == PAD) and not processed and not UserInputService:GetFocusedTextBox() then
			press()
		end
	end)

	-- the film
	local filmGui = Instance.new("ScreenGui")
	filmGui.Name, filmGui.ResetOnSpawn, filmGui.DisplayOrder, filmGui.Enabled = "SignatureFilm", false, 50, false
	filmGui.ScreenInsets = Enum.ScreenInsets.None -- the whole screen, under a phone's notch too
	filmGui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	filmGui.Parent = player.PlayerGui
	local overlay = Instance.new("Frame")
	overlay.Size, overlay.BackgroundTransparency, overlay.Active = UDim2.fromScale(1, 1), 1, true -- (clicks do not reach the weapons)
	overlay.Parent = filmGui
	local flash = Instance.new("Frame")
	flash.Size, flash.BorderSizePixel, flash.ZIndex = UDim2.fromScale(1, 1), 0, 10
	flash.Parent = overlay

	local function play(id: string, target: Model, origin: CFrame?)
		local move, film = Rules.MOVES[id], FILMS[id]
		if playing or not move or not film then
			return
		end
		playing = true
		-- the game's keys do nothing meanwhile; what was held before it may still be let go (as in client/HeavensArmory)
		ContextActionService:BindActionAtPriority("SignatureSink", function(_, state)
			return if state == Enum.UserInputState.End or state == Enum.UserInputState.Cancel then Enum.ContextActionResult.Pass else Enum.ContextActionResult.Sink
		end, false, Enum.ContextActionPriority.High.Value + 1000, Enum.UserInputType.Keyboard, Enum.UserInputType.MouseWheel, Enum.UserInputType.Gamepad1)
		local hidden = {} -- the other HUDs and the dummies' speech bubbles, back on afterwards
		local function hide() -- every frame: some turn themselves on again
			for _, g in player.PlayerGui:GetChildren() do
				if g:IsA("LayerCollector") and g ~= filmGui and g.Enabled then
					g.Enabled = false
					if not table.find(hidden, g) then
						table.insert(hidden, g)
					end
				end
			end
		end
		hide()
		local fov = camera.FieldOfView
		local zoom = if player.CameraMode == Enum.CameraMode.LockFirstPerson then 0.5 else (camera.Focus.Position - camera.CFrame.Position).Magnitude
		filmGui.Enabled = true
		flash.BackgroundColor3, flash.BackgroundTransparency, flash.Visible = Color3.new(1, 1, 1), 0, true
		PerfMode.film(true)
		Music.film(true)
		HitFeel.film = true
		local folder, run, leave = film.build(player, target, overlay, origin, PerfMode.level() >= LIGHT_FROM, function(at: Vector3, drawn: boolean)
			HitFeel.ko(at, target, drawn)
		end)
		if folder and run and leave then
			camera.CameraType = Enum.CameraType.Scriptable
			local since = os.clock()
			while os.clock() - since < WARM_UP do -- behind the flash, white and then ink
				run(-1)
				flash.BackgroundColor3 = if os.clock() - since < WARM_UP * 0.45 then Color3.new(1, 1, 1) else INK
				RunService.RenderStepped:Wait()
			end
			flash.Visible = false
			local started, lifted, finished = os.clock(), false, false
			RunService:BindToRenderStep("Signature", Enum.RenderPriority.Last.Value, function()
				local t = os.clock() - started
				local hold = RunService:IsStudio() and workspace:GetAttribute("UltHold") -- (a capture holds a second of the film)
				if type(hold) == "number" then
					t = hold
				end
				hide()
				if t >= move.lift and not lifted then
					lifted = true
					remote:FireServer("lift")
				end
				run(t)
				finished = finished or t >= move.length
			end)
			repeat
				task.wait()
			until finished or not player.Parent
			RunService:UnbindFromRenderStep("Signature")

			-- back to the player's own view, of the body on the ground
			local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
			local head = if root then root.Position + Vector3.new(0, 1.5, 0) else camera.CFrame.Position
			local body = target:FindFirstChild("UpperTorso") :: BasePart?
			local at = if body then body.Position else head + Vector3.new(0, 0, -8)
			local home = CFrame.lookAt(head, Vector3.new(at.X, math.max(at.Y, head.Y - 4), at.Z)) * CFrame.new(0, 0, math.max(zoom, 0.5))
			local from, fovFrom = camera.CFrame, camera.FieldOfView
			since = os.clock()
			local u = 0
			while u < 1 and origin do -- (from the dark stage: straight back)
				RunService.RenderStepped:Wait()
				u = math.min((os.clock() - since) / HOME, 1)
				local a = u * u * (3 - 2 * u)
				run(os.clock() - started)
				camera.CFrame, camera.FieldOfView = from:Lerp(home, a), fovFrom + (fov - fovFrom) * a
				if zoom < 1 and (camera.CFrame.Position - head).Magnitude < IN_HEAD then -- into their own eyes, not through the hair
					for _, p in folder:GetDescendants() do
						if p:IsA("BasePart") then
							p.LocalTransparencyModifier = 1
						end
					end
				end
			end
			folder:Destroy()
			leave()
			if zoom < 1 and player.Character then -- (the game's own scripts put their body out of sight a frame too late)
				for _, d in player.Character:GetDescendants() do
					if d:IsA("BasePart") or d:IsA("Decal") then
						(d :: any).LocalTransparencyModifier = 1
					end
				end
			end
			camera.CFrame, camera.FieldOfView = home, fov
		end
		filmGui.Enabled = false
		local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
		camera.CameraType = Enum.CameraType.Custom
		if humanoid then
			camera.CameraSubject = humanoid
		end
		PerfMode.film(false)
		Music.film(false)
		HitFeel.film = false
		for _, g in hidden do
			if g.Parent then
				g.Enabled = true
			end
		end
		ContextActionService:UnbindAction("SignatureSink")
		playing = false
		remote:FireServer("done")
	end

	-- a weapon's film is loaded while the weapon is in hand
	local loaded: { [string]: boolean } = {}
	local function wield(char: Model)
		local function look()
			local id = char:GetAttribute("EquippedWeapon")
			local film = type(id) == "string" and FILMS[id]
			if film and not loaded[id :: string] then
				loaded[id :: string] = true
				task.spawn(film.preload)
			end
		end
		char:GetAttributeChangedSignal("EquippedWeapon"):Connect(look)
		look()
	end
	player.CharacterAdded:Connect(wield)
	if player.Character then
		wield(player.Character)
	end

	remote.OnClientEvent:Connect(function(what: string, id: any, target: any, origin: any)
		if what == "film" and typeof(target) == "Instance" and target:IsA("Model") and (origin == nil or typeof(origin) == "CFrame") then
			play(id, target, origin)
		end
	end)
end

return Signature
