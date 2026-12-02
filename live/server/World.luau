-- The host's world settings (shared/Settings: the first player on the server decides):
--  * GRAVITY: workspace gravity times the setting (it replicates, so clients fall the same way).
--  * the sky (Toolbox WEATHER tab): workspace "SkyClock" is the hour client/Disasters shows, the
--    TIME OF DAY pick, running on while DAY CYCLE is on; WEATHER CYCLE changes the host's Weather.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Settings = require(ReplicatedStorage.SharedLive.Settings)

local World = {}

local DAY = 600 -- seconds for a whole day with DAY CYCLE on
local WEATHER_EVERY = 150 -- seconds between changes with WEATHER CYCLE on
local NEXT_WEATHER = { "Clear", "Clear", "Rain", "Snow", "Fog" } -- clear skies come up twice as often

function World.start()
	local baseGravity = workspace.Gravity
	local picked, clock = nil, Settings.CLOCK.Golden
	local weatherLeft = WEATHER_EVERY
	task.spawn(function()
		while true do
			task.wait(1)
			local host = Settings.host()
			workspace.Gravity = baseGravity * Settings.get(host, "Gravity")
			local pick = Settings.get(host, "TimeOfDay")
			if pick ~= picked then -- a new pick (or host): the clock jumps there
				picked, clock = pick, Settings.CLOCK[pick] or clock
			elseif Settings.get(host, "DayCycle") then
				clock = (clock + 24 / DAY) % 24
			end
			workspace:SetAttribute("SkyClock", clock)
			if host and Settings.get(host, "WeatherCycle") then
				weatherLeft -= 1
				if weatherLeft <= 0 then
					weatherLeft = WEATHER_EVERY
					local now, nextOne = Settings.get(host, "Weather"), nil
					repeat
						nextOne = NEXT_WEATHER[math.random(#NEXT_WEATHER)]
					until nextOne ~= now
					host:SetAttribute("Weather", nextOne)
				end
			else
				weatherLeft = WEATHER_EVERY
			end
		end
	end)
end

return World
