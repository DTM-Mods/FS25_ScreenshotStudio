"""Menus for UI shots (docs/specs/menus.md, MENU): ssMenu, ssTab, ssType, ssClick, ssKeys.
Run by tests/test_screenshot_studio.py."""
from ss_harness import Game, check, lua_list

MENUS = """
InGameMenu = {}
T.gui = { shown = {}, dialogs = {} }
T.p1 = { name = "InGameMenuMapFrame" }
T.p2 = { pageName = "pagePrices" }
T.p3 = {}
T.menu = { pagingElement = { pages = { { element = T.p1 }, T.p2, T.p3 } } }
function T.menu:goToPage(f) T.goes = (T.goes or 0) + 1; if f ~= T.blocked then self.currentPage = f end end
g_gui = { screenControllers = { [InGameMenu] = T.menu }, guis = { InGameMenu = {}, ShopMenu = {}, ShopConfigScreen = {}, YesNoDialog = {} } }
function g_gui:showGui(n) table.insert(T.gui.shown, n) end
function g_gui:showDialog(n) table.insert(T.gui.dialogs, n) end
"""

g = Game(before=MENUS)
SS, T, G = g.SS, g.T, g.G
g.clear_logs()
msg = SS.consoleMenu(SS)
logs = g.logs()
check(msg == "3 menu pages, 4 screens/dialogs: listed in the log", f"MENU-001 the answer ({msg})")
check("[ScreenshotStudio] In-game menu pages: 1 InGameMenuMapFrame, 2 pagePrices, 3 page 3" in logs
      and "[ScreenshotStudio] Screens and dialogs: InGameMenu, ShopConfigScreen, ShopMenu, YesNoDialog" in logs,
      f"MENU-001 MENU-002 the log: a wrapped page, its own name, its page name, else page <n>; screens sorted ({logs})")
check(SS.consoleMenu(SS, "PRICES") == "In-game menu, going to page pagePrices" and lua_list(T.gui.shown)[-1] == "InGameMenu",
      "MENU-003 part of a page's name, any case: the in-game menu opens")
G.Gui.update(G.Gui)
G.Gui.update(G.Gui)
check(g.same(T.menu.currentPage, T.p2) and SS.pendingPage is None, "MENU-004 the GUI updates go to the page")
SS.consoleMenu(SS, "3")
g.clear_logs()
G.Gui.update(G.Gui)
G.Gui.update(G.Gui)
check(g.same(T.menu.currentPage, T.p3) and any("In-game menu on page page 3" in l for l in g.logs()), "MENU-003 MENU-004 by number; logged when there")
# a page that never shows: 30 updates
g.ex("T.blocked = T.p1; T.menu.checks = { [T.p1] = function() return false end, [T.p2] = function() return true end }")
SS.consoleMenu(SS, "map")
g.clear_logs()
for _ in range(29):
    G.Gui.update(G.Gui)
pending = SS.pendingPage is not None
G.Gui.update(G.Gui)
line = [l for l in g.logs() if "didn't open" in l]
check(pending and SS.pendingPage is None and SS.menuFailed == "InGameMenuMapFrame"
      and line == ["[ScreenshotStudio] In-game menu: page InGameMenuMapFrame didn't open (its enabled check in menu.checks says false; "
                   "the menu is on page 3; pages off now: InGameMenuMapFrame)"], f"MENU-005 after 30 updates: the log line ({line})")
# autorun: the UI shot is skipped and logged; a new ssMenu forgets the failure
SS.autorun = g.table({"steps": g.table({}), "index": 0, "nextAt": 0, "pictures": 0})
g.clear_logs()
check(SS.consoleUi(SS, "1") == "Skipped: the page InGameMenuMapFrame didn't open"
      and any("UI shot skipped: the page InGameMenuMapFrame didn't open" in l for l in g.logs()), "MENU-008 skipped, logged")
SS.consoleMenu(SS, "ShopMenu")
check(SS.menuFailed is None, "MENU-008 a new ssMenu forgets the failure")
SS.autorun = None
SS.menuFailed = "x"
check(SS.consoleUi(SS, "1") == "UI shot coming, open the menu", "MENU-008 outside an autorun the UI shot is taken anyway")
g.run(2)
# leaving the game while a page is still opening: the GUI goes on updating in the main menu, nothing is logged
g2 = Game(before=MENUS)
g2.ex("T.blocked = T.p1")
g2.SS.consoleMenu(g2.SS, "map")
had = g2.SS.pendingPage is not None
g2.SS.deleteMap(g2.SS)
g2.clear_logs()
for _ in range(40):
    g2.G.Gui.update(g2.G.Gui)
