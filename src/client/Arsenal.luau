-- The weapon picker (Q, the backpack, or J): an open comic book, two pages of panels per spread, one panel
-- per weapon coloured by its category (a click anywhere on it takes the weapon, or buys it). Bookmarks down
-- the left edge pick the category dealt; its pages are turned with the arrows low on the outer edges (or the
-- arrow keys, or the wheel).
-- A page turns like the main menu's (client/Menu turn()): peeled by its corner, its grey back over the spread.
-- A tap on the backdrop closes it. Shares the hotbar's selection and loadout (client/WeaponBar).
local UIS = game:GetService("UserInputService")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Progression = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Progression"))
local Release = require(ReplicatedStorage.Shared:WaitForChild("Release")) -- the update's new things wait for its time
local Sfx = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Sfx"))
local Shop = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Shop"))
local MarketplaceService = game:GetService("MarketplaceService")
local player = Players.LocalPlayer
local Arsenal = {}
local WHITE, BLACK = Color3.new(1, 1, 1), Color3.fromRGB(15, 15, 20)
local GREY = Color3.fromRGB(120, 120, 128)
local FONT = Font.fromEnum(Enum.Font.LuckiestGuy)
local HALFTONE_IMAGE = "rbxassetid://82675619059195" -- same 64px dot tile as client/Menu
local INK = 3 -- px, panel outline
local TURN_TIME = 0.5 -- s a page turn (the menu's takes 0.9; leafing through the arsenal wants it quicker)
local ICON_ZOOM = 1.3 -- the icon camera's distance (client/WeaponBar icon()): the model at about three quarters of its box
-- category -> fill, the ink its halftone and shading lean to (client/Menu's pairs) and its bookmark's label
local KINDS = {
	melee = { color = Color3.fromRGB(255, 212, 45), ink = Color3.fromRGB(225, 150, 15), label = "MELEE" },
	gun = { color = Color3.fromRGB(55, 110, 215), ink = Color3.fromRGB(10, 20, 60), label = "GUNS" }, -- ranged
	thrown = { color = Color3.fromRGB(232, 70, 56), ink = Color3.fromRGB(140, 15, 30), label = "BOOM!" }, -- explosives
	medical = { color = Color3.fromRGB(95, 190, 75), ink = Color3.fromRGB(30, 70, 25), label = "MEDIC" }, -- bandage, cast
	ability = { color = Color3.fromRGB(165, 90, 230), ink = Color3.fromRGB(60, 20, 110), label = "ANIME" }, -- the ANIME ATTACKS pass
	misc = { color = Color3.fromRGB(255, 140, 40), ink = Color3.fromRGB(130, 50, 0), label = "MISC" }, -- gadgets (MISC below)
	power = { color = Color3.fromRGB(30, 200, 110), ink = Color3.fromRGB(0, 70, 40), label = "DOOMSDAY" }, -- the Doomsday Pack (shared/Shop.PASS_ONLY)
	ride = { color = Color3.fromRGB(212, 240, 36), ink = Color3.fromRGB(90, 110, 0), label = "RIDES" }, -- the bike and scooter (RIDES below)
	premium = { color = Color3.fromRGB(255, 196, 30), ink = Color3.fromRGB(150, 70, 0), label = "PREMIUM" }, -- bookmark only: the ANIME and DOOMSDAY cards
}
-- the bookmark a category's cards sit under, when not its own
local TAB_OF = { ability = "premium", power = "premium" }
-- RIDES: a card each; a click puts the vehicle down in front of you (server "spawn", server/Bike)
local RIDES = { { id = "Bike", name = "Bike" }, { id = "Scooter", name = "Scooter" },
	{ id = "Moto", name = "Motorcycle" }, { id = "RedCoupe", name = "Sports Car", ahead = 16 }, { id = "MonsterTruck", name = "Monster Truck", ahead = 17 },
	{ id = "Chopper", name = "Helicopter", ahead = 22 }, { id = "AttackHeli", name = "Attack Helicopter" }, { id = "Jet", name = "Fighter Jet" }, { id = "Tank", name = "Tank", ahead = 24 },
	{ id = "MegaDozer", name = "Mega Dozer", ahead = 34 }, { id = "UFO", name = "UFO", ahead = 30 } }
-- true when `id` (a weapon, a ride, or an ability: the ANIME pass) is locked behind its game pass: the purchase is prompted instead
local function promptPass(id: string, ability: boolean): boolean
	local key = Shop.PASS_ONLY[id] or (if ability then "Anime" else nil)
	if not key or not Shop.locked(player, key) or player:GetAttribute(Progression.own(id)) or Shop.unlocks(player, id) then return false end
	MarketplaceService:PromptGamePassPurchase(player, Shop.item(Shop.offer(id) or key).pass)
	return true
end
local TABS = { "melee", "gun", "thrown", "medical", "misc", "ride", "premium" } -- the bookmarks, top down
-- weapons pulled out of their tag's bookmark into MISC
local MISC = { BalloonGun = true, Taser = true, LeafBlower = true, Gravgun = true, Grapple = true, Balloon = true, Lasso = true, Extinguisher = true, Binoculars = true, Magnet = true, Jetpack = true, RocketBoots = true }
local function kindOf(w): string
	local tag = w.tag
	return if MISC[w.id] then "misc" elseif tag == "heavy" or tag == "thrown" then "thrown" elseif tag == "tool" then "medical" elseif KINDS[tag] then tag else "ability"
end
local TAB_W, TAB_H, TAB_OUT, TAB_GAP = 0.13, 0.11, 0.085, 0.016 -- book scale: a bookmark's length, height, how far it sticks out, the gap down
-- A page is three rows of random height, and a row holds two panels side by side or one across: a weapon
-- whose name is long gets a row to itself, short names go two to a row (in their order, so a short one whose
-- neighbours are long can end up alone). One seed per opening, so the rows' heights change each time but
-- hold still while the book is open.
local MARGIN, GX, GY = 0.045, 0.04, 0.028 -- page scale: white margin, gutters across and down
local ROWS = 3 -- per page
local EVEN_TABS = { premium = true } -- bookmarks whose panels are all one size (PREMIUM)
local LONG_NAME = 10 -- letters: a name this long takes a whole row (FRYING PAN, SLEDGEHAMMER, ...)
local function weights(rng: Random, k: number, lo: number, hi: number): { number }
	local out, sum = {}, 0
	for j = 1, k do out[j] = rng:NextNumber(lo, hi); sum += out[j] end
	for j = 1, k do out[j] /= sum end
	return out
end
-- the cards (each with .w.name) in rows of one or two; `even`: always two a row, long names too
local function rowsOf(cards: { any }, even: boolean?): { { any } }
	local rows, waiting = {}, nil -- waiting: a row with one short name in it, open for the next
	for _, card in cards do
		if #card.w.name >= LONG_NAME and not even then
			table.insert(rows, { card })
		elseif waiting then
			table.insert(waiting, card)
			waiting = nil
		else
			waiting = { card }
			table.insert(rows, waiting)
		end
	end
	return rows
end
-- one page's panels, row by row, as { x, y, w, h } in page scale; counts[j]: panels in row j (1 or 2). Rows
-- are cut for a full page, so a category's short last page keeps them their size and leaves the rest blank.
-- `even`: rows all the same height
local function pageRects(rng: Random, counts: { number }, even: boolean?): { { number } }
	local heights = weights(rng, ROWS, if even then 1 else 0.7, if even then 1 else 1.4)
	local inner, out, along = 1 - 2 * MARGIN, {}, MARGIN
	for j, count in counts do
		local w = inner / (if even then 2 else count) -- even: a lone last card stays half a row
		for q = 0, count - 1 do
			table.insert(out, { MARGIN + q * w + GX / 2, along + GY / 2, w - GX, heights[j] * inner - GY })
		end
		along += heights[j] * inner
	end
	return out
end
local function new(class: string, parent: Instance?, props): any
	local o = Instance.new(class)
	for k, v in props do o[k] = v end
	o.Parent = parent
	return o
end
local function ink(parent: Instance, thickness: number, mode: Enum.ApplyStrokeMode?): UIStroke
	return new("UIStroke", parent, {
		ApplyStrokeMode = mode or Enum.ApplyStrokeMode.Border, BorderStrokePosition = Enum.BorderStrokePosition.Inner,
		Color = BLACK, Thickness = thickness, LineJoinMode = Enum.LineJoinMode.Miter,
	})
end
-- light top-left to deep bottom-right; the gradient carries the colour, so its frame stays white
local function shading(color: Color3, deep: Color3): ColorSequence
	return ColorSequence.new({
		ColorSequenceKeypoint.new(0, color:Lerp(WHITE, 0.3)), ColorSequenceKeypoint.new(0.55, color), ColorSequenceKeypoint.new(1, color:Lerp(deep, 0.5)),
	})
end
local function shade(parent: GuiObject, color: Color3, deep: Color3): UIGradient
	parent.BackgroundColor3 = WHITE
	return new("UIGradient", parent, { Rotation = 60, Color = shading(color, deep) })
end
local function halftone(parent: GuiObject, color: Color3, z: number)
	local dots = new("ImageLabel", parent, {
		BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), Image = HALFTONE_IMAGE, ImageColor3 = color,
		ScaleType = Enum.ScaleType.Tile, TileSize = UDim2.fromOffset(13, 13), ZIndex = z,
	})
	new("UIGradient", dots, { Rotation = 35, Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.4, 0.9), NumberSequenceKeypoint.new(1, 0.2),
	}) })
	return dots
