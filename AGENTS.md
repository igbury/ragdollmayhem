# Ragdoll Mayhem project instructions

This is the Roblox Ragdoll Mayhem project, maintained as Luau files with Rojo.

## Required project skills

Use the project skills for every development, review, debugging, animation, art, or testing task in this repository. The shared skill directory is `.claude/skills/`; Codex must read these files directly even when they are not listed in its current skill catalog. Claude discovers the same directory natively.

Start each development task by reading `roblox-dev/SKILL.md` once. Then select all relevant specialists below and read their `SKILL.md` plus only the references needed for the task. Do not load all ten full packages on every turn.

| Task | Required skill directories under `.claude/skills/` |
| --- | --- |
| General Roblox development, Rojo, models, project conventions | `roblox-dev` |
| Ragdolls, constraints, impulses, network ownership | `roblox-physics` |
| Animator playback, priorities, markers, effect cleanup | `roblox-animation-vfx` |
| Authored R15/R6 attacks, locomotion, Blender preview/export | `roblox-animation` |
| Animation layering, modern joints, IK, rig inspection | `scenario-roblox-animation` |
| NPC behavior, hitboxes, combos, projectiles, knockback | `scenario-roblox-gameplay` |
| Hit effects, weapon slashes, explosions, particle textures | `roblox-vfx-animation` |
| Mesh/beam combat effects, pooling, camera impact | `roblox-mesh-vfx` |
| FPS, physics cost, memory, rendering, network performance | `roblox-performance` |
| Playtesting, regression, death/respawn, first-player experience | `roblox-playtesting` |

`scenario-roblox-expert` and `roblox-skills-setup` are supporting dependencies: read them when a selected specialist requires them or when setting up its tools.

For gameplay changes, also use `roblox-playtesting`. For changes to effects or ragdolls, also use `roblox-performance` to choose relevant checks; do not claim a performance improvement without measurements.

## Apply skills to this project

- User instructions and this project's requirements take precedence over third-party house defaults. Higher-priority platform and safety instructions always apply.
- Preserve the existing game architecture, camera, weapon selection and Rojo structure unless the task requires a change. Reuse existing modules before importing a second runtime for the same feature.
- Upstream examples, fixed polygon targets, visual styles, extra approval rituals, and operating-system paths are defaults, not project requirements. This project runs on Windows; adapt platform-specific commands.
- Use the available Roblox Studio MCP schemas. Scenario/PhotoCraft/Blender-specific tools are optional dependencies, not evidence that those tools are installed here. Never claim an unavailable check passed.
- Installed packages are development instructions and helper resources. Do not copy their demo games into `src/`, run downloaded setup/upload scripts, publish assets, or activate extra services merely because an upstream skill suggests it.
- Keep visual feedback on the client and validate gameplay outcomes on the server. Preserve cosmetic sway separately from the hit ray.
- Compile changed Luau, build with Rojo when relevant, and run focused Studio checks. Report actual results and any material limitations.

## Public build and dev build

- All work goes into `src/`. It runs only in Studio and, after a publish, for nxmv3 (`TESTER` in `src/WhichBuild.luau`): joining the public game sends them alone to a reserved server that runs `src/`. Everyone else gets `live/`, a frozen copy of the code (`src/WhichBuild.luau` picks; the place holds both). Publishing the place releases nothing from `src/` to them. Code there must therefore work outside Studio too (uploaded clips in `AnimIds`). Its saves are separate (`Dev_` keys, `server/Progress`). Check: `python tools/test_whichbuild.py`.
- Never edit `live/` by hand. `python tools/promote.py` (or `promote.py <commit>`) copies `src/` there. Run it only when the user asks to release the changes to the public; a commit, push or publish request is not that.
- Before a publish: `python tools/promote.py --check`.
- Timed release: until `RELEASE` in `src/WhichBuild.luau` (2026-12-04 16:00 Polish time) the public runs `old/` (the previous `live/`, guard `"Old"`, `SharedOld`); from then on `live/`, by itself. In Studio, `PublicBuild = true` plus a Workspace attribute `Clock` (unix seconds) picks either. After that date and a publish, `old/` and its `default.project.json` lines can go.
- A new `*.server.luau` / `*.client.luau` entry script needs the same guard line as the two `init` scripts. Server and client code reach `Shared` through `ReplicatedStorage.Shared` or `ReplicatedStorage:WaitForChild("Shared")`, the forms promote rewrites.
- Only code is frozen. Things in the place file itself (ArmyKit, sounds, parts in Workspace), uploaded asset versions and game settings are shared by both builds: add new ones beside the old ones, never replace what `live/` uses. Player data is shared too: keep saved formats readable by `live/`.
- To play the public build in Studio: `Workspace` attribute `PublicBuild = true` before Play; remove it afterwards.

## Installation provenance

Exact source revisions and file hashes are recorded in `tools/roblox-skills.lock.json`. Keep upstream licenses and notices with each installed package. Update skill packages deliberately rather than fetching their latest versions during ordinary game work.
