# Builds the round-5 pixel boards: python docs/dots-5/build.py   (round 2's shell, signal.js and lib.js + common.js + y<N>.js -> <id>.html)
import os, json
H = os.path.dirname(os.path.abspath(__file__)); D2 = os.path.join(H, "..", "dots-2")
r = lambda d, f: open(os.path.join(d, f), encoding="utf8").read()
BOARDS = [("y1", "spiral", "Pixel Spiral", "The spiral, deeper", "One pixel is one moment, laid in a groove: the whole evening, two channels, the spectrum across the groove, and a strobe that makes the beat stand still."),
          ("y2", "phosphor", "Pixel Phosphor", "The phosphor, deeper", "One pixel is one grain of phosphor: a two-layer radar phosphor, a tube that burns in, the sound drawn against itself, and a radar sweep."),
          ("y3", "pinhole", "Pixel Pinhole", "The pinhole plate, deeper", "One pixel is one hole: drilled by the song, drilled at an angle, filled with a coloured gel, or in a speaker grille."),
          ("y4", "record", "Pixel Record", "The record, deeper", "One pixel is one facet of the vinyl: twelve lamps for twelve notes, grooves worn by the needle, dust, and one groove under a microscope."),
          ("y5", "together", "Pixel Together", "Together", "Instruments made from two or three of the four that landed: a phosphor groove, a music-box disc, a record with the scope in its label, a plate over the scope."),
          ("y6", "objects", "Pixel Objects", "New objects, same principle", "Real things made of separate parts, one part per pixel: a flip-disc sign, an hourglass, a piano roll, a pin-art toy."),
          ("y7", "improvisers", "Pixel Improvisers", "Improvisers", "Studies that remember what the song did and use it to decide what comes next: a map of its repetitions that guesses ahead, a pen that learns its harmony, a canon, a groove that forecasts the rest of the song."),
          ("y8", "typeset", "Pixel Typeset", "Type", "Letters that exist only as the sum of many separate things, each from a real precedent: falling drops, clock hands, a sundial, ripening fruit.")]
SHORT = {"y1": "Spiral", "y2": "Phosphor", "y3": "Pinhole", "y4": "Record", "y5": "Together", "y6": "Objects", "y7": "Improvisers", "y8": "Type"}
shell = r(D2, "shell.html").replace("docs/dots-2/verdicts.md", "docs/dots-5/verdicts.md")
up = os.path.join(H, "urls.json"); urls = json.load(open(up)) if os.path.exists(up) else {}
for f, bid, title, h1, lede in BOARDS:
    if not os.path.exists(os.path.join(H, f + ".js")): continue
    nav = " · ".join(f"<b>{SHORT[x[0]]}</b>" if x[0] == f else (f'<a href="{urls[x[1]]}" data-b="{x[1]}" target="_blank" rel="noopener">{SHORT[x[0]]}</a>' if x[1] in urls else f'<a href="{x[1]}.html" data-b="{x[1]}">{SHORT[x[0]]}</a>') for x in BOARDS)
    s = shell.replace("/*TITLE*/", title).replace("/*H1*/", h1).replace("/*LEDE*/", lede).replace("/*NAV*/", nav)
    s = s.replace("/*SCRIPTS*/", f'const BOARD = "{bid}";\n' + r(D2, "signal.js") + "\n" + r(D2, "lib.js") + "\n" + r(H, "common.js") + "\n" + r(H, f + ".js"))
    open(os.path.join(H, bid + ".html"), "w", encoding="utf8").write(s); print(bid + ".html")
