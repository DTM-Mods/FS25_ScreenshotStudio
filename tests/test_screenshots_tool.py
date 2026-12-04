"""Offline test of tools/fs25_screenshots.py with made-up pictures in a temp folder.

    python tests/test_screenshots_tool.py

A Screenshot Studio folder with a _shots_*.xml list: pick writes the README set (1920x1080) and the
ModHub set (modhub/screenshots/, 1600x900, unedited) and carries kind/HUD/light/color into the JPEG
comment; check stops a UI shot as 1, a captioned or wrong-sized ModHub picture and a missing set, finds
the burst shot, a white background, a near duplicate and a dark picture; captions stay on the README set.
"""
import contextlib, importlib.util, io, os, random, shutil, sys, tempfile
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("fs25_screenshots", os.path.join(ROOT, "tools", "fs25_screenshots.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

failures = []
def check(cond, msg):
    print(('ok   ' if cond else 'FAIL ') + msg)
    if not cond:
        failures.append(msg)

def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = tool.main(list(argv))
    return code, out.getvalue()

def scene(path, seed, size=(1920, 1080), bg=None, dark=False):
    """A field-ish picture: sky, ground, a few blocks; or a white studio background."""
    rnd = random.Random(seed)
    im = Image.new("RGB", size, bg or (120, 160, 210))
    d = ImageDraw.Draw(im)
    if bg is None:
        d.rectangle((0, size[1] // 2, size[0], size[1]), fill=(70, 110, 40))
    for _ in range(12):
        x, y = rnd.randrange(size[0] - 200), rnd.randrange(size[1] - 200)
        d.rectangle((x, y, x + rnd.randrange(60, 400), y + rnd.randrange(60, 300)),
                    fill=tuple(rnd.randrange(256) for _ in range(3)))
    if dark:
        im = im.point(lambda v: v // 8)
    im.save(path)

tmp = tempfile.mkdtemp(prefix="ss_tool_")
studio = os.path.join(tmp, "FS25_Fake")
repo = os.path.join(tmp, "repo", "FS25_Fake")
os.makedirs(studio); os.makedirs(repo)
open(os.path.join(repo, "modDesc.xml"), "w").write("<modDesc/>")

names = {
    "clean_20261112_120000_01.png": dict(seed=1),
    "ui_20261112_120100_01.png": dict(seed=2),
    "burst_20261112_120200_01.png": dict(seed=3),
    "burst_20261112_120200_02.png": dict(seed=3),            # the same again: near duplicate
    "color_20261112_120300_01_Red.png": dict(seed=4, bg=(250, 250, 250)),
    "orbit_20261112_120400_01.png": dict(seed=5, dark=True),
    "wide_steam.jpg": dict(seed=6, size=(3840, 1080)),
}
for n, kw in names.items():
    scene(os.path.join(studio, n), **kw)
open(os.path.join(studio, "_shots_20261112_120000_clean.xml"), "w").write(
    '<shots mod="FS25_Fake"><shot file="clean_20261112_120000_01.png" kind="clean" hud="false" light="golden"/></shots>')
open(os.path.join(studio, "_shots_20261112_120100_ui.xml"), "w").write(
    '<shots><shot file="ui_20261112_120100_01.png" kind="ui" hud="true" light="game"/></shots>')
open(os.path.join(studio, "_shots_20261112_120200_burst.xml"), "w").write(
    '<shots><shot file="burst_20261112_120200_01.png" kind="burst" hud="false" light="game"/>'
    '<shot file="burst_20261112_120200_02.png" kind="burst" hud="false" light="game"/></shots>')
open(os.path.join(studio, "_shots_20261112_120300_color.xml"), "w").write(
    '<shots><shot file="color_20261112_120300_01_Red.png" kind="color" hud="false" light="midday" color="Red"/></shots>')
open(os.path.join(studio, "_shots_broken.xml"), "w").write("<shots><shot")

files = [os.path.basename(f) for f in tool.pictures(studio)]
info = tool.shot_info(studio)
check(len(files) == 7 and "_shots_broken.xml" not in files, f"PIC-002 7 pictures, lists left out ({len(files)})")
check(info["color_20261112_120300_01_Red.png"]["color"] == "Red" and info["ui_20261112_120100_01.png"]["hud"] == "true",
      "PIC-003 shot lists read (a broken one is skipped)")
code, out = run("studio", studio)
check("[clean, golden]" in out and "[ui, HUD]" in out and "[color Red, midday]" in out, "PIC-004 PIC-010 studio shows what each one is")

# --- UI shot first: check says no
n = {f: i + 1 for i, f in enumerate(files)}
code, out = run("pick", repo, studio, str(n["ui_20261112_120100_01.png"]), str(n["clean_20261112_120000_01.png"]),
                str(n["burst_20261112_120200_01.png"]))
check(code == 0, "PIC-024 pick exits 0 even when check complains")
code, out = run("check", repo)
check(code == 1 and "1.jpg is a ui shot" in out, "PIC-040 check: a UI shot as 1 breaks the rule")
check("in action: 3.jpg" in out, "PIC-041 check: the burst shot counts as in action")
shots = os.path.join(repo, "screenshots")
hub = os.path.join(repo, "modhub", "screenshots")
def comment(name, folder=None):
    with Image.open(os.path.join(folder or shots, name)) as im:
        return tool.from_comment(im)
meta = comment("2.jpg")
check(meta == {"kind": "clean", "hud": "false", "light": "golden", "from": "clean_20261112_120000_01.png"},
      f"PIC-022 JPEG comment keeps what it is ({meta})")
with Image.open(os.path.join(hub, "2.jpg")) as im:
    raw = im.info.get("comment") or b""
    check(im.size == (1600, 900) and raw.startswith(b"shot;") and b"DTM" not in raw,
          f"PIC-023 pick also writes the ModHub copy: 1600x900, no modder name in its comment ({im.size}, {raw[:30]})")
check(comment("2.jpg", hub) == meta, "PIC-023 the ModHub copy knows what it is too")

# --- clean one first, plus a white background, a duplicate, a dark one and a Steam shot
shutil.rmtree(shots); shutil.rmtree(os.path.join(repo, "modhub"))
code, out = run("pick", repo, studio, *(str(n[f]) for f in ["clean_20261112_120000_01.png", "burst_20261112_120200_01.png",
                "burst_20261112_120200_02.png", "color_20261112_120300_01_Red.png", "orbit_20261112_120400_01.png",
                "wide_steam.jpg"]))
code, out = run("check", repo)
check(code == 0 and "6 screenshot(s)" in out and "- OK" in out, "PIC-040 check passes with a clean 1")
check("? 2.jpg and 3.jpg look almost the same" in out, "PIC-042 near duplicate found")
check("? 4.jpg: looks like a white background" in out, "PIC-042 white background found")
check("? 5.jpg: very dark" in out, "PIC-042 dark picture found")
check("? 1.jpg" not in out and "? 6.jpg: looks like" not in out, "PIC-042 no false alarms on the normal ones")
check("no modder names" in out and "Fennell" in out, "PIC-043 check reminds of the modder names to look for")
with Image.open(os.path.join(shots, "6.jpg")) as im:
    check(im.size == (1920, 1080), "PIC-021 PIC-022 ultrawide cropped to 1920x1080 for the README")
with Image.open(os.path.join(hub, "6.jpg")) as im:
    check(im.size == (1600, 900), "PIC-023 ... and 1600x900 for ModHub")
check(comment("6.jpg") == {"from": "wide_steam.jpg"},
      "PIC-022 a picture from elsewhere only knows where it came from")

# --- captions: README/site pictures only; the original kept; the ModHub copy untouched
with open(os.path.join(shots, "2.jpg"), "rb") as f:
    before = f.read()
with open(os.path.join(hub, "2.jpg"), "rb") as f:
    hub_before = f.read()
code, out = run("caption", repo, "2", "Robot feeding", "The robot fills all four troughs on its own, every hour.")
with Image.open(os.path.join(shots, "2.jpg")) as im:
    im.load(); after = im.copy(); meta = tool.from_comment(im)
with Image.open(os.path.join(shots, "originals", "2.jpg")) as im:
    im.load(); orig = im.copy()
diff_bottom = sum(abs(a - b) for a, b in zip(after.crop((0, 1000, 1920, 1080)).tobytes(), orig.crop((0, 1000, 1920, 1080)).tobytes()))
diff_top = sum(abs(a - b) for a, b in zip(after.crop((0, 0, 1920, 200)).tobytes()[:30000], orig.crop((0, 0, 1920, 200)).tobytes()[:30000]))
check(code == 0 and diff_bottom > 1000000 and diff_top < 30000 * 3, f'PIC-030 caption: a band at the bottom, the rest of the picture as it was ({diff_bottom}, {diff_top})')
check(meta.get("caption") == "yes" and meta.get("kind") == "burst", f"PIC-032 the JPEG comment still says what it is, and that it has a caption ({meta})")
with open(os.path.join(hub, "2.jpg"), "rb") as f:
    check(f.read() == hub_before, "PIC-034 the ModHub copy stays unedited")
import json
check(json.load(open(os.path.join(shots, "captions.json")))["2.jpg"]["title"] == "Robot feeding", "PIC-032 listed in captions.json")
code, out = run("caption", repo, "2", "Robot feeding at night")
with Image.open(os.path.join(shots, "originals", "2.jpg")) as im:
    im.load(); still = im.copy()
check(code == 0 and still.tobytes() == orig.tobytes(), "PIC-031 a new caption is drawn on the original, not on the old caption")
code, out = run("caption", repo, "3", "Mehr auf dtmmods.com, made by Fennell, v1.2")
check(code == 0, "README captions have no ModHub rules (links, names, versions, German)")
code, out = run("caption", repo, "1", "Hero shot")
check(code == 0, "a caption on the README's picture 1 is fine too")
code, out = run("check", repo)
check(code == 0 and "2.jpg  caption: Robot feeding at night" in out, "PIC-043 check lists the captions and still passes")
code, out = run("caption", repo, "2", "--clear")
with open(os.path.join(shots, "2.jpg"), "rb") as f:
    check(f.read() == before, "PIC-033 --clear: the original back, byte for byte")

# --- modhub: the ModHub set again from README pictures, captioned ones from their originals
code, out = run("modhub", repo, "3", "1", "5")
check(code == 0 and sorted(os.listdir(hub)) == ["1.jpg", "2.jpg", "3.jpg"], f"PIC-025 modhub: 3 pictures, the old set gone ({sorted(os.listdir(hub))})")
with Image.open(os.path.join(hub, "1.jpg")) as im:
    im.load(); first = im.copy(); m1 = tool.from_comment(im)
with Image.open(os.path.join(shots, "originals", "3.jpg")) as im:
    plain = im.convert("RGB").resize((1600, 900))
diff = sum(abs(a - b) for a, b in zip(first.crop((0, 830, 1600, 900)).tobytes(), plain.crop((0, 830, 1600, 900)).tobytes()))
check(diff < 1600 * 70 * 3 * 4 and "caption" not in (m1 or {}) and (m1 or {}).get("kind") == "burst",
      f"PIC-025 modhub 1.jpg is README 3 without its caption ({diff}, {m1})")
code, out = run("check", repo)
check(code == 0 and "in action: 1.jpg" in out, "PIC-041 the new set passes, the burst shot first")

# --- check: a captioned or wrong-sized ModHub picture, no ModHub set at all
first.save(os.path.join(hub, "2.jpg"), comment=tool.to_comment({"kind": "clean", "caption": "yes"}, tool.MODHUB_TAG))
Image.new("RGB", (1920, 1080), (90, 120, 60)).save(os.path.join(hub, "3.jpg"))
code, out = run("check", repo)
check(code == 1 and "2.jpg has a caption" in out and "3.jpg is 1920x1080, not 1600x900" in out,
      "PIC-040 check: a caption or 1920x1080 in the ModHub set breaks the rules")
shutil.rmtree(os.path.join(repo, "modhub"))
code, out = run("check", repo)
check(code == 1 and "no ModHub set" in out, "PIC-040 check: no ModHub set breaks the rules")

# --- a 1600x900 shot (a run with --resolution 1600x900): 1600x900 in both sets, never enlarged; smaller: skipped
small = os.path.join(tmp, "small_1600.png"); scene(small, 9, size=(1600, 900))
tiny = os.path.join(tmp, "tiny_1280.png"); scene(tiny, 10, size=(1280, 720))
code, out = run("add", repo, small, tiny, "--no-modhub")
last = max(tool.numbered(shots))
with Image.open(tool.numbered(shots)[last]) as im:
    check(im.size == (1600, 900) and "tiny_1280.png" in out and "skipped" in out,
          f"PIC-021 PIC-022 a 1600x900 shot stays 1600x900, a 1280x720 one is skipped ({im.size})")
os.remove(tool.numbered(shots)[last])

# --- --no-modhub: README only
code, out = run("pick", repo, studio, str(n["clean_20261112_120000_01.png"]), "--no-modhub")
check(not os.path.isdir(hub) and os.path.isfile(os.path.join(shots, "7.jpg")), "PIC-023 --no-modhub: README/site only")

# --- renumber: 01.jpg, 02.jpg (older picks) -> 1.jpg, 2.jpg, with originals, captions and the ModHub set
old = os.path.join(tmp, "old", "FS25_Old")
os.makedirs(os.path.join(old, "screenshots", "originals"))
os.makedirs(os.path.join(old, "modhub", "screenshots"))
for n_ in ("01", "02", "10"):
    scene(os.path.join(old, "screenshots", f"{n_}.jpg"), int(n_))
scene(os.path.join(old, "screenshots", "originals", "02.jpg"), 2)
scene(os.path.join(old, "modhub", "screenshots", "01.jpg"), 1, size=(1600, 900))
json.dump({"02.jpg": {"title": "Old caption"}}, open(os.path.join(old, "screenshots", "captions.json"), "w"))
code, out = run("renumber", old)
names = sorted(os.listdir(os.path.join(old, "screenshots")))
check(code == 0 and names == ["1.jpg", "10.jpg", "2.jpg", "captions.json", "originals"]
      and os.listdir(os.path.join(old, "screenshots", "originals")) == ["2.jpg"]
      and os.listdir(os.path.join(old, "modhub", "screenshots")) == ["1.jpg"]
      and list(json.load(open(os.path.join(old, "screenshots", "captions.json")))) == ["2.jpg"],
      f"PIC-026 renumber: plain numbers, originals, captions and the ModHub set too ({names})")
check([os.path.basename(f) for f in tool.numbered(os.path.join(old, "screenshots")).values()] == ["1.jpg", "2.jpg", "10.jpg"],
      "PIC-026 in number order: 2 before 10")

# --- 1 not from the studio, and fewer than 3
shutil.rmtree(shots)
code, out = run("add", repo, os.path.join(studio, "wide_steam.jpg"))
check("from wide_steam.jpg" in out and "[" not in out.split("from wide_steam.jpg")[1].splitlines()[0]
      and tool.label({"from": "wide_steam.jpg"}) == "" and tool.label({"color": "Red"}) == "Red",
      f"PIC-006 a picture nothing is known about has no label: no [?] ({out.strip().splitlines()[0]})")
code, out = run("check", repo)
check(code == 1 and "ModHub wants at least 3" in out and "check by eye that it has no UI" in out
      and "none is a burst shot" in out, "PIC-040 PIC-041 one Steam shot: too few, UI unknown, nothing in action")

# ---------------------------------------------------------------- more of the spec (docs/specs/pictures.md)
def make_repo(name):
    r = os.path.join(tmp, "repos", name)
    os.makedirs(r)
    open(os.path.join(r, "modDesc.xml"), "w").write("<modDesc/>")
    return r


def exits(fn, *a):
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            fn(*a)
    except SystemExit as e:
        return str(e)
    return None


# PIC-001 the studio folder; a folder name or a path
one = os.path.expanduser(r"~\OneDrive\Documents\My Games\FarmingSimulator2025")
docs = os.path.expanduser(r"~\Documents\My Games\FarmingSimulator2025")
check(tool.DOCS == (one if os.path.isdir(one) else docs) and tool.STUDIO == os.path.join(tool.DOCS, "modSettings", "FS25_ScreenshotStudio"),
      "PIC-001 the studio folder in OneDrive's Documents when it has one, else Documents")
check(tool.studio_dir(studio) == studio and tool.studio_dir("FS25_Nope") == os.path.join(tool.STUDIO, "FS25_Nope"),
      "PIC-001 an existing folder is a path, else a folder name in the studio folder")

# PIC-002 any case, sorted by name
case = os.path.join(tmp, "case")
os.makedirs(case)
for n in ("b.PNG", "a.Jpeg", "c.jpg", "_sheet.jpg", "notes.txt"):
    open(os.path.join(case, n), "wb").close()
check([os.path.basename(f) for f in tool.pictures(case)] == ["a.Jpeg", "b.PNG", "c.jpg"], "PIC-002 .jpg/.jpeg/.png any case, not _, sorted")

# PIC-005 finding a repo by name
projects = os.path.join(tmp, "projects")
for rel in ("A/FS25_Foo", "A/B/FS25_Deep", "A/B/C/FS25_Deeper", ".hidden/FS25_Hid", "backups/FS25_Bak", "X/FS25_Two", "Y/FS25_Two",
            "A/FS25_NoDesc"):
    os.makedirs(os.path.join(projects, rel))
    if not rel.endswith("NoDesc"):
        open(os.path.join(projects, rel, "modDesc.xml"), "w").write("<modDesc/>")
real_projects, tool.PROJECTS = tool.PROJECTS, projects
try:
    check(tool.find_repo("fs25_foo") == os.path.join(projects, "A", "FS25_Foo"), "PIC-005 a bare name, any case")
    check(tool.find_repo("FS25_Deep") == os.path.join(projects, "A", "B", "FS25_Deep"), "PIC-005 three levels down")
    for name, why in (("FS25_Deeper", "four levels down"), ("FS25_Hid", "hidden folders"), ("FS25_Bak", "backups"),
                      ("FS25_NoDesc", "no modDesc.xml")):
        check((exits(tool.find_repo, name) or "").startswith(f"No mod repo called {name} under"), f"PIC-005 not found: {why}")
    check("FS25_Two is ambiguous, give the full path" in (exits(tool.find_repo, "FS25_Two") or ""), "PIC-005 two of them: ambiguous")
    check(tool.find_repo("some/where") == "some/where" and tool.find_repo(repo) == repo, "PIC-005 a path stays a path")
finally:
    tool.PROJECTS = real_projects
check(tool.PROJECTS == os.path.dirname(os.path.dirname(ROOT)), "PIC-005 the projects folder is two above the repo (four above the tool)")

# PIC-010 studio: folders and their counts
real_studio, tool.STUDIO = tool.STUDIO, os.path.join(tmp, "studio_root")
try:
    code, out = run("studio")
    check(out.strip() == f"Nothing yet in {tool.STUDIO}", "PIC-010 nothing yet")
    shutil.copytree(studio, os.path.join(tool.STUDIO, "FS25_Fake"))
    for d in ("probe", "autorun"):
        os.makedirs(os.path.join(tool.STUDIO, d))
        Image.new("RGB", (32, 18)).save(os.path.join(tool.STUDIO, d, "x.png"))
    code, out = run("studio")
    check(out.splitlines() == ["   7  FS25_Fake"], f"PIC-010 each folder with its count, not probe or autorun ({out!r})")
    code, out = run("studio", "FS25_Fake")
    lines = [l for l in out.splitlines() if not l.startswith("? _shots_broken.xml")]
    check(len(lines) == 7 and lines[0].startswith("  1  1920x1080  burst_20261112_120200_01.png  [burst]")
          and lines[-1].startswith("  7  3840x1080  wide_steam.jpg"), f"PIC-010 a folder's pictures, numbered, size and label ({lines[0]!r})")
finally:
    tool.STUDIO = real_studio

# PIC-011 the contact sheet
code, out = run("sheet", studio)
sheet_path = os.path.join(studio, "_sheet.jpg")
with Image.open(sheet_path) as im:
    im.load(); sh = im.convert("RGB")
check(out.strip().splitlines()[-1] == sheet_path and sh.size == (4 * 480, 2 * (270 + 26)), f"PIC-011 4 columns of 480x270 under a 26 px label ({sh.size})")
bg = sh.getpixel((1919, 591))
check(all(abs(a - b) < 12 for a, b in zip(bg, (20, 51, 38))), f"PIC-011 dark green background ({bg})")
gold = [px for px in (sh.getpixel((x, y)) for x in range(0, 300) for y in range(2, 24)) if px[0] > 180 and 150 < px[1] < 230 and px[2] < 170]
check(len(gold) > 20, f"PIC-011 the label in gold ({len(gold)})")
with Image.open(sorted(tool.pictures(studio))[0]) as first:
    want = first.convert("RGB").resize((480, 270)).getpixel((240, 200))
got = sh.getpixel((240, 26 + 200))
check(all(abs(a - b) < 40 for a, b in zip(got, want)), f"PIC-011 thumbnail 1 under its label ({got}, {want})")
os.remove(sheet_path)
empty = os.path.join(tmp, "empty"); os.makedirs(empty)
code, out = run("sheet", empty)
check(out.strip() == "No pictures", "PIC-011 an empty folder")

# PIC-012 new: Steam and the game's screenshots, since a day, oldest first
steam = os.path.join(tmp, "steam"); os.makedirs(steam)
gdocs = os.path.join(tmp, "gdocs"); os.makedirs(os.path.join(gdocs, "screenshots"))
Image.new("RGB", (64, 36)).save(os.path.join(steam, "s1.jpg")); Image.new("RGB", (80, 45)).save(os.path.join(gdocs, "screenshots", "g1.png"))
Image.new("RGB", (64, 36)).save(os.path.join(steam, "old.jpg"))
import datetime
t1 = datetime.datetime(2026, 11, 20, 10, 0).timestamp(); t2 = datetime.datetime(2026, 11, 21, 9, 30).timestamp()
os.utime(os.path.join(gdocs, "screenshots", "g1.png"), (t1, t1)); os.utime(os.path.join(steam, "s1.jpg"), (t2, t2))
t0 = datetime.datetime(2026, 10, 1).timestamp(); os.utime(os.path.join(steam, "old.jpg"), (t0, t0))
real = (tool.STEAM, tool.DOCS)
tool.STEAM, tool.DOCS = os.path.join(steam, "*.jpg"), gdocs
try:
    code, out = run("new", "--since", "2026-11-01")
finally:
    tool.STEAM, tool.DOCS = real
check(out.splitlines() == [f"2026-11-20 10:00  80x45  {os.path.join(gdocs, 'screenshots', 'g1.png')}",
                           f"2026-11-21 09:30  64x36  {os.path.join(steam, 's1.jpg')}"], f"PIC-012 since that day, oldest first ({out!r})")

# PIC-020 a number that isn't there; add takes any files
r2 = make_repo("FS25_Pick")
check(exits(tool.main, ["pick", r2, studio, "8"]) == f"No picture 8 in {studio} (1-7)", "PIC-020 a number that isn't there stops")
code, out = run("add", r2, os.path.join(studio, "clean_20261112_120000_01.png"))
check(os.path.isfile(os.path.join(r2, "screenshots", "1.jpg")) and os.path.isfile(os.path.join(r2, "modhub", "screenshots", "1.jpg")),
      "PIC-020 add takes any picture file")

# PIC-021 the crop: --align left/right on a wide one; a tall one loses top and bottom evenly
wide = os.path.join(tmp, "lr.png")
w_im = Image.new("RGB", (3840, 1080), (0, 0, 255)); ImageDraw.Draw(w_im).rectangle((0, 0, 1919, 1079), fill=(255, 0, 0)); w_im.save(wide)
tall = os.path.join(tmp, "tall.png")
t_im = Image.new("RGB", (2000, 2000), (0, 200, 0)); d_ = ImageDraw.Draw(t_im)
d_.rectangle((0, 0, 1999, 436), fill=(255, 255, 0)); d_.rectangle((0, 1563, 1999, 1999), fill=(255, 0, 255)); t_im.save(tall)
r3 = make_repo("FS25_Crop")
run("add", r3, wide, "--align", "left", "--no-modhub")
run("add", r3, wide, "--align", "right", "--no-modhub")
run("add", r3, tall, "--no-modhub")
pix = []
for n in (1, 2, 3):
    with Image.open(os.path.join(r3, "screenshots", f"{n}.jpg")) as im:
        im = im.convert("RGB"); pix.append((im.getpixel((960, 540)), im.getpixel((960, 3)), im.getpixel((960, 1076))))
check(pix[0][0][0] > 200 and pix[0][0][2] < 60 and pix[1][0][2] > 200 and pix[1][0][0] < 60,
      f"PIC-021 --align left keeps the left, right the right ({pix[0][0]}, {pix[1][0]})")
check(all(abs(c - e) < 40 for px in pix[2] for c, e in zip(px, (0, 200, 0))), f"PIC-021 a tall one loses top and bottom evenly ({pix[2]})")

# PIC-022 PIC-023 the JPEG quality of each copy, and each set's own next number
saved = []
real_save = tool.Image.Image.save
def spy(self, fp, *a, **kw):
    saved.append((os.path.relpath(str(fp), tmp).replace(os.sep, "/"), kw.get("quality"), self.size))
    return real_save(self, fp, *a, **kw)
tool.Image.Image.save = spy
try:
    code, out = run("add", r3, os.path.join(studio, "clean_20261112_120000_01.png"))
finally:
    tool.Image.Image.save = real_save
line = [l for l in out.splitlines() if l.startswith(os.path.join(r3, "screenshots", "4.jpg"))]
check(len(line) == 1 and line[0].endswith("from clean_20261112_120000_01.png  + modhub/screenshots/1.jpg")
      and "ModHub set, modhub/screenshots/:" in out, f"PIC-024 a line per picture, then check ({line})")
check(saved == [("repos/FS25_Crop/screenshots/4.jpg", 90, (1920, 1080)), ("repos/FS25_Crop/modhub/screenshots/1.jpg", 92, (1600, 900))],
      f"PIC-022 PIC-023 README copy quality 90 (next number 4), ModHub copy quality 92 (its own next number 1) ({saved})")

# PIC-025 modhub: errors
r4 = make_repo("FS25_Hub")
run("add", r4, os.path.join(studio, "clean_20261112_120000_01.png"))
check(exits(tool.main, ["modhub", r4, "5"]) == f"No picture 5 in {os.path.join(r4, 'screenshots')}", "PIC-025 a number that isn't there")
run("caption", r4, "1", "Title")
os.remove(os.path.join(r4, "screenshots", "originals", "1.jpg"))
check(exits(tool.main, ["modhub", r4, "1"]) == "1.jpg has a caption but no original in screenshots/originals/: pick it again",
      "PIC-025 a captioned picture without its original")

# PIC-030 PIC-033 --at top, --site, a caption needs words, captions.json goes when empty
r5 = make_repo("FS25_Cap")
run("add", r5, os.path.join(studio, "clean_20261112_120000_01.png"))
p1 = os.path.join(r5, "screenshots", "1.jpg")
with open(p1, "rb") as f:
    orig_bytes = f.read()
run("caption", r5, "1", "Top title", "--at", "top")
with Image.open(p1) as im:
    im = im.convert("RGB"); top_px, bottom_px = im.getpixel((960, 2)), im.getpixel((960, 1077))
with Image.open(os.path.join(r5, "screenshots", "originals", "1.jpg")) as im:
    im = im.convert("RGB"); o_top, o_bottom = im.getpixel((960, 2)), im.getpixel((960, 1077))
check(sum(abs(a - b) for a, b in zip(top_px, o_top)) > 60 and sum(abs(a - b) for a, b in zip(bottom_px, o_bottom)) < 30,
      f"PIC-030 --at top: the band at the top, the bottom as it was ({top_px} {o_top})")
def gold_rows(path):
    with Image.open(path) as im:
        im = im.convert("RGB")
        return [y for y in range(im.size[1]) if all(abs(a - b) < 30 for a, b in zip(im.getpixel((5, y)), (233, 199, 122)))]
top_gold = gold_rows(p1)
run("caption", r5, "1", "Short", "One line.")
short_gold = gold_rows(p1)
run("caption", r5, "1", "Long", "word " * 120)
long_gold = gold_rows(p1)
check(top_gold and max(top_gold) < 400 and short_gold and min(short_gold) > 700 and long_gold and min(long_gold) <= min(short_gold) - 40,
      f"PIC-030 a gold line on the band's inner edge (top: at its bottom, bottom: at its top); long text wraps into a taller band "
      f"({top_gold[:1]}, {short_gold[:1]}, {long_gold[:1]})")
run("caption", r5, "1", "Top title", "--at", "top")
check(json.load(open(os.path.join(r5, "screenshots", "captions.json")))["1.jpg"] == {"title": "Top title", "text": None, "at": "top"},
      "PIC-032 captions.json: title, text, position")
code, out = run("caption", r5, "1", "--clear")
check(not os.path.exists(os.path.join(r5, "screenshots", "captions.json")) and open(p1, "rb").read() == orig_bytes,
      "PIC-033 --clear: the original back, captions.json gone when empty")
code, out = run("caption", r5, "1", "Site only", "--site")
site = os.path.join(r5, "screenshots", "site", "1.jpg")
with Image.open(site) as im:
    site_meta = tool.from_comment(im)
check(os.path.isfile(site) and open(p1, "rb").read() == orig_bytes and not os.path.exists(os.path.join(r5, "screenshots", "captions.json"))
      and "caption" not in (site_meta or {}), "PIC-033 --site: a captioned copy in site/, the picture and captions.json as they were")
check(exits(tool.main, ["caption", r5, "1"]) == "A caption needs a title or a text", "PIC-033 neither title nor text stops")

# PIC-040 PIC-041 PIC-042 PIC-043 check: the OK line, fewer than 3, HUD first, unnumbered, burst late, washed out, README size
r6 = make_repo("FS25_Check")
hub6 = os.path.join(r6, "modhub", "screenshots"); os.makedirs(hub6)
shots6 = os.path.join(r6, "screenshots"); os.makedirs(shots6)
def hubpic(n, seed, meta, size=(1600, 900), **kw):
    path = os.path.join(tmp, f"src_{n}_{seed}.png"); scene(path, seed, size=size, **kw)
    with Image.open(path) as im:
        im.convert("RGB").save(os.path.join(hub6, f"{n}.jpg"), comment=tool.to_comment(meta, tool.MODHUB_TAG))
hubpic(1, 21, {"kind": "clean", "hud": "true"})
hubpic(2, 22, {"kind": "orbit"})
code, out = run("check", r6)
check(code == 1 and "! 1.jpg is a clean shot with HUD/menu; the first one must be without UI" in out
      and "! 2 screenshot(s), ModHub wants at least 3" in out, "PIC-040 picture 1 with the HUD; fewer than 3")
hubpic(1, 21, {"kind": "clean", "hud": "false"})
hubpic(3, 23, {"kind": "orbit"})
hubpic(4, 24, {"kind": "burst"})
open(os.path.join(hub6, "extra.png"), "wb").write(open(os.path.join(tmp, "src_1_21.png"), "rb").read())
washed = Image.new("RGB", (1600, 900), (70, 110, 40)); ImageDraw.Draw(washed).rectangle((300, 200, 1300, 700), fill=(255, 255, 255))
washed.save(os.path.join(hub6, "5.jpg"), quality=95)
Image.new("RGB", (1280, 720), (90, 120, 60)).save(os.path.join(shots6, "1.jpg"))
code, out = run("check", r6)
check(code == 0 and f"5 screenshot(s) in {hub6} - OK" in out, f"PIC-040 no rule broken: the OK line, exit 0 ({code})")
check("? modhub/screenshots/extra.png isn't numbered (1.jpg, 2.jpg, ...): uploaded in which order?" in out, "PIC-041 an unnumbered file")
check("? the burst shot(s) 4.jpg aren't among the first three: ModHub wants machinery at work there" in out, "PIC-041 a burst shot, but not in the first three")
check("? 5.jpg: washed out (a lot of pure white)" in out and "? 5.jpg: looks like a white background" not in out, "PIC-042 washed out")
check("? 1.jpg is 1280x720, not 1920x1080 (or 1600x900)" in out and "README / dtmmods.com set, screenshots/: 1 picture(s)" in out,
      "PIC-043 the README set listed, a wrong size flagged")
check("Check the ModHub set by eye: no UI in picture 1; nothing added; no logos, links, version numbers; no modder names "
      "(DTM, DTM Mods, dtmmods.com, PropaineX, Fennell) anywhere" in out, "PIC-043 the reminder")

# PIC-042 near duplicates: at most 6 of 64 bits apart (the hashes set by hand)
r7 = make_repo("FS25_Dup")
hub7 = os.path.join(r7, "modhub", "screenshots"); os.makedirs(hub7)
shades = {1: (10, 0, 0), 2: (20, 0, 0), 3: (30, 0, 0)}
for n_, c in shades.items():
    Image.new("RGB", (1600, 900), c).save(os.path.join(hub7, f"{n_}.jpg"), comment=tool.to_comment({"kind": "burst"}, tool.MODHUB_TAG))
fake_hash = {1: 0, 2: 0b111111, 3: 0b1111111 << 20}
real_dhash = tool.dhash
tool.dhash = lambda im: fake_hash[min(shades, key=lambda k: abs(im.convert("RGB").getpixel((5, 5))[0] - shades[k][0]))]
try:
    code, out = run("check", r7)
finally:
    tool.dhash = real_dhash
check("? 1.jpg and 2.jpg look almost the same" in out and "1.jpg and 3.jpg" not in out and "2.jpg and 3.jpg" not in out,
      "PIC-042 6 bits apart: almost the same; 7 or more: not")
check(bin(real_dhash(Image.new("RGB", (90, 80), (0, 0, 0)))).count("1") == 0, "PIC-042 the difference hash of a flat picture has no bits set")

# ---------------------------------------------------------------- the shortcuts and the VS Code tasks (docs/specs/shortcuts.md)
# cmd files only run on Windows (CI is Linux): these checks read what each shortcut runs.
def cmd(name):
    with open(os.path.join(ROOT, "tools", name), encoding="utf-8") as f:
        return f.read()


py = cmd("_py.cmd")
check('where py >nul 2>&1 && set "SS_PY=py -3" || set "SS_PY=python"' in py, "CMD-001 py -3, else python")
check('%SS_PY% "%~dp0fs25_screenshots.py" %*' in py and 'if "%~1"=="--run" goto rungame' in py
      and '%SS_PY% "%SS_DIR%fs25_run_game.py" %SS_ARGS%' in py, "CMD-001 fs25_screenshots.py with the arguments; --run: fs25_run_game.py")
suites = "test_screenshot_studio test_screenshots_tool test_run_game"
check(f"for %%t in ({suites}) do (" in py and '%SS_PY% "%~dp0..\\tests\\%%t.py" || set "SS_RC=1"' in py and "exit /b %SS_RC%" in py
      and all(os.path.isfile(os.path.join(ROOT, "tests", t + ".py")) for t in suites.split()),
      "CMD-001 --test: the three suites one after the other, exit 1 when one fails")
runs = {"studio.cmd": 'call "%~dp0_py.cmd" studio %*', "sheet.cmd": 'call "%~dp0_py.cmd" sheet "%FOLDER%" --open',
        "check.cmd": 'call "%~dp0_py.cmd" check "%REPO%"', "new.cmd": 'call "%~dp0_py.cmd" new --since %SINCE%',
        "pick.cmd": 'call "%~dp0_py.cmd" pick %1 %*', "run-game.cmd": 'call "%~dp0_py.cmd" --run run %*', "test.cmd": 'call "%~dp0_py.cmd" --test'}
for name, line in runs.items():
    what = line.split('_py.cmd" ')[1]
    check(line in cmd(name), f"CMD-002 {name} runs {what}")
sheet_, check_, pick_, run_, new_ = cmd("sheet.cmd"), cmd("check.cmd"), cmd("pick.cmd"), cmd("run-game.cmd"), cmd("new.cmd")
check(sheet_.index('_py.cmd" studio') < sheet_.index('set /p "FOLDER=Folder: "'), "CMD-003 sheet lists the folders, then asks for one")
check('set /p "REPO=Repo name or path: "' in check_, "CMD-003 check asks for the repo")
order = ['_py.cmd" studio', 'set /p "FOLDER=Folder: "', 'sheet "%FOLDER%" --open', 'set /p "NUMS=Numbers', 'set /p "REPO=Repo name or path [%FOLDER%]: "',
         'if not defined REPO set "REPO=%FOLDER%"', 'set /p "ALIGN=Ultrawide crop left/center/right [center]: "', 'if not defined ALIGN set "ALIGN=center"',
         'pick "%REPO%" "%FOLDER%" %NUMS% --align %ALIGN%']
check(all(o in pick_ for o in order) and [pick_.index(o) for o in order] == sorted(pick_.index(o) for o in order),
      "CMD-003 pick asks for the folder, the numbers (with the sheet), the repo (the folder's name) and the crop (center)")
order = ['--run saves', '--run plans', 'set /p "SAVE=Savegame number: "', 'set /p "PLAN=Plan [smoke]: "', 'if not defined PLAN set "PLAN=smoke"',
         'set /p "TARGET=', '--run run %SAVE% --plan %PLAN% %SS_TARGET% --sheet']
check(all(o in run_ for o in order) and [run_.index(o) for o in order] == sorted(run_.index(o) for o in order),
      "CMD-003 run-game lists saves and plans, asks for the save, the plan (smoke) and the target, adds --sheet")
check("(Get-Date).AddDays(-7).ToString('yyyy-MM-dd')" in new_ and 'if not defined SINCE' in new_, "CMD-003 new: the last 7 days by default")
check('set "RC=%ERRORLEVEL%"' in check_ and "exit /b %RC%" in check_ and "exit /b %RC%" in cmd("test.cmd")
      and pick_.rstrip().endswith("exit /b %ERRORLEVEL%") and run_.rstrip().endswith("exit /b %ERRORLEVEL%"),
      "CMD-004 check, test, and pick and run-game with arguments exit with the tool's code")

with open(os.path.join(ROOT, ".vscode", "tasks.json"), encoding="utf-8") as f:
    tasks_text = "\n".join(l for l in f.read().splitlines() if not l.strip().startswith("//"))
tasks = json.loads(tasks_text)["tasks"]
labels = [t["label"] for t in tasks]
want = ["Screenshots: what's been taken", "Screenshots: list one folder", "Screenshots: contact sheet", "Screenshots: pick into repo",
        "Screenshots: check repo", "Screenshots: newest game/Steam shots", "Game: list savegames", "Game: run a plan in a savegame",
        "Tests: ScreenshotStudio.lua (offline)", "Tests: fs25_screenshots.py", "Tests: fs25_run_game.py", "Tests: all"]
check(labels == want, f"CMD-010 the tasks ({labels})")
by = {t["label"]: t for t in tasks}
check([by[l]["args"][-1] for l in want[8:11]] == ["tests/test_screenshot_studio.py", "tests/test_screenshots_tool.py", "tests/test_run_game.py"]
      and by["Tests: all"]["dependsOn"] == want[8:11] and by["Tests: all"]["dependsOrder"] == "sequence"
      and by["Tests: all"]["group"] == {"kind": "test", "isDefault": True}, "CMD-010 one task per suite; Tests: all runs them in sequence, the default test task")
check(by["Screenshots: contact sheet"]["args"][-3:] == ["sheet", "${input:folder}", "--open"]
      and by["Game: run a plan in a savegame"]["args"][1:4] == ["tools/fs25_run_game.py", "run", "${input:save}"],
      "CMD-010 the tasks run the same tools")

shutil.rmtree(tmp, ignore_errors=True)
print()
print('All passed' if not failures else f'{len(failures)} failed')
sys.exit(1 if failures else 0)
