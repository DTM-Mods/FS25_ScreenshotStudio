"""Moving to a better place (docs/specs/move.md, MOVE): ssMove, finding a place, ssMove back and ssSpot.
Run by tests/test_screenshot_studio.py."""
import math

from ss_harness import SETTINGS, Game, check, lua_list

HITCH = """
T.hitch = { order = {}, attached = {} }
T.implement.attachedTo = T.tractor
function T.tractor:getAttachedImplements() return T.implement.attachedTo == self and { { object = T.implement, jointDescIndex = 2 } } or {} end
function T.tractor:detachImplementByObject(o, noEvent) table.insert(T.hitch.order, "detach"); o.attachedTo = nil end
function T.tractor:attachImplement(o, input, joint, noEvent, index, lowered, x)
    table.insert(T.hitch.order, "attach"); table.insert(T.hitch.attached, { input, joint, lowered }); if not T.noHitch then o.attachedTo = self end end
T.tractor.spec_attacherJoints = { attacherJoints = { {}, { moveDown = false } } }
function T.implement:getActiveInputAttacherJointDescIndex() return 3 end
function T.implement:getAttacherVehicle() return self.attachedTo end
function T.implement:getRootVehicle() return T.tractor end
T.tractor.components = { { node = T.tractor.rootNode } }
for _, v in ipairs({ T.tractor, T.implement }) do
    v.setAbsolutePosition = function(self, x, y, z, rx, ry, rz, parts)
        table.insert(T.hitch.order, "place")
        for i, c in ipairs(self.components) do local o = T.nodes[c.node]
            o.x, o.y, o.z = parts[i][1][1], parts[i][1][2], parts[i][1][3]; o.rot = { parts[i][2][1], parts[i][2][2], parts[i][2][3] } end
    end
    v.removeFromPhysics = function() table.insert(T.hitch.order, "off") end
    v.addToPhysics = function() table.insert(T.hitch.order, "on") end
end
function overlapBox(x, y, z, rx, ry, rz, ex, ey, ez, cb, target, mask)
    table.insert(T.boxes, { x, y, z, ex, ey, ez })
    for _, o in ipairs(T.obstacles) do
        if math.abs(o.x - x) < ex + o.r and math.abs(o.z - z) < ez + o.r and math.abs(o.y - y) < ey + o.r then target[cb](target, o.id) end
    end
end
T.boxes = {}
"""


def node(g, n):
    o = g.T.nodes[n]
    return (o.x, o.y, o.z)


# --- what moves, the order, the answer
g = Game(before=HITCH)
SS, T, G = g.SS, g.T, g.G
g.clear_logs()
msg = SS.consoleMove(SS)
order = lua_list(T.hitch.order)
check(order == ["detach", "off", "off", "place", "place", "on", "on", "attach"],
      f"MOVE-002 unhitch, physics off, every part placed, physics on, hitch again ({order})")
att = lua_list(lua_list(T.hitch.attached)[0])
check(att == [3, 2, False], f"MOVE-002 hitched again on the same attacher and input joint, lowered as its joint ({att})")
check(msg == "Moved M1240 with 1 hitched 40 m to an open, flat place" and any(msg + ". ssMove back returns it" in l for l in g.logs()),
      f"MOVE-004 MOVE-011 the answer and the log; the nearest place first, 40 m ({msg})")
SS.consoleMove(SS, "back")
g.ex("T.noHitch = true")
msg = SS.consoleMove(SS)
check(msg.endswith("; NOT hitched again: PX150 XL"), f"MOVE-004 an implement that isn't on its vehicle afterwards is named ({msg})")
msg = SS.consoleMove(SS, "back")
check(msg == "Back where it was: M1240; NOT hitched again: PX150 XL", f"MOVE-020 ssMove back names it too ({msg})")
check(SS.consoleMove(SS, "back") == "Nothing moved", "MOVE-020 nothing moved")

