# Builds the motion board, round 1: python docs/settings-2/build.py   (board.js -> settings.html). The Lathe with the Dial, three ways of moving.
import os, json
H = os.path.dirname(os.path.abspath(__file__)); D = lambda n: os.path.join(H, "..", n)
r = lambda d, f: open(os.path.join(d, f), encoding="utf8").read()
GLY = json.load(open(os.path.join(H, "..", "..", "design", "fidelity", "dot_glyphs.json"), encoding="utf8"))["glyphs"]
src = r(D("dots-7"), "build.py"); ns = {}; exec(src.split("up = os.path.join")[0].replace('H = os.path.dirname(os.path.abspath(__file__))', 'H = ' + repr(D("dots-7"))), ns)
shell = ns["shell"].replace("docs/dots-7/verdicts.md", "docs/settings-2/verdicts.md").replace("family=Doto:wght@800&", "family=Doto:wght@800&family=Michroma&")
s = shell.replace("/*TITLE*/", "Station Settings 2").replace("/*H1*/", "Settings, round 2").replace("/*NAV*/", "<b>Settings 2</b>").replace("/*LEDE*/",
    "The Dial, round 2: the kept Dissolve and a new Rotate in, with the type redone: Michroma only for titles, small; Doto for everything else; one sentence per setting. Two Doto treatments: solid, or one dot per pixel. P opens, arrows change.")
def i2part():
    t = r(D("dots-10"), "i2.js"); head = t.split("const DEMOS = [")[0]
    i = t.index('  { name: "Evening rings"'); j = t.index('  { name: "Night sheet"')
    return head + "\nconst EVENING_RINGS = " + t[i:j].rstrip().rstrip(",") + ";"
js = ['const BOARD = "settings2";', "const GLY = " + json.dumps(GLY) + ";", r(D("dots-2"), "signal.js"), r(D("dots-2"), "lib.js"), r(D("dots-3"), "colour.js"), r(D("dots-5"), "common.js"), r(D("dots-6"), "info.js"),
      r(D("dots-11"), "engine.js"), r(D("dots-7"), "f00.js"), r(D("dots-10"), "i00.js"), r(D("dots-10"), "i1.js"), i2part(), r(D("dots-11"), "s1.js"), "const SHEET_FIXED = 1;", r(D("settings-1"), "sheets.js"), r(H, "board.js")]
open(os.path.join(H, "settings.html"), "w", encoding="utf8").write(s.replace("/*SCRIPTS*/", "\n".join(js))); print("settings.html")
