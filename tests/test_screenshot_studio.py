"""Offline test of ScreenshotStudio.lua (Lua 5.1 through lupa): the game's engine functions are stubbed in Lua
(tests/ss_harness.py), the script is loaded unchanged.

    python tests/test_screenshot_studio.py

First one long game: the orbit (camera positions, aim, restoring camera and HUD), finding the screenshot method
(render writes nothing here, so it must fall back to the screen), the crash guard, the UI countdown, the light
presets, the burst, every color (copies loaded and deleted, the vehicle hidden and shown again), framing, targets,
moving, menus, the autorun and the _shots_*.xml lists. Then the spec modules (tests/lua_*.py), each from fresh
games. The check messages start with the requirement IDs of docs/specs they check.
"""
import importlib, math, os, re, sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ss_harness  # noqa: E402
from ss_harness import check  # noqa: E402

game = ss_harness.Game(load=False)
lua, T, SS, G = game.lua, game.T, game.SS, game.G

def run(seconds, step=0.05):
    for _ in range(int(seconds / step)):
        T.now = T.now + step
        T.tickLoads()
        SS.update(SS, 16)
        SS.draw(SS)

def files(part):
    return sorted(k for k in T.files.keys() if part in k)

same = lua.eval('function(a, b) return rawequal(a, b) end')   # lupa wrappers of one table aren't ==

def lua_list(t):
    return [t[i] for i in range(1, len(t) + 1)]

def shot_list(kind):
    """The values of the _shots_*_<kind>.xml (the stamp is fixed here, so the last one written)."""
    paths = [p for p in T.xmlSaved.keys() if p.endswith(f'_{kind}.xml')]
    return T.xmlSaved[paths[-1]] if paths else None

def shots_in(values):
    out, i = [], 0
    while values[f'shots.shot({i})#file'] is not None:
        out.append({k: values[f'shots.shot({i})#{k}'] for k in ('file', 'kind', 'hud', 'light', 'color')})
        i += 1
    return out

SS.loadMap(SS)
names = ['ssShot', 'ssView', 'ssClear', 'ssOrbit', 'ssUi', 'ssBurst', 'ssColors', 'ssLight', 'ssGolden', 'ssTarget', 'ssList', 'ssSpot', 'ssMove', 'ssEnter', 'ssMenu', 'ssTab', 'ssType', 'ssKeys', 'ssFolder', 'ssQuiet', 'ssRadius', 'ssProbe', 'ssMethod']
check(all(T.commands[c] is not None for c in names), 'console commands registered')
G.PlayerInputComponent.registerGlobalPlayerActionEvents(None)
check(all(T.actions[i] is not None for i in range(1, 7)), 'PKG-011 six key actions registered')

# --- orbit with an unknown method: render writes nothing -> falls back to the screen
t = SS.getOrbitTarget(SS)
check(t.mod == 'FS25_PX150XL', f'TGT-002 orbit folder is the implement mod ({t.mod})')
check(abs(t.yaw - math.pi / 2) < 1e-6, 'FRAME-035 orbit starts from the vehicle front')
T.actions[2](SS)
check(G.g_currentMission.hud.visible is False, 'SHOT-004 HUD hidden during the orbit')
check(G.g_cameraManager.active == SS.camera, 'SHOT-005 orbit camera is active')
cam = T.nodes[SS.camera]
dx, dy, dz = t.x - cam.x, t.y - cam.y, t.z - cam.z
d = cam.dir   # the camera's +Z; it looks along -Z, so -dir must point at the target
cos = -(d[1] * dx + d[2] * dy + d[3] * dz) / (math.sqrt(d[1]**2 + d[2]**2 + d[3]**2) * math.sqrt(dx*dx + dy*dy + dz*dz))
check(cos > 0.9999, 'CON-030 camera looks at the target')
check(cam.y >= 101.2, 'FRAME-010 camera stays above the ground')
run(40)
check(SS.session is None, 'orbit finished')
check(SS.method == 'screen', f'METHOD-010 METHOD-011 method found: {SS.method}')
settings = T.xmlSaved['C:/profile/modSettings/FS25_ScreenshotStudio/settings.xml']
check(settings is not None and settings['screenshotStudio.method'] == 'screen', 'METHOD-010 method saved in settings.xml')
saved = files('FS25_PX150XL/orbit_')
check(len(saved) == 12, f'SHOT-040 FRAME-030 12 orbit pictures (8 ring + 4 low): {len(saved)}')
check(G.g_cameraManager.active == 999, 'SHOT-005 previous camera restored')
check(G.g_currentMission.hud.visible is True, 'SHOT-004 HUD visible again')
check(T.renderCalls == 2, f'METHOD-001 METHOD-011 render tried once per format before falling back ({T.renderCalls})')
lst = shot_list('orbit')
rows = shots_in(lst) if lst else []
check(len(rows) == 12 and all(r['kind'] == 'orbit' and r['hud'] == 'false' and r['light'] == 'game' for r in rows)
      and lst['shots#mod'] == 'FS25_PX150XL' and lst['shots#what'] == 'M1240',
      f'SHOT-021 SHOT-041 TGT-002 _shots_*_orbit.xml lists the 12 pictures, no HUD ({len(rows)})')
check(bool(rows) and rows[0]['file'] == 'orbit_20261112_120000_01.png', 'SHOT-010 SHOT-021 shot list has bare file names')

# --- next time the method is known: no more render attempts
T.renderCalls = 0
SS.consoleShot(SS)
run(2)
check(T.renderCalls == 0 and len(files('FS25_PX150XL/clean_')) == 1, 'METHOD-003 clean shot uses the saved method')

# --- render works: ssMethod finds it again and keeps render_png
T.writeRender = True
SS.consoleMethod(SS, '')
SS.consoleShot(SS)
run(4)
check(SS.method == 'render_png', f'METHOD-010 render_png found when it writes files ({SS.method})')
check(T.tryingAtRender == 'render_png', f'METHOD-020 settings.xml says "trying render_png" before the render call ({T.tryingAtRender})')
settings = T.xmlSaved[T.SETTINGS]
check(settings['screenshotStudio.trying'] == 'render_png' and not SS.renderOk, 'METHOD-020 still on trial right after the shot')
run(8)
settings = T.xmlSaved[T.SETTINGS]
check(settings['screenshotStudio.trying'] == '' and settings['screenshotStudio.method'] == 'render_png' and SS.renderOk,
      'METHOD-021 alive 10 s later: render kept, "trying" gone')
T.renderCalls = 0
T.xmlSaved[T.SETTINGS] = None
SS.consoleShot(SS)
run(2)
check(T.renderCalls == 1 and T.xmlSaved[T.SETTINGS] is None, 'METHOD-022 render known to be safe: no more settings writes per shot')
check(SS.consoleMethod(SS, 'nonsense').startswith('Unknown method'), 'METHOD-042 ssMethod rejects unknown names')

# --- crash guard: the game died while trying render (settings.xml still says "trying")
T.xmlFiles[T.SETTINGS] = lua.table_from({'screenshotStudio.method': 'render_png', 'screenshotStudio.trying': 'render_png',
                                            'screenshotStudio.crashed': ''})
SS.method, SS.renderOk = None, False
SS.loadSettings(SS)
settings = T.xmlSaved[T.SETTINGS]
check(SS.method is None and SS.crashed.render_png and SS.crashed.render_jpg, 'METHOD-024 after a crash: no render method, both formats out')
check(settings['screenshotStudio.trying'] == '' and settings['screenshotStudio.crashed'] == 'render_png render_jpg',
      f"METHOD-024 crash written down ({settings['screenshotStudio.crashed']})")
