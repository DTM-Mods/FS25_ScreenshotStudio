# The autorun (AUTO)
The game runner (RUN) writes `modSettings/FS25_ScreenshotStudio/autorun.xml` and starts the game; the mod reads it
and runs its steps one after the other: console commands, waits, steps done by hand, and quitting the game. A normal
game never runs it.

## Reading autorun.xml
- **AUTO-001** The mod looks for autorun.xml once the save is running (a mission with its info, a player, and the game
  not marked as not started).
- **AUTO-002** The steps are `autorun.step(i)` in order, without leading and trailing spaces; empty steps are left
  out.
- **AUTO-003** The file is only run in the savegame it names (`autorun#savegame` is the save's index); in another save
  it is left where it is and the log says once per file "autorun: autorun.xml is for savegame <s>, this is <t>: not
  run".
- **AUTO-004** The file is only run when `autorun#created` (YYYYMMDD_HHMMSS, local time) is at most 20 minutes old,
  counted across months and years; an older one, one from the future or one without a readable time is deleted and
  the log says "autorun: autorun.xml is old (<created>), not run".
- **AUTO-005** A file that is run is deleted as soon as it is read.

## Starting and pacing
- **AUTO-010** The first look comes when the save runs; its steps start 10 seconds later. Afterwards, while no autorun
  runs, the mod looks again every 2 seconds, and the steps of a file found then start 1 second later (a game left open
  by the runner). The log says "autorun: started, <N> steps, first in <S> s".
- **AUTO-011** A step starts only when no batch runs and the pause after the step before is over: 3 s after ssLight
  and ssGolden, 8 s after ssEnter, 6 s after ssMove, 4 s after ssKeys, 2 s after ssMenu, ssType, ssTab and ssClick,
  1 s after any other command.
- **AUTO-012** Each step is logged as "autorun: step <i>/<N> <step> -> <result>".

## Steps
- **AUTO-020** A step that starts with a console command's name runs that command with the step's other words as its
  arguments; its result is the command's answer, or "ERROR <message>" when it raises an error.
- **AUTO-021** `wait <seconds>` waits that long (1 second without a number); its result is "waiting".
- **AUTO-022** `waitgo [<max seconds>]` waits until `autorun_go_<step number>.txt` appears next to autorun.xml (the
  runner writes it, see STEP-030): the file is deleted and the log says "autorun: go (step <i>)". After at most
  `max seconds` (600 by default) the log says "autorun: waited <S> s for step <i>, going on". The next step comes 1
  second later. Its result is "waiting for you (next / Right Shift + 9 in the step window), at most <S> s".
- **AUTO-023** Any other step is logged with the result "unknown step" and the next one comes at once.

## While a menu is open
- **AUTO-030** The steps also go on from the game's GUI update, so an autorun keeps running while a menu pauses the
  mission.

## The end
- **AUTO-040** After the last step, or at `quit`, the log says "autorun: done, <N> picture(s)", counting every
  picture of every batch of the autorun; at `quit` it then says "autorun: quitting" and ends the game.
- **AUTO-041** The autorun doesn't end or quit while a render method is still being tried (METHOD-020), so a crash on
  the last shot still counts at the next start.
