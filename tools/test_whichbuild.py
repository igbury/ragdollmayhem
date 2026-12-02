"""Runs src/WhichBuild.luau against a mock game: who gets which build, and where they are sent."""
import subprocess, tempfile
from pathlib import Path

MOCK = r'''
local function run(o)
	local log, attrs, gone = {}, { Build = o.build }, {}
	local joined
	local player = { UserId = o.user, Parent = true }
	function player:Kick() table.insert(log, "kick") end
	local script = {}
	function script:GetAttribute(n) return attrs[n] end
	function script:SetAttribute(n, v) attrs[n] = v end
	local function folder() return { FindFirstChild = function(_, n) return { Destroy = function() gone[n] = true end } end } end
	local tele = {
		ReserveServerAsync = function() table.insert(log, "reserve") return "code", "id" end,
		TeleportAsync = function(_, _, who, opt)
			assert(who[1] == player and opt.ReservedServerAccessCode == "code")
			table.insert(log, "teleport")
			if o.fail then o.fail = false error("no") end
			player.Parent = nil
		end,
	}
	local services = {
		Players = { PlayerAdded = { Connect = function(_, f) joined = f end }, GetPlayers = function() return {} end },
		ReplicatedStorage = folder(), StarterPlayer = { StarterPlayerScripts = folder() }, TeleportService = tele,
		RunService = { IsStudio = function() return o.studio end, IsClient = function() return o.client end,
			IsServer = function() return not o.client end, IsRunning = function() return true end },
	}
	local game = { PlaceId = 1, PrivateServerId = o.id or "", PrivateServerOwnerId = o.owner or 0,
		GetService = function(_, n) return services[n] end }
	local workspace = { GetAttribute = function() return o.public end }
	local Instance = { new = function() return { ReservedServerAccessCode = "" } end }
	local task = { spawn = function(f, ...) f(...) end, wait = function() end }
	local warn = function() end
	local which = (function()
@@SOURCE@@
	end)()
	if joined then joined(player) end
	return (if which("Dev") then "Dev" else "Live"), table.concat(log, ","), gone, which("Dev") ~= which("Live")
end
local T, P = 2342995728, 5
local function expect(o, build, log)
	local b, l, gone, one = run(o)
	assert(one and b == build and l == log, `got {b} [{l}], wanted {build} [{log}]`)
	if not o.client then
		local off = if build == "Dev" then "Live" else ""
		assert(gone["Shared" .. off] and gone["Client" .. off])
		local on = if build == "Dev" then "" else "Live"
		assert(not gone["Shared" .. on] and not gone["Client" .. on])
	end
end
expect({ user = P }, "Live", "")
expect({ user = T }, "Live", "reserve,teleport")
expect({ user = T, fail = true }, "Live", "reserve,teleport,teleport")
expect({ user = T, id = "r" }, "Dev", "")
expect({ user = P, id = "r" }, "Dev", "kick")
expect({ user = P, id = "v", owner = 9 }, "Live", "")
expect({ user = T, id = "v", owner = 9 }, "Live", "reserve,teleport")
expect({ user = P, studio = true }, "Dev", "")
expect({ user = P, studio = true, public = true }, "Live", "")
expect({ user = P, client = true, build = "Live" }, "Live", "")
expect({ user = T, client = true, build = "Dev" }, "Dev", "")
print("ok")
'''
source = (Path(__file__).resolve().parent.parent / "src/WhichBuild.luau").read_text("utf-8")
source = source.replace("--!strict\n", "", 1)
with tempfile.TemporaryDirectory() as d:
    f = Path(d) / "t.luau"
    f.write_text(MOCK.replace("@@SOURCE@@", source), "utf-8")
    subprocess.run(["luau", str(f)], check=True)
