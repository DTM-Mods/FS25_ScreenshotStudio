"""Batches of pictures (docs/specs/shots.md, SHOT): starting, folders, file names, timing, the end of a batch, the
shot lists, clean shot, orbit, UI shot and burst. Run by tests/test_screenshot_studio.py."""
from ss_harness import BASE, Game, check, lua_list, shots_in

STAMP = "20261112_120000"


def capture_times(g, seconds, step=0.05):
    """T.now at each saveScreenshot call (the screen method), stepping `seconds`."""
    out, n = [], g.T.saveCalls
    for _ in range(int(round(seconds / step))):
        g.run(step)
        if g.T.saveCalls > n:
            n = g.T.saveCalls
            out.append(g.T.now)
    return out


def screen_game(**kw):
    g = Game(**kw)
    g.SS.consoleMethod(g.SS, "screen")
    return g


# --- refused
g = screen_game()
SS, T = g.SS, g.T
SS.consoleShot(SS)
g.clear_logs()
answers = [SS.consoleShot(SS), SS.consoleOrbit(SS), SS.consoleUi(SS), SS.consoleBurst(SS, "2"), SS.consoleColors(SS)]
check(answers[:2] == ["Busy or not possible", "Orbit not possible (see log)"] and answers[2] == "Busy or not possible"
      and answers[4] == "Not possible (see log)" and SS.session.kind == "clean",
      f"SHOT-001 busy: each command refused ({answers})")
check(any("Still busy with the last batch" in l for l in g.logs()), "SHOT-001 the log says Still busy with the last batch")
g.run(2)
g.G.g_currentMission.missionDynamicInfo.isMultiplayer = True
g.clear_logs()
check(SS.consoleShot(SS) == "Busy or not possible" and SS.session is None and any("Single player only" in l for l in g.logs()),
      "SHOT-001 multiplayer: refused, the log says Single player only")

# --- folders and names
g = screen_game()
SS, T = g.SS, g.T
T.folders = g.table({})
SS.consoleShot(SS)
check(T.folders["C:/profile/modSettings/"] and T.folders[BASE] and T.folders[BASE + "FS25_PX150XL/"],
      "SHOT-002 modSettings/, the mod's folder and the picture folder are created")
g.run(2)
check(g.files("") == [BASE + f"FS25_PX150XL/clean_{STAMP}_01.png"], f"SHOT-002 SHOT-010 the picture's path and name ({g.files('')})")
check(SS.consoleFolder(SS, "My Mod/v1.0+x") == "Folder: modSettings/FS25_ScreenshotStudio/My_Mod_v1_0_x",
      "SHOT-003 odd characters become _ (letters, digits, - and _ stay)")
SS.consoleFolder(SS, "a-b_C9")
SS.consoleShot(SS)
g.run(2)
check(len(g.files(BASE + "a-b_C9/clean_")) == 1, "SHOT-003 - and _ stay")
SS.consoleFolder(SS, "")
SS.start(SS, "clean", g.table({1: g.table({"kind": "clean"})}), "", g.table({}))
g.run(2)
check(len(g.files(BASE + "misc/clean_")) == 1, "SHOT-003 an empty folder name becomes misc")

# the time is the batch's start, the number has two digits
g = screen_game()
SS, T = g.SS, g.T
SS.consoleOrbit(SS)
g.run(3)
T.date = "20991231_235959"
g.run(40)
names = [f.rsplit("/", 1)[1] for f in g.files("FS25_PX150XL/orbit_")]
check(len(names) == 12 and all(n.startswith(f"orbit_{STAMP}_") for n in names)
      and [n[len(f"orbit_{STAMP}_"):] for n in names][:2] == ["01.png", "02.png"] and names[-1].endswith("_12.png"),
      f"SHOT-010 the batch's start time and a two-digit number in each name ({names[:2]} ... {names[-1]})")

# --- timing
g = screen_game()
SS, T = g.SS, g.T
SS.consoleShot(SS)
g.run(0.75)
none_yet = len(g.files("clean_"))
g.run(0.1)
check(none_yet == 0 and len(g.files("clean_")) == 1, "SHOT-011 a picture without a camera waits 0.8 s")
g.run(0.5)
SS.consoleOrbit(SS)
g.run(1.9)
early = len(g.files("orbit_"))
g.run(0.15)
check(early == 0 and len(g.files("orbit_")) == 1, "SHOT-011 the first picture with a camera waits 2 s")
check(SS.state == "written", "SHOT-012 a picture just taken: written")
g.run(0.1)
idx = SS.session.index
g.run(0.1)
check(idx == 1 and SS.session.index == 2, "SHOT-012 the next shot starts 150 ms after the picture")
g.run(40)
SS.consoleBurst(SS, "3", "1")
times = capture_times(g, 4)
gaps = [round(b - a, 2) for a, b in zip(times, times[1:])]
check(len(times) == 3 and all(1.0 <= d <= 1.06 for d in gaps), f"SHOT-011 a burst picture waits its time after the previous one ({gaps})")