check(any('ended while trying render_png' in l for l in lua_list(T.logs)), 'METHOD-024 the log says why')
T.renderCalls, T.saveCalls = 0, 0
SS.consoleShot(SS)
run(4)
check(T.renderCalls == 0 and T.saveCalls == 1 and SS.method == 'screen', 'METHOD-025 the next shot goes straight to the screen')
T.xmlFiles[T.SETTINGS] = T.xmlSaved[T.SETTINGS]
SS.crashed, SS.method = lua.table_from({}), None
SS.loadSettings(SS)
check(SS.crashed.render_png and SS.method == 'screen', 'METHOD-025 METHOD-030 the crash is remembered across starts')
check('without render' in SS.consoleMethod(SS, ''), 'METHOD-040 ssMethod (empty) still leaves render out')
SS.consoleMethod(SS, 'render_png')
check(not SS.crashed.render_png and SS.method == 'render_png' and not SS.renderOk, 'METHOD-041 ssMethod render_png insists, on trial again')
SS.consoleShot(SS)
run(1)
check(T.tryingAtRender == 'render_png', 'METHOD-041 forced render is guarded too')
SS.deleteMap(SS)
check(T.xmlSaved[T.SETTINGS]['screenshotStudio.trying'] == '' and SS.trying is None, 'METHOD-026 leaving the game normally: not a crash')
T.xmlFiles[T.SETTINGS] = None
SS.loadMap(SS)      # commands back; no settings file to read
SS.consoleShot(SS)
run(12)
check(SS.renderOk and SS.method == 'render_png' and SS.trying is None, 'METHOD-021 forced render survives its trial')

# --- UI shot: keeps the HUD, waits, always uses the screen
T.saveCalls = 0
SS.consoleFolder(SS, 'FS25_Searchables')
SS.consoleUi(SS, '3')
check(G.g_currentMission.hud.visible is True, 'SHOT-051 UI shot keeps the HUD')
run(2.5)
check(T.saveCalls == 0, 'SHOT-011 SHOT-050 UI shot waits for the countdown')
G.Gui.update()   # the countdown also runs from the GUI's update
run(1)
check(T.saveCalls == 1 and len(files('FS25_Searchables/ui_')) == 1, 'SHOT-050 SHOT-051 CON-020 UI shot saved in the forced folder')
rows = shots_in(shot_list('ui'))
check(len(rows) == 1 and rows[0]['hud'] == 'true', 'SHOT-021 UI shot is listed with HUD')
SS.consoleFolder(SS, '')

# --- busy and multiplayer
SS.consoleOrbit(SS)
check(SS.consoleShot(SS) == 'Busy or not possible', 'SHOT-001 second batch refused while busy')
run(40)
G.g_currentMission.missionDynamicInfo.isMultiplayer = True
check(SS.consoleShot(SS) == 'Busy or not possible', 'SHOT-001 refused in multiplayer')
G.g_currentMission.missionDynamicInfo.isMultiplayer = False

# --- burst: render leaves the HUD out anyway, so it stays up for driving; a shot every 3 s
T.actions[5](SS)
check(SS.session is not None and SS.session.kind == 'burst', 'SHOT-060 burst started')
check(G.g_currentMission.hud.visible is True, 'SHOT-062 burst with render: HUD stays for driving')
run(1)
check(len(files('FS25_PX150XL/burst_')) == 1, 'SHOT-060 first burst shot right away')
run(3)
check(len(files('FS25_PX150XL/burst_')) == 2, 'SHOT-060 second burst shot 3 s later')
run(6)
check(len(files('FS25_PX150XL/burst_')) == 4, f"SHOT-060 one every 3 s ({len(files('FS25_PX150XL/burst_'))})")
T.actions[5](SS)     # again: stop
run(1)
check(SS.session is None, 'SHOT-063 burst stopped by pressing again')
check(len(files('FS25_PX150XL/burst_')) == 4, 'SHOT-063 no shots after stopping')
rows = shots_in(shot_list('burst'))
check(len(rows) == 4 and all(r['kind'] == 'burst' and r['hud'] == 'false' for r in rows), 'SHOT-021 burst listed, no HUD')
SS.consoleMethod(SS, 'screen')
SS.consoleBurst(SS, '2', '1')
check(G.g_currentMission.hud.visible is False, 'SHOT-062 burst with the screen method hides the HUD')
run(3)
check(SS.session is None and G.g_currentMission.hud.visible is True, 'SHOT-004 SHOT-060 ssBurst 2 1: done, HUD back')
SS.consoleMethod(SS, 'render_png')

# --- light presets
env = T.env
msg = SS.toggleGolden(SS)
check(env.dayTime == int(18.5 * 3600000) and env.currentDay == 10 and T.weather == 'SUN', f'LIGHT-001 LIGHT-003 LIGHT-022 golden hour: 18:30, same day, sunny ({msg})')
SS.toggleGolden(SS)
check(env.dayTime == 8 * 3600000 and env.currentDay == 10 and SS.light is None, 'LIGHT-020 LIGHT-022 golden hour off: old time back')
T.actions[4](SS)
check(SS.light == 1 and env.dayTime == int(18.5 * 3600000), 'LIGHT-002 Right Ctrl + 4: golden hour first')
T.actions[4](SS)
fog = T.fogUpdater.targetFog
check(env.dayTime == int(7.25 * 3600000) and fog != 'gameFog' and fog.groundFogGroundLevelDensity == 0.7
      and fog.groundFogWeatherTypes[1] is True and fog.groundFogEndDayTimeMinutes == 1439,
      'LIGHT-001 LIGHT-010 then morning mist: 07:15 with ground fog all day, also in sunshine')
SS.consoleShot(SS)
run(2)
rows = shots_in(shot_list('clean'))
check(rows[-1]['light'] == 'morning', f"LIGHT-007 shots know the light ({rows[-1]['light']})")
T.actions[4](SS)
check(env.dayTime == int(12.5 * 3600000) and T.fogUpdater.targetFog == 'gameFog', "LIGHT-011 then midday, the game's fog back")
T.actions[4](SS)
check(T.weather == 'CLOUDY' and env.dayTime == 13 * 3600000, 'LIGHT-001 then overcast')
T.actions[4](SS)
check(SS.light is None and env.dayTime == 8 * 3600000, 'LIGHT-002 then the old time back')
check(SS.consoleLight(SS, 'midday', '11').startswith('Light 3/4: midday sun, 11:00'), 'LIGHT-004 LIGHT-021 ssLight midday 11')
check(SS.consoleLight(SS, 'disco').startswith('Unknown light'), 'LIGHT-021 ssLight rejects unknown names')
SS.consoleLight(SS, 'off')
check(env.dayTime == 8 * 3600000, 'LIGHT-021 ssLight off')

# --- framing: the camera stands where the whole size box fits the 16:9 picture
def in_frame(pos, corners):
    """Largest share of the half-picture any corner takes (<= 1: all inside), seen from pos = (cx,cy,cz,tx,ty,tz)."""
    cx, cy, cz, tx, ty, tz = pos
    f = [tx - cx, ty - cy, tz - cz]
    n = math.sqrt(sum(a * a for a in f)); f = [a / n for a in f]
    r = [f[2], 0.0, -f[0]]; n = math.hypot(r[0], r[2]); r = [r[0] / n, 0.0, r[2] / n]
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    tan_v = math.tan(math.radians(SS.FOV) / 2); tan_h = tan_v * 16 / 9
    worst = 0
    for i in range(1, len(corners) + 1):
        c = corners[i]
        v = [c[1] - cx, c[2] - cy, c[3] - cz]
        z = sum(a * b for a, b in zip(v, f))
        if z <= 0:
            return 99
        worst = max(worst, abs(sum(a * b for a, b in zip(v, r))) / z / tan_h, abs(sum(a * b for a, b in zip(v, u))) / z / tan_v)
    return worst

def pos_of(t):
    return tuple(t[i] for i in range(1, 7))

