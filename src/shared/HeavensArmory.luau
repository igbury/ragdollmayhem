--!strict
-- HEAVEN'S ARMORY: the ult. A bar the player fills by hitting dummies and knocking them out; full, U (or
-- the ULT button) plays the sword-rain film on the dummy they aim at (else the nearest) and it ends in a
-- KO. The first use is free once per account, after that the HEAVEN'S ARMORY pass (shared/Shop) keeps
-- it. The film itself is client/HeavensArmory; the bar, the target, the KO and the rules are the
-- server's (server/HeavensArmory). The design is Agor's (vault card "Finisher - deszcz mieczy",
-- section "Przejście do gry", 2026-12-02).
local HeavensArmory = {}

HeavensArmory.NAME = "HEAVEN'S ARMORY"
HeavensArmory.PASS = "HeavensArmory" -- its shared/Shop PASSES key

-- the bar: FULL points. A knock-out gives KO, a hit HIT, at most one hit every HIT_GAP s (a minigun is
-- not 20 hits a second). Normal play, ~5 KOs and ~25 counted hits a minute, fills it in about 3 minutes.
HeavensArmory.FULL = 100
HeavensArmory.KO = 5
HeavensArmory.HIT = 0.5
HeavensArmory.HIT_GAP = 0.5

HeavensArmory.RANGE = 60 -- studs: the aimed dummy must be this close, and so must the nearest one

-- player attributes (set by the server, read by the client)
HeavensArmory.CHARGE = "UltCharge" -- 0..FULL
HeavensArmory.FREE_USED = "UltFreeUsed" -- true once the free first use is spent (saved, server/Progress)
HeavensArmory.ACTIVE = "UltActive" -- true while their film plays

-- the film: LENGTH s long; SKIP jumps to SKIP_TO (the hold before the colossus lands). The server ends
-- the ult on the client's "done", or GRACE s after the film should have ended, whichever comes first.
HeavensArmory.LENGTH = 40.8
HeavensArmory.SKIP_TO = 31.4
HeavensArmory.GRACE = 5

HeavensArmory.FIELD_FOR = 20 -- s the sword field stays where the dummy fell

return HeavensArmory
