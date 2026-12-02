"""Other mods' drawing (docs/specs/quiet.md, QUIET): muted during a batch, put back, UI shots, ssQuiet and the ModMux
switches. Run by tests/test_screenshot_studio.py."""
from ss_harness import Game, check, lua_list

NAMES = ["renderText", "renderOverlay", "drawFilledRect", "drawDebugLine", "drawDebugPoint", "drawDebugTriangle",
         "drawDebugArrow", "drawDebugAreaRectangle", "renderText3D", "renderTextAtWorldPosition"]
AD = ["addLineTask", "addArrowTask", "addSmallSphereTask", "addMarkerTask", "addCrossTask", "addSphereTask"]

DRAW_ALL = "T.drawCount = 0\n" + "\n".join(f"function {n}() T.drawCount = T.drawCount + 1 end" for n in NAMES)


def draw_all(g):
    g.T.drawCount = 0
    g.ex("for _, n in ipairs({" + ", ".join(f'"{n}"' for n in NAMES) + "}) do _G[n]() end")
    return g.T.drawCount


g = Game(before=DRAW_ALL)
SS, T, G = g.SS, g.T, g.G
SS.consoleMethod(SS, "screen")
check(draw_all(g) == 10, "QUIET-001 before a batch: all ten draw")
g.clear_logs()
SS.consoleShot(SS)
check(draw_all(g) == 0, "QUIET-001 during a batch: none of the ten draws")
log = [l for l in g.logs() if "Quiet:" in l]
check(len(log) == 1 and "drawing functions muted (game's global table, " in log[0] and "mod environments looked at), AutoDrive lines hidden (FS25_AutoDrive)" in log[0],
      f"QUIET-004 the log line, once ({log})")
g.run(2)
check(draw_all(g) == 10, "QUIET-010 after the batch: all ten draw again")
g.clear_logs()
SS.consoleShot(SS)
g.run(2)
check(not any("Quiet:" in l for l in g.logs()), "QUIET-004 only the first time per game")

# AutoDrive's drawing manager: every add*Task, wherever it lives
for where in ("FS25_AutoDrive", "FS25_OtherMod", "global"):
    g = Game()
    SS, T = g.SS, g.T
    SS.consoleMethod(SS, "screen")
    g.ex("T.ad = { n = 0 }\n" + "\n".join(f"function T.ad:{n}() self.n = self.n + 1 end" for n in AD))
    if where == "global":
        g.ex("FS25_AutoDrive = nil; ADDrawingManager = T.ad")
    elif where == "FS25_OtherMod":
        g.ex("FS25_AutoDrive = nil; rawset(FS25_OtherMod, 'ADDrawingManager', T.ad)")
    else:
        g.ex("FS25_AutoDrive.ADDrawingManager = T.ad")
    g.clear_logs()
    SS.consoleShot(SS)
    g.ex("for _, n in ipairs({" + ", ".join(f'"{n}"' for n in AD) + "}) do T.ad[n](T.ad) end")
    muted = T.ad.n
    log = [l for l in g.logs() if "Quiet:" in l][0]
    g.run(2)
    g.ex("for _, n in ipairs({" + ", ".join(f'"{n}"' for n in AD) + "}) do T.ad[n](T.ad) end")
    check(muted == 0 and T.ad.n == 6 and f"AutoDrive lines hidden ({where})" in log,
          f"QUIET-003 AutoDrive's six add*Task do nothing during a batch, found in {where} ({muted}, {T.ad.n})")
g = Game(before="FS25_AutoDrive = nil")
g.SS.consoleMethod(g.SS, "screen")
g.clear_logs()
g.SS.consoleShot(g.SS)
check(any(l.endswith(", no AutoDrive found") for l in g.logs()), "QUIET-004 no AutoDrive found")

# __index tables are followed up to 4 deep
g = Game()
SS, T = g.SS, g.T
SS.consoleMethod(SS, "screen")
g.ex("""T.deep = {}
local t = T.deep
for i = 1, 6 do local nxt = {}; setmetatable(t, { __index = nxt }); t.level = i; T["lvl" .. i] = t; t = nxt end
T.lvl4.renderText = function() T.drawn = T.drawn + 1 end
T.lvl5.renderText = function() T.drawn = T.drawn + 1 end
rawset(FS25_OtherMod, "x", 1)
setmetatable(FS25_OtherMod, { __index = T.deep })""")
SS.consoleShot(SS)
T.drawn = 0
g.ex("T.lvl4.renderText(); T.lvl5.renderText()")
check(T.drawn == 1, f"QUIET-002 the lookup tables are followed up to 4 deep, not further ({T.drawn})")
g.run(2)

# a burst that keeps the HUD mutes nothing
g = Game(before=DRAW_ALL)
SS, T = g.SS, g.T
SS.consoleMethod(SS, "render_png")
SS.renderOk = True
SS.consoleBurst(SS, "1")
check(draw_all(g) == 10 and SS.muted is None, "QUIET-001 a burst that keeps the HUD mutes nothing")
g.run(3)