corners = SS.boxCorners(SS, T.implement)
view = pos_of(SS.viewOf(SS, T.implement))
fill = in_frame(view, corners)
check(0.8 <= fill <= 0.86, f'FRAME-010 the 9 m wide header fills the picture, nothing cut off ({fill:.2f} of the half-width)')
dx, dz = view[0] - 94, view[2] - 50
check(dz > 0 and dx > 0, 'FRAME-011 seen from the front three-quarter (35 degrees off the front)')
SS.consoleView(SS, '180')
rear = pos_of(SS.viewOf(SS, T.implement))
check(rear[2] < 50 and in_frame(rear, corners) <= 0.86, 'FRAME-011 ssView 180: from behind, still all in')
lua.execute('''
local n = T.newNode(300, 100, 300)
T.roller = { rootNode = n, size = { width = 4.2, length = 6.5, lengthOffset = 1, height = 1.5 }, components = { { node = n } },
    spec_workArea = { workAreas = {
        { start = T.newNode(293.85, 100, 298), width = T.newNode(293.85, 100, 302), height = T.newNode(300, 100, 298) },
        { start = T.newNode(300, 100, 298), width = T.newNode(306.15, 100, 302), height = T.newNode(306.15, 100, 298) } } } }
function T.roller:getName() return "PowerRoll 1230 HD Multi-Roller" end
''')
roller_reach = SS.cornersOf(SS, lua.table_from([G.T.roller]))
box_only = SS.boxCorners(SS, G.T.roller)
rv = pos_of(SS.viewOf(SS, G.T.roller))
check(in_frame(rv, roller_reach) <= 0.86 and in_frame(rv, box_only) < 0.6,
      f'FRAME-002 unfolded 12.3 m roller with a 4.2 m size box: the wings are in the picture too ({in_frame(rv, roller_reach):.2f}, box alone {in_frame(rv, box_only):.2f})')
lua.execute('function T.roller:getIsUnfolded() return false end')
folded = pos_of(SS.viewOf(SS, G.T.roller))
check(in_frame(folded, box_only) > 0.75, f'FRAME-002 folded: the work areas (still at full width on the frame) do not count, the roller fills the picture ({in_frame(folded, box_only):.2f})')
lua.execute('T.roller.getIsUnfolded = nil')
SS.consoleView(SS, '35', '50')
near = pos_of(SS.viewOf(SS, T.implement))
msg = SS.consoleView(SS, '35', '50', '3')
far = pos_of(SS.viewOf(SS, T.implement))
check(abs(math.dist(far[:3], far[3:]) / math.dist(near[:3], near[3:]) - 3) < 0.01 and '3 times as far' in msg,
      f'FRAME-011 ssView 35 50 3: three times as far, the surroundings in the picture ({msg})')
SS.consoleView(SS, '')
check(SS.viewDistance is None, 'FRAME-011 ssView alone: back to normal')
SS.consoleView(SS, '')
t = SS.getOrbitTarget(SS)
group_corners = SS.cornersOf(SS, SS.getVehicleGroup(SS).list)
fills = [in_frame(pos_of(p), group_corners) for p in lua_list(SS.orbitPositions(SS, t, 8)[0])]
check(len(fills) == 12 and all(0.6 <= f <= 0.86 for f in fills), f"FRAME-003 FRAME-031 orbit: tractor and header whole in all 12 ({', '.join(f'{f:.2f}' for f in fills)})")
T.date = '20261113_100000'
SS.consoleShot(SS, 'auto')
check(G.g_cameraManager.active == SS.camera and in_frame((T.nodes[SS.camera].x, T.nodes[SS.camera].y, T.nodes[SS.camera].z,
      *pos_of(SS.autoCamera(SS))[3:]), group_corners) <= 0.86, 'SHOT-032 ssShot auto: the studio camera frames the whole machine')
run(4)
check(G.g_cameraManager.active != SS.camera, 'SHOT-005 then your own camera back')
T.date = '20261112_120000'

# --- something in the way: the framed view moves around it
front = pos_of(SS.viewOf(SS, T.implement))
mid = [(front[i] + front[i + 3]) / 2 for i in range(3)]
lua.execute(f'T.obstacles = {{ {{ id = 501, x = {mid[0]}, y = {mid[1]}, z = {mid[2]}, r = 1.5 }} }}')
T.logs = lua.table_from([])
moved = pos_of(SS.viewOf(SS, T.implement))
check(math.dist(moved[:3], front[:3]) > 3 and SS.isClear(SS, lua.table_from(list(moved)), corners, lua.table_from({})),
      'FRAME-020 FRAME-024 a pole between camera and header: the view moves to a clear side')
check(any('in the way at 35 degrees' in l for l in lua_list(T.logs)), 'FRAME-024 and the log says so')
lua.execute('T.nodeObjects[501] = T.implement')
check(math.dist(pos_of(SS.viewOf(SS, T.implement))[:3], front[:3]) < 0.01, 'FRAME-020 a hit on the header itself is not in the way')
lua.execute('T.nodeObjects[501] = nil')
lua.execute('T.obstacles[1].id = g_currentMission.terrainRootNode')
check(math.dist(pos_of(SS.viewOf(SS, T.implement))[:3], front[:3]) < 0.01, 'FRAME-020 a hit on the ground is not in the way')
lua.execute('T.obstacles[1].id = 501')
SS.consoleView(SS, '35')
check(math.dist(pos_of(SS.viewOf(SS, T.implement))[:3], front[:3]) < 0.01
      and any('ssView fixed the angle' in l for l in lua_list(T.logs)), 'FRAME-025 ssView 35: kept even when blocked, with a note')
SS.consoleView(SS, '')
SS.consoleClear(SS, 'off')
check(math.dist(pos_of(SS.viewOf(SS, T.implement))[:3], front[:3]) < 0.01, 'FRAME-026 ssClear off: no looking')
SS.consoleClear(SS, 'on')
t = SS.getOrbitTarget(SS)
lua.execute('T.obstacles = {}')
clear_ring = [pos_of(p) for p in lua_list(SS.orbitPositions(SS, t, 8)[0])]
m0 = [(clear_ring[0][i] + clear_ring[0][i + 3]) / 2 for i in range(3)]
lua.execute(f'T.obstacles = {{ {{ id = 502, x = {m0[0]}, y = {m0[1]}, z = {m0[2]}, r = 1.0 }} }}')
dodged = [pos_of(p) for p in lua_list(SS.orbitPositions(SS, t, 8)[0])]
def elevation_deg(p):
    cx, cy, cz, tx, ty, tz = p
    return math.degrees(math.atan2(cy - ty, math.hypot(cx - tx, cz - tz)))
check(len(dodged) >= 10 and all(elevation_deg(p) <= 31 for p in dodged)
      and all(SS.isClear(SS, lua.table_from(list(p)), group_corners, t.subjects) for p in dodged),
      f'FRAME-032 orbit: around the obstacle or left out, never a steep top-down view, all clear ({len(dodged)} of 12)')
real_clear = SS.isClear
lua.execute('function ScreenshotStudio:isClear() return false, "a wall" end')
T.logs = lua.table_from([])
check(SS.consoleOrbit(SS) == 'Orbit started' and SS.session is not None and SS.session.kind == 'orbit'
      and len(lua_list(SS.queue)) == 11 and any('looked blocked from every side (a wall); taken without checking' in l for l in lua_list(T.logs)),
      'FRAME-033 blocked all around (more likely a wrong reading): the orbit is taken anyway, and the log says so')
SS.isClear = real_clear
run(40)
lua.execute('T.obstacles = {}')

# --- a building: framed by its placement test area (start node + end node)
lua.execute('''
T.barnStart, T.barnEnd = T.newNode(200, 100, 200), T.newNode(220, 100, 212)
T.alpaca = { rootNode = T.newNode(210, 100, 206), customEnvironment = "FS25_AlpacaPRX500",
             spec_placement = { testAreas = { { startNode = T.barnStart, endNode = T.barnEnd } } } }
function T.alpaca:getName() return "Alpaca Barn" end
''')
bt = SS.placeableTarget(SS, T.alpaca)
bc = bt.corners
ys = sorted({round(bc[i][2], 2) for i in range(1, len(bc) + 1)})
check(len(bc) == 8 and abs(bt.radius - 10) < 0.01 and ys == [100.0, 109.0], f'FRAME-040 test area 20 x 12 m, flat: box with 9 m height guess ({bt.radius}, {ys})')
ring = [pos_of(p) for p in lua_list(SS.orbitPositions(SS, bt, 8)[0])]
check(all(in_frame(p, bc) <= 0.86 for p in ring), 'FRAME-031 orbit around the barn: all of it in every picture')
SS.consoleRadius(SS, '30')
check(SS.placeableTarget(SS, T.alpaca).corners is None, 'FRAME-042 ssRadius set by hand wins over the test area')
SS.consoleRadius(SS, '')

