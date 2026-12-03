"""Framing (docs/specs/framing.md, FRAME): boxes, reach points, the framed view, obstacles and trees, ssView, ssClear,
orbit positions and buildings. Run by tests/test_screenshot_studio.py."""
import math

from ss_harness import Game, check, lua_list, pos_of

FOV = 40


def corners(t):
    return sorted(tuple(round(c[i], 6) for i in (1, 2, 3)) for c in lua_list(t))


def frame_fill(pos, pts):
    """The largest share of the half-picture any point takes, seen from pos."""
    cx, cy, cz, tx, ty, tz = pos
    f = [tx - cx, ty - cy, tz - cz]
    n = math.sqrt(sum(a * a for a in f)); f = [a / n for a in f]
    r = [f[2], 0.0, -f[0]]; n = math.hypot(r[0], r[2]); r = [r[0] / n, 0.0, r[2] / n]
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    tv = math.tan(math.radians(FOV) / 2); th = tv * 16 / 9
    worst = 0
    for c in pts:
        v = [c[0] - cx, c[1] - cy, c[2] - cz]
        z = sum(a * b for a, b in zip(v, f))
        worst = max(worst, abs(sum(a * b for a, b in zip(v, r))) / z / th, abs(sum(a * b for a, b in zip(v, u))) / z / tv)
    return worst


# --- boxes
g = Game()
SS, T = g.SS, g.T
g.ex("T.plain = { rootNode = T.newNode(10, 100, 20) }")
check(corners(SS.boxCorners(SS, T.plain)) == sorted((10 + x, 100 + y, 20 + z) for x in (-1.5, 1.5) for y in (0, 3) for z in (-2, 2)),
      "FRAME-001 no size: 3 m wide, 4 m long, 3 m high around the root")
g.ex("T.sized = { rootNode = T.newNode(0, 100, 0), size = { width = 2, length = 6, height = 1, widthOffset = 1, lengthOffset = -1, heightOffset = 0.5 } }")
check(corners(SS.boxCorners(SS, T.sized)) == sorted((1 + x, 100.5 + y, -1 + z) for x in (-1, 1) for y in (0, 1) for z in (-3, 3)),
      "FRAME-001 the size with its offsets")
g.ex("""T.parts = { rootNode = T.newNode(0, 100, 0), size = { height = 5 }, components = { { node = T.newNode(7, 101, 0) } },
    spec_workArea = { workAreas = { { start = T.newNode(-6, 100, 0), width = T.newNode(6, 100, 0), height = T.newNode(0, 100, 2) } } } }
T.low = { rootNode = T.newNode(0, 100, 0), size = { height = 1.5 }, components = { { node = T.newNode(3, 100, 0) } } }""")
pts = sorted(tuple(p[i] for i in (1, 2, 3)) for p in lua_list(SS.reachPoints(SS, T.parts)))
check(pts == sorted([(-6, 100, 0), (-6, 103, 0), (6, 100, 0), (6, 103, 0), (0, 100, 2), (0, 103, 2), (7, 101, 0), (7, 104, 0)]),
      f"FRAME-002 work area nodes and components, each also 3 m up ({pts})")
pts = sorted(tuple(p[i] for i in (1, 2, 3)) for p in lua_list(SS.reachPoints(SS, T.low)))
check(pts == [(3, 100, 0), (3, 101.5, 0)], "FRAME-002 up to the vehicle's height when lower than 3 m")
g.ex("function T.parts:getIsUnfolded() return false end")
check(len(lua_list(SS.reachPoints(SS, T.parts))) == 2, "FRAME-002 folded: only the components")
g.ex("function T.parts:getIsUnfolded() error('?') end")
check(len(lua_list(SS.reachPoints(SS, T.parts))) == 8, "FRAME-002 a vehicle that can't tell counts as unfolded")
both = len(lua_list(SS.cornersOf(SS, g.table({1: T.plain, 2: T.low}))))
check(both == 8 + 0 + 8 + 2, f"FRAME-003 a group: the boxes and reach points of all its vehicles ({both})")

