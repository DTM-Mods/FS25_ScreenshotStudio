# What is photographed (TGT)
Sitting in a vehicle, the mod photographs that vehicle with everything attached; on foot the nearest building or
vehicle; with `ssTarget` anything by name, wherever it stands. This decides the folder, the orbit, every color and
the framed views, and `ssEnter` gets the player to it.

## The vehicle group
- **TGT-001** Sitting in a vehicle, the group is its root vehicle (what it is attached to, if anything) and every
  vehicle the root lists as its children (the game's list, or a table keyed by vehicle), each once, the root first.
- **TGT-002** Without a target, the subject of a group is the last attached vehicle from a mod (not the root); when
  there is none, the root itself. The group's name ("what") is the root's name (a target: see TGT-024).
- **TGT-003** A vehicle's name is its `getName()`, "vehicle" when it has none or it fails; a building's is its
  `getName()`, else "building".

## On foot
- **TGT-010** On foot without a target, the orbit goes around the nearest building, a base-game building counting
  50 m farther than it is (mods first); a building whose distance counted that way isn't under 150 m is left out.
- **TGT-011** On foot without a target, every color takes the nearest vehicle within 40 m that has a config file and
  isn't a pallet, where a base-game vehicle counts 50 m farther (mods first); none: an in-game notification
  "Screenshot Studio: sit in the vehicle or stand next to it" and the log "Every color: no vehicle (sit in it, or
  stand within 40 m)".
- **TGT-012** On foot without a target, a building or vehicle the game has deleted (`isDeleted`, or no root node any
  more) is passed over, for the orbit (TGT-010) and for every color (TGT-011), as ssTarget does (TGT-020).

## ssTarget and ssList
- **TGT-020** `ssTarget <text>` finds vehicles (not pallets, not deleted) and buildings whose shop name, mod name or
  XML file name (without its folder) contains the text, any case; the nearest wins. It answers "Target: <vehicle or
  building> <name> (<mod or basegame>, <D> m[, on <vehicle it hangs on>])", plus " (<N> more match; the nearest
  wins: ssList <text>)" when more match.
- **TGT-021** When nothing matches, ssTarget answers "Nothing called '<text>'. ssList shows the names near you.", logs
  the 8 nearest names with their mod and distance, and keeps the target it had.
- **TGT-022** `ssTarget` alone drops the target and answers "Target: what you sit in, or the nearest
  building/vehicle".
- **TGT-023** A target that was sold or deleted is dropped the next time it's needed; the log says "Target <name> is
  gone (sold or deleted): back to what you sit in or stand next to".
- **TGT-024** A vehicle target is photographed wherever the player is: its group is the target with what it is
  attached to, its subject and its name ("what") the target itself, and the orbit, every color, the folder and the shot lists follow it.
- **TGT-025** A building target is orbited (see FRAME-040); every color refuses it (the log says "Every color: the
  target <name> is a building, it has no colors", ssColors answers "Not possible (see log)").
- **TGT-026** `ssList` logs everything within 150 m, nearest first; `ssList <text>` everything on the map whose name
  matches as for ssTarget. A line is "<D> m  <vehicle or building, padded to 8> <name> (<mod>)[  on <vehicle>]", at most 40
  lines. It answers "<N> found; ssTarget <part of a name> picks one" (with " (first 40 listed)" past 40), or
  "Nothing called '<text>'" / "Nothing within 150 m".

## The folder and the name
- **TGT-030** The folder of a clean shot or burst is ssFolder's (see CON-020); else the mod of the group's subject
  ("basegame" for the base game); else the mod of a building target; else `misc`.
- **TGT-031** The shot list's what is the group's name, else the building target's name.

## Views of a target
- **TGT-040** With a target you don't sit in (neither in it nor in the vehicle it hangs on), clean shots and bursts
  use the studio camera: a vehicle target framed from ssView's angle with obstacles avoided (see FRAME-010); a
  building target framed by its test areas (see FRAME-040), or without them from 35 degrees off its front, 10 degrees
  up, at 2.4 times its radius but at least 7 m.
- **TGT-041** Sitting in the target or the vehicle it hangs on, the player's own view is used.

## ssEnter
- **TGT-050** `ssEnter <name>` gets into the nearest vehicle you can enter whose name contains the name (any case);
  `ssEnter` alone into the nearest one. It answers "Getting into <name> (<D> m)"; with none: "No vehicle[ called
  <name>]".
- **TGT-051** `ssEnter` alone with a vehicle target gets into the target or the vehicle it hangs on, when that can be
  entered.
- **TGT-052** `ssEnter` alone with a target that has no seat (an implement on its own, a building) gets the player
  out of any vehicle and puts them on foot 60 m from the target, in the direction of ssView's angle off its front,
  0.2 m above the ground; it answers "Walking to <name>: on foot 60 m from it (it has no seat), so its detail loads".
- **TGT-053** 2 seconds after ssEnter got in, the engine is started if it is off, and the vehicle's first outside
  camera is switched to.
- **TGT-054** Already sitting in the vehicle, ssEnter doesn't ask the game to enter it again; without a player it
  answers "No player".
- **TGT-055** When the game refuses to let the player in, ssEnter answers "Getting in failed: <error>". Walking to a
  target answers "Can't get to the target" without a player or without anything to frame, and "Getting to the target
  failed: <error>" when the game refuses the move (or has no way to move the player: "no teleportTo").
