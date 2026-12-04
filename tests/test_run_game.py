"""Offline test of tools/fs25_run_game.py: everything but starting the game.

    python tests/test_run_game.py

Savegames and the installed version from a made-up Documents folder, the autorun.xml the mod
reads, the savegame backup put back after an autosave (and left alone when nothing changed),
and reading the log while the game writes it.
"""
import importlib.util, os, shutil, sys, tempfile, threading, time
import xml.etree.ElementTree as ET
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
spec = importlib.util.spec_from_file_location("fs25_run_game", os.path.join(ROOT, "tools", "fs25_run_game.py"))
rg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rg)

failures = []
def check(cond, msg):
    print(('ok   ' if cond else 'FAIL ') + msg)
    if not cond:
        failures.append(msg)

tmp = tempfile.mkdtemp(prefix="ss_run_")
docs = os.path.join(tmp, "FarmingSimulator2025")
studio = os.path.join(docs, "modSettings", "FS25_ScreenshotStudio")
work = os.path.join(studio, "autorun")

def career(index, name, map_title, mods):
    d = os.path.join(docs, f"savegame{index}")
    os.makedirs(d)
    mods_xml = "".join(f'<mod modName="{m}" title="x" version="1.0.0.0"/>' for m in mods)
    with open(os.path.join(d, "careerSavegame.xml"), "w", encoding="utf-8-sig") as f:
        f.write(f'<?xml version="1.0" encoding="utf-8" standalone="no"?><careerSavegame><settings>'
                f'<savegameName>{name}</savegameName><mapTitle>{map_title}</mapTitle>'
                f'<saveDateFormatted>2026-11-09</saveDateFormatted></settings>{mods_xml}</careerSavegame>')
    with open(os.path.join(d, "vehicles.xml"), "w") as f:
        f.write("<vehicles/>")
    return d

career(1, "Farm", "NF Marsch 4fach oG", ["FS25_ScreenshotStudio", "FS25_AutoDrive"])
career(20, "Test", "Catuaí", ["FS25_AutoDrive"])
os.makedirs(os.path.join(docs, "savegame3"))          # empty slot: no careerSavegame.xml
saves = rg.savegames(docs)
check([s["index"] for s in saves] == [1, 20], f"RUN-001 savegames 1 and 20, empty slot left out ({[s['index'] for s in saves]})")
check(saves[0]["hasMod"] and not saves[1]["hasMod"] and saves[1]["map"] == "Catuaí", "RUN-001 mod switched on: save 1 yes, save 20 no")

check(rg.installed_version(docs) is None, "RUN-002 no zip in mods: no installed version")
os.makedirs(os.path.join(docs, "mods"))
with zipfile.ZipFile(os.path.join(docs, "mods", "FS25_ScreenshotStudio.zip"), "w") as zf:
    zf.writestr("modDesc.xml", "<modDesc><version>0.1.0.0</version></modDesc>")
check(rg.installed_version(docs) == "0.1.0.0", "RUN-002 installed version read from the zip")
check(rg.repo_version() and rg.repo_version() != "0.1.0.0", f"repo version from modDesc.xml ({rg.repo_version()})")

# --- autorun.xml: what the mod reads (autorun#savegame, autorun#created, autorun.step(i))
import datetime
path = rg.write_autorun(["ssEnter", "ssLight golden", 'ssColors "x" & <y>'], 1, studio=studio,
                        now=datetime.datetime(2026, 11, 12, 18, 30, 5))
root = ET.parse(path).getroot()
check(root.tag == "autorun" and root.get("savegame") == "1" and root.get("created") == "20261112_183005",
      "RUN-040 autorun.xml: save and time as the mod expects")
check([s.text for s in root.findall("step")] == ["ssEnter", "ssLight golden", 'ssColors "x" & <y>'], "RUN-040 steps in order, escaped")
check(rg.remove_autorun(studio) and not os.path.exists(path) and not rg.remove_autorun(studio), "RUN-040 autorun.xml removed")

# --- backup: nothing changed -> left alone; autosave -> backup back, changed folder kept
sg = os.path.join(docs, "savegame1")
zip_path, before = rg.backup(sg, work=work, stamp="A")
check(os.path.isfile(zip_path) and set(zipfile.ZipFile(zip_path).namelist()) == {"careerSavegame.xml", "vehicles.xml"},
      "RUN-030 backup zip has the savegame files")
check(rg.restore_if_changed(sg, zip_path, before, work=work, stamp="A") is None, "RUN-031 nothing changed: nothing restored")
time.sleep(0.05)
with open(os.path.join(sg, "vehicles.xml"), "w") as f:
    f.write("<vehicles>changed by autosave</vehicles>")
with open(os.path.join(sg, "new.xml"), "w") as f:
    f.write("<new/>")
kept = rg.restore_if_changed(sg, zip_path, before, work=work, stamp="B")
check(kept is not None and open(os.path.join(sg, "vehicles.xml")).read() == "<vehicles/>"
      and not os.path.exists(os.path.join(sg, "new.xml")), "RUN-031 autosave: the backup is back")
check(kept and "changed by autosave" in open(os.path.join(kept, "vehicles.xml")).read(), "RUN-031 the changed savegame is kept")

# --- the log
w = rg.LogWatch()
out = w.feed("2026-11-12 18:31 Loading map\n[ScreenshotStudio] autorun: start")
check(out == [] and not w.started, "RUN-041 half a line waits for the rest")
out = w.feed("ed, 8 steps, first in 10 s\nError: some other mod broke\n")
check(w.started and out == ["[ScreenshotStudio] autorun: started, 8 steps, first in 10 s", "Error: some other mod broke"],
      f"RUN-041 lines of ours, and an error right after one ({out})")
out = w.feed("x\nx\nx\nx\nx\nx\nx\nError: far away from us\n")
check(out == [] and w.errors == 2, "RUN-041 RUN-042 errors far from our lines only counted")
out = w.feed("Error: Running LUA method 'update'.\n  dataS/scripts/x.lua(1) : ScreenshotStudio.lua:812: attempt to index nil\n")
check(len(out) == 1 and "ScreenshotStudio.lua:812" in out[0], "RUN-041 a call stack line naming our script")
w.feed("[ScreenshotStudio] autorun: done, 14 picture(s)\n[ScreenshotStudio] autorun: quitting\n")
check(w.done and w.quitting, "RUN-042 done and quitting seen")
w2 = rg.LogWatch()
w2.feed("[ScreenshotStudio] autorun: autorun.xml is for savegame 1, this is 8: not run\n")
check(w2.refused and not w2.started, "RUN-042 a refused autorun is noticed")

# --- the START screen: pressed once the mod is loading and the log has gone quiet
w5, pressed, said = rg.LogWatch(), [], []
p = rg.StartPresser(press=lambda: pressed.append(1) or True, echo=said.append)
w5.feed("2026-11-13 08:43:00 loading things\n", now=100)
p.tick(w5, now=130)
check(not pressed, "RUN-050 not before the mod says it's loading")
w5.feed("2026-11-13 08:43:53 [ScreenshotStudio] Loaded. Right Ctrl + 1 ...\n", now=140)
p.tick(w5, now=150)
check(w5.loaded and not pressed, "RUN-050 loading, log still busy: wait")
p.tick(w5, now=153)
check(len(pressed) == 1 and said == ["Pressing START (Enter) in the game window"], "RUN-050 12 s quiet: Enter pressed")
p.tick(w5, now=158)
check(len(pressed) == 1, "RUN-050 not again within 10 s")
p.tick(w5, now=164)
check(len(pressed) == 2, "RUN-050 again 10 s later while START is still up")
w5.feed("2026-11-13 08:45:25 Info: Entered Gameplay\n", now=170)
p.tick(w5, now=200)
check(w5.entered and len(pressed) == 2, "RUN-050 Entered Gameplay: no more presses")
off = rg.StartPresser(enabled=False, press=lambda: pressed.append(1) or True, echo=said.append)
w6 = rg.LogWatch(); w6.feed("[ScreenshotStudio] Loaded.\n", now=0)
off.tick(w6, now=100)
check(len(pressed) == 2, "RUN-050 --no-press: never")
fail = rg.StartPresser(press=lambda: False, echo=said.append)
fail.tick(w6, now=100)
check(said[-1].startswith("! Couldn't bring the game window"), "RUN-050 no game window: says to press it yourself")
if os.name == "nt" and not rg.game_running():         # Windows' task list (CI runs on Linux)
    check(rg.game_pids() == set(), "game_pids: none while the game is closed")
# the mod-update dialog: right after "Auto start local savegame", before anything loads
w7, pressed7 = rg.LogWatch(), []
p7 = rg.StartPresser(press=lambda: pressed7.append(1) or True, echo=lambda s: None)
w7.feed("Available mod: (Hash: 10f1) (Version: 0.2.0.6) FS25_ScreenshotStudio\n", now=0)
p7.tick(w7, now=30)
check(not pressed7, "RUN-050 mod list read, no auto start yet: nothing")
w7.feed("Auto start local savegame (Id: 1)\n", now=40)
p7.tick(w7, now=50)
check(not pressed7, "RUN-050 auto start, log just written: wait")
p7.tick(w7, now=53)
check(w7.autostart and len(pressed7) == 1, "RUN-042 RUN-050 update dialog (quiet after auto start): Enter = START without updating")