check(had and g2.SS.pendingPage is None and g2.SS.menuFailed is None and not any("didn't open" in l for l in g2.logs()),
      f"CON-011 leaving forgets the page still opening: no 'didn't open' after leaving ({g2.logs()})")
g2.SS.menuFailed = "InGameMenuMapFrame"
g2.SS.deleteMap(g2.SS)
check(g2.SS.menuFailed is None, "CON-011 leaving forgets a page that didn't open")
# screens and dialogs
check(SS.consoleMenu(SS, "shopmenu") == "Opened ShopMenu" and lua_list(T.gui.shown)[-1] == "ShopMenu", "MENU-006 the exact name first (any case)")
check(SS.consoleMenu(SS, "shop") == "Opened ShopConfigScreen", "MENU-006 else the first that contains it")
check(SS.consoleMenu(SS, "yesno") == "Opened YesNoDialog" and lua_list(T.gui.dialogs)[-1] == "YesNoDialog", "MENU-006 a Dialog as a dialog")
check(SS.consoleMenu(SS, "zzz") == "No screen, dialog or menu page called zzz: ssMenu lists them", "MENU-006 none")
SS.consoleMenu(SS, "prices")
check(SS.consoleMenu(SS, "close") == "Menus closed" and SS.pendingPage is None and lua_list(T.gui.shown)[-1] == "", "MENU-007 close")
g.ex("g_gui = nil")
check(SS.consoleMenu(SS) == "No GUI" and SS.consoleMenu(SS, "x") == "No GUI", "MENU-007 no GUI")

g = Game(before=MENUS + "g_gui.guis.PricesFrame = T.p2")
g.clear_logs()
g.SS.consoleMenu(g.SS)
check("[ScreenshotStudio] In-game menu pages: 1 InGameMenuMapFrame, 2 PricesFrame, 3 page 3" in g.logs(),
      "MENU-002 a page that is a loaded GUI itself is named after it")

# --- ssTab
g = Game(before=MENUS)
SS, T = g.SS, g.T
check(SS.consoleTab(SS, "x") == "No menu page open", "MENU-010 no page open")
g.ex("T.menu.pageFrames = { T.p1, T.p2 }; T.menu.currentPage = T.p1")
check(SS.consoleTab(SS, "prices") == "Page pagePrices" and g.same(T.menu.currentPage, T.p2), "MENU-012 a page by name")
g.ex("T.menu.pageFrames = {}; T.menu.currentPage = T.p3")
check(SS.consoleTab(SS, "x") == "This page has no tabs", "MENU-013 neither tabs nor pages")
g.ex("T.p3.subCategoryPaging = { texts = { 'General', 'Controls' }, setState = function(self, i, ev) self.state = i; self.ev = ev end }")
check(SS.consoleTab(SS, "CONT") == "Tab Controls" and T.p3.subCategoryPaging.state == 2 and T.p3.subCategoryPaging.ev is True,
      "MENU-011 part of a tab's text, any case, with the change event")
check(SS.consoleTab(SS, "") == "Tabs: General, Controls", "MENU-013 nothing asked: the tabs")

# --- ssType
g = Game(before=MENUS)
SS, T = g.SS, g.T
g.ex("""local function field(id, visible)
    local f = { id = id, text = "", visible = visible }
    function f:setText(t) self.text = t end
    function f:getText() return self.text end
    function f:setForcePressed() end
    function f:getIsVisible() return self.visible end
    return f
end
T.onScreen, T.inDialog, T.inDialog2 = field("nameInput", true), field("amountInput", true), field("searchBox", true)
g_gui.currentGui = { elements = { T.onScreen } }
g_gui.dialogs = { { elements = { T.inDialog2 } }, { elements = { T.inDialog } } }""")
check(SS.consoleType(SS, "hello") == "Typed 'hello' into searchBox", "MENU-020 one with search in its id first")
g.ex("T.inDialog2.id = 'other'")
check(SS.consoleType(SS, "hi") == "Typed 'hi' into amountInput" and T.inDialog.text == "hi", "MENU-020 else the first visible one, the topmost dialog first")
check(SS.consoleType(SS, "name", "Big", "Farm") == "Typed 'Big Farm' into nameInput" and T.onScreen.text == "Big Farm",
      "MENU-021 the first word names a field: the rest goes into it")