# --- the framed view
g = Game()
SS, T, G = g.SS, g.T, g.G
pts = [(0, 100, 0), (0, 100.1, 0)]
cam, d = SS.frameCamera(SS, g.table({1: g.table({1: 0, 2: 100, 3: 0}), 2: g.table({1: 0, 2: 100.1, 3: 0})}), 0, 12)
check(abs(d - 4) < 1e-9, f"FRAME-010 at least 4 m away ({d})")
c3 = g.table({i + 1: g.table({1: x, 2: y, 3: z}) for i, (x, y, z) in enumerate([(-5, 100, -2), (5, 100, -2), (-5, 103, 2), (5, 103, 2)])})
cam, d = SS.frameCamera(SS, c3, math.radians(35), 12)
p = pos_of(cam)
check(p[3:] == (0, 101.5, 0), "FRAME-010 aims at the middle of the points")
fill = frame_fill(p, [(-5, 100, -2), (5, 100, -2), (-5, 103, 2), (5, 103, 2)])
check(abs(fill - 0.85) < 1e-6, f"FRAME-010 the outermost point at 85% (16:9, 40 degrees up and down) ({fill})")
el = math.degrees(math.atan2(p[1] - p[4], math.hypot(p[0], p[2])))
check(abs(el - 12) < 1e-6 and abs(math.degrees(math.atan2(p[0], p[2])) - 35) < 1e-6, "FRAME-010 from the given angle and elevation")
g.ex("function getTerrainHeightAtWorldPos() return 140 end")
cam, d = SS.frameCamera(SS, c3, 0, 12)
check(abs(pos_of(cam)[1] - 141.2) < 1e-9, "FRAME-010 never lower than 1.2 m above the ground")
g.ex("function getTerrainHeightAtWorldPos() return 100 end")
check(SS.consoleView(SS, "-35", "20", "2") == "View for colors and auto shots: -35 degrees off the front, 20 degrees up, 2 times as far (more around it)",
      "FRAME-011 ssView's answer")
check(SS.consoleView(SS, "90") == "View for colors and auto shots: 90 degrees off the front, 20 degrees up" and SS.viewDistance is None,
      "FRAME-011 the elevation is kept when not given")
check(SS.consoleView(SS, "") == "View for colors and auto shots: 35 degrees off the front, 12 degrees up", "FRAME-011 ssView alone: the defaults")

# --- rays: 27 points, stopping 0.8 m before the box, the mask
g = Game()
SS, T = g.SS, g.T
g.ex("""T.rays = {}
function raycastClosest(x, y, z, dx, dy, dz, maxDist, cb, target, mask)
    table.insert(T.rays, { x + dx * maxDist, y + dy * maxDist, z + dz * maxDist, maxDist, mask, dx, dy, dz })
end
overlapBox = nil""")
def mkbox(g):
    return g.table({1: g.table({1: -1, 2: 100, 3: -1}), 2: g.table({1: 1, 2: 102, 3: 1})})


def entry(o, d, lo, hi):
    tmin, tmax = 0, math.inf
    for i in range(3):
        if abs(d[i]) < 1e-9:
            continue
        t1, t2 = sorted(((lo[i] - o[i]) / d[i], (hi[i] - o[i]) / d[i]))
        tmin, tmax = max(tmin, t1), min(tmax, t2)
    return tmin


box = mkbox(g)
SS.isClear(SS, g.table({1: 20, 2: 101, 3: 0}), box, g.table({}))
rays = lua_list(T.rays)
check(len(rays) == 27, f"FRAME-020 27 rays ({len(rays)})")
ok_stop = True
for r in rays:
    end = (r[1], r[2], r[3])
    dist = r[4]
    d = [(end[i] - (20, 101, 0)[i]) / dist for i in range(3)]
    ok_stop &= abs(dist - (entry((20, 101, 0), d, (-1, 100, -1), (1, 102, 1)) - 0.8)) < 1e-6
check(ok_stop, "FRAME-020 each stops 0.8 m before it enters the box")
check(all(r[5] == 63 for r in rays), "FRAME-021 default, tree, dynamic object, vehicle, building, static object; not the terrain")
def aimed_heights(rays):
    """The height of the point each ray aims at (the points sit at x and z of -1, 0 or 1; the camera at 20, 101, 0)."""
    out = set()
    for r in rays:
        dx, dy, dz = r[6], r[7], r[8]
        for xv in (1, 0, -1):                     # the nearest x first: the first that fits is the point
            t = (xv - 20) / dx
            if any(abs(dz * t - zv) < 1e-6 for zv in (-1, 0, 1)):
                out.add(round(101 + dy * t, 6))
                break
    return sorted(out)


lows = aimed_heights(rays)
T.rays = g.table({})
SS.isClear(SS, g.table({1: 20, 2: 101, 3: 0}), g.table({1: g.table({1: -1, 2: 100, 3: -1}), 2: g.table({1: 1, 2: 105, 3: 1})}), g.table({}))
tall = aimed_heights(lua_list(T.rays))
check(abs(lows[0] - 100.4) < 1e-6 and abs(tall[0] - 100.5) < 1e-6,
      f"FRAME-020 the lowest points raised by 20% of the height (2 m: 0.4), at most 0.5 m (5 m: 0.5) ({lows[0]}, {tall[0]})")

