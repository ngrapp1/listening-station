# Builds the round-2 pixel boards: python docs/dots-2/build.py   (shell.html + signal.js + lib.js + b<N>.js -> <id>.html)
import os, json
H = os.path.dirname(os.path.abspath(__file__)); r = lambda f: open(os.path.join(H, f), encoding="utf8").read()
BOARDS = [("b1", "instruments", "Pixel Instruments", "Pixel instruments", "Six studies where single pixels carry exact measurements: the samples' own bits, the stereo image, the key, the level, and a test card for the TV itself."),
          ("b2", "light", "Pixel Light", "Pixel light and material", "Six studies where whole pixels behave like physical things: glints on a record, engraved lines, contour maps, shadows of pins, slits of light, and three kinds of grain."),
          ("b3", "type", "Pixel Type", "Pixel type and time", "Six studies of letters, figures and clocks built from whole pixels, from one pixel per millisecond to a chart that tells you how far away you are sitting."),
          ("b4", "systems", "Pixel Systems", "Pixel systems and growth", "Six studies where pixels follow rules over time and the music sets the rule, the seed or the temperature."),
          ("b5", "alchemy", "Pixel Alchemy", "Pixel alchemy", "Six studies that put together things that should not belong: sound as a picture, colour from three pure primaries, a minute hand made of two combs, statistics done by gravity."),
          ("b6", "perception", "Pixel Perception", "Pixel perception", "Six studies about what the eye does with pixels: one lit pixel in 8.3 million, a message only visible at the screen, a song folded into a square, the same pixels rearranged."),
          ("b0", "round1", "Pixel Dots Round One", "Round 1 studies, now with true black", "The six studies from the first board, unchanged except that they follow the true-black switch.")]
SHORT = {"b1": "Instruments", "b2": "Light", "b3": "Type", "b4": "Systems", "b5": "Alchemy", "b6": "Perception", "b0": "Round 1"}
up = os.path.join(H, "urls.json")
urls = json.load(open(up)) if os.path.exists(up) else {}
for f, bid, title, h1, lede in BOARDS:
    if not os.path.exists(os.path.join(H, f + ".js")): continue
    nav = " · ".join(f"<b>{SHORT[x[0]]}</b>" if x[0] == f else (f'<a href="{urls[x[1]]}" data-b="{x[1]}" target="_blank" rel="noopener">{SHORT[x[0]]}</a>' if x[1] in urls else f"<span>{SHORT[x[0]]}</span>") for x in BOARDS)
    s = r("shell.html").replace("/*TITLE*/", title).replace("/*H1*/", h1).replace("/*LEDE*/", lede).replace("/*NAV*/", nav)
    s = s.replace("/*SCRIPTS*/", f'const BOARD = "{bid}";\n' + r("signal.js") + "\n" + r("lib.js") + "\n" + r(f + ".js"))
    open(os.path.join(H, bid + ".html"), "w", encoding="utf8").write(s); print(bid + ".html")