# --- ssKeys: the mod logs them, the runner types them
check(rg.parse_keys("ctrl+f tractor enter Esc") == [("chord", ["ctrl", "f"]), ("text", "tractor"), ("chord", ["enter"]), ("chord", ["esc"])],
      "RUN-060 keys: chords, key names (any case), words to type")
check(rg.parse_keys("ctrl+f pause tractor enter")[1] == ("pause", 1.0), "RUN-060 keys: pause waits a second")
check(rg.parse_keys("lalt+num0") == [("chord", ["lalt", "num0"])] and rg.KEY_NAMES["num0"] == 0x60 and rg.KEY_NAMES["num9"] == 0x69,
      "RUN-060 numpad keys: lalt+num0 (AutoDrive's HUD)")
check(rg.parse_keys("mclick@960,540") == [("mouse", ("mclick", 960, 540))], "RUN-060 middle click: mclick@x,y")
check(rg.parse_keys("rshift+p lalt+m") == [("chord", ["rshift", "p"]), ("chord", ["lalt", "m"])] and rg.KEY_NAMES["rshift"] == 0xA1,
      "RUN-060 keys: left and right modifiers by name (Right Shift + P)")
check(rg.parse_keys("click@235,250 rclick@960,540 move@10,20 wheel@900,600 e") == [("mouse", ("click", 235, 250)), ("mouse", ("rclick", 960, 540)), ("mouse", ("move", 10, 20)), ("mouse", ("wheel", 900, 600)), ("text", "e")],
      "RUN-060 keys: click@x,y, rclick@x,y and move@x,y are the mouse at that point of a 1920x1080 picture")
# send_keys with a stand-in for Windows (user32) and the clock: what goes to the game window
class FakeUser32:
    def __init__(self):
        self.events = []
    def MapVirtualKeyW(self, vk, kind): return 1000 + vk
    def keybd_event(self, vk, scan, flags, extra): self.events.append(("key", vk, scan, flags))
    def VkKeyScanW(self, code): ch = chr(code); return ord(ch.upper()) | (0x100 if ch.isupper() else 0)
    def GetClientRect(self, hwnd, ref): ref._obj.right, ref._obj.bottom = 1600, 900
    def ClientToScreen(self, hwnd, ref): ref._obj.x, ref._obj.y = 100, 50
    def SetCursorPos(self, x, y): self.events.append(("pos", x, y))
    def mouse_event(self, flags, dx, dy, data, extra): self.events.append(("mouse", flags, data))
fu, slept = FakeUser32(), []
real_focus, real_user32, real_sleep = rg.focus_game, rg.user32, rg.time.sleep
rg.focus_game, rg.user32, rg.time.sleep = (lambda: 42), (lambda: fu), slept.append
try:
    sent = rg.send_keys(rg.parse_keys("ctrl+f Ab"))
    keys_ev, keys_sleep = list(fu.events), list(slept)
    fu.events[:], slept[:] = [], []
    rg.send_keys(rg.parse_keys("up rctrl"))
    ext_ev = list(fu.events)
    fu.events[:] = []
    rg.send_keys(rg.parse_keys("click@960,540 rclick@0,1080 mclick@1920,0 wheel@10,10 move@480,270"))
    mouse_ev = list(fu.events)
    rg.focus_game = lambda: None
    fu.events[:] = []
    unfocused = rg.send_keys(rg.parse_keys("enter click@1,1"))
finally:
    rg.focus_game, rg.user32, rg.time.sleep = real_focus, real_user32, real_sleep
F, A, B = ord("F"), ord("A"), ord("B")
check(sent and keys_ev == [("key", 0x11, 1000 + 0x11, 0), ("key", F, 1000 + F, 0),
                           ("key", F, 1000 + F, 2), ("key", 0x11, 1000 + 0x11, 2),
                           ("key", 0x10, 1000 + 0x10, 0), ("key", A, 1000 + A, 0), ("key", A, 1000 + A, 2), ("key", 0x10, 1000 + 0x10, 2),
                           ("key", B, 1000 + B, 0), ("key", B, 1000 + B, 2)],
      f"RUN-063 keys down with their scan codes, up in reverse order; a capital with Shift ({keys_ev})")
check(keys_sleep.count(0.08) == 3 and keys_sleep.count(4.0) == 1 and keys_sleep.index(4.0) == keys_sleep.index(0.08) + 4,
      f"RUN-063 each key held 0.08 s; 4 s after the chord ({keys_sleep})")
check([e[3] for e in ext_ev] == [1, 3, 1, 3], f"RUN-063 the arrows and right ctrl are extended keys ({ext_ev})")
pos = [e for e in mouse_ev if e[0] == "pos"]
clicks = [e for e in mouse_ev if e[0] == "mouse"]
check(pos[3] == ("pos", 900, 500) and pos[7] == ("pos", 100, 950) and pos[11] == ("pos", 1700, 50) and pos[15] == ("pos", 108, 58) and pos[19] == ("pos", 500, 275)
      and pos[0] == ("pos", 888, 488) and len(pos) == 20,
      f"RUN-063 a point scaled from 1920x1080 to the window's inner area at its place, reached in steps ({pos})")
check(clicks == [("mouse", 2, 0), ("mouse", 4, 0), ("mouse", 8, 0), ("mouse", 16, 0), ("mouse", 32, 0), ("mouse", 64, 0)]
      + [("mouse", 0x800, -120 & 0xFFFFFFFF)] * 5,
      f"RUN-063 click, rclick and mclick press and release; wheel 5 notches down; move nothing more ({clicks})")
check(unfocused is False and fu.events == [], "RUN-063 no game window in front: nothing typed")
w8 = rg.LogWatch()
w8.feed("2026-11-13 11:00:01 [ScreenshotStudio] autorun: step 4/9 ssKeys ctrl+f tractor -> Keys for the runner to type: ctrl+f tractor\n")
typed, said = [], []
rg.KeyTyper(send=lambda spec: typed.append(spec) or True, echo=said.append).tick(w8)
check(typed == ["ctrl+f tractor"] and w8.keys == [] and said == ["Typing into the game: ctrl+f tractor"], "RUN-042 RUN-061 the typer types what the log asks, once")
check(rg.with_menus(["ssEnter", "quit"], ["UWMFrame", "ShopMenu"], "FS25_PlayerTradingPlus") ==
      ["ssEnter", "ssFolder FS25_PlayerTradingPlus", "ssMenu UWMFrame", "wait 2", "ssUi 1", "ssMenu close", "wait 1",
       "ssMenu ShopMenu", "wait 2", "ssUi 1", "ssMenu close", "wait 1", "quit"]
      and rg.with_menus(["ssEnter", "quit"], None, None) == ["ssEnter", "quit"], "RUN-014 --menu/--folder: open, UI shot, close; the folder first")

# --- is the game running: tasklist's table cuts the name, CSV doesn't
check(rg.listed('"FarmingSimulator2025Game.exe","18900","Console","1","9,812,004 K"\n')
      and not rg.listed("FarmingSimulator2025Game.ex    18900 Console    1  9,812,004 K\n")
      and not rg.listed("INFO: No tasks are running which match the specified criteria.\n"),
      "RUN-070 game process found in tasklist's CSV")
if os.name == "nt":
    check(rg.game_running() in (True, False), "game_running answers (whether the game is open or not)")

# --- the game gone before the steps were done: crashed, or closed by hand
w4 = rg.LogWatch()
w4.feed("2026-11-13 07:41:05.371 [ScreenshotStudio] autorun: step 3/12 ssShot -> Taking a clean shot\n")
check(w4.step == "3/12 ssShot", f"RUN-042 last step remembered ({w4.step})")
msg = rg.ended_early(w4, "0xc0000005", [])
check("CRASHED during step 3/12 ssShot" in msg[0] and "0xc0000005" in msg[0] and "within a minute" in msg[1]
      and any("screen method" in m for m in msg), f"RUN-072 crash right away: event, dump still coming ({msg})")
msg = rg.ended_early(w4, None, [r"C:\dumps\FarmingSimulator2025Game.exe.1.dmp"])
check("CRASHED" in msg[0] and msg[1].endswith(".exe.1.dmp"), "RUN-072 crash seen only by its dump")
msg = rg.ended_early(rg.LogWatch(), None, [])
check(msg == ["! The game ended before the first step (closed by hand? Windows logged no crash)"], f"RUN-072 closed by hand ({msg})")
dumps = os.path.join(tmp, "CrashDumps")
os.makedirs(dumps)
for n in ["FarmingSimulator2025Game.exe.46932.dmp", "OneDrive.exe.35900.dmp"]:
    open(os.path.join(dumps, n), "w").close()
