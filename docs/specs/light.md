# Light presets (LIGHT)
Right Ctrl + 4 and `ssLight` set the time of day and the weather for good-looking pictures, and put the old time
back afterwards. Only the time changes, never the day, so crops don't grow.

## Presets
- **LIGHT-001** Four presets, in this order: golden (golden hour, 18:30, sun), morning (morning mist, 07:15, sun,
  ground fog), midday (midday sun, 12:30, sun) and overcast (overcast, soft light, 13:00, cloudy).
- **LIGHT-002** Right Ctrl + 4 and `ssLight` alone go to the next preset; after the last one the old time comes back.
- **LIGHT-003** A preset sets the time of day (the hour times 3,600,000 ms, rounded down) on the same day (the same
  monotonic day, day and days per period), updates the lighting at once, and sets its weather through the game's
  weather command.
- **LIGHT-004** It answers, and shows as an in-game notification starting "Screenshot Studio: ", "Light <i>/4:
  <text>, <HH>:<MM>. Again for the next.", the hour rounded to the minute (16.999 is 17:00, never 16:60).
- **LIGHT-005** A weather type the game doesn't have is left out (the log says "Weather type <type> doesn't exist
  here, keeping the weather"); what the weather command answers is logged.
- **LIGHT-006** When the game refuses the time, the answer and the notification say "Light failed: <error>" and no
  preset is on.
- **LIGHT-007** The picture's light in the shot list is the preset's id while one is on (SHOT-021).

## Morning mist
- **LIGHT-010** Morning mist is the season's fog with the ground fog coverage edges 0.05 and 0.9, extra height 20,
  ground level density 0.7, height fog max height 600 and its ground level density 0.35, ground fog all day (minute
  0 to 1439) and also in sunshine, faded in over 1 second.
- **LIGHT-011** The fog the game had is remembered with the first mist and put back when another preset without mist
  comes or the old time comes back.
- **LIGHT-012** When the game has no fog to set, the light still changes and the answer has " (no fog in this game)"
  after the time.

## Back to the old time
- **LIGHT-020** The time before the first preset is remembered; going back sets that day and time again, answers
  "Time is back to where it was (the weather stays as it is)." ("Restore failed: <error>" when the game refuses) and
  shows it as a notification. The weather stays as the last preset left it.
- **LIGHT-021** `ssLight <name> [<hour>]` sets that preset, at the hour when given (`ssLight golden 16.5` is 16:30);
  `ssLight off` brings the old time back; an unknown name answers "Unknown light. Use one of: golden, morning,
  midday, overcast, off".
- **LIGHT-022** `ssGolden [<hour>]` sets golden hour (at the hour when given) when no preset is on, else brings the
  old time back.
- **LIGHT-023** Without a remembered time, going back answers "Light: the game's own"; without an environment a preset
  answers "No environment".
- **LIGHT-024** Leaving the game forgets the preset and the remembered time.
- **LIGHT-025** Saving the game while a preset is on writes the remembered time, not the preset's hour: just before
  the game saves (`FSCareerMissionInfo:saveToXMLFile`, inside which the game writes environment.xml) the remembered
  day and time are set, and right after it the day and time from just before the save come back; the preset stays on.
  The log says "Saving with the game's own time; the light preset comes back after the save". Without a preset on,
  the save is left alone.