# --- every color: copies in place, vehicle hidden, copies deleted, vehicle back
impl = T.implement
T.loadFails[4] = True     # the Blue copy fails to load: skipped, the rest goes on
T.actions[6](SS)
check(SS.session is not None and SS.session.kind == 'color', 'every color started')
cam = T.nodes[SS.camera]
check(G.g_cameraManager.active == SS.camera
      and in_frame((cam.x, cam.y, cam.z, *pos_of(SS.viewOf(SS, impl))[3:]), SS.boxCorners(SS, impl)) <= 0.86,
      'COLOR-012 every color: the studio camera frames the header (your camera can not move it)')
check(T.nodes[impl.rootNode].visible is False and T.nodes[impl.components[2].node].visible is False, 'COLOR-031 vehicle hidden')
check(G.g_currentMission.hud.visible is False, 'SHOT-004 HUD hidden for the colors')
run(0.7)
copy = T.lastCopy
check(copy is not None and copy.data.configurations.baseColor == 1 and copy.data.configurations.rimColor == 2,
      'COLOR-020 first copy: Red, the other options as on the vehicle')
check(copy.data.addToPhysics is False and copy.data.isSaved is False and copy.data.ignoreShopOffset is True,
      'COLOR-020 copy without physics, never saved')
check(copy.data.pos[1] == 94 and abs(copy.data.rot[2] - 1.5) < 1e-9, 'COLOR-020 copy where the vehicle stands, same rotation')
check(copy.placed is not None and copy.placed[4] is None, 'COLOR-021 different component count: placed by the root only')
run(10)
check(SS.session is None, 'every color finished')
color_files = files('FS25_PX150XL/color_')
check(len(color_files) == 2 and color_files[0].endswith('_01_Red.png') and color_files[1].endswith('_02_Green_Metallic.png'),
      f'COLOR-010 COLOR-011 COLOR-023 one picture per selectable color, the failed one skipped ({[os.path.basename(f) for f in color_files]})')
check(lua_list(T.deleted) == [1, 2], f'COLOR-025 each copy deleted after its picture ({lua_list(T.deleted)})')
check(T.nodes[impl.rootNode].visible is True and T.nodes[impl.components[2].node].visible is True, 'COLOR-031 vehicle shown again')
rows = shots_in(shot_list('color'))
check([r['color'] for r in rows] == ['Red', 'Green Metallic'], f"COLOR-013 SHOT-021 colors listed by name ({[r['color'] for r in rows]})")
check(SS.consoleColors(SS, 'wheel') == 'Going through the colors', 'COLOR-001 ssColors wheel: any option with choices')
run(10)
check(len(files('FS25_PX150XL/color_')) == 4, 'COLOR-001 ssColors wheel took 2 more')
check(SS.consoleColors(SS, 'nonsense').startswith('Not possible') and any('Its options' in l for l in lua_list(T.logs)),
      'COLOR-001 COLOR-005 ssColors with an unknown option lists the options')

# a copy that comes after the batch was stopped is thrown away
T.loadDelay = 100
SS.consoleColors(SS)
run(0.5)
SS.finish(SS)
check(T.nodes[impl.rootNode].visible is True, 'COLOR-031 stopping shows the vehicle again')
n_deleted = len(T.deleted)
T.now = T.now + 200
T.tickLoads()
check(len(T.deleted) == n_deleted + 1, 'COLOR-025 late copy deleted at once')
T.loadDelay = 0.5

# --- which color option: the one the vehicle's XML calls the body, not the hubs
lua.execute('''
T.storeItem.configurations.designColor = { { name = "Yellow", index = 1 }, { name = "Black", index = 2 } }
T.xmlFiles["px150xl.xml"] = { ["vehicle.baseColorConfigurations#title"] = "$l10n_configuration_hubColor",
                              ["vehicle.designColorConfigurations#title"] = "$l10n_configuration_bodyColor" }
''')
SS.titleCache = None
name, title = SS.pickColorConfig(SS, T.storeItem)
check(name == 'designColor' and 'bodycolor' in title, f'COLOR-002 COLOR-003 body color wins over hub color ({name}, {title})')
lua.execute('T.xmlFiles["px150xl.xml"] = { ["vehicle.baseColorConfigurations#title"] = "$l10n_configuration_hubColor" }')
SS.titleCache = None
check(SS.pickColorConfig(SS, T.storeItem)[0] == 'designColor', 'COLOR-002 hub color passed over even without a body title')
lua.execute('T.xmlFiles["px150xl.xml"] = nil')
SS.titleCache = None
check(SS.pickColorConfig(SS, T.storeItem)[0] == 'baseColor', 'COLOR-002 no titles: baseColor first, as before')
check(SS.pickColorConfig(SS, T.storeItem, 'rimColor') == 'rimColor', 'COLOR-001 ssColors rimColor still picks that one')
lua.execute('T.storeItem.configurations.designColor = nil')

# --- quiet: other mods' drawing is muted for a batch, and put back after
T.drawn = 0
SS.consoleOrbit(SS)
T.otherModsDraw()
ad = G.FS25_AutoDrive.ADDrawingManager
check(T.drawn == 0 and ad.lines == 0, 'QUIET-001 QUIET-002 QUIET-003 during a batch: nothing drawn, also from copies in mod environments and their lookup tables')
run(40)
T.otherModsDraw()
check(lua.eval('rawget(_G, "drawFilledRect")') is None, 'QUIET-010 a metatable function is shadowed, then the shadow removed')
check(T.drawn == 6 and ad.lines == 1 and same(G.renderText, T.originalRenderText) and same(G.FS25_Courseplay.renderText, T.cpRenderText) and SS.muted is None,
      'QUIET-010 after the batch: all drawing back')
SS.consoleUi(SS, '1')
ad_before = ad.lines
T.otherModsDraw()
outside = T.drawn
G.Gui.draw(G.Gui)
in_menu = T.drawn
T.otherModsDraw()
check(outside == 6 and in_menu == 7 and T.drawn == 7 and ad.lines == ad_before,
      f'QUIET-020 UI shot: nothing drawn outside the menus (labels, key boxes, HUD), the menu itself draws ({outside}, {in_menu}, {T.drawn})')
run(2)
check(SS.consoleQuiet(SS, 'off').endswith('shown'), 'QUIET-030 ssQuiet off')
SS.consoleShot(SS)
T.otherModsDraw()
check(T.drawn == 13, 'QUIET-030 ssQuiet off: nothing muted')
run(2)
SS.consoleQuiet(SS, 'on')
SS.consoleShot(SS)
SS.session = None          # a batch that died half-way
run(0.1)
check(SS.muted is None and same(G.renderText, T.originalRenderText), 'QUIET-011 never left muted when a batch dies')
SS.state = None

