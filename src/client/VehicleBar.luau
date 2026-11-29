--!strict
-- The bar at the bottom of a vehicle's HUD, green going red as it empties: the helicopter's Hp
-- (client/ChopperClient), the monster truck's stamina (client/Driving).

local VehicleBar = {}

-- Puts one on `gui`; what comes back sets it, 0..1.
function VehicleBar.new(gui: ScreenGui): (number) -> ()
	local back = Instance.new("Frame")
	back.AnchorPoint, back.Position, back.Size = Vector2.new(0.5, 1), UDim2.new(0.5, 0, 1, -110), UDim2.fromOffset(240, 16)
	back.BackgroundColor3 = Color3.fromRGB(30, 30, 32)
	Instance.new("UIStroke", back).Thickness = 3
	local fill = Instance.new("Frame")
	fill.BorderSizePixel = 0
	fill.Parent = back
	back.Parent = gui
	return function(share: number)
		share = math.clamp(share, 0, 1)
		fill.Size = UDim2.fromScale(share, 1)
		fill.BackgroundColor3 = Color3.fromRGB(230, 60, 50):Lerp(Color3.fromRGB(90, 220, 90), share)
	end
end

return VehicleBar
