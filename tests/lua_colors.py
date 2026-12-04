"""Every color (docs/specs/colors.md, COLOR): which option, the pictures, the copies and what is hitched.
Run by tests/test_screenshot_studio.py."""
from ss_harness import BASE, Game, check, lua_list


def color_game(**kw):
    g = Game(**kw)
    g.SS.consoleMethod(g.SS, "screen")
    return g


def pick(g, item, name=None):
    g.SS.titleCache = None
    r = g.SS.pickColorConfig(g.SS, item, name) if name else g.SS.pickColorConfig(g.SS, item)
    return r[0] if isinstance(r, tuple) else r


# --- which option
g = color_game()
SS, T = g.SS, g.T
g.ex("""T.item = { xmlFilename = "v.xml", configurations = {
    baseColor = { { name = "A" }, { name = "B", isSelectable = false } },
    designColor = { { name = "A" }, { name = "B" } },
    rimColor = { { name = "A" }, { name = "B" } },
    wheel = { { name = "narrow" } } } }""")
check(pick(g, T.item) == "designColor", "COLOR-002 an option with only one selectable choice isn't a candidate")
check(pick(g, T.item, "wheel") == "wheel" and pick(g, T.item, "nope") is None, "COLOR-001 ssColors <option>: any option it has, any number of choices")
g.ex('T.xmlFiles["v.xml"] = { ["vehicle.designColorConfigurations#title"] = "Seat color", ["vehicle.rimColorConfigurations#title"] = "Frame" }')
check(pick(g, T.item) == "rimColor", "COLOR-002 a seat color is passed over for the next candidate")
for word in ("hub", "rim", "wheel", "tire", "tyre", "felge", "nabe", "seat", "sitz", "interior", "innen", "leather", "leder",
             "light", "beacon", "glass"):
    g.ex(f'T.xmlFiles["v.xml"] = {{ ["vehicle.designColorConfigurations#title"] = "x {word} x", ["vehicle.rimColorConfigurations#title"] = "Frame" }}')
    check(pick(g, T.item) == "rimColor", f"COLOR-002 a title with '{word}' is passed over")
g.ex('T.xmlFiles["v.xml"] = { ["vehicle.designColorConfigurations#title"] = "Hub", ["vehicle.rimColorConfigurations#title"] = "Rim" }')
check(pick(g, T.item) == "designColor", "COLOR-002 all passed over: the first candidate")
for word in ("Body", "PAINT", "Karosserie", "Lackierung"):
    g.ex(f'T.xmlFiles["v.xml"] = {{ ["vehicle.designColorConfigurations#title"] = "Frame", ["vehicle.rimColorConfigurations#title"] = "{word}" }}')
    check(pick(g, T.item) == "rimColor", f"COLOR-002 COLOR-003 a title with '{word.lower()}' wins (any case)")
g.ex("""T.item.configurations.baseMaterial = { { name = "M1" }, { name = "M2" } }
T.xmlFiles["v.xml"] = nil""")
check(pick(g, T.item) == "baseMaterial", "COLOR-002 the order: baseColor, baseMaterial, designColor, ...")
# the title's translation, read once
g.ex("""T.item.configurations.baseMaterial = nil
T.item.customEnvironment = "FS25_V"
T.xmlFiles["v.xml"] = { ["vehicle.designColorConfigurations#title"] = "Frame", ["vehicle.rimColorConfigurations#title"] = "$l10n_configuration_x" }
g_i18n = { getText = function(self, key, env) T.asked = key .. "|" .. tostring(env); return "Lackierung" end }
T.loadsXml = 0
local lx = loadXMLFile
function loadXMLFile(n, p) if p == "v.xml" then T.loadsXml = T.loadsXml + 1 end return lx(n, p) end""")
SS.titleCache = None
name, title = SS.pickColorConfig(SS, T.item)
n1 = T.loadsXml
SS.configTitle(SS, T.item, "rimColor")
check(name == "rimColor" and title == "$l10n_configuration_x lackierung" and T.asked == "configuration_x|FS25_V",
      f"COLOR-003 an $l10n_ title counts with its translation in the vehicle's mod ({name}, {title})")