end
-- comic lettering: white, black outline, scaled to its box
local function letters(parent: Instance, text: string, props): TextButton
	local l = new("TextButton", parent, {
		Text = text, FontFace = FONT, TextColor3 = WHITE, BackgroundTransparency = 1, AutoButtonColor = false, BorderSizePixel = 0,
	})
	for k, v in props do l[k] = v end
	ink(l, 2, Enum.ApplyStrokeMode.Contextual)
	l.TextScaled = true
	return l
end
-- Cutting a CanvasGroup along a line, as client/Menu does (its reach() / cut() / fold() say how the
-- UIGradient was measured): a is a point on the line and n its normal, in the group's pixels; the
-- side n points to stays, and a group the line has left on the wrong side hides.
local function reach(size: Vector2, a: Vector2, n: Vector2): (number, number)
	local r = math.atan2(n.Y, n.X)
	local c, s = math.abs(math.cos(r)), math.abs(math.sin(r))
	local span = math.min(c > 1e-4 and size.X / c or math.huge, s > 1e-4 and size.Y / s or math.huge)
	local soft = 1.2 / span -- about a pixel of antialiasing
	return 0.5 + (a - size / 2):Dot(n) / span, soft
end
local function fold(group: CanvasGroup, gradient: UIGradient, size: Vector2, a: Vector2, n: Vector2)
	local t, soft = reach(size, a, n)
	local t0 = math.clamp(t, soft, 1 - soft * 2)
	group.GroupTransparency = if t > 1 - soft * 2 then 1 else 0
	gradient.Rotation = math.deg(math.atan2(n.Y, n.X))
	gradient.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(t0, 1), NumberSequenceKeypoint.new(t0 + soft, 0), NumberSequenceKeypoint.new(1, 0),
	})
