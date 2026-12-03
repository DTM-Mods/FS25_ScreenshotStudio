"""How a picture is taken (docs/specs/method.md, METHOD): the methods, finding one, the crash guard, settings.xml,
ssMethod and ssProbe. Run by tests/test_screenshot_studio.py."""
from ss_harness import BASE, SETTINGS, Game, check, lua_list

# renderScreenshot that records its arguments and writes only the formats in T.writeFormats
RECORD = """
T.renders, T.writeFormats, T.renderError = {}, {}, nil
function renderScreenshot(path, w, h, aspect, fmt, ...)
    table.insert(T.renders, { path = path, w = w, h = h, aspect = aspect, fmt = fmt, rest = { ... }, n = select("#", ...) })
    if T.renderError then error(T.renderError) end
    if T.writeFormats[fmt] then T.files[path] = true end
end
"""

# --- the methods, in order; jpg is kept when only it writes
g = Game(before=RECORD)
SS, T = g.SS, g.T
T.writeFormats = g.table({"jpg": True})
SS.consoleShot(SS)
g.run(8)
r = lua_list(T.renders)
check([x.fmt for x in r] == ["png", "jpg"] and r[0].path.endswith(".png") and r[1].path.endswith(".jpg")
      and SS.method == "render_jpg" and g.files("clean_") == [r[1].path],
      f"METHOD-001 render_png (.png) first, then render_jpg (.jpg) ({[x.path for x in r]}, {SS.method})")
x = r[0]
check(x.w == 1920 and x.h == 1080 and abs(x.aspect - 1920 / 1080) < 1e-12 and x.n == 8
      and lua_list(x.rest) == [0, 0.0, 0.0, 0.0, 0.0, 3, 12, False],
      "METHOD-002 renderScreenshot gets 1920, 1080, 16:9, the format, then 0, 0.0, 0.0, 0.0, 0.0, 3, 12, false")
shots = sorted(g.shot_paths("clean"))
check(len(shots) == 1, "METHOD-010 the picture of the method that wrote counts")

# screen when render writes nothing: saveScreenshot with .png
g = Game(before=RECORD)
SS, T = g.SS, g.T
g.clear_logs()
SS.consoleShot(SS)
g.run(0.85)
check(SS.state == "check" and SS.session.methodIndex == 1, "METHOD-010 no method known: waiting for the file")
g.run(2.4)
mid = SS.session.methodIndex
g.run(0.2)
check(mid == 1 and SS.session.methodIndex == 2, "METHOD-010 METHOD-011 up to 2.5 s for the file, then the next method")
check(any("render_png wrote no file, trying the next method" in l for l in g.logs()), "METHOD-011 the log says it wrote no file")
check(SS.trying == "render_jpg", "METHOD-020 the next render method is tried, guarded")
g.run(6)
check(SS.trying is None and g.settings()["screenshotStudio.trying"] == "",
      "METHOD-023 a render method that wrote nothing stops being tried (before its 10 s are up)")
check(SS.method == "screen" and T.saveCalls == 1 and g.files("clean_")[0].endswith("_01.png")
      and any("Screenshot method: screen (saved in settings.xml)" in l for l in g.logs()),
      "METHOD-001 METHOD-010 the screen method (.png) is kept, saved and logged")

# nothing writes: the batch ends without a shot list
g = Game(before=RECORD + "function saveScreenshot(p) T.saveCalls = T.saveCalls + 1 end")
SS, T = g.SS, g.T
g.clear_logs()
SS.consoleShot(SS)
g.run(10)
check(SS.session is None and T.saveCalls == 1 and any("No method wrote a file. Look for errors above in the log." in l for l in g.logs())
      and g.shot_paths("clean") == [], "METHOD-011 SHOT-022 no method wrote a file: the log says so, the batch ends, no list")

# a failing call is logged and the batch goes on
g = Game(before=RECORD)
SS, T = g.SS, g.T
T.renderError = "boom"
g.clear_logs()
SS.consoleShot(SS)
g.run(10)
check(any("render_png failed: " in l and "boom" in l for l in g.logs()) and SS.method == "screen" and T.saveCalls == 1,
      "METHOD-005 a render call that fails is logged and the batch goes on")
