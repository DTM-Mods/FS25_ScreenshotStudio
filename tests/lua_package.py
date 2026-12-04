"""Mod package (docs/specs/package.md, PKG): modDesc.xml, the l10n files, the hooks the script sets when it loads,
the tools zip and the numbers the docs state. Run by tests/test_screenshot_studio.py."""
import io, os, re, subprocess, sys, tempfile, zipfile, contextlib, importlib.util
import xml.etree.ElementTree as ET

from ss_harness import Game, ROOT, check, lua_list

MODDESC = ET.parse(os.path.join(ROOT, "modDesc.xml")).getroot()
ACTIONS = ["SS_CLEAN_SHOT", "SS_ORBIT", "SS_UI_SHOT", "SS_GOLDEN_HOUR", "SS_BURST", "SS_COLORS"]


def l10n(lang):
    root = ET.parse(os.path.join(ROOT, "translations", f"translation_{lang}.xml")).getroot()
    return {t.get("name"): t.get("text") for t in root.iter("text")}


# --- modDesc
check(MODDESC.findtext("title/en") == "DTM Screenshot Studio" and MODDESC.findtext("title/de") == "DTM Screenshot Studio",
      "PKG-001 the English and German title is DTM Screenshot Studio")
check(MODDESC.findtext("author") == "DTM Mods, Fennell", "PKG-001 the author is DTM Mods, Fennell")
check(MODDESC.findtext("iconFilename") == "icon_screenshotStudio.png", "PKG-001 the icon")
check(MODDESC.find("multiplayer").get("supported") == "false", "PKG-001 multiplayer is not supported")
check(MODDESC.find("l10n").get("filenamePrefix") == "translations/translation", "PKG-001 the l10n prefix")
check([f.get("filename") for f in MODDESC.find("extraSourceFiles")] == ["scripts/ScreenshotStudio.lua"],
      "PKG-001 the one script scripts/ScreenshotStudio.lua")

check([a.get("name") for a in MODDESC.find("actions")] == ACTIONS, "PKG-002 the six actions, in order")
bindings = {b.get("action"): [(x.get("device"), x.get("input")) for x in b] for b in MODDESC.find("inputBinding")}
check(all(bindings.get(a) == [("KB_MOUSE_DEFAULT", f"KEY_rctrl KEY_{i}")] for i, a in enumerate(ACTIONS, 1)),
      f"PKG-002 Right Ctrl + 1 to 6 by default ({bindings})")

en, de = l10n("en"), l10n("de")
keys = {f"input_{a}" for a in ACTIONS} | {"ss_liveQuiet", "ss_liveQuietDesc", "ss_liveClear", "ss_liveClearDesc"}
check(set(en) == keys and set(de) == keys, f"PKG-003 English and German have the same keys ({sorted(set(en) ^ keys)}, {sorted(set(de) ^ keys)})")
check(all((en[k] or "").strip() and (de[k] or "").strip() for k in keys), "PKG-003 no text is empty")
want = {"SS_CLEAN_SHOT": "clean shot", "SS_ORBIT": "orbit", "SS_UI_SHOT": "UI shot (5 s)",
        "SS_GOLDEN_HOUR": "light (golden hour, mist, midday, overcast, off)", "SS_BURST": "burst while working (on/off)",
        "SS_COLORS": "every color"}
check(all(want[a] in en[f"input_{a}"] for a in ACTIONS), "PKG-004 the English input texts name what each key does")

game = Game()
SS = game.SS
desc_en, desc_de = MODDESC.findtext("description/en"), MODDESC.findtext("description/de")
check(f"{SS.WIDTH}x{SS.HEIGHT}" in desc_en and f"{SS.WIDTH}x{SS.HEIGHT}" in desc_de, "PKG-005 the descriptions say 1920x1080")
check(f"Waits {SS.UI_DELAY} seconds" in desc_en and f"Wartet {SS.UI_DELAY} Sekunden" in desc_de, "PKG-005 the UI shot waits 5 seconds")
check(SS.BURST_SHOTS * SS.BURST_SECONDS == 60 and f"every {SS.BURST_SECONDS} seconds for a minute" in desc_en
      and f"Eine Minute lang alle {SS.BURST_SECONDS} Sekunden" in desc_de, "PKG-005 a burst shot every 3 seconds for a minute")
