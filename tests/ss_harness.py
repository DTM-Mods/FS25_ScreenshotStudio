"""A stand-in for Farming Simulator 25, enough to run ScreenshotStudio.lua offline (Lua 5.1 through lupa).

The game's engine functions the script uses are stubbed in Lua (STUBS): files and XML in memory, scene nodes, a
camera manager, raycasts against spheres, weather and fog, vehicle loading that calls back later, the HUD, other
mods' drawing functions. The script itself is loaded unchanged. A tractor (M1240) facing +X at (100, 100, 50) has a
mod header (PX150 XL, FS25_PX150XL) hitched; the player sits in the tractor.

    game = Game()            a fresh game with the mod loaded (loadMap run)
    game.run(seconds)        time passes: update and draw every 50 ms
    check(cond, "ID text")   records a failure; the tests name the requirement IDs (docs/specs) they check
"""
import math, os, sys

try:
    from lupa.lua51 import LuaRuntime      # lupa 2.x ships several Lua versions; the game runs 5.1
except ImportError:                        # pragma: no cover - an older lupa with one embedded Lua
    from lupa import LuaRuntime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "ScreenshotStudio.lua")
SETTINGS = "C:/profile/modSettings/FS25_ScreenshotStudio/settings.xml"
AUTORUN = "C:/profile/modSettings/FS25_ScreenshotStudio/autorun.xml"
BASE = "C:/profile/modSettings/FS25_ScreenshotStudio/"

failures = []


def check(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg)
    if not cond:
        failures.append(msg)


def section(title):
    print(f"--- {title}")


