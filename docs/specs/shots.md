# Batches of pictures (SHOT)
Every key and console command that takes pictures starts a batch: a queue of shots taken one after the other, in a
folder of their own, with the HUD hidden where it should be and the player's camera put back at the end. This area
covers the batch and the four kinds that aren't colors: clean shot, orbit, UI shot and burst.

## Starting a batch
- **SHOT-001** A batch doesn't start while another one runs (the log says "Still busy with the last batch") or in a
  multiplayer game (the log says "Single player only"); the console command then answers "Busy or not possible"
  (ssOrbit: "Orbit not possible (see log)", ssColors: "Not possible (see log)").
- **SHOT-002** The pictures go to `<user profile>/modSettings/FS25_ScreenshotStudio/<folder>/`; the batch creates
  `modSettings/`, the mod's folder and the picture folder.
- **SHOT-003** A folder name keeps letters, digits, `-` and `_`; every other character becomes `_`; an empty name
  becomes `misc`.
- **SHOT-004** The HUD is hidden for the batch unless it keeps the HUD (a UI shot, a burst with a render method), and
  shown again at the end only if it was visible when the batch started.
- **SHOT-005** The camera that was active when the batch started is active again at the end; a shot with a camera
  position moves the mod's own studio camera there and makes it the active camera.

## Each picture
- **SHOT-010** A picture's file is `<kind>_<YYYYMMDD_HHMMSS>_<NN>[_<tag>]<ext>`: the kind (clean, orbit, ui, burst,
  color), the time the batch started, its number in the batch with two digits, a color's tag (see COLOR-011) and the
  method's extension (see METHOD-001).
- **SHOT-011** Before a picture the batch waits for the view to settle: 0.8 s, or 2 s for the first picture of a batch
  with a camera position; a UI shot's first picture waits its countdown instead; a picture with a wait (a burst) waits
  until that much time has passed since the previous picture, at least 0 s.
- **SHOT-012** The next shot starts 150 ms after a picture was written.

## The end of a batch
- **SHOT-020** When the queue is empty the batch ends: other mods' drawing back (see QUIET-010), the copies deleted
  and the vehicle shown (see COLOR-031), camera and HUD back (SHOT-004, SHOT-005), the log says "<N> picture(s) in
  <the folder's path>" and lists each picture's path, and an in-game notification says "Screenshot Studio: <N>
  picture(s) in modSettings/FS25_ScreenshotStudio/<folder>".
- **SHOT-021** Every batch with at least one picture writes `_shots_<YYYYMMDD_HHMMSS>_<kind>.xml` into its folder:
  `shots#mod` (the mod of what was photographed, else the folder name), `shots#what` (its name, when known) and per
  picture in order `shots.shot(i)` with `#file` (the bare file name), `#kind`, `#hud` ("true" only for UI shots),
  `#light` (the light preset's id, "game" when none, see LIGHT-001) and `#color` (only for colors).
- **SHOT-022** A batch without pictures writes no shot list.

## Clean shot
- **SHOT-030** Right Ctrl + 1 and `ssShot` take one picture of kind clean of the current view, into the folder of what
  is photographed (see TGT-030); ssShot answers "Taking a clean shot".
- **SHOT-031** With an ssTarget you don't sit in, the clean shot is taken from the target's framed view (see
  TGT-040) with the studio camera.
- **SHOT-032** `ssShot auto` frames the machine you sit in with everything attached (or the target) with the studio
  camera, from ssView's angle (see FRAME-010), and answers "Taking a framed shot"; with nothing to frame the log says
  "ssShot auto: nothing to frame (sit in a vehicle or ssTarget something): your own view instead" and the current
  view is taken.

## Orbit
- **SHOT-040** Right Ctrl + 2 and `ssOrbit [count] [distance]` take one picture of kind orbit from each orbit position
  (see FRAME-030): 8 ring shots by default, or `count`; ssOrbit answers "Orbit started".
- **SHOT-041** The orbit's folder is ssFolder's (see CON-020), else the mod of what is orbited; the shot list's mod is
  that mod and its what the orbited name.
- **SHOT-042** The log says "Orbit around <what> (<mod>): <N> shots, radius <R> m", plus "; <K> left out, blocked
  by: <what>, ..." when positions were left out.
- **SHOT-043** With nothing to orbit (no vehicle, no target, no building near) an in-game notification says
  "Screenshot Studio: get in a vehicle or stand near a building", the log says "Orbit: no vehicle and no building
  within 150 m" and no batch starts.

## UI shot
- **SHOT-050** Right Ctrl + 3 and `ssUi [seconds]` take one picture of kind ui after 5 seconds, or `seconds`; the log
  says "UI shot in <N> s: open the menu now" and ssUi answers "UI shot coming, open the menu".
- **SHOT-051** A UI shot keeps the HUD and the menus on the picture, always saves the screen (see METHOD-004) and
  goes into ssFolder's folder, else the folder `ui`.
- **SHOT-052** The UI shot's countdown also runs from the game's GUI update, so it is taken while a menu pauses the
  mission.

## Burst
- **SHOT-060** Right Ctrl + 5 and `ssBurst [count] [seconds]` take `count` pictures of kind burst (20 by default, at
  least 1, whole numbers) of the current view, one every `seconds` (3 by default, at least 0.5), the first right
  away; ssBurst answers "Burst started".
- ~~**SHOT-061**~~ Retired in 0.2.2.9 (whole seconds showed 0.5 s as "one every 0 s"), replaced by SHOT-065.
- **SHOT-062** With a render method known the HUD stays up during a burst, for driving (the render leaves it out);
  with the screen method, or none known yet, it is hidden.
- **SHOT-063** Right Ctrl + 5 or `ssBurst` again stops the burst: no more pictures; waiting for the next picture it
  ends at once, else after the picture it is taking; ssBurst then answers "Burst stopped".
- **SHOT-064** With an ssTarget you don't sit in, every burst picture is taken from the target's framed view; else
  from the current view.
- **SHOT-065** Starting a burst shows the notification "Screenshot Studio: burst, <N> shots, one every <S> s. Right
  Ctrl + 5 again to stop.", with <S> rounded to a tenth of a second and no ".0" (3, 0.5, 1.4).