"""Console, loading and leaving (docs/specs/console.md, CON): the commands, loadMap, deleteMap, ssFolder and the studio
camera. Run by tests/test_screenshot_studio.py."""
import math

from ss_harness import SETTINGS, Game, check, lua_list

COMMANDS = ["ssShot", "ssClear", "ssView", "ssOrbit", "ssUi", "ssBurst", "ssColors", "ssLight", "ssGolden", "ssTarget", "ssList",
            "ssSpot", "ssMove", "ssEnter", "ssMenu", "ssTab", "ssType", "ssClick", "ssKeys", "ssFolder", "ssQuiet", "ssRadius",
            "ssProbe", "ssMethod"]

g = Game(load=False, before="""T.added = {}
function addConsoleCommand(name, desc, fn, target) table.insert(T.added, { name, desc, fn, target }); T.commands[name] = { fn, target } end""")
SS, T = g.SS, g.T
g.clear_logs()
SS.loadMap(SS)
added = [lua_list(a) for a in lua_list(T.added)]
check([a[0] for a in added] == COMMANDS, f"CON-002 the 24 console commands ({[a[0] for a in added]})")
check(all(SS[a[2]] is not None and g.same(a[3], SS) for a in added), "CON-002 each calls its function on the mod")
args = {"ssOrbit": "[count]", "ssUi": "[seconds]", "ssBurst": "[count] [seconds]", "ssColors": "[option name", "ssLight": "[hour]",
        "ssGolden": "[hour]", "ssTarget": "[name]", "ssList": "[name]", "ssSpot": "[clear]", "ssMove": "[back]", "ssEnter": "[name]",
        "ssMenu": "[name]", "ssType": "[text]", "ssShot": "[auto]", "ssRadius": "meters", "ssMethod": "render_png, render_jpg, screen"}
check(all(args[a[0]] in a[1] for a in added if a[0] in args) and all(len(a[1]) > 10 for a in added),
      "CON-002 each has a help text that names its arguments")
check(g.logs()[-1] == "[ScreenshotStudio] Loaded. Right Ctrl + 1 clean shot, 2 orbit, 3 UI shot, 4 light, 5 burst, 6 every color. Method: not found yet",
      f"CON-001 the log line ({g.logs()[-1]})")
g = Game(load=False)
g.T.xmlFiles[SETTINGS] = g.table({"screenshotStudio.method": "screen", "screenshotStudio.trying": "", "screenshotStudio.crashed": "render_png"})
g.SS.loadMap(g.SS)
check(g.logs()[-1].endswith("Method: screen (render crashed the game once: not used)") and g.SS.method == "screen",
      "CON-001 settings.xml read; the method and the crash in the log line")

# words joined
g = Game()
SS, T = g.SS, g.T
check(SS.consoleKeys(SS, "ctrl+f", "big", "pack") == "Keys for the runner to type: ctrl+f big pack", "CON-003 ssKeys joins its words")
g.ex("T.got = {}; function ScreenshotStudio:setTarget(t) T.got.target = t; return '' end; function ScreenshotStudio:listObjects(t) T.got.list = t; return '' end;"
     "function ScreenshotStudio:enter(t) T.got.enter = t; return true, '' end")
SS.consoleTarget(SS, "Big", "Pack")
SS.consoleList(SS, "a", "b")
SS.consoleEnter(SS, "M", "1240")
check((T.got.target, T.got.list, T.got.enter) == ("Big Pack", "a b", "M 1240"), "CON-003 ssTarget, ssList and ssEnter join their words")
g.ex("""InGameMenu = {}; g_gui = { screenControllers = {}, guis = { ["Big Screen"] = {} }, showGui = function(self, n) T.shown = n end }""")
check(SS.consoleMenu(SS, "big", "screen") == "Opened Big Screen", "CON-003 ssMenu joins its words")
g.ex("""g_gui.currentGui = { elements = { { id = "b", text = "My orders", onClickCallback = function() end } } }""")
check(SS.consoleClick(SS, "my", "orders") == "Clicked My orders", "CON-003 ssClick joins its words")
g.ex("""T.page = { subCategoryPaging = { texts = { "Key bindings" }, setState = function() end } }
T.menu = { currentPage = T.page }; g_gui.screenControllers[InGameMenu] = T.menu""")
check(SS.consoleTab(SS, "key", "bindings") == "Tab Key bindings", "CON-003 ssTab joins its words")