old = os.path.join(dumps, "FarmingSimulator2025Game.exe.1.dmp")
open(old, "w").close()
os.utime(old, (time.time() - 3600, time.time() - 3600))
found = rg.crash_dumps(time.time() - 60, dumps)
check([os.path.basename(f) for f in found] == ["FarmingSimulator2025Game.exe.46932.dmp"], f"RUN-073 only the game's new dumps ({found})")

# follow_log reads a log as it grows, and from the start when the game begins a new one
log = os.path.join(tmp, "log.txt")
with open(log, "w") as f:
    f.write("[ScreenshotStudio] old run\n")
w3, stop, seen = rg.LogWatch(), threading.Event(), []
t = threading.Thread(target=rg.follow_log, args=(log, 0, w3, stop.is_set, 0.05, seen.append))
t.start()
time.sleep(0.3)
with open(log, "w") as f:      # the game starts a new, shorter log
    f.write("[ScreenshotStudio] new\n")
time.sleep(0.3)
with open(log, "a") as f:
    f.write("[ScreenshotStudio] autorun: done, 1 picture(s)\n")
time.sleep(0.3)
stop.set(); t.join()
check(seen == ["  game| [ScreenshotStudio] old run", "  game| [ScreenshotStudio] new",
               "  game| [ScreenshotStudio] autorun: done, 1 picture(s)"] and w3.done, f"RUN-041 log followed ({seen})")

# --- new pictures since the start, not the backups or lists
os.makedirs(os.path.join(studio, "FS25_PX150XL"))
for n in ["orbit_1.png", "_sheet.jpg", "_shots_1_orbit.xml"]:
    open(os.path.join(studio, "FS25_PX150XL", n), "w").close()
pics = rg.new_pictures(time.time() - 60, studio=studio)
check({k: [os.path.basename(f) for f in v] for k, v in pics.items()} == {"FS25_PX150XL": ["orbit_1.png"]},
      f"RUN-076 new pictures, without the sheet, lists and autorun folder ({pics})")

check(rg.with_move(["ssTarget x", "ssEnter", "ssOrbit", "quit"], True) == ["ssTarget x", "ssEnter", "ssMove", "ssOrbit", "ssMove back", "quit"]
      and rg.with_move(["ssEnter", "quit"], False) == ["ssEnter", "quit"], "RUN-013 --move: ssMove after getting in, ssMove back before quitting")
check(rg.with_target(["ssEnter", "ssTarget x", "ssOrbit", "quit"], " PX150 XL ") == ["ssTarget PX150 XL", "ssEnter", "ssOrbit", "quit"]
      and rg.with_target(["ssEnter"], None) == ["ssEnter"], "RUN-012 --target: ssTarget first, once")
check(all(p[-1] == "quit" and p[0] == "ssEnter" for p in rg.PLANS.values()) and set(rg.PLANS) == set(rg.PLAN_TEXT),
      "RUN-010 every plan gets in first and quits at the end")

# --without-mod: a clashing mod off for one run, the mod list put back from the backup
cx = os.path.join(tmp, "wm")
os.makedirs(cx)
cfile = os.path.join(cx, "careerSavegame.xml")
original = ('<careerSavegame>\n    <mod modName="FS25_A" title="A" version="1"/>\n'
            '    <mod modName="FS25_UtilitiesWasteManagement" title="U &amp; W" version="0.10.0.0" required="false"/>\n'
            '    <mod modName="FS25_B" title="B"/>\n</careerSavegame>\n')
open(cfile, "w", encoding="utf-8", newline="").write(original)
bz, _ = rg.backup(cx, work=work, stamp="W")
gone = rg.without_mods(cfile, ["fs25_utilitieswastemanagement", "FS25_Nope"])
after = open(cfile, encoding="utf-8").read()
check(gone == ["FS25_UtilitiesWasteManagement"] and "Utilities" not in after and 'modName="FS25_A"' in after
      and 'modName="FS25_B"' in after and after.count("\n") == 4, f"RUN-032 --without-mod removes only that mod's line ({gone})")
check(rg.without_mods(cfile, None) == [] and rg.without_mods(cfile, ["FS25_Nope"]) == [], "RUN-032 nothing asked or not there: nothing removed")
rg.put_back(cx, bz, "careerSavegame.xml")
check(open(cfile, encoding="utf-8").read() == original, "RUN-034 mod list put back from the backup")

# --- --resolution: game.xml straight (no fs25_borderless.ps1)
gx = os.path.join(tmp, "game.xml")
open(gx, "w", encoding="utf-8").write("<game>\n  <graphic>\n    <display>\n      <width>5104</width>\n      <height>1401</height>\n"
                                      "      <fullscreenMode>windowed</fullscreenMode>\n      <previousWidth>1920</previousWidth>\n"
                                      "    </display>\n  </graphic>\n</game>\n")
line = rg.set_resolution("1600x900", game_xml=gx, script=None)
t = open(gx, encoding="utf-8").read()
check("<width>1600</width>" in t and "<height>900</height>" in t and "<previousWidth>1920</previousWidth>" in t
      and "Display Mode" not in line, f"RUN-080 --resolution: width and height in game.xml, nothing else ({line})")
try:
    rg.set_resolution("16x9", game_xml=gx, script=None)
    check(False, "--resolution 16x9 refused")
except SystemExit as e:
    check("WIDTHxHEIGHT" in str(e), "--resolution 16x9 refused")

# --- --with-mod: switched on from the mods folder for this run only
mods_dir = os.path.join(tmp, "mods_w"); os.makedirs(mods_dir)
with zipfile.ZipFile(os.path.join(mods_dir, "FS25_Extra.zip"), "w") as zf:
    zf.writestr("modDesc.xml", "<modDesc><version>1.2.3.4</version><title><en>Extra &amp; Co</en></title></modDesc>")
cx = os.path.join(tmp, "career_w.xml")
open(cx, "w", encoding="utf-8").write('<careerSavegame>\n    <mod modName="FS25_A" title="A" version="1.0.0.0" required="false" fileHash="x"/>\n</careerSavegame>\n')
added = rg.with_mods(cx, ["FS25_A", "FS25_Extra", "FS25_Missing"], mods_dir=mods_dir)
txt = open(cx, encoding="utf-8").read()
check(added == ["FS25_Extra"] and 'modName="FS25_Extra" title="Extra &amp; Co" version="1.2.3.4"' in txt
      and txt.index("FS25_A") < txt.index("FS25_Extra") < txt.index("</careerSavegame>"),
      f"RUN-033 --with-mod: a line after the last mod, title and version from its modDesc; one already on or missing: left ({added})")
ET.fromstring(txt)   # still valid XML

# --- --stay: the session file keeps the backup for the next run and for close
sg_dir = os.path.join(tmp, "savegame9"); os.makedirs(sg_dir)
open(os.path.join(sg_dir, "careerSavegame.xml"), "w").write("<career/>")
zp, before = rg.backup(sg_dir, work=tmp, stamp="20261122_120000")
sess_file = os.path.join(tmp, "session.json")
rg.save_session({"save": 9, "zip": zp, "stamp": "20261122_120000", "before": before, "removed": []}, path=sess_file)
back = rg.load_session(path=sess_file)
check(back["save"] == 9 and back["before"] == before, "RUN-090 session: saved and read back (the snapshot as tuples)")
open(os.path.join(sg_dir, "careerSavegame.xml"), "w").write("<career changed='yes'/>")
real_running, rg.game_running = rg.game_running, lambda: False
real_sleep, rg.time.sleep = rg.time.sleep, lambda s: None
try:
    rg.end_session(back, sg_dir, path=sess_file, work=tmp)
finally:
    rg.game_running, rg.time.sleep = real_running, real_sleep
check(open(os.path.join(sg_dir, "careerSavegame.xml")).read() == "<career/>" and not os.path.isfile(sess_file),
      "RUN-031 RUN-093 end_session: the savegame back as it was, the session file gone")

# --- the step window (ss_prompt.py): progress, your turn, next writes the go file
import json as _json
sp = rg.ss_prompt
check(sp.split_hand("waitgo # Open the menu") == ("waitgo", "Open the menu") and sp.split_hand("ssShot") == ("ssShot", None),
      "STEP-001 split_hand: the note after ' # ' is for you, the rest for the game")
steps = ["ssFolder FS25_A", "wait 10", "waitgo # Open the mode menu", "ssUi 1", "ssFolder FS25_B", "wait 60 # Drive it", "quit"]
clock = [1000.0]
class FakeKeys:
    def __init__(self): self.ev = []
    def take(self): ev, self.ev = self.ev, []; return ev
    def stop(self): pass
class FakeVoice:
    def __init__(self): self.said = []
    def say(self, t): self.said.append(t)
class FakeWatch:
    started, entered, loaded, step = True, True, True, None
keys, voice, w = FakeKeys(), FakeVoice(), FakeWatch()
go_dir = os.path.join(tmp, "go"); os.makedirs(go_dir)
pf = os.path.join(tmp, "prompt.json")
d = sp.Director(steps, pf, go_dir=go_dir, window=False, clock=lambda: clock[0], keys=keys, voice=voice).start()
def shown(): return _json.load(open(pf, encoding="utf-8"))
w.step = "2/7 wait 10"; d.tick(w)
s = shown()
check(s["state"] == "ready" and "Open the mode menu" in s["detail"] and s["bar"]["label"].startswith("FS25_A (1 of 2)"),
      f"STEP-012 STEP-021 GET READY before the step by hand, the bar names the folder ({s['state']}, {s['bar']})")
