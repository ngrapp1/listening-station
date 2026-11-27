# Builds the round-10 boards: python docs/dots-10/build.py   (i1.js ... -> <id>.html)
import os, json
H = os.path.dirname(os.path.abspath(__file__)); D = lambda n: os.path.join(H, "..", n)
r = lambda d, f: open(os.path.join(d, f), encoding="utf8").read()
GLY = json.load(open(os.path.join(H, "..", "..", "design", "fidelity", "dot_glyphs.json"), encoding="utf8"))["glyphs"]
BOARDS = [("i1", "instrument", "Pixel Instrument", "One instrument", "The kept studies merged into one object: score, timbre groove and printed label inside a watch bezel, with one needle."),
          ("i2", "evening", "Pixel Evening", "The evening", "The listening session as an object that grows track by track."),
          ("i3", "finishes", "Pixel Finishes", "Finishes", "Foil, lume, brushed steel, engraving, paper and holographic foil on the instrument."),
          ("i4", "harmony", "Pixel Harmony", "Harmony as a map", "Key and chords charted: the Tonnetz, the circle of fifths, a chord ledger."),
          ("i5", "phenomena", "Pixel Phenomena", "Phenomena", "Holography, celestial, magnetic, procedural, ethereal.")]
SHORT = {b[0]: b[3] for b in BOARDS}
src = r(D("dots-7"), "build.py"); ns = {}; exec(src.split("up = os.path.join")[0].replace('H = os.path.dirname(os.path.abspath(__file__))', 'H = ' + repr(D("dots-7"))), ns)
shell = ns["shell"].replace("docs/dots-7/verdicts.md", "docs/dots-10/verdicts.md").replace("family=Doto:wght@800&", "family=Doto:wght@800&family=Michroma&")
up = os.path.join(H, "urls.json"); urls = json.load(open(up)) if os.path.exists(up) else {}
for f, bid, title, h1, lede in BOARDS:
    if not os.path.exists(os.path.join(H, f + ".js")): continue
    nav = " · ".join(f"<b>{SHORT[x[0]]}</b>" if x[0] == f else (f'<a href="{urls[x[1]]}" data-b="{x[1]}" target="_blank" rel="noopener">{SHORT[x[0]]}</a>' if x[1] in urls else f'<a href="{x[1]}.html" data-b="{x[1]}">{SHORT[x[0]]}</a>') for x in BOARDS if os.path.exists(os.path.join(H, x[0] + ".js")))
    s = shell.replace("/*TITLE*/", title).replace("/*H1*/", h1).replace("/*LEDE*/", lede).replace("/*NAV*/", nav)
    js = ['const BOARD = "' + bid + '";', "const GLY = " + json.dumps(GLY) + ";", r(D("dots-2"), "signal.js"), r(D("dots-2"), "lib.js"), r(D("dots-3"), "colour.js"), r(D("dots-5"), "common.js"), r(D("dots-6"), "info.js"), r(D("dots-7"), "f00.js"), r(H, "i00.js"), r(H, f + ".js")]
    out = s.replace("/*SCRIPTS*/", "\n".join(js))
    if bid in ("instrument", "evening"):   # ?face: the board as Station's player (face.js), after the board's own script
        k = out.rindex("</script>") + len("</script>"); out = out[:k] + '\n<script src="face.js"></script>' + out[k:]
    open(os.path.join(H, bid + ".html"), "w", encoding="utf8").write(out); print(bid + ".html")
