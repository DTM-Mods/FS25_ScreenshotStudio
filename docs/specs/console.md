# Console, loading and leaving (CON)
What the mod does when a save loads and when the player leaves it, the console commands it registers, the folder
switch and the studio camera it places for framed views.

## Loading
- **CON-001** When the map loads, the mod reads settings.xml (METHOD-030), registers the ModMux switches
  (QUIET-040) and the console commands, and logs "Loaded. Right Ctrl + 1 clean shot, 2 orbit, 3 UI shot, 4 light, 5
  burst, 6 every color. Method: <method, or "not found yet">", plus " (render crashed the game once: not used)" when
  render_png is marked as crashed.
- **CON-002** The console commands are ssShot, ssClear, ssView, ssOrbit, ssUi, ssBurst, ssColors, ssLight, ssGolden,
  ssTarget, ssList, ssSpot, ssMove, ssEnter, ssMenu, ssTab, ssType, ssClick, ssKeys, ssFolder, ssQuiet, ssRadius,
  ssProbe and ssMethod, each with a help text that names its arguments.
- **CON-003** ssTarget, ssList, ssEnter, ssMenu, ssTab, ssType, ssClick and ssKeys take everything after the command
  as one text (words joined with spaces).

## Leaving
- **CON-010** Leaving the game ends a running batch (as in SHOT-020), clears a render trial (METHOD-026), moves a
  moved machine back (MOVE-021), puts other mods' drawing back, removes the console commands, removes and deletes the
  studio camera, and forgets the light preset, the autorun, a pending camera switch and the target.
- **CON-011** Leaving the game also forgets an in-game menu page ssMenu is still opening and a page that didn't open
  (MENU), so nothing about them is logged or answered after leaving.

## ssFolder
- **CON-020** `ssFolder <name>` puts the next batches' pictures into that folder (the name made safe as in SHOT-003)
  and answers "Folder: modSettings/FS25_ScreenshotStudio/<name>"; `ssFolder` alone goes back to the automatic folder
  and answers "Folder: automatic (the mod of the vehicle or building)".

## The studio camera
- **CON-030** The mod's camera is created once, the first time a shot needs it, with a 40 degree field of view, near
  clip 0.15 and far clip 10,000, linked to the scene's root, with fast shadow updates when the game has them, and
  added to the game's camera manager; a camera is placed at its position looking at its target, up being up.