# --- every color: what is hitched changes color with it (a Ropa's header)
lua.execute("""
T.tractorItem = { xmlFilename = "m1240.xml", configurations = {
    baseColor = { { name = "Blue", index = 1 }, { name = "Red", index = 2 }, { name = "Yellow", index = 3 } } } }
T.tractor.configFileName = "m1240.xml"
T.tractor.configurations = { baseColor = 3 }
local get = g_storeManager.getItemByXMLFilename
g_storeManager.getItemByXMLFilename = function(self, f) if f == "m1240.xml" then return T.tractorItem end return get(self, f) end
T.loadLog, T.loadFails = {}, {}
function T.implement:getRootVehicle() return T.tractor end
""")
G.g_localPlayer.vehicle = T.tractor
SS.consoleTarget(SS, '')
check(SS.consoleColors(SS) == 'Going through the colors', 'every color with the tractor hitched')
run(30)
loads = [(l.file, l.cfg[l.config]) for l in lua_list(T.loadLog)]
head = [(f, c) for f, c in loads if f == 'px150xl.xml']
trac = [(f, c) for f, c in loads if f == 'm1240.xml']
check(head == [('px150xl.xml', 1), ('px150xl.xml', 2), ('px150xl.xml', 4)] and trac == [('m1240.xml', 2), ('m1240.xml', 2), ('m1240.xml', 1)],
      f'COLOR-030 each color: a copy of the header AND of the tractor, Red as Red, else by place (Green Metallic -> 2nd, Blue -> Blue) ({loads})')
check(SS.session is None and T.nodes[T.tractor.rootNode].visible is True and T.nodes[T.implement.rootNode].visible is True,
      'COLOR-031 afterwards both shown again')
lua.execute('T.tractor.configFileName = nil')

# --- ssMove: the machine with its header to an open, flat place, and back
lua.execute("""
T.hitch = { detached = 0, attached = {}, physicsOff = 0, physicsOn = 0 }
T.implement.attachedTo = T.tractor
function T.tractor:getAttachedImplements() return T.implement.attachedTo == self and { { object = T.implement, jointDescIndex = 2 } } or {} end
function T.tractor:detachImplementByObject(o) T.hitch.detached = T.hitch.detached + 1; o.attachedTo = nil end
function T.tractor:attachImplement(o, input, joint, noEvent, index, lowered) table.insert(T.hitch.attached, { input, joint, lowered }); o.attachedTo = self end
T.tractor.spec_attacherJoints = { attacherJoints = { {}, { moveDown = true } } }
function T.implement:getActiveInputAttacherJointDescIndex() return 1 end
function T.implement:getAttacherVehicle() return self.attachedTo end
local function place(v, x, y, z, rx, ry, rz, parts)
    if v.components ~= nil then
        for i, c in ipairs(v.components) do local o = T.nodes[c.node]; o.x, o.y, o.z = parts[i][1][1], parts[i][1][2], parts[i][1][3] end
    else
        local o = T.nodes[v.rootNode]; o.x, o.y, o.z = x, y, z
    end
end
for _, v in ipairs({ T.tractor, T.implement }) do
    v.setAbsolutePosition = place
    v.removeFromPhysics = function() T.hitch.physicsOff = T.hitch.physicsOff + 1 end
    v.addToPhysics = function() T.hitch.physicsOn = T.hitch.physicsOn + 1 end
end
function overlapBox(x, y, z, rx, ry, rz, ex, ey, ez, cb, target, mask)
    local n = 0
    for _, o in ipairs(T.obstacles) do
        if math.abs(o.x - x) < ex + o.r and math.abs(o.z - z) < ez + o.r and math.abs(o.y - y) < ey + o.r then
            n = n + 1; target[cb](target, o.id)
        end
    end
    return n
end
""")
def pos(node):
    o = T.nodes[node]; return (o.x, o.y, o.z)
before = {n: pos(n) for n in (T.tractor.rootNode, T.implement.rootNode, T.implement.components[2].node)}
gap = math.dist(before[T.tractor.rootNode], before[T.implement.rootNode])
# a building where the first place would be (40 m out, straight ahead in +z)
lua.execute('T.obstacles = { { id = 777, x = 96.25, y = 101.5, z = 90, r = 3 } }')
msg = SS.consoleMove(SS)
after = {n: pos(n) for n in before}
moved = math.dist(after[T.tractor.rootNode], before[T.tractor.rootNode])
check(msg.startswith('Moved M1240 with 1 hitched') and 35 < moved < 45 and abs(math.dist(after[T.tractor.rootNode], after[T.implement.rootNode]) - gap) < 1e-6
      and after[T.implement.rootNode][2] - after[T.implement.components[2].node][2] == 0,
      f'MOVE-001 MOVE-003 MOVE-004 MOVE-011 ssMove: tractor and header moved together, {moved:.0f} m, still {gap:.1f} m apart ({msg})')
check(abs(after[T.tractor.rootNode][2] - 90) > 1 or abs(after[T.tractor.rootNode][0] - 100) > 1, 'MOVE-012 the blocked place (a building) was passed over')
h = G.T.hitch
att = lua_list(h.attached)
check(h.detached == 1 and len(att) == 1 and att[0][1] == 1 and att[0][2] == 2 and att[0][3] is True
      and h.physicsOff == 2 and h.physicsOn == 2 and same(G.T.implement.attachedTo, G.T.tractor),
      'MOVE-002 unhitched, physics off, moved, physics on, hitched again on the same hitch, still lowered')
check(SS.consoleMove(SS) == 'Already moved: ssMove back first', 'MOVE-001 not twice')
check(SS.consoleMove(SS, 'back').startswith('Back where it was: M1240'), 'MOVE-020 ssMove back')
check(all(math.dist(pos(n), before[n]) < 1e-6 for n in before) and same(G.T.implement.attachedTo, G.T.tractor),
      'MOVE-020 back exactly where it was, header on')
lua.execute('T.obstacles = {}')
# ssSpot: here, the way you look
lua.execute('T.nodes[999] = { x = 0, y = 0, z = 0, dir = { 1, 0, 0 }, rot = { 0, 0, 0 }, visible = true }')
G.g_cameraManager.active = 999
lua.execute('function g_localPlayer:getPosition() return 300, 100, -200 end')
check(SS.consoleSpot(SS).startswith('Spot for'), 'MOVE-030 ssSpot saved')
saved = T.xmlSaved[T.SETTINGS]
check(saved['screenshotStudio.spots.spot(0)#x'] == '300.00' and saved['screenshotStudio.spots.spot(0)#z'] == '-200.00', 'MOVE-030 the spot is in settings.xml')
msg = SS.consoleMove(SS)
t_after = pos(T.tractor.rootNode); i_after = pos(T.implement.rootNode)
mid = ((t_after[0] + i_after[0]) / 2, (t_after[2] + i_after[2]) / 2)
check(msg.endswith('to your spot') and math.dist(mid, (300, -200)) < 4, f'MOVE-004 MOVE-010 ssMove: to the saved spot ({msg}, {mid})')
SS.consoleMove(SS, 'back')
SS.consoleSpot(SS, 'clear')
# trees: rays hit only trunks; a trunk near the line of sight means branches in the picture
lua.execute('T.obstacles = {}')
G.g_localPlayer.vehicle = None
plain = pos_of(SS.viewOf(SS, T.implement))
mid = [(plain[i] + plain[i + 3]) / 2 for i in range(3)]
lua.execute(f'T.obstacles = {{ {{ id = 901, x = {mid[0]}, y = {mid[1] + 3.5}, z = {mid[2]}, r = 0.3 }} }}')
T.logs = lua.table_from([])
real_ray = G.raycastClosest
G.raycastClosest = None                      # only the crown check can see it
moved = pos_of(SS.viewOf(SS, T.implement))
G.raycastClosest = real_ray
check(math.dist(moved[:3], plain[:3]) > 3 and any('trees (' in l for l in lua_list(T.logs)),
      'FRAME-022 a tree crown over the line of sight (the rays miss the trunk): the view moves, the log says trees')
lua.execute('T.obstacles = {}')
check(SS.spots[SS.mapId(SS)] is None, 'MOVE-031 ssSpot clear')
lua.execute('function g_localPlayer:getPosition() return 0, 100, 0 end')
G.g_cameraManager.active = 999
lua.execute('T.implement.attachedTo = nil; T.implement.getRootVehicle = nil')