STUBS = r'''
unpack = unpack or table.unpack
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end   -- Lua 5.1 has it, 5.5 doesn't
T = { now = 100.0, files = {}, nodes = {}, nextNode = 1, logs = {}, notes = {}, renderCalls = 0, saveCalls = 0,
      writeRender = false, folders = {}, commands = {}, xml = {}, nextXml = 1, xmlSaved = {}, loads = {},
      deleted = {}, loadDelay = 0.5, loadFails = {}, loadLog = {} }
function getTimeSec() return T.now end
function print(s) table.insert(T.logs, s) end
T.date = "20261112_120000"
function getDate(f) return T.date end
function getUserProfileAppPath() return "C:/profile/" end
function createFolder(p) T.folders[p] = true end
function fileExists(p) return T.files[p] == true or T.xmlFiles[p] ~= nil end
T.xmlFiles = {}    -- path -> { key = value }: files the mod can read
function loadXMLFile(name, path)
    local values = T.xmlFiles[path]
    if values == nil then return 0 end
    local id = T.nextXml; T.nextXml = id + 1; T.xml[id] = { path = path, values = values }; return id
end
function deleteFile(p) T.xmlFiles[p] = nil; T.files[p] = nil end
function doExit() T.exited = true end
function createXMLFile(name, path, root) local id = T.nextXml; T.nextXml = id + 1; T.xml[id] = { path = path, values = {} }; return id end
function setXMLString(x, k, v) T.xml[x].values[k] = v end
function getXMLString(x, k) local o = T.xml[x]; return o ~= nil and o.values[k] or nil end
function saveXMLFile(x) T.xmlSaved[T.xml[x].path] = T.xml[x].values end
function delete(n) end
T.SETTINGS = "C:/profile/modSettings/FS25_ScreenshotStudio/settings.xml"
function renderScreenshot(path, w, h, aspect, fmt, ...)
    T.renderCalls = T.renderCalls + 1
    assert(w == 1920 and h == 1080, "render size")
    -- what GIANTS' editor passes after the format (saveBillboards.lua)
    local a, want = { ... }, { 0, 0.0, 0.0, 0.0, 0.0, 3, 12, false }
    assert(select("#", ...) == #want, "render argument count " .. select("#", ...))
    for i = 1, #want do assert(a[i] == want[i], "render argument " .. (i + 5)) end
    local s = T.xmlSaved[T.SETTINGS]
    T.tryingAtRender = s ~= nil and s["screenshotStudio.trying"] or nil
    if T.writeRender then T.files[path] = true end
end
function saveScreenshot(path) T.saveCalls = T.saveCalls + 1; T.files[path] = true end
-- what other mods draw with; AutoDrive's drawing manager sits in its own mod environment
T.drawn = 0
function renderText() T.drawn = T.drawn + 1 end
function renderOverlay() T.drawn = T.drawn + 1 end
-- like an engine function the global table only gets from its metatable (rawget finds nothing)
setmetatable(_G, { __index = { drawFilledRect = function() T.drawn = T.drawn + 1 end } })
function drawDebugLine() T.drawn = T.drawn + 1 end
T.originalRenderText = renderText
FS25_AutoDrive = { ADDrawingManager = { lines = 0 } }
function FS25_AutoDrive.ADDrawingManager:addLineTask() self.lines = self.lines + 1 end
-- Courseplay with its own copy in its environment; another mod whose environment looks names up
-- in a separate table (not the global one)
FS25_Courseplay = { renderText = function() T.drawn = T.drawn + 1 end }
T.cpRenderText = FS25_Courseplay.renderText
T.safeGlobals = { renderOverlay = function() T.drawn = T.drawn + 1 end }
FS25_OtherMod = setmetatable({}, { __index = T.safeGlobals })
g_modManager = { getActiveMods = function(self)
    return { { modName = "FS25_AutoDrive" }, { modName = "FS25_Courseplay" }, { modName = "FS25_OtherMod" },
             { modName = "FS25_ScreenshotStudio" } } end }
function T.otherModsDraw()
    renderText(); renderOverlay(); drawFilledRect(); drawDebugLine()
    FS25_AutoDrive.ADDrawingManager:addLineTask()
    FS25_Courseplay.renderText(); FS25_OtherMod.renderOverlay()
end
function T.newNode(x, y, z) local id = T.nextNode; T.nextNode = id + 1; T.nodes[id] = {x = x or 0, y = y or 0, z = z or 0, dir = {0, 0, 1}, rot = {0, 0, 0}, visible = true}; return id end
local newNode = T.newNode
function createCamera() return newNode() end
function getRootNode() return 0 end
function link() end
function setFastShadowUpdate() end
function setWorldTranslation(n, x, y, z) local o = T.nodes[n]; o.x, o.y, o.z = x, y, z end
function getWorldTranslation(n) local o = T.nodes[n]; return o.x, o.y, o.z end
function getWorldRotation(n) local r = T.nodes[n].rot; return r[1], r[2], r[3] end
function setDirection(n, dx, dy, dz, ux, uy, uz) T.nodes[n].dir = {dx, dy, dz} end
function worldToLocal(n, x, y, z)
    local o = T.nodes[n]; local d = o.dir; local len = math.sqrt(d[1] * d[1] + d[3] * d[3])
    local fx, fz = d[1] / len, d[3] / len
    local dx, dz = x - o.x, z - o.z
    return dx * fz - dz * fx, y - o.y, dx * fx + dz * fz
end
-- obstacles: spheres { id, x, y, z, r }; raycastClosest calls back at once, like the game
T.obstacles, T.nodeObjects = {}, {}
CollisionFlag = { DEFAULT = 1, TREE = 2, DYNAMIC_OBJECT = 4, VEHICLE = 8, BUILDING = 16, STATIC_OBJECT = 32, TERRAIN = 64 }
function raycastClosest(x, y, z, dx, dy, dz, maxDist, cb, target, mask)
    local best, bestT
    for _, o in ipairs(T.obstacles) do
        local ox, oy, oz = x - o.x, y - o.y, z - o.z
        local b = ox * dx + oy * dy + oz * dz
        local c = ox * ox + oy * oy + oz * oz - o.r * o.r
        local disc = b * b - c
        if disc >= 0 then
            local t = -b - math.sqrt(disc)
            if t >= 0 and t <= maxDist and (bestT == nil or t < bestT) then best, bestT = o, t end
        end
    end
    if best ~= nil then target[cb](target, best.id, x + dx * bestT, y + dy * bestT, z + dz * bestT, bestT) end
end
-- local x right, y up, z forward (the node's dir, flat)
function localToWorld(n, x, y, z)
    local o = T.nodes[n]; local d = o.dir; local len = math.sqrt(d[1] * d[1] + d[3] * d[3])
    local fx, fz = d[1] / len, d[3] / len
    return o.x + x * fz + z * fx, o.y + y, o.z - x * fx + z * fz
end
-- dir is the node's +Z axis (cameras look along -Z); only the z axis is asked for
function localDirectionToWorld(n, x, y, z) local d = T.nodes[n].dir; local s = (z or 1) < 0 and -1 or 1; return d[1] * s, d[2] * s, d[3] * s end
function getVisibility(n) return T.nodes[n].visible end
function setVisibility(n, v) T.nodes[n].visible = v end
function getTerrainHeightAtWorldPos(t, x, y, z) return 100 end
function addConsoleCommand(name, desc, fn, target) T.commands[name] = {fn, target} end
function removeConsoleCommand(name) T.commands[name] = nil end
function addModEventListener(l) T.listener = l end
MathUtil = { vector2Length = function(x, z) return math.sqrt(x * x + z * z) end }
Utils = { appendedFunction = function(a, b) return function(...) if a then a(...) end b(...) end end }
PlayerInputComponent = { registerGlobalPlayerActionEvents = function() end }
InputAction = { SS_CLEAN_SHOT = 1, SS_ORBIT = 2, SS_UI_SHOT = 3, SS_GOLDEN_HOUR = 4, SS_BURST = 5, SS_COLORS = 6 }
T.actions = {}
g_inputBinding = { registerActionEvent = function(self, a, target, cb) T.actions[a] = cb; return true, a end,
                   setActionEventTextVisibility = function() end }
Gui = { update = function() end, draw = function(self) renderText(); FS25_Courseplay.renderText() end }   -- the menus draw through the game (and a mod's copy inside)
FSBaseMission = { INGAME_NOTIFICATION_OK = 1 }
g_cameraManager = { active = 999, cams = {},
    addCamera = function(self, c) self.cams[c] = true end,
    removeCamera = function(self, c) self.cams[c] = nil end,
    getActiveCamera = function(self) return self.active end,
    setActiveCamera = function(self, c) self.active = c end }
local hud = { visible = true }
function hud:getIsVisible() return self.visible end
function hud:setIsVisible(v) self.visible = v end

-- weather and fog, the way FS25_RealisticWeather uses them
WeatherType = { SUN = 1, CLOUDY = 2, RAIN = 3, SNOW = 4 }
local fogTemplate = {}
function fogTemplate:createFromTemplate() return { groundFogWeatherTypes = {}, groundFogStartDayTimeMinutes = 300 } end
T.fogUpdater = { targetFog = "gameFog" }
function T.fogUpdater:setTargetFog(fog, time) self.targetFog = fog end
T.env = { currentMonotonicDay = 10, currentDay = 10, dayTime = 8 * 3600000, daysPerPeriod = 1, currentSeason = 3,
    lighting = { update = function() end },
    weather = { fogUpdater = T.fogUpdater, seasonToFog = { [3] = fogTemplate },
                consoleCommandWeatherSet = function(self, t) T.weather = t end } }
function T.env:setEnvironmentTime(md, d, t, dpp, delta) self.currentMonotonicDay, self.currentDay, self.dayTime = md, d, t end

-- loading vehicles: VehicleLoadingData calls back after T.loadDelay seconds (T.tickLoads)
VehicleLoadingState = { OK = 1, ERROR = 2 }
VehicleLoadingData = {}
VehicleLoadingData.__index = VehicleLoadingData
function VehicleLoadingData.new() return setmetatable({ addToPhysics = true, isSaved = true }, VehicleLoadingData) end
function VehicleLoadingData:setStoreItem(item) self.storeItem = item end
function VehicleLoadingData:setConfigurations(c) self.configurations = c end
function VehicleLoadingData:setPosition(x, y, z) self.pos = {x, y, z} end
function VehicleLoadingData:setRotation(x, y, z) self.rot = {x, y, z} end
function VehicleLoadingData:setIgnoreShopOffset(v) self.ignoreShopOffset = v end
function VehicleLoadingData:setAddToPhysics(v) self.addToPhysics = v end
function VehicleLoadingData:setIsSaved(v) self.isSaved = v end
function VehicleLoadingData:setOwnerFarmId(id) self.farmId = id end
function VehicleLoadingData:load(cb, target, args)
    table.insert(T.loadLog, { file = self.storeItem.xmlFilename, cfg = self.configurations, config = args.config })
    table.insert(T.loads, { data = self, cb = cb, target = target, args = args, at = T.now + T.loadDelay })
end
function T.tickLoads()
    for i = #T.loads, 1, -1 do
        local l = T.loads[i]
        if T.now >= l.at then
            table.remove(T.loads, i)
            local id = l.data.configurations[l.args.config or l.args.shot.config]
            if T.loadFails[id] and l.args.shot.config == "baseColor" then
                l.cb(l.target, {}, VehicleLoadingState.ERROR, l.args)
            else
                local node = T.newNode(l.data.pos[1], l.data.pos[2], l.data.pos[3])
                local copy = { rootNode = node, components = { { node = node } }, data = l.data, colorId = id }
                function copy:delete() table.insert(T.deleted, self.colorId) end
                function copy:setAbsolutePosition(x, y, z, rx, ry, rz, positions) self.placed = { x, y, z, positions } end
                T.lastCopy = copy
                l.cb(l.target, { copy }, VehicleLoadingState.OK, l.args)
            end
        end
    end
end
ConfigurationUtil = { SELECTOR_COLOR = 2, SELECTOR_MULTIOPTION = 1 }
g_vehicleConfigurationManager = { getConfigurationSelectorType = function(self, name)
    return name:find("Color") and 2 or 1 end }
T.storeItem = { xmlFilename = "px150xl.xml", configurations = {
    baseColor = { { name = "Red", index = 1 }, { name = "Green Metallic", index = 2 }, { name = "hidden", index = 3, isSelectable = false }, { name = "Blue", index = 4 } },
    rimColor = { { name = "Black", index = 1 }, { name = "Silver", index = 2 } },
    wheel = { { name = "narrow", index = 1 }, { name = "wide", index = 2 } } } }
g_storeManager = { getItemByXMLFilename = function(self, f) if f == "px150xl.xml" then return T.storeItem end end }

g_currentMission = { hud = hud, missionDynamicInfo = { isMultiplayer = false }, terrainRootNode = 5,
    missionInfo = { savegameIndex = 3 }, gameStarted = true,
    environment = T.env, placeableSystem = { placeables = {} }, vehicleSystem = { vehicles = {} },
    getNodeObject = function(self, id) return T.nodeObjects[id] end,
    addIngameNotification = function(self, kind, text) table.insert(T.notes, text) end }
-- a tractor facing +X at (100, 100, 50) with a mod implement (two components)
local tractorNode = newNode(100, 100, 50); T.nodes[tractorNode].dir = {1, 0, 0}
local implNode = newNode(94, 100, 50); T.nodes[implNode].rot = {0, 1.5, 0}
local implNode2 = newNode(92, 100, 50)
T.implement = { rootNode = implNode, components = { { node = implNode }, { node = implNode2 } },
    size = { length = 6, width = 9, height = 3 }, customEnvironment = "FS25_PX150XL",
    configFileName = "px150xl.xml", configurations = { baseColor = 1, rimColor = 2, wheel = 1 } }
function T.implement:getName() return "PX150 XL" end
function T.implement:getOwnerFarmId() return 1 end
T.tractor = { rootNode = tractorNode, size = { length = 6, width = 3, height = 3 }, customEnvironment = nil }
function T.tractor:getRootVehicle() return self end
function T.tractor:getChildVehicles() return { self, T.implement } end
function T.tractor:getName() return "M1240" end
function T.tractor:getIsEnterable() return true end
T.tractor.spec_enterable = { cameras = { { isInside = true }, { isInside = false } } }
function T.tractor:setActiveCameraIndex(i) self.camIndex = i end
function T.tractor:getIsMotorStarted() return self.motorOn == true end
function T.tractor:startMotor() self.motorOn = true end
g_localPlayer = { vehicle = T.tractor }
function g_localPlayer:getCurrentVehicle() return self.vehicle end
function g_localPlayer:getPosition() return 0, 100, 0 end
function g_localPlayer:requestToEnterVehicle(v) self.vehicle = v end
function g_localPlayer:leaveVehicle() self.vehicle = nil end
function g_localPlayer:teleportTo(x, y, z) T.teleported = { x, y, z } end
g_currentModName = "FS25_ScreenshotStudio"
g_currentModDirectory = "C:/mods/FS25_ScreenshotStudio/"
'''


