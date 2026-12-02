# Shortcuts and tasks (CMD)
The double-clickable `.cmd` shortcuts in `tools/` and the VS Code tasks run the same tools: they ask for what is
missing when double-clicked and take arguments in a terminal.

## The shortcuts
- **CMD-001** `_py.cmd` runs `fs25_screenshots.py` with its arguments, `--run`: `fs25_run_game.py`, `--test`: the test
  suites test_screenshot_studio, test_screenshots_tool and test_run_game one after the other, exiting 1 when any
  fails; it uses `py -3`, or `python` when there is no `py`.
- **CMD-002** `studio.cmd [folder]`, `sheet.cmd [folder]` (with `--open`), `check.cmd [repo]`, `new.cmd [YYYY-MM-DD]`,
  `pick.cmd [folder n ...]`, `run-game.cmd [save ...]` and `test.cmd` run the matching command: pick into the repo
  named like the folder, run-game as `run`.
- **CMD-003** Without arguments they ask: sheet for the folder (after listing them), check for the repo, pick for the
  folder (after listing them), the numbers (after showing the sheet), the repo (the folder's name by default) and the
  crop (center by default), run-game for the save, the plan (smoke by default) and the target (after listing saves and
  plans, `--sheet` added); new takes the last 7 days.
- **CMD-004** check, test, and pick and run-game with arguments exit with the tool's exit code.
- **CMD-005** Double-clicked, a shortcut waits for a key before its window closes; run in a terminal, it doesn't.
  [manual]

## VS Code
- **CMD-010** `.vscode/tasks.json` has the tasks "Screenshots: what's been taken", "Screenshots: list one folder",
  "Screenshots: contact sheet", "Screenshots: pick into repo", "Screenshots: check repo", "Screenshots: newest
  game/Steam shots", "Game: list savegames", "Game: run a plan in a savegame", one task per test suite, and "Tests:
  all", the default test task, which runs the three suites in sequence.