# --- on foot: every color of the nearest vehicle; orbit the nearest mod building
G.g_localPlayer.vehicle = None
G.g_currentMission.vehicleSystem.vehicles[1] = impl
check(SS.getColorVehicle(SS) is None, 'TGT-011 on foot, 106 m away: no vehicle for every color')
lua.execute('function g_localPlayer:getPosition() return 90, 100, 60 end')
check(same(SS.getColorVehicle(SS), impl), 'TGT-011 on foot next to it: every color of that vehicle')
node = T.newNode(30, 100, 40)
G.g_currentMission.placeableSystem.placeables[1] = lua.table_from({'rootNode': node, 'customEnvironment': 'FS25_PigBarnWithRobot'})
t = SS.getOrbitTarget(SS)
check(t is not None and t.mod == 'FS25_PigBarnWithRobot' and t.radius == 18, 'TGT-010 FRAME-041 on foot: nearest mod building')

# --- ssEnter: on foot, into the nearest vehicle you can sit in, then an outside camera
G.g_currentMission.vehicleSystem.vehicles[2] = T.tractor
check(SS.consoleEnter(SS, 'nothing like it').startswith('No vehicle called'), 'TGT-050 ssEnter with an unknown name')
msg = SS.consoleEnter(SS, 'm12')
check(msg.startswith('Getting into M1240') and same(G.g_localPlayer.vehicle, T.tractor), f'TGT-050 ssEnter m12 ({msg})')
run(2.5)
check(T.tractor.camIndex == 2, 'TGT-053 then the outside camera')
check(T.tractor.motorOn is True, 'TGT-053 and the engine started (no "Please start the engine first!")')

# --- ssTarget / ssList: pick what to photograph by name, wherever it is
lua.execute('''
T.baler = { rootNode = T.newNode(500, 100, 500), customEnvironment = "FS25_KroneBigPack", size = { length = 8, width = 3, height = 3 } }
function T.baler:getName() return "Krone BiG Pack 1290" end
g_currentMission.vehicleSystem.vehicles[3] = T.baler
g_currentMission.vehicleSystem.vehicles[4] = { rootNode = T.newNode(91, 100, 61), isPallet = true }
T.barn = g_currentMission.placeableSystem.placeables[1]
function T.barn:getName() return "Pig Barn" end
function T.implement:getRootVehicle() return T.tractor end
''')
T.logs = lua.table_from([])
msg = SS.consoleList(SS)
listed = [l for l in lua_list(T.logs) if ' m  ' in l]
check(msg.startswith('3 found') and len(listed) == 3 and 'PX150 XL (FS25_PX150XL)  on M1240' in listed[0]
      and 'Pig Barn' in listed[2] and not any('Krone' in l for l in listed),
      f'TGT-026 ssList: what is near, nearest first, no pallets ({msg}; {listed})')
check(SS.consoleList(SS, 'krone').startswith('1 found'), 'TGT-026 ssList krone: the whole map by name')
check(SS.consoleTarget(SS, 'combine').startswith("Nothing called 'combine'"), 'TGT-021 ssTarget with an unknown name')
T.logs = lua.table_from([])
SS.consoleTarget(SS, 'combine')
check(any("Nearest: PX150 XL (FS25_PX150XL" in l for l in lua_list(T.logs)), 'TGT-021 not found: the log names what is nearest')
msg = SS.consoleTarget(SS, 'kronebigpack')
check('Krone BiG Pack 1290' in msg, f'TGT-020 ssTarget by the mod name (FS25_KroneBigPack) when the shop name differs ({msg})')
msg = SS.consoleTarget(SS, 'px150xl.xml')
check('PX150 XL' in msg, f'TGT-020 ssTarget by the XML file name ({msg})')
msg = SS.consoleTarget(SS, 'BiG', 'Pack')
check('Krone BiG Pack 1290 (FS25_KroneBigPack, 601 m)' in msg, f'TGT-020 ssTarget BiG Pack: the baler 601 m away ({msg})')
t = SS.getOrbitTarget(SS)
check(t.what == 'Krone BiG Pack 1290' and t.mod == 'FS25_KroneBigPack' and abs(t.x - 500) < 5 and abs(t.z - 500) < 5,
      'TGT-024 the orbit goes around the target, not what you sit in')
check(SS.getCurrentModName(SS) == 'FS25_KroneBigPack' and same(SS.getColorVehicle(SS), T.baler), 'TGT-024 TGT-030 folder and colors follow the target')
T.date = '20261113_090000'
SS.consoleShot(SS)
check(G.g_cameraManager.active == SS.camera, 'SHOT-031 TGT-040 clean shot of a target you are not in: the studio camera')
cam = T.nodes[SS.camera]
d = math.hypot(cam.x - 500, cam.z - 500)
check(7 <= d <= 30 and cam.y > 101, f'TGT-040 a front three-quarter view of it ({d:.1f} m away)')
run(4)
check(len(files('FS25_KroneBigPack/clean_20261113_090000')) == 1 and G.g_cameraManager.active != SS.camera,
      'SHOT-005 TGT-024 picture in the target mod folder, own camera back')
G.g_localPlayer.vehicle = None
G.g_localPlayer.vehicle = G.T.tractor
msg = SS.consoleEnter(SS)
tp = G.T.teleported
d = math.hypot(tp[1] - 500, tp[3] - 500) if tp else None
check(msg.startswith('Walking to Krone BiG Pack 1290') and G.g_localPlayer.vehicle is None and d is not None and 55 < d < 65,
      f'TGT-052 ssEnter: the baler has no seat, so out of the tractor and on foot 60 m from it ({msg}; {d})')

msg = SS.consoleTarget(SS, 'px150')
check('on M1240' in msg, f'TGT-020 ssTarget px150: the header on the tractor ({msg})')
SS.consoleEnter(SS)
check(same(G.g_localPlayer.vehicle, T.tractor), 'TGT-051 ssEnter: into the tractor the target hangs on')
check(SS.targetCamera(SS) is None and SS.getCurrentWhat(SS) == 'PX150 XL', 'TGT-024 TGT-031 TGT-041 sitting in the target: your own view, named after the target (not the tractor)')

msg = SS.consoleTarget(SS, 'pig')
check(msg.startswith('Target: building Pig Barn'), f'TGT-020 ssTarget pig: a building ({msg})')
check(SS.getOrbitTarget(SS).what == 'Pig Barn' and SS.consoleColors(SS) == 'Not possible (see log)', 'TGT-025 a building: orbit yes, colors no')
SS.consoleTarget(SS, 'krone')
T.baler.isDeleted = True
check(SS.getTarget(SS) is None and any('is gone' in l for l in lua_list(T.logs)), 'TGT-023 a sold target is let go')
check(SS.consoleTarget(SS, '').startswith('Target: what you sit in') and SS.target is None, 'TGT-022 ssTarget empty: back to normal')
T.date = '20261112_120000'
lua.execute('g_currentMission.vehicleSystem.vehicles[4] = nil; g_currentMission.vehicleSystem.vehicles[3] = nil; T.implement.getRootVehicle = nil')

# --- autorun: steps one after the other, only for its save, only fresh, read once
AUTORUN = 'C:/profile/modSettings/FS25_ScreenshotStudio/autorun.xml'
def write_autorun(steps, save='3', created='20261112_115500'):
    values = {'autorun#savegame': save, 'autorun#created': created}
    for i, step in enumerate(steps):
        values[f'autorun.step({i})'] = step
    T.xmlFiles[AUTORUN] = lua.table_from(values)
    SS.autorunChecked = None

write_autorun(['ssShot'], save='5')
run(1)
check(SS.autorun is None and T.xmlFiles[AUTORUN] is not None, 'AUTO-003 autorun for another save: not run, left alone')
write_autorun(['ssShot'], created='20261112_110000')
run(1)
check(SS.autorun is None and T.xmlFiles[AUTORUN] is None, 'AUTO-004 autorun older than 20 minutes: not run, deleted')
check(SS.stampMinutes('last tuesday') is None and SS.stampMinutes('20270101_000000') - SS.stampMinutes('20261231_235900') == 1,
      'AUTO-004 minutes count across the new year')