# heights and rotation: each part as high above the new ground as before (+0.05), turned by the heading change
g = Game(before=HITCH + """
function getTerrainHeightAtWorldPos(t, x, y, z) if x > 120 or z > 70 or x < 80 or z < 30 then return 110 end return 100 end""")
SS, T, G = g.SS, g.T, g.G
g.ex("T.nodes[T.implement.components[2].node].y = 101")
before = {n: node(g, n) for n in (T.tractor.rootNode, T.implement.components[1].node, T.implement.components[2].node)}
g.ex("function g_localPlayer:getPosition() return 300, 100, -200 end; T.nodes[999] = { x = 0, y = 0, z = 0, dir = { 0, 0, -1 }, rot = { 0, 0, 0 } }")
G.g_cameraManager.active = 999
SS.consoleSpot(SS)                       # facing +z (the camera looks along -Z, its dir is -z here)
msg = SS.consoleMove(SS)
after = {n: node(g, n) for n in before}
t0, i0, i1 = before.values()
t1, j0, j1 = after.values()
check(abs(t1[1] - (110 + 0.05)) < 1e-9 and abs(j1[1] - (111 + 0.05)) < 1e-9, f"MOVE-003 each part as high above the new ground (+0.05 m) ({t1}, {j1})")
turned = math.degrees(math.atan2(j0[0] - t1[0], j0[2] - t1[2])) - math.degrees(math.atan2(i0[0] - t0[0], i0[2] - t0[2]))
dyaw = SS.spots[SS.mapId(SS)].yaw - math.pi / 2          # the spot's heading minus the tractor's (+X)
check(abs(dyaw) > 0.1 and abs((turned - math.degrees(dyaw) + 180) % 360 - 180) < 1e-6 and abs(math.dist(t1[::2], j0[::2]) - math.dist(t0[::2], i0[::2])) < 1e-9,
      f"MOVE-003 the machine turned around its middle by the change of heading, its shape kept ({turned})")
check(abs(T.nodes[T.implement.components[1].node].rot[2] - (1.5 + dyaw)) < 1e-9, "MOVE-003 each part's rotation turned too")
check(msg.endswith("to your spot"), "MOVE-010 the saved spot")

# everything hitched to it and to those, each once
g = Game(before=HITCH)
SS, T = g.SS, g.T
g.ex("""T.trailer = { rootNode = T.newNode(85, 100, 50), components = { { node = T.newNode(85, 100, 50) } } }
function T.trailer:getName() return "Trailer" end
function T.implement:getAttachedImplements() return { { object = T.trailer, jointDescIndex = 1 }, { object = T.trailer, jointDescIndex = 1 } } end""")
vehicles, combos = SS.comboOf(SS, T.tractor)
check([v.getName(v) for v in lua_list(vehicles)] == ["M1240", "PX150 XL", "Trailer"] and len(lua_list(combos)) == 3,
      "MOVE-001 the root, what is hitched to it and to those, each vehicle once")

# a building target, nothing, already moved
g = Game(before=HITCH)
SS, T, G = g.SS, g.T, g.G
g.ex("T.barn = { rootNode = T.newNode(30, 100, 40), customEnvironment = 'FS25_Barn' }; function T.barn:getName() return 'Barn' end;"
     "g_currentMission.placeableSystem.placeables = { T.barn }")
SS.consoleTarget(SS, "barn")
check(SS.consoleMove(SS) == "Buildings stay where they are", "MOVE-001 a building target stays")
SS.consoleTarget(SS, "")
G.g_localPlayer.vehicle = None
check(SS.consoleMove(SS) == "Nothing to move: sit in it or ssTarget it", "MOVE-001 nothing to move")
# a target the player doesn't sit in: walked to it
g.ex("function g_localPlayer:getPosition() return 0, 100, 0 end; g_currentMission.vehicleSystem.vehicles = { T.tractor, T.implement }")
SS.consoleTarget(SS, "px150")
msg = SS.consoleMove(SS)
check(msg.startswith("Moved M1240 with 1 hitched") and T.teleported is not None, "MOVE-005 a moved target you don't sit in: walked to it")

# --- finding a place: 16 directions per ring, flat, not in water, empty
g = Game(before=HITCH)
SS, T, G = g.SS, g.T, g.G
g.ex("""T.tries = {}
function getTerrainHeightAtWorldPos(t, x, y, z) return 100 end
local ov = overlapBox
function overlapBox(x, ...) table.insert(T.tries, { x, select(2, ...) }); return ov(x, ...) end
T.obstacles = {}
for i = 0, 15 do local a = i * 2 * math.pi / 16
  table.insert(T.obstacles, { id = 700 + i, x = 97 + math.sin(a) * 40, y = 103, z = 50 + math.cos(a) * 40, r = 1 }) end""")
