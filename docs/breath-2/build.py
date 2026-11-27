# Builds the motion board, round 1: python docs/breath-2/build.py   (motion.js -> breath.html). The Lathe with the Dial, three ways of moving.
import os, json
H = os.path.dirname(os.path.abspath(__file__)); D = lambda n: os.path.join(H, "..", n)
r = lambda d, f: open(os.path.join(d, f), encoding="utf8").read()
GLY = json.load(open(os.path.join(H, "..", "..", "design", "fidelity", "dot_glyphs.json"), encoding="utf8"))["glyphs"]
src = r(D("dots-7"), "build.py"); ns = {}; exec(src.split("up = os.path.join")[0].replace('H = os.path.dirname(os.path.abspath(__file__))', 'H = ' + repr(D("dots-7"))), ns)
shell = ns["shell"].replace("docs/dots-7/verdicts.md", "docs/breath-2/verdicts.md").replace("family=Doto:wght@800&", "family=Doto:wght@800&family=Michroma&")
s = shell.replace("/*TITLE*/", "Song Breath").replace("/*H1*/", "Song to song, round 2").replace("/*NAV*/", "<b>Breath 2</b>").replace("/*LEDE*/",
    "Song-to-song colour transitions made visible: a new cover arrives every 12 s on its own (T brings one now). Four stronger transitions; the caption names the one playing and counts down.")
def i2part():
    t = r(D("dots-10"), "i2.js"); head = t.split("const DEMOS = [")[0]
    i = t.index('  { name: "Evening rings"'); j = t.index('  { name: "Night sheet"')
    return head + "\nconst EVENING_RINGS = " + t[i:j].rstrip().rstrip(",") + ";"
js = ['const BOARD = "breath2";', "const GLY = " + json.dumps(GLY) + ";", r(D("dots-2"), "signal.js"), r(D("dots-2"), "lib.js"), r(D("dots-3"), "colour.js"), r(D("dots-5"), "common.js"), r(D("dots-6"), "info.js"),
      r(D("dots-11"), "engine.js"), r(D("dots-7"), "f00.js"), r(D("dots-10"), "i00.js"), r(D("dots-10"), "i1.js"), i2part(), r(D("dots-11"), "s1.js"), "const SHEET_FIXED = 1;", r(D("settings-1"), "sheets.js"), r(H, "breath.js")]
open(os.path.join(H, "breath.html"), "w", encoding="utf8").write(s.replace("/*SCRIPTS*/", "\n".join(js))); print("breath.html")