G.g_localPlayer.vehicle = None
before = len(T.files)
write_autorun(['ssEnter', 'ssLight golden', 'ssShot', 'ssBurst 2 1', 'wait 2', 'bogus step', 'ssLight off', 'quit'])
run(1)
check(SS.autorun is not None and T.xmlFiles[AUTORUN] is None, 'AUTO-005 autorun read and deleted at once')
run(8.5)
check(SS.autorun.index == 0, 'AUTO-010 first step only after 10 s (the map streams in)')
run(40)
logs = [l for l in lua_list(T.logs) if 'autorun:' in l]
check(SS.autorun is None and T.exited is True, 'AUTO-040 autorun finished and quit the game')
check(any('step 1/8 ssEnter -> Getting into M1240' in l for l in logs) and same(G.g_localPlayer.vehicle, T.tractor),
      'AUTO-012 AUTO-020 step ssEnter got in')
check(any('step 6/8 bogus step -> unknown step' in l for l in logs), 'AUTO-023 an unknown step is logged and skipped')
check(any('done, 3 picture(s)' in l for l in logs), f"AUTO-040 pictures counted ({[l for l in logs if 'done' in l]})")
check(env.dayTime == 8 * 3600000 and SS.light is None, 'AUTO-011 ssLight off ran after the burst was done')
order = [re.search(r'step (\d+/\d+ .*?) ->', l).group(1) for l in logs if ' -> ' in l]
check(order == ['1/8 ssEnter', '2/8 ssLight golden', '3/8 ssShot', '4/8 ssBurst 2 1', '5/8 wait 2', '6/8 bogus step', '7/8 ssLight off'],
      f'AUTO-011 AUTO-012 steps in order ({order})')

# waitgo: a step done by hand waits for the runner's go file (next / Right Shift + 9), or its max time
T.exited = None
write_autorun(['waitgo', 'ssLight golden', 'waitgo 5', 'ssLight off', 'quit'])
run(13)
check(SS.autorun is not None and SS.autorun.index == 1 and SS.autorun.go is not None,
      'AUTO-022 waitgo: the autorun waits at step 1')
run(30)
check(SS.autorun.index == 1 and T.exited is None, 'AUTO-022 waitgo: still waiting without the go file')
GO1 = 'C:/profile/modSettings/FS25_ScreenshotStudio/autorun_go_1.txt'
T.files[GO1] = True
run(3)
logs = [l for l in lua_list(T.logs) if 'autorun:' in l]
check(any('go (step 1)' in l for l in logs) and T.files[GO1] is None and SS.autorun.index >= 2,
      'AUTO-022 waitgo: the go file lets it go on, and is deleted')
run(12)
logs = [l for l in lua_list(T.logs) if 'autorun:' in l]
check(any('waited 5 s for step 3, going on' in l for l in logs) and T.exited is True,
      'AUTO-022 waitgo 5: goes on by itself after 5 s, then the rest runs and it quits')

# an open game (runner --stay) takes the next autorun without a restart, after 1 s instead of 10
write_autorun(['ssShot'])
SS.autorunChecked = True
run(3)
logs = [l for l in lua_list(T.logs) if 'autorun:' in l]
check(any('started, 1 steps, first in 1 s' in l for l in logs) and T.xmlFiles[AUTORUN] is None,
      'AUTO-010 a new autorun.xml in an open game: picked up within a few seconds, first step after 1 s')
run(10)
check(SS.autorun is None, 'and done')
n_before = len([l for l in lua_list(T.logs) if 'not run' in l])
write_autorun(['ssShot'], save='7', created='20261112_115600')
SS.autorunChecked = True
run(10)
check(len([l for l in lua_list(T.logs) if 'not run' in l]) == n_before + 1, 'AUTO-003 an autorun for another save: said once, not every check')
T.xmlFiles[AUTORUN] = None

# quit waits while render is on trial: a crash right after the last shot must still count
SS.consoleMethod(SS, 'render_png')
T.exited = None
write_autorun(['ssShot', 'quit'])
run(13)
check(SS.trying == 'render_png' and SS.autorun is not None and T.exited is None, 'AUTO-041 METHOD-027 quit waits for the render trial')
run(8)
check(SS.trying is None and SS.renderOk and T.exited is True, 'AUTO-041 trial over: then it quits')

# --- menus: ssMenu opens a screen, a dialog or an in-game menu page (a mod's page too)
lua.execute("""
InGameMenu = {}
T.gui = { shown = {}, dialogs = {}, page = nil }
T.mapFrame = { name = "InGameMenuMapFrame" }
T.uwm = {}                                  -- Player Trading+'s page: no name of its own
T.menu = { pageFrames = { T.mapFrame, T.uwm } }
function T.menu:goToPage(f) if f ~= T.blocked then T.gui.page = f; self.currentPage = f end end
g_gui = { screenControllers = { [InGameMenu] = T.menu },
          frames = { UWMFrame = { target = T.uwm } },
          guis = { InGameMenu = {}, ShopMenu = {}, UWMOrderDialog = {}, UWMFrame = { target = T.uwm } } }
function g_gui:showGui(n) table.insert(T.gui.shown, n) end
function g_gui:showDialog(n) table.insert(T.gui.dialogs, n) end
""")
T.logs = lua.table_from([])
msg = SS.consoleMenu(SS)
logs = '\n'.join(lua_list(T.logs))
check(msg.startswith('2 menu pages, 4 screens') and '1 InGameMenuMapFrame, 2 UWMFrame' in logs and 'ShopMenu' in logs,
      f'MENU-001 MENU-002 ssMenu lists the menu pages (a mod page named by the GUI it was loaded as) and screens ({msg})')
msg = SS.consoleMenu(SS, 'uwm')
G.Gui.update(); G.Gui.update()
check(msg == 'In-game menu, going to page UWMFrame' and lua_list(G.T.gui.shown)[-1] == 'InGameMenu' and same(G.T.menu.currentPage, G.T.uwm)
      and SS.pendingPage is None and any('In-game menu on page UWMFrame' in l for l in lua_list(T.logs)),
      'MENU-003 MENU-004 ssMenu uwm: the menu opens, then goes to Player Trading+\'s page and checks it is there')
SS.consoleMenu(SS, '1'); G.Gui.update(); G.Gui.update()
check(same(G.T.menu.currentPage, G.T.mapFrame), 'MENU-003 ssMenu 1: a page by number')
lua.execute('T.blocked = T.uwm; T.menu.currentPage = T.mapFrame; T.menu.enabled = { [T.uwm] = function() return false end }')
T.logs = lua.table_from([])
SS.consoleMenu(SS, 'uwm')
for _ in range(35): G.Gui.update()
check(SS.pendingPage is None and any("page UWMFrame didn't open (its enabled check in menu.enabled says false; the menu is on InGameMenuMapFrame; pages off now: UWMFrame)" in l for l in lua_list(T.logs)),
      'MENU-005 a page that stays off: the log says so, with its enabled check')