# what is in the way, named
g = Game()
SS, T = g.SS, g.T
box = mkbox(g)
g.ex("""function getName(id) return "lamp post" end
T.obstacles = { { id = 77, x = 10, y = 101, z = 0, r = 1 } }""")
ok, what = SS.isClear(SS, g.table({1: 20, 2: 101, 3: 0}), box, g.table({}))
check(ok is False and what.startswith("something ('lamp post', ") and what.endswith(" m from the camera)"),
      f"FRAME-023 something unknown is named by its node ({what})")
g.ex("T.nodeObjects[77] = T.tractor")
ok, what = SS.isClear(SS, g.table({1: 20, 2: 101, 3: 0}), box, g.table({}))
g.ex("function T.tractor:getRootVehicle() return self end")
ok2, what2 = SS.isClear(SS, g.table({1: 20, 2: 101, 3: 0}), box, g.table({}))
check(what2 == "M1240", f"FRAME-023 a vehicle by its name ({what2})")
g.ex("T.nodeObjects[77] = T.implement; function T.implement:getRootVehicle() return T.tractor end")
check(SS.isClear(SS, g.table({1: 20, 2: 101, 3: 0}), box, g.table({})) is not True
      and SS.isClear(SS, g.table({1: 20, 2: 101, 3: 0}), box, g.ev("{ [T.tractor] = true }")) is True,
      "FRAME-020 a hit on a part whose root vehicle is photographed is not in the way")
check(SS.isClear(SS, g.table({1: 20, 2: 101, 3: 0}), box, g.ev("{ [T.implement] = true }")) is True,
      "FRAME-020 ... nor a hit on the photographed vehicle itself")
check(g.ev("ScreenshotStudio.subjectSet({ T.tractor })[T.implement]") is True
      and g.ev("ScreenshotStudio.subjectSet({ T.implement })[T.tractor]") is True,
      "FRAME-020 the photographed set holds the attached vehicles and the root too")

# trees: overlapBox every 4.5 m from 1 m out up to 4.5 m before the box
g = Game()
SS, T = g.SS, g.T
box = mkbox(g)
g.ex("""T.boxes = {}
raycastClosest = nil
function overlapBox(x, y, z, rx, ry, rz, ex, ey, ez, cb, target, mask)
    table.insert(T.boxes, { x, ex, ey, ez, mask })
    if T.treeAt and math.abs(x - T.treeAt) < 0.01 then target[cb](target, 900) end
end""")
check(SS.isClear(SS, g.table({1: 30, 2: 101, 3: 0}), box, g.table({})) is True, "FRAME-022 no trunk: clear")
xs = [round(b[1], 3) for b in lua_list(T.boxes)]
check(xs == [29, 24.5, 20, 15.5, 11, 6.5] and all(b[2] == 4.5 and b[3] == 4.5 and b[4] == 4.5 and b[5] == 2 for b in lua_list(T.boxes)),
      f"FRAME-022 from 1 m out every 4.5 m up to 4.5 m before the box, 4.5 m around, the tree flag ({xs})")
T.treeAt = 20
ok, what = SS.isClear(SS, g.table({1: 30, 2: 101, 3: 0}), box, g.table({}))
check(ok is False and what == "trees (10 m from the camera)", f"FRAME-022 a trunk found: trees ({what})")

# the other angles, in turn
g = Game()
SS, T = g.SS, g.T
g.ex("""T.angles = {}
local frame = ScreenshotStudio.frameCamera
function ScreenshotStudio:frameCamera(c, angle, el) table.insert(T.angles, angle); return frame(self, c, angle, el) end
function ScreenshotStudio:isClear() return false, "a wall" end""")
g.clear_logs()
front = SS.viewOf(SS, T.implement)
yaw = math.atan2(*lua_list(g.ev("{localDirectionToWorld(T.implement.rootNode, 0, 0, 1)}"))[0:3:2])
tried = [round(math.degrees(a - yaw), 6) for a in lua_list(T.angles)]
check(tried == [round(35 * f, 6) for f in (1, -1, 1.6, -1.6, 0.45, -0.45, 2.6, -2.6, 4.1, -4.1)],
      f"FRAME-024 the angles tried in turn ({tried})")
check(any("View of PX150 XL: a wall in the way from every side; taken anyway" in l for l in g.logs()),
      "FRAME-024 all blocked: the log says so")
