--!strict
-- The time of vehicles, monsters, grenades and rockets: slow motion (server/SlowMo) slows them too when
-- whoever turned it on has SLOW EVERYTHING (the SlowAll setting) on. Workspace attributes: "SlowAll" = the
-- speed of their time (nil: real), "SlowAllAt" = since when (server time), "SlowAllLag" = how far behind
-- the server's clock theirs was then.
local RunService = game:GetService("RunService")

local SlowTime = {}

function SlowTime.all(): number
	return (workspace:GetAttribute("SlowAll") :: number?) or 1
end

-- their clock (server time, less what slow motion has put it behind), the same on every machine
function SlowTime.now(): number
	local t = workspace:GetServerTimeNow()
	local at = (workspace:GetAttribute("SlowAllAt") :: number?) or t
	return t - ((workspace:GetAttribute("SlowAllLag") :: number?) or 0) - (t - at) * (1 - SlowTime.all())
end

function SlowTime.wait(seconds: number)
	while seconds > 0 do
		seconds -= RunService.Heartbeat:Wait() * SlowTime.all()
	end
end

function SlowTime.delay(seconds: number, fn: () -> ())
	task.spawn(function()
		SlowTime.wait(seconds)
		fn()
	end)
end

-- a vehicle's bodies, one part of each: the chassis and whatever turns on it (wheels, fork)
function SlowTime.parts(car: Model): { BasePart }
	local list, seen = {}, {}
	local function add(p: Instance?)
		if p and p:IsA("BasePart") then
			local body = p.AssemblyRootPart or p
			if not seen[body] then
				seen[body] = true
				table.insert(list, p)
			end
		end
	end
	add(car.PrimaryPart)
	for _, c in car:GetDescendants() do
		if c:IsA("Constraint") and c.Attachment1 then
			add(c.Attachment1.Parent)
		end
	end
	return list
end

function SlowTime.speed(parts: { BasePart }, factor: number)
	for _, p in parts do
		if not p.Anchored and (p.AssemblyLinearVelocity.Magnitude > 0.05 or p.AssemblyAngularVelocity.Magnitude > 0.05) then
			p.AssemblyLinearVelocity *= factor
			p.AssemblyAngularVelocity *= factor
		end
	end
end

-- A driver's loop (Heartbeat, on the machine that owns the car): `fn` sees the car and the clock as if time
-- ran at 1, and what it leaves goes back slowed. The motors it sets it scales itself.
function SlowTime.drive(car: Model, fn: (number) -> ()): (number) -> ()
	local parts = SlowTime.parts(car)
	local was = SlowTime.all()
	return function(dt: number)
		local k = SlowTime.all()
		if k == 1 and was == 1 then
			fn(dt)
			return
		end
		SlowTime.speed(parts, 1 / was)
		was = k
		fn(dt * k)
		SlowTime.speed(parts, k)
	end
end

return SlowTime