check(T.loadsXml == n1, "COLOR-003 read once per file and option")
# no candidate: another color option by name, then design
g.ex("""T.item2 = { xmlFilename = "w.xml", configurations = {
    zebraColor = { { name = "A" }, { name = "B" } }, appleColor = { { name = "A" }, { name = "B" } },
    plain = { { name = "A" }, { name = "B" } }, baseColor = { { name = "only" } } } }""")
check(pick(g, T.item2) == "appleColor", "COLOR-004 another color option, by name in alphabetical order")
g.ex("""T.item3 = { xmlFilename = "w.xml", configurations = { design = { { name = "A" }, { name = "B" } }, plain = { { name = "A" }, { name = "B" } } } }
g_vehicleConfigurationManager.getConfigurationSelectorType = function(self, n) return 1 end""")
check(pick(g, T.item3) == "design", "COLOR-004 then design")
g.ex("T.item3.configurations.design = { { name = 'A' } }")
check(pick(g, T.item3) is None, "COLOR-004 else none")
g.ex("g_vehicleConfigurationManager = nil")
check(pick(g, T.item2) == "appleColor" and pick(g, g.ev("{ configurations = { paintJob = { {}, {} } } }")) is None,
      "COLOR-004 the game can't tell: by 'color' in the name")

# --- not possible: no option, no shop entry
g = color_game()
SS, T = g.SS, g.T
g.ex("T.storeItem.configurations = { wheel = { { name = 'a' } } }")
g.clear_logs()
check(SS.consoleColors(SS) == "Not possible (see log)" and g.notes()[-1] == "Screenshot Studio: no color options on PX150 XL"
      and any("Every color: PX150 XL has no color option. Its options: " in l for l in g.logs()),
      "COLOR-005 no option: the log, the notification, the answer")
g.ex("T.storeItem.configurations = { wheel = { { name = 'a' }, { name = 'b' } }, rimColor = { { name = 'a' }, { name = 'b' }, { name = 'c' } } }")
g.clear_logs()
SS.consoleColors(SS, "nope")
check(any(l.endswith("Every color: PX150 XL has no color option called nope. Its options: rimColor (3), wheel (2)") for l in g.logs()),
      f"COLOR-001 the options with more than one choice, sorted ({[l for l in g.logs() if 'Its options' in l]})")
g.ex("T.implement.configFileName = 'unknown.xml'")
g.clear_logs()
check(SS.consoleColors(SS) == "Not possible (see log)" and any("Every color: PX150 XL has no shop entry" in l for l in g.logs()),
      "COLOR-005 no shop entry")

# --- the log line, the answer, the pictures
g = color_game()
SS, T = g.SS, g.T
g.ex('T.xmlFiles["px150xl.xml"] = { ["vehicle.baseColorConfigurations#title"] = "Body" }')
g.clear_logs()
check(SS.consoleColors(SS) == "Going through the colors", "COLOR-006 the answer")
log = [l for l in g.logs() if "Every color of" in l][0]
check(log == '[ScreenshotStudio] Every color of PX150 XL: 3 x baseColor "body" (other options: baseColor (4), rimColor (2), wheel (2); ssColors <option> picks one)',
      f"COLOR-006 the log line ({log})")
g.run(20)
g = color_game()
SS, T = g.SS, g.T
g.ex("""T.storeItem.configurations.baseColor = {}
for i = 1, 70 do T.storeItem.configurations.baseColor[i] = { index = i } end
T.storeItem.configurations.baseColor[3] = { index = 3, name = "A very long color name with (odd) characters!" }""")
SS.consoleColors(SS)
q = lua_list(SS.queue)
check(len(q) + 1 == 60, f"COLOR-010 at most 60 ({len(q) + 1})")
check(q[0].color == "baseColor 2" and q[0].tag == "baseColor_2", "COLOR-011 no name: '<option> <n>'")
check(q[1].color == "A very long color name with (odd) characters!" and q[1].tag == "A_very_long_color_name_with__odd" and len(q[1].tag) == 32,
      f"COLOR-011 the tag: odd characters as _, at most 32 ({q[1].tag})")
SS.finish(SS)
# folder, mod, what
g = color_game()
SS, T = g.SS, g.T
SS.consoleFolder(SS, "Site")
SS.consoleColors(SS)
g.run(20)
lst = g.shot_list("color")
check(len(g.files(BASE + "Site/color_")) == 3 and lst["shots#mod"] == "FS25_PX150XL" and lst["shots#what"] == "PX150 XL",
      "COLOR-013 ssFolder's folder; the list's mod and what are the vehicle's")
