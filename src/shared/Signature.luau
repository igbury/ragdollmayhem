--!strict
-- SIGNATURE moves: a weapon's own finishing attack, some seven seconds long. Knock a dummy out with that weapon (out cold or for
-- good: either is the game's KO), and now and then the KO is held back: the dummy lies there and a key (T, or the red button by
-- the thumb) offers the move. Taken, it ends in the KO; let go by, the KO comes after all. The offer, the place, the KO and the
-- rules are the server's (server/Signature), the film is the client's (client/Signature, and a folder of its own for each move).
-- The design is Agor's (vault card "Mini finisher - rękawice bokserskie", 2026-12-03; the chance at the KO: 2026-12-04). A new
-- weapon needs an entry in MOVES, its film and its data.
local Signature = {}

Signature.ONLY = 6 -- s before the KO in which no other weapon may have hit the dummy (kicks and bare fists may)
Signature.AFTER = 3 -- s after the weapon's last blow in which a fall or a wall that knocks it out is that blow's KO
Signature.CHANCE = 0.2 -- rolled once for each KO
Signature.ONCE = 10 -- s a dummy's KO stands (out cold, then finished off: one KO, as in client/HitFeel)
Signature.COOLDOWN = 30 -- s after an offer or a move before the next roll
Signature.OFFER = 5 -- s the key is up
Signature.RANGE = 30 -- studs the player may have gone from the dummy by then

-- player attributes (set by the server, read by the client)
Signature.OFFERED = "SignatureOffer" -- the weapon's id while the key is up
Signature.ACTIVE = "UltActive" -- the ult's own: while it is on, the game's HUD, keys, jump and field of view stand down (shared/HeavensArmory)
Signature.ALWAYS = "SignatureAlways" -- the admin panel's: no roll and no cooldown for this player

Signature.LOAD = 4 -- s the client may take over loading before the film starts
Signature.GRACE = 3 -- s after its end the server waits for "done"

-- `by`: the weapon ids whose blows count (Weapons: a gun's swing or a heavy has its own). The film's own seconds: at `lift` the
-- client says so and the server takes the body to where the film will have it at `drop` (shared/SignatureBodies), at `drop` it
-- lets it go, limp; `length` is the whole film. `player`: where they stand as it ends, in the film's space (studs; the dummy at
-- its middle, the player facing it from +Z).
export type Move = { name: string, by: { [string]: boolean }, lift: number, drop: number, length: number, player: Vector3 }
Signature.MOVES = {
	BoxingGloves = {
		name = "SIGNATURE", by = { BoxingGloves = true, BoxingHeavy = true },
		lift = 6.9, drop = 7.5, length = 8.2, player = Vector3.new(-0.1, 0, 2.1),
	},
} :: { [string]: Move }

return Signature