check(voice.said == ["Get ready."], f"STEP-021 said: get ready ({voice.said})")
w.step = "3/7 waitgo"; d.tick(w)
s = shown()
check(s["state"] == "you" and s["title"] == "Open the mode menu" and s["until"] is None and "Right Shift + 9" in s["detail"],
      "STEP-022 YOUR TURN: the note, no countdown (the game waits), the keys to say you're done")
check(voice.said[-1] == "Your turn. Open the mode menu.", f"STEP-022 said out loud ({voice.said[-1]})")
keys.ev = ["pause"]; d.tick(w)
check(shown()["state"] == "pause", "STEP-023 pause: PAUSED")
keys.ev = ["next"]; d.tick(w)
check(not os.listdir(go_dir), "STEP-023 next while paused: nothing yet")
keys.ev = ["resume", "next"]; d.tick(w)
check(os.path.isfile(os.path.join(go_dir, "autorun_go_3.txt")) and shown()["state"] == "wait",
      "STEP-023 STEP-030 go on, then next: autorun_go_3.txt for the game, HANDS OFF again")
w.step = "6/7 wait 60"; clock[0] += 30; d.tick(w)
s = shown()
check(s["state"] == "you" and s["until"] is not None and s["bar"]["label"].startswith("FS25_B (2 of 2)"),
      "STEP-012 STEP-022 a timed step by hand: YOUR TURN with a countdown")
keys.ev = ["next"]; d.tick(w)
check(not os.path.isfile(os.path.join(go_dir, "autorun_go_6.txt")), "STEP-030 next on a timed step writes no go file")
d.close()
check(shown()["state"] == "exit", "STEP-024 close: the window goes after a few seconds")

# ---------------------------------------------------------------- more of the spec (docs/specs/runner.md, stepwindow.md)
import contextlib, io, json, re, types
from PIL import Image

REAL = {k: getattr(rg, k) for k in ("savegames", "installed_version", "load_session", "save_session", "end_session", "game_running",
                                    "steam_exe", "backup", "write_autorun", "remove_autorun", "wait_for", "follow_log",
                                    "crash_logged", "crash_dumps", "new_pictures", "KeyTyper", "LogWatch", "time", "STUDIO", "WORK",
                                    "DOCS", "end_game", "set_resolution", "run")}


def out_of(fn, *a, **kw):
    """(result, or ("exit", text) for a SystemExit; the printed text)"""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            r = fn(*a, **kw)
        except SystemExit as e:
            r = ("exit", str(e))
    return r, buf.getvalue()


def restore():
    for k, v in REAL.items():
        setattr(rg, k, v)


# RUN-001 saves: one line per save, then the versions
rg.savegames = lambda: REAL["savegames"](docs)
rg.installed_version = lambda d=None: REAL["installed_version"](docs)
try:
    r, out = out_of(rg.main, ["saves"])
finally:
    restore()
lines = out.splitlines()
check(lines[0].startswith("  1  mod on   Farm") and "NF Marsch 4fach oG" in lines[0] and "2026-11-09" in lines[0]
      and lines[1].startswith(" 20           Test") and lines[-1] == f"installed FS25_ScreenshotStudio: 0.1.0.0, repo: {rg.repo_version()}",
      f"RUN-001 saves: number, mod on, name, map, date; the versions ({lines})")
rg.savegames = lambda: []
rg.installed_version = lambda d=None: None
try:
    r, out = out_of(rg.main, ["saves"])
finally:
    restore()
check(out.splitlines()[0] == f"No savegames in {rg.DOCS}" and out.splitlines()[-1].startswith("installed FS25_ScreenshotStudio: none, repo: "),
      "RUN-001 RUN-002 no saves; no zip: none")
moddesc = ET.parse(os.path.join(ROOT, "modDesc.xml")).getroot().findtext("version")
check(rg.repo_version() == moddesc, "RUN-002 the repo's version from its modDesc.xml")
zpath = os.path.join(docs, "mods", "FS25_ScreenshotStudio.zip")
before_zip = open(zpath, "rb").read()
rg.installed_version(docs)
check(open(zpath, "rb").read() == before_zip, "RUN-002 the zip isn't changed")

# RUN-010 plans
r, out = out_of(rg.main, ["plans"])
check(sorted(rg.PLANS) == ["building", "burst", "colors", "lights", "menus", "orbit", "smoke"]
      and f"smoke   {rg.PLAN_TEXT['smoke']}\n        " + " / ".join(rg.PLANS["smoke"]) in out
      and all(f"{k:7s} {rg.PLAN_TEXT[k]}" in out for k in rg.PLANS), "RUN-010 the seven plans, each with its text and its steps")
usage = rg.__doc__.split("What run does:")[0]
plan_arg = re.search(r"--plan ([a-z|]+)", usage)
check(plan_arg is not None and sorted(plan_arg.group(1).split("|")) == sorted(rg.PLANS)
      and all(f"fs25_run_game.py {c}" in usage for c in ("saves", "run", "plans", "close")),
      f"RUN-095 the usage text names every plan and saves, run, plans, close ({plan_arg and plan_arg.group(1)})")

# RUN-011 to RUN-015: how main puts the steps together
got = {}
def fake_run(save, steps, **kw):
    got.update(save=save, steps=steps, **kw)
    return 0
rg.run = fake_run
try:
    rg.main(["run", "1"])
    default = list(got["steps"])
    rg.main(["run", "2", "--steps", "ssEnter", "ssOrbit 12"])
    own = list(got["steps"])
    rg.main(["run", "1", "--plan", "orbit", "--target", "  PX150 ", "--move", "--menu", "UWMFrame", "--folder", "FS25_X",
             "--keep-open", "--stay", "--sheet", "--anyway", "--dry-run", "--no-press", "--no-window", "--no-voice",
             "--with-mod", "FS25_A", "--without-mod", "FS25_B", "--resolution", "1600x900"])
    full = dict(got)
finally:
    restore()
check(default == rg.PLANS["smoke"], "RUN-010 smoke is the default plan")
check(own == ["ssEnter", "ssOrbit 12"], "RUN-011 --steps replaces the plan")
check(full["steps"] == ["ssTarget PX150", "ssEnter", "ssFolder FS25_X", "ssMove", "ssLight golden", "ssOrbit", "ssLight off",
                        "ssMove back", "ssMenu UWMFrame", "wait 2", "ssUi 1", "ssMenu close", "wait 1", "quit"],
      f"RUN-012 RUN-013 RUN-014 target first, folder and move after ssEnter, menus and move back before quit ({full['steps']})")
check(full["keep_open"] and full["stay"] and full["sheet"] and full["anyway"] and full["dry_run"] and full["press"] is False
      and full["window"] is False and full["voice"] is False and full["with_"] == ["FS25_A"] and full["without"] == ["FS25_B"]
      and full["resolution"] == "1600x900", "RUN-011 the options reach the run")
check(rg.with_menus(["ssOrbit"], ["M"], "F") == ["ssFolder F", "ssOrbit", "ssMenu M", "wait 2", "ssUi 1", "ssMenu close", "wait 1"]
      and rg.with_move(["ssOrbit"], True) == ["ssMove", "ssOrbit", "ssMove back"]
      and rg.with_move(["ssEnter", "ssMove", "ssMove back", "quit"], True) == ["ssEnter", "ssMove", "ssMove back", "quit"],
      "RUN-013 RUN-014 without ssEnter or quit: first and last; earlier ssMove steps dropped")


# --- run(): the checks, dry run, sessions (everything outside faked)
SG_DIR = os.path.join(tmp, "runsave", "savegame1")
os.makedirs(SG_DIR)
with open(os.path.join(SG_DIR, "careerSavegame.xml"), "w", encoding="utf-8", newline="") as f:
    f.write('<careerSavegame>\n    <mod modName="FS25_ScreenshotStudio" title="S" version="1"/>\n    <mod modName="FS25_Old" title="O" version="1"/>\n</careerSavegame>\n')
with open(os.path.join(SG_DIR, "vehicles.xml"), "w") as f:
    f.write("<vehicles/>")
RUN_DOCS = os.path.join(tmp, "rundocs")
RUN_STUDIO = os.path.join(RUN_DOCS, "modSettings", "FS25_ScreenshotStudio")
RUN_WORK = os.path.join(RUN_STUDIO, "autorun")
SESSION_FILE = os.path.join(RUN_WORK, "session.json")
os.makedirs(RUN_STUDIO)