first = pos_of(front)
T.angles = g.table({})
g.ex("function ScreenshotStudio:isClear() T.n = (T.n or 0) + 1; return T.n > 3, 'a van' end")
g.clear_logs()
SS.viewOf(SS, T.implement)
check(any("View of PX150 XL: a van in the way at 35 degrees, taken from -56" in l for l in g.logs()),
      f"FRAME-024 the first clear angle is used and logged ({[l for l in g.logs() if 'View of' in l]})")
g.ex("function ScreenshotStudio:isClear() return false, 'a wall' end")
SS.consoleView(SS, "20")
T.angles = g.table({})
g.clear_logs()
SS.viewOf(SS, T.implement)
check(len(lua_list(T.angles)) == 1 and any("View of PX150 XL: a wall in the way (ssView fixed the angle); taken anyway" in l for l in g.logs()),
      "FRAME-025 an ssView angle is kept, with its log line")

check(SS.consoleClear(SS, "off") == "Looking for obstacles in framed views: off" and SS.avoidObstacles is False,
      "FRAME-026 ssClear off")
check(SS.consoleClear(SS) == "Looking for obstacles in framed views: on" and SS.consoleClear(SS) == "Looking for obstacles in framed views: off"
      and SS.consoleClear(SS, "on") == "Looking for obstacles in framed views: on", "FRAME-026 alone switches; on")
g = Game()
g.ex("T.calls = 0; local rc = raycastClosest; function raycastClosest(...) T.calls = T.calls + 1 end")
box = mkbox(g)
g.SS.consoleClear(g.SS, "off")
check(g.SS.isClear(g.SS, g.table({1: 20, 2: 101, 3: 0}), box, g.table({})) is True and g.T.calls == 0, "FRAME-026 off: no rays")

# --- orbit positions around a building circle (no box): angles, elevation
g = Game()
SS, T = g.SS, g.T
g.ex("T.shed = { rootNode = T.newNode(0, 100, 0), customEnvironment = 'FS25_Shed' }")
t = SS.placeableTarget(SS, T.shed)
pos = [pos_of(p) for p in lua_list(SS.orbitPositions(SS, t, 8)[0])]
def angle_el(p):
    dx, dy, dz = p[0] - p[3], p[1] - p[4], p[2] - p[5]
    return round(math.degrees(math.atan2(dx, dz)) % 360, 6), round(math.degrees(math.atan2(dy, math.hypot(dx, dz))), 6)
ae = [angle_el(p) for p in pos]
check(ae == [((35 + 45 * i) % 360, 15) for i in range(8)] + [(35, 3), (325, 3), (145, 3), (215, 3)],
      f"FRAME-030 8 at 15 degrees from 35 off the front, then 4 low at 35, -35, 145, -145 ({ae})")
check(all(abs(math.hypot(p[0], p[2]) - 18 * 2.4) < 1e-6 for p in pos) and pos[0][3:] == (0, 103, 0),
      "FRAME-034 FRAME-041 without a box: a circle at 2.4 x radius around 3 m above the root")
pos = [pos_of(p) for p in lua_list(SS.orbitPositions(SS, t, 4, 20)[0])]
check(len(pos) == 8 and all(abs(math.hypot(p[0], p[2]) - 20) < 1e-6 for p in pos), "FRAME-034 ssOrbit 4 20: the circle at 20 m")
# a group has a box, but ssOrbit's distance still means the plain circle: no framing, no obstacle check
g2 = Game()
g2.ex("T.calls = 0; local rc = raycastClosest; function raycastClosest(...) T.calls = T.calls + 1; return rc(...) end")
gt = g2.SS.getOrbitTarget(g2.SS)
gpos = [pos_of(p) for p in lua_list(g2.SS.orbitPositions(g2.SS, gt, 4, 20)[0])]
check(gt.corners is not None and len(gpos) == 8 and g2.T.calls == 0
      and all(abs(math.hypot(p[0] - gt.x, p[2] - gt.z) - 20) < 1e-6 and p[3:] == (gt.x, gt.y, gt.z) for p in gpos),
      "FRAME-034 a group with ssOrbit's distance: the circle at 20 m around its middle, unframed, unchecked")
