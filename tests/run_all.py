"""Runs every offline test suite of Screenshot Studio, one after the other. No game needed.

    pip install lupa pillow
    python tests/run_all.py            exit code 0 = all passed

The suites (the same three tools/test.cmd and the VS Code task "Tests: all" run):
  tests/test_screenshot_studio.py   the mod's script in Lua 5.1 (lupa) on stubs of the game, then tests/lua_*.py
  tests/test_screenshots_tool.py    tools/fs25_screenshots.py with made-up pictures, and the shortcuts
  tests/test_run_game.py            tools/fs25_run_game.py and tools/ss_prompt.py without the game
The check messages start with the requirement IDs of docs/specs they check.
"""
import os
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
SUITES = ["test_screenshot_studio.py", "test_screenshots_tool.py", "test_run_game.py"]


def main():
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    failed = []
    for suite in SUITES:
        print(f"=== {suite}", flush=True)
        if subprocess.run([sys.executable, os.path.join(HERE, suite)], env=env).returncode != 0:
            failed.append(suite)
        print(flush=True)
    print("All suites passed" if not failed else f"Failed: {', '.join(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
