# Every color (COLOR)
Right Ctrl + 6 and `ssColors` take the same framed view once in each shop color of the vehicle. For each color a
copy of the vehicle is loaded the way the shop does it, in the vehicle's place, while the vehicle itself is hidden;
the copy is deleted after its picture and the vehicle itself never changes.

## Which option
- **COLOR-001** `ssColors <option>` goes through that configuration option when the vehicle's shop entry has it (any
  number of choices); otherwise the log says "Every color: <name> has no color option called <option>. Its options:
  <option> (<choices>), ..." listing the options with more than one choice, sorted.
- **COLOR-002** Without a name, the candidates are baseColor, baseMaterial, designColor, designMaterial, rimColor and
  wrappingColor, in that order, each with more than one selectable choice. The one whose title says body, paint,
  karosserie or lackierung wins; else the first whose title names none of hub, rim, wheel, tire, `tyre`, felge,
  nabe, seat, sitz, interior, innen, leather, leder, light, beacon, glass; else the first candidate.
- **COLOR-003** An option's title is `vehicle.<option>Configurations#title` in the vehicle's XML; an `$l10n_` title
  also counts with its translation (in the vehicle's mod); compared in lower case, read once per file and option.
- **COLOR-004** Without a candidate, any other option, by name in alphabetical order, that the game calls a color
  option (by name containing "color" when the game can't tell) with more than one selectable choice; then the option
  "design" with more than one; else none.
- **COLOR-005** With no option, or no shop entry, nothing starts: no option logs as in COLOR-001 (without "called")
  and notifies "Screenshot Studio: no color options on <name>"; no shop entry logs "Every color: <name> has no shop
  entry"; ssColors answers "Not possible (see log)".
- **COLOR-006** The log says "Every color of <name>: <N> x <option>", the option's title in quotes when it has one,
  ", with <hitched name> (<option>), ..." for what comes along, and "(other options: ...; ssColors <option> picks
  one)"; ssColors answers "Going through the colors".

## The pictures
- **COLOR-010** One picture per selectable choice of the option, in the shop's order, at most 60.
- **COLOR-011** A picture's color is the choice's name, else "<option> <n>"; its file tag is that color with spaces
  and odd characters as `_`, at most 32 characters (`color_<time>_01_Red.png`).
- **COLOR-012** All pictures come from the same framed view of the vehicle with what it is hitched to, from ssView's
  angle, with the studio camera (the player's camera can't move it).
- **COLOR-013** The folder is ssFolder's, else the vehicle's mod; the shot list's mod is the vehicle's mod, its what
  the vehicle's name, and each picture's color is listed (SHOT-021).

## The copies
- **COLOR-020** Each copy is loaded with the vehicle's shop entry and its configurations, the option set to the
  choice, at the vehicle's position and rotation, ignoring the shop offset, without physics, never saved, owned by the
  vehicle's farm.
- **COLOR-021** A copy with as many components as the vehicle is placed part by part where the vehicle's parts are;
  else by its root.
- **COLOR-022** The picture is taken 2 s after every copy of that color is there.
- **COLOR-023** A copy of the vehicle that fails to load is logged ("Color <color>: the copy of <name> didn't load
  ...", or "... loading <name> failed: ..." when the call itself fails) and its color is skipped; the batch goes on.
- **COLOR-024** A color whose copies haven't all come after 30 s is skipped; the log says "Color <color>: the copy
  didn't load in 30 s, skipped".
- **COLOR-025** Each color's copies are deleted before the next color and at the end; a copy that comes after its
  color was skipped or the batch stopped is deleted at once.
- **COLOR-026** A copy the game refuses to place is logged as "Placing the copy: <error>" and still photographed; one
  it refuses to delete is logged as "Deleting the copy: <error>"; the batch goes on.

## What is hitched
- **COLOR-030** Every vehicle hitched with the photographed one that has a shop entry with a color option comes along:
  the same option when it has more than one choice, else its own pick (COLOR-002, COLOR-004). For each color it gets
  a copy too, in the choice with the same name (any case), else the one at the same place in its list; with neither,
  a copy in the choice it has now (see COLOR-033).
- **COLOR-031** The vehicle and everything that comes along are hidden (each visible component) while the batch runs
  and shown again when it ends or is stopped.
- **COLOR-032** A hitched vehicle's copy that fails to load doesn't skip the color.
- **COLOR-033** A hitched vehicle without a choice of that name or at that place in its list still gets a copy for
  that color, loaded with the configurations it has now (its color unchanged), so the picture never misses the
  hidden original.
