# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Tower-defense game in Unity **6000.3.29f1** ("Cannons"). The player drags cannons onto a 5-column grid to shoot pirates advancing up the columns. Levels 1-500 progress via `PlayerPrefs`, with a password shortcut to jump to any level. Target platforms: PC Windows (mouse) and Android landscape (single-touch, auto-mapped to mouse by Unity — no touch-specific code needed).

There is no README; this file and the code are the source of truth.

## Working in this repo

This is a Unity project, not a CLI-buildable one — there is no `npm`/`make`/test-runner workflow. Builds, Play Mode testing, and asset (re)imports must be done from the Unity Editor by the user. When making script changes:
- Edit `.cs` files under `Assets/Scripts/` (and `Assets/Editor/` for editor tooling) directly.
- You cannot run or verify Play Mode behavior — describe what to test in-editor rather than claiming it works.
- `com.unity.test-framework` is a dependency but no test assemblies exist yet in `Assets/`.
- **Active Input Handling must stay `Input Manager (Old)` or `Both`.** All drag/drop uses `OnMouseDown/Drag/Up`, which breaks entirely under `New Input System` only.

### Editor menu commands (`Assets/Editor/`)
- `Levels > Generate Intro Level` (`LevelGenerator.cs`) — creates `Level_01.asset` in `Assets/Levels/`, inserts into `LevelDatabase` sorted by `levelNumber`. **Breaks the curated release order** — asks for confirmation.
- `Levels > Generate All Levels` (`LevelGeneratorMass.cs`) — bulk level generation. **Destructive**: overwrites Level_001..500 (losing all verified CannonsLevelGen fixes) and the curated `LevelDatabase` — asks for confirmation.
- `Levels > Import Generated Levels (JSON)` (`LevelImporter.cs`) — see "AI-generated levels pipeline" below.
- `Levels > Level Grid Editor` (`LevelGridEditor.cs`) — `EditorWindow` for browsing/editing any `Level` in `LevelDatabase` (release levels only; reserve levels aren't listed) as a visual 5-column grid (search by number/password, add/remove rounds and pirates per column, edit HP/tipo/password/isHard inline). Edits apply to the loaded asset immediately but only reach disk on "Guardar cambios" (`AssetDatabase.SaveAssets`) — no undo/discard button, revert via git if already saved.
- `Levels > Validate Release` (`ReleaseValidator.cs`) — checks the release (null refs, duplicate `levelNumber`, level data ranges, rounds without pirates) and ALL level assets (globally unique `levelNumber` and password). Runs automatically after an import; headless: `-executeMethod ReleaseValidator.RunHeadless` (exit 1 on errors).
- `Dev > Clear PlayerPrefs` (`DevTools.cs`) — resets save progress (`MaxLevel`, `MaxLevelId`) and the saved volume (`MasterVolume`).
- `Dev > Setup Pause Volume Panel` (`PauseOptionsSetup.cs`) — builds the pause menu's "Opciones" overlay in `Game` (master-volume slider + "Cerrar") and assigns `PauseUI.optionsPanel`. Idempotent (no-op if already assigned). Already run 2026-09-24; only needed again if the panel is deleted.
- `Dev > Verify Android` / `Dev > Setup Android` (`AndroidSetup.cs`) — checks/applies Android player settings.
- `Dev > Build WebGL` (`WebGLBuildScript.cs`) — see "WebGL build & deploy" below.
- `Dev > Optimize Web Size` (`WebSizeOptimizer.cs`, since 2026-09-30) — idempotent: crunch (WebGL+Android, max 2048) on every texture the build scenes use, mesh compression Medium on their models, splash off. Headless: `-executeMethod WebSizeOptimizer.RunHeadless`. Already run 2026-09-30. Why: WebGL was ~53 MB (CrazyGames max 50 MB, 20 MB for its mobile home; Poki aims ~8 MB). Also that day: music Vorbis quality 0.3 + mono (audio was 47% of the build), WebGL managed stripping Medium, unused Sentis package (`com.unity.ai.inference`) removed, Makaka welcome icons moved to an `Editor/Resources` folder, 3 UI sprites resized to multiples of 4 (DXT/crunch need it). Sprites must stay multiple-of-4 or they ship uncompressed.
- `Dev > Optimize Pirate Mesh` (`PirateMeshOptimizer.cs`, since 2026-12-02) — the pirate is ~120 px tall but had 79k triangles: writes reduced copies (10k, same bones/weights/UVs) to `Assets/Pirate/Mesh/PirateLite.asset` and points `Piratelvl1.prefab` at them; switched-off outfit pieces lose their mesh so they don't ship. `Pirate.FBX` is untouched (way back: revert the prefab). Budgets per piece in `Budget`; headless `-executeMethod PirateMeshOptimizer.RunHeadless`.
- `Dev > Setup CrazyGames SDK` (`PortalSetup.cs`) — after importing `UnityCrazySDK.unitypackage`: deletes its Demo folder, whitelists `alejandrozumbado.github.io` in `CrazyGamesSettings` (so SiteLock lets the same WebGL build run on GitHub Pages) and defines `CRAZYGAMES_SDK` for WebGL only. Headless: `-executeMethod PortalSetup.RunHeadless`. SDK 5.33.0 imported + setup run 2026-10-08 (`Assets/CrazySDK`, `Assets/Plugins/crazySDK.jslib`).
- `Dev > Build Windows` / `Dev > Build Android APK` (`PlatformBuilds.cs`) — output to `E:\Users\Alejandro\Opal\Builds\Cannons Windows\Cannons.exe` and `...\Cannons Android\Cannons.apk` (debug-signed: for testing, not Play Store). Every build runs `ReleaseValidator` first and refuses to build on level errors. Headless (no Editor open): `Unity.exe -batchmode -quit -projectPath <Cannons> -buildTarget Win64|Android|WebGL -executeMethod PlatformBuilds.BuildWindows|BuildAndroid|BuildWebGL` — exits 1 on failure. Run one at a time (the three chained ran the 16 GB machine out of memory).

## AI-generated levels pipeline (`GeneratedLevels/`)

A separate project (CannonsLevelGen) plays this game headless, learns which level shapes are winnable/fun, and pushes generated levels as JSON into `GeneratedLevels/incoming/` at the repo root (outside `Assets/` on purpose, so raw AI output never enters the asset database until reviewed — each drop lands as a reviewable git commit).

- `Levels > Import Generated Levels (JSON)` (`LevelImporter.cs`) parses each `*.json` in `GeneratedLevels/incoming/`, creates a `Level_###_generated.asset` in `Assets/Levels/`, then moves the source file to `GeneratedLevels/processed/` (gitignored). Drops reviewed and NOT imported go to `GeneratedLevels/rejected/` (tracked, with the reason in its README) — CannonsLevelGen's `level_registry` scans it so their number/password/shape are never reused. A level already in `LevelDatabase` (matched by `levelNumber`) is replaced in place; a new one is **not** added — it stays in the reserve pool until curation assigns it a position (see "Release curation" below). Import is a manual, explicit step — a human should eyeball each AI-generated level before it becomes part of the real game.
- **Number-clash guard** (since 2026-10-18): a JSON whose `levelNumber` already belongs to an asset with a *different* password is skipped with an error and left in `incoming/` (renumber it: `levelNumber` + file name). Why: the bot numbers from what's pushed, so uncommitted local levels collided (bot 601/602 vs local 601 `D8001`), and importing would have overwritten the user's level in its release position. Same password = intentional re-import, replaced as before.
- An `[InitializeOnLoad]` hook in the same file logs a `Debug.LogWarning` on every Editor load/recompile when `GeneratedLevels/incoming/` has pending files, since without it new drops were easy to forget entirely.
- JSON shape: `{ levelNumber, password, isHard, filas: [{ cuadros: [{ index, tipo, hp }] }] }` — mirrors `Level`/`Fila`/`Cuadro` directly (see "Level data model" above).

## Whole-campaign regulation (since 2026-09-24)

The curated-200 release below is being REPLACED: CannonsLevelGen's
`level_regulation.yml` reworks all 509 levels (repairs broken/empty ones,
restores late-level pressure, balances archetypes), pushes the edited assets
here, then rebuilds `LevelDatabase` with EVERY winnable level in arcs
(`curate_release --rebuild-all`). Allowed only because the game isn't
published yet — after release, positions must never move again (append-only,
as described below). Commits from it are `[bot] Regulate levels ...` /
`[bot] Regulated campaign ...`. Level 508 gets its asset created by the bot
(`Level_508_generated.asset` + script-written .meta).

## Release curation (since 2026-09-22)

**Since 2026-09-30:** the release is **500 levels** (45 arcs), rebuilt with a quality gate (`curate_release`): arc bodies/peaks must pass the pacing gate and have tension (manifest `tension` = audit `champion_max_position_reached` >= 1, i.e. a pirate got past the first row). Weak levels are only breathers; leftovers stay in reserve. `--rebuild-all` defaults to the largest multiple of 100 the pool fills (`--size N` to force). 80 short easy-but-tense levels (512-591) were generated for the start with `batch_generator --profile early`. Notes below about "200 levels" are history.

**Skill pass (since 2026-10-07):** `difficulty_score` is mostly content size, so difficulty is now also judged with a *naive player* (CannonsLevelGen `policy/baseline.py`, never moves a placed cannon). CannonsLevelGen `python -m verification.skill_pass` gives flagged release levels a goal (harden: peaks / late bodies over the naive-win cap per 100 positions; reshape: repetitive arcs; breather: short, easy, 2+ pirates per round, unique) and `apply_regulation --pass skill` writes them; positions don't move. First run rewrote 81 assets: naive body wins per 100 positions 73/49/26/18/19% (was 75/50/27/24/28), peaks won by the naive player 8 -> 1 (arc 1 tutorial), 0 near-duplicates, 0 repetitive arcs, pacing 499/500. `variety_report` (weekly) tracks `skill_curve`.

**Drag + extreme (since 2026-10-14):** *drag* = moving an already placed cannon (usually a merged one) to another column. `verification/drag.py` `needs_drag(level)` = the beam solver restricted to spawn actions can't win (on 10-14, 46/500 release levels needed it). *Extreme* = the champion loses, the solver wins (winnable only with precise play). The limits measured with the solver (a lone pirate spawning in round r can have up to 3r+3 HP; side pressure lowers that), the drag rule and a worked example (Level 601 `D8001`, the user's design: HP 8 in round 4, winnable only by dragging) are in `learning/game_rules.py`, so every LLM bot sees them. `skill_pass` adds goals `drag` (odd arcs >= 3 end in a drag peak; the share of bodies needing a drag rises per 100 positions 0/10/20/25/25%) and `extreme` (even arcs >= 6). Peaks alternate on purpose so the campaign stays varied. `daily_generator` makes 3 levels per run: variety + drag + extreme. Since 12-02: a candidate whose primary archetype holds >=40% of the newest 20 levels is retried (crescendo was 52%), variety slots reject levels that need a drag, and up to 2 extra variety levels are made while >=100k daily tokens remain (they go to reserve). An extreme candidate the LLM overshoots gets softened, then pushed back up locally. `variety_report` tracks `challenge_mix` (drag share, peak kinds). `strategy_learner` is paused again since 10-19 (cap 0 in `run_learning_cycle.py`), and the production token reserve is 75k. Since 10-15, `curate_release --rebuild-all` ranks by `rank_score` (difficulty percentile + bonus if the naive player loses + bonus if it needs a drag), not raw `difficulty_score`, and always includes `MUST_INCLUDE` levels (601). Run `skill_pass` after every rebuild: goals depend on positions. Since 10-19 it checkpoints every level (`--resume` continues a killed run with the same options), frees its shape caches per level (RAM grew until the OS killed it), and a full run drops older `unresolved_skill` records it didn't re-plan (`regulation_designer` had spent a day's calls on stale goals from the previous order).

