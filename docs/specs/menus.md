# Menus for UI shots (MENU)
For a script mod the pictures are its screens. The console commands here open a screen, a dialog or an in-game menu
page (mods' pages too), switch tabs, type into text fields and click buttons, so an autorun can take UI shots
without anyone at the keyboard.

## ssMenu
- **MENU-001** `ssMenu` alone logs "In-game menu pages: <n> <name>, ..." (or "none") and "Screens and dialogs: <names,
  sorted>" and answers "<N> menu pages, <M> screens/dialogs: listed in the log".
- **MENU-002** A page of the in-game menu is named after the GUI it was loaded as (found among the game's frames and
  GUIs, by the page or by its target), else its own name, else "page <n>"; the pages are the menu's page frames, else
  its paging element's pages.
- **MENU-003** `ssMenu <name or number>` with a page number, or part of a page's name (any case), opens the in-game
  menu and answers "In-game menu, going to page <name>".
- **MENU-004** After that, on each GUI update the mod asks the menu to go to that page until it is the menu's current
  page; then the log says "In-game menu on page <name>".
- **MENU-005** A page that isn't current after 30 updates counts as not opened: the log says "In-game menu: page
  <name> didn't open (its enabled check in menu.<table> says <value>; the menu is on <page>; pages off now: <names or
  none>)", the enabled check being the function the menu keeps for that page.
- **MENU-006** Otherwise `ssMenu <name>` opens the screen or dialog with that name (any case), else the first whose
  name contains it: a name with "Dialog" in it as a dialog, any other as a screen. It answers "Opened <name>"; with
  none: "No screen, dialog or menu page called <name>: ssMenu lists them".
- **MENU-007** `ssMenu close` closes the open menus and forgets a page still to go to and a page that didn't open; it
  answers "Menus closed". Without the game's GUI ssMenu answers "No GUI".
- **MENU-008** In an autorun, a UI shot after a page that didn't open is skipped: ssUi answers "Skipped: the page
  <name> didn't open" and the log says so. A new ssMenu forgets the failure.

## ssTab
- **MENU-010** `ssTab <name or number>` works on the open screen when it has pages of its own (the settings screen),
  else on the in-game menu; with no page open it answers "No menu page open".
- **MENU-011** On a page with a tab row, a number or part of a tab's text (any case) switches to that tab, with the
  change event, and answers "Tab <text>".
- **MENU-012** Otherwise part of a page's name goes to that page of the screen and answers "Page <name>".
- **MENU-013** Nothing matching answers "Tabs: <tab texts> | pages: <page names>", or "This page has no tabs" when
  there are neither.

## ssType
- **MENU-020** `ssType <text>` writes the text straight into a text field of the open dialogs (the topmost first) or
  the screen under them: the first visible one whose id contains "search", else the first visible one. It answers
  "Typed '<text>' into <field id>"; with no field: "No text field on this screen".
- **MENU-021** `ssType <field> <text>`: when the first word is part of a field's id, the rest goes into that field.

## ssClick
- **MENU-030** `ssClick <text>` clicks a button of the open dialogs (the topmost first) or the screen: one whose text
  is the text, else whose text contains it, else whose id contains it (any case). Hidden elements and everything in
  them are skipped.
- **MENU-031** The click goes through the button's callback raiser when it has one, else its click callback is
  called with its target (or without one) and the button; it answers "Clicked <its text, else its id>". A disabled
  button isn't clicked and answers "The button '<text>' is disabled"; none answers "No button '<text>' here: ssClick
  lists them".
- **MENU-032** `ssClick` alone answers "Buttons: <text or id>, ..." or "No buttons on this screen".

## ssKeys
- **MENU-040** `ssKeys <keys>` only answers "Keys for the runner to type: <keys>" (in an autorun the log line is the
  runner's note, see RUN-061); the mod presses nothing. Alone it answers "ssKeys <keys>: e.g. ctrl+f tractor enter".

## When the game refuses
- **MENU-050** When the game raises an error, the command answers what failed with the error: ssMenu "Opening the
  menu failed: <error>" (a page) or "Opening <name> failed: <error>" (a screen or dialog), ssTab "Switching the tab
  failed: <error>" or "Going to the page failed: <error>", ssType "Writing into the text field failed: <error>" and
  ssClick "Clicking <text, else id> failed: <error>".
