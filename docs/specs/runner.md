# The game runner (RUN)
`tools/fs25_run_game.py` (and `tools/run-game.cmd`) starts Farming Simulator 25 with a savegame, has the mod take a
plan of pictures through the autorun (AUTO), and ends the game without saving. It never copies the mod into the mods
folder, and it keeps the savegame as it was.

## Savegames and versions
- **RUN-001** `saves` lists the savegame<N> folders of the game's documents folder that have a readable
  careerSavegame.xml, by number, with the save's name, map and date and whether FS25_ScreenshotStudio is in its mod
  list ("mod on"); then "installed FS25_ScreenshotStudio: <version or none>, repo: <version>". Without saves it says
  "No savegames in <folder>".
- **RUN-002** The installed version is read from `modDesc.xml` inside `mods/FS25_ScreenshotStudio.zip` without
  changing the zip; no zip: none. The repo's version is read from the repo's `modDesc.xml`.

## Plans and steps
- **RUN-010** The plans are smoke (the default), orbit, colors, lights, burst, building and menus; each starts with
  ssEnter and ends with quit, and has a text. `plans` prints each plan's name and text and its steps joined with
  " / ".
- **RUN-095** The usage text at the top of `fs25_run_game.py` (what `--help` shows) names every plan and the
  commands saves, run, plans and close.
- **RUN-011** `--steps` replaces the plan's steps with the given ones.
- **RUN-012** `--target <name>` puts `ssTarget <name>` (trimmed) first and drops any other ssTarget step.
- **RUN-013** `--move` puts ssMove right after the first ssEnter step (or first) and `ssMove back` before quit (or
  last), and drops ssMove steps that were there.
- **RUN-014** Each `--menu <name>` adds `ssMenu <name>`, `wait 2`, `ssUi 1`, `ssMenu close`, `wait 1` before quit;
  `--folder <name>` puts `ssFolder <name>` right after the first ssEnter step (or first).
- **RUN-015** quit is added at the end when it isn't the last step, unless `--keep-open` or `--stay`; with `--stay` a
  final quit is dropped.

