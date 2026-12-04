"""What is photographed (docs/specs/targets.md, TGT): the vehicle group, on foot, ssTarget, ssList, the folder, views
of a target and ssEnter. Run by tests/test_screenshot_studio.py."""
import math

from ss_harness import BASE, Game, check, lua_list, pos_of


# --- the group
g = Game()
SS, T, G = g.SS, g.T, g.G
grp = SS.getVehicleGroup(SS)
check(g.same(grp.root, T.tractor) and len(lua_list(grp.list)) == 2 and g.same(grp.list[1], T.tractor) and g.same(grp.list[2], T.implement),
      "TGT-001 the group: the root first, then its children, each once (the root is also in its child list)")
g.ex("function T.tractor:getChildVehicles() return { [T.implement] = true } end")
grp = SS.getVehicleGroup(SS)
check(len(lua_list(grp.list)) == 2 and g.same(grp.list[2], T.implement), "TGT-001 a table keyed by vehicle works too")
g.ex("""G1 = T.newNode(0, 100, 0)
T.cart = { rootNode = T.newNode(80, 100, 50), customEnvironment = "FS25_Cart" }
function T.cart:getName() return "Cart" end
function T.cart:getRootVehicle() return T.tractor end
function T.tractor:getChildVehicles() return { T.tractor, T.implement, T.cart } end
g_localPlayer.vehicle = T.cart""")
grp = SS.getVehicleGroup(SS)
check(g.same(grp.root, T.tractor) and len(lua_list(grp.list)) == 3, "TGT-001 sitting in an attached vehicle: the group of its root")
check(g.same(grp.subject, T.cart) and grp.what == "M1240", "TGT-002 the last attached mod vehicle is the subject; what is the root's name")
g.ex("T.tractor.customEnvironment = 'FS25_Tractor'; function T.tractor:getChildVehicles() return { T.tractor } end")
grp = SS.getVehicleGroup(SS)
check(g.same(grp.subject, T.tractor), "TGT-002 no attached mod vehicle: the root (from a mod) itself")
g.ex("T.tractor.customEnvironment = nil")
grp = SS.getVehicleGroup(SS)
check(g.same(grp.subject, T.tractor) and SS.getCurrentModName(SS) == "basegame", "TGT-002 TGT-030 a base-game root alone: itself, folder basegame")
g.ex("T.cart.customEnvironment = nil; function T.tractor:getChildVehicles() return { T.tractor, T.implement, T.cart } end")
grp = SS.getVehicleGroup(SS)
check(g.same(grp.subject, T.implement), "TGT-002 a base-game vehicle hitched last isn't the subject: the last one from a mod is")

# names
g = Game()
SS, T, G = g.SS, g.T, g.G
g.ex("""T.anon = { rootNode = T.newNode(10, 100, 0), customEnvironment = "FS25_Anon" }
T.broken = { rootNode = T.newNode(12, 100, 0), customEnvironment = "FS25_Broken" }
function T.broken:getName() error("no name") end
T.shed = { rootNode = T.newNode(14, 100, 0), customEnvironment = "FS25_Shed" }
g_currentMission.vehicleSystem.vehicles = { T.anon, T.broken }
g_currentMission.placeableSystem.placeables = { T.shed }
g_localPlayer.vehicle = nil""")
g.clear_logs()
SS.consoleList(SS)
lines = [l for l in g.logs() if " m  " in l]
check(any("vehicle  vehicle (FS25_Anon)" in l for l in lines) and any("vehicle  vehicle (FS25_Broken)" in l for l in lines)
      and any("building building (FS25_Shed)" in l for l in lines), f"TGT-003 no name or a failing one: vehicle / building ({lines})")

# --- on foot
def foot(buildings, vehicles=""):
    g = Game()
    g.ex(f"""g_localPlayer.vehicle = nil
function g_localPlayer:getPosition() return 0, 100, 0 end
g_currentMission.placeableSystem.placeables = {{ {buildings} }}
g_currentMission.vehicleSystem.vehicles = {{ {vehicles} }}""")
    return g


def bld(x, mod=None, name="b"):
    env = f'customEnvironment = "{mod}", ' if mod else ""
    return f'setmetatable({{ rootNode = T.newNode({x}, 100, 0), {env}n = "{name}" }}, {{ __index = {{ getName = function(s) return s.n end }} }})'