SS.consoleRadius(SS, "1")
t = SS.placeableTarget(SS, T.shed)
pos = [pos_of(p) for p in lua_list(SS.orbitPositions(SS, t, 8)[0])]
check(all(abs(math.hypot(p[0], p[2]) - 7) < 1e-6 for p in pos), "FRAME-034 at least 7 m")
g.ex("function getTerrainHeightAtWorldPos() return 120 end")
pos = [pos_of(p) for p in lua_list(SS.orbitPositions(SS, t, 8)[0])]
check(all(abs(p[1] - 121.2) < 1e-9 for p in pos[8:]), "FRAME-034 never lower than 1.2 m above the ground")
check(SS.consoleRadius(SS, "25") == "Building orbit radius: 25.0 m" and SS.consoleRadius(SS, "") == "Building orbit radius: 18.0 m",
      "FRAME-042 ssRadius answers; alone back to 18")
# the orbit with a group: every position is a framed view of all of it, dodges in order
g = Game()
SS, T = g.SS, g.T
t = SS.getOrbitTarget(SS)
check(t.radius >= 2 and abs(math.degrees(t.yaw) - 90) < 1e-6, "FRAME-035 the group's front is the root's forward direction")
g.ex("T.tiny = { rootNode = T.newNode(0, 100, 0), size = { width = 0.5, length = 0.5, height = 1 } }; g_localPlayer.vehicle = T.tiny")
check(SS.getOrbitTarget(SS).radius == 2, "FRAME-035 a radius of at least 2 m")
g.ex("g_localPlayer.vehicle = T.tractor")
g.ex("""T.tries = {}
local frame = ScreenshotStudio.frameCamera
function ScreenshotStudio:frameCamera(c, angle, el) table.insert(T.tries, { angle, el }); return frame(self, c, angle, el) end
function ScreenshotStudio:isClear() T.k = (T.k or 0) + 1; return T.k > 8, 'a fence' end""")
t = SS.getOrbitTarget(SS)
pos, skipped = SS.orbitPositions(SS, t, 8)
tries = [(round(math.degrees(x[1] - t.yaw), 6), x[2]) for x in lua_list(T.tries)[:9]]
check(tries[:8] == [(35, 15), (50, 15), (20, 15), (65, 15), (5, 15), (35, 30), (50, 30), (20, 30)] and lua_list(skipped) == ["a fence"]
      and len(lua_list(pos)) == 11, f"FRAME-032 the dodges in order, then left out and named ({tries})")
els = [x[2] for x in lua_list(T.tries)]
check(max(els) <= 30, "FRAME-032 no position looks down more than 30 degrees")
g.ex("function ScreenshotStudio:isClear() return false, 'fog' end")
g.clear_logs()
SS.consoleOrbit(SS)
check(len(lua_list(SS.queue)) == 11 and any("Orbit around M1240: looked blocked from every side (fog); taken without checking" in l for l in g.logs()),
      "FRAME-033 every position blocked: taken without checking, logged")
g.run(40)

# --- buildings: test-area boxes, the 0.45 height, clamped 4 to 18
g = Game()
SS, T = g.SS, g.T
def area_box(x1, z1, x2, z2, h=0):
    g.ex(f"""T.p = {{ rootNode = T.newNode({(x1 + x2) / 2}, 100, {(z1 + z2) / 2}),
        spec_placement = {{ testAreas = {{ {{ startNode = T.newNode({x1}, 100, {z1}), endNode = T.newNode({x2}, {100 + h}, {z2}) }} }} }} }}""")
    t = SS.placeableTarget(SS, T.p)
    ys = sorted({round(c[2], 6) for c in lua_list(t.corners)})
    return t, ys
t, ys = area_box(0, 0, 4, 2)
check(ys == [100, 104], f"FRAME-040 a small flat area: at least 4 m high ({ys})")
t, ys = area_box(0, 0, 100, 10)
check(ys == [100, 118] and abs(t.radius - 50) < 1e-6 and abs(t.x - 50) < 1e-6 and abs(t.z - 5) < 1e-6,
      f"FRAME-040 a big flat area: at most 18 m; the middle and half the longer side ({ys}, {t.radius})")
t, ys = area_box(0, 0, 10, 10, h=6)
check(ys == [100, 106], "FRAME-040 an area 1 m high or more keeps its height")
pos = [pos_of(p) for p in lua_list(SS.orbitPositions(SS, t, 8)[0])]
box8 = [(c[1], c[2], c[3]) for c in lua_list(t.corners)]
check(len(pos) == 12 and all(frame_fill(p, box8) <= 0.8501 for p in pos), "FRAME-031 a building's orbit frames its whole box")
SS.consoleRadius(SS, "30")
check(SS.placeableTarget(SS, T.p).corners is None and SS.placeableTarget(SS, T.p).radius == 30, "FRAME-042 ssRadius: the circle, not the test areas")
