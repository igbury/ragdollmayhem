-- CHRISTMAS: snow falls around the camera while Workspace attribute "Christmas" is true (server/Christmas).
-- Off from PerfMode level 2 up, and when the event is off. Runs itself.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local player = Players.LocalPlayer
local box = Instance.new("Part")
box.Name = "SnowBox"
box.Anchored, box.CanCollide, box.CanQuery, box.CanTouch = true, false, false, false
box.Transparency, box.Size = 1, Vector3.new(160, 1, 160)
local flakes = Instance.new("ParticleEmitter")
flakes.Texture = "rbxasset://textures/particles/smoke_main.dds"
flakes.EmissionDirection = Enum.NormalId.Bottom
flakes.Rate, flakes.Lifetime, flakes.Speed = 140, NumberRange.new(7, 10), NumberRange.new(7, 11)
flakes.Size = NumberSequence.new(0.35)
flakes.SpreadAngle = Vector2.new(18, 18)
flakes.Acceleration = Vector3.new(1.5, 0, 0.8)
flakes.RotSpeed = NumberRange.new(-40, 40)
flakes.Color, flakes.LightEmission, flakes.Transparency = ColorSequence.new(Color3.new(1, 1, 1)), 0.4, NumberSequence.new(0.1)
flakes.Parent = box

local function update()
	local on = workspace:GetAttribute("Christmas") == true and (player:GetAttribute("PerfLevel") or 0) < 2
	flakes.Enabled = on
	box.Parent = if on then workspace.CurrentCamera else nil
end
workspace:GetAttributeChangedSignal("Christmas"):Connect(update)
player:GetAttributeChangedSignal("PerfLevel"):Connect(update)
update()

RunService.RenderStepped:Connect(function()
	if box.Parent then
		box.CFrame = CFrame.new(workspace.CurrentCamera.CFrame.Position + Vector3.new(0, 45, 0))
	end
end)

return nil
