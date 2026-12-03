# Moving to a better place (MOVE)
`ssMove` takes the machine (the target, else what the player sits in) with everything hitched to it to a flat, open
place, the way the game's own teleport does it, and `ssMove back` returns it exactly. `ssSpot` saves where machines
go on a map.

## ssMove
- **MOVE-001** `ssMove` moves the vehicle target, else the vehicle the player sits in, from its root vehicle with
  everything hitched to it and to those (each once). Nothing to move answers "Nothing to move: sit in it or ssTarget
  it"; a building target answers "Buildings stay where they are"; a machine already moved answers "Already moved:
  ssMove back first".
- **MOVE-002** The move unhitches every implement (the last hitched first), takes every vehicle out of physics, sets
  every part (component) to its new place, puts the vehicles back into physics and hitches every implement again on
  the same attacher joint and input joint, lowered when its joint moves down.
- **MOVE-003** Every part keeps its place relative to the machine's middle: turned by the change of heading around the
  middle, set down at the new place, each part as high above the ground there as it was above the ground before
  (plus 0.05 m), its rotation turned by the same change of heading.
- **MOVE-004** It answers "Moved <name>[ with <N> hitched] <where>", where is "to your spot" or "<D> m to an open,
  flat place", plus "; NOT hitched again: <names>" for implements that aren't on their vehicle afterwards; the log
  says the same and "ssMove back returns it".
- **MOVE-005** A moved target the player doesn't sit in: the player is walked to it as for ssEnter (TGT-052).
- **MOVE-006** A vehicle the game refuses to put in its new place is logged as "Moving <name>: <error>"; the other
  vehicles still move and everything is hitched again.

## Finding a place
- **MOVE-010** With a spot saved for this map (MOVE-030) the machine goes there, facing the saved direction.
- **MOVE-011** Otherwise the mod looks at 16 directions around the machine's middle at 40, 70, 100, 140, 190, 250 and
  320 m, nearest first, and takes the first place that fits; the machine keeps its heading.
- **MOVE-012** A place fits when the ground at its middle and at 8 directions at half and full distance (the
  machine's half diagonal plus 8 m) varies by at most 0.8 m plus 2% of that distance; when it isn't under water (the
  water surface lower than 0.2 m below the ground); and when nothing but the ground and the machine itself is in a
  box reaching that distance to every side and from 0.4 m to 5.6 m above the ground.
- **MOVE-013** With no place that fits it answers "No open, flat place within 320 m: stand somewhere nice and ssSpot"
  and nothing moves.

## ssMove back
- **MOVE-020** `ssMove back` puts every part of every vehicle back exactly where it was, hitched as before, and
  answers "Back where it was: <name>" (plus "; NOT hitched again: ..." as in MOVE-004); with nothing moved: "Nothing
  moved".
- **MOVE-021** Leaving the game with a machine moved moves it back.

## ssSpot
- **MOVE-030** `ssSpot` saves where the player stands and the direction the active camera looks as the place for this
  map (the map's id, else its title, else "map") in settings.xml (`screenshotStudio.spots.spot(i)` with `#map`, `#x`
  and `#z` with 2 decimals, `#yaw` with 4), and answers "Spot for <map> saved: ssMove puts machines here, facing the
  way you look".
- **MOVE-031** `ssSpot clear` forgets this map's spot, saves that, and answers "No spot on this map: ssMove finds an
  open, flat place by itself".
- **MOVE-032** The spots are read back when the mod loads (up to 100; one without a number for x or z is skipped, a
  missing yaw is 0).
- **MOVE-033** Without a player, `ssSpot` answers "No player" and saves nothing.