# --- UI shots: the photographed mod's own copies stay; Gui.draw lets the game's functions through
g = Game(before="""
T.cp = { n = 0 }
FS25_Courseplay = { renderText = function() T.cp.n = T.cp.n + 1 end }
T.mine = { n = 0 }
FS25_Mine = { renderText = function() T.mine.n = T.mine.n + 1 end }
g_modManager = { getActiveMods = function() return { { modName = "FS25_Courseplay" }, { modName = "FS25_Mine" }, { modName = "FS25_AutoDrive" } } end }
T.inMenu = {}
Gui = { update = function() end, draw = function(self)
    local before = T.drawn; renderText(); FS25_Courseplay.renderText(); table.insert(T.inMenu, T.drawn - before) end }""")
SS, T, G = g.SS, g.T, g.G
SS.consoleMethod(SS, "screen")
SS.consoleFolder(SS, "FS25_Mine")
SS.consoleUi(SS, "1")
T.drawn = 0
g.ex("renderText(); FS25_Courseplay.renderText(); FS25_Mine.renderText()")
outside = (T.drawn, T.cp.n, T.mine.n)
G.Gui.draw(G.Gui)
inside = (lua_list(T.inMenu)[-1], T.cp.n)
g.ex("renderText()")
after = T.drawn
check(outside == (0, 0, 1), f"QUIET-020 a UI shot: the game's and other mods' drawing muted, the photographed mod's own kept ({outside})")
check(inside == (1, 0) and after == 1, f"QUIET-020 in Gui.draw the game's functions draw, other mods' copies stay muted, muted again after ({inside}, {after})")
g.run(2)
# an error in the menus: muted again, the error goes on
g = Game(before="Gui = { update = function() end, draw = function(self) renderText(); error('menu broke') end }")
SS, T, G = g.SS, g.T, g.G
SS.consoleMethod(SS, "screen")
SS.consoleUi(SS, "1")
try:
    G.Gui.draw(G.Gui)
    raised = False
except Exception as e:
    raised = "menu broke" in str(e)
T.drawn = 0
g.ex("renderText()")
check(raised and T.drawn == 0, "QUIET-021 an error in the menus: muted again, the error goes on")
g.run(2)
g = Game(before="Gui = { update = function() end, draw = function(self, a) T.guiDraw = a; renderText(); return 'r' end }")
SS, T, G = g.SS, g.T, g.G
T.drawn = 0
check(G.Gui.draw(G.Gui, 5) == "r" and T.guiDraw == 5 and T.drawn == 1, "QUIET-022 outside a UI shot Gui.draw is the game's own")
SS.consoleMethod(SS, "screen")
SS.consoleShot(SS)
T.drawn = 0
G.Gui.draw(G.Gui, 6)
check(T.drawn == 0, "QUIET-022 ... and during another batch it doesn't let anything through")
g.run(2)

# a UI shot of AutoDrive itself: its lines stay
g = Game()
SS, T = g.SS, g.T
SS.consoleMethod(SS, "screen")
SS.consoleFolder(SS, "FS25_AutoDrive")
SS.consoleUi(SS, "1")
g.ex("FS25_AutoDrive.ADDrawingManager:addLineTask()")
lines_ui = g.ev("FS25_AutoDrive.ADDrawingManager.lines")
g.run(2)
SS.consoleFolder(SS, "FS25_Other")
SS.consoleUi(SS, "1")
g.ex("FS25_AutoDrive.ADDrawingManager:addLineTask()")
check(lines_ui == 1 and g.ev("FS25_AutoDrive.ADDrawingManager.lines") == 1,
      "QUIET-020 a UI shot of AutoDrive keeps its lines; of another mod they are muted")
g.run(2)

# --- ssQuiet
g = Game()
SS = g.SS
check(SS.consoleQuiet(SS) == "Other mods' drawing during shots: shown" and SS.consoleQuiet(SS) == "Other mods' drawing during shots: hidden"
      and SS.consoleQuiet(SS, "on") == "Other mods' drawing during shots: hidden", "QUIET-030 alone switches, on hides")

# --- ModMux
g = Game(before="""T.live = {}
g_modMux = { registerLiveSetting = function(s) table.insert(T.live, s) end }
g_i18n = { getText = function(self, key) return "<" .. key .. ">" end }""")
SS, T = g.SS, g.T
live = lua_list(T.live)
check([(s.id, s.modName, s.kind, s.title, s.description) for s in live] == [
    ("screenshotStudio.quiet", "FS25_ScreenshotStudio", "bool", "<ss_liveQuiet>", "<ss_liveQuietDesc>"),
    ("screenshotStudio.avoidObstacles", "FS25_ScreenshotStudio", "bool", "<ss_liveClear>", "<ss_liveClearDesc>")],
    "QUIET-040 two switches on ModMux's LIVE tab, with their texts")
live[0].set(False)
live[1].set(False)
check(SS.quietEnabled is False and SS.avoidObstacles is False and live[0].get() is False and live[1].get() is False,
      "QUIET-040 they set what ssQuiet and ssClear set")
SS.consoleQuiet(SS, "on")
SS.consoleClear(SS, "on")
check(live[0].get() is True and live[1].get() is True, "QUIET-040 and read it")
g = Game(before="g_modMux = { }")
check(g.SS.quietEnabled is True, "QUIET-040 without ModMux nothing is registered (and nothing fails)")
