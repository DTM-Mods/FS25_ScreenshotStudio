# The picture tool (PIC)
`tools/fs25_screenshots.py` takes the pictures from Screenshot Studio's folders into a mod repo: a ModHub set
(`modhub/screenshots/`, 1600x900, unedited) and a README and dtmmods.com set (`screenshots/`, 1920x1080, captions
allowed), and checks the ModHub set against GIANTS' rules.

## Folders and pictures
- **PIC-001** The studio folder is `modSettings/FS25_ScreenshotStudio` in the game's documents folder (OneDrive's
  Documents when that has one, else Documents); a folder argument that exists is taken as a path, else as a folder
  name in there.
- **PIC-002** A folder's pictures are its `.jpg`, `.jpeg` and `.png` files (any case) whose names don't start with
  `_`, sorted by name and numbered from 1 in that order.
- **PIC-003** What each picture is comes from the folder's `_shots_*.xml` lists (SHOT-021); a list that can't be read
  is skipped with "? <file> can't be read, skipped".
- **PIC-004** A picture's label is "<kind>[ <color>]", then ", HUD" when it has the HUD, then ", <light>" unless the
  light is the game's ("orbit, golden", "ui, HUD", "color Red, midday").
- **PIC-006** A picture with nothing known about it (no kind, color, HUD or light, as with `add` of a file Screenshot
  Studio didn't list) has no label: pick and add print no `[?]` for it.
- **PIC-005** A repo argument that is an existing folder or has a slash in it is a path; else the folder of that name
  (any case) with a modDesc.xml is looked for up to three levels under the projects folder (four levels above the
  tool), skipping hidden folders, `old_mods`, `backups`, `node_modules` and `__pycache__`; none or more than one stops
  with a message.

## Looking around
- **PIC-010** `studio` lists each folder of the studio folder (not probe, not autorun) with its number of pictures, or
  "Nothing yet in <folder>"; `studio <folder>` lists its pictures numbered, with their size and label.
- **PIC-011** `sheet <folder>` makes `_sheet.jpg` in that folder: 4 columns of 480x270 thumbnails (cropped to 16:9),
  each with "<number>  <label or file name>" in gold above it on dark green, and prints its path; `--open` opens it;
  an empty folder says "No pictures".
- **PIC-012** `new [--since YYYY-MM-DD]` lists the Steam screenshots of the game and the game's own screenshots
  folder changed since that day, oldest first, as "<date> <time>  <W>x<H>  <path>".

## Into the repo
- **PIC-020** `pick <repo> <folder> <n> ...` takes the folder's pictures with these numbers (as on the sheet), in this
  order; a number that isn't there stops with "No picture <n> in <folder> (1-<count>)". `add <repo> <image> ...` takes
  any picture files.
- **PIC-021** Each picture is cropped to 16:9: a wider one loses its sides (the middle, or the left or right with
  `--align`), a taller one loses top and bottom evenly. One under 900 pixels high after that is skipped with "! ...
  skipped".
- **PIC-022** The README copy is `screenshots/<n>.jpg` (the next free number): 1920x1080, or 1600x900 when the
  cropped picture is under 1080 high (never enlarged), JPEG quality 90; its comment is "DTM Screenshot Studio;
  kind=...; hud=...; light=...; color=...; from=<source file>" with what is known.
- **PIC-023** The ModHub copy is `modhub/screenshots/<m>.jpg` (the next free number there): 1600x900, JPEG quality 92,
  its comment starting with "shot;" (no modder name in it) and never a caption mark. `--no-modhub` writes only the
  README copy.
- **PIC-024** pick and add print a line per picture and then run check; pick exits 0 even when check finds problems.
- **PIC-025** `modhub <repo> <n> ...` makes the ModHub set again from the README pictures with these numbers, in this
  order: the old set goes, a captioned picture comes from its original (`screenshots/originals/`); a captioned
  picture without an original, or a number that isn't there, stops with a message. Then it runs check.
- **PIC-026** `renumber <repo>` renames `01.jpg`, `02.jpg`, ... to `1.jpg`, `2.jpg`, ... in `screenshots/`, its
  `originals/` and `site/`, and `modhub/screenshots/`, and the names in `captions.json`, and prints how many it
  renamed. Numbered pictures sort by number (2 before 10).

## Captions
- **PIC-030** `caption <repo> <n> "<title>" ["<text>"]` draws a dark band across the bottom (`--at top`: the top) of
  `screenshots/<n>.jpg` with a gold line on its inner edge, the title in bold and the text below it, both wrapped;
  the rest of the picture stays as it was.
- **PIC-031** The untouched picture is kept in `screenshots/originals/<n>.jpg` the first time, and every caption is
  drawn on that original, never on an old caption.
- **PIC-032** The captioned picture keeps what it is in its comment and adds `caption=yes`; `screenshots/captions.json`
  lists each caption's title, text and position.
- **PIC-033** `--clear` puts the original back byte for byte and takes it out of captions.json (the file goes when it
  is empty). `--site` writes a captioned copy to `screenshots/site/<n>.jpg` and leaves `screenshots/<n>.jpg` and
  captions.json as they are. Neither a title nor a text stops with "A caption needs a title or a text".
- **PIC-034** Captions never touch `modhub/screenshots/`.

## check
- **PIC-040** `check <repo>` exits 1 and marks with "! " a broken ModHub rule: no ModHub set, fewer than 3 pictures, a
  picture that isn't 1600x900, one with a caption, and a first picture that is a UI shot or has the HUD. With none it
  prints "<N> screenshot(s) in <folder> - OK" and exits 0.
- **PIC-041** It warns with "? ": a first picture not from Screenshot Studio ("check by eye that it has no UI"), no
  burst shot among the first three (or none at all), and files in the ModHub set that aren't numbered; it lists the
  burst shots as "in action".
- **PIC-042** It warns per picture, from the pixels: a white background (more than half of the pixels along the left,
  right and bottom edges have every channel above 235), very dark (mean brightness under 40), washed out (more than
  20% of the pixels at 250 or more); and two pictures that look almost the same (their difference hashes differ in
  at most 6 of 64 bits).
- **PIC-043** It lists the README set, warning about a size other than 1920x1080 or 1600x900, and its captions, and
  ends with a reminder to check by eye for UI in picture 1, anything added, and the modder names DTM, DTM Mods,
  dtmmods.com, PropaineX and Fennell.
