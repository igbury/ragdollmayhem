--!strict
-- Driving on two tracks, for the tank (client/TankClient) and the mega dozer (client/MegaDozer): the driver's
-- client pulls the hull toward the speed and the turn rate asked for (the rollers under it only carry it), and
-- every client shows the belts' and the wheels' going.

local TrackDrive = {}

export type Tune = {
	accel: number, -- studs/s² speeding up
	brake: number, -- and slowing down
	turn: number, turnFast: number, -- rad/s, on the spot and at full speed
	turnAccel: number,
	turnSlows: number, -- share of its speed a full turn takes
	push: number, -- studs/s² at most the drive pulls the hull toward its wanted speed
	twist: number, -- rad/s² at most it pulls the turn rate
	slip: number, -- studs/s the wanted speed may run ahead of the real one (blocked: no wind-up)
	grip: number, -- per second: how fast a sideways slide dies out
	steady: number, -- per second: how fast rocking and rolling die out (it does not tip in turns)
	rays: { number }, -- studs along the hull
	ray: number, -- and down from its middle: ground there is under the tracks
}

-- One step of the drive, on the machine that owns the vehicle's physics.
function TrackDrive.start(model: Model, chassis: BasePart, seat: VehicleSeat, ray: RaycastParams, k: Tune): (number) -> ()
	local speedNow, spinNow = 0, 0 -- the drive's wanted forward speed and turn rate, ramped
	return function(dt: number)
		local cf = chassis.CFrame
		local grounded = false
		for _, z in if cf.UpVector.Y > 0.5 then k.rays else {} do
			grounded = grounded or workspace:Raycast(cf * Vector3.new(0, 0, z), -cf.UpVector * k.ray, ray) ~= nil
		end
		if not grounded then
			return
		end
		-- the wanted speed and turn ramp in, then the hull is pulled toward them with a bounded push each
		-- frame: enough to beat the rollers scrubbing sideways, never a shove through a wall (blocked,
		-- the wanted speed stays near the real one)
		local throttle, steer = seat.ThrottleFloat, seat.SteerFloat
		local v = chassis.AssemblyLinearVelocity
		local now = cf.LookVector:Dot(v)
		local maxS = model:GetAttribute("MaxSpeed") :: number
		local forward = throttle * (if throttle > 0 then maxS else model:GetAttribute("BackSpeed") :: number) * (1 - k.turnSlows * math.abs(steer))
		local rate = if math.abs(forward) > math.abs(speedNow) and forward * speedNow >= 0 then k.accel else k.brake
		speedNow += math.clamp(forward - speedNow, -rate * dt, rate * dt)
		speedNow = math.clamp(speedNow, now - k.slip, now + k.slip)
		v += cf.LookVector * math.clamp(speedNow - now, -k.push * dt, k.push * dt) - cf.RightVector * cf.RightVector:Dot(v) * math.min(1, k.grip * dt)
		chassis.AssemblyLinearVelocity = v
		local spin = -steer * (k.turn + (k.turnFast - k.turn) * math.min(math.abs(now) / maxS, 1)) -- + is a left turn
		local w = chassis.AssemblyAngularVelocity
		local wy = cf.UpVector:Dot(w)
		spinNow += math.clamp(spin - spinNow, -k.turnAccel * dt, k.turnAccel * dt)
		spinNow = math.clamp(spinNow, wy - 0.8, wy + 0.8)
		w += cf.UpVector * math.clamp(spinNow - wy, -k.twist * dt, k.twist * dt)
		w -= cf.LookVector * cf.LookVector:Dot(w) * math.min(1, k.steady * dt)
		w -= cf.RightVector * cf.RightVector:Dot(w) * math.min(1, k.steady * 0.5 * dt)
		chassis.AssemblyAngularVelocity = w
	end
end

-- The rollers roll free while we drive (the server's copy keeps them braked for when we leave).
function TrackDrive.free(model: Model)
	for _, d in model:GetDescendants() do
		if d:IsA("CylindricalConstraint") then
			d.MotorMaxTorque = 0
		end
	end
end

export type Belts = { roll: (number) -> (), rest: () -> () }

-- The belts and wheels of `model`: meshes `name`L0, L1 ... and R0 ... (Roblox cannot scroll a mesh's texture: each is
-- the belt `pitch` studs further on, shown in turn) and parts "Wheel" on "Spin" welds. `half`: middle to each belt.
function TrackDrive.belts(model: Model, name: string, phases: number, pitch: number, half: number): Belts
	local chassis = model:FindFirstChild("Chassis") :: BasePart
	local tracks: { [number]: { BasePart } } = { [-1] = {}, [1] = {} }
	local phase, scroll, gone = { [-1] = 0, [1] = 0 }, { [-1] = 0, [1] = 0 }, { [-1] = 0, [1] = 0 }
	local spins: { Weld } = {}
	for _, d in model:GetChildren() do
		if d.Name == "Wheel" then
			table.insert(spins, d:FindFirstChild("Spin") :: Weld)
		end
	end
	for k = 0, phases - 1 do
		table.insert(tracks[-1], model:FindFirstChild(name .. "L" .. k) :: BasePart)
		table.insert(tracks[1], model:FindFirstChild(name .. "R" .. k) :: BasePart)
	end
	local function show(side: number, at: number)
		if at ~= phase[side] then
			phase[side] = at
			for i, part in tracks[side] do
				part.Transparency = if i - 1 == at then 0 else 1
			end
		end
	end
	return {
		roll = function(dt: number)
			local cf = chassis.CFrame
			local forward = cf.LookVector:Dot(chassis.AssemblyLinearVelocity)
			local wy = cf.UpVector:Dot(chassis.AssemblyAngularVelocity)
			for side = -1, 1, 2 do
				local step = (forward + side * wy * half) * dt -- turning left, the left track is slower
				gone[side] += step
				scroll[side] += math.clamp(step / pitch, -0.9, 0.9) -- faster than that it would seem to run backward
				show(side, math.floor(scroll[side]) % phases)
			end
			for _, m in spins do
				local wheel = m.Part1 :: BasePart
				local side = wheel:GetAttribute("Side") :: number
				m.C0 = (m:GetAttribute("Base") :: CFrame) * CFrame.Angles(side * gone[side] / (wheel:GetAttribute("Radius") :: number), 0, 0) -- (the right ones are turned half round)
			end
		end,
		rest = function() -- the phase that comes off a wreck
			show(-1, 0)
			show(1, 0)
		end,
	}
end

return TrackDrive