end
function Arsenal.start(gui, weapons, models, fist, icon, about, api, choose, closeWheel)
	-- its own ScreenGui: the page turn cuts CanvasGroups, which composite only under Sibling ZIndex (the HUD's
	-- is Global); just over the HUD, under the cash and the tutorial (5)
	local screen = new("ScreenGui", gui.Parent, {
		Name = "Arsenal", ResetOnSpawn = false, IgnoreGuiInset = gui.IgnoreGuiInset, DisplayOrder = 1, ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
	})
	local cover = new("Frame", screen, {
		Name = "Arsenal", Size = UDim2.fromScale(1, 1), BackgroundColor3 = Color3.fromRGB(10, 12, 25), BackgroundTransparency = 0.35,
		BorderSizePixel = 0, ZIndex = 40, Visible = false, Active = true,
	})
	-- the backdrop: a tap off the book closes it (a phone has no Q or J, and the book covers the backpack);
	-- beside the book, not round it: a button's children do not stop its taps
	local backdrop = new("TextButton", cover, {
		Name = "Backdrop", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Text = "", AutoButtonColor = false, ZIndex = 40,
	})
	backdrop:SetAttribute("Quiet", true) -- no click or tick (client/Music): closing has its own sound
	local panel = new("Frame", cover, {
		Name = "Panel", Size = UDim2.fromScale(0.94, 0.88), Position = UDim2.fromScale(0.5, 0.5), AnchorPoint = Vector2.new(0.5, 0.5),
		BackgroundTransparency = 1, ZIndex = 41,
	})
	new("UISizeConstraint", panel, { MaxSize = Vector2.new(1080, 760) })
	local popScale = new("UIScale", panel, {})
	-- the open book: two white pages either side of the spine
	local book = new("Frame", panel, {
		Name = "Book", Size = UDim2.fromScale(1, 1), Position = UDim2.fromScale(0.5, 0.5), AnchorPoint = Vector2.new(0.5, 0.5),
		BackgroundTransparency = 1, ZIndex = 41,
	})
	new("UIAspectRatioConstraint", book, { AspectRatio = 1.42 })
	-- taps on the book stop here, short of the backdrop (an Active frame stops only the 3D world's input, not a button's)
	local sink = new("TextButton", book, { Name = "Sink", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Text = "", AutoButtonColor = false, ZIndex = 40 })
	sink:SetAttribute("Quiet", true)
	local function page(parent: Instance, side: number, size: UDim2, at: UDim2): Frame
		local p = new("Frame", parent, { Size = size, Position = at, BackgroundColor3 = WHITE, BorderSizePixel = 0, ZIndex = 41 })
		ink(p, INK)
		-- printed paper: faint dots, thickest toward the outer bottom corner, gone by the spine
		local dots = halftone(p, Color3.fromRGB(165, 175, 205), 41)
		dots.ImageTransparency, dots.TileSize = 0.5, UDim2.fromOffset(10, 10)
		dots:FindFirstChildOfClass("UIGradient").Rotation = if side == 0 then 145 else 35
		-- the fold: a soft shadow on the spine side of each page
		new("UIGradient", new("Frame", p, {
			Size = UDim2.fromScale(0.08, 1), Position = UDim2.fromScale(side == 0 and 0.92 or 0, 0), BackgroundColor3 = BLACK, BorderSizePixel = 0, ZIndex = 42,
		}), { Rotation = side == 0 and 0 or 180, Transparency = NumberSequence.new(1, 0.82) })
		return p
	end
	-- The turn. The page's outer bottom corner is carried over the spine to the other page's, rising on
	-- the way; the page folds on the line halfway between where the corner was and where it is (the
	-- foot of the spine always stays on the side that holds). The next page shows in what the fold
	-- uncovers (reveals[side], cut to that side), the page's grey back lies past the fold (flap, cut
	-- to the other side), and a shadow runs along the fold on the uncovered page.
	local pages, reveals = {}, {}
	for side = 0, 1 do
		pages[side] = page(book, side, UDim2.fromScale(0.5, 1), UDim2.fromScale(side * 0.5, 0))
		pages[side].Name = if side == 0 then "LeftPage" else "RightPage"
		local group = new("CanvasGroup", book, {
			Name = "Reveal", Size = UDim2.fromScale(0.5, 1), Position = UDim2.fromScale(side * 0.5, 0), BackgroundTransparency = 1,
			BorderSizePixel = 0, ZIndex = 50, Visible = false,
		})
		reveals[side] = { group = group, cut = new("UIGradient", group, {}), page = page(group, side, UDim2.fromScale(1, 1), UDim2.new()) }
	end
	local fall = new("Frame", nil, { AnchorPoint = Vector2.new(0.5, 0.5), BackgroundColor3 = BLACK, BorderSizePixel = 0, ZIndex = 49 })
	new("UIGradient", fall, { Transparency = NumberSequence.new(0.4, 1) })
	-- twice the book each way, room for the back as it swings over (it rises up to a fifth of a page over the top)
	local flapGroup = new("CanvasGroup", book, {
		Name = "Flap", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(2, 2),
		BackgroundTransparency = 1, BorderSizePixel = 0, ZIndex = 51, Visible = false,
	})
	local flapCut = new("UIGradient", flapGroup, {})
	local flap = new("Frame", flapGroup, {
		AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromScale(0.25, 0.5), BackgroundColor3 = Color3.fromRGB(235, 236, 242), BorderSizePixel = 0,
	})
	ink(flap, INK)
	halftone(flap, Color3.fromRGB(170, 175, 195), 2)
	-- the cover art on the right page, seen as the book opens: four colour blocks, one per category
	local coverArt = new("Frame", pages[1], { Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 51, Visible = false })
	for k, kind in { "melee", "gun", "thrown", "medical" } do
		local c = KINDS[kind]
		local block = new("Frame", coverArt, {
			Position = UDim2.fromScale(0.05 + ((k - 1) % 2) * 0.45, 0.04 + (k > 2 and 0.46 or 0)), Size = UDim2.fromScale(0.43, 0.44),
			BorderSizePixel = 0, ZIndex = 52,
		})
		shade(block, c.color, c.ink)
		halftone(block, c.ink, 53)
		ink(block, INK)
	end
	-- the page-turn arrows, on the outer bottom corners (by the corner a page is turned by), below the
	-- last bookmark (PREMIUM) on the left edge
	local turners = {}
	for side = 0, 1 do
		local b = letters(book, if side == 0 then "<" else ">", {
			Name = if side == 0 then "PrevPage" else "NextPage", AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(side, 1), Size = UDim2.fromScale(0.065, 0.092), ZIndex = 55,
			BackgroundTransparency = 0, BackgroundColor3 = KINDS.melee.color, TextColor3 = WHITE,
		})
		new("UIAspectRatioConstraint", b, { AspectRatio = 1 })
		new("UISizeConstraint", b, { MinSize = Vector2.new(44, 44) })
		new("UICorner", b, { CornerRadius = UDim.new(0.5, 0) })
		ink(b, INK).LineJoinMode = Enum.LineJoinMode.Round -- a mitred stroke ignores the UICorner: a square, cut to the circle
		new("UIPadding", b, { PaddingTop = UDim.new(0.24, 0), PaddingBottom = UDim.new(0.14, 0) })
		turners[side] = b
	end

	local cards, order = {}, {}
	local tutorialCard -- the pistol's: the tutorial's "pick" step rings it (below)
	local layout = {} -- pages: { rects, cards }
	local spread, turning, seed = 0, false, 0
	local kind: string? = nil -- the open bookmark: only its category's panels are dealt; nil: all of them
	local tabs = {}
	-- deal page `index` (0-based) onto a page frame; what it held before goes
	local function showPage(holder: Frame, index: number)
		for _, card in cards do
			if card.holder == holder then
				card.frame.Visible, card.holder = false, nil
				if card.hover then card.unhover() end -- hidden under the mouse: no MouseLeave comes
			end
		end
		local p = layout[index + 1]
		if not p then return end
		for k, card in p.cards do
			local r = p.rects[k]
			card.holder = holder
			card.frame.Parent = holder
			card.frame.Position = UDim2.fromScale(r[1] + r[3] / 2, r[2] + r[4] / 2) -- centre anchored for the hover grow
			card.frame.Size = UDim2.fromScale(r[3], r[4])
			card.frame.Visible = true
		end
	end
	local function showTurners()
		turners[0].Visible = spread > 0 and not turning
		turners[1].Visible = (spread + 1) * 2 < #layout and not turning
	end
	-- SKIP: the Robux button beside BUY on what its own pass (or the VEHICLE PACK) opens at once (shared/Shop.offer);
	-- shown while locked, BUY narrows to make room
	local function strip(card, locked: boolean)
		if not card.skip then return end
		local on = locked and not card.skipOff and not Release.waits(card.ride or card.w.id)
		card.skip.Visible = on
		card.button.Position = UDim2.fromScale(if on then 0.28 else 0.5, 0.95)
		card.button.Size = UDim2.fromScale(if on then 0.46 else 0.8, 0.17)
	end
	local function refresh(keepPage: boolean?)
		for _, card in order do
			if card.ride then -- RIDES: RIDE once bought, else its price (BUY when the cash covers it)
				local need = Progression.missing(player, card.ride)
				local afford = need and Progression.PRICE[card.ride] and not Release.waits(card.ride) and (player:GetAttribute(Progression.CASH) or 0) >= Progression.PRICE[card.ride]
				card.button.Text = if afford then `BUY {need}` else need or "RIDE"
				card.button.BackgroundColor3 = if afford then KINDS.medical.ink else BLACK
				strip(card, need ~= nil)
				local c = KINDS.ride
				card.gradient.Color = shading(if need and not afford then c.color:Lerp(GREY, 0.65) else c.color, c.ink)
				continue
			end
			local w, i = card.w, card.i
			-- an ability: the one held; a weapon: in hand (an ability in hand holds the fists, not them)
			local held = api.held and api.held()
			local equipped = if i > api.attackFrom then held ~= nil and held == api.attacks[i - api.attackFrom] else api.get() == i and not held
			local lock = api.locked and api.locked(i) -- weapon progression: what it still needs
			local price = lock and i <= #weapons and Progression.PRICE[w.id]
			local afford = price and not Release.waits(w.id) and (player:GetAttribute(Progression.CASH) or 0) >= price
			card.button.Text = afford and `BUY {lock}` or lock or equipped and "EQUIPPED!" or "EQUIP" -- out of reach: just what it takes (80$)
			card.button.BackgroundColor3 = if afford then KINDS.medical.ink elseif equipped then WHITE else BLACK
			card.button.TextColor3 = if equipped and not lock then BLACK else WHITE
			card.glyphs.Enabled = card.button.TextColor3 == WHITE -- black on white needs no outline
			strip(card, lock ~= nil and lock ~= false)
			-- locked out of reach: the panel fades toward grey; equipped: a heavy frame
			local c = KINDS[card.kind]
			local dim = lock and not afford
			card.gradient.Color = shading(if dim then c.color:Lerp(GREY, 0.65) else c.color, c.ink)
			card.stroke.Thickness = if equipped then INK * 2.5 else INK
			if card.vp then card.vp.ImageColor3 = if dim then Color3.fromRGB(150, 150, 150) else WHITE end
		end
		-- deal the open bookmark's rows onto pages, ROWS a page; the leftovers get a short page
		table.clear(layout)
		local shown = {}
		for _, card in order do
			-- the medic kit lives under its own bookmark only, not in the all-weapons view
			if (kind == nil and card.tab ~= "medical" and card.tab ~= "ride") or card.tab == kind then table.insert(shown, card) end
		end
		local even = EVEN_TABS[kind] -- every card the same size
		local rows = rowsOf(shown, even)
		for first = 1, #rows, ROWS do
			local p, counts = { cards = {} }, {}
			for j = first, math.min(first + ROWS - 1, #rows) do
				table.insert(counts, #rows[j])
				table.move(rows[j], 1, #rows[j], #p.cards + 1, p.cards)
			end
			p.rects = pageRects(Random.new(seed + #layout * 7919), counts, even)
			table.insert(layout, p)
		end
		if not keepPage then spread = 0 end
		spread = math.clamp(spread, 0, math.max(0, math.ceil(#layout / 2) - 1))
		if not turning then
			showPage(pages[0], spread * 2)
			showPage(pages[1], spread * 2 + 1)
		end
		showTurners()
	end
	-- dir 1 forward, -1 back; opening: the cover on the right turns over onto the current spread
	local function turn(dir: number, opening: boolean?)
		if turning then return end
		local to = if opening then spread else spread + dir
		if not opening and (to < 0 or to * 2 >= #layout) then return end
		turning = true
		showTurners()
		Sfx.ui(if opening then Sfx.COMIC_BOOK_OPEN else Sfx.COMIC_PAGE_TURN, 0.6)
		local near, far = if dir > 0 then 1 else 0, if dir > 0 then 0 else 1 -- the page lifts on `near`, lands on `far`
		if opening then showPage(pages[0], -1) end -- the left page starts empty
		coverArt.Visible = opening == true
		local reveal = reveals[near]
		showPage(reveal.page, to * 2 + near)
		fall.Parent = reveal.page
		reveal.group.Visible, flapGroup.Visible = true, true
		local function at(v: number) -- 0: flat on `near`, 1: over on `far`
			local size = book.AbsoluteSize -- (all in book pixels; positions go out as scale, which UIScale leaves alone)
			local w, h = size.X / 2, size.Y
			local outward = if near == 1 then 1 else -1
			local foot = Vector2.new(w, h) -- the foot of the spine
			local corner = foot + Vector2.new(outward * w, 0)
			local angle, radius = math.pi * math.max(v, 0.001), w * (1 - 0.3 * math.sin(math.pi * v))
			local grab = foot + Vector2.new(outward * math.cos(angle), -math.sin(angle)) * radius
			local mid = (corner + grab) / 2
			local n = (corner - grab).Unit -- points into the part that has turned over
			local pageAt = Vector2.new(near * w, 0)
			fold(reveal.group, reveal.cut, Vector2.new(w, h), mid - pageAt, n)
			fold(flapGroup, flapCut, size * 2, mid + size / 2, -n)
			local centre = pageAt + Vector2.new(w, h) / 2
			centre -= 2 * (centre - mid):Dot(n) * n -- the page mirrored over the fold
			local x = Vector2.new(1, 0) - 2 * n.X * n
			flap.Position = UDim2.fromScale((centre.X + size.X / 2) / (size.X * 2), (centre.Y + size.Y / 2) / (size.Y * 2))
			flap.Rotation = math.deg(math.atan2(x.Y, x.X))
			local shadow = 40 * math.sin(math.pi * v)
			local s = mid + n * shadow / 2 - pageAt
			fall.Position = UDim2.fromScale(s.X / w, s.Y / h)
			fall.Size = UDim2.fromOffset(shadow, 4000)
			fall.Rotation = math.deg(math.atan2(n.Y, n.X))
		end
		at(0)
		local value = new("NumberValue", nil, { Value = 0 })
		value.Changed:Connect(at)
		local tween = TweenService:Create(value, TweenInfo.new(TURN_TIME, Enum.EasingStyle.Quad, Enum.EasingDirection.InOut), { Value = 1 })
		tween.Completed:Connect(function()
			value:Destroy()
			spread = to
			showPage(pages[near], to * 2 + near)
			showPage(pages[far], to * 2 + far) -- under the back, which fades off it
			coverArt.Visible, reveal.group.Visible = false, false
			local fade = TweenService:Create(flapGroup, TweenInfo.new(0.1), { GroupTransparency = 1 })
			fade.Completed:Connect(function()
				flapGroup.Visible, turning = false, false
				showTurners()
			end)
			fade:Play()
		end)
		tween:Play()
	end
	-- the close button: a red X on the book's top right corner, as round as the page-turn arrows
	local closeButton = letters(book, "X", {
		Name = "Close", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(1, 0), Size = UDim2.fromScale(0.065, 0.092),
		ZIndex = 55, BackgroundTransparency = 0, BackgroundColor3 = Color3.fromRGB(232, 70, 56), TextColor3 = WHITE,
	})
	new("UIAspectRatioConstraint", closeButton, { AspectRatio = 1 })
	new("UISizeConstraint", closeButton, { MinSize = Vector2.new(44, 44) })
	new("UICorner", closeButton, { CornerRadius = UDim.new(0.5, 0) })
	ink(closeButton, INK).LineJoinMode = Enum.LineJoinMode.Round
	new("UIPadding", closeButton, { PaddingTop = UDim.new(0.22, 0), PaddingBottom = UDim.new(0.16, 0) })
	closeButton:SetAttribute("Quiet", true) -- closing has its own sound
	turners[0].Activated:Connect(function() turn(-1) end)
	turners[1].Activated:Connect(function() turn(1) end)

	local isOpen = false
	local pop = TweenService:Create(popScale, TweenInfo.new(0), {})
	local function setOpen(on)
		if on and api.blocked() then return end
		if on then closeWheel() end
		if on and not isOpen then
			ReplicatedStorage.Remotes.Action:FireServer("opened", "Arsenal") -- the Menus funnel (server/Funnels)
			cover.Visible = true
			pop:Cancel()
			popScale.Scale = 0.85
			pop = TweenService:Create(popScale, TweenInfo.new(0.25, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 })
			pop:Play()
		elseif not on and isOpen then
			Sfx.ui(Sfx.COMIC_BOOK_CLOSE, 0.6)
			pop:Cancel()
			pop = TweenService:Create(popScale, TweenInfo.new(0.14, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Scale = 0.85 })
			pop.Completed:Connect(function(state)
				if state == Enum.PlaybackState.Completed then cover.Visible = false end
			end)
			pop:Play()
		end
		local opening = on and not isOpen
		isOpen = on
		gui:SetAttribute("WeaponPickerOpen", on)
		api.freeze(on)
		UIS.MouseIconEnabled = on
		if on then
			if opening then
				seed = math.random(1, 1e6)
				if tutorialCard and player:GetAttribute("TutorialStep") == "pick" then kind = tutorialCard.tab end -- the pistol's bookmark
				for _, t in tabs do t.show(true) end
			end
			refresh(true)
			if opening and tutorialCard and player:GetAttribute("TutorialStep") == "pick" then -- straight to the pistol's spread
				for n, p in layout do
					if table.find(p.cards, tutorialCard) then
						spread = (n - 1) // 2
						refresh(true)
						break
					end
				end
			end
			if opening then turn(1, true) end -- the cover turns over to the left
		end
	end
	-- cards: the weapons cheapest first (free ones first, the group's Frostgun and what only a pass opens last), then the abilities
	local entries = {}
	for i, w in weapons do
		local price = Progression.PRICE[w.id] or (if Progression.GROUP[w.id] or Shop.PASS_ONLY[w.id] then math.huge else 0)
		table.insert(entries, { i = i, w = w, price = price })
	end
	table.sort(entries, function(a, b)
		return if a.price ~= b.price then a.price < b.price else a.i < b.i
	end)
	-- the abilities: a card each (locked by the ANIME ATTACKS pass), an orb in its colour for an icon
	for k, a in api.attacks or {} do
		table.insert(entries, { i = api.attackFrom + k, orb = a.color, w = { id = a.id, name = a.name, tag = "ability" } })
	end
	for _, r in RIDES do
		table.insert(entries, { i = "ride:" .. r.id, ride = r.id, ahead = r.ahead, w = { id = r.id, name = r.name, tag = "ride" } })
	end
	for _, e in entries do
		local i, w = e.i, e.w
		local c = KINDS[if e.ride then "ride" else kindOf(w)]
		local frame = new("Frame", pages[0], {
			Name = w.id, BorderSizePixel = 0, ZIndex = 43, Visible = false, AnchorPoint = Vector2.new(0.5, 0.5),
		})
		local gradient = shade(frame, c.color, c.ink)
		halftone(frame, c.ink, 44)
		local stroke = ink(frame, INK)
		local turnIcon, vp -- the icon's turntable (none for abilities)
		-- square, between the caption and the button: the model fits the panel's narrow side, not only its height
		local holder = new("Frame", frame, {
			AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromScale(0.9, 0.56), Position = UDim2.fromScale(0.5, 0.5),
			BackgroundTransparency = 1, ZIndex = 45,
		})
		new("UIAspectRatioConstraint", holder, { AspectRatio = 1 })
		if e.orb then -- an ability: an orb in its colour
			local orb = new("Frame", holder, {
				AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromScale(0.55, 0.55), BackgroundColor3 = e.orb, ZIndex = 45,
			})
			new("UICorner", orb, { CornerRadius = UDim.new(0.5, 0) })
			ink(orb, INK).LineJoinMode = Enum.LineJoinMode.Round -- (a mitred one ignores the corner)
		elseif e.ride then -- the vehicle's still copy (ReplicatedStorage.ToolboxPreviews, built by the server)
			local view = new("ViewportFrame", holder, {
				BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), ZIndex = 45,
				Ambient = Color3.fromRGB(170, 170, 180), LightDirection = Vector3.new(-1, -1.5, -0.6),
			})
			task.spawn(function()
				local previews = ReplicatedStorage:WaitForChild("ToolboxPreviews", 30)
				local source = previews and previews:WaitForChild(e.ride, 10)
				if not source then return end
				local model = source:Clone()
				model.Parent = view
				local cf, size = model:GetBoundingBox()
				local camera = new("Camera", view, { FieldOfView = 30 })
				local distance = math.max(size.X, size.Y, size.Z) * 1.15 / 2 / math.tan(math.rad(15))
				camera.CFrame = CFrame.lookAt(cf.Position + Vector3.new(1, 0.45, -0.7).Unit * distance, cf.Position) -- three quarters, from the side
				view.CurrentCamera = camera
			end)
		else
			vp, turnIcon = icon(models[w.id] or fist, holder, w.id, ICON_ZOOM); vp.ZIndex = 45
		end
		-- the caption box: the weapon's name in a white strip, top left
		local name = letters(frame, w.name:upper(), {
			Size = UDim2.fromScale(0.78, 0.15), Position = UDim2.fromScale(0.05, 0.05), BackgroundTransparency = 0, BackgroundColor3 = WHITE,
			TextColor3 = BLACK, TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 46, Active = false,
		})
		name:FindFirstChildOfClass("UIStroke"):Destroy() -- black on white needs no glyph outline
		ink(name, 2)
		new("UIPadding", name, { PaddingLeft = UDim.new(0.04, 0), PaddingRight = UDim.new(0.04, 0), PaddingTop = UDim.new(0.16, 0), PaddingBottom = UDim.new(0.08, 0) })
		new("UITextSizeConstraint", name, { MaxTextSize = 22, MinTextSize = 8 })
		local equip = letters(frame, "EQUIP", {
			AnchorPoint = Vector2.new(0.5, 1), Size = UDim2.fromScale(0.8, 0.17), Position = UDim2.fromScale(0.5, 0.95),
			BackgroundTransparency = 0, BackgroundColor3 = BLACK, ZIndex = 46,
		})
		local glyphs = equip:FindFirstChildOfClass("UIStroke")
		ink(equip, 2).Color = WHITE
		new("UIPadding", equip, { PaddingTop = UDim.new(0.2, 0), PaddingBottom = UDim.new(0.1, 0), PaddingLeft = UDim.new(0.05, 0), PaddingRight = UDim.new(0.05, 0) })
		new("UITextSizeConstraint", equip, { MaxTextSize = 24 })
		-- the whole panel is the button; the strip only says what a click does (EQUIP, BUY 20$, or what it still takes)
		local hit = new("TextButton", frame, {
			Name = "Pick", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Text = "", AutoButtonColor = false, ZIndex = 48,
		})
		hit.Activated:Connect(function()
			if Release.waits(e.ride or (w and w.id) or "") then return end -- not out yet: no buying, no cash pack (shared/Release)
			if promptPass(w.id, kindOf(w) == "ability") then return end -- its pass is not owned
			if e.ride and Progression.missing(player, e.ride) then -- not theirs yet: buy it (short: the cash pack that covers it)
				local short = Progression.PRICE[e.ride] - (player:GetAttribute(Progression.CASH) or 0)
				local offer = Shop.offer(e.ride) -- its own pass or the VEHICLE PACK opens it at once
				if short > 0 and offer then
					MarketplaceService:PromptGamePassPurchase(player, Shop.item(offer).pass)
				elseif short > 0 then
					MarketplaceService:PromptProductPurchase(player, Shop.packFor(short).product)
				else
					ReplicatedStorage.Remotes.Action:FireServer("buy", e.ride) -- stays open: the card turns to RIDE (refresh)
				end
				return
			end
			if e.ride then -- on the ground a few studs ahead, nose away from you (as the Toolbox's aim spawn)
				local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
				if not root then return end
				local params = RaycastParams.new()
				params.FilterDescendantsInstances = { player.Character }
				local ahead = root.Position + root.CFrame.LookVector * Vector3.new(1, 0, 1) * (e.ahead or 8)
				local hitGround = workspace:Raycast(ahead + Vector3.new(0, 6, 0), Vector3.new(0, -30, 0), params)
				ReplicatedStorage.Remotes.Action:FireServer("spawn", if hitGround then hitGround.Position else ahead - Vector3.new(0, 3, 0), e.ride)
				setOpen(false)
				return
			end
			if i <= #weapons and api.locked(i) and Progression.PRICE[w.id] then
				api.buy(i) -- stays open: the card turns to EQUIP once it is theirs (refresh below)
				return
			end
			choose(i); setOpen(false)
		end)
		local id = e.ride or w.id
		local skipKey = (Shop.item(id) or Shop.VEHICLES[id]) and Shop.offer(id)
		local skip = skipKey and letters(frame, `SKIP R$ {Shop.item(skipKey).price}`, {
			AnchorPoint = Vector2.new(0.5, 1), Size = UDim2.fromScale(0.4, 0.17), Position = UDim2.fromScale(0.75, 0.95),
			BackgroundTransparency = 0, BackgroundColor3 = KINDS.premium.color, TextColor3 = BLACK, ZIndex = 49, Visible = false,
		})
		if skip then
			skip:FindFirstChildOfClass("UIStroke"):Destroy() -- black on gold needs no glyph outline
			ink(skip, 2)
			new("UIPadding", skip, { PaddingTop = UDim.new(0.2, 0), PaddingBottom = UDim.new(0.1, 0), PaddingLeft = UDim.new(0.05, 0), PaddingRight = UDim.new(0.05, 0) })
			new("UITextSizeConstraint", skip, { MaxTextSize = 24 })
			skip.Activated:Connect(function()
				MarketplaceService:PromptGamePassPurchase(player, Shop.item(skipKey).pass)
			end)
		end
		local card = { skip = skip, skipOff = false, i = i, kind = if e.ride then "ride" else kindOf(w), tab = if e.ride then "ride" else TAB_OF[kindOf(w)] or kindOf(w), ride = e.ride, glyphs = glyphs, frame = frame, button = equip, stroke = stroke, gradient = gradient, vp = vp, w = w, turn = turnIcon, hover = false, unhover = nil :: any, holder = nil :: Frame? }
		if skip then
			task.spawn(function() -- the real price, as set in Creator Hub; off sale: no SKIP
				local ok, info = pcall(MarketplaceService.GetProductInfo, MarketplaceService, Shop.item(skipKey).pass, Enum.InfoType.GamePass)
				if not (ok and info) then return end
				skip.Text = `SKIP R$ {info.PriceInRobux or Shop.item(skipKey).price}`
				if not info.IsForSale then
					card.skipOff = true
					strip(card, false)
				end
			end)
		end
		-- hover: the panel grows from its centre, drawn over its neighbours
		local grow = new("UIScale", frame, {})
		local function hover(on)
			card.hover = on
			frame.ZIndex = if on then 47 else 43
			TweenService:Create(grow, TweenInfo.new(0.18, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Scale = if on then 1.06 else 1 }):Play()
		end
		hit.MouseEnter:Connect(function() hover(true) end)
		hit.MouseLeave:Connect(function() hover(false) end)
		card.unhover = function() hover(false) end
		if w.id == "Handgun" then
			-- the tutorial's last step (server/Tutorial "pick": buy the pistol and take it): a red outline round
			-- its panel, slowly growing and shrinking, as the wheel's red ring did
			local ring = new("Frame", frame, {
				Name = "TutorialRing", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1, ZIndex = 49,
			})
			local line = ink(ring, 5)
			line.Color, line.BorderStrokePosition = Color3.fromRGB(235, 40, 40), Enum.BorderStrokePosition.Outer
			local pulse = new("UIScale", ring, { Scale = 0.98 })
			TweenService:Create(pulse, TweenInfo.new(0.9, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true), { Scale = 1.08 }):Play()
			local function show()
				ring.Visible = player:GetAttribute("TutorialStep") == "pick"
			end
			player:GetAttributeChangedSignal("TutorialStep"):Connect(show)
			show()
			tutorialCard = card
		end
		cards[i] = card
		table.insert(order, card)
	end
	-- The bookmarks: a tab per category (one with a panel) down the left page's outer edge, tucked under the
	-- page (drawn below it). A click deals that category from its first page; the open one goes a shade
	-- darker and slides further under, and a click on it again closes it: every category, as with none open.
	local y = 0.05
	for _, k in TABS do
		local has = false
		for _, card in order do has = has or card.tab == k end
		if not has then continue end
		local c = KINDS[k]
		local frame = new("Frame", book, {
			Name = "Tab_" .. k, Size = UDim2.fromScale(TAB_W, TAB_H), Position = UDim2.fromScale(-TAB_OUT, y), BorderSizePixel = 0, ZIndex = 40,
		})
		local gradient = shade(frame, c.color, c.ink)
		halftone(frame, c.ink, 41)
		new("UICorner", frame, { CornerRadius = UDim.new(0.18, 0) })
		ink(frame, INK).LineJoinMode = Enum.LineJoinMode.Round -- (a mitred one ignores the corner)
		local label = letters(frame, c.label, { Size = UDim2.fromScale(TAB_OUT / TAB_W, 1), ZIndex = 42, Rotation = -4 })
		new("UIPadding", label, { PaddingTop = UDim.new(0.3, 0), PaddingBottom = UDim.new(0.18, 0), PaddingLeft = UDim.new(0.1, 0), PaddingRight = UDim.new(0.06, 0) })
		new("UITextSizeConstraint", label, { MaxTextSize = 26 })
		local at = y
		local tab = { kind = k }
		function tab.show(now: boolean?)
			local open = kind == k
			gradient.Color = shading(if open then c.color:Lerp(BLACK, 0.22) else c.color, c.ink)
			local out = if open then TAB_OUT * 0.68 else TAB_OUT
			local to = UDim2.fromScale(-out, at)
			label.Size = UDim2.fromScale(out / TAB_W, 1) -- the label fits what still sticks out, never cut by the page
			if now then
				frame.Position = to
			else
				TweenService:Create(frame, TweenInfo.new(0.18, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Position = to }):Play()
			end
		end
		label.Activated:Connect(function()
			if turning or promptPass(k) then return end -- a pass's own bookmark: the pass first (PREMIUM's cards ask one each)
			kind = if kind == k then nil else k -- the open one again: closed, every category back
			Sfx.ui(Sfx.COMIC_PAGE_TURN, 0.4)
			for _, t in tabs do t.show() end
			refresh(false) -- its first spread
		end)
		tab.show(true)
		table.insert(tabs, tab)
		y += TAB_H + TAB_GAP
	end
	-- the tutorial's "pick" step: the whole screen dims to 70% but for a hole over the pistol's panel
	-- (four black bars round it, over the book; not Active, so taps still reach the panel and the backdrop)
	local spot = new("Frame", screen, { Name = "TutorialSpot", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 60, Visible = false })
	local bars = {}
	for k = 1, 4 do
		bars[k] = new("Frame", spot, { BackgroundColor3 = Color3.new(0, 0, 0), BackgroundTransparency = 0.3, BorderSizePixel = 0, ZIndex = 60 })
	end
	RunService.RenderStepped:Connect(function()
		local f = tutorialCard and tutorialCard.frame
		spot.Visible = cover.Visible and f ~= nil and player:GetAttribute("TutorialStep") == "pick"
		if not spot.Visible then return end
		local full = spot.AbsoluteSize
		local pad = math.max(f.AbsoluteSize.X, f.AbsoluteSize.Y) * 0.05 + 6 -- room for the pulsing red ring
		local a = f.AbsolutePosition - spot.AbsolutePosition - Vector2.new(pad, pad)
		local b = a + f.AbsoluteSize + Vector2.new(pad, pad) * 2
		if not f.Visible then a, b = full, full end -- turned away: just dim it all
		bars[1].Position, bars[1].Size = UDim2.new(), UDim2.fromOffset(full.X, a.Y) -- above
		bars[2].Position, bars[2].Size = UDim2.fromOffset(0, b.Y), UDim2.fromOffset(full.X, full.Y - b.Y) -- below
		bars[3].Position, bars[3].Size = UDim2.fromOffset(0, a.Y), UDim2.fromOffset(a.X, b.Y - a.Y) -- left
		bars[4].Position, bars[4].Size = UDim2.fromOffset(b.X, a.Y), UDim2.fromOffset(full.X - b.X, b.Y - a.Y) -- right
	end)
	player.AttributeChanged:Connect(function(attribute) -- cash in, a weapon or a pass bought
		if cover.Visible and (attribute == Progression.CASH or attribute == Progression.ATTRIBUTE.kills or attribute:sub(1, 3) == "Own" or attribute:sub(1, 4) == "Pass") then refresh(true) end
	end)
	if not Release.out() then
		task.delay(Release.left() + 0.5, function() -- the update's new things open (shared/Release)
			if cover.Visible then refresh(true) end
		end)
	end
	backdrop.Activated:Connect(function() setOpen(false) end)
	closeButton.Activated:Connect(function() setOpen(false) end)
	UIS.InputBegan:Connect(function(input, processed)
		if processed or UIS:GetFocusedTextBox() then return end
		if input.KeyCode == Enum.KeyCode.J then setOpen(not isOpen)
		elseif isOpen and input.KeyCode == Enum.KeyCode.Escape then setOpen(false)
		elseif isOpen and input.KeyCode == Enum.KeyCode.Right then turn(1)
		elseif isOpen and input.KeyCode == Enum.KeyCode.Left then turn(-1) end
	end)
	-- the wheel leafs through it: up a spread back, down the next (processed ignored: the book's frames take the wheel)
	UIS.InputChanged:Connect(function(input)
		if isOpen and input.UserInputType == Enum.UserInputType.MouseWheel and input.Position.Z ~= 0 then
			turn(if input.Position.Z > 0 then -1 else 1)
		end
	end)
	local SPIN, HOVER_SPIN = 0.35, 0.42 -- rad/s: a slow turntable, 20% faster under the mouse
	local elapsed = 0
	RunService.Heartbeat:Connect(function(dt)
		if cover.Visible then
			for _, card in cards do
				if card.turn and card.frame.Visible then card.turn(dt * (if card.hover then HOVER_SPIN else SPIN), true) end
			end
		end
		elapsed += dt
		if elapsed < 0.15 then return end
		elapsed = 0
		if isOpen and (api.blocked() or not gui.Enabled) then setOpen(false) end
	end)
	-- (on): open / close, (nil): toggle, (nil, true): only ask. Returns whether it is open.
	return function(on: boolean?, query: boolean?): boolean
		if not query then
			setOpen(if on == nil then not isOpen else on)
		end
		return isOpen
	end
end
return Arsenal
