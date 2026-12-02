"""The autorun (docs/specs/autorun.md, AUTO): reading autorun.xml, pacing, the steps, the end.
Run by tests/test_screenshot_studio.py."""
import re

from ss_harness import AUTORUN, BASE, Game, check, lua_list


def write(g, steps, save="3", created="20261112_115500"):
    values = {"autorun#savegame": save, "autorun#created": created}
    for i, step in enumerate(steps):
        values[f"autorun.step({i})"] = step
    g.T.xmlFiles[AUTORUN] = g.table(values)


def autorun_logs(g):
    return [l for l in g.logs() if "autorun:" in l]


# --- when it looks: the save running
g = Game()
SS, T, G = g.SS, g.T, g.G
write(g, ["ssShot"])
G.g_currentMission.gameStarted = False
g.run(1)
check(SS.autorun is None and T.xmlFiles[AUTORUN] is not None, "AUTO-001 not while the game isn't started")
G.g_currentMission.gameStarted = True
saved = G.g_localPlayer
G.g_localPlayer = None
g.run(1)
check(SS.autorun is None and T.xmlFiles[AUTORUN] is not None, "AUTO-001 not without a player")
G.g_localPlayer = saved
info = G.g_currentMission.missionInfo
G.g_currentMission.missionInfo = None
g.run(1)
check(SS.autorun is None and T.xmlFiles[AUTORUN] is not None, "AUTO-001 not without the mission's info")
G.g_currentMission.missionInfo = info
g.run(1)
check(SS.autorun is not None, "AUTO-001 the save runs: read")

# steps trimmed, empty ones out
g = Game()
SS, T = g.SS, g.T
write(g, ["  ssShot  ", "", "   ", "wait 1"])
g.run(0.1)
check(lua_list(SS.autorun.steps) == ["ssShot", "wait 1"], f"AUTO-002 trimmed, empty steps left out ({lua_list(SS.autorun.steps)})")

# the save, the age
g = Game()
SS, T = g.SS, g.T
write(g, ["ssShot"], save="4")
g.clear_logs()
g.run(0.1)
check(autorun_logs(g) == ["[ScreenshotStudio] autorun: autorun.xml is for savegame 4, this is 3: not run"] and T.xmlFiles[AUTORUN] is not None,
      f"AUTO-003 another save's file: the log line, left there ({autorun_logs(g)})")
for created, why in (("20261112_123500", "from the future"), ("someday", "unreadable"), ("20261112_113959", "21 minutes old")):
    g = Game()
    SS, T = g.SS, g.T
    write(g, ["ssShot"], created=created)
    g.clear_logs()
    g.run(0.1)
    check(SS.autorun is None and T.xmlFiles[AUTORUN] is None
          and autorun_logs(g) == [f"[ScreenshotStudio] autorun: autorun.xml is old ({created}), not run"],
          f"AUTO-004 {why}: deleted, the log line ({autorun_logs(g)})")
g = Game()
SS, T = g.SS, g.T
write(g, ["ssShot"], created="20261112_114000")
g.run(0.1)
check(SS.autorun is not None, "AUTO-004 20 minutes old: still run")
g = Game()
SS, T = g.SS, g.T
T.date = "20261201_000500"
write(g, ["ssShot"], created="20261130_235000")
g.run(0.1)
check(SS.autorun is not None, "AUTO-004 counted across months")
m = g.SS.stampMinutes
check(m("20260301_000500") - m("20260228_235500") == 10 and m("20280301_000000") - m("20280228_235900") == 24 * 60 + 1
      and m("20270101_000000") - m("20261231_235000") == 10 and m("20261201_000000") - m("20261130_000000") == 24 * 60,
      "AUTO-004 minutes across the end of February (leap years too), the year and other months")

# --- pacing
g = Game()
SS, T = g.SS, g.T
SS.consoleMethod(SS, "screen")
g.ex("""T.env.setEnvironmentTime = function() end
g_currentMission.vehicleSystem.vehicles = { T.tractor }
InGameMenu = {}
g_gui = { screenControllers = {}, guis = {}, showGui = function() end }""")
steps = ["ssLight golden", "ssGolden", "ssEnter", "ssMove back", "ssKeys a", "ssMenu close", "ssType x", "ssTab x", "ssClick x",
         "ssFolder x", "ssQuiet on", "wait 2.5", "wait"]
