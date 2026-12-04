"""Light presets (docs/specs/light.md, LIGHT): time, weather, mist, back to the old time.
Run by tests/test_screenshot_studio.py."""
from ss_harness import Game, check, lua_list

HOUR = 3600000

g = Game()
SS, T, G = g.SS, g.T, g.G
check([(l.id, l.hour, l.weather, l.text, l.fog is True) for l in lua_list(SS.LIGHTS)] == [
    ("golden", 18.5, "SUN", "golden hour", False), ("morning", 7.25, "SUN", "morning mist", True),
    ("midday", 12.5, "SUN", "midday sun", False), ("overcast", 13.0, "CLOUDY", "overcast, soft light", False)],
    "LIGHT-001 the four presets, their hours, weather and mist")

g.ex("""T.timeCalls, T.lightUpdates = {}, 0
function T.env:setEnvironmentTime(md, d, t, dpp, delta)
    table.insert(T.timeCalls, { md, d, t, dpp, delta }); self.currentMonotonicDay, self.currentDay, self.dayTime = md, d, t end
T.env.lighting.update = function(self, dt, force) T.lightUpdates = T.lightUpdates + 1; T.lightForce = force end
T.env.daysPerPeriod = 3""")
msg = SS.consoleLight(SS, "golden", "16.4999")
call = lua_list(lua_list(T.timeCalls)[-1])
check(call == [10, 10, int(16.4999 * HOUR), 3, False] and T.lightUpdates == 1 and T.lightForce is True,
      f"LIGHT-003 the same monotonic day, day and days per period, the hour in ms rounded down, lighting updated ({call})")
check(msg == "Light 1/4: golden hour, 16:30. Again for the next." and g.notes()[-1] == "Screenshot Studio: " + msg,
      f"LIGHT-004 the answer and the notification ({msg})")
check(T.weather == "SUN", "LIGHT-003 its weather through the game's weather command")
check(SS.consoleLight(SS, "golden", "16.5").startswith("Light 1/4: golden hour, 16:30") and T.env.dayTime == 16.5 * HOUR,
      "LIGHT-021 ssLight golden 16.5 is 16:30")
msg = SS.consoleLight(SS, "golden", "16.999")
check(msg.startswith("Light 1/4: golden hour, 17:00."), f"LIGHT-004 the hour rounded to the minute: 16.999 is 17:00, not 16:60 ({msg})")
# unknown weather type, what the command answers
g.ex("WeatherType.CLOUDY = nil")
g.clear_logs()
SS.consoleLight(SS, "overcast")
check(any("Weather type CLOUDY doesn't exist here, keeping the weather" in l for l in g.logs()) and T.weather == "SUN",
      "LIGHT-005 an unknown weather type is left out, logged")
g.ex("WeatherType.CLOUDY = 2; T.env.weather.consoleCommandWeatherSet = function(self, t) T.weather = t; return 'Weather set to ' .. t end")
g.clear_logs()
SS.consoleLight(SS, "overcast")
check(any("Weather CLOUDY: Weather set to CLOUDY" in l for l in g.logs()), "LIGHT-005 what the weather command answers is logged")
# the game refuses the time
g.ex("function T.env:setEnvironmentTime() error('frozen') end")
SS.light = None
msg = SS.consoleLight(SS, "midday")
check(msg.startswith("Light failed: ") and "frozen" in msg and g.notes()[-1] == "Screenshot Studio: " + msg and SS.light is None,
      f"LIGHT-006 refused: the answer, the notification, no preset ({msg})")
msg = SS.consoleLight(SS, "off")
check(msg.startswith("Restore failed: ") and "frozen" in msg, f"LIGHT-020 the game refuses the old time: Restore failed ({msg})")

# --- mist
g = Game()
SS, T, G = g.SS, g.T, g.G
g.ex("T.fogTimes = {}; function T.fogUpdater:setTargetFog(fog, t) self.targetFog = fog; table.insert(T.fogTimes, t) end")
SS.consoleLight(SS, "morning")
fog = T.fogUpdater.targetFog
check(fog.groundFogCoverageEdge0 == 0.05 and fog.groundFogCoverageEdge1 == 0.9 and fog.groundFogExtraHeight == 20
      and fog.groundFogGroundLevelDensity == 0.7 and fog.heightFogMaxHeight == 600 and fog.heightFogGroundLevelDensity == 0.35
      and fog.groundFogStartDayTimeMinutes == 0 and fog.groundFogEndDayTimeMinutes == 1439 and fog.groundFogWeatherTypes[1] is True
      and lua_list(T.fogTimes) == [1000], "LIGHT-010 the mist's values, all day, also in sunshine, over 1 second")
