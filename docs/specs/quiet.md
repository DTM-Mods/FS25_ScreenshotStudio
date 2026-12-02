# Other mods' drawing (QUIET)
Hiding the HUD leaves what other mods draw themselves: Courseplay's bar, AutoDrive's labels and route lines, the
game's hint boxes. During a batch the engine's drawing functions draw nothing, for the game and every mod, and
everything is put back when the batch ends. With ModMux installed, the two console switches ssQuiet and ssClear are
also on its LIVE tab.

## Muted during a batch
- **QUIET-001** While a batch runs (not a UI shot, not a burst that keeps the HUD), renderText, renderOverlay,
  drawFilledRect, drawDebugLine, drawDebugPoint, drawDebugTriangle, drawDebugArrow, drawDebugAreaRectangle,
  renderText3D and renderTextAtWorldPosition draw nothing in the game's global table, also when the table only gets
  them through its metatable.
- **QUIET-002** The same functions are muted in every active mod's own environment that holds its own copy, and in
  the tables those environments look names up in (following `__index` tables up to 4 deep).
- **QUIET-003** AutoDrive's drawing manager (ADDrawingManager in an active mod's environment, in FS25_AutoDrive's, or
  global) gets no lines: its addLineTask, addArrowTask, addSmallSphereTask, addMarkerTask, addCrossTask and
  addSphereTask do nothing.
- **QUIET-004** The first time per game something is muted, the log says "Quiet: <N> drawing functions muted (<where>,
  <M> mod environments looked at), " followed by "AutoDrive lines hidden (<where>)" or "no AutoDrive found".

## Put back
- **QUIET-010** When the batch ends every muted function is the original again; a function that came from a
  metatable has its shadow removed, so the table looks it up as before.
- **QUIET-011** Every frame, when something is still muted but no batch runs (a batch that died half-way), everything
  is put back.

## UI shots
- **QUIET-020** During a UI shot everything is muted the same way except the photographed mod's own environment (the
  mod the folder is named after; AutoDrive's lines too when that is AutoDrive). While the game draws its menus
  (`Gui.draw`), the game's functions draw (the menu itself shows), while other mods' own copies and AutoDrive stay
  muted; after the menus they are muted again.
- **QUIET-021** When the game's menu drawing raises an error, the functions are muted again and the error goes on to
  the game.
- **QUIET-022** Outside a UI shot, `Gui.draw` runs the game's own drawing unchanged.

## Switching it off
- **QUIET-030** `ssQuiet off` leaves other mods' drawing in the pictures, `ssQuiet on` hides it again, `ssQuiet` alone
  switches; it answers "Other mods' drawing during shots: hidden" or "shown". Off, nothing is muted.

## ModMux
- **QUIET-040** With ModMux installed (`g_modMux.registerLiveSetting`), loading the map registers two switches on its
  LIVE tab: `screenshotStudio.quiet` (title `ss_liveQuiet`, description `ss_liveQuietDesc`) and
  `screenshotStudio.avoidObstacles` (`ss_liveClear`, `ss_liveClearDesc`), both of kind bool for this mod; they read
  and set the same values as ssQuiet and ssClear (FRAME-026). Without ModMux nothing is registered.