# --- the end of a batch
g = screen_game()
SS, T = g.SS, g.T
g.clear_logs()
SS.consoleShot(SS)
g.run(2)
path = BASE + f"FS25_PX150XL/clean_{STAMP}_01.png"
logs = g.logs()
check(any(l.endswith(f"1 picture(s) in {BASE}FS25_PX150XL/") for l in logs) and any(l.endswith("  " + path) for l in logs),
      "SHOT-020 the log says how many pictures, where, and lists each path")
check(g.notes()[-1] == "Screenshot Studio: 1 picture(s) in modSettings/FS25_ScreenshotStudio/FS25_PX150XL",
      f"SHOT-020 the notification ({g.notes()[-1]})")
lst = g.shot_list("clean")
rows = shots_in(lst)
check(lst["shots#mod"] == "FS25_PX150XL" and lst["shots#what"] == "M1240" and rows == [
      {"file": f"clean_{STAMP}_01.png", "kind": "clean", "hud": "false", "light": "game", "color": None}],
      f"SHOT-021 the clean shot list: mod, what, file, kind, hud, light, no color ({rows})")
check(g.shot_paths("clean") == [BASE + f"FS25_PX150XL/_shots_{STAMP}_clean.xml"], "SHOT-021 _shots_<time>_<kind>.xml in the folder")
SS.consoleUi(SS, "1")
g.run(2)
lst = g.shot_list("ui")
check(lst["shots#mod"] == "ui" and lst["shots#what"] is None and shots_in(lst)[0]["hud"] == "true",
      "SHOT-021 a UI shot list: the folder as mod, no what, hud true")
before = len(list(T.xmlSaved.keys()))
SS.consoleOrbit(SS)
SS.finish(SS)
check(len(list(T.xmlSaved.keys())) == before and SS.session is None, "SHOT-022 a batch without pictures writes no shot list")

# HUD back only if it was visible
g = screen_game()
SS, T, G = g.SS, g.T, g.G
G.g_currentMission.hud.visible = False
SS.consoleShot(SS)
g.run(2)
check(G.g_currentMission.hud.visible is False, "SHOT-004 a HUD hidden before the batch stays hidden")

# --- clean shot
g = screen_game(load=True)
SS, T, G = g.SS, g.T, g.G
G.PlayerInputComponent.registerGlobalPlayerActionEvents(None)
T.actions[1](SS)
check(SS.session.kind == "clean" and len(lua_list(SS.queue)) == 0 and G.g_cameraManager.active == 999,
      "SHOT-030 Right Ctrl + 1: one clean shot of the current view (the player's camera)")
g.run(2)
check(len(g.files("FS25_PX150XL/clean_")) == 1 and SS.consoleShot(SS) == "Taking a clean shot", "SHOT-030 ssShot answers Taking a clean shot")
g.run(2)
G.g_localPlayer.vehicle = None
g.clear_logs()
check(SS.consoleShot(SS, "auto") == "Taking a framed shot"
      and any("ssShot auto: nothing to frame (sit in a vehicle or ssTarget something): your own view instead" in l for l in g.logs())
      and G.g_cameraManager.active == 999, "SHOT-032 ssShot auto with nothing to frame: the log says so, the current view")
g.run(2)
check(len(g.files("misc/clean_")) == 1, "SHOT-032 ... and takes it")

# --- orbit
g = screen_game()
SS, T = g.SS, g.T
g.clear_logs()
check(SS.consoleOrbit(SS, "4") == "Orbit started" and len(lua_list(SS.queue)) == 7, "SHOT-040 ssOrbit 4: 4 ring shots and 4 low ones")
log = [l for l in g.logs() if "Orbit around" in l][0]
check(log.startswith("[ScreenshotStudio] Orbit around M1240 (FS25_PX150XL): 8 shots, radius ") and log.endswith(" m"),
      f"SHOT-042 the orbit's log line ({log})")
g.run(30)
check(len(g.files("orbit_")) == 8, "SHOT-040 8 pictures")
SS.consoleFolder(SS, "Forced")
SS.consoleOrbit(SS, "2")
g.run(20)
lst = g.shot_list("orbit")
check(len(g.files(BASE + "Forced/orbit_")) == 6 and lst["shots#mod"] == "FS25_PX150XL",
      "SHOT-041 ssFolder's folder; the list's mod is still the orbited mod")
SS.consoleFolder(SS, "")
g.ex("function ScreenshotStudio:isClear(pos) T.clearCalls = (T.clearCalls or 0) + 1; return T.clearCalls > 8, 'a wall' end")
g.clear_logs()
SS.consoleOrbit(SS)
log = [l for l in g.logs() if "Orbit around" in l][0]
check(log.endswith("; 1 left out, blocked by: a wall"), f"SHOT-042 the log names what blocked left-out positions ({log})")
g.run(40)
g.G.g_localPlayer.vehicle = None
g.clear_logs()
check(SS.consoleOrbit(SS) == "Orbit not possible (see log)" and SS.session is None
      and g.notes()[-1] == "Screenshot Studio: get in a vehicle or stand near a building"
      and any("Orbit: no vehicle and no building within 150 m" in l for l in g.logs()),
      "SHOT-043 nothing to orbit: notification, log, no batch")