class Fake:
    def __init__(self, has_mod=True, installed="repo", running=False, session=None, script=(), crash=None, autosave=False):
        self.has_mod, self.installed, self.running, self.session = has_mod, installed, running, session
        self.script, self.crash, self.autosave = list(script), crash, autosave
        self.popen, self.watch, self.ended, self.saved_session, self.ended_session = [], None, 0, None, []

    def install(self):
        f = self
        rg.savegames = lambda: [{"index": 1, "name": "Farm", "map": "Riverbend", "date": "x", "hasMod": f.has_mod, "path": SG_DIR}]
        rg.installed_version = lambda d=None: rg.repo_version() if f.installed == "repo" else f.installed
        rg.load_session = lambda path=None: f.session
        rg.save_session = lambda s, path=None: setattr(f, "saved_session", s)
        rg.game_running = lambda: f.running
        rg.steam_exe = lambda: "steam.exe"
        rg.end_game = lambda: setattr(f, "ended", f.ended + 1) or setattr(f, "running", False)
        rg.backup = lambda folder, work=None, stamp=None: REAL["backup"](folder, work=RUN_WORK, stamp=stamp)
        rg.write_autorun = lambda steps, save, studio=None, now=None: f.wrote(REAL["write_autorun"](steps, save, studio=RUN_STUDIO, now=now))
        rg.remove_autorun = lambda studio=None: REAL["remove_autorun"](RUN_STUDIO)
        rg.new_pictures = lambda since, studio=None: REAL["new_pictures"](since, studio=RUN_STUDIO)
        rg.crash_logged = lambda since: f.crash
        rg.crash_dumps = lambda since, folder=None: []
        rg.STUDIO, rg.WORK, rg.DOCS = RUN_STUDIO, RUN_WORK, RUN_DOCS
        rg.time = types.SimpleNamespace(time=time.time, sleep=lambda s: None)

        def end_session(s, save_path, keep_open=False, path=None, work=None):
            f.ended_session.append(keep_open)
            return REAL["end_session"](s, save_path, keep_open=keep_open, path=SESSION_FILE, work=RUN_WORK)
        rg.end_session = end_session

        class Watch(REAL["LogWatch"]):
            def __init__(w):
                super().__init__()
                f.watch = w
        rg.LogWatch = Watch
        rg.follow_log = lambda path, since, watch, should_stop, **kw: None

        class Typer:
            def __init__(t, *a, **kw):
                pass

            def tick(t, watch):
                f.typed = list(watch.keys)
                watch.keys.clear()
                return False
        rg.KeyTyper = Typer

        def wait_for(cond, seconds, poll=1.0):
            for _ in range(200):
                if cond():
                    return True
                f.step()
            return cond()
        rg.wait_for = wait_for
        real_popen = rg.subprocess.Popen

        def popen(args, *a, **kw):
            f.popen.append(args)
            f.running = True
        rg.subprocess = types.SimpleNamespace(**{k: getattr(rg.subprocess, k) for k in dir(rg.subprocess) if not k.startswith("__")})
        rg.subprocess.Popen = popen
        return self

    def wrote(self, path):
        self.autorun_text = open(path, encoding="utf-8").read()
        return path

    def step(self):
        if self.watch is None or not self.script:
            return
        line = self.script.pop(0)
        if line == "<autosave>":
            with open(os.path.join(SG_DIR, "vehicles.xml"), "w") as fh:
                fh.write("<vehicles>autosaved</vehicles>")
            return
        if line == "<picture>":
            os.makedirs(os.path.join(RUN_STUDIO, "FS25_Run"), exist_ok=True)
            Image.new("RGB", (16, 9)).save(os.path.join(RUN_STUDIO, "FS25_Run", "clean_1.png"))
            return
        if line == "<gone>":
            self.running = False
            return
        self.watch.feed(line + "\n")
        if "autorun: quitting" in line:
            self.running = False


REAL_SUBPROCESS = rg.subprocess


def run_with(fake, *a, **kw):
    fake.install()
    try:
        return out_of(rg.run, *a, **kw)
    finally:
        restore()
        rg.subprocess = REAL_SUBPROCESS


r, out = run_with(Fake(), 7, ["ssShot"], dry_run=True)
check(r == ("exit", f"No savegame7 in {RUN_DOCS} (see: saves)"), f"RUN-020 an unknown save stops ({r})")
r, out = run_with(Fake(), 1, ["ssEnter", "ssShot # look"], dry_run=True)
check(r == 0 and out.splitlines() == ["savegame1: Farm (Riverbend), 3 steps:", "   1. ssEnter", "   2. ssShot # look", "   3. quit",
                                      "Dry run: nothing written, game not started."] and not os.listdir(RUN_STUDIO),
      f"RUN-015 RUN-022 the steps, quit added, the dry run writes nothing ({out!r})")
r, out = run_with(Fake(), 1, ["ssShot", "quit"], dry_run=True, stay=True)
check(out.splitlines()[0] == "savegame1: Farm (Riverbend), 1 steps, the game stays open afterwards:" and "   1. ssShot" in out
      and "quit" not in out, "RUN-015 --stay drops the final quit")
r, out = run_with(Fake(), 1, ["ssShot"], dry_run=True, keep_open=True)
check("2. quit" not in out, "RUN-015 --keep-open adds no quit")
for fake, problem in ((Fake(running=True), "! the game is running: close it first"),
                      (Fake(installed=None), "! FS25_ScreenshotStudio.zip isn't in your mods folder: install it first (this script never copies it there)"),
                      (Fake(installed="0.0.0.1"), f"! your mods folder has FS25_ScreenshotStudio 0.0.0.1, the repo is {rg.repo_version()}: install the new zip first"),
                      (Fake(has_mod=False), "! savegame1 (Farm) doesn't have FS25_ScreenshotStudio switched on: add it in the mod list of that save")):
    r, out = run_with(fake, 1, ["ssShot"], dry_run=True)
    check(r == ("exit", "Stopped (--anyway to try regardless).") and problem in out, f"RUN-021 {problem}")
r, out = run_with(Fake(has_mod=False, installed=None), 1, ["ssShot"], dry_run=True, anyway=True)
check(r == 0 and "Dry run" in out and "! savegame1 (Farm)" in out, "RUN-021 --anyway goes on")
r, out = run_with(Fake(has_mod=False), 1, ["ssShot"], dry_run=True, with_=["fs25_screenshotstudio"])
check(r == 0 and "doesn't have" not in out, "RUN-021 --with-mod FS25_ScreenshotStudio: the save needs no mod line")

# a whole run: Steam, the log, START, done, the game quits, the savegame put back, the pictures listed
for old in ("autorun_go_2.txt", "autorun_go_9.txt"):
    open(os.path.join(RUN_STUDIO, old), "w").close()
open(os.path.join(RUN_DOCS, "log.txt"), "w").write("Error: old\n")
script = ["[ScreenshotStudio] Loaded. Right Ctrl + 1", "Entered Gameplay", "<picture>", "<autosave>",
          "[ScreenshotStudio] autorun: started, 3 steps, first in 10 s",
          "[ScreenshotStudio] autorun: step 1/3 ssKeys ctrl+f a -> Keys for the runner to type: ctrl+f a",
          "Error: something", "[ScreenshotStudio] autorun: step 2/3 ssShot -> Taking a clean shot",
          "[ScreenshotStudio] autorun: done, 1 picture(s)", "[ScreenshotStudio] autorun: quitting"]
fake = Fake(script=script)
r, out = run_with(fake, 1, ["ssKeys ctrl+f a # hands", "ssShot", "quit"], press=False, window=False, voice=False,
                  without=["fs25_old", "FS25_Nope"], with_=["FS25_Missing"])
autorun = ET.fromstring(fake.autorun_text)
check(r == 0 and [s.text for s in autorun.findall("step")] == ["ssKeys ctrl+f a", "ssShot", "quit"] and autorun.get("savegame") == "1",
      "RUN-040 autorun.xml without the notes")
check(not os.path.exists(os.path.join(RUN_STUDIO, "autorun.xml")) and not os.path.exists(os.path.join(RUN_STUDIO, "autorun_go_2.txt"))
      and not os.path.exists(os.path.join(RUN_STUDIO, "autorun_go_9.txt")), "RUN-040 old go files removed before, autorun.xml after")
check(fake.popen == [["steam.exe", "-applaunch", "2300320", "-autoStartSavegameId", "1", "-skipStartVideos"]],
      f"RUN-071 started through Steam with the save ({fake.popen})")
bk = [f for f in os.listdir(RUN_WORK) if f.startswith("backup_savegame1_") and f.endswith(".zip")]
check(len(bk) == 1 and re.fullmatch(r"backup_savegame1_\d{8}_\d{6}\.zip", bk[0]) and f"Backup: {os.path.join(RUN_WORK, bk[0])}" in out,
      f"RUN-030 the backup zip's name ({bk})")
check("Switched off for this run: FS25_Old" in out and "! FS25_Nope isn't in savegame1's mod list" in out
      and "! FS25_Missing.zip isn't in the mods folder: not switched on" in out, "RUN-032 RUN-033 what was switched off, what wasn't")