write(g, steps)
g.clear_logs()
g.run(0.1)
check(autorun_logs(g) == ["[ScreenshotStudio] autorun: started, 13 steps, first in 10 s"], "AUTO-010 the first file: first step in 10 s")
starts = {}
for _ in range(1200):
    g.run(0.05)
    for l in autorun_logs(g):
        m = re.search(r"step (\d+)/", l)
        if m and int(m.group(1)) not in starts:
            starts[int(m.group(1))] = T.now
    if SS.autorun is None:
        break
gaps = [round(starts[i + 1] - starts[i], 1) for i in range(1, len(steps))]
check(gaps[:11] == [3, 3, 8, 6, 4, 2, 2, 2, 2, 1, 1] and gaps[11] == 2.5,
      f"AUTO-011 AUTO-021 the pauses: ssLight 3, ssGolden 3, ssEnter 8, ssMove 6, ssKeys 4, ssMenu/ssType/ssTab/ssClick 2, others 1, wait N ({gaps})")
check(any(l.endswith("step 13/13 wait -> waiting") for l in autorun_logs(g)), "AUTO-021 wait's result is waiting")
done_at = [l for l in autorun_logs(g) if "done" in l]
check(len(done_at) == 1, "AUTO-021 wait alone waits 1 s, then the end")
# a later file in the open game: 1 s; looked for every 2 s
T.date = "20261112_120500"
write(g, ["ssShot"], created="20261112_120400")
g.clear_logs()
seen = None
for i in range(60):
    g.run(0.05)
    if SS.autorun is not None:
        seen = i
        break
check(seen is not None and autorun_logs(g) == ["[ScreenshotStudio] autorun: started, 1 steps, first in 1 s"],
      f"AUTO-010 an open game takes the next file within 2 s, first step in 1 s ({seen})")

# --- steps
g = Game()
SS, T = g.SS, g.T
g.ex("function ScreenshotStudio:consoleShot(a, b) error('broken shot ' .. tostring(a) .. ' ' .. tostring(b)) end")
write(g, ["ssShot one two", "nonsense step", "waitgo", "quit"])
g.clear_logs()
when = {}
for _ in range(240):
    g.run(0.05)
    for l in autorun_logs(g):
        m = re.search(r"step (\d+)/", l)
        if m and int(m.group(1)) not in when:
            when[int(m.group(1))] = T.now
    if 3 in when:
        break
logs = autorun_logs(g)
check(any("step 1/4 ssShot one two -> ERROR " in l and "broken shot one two" in l for l in logs),
      f"AUTO-020 the step's words as arguments; an error is ERROR <message> ({logs})")
check(any(l.endswith("step 2/4 nonsense step -> unknown step") for l in logs), "AUTO-023 unknown step")
check(abs(when[2] - when[1] - 1) < 0.06 and when[3] - when[2] < 0.06, f"AUTO-023 1 s after the command, at once after the unknown step ({when})")
check(any(l.endswith("step 3/4 waitgo -> waiting for you (next / Right Shift + 9 in the step window), at most 600 s") for l in logs),
      f"AUTO-022 waitgo's result ({logs[-1]})")
go = SS.autorun.go
check(go.file == BASE + "autorun_go_3.txt" and abs(go.untilAt - (T.now * 1000 + 600000)) < 200, "AUTO-022 the go file of step 3, 600 s at most")
T.files[BASE + "autorun_go_3.txt"] = True
g.run(0.05)
t_go = T.now
check(any(l.endswith("autorun: go (step 3)") for l in autorun_logs(g)) and T.files[BASE + "autorun_go_3.txt"] is None, "AUTO-022 the go file: deleted, logged")
g.run(0.9)
early = SS.autorun is not None
g.run(0.2)
check(early and SS.autorun is None and T.exited is True, "AUTO-022 AUTO-040 the next step 1 s after go; quit ends the game")
logs = autorun_logs(g)
check(logs[-2:] == ["[ScreenshotStudio] autorun: done, 0 picture(s)", "[ScreenshotStudio] autorun: quitting"],
      f"AUTO-040 done, then quitting ({logs[-2:]})")
# the end without quit: done, the game stays
g = Game()
SS, T = g.SS, g.T
SS.consoleMethod(SS, "screen")
write(g, ["ssShot", "ssBurst 2 1"])
g.run(30)
logs = autorun_logs(g)
check(logs[-1] == "[ScreenshotStudio] autorun: done, 3 picture(s)" and T.exited is None and SS.autorun is None,
      f"AUTO-040 after the last step: done with every picture counted, the game stays ({logs[-1]})")
