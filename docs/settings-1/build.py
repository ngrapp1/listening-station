# Builds the settings idea board, round 1: python docs/settings-1/build.py   (sheets.js -> settings.html)
# The Lathe as kept (docs/dots-11), with three settings sheets over it (sheets.js).
import os, json
H = os.path.dirname(os.path.abspath(__file__)); D = lambda n: os.path.join(H, "..", n)
r = lambda d, f: open(os.path.join(d, f), encoding="utf8").read()
GLY = json.load(open(os.path.join(H, "..", "..", "design", "fidelity", "dot_glyphs.json"), encoding="utf8"))["glyphs"]
src = r(D("dots-7"), "build.py"); ns = {}; exec(src.split("up = os.path.join")[0].replace('H = os.path.dirname(os.path.abspath(__file__))', 'H = ' + repr(D("dots-7"))), ns)
shell = ns["shell"].replace("docs/dots-7/verdicts.md", "docs/settings-1/verdicts.md").replace("family=Doto:wght@800&", "family=Doto:wght@800&family=Michroma&")
s = shell.replace("/*TITLE*/", "Station Settings").replace("/*H1*/", "Settings, three ways").replace("/*NAV*/", "<b>Settings 1</b>").replace("/*LEDE*/",
    "Station's settings over the running Lathe: only what a listener would change (the Lathe's eight, Station's seven), in the instrument's own type and inks, no effects. Three distinct ideas: a ruled list, a dial, liner notes. Served by Station, every change is real.")
def i2part():
    t = r(D("dots-10"), "i2.js"); head = t.split("const DEMOS = [")[0]
    i = t.index('  { name: "Evening rings"'); j = t.index('  { name: "Night sheet"')
    return head + "\nconst EVENING_RINGS = " + t[i:j].rstrip().rstrip(",") + ";"
js = ['const BOARD = "settings";', "const GLY = " + json.dumps(GLY) + ";", r(D("dots-2"), "signal.js"), r(D("dots-2"), "lib.js"), r(D("dots-3"), "colour.js"), r(D("dots-5"), "common.js"), r(D("dots-6"), "info.js"),
      r(D("dots-11"), "engine.js"), r(D("dots-7"), "f00.js"), r(D("dots-10"), "i00.js"), r(D("dots-10"), "i1.js"), i2part(), r(D("dots-11"), "s1.js"), r(H, "sheets.js"), r(H, "board.js")]
open(os.path.join(H, "settings.html"), "w", encoding="utf8").write(s.replace("/*SCRIPTS*/", "\n".join(js))); print("settings.html")
