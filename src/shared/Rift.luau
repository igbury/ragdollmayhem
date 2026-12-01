-- The rift gun's rifts, the math both sides share (server/Rifts places them and carries dummies and loose
-- things; client/Rifts carries our own body). A rift's frame: LookVector out of the surface, UpVector its up.
local Rift = {}

Rift.SIZE = Vector3.new(4.4, 7.4, 0) -- the oval: width, height (studs)
Rift.COLORS = { A = Color3.fromRGB(28, 232, 255), B = Color3.fromRGB(179, 59, 255) } -- click, right click
Rift.MIN_OUT = 10 -- studs/s out of the exit at least: slower, a floor rift would swallow it straight back
Rift.AGAIN = 0.4 -- s before the same thing can go through again

local TURN = CFrame.Angles(0, math.pi, 0)

-- How far in front of the rift `p` is (studs along its normal), and whether it is over its oval.
function Rift.where(frame: CFrame, p: Vector3): (number, boolean)
	local l = frame:PointToObjectSpace(p)
	local x, y = l.X / (Rift.SIZE.X / 2), l.Y / (Rift.SIZE.Y / 2)
	return -l.Z, x * x + y * y <= 1
end

-- The move from one rift to the other: what goes into `from` comes out of `to`, turned half round about the
-- rift's up (in facing the surface, out facing away from it). Apply it to a CFrame, its rotation to a velocity.
function Rift.carry(from: CFrame, to: CFrame): CFrame
	return to * TURN * from:Inverse()
end

-- How fast something goes into the rift (studs/s against its normal). `walk`: a Humanoid's own push,
-- which a wall swallows (the body stands still against it while it walks in).
function Rift.into(frame: CFrame, velocity: Vector3, walk: Vector3?): number
	local n = frame.LookVector
	return math.max(-velocity:Dot(n), if walk then -walk:Dot(n) else -math.huge)
end

-- A velocity carried through, then at least MIN_OUT out of the exit.
function Rift.out(turn: CFrame, to: CFrame, velocity: Vector3): Vector3
	local v = turn * velocity
	local out = v:Dot(to.LookVector)
	return if out < Rift.MIN_OUT then v + to.LookVector * (Rift.MIN_OUT - out) else v
end

-- How far in front of the rift a thing goes in (a floor rift takes a standing body: its root is that high).
function Rift.reach(frame: CFrame): number
	return if frame.LookVector.Y > 0.7 then 3.4 else 2.2
end

return Rift