g = Game(before="function saveScreenshot(p) error('disk full') end")
SS = g.SS
SS.consoleMethod(SS, "screen")
g.clear_logs()
SS.consoleShot(SS)
g.run(2)
check(any("screen failed: " in l and "disk full" in l for l in g.logs()) and SS.session is None,
      "METHOD-005 a save call that fails is logged, the batch ends normally")

# known: straight away; UI shots always the screen
g = Game(before=RECORD)
SS, T = g.SS, g.T
T.writeFormats = g.table({"png": True})
SS.consoleMethod(SS, "render_png")
SS.consoleShot(SS)
g.run(0.85)
check(SS.state == "written", "METHOD-003 a known method doesn't wait for its file")
g.run(2)
n = len(lua_list(T.renders))
SS.consoleUi(SS, "1")
g.run(2)
check(len(lua_list(T.renders)) == n and T.saveCalls == 1 and g.files("ui_")[0].endswith(".png"),
      "METHOD-004 a UI shot saves the screen even with render_png known")

# --- the crash guard
g = Game(before=RECORD)
SS, T = g.SS, g.T
T.writeFormats = g.table({"png": True})
g.clear_logs()
SS.consoleShot(SS)
g.run(1)
check(g.settings()["screenshotStudio.trying"] == "render_png" and SS.method == "render_png", "METHOD-020 trying is written")
g.run(8.7)
check(g.settings()["screenshotStudio.trying"] == "render_png" and not SS.renderOk, "METHOD-021 still on trial before 10 s")
g.run(1.3)
check(g.settings()["screenshotStudio.trying"] == "" and SS.renderOk
      and any("render_png works and the game is fine: kept" in l for l in g.logs()),
      "METHOD-021 10 s after the render call: trying cleared, render kept, logged")

# a crash last time: what the log says
g = Game(load=False)
SS, T = g.SS, g.T
T.xmlFiles[SETTINGS] = g.table({"screenshotStudio.method": "render_jpg", "screenshotStudio.trying": "render_jpg",
                                "screenshotStudio.crashed": ""})
SS.loadMap(SS)
check(any("The game ended while trying render_jpg last time: no more render, the screen method instead. "
          "ssMethod render_png to try it anyway." in l for l in g.logs()), "METHOD-024 the log after a crash")
check(SS.method is None and g.settings()["screenshotStudio.crashed"] == "render_png render_jpg",
      "METHOD-024 the render method is gone, both crashed")

# a crashed render_png is skipped while finding, render_jpg is still tried
g = Game(load=False, before=RECORD)
SS, T = g.SS, g.T
T.xmlFiles[SETTINGS] = g.table({"screenshotStudio.method": "", "screenshotStudio.trying": "", "screenshotStudio.crashed": "render_png"})
SS.loadMap(SS)
SS.consoleShot(SS)
g.run(10)
check([x.fmt for x in lua_list(T.renders)] == ["jpg"] and SS.method == "screen", "METHOD-025 a crashed method is skipped")
g = Game(load=False)
SS, T = g.SS, g.T
T.xmlFiles[SETTINGS] = g.table({"screenshotStudio.method": "", "screenshotStudio.trying": "",
                                "screenshotStudio.crashed": "render_png render_jpg screen"})
SS.loadMap(SS)
SS.consoleShot(SS)
g.run(4)
check(SS.method == "screen" and T.saveCalls == 1, "METHOD-025 the screen method is never skipped")