SS.consoleLight(SS, "off")
check(T.fogUpdater.targetFog == "gameFog" and T.env.dayTime == 8 * HOUR, "LIGHT-011 back to the old time: the game's fog back")
# no fog to set
g = Game()
SS, T = g.SS, g.T
g.ex("T.env.weather.seasonToFog = {}")
msg = SS.consoleLight(SS, "morning")
check(msg == "Light 2/4: morning mist, 07:15 (no fog in this game). Again for the next."
      and T.env.dayTime == 7.25 * HOUR, f"LIGHT-012 no fog: the light changes, the answer says so ({msg})")

# --- back to the old time
g = Game()
SS, T = g.SS, g.T
SS.consoleLight(SS, "golden")
SS.consoleLight(SS, "overcast")
msg = SS.consoleGolden(SS)
check(msg == "Time is back to where it was (the weather stays as it is)." and g.notes()[-1] == "Screenshot Studio: " + msg
      and T.env.dayTime == 8 * HOUR and T.weather == "CLOUDY", "LIGHT-020 the old time back, the weather left, the notification")
check(SS.consoleGolden(SS, "17").startswith("Light 1/4: golden hour, 17:00"), "LIGHT-022 ssGolden 17")
check(SS.consoleLight(SS, "") .startswith("Light 2/4"), "LIGHT-002 ssLight alone: the next preset")
SS.lightSaved = None
check(SS.consoleLight(SS, "off") == "Light: the game's own" and SS.light is None, "LIGHT-023 no remembered time: Light: the game's own")
g.G.g_currentMission.environment = None
check(SS.consoleLight(SS, "golden") == "No environment", "LIGHT-023 no environment")
g = Game()
SS = g.SS
SS.consoleLight(SS, "golden")
SS.deleteMap(SS)
check(SS.light is None and SS.lightSaved is None, "LIGHT-024 leaving the game forgets the preset and the time")

# --- saving while a preset is on: the savegame gets the remembered time
g = Game(before="""FSCareerMissionInfo = {}
function FSCareerMissionInfo:saveToXMLFile(arg)
    local env = g_currentMission.environment
    T.saved = { env.currentMonotonicDay, env.currentDay, env.dayTime, self, arg }
    return "saved", nil, 3
end""")
SS, T = g.SS, g.T
g.ex("T.timeCalls = {}; local set = T.env.setEnvironmentTime; function T.env:setEnvironmentTime(...) table.insert(T.timeCalls, { ... }); return set(self, ...) end")
info = g.ev("{ name = 'career' }")
res = g.ev("function(info) return { FSCareerMissionInfo.saveToXMLFile(info, 'x') } end")(info)
check(res[1] == "saved" and res[3] == 3 and g.ev("select('#', FSCareerMissionInfo.saveToXMLFile({}, 'x'))") == 3
      and len(lua_list(T.timeCalls)) == 0 and T.saved[3] == 8 * HOUR,
      "LIGHT-025 without a preset the save is left alone (no time set, what it returns passed on)")
SS.consoleLight(SS, "golden")
g.ex("T.env.dayTime = T.env.dayTime + 60000; T.env.currentDay = 10")   # a game minute went by
g.clear_logs()
calls_before = len(lua_list(T.timeCalls))
res = g.ev("function(info) local a, b, c = FSCareerMissionInfo.saveToXMLFile(info, 'x'); return { a, b, c } end")(info)
saved = lua_list(T.saved)
check(saved[0] == 10 and saved[1] == 10 and saved[2] == 8 * HOUR and g.same(saved[3], info) and saved[4] == "x",
      f"LIGHT-025 the savegame gets the remembered day and time, not the preset's hour ({saved[:3]})")
check(T.env.dayTime == 18.5 * HOUR + 60000 and SS.light == 1 and len(lua_list(T.timeCalls)) == calls_before + 2
      and res[1] == "saved" and res[3] == 3,
      f"LIGHT-025 right after the save the preset's time comes back, the preset stays on ({T.env.dayTime})")
check(any("Saving with the game's own time; the light preset comes back after the save" in l for l in g.logs()),
      "LIGHT-025 the log says so")