kept = [d for d in os.listdir(RUN_WORK) if d.startswith("savegame1_changed_")]
check(len(kept) == 1 and open(os.path.join(SG_DIR, "vehicles.xml")).read() == "<vehicles/>"
      and "FS25_Old" in open(os.path.join(SG_DIR, "careerSavegame.xml")).read()
      and f"The game wrote to savegame1 (autosave?): backup put back, the changed one is in {os.path.join(RUN_WORK, kept[0])}" in out,
      "RUN-031 the autosave: the changed folder kept, the backup (with the mod list) back")
check(getattr(fake, "typed", None) == [] and fake.watch.keys == [], "RUN-061 the ssKeys step went to the typer")
check(fake.ended == 0 and "Ending the game" not in out, "RUN-074 the game quit by itself: not ended")
logs = [f for f in os.listdir(RUN_WORK) if re.fullmatch(r"log_\d{8}_\d{6}\.txt", f)]
check(len(logs) == 1 and "\nlog: 1 error line(s) in the whole log (other mods too); copy in " + RUN_WORK in out,
      f"RUN-075 log.txt copied, its error lines counted ({logs})")
check("\nFS25_Run: 1 new picture(s)\n" in out, "RUN-075 the new pictures per folder")
shutil.rmtree(os.path.join(RUN_STUDIO, "FS25_Run"))

# no Steam; a game that doesn't start
fake = Fake()
fake.install()
rg.steam_exe = lambda: None
try:
    r, out = out_of(rg.run, 1, ["ssShot"], window=False, voice=False, press=False)
finally:
    restore(); rg.subprocess = REAL_SUBPROCESS
check(r == ("exit", "Steam not found") and fake.popen == [], "RUN-071 no Steam: stopped")
fake = Fake()
fake.install()
rg.subprocess.Popen = lambda *a, **kw: fake.popen.append(a)
try:
    r, out = out_of(rg.run, 1, ["ssShot"], window=False, voice=False, press=False)
finally:
    restore(); rg.subprocess = REAL_SUBPROCESS
check(r == 1 and "! The game didn't start within 3 minutes" in out and len(fake.popen) == 1, "RUN-071 the game didn't start: reported")

# a run where the game doesn't quit itself: ended after 20 s; no pictures
fake = Fake(script=["[ScreenshotStudio] autorun: started, 1 steps, first in 10 s", "[ScreenshotStudio] autorun: done, 0 picture(s)"])
r, out = run_with(fake, 1, ["ssShot"], press=False, window=False, voice=False)
check(r == 0 and "Ending the game (without saving)" in out and fake.ended == 1 and "No new pictures" in out and "savegame1 unchanged" in out,
      f"RUN-074 RUN-075 RUN-031 the game ended without saving; no new pictures; the savegame unchanged ({fake.ended})")
# the mod list put back after a run with a mod switched off and nothing else changed
fake = Fake(script=["[ScreenshotStudio] autorun: started, 1 steps, first in 10 s", "[ScreenshotStudio] autorun: done, 0 picture(s)",
                    "[ScreenshotStudio] autorun: quitting"])
r, out = run_with(fake, 1, ["ssShot"], press=False, window=False, voice=False, without=["FS25_Old"])
check("Mod list of savegame1 put back" in out and "FS25_Old" in open(os.path.join(SG_DIR, "careerSavegame.xml")).read(),
      "RUN-034 the mod list put back")
# the game gone before the steps were done
fake = Fake(script=["[ScreenshotStudio] autorun: started, 2 steps, first in 10 s",
                    "[ScreenshotStudio] autorun: step 1/2 ssOrbit -> Orbit started", "<gone>"], crash="0xc0000005")
r, out = run_with(fake, 1, ["ssOrbit"], press=False, window=False, voice=False)
check(r == 1 and "! The game CRASHED during step 1/2 ssOrbit (exception 0xc0000005)" in out
      and "If it was the first shot with render, the mod uses the screen method from the next start: run it again." in out,
      "RUN-072 the crash, its step and the screen method note")
check(not rg.ended_early(types.SimpleNamespace(step="3/9 ssLight golden"), "0x1", [])[-1].startswith("  If it was"),
      "RUN-072 the screen method note only after a shot step")
# --keep-open: nothing put back
fake = Fake(script=["[ScreenshotStudio] autorun: started, 1 steps, first in 10 s", "<autosave>", "[ScreenshotStudio] autorun: done, 0 picture(s)"])
r, out = run_with(fake, 1, ["ssShot"], press=False, window=False, voice=False, keep_open=True)
check(r == 0 and "Steps done; the game stays open (--keep-open). Save or not, as you like." in out and fake.ended == 0
      and open(os.path.join(SG_DIR, "vehicles.xml")).read() == "<vehicles>autosaved</vehicles>", "RUN-031 RUN-074 --keep-open: open, nothing put back")
with open(os.path.join(SG_DIR, "vehicles.xml"), "w") as fh:
    fh.write("<vehicles/>")

# RUN-090 --stay: the session kept, the game open
fake = Fake(script=["[ScreenshotStudio] autorun: started, 1 steps, first in 10 s", "[ScreenshotStudio] autorun: done, 0 picture(s)"])
r, out = run_with(fake, 1, ["ssShot", "quit"], press=False, window=False, voice=False, stay=True)
s_ = fake.saved_session
check(r == 0 and s_ is not None and s_["save"] == 1 and os.path.isfile(s_["zip"]) and s_["before"] and fake.running and fake.ended_session == []
      and "Steps done; the game stays open (--stay): the next run hands it its steps, `close` ends it and puts the savegame back." in out,
      "RUN-090 --stay: session kept, the game left open")
# RUN-091 the next run hands its steps to the open game; another save stops
fake = Fake(running=True, session=s_, installed=None, has_mod=False,
            script=["[ScreenshotStudio] autorun: started, 1 steps, first in 1 s", "[ScreenshotStudio] autorun: done, 0 picture(s)"])
r, out = run_with(fake, 1, ["ssShot"], press=False, window=False, voice=False, stay=True, without=["FS25_Old"])
check(r == 0 and fake.popen == [] and "1 steps (to the open game)" in out and "Handing the steps to the open game ..." in out
      and fake.watch.entered and "! The game is already open: --with-mod, --without-mod and --resolution only work when it starts (`close` first)" in out,
      "RUN-091 RUN-094 the open game takes the steps: no checks, no start; options that need a start are ignored")
other = dict(s_, save=5)
r, out = run_with(Fake(running=True, session=other), 1, ["ssShot"], anyway=True, window=False, voice=False)
check(r == ("exit", "Stopped.") and "! the open game is savegame5, not 1: `close` it first" in out, "RUN-091 another save: stopped, --anyway or not")
# RUN-092 the session's game is gone: the savegame put back first
with open(os.path.join(SG_DIR, "vehicles.xml"), "w") as fh:
    fh.write("<vehicles>left over</vehicles>")
os.makedirs(RUN_WORK, exist_ok=True)
REAL["save_session"](s_, path=SESSION_FILE)
fake = Fake(running=False, session=s_, script=["[ScreenshotStudio] autorun: started, 1 steps, first in 10 s",
                                               "[ScreenshotStudio] autorun: done, 0 picture(s)", "[ScreenshotStudio] autorun: quitting"])
r, out = run_with(fake, 1, ["ssShot"], window=False, voice=False, press=False)
check(out.startswith("The session's game is gone (closed or crashed): putting the savegame back first")
      and open(os.path.join(SG_DIR, "vehicles.xml")).read() == "<vehicles/>" and not os.path.exists(SESSION_FILE),
      "RUN-092 the session's game gone: the savegame put back first")
# RUN-093 close
fk = Fake(session=None, running=True)
fk.install()
try:
    r, out = out_of(rg.close)
finally:
    restore()
check(r == 0 and out.strip() == "No open session. The game is running: close it yourself.", "RUN-093 no session")
fk = Fake(session=dict(s_, stamp="20990101_000001"), running=True)       # its own stamp: no clash with RUN-092's kept folder
fk.install()
REAL["save_session"](s_, path=SESSION_FILE)
try:
    r, out = out_of(rg.close)
finally:
    restore()
check(r == 0 and fk.ended == 1 and not os.path.exists(SESSION_FILE) and ("savegame1 unchanged" in out or "backup put back" in out),
      f"RUN-093 close: the game ended, the savegame put back, the session gone ({out!r})")

# RUN-033 --with-mod: escaping, the default version
mods_dir2 = os.path.join(tmp, "mods_w2"); os.makedirs(mods_dir2)
with zipfile.ZipFile(os.path.join(mods_dir2, "FS25_Q.zip"), "w") as zf:
    zf.writestr("modDesc.xml", '<modDesc><title><en>A "Q" &lt;1&gt;</en></title></modDesc>')
cq = os.path.join(tmp, "career_q.xml")
open(cq, "w", encoding="utf-8").write("<careerSavegame>\n</careerSavegame>\n")
check(rg.with_mods(cq, ["FS25_Q"], mods_dir=mods_dir2) == ["FS25_Q"]
      and 'title="A &quot;Q&quot; &lt;1>" version="1.0.0.0"' in open(cq, encoding="utf-8").read(),
      "RUN-033 the title escaped, 1.0.0.0 without a version; no mod line yet: before the end")
