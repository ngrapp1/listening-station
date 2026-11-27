# Builds the motion board, round 1: python docs/motion-1/build.py   (motion.js -> motion.html). The Lathe with the Dial, three ways of moving.
import os, json
H = os.path.dirname(os.path.abspath(__file__)); D = lambda n: os.path.join(H, "..", n)
r = lambda d, f: open(os.path.join(d, f), encoding="utf8").read()
GLY = json.load(open(os.path.join(H, "..", "..", "design", "fidelity", "dot_glyphs.json"), encoding="utf8"))["glyphs"]
src = r(D("dots-7"), "build.py"); ns = {}; exec(src.split("up = os.path.join")[0].replace('H = os.path.dirname(os.path.abspath(__file__))', 'H = ' + repr(D("dots-7"))), ns)
shell = ns["shell"].replace("docs/dots-7/verdicts.md", "docs/motion-1/verdicts.md").replace("family=Doto:wght@800&", "family=Doto:wght@800&family=Michroma&")
s = shell.replace("/*TITLE*/", "Station Motion").replace("/*H1*/", "Motion, three ways").replace("/*NAV*/", "<b>Motion 1</b>").replace("/*LEDE*/",
    "Motion for the settings Dial and from one song to the next, on the Lathe as kept. Three distinct approaches, each in whole pixels; variant 1 has no motion, for comparison. P opens the Dial, arrows change it, T brings a new song's cover.")
def i2part():
    t = r(D("dots-10"), "i2.js"); head = t.split("const DEMOS = [")[0]
    i = t.index('  { name: "Evening rings"'); j = t.index('  { name: "Night sheet"')
    return head + "\nconst EVENING_RINGS = " + t[i:j].rstrip().rstrip(",") + ";"
js = ['const BOARD = "motion";', "const GLY = " + json.dumps(GLY) + ";", r(D("dots-2"), "signal.js"), r(D("dots-2"), "lib.js"), r(D("dots-3"), "colour.js"), r(D("dots-5"), "common.js"), r(D("dots-6"), "info.js"),
      r(D("dots-11"), "engine.js"), r(D("dots-7"), "f00.js"), r(D("dots-10"), "i00.js"), r(D("dots-10"), "i1.js"), i2part(), r(D("dots-11"), "s1.js"), "const SHEET_FIXED = 1;", r(D("settings-1"), "sheets.js"), r(H, "motion.js")]
open(os.path.join(H, "motion.html"), "w", encoding="utf8").write(s.replace("/*SCRIPTS*/", "\n".join(js))); print("motion.html")
