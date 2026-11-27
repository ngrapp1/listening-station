# Builds the round-7 refinement boards: python docs/dots-7/build.py
# One board per study kept from rounds 3 to 6: the study as kept, then two refinements (f01.js to f13.js).
import os, json
H = os.path.dirname(os.path.abspath(__file__)); D = lambda n: os.path.join(H, "..", n)
r = lambda d, f: open(os.path.join(d, f), encoding="utf8").read()
GLY = json.load(open(os.path.join(H, "..", "..", "design", "fidelity", "dot_glyphs.json"), encoding="utf8"))["glyphs"]
BOARDS = [("f01", "dots-3", "c1.js", "marbled", "Marbled pressing"), ("f02", "dots-3", "c1.js", "relief", "Tinted relief"), ("f03", "dots-3", "c1.js", "shadows", "Coloured shadows"),
          ("f04", "dots-3", "c1.js", "dyed", "Dyed spiral"), ("f05", "dots-3", "c2.js", "pool", "Pool floor"), ("f06", "dots-3", "c3.js", "ripple", "Ripple tank"), ("f07", "dots-3", "c3.js", "proof", "Proof sheet"),
          ("f08", "dots-5", "y5.js", "musicbox", "Music box disc"), ("f09", "dots-5", "y6.js", "pinscreen", "Pinscreen"), ("f10", "dots-5", "y7.js", "canon", "Canon"), ("f11", "dots-5", "y8.js", "ripening", "Ripening"),
          ("f12", "dots-6", "r1.js", "label", "Label"), ("f13", "dots-6", "r1.js", "minute", "Minute spiral")]
shell = r(D("dots-2"), "shell.html").replace("family=Inter", "family=Doto:wght@800&family=Inter")
def rep(a, b):
    global shell
    assert a in shell, a
    shell = shell.replace(a, b)
rep('<button id="blackBtn" aria-pressed="true"><kbd>B</kbd>True black</button>', '<button id="blackBtn" aria-pressed="true"><kbd>B</kbd>True black</button>\n    <button id="colBtn"><kbd>C</kbd><span>Colour</span></button><span id="sw" class="bar" aria-label="The cover\'s colours"></span>')
rep('else if (k === "m") measure();', 'else if (k === "m") measure(); else if (k === "c") nextCol();')
rep("setBlack(v); $(", "setBlack(v); tint(); $(")
rep("setBlack(true); show(0); setSpeed(1);", 'setBlack(true); show(0); setSpeed(1); colLabel(); $("colBtn").onclick = nextCol;')
rep("docs/dots-2/verdicts.md", "docs/dots-7/verdicts.md")
up = os.path.join(H, "urls.json"); urls = json.load(open(up)) if os.path.exists(up) else {}
for f, d, src, bid, name in BOARDS:
    nav = " · ".join(f"<b>{n}</b>" if b == bid else (f'<a href="{urls[b]}" data-b="{b}" target="_blank" rel="noopener">{n}</a>' if b in urls else f'<a href="{b}.html" data-b="{b}">{n}</a>') for _, _, _, b, n in BOARDS)
    s = shell.replace("/*TITLE*/", name + " Refined").replace("/*H1*/", name + ", refined").replace("/*NAV*/", nav).replace("/*LEDE*/",
        "Variant 1 is the study as you kept it. Variants 2 and 3 refine it: more responsive to particular frequencies, better use of single pixels, and the track's information set in Doto and Rewind's dot figures, one dot per element.")
    js = ['const BOARD = "' + bid + '";', "const GLY = " + json.dumps(GLY) + ";", r(D("dots-2"), "signal.js"), r(D("dots-2"), "lib.js"), r(D("dots-3"), "colour.js"), r(D("dots-5"), "common.js"), r(D("dots-6"), "info.js"), r(D(d), src), r(H, "f00.js"), r(H, f + ".js")]
    s = s.replace("/*SCRIPTS*/", "\n".join(js))
    open(os.path.join(H, bid + ".html"), "w", encoding="utf8").write(s); print(bid + ".html")
