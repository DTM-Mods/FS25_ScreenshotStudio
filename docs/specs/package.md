# Mod package (PKG)
What the mod zip holds and how its script hooks into the game when it loads, what the tools zip holds, and the
numbers the modDesc description and the README state, tied to the code so the docs can't drift from it.

## modDesc
- **PKG-001** modDesc.xml has the English and German title "DTM Screenshot Studio", the author "DTM Mods, Fennell",
  the icon `icon_screenshotStudio.png`, `multiplayer supported="false"`, the l10n prefix
  `translations/translation`, and loads the one script `scripts/ScreenshotStudio.lua`.
- **PKG-002** It declares the six actions SS_CLEAN_SHOT, SS_ORBIT, SS_UI_SHOT, SS_GOLDEN_HOUR, SS_BURST and SS_COLORS,
  bound by default (keyboard) to Right Ctrl + 1, 2, 3, 4, 5 and 6 in that order.
- **PKG-003** The English and the German l10n file have the same keys: `input_<action>` for each of the six actions
  and `ss_liveQuiet`, `ss_liveQuietDesc`, `ss_liveClear`, `ss_liveClearDesc`; no text is empty.
- **PKG-004** The English input texts name what each key does: clean shot, orbit, UI shot (5 s), light (golden hour,
  mist, midday, overcast, off), burst while working (on/off), every color.
- **PKG-005** The English and German descriptions state the script's numbers: pictures 1920x1080, the UI shot waits
  5 seconds, the burst takes a shot every 3 seconds for a minute, the pictures go to
  `modSettings/FS25_ScreenshotStudio/<mod name>/`, single player only.
- **PKG-006** The English and German descriptions list every console command the script registers, and no other.
- **PKG-007** Every file the mod loads is in the repo where modDesc.xml points: the script, the icon and the English
  and German l10n files.

## Hooks
- **PKG-010** Loading the script registers it as a mod event listener (loadMap, deleteMap, update, draw).
- **PKG-011** Loading the script appends to `PlayerInputComponent.registerGlobalPlayerActionEvents`: the game's own
  function still runs, then the six actions are registered with the mod's key functions (Right Ctrl + 1 clean shot,
  2 orbit, 3 UI shot, 4 next light, 5 burst, 6 every color), on key down only, with their text hidden from the help
  box; an action the game doesn't know is skipped.
- **PKG-012** Loading the script wraps `Gui.draw` (the menus can draw while other mods are muted, see QUIET-020) and
  appends to `Gui.update` (the batch, a pending menu page and the autorun go on while a menu pauses the mission, see
  SHOT-052, MENU-004, AUTO-030); the game's own functions still run with all their arguments.

## The tools zip
- **PKG-020** `tools/build_tools_zip.py [out_dir]` writes `ScreenshotStudio_Tools.zip` (default into `dist/`) with
  the git-tracked files of `tools/`, `tests/`, `.vscode/tasks.json`, `scripts/ScreenshotStudio.lua`, `modDesc.xml`,
  `README.md` and `LICENSE.txt`, all inside a folder `ScreenshotStudio_Tools/`, no `__pycache__`; it prints the
  path, the file count and the size.

## Numbers in the docs
- **PKG-030** The README's key table states the script's numbers: the orbit takes 12 shots, 8 in a ring and 4 low
  three-quarter views; the UI shot waits 5 seconds; golden hour 18:30, morning mist 07:15, midday 12:30, overcast
  13:00; the burst takes a shot every 3 seconds for a minute.
- **PKG-031** The README's text states the script's numbers: buildings within 150 m and vehicles within 40 m on
  foot, on foot 60 m from a target without a seat, the machine filling 85% of the picture, rays to 27 points, a
  trunk within 4.5 m, orbit steps of 15 or 30 degrees, at most 60 colors, places 40 to 320 m out, flat within 0.8 m
  plus 2% of the distance looked at (the half diagonal plus 8 m), nothing within 8 m, an autorun less than 20
  minutes old, its first step 10 seconds after the save runs, a new autorun looked for every 2 seconds, a waitgo of
  at most 600 seconds, and the crash guard's 10 seconds.
- **PKG-032** The README's console table states the defaults: ssView 35 degrees off the front and 12 up, ssOrbit 8
  ring shots, ssUi 5 seconds, ssBurst 20 shots every 3 seconds, ssGolden 18.5, ssRadius 18, ssList 150 m.
- **PKG-033** The README states the runner's START numbers: Enter after the log has been quiet for 12 seconds, again
  every 10 seconds, at most 8 times.
- **PKG-034** The README states how a building's flat test area is framed: a height of 0.45 times its longer side,
  between 4 and 18 m (FRAME-040).
- **PKG-035** `modhub/README.md` (the ModHub upload sheet) shows modDesc.xml's version in its Version row, digit by
  digit, and its English, German and French changelogs are for that version.
