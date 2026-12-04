# DTM Screenshot Studio: patch notes

The release page of a version takes its text from the section of that version here.

## 0.2.2.9

- Fixed: the light message showed an hour like 16.999 (`ssLight golden 16.999`) as 16:60; it now rounds to the minute: 17:00.
- Fixed: a burst with half a second between shots (`ssBurst 20 0.5`) said "one every 0 s"; the seconds now show to a tenth (0.5 s, 1.4 s).
- Fixed: leaving the game while `ssMenu` was still opening a page logged in the main menu that the page didn't open; leaving now forgets it.
- Picture tool: `add` of a picture Screenshot Studio didn't list no longer prints `[?]` after it.
- Game runner: its usage text (`--help`) lists every plan (building and menus too) and the `close` command.
- README: the numbers for a building's flat test area (0.45 times its longer side, 4 to 18 m), the flatness of a place for `ssMove` (0.8 m plus 2% of the distance looked at) and the START presses (at most 8) are now stated as the mod does them.

## 0.2.2.8

- Fixed: saving the game while a light preset is on (Right Ctrl + 4, `ssLight`) saved the preset's hour; the savegame now gets the game's own time, and the preset stays on after the save.
- Fixed: on foot, the orbit and every color could pick a building or vehicle that had just been sold or deleted.
- Fixed: in every color, a hitched vehicle with no matching color for a picture was missing from it; it now stays in the picture in its own color.

## 0.2.2.7

- **Step window:** while the game runner takes pictures, a small window beside the game shows how far the run is (progress bar, the folder being shot, time left) and what's going on: HANDS OFF, GET READY, YOUR TURN, PAUSED. It never takes the focus and is never in the pictures (`--no-window`: without it).
- **No restart between runs:** `--stay` leaves the game open; the next run of the same save hands its steps to the open game (the mod picks up a new `autorun.xml` within 2 seconds), and `close` ends the game and puts the savegame back.
- **Steps by hand:** a note after ` # ` in a step is shown and said out loud when it's your turn. The new autorun step **`waitgo [<max seconds>]`** waits until you say "next" (or "go", "done") or press **Right Shift + 9**; "pause" / Right Shift + 8 shows you're away. For pictures that need you: a drop-down to open, a job to start.

## 0.2.2.6

- **Game runner:** `--resolution 1600x900` sets the game's resolution for the run, so menu shots come out that size (through DTM-Mods' `fs25_borderless.ps1 -Resolution` when it's there); `ssKeys` knows the number pad (`num0` ... `num9`, e.g. `lalt+num0` for AutoDrive's window) and a middle click (`mclick@x,y`).
- **Picking 1600x900 shots:** `pick` takes shots from a 1600x900 run and keeps the README copy at 1600x900 instead of enlarging it (before, anything under 1080p was skipped).

## 0.2.2.5

- **ModHub screenshots follow GIANTS' FS25 rules:** `pick` (and `add`) now put every picture into the repo twice: `modhub/screenshots/<n>.jpg` at **1600x900**, unedited, for the ModHub upload, and `screenshots/<n>.jpg` at 1920x1080 for the README and dtmmods.com. `--no-modhub` leaves a picture out of the ModHub set (e.g. one with a modder's name on it).
- **`modhub <repo> <n> ...`** makes the ModHub set again from the README pictures with these numbers, in this order, without their captions.
- **`check`** tests the ModHub set: at least 3, 1600x900, no caption, picture 1 without UI, a burst ("in action") shot among the first three, and reminds you to look for modder names (DTM, DTM Mods, dtmmods.com, PropaineX, Fennell) in the pictures.
- **Captions** are for the README and dtmmods.com pictures only, and no ModHub rule applies to them any more; the ModHub set is never touched.

## 0.2.2.4

- With ModMux installed, **ssQuiet** (hide other mods' drawing during shots) and **ssClear** (framed views move around
  things in the way) are also switches on ModMux's LIVE tab, and ModMux remembers them between loads.

## 0.2.2.3

- The author now shows as **DTM Mods, Fennell** in the mod list.

## 0.2.2.2

- **Clicking in menus:** `ssClick` presses a button on the open dialog or screen by its text or id, for example a page's own tabs (Player Trading+'s Incoming, Outgoing, Standing orders). Only buttons that show; a disabled one isn't pressed.
- **Tabs:** `ssTab` switches a tab of the open page (Settings > Controls) or another page of the open screen.
- **Typing:** `ssType qty 20000` writes into the field whose id has the first word in it.
- **Wider views:** `ssView 35 50 3` takes the framed shots from three times as far, with more of the surroundings in the picture.
- **Cleaner menu shots:** other mods' own drawing (AutoDrive lines and the like) stays hidden in UI shots, while the menus still draw.
- **Pages that don't open:** the log says why (the page's own enabled check, the page the menu is on, which pages are off).
- **Runner:** `--without-mod FS25_OldMod` switches a mod off in the save for that run only, for one that clashes with the mod being photographed. The mod list is put back afterwards.
- **Picking:** pictures are numbered 1.jpg, 2.jpg and so on; `renumber` turns an older set into plain numbers.

## 0.2.1.6

- **Menu shots:** `ssMenu` opens a screen, dialog or in-game menu page by name, mods' pages too (`ssMenu` alone lists them all), checks that the page really shows, and closes it again. `ssType tractor` writes text straight into the screen's search field: the shop with Searchables shows its results without any typing.
- **Runner:** the `menus` plan with `--menu` and `--folder` takes a UI shot of each menu; autorun steps go on while a menu pauses the game; a UI shot of a page that didn't open is skipped.
- **Typing keys** (`ssKeys`) holds each key longer and waits after a chord like Ctrl+F.

## 0.2.1.3

- The release now has two zips: `FS25_ScreenshotStudio.zip` (the mod, into the mods folder) and `ScreenshotStudio_Tools.zip` (the game runner, contact sheets, picking, captions, checks and their shortcuts; unzip it anywhere, needs Python 3 with Pillow).
- The mod itself is unchanged from 0.2.1.2 apart from its version number.

## 0.2.1.2

First release. A tool for modders: the game takes the screenshots of a mod for the GIANTS ModHub and dtmmods.com.

- **Shots:** clean shot, orbit (12 framed views), UI shot, burst while working, every shop color (with the hitched header or trailer recolored too), four light presets.
- **Framing:** the camera frames the whole machine from its size, work areas and parts; buildings by their placement area. Walls, poles, cars and tree crowns in the way are avoided.
- **Targets:** `ssTarget` picks any vehicle, implement or building by name; `ssMove` takes a machine with what is hitched to it to an open place and back.
- **Clean pictures:** other mods' drawing (Courseplay, AutoDrive) and the game's hints are hidden during shots.
- **Menus:** `ssMenu` opens screens and in-game menu pages (mods' pages too) for UI shots.
- **Tools (ScreenshotStudio_Tools.zip):** a runner that starts the game with a save, takes a whole plan of pictures by itself and quits; contact sheets, picking into the repo, captions within the ModHub rules, and checks of the ModHub screenshot rules.