# in an autorun, a UI shot after a page that didn't open is skipped
SS.autorun = lua.table_from({'steps': lua.table_from([]), 'index': 0, 'nextAt': 0, 'pictures': 0})
check(SS.consoleUi(SS, '1') == "Skipped: the page UWMFrame didn't open" and SS.session is None, 'MENU-008 autorun: no UI shot of the wrong page')
SS.consoleMenu(SS, 'close')
check(SS.menuFailed is None, 'MENU-007 ssMenu close forgets it')
SS.autorun = None
lua.execute('T.blocked = nil')
check(SS.consoleMenu(SS, 'ShopMenu') == 'Opened ShopMenu' and lua_list(G.T.gui.shown)[-1] == 'ShopMenu', 'MENU-006 ssMenu ShopMenu: a screen')
check(SS.consoleMenu(SS, 'orderdialog') == 'Opened UWMOrderDialog' and lua_list(G.T.gui.dialogs)[-1] == 'UWMOrderDialog', 'MENU-006 a dialog with showDialog')
check(SS.consoleMenu(SS, 'close') == 'Menus closed' and lua_list(G.T.gui.shown)[-1] == '', 'MENU-007 ssMenu close')
check(SS.consoleMenu(SS, 'nothing').startswith('No screen, dialog or menu page called nothing'), 'MENU-006 unknown name')
check(SS.consoleKeys(SS, 'ctrl+f', 'tractor') == 'Keys for the runner to type: ctrl+f tractor', 'MENU-040 ssKeys: a note for the runner')
# ssType: the text straight into the screen's text field (Searchables' box reads it every frame)
lua.execute("""
local function field(id, visible)
    local f = { id = id, text = "", visible = visible }
    function f:setText(t) self.text = t end
    function f:getText() return self.text end
    function f:setForcePressed() end
    function f:getIsVisible() return self.visible end
    return f
end
T.hidden, T.other, T.search = field("hiddenField", false), field("nameInput", true), field("searchablesInput", true)
g_gui.currentGui = { elements = { { elements = { T.hidden, T.other } }, { elements = { { elements = { T.search } } } } } }
""")
check(SS.consoleType(SS, 'tractor') == "Typed 'tractor' into searchablesInput" and G.T.search.text == 'tractor' and G.T.other.text == '',
      'MENU-020 ssType: into the visible field whose id says search, deep in the screen')
lua.execute('T.search.visible = false')
check(SS.consoleType(SS, 'big', 'pack') == "Typed 'big pack' into nameInput", 'CON-003 MENU-020 no search field: the first visible one, words joined')
lua.execute('T.qty = T.search; T.qty.id = "qtyInput"; T.qty.visible = true; T.qty.text = ""')
check(SS.consoleType(SS, 'qty', '20000') == "Typed '20000' into qtyInput" and G.T.qty.text == '20000' and G.T.other.text == 'big pack',
      'MENU-021 ssType qty 20000: the first word names the field (part of its id), the rest goes in')
# ssClick: a button of the open dialog or screen by its text, else its id (a page's own tabs, New)
lua.execute("""
T.clicked = {}
local function button(id, text, visible, disabled)
    local b = { id = id, text = text, visible = visible, target = { name = "frame" } }
    function b.onClickCallback(target, el) table.insert(T.clicked, target.name .. ":" .. el.id) end
    function b:getIsDisabled() return disabled == true end
    function b:raiseCallback(name, ...) return self[name](self.target, ...) end
    return b
end
T.hiddenPage = { visible = false, elements = { button("otherTab", "Incoming", true) } }
T.page = { elements = { button("mainTabs[1]", "Incoming", true), button("mainTabs[2]", "Outgoing", true),
    button("newButton", "New", true), button("clearButton", "", true), button("offButton", "Pay", true, true) } }
g_gui.currentGui = { elements = { T.hiddenPage, T.page } }
""")
check(SS.consoleClick(SS, 'outgoing') == 'Clicked Outgoing' and lua_list(G.T.clicked) == ['frame:mainTabs[2]'],
      'MENU-030 MENU-031 ssClick outgoing: the button with that text, its callback on its target')
check(SS.consoleClick(SS, 'Incoming') == 'Clicked Incoming' and lua_list(G.T.clicked)[-1] == 'frame:mainTabs[1]',
      'MENU-030 a hidden page and its buttons are skipped')
check(SS.consoleClick(SS, 'clear') == 'Clicked clearButton' and lua_list(G.T.clicked)[-1] == 'frame:clearButton', 'MENU-030 no text: by its id')
check(SS.consoleClick(SS, 'pay') == "The button 'pay' is disabled" and len(lua_list(G.T.clicked)) == 3, 'MENU-031 a disabled button is not clicked')
check(SS.consoleClick(SS, 'nothing') == "No button 'nothing' here: ssClick lists them"
      and SS.consoleClick(SS) == 'Buttons: Incoming, Outgoing, New, clearButton, Pay', 'MENU-031 MENU-032 unknown: ssClick alone lists them')
lua.execute("""
T.dialog = { elements = { { id = "yesButton", text = "New", target = { name = "dialog" },
    onClickCallback = function(target, el) table.insert(T.clicked, target.name .. ":" .. el.id) end } } }
g_gui.dialogs = { T.dialog }
""")
check(SS.consoleClick(SS, 'new') == 'Clicked New' and lua_list(G.T.clicked)[-1] == 'dialog:yesButton',
      'MENU-030 MENU-031 an open dialog comes before the screen under it (no raiseCallback: called directly)')
lua.execute('g_gui.dialogs = {}')
lua.execute('g_gui.currentGui = { elements = {} }')
# ssTab: a tab of the open page (Settings > Controls)
lua.execute("""
T.settings = { subCategoryPaging = { texts = { "General", "Display", "Controls" }, state = 1 } }
function T.settings.subCategoryPaging:setState(i, force) self.state = i; T.tabForced = force end
T.menu.currentPage = T.settings
""")
check(SS.consoleTab(SS, 'controls') == 'Tab Controls' and G.T.settings.subCategoryPaging.state == 3 and G.T.tabForced is True,
      'MENU-011 ssTab controls: the page switches to its Controls tab (with the change event)')
check(SS.consoleTab(SS, 'nothing') == 'Tabs: General, Display, Controls | pages: InGameMenuMapFrame, UWMFrame'
      and SS.consoleTab(SS, '2') == 'Tab Display', 'MENU-011 MENU-013 ssTab: a wrong name lists the tabs and pages, a number works')
lua.execute('T.menu.currentPage = T.mapFrame')
check(SS.consoleTab(SS, 'uwm') == 'Page UWMFrame' and same(G.T.menu.currentPage, G.T.uwm), 'MENU-012 ssTab uwm: no tab row, a page of the screen by name')
lua.execute('T.settingsScreen = { pageFrames = { T.settings }, currentPage = T.settings }; function T.settingsScreen:goToPage(f) self.currentPage = f end')
lua.execute('g_gui.currentGui = { target = T.settingsScreen }')
check(SS.consoleTab(SS, 'controls') == 'Tab Controls', 'MENU-010 ssTab on the open screen (SettingsScreen), not only the in-game menu')
lua.execute('g_gui.currentGui = { elements = {} }')
check(SS.consoleType(SS, 'x') == 'No text field on this screen', 'MENU-020 no field at all')

# an autorun with a menu open: the game pauses the mission's update, the GUI keeps updating
SS.consoleMethod(SS, 'screen')
T.exited = None
T.saveCalls = 0
write_autorun(['ssFolder FS25_PlayerTradingPlus', 'ssMenu uwm', 'ssUi 1', 'ssKeys ctrl+f tractor', 'ssMenu close', 'quit'])
run(11)                                     # read, 10 s, first step
for _ in range(400):                        # 20 s with only the GUI updating
    T.now = T.now + 0.05
    G.Gui.update()
logs = [l for l in lua_list(T.logs) if 'autorun:' in l]
check(T.saveCalls == 1 and len(files('FS25_PlayerTradingPlus/ui_')) == 1 and T.exited is True,
      f'AUTO-030 SHOT-052 with only the menu updating: page opened, UI shot in the mod folder, quit ({T.saveCalls})')
check(any('ssKeys ctrl+f tractor -> Keys for the runner to type: ctrl+f tractor' in l for l in logs),
      'AUTO-012 MENU-040 the keys are in the log for the runner')

SS.deleteMap(SS)
check(SS.camera is None and T.commands['ssShot'] is None, 'CON-010 deleteMap removes camera and commands')

# --- the spec modules: fresh games, one area of docs/specs each
for name in sorted(f[:-3] for f in os.listdir(os.path.dirname(os.path.abspath(__file__)))
                   if f.startswith("lua_") and f.endswith(".py")):
    ss_harness.section(name)
    importlib.import_module(name)

ss_harness.finish()
