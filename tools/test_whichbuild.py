"""Runs src/WhichBuild.luau against a mock game: who gets which build, and where they are sent."""
import subprocess, tempfile
from pathlib import Path

MOCK = r'''
local function run(o)
	local log, attrs, gone = {}, { Build = o.build }, {}
	local joined, later
	local everyone = {}
	local player = { UserId = o.user, Parent = true }
	function player:Kick() table.insert(log, "kick") end
	local script = {}
	function script:GetAttribute(n) return attrs[n] end
	function script:SetAttribute(n, v) attrs[n] = v end
	local function folder() return { FindFirstChild = function(_, n) return { Destroy = function() gone[n] = true end } end } end
	local tele = {
		ReserveServerAsync = function() table.insert(log, "reserve") return "code", "id" end,
		TeleportAsync = function(_, _, who, opt)
			assert(who[1] == player and (opt == nil or opt.ReservedServerAccessCode == "code"))
			table.insert(log, if opt then "teleport" else "move")
			if o.fail then o.fail = false error("no") end
			player.Parent = nil
		end,
	}
	local services = {
		Players = { PlayerAdded = { Connect = function(_, f) joined = f end }, GetPlayers = function() return everyone end },
		ReplicatedStorage = folder(), StarterPlayer = { StarterPlayerScripts = folder() }, TeleportService = tele,
		RunService = { IsStudio = function() return o.studio end, IsClient = function() return o.client end,
			IsServer = function() return not o.client end, IsRunning = function() return true end },
	}
	local game = { PlaceId = 1, PrivateServerId = o.id or "", PrivateServerOwnerId = o.owner or 0,
		GetService = function(_, n) return services[n] end }
	local workspace = { GetAttribute = function(_, n) return if n == "Clock" then o.clock else o.public end }
	local os = { time = function() return o.now or 0 end }
	local Instance = { new = function() return { ReservedServerAccessCode = "" } end }
	local task = { spawn = function(f, ...) f(...) end, wait = function() end,
		delay = function(t, f) assert(t > 0) later = f end }
	local warn = function() end
	local which = (function()
@@SOURCE@@
	end)()
	if joined then joined(player) end
	if later then -- RELEASE comes while they play
		everyone = { player }
		player.Parent = true
		table.insert(log, "release")
		later()
	end
	local on = {}
	for _, copy in { "Dev", "Live", "Old" } do
		if which(copy) then table.insert(on, copy) end
	end
	return on[1], table.concat(log, ","), gone, #on == 1
end
local T, P, R = 2342995728, 5, 1796396400
local function expect(o, build, log)
	local b, l, gone, one = run(o)
	assert(one and b == build and l == log, `got {b} [{l}], wanted {build} [{log}]`)
	if not o.client then
		for copy, suffix in { Dev = "", Live = "Live", Old = "Old" } do
			assert(gone["Shared" .. suffix] == gone["Client" .. suffix] and (copy == build) == not gone["Shared" .. suffix])
		end
	end
end
-- before RELEASE the public gets Old, and at RELEASE its players move on (or out, when the move fails)
expect({ user = P, now = R - 60 }, "Old", "release,move")
expect({ user = P, now = R - 60, fail = true }, "Old", "release,move,kick")
expect({ user = T, now = R - 60 }, "Old", "reserve,teleport,release,move")
expect({ user = P, now = R }, "Live", "")
expect({ user = T, now = R }, "Live", "reserve,teleport")
expect({ user = T, now = R, fail = true }, "Live", "reserve,teleport,teleport")
expect({ user = T, id = "r", now = R - 60 }, "Dev", "")
expect({ user = P, id = "r" }, "Dev", "kick")
expect({ user = P, id = "v", owner = 9, now = R }, "Live", "")
expect({ user = P, id = "v", owner = 9, now = R - 60 }, "Old", "release,move")
expect({ user = T, id = "v", owner = 9, now = R }, "Live", "reserve,teleport")
expect({ user = P, studio = true }, "Dev", "")
expect({ user = P, studio = true, public = true }, "Old", "")
expect({ user = P, studio = true, public = true, clock = R }, "Live", "")
expect({ user = P, studio = true, now = R + 1, public = true }, "Live", "")
expect({ user = P, client = true, build = "Live" }, "Live", "")
expect({ user = P, client = true, build = "Old" }, "Old", "")
expect({ user = T, client = true, build = "Dev" }, "Dev", "")
print("ok")
'''
source = (Path(__file__).resolve().parent.parent / "src/WhichBuild.luau").read_text("utf-8")
source = source.replace("--!strict\n", "", 1)
with tempfile.TemporaryDirectory() as d:
    f = Path(d) / "t.luau"
    f.write_text(MOCK.replace("@@SOURCE@@", source), "utf-8")
    subprocess.run(["luau", str(f)], check=True)
