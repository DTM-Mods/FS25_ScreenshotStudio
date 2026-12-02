# Framing (FRAME)
The mod places its own camera so the whole machine is in the picture: every vehicle's size box and the points it
really reaches, seen from a chosen angle, with walls, poles, cars and tree crowns in the way avoided. The orbit and
buildings use the same framing.

## Boxes and points
- **FRAME-001** A vehicle's box is the 8 corners of its size (width, length, height; 3, 4 and 3 m when missing,
  shifted by its width, length and height offsets) around its root node.
- **FRAME-002** A vehicle's reach points are its work areas' start, width and height nodes and its components'
  nodes, each at its height and up to 3 m (or the vehicle's height when lower) above; the work areas count only
  while the vehicle is unfolded (a vehicle that can't tell counts as unfolded).
- **FRAME-003** A group is framed by the boxes and reach points of all its vehicles.

## The framed view
- **FRAME-010** A framed view aims at the middle of all the points and stands back, from the given angle around the
  vertical and elevation, until every point is inside the picture, the outermost at 85% of the way from the middle
  to the edge (16:9, a 40 degree vertical field of view), but at least 4 m away; it is never lower than 1.2 m above
  the ground.
- **FRAME-011** The default framed view is 35 degrees off the front and 12 degrees up. `ssView <angle> [<up>]
  [<times>]` sets the angle, the elevation (kept when not given) and how many times as far the camera stands; `ssView`
  alone goes back to the defaults. It answers "View for colors and auto shots: <A> degrees off the front, <E> degrees
  up", plus ", <F> times as far (more around it)".

## Something in the way
- **FRAME-020** Before a framed view is used, rays go from the camera to 27 points of the box around everything
  framed (corners, edge middles, face middles, the middle; the lowest ones raised by 20% of its height, at most
  0.5 m), each stopping 0.8 m before it enters that box. A hit counts as in the way unless it is the ground or one of
  the photographed vehicles (or their root or attached vehicles).
- **FRAME-021** The rays look for default, tree, dynamic object, vehicle, building and static object collisions, not
  the terrain.
- **FRAME-022** Tree crowns have no collision: along the line from the camera to the middle, from 1 m out and then
  every 4.5 m up to 4.5 m before the box, the mod looks for a tree trunk within 4.5 m; one found is in the way as
  "trees (<D> m from the camera)".
- **FRAME-023** What is in the way is named: a vehicle or building by its name, anything else as "something
  ('<node name>', <D> m from the camera)".
- **FRAME-024** When the view is blocked, other angles are tried in turn: the view angle times 1, -1, 1.6, -1.6,
  0.45, -0.45, 2.6, -2.6, 4.1 and -4.1; the first clear one is used and the log says "View of <name>: <what> in the
  way at <A> degrees, taken from <B>". When all are blocked the first view is used and the log says "View of <name>:
  <what> in the way from every side; taken anyway".
- **FRAME-025** An angle set with ssView is kept even when blocked; the log says "... in the way (ssView fixed the
  angle); taken anyway".
- **FRAME-026** `ssClear off` stops looking for obstacles, `ssClear on` starts again, `ssClear` alone switches; it
  answers "Looking for obstacles in framed views: on" or "off".

## Orbit positions
- **FRAME-030** The orbit has a ring of positions (8, or ssOrbit's count) 15 degrees up, the first 35 degrees off the
  front, evenly around, then 4 low positions 3 degrees up at 35, -35, 145 and -145 degrees off the front.
- **FRAME-031** With a group or a building with test areas, each orbit position is a framed view of all of it.
- **FRAME-032** A blocked orbit position tries, in turn: 15 degrees to one side, then the other, 30 degrees to one
  side, then the other, 15 degrees higher, and 15 degrees to either side 15 degrees higher; still blocked, it is left
  out and named in the orbit's log line (SHOT-042). No orbit position looks down more than 30 degrees.
- **FRAME-033** When every position looks blocked, the positions are taken without checking and the log says "Orbit
  around <what>: looked blocked from every side (<what>); taken without checking".
- **FRAME-034** `ssOrbit <count> <distance>`, or an orbit target without a box, puts the camera on a circle around
  the target's middle at that distance (without one: 2.4 times the radius, at least 7 m), looking at the middle,
  never lower than 1.2 m above the ground; no framing, no obstacle check.
- **FRAME-035** A group's orbit target is the middle of its box, its front the root vehicle's forward direction, its
  radius at least 2 m.

## Buildings
- **FRAME-040** A building is framed by its placement test areas: each from its start node to its end node in the
  start node's space gives a box; a flat one (under 1 m high) gets a height of 0.45 times its longer side, between 4
  and 18 m. The middle of the boxes is the target, half the longer horizontal side its radius.
- **FRAME-041** A building without test areas is a circle target 3 m above its root node with a radius of 18 m.
- **FRAME-042** `ssRadius <meters>` sets the radius for buildings and frames them by that circle instead of their
  test areas; `ssRadius` alone goes back. It answers "Building orbit radius: <R> m".
