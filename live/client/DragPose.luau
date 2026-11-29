-- Holding a dummy by the collar in the right hand (F). Posed in Blender with IK on the player's own
-- rig and exported key by key (GrabAnimData):
-- "hold"   upper body only: the arm down at your side, the fist in its collar; the legs and the
--          left arm keep walking / sprinting.
-- "scrape" upper body only: leaning into it, the straight arm driving it down and back into the
--          ground beside you, juddering with the drag.
-- "punt"   the whole body: swung back, heaved up over your head and let go, front-kicked away as
--          it drops (the client times the release and the kick: PUNT_RELEASE, PUNT_KICK).
-- "smash"  upper body only, over the hold: the arm hauled back and the chest turned away, then
--          slammed forward into the wall (mv.startSmash: the hit at SMASH.HIT = 0.17 s). Keyed here
--          on top of the hold's first key, not in Blender.
-- ponytail: built in memory like AimPose (no upload), so they play in Studio only; upload them
-- before publishing.

local DATA = require(script.Parent:WaitForChild("GrabAnimData"))

local PARENT = {
	LowerTorso = "HumanoidRootPart", UpperTorso = "LowerTorso", Head = "UpperTorso",
	LeftUpperArm = "UpperTorso", LeftLowerArm = "LeftUpperArm", LeftHand = "LeftLowerArm",
	RightUpperArm = "UpperTorso", RightLowerArm = "RightUpperArm", RightHand = "RightLowerArm",
	LeftUpperLeg = "LowerTorso", LeftLowerLeg = "LeftUpperLeg", LeftFoot = "LeftLowerLeg",
	RightUpperLeg = "LowerTorso", RightLowerLeg = "RightUpperLeg", RightFoot = "RightLowerLeg",
}
local ORDER = {
	"HumanoidRootPart", "LowerTorso", "UpperTorso", "Head",
	"LeftUpperArm", "LeftLowerArm", "LeftHand", "RightUpperArm", "RightLowerArm", "RightHand",
	"LeftUpperLeg", "LeftLowerLeg", "LeftFoot", "RightUpperLeg", "RightLowerLeg", "RightFoot",
}

local A, r = CFrame.Angles, math.rad
local function smash()
	local base = DATA.hold.frames[1].pose
	local function key(t: number, torso: CFrame, arm: CFrame, elbow: CFrame)
		local function on(name: string, extra: CFrame): CFrame
			return extra * CFrame.new(table.unpack(base[name]))
		end
		return { t = t, pose = {
			UpperTorso = on("UpperTorso", torso), Head = on("Head", CFrame.identity),
			RightUpperArm = on("RightUpperArm", arm), RightLowerArm = on("RightLowerArm", elbow),
			RightHand = on("RightHand", CFrame.identity),
		} }
	end
	local still = CFrame.identity
	return {
		loop = false,
		priority = Enum.AnimationPriority.Action3,
		parts = DATA.hold.parts,
		frames = {
			key(0, still, still, still),
			key(0.09, A(r(6), r(-35), 0), A(r(-45), 0, r(35)), A(r(70), 0, 0)), -- wound up: turned away, elbow back
			key(0.17, A(r(-14), r(28), 0), A(r(55), 0, r(-5)), A(r(5), 0, 0)), -- slammed forward, arm straight
			key(0.26, A(r(-10), r(22), 0), A(r(45), 0, 0), A(r(10), 0, 0)),
			key(0.45, still, still, still),
		},
	}
end

return function(kind: string): KeyframeSequence
	local a = if kind == "smash" then smash() else DATA[kind]
	local sequence = Instance.new("KeyframeSequence")
	sequence.Name = "Drag_" .. kind
	sequence.Loop = a.loop
	sequence.Priority = a.priority or Enum.AnimationPriority.Action2
	local only = a.parts and {} or nil
	for _, name in a.parts or {} do
		only[name] = true
	end
	for _, f in a.frames do
		local frame = Instance.new("Keyframe")
		frame.Time = f.t
		local byName = {}
		for _, name in ORDER do
			local p = Instance.new("Pose")
			p.Name = name
			local c = f.pose[name]
			p.CFrame = if typeof(c) == "CFrame" then c elseif c then CFrame.new(table.unpack(c)) else CFrame.identity
			-- 0: only there to carry its children; what the pose leaves alone stays with the walk / run
			p.Weight = (c and (not only or only[name])) and 1 or 0
			-- CubicV2: the old Cubic reverses direction between the editor and the game
			p.EasingStyle = a.loop and Enum.PoseEasingStyle.Linear or Enum.PoseEasingStyle.CubicV2
			p.EasingDirection = Enum.PoseEasingDirection.InOut
			p.Parent = byName[PARENT[name]] or frame
			byName[name] = p
		end
		frame.Parent = sequence
	end
	return sequence
end