g = foot(bld(60, None, "base60") + ", " + bld(100, "FS25_M", "mod100"))
check(g.SS.getOrbitTarget(g.SS).what == "mod100", "TGT-010 a base-game building counts 50 m farther: the mod one at 100 m wins over 60 m")
g = foot(bld(40, None, "base40") + ", " + bld(100, "FS25_M", "mod100"))
check(g.SS.getOrbitTarget(g.SS).what == "base40", "TGT-010 ... but not over one at 40 m (90 < 100)")
g = foot(bld(101, None, "base101"))
check(g.SS.getOrbitTarget(g.SS) is None, "TGT-010 a base-game building at 101 m counts as 151: none")
g = foot(bld(149, "FS25_M", "mod149"))
check(g.SS.getOrbitTarget(g.SS).what == "mod149", "TGT-010 a mod building at 149 m")
g = foot(bld(151, "FS25_M", "mod151"))
check(g.SS.getOrbitTarget(g.SS) is None, "TGT-010 none under 150 m: nothing")


def veh(x, mod=None, cfg=True, pallet=False, name="v"):
    parts = [f"rootNode = T.newNode({x}, 100, 0)", f'n = "{name}"']
    if mod:
        parts.append(f'customEnvironment = "{mod}"')
    if cfg:
        parts.append('configFileName = "px150xl.xml"')
    if pallet:
        parts.append("isPallet = true")
    return "setmetatable({ " + ", ".join(parts) + " }, { __index = { getName = function(s) return s.n end } })"


g = foot("", ", ".join([veh(5, pallet=True, name="pallet"), veh(6, cfg=False, name="nocfg"), veh(10, None, name="base10"),
                        veh(39, "FS25_M", name="mod39")]))
check(g.SS.getColorVehicle(g.SS).n == "mod39", "TGT-011 pallets and vehicles without a config file are skipped; mods first (39 < 10 + 50)")
g = foot("", veh(41, "FS25_M", name="mod41") + ", " + veh(30, None, name="base30"))
check(g.SS.getColorVehicle(g.SS).n == "base30", "TGT-011 within 40 m only (real distance), a base-game one when no mod one is near")
g = foot("", veh(41, "FS25_M"))
g.clear_logs()
check(g.SS.consoleColors(g.SS) == "Not possible (see log)" and g.notes()[-1] == "Screenshot Studio: sit in the vehicle or stand next to it"
      and any("Every color: no vehicle (sit in it, or stand within 40 m)" in l for l in g.logs()),
      "TGT-011 none: the notification and the log")

# --- ssTarget and ssList
g = Game()
SS, T, G = g.SS, g.T, g.G
g.ex("""local function v(x, name, mod, file)
    local o = { rootNode = T.newNode(x, 100, 0), customEnvironment = mod, configFileName = file, n = name }
    function o:getName() return self.n end
    return o
end
T.b1 = v(20, "Big Baler", "FS25_Bale", "data/vehicles/baler/bigBaler.xml")
T.b2 = v(40, "Small Baler", nil, "data/vehicles/small.xml")
T.gone = v(5, "Baler Gone", "FS25_Gone", nil); T.gone.isDeleted = true
T.pal = v(6, "Baler Pallet", nil, nil); T.pal.isPallet = true
g_currentMission.vehicleSystem.vehicles = { T.b1, T.b2, T.gone, T.pal }
g_currentMission.placeableSystem.placeables = {}
function g_localPlayer:getPosition() return 0, 100, 0 end""")
check(SS.consoleTarget(SS, "BALER") == "Target: vehicle Big Baler (FS25_Bale, 20 m) (1 more match; the nearest wins: ssList BALER)",
      f"TGT-020 any case, the nearest wins, deleted vehicles and pallets left out, the answer ({SS.consoleTarget(SS, 'BALER')})")
check(SS.consoleTarget(SS, "bigbaler.xml").startswith("Target: vehicle Big Baler") and SS.consoleTarget(SS, "data/vehicles") .startswith("Nothing"),
      "TGT-020 the XML file name without its folder")
check(SS.consoleTarget(SS, "small").startswith("Target: vehicle Small Baler (basegame, 40 m)"), "TGT-020 a base-game vehicle: basegame")
g.ex("""for i = 1, 10 do local o = { rootNode = T.newNode(100 + i, 100, 0), n = "Thing" .. i }
function o:getName() return self.n end; table.insert(g_currentMission.vehicleSystem.vehicles, o) end""")
g.clear_logs()
before = SS.target
check(SS.consoleTarget(SS, "zebra") == "Nothing called 'zebra'. ssList shows the names near you." and g.same(SS.target, before),
      "TGT-021 nothing matches: the answer, the target kept")
near = [l for l in g.logs() if "Nearest:" in l][0]
check(near.count(" m)") == 8 and "Big Baler (FS25_Bale, 20 m)" in near and "Thing8" not in near,
      f"TGT-021 the log names the 8 nearest ({near})")