# --- UI shot
g = screen_game()
SS, T, G = g.SS, g.T, g.G
g.clear_logs()
check(SS.consoleUi(SS, "3") == "UI shot coming, open the menu" and any("UI shot in 3 s: open the menu now" in l for l in g.logs()),
      "SHOT-050 ssUi 3: the answer and the log")
g.run(2.9)
early = len(g.files("ui_"))
g.run(0.2)
check(early == 0 and len(g.files(BASE + "ui/ui_")) == 1, "SHOT-050 SHOT-051 after 3 s, into the folder ui")
g.run(0.3)
T.date = "20261112_120100"
SS.consoleUi(SS)
g.run(4.9)
early = len(g.files("ui_"))
g.run(0.2)
check(early == 1 and len(g.files("ui_")) == 2, "SHOT-050 ssUi alone waits 5 s")
g.run(0.3)
T.date = "20261112_120200"
SS.consoleUi(SS, "1")
for _ in range(25):           # only the GUI updates (a menu pauses the mission)
    T.now = T.now + 0.05
    G.Gui.update(G.Gui)
check(len(g.files("ui_")) == 3, "SHOT-052 the countdown runs from the GUI's update alone")
for _ in range(10):
    T.now = T.now + 0.05
    G.Gui.update(G.Gui)

# --- burst
g = screen_game()
SS, T, G = g.SS, g.T, g.G
check(SS.consoleBurst(SS) == "Burst started" and len(lua_list(SS.queue)) == 19, "SHOT-060 ssBurst alone: 20 shots")
check(g.notes()[-1] == "Screenshot Studio: burst, 20 shots, one every 3 s. Right Ctrl + 5 again to stop.",
      f"SHOT-065 the notification, whole seconds without .0 ({g.notes()[-1]})")
check(SS.consoleBurst(SS) == "Burst stopped" and SS.session is None, "SHOT-063 ssBurst again while waiting: stopped at once")
SS.consoleBurst(SS, "0.4")
check(len(lua_list(SS.queue)) == 0, "SHOT-060 at least 1 shot")
g.run(2)
SS.consoleBurst(SS, "2.9")
check(len(lua_list(SS.queue)) == 1, "SHOT-060 whole numbers (2.9 is 2)")
g.run(8)
SS.consoleBurst(SS, "3", "0.1")
times = capture_times(g, 3)
gaps = [round(b - a, 2) for a, b in zip(times, times[1:])]
check(len(times) == 3 and all(0.5 <= d <= 0.56 for d in gaps), f"SHOT-060 at least 0.5 s apart ({gaps})")
g.run(2)
SS.consoleBurst(SS, "2", "1.4")
check(g.notes()[-1] == "Screenshot Studio: burst, 2 shots, one every 1.4 s. Right Ctrl + 5 again to stop.",
      f"SHOT-065 the seconds to a tenth ({g.notes()[-1]})")
g.run(4)
SS.consoleBurst(SS, "2", "0.5")
check(g.notes()[-1] == "Screenshot Studio: burst, 2 shots, one every 0.5 s. Right Ctrl + 5 again to stop.",
      f"SHOT-065 half a second is 0.5, not 0 ({g.notes()[-1]})")
g.run(2)
# stop while a picture is being taken: it ends after that picture
SS.consoleBurst(SS, "5", "1")
g.run(0.85)
check(SS.state == "written", "burst: a picture was just written")
n = T.saveCalls
SS.consoleBurst(SS)
still = SS.session is not None
g.run(2)
check(still and SS.session is None and T.saveCalls == n, "SHOT-063 stopped while taking a picture: ends after it")
# the HUD with render known stays; method not found yet: hidden
g2 = Game()
g2.SS.consoleBurst(g2.SS, "1")
check(g2.G.g_currentMission.hud.visible is False, "SHOT-062 no method known yet: the HUD is hidden for a burst")
# with a target you don't sit in: its framed view
g = screen_game()
SS, T, G = g.SS, g.T, g.G
g.ex('T.baler = { rootNode = T.newNode(500, 100, 500), customEnvironment = "FS25_KroneBigPack", size = { length = 8, width = 3, height = 3 } }'
     '; function T.baler:getName() return "Krone" end; g_currentMission.vehicleSystem.vehicles[1] = T.baler')
SS.consoleTarget(SS, "krone")
SS.consoleBurst(SS, "2", "1")
cam1 = [T.nodes[SS.camera][k] for k in ("x", "y", "z")]
check(G.g_cameraManager.active == SS.camera and abs(cam1[0] - 500) < 40, "SHOT-064 a target you don't sit in: the studio camera on it")
g.run(4)
check(len(g.files("FS25_KroneBigPack/burst_")) == 2 and [T.nodes[SS.camera][k] for k in ("x", "y", "z")] == cam1,
      "SHOT-064 every picture from the same framed view")
SS.consoleTarget(SS, "")
SS.consoleBurst(SS, "1")
check(G.g_cameraManager.active == 999, "SHOT-064 without a target: the current view")
g.run(2)
