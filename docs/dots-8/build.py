# Builds the round-8 illusion boards: python docs/dots-8/build.py
import os, json
H = os.path.dirname(os.path.abspath(__file__)); D = lambda n: os.path.join(H, "..", n)
r = lambda d, f: open(os.path.join(d, f), encoding="utf8").read()
GLY = json.load(open(os.path.join(H, "..", "..", "design", "fidelity", "dot_glyphs.json"), encoding="utf8"))["glyphs"]
BOARDS = [("g1", "glass", "Pixel Glass", "Glass", "A lens, fluted glass, a marble and drops of water, each made only by choosing which pixel of a kept study every screen pixel shows."),
          ("g2", "liquid", "Pixel Liquid", "Liquid and surface", "Water over the title, pools of mercury, raking light on embossed type, and an oil film on the record: depth and material from single pixels."),
          ("g3", "space", "Pixel Space", "Space", "A lenticular screen, the record seen in perspective, and layers in parallax: depth with no pixel scaled or blurred.")]
SHORT = {"g1": "Glass", "g2": "Liquid and surface", "g3": "Space"}
shell = r(D("dots-7"), "glass.html") if False else None
src = r(os.path.join(H, "..", "dots-7"), "build.py")
ns = {}; exec(src.split("up = os.path.join")[0].replace('H = os.path.dirname(os.path.abspath(__file__))', 'H = ' + repr(os.path.join(H, "..", "dots-7"))), ns)
shell = ns["shell"].replace("docs/dots-7/verdicts.md", "docs/dots-8/verdicts.md")
up = os.path.join(H, "urls.json"); urls = json.load(open(up)) if os.path.exists(up) else {}
for f, bid, title, h1, lede in BOARDS:
    nav = " · ".join(f"<b>{SHORT[x[0]]}</b>" if x[0] == f else (f'<a href="{urls[x[1]]}" data-b="{x[1]}" target="_blank" rel="noopener">{SHORT[x[0]]}</a>' if x[1] in urls else f'<a href="{x[1]}.html" data-b="{x[1]}">{SHORT[x[0]]}</a>') for x in BOARDS)
    s = shell.replace("/*TITLE*/", title).replace("/*H1*/", h1).replace("/*LEDE*/", lede).replace("/*NAV*/", nav)
    js = ['const BOARD = "' + bid + '";', "const GLY = " + json.dumps(GLY) + ";", r(D("dots-2"), "signal.js"), r(D("dots-2"), "lib.js"), r(D("dots-3"), "colour.js"), r(D("dots-5"), "common.js"), r(D("dots-6"), "info.js"), r(D("dots-7"), "f00.js"), r(H, "g00.js"), r(H, f + ".js")]
    open(os.path.join(H, bid + ".html"), "w", encoding="utf8").write(s.replace("/*SCRIPTS*/", "\n".join(js))); print(bid + ".html")