check("modSettings/FS25_ScreenshotStudio/<mod name>/" in desc_en and "modSettings/FS25_ScreenshotStudio/<Modname>/" in desc_de
      and SS.MOD_NAME == "FS25_ScreenshotStudio", "PKG-005 the folder modSettings/FS25_ScreenshotStudio/<mod name>/")
check("Single player only" in desc_en and "Nur Einzelspieler" in desc_de, "PKG-005 single player only")
registered = sorted(c[1] for c in lua_list(SS.COMMANDS))
for lang, desc in (("en", desc_en), ("de", desc_de)):
    listed = sorted(set(re.findall(r"\bss[A-Z]\w+", desc.split("Konsole:" if lang == "de" else "Console:")[1])))
    check(listed == registered, f"PKG-006 the {lang} description lists exactly the console commands ({sorted(set(listed) ^ set(registered))})")

for rel in ["scripts/ScreenshotStudio.lua", MODDESC.findtext("iconFilename"),
            MODDESC.find("l10n").get("filenamePrefix") + "_en.xml", MODDESC.find("l10n").get("filenamePrefix") + "_de.xml"]:
    check(os.path.isfile(os.path.join(ROOT, rel)), f"PKG-007 {rel} is in the repo")

# --- hooks
check(game.same(game.T.listener, SS) and all(SS[f] is not None for f in ("loadMap", "deleteMap", "update", "draw")),
      "PKG-010 the script is the mod event listener, with loadMap, deleteMap, update and draw")

hooked = Game(before="""
T.ownRan = 0
PlayerInputComponent.registerGlobalPlayerActionEvents = function(self, a) T.ownRan = T.ownRan + 1; T.ownArg = a end
T.regs, T.hidden = {}, {}
g_inputBinding = {
    registerActionEvent = function(self, action, target, cb, up, down, always, active)
        table.insert(T.regs, { action = action, target = target, cb = cb, up = up, down = down, always = always, active = active })
        T.actions[action] = cb
        return true, "id" .. action
    end,
    setActionEventTextVisibility = function(self, id, visible) T.hidden[id] = visible end }
T.guiCalls = {}
Gui = { draw = function(self, a, b) table.insert(T.guiCalls, { "draw", a, b }); return "drawn" end,
        update = function(self, dt) table.insert(T.guiCalls, { "update", dt }) end }
""")
G, T, S = hooked.G, hooked.T, hooked.SS
G.PlayerInputComponent.registerGlobalPlayerActionEvents(G.PlayerInputComponent, "arg")
regs = lua_list(T.regs)
check(T.ownRan == 1 and T.ownArg == "arg", "PKG-011 the game's own registerGlobalPlayerActionEvents still runs, with its arguments")
check([r.action for r in regs] == [1, 2, 3, 4, 5, 6] and all(hooked.same(r.target, S) for r in regs),
      "PKG-011 the six actions are registered, in order, on the mod")
check(all(r.up is False and r.down is True and r.always is False and r.active is True for r in regs),
      "PKG-011 on key down only, active")
check(all(T.hidden[f"id{i}"] is False for i in range(1, 7)), "PKG-011 their texts are hidden from the help box")
keyfns = [S.onKeyClean, S.onKeyOrbit, S.onKeyUi, S.onKeyLight, S.onKeyBurst, S.onKeyColors]
check(all(hooked.same(r.cb, f) for r, f in zip(regs, keyfns)), "PKG-011 each action calls its key function")
kinds = []
for i in (1, 2, 3, 5, 6):
    T.actions[i](S)
    kinds.append(S.session.kind if S.session is not None else None)
    S.finish(S)
T.actions[4](S)
check(kinds == ["clean", "orbit", "ui", "burst", "color"] and S.light == 1,
      f"PKG-011 Right Ctrl + 1 clean shot, 2 orbit, 3 UI shot, 4 next light, 5 burst, 6 every color ({kinds}, light {S.light})")
missing = Game(before="""InputAction.SS_ORBIT = nil
T.count = 0
g_inputBinding = { registerActionEvent = function(self, a) T.count = T.count + 1; return true, a end,
                   setActionEventTextVisibility = function() end }""")