msg = SS.consoleMove(SS)
tries = lua_list(T.tries)
check(len(tries) == 17 and msg.endswith("70 m to an open, flat place"), f"MOVE-011 16 directions at 40 m, then 70 m ({len(tries)}, {msg})")
SS.consoleMove(SS, "back")
# the slope rule and the water rule
g = Game(before=HITCH)
SS, T = g.SS, g.T
corners = [(c[1], c[3]) for c in lua_list(SS.cornersOf(SS, SS.comboOf(SS, T.tractor)[0]))]
xs, zs = [c[0] for c in corners], [c[1] for c in corners]
cx, cz = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2
need = math.hypot(max(xs) - min(xs), max(zs) - min(zs)) / 2 + 8
slope = 0.8 + need * 0.02
g.ex(f"""T.cx, T.cz, T.need, T.slope = {cx}, {cz}, {need}, {slope}
T.firstX, T.firstZ = T.cx, T.cz + 40
function getTerrainHeightAtWorldPos(t, x, y, z)
    if math.abs(x - T.firstX) < 0.001 and math.abs(z - (T.firstZ + T.need)) < 0.001 then return 100 + T.bump end
    return 100 end
T.bump = T.slope + 0.01""")
msg = SS.consoleMove(SS)
check(not msg.startswith("Moved M1240 with 1 hitched 40 m") or math.dist(node(g, T.tractor.rootNode)[::2], (cx, cz + 40)) > 5,
      "MOVE-012 a place whose ground varies by more than 0.8 m + 2% of the distance doesn't fit")
SS.consoleMove(SS, "back")
T.bump = slope - 0.01
msg = SS.consoleMove(SS)
check(msg == "Moved M1240 with 1 hitched 40 m to an open, flat place", f"MOVE-012 ... and one within it does ({msg})")
SS.consoleMove(SS, "back")
g.ex("""T.waterAt = {}
g_currentMission.environmentAreaSystem = { getWaterYAtWorldPosition = function(self, x, y, z) table.insert(T.waterAt, { x, z }); return y - 0.19 end }""")
msg = SS.consoleMove(SS)
check(msg == "No open, flat place within 320 m: stand somewhere nice and ssSpot" and len(lua_list(T.waterAt)) == 7 * 16,
      f"MOVE-012 MOVE-013 water less than 0.2 m below: no place anywhere, the answer ({msg})")
check(SS.moved is None, "MOVE-013 nothing moves")
g.ex("g_currentMission.environmentAreaSystem.getWaterYAtWorldPosition = function(self, x, y, z) return y - 0.21 end")
check(SS.consoleMove(SS).endswith("40 m to an open, flat place"), "MOVE-012 water deeper down: fits")
SS.consoleMove(SS, "back")
# the empty box: that distance to every side, 0.4 m to 5.6 m above the ground; the machine itself doesn't count
g.ex("T.boxes = {}; T.obstacles = { { id = 501, x = T.cx, y = 100, z = T.cz + 40, r = 0.1 } }; T.nodeObjects[501] = T.implement")
SS.consoleMove(SS)
b = lua_list(lua_list(T.boxes)[0])
check(abs(b[1] - 103) < 1e-9 and abs(b[3] - need) < 1e-6 and b[4] == 2.6 and abs(b[5] - need) < 1e-6,
      f"MOVE-012 the box: the distance to every side, 3 +- 2.6 m above the ground ({b})")
check(math.dist(node(g, T.tractor.rootNode)[::2], (cx, cz + 40)) < 10, "MOVE-012 the machine itself in the box doesn't count")
SS.consoleMove(SS, "back")

# --- leaving the game moves it back
g = Game(before=HITCH)
SS, T = g.SS, g.T
before = node(g, T.tractor.rootNode)
SS.consoleMove(SS)
moved = node(g, T.tractor.rootNode)
SS.deleteMap(SS)
check(moved != before and node(g, T.tractor.rootNode) == before and SS.moved is None, "MOVE-021 leaving the game moves it back")

