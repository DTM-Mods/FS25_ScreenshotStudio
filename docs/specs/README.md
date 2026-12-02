# Specs

What DTM Screenshot Studio must do, as numbered requirements. The offline tests in `tests/` name the IDs they check;
`spec_coverage.py` lists the requirements no test covers (DTM-Mods/.github, `ci/README.md`, section "Specs"). Run the
tests with `python tests/run_all.py` and the check with `python ../.github/ci/spec_coverage.py --strict` from the
mod's folder; the CI build runs both (`spec-check: strict` in `.github/workflows/build.yml`).

The release has two zips: the mod (`FS25_ScreenshotStudio.zip`, the script `scripts/ScreenshotStudio.lua`) and the
tools (`ScreenshotStudio_Tools.zip`: the game runner, the picture tools, the step window and the shortcuts). Both
are specified here.

New work starts here: change the spec first, then the code and the tests. A requirement that is dropped is
struck through and stays (`~~**SHOT-012**~~ Retired in 1.2.0.0, replaced by SHOT-031.`); its number is never used
again.

| File | Area | IDs |
|------|------|-----|
| [package.md](package.md) | The mod package: modDesc.xml, keys, texts, the hooks the script sets, the tools zip, the numbers the docs state | `PKG-` |
| [shots.md](shots.md) | Batches of pictures: clean shot, orbit, UI shot, burst; file names, folders, HUD, camera, the shot lists | `SHOT-` |
| [method.md](method.md) | How a picture is taken: render or screen, finding the method, the crash guard, ssMethod, ssProbe, settings.xml | `METHOD-` |
| [targets.md](targets.md) | What is photographed: the vehicle group, on foot, ssTarget, ssList, ssEnter, the folder | `TGT-` |
| [framing.md](framing.md) | Framing: size boxes, the framed camera, obstacles and trees, ssView, ssClear, orbit positions, buildings | `FRAME-` |
| [colors.md](colors.md) | Every color: which option, the copies, what is hitched, hiding and showing the vehicle | `COLOR-` |
| [light.md](light.md) | Light presets: time, weather, morning mist, back to the old time | `LIGHT-` |
| [quiet.md](quiet.md) | Other mods' drawing muted during shots, menus let through, ssQuiet, the ModMux switches | `QUIET-` |
| [move.md](move.md) | ssMove and ssSpot: to an open, flat place with what is hitched, and back | `MOVE-` |
| [menus.md](menus.md) | ssMenu, ssTab, ssType, ssClick, ssKeys: opening and using menus for UI shots | `MENU-` |
| [autorun.md](autorun.md) | The autorun: steps from autorun.xml, run one after the other, waitgo, quit | `AUTO-` |
| [console.md](console.md) | Console commands, loading and leaving the game, ssFolder, the studio camera | `CON-` |
| [runner.md](runner.md) | The game runner (tools/fs25_run_game.py): checks, backup, autorun.xml, the log, START, keys, sessions | `RUN-` |
| [pictures.md](pictures.md) | The picture tool (tools/fs25_screenshots.py): studio, sheet, pick, add, modhub, renumber, caption, check, new | `PIC-` |
| [stepwindow.md](stepwindow.md) | The step window (tools/ss_prompt.py, ss_speak.ps1, ss_listen.ps1): progress, your turn, go files | `STEP-` |
| [shortcuts.md](shortcuts.md) | The shortcuts in tools/ (*.cmd) and the VS Code tasks | `CMD-` |

Tags at the end of a requirement: `[manual]` only checkable in the game (no test needed), `[todo]` planned, not built.

Written in American English, like everything the player reads (color, center, plow; cover crop, not `catch crop`):
the spec check reports British spellings and terms.