SS.consoleFolder(SS, "")
SS.consoleColors(SS, "rimColor")
g.run(20)
check(len(g.files(BASE + "FS25_PX150XL/color_")) == 2, "COLOR-013 else the vehicle's mod")

# --- the copies
g = color_game()
SS, T = g.SS, g.T
SS.consoleColors(SS, "wheel")
g.run(0.6)
check(T.lastCopy.data.farmId == 1, "COLOR-020 owned by the vehicle's farm")
g.run(1.8)
early = len(g.files("color_"))
g.run(0.3)
check(early == 0 and len(g.files("color_")) == 1, "COLOR-022 the picture 2 s after the copy is there")
g.run(10)
# same number of components: placed part by part
g = color_game()
SS, T = g.SS, g.T
g.ex("""local get = g_storeManager.getItemByXMLFilename
local load = VehicleLoadingData.load
function VehicleLoadingData:load(cb, target, args)
    local real = cb
    load(self, function(t, vehicles, state, a)
        if vehicles[1] ~= nil then vehicles[1].components = { {}, {} } end
        return real(t, vehicles, state, a)
    end, target, args)
end""")
SS.consoleColors(SS, "rimColor")
g.run(0.6)
pl = T.lastCopy.placed
parts = lua_list(pl[4])
check(len(parts) == 2 and lua_list(parts[0][1]) == [94, 100, 50] and lua_list(parts[1][1]) == [92, 100, 50]
      and lua_list(parts[0][2]) == [0, 1.5, 0], "COLOR-021 as many components: placed part by part where the vehicle's parts are")
g.run(10)
# a failing load call, and a copy that never comes
g = color_game(before="""local load = VehicleLoadingData.load
function VehicleLoadingData:load(cb, target, args) if self.configurations.rimColor == 1 then error("bad xml") end return load(self, cb, target, args) end""")
SS, T = g.SS, g.T
g.clear_logs()
SS.consoleColors(SS, "rimColor")
g.run(10)
check(any("Color Black: loading PX150 XL failed: " in l and "bad xml" in l for l in g.logs())
      and [f.rsplit("_", 1)[1] for f in g.files("color_")] == ["Silver.png"], "COLOR-023 a failing load call: logged, that color skipped")
g = color_game()
SS, T = g.SS, g.T
T.loadDelay = 100
g.clear_logs()
SS.consoleColors(SS, "rimColor")
g.run(29.5)
mid = SS.session.index
g.run(1)
check(mid == 1 and SS.session.index == 2 and any("Color Black: the copy didn't load in 30 s, skipped" in l for l in g.logs()),
      "COLOR-024 not there after 30 s: skipped, logged")
g.run(31)
check(SS.session is None and len(g.files("color_")) == 0, "COLOR-024 ... and the batch goes on to the end")
g.ex("T.now = T.now + 200; T.tickLoads()")
check(len(lua_list(T.deleted)) == 2, "COLOR-025 copies that come after their color was skipped are deleted at once")
g = color_game()
SS, T = g.SS, g.T
T.loadFails[2] = True
g.clear_logs()
SS.consoleColors(SS)
g.run(20)
check(any("Color Green Metallic: the copy of PX150 XL didn't load (2)" in l for l in g.logs())
      and len(g.files("color_")) == 2, "COLOR-023 a copy that doesn't load: logged, its color skipped")

# --- what is hitched: hidden too, and its failing copy doesn't skip the color
g = color_game()
SS, T = g.SS, g.T
g.ex("""T.tractorItem = { xmlFilename = "m1240.xml", configurations = { baseColor = { { name = "Red", index = 1 }, { name = "Blue", index = 2 } } } }
T.tractor.configFileName = "m1240.xml"
T.tractor.configurations = { baseColor = 1 }
T.tractor.components = { { node = T.tractor.rootNode } }
local get = g_storeManager.getItemByXMLFilename
g_storeManager.getItemByXMLFilename = function(self, f) if f == "m1240.xml" then return T.tractorItem end return get(self, f) end
function T.implement:getRootVehicle() return T.tractor end
local load = VehicleLoadingData.load
function VehicleLoadingData:load(cb, target, args) if args.main ~= true then error("tractor copy broken") end return load(self, cb, target, args) end""")
g.clear_logs()
SS.consoleColors(SS)
log = [l for l in g.logs() if "Every color of" in l][0]
check(", with M1240 (baseColor) (other options:" in log, f"COLOR-006 the log names what comes along ({log})")
check(g.ev("getVisibility(T.tractor.rootNode)") is False and g.ev("getVisibility(T.implement.rootNode)") is False,
      "COLOR-031 the vehicle and what is hitched are hidden")