class Game:
    """A fresh Lua state with the stubs and the mod's script; load=True runs loadMap (commands, settings)."""

    def __init__(self, load=True, before=None):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute(STUBS)
        if before:
            self.lua.execute(before)
        with open(SCRIPT, encoding="utf-8") as f:
            self.lua.execute(f.read())
        self.T, self.SS, self.G = self.lua.eval("T"), self.lua.eval("ScreenshotStudio"), self.lua.globals()
        self._same = self.lua.eval("function(a, b) return rawequal(a, b) end")
        if load:
            self.SS.loadMap(self.SS)

    def ex(self, code):
        self.lua.execute(code)

    def ev(self, expr):
        return self.lua.eval(expr)

    def same(self, a, b):
        return self._same(a, b)

    def run(self, seconds, step=0.05):
        T, SS = self.T, self.SS
        for _ in range(int(round(seconds / step))):
            T.now = T.now + step
            T.tickLoads()
            SS.update(SS, 16)
            SS.draw(SS)

    def files(self, part):
        return sorted(k for k in self.T.files.keys() if part in k)

    def logs(self):
        return lua_list(self.T.logs)

    def clear_logs(self):
        self.T.logs = self.lua.table_from([])

    def notes(self):
        return lua_list(self.T.notes)

    def settings(self):
        return self.T.xmlSaved[SETTINGS]

    def shot_list(self, kind):
        """The values of the last _shots_*_<kind>.xml written."""
        paths = [p for p in self.T.xmlSaved.keys() if p.endswith(f"_{kind}.xml")]
        return self.T.xmlSaved[sorted(paths)[-1]] if paths else None

    def shot_paths(self, kind):
        return sorted(p for p in self.T.xmlSaved.keys() if p.endswith(f"_{kind}.xml"))

    def table(self, d):
        return self.lua.table_from(d)


def lua_list(t):
    return [t[i] for i in range(1, len(t) + 1)] if t is not None else []


def shots_in(values):
    out, i = [], 0
    while values is not None and values[f"shots.shot({i})#file"] is not None:
        out.append({k: values[f"shots.shot({i})#{k}"] for k in ("file", "kind", "hud", "light", "color")})
        i += 1
    return out


def pos_of(t):
    return tuple(t[i] for i in range(1, 7))


def finish():
    print()
    print("All passed" if not failures else f"{len(failures)} failed")
    sys.exit(1 if failures else 0)
