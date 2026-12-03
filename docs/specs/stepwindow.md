# The step window (STEP)
While the runner takes pictures, a small window beside the game says how far the run is and what is going on:
HANDS OFF, GET READY, YOUR TURN or PAUSED. Steps done by hand carry a note, are said out loud, and end when the
player says "next" or presses Right Shift + 9. `tools/ss_prompt.py` (with `ss_speak.ps1` and `ss_listen.ps1`).

## Steps by hand
- **STEP-001** A step's note is what follows " # " in it: `waitgo # Open the menu` is the step `waitgo` with the note
  "Open the menu" (both trimmed); a step without " # " has no note and stays as it is.

## Progress
- **STEP-010** Each step has an estimated length in seconds: wait its seconds (1), waitgo its seconds capped at 60
  (60), ssUi its seconds plus 2 (7), ssBurst count times seconds plus 2 (62), ssOrbit count times 2 plus 10 (26),
  ssColors 60, ssShot 4, ssEnter 4, ssLight 5, ssMove 6, ssMenu 3, ssClick 2, ssKeys 5, quit 1, anything else 1.5.
- **STEP-011** The bar for the step "<i>/<N> ..." the log names is the share of the estimated lengths of the steps
  before it plus the time spent in it (at most its length), from 0 to 1; "left" is the estimated seconds to go. Before
  the first step it is 0 and labeled "Starting".
- **STEP-012** The bar's label is the folder of the current step (the last `ssFolder` before it), with "(<k> of <n>)"
  when the run has more than one folder, else "Pictures".
- **STEP-013** The window says what a step does in words: ssEnter "Getting in (or walking to) the machine", ssShot
  "Taking a picture", ssOrbit "Taking pictures all around it", ssLight off "Putting the time of day back", ssMenu
  close "Closing the menu", and so on for every command the runner uses; and "Step <i> of <N>: <first three words>".

## What the window shows
- **STEP-020** Before the autorun starts: HANDS OFF "Starting the game" (Steam starts it), then "Loading the save"
  once the mod or the game says it is loading; no bar.
- **STEP-021** On a step without a note: HANDS OFF with what the step does and "Hands off the keyboard and mouse,
  please."; within 20 seconds before a step with a note: GET READY with "Next: <note>" and a countdown to it, said
  "Get ready." once.
- **STEP-022** On a step with a note: YOUR TURN with the note, said out loud once ("Your turn. <note>."), and what
  comes next by hand. On a waitgo step it says how to go on (say "next" or press Right Shift + 9) and that the game
  waits; on a timed step it shows a countdown to its estimated end and goes on by itself.
- **STEP-023** "pause" (Right Shift + 8) shows PAUSED until "go on" or the same keys again; "next" does nothing while
  paused.
- **STEP-024** At the end the window shows DONE with the run's result ("Done" or "Stopped") and the bar full, then
  is told to close after 8 seconds.
- **STEP-025** The window is written as JSON (`autorun/prompt.json`, replaced in one step), only when what it shows
  changes; the window reads it a few times a second.
- **STEP-026** The window never takes the focus, clicks go through it, it stays on top and out of the taskbar; it
  closes when told to or when the runner's process is gone. [manual]
- **STEP-027** It sits right of the game when there is room, else left, else below, else on the game's top right
  corner (16 pixels apart); without a game window, at the screen's top right.
- **STEP-028** The states have their colors: HANDS OFF gray, GET READY yellow, YOUR TURN green, PAUSED purple, DONE
  blue.
- **STEP-029** The runner's `--no-window` opens no window; what it would show is still written (STEP-025).

## Going on
- **STEP-030** "next" (or "go", "ready", "done", "next step") or Right Shift + 9 on a waitgo step writes
  `autorun_go_<step number>.txt` (the number as the game counts, from 1) next to autorun.xml, and the window says
  "Thanks: hands off now"; on a timed step it writes nothing.
- **STEP-031** Right Shift + 8 and 9 are read straight from the keyboard, once per press (held keys count once).

## Voice
- **STEP-040** With steps by hand and voice on, the voice starts once the save runs: `ss_speak.ps1` says each line it
  gets with Windows' voice and answers "said"; `ss_listen.ps1` listens (US English, offline) for next, next step, go,
  ready, done, pause, wait, go on and continue and prints each word it hears with at least 0.7 certainty as
  "<word>|<certainty>". [manual]
- **STEP-041** A heard word becomes next, pause or go on (resume); words are ignored while the window speaks and for
  0.8 s after, so its own voice doesn't count. `--no-voice`: keys only.