ET.parse(cq)

# RUN-041 from the end for an open game; RUN-042 loaded, auto start
log2 = os.path.join(tmp, "log2.txt")
open(log2, "w").write("[ScreenshotStudio] before\n")
w9, stop9, seen9 = rg.LogWatch(), threading.Event(), []
t9 = threading.Thread(target=rg.follow_log, args=(log2, 0, w9, stop9.is_set, 0.05, seen9.append), kwargs={"from_end": True})
t9.start(); time.sleep(0.2)
with open(log2, "a") as fh:
    fh.write("[ScreenshotStudio] after\n")
time.sleep(0.3); stop9.set(); t9.join()
check(seen9 == ["  game| [ScreenshotStudio] after"], f"RUN-041 an open game's log: from its end ({seen9})")
w14 = rg.LogWatch()
shown14 = w14.feed("[ScreenshotStudio] Orbit around X\n    path/one.png\n\tpath/two.png\nunrelated\n    still near\nx\nx\nx\nx\nx\nx\n    far after ours\n")
check(shown14 == ["[ScreenshotStudio] Orbit around X", "    path/one.png", "\tpath/two.png", "    still near"],
      f"RUN-041 indented lines within 6 lines after ours are printed too, others not ({shown14})")
w10 = rg.LogWatch()
w10.feed("x [ScreenshotStudio] Loaded. Right Ctrl\nAuto start local savegame (Id: 2)\nfoo Entered Gameplay\n")
check(w10.loaded and w10.autostart and w10.entered, "RUN-042 loaded, auto start, Entered Gameplay")
w10.feed("[ScreenshotStudio] autorun: autorun.xml is old (x), not run\n")
check(w10.refused, "RUN-042 any 'not run' of the autorun")
# RUN-050 at most 8 presses
w11, n11 = rg.LogWatch(), []
p11 = rg.StartPresser(press=lambda: n11.append(1) or True, echo=lambda s: None)
w11.feed("[ScreenshotStudio] Loaded.\n", now=0)
for t_ in range(12, 200, 10):
    p11.tick(w11, now=t_)
check(len(n11) == 8, f"RUN-050 at most 8 presses ({len(n11)})")
w12, n12 = rg.LogWatch(), []
p12 = rg.StartPresser(press=lambda: n12.append(1) or True, echo=lambda s: None)
w12.feed("[ScreenshotStudio] Loaded.\n[ScreenshotStudio] autorun: started, 1 steps\n", now=0)
p12.tick(w12, now=50)
check(n12 == [], "RUN-050 not once the autorun started")
# RUN-060 all key names
names_ = ["enter", "return", "esc", "escape", "tab", "space", "backspace", "delete", "up", "down", "left", "right", "home", "end",
          "pageup", "pagedown", "ctrl", "alt", "shift", "lshift", "rshift", "lctrl", "rctrl", "lalt", "ralt"] + [f"f{i}" for i in range(1, 13)] + [f"num{i}" for i in range(10)]
check(all(rg.parse_keys(n.upper()) == [("chord", [n])] for n in names_) and rg.KEY_NAMES["f12"] == 0x7B and rg.KEY_NAMES["f1"] == 0x70,
      "RUN-060 every key name, any case")
check(rg.parse_keys("wheel@1,2 a+") == [("mouse", ("wheel", 1, 2)), ("chord", ["a", ""])] and rg.parse_keys("+") == [("text", "+")],
      "RUN-060 the wheel; a word with + is a chord, a lone + is typed")
# RUN-061 the failure line
w13 = rg.LogWatch(); w13.keys = ["x y"]; said13 = []
rg.KeyTyper(send=lambda spec: False, echo=said13.append).tick(w13)
check(said13 == ["! Couldn't bring the game window to the front to type: x y"], "RUN-061 the window couldn't be brought up")
# RUN-076 changed since the start only
oldpic = os.path.join(studio, "FS25_PX150XL", "old.png")
open(oldpic, "w").close(); os.utime(oldpic, (time.time() - 3600, time.time() - 3600))
os.makedirs(os.path.join(studio, "probe")); open(os.path.join(studio, "probe", "p.png"), "w").close()
pics = rg.new_pictures(time.time() - 60, studio=studio)
check(sorted(os.path.basename(f) for f in pics.get("FS25_PX150XL", [])) == ["orbit_1.png"] and "probe" not in pics,
      "RUN-076 only what changed since the start, not probe")
# RUN-080 the script when it's there; the windowed note
gx2 = os.path.join(tmp, "game2.xml")
open(gx2, "w", encoding="utf-8").write("<game><display><width>1</width><height>2</height><fullscreenMode>borderless</fullscreenMode></display></game>")
line = rg.set_resolution("1280x720", game_xml=gx2, script=None)
check(line == "Resolution 1280x720 in game.xml (Display Mode is borderless: set Windowed for exactly this size)", f"RUN-080 the windowed note ({line})")
calls = []
script_ = os.path.join(tmp, "fs25_borderless.ps1"); open(script_, "w").close()
gx2_before = open(gx2, encoding="utf-8").read()
real_sub = rg.subprocess
rg.subprocess = types.SimpleNamespace(run=lambda args, **kw: calls.append(args) or types.SimpleNamespace(stdout="a\nResolution set\n", stderr=""))
try:
    line = rg.set_resolution("1600x900", game_xml=gx2, script=script_)
finally:
    rg.subprocess = real_sub
check(calls and calls[0][-3:] == [script_, "-Resolution", "1600x900"] and line == "Resolution set"
      and open(gx2, encoding="utf-8").read() == gx2_before, "RUN-080 through fs25_borderless.ps1 -Resolution when it's there")
check(rg.BORDERLESS == os.path.join(os.path.dirname(ROOT), "_tools", "fs25_borderless.ps1"), "RUN-080 the script beside the repos")
for bad in ("16x9", "1600 x 900", "abcxdef"):
    try:
        rg.set_resolution(bad, game_xml=gx2, script=None)
        refused = False
    except SystemExit as e:
        refused = str(e) == f"--resolution wants WIDTHxHEIGHT, e.g. 1600x900 (got {bad!r})"
    check(refused, f"RUN-080 {bad} refused")

# ---------------------------------------------------------------- the step window (stepwindow.md)
check(sp.split_hand("wait 60 #  Drive it  ") == ("wait 60", "Drive it") and sp.split_hand("a#b") == ("a#b", None)
      and sp.split_hand("ssShot # ") == ("ssShot", None), "STEP-001 the note after ' # ', trimmed; none without ' # '")
secs = {s: sp.step_seconds(s) for s in ("wait", "wait 7", "waitgo", "waitgo 300", "waitgo 20", "ssUi", "ssUi 3", "ssBurst", "ssBurst 5 2",
                                         "ssOrbit", "ssOrbit 4", "ssColors", "ssShot", "ssEnter", "ssLight golden", "ssMove", "ssMenu x",
                                         "ssClick x", "ssKeys a", "quit", "ssTarget x", "", "wait 7 # note")}
check(secs == {"wait": 1, "wait 7": 7, "waitgo": 60, "waitgo 300": 60, "waitgo 20": 20, "ssUi": 7, "ssUi 3": 5, "ssBurst": 62,
               "ssBurst 5 2": 12, "ssOrbit": 26, "ssOrbit 4": 18, "ssColors": 60, "ssShot": 4, "ssEnter": 4, "ssLight golden": 5,
               "ssMove": 6, "ssMenu x": 3, "ssClick x": 2, "ssKeys a": 5, "quit": 1, "ssTarget x": 1.5, "": 1, "wait 7 # note": 7},
      f"STEP-010 the estimated lengths ({secs})")
clk = [100.0]
pg = sp.Progress(["ssFolder A", "wait 10", "ssShot", "ssFolder B", "wait 4"], clock=lambda: clk[0])
check(pg.at(None) == {"frac": 0.0, "label": "Starting", "left": round(1.5 + 10 + 4 + 1.5 + 4)}, "STEP-011 before the first step")
b = pg.at("2/5 wait 10")
clk[0] += 3
b2 = pg.at("2/5 wait 10")
clk[0] += 30
b3 = pg.at("2/5 wait 10")
total = 1.5 + 10 + 4 + 1.5 + 4
check(b["frac"] == round(1.5 / total, 3) and b2["frac"] == round(4.5 / total, 3) and b3["frac"] == round(11.5 / total, 3)
      and b3["left"] == round(total - 11.5), f"STEP-011 the share done, at most the step's own length; the seconds left ({b}, {b2}, {b3})")
check(b["label"] == "A (1 of 2)" and pg.at("5/5 wait 4")["label"] == "B (2 of 2)"
      and sp.Progress(["ssShot"]).at("1/1 ssShot")["label"] == "Pictures" and sp.Progress(["ssFolder A", "ssShot"]).at("2/2 ssShot")["label"] == "A",
      "STEP-012 the folder, with (k of n) when there are more; else Pictures")