missing.G.PlayerInputComponent.registerGlobalPlayerActionEvents(None)
check(missing.T.count == 5, f"PKG-011 an action the game doesn't know is skipped ({missing.T.count})")

check(G.Gui.draw(G.Gui, "x", "y") == "drawn" and lua_list(lua_list(T.guiCalls)[-1]) == ["draw", "x", "y"],
      "PKG-012 Gui.draw still draws, with its arguments and result")
G.Gui.update(G.Gui, 16)
check(lua_list(lua_list(T.guiCalls)[-1]) == ["update", 16], "PKG-012 Gui.update still runs the game's own update with its arguments")

# --- the tools zip
spec = importlib.util.spec_from_file_location("build_tools_zip", os.path.join(ROOT, "tools", "build_tools_zip.py"))
btz = importlib.util.module_from_spec(spec)
spec.loader.exec_module(btz)
try:
    subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, check=True)
    have_git = True
except (OSError, subprocess.CalledProcessError):
    have_git = False
if have_git:
    out_dir = tempfile.mkdtemp(prefix="ss_tools_zip_")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        path, listed_files = btz.build(out_dir)
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
    rel = [n.split("/", 1)[1] for n in names]
    check(os.path.basename(path) == "ScreenshotStudio_Tools.zip" and all(n.startswith("ScreenshotStudio_Tools/") for n in names),
          "PKG-020 ScreenshotStudio_Tools.zip, everything in the folder ScreenshotStudio_Tools/")
    check(all(r.startswith(btz.INCLUDE) for r in rel) and not any("__pycache__" in r or r.startswith("docs/") for r in rel),
          "PKG-020 only tools/, tests/, .vscode/tasks.json, the script, modDesc.xml, README.md and LICENSE.txt, no __pycache__")
    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    check(sorted(rel) == sorted(f for f in tracked if f.startswith(btz.INCLUDE)),
          "PKG-020 every tracked file of those, and nothing untracked")
    for must in ("tools/fs25_run_game.py", "scripts/ScreenshotStudio.lua", "modDesc.xml", "README.md", "LICENSE.txt",
                 ".vscode/tasks.json", "tests/test_run_game.py"):
        check(must in rel, f"PKG-020 {must} is in the tools zip")
    check(f"{len(names)} files" in buf.getvalue() and path in buf.getvalue() and "KB" in buf.getvalue(),
          "PKG-020 it prints the path, the file count and the size")
else:
    print("skip PKG-020 (no git here)")

# --- numbers in the docs
readme = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
lights = {l.id: l.hour for l in lua_list(SS.LIGHTS)}
hm = lambda h: f"{int(h):02d}:{round(h % 1 * 60):02d}"
low = len([35, -35, 145, -145])
check(f"**Orbit**: {SS.ORBIT_SHOTS + low} shots" in readme and f"{SS.ORBIT_SHOTS} in a ring, {low} low" in readme,
      "PKG-030 the README's orbit: 12 shots, 8 in a ring, 4 low")
check(f"waits {SS.UI_DELAY} seconds" in readme, "PKG-030 the README's UI shot waits 5 seconds")
check(all(f"({hm(lights[k])}" in readme for k in ("golden", "morning", "midday", "overcast"))
      and [hm(lights[k]) for k in ("golden", "morning", "midday", "overcast")] == ["18:30", "07:15", "12:30", "13:00"],
      "PKG-030 the README's light hours 18:30, 07:15, 12:30, 13:00")
check(f"every {SS.BURST_SECONDS} seconds for a minute" in readme and SS.BURST_SHOTS * SS.BURST_SECONDS == 60,
      "PKG-030 the README's burst: every 3 seconds for a minute")