g.run(20)
check(len(g.files("color_")) == 3 and g.ev("getVisibility(T.tractor.rootNode)") is True, "COLOR-032 a hitched vehicle's failing copy doesn't skip the color")
# ... nor does one that the game reports as not loaded
g = color_game()
SS, T = g.SS, g.T
g.ex("""T.tractorItem = { xmlFilename = "m1240.xml", configurations = { baseColor = { { name = "Red", index = 1 }, { name = "Blue", index = 2 } } } }
T.tractor.configFileName = "m1240.xml"
T.tractor.configurations = { baseColor = 1 }
T.tractor.components = { { node = T.tractor.rootNode } }
local get = g_storeManager.getItemByXMLFilename
g_storeManager.getItemByXMLFilename = function(self, f) if f == "m1240.xml" then return T.tractorItem end return get(self, f) end
function T.implement:getRootVehicle() return T.tractor end
local load = VehicleLoadingData.load
function VehicleLoadingData:load(cb, target, args)
    if args.main ~= true then return cb(target, {}, VehicleLoadingState.ERROR, args) end
    return load(self, cb, target, args)
end""")
g.clear_logs()
SS.consoleColors(SS)
g.run(20)
check(len(g.files("color_")) == 3 and any("the copy of M1240 didn't load" in l for l in g.logs()),
      "COLOR-032 COLOR-023 a hitched vehicle's copy the game reports as not loaded: logged, the color still taken")

# --- a hitched vehicle without a matching choice still gets a copy, in the choice it has now
g = color_game()
SS, T = g.SS, g.T
g.ex("""T.tractorItem = { xmlFilename = "m1240.xml", configurations = { baseColor = { { name = "Yellow", index = 1 }, { name = "Black", index = 2 } } } }
T.tractor.configFileName = "m1240.xml"
T.tractor.configurations = { baseColor = 2, wheel = 4 }
T.tractor.components = { { node = T.tractor.rootNode } }
local get = g_storeManager.getItemByXMLFilename
g_storeManager.getItemByXMLFilename = function(self, f) if f == "m1240.xml" then return T.tractorItem end return get(self, f) end
function T.implement:getRootVehicle() return T.tractor end""")
SS.consoleColors(SS)
g.run(30)
trac = [(l.cfg.baseColor, l.cfg.wheel) for l in lua_list(T.loadLog) if l.file == "m1240.xml"]
check(trac == [(1, 4), (2, 4), (2, 4)] and len(g.files("color_")) == 3,
      f"COLOR-033 COLOR-030 Red -> Yellow and Green Metallic -> Black by place; Blue (4th) has none: a copy as it is now ({trac})")

# --- a copy the game refuses to place or to delete: logged, the batch goes on
g = color_game(before="""local load = VehicleLoadingData.load
function VehicleLoadingData:load(cb, target, args)
    return load(self, function(t, vehicles, state, a)
        if vehicles[1] ~= nil then
            vehicles[1].setAbsolutePosition = function() error("no room") end
            vehicles[1].delete = function() error("still in use") end
        end
        return cb(t, vehicles, state, a)
    end, target, args)
end""")
SS, T = g.SS, g.T
g.clear_logs()
SS.consoleColors(SS, "rimColor")
g.run(20)
logs = g.logs()
check(sum("Placing the copy: " in l and "no room" in l for l in logs) == 2 and len(g.files("color_")) == 2,
      "COLOR-026 a copy that can't be placed: logged, still photographed")
check(sum("Deleting the copy: " in l and "still in use" in l for l in logs) == 2 and SS.session is None,
      "COLOR-026 a copy that can't be deleted: logged, the batch goes on to the end")