g.clear_logs()
check(SS.consoleList(SS, "thing") == "10 found; ssTarget <part of a name> picks one", "TGT-026 ssList <text>: everything by name")
lines = [l for l in g.logs() if " m  " in l]
check(lines[0] == "[ScreenshotStudio]   101 m  vehicle  Thing1 (basegame)", f"TGT-026 the line format ({lines[0]!r})")
g.ex("""for i = 1, 39 do local o = { rootNode = T.newNode(200 + i, 100, 0), n = "Far" .. i }
function o:getName() return self.n end; table.insert(g_currentMission.vehicleSystem.vehicles, o) end""")
g.clear_logs()
check(SS.consoleList(SS, "a") == "41 found (first 40 listed); ssTarget <part of a name> picks one"
      and len([l for l in g.logs() if " m  " in l]) == 40, "TGT-026 at most 40 lines")
g.clear_logs()
msg = SS.consoleList(SS)
lines = [l for l in g.logs() if " m  " in l]
check(msg.startswith("12 found") and all(int(l.split()[1]) <= 150 for l in lines), f"TGT-026 ssList alone: within 150 m ({msg})")
check(SS.consoleList(SS, "zebra") == "Nothing called 'zebra'", "TGT-026 nothing by that name")
g.ex("g_currentMission.vehicleSystem.vehicles = {}")
check(SS.consoleList(SS) == "Nothing within 150 m", "TGT-026 nothing near")
SS.consoleTarget(SS, "")
check(SS.consoleTarget(SS, "") == "Target: what you sit in, or the nearest building/vehicle" and SS.target is None,
      "TGT-022 ssTarget alone drops the target")

# gone
g = Game()
SS, T, G = g.SS, g.T, g.G
g.ex("""T.baler = { rootNode = T.newNode(300, 100, 300), customEnvironment = "FS25_Krone" }
function T.baler:getName() return "Krone" end
g_currentMission.vehicleSystem.vehicles = { T.baler }""")
SS.consoleTarget(SS, "krone")
g.ex("T.baler.rootNode = nil")
g.clear_logs()
check(SS.getCurrentModName(SS) == "FS25_PX150XL"
      and any("Target Krone is gone (sold or deleted): back to what you sit in or stand next to" in l for l in g.logs()),
      "TGT-023 a target without its node is dropped with the log line")

# a building target: colors refused; the folder and what of a building
g = Game()
SS, T, G = g.SS, g.T, g.G
g.ex("""T.barn = { rootNode = T.newNode(30, 100, 40), customEnvironment = "FS25_Barn" }
function T.barn:getName() return "Barn" end
g_currentMission.placeableSystem.placeables = { T.barn }""")
SS.consoleTarget(SS, "barn")
g.clear_logs()
check(SS.consoleColors(SS) == "Not possible (see log)" and any("Every color: the target Barn is a building, it has no colors" in l for l in g.logs()),
      "TGT-025 every color refuses a building, with the log line")
check(SS.getCurrentModName(SS) == "FS25_Barn" and SS.getCurrentWhat(SS) == "Barn", "TGT-030 TGT-031 a building target's mod and name")
SS.consoleMethod(SS, "screen")
SS.consoleShot(SS)
g.run(4)
lst = g.shot_list("clean")
check(len(g.files(BASE + "FS25_Barn/clean_")) == 1 and lst["shots#what"] == "Barn", "TGT-030 TGT-031 the clean shot of a building target")
# without test areas: a hero view, 35 degrees off its front, 10 up, 2.4 x radius
cam = pos_of(SS.targetCamera(SS))
dx, dy, dz = cam[0] - 30, cam[1] - 103, cam[2] - 40
dist = math.hypot(dx, dz)
check(abs(dist - 18 * 2.4) < 1e-6 and abs(math.degrees(math.atan2(dx, dz)) - 35) < 1e-6 and abs(math.degrees(math.atan2(dy, dist)) - 10) < 1e-6
      and cam[3:] == (30, 103, 40), f"TGT-040 a building without test areas: 35 degrees off the front, 10 up, 2.4 x radius ({cam})")
SS.consoleRadius(SS, "2")
cam = pos_of(SS.targetCamera(SS))
check(abs(math.hypot(cam[0] - 30, cam[2] - 40) - 7) < 1e-6, "TGT-040 ... at least 7 m")
# misc: on foot with nothing near
g = Game()
g.ex("g_localPlayer.vehicle = nil")
check(g.SS.getCurrentModName(g.SS) == "misc" and g.SS.getCurrentWhat(g.SS) is None, "TGT-030 nothing photographed: misc")

