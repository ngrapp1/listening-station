# Builds the round-9 refinement boards: python docs/dots-9/build.py
# One board per variant kept in round 7: the keep, then two refinements (h01.js to h10.js).
import os, json
H = os.path.dirname(os.path.abspath(__file__)); D = lambda n: os.path.join(H, "..", n)
r = lambda d, f: open(os.path.join(d, f), encoding="utf8").read()
GLY = json.load(open(os.path.join(H, "..", "..", "design", "fidelity", "dot_glyphs.json"), encoding="utf8"))["glyphs"]
# (file, source round, source file, round-7 refinement file or None, board id, name)
BOARDS = [("h01", "dots-3", "c1.js", "f02.js", "map9", "Annotated map"), ("h02", "dots-3", "c1.js", "f02.js", "terrain9", "Spectrogram terrain"), ("h03", "dots-3", "c1.js", "f04.js", "timbre9", "Timbre dye"),
          ("h04", "dots-3", "c1.js", "f04.js", "minutedye9", "Minute dye"), ("h05", "dots-3", "c3.js", None, "proof9", "Proof sheet"), ("h06", "dots-5", "y5.js", None, "musicbox9", "Music box disc"),
          ("h07", "dots-5", "y5.js", "f08.js", "chords9", "Chord chart rim"), ("h08", "dots-5", "y7.js", None, "canon9", "Canon"), ("h09", "dots-6", "r1.js", "f12.js", "foil9", "Foil label"), ("h10", "dots-6", "r1.js", "f13.js", "watch9", "Watch dial")]
src = r(D("dots-7"), "build.py"); ns = {}; exec(src.split("up = os.path.join")[0].replace('H = os.path.dirname(os.path.abspath(__file__))', 'H = ' + repr(D("dots-7"))), ns)
shell = ns["shell"].replace("docs/dots-7/verdicts.md", "docs/dots-9/verdicts.md")
up = os.path.join(H, "urls.json"); urls = json.load(open(up)) if os.path.exists(up) else {}
for f, d, s0, rf, bid, name in BOARDS:
    nav = " · ".join(f"<b>{n}</b>" if b == bid else (f'<a href="{urls[b]}" data-b="{b}" target="_blank" rel="noopener">{n}</a>' if b in urls else f'<a href="{b}.html" data-b="{b}">{n}</a>') for _, _, _, _, b, n in BOARDS)
    s = shell.replace("/*TITLE*/", name + " Round 9").replace("/*H1*/", name + ", round 9").replace("/*NAV*/", nav).replace("/*LEDE*/",
        "Variant 1 is the version you kept in round 7. Variants 2 and 3 refine it further: layout, the job of each pixel, response to particular frequencies, and how the information is set.")
    js = ['const BOARD = "' + bid + '";', "const GLY = " + json.dumps(GLY) + ";", r(D("dots-2"), "signal.js"), r(D("dots-2"), "lib.js"), r(D("dots-3"), "colour.js"), r(D("dots-5"), "common.js"), r(D("dots-6"), "info.js"), r(D(d), s0), r(D("dots-7"), "f00.js")] + ([r(D("dots-7"), rf)] if rf else []) + [r(H, f + ".js")]
    open(os.path.join(H, bid + ".html"), "w", encoding="utf8").write(s.replace("/*SCRIPTS*/", "\n".join(js))); print(bid + ".html")