# --- leaving
g = Game(before="""T.removedCams = {}
g_cameraManager.removeCamera = function(self, c) T.removedCams[#T.removedCams + 1] = c end
T.deletedNodes = {}
function delete(n) T.deletedNodes[#T.deletedNodes + 1] = n end""")
SS, T, G = g.SS, g.T, g.G
SS.consoleMethod(SS, "screen")
SS.consoleLight(SS, "golden")
g.ex("g_currentMission.vehicleSystem.vehicles = { T.tractor }; g_localPlayer.vehicle = nil")
SS.consoleEnter(SS)
SS.consoleTarget(SS, "m1240")
SS.consoleOrbit(SS)
g.run(3)
cam = SS.camera
T.drawn = 0
SS.deleteMap(SS)
g.ex("renderText()")
check(SS.session is None and len(g.files("orbit_")) >= 1 and g.shot_list("orbit") is not None, "CON-010 a running batch ends (its pictures listed)")
check(T.commands["ssShot"] is None and all(T.commands[c] is None for c in COMMANDS), "CON-010 the commands removed")
check(lua_list(T.removedCams) == [cam] and cam in lua_list(T.deletedNodes) and SS.camera is None, "CON-010 the camera removed and deleted")
check(SS.light is None and SS.autorun is None and SS.autorunChecked is None and SS.pendingCamera is None and SS.target is None
      and T.drawn == 1, "CON-010 light, autorun, pending camera and target forgotten; drawing back")

# --- ssFolder
g = Game()
SS = g.SS
check(SS.consoleFolder(SS, "FS25 Mine") == "Folder: modSettings/FS25_ScreenshotStudio/FS25_Mine" and SS.forcedFolder == "FS25_Mine",
      "CON-020 ssFolder <name>: made safe, the answer")
check(SS.consoleFolder(SS, "") == "Folder: automatic (the mod of the vehicle or building)" and SS.forcedFolder is None,
      "CON-020 ssFolder alone: automatic")
SS.consoleFolder(SS, "Here")
SS.consoleMethod(SS, "screen")
SS.consoleShot(SS)
g.run(2)
check(len(g.files("/Here/clean_")) == 1, "CON-020 the next batch goes there")

# --- the studio camera
g = Game(before="""T.created = {}
local cc = createCamera
function createCamera(name, fov, near, far) table.insert(T.created, { name, fov, near, far }); return cc() end
T.linked = {}
function link(p, c) table.insert(T.linked, { p, c }) end
T.fast = {}
function setFastShadowUpdate(c, on) table.insert(T.fast, { c, on }) end
T.addedCams = {}
g_cameraManager.addCamera = function(self, c, a, b) table.insert(T.addedCams, { c, a, b }) end
local sd = setDirection
function setDirection(n, dx, dy, dz, ux, uy, uz) T.up = { ux, uy, uz }; return sd(n, dx, dy, dz, ux, uy, uz) end""")
SS, T = g.SS, g.T
c1 = SS.getCamera(SS)
c2 = SS.getCamera(SS)
made = lua_list(lua_list(T.created)[0])
check(len(lua_list(T.created)) == 1 and c1 == c2, "CON-030 created once")
check(made[0] == "screenshotStudioCamera" and abs(made[1] - math.radians(40)) < 1e-12 and made[2] == 0.15 and made[3] == 10000,
      f"CON-030 40 degrees, near 0.15, far 10,000 ({made})")
check(lua_list(lua_list(T.linked)[0]) == [0, c1] and lua_list(lua_list(T.fast)[0]) == [c1, True]
      and lua_list(lua_list(T.addedCams)[0])[0] == c1 and lua_list(lua_list(T.addedCams)[0])[2] is False,
      "CON-030 linked to the root, fast shadows, added to the camera manager")
g.ex("setFastShadowUpdate = nil")
SS.camera = None
check(SS.getCamera(SS) is not None, "CON-030 without fast shadow updates it still works")
SS.placeCamera(SS, 10, 20, 30, 10, 20, 40)
n = T.nodes[SS.camera]
check((n.x, n.y, n.z) == (10, 20, 30) and lua_list(n.dir) == [0, 0, -10] and lua_list(T.up) == [0, 1, 0],
      "CON-030 placed at its position, its -Z toward the target, up being up")
