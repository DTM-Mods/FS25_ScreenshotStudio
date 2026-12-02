# How a picture is taken (METHOD)
A picture is either rendered by the engine at 1920x1080 without the HUD (`renderScreenshot`), or the screen is saved
as it is (`saveScreenshot`). GIANTS doesn't document the render call, so the mod finds out which way works, keeps
it in `settings.xml`, and guards against render taking the game down.

## The methods
- **METHOD-001** The methods, in the order they are tried: `render_png` (renderScreenshot, format png, `.png`),
  `render_jpg` (renderScreenshot, format jpg, `.jpg`) and `screen` (saveScreenshot, `.png`).
- **METHOD-002** renderScreenshot gets the path, 1920, 1080, the aspect 1920/1080, the format and then exactly
  `0, 0.0, 0.0, 0.0, 0.0, 3, 12, false` (the arguments GIANTS' own editor script passes).
- **METHOD-003** Once a method is known, each picture uses it straight away and doesn't wait for its file.
- **METHOD-004** UI shots always save the screen, whatever method is known.
- **METHOD-005** A render or save call that raises an error is logged ("<method> failed: <error>") and the batch goes
  on.

## Finding the method
- **METHOD-010** While no method is known, after each attempt the batch waits up to 2.5 s for the file. The first
  method that writes it is kept: saved in settings.xml (`screenshotStudio.method`), logged "Screenshot method: <id>
  (saved in settings.xml)", and the picture counts.
- **METHOD-011** A method that writes no file in 2.5 s is logged ("<id> wrote no file, trying the next method") and
  the next method that hasn't crashed the game takes the same picture; when the last one writes nothing either, the
  log says "No method wrote a file. Look for errors above in the log." and the batch ends.

## The crash guard
- **METHOD-020** Before a render method is used while render isn't proven safe, settings.xml is written with
  `screenshotStudio.trying` = that method, before the render call.
- **METHOD-021** 10 seconds after the render call, with the game still running, `trying` is cleared in settings.xml;
  if that method is the known method, render counts as safe from then on and the log says "<id> works and the game is
  fine: kept".
- **METHOD-022** Once render is safe, taking pictures writes nothing to settings.xml.
- **METHOD-023** A render method being tried that writes no file stops being tried (`trying` cleared).
- **METHOD-024** When the mod loads and settings.xml still says `trying`, the game died trying: every render method
  is marked as crashed, a render method stops being the known method, settings.xml is written with `trying` empty
  and `crashed` = "render_png render_jpg", and the log says "The game ended while trying <id> last time: no more
  render, the screen method instead. ssMethod render_png to try it anyway."
- **METHOD-025** A method marked as crashed is skipped while finding the method; the screen method is never skipped.
  The crashed list stays in settings.xml across starts.
- **METHOD-026** Leaving the game normally clears `trying` (it didn't crash).
- **METHOD-027** An autorun doesn't quit while a render method is being tried (see AUTO-041).

## settings.xml
- **METHOD-030** `modSettings/FS25_ScreenshotStudio/settings.xml` holds `screenshotStudio.method`,
  `screenshotStudio.trying`, `screenshotStudio.crashed` (method ids separated by spaces) and the saved spots (see
  MOVE-030); it is read when the mod loads, and a method name it doesn't know is ignored. No file: nothing known.

## ssMethod
- **METHOD-040** `ssMethod` alone forgets the method (render not proven either), saves that, and answers "The next
  shot finds the screenshot method again", with " (without render: it crashed the game)" when render crashed it.
- **METHOD-041** `ssMethod render_png` or `render_jpg` makes it the method, clears the crashed list, puts render on
  trial again (guarded like METHOD-020) and answers "Screenshot method: <id>. If the game crashes on the next shot, it
  goes back to screen."
- **METHOD-042** `ssMethod screen` makes the screen the method and answers "Screenshot method: screen"; an unknown name
  answers "Unknown method. Use one of: render_png, render_jpg, screen" and changes nothing.

## ssProbe
- **METHOD-050** `ssProbe` creates `modSettings/FS25_ScreenshotStudio/probe/`, calls renderScreenshot once per format
  png, jpg, tga, bmp, dds, raw_ldr and raw_hdr (files `render_<format>.<ext>`, ext `ldr`/`hdr` for the raw ones) and
  saveScreenshot for `save.png` and `save.jpg`, and answers "Probing; results in the log in 3 seconds".
- **METHOD-051** While render isn't proven safe, ssProbe's render calls are guarded like a shot (METHOD-020, METHOD-021).
- **METHOD-052** 3 seconds later the log has one line per call: the call, "ok" or "ERROR", whether its file was
  "written" or is "missing", and the error when there was one.
