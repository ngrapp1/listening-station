# Builds the round-4 pixel boards: python docs/dots-4/build.py
# Round 2's shell, signal.js and lib.js are reused as they are (read from docs/dots-2); this round adds colour.js and c<N>.js.
import os, json
H = os.path.dirname(os.path.abspath(__file__)); D2 = os.path.join(H, "..", "dots-2"); D3 = os.path.join(H, "..", "dots-3")
r = lambda d, f: open(os.path.join(d, f), encoding="utf8").read()
BOARDS = [("x1", "consume", "Pixel Consume", "Consume", "Six studies where the cover is material and the song does something irreversible to it: burns it, melts it, brings it down, shakes it into sand figures, sets its colours at war, and buries it under the evening's other covers."),
          ("x2", "extremes", "Pixel Extremes", "Extremes", "Six studies that each push one thing as far as it goes: a blazing negative, a total eclipse per song, a wall of 144 pixels, a tunnel of covers, a pane that shatters on every hit, and the raw waveform tearing the picture.")]
SHORT = {"x1": "Consume", "x2": "Extremes"}
shell = r(D2, "shell.html")
def rep(a, b):
    global shell
    assert a in shell, a
    shell = shell.replace(a, b)
rep('<button id="blackBtn" aria-pressed="true"><kbd>B</kbd>True black</button>', '<button id="blackBtn" aria-pressed="true"><kbd>B</kbd>True black</button>\n    <button id="colBtn"><kbd>C</kbd><span>Colour</span></button><span id="sw" class="bar" aria-label="The cover\'s colours"></span>')
rep('else if (k === "m") measure();', 'else if (k === "m") measure(); else if (k === "c") nextCol();')
rep("setBlack(v); $(", "setBlack(v); tint(); $(")
rep("setBlack(true); show(0); setSpeed(1);", 'setBlack(true); show(0); setSpeed(1); colLabel(); $("colBtn").onclick = nextCol;')
rep("off, the ground is the dark grey of round 1.", "off, the ground is a very dark tint of the cover. <b>C</b> changes where the colour comes from: the album cover of what is playing (live audio only), six made-up test covers, or round 2's inks; the five swatches are the colours taken from it.")
rep("docs/dots-2/verdicts.md", "docs/dots-4/verdicts.md")
up = os.path.join(H, "urls.json")
urls = json.load(open(up)) if os.path.exists(up) else {}
for f, bid, title, h1, lede in BOARDS:
    if not os.path.exists(os.path.join(H, f + ".js")): continue
    nav = " · ".join(f"<b>{SHORT[x[0]]}</b>" if x[0] == f else (f'<a href="{urls[x[1]]}" data-b="{x[1]}" target="_blank" rel="noopener">{SHORT[x[0]]}</a>' if x[1] in urls else f'<a href="{x[1]}.html" data-b="{x[1]}">{SHORT[x[0]]}</a>') for x in BOARDS)
    s = shell.replace("/*TITLE*/", title).replace("/*H1*/", h1).replace("/*LEDE*/", lede).replace("/*NAV*/", nav)
    s = s.replace("/*SCRIPTS*/", f'const BOARD = "{bid}";\n' + r(D2, "signal.js") + "\n" + r(D2, "lib.js") + "\n" + r(D3, "colour.js") + "\n" + r(H, "extreme.js") + "\n" + r(H, f + ".js"))
    open(os.path.join(H, bid + ".html"), "w", encoding="utf8").write(s); print(bid + ".html")
