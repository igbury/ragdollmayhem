--!strict
-- HEAVEN'S ARMORY's comic cards and cuts (FxCards, from assets/finisher/bake_fx.py): on their film frames, flat shapes
-- over the whole picture. Bars and dots are Frames; stars, triangles, the rhombus and the speed lines are meshes in a
-- ViewportFrame above them. A unit is half the frame's height, so any screen shows the same picture, wider or narrower.
local Cards = {}

local rgb = Color3.fromRGB
local COLOURS: { [string]: Color3 } = { -- v7's flat materials
	FlatCardInk = rgb(14, 9, 6), FlatWipeCream = rgb(255, 243, 212), FlatWipeGold = rgb(255, 186, 48), PointLinesMat = rgb(0, 0, 0),
	FlatCardGold = rgb(255, 224, 60), FlatCardWhite = rgb(255, 250, 236), FlatCardFill = rgb(52, 26, 10),
	FlatStarCardWhite = rgb(255, 243, 212), FlatStarCardEdge = rgb(240, 96, 10), FlatStarCardGold = rgb(255, 186, 48),
}
-- the Energy ribbon across: white in the middle, gold, orange, ink at the edges
local ENERGY = ColorSequence.new({
	ColorSequenceKeypoint.new(0, rgb(14, 9, 6)), ColorSequenceKeypoint.new(0.08, rgb(14, 9, 6)), ColorSequenceKeypoint.new(0.085, rgb(255, 111, 12)),
	ColorSequenceKeypoint.new(0.2, rgb(255, 111, 12)), ColorSequenceKeypoint.new(0.205, rgb(255, 197, 51)), ColorSequenceKeypoint.new(0.39, rgb(255, 197, 51)),
	ColorSequenceKeypoint.new(0.395, rgb(255, 250, 236)), ColorSequenceKeypoint.new(0.605, rgb(255, 250, 236)), ColorSequenceKeypoint.new(0.61, rgb(255, 197, 51)),
	ColorSequenceKeypoint.new(0.795, rgb(255, 197, 51)), ColorSequenceKeypoint.new(0.8, rgb(255, 111, 12)), ColorSequenceKeypoint.new(0.915, rgb(255, 111, 12)),
	ColorSequenceKeypoint.new(0.92, rgb(14, 9, 6)), ColorSequenceKeypoint.new(1, rgb(14, 9, 6)),
})
local MESH: { [string]: string } = { Tri = "CardTri_0", Rhombus = "CardRhombus_0", PointLines0 = "CardLines_0", PointLines1 = "CardLines_1", PointLines2 = "CardLines_2",
	Star4_0 = "CardStar_0", Star4_1 = "CardStar_1", Star4_2 = "CardStar_1", Star4_3 = "CardStar_2", Star4_4 = "CardStar_0", Star4_5 = "CardStar_2" }
local DISTANCE = 20 -- the ViewportFrame's camera from its shapes