check(SS.consoleType(SS, "zebra", "x") == "Typed 'zebra x' into amountInput", "MENU-021 a first word that names no field is typed too")

# --- ssClick
g = Game(before=MENUS)
SS, T = g.SS, g.T
g.ex("""T.clicked = {}
g_gui.currentGui = { elements = { { id = "plain", text = "Plain", onClickCallback = function(a, b) T.clicked[#T.clicked + 1] = { a, b } end },
    { id = "lbl", getText = function() return "Label Text" end, target = { name = "t" },
      onClickCallback = function(a, b) T.clicked[#T.clicked + 1] = { a, b } end } } }""")
check(SS.consoleClick(SS) == "Buttons: Plain, Label Text", "MENU-032 alone: the buttons by their text")
check(SS.consoleClick(SS, "plain") == "Clicked Plain" and g.same(lua_list(T.clicked)[0][1], g.ev("g_gui.currentGui.elements[1]")),
      "MENU-031 no target: the callback with the button")
check(SS.consoleClick(SS, "label") == "Clicked Label Text" and lua_list(T.clicked)[1][1].name == "t",
      "MENU-030 MENU-031 the text from getText; the callback with its target")
g.ex("g_gui.currentGui = { elements = {} }")
check(SS.consoleClick(SS) == "No buttons on this screen", "MENU-032 none")

# --- ssKeys
g = Game()
check(g.SS.consoleKeys(g.SS) == "ssKeys <keys>: e.g. ctrl+f tractor enter", "MENU-040 alone: how to use it")

# --- when the game refuses
g = Game(before=MENUS)
SS, T = g.SS, g.T
g.ex("function g_gui:showGui(n) error('gui broke') end; function g_gui:showDialog(n) error('dialog broke') end")
msg = SS.consoleMenu(SS, "prices")
check(msg.startswith("Opening the menu failed: ") and "gui broke" in msg and SS.pendingPage is None,
      f"MENU-050 ssMenu: the in-game menu doesn't open ({msg})")
msg, msg2 = SS.consoleMenu(SS, "shopmenu"), SS.consoleMenu(SS, "yesno")
check(msg.startswith("Opening ShopMenu failed: ") and "gui broke" in msg
      and msg2.startswith("Opening YesNoDialog failed: ") and "dialog broke" in msg2,
      f"MENU-050 ssMenu: a screen or dialog doesn't open ({msg}, {msg2})")
g.ex("""T.menu.pageFrames = { T.p1, T.p2 }; T.menu.currentPage = T.p3
T.p3.subCategoryPaging = { texts = { 'General' }, setState = function() error('tab broke') end }""")
msg = SS.consoleTab(SS, "general")
check(msg.startswith("Switching the tab failed: ") and "tab broke" in msg, f"MENU-050 ssTab: the tab ({msg})")
g.ex("T.p3.subCategoryPaging = nil; function T.menu:goToPage() error('page broke') end")
msg = SS.consoleTab(SS, "prices")
check(msg.startswith("Going to the page failed: ") and "page broke" in msg, f"MENU-050 ssTab: the page ({msg})")
g.ex("""local f = { id = "searchBox" }
function f:setText() error('read only') end
function f:getText() return "" end
function f:setForcePressed() end
g_gui.currentGui = { elements = { f } }""")
msg = SS.consoleType(SS, "x")
check(msg.startswith("Writing into the text field failed: ") and "read only" in msg, f"MENU-050 ssType ({msg})")
g.ex("""g_gui.currentGui = { elements = { { id = "okButton", text = "OK", onClickCallback = function() error('click broke') end },
    { id = "noText", onClickCallback = function() error('click broke') end } } }""")
msg, msg2 = SS.consoleClick(SS, "ok"), SS.consoleClick(SS, "notext")
check(msg.startswith("Clicking OK failed: ") and "click broke" in msg and msg2.startswith("Clicking noText failed: "),
      f"MENU-050 ssClick: by its text, else its id ({msg}, {msg2})")
