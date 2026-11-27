# Builds the round-6 pixel board: python docs/dots-6/build.py
# Round 2's shell, signal.js and lib.js, round 5's common.js, the shared dot figures (design/fidelity/dot_glyphs.json), info.js and r1.js.
import os, json
H = os.path.dirname(os.path.abspath(__file__)); D2 = os.path.join(H, "..", "dots-2"); D5 = os.path.join(H, "..", "dots-5")
r = lambda d, f: open(os.path.join(d, f), encoding="utf8").read()
GLY = json.load(open(os.path.join(H, "..", "..", "design", "fidelity", "dot_glyphs.json"), encoding="utf8"))["glyphs"]
FONT = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Doto:wght@800&display=swap">\n'
shell = r(D2, "shell.html").replace("family=Inter", "family=Doto:wght@800&family=Inter").replace("docs/dots-2/verdicts.md", "docs/dots-6/verdicts.md")
s = shell.replace("/*TITLE*/", "Pixel Readout").replace("/*H1*/", "Readout").replace("/*NAV*/", "<b>Readout</b>").replace("/*LEDE*/",
    "Everything Station knows about the track (title, artist, album, elapsed and remaining time, key, chord, tempo, level, stereo width, source and session), written with the elements of the instruments that landed: discs, grains, holes, label print and the groove.")
s = s.replace("/*SCRIPTS*/", 'const BOARD = "readout";\nconst GLY = ' + json.dumps(GLY) + ";\n" + r(D2, "signal.js") + "\n" + r(D2, "lib.js") + "\n" + r(D5, "common.js") + "\n" + r(H, "info.js") + "\n" + r(H, "r1.js"))
open(os.path.join(H, "readout.html"), "w", encoding="utf8").write(s); print("readout.html")