# --- ssSpot
g = Game()
SS, T, G = g.SS, g.T, g.G
g.ex("""g_currentMission.missionInfo.mapId = "MapUS"
function g_localPlayer:getPosition() return 12.345, 100, -6.789 end
T.nodes[999] = { x = 0, y = 0, z = 0, dir = { -1, 0, 0 }, rot = { 0, 0, 0 } }""")
G.g_cameraManager.active = 999
msg = SS.consoleSpot(SS)
s = g.settings()
check(msg == "Spot for MapUS saved: ssMove puts machines here, facing the way you look", f"MOVE-030 the answer ({msg})")
check(s["screenshotStudio.spots.spot(0)#map"] == "MapUS" and s["screenshotStudio.spots.spot(0)#x"] == "12.35"
      and s["screenshotStudio.spots.spot(0)#z"] == "-6.79" and s["screenshotStudio.spots.spot(0)#yaw"] == f"{math.pi / 2:.4f}",
      f"MOVE-030 x, z with 2 decimals, the look direction as yaw with 4 ({s['screenshotStudio.spots.spot(0)#yaw']})")
g.ex('g_currentMission.missionInfo.mapId = nil; g_currentMission.missionInfo.mapTitle = "Riverbend"')
check(SS.consoleSpot(SS).startswith("Spot for Riverbend saved"), "MOVE-030 no map id: the map's title")
g.ex("g_currentMission.missionInfo.mapTitle = nil")
check(SS.consoleSpot(SS).startswith("Spot for map saved"), "MOVE-030 neither: map")
check(SS.consoleSpot(SS, "clear") == "No spot on this map: ssMove finds an open, flat place by itself" and SS.spots["map"] is None
      and g.settings()["screenshotStudio.spots.spot(2)#map"] is None, "MOVE-031 ssSpot clear forgets and saves")
# read back when the mod loads
g = Game(load=False)
SS, T = g.SS, g.T
T.xmlFiles[SETTINGS] = g.table({"screenshotStudio.method": "", "screenshotStudio.trying": "", "screenshotStudio.crashed": "",
    "screenshotStudio.spots.spot(0)#map": "A", "screenshotStudio.spots.spot(0)#x": "1.5", "screenshotStudio.spots.spot(0)#z": "2",
    "screenshotStudio.spots.spot(0)#yaw": "0.25",
    "screenshotStudio.spots.spot(1)#map": "B", "screenshotStudio.spots.spot(1)#x": "x", "screenshotStudio.spots.spot(1)#z": "2",
    "screenshotStudio.spots.spot(2)#map": "C", "screenshotStudio.spots.spot(2)#x": "3", "screenshotStudio.spots.spot(2)#z": "4"})
SS.loadMap(SS)
check(SS.spots.A.x == 1.5 and SS.spots.A.z == 2 and SS.spots.A.yaw == 0.25 and SS.spots.B is None and SS.spots.C.yaw == 0,
      "MOVE-032 spots read back; one without a number skipped, a missing yaw is 0")

# --- without a player ssSpot saves nothing
g = Game()
SS = g.SS
g.ex("g_localPlayer = nil")
check(SS.consoleSpot(SS) == "No player" and g.settings() is None and len(list(SS.spots.keys())) == 0,
      "MOVE-033 without a player: No player, nothing saved")

# --- a vehicle the game refuses to place: logged, the rest still moves and is hitched again
g = Game(before=HITCH)
SS, T = g.SS, g.T
g.ex('T.implement.setAbsolutePosition = function() error("stuck in the ground") end')
before = node(g, T.tractor.rootNode)
g.clear_logs()
msg = SS.consoleMove(SS)
check(any("Moving PX150 XL: " in l and "stuck in the ground" in l for l in g.logs()) and node(g, T.tractor.rootNode) != before
      and lua_list(T.hitch.order)[-1] == "attach" and msg.startswith("Moved M1240 with 1 hitched"),
      f"MOVE-006 the refusal is logged; the tractor still moves and the implement is hitched again ({msg})")
