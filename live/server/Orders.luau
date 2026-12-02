-- Orders a player gives a dummy from the command wheel (client/Orders): run, stay here, dance,
-- act dead, follow me / stop following, fight. A standing order (stay, dance, follow) keeps the
-- dummy busy instead of wandering (behave asks act()); a blow still comes first (d.target), and the
-- order carries on once the fight is over. The client shows "STOP FOLLOWING" from the Leader attribute.
local Players = game:GetService("Players")

local Orders = {}

local RANGE = 16 -- studs from the player's head the dummy must be within
local FOLLOW_GAP = 5 -- studs it keeps behind its leader
local FAKE_DEAD = 7 -- s it lies still
local DANCES = { -- Roblox's own R15 dances (the default Animate script's /e dance), playable in any game
	"rbxassetid://507771019", "rbxassetid://507776043", "rbxassetid://507777268",
}
local LINES = {
	run = { "Running!", "Gotta go fast!", "Bye!" },
	stay = { "I'm not moving.", "Right here, boss.", "Staying put." },
	dance = { "Watch this!", "Feel the beat!", "Dance break!" },
	dead = { "Shh... I'm dead.", "Bleh.", "Nobody saw that..." },
	follow = { "Right behind you!", "Lead the way!", "Coming!" },
	unfollow = { "Okay, I'll wait.", "Fine, bye.", "Going my own way." },
	fight = { "Let me at 'em!", "Who's first?!", "Hold my juice!" },
}

local env -- the server's helpers (start)
local danceAnims = {}
for i, id in DANCES do
	local animation = Instance.new("Animation")
	animation.Name = "OrderDance" .. i
	animation.AnimationId = id
	danceAnims[i] = animation
end

local function pick(list)
	return list[math.random(#list)]
end

local function stopDance(d)
	if d.danceTrack then
		d.danceTrack:Stop(0.3)
		d.danceTrack = nil
	end
end

-- Forget the standing order (a new order, death, its leader gone).
function Orders.clear(d)
	stopDance(d)
	d.order, d.leader, d.stayAt = nil, nil, nil
	d.model:SetAttribute("Leader", nil)
end

-- Every look (behave), before wandering: true while a standing order keeps it busy.
function Orders.act(d, root: BasePart, now: number): boolean
	local order = d.order
	if not order or now < (d.orderLook or 0) then
		return order ~= nil
	end
	d.orderLook = now + 0.4
	if order == "stay" then
		if ((root.Position - d.stayAt) * Vector3.new(1, 0, 1)).Magnitude > 2.5 then
			env.walkTo(d, d.stayAt) -- pushed off its spot: back to it
		end
	elseif order == "dance" then
		if not (d.danceTrack and d.danceTrack.IsPlaying) then -- a knock-down stops every track: start again
			env.walkStraight(d, root.Position)
			d.danceTrack = env.playTrack(d, danceAnims[math.random(#danceAnims)])
			d.danceTrack.Priority = Enum.AnimationPriority.Action
			d.danceTrack.Looped = true
			d.danceTrack:Play(0.3)
		end
	elseif order == "follow" then
		local leader = d.leader
		local hum = leader and leader.Parent and leader.Character and leader.Character:FindFirstChildOfClass("Humanoid")
		local other = hum and hum.Health > 0 and leader.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
		if not other then
			Orders.clear(d)
			return false
		end
		local to = (other.Position - root.Position) * Vector3.new(1, 0, 1)
		if to.Magnitude > FOLLOW_GAP + 1 then
			d.speed = env.pace(d) * (to.Magnitude > 25 and 1.7 or 1.2) -- far behind: it runs to catch up
			env.walkTo(d, other.Position - to.Unit * FOLLOW_GAP)
		else
			env.walkStraight(d, root.Position)
		end
	end
	return true
end

local function obeys(d): boolean
	return d.state == "Awake" and not d.zombie and not d.ring and not d.team and not d.riding and not d.heldBy
		and not d.model:GetAttribute("Ragdolled") and not d.model:GetAttribute("TutorialFor")
end

local function give(player: Player, d, order: string)
	local root = d.model:FindFirstChild("HumanoidRootPart") :: BasePart?
	local head = player.Character and player.Character:FindFirstChild("Head") :: BasePart?
	if not root or not head or not obeys(d) or (root.Position - head.Position).Magnitude > RANGE then
		return
	end
	if order == "follow" and d.leader == player then
		order = "unfollow"
	end
	Orders.clear(d)
	d.speed = env.pace(d)
	if d.target then -- a new order ends the fight it was in
		env.stopFighting(d)
	end
	env.say(d, pick(LINES[order]))
	if order == "run" then
		env.flee(d, head.Position, 40)
	elseif order == "stay" then
		d.order, d.stayAt = "stay", root.Position
		env.walkStraight(d, root.Position)
	elseif order == "dance" then
		d.order = "dance"
	elseif order == "dead" then
		d.fakeDeadUntil = os.clock() + FAKE_DEAD -- the dead face (express)
		env.knockDown(d, FAKE_DEAD, "Knocked down")
	elseif order == "follow" then
		d.order, d.leader = "follow", player
		d.model:SetAttribute("Leader", player.UserId)
	elseif order == "fight" then
		local foe = env.nearestDummy(d, root)
		if foe then
			d.target = foe
		else
			env.say(d, "Fight who? Nobody's here!")
		end
	end
	d.orderLook = 0
end

function Orders.start(deps)
	env = deps
	local remote = Instance.new("RemoteEvent")
	remote.Name = "Order"
	remote.Parent = deps.remotes
	remote.OnServerEvent:Connect(function(player, model, order)
		if typeof(model) ~= "Instance" or type(order) ~= "string" or not LINES[order] or order == "unfollow"
			or deps.rateLimited(player, 0.25, "order") then
			return
		end
		local d = deps.dummies[model]
		if d then
			give(player, d, order)
		end
	end)
	Players.PlayerRemoving:Connect(function(player)
		for _, d in deps.dummies do
			if d.leader == player then
				Orders.clear(d)
			end
		end
	end)
end

return Orders