`LevelDatabase.levels` holds **only the shipped release (200 levels), in curated difficulty order** — not all levels, not sorted by `levelNumber`. Order comes from CannonsLevelGen: `verification/curate_release.py` (picks from the manifest's `ready` pool, Candy-Crush-style arcs: breather → rising body → peak) writes `reports/release_order.json`; `verification/apply_release_order.py` rewrites the `levels:` list of `LevelDatabase.asset`.

- `levelNumber` is now only a stable internal ID (audit/manifest/importer key on it). The player sees the **position** (`LevelManager.CurrentLevelPosition` = index + 1).
- Level assets not in `LevelDatabase` are the **reserve pool** — still on disk, still audited weekly, playable only once curated into a release. Their passwords don't work in-game.
- Never re-sort `LevelDatabase` by `levelNumber`. New batches are only ever **appended** after the last position, so saved progress never points at a different level.

### Adding a batch of levels (e.g. +100)

Commands run in CannonsLevelGen (`E:\Users\Alejandro\Opal\CannonsLevelGen`); close the Unity Editor for the headless steps.
1. **Get levels** into `GeneratedLevels/incoming/`: `python -m production.batch_generator --count 100` — local and free (no LLM): procedural candidates, each verified by the champion policy/solver, reskins rejected, pacing/variety gate (`verification/pacing.py`: pressure must keep up with the player's growing cannon count, <=50% single-pirate rounds, <=12 rounds; archetype mix capped), unique passwords, difficulty skewed harder than the first release; ~15-25 min for 100. `--profile early` = short easy-but-tense levels for the campaign start (4-7 rounds, HP 1-2, some with one HP-4 pirate to teach merging, must threaten the player). The daily LLM bot also drops 1/day there. Hand-made levels: create the asset in `Assets/Levels/` with a unique `levelNumber`/password.
2. **Import**: Unity `Levels > Import Generated Levels (JSON)` (or headless `-executeMethod LevelImporter.ImportGeneratedLevels`). New levels become reserve assets; the validator runs automatically.
3. **Link**: `python -m verification.extend_release --count 100 --dry-run` to see the plan, then again without `--dry-run`. It refreshes the audit if needed (~10 min), appends the levels in difficulty arcs, rewrites `LevelDatabase.asset`, and runs the Unity validator. Fails explicitly if the ready pool can't fill the batch (`--allow-fewer` takes what's there).
4. **Play-test** the new positions, then commit both repos.

## Save & passwords (`LevelManager.cs`)

- Progress = highest unlocked level, saved as BOTH `PlayerPrefs["MaxLevel"]` (position index) and `PlayerPrefs["MaxLevelId"]` (its `levelNumber`), with `PlayerPrefs.Save()` right away (WebGL/Android can be killed without a quit event). Reading prefers the ID, falls back to the index clamped to `[0, Count]` — a save can never point outside the array.
- Index `== Count` = campaign complete: "Continuar" shows "Completado", `WinUI` shows `comingSoonText`. When a batch is appended, that same index becomes the first new level, so finished players continue straight into it.
- `WinUI` "Siguiente" = `PlayNext()` (level after the one just played), not the max — replaying an old level no longer jumps to the frontier.
- Passwords: `TryPassword` trims + upper-cases both sides, skips null entries, unlocks up to that level. Only release levels' passwords work.
- **Test levels** (since 2026-10-28): `Assets/Resources/TestLevels.asset` (a `LevelDatabase` instance) lists reserve levels playable ONLY by password, in any build, to test them without adding them to the release. They have no position (`CurrentLevelPosition` = 0, HUD shows `T<levelNumber>`), never save progress, have no "Next", and Retry reloads them (`LevelManager.IsTestLevel`). `ReleaseValidator` warns while the list isn't empty. Empty it before a portal release (Resources always ships). First use: 620 `G9923`.
- All saves go through `GameStorage` (`Assets/Scripts/Portal/`): PlayerPrefs, or CrazyGames' Data module when built with define `CRAZYGAMES_SDK` (keys listed there; `MigrateLocalProgress` copies old local progress once). Don't call PlayerPrefs directly in game code.

## Portal SDK & tutorial (since 2026-09-30)

- `PortalSdk` (`Assets/Scripts/Portal/`): `Init`, `GameplayStart/Stop` (level start/resume vs win/lose/pause), `HappyTime`. No-op unless `CRAZYGAMES_SDK` is defined (WebGL only, so PC/Android never touch the SDK: `CrazySDK.Init` throws outside WebGL/Editor). SDK imported 2026-10-08: one WebGL build serves both CrazyGames and GitHub Pages — SiteLock freezes the game on unknown domains, so `alejandrozumbado.github.io` is whitelisted (there `CrazySDK.IsAvailable` is false and everything stays local PlayerPrefs). On localhost/CrazyGames the SDK is active and loads its JS from sdk.crazygames.com. Any NEW host for the web build must be added to `whitelistedDomains` first or it freezes.
- `TutorialHints` (added by `GameManager.Start`, no scene objects) — **no text, ever** (user rule 2026-11-30: no banners, no arrows/diamond, no lose-screen tips). A yellow sphere (Hovl "Magic shield yellow", `JuiceAssets.tutorialHighlight`, scale/height tunable there) marks WHAT to grab; while the player holds a cannon (`GameManager.DraggedCannon`) the same sphere marks WHERE to drop it. Drag: position 1 until 2 cannons are placed — sphere on the barrel cannon, then on every empty slot. Merge: first level with an HP>=4 pirate (while one with HP>=3 is alive and a cannon is placed) — sphere on the barrel cannon, then on the occupied slots; remembered in `TutMergeSeen` once the player merges.
- `IntroVideo` (since 2026-10-01, `Assets/Scripts/IntroVideo.cs`): Drixwave brand intro (`Assets/StreamingAssets/Intro/drixwave_intro.mp4`, 1280x720 H.264 baseline (Unity warns on main/B-frames for native playback) + AAC 96k, 8.5 s, 3.7 MB — re-encoded with ffmpeg crf 26 from the 7.3 MB master `drixwave_intro_piratas_v4.mp4`, kept untracked at the repo root) played full-screen once per launch over `Menu` (self-created via `RuntimeInitializeOnLoadMethod`, no scene objects). Played by URL from StreamingAssets (only mode WebGL supports; keeps it out of the web's initial download). Skippable by click/tap/key; auto-skips on error or if not prepared in 6 s. Muted on WebGL (browser autoplay blocks sound). The Unity splash is off (`m_ShowUnitySplashScreen: 0`, allowed on Unity 6 Personal).
- **Music is not in the build** (since 2026-10-01): `AudioManager` loads tracks on demand from `Assets/StreamingAssets/Music/<track>.mp3` through `MusicLibrary` (static cache, max 4 clips in memory, warns and stays silent on failure). Why: music was ~47% of the WebGL initial download. Tracks are mono 64 kbps mp3 re-encoded from `Assets/Pirate Music Album - 050418/mp3 - 320kbps/` (menu=4 Through The Storm, normal=1 To The Sea, normal_final=6 Dark Sea, hard=10 Great Sails, hard_final=8 Monster Fight, win=9 Heroic Adventure, lose=7 Finding Path). To change a track: re-encode into that folder with the same name. Don't assign AudioClips to `AudioManager` again — any clip referenced by a scene goes back into the download.

## Localization EN/ES (since 2026-10-20)

CrazyGames requires English; the game ships English + Spanish (`Assets/Scripts/Localization/`).
- `Loc`: one string table (key -> en, es). First language = system/browser language (Spanish -> ES, anything else -> EN); the player's choice is saved in `GameStorage` key `Language` (0 auto, 1 EN, 2 ES). `MainMenu.OnPortalReady` calls `Loc.Reload()` because with the portal the choice lives in the player's account.
- Code-set texts use `Loc.T(key)` / `Loc.Format(key, args)`. Never hardcode a visible string.
- Fixed scene/prefab texts are NOT edited in the scenes: `SceneTextLocalizer` (runtime, on every scene load) finds each `TMP_Text` whose content matches a table entry (either language, or `SceneAliases`) and adds a `LocalizedText`. A new scene text only needs its table entry.
- `LanguageToggle` builds its own button (top-right) in `Menu`.
- `Dev > Audit UI Texts` (`UiTextAudit.cs`, headless `-executeMethod UiTextAudit.RunHeadless`) writes `Logs/ui_texts.txt`: every TMP/legacy text and button of the build scenes (incl. inactive) plus where `WinUI`/`MainMenu`/`LvlDisplay` fields point. It found that `WinUI.comingSoonText` is the Next button's own label and `MainMenu.passwordFeedback` is the input field's inner text; both are now handled in code (copy label outside the button / own feedback label under the input).
- The legacy `Settings` window in `Menu` (asset-pack demo: Gameplay/Video/Audio, Perma Death...) is inactive and unreachable — not translated on purpose.

## Game feel & navigation (since 2026-10-20)

All built by code (no scene edits), same pattern as `TutorialHints`/`LanguageToggle`; shared UI helpers in `Assets/Scripts/UI/UiFactory.cs`.
- **Pirate theme** (since 2026-10-21, `UiTheme`): code-built UI uses the same wooden plank (`Assets/UI/BGBtn.png`, 9-slice borders set in its .meta; scene buttons use it as Simple so they're unaffected) and font (`Fonts/Pirates Pro`, static atlas — a new character outside it renders as a box) as the scene buttons, via `Resources/UiTheme.asset`. `UiFactory.CreateButton`/`CreateLabel` apply it by default; `UiTheme.ApplyPlank(image, tint)` for other images. Anything referenced from `Resources` always ships in every build, so keep the theme small.
- **SFX** (`Assets/Scripts/Audio/Sfx.cs`): `Sfx.Play(SfxId.Shoot|Hit|Death|Place|Merge|Click)`. Clips are **synthesized placeholders** (`SfxSynth`) until a real file is dropped in `Assets/Resources/Sfx/<id lowercase>` (e.g. `shoot.wav`) — no code change needed. Same id within 50 ms plays once (a 5-cannon volley = one boom). `UiClickSounds` hooks every `Button` on scene load (+ `UiClickSounds.Hook` for code-built buttons). Follows master volume.
- **Feedback**: `FloatingText.Spawn` (damage numbers "-N" on pirates, "xN" on merge; screen-space overlay), `PunchScale.Play` (merge pop).
- **Combat juice** (since 2026-11-30, `Assets/Scripts/Juice/`): `CombatJuice.Hit/Kill/Merge/Lose/Celebrate` = particles + `CameraShake` + `Haptics` (Android only, short pulses via the Vibrator service; `GameStorage` key `Haptics`, no menu toggle yet). Effects come from the project's own packs, nothing generated: hit = Hovl "Stones hit", death = Hovl "Explosion" (both forced to non-looping), win = rain of the `PirateCoin` prefab (the cannon bullet, colliders/tag stripped) — bigger on peak (`isHard`) levels. References + scales live in `Resources/JuiceAssets.asset` (`Dev > Setup Juice Assets`, idempotent; headless `-executeMethod JuiceAssetsSetup.RunHeadless`). Purely visual: no rule or timing changes, so CannonsLevelGen's sim stays exact. `Haptics` keeps an unreachable `Handheld.Vibrate()` call on purpose: it's what makes Unity add the VIBRATE permission.
- **Kill streak**: 2+ pirates killed in the same volley (`GameManager.volleyKills`, reset each `GameFlow2`) shows "Double!/Triple!/Broadside!" (`game.streak.*`) with rising pitch.
- **Day/night by chapter** (since 2026-12-02, `Assets/Scripts/Atmosphere/`): `GameManager.Start` calls `AtmosphereDirector.Apply(level, position)` -> procedural skybox (runtime copy of `Resources/Atmosphere/SkyProcedural.mat`), sun color/intensity/rotation, Trilight ambient, fog. Chapter = `levelsPerChapter` (25) positions, presets cycle Amanecer/Mediodía/Tarde dorada/Atardecer/Noche de luna/Tormenta; arc peaks (`isHard`) use `peakPreset` (red battle sky). `Level.skybox`, if set, overrides only the sky. Data in `Resources/AtmosphereSet.asset` (`Dev > Setup Atmospheres`, idempotent: never overwrites existing chapters; headless `-executeMethod AtmosphereSetup.RunHeadless`). `Dev > Render Atmosphere Previews` (headless `AtmosphereSetup.RenderPreviewsHeadless`, needs GPU: no `-nographics`) writes one PNG per preset to `Logs/atmosphere/` without saving the scene. Fog must stay `m_FogStripping: 1` (custom, Exp2 kept) in GraphicsSettings: fog is turned on by code and automatic stripping removed it from builds. The camera background is the fog color (the visible sky strip at the horizon was yellow/olive); `Level.skybox` still shows. Only change `_SunSize`, never the `_SUNDISK_*` keyword (other variants may be stripped from the build). Purely visual: sim unchanged.
- **Scenarios by chapter** (since 2026-12-02, pilot): `ScenarioDirector.Apply(position)` (after the atmosphere in `GameManager.Start`) hides groups of the base decor (`MapaNivel (decor)/Decoracion/<Extras|Barcos|Arboles>`, found by name) and instantiates the chapter's decor prefab (`Assets/Scenarios/Scenario_<name>.prefab`, world coords, no parent, colliders stripped so it never steals cannon clicks). Same chapters as the atmosphere. Data in `Resources/ScenarioSet.asset` (`scenarios` + `chapterScenario` index per chapter; 0 = Playa = base decor). Layouts live in code in `Assets/Editor/ScenarioSetup.cs`, placed by SCREEN position (u,v projected to the ground plane y=0.85, sea 0.55; the island has no colliders) and facing the camera. `Dev > Setup Scenarios` never overwrites an existing prefab (hand tweaks kept); `Dev > Rebuild Scenario Prefabs` does. `Dev > Render Scenario Previews` -> `Logs/scenarios/`. Headless: `ScenarioSetup.RunHeadless|RebuildHeadless|RenderPreviewsHeadless`. Decor art: CatBorg "3D Pirates Lowpoly Pack" (`Assets/Scenes/CatBorg Studio/`, scale ~0.3 to match the PolyAngel palms) + PolyAngel. Never place decor over the grid (screen u 0.2-0.65 / v 0.25-0.65) or the spawn barrel. Puerto (fishing port) chapters 4-5 (positions 76-125), Mercado (market) chapters 6-7 (126-175), FabricaCanones (cannon foundry; no whole cannons as decor, they would look draggable) chapters 8-9 (176-225). Destileria (rum distillery: copper pot still, fermenting vats, cask rack, cask-loading wharf) chapters 10-11 (226-275). Taberna (open-air tavern: bar with taps and lanterns, spit-roast hearth, CatBorg umbrella tables, terrace with a lantern garland on the wharf, feast table, dice table) chapters 12-13 (276-325). FlotaEnemiga (the pirate fleet has landed: CatBorg ships with skull sails, command tent, signal tower with a lit brazier, arms rack, palisade, powder-keg wharf with sheerlegs, longboats, war table, anchor and drum) chapters 14-16 (326-400). Right side of the screen past u~0.80 (u~0.72 above v~0.3) is sea: only pieces marked `floats`. CatBorg `Banner_*` are roof signs: place them on top of a house.
  - **Quality bar (user, 2026-12-02): one scenario at a time, each a finished place** (real pack art or Blender models, no loose props, no primitives). Puerto, Mercado, FabricaCanones (foundry, 12-03), Destileria (12-05), Taberna (12-07) and FlotaEnemiga (12-12) are finished.
  - Finished scenarios use `placed` (world coordinates; y = `OnGround` rests on the real terrain) instead of screen positions. Custom models: Blender kit `ArtSource/lowpoly.py` + one script per scenario (`harbour/harbour.py`, `market/market.py`, `foundry/foundry.py`, `distillery/distillery.py`, `tavern/tavern.py`, `fleet/fleet.py` -> `Assets/Scenarios/Models/*.obj`; run command in its header). Shared pieces live in `lowpoly.py` (cask, shed_roof, plank_wall, plank_deck = shore wharf, `sheet` = two-sided cloth, `clinker_hull` = boat hull, `hanging_lantern`, `Model.mark()/transform_from()` to build a sub-piece at the origin and rotate it as a whole; it stamps vertices instead of using indices because a bevel makes Blender reuse vertex slots). One point light per `Glow*` object: each lantern that should light is its own Model (GlowA, GlowB...). They reuse the CatBorg 8x8 palette material, so they add no textures; a part named `Glow*` gets the lantern material + a warm point light (`GlowMolten*` = molten iron orange). Env `LOWPOLY_OUT` exports to another folder for tests.
  - Iterate: `-executeMethod ScenarioSetup.RebuildAndRenderHeadless -scenario Puerto` (rebuilds only that prefab, captures it in every atmosphere it gets + the peak).
  - `hideGroups` also takes one child (`Barcos/Ship(Red)02`): FlotaEnemiga hides the base ships but keeps `Break Ship`, the wreck the left palms grow on (without it they stand in the sea). `Placed.pirateSails` = CatBorg ship keeping only its skull sails, with a slower sway.
  - `clearings` = rectangles without palms (with `Arboles` hidden, the rest are replanted): Mercado uses it to put stalls behind the grid.
  - Rain: `AtmospherePreset.rain` + `AtmosphereSet.rainPrefab` (Tormenta chapters).
  - `ScenarioSet.commonDecor` = `Ocean.prefab`, instantiated in every chapter (the camera looks below the horizon: without it the background was empty).
  - The CatBorg palette texture must stay uncompressed on every platform: crunch mixed neighbouring cells and turned browns purple. `WebSizeOptimizer` skips textures <= 32 px for this. Run `Dev > Optimize Web Size` after adding a scenario (it also covers `Resources` and caps pirate/coin textures at 512).
- **No stars / per-level rating** (user decision 2026-11-30): with 500+ levels the goal is moving forward, not replaying won levels.
- **Tutorial "move"**: `TutorialHints` also teaches dragging a placed cannon, the first time a pirate is one advance from the front (`matriz.rows - 2`) in a column with an empty slot; sphere on the closest placed cannon, then on that empty slot. Seen flag `TutMoveSeen` set once the player moves a placed cannon (`GameManager.CannonMoves`).
- **Esc / Android back** = pause (`PauseHotkey`, added by `GameManager.Start`; closes Options first via `PauseUI.HandleBack`). In Menu it closes the level selector.
- **Win/Lose texts** (`EndScreenText`, reworked 2026-10-21): no title (the panel art already has its banner + level badge; a title overlapped both). Win = dark plate in the empty area under the buttons: caption "Password for level N" + next level's password large in gold (`LevelManager.NextLevelPassword`); lose = no text (tips removed 2026-11-30). Font copied from the panel's buttons.
- **Level selector** (`LevelSelectMenu`, Menu top-left "Levels"): 50 per page, unlocked up to `LevelManager.PlayableMaxIndex()`, the "Continue" level highlighted orange; waits for `PortalSdk.Ready`.

## WebGL build & deploy

WebGL is a third target (alongside PC/Android) used to publish quick playable builds, not part of the Build Profiles described above.

- `Dev > Build WebGL` (`WebGLBuildScript.cs`) builds straight into `E:\Users\Alejandro\Opal\Builds\Cannons`, a separate git clone of `alejandroZumbado/cannons-build` (GitHub Pages, served from that repo's main branch root). Forces `PlayerSettings.WebGL.decompressionFallback = true` — GitHub Pages never sends `Content-Encoding`, so a compressed build silently fails to load once hosted there even though it works locally. Also forces **Name Files As Hashes** and deletes the old `Build/` first (since 2026-10-01): with fixed names, a browser holding the previous build in cache (Pages caches 10 min) mixed old wasm + new data and crashed on start ("memory access out of bounds").
- `scripts/deploy-webgl.sh` publishes that build: offloads any `Build/` file over 95MB to a `cannons-build` GitHub Release (git's 100MB hard limit) and rewrites `index.html`'s asset URLs to point at the release download, then commits and pushes `cannons-build`. Run it after `Dev > Build WebGL`.
- Live at `https://alejandrozumbado.github.io/cannons-build/`.
- **Release gate** (since 2026-09-27): `deploy-webgl.sh` first runs CannonsLevelGen's `python -m verification.release_gate --no-live` — replays every release level (champion + solver), checks ids/passwords/ranges, and enforces growth in **batches of 100** appended after what's live. BLOCK (broken level, or moved positions once `GAME_PUBLISHED = True`) always stops the deploy; HOLD (e.g. 306 new levels, not a multiple of 100) stops it unless `ALLOW_HOLD=1`. After a successful push it records the live release (`--snapshot-deployed`). Run it without `--no-live` for a full check incl. the live site and bot workflows; report in `CannonsLevelGen/reports/release_gate/latest.md`.

## Scene flow

Build order: `Menu` (index 0) → `Game` (index 1). Both are the only real gameplay scenes under `Assets/Scenes/`; everything else under `Assets/` (DavePixel, Hovl Studio, Stylish Cannon Pack, PolyAngel, etc.) is third-party asset-pack demo content, not part of the game.

```
MainMenu → LevelManager.PlayCurrent() → Game
Game Win     → LevelManager.LevelCompleted() → WinUI.Show()
Game Lose    → GameOverUI.Show()
WinUI "Siguiente"    → LevelManager.PlayNext() (level after the one just won)
GameOverUI "Reiniciar" → LevelManager.ReloadCurrentLevel()
Any "Menu" button → LevelManager.LoadMenu()
```

`SceneLoader` (singleton, `DontDestroyOnLoad`) wraps scene transitions with a loading screen (`minDisplayTime = 1.2f`), used automatically by `LevelManager.LoadLevel`/`LoadMenu` when present; falls back to plain `SceneManager.LoadScene` otherwise.

`LevelManager` (singleton, `DontDestroyOnLoad`, lives in `MainMenu`) owns progression (storage details in "Save & passwords" above): `CurrentLevel` is the level about to be played, `TryPassword` jumps to any release level whose `Level.password` matches (case-insensitive), `LevelCompleted` advances the max only if the completed level *was* the max.

## Level data model (`Assets/Scripts/Terrain/Level.cs`)

`Level` is a `ScriptableObject` (`Assets/Levels/*.asset`, indexed by `LevelDatabase.asset` in curated release order — see "Release curation"). `Fila` and `Cuadro` are `[Serializable]` nested classes, not separate SOs:
- `Fila.cuadros: List<Cuadro>` — one wave/round.
- `Cuadro`: `index` (0-4, column: 0=right, 4=left), `tipo` (0=none, 1-3=normal pirate skin variants, 4=last-pirate-of-level skin, 5=reserved/unused), `hp` (1-10).

`GameManager` reads `_level = LevelManager.Instance?.CurrentLevel`; if `LevelManager` is absent (e.g. testing `Game` scene directly in-editor), `_level` stays null and no pirates spawn.

## Core gameplay loop (`GameManager.cs`)

Grid: `Matriz` is a 4-row × 5-column `GameObject[,]` built by walking child transforms of a scene hierarchy (`SetDimensions(4, 5)` in `GameManager.Start()`). Row 0 (nearest camera) holds the 5 cannon slots; rows 1-3 are pirate lanes. A central barrel outside the grid is where new cannons spawn each round.

Per-round flow:
1. **`GameFlow1`** (grab phase): `canDrag = true`; ensures a fresh cannon exists at the spawn barrel (`CannonCreator.SpawnCannon()`) if the previous spawn was placed into a slot.
2. Player drags the spawned cannon (or a previously placed one) onto a slot. Not moving the spawn cannon sacrifices that round's new cannon.
3. **`GameFlow2`** (shoot phase, triggered by a real placement/merge — see below): `canDrag = false`; every `CannonManagement` in `cannons` fires at the most-advanced pirate in its column; after a fixed 5s delay, `GameFlow1` and `nextRound` both fire.
4. **`nextRound`**: all pirates `Advance()` one row, then that round's wave (`Level.Fila`) spawns.

Win: `pirates.Count == 0 && round >= _level.filas.Count` (checked both when waves run out and when the last pirate dies). Lose: a pirate tries to advance past the front row (`PirateManager.Advance()` calls `GameManager.GameOver()`). Both `Win()`/`GameOver()` set a `_gameEnded` latch and show their UI panel after a 1.5s `Invoke` delay (workaround: the panel must stay active in the hierarchy so `Awake` doesn't disable it before the delayed `Show()` call needs it).

Music: `AudioManager.PlayNormalLvl()`/`PlayHardLvl()` at level start (`Level.isHard`); switches to `PlayFinalLvl(isHard)` the round the last wave spawns (`round == _level.filas.Count`); `PlayWinLvl()`/`PlayLoseLvl()` on end.

### Cannon drag/place/merge (`CannonManagement.cs` + `ReceiptCannon.cs`)

Single source of truth for placement is the mutual pointer pair `CannonManagement.currentSlot` ↔ `ReceiptCannon.cannon`. No `OnTriggerEnter/Exit` is used — the target slot is resolved only on drop, via `GameManager.FindSlotAt(Bounds)` comparing collider bounds against the 5 slots cached in `GameManager.slots` (`FindObjectsByType<ReceiptCannon>` at `Start()`).

- `ReceiptCannon.PlaceCannon(newCannon)` returns `true` only on a real change (place into an empty slot, move to a different slot, or merge) — `GameManager.GameFlow2()` (ending the turn) is called only then. Dropping a cannon back onto its own current slot is a no-op and does not consume a turn.
- **Merge**: dropping onto an occupied slot makes the dropped cannon absorb the resident's damage (`ShootUp`) and destroys the resident. Base damage is 1; each merge adds the absorbed cannon's damage.
- Visual states are mutually exclusive between two child GameObjects on the cannon prefab: `ShowIcon()` (small `createCannon` model, used while dragging or freshly spawned) vs. `PlaceInSlot()` (large `deployCannon` model, used once settled) vs. a live drag-time `UpdatePreview()` ghost of `deployCannon` over the hovered slot.
- **Collider gotcha**: any `OnMouse*`-driven object that can end up exactly coincident with a "zone" trigger collider (like a slot) can have its clicks swallowed by that collider. `ReceiptCannon.Awake()` disables its own `hitbox` for this reason (`.bounds` still works with the collider disabled, so slot-detection is unaffected) — check for this class of bug first if something stops responding to clicks.

### Pirates (`Assets/Scripts/Enemys/`)

`PirateSpawnManager.SpawnPirate(Cuadro)` instantiates at the column's back barrel (`Matriz.GetFirstElementOfColumn`). `PirateManager.Advance()` moves one barrel forward via `Matriz.GetObjectInFrontOf`, or calls `GameManager.GameOver()` if there's no further barrel ahead. `TakeDamage` reduces `hp`, updates a per-pirate HP sprite (`spritesHp[hp]`), and on death calls `GameManager.RemovePirate`, plays a death animation, and self-destructs after a 5s delay. Only the most-advanced pirate per column is targeted by cannon fire (enforced in `GameManager.GameFlow2` via `Matriz` lookups through `CannonManagement.Shoot`).

## Level design constraints

These aren't enforced in code — they're invariants a hand-authored or generated `Level` asset must satisfy to be winnable, given cannon base damage 1 and the fixed shoot timing above:

- A pirate spawned at the end of round N gets shot at in rounds N+1, N+2, N+3 — 3 shots max before it must reach the front. With damage 1, max beatable HP without a merge is **3**; HP 4+ requires a prior merge (damage 2+).
- **Blocking**: two pirates in the same column on consecutive rows (N and N+1) — the row-N pirate blocks shots meant for row N+1. If row N has HP `h`, row N+1 effectively only receives `4-h` shots.
- Merge budget: with `N` rows (rounds) in a level, at most `N - 5` merges are possible (1 round is needed per base column).
- Passwords: 1 uppercase letter + 4 digits (e.g. `B2341`); compared case-sensitively against the input after `.ToUpper()`.
- `isHard` (hard-level music only) = the **peak** of each curated arc, nothing else (since 2026-09-24; 45 in the 500-level release). Set automatically by CannonsLevelGen `verification/apply_release_order.py` from `release_order.json` roles — don't hand-edit it on release levels, it gets overwritten.

## Build configuration (PC + Android)

- Canvas Scaler on both `Menu` and `Game`: **Scale With Screen Size**, reference **1920×1080**, Match Width Or Height, **Match = 1**.
- Studio/brand: `companyName` **Drixwave**, Android package **`com.drixwave.cannons`**, version **1.0.0** (Android `bundleVersionCode` 1) — set 2026-09-23 before any public release. Don't change `companyName`/package after publishing: the package is permanent on Play Store, and `companyName` is part of where PlayerPrefs (the save) live, so changing it wipes players' progress. Drixwave is the user's studio name for Cannons only — don't apply it to other projects without asking.
- Android Player Settings: min API **25** in the project (`Dev > Setup Android` sets/checks 25 since 2026-09-24), target API **36** (since 2026-10-01; SDK platform 36 is installed with the Editor), **IL2CPP**, **ARM64**, landscape-left orientation.
- Google Play requires target API **36** for new apps since 2026-08-31 — `Dev > Verify/Setup Android` check/set 36.
- Distribution order decided 2026-10-01: CrazyGames first (WebGL, SDK via `PortalSetup`), Google Play in parallel (closed test 12 testers x 14 days), Steam only if Play retains.
- Two separate Build Profiles (Menu=0, Game=1 in both): one targeting Windows/Mac/Linux, one targeting Android.
- Distribution: `.apk` for direct testing, `.aab` + signed keystore for Play Store: `Dev > Build Android AAB (Play Store)` / `-executeMethod PlatformBuilds.BuildAndroidAab` → `...\Cannons Android\Cannons.aab`. Signing comes ONLY from env vars `CANNONS_KEYSTORE_PATH`, `CANNONS_KEYSTORE_PASS`, `CANNONS_KEY_ALIAS`, `CANNONS_KEY_PASS` (build refuses if any is missing; settings are restored afterwards so nothing lands in ProjectSettings). `*.keystore`/`*.jks` are gitignored — keep the keystore outside the repo and backed up (losing it = can't update the Play Store app). Bump `bundleVersionCode` on every upload.