# --- ssEnter
g = Game()
SS, T, G = g.SS, g.T, g.G
g.ex("""T.requests = 0
local req = g_localPlayer.requestToEnterVehicle
function g_localPlayer:requestToEnterVehicle(v) T.requests = T.requests + 1; return req(self, v) end
g_currentMission.vehicleSystem.vehicles = { T.tractor, T.implement }""")
SS.consoleEnter(SS)
check(T.requests == 0, "TGT-054 already in it: no new request to enter")
G.g_localPlayer.vehicle = None
check(SS.consoleEnter(SS).startswith("Getting into M1240 (") and T.requests == 1, "TGT-050 ssEnter alone: the nearest vehicle you can enter")
check(SS.consoleEnter(SS, "nope") == "No vehicle called nope", "TGT-050 none with that name")
g.ex("g_currentMission.vehicleSystem.vehicles = {}")
G.g_localPlayer.vehicle = None
check(SS.consoleEnter(SS) == "No vehicle", "TGT-050 none at all")
g.ex("g_localPlayer.requestToEnterVehicle = nil")
check(SS.consoleEnter(SS) == "No player", "TGT-054 without a player: No player")
# 2 s later: the engine and the first outside camera
g = Game()
SS, T, G = g.SS, g.T, g.G
g.ex("g_currentMission.vehicleSystem.vehicles = { T.tractor }; g_localPlayer.vehicle = nil")
SS.consoleEnter(SS)
g.run(1.9)
early = (T.tractor.motorOn, T.tractor.camIndex)
g.run(0.2)
check(early == (None, None) and T.tractor.motorOn is True and T.tractor.camIndex == 2,
      "TGT-053 2 s after: engine started, the first outside camera")
# walking to a target without a seat: 60 m out at ssView's angle, 0.2 m above the ground
g = Game()
SS, T, G = g.SS, g.T, g.G
g.ex("""T.roller = { rootNode = T.newNode(400, 100, 400), customEnvironment = "FS25_Roller", size = { length = 6, width = 4, height = 2 } }
function T.roller:getName() return "Roller" end
g_currentMission.vehicleSystem.vehicles = { T.tractor, T.roller }""")
SS.consoleTarget(SS, "roller")
SS.consoleView(SS, "90")
t = SS.getOrbitTarget(SS)
msg = SS.consoleEnter(SS)
tp = lua_list(T.teleported)
ang = math.degrees(math.atan2(tp[0] - t.x, tp[2] - t.z)) - math.degrees(t.yaw)
check(msg == "Walking to Roller: on foot 60 m from it (it has no seat), so its detail loads" and G.g_localPlayer.vehicle is None
      and abs(math.hypot(tp[0] - t.x, tp[2] - t.z) - 60) < 1e-6 and abs(ang - 90) < 1e-6 and abs(tp[1] - 100.2) < 1e-9,
      f"TGT-052 out of the vehicle, 60 m out at ssView's angle, 0.2 m above the ground ({msg}, {ang})")

# --- the game refuses: getting in, walking to a target
g = Game()
SS, T, G = g.SS, g.T, g.G
g.ex("""g_currentMission.vehicleSystem.vehicles = { T.tractor }; g_localPlayer.vehicle = nil
function g_localPlayer:requestToEnterVehicle(v) error("seat taken") end""")
msg = SS.consoleEnter(SS)
check(msg.startswith("Getting in failed: ") and "seat taken" in msg and G.g_localPlayer.vehicle is None and SS.pendingCamera is None,
      f"TGT-055 the game refuses to let the player in ({msg})")
g = Game()
SS, T, G = g.SS, g.T, g.G
g.ex("""T.roller = { rootNode = T.newNode(400, 100, 400), customEnvironment = "FS25_Roller", size = { length = 6, width = 4, height = 2 } }
function T.roller:getName() return "Roller" end
g_currentMission.vehicleSystem.vehicles = { T.tractor, T.roller }
g_localPlayer.vehicle = nil
function g_localPlayer:teleportTo() error("no ground") end""")
SS.consoleTarget(SS, "roller")
msg = SS.consoleEnter(SS)
check(msg.startswith("Getting to the target failed: ") and "no ground" in msg, f"TGT-055 the game refuses the move ({msg})")
g.ex("g_localPlayer.teleportTo = nil")
msg = SS.consoleEnter(SS)
check(msg == "Getting to the target failed: no teleportTo", f"TGT-055 no way to move the player ({msg})")
target = SS.getTarget(SS)
g.ex("g_localPlayer = nil")
r = SS.walkToTarget(SS, target)
check(tuple(r) == (False, "Can't get to the target"), f"TGT-055 without a player ({r})")

# deleted buildings and vehicles are passed over on foot
g = foot(bld(20, "FS25_M", "gone20") + ", " + bld(60, "FS25_M", "mod60"))
g.ex("g_currentMission.placeableSystem.placeables[1].isDeleted = true")
check(g.SS.getOrbitTarget(g.SS).what == "mod60", "TGT-012 the orbit passes over a deleted building")
g = foot("", veh(5, "FS25_M", name="gone5") + ", " + veh(20, "FS25_M", name="mod20"))
g.ex("g_currentMission.vehicleSystem.vehicles[1].isDeleted = true")
check(g.SS.getColorVehicle(g.SS).n == "mod20", "TGT-012 every color passes over a deleted vehicle")
