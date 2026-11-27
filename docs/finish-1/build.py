# Builds the look round's board 2: python docs/finish-1/build.py   (finish.js -> finish.html). The Lathe (docs/dots-11) with record finishes.
import os, json
H = os.path.dirname(os.path.abspath(__file__)); D = lambda n: os.path.join(H, "..", n)
r = lambda d, f: open(os.path.join(d, f), encoding="utf8").read()
GLY = json.load(open(os.path.join(H, "..", "..", "design", "fidelity", "dot_glyphs.json"), encoding="utf8"))["glyphs"]
src = r(D("dots-7"), "build.py"); ns = {}; exec(src.split("up = os.path.join")[0].replace('H = os.path.dirname(os.path.abspath(__file__))', 'H = ' + repr(D("dots-7"))), ns)
shell = ns["shell"].replace("docs/dots-7/verdicts.md", "docs/finish-1/verdicts.md").replace("family=Doto:wght@800&", "family=Doto:wght@800&family=Michroma&")
s = shell.replace("/*TITLE*/", "Lathe Finish").replace("/*H1*/", "The Lathe, record finish").replace("/*NAV*/", "<b>Finish 1</b>").replace("/*LEDE*/",
    "The record-finish effects you liked, on the Lathe as kept: highlights that stay in the room while the disc turns, and a foil label. Variant 1 is the Lathe as kept, for comparison.")
def i2part():
    t = r(D("dots-10"), "i2.js"); head = t.split("const DEMOS = [")[0]
    i = t.index('  { name: "Evening rings"'); j = t.index('  { name: "Night sheet"')
    return head + "\nconst EVENING_RINGS = " + t[i:j].rstrip().rstrip(",") + ";"
js = ['const BOARD = "finish";', "const GLY = " + json.dumps(GLY) + ";", r(D("dots-2"), "signal.js"), r(D("dots-2"), "lib.js"), r(D("dots-3"), "colour.js"), r(D("dots-5"), "common.js"), r(D("dots-6"), "info.js"),
      r(D("dots-11"), "engine.js"), r(D("dots-7"), "f00.js"), r(D("dots-10"), "i00.js"), r(D("dots-10"), "i1.js"), i2part(), r(D("dots-11"), "s1.js"), r(H, "finish.js")]
open(os.path.join(H, "finish.html"), "w", encoding="utf8").write(s.replace("/*SCRIPTS*/", "\n".join(js))); print("finish.html")
