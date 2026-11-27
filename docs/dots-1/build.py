# Builds docs/dots-1/index.html from page.html + signal.js + demos.js:  python docs/dots-1/build.py
import os
H = os.path.dirname(os.path.abspath(__file__)); r = lambda f: open(os.path.join(H, f), encoding="utf8").read()
open(os.path.join(H, "index.html"), "w", encoding="utf8").write(r("page.html").replace("/*SCRIPTS*/", r("signal.js") + "\n" + r("demos.js")))
print("index.html")
