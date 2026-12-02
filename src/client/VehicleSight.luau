--!strict
-- The sight of a vehicle that shoots (client/ChopperClient, client/TankClient): green corners and a cross in
-- the middle of the screen, and the camera that goes with it, which orbits the vehicle freely and is raised,
-- so that the vehicle stays under the sight. And the rest of its HUD.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UIS = game:GetService("UserInputService")

local VehicleBar = require(script.Parent:WaitForChild("VehicleBar"))

local VehicleSight = {}

local AIM_RANGE = 800
local SIGHT = 64 -- pixels
local GREEN = Color3.fromRGB(50, 230, 100)

local player = Players.LocalPlayer

-- The HUD: a bar (what sets it is the second thing back), the keys in a line, or, where there is touch, buttons:
-- label, the key held down in the third thing back ("": it calls `getOut`), column from the right, row from the bottom.
function VehicleSight.hud(hint: string, buttons: { { any } }, getOut: () -> ()): (ScreenGui, (number) -> (), { [string]: boolean })
	local held: { [string]: boolean } = {}
	local gui = Instance.new("ScreenGui")
	gui.Name, gui.IgnoreGuiInset, gui.ResetOnSpawn = "VehicleHud", true, false
	local fill = VehicleBar.new(gui)
	if UIS.TouchEnabled then
		for _, b in buttons do
			local button = Instance.new("TextButton")
			button.AnchorPoint, button.Size = Vector2.new(1, 1), UDim2.fromOffset(84, 84)
			button.Position = UDim2.new(1, 70 - 100 * b[3], 1, 70 - 100 * b[4])
			button.BackgroundColor3 = if b[3] > 1 then Color3.fromRGB(220, 60, 40) else Color3.fromRGB(40, 110, 220)
			button.Font, button.Text, button.TextSize, button.TextColor3 = Enum.Font.FredokaOne, b[1], 24, Color3.new(1, 1, 1)
			Instance.new("UICorner", button).CornerRadius = UDim.new(1, 0)
			Instance.new("UIStroke", button).Thickness = 3
			button.Parent = gui
			if b[2] == "" then
				button.Activated:Connect(getOut)
			else
				button.InputBegan:Connect(function()
					held[b[2]] = true
				end)
				button.InputEnded:Connect(function()
					held[b[2]] = false
				end)
			end
		end
	else
		local keys = Instance.new("TextLabel")
		keys.BackgroundTransparency, keys.Font, keys.TextSize = 1, Enum.Font.FredokaOne, 20
		keys.Text, keys.TextColor3 = hint, Color3.new(1, 1, 1)
		keys.AnchorPoint, keys.Position, keys.Size = Vector2.new(0.5, 1), UDim2.new(0.5, 0, 1, -134), UDim2.fromOffset(600, 24)
		Instance.new("UIStroke", keys).Thickness = 2
		keys.Parent = gui
	end
	gui.Parent = player:WaitForChild("PlayerGui")
	return gui, fill, held
end

-- The sight on `gui`: four corners and a cross, the same every way round (whole even pixels). What comes
-- back dims it (the next shot is not ready).
function VehicleSight.new(gui: ScreenGui): (boolean) -> ()
	local frame = Instance.new("Frame")
	frame.Name = "Sight"
	frame.AnchorPoint, frame.Position = Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.5)
	frame.Size = UDim2.fromOffset(SIGHT, SIGHT)
	frame.BackgroundTransparency = 1
	local lines: { Frame } = {}
	local function line(x: number, y: number, long: number)
		for _, size in { UDim2.fromOffset(long, 2), UDim2.fromOffset(2, long) } do
			local l = Instance.new("Frame")
			l.AnchorPoint, l.Position, l.Size = Vector2.new(x, y), UDim2.fromScale(x, y), size
			l.BackgroundColor3, l.BorderSizePixel = GREEN, 0
			l.Parent = frame
			table.insert(lines, l)
		end
	end
	for _, x in { 0, 1 } do
		for _, y in { 0, 1 } do
			line(x, y, SIGHT / 4)
		end
	end
	line(0.5, 0.5, SIGHT / 4)
	frame.Parent = gui
	return function(dim: boolean)
		for _, l in lines do
			l.BackgroundTransparency = if dim then 0.35 else 0
		end
	end
end

-- The camera on `chassis`, `distance` off and raised by `raise` studs, along the nose to begin with. Comes
-- back with what the sight is on, and with what ends it. `ray` is what it looks through (the vehicle, its driver).
function VehicleSight.camera(chassis: BasePart, ray: RaycastParams, distance: number, raise: number): (() -> Vector3, () -> ())
	local saved = { player.CameraMode, player.CameraMinZoomDistance, player.CameraMaxZoomDistance }
	player.CameraMode = Enum.CameraMode.Classic
	player.CameraMaxZoomDistance, player.CameraMinZoomDistance = distance, distance
	-- what the camera orbits: on the seat itself Roblox's vehicle camera would pull the sight back behind the tail
	local camera = workspace.CurrentCamera
	local focus = Instance.new("Part")
	focus.Name = "VehicleCameraFocus"
	focus.Anchored, focus.CanCollide, focus.CanQuery, focus.CanTouch, focus.Transparency = true, false, false, false, 1
	focus.Size = Vector3.one * 0.2
	focus.Parent = workspace
	RunService:BindToRenderStep("VehicleFocus", Enum.RenderPriority.Camera.Value - 2, function()
		focus.Position = chassis.Position
	end)
	local function subject() -- (not in a render step: the vehicle camera, still the current one there, asserts)
		if camera.CameraSubject ~= focus and camera.CameraType ~= Enum.CameraType.Scriptable then
			camera.CameraSubject = focus
		end
	end
	local conns = {
		camera:GetPropertyChangedSignal("CameraSubject"):Connect(subject),
		camera:GetPropertyChangedSignal("CameraType"):Connect(subject),
	}
	focus.Position = chassis.Position
	subject()
	local ahead = (chassis.CFrame.LookVector * Vector3.new(1, 0, 1)).Unit * distance
	camera.CFrame = CFrame.lookAt(chassis.Position - ahead + Vector3.new(0, 8, 0), chassis.Position)
	-- After the camera (and client init's MoveCamera): raised, as far as nothing is in the way. A shift alone
	-- does not turn the view, so the default camera does not build on it.
	RunService:BindToRenderStep("VehicleSight", Enum.RenderPriority.Camera.Value + 2, function()
		if camera.CameraType == Enum.CameraType.Scriptable then
			return
		end
		local up = camera.CFrame.UpVector
		local roof = workspace:Raycast(camera.CFrame.Position, up * (raise + 1), ray)
		camera.CFrame += up * (if roof then math.max(roof.Distance - 1, 0) else raise)
	end)
	-- what the sight is on: from level with the vehicle on, so nothing behind it counts
	local function target(): Vector3
		local cf = camera.CFrame
		local from = cf.Position + cf.LookVector * math.max((chassis.Position - cf.Position):Dot(cf.LookVector), 0)
		local hit = workspace:Raycast(from, cf.LookVector * AIM_RANGE, ray)
		return if hit then hit.Position else from + cf.LookVector * AIM_RANGE
	end
	local function stop()
		for _, c in conns do
			c:Disconnect()
		end
		RunService:UnbindFromRenderStep("VehicleFocus")
		RunService:UnbindFromRenderStep("VehicleSight")
		focus:Destroy()
		camera.CameraSubject = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
		player.CameraMode, player.CameraMinZoomDistance, player.CameraMaxZoomDistance = saved[1], saved[2], saved[3]
	end
	return target, stop
end

return VehicleSight