## Checks
- **RUN-020** `run <save>` stops when the save doesn't exist ("No savegame<N> in <folder> (see: saves)").
- **RUN-021** It prints each problem with "! " and stops with "Stopped (--anyway to try regardless).": the game is
  running ("the game is running: close it first"); the zip isn't in the mods folder ("... install it first (this
  script never copies it there)"); the installed version isn't the repo's ("your mods folder has FS25_ScreenshotStudio
  <a>, the repo is <b>: install the new zip first"); the save doesn't have the mod switched on, unless `--with-mod
  FS25_ScreenshotStudio`. With `--anyway` it goes on.
- **RUN-022** It prints "savegame<N>: <name> (<map>), <K> steps:" and the numbered steps; `--dry-run` then prints "Dry
  run: nothing written, game not started." and ends without writing anything.

## The savegame
- **RUN-030** Before the game starts, the savegame folder is zipped to
  `modSettings/FS25_ScreenshotStudio/autorun/backup_savegame<N>_<YYYYMMDD_HHMMSS>.zip`, and the size and time of each
  of its files noted.
- **RUN-031** After the run (not with `--keep-open`), when any file of the savegame changed, appeared or went, the
  changed folder is moved to `autorun/savegame<N>_changed_<stamp>` and the backup put back in its place, and it says so;
  else it says "savegame<N> unchanged".
- **RUN-032** `--without-mod <mod>` (again for more) takes that mod's line out of careerSavegame.xml for this run (any
  case), only that line; a name that isn't in the list is reported "! <mod> isn't in savegame<N>'s mod list".
- **RUN-033** `--with-mod <mod>` (again for more) adds a line for each mod that isn't in the list yet, with the title
  (escaped for XML) and version (1.0.0.0 when missing) from its zip in the mods folder, after the last mod line; a mod
  without a zip there is reported "! <mod>.zip isn't in the mods folder: not switched on".
- **RUN-034** After a run with mods switched off or on and no other change, careerSavegame.xml is put back from the
  backup ("Mod list of savegame<N> put back").

## autorun.xml and the log
- **RUN-040** The runner writes `modSettings/FS25_ScreenshotStudio/autorun.xml`: `<autorun savegame="<N>"
  created="<YYYYMMDD_HHMMSS>">` with one `<step>` per step in order (XML-escaped), without the notes after " # "; it
  removes old go files before and autorun.xml after the run.
- **RUN-041** While the game runs the runner reads `log.txt` as it grows (from the start of a new log; from its end for
  a game that is already open) and prints, with "  game| " in front, every line with ScreenshotStudio in it, and
  error lines (Error, LUA call stack) and indented lines within 6 lines after one of those. Half a line waits for the
  rest.
- **RUN-042** It counts every error line in the log and notes: the mod loaded ("[ScreenshotStudio] Loaded."), the auto
  start ("Auto start local savegame"), "Entered Gameplay", the autorun started, done, quitting or not run, the last
  step ("3/12 ssShot") and the keys of each ssKeys step.

## START
- **RUN-050** Once the log shows the auto start or the mod loading, but not yet Entered Gameplay or the autorun, and
  has been quiet for 12 seconds, the runner brings the game window to the front and presses Enter, again every 10
  seconds while that lasts, at most 8 times; it prints "Pressing START (Enter) in the game window", or "! Couldn't
  bring the game window to the front: press START yourself". `--no-press`: never.
- **RUN-051** Bringing the game window to the front and pressing keys there works in the running game. [manual]

## Keys
- **RUN-060** ssKeys words: a known key name (enter, esc, tab, space, arrows, home, end, page keys, ctrl, alt, shift,
  f1 to f12, left and right modifiers, num0 to num9; any case) is pressed; words with "+" are a chord; "pause" waits
  a second; `click@x,y`, `rclick@x,y`, `mclick@x,y`, `move@x,y` and `wheel@x,y` use the mouse at that point of a
  1920x1080 picture of the game; any other word is typed letter by letter.
- **RUN-061** Each ssKeys step the log shows is typed once, and the runner prints "Typing into the game: <keys>" or
  "! Couldn't bring the game window to the front to type: <keys>".
- **RUN-062** The keys and the mouse reach the running game: it sees each key in a frame, and a point lands where it
  was meant on the game's picture (RUN-063). [manual]
- **RUN-063** Typing goes to the game window brought to the front (none: nothing is typed). Each key goes down with
  its scan code, flagged as extended for delete, the arrows, home, end, the page keys, right ctrl and right alt, stays
  down 0.08 s and comes up in reverse order; a letter that needs Shift is typed with Shift; after a chord the runner
  waits 4 s. A mouse point of a 1920x1080 picture is scaled to the window's inner area at its place on the screen,
  where the pointer arrives in small steps; then click, rclick and mclick press and release that button, wheel turns
  the wheel 5 notches down, and move does nothing more.

## The game
- **RUN-070** The game counts as running when Windows' task list, as CSV, lists FarmingSimulator2025Game.exe.
- **RUN-071** The game is started through Steam (`-applaunch 2300320 -autoStartSavegameId <N> -skipStartVideos`);
  "Steam not found" stops the run; a game that doesn't start within 3 minutes is reported.
- **RUN-072** When the game is gone before the steps are done, the runner says "! The game ended <during step <s> |
  before the first step> (closed by hand? Windows logged no crash)", or, with a crash in Windows' event log or a new
  crash dump, "! The game CRASHED <...> (exception <code>)" with the dump (or where it will appear), and after a shot
  step adds that the next start uses the screen method.
- **RUN-073** Crash dumps are the game's `.dmp` files in Windows' CrashDumps folder written since the run started.
- **RUN-074** When the autorun is done the run succeeds; the game quits itself, else after 20 s the runner ends it
  without saving ("Ending the game (without saving)"). `--keep-open` and `--stay` leave it open and say so.
- **RUN-075** After the run it copies log.txt to `autorun/log_<stamp>.txt`, prints the number of error lines, and
  lists the new pictures per folder (as `studio <folder>`); `--sheet` also makes each folder's contact sheet; none:
  "No new pictures".
- **RUN-076** New pictures are picture files in the studio's folders changed since the run started, not in `autorun`
  or `probe`, not starting with "_".

## Resolution
- **RUN-080** `--resolution <W>x<H>` sets the game's resolution before it starts: through
  `_tools/fs25_borderless.ps1 -Resolution` beside the repos when it's there, else the first width and height in the
  display part of game.xml, nothing else; it says "Resolution <W>x<H> in game.xml" and adds that Windowed is needed
  when the display mode isn't windowed. Anything else than digits x digits stops with "--resolution wants WIDTHxHEIGHT,
  e.g. 1600x900".

## Sessions
- **RUN-090** With `--stay`, the run's backup and savegame state are kept in `autorun/session.json` and the game stays
  open when the steps are done ("Steps done; the game stays open (--stay): ...").
- **RUN-091** A run while that game is open, for the same save, skips the zip and save checks, starts no game and hands
  the steps to it (it says "(to the open game)"); for another save it stops with "the open game is savegame<s>, not
  <t>: `close` it first", which --anyway doesn't override.
- **RUN-092** When the session's game is gone, the next run (not a dry run) first puts its savegame back ("The session's
  game is gone (closed or crashed): putting the savegame back first") and then starts as usual.
- **RUN-093** `close` ends the session's game, puts its savegame back as after a run, and removes session.json; with no
  session it says "No open session." (plus " The game is running: close it yourself." when it is).
- **RUN-094** With the game already open, `--with-mod`, `--without-mod` and `--resolution` are ignored with "! The game
  is already open: --with-mod, --without-mod and --resolution only work when it starts (`close` first)".