check(sp.step_says("3/9 ssOrbit 6") == "Taking pictures all around it" and sp.step_says("1/9 ssLight off") == "Putting the time of day back"
      and sp.step_says("1/9 ssMenu close") == "Closing the menu" and sp.step_says("1/9 ssEnter") == "Getting in (or walking to) the machine"
      and sp.step_says("1/9 ssShot") == "Taking a picture" and sp.step_says("1/9 unknownCmd") == "" and sp.step_says(None) == "",
      "STEP-013 what a step does, in words")
used = {s.split()[0] for p_ in rg.PLANS.values() for s in p_} | {"ssTarget", "ssFolder", "ssMove", "ssMenu", "ssUi", "wait"}
check(used <= set(sp.SAYS), f"STEP-013 every command the runner uses has words ({used - set(sp.SAYS)})")
check(sp.step_text("5/12 ssShot auto x y") == "Step 5 of 12: ssShot auto x" and sp.step_text("") == "", "STEP-013 Step <i> of <N>: three words")

# STEP-020 before the autorun; STEP-021 HANDS OFF; STEP-025 written only when it changes, in one step
pf2 = os.path.join(tmp, "p2", "prompt.json")
d2 = sp.Director(["ssShot", "quit"], pf2, window=False, voice=False, clock=lambda: 1000.0).start()
first = json.load(open(pf2))
class W2:
    started = entered = loaded = False
    step = None
w2 = W2()
d2.tick(w2)
a1 = json.load(open(pf2))
w2.entered = True
d2.tick(w2)
a2 = json.load(open(pf2))
check(first["title"] == "Getting ready" and a1["state"] == "wait" and a1["title"] == "Starting the game" and a1["bar"] is None
      and a2["title"] == "Loading the save", "STEP-020 Starting the game, then Loading the save; no bar")
w2.started, w2.step = True, "1/2 ssShot"
d2.tick(w2)
a3 = json.load(open(pf2))
check(a3["state"] == "wait" and a3["title"] == "Taking a picture" and a3["detail"] == "Hands off the keyboard and mouse, please.\nStep 1 of 2: ssShot"
      and a3["bar"] is not None, "STEP-021 HANDS OFF: what the step does, hands off, the step")
m1 = os.stat(pf2).st_mtime_ns
time.sleep(0.05)
d2.tick(w2)
check(os.stat(pf2).st_mtime_ns == m1 and not os.path.exists(pf2 + ".tmp"), "STEP-025 nothing written when nothing changed; no .tmp left")
d2.close("Stopped", "See the runner's window")
e2 = json.load(open(pf2))
check(e2 == dict(e2, state="exit", after=8, title="Stopped"), "STEP-024 the end: exit after 8 seconds")
check(d2.last.get("state") == "exit" and d2.bar["frac"] == 1.0 and d2.bar["left"] == 0, "STEP-024 the bar full at the end")
# --no-window: no window process, the file still written; with the window, the window process starts
import subprocess as _sub
opened = []
class _Proc:
    def __init__(self, args, *a, **k):
        opened.append(list(args))
real_popen = _sub.Popen
_sub.Popen = _Proc
try:
    pw = os.path.join(tmp, "pw", "prompt.json")
    dw0 = sp.Director(["ssShot"], pw, window=False, voice=False).start()
    no_window = list(opened)
    dw1 = sp.Director(["ssShot"], os.path.join(tmp, "pw1", "prompt.json"), window=True, voice=False).start()
finally:
    _sub.Popen = real_popen
check(no_window == [] and dw0.proc is None and json.load(open(pw))["title"] == "Getting ready"
      and len(opened) == 1 and opened[0][-2].endswith("prompt.json") and dw1.proc is not None,
      f"STEP-029 --no-window: no window opened, the window file still written; without it the window opens ({opened})")
seen_done = []
real_write = sp.Director.write
d3 = sp.Director(["ssShot"], os.path.join(tmp, "p3", "prompt.json"), window=False, voice=False)
d3.write = lambda data: seen_done.append(dict(data))
d3.close()
check([x["state"] for x in seen_done] == ["done", "exit"] and seen_done[0]["title"] == "Done", "STEP-024 DONE, then the exit")

# STEP-022 YOUR TURN shows what comes next by hand; GET READY only within 20 s
clk2 = [0.0]
class K2:
    ev = []
    def take(self): e, self.ev = self.ev, []; return e
    def stop(self): pass
d4 = sp.Director(["wait 100", "waitgo # First", "wait 5", "waitgo # Second"], os.path.join(tmp, "p4.json"), window=False,
                 clock=lambda: clk2[0], keys=K2(), voice=None)
w4_ = W2(); w4_.started = True; w4_.step = "1/4 wait 100"
d4.tick(w4_)
far = json.load(open(os.path.join(tmp, "p4.json")))
clk2[0] = 79.9
d4.tick(w4_)
before20 = json.load(open(os.path.join(tmp, "p4.json")))
clk2[0] = 80
d4.tick(w4_)
near = json.load(open(os.path.join(tmp, "p4.json")))
check(far["state"] == "wait" and before20["state"] == "wait" and near["state"] == "ready" and near["detail"] == "Next: First" and near["until"] == 100,
      f"STEP-021 GET READY within 20 s of a step with a note, counting down to it ({far['state']}, {near['state']})")
w4_.step = "2/4 waitgo"
d4.tick(w4_)
you = json.load(open(os.path.join(tmp, "p4.json")))
check(you["state"] == "you" and you["next"] == "Second" and you["detail"].endswith("The game waits for you."), "STEP-022 what comes next by hand")
check(sp.KEY_HELP == 'When you\'re done, say "next" (or "go", "done") or press Right Shift + 9.', "STEP-022 how to go on")

# STEP-027 where the window goes
check(sp.place(600, 360, (0, 0, 1600, 900), 2560, 1440) == (1616, 0), "STEP-027 right of the game")
check(sp.place(600, 360, (900, 100, 1600, 900), 2560, 1440) == (284, 100), "STEP-027 else left of it")
check(sp.place(600, 360, (0, 0, 2560, 900), 2560, 1440) == (0, 916), "STEP-027 else below it")
check(sp.place(600, 360, (0, 0, 2560, 1440), 2560, 1440) == (1944, 16), "STEP-027 else on the game's top right corner")
check(sp.place(600, 360, None, 2560, 1440) == (1944, 16), "STEP-027 no game window: the screen's top right")
check(sp.place(600, 360, (0, 1300, 1600, 900), 2560, 1440) == (1616, 1080), "STEP-027 kept on the screen")
# STEP-028 colors
hexes = {k: v[1] for k, v in sp.COLORS.items()}
check(hexes == {"wait": "#9aa3ad", "ready": "#ffcc33", "you": "#3ddc84", "done": "#6fb7ff", "pause": "#d68cff", "exit": "#6fb7ff"}
      and [sp.COLORS[k][2] for k in ("wait", "ready", "you", "pause", "done")] == ["HANDS OFF", "GET READY", "YOUR TURN", "PAUSED", "DONE"],
      "STEP-028 HANDS OFF gray, GET READY yellow, YOUR TURN green, PAUSED purple, DONE blue")
# STEP-031 the keys, once per press
down = set()
ks = sp.Keys(read=lambda vk: vk in down)
down |= {0xA1, 0x39}
ks.check(); ks.check()
down.clear(); ks.check()
down |= {0xA1, 0x39}; ks.check()
down = {0xA1, 0x38}; ks.check()
down = {0x39}; ks.check()
check(ks.take() == ["next", "next", "pause"] and ks.take() == [], "STEP-031 Right Shift + 9 next, + 8 pause; held keys count once")
# STEP-030 the words
check(all(sp.WORDS[w] == "next" for w in ("next", "next step", "go", "ready", "done")) and sp.WORDS["pause"] == sp.WORDS["wait"] == "pause"
      and sp.WORDS["go on"] == sp.WORDS["continue"] == "resume", "STEP-030 the words for next, pause and go on")
# STEP-041 the voice: ignored while speaking and 0.8 s after
clk3 = [10.0]
ks2 = sp.Keys(read=lambda vk: False)
v = sp.Voice(ks2, echo=lambda s: None, clock=lambda: clk3[0])
check(v.feed("Next|0.91") == "next" and v.feed("hello|0.99") is None, "STEP-041 a word becomes its event; others nothing")
v.speaking = True
check(v.feed("go|0.9") is None, "STEP-041 not while it speaks")
v.said()
clk3[0] += 0.7
check(v.feed("go|0.9") is None, "STEP-041 nor 0.8 s after")
clk3[0] += 0.2
check(v.feed("go on|0.9") == "resume" and ks2.take() == ["next", "resume"], "STEP-041 then again")
d5 = sp.Director(["waitgo # x"], os.path.join(tmp, "p5.json"), window=False, keys=K2(), voice=False)
w5_ = W2(); w5_.started = True; w5_.step = "1/1 waitgo"
d5.tick(w5_)
check(d5.voice is False, "STEP-041 --no-voice: keys only")

shutil.rmtree(tmp, ignore_errors=True)
print()
print('All passed' if not failures else f'{len(failures)} failed')
sys.exit(1 if failures else 0)