dodges = sorted({abs(d[1]) for d in lua_list(SS.ORBIT_DODGES)} - {0})
texts = {
    "buildings 150 m": f"the nearest building ({SS.MAX_PLACEABLE_DISTANCE} m, mods first)",
    "vehicles 40 m": f"the nearest vehicle ({SS.MAX_VEHICLE_DISTANCE} m, mods first)",
    "60 m on foot": f"on foot {SS.WALK_DISTANCE} m from it",
    "85%": f"filling {round(SS.FRAME_FILL * 100)}% of it",
    "27 points": f"to {3 * 3 * 3} points of the machine",
    "4.5 m": f"a trunk within {SS.CROWN:g} m",
    "15 or 30 degrees": f"steps {dodges[0]} or {dodges[1]} degrees",
    "60 colors": f"At most {SS.MAX_COLORS} colors",
    "40 to 320 m": f"{lua_list(SS.SPOT_RADII)[0]} to {lua_list(SS.SPOT_RADII)[-1]} m out",
    "0.8 m plus 2%": f"flat (within {SS.SPOT_FLAT:g} m plus {round(SS.SPOT_FLAT_SHARE * 100)}% of the distance looked at: "
                     f"the machine's half diagonal plus {SS.SPOT_CLEARANCE} m)",
    "8 m": f"nothing within {SS.SPOT_CLEARANCE} m",
    "20 minutes": f"less than {SS.AUTORUN_MAX_AGE} minutes old",
    "10 seconds": f"the first {SS.AUTORUN_START_S} seconds after the save",
    "2 seconds": f"every {SS.AUTORUN_POLL_S} seconds while none runs",
    "600": f"at most `waitgo <seconds>` ({SS.AUTORUN_GO_MAX})",
    "crash guard 10 s": f"still running {SS.SURVIVE_MS // 1000} seconds later",
}
for what, text in texts.items():
    check(text in readme, f"PKG-031 the README says {what}: {text!r}")
check(f"degrees off the front ({SS.VIEW_ANGLE}), degrees up ({SS.VIEW_ELEVATION})" in readme, "PKG-032 ssView 35 and 12")
check(f"`count` ring shots ({SS.ORBIT_SHOTS})" in readme, "PKG-032 ssOrbit 8")
check(f"UI shot after `seconds` ({SS.UI_DELAY})" in readme, "PKG-032 ssUi 5")
check(f"burst of `count` shots ({SS.BURST_SHOTS}) every `seconds` ({SS.BURST_SECONDS})" in readme, "PKG-032 ssBurst 20 every 3")
check(f"at `hour` ({lights['golden']:g})" in readme, "PKG-032 ssGolden 18.5")
check(f"for the orbit ({SS.PLACEABLE_RADIUS})" in readme, "PKG-032 ssRadius 18")
check(f"what's within {SS.LIST_RADIUS} m" in readme, "PKG-032 ssList 150 m")

sys.path.insert(0, os.path.join(ROOT, "tools"))
spec = importlib.util.spec_from_file_location("fs25_run_game_pkg", os.path.join(ROOT, "tools", "fs25_run_game.py"))
rg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rg)
check(f"quiet for {rg.StartPresser.QUIET} seconds" in readme and f"every {rg.StartPresser.EVERY} seconds until" in readme
      and f"`Entered Gameplay`, at most {rg.StartPresser.MAX} times)" in readme,
      "PKG-033 the README: Enter after 12 quiet seconds, again every 10, at most 8 times")
check(f"A flat test area gets a height of {SS.FLAT_BOX_SHARE:g} times its longer side, between {SS.FLAT_BOX_MIN} and "
      f"{SS.FLAT_BOX_MAX} m." in readme and (SS.FLAT_BOX_SHARE, SS.FLAT_BOX_MIN, SS.FLAT_BOX_MAX) == (0.45, 4, 18),
      "PKG-034 the README: a flat test area 0.45 times its longer side high, 4 to 18 m")

# --- the ModHub upload sheet
version = MODDESC.findtext("version")
sheet = open(os.path.join(ROOT, "modhub", "README.md"), encoding="utf-8").read()
row = re.search(r"\| Version \| (.*?) \|", sheet)
check(row is not None and row.group(1) == " ".join(f"`{d}`" for d in version.split(".")),
      f"PKG-035 modhub/README.md's Version row is modDesc's {version} ({row and row.group(1)})")
logs = re.findall(r"Changelog ([0-9.]+) ?:", sheet)
check(logs == [version] * 3, f"PKG-035 its English, German and French changelogs are for {version} ({logs})")