# --- settings.xml
g = Game(load=False)
SS, T = g.SS, g.T
T.xmlFiles[SETTINGS] = g.table({"screenshotStudio.method": "teleport", "screenshotStudio.trying": "", "screenshotStudio.crashed": ""})
SS.loadMap(SS)
check(SS.method is None, "METHOD-030 a method name it doesn't know is ignored")
T.xmlFiles[SETTINGS] = g.table({"screenshotStudio.method": "render_jpg", "screenshotStudio.trying": "", "screenshotStudio.crashed": ""})
SS.loadSettings(SS)
check(SS.method == "render_jpg" and SS.renderOk, "METHOD-030 the method is read when the mod loads (a saved render method is safe)")
g = Game(load=False)
g.SS.loadMap(g.SS)
check(g.SS.method is None and g.settings() is None, "METHOD-030 no file: nothing known, nothing written")
SS = g.SS
SS.consoleMethod(SS, "screen")
s = g.settings()
check(s["screenshotStudio.method"] == "screen" and s["screenshotStudio.trying"] == "" and s["screenshotStudio.crashed"] == "",
      "METHOD-030 settings.xml holds method, trying and crashed")

# --- ssMethod
g = Game()
SS = g.SS
SS.consoleMethod(SS, "render_jpg")
check(SS.consoleMethod(SS, "") == "The next shot finds the screenshot method again" and SS.method is None and not SS.renderOk
      and g.settings()["screenshotStudio.method"] == "", "METHOD-040 ssMethod alone forgets and saves")
SS.crashed.render_png = True
check(SS.consoleMethod(SS, "") == "The next shot finds the screenshot method again (without render: it crashed the game)",
      "METHOD-040 ... and says render stays out after a crash")
check(SS.consoleMethod(SS, "render_jpg") == "Screenshot method: render_jpg. If the game crashes on the next shot, it goes back to screen."
      and SS.method == "render_jpg" and not SS.crashed.render_png and not SS.renderOk and g.settings()["screenshotStudio.crashed"] == "",
      "METHOD-041 ssMethod render_jpg: the method, crashed list cleared, on trial")
check(SS.consoleMethod(SS, "screen") == "Screenshot method: screen" and SS.method == "screen", "METHOD-042 ssMethod screen")
check(SS.consoleMethod(SS, "nonsense") == "Unknown method. Use one of: render_png, render_jpg, screen" and SS.method == "screen",
      "METHOD-042 an unknown name: the list, nothing changed")

# --- ssProbe
g = Game(before=RECORD + "function saveScreenshot(p) if p:find('png') then T.files[p] = true else error('no jpg') end end")
SS, T = g.SS, g.T
T.writeFormats = g.table({"png": True, "tga": True})
T.folders = g.table({})
check(SS.consoleProbe(SS) == "Probing; results in the log in 3 seconds", "METHOD-050 the answer")
probe = BASE + "probe/"
r = lua_list(T.renders)
check(T.folders[probe] and [x.fmt for x in r] == ["png", "jpg", "tga", "bmp", "dds", "raw_ldr", "raw_hdr"]
      and [x.path for x in r] == [probe + f for f in ("render_png.png", "render_jpg.jpg", "render_tga.tga", "render_bmp.bmp",
                                                       "render_dds.dds", "render_raw_ldr.ldr", "render_raw_hdr.hdr")],
      f"METHOD-050 one render per format into probe/ ({[x.path for x in r]})")
check(g.settings()["screenshotStudio.trying"] == "render_png", "METHOD-051 the probe's render is guarded")
g.clear_logs()
g.run(2.9)
early = [l for l in g.logs() if "probe " in l]
g.run(0.2)
lines = [l for l in g.logs() if "probe " in l]
check(early == [] and len(lines) == 9, f"METHOD-052 3 s later one line per call ({len(lines)})")
check(any("renderScreenshot png" in l and "call ok, file written" in l for l in lines)
      and any("renderScreenshot jpg" in l and "call ok, file missing" in l for l in lines)
      and any("saveScreenshot .png" in l and "call ok, file written" in l for l in lines)
      and any("saveScreenshot .jpg" in l and "call ERROR, file missing (" in l and "no jpg" in l for l in lines),
      "METHOD-052 the call, ok or ERROR, written or missing, the error")
g.run(7.5)
check(g.settings()["screenshotStudio.trying"] == "" and SS.method is None and not SS.renderOk
      and not any("works and the game is fine" in l for l in g.logs()),
      "METHOD-051 METHOD-021 cleared 10 s later; render isn't proven safe, it isn't the known method")