-- `shape(name)`: a flat shape's part, its box's centre and size; `fix`: what an imported mesh needs turning back by
-- Returns show(film frame), or show(-1) before the film.
function Cards.build(overlay: Frame, data: any, shape: (string) -> (MeshPart?, Vector3, Vector3), fix: CFrame): (number) -> ()
	local root = Instance.new("Frame") -- square on the frame's height, so a turned bar keeps its shape
	root.AnchorPoint, root.Position, root.Size = Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.5), UDim2.fromScale(1, 1)
	root.SizeConstraint, root.BackgroundTransparency, root.ZIndex = Enum.SizeConstraint.RelativeYY, 1, 1
	root.Parent = overlay
	local view = Instance.new("ViewportFrame")
	view.Size, view.BackgroundTransparency, view.ZIndex, view.Visible = UDim2.fromScale(1, 1), 1, 2, false
	view.Ambient, view.LightColor = Color3.new(1, 1, 1), Color3.new()
	local camera = Instance.new("Camera")
	camera.FieldOfView = math.deg(math.atan(1 / DISTANCE)) * 2
	camera.CFrame = CFrame.new(0, 0, DISTANCE)
	camera.Parent = view
	view.CurrentCamera = camera
	view.Parent = overlay

	local warm: { MeshPart } = {} -- every mesh once, while the screen is still dark (see the film's own): a ViewportFrame gets its own ready
	for _, name in MESH do
		local src, _, size = shape(name)
		if src then
			local p = src:Clone()
			p.Material, p.Size, p.CFrame = Enum.Material.SmoothPlastic, size * 0.2, CFrame.Angles(math.pi / 2, 0, 0)
			p.Parent = view
			table.insert(warm, p)
		end
	end
	view.Visible = true

	local bars: { { frame: Frame, corner: UICorner, gradient: UIGradient } } = {}
	local function newBar()
		local f = Instance.new("Frame")
		f.AnchorPoint, f.BorderSizePixel, f.Visible = Vector2.new(0.5, 0.5), 0, false
		local corner, gradient = Instance.new("UICorner"), Instance.new("UIGradient")
		gradient.Color, gradient.Rotation = ENERGY, 90
		corner.Parent, gradient.Parent = f, f
		f.Parent = root
		local bar = { frame = f, corner = corner, gradient = gradient }
		table.insert(bars, bar)
		return bar
	end
	for _ = 1, 150 do -- (a card has up to 154: made when it comes, they would cost it a frame)
		newBar()
	end
	local meshes: { MeshPart } = {}
	local last = -1
	return function(whole: number)
		if whole == last or whole < 0 then
			return
		end
		for _, p in warm do
			p.CFrame = CFrame.new(0, 0, DISTANCE * 2) -- behind the camera
		end
		table.clear(warm)
		last = whole
		for _, m in meshes do
			m:Destroy()
		end
		table.clear(meshes)
		local n = 0
		local entries = data.frames[whole] or {}
		local from = 1 -- what a whole-frame card covers is left out (a mesh would show over it)
		for k, e in entries do
			if data.shapes[e[1]] == "Quad" and e[6] > 3.5 and e[7] > 1.9 then
				from = k
			end
		end
		local screen = overlay.AbsoluteSize
		local wide = math.max(screen.X / math.max(screen.Y, 1) / (16 / 9), 1)
		for order = from, #entries do
			local e = entries[order]
			local kind, colour = data.shapes[e[1]], data.colours[e[2]]
			local x, y, turn, w, h, alpha = e[3], e[4], e[5], e[6], e[7], e[8]
			if kind:sub(1, 5) == "Point" then
				w, h = w * wide, h * wide -- the speed lines reach the sides of a wider screen too
			end
			if colour == "FlatCardFill" then
				continue -- the faint dark inside the rhombus: an ellipse, which a Frame cannot be
			end
			local mesh: string? = MESH[kind]
			if mesh then
				local src, centre, size = shape(mesh)
				if src then
					local p = src:Clone()
					local s = Vector3.new(w, 1, h)
					p.Material, p.Size, p.Transparency = Enum.Material.SmoothPlastic, size * s, 1 - alpha
					if colour ~= "Energy" then
						p.Color = COLOURS[colour]
					end
					local a = math.rad(turn)
					local right = Vector3.new(math.cos(a), math.sin(a), 0)
					p.CFrame = CFrame.fromMatrix(Vector3.new(x, y, order * 0.002), right, Vector3.zAxis) * CFrame.new(centre * s) * fix
					p.Parent = view
					table.insert(meshes, p)
				end
				continue
			end
			n += 1
			local bar = bars[n] or newBar()
			local round = kind == "Disc"
			if w > 3.5 and h > 1.9 then
				w, h = 12, 4 -- a whole-frame card: v7's frame is 16:9, a screen may be wider
			end
			local f = bar.frame
			f.Position = UDim2.fromScale(0.5 + x / 2, 0.5 - y / 2)
			f.Size = if round then UDim2.fromScale(w, h) else UDim2.fromScale(w / 2, h / 2)
			f.Rotation, f.ZIndex, f.BackgroundTransparency, f.Visible = -turn, order, 1 - alpha, true
			f.BackgroundColor3 = if colour == "Energy" then Color3.new(1, 1, 1) else COLOURS[colour]
			bar.corner.CornerRadius = UDim.new(if round then 0.5 else 0, 0)
			bar.gradient.Enabled = colour == "Energy"
		end
		for k = n + 1, #bars do
			bars[k].frame.Visible = false
		end
		view.Visible = #meshes > 0
	end
end

return Cards
