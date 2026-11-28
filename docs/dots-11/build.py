# Builds the round-11 board: python docs/dots-11/build.py   (s1.js -> spin.html). The Instrument as kept (dots-10/i1.js), spinning.
import os, json
H = os.path.dirname(os.path.abspath(__file__)); D = lambda n: os.path.join(H, "..", n)
r = lambda d, f: open(os.path.join(d, f), encoding="utf8").read()
GLY = json.load(open(os.path.join(H, "..", "..", "design", "fidelity", "dot_glyphs.json"), encoding="utf8"))["glyphs"]
src = r(D("dots-7"), "build.py"); ns = {}; exec(src.split("up = os.path.join")[0].replace('H = os.path.dirname(os.path.abspath(__file__))', 'H = ' + repr(D("dots-7"))), ns)
shell = ns["shell"].replace("docs/dots-7/verdicts.md", "docs/dots-11/verdicts.md").replace("family=Doto:wght@800&", "family=Doto:wght@800&family=Michroma&")
s = shell.replace("/*TITLE*/", "Instrument Spin").replace("/*H1*/", "The Instrument, spinning").replace("/*NAV*/", "<b>Spin</b>").replace("/*LEDE*/",
    "Idle fascination: the Instrument as kept, with its disc turning under a needle that stays put. Variant 1 turns once a minute (the disc is the time); 2 and 3 turn at 33⅓ like a record, and 3 adds the record finish and a speed strobe.")
def i2part():   # the Evening board's session code and its "Evening rings" study, taken from its own source (docs/dots-10/i2.js)
    t = r(D("dots-10"), "i2.js"); head = t.split("const DEMOS = [")[0]
    i = t.index('  { name: "Evening rings"'); j = t.index('  { name: "Night sheet"')
    return head + "\nconst EVENING_RINGS = " + t[i:j].rstrip().rstrip(",") + ";"
def songMotion():   # the song-to-song colour change kept 27 Nov (docs/breath-2, Slow crossfade): the engine part only, no T test key
    t = r(D("breath-2"), "breath.js"); t = t[:t.index("// T: a new song's cover arrives")]
    return t + "\nSONGM.kind = 'crossfade'; SONGM.p = { get in() { return Math.max(8, +((typeof STV !== 'undefined' && STV['system.player_crossfade_s']) || 0)); } };   // kept 27 Nov (docs/breath-2, variant 3): 8 s, or the player's own crossfade when longer (owner, 28 Nov)"
js = ['const BOARD = "spin";', "const GLY = " + json.dumps(GLY) + ";", r(D("dots-2"), "signal.js"), r(D("dots-2"), "lib.js"), r(D("dots-3"), "colour.js"), r(H, "colours.js"), r(D("dots-5"), "common.js"), r(D("dots-6"), "info.js"), r(H, "engine.js"), r(D("dots-7"), "f00.js"), r(D("dots-10"), "i00.js"), r(D("dots-10"), "i1.js"), i2part(), r(H, "s1.js"), "const SHEET_FIXED = 1;   // the Dial (docs/settings-1, kept 27 Nov)", r(D("settings-1"), "sheets.js"), "SHEET.motion = \"rotate\"; SHEET.type = \"dots\";   // kept 27 Nov (docs/settings-2, variant 4)", songMotion(), r(H, "room.js"), r(H, "measure.js")]
out = s.replace("/*SCRIPTS*/", "\n".join(js)); k = out.rindex("</script>") + len("</script>")   # ?face: Station's player (face.js, as in dots-10)
open(os.path.join(H, "spin.html"), "w", encoding="utf8").write(out[:k] + '\n<script src="face.js"></script>' + out[k:]); print("spin.html")
# The Lathe reader (readers/lathe): the same page and face mode, served by Station at /readers/lathe/.
import shutil
R = os.path.join(H, "..", "..", "readers", "lathe")
# The reader carries its own fonts (an installed Station may be offline): Doto and Michroma from design/media/fonts
# (SIL Open Font License, licences beside them) replace the Google Fonts link. The board on claude.ai keeps the link.
FONTS = os.path.join(H, "..", "..", "design", "media", "fonts")
for f in ["Doto-Variable.ttf", "Michroma-Regular.ttf", "OFL-Doto.txt", "OFL-Michroma.txt"]: shutil.copyfile(os.path.join(FONTS, f), os.path.join(R, f))
page = open(os.path.join(H, "spin.html"), encoding="utf8").read()
link = page[page.index('<link rel="stylesheet" href="https://fonts.googleapis.com'):]; link = link[:link.index(">") + 1]
local = ('<style>@font-face { font-family: "Doto"; src: url("Doto-Variable.ttf") format("truetype"); font-weight: 100 900; font-display: block; } '
         '@font-face { font-family: "Michroma"; src: url("Michroma-Regular.ttf") format("truetype"); font-display: block; }</style>')
open(os.path.join(R, "index.html"), "w", encoding="utf8").write(page.replace(link, local, 1))
shutil.copyfile(os.path.join(H, "face.js"), os.path.join(R, "face.js"))
print("readers/lathe/index.html")
