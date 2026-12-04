--!strict
-- P in Studio: a clean frame for recording. Every ScreenGui, Roblox's own bars, proximity prompts, the first-person
-- hands and weapon and our own body go; speech bubbles and the world stay. P again brings it all back. The HUD and
-- the hands go by the player attribute CleanView (init.client: it sets both every frame). Studio only.
-- (P also straps a jetpack on a dummy you stand behind: client/Jetpack's prompt, hidden while this is on.)
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local StarterGui = game:GetService("StarterGui")
local PromptService = game:GetService("ProximityPromptService")
local UserInputService = game:GetService("UserInputService")

local CleanView = {}

local player = Players.LocalPlayer
local hidden = false
local guis: { [ScreenGui]: boolean } = {} -- [gui] = was it on
local core: { [Enum.CoreGuiType]: boolean } = {}
local prompts = 0

local function body(alpha: number)
	local char = player.Character
	if char then
		for _, x in char:GetDescendants() do
			if x:IsA("BasePart") then
				x.LocalTransparencyModifier = alpha
			end
		end
	end
end

local function set(on: boolean)
	hidden = on
	player:SetAttribute("CleanView", on or nil)
	if on then
		prompts = PromptService.MaxPromptsVisible
		PromptService.MaxPromptsVisible = 0
		for _, t in Enum.CoreGuiType:GetEnumItems() do
			if t ~= Enum.CoreGuiType.All then
				core[t] = StarterGui:GetCoreGuiEnabled(t)
			end
		end
		StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.All, false)
		pcall(StarterGui.SetCore, StarterGui, "TopbarEnabled", false)
		RunService:BindToRenderStep("CleanView", Enum.RenderPriority.Last.Value + 50, function()
			for _, g in player.PlayerGui:GetChildren() do -- other guis, the ones that turn up meanwhile too
				if g:IsA("ScreenGui") then
					if guis[g] == nil then
						guis[g] = g.Enabled
					end
					g.Enabled = false
				end
			end
			body(1)
		end)
	else
		RunService:UnbindFromRenderStep("CleanView")
		PromptService.MaxPromptsVisible = prompts
		for t, was in core do
			StarterGui:SetCoreGuiEnabled(t, was)
		end
		pcall(StarterGui.SetCore, StarterGui, "TopbarEnabled", true)
		for g, was in guis do
			if g.Parent then
				g.Enabled = was
			end
		end
		table.clear(guis)
		body(0) -- first person hides the body again by itself
	end
end

function CleanView.start()
	if not RunService:IsStudio() then
		return
	end
	UserInputService.InputBegan:Connect(function(input, processed)
		if not processed and input.KeyCode == Enum.KeyCode.P then
			set(not hidden)
		end
	end)
end

return CleanView
