# The Phase 1 Turntable (Plate) review on the reference board: one study card
# per model version, newest first, with the Lit and Night stills (Cycles and
# EEVEE) uploaded as board assets. Ids come from design/renders/plate/assets.json:
#   {"v1": {"note": "...", "lit_cycles": "<asset id>", "night_cycles": ..., "lit_eevee": ..., "night_eevee": ...}}
#   python design/plate_board.py
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(HERE, "reference-board.html")
ASSETS = os.path.join(HERE, "renders", "plate", "assets.json")
START, END = "<!-- plate:start -->", "<!-- plate:end -->"
SHOTS = (("lit_cycles", "Lit · Cycles"), ("night_cycles", "Night · Cycles"), ("lit_eevee", "Lit · EEVEE"), ("night_eevee", "Night · EEVEE"))


def card(v, a):
    imgs = "".join(f'<a href="/_blob/{a[k]}" target="_blank"><img class="render" src="/_blob/{a[k]}" alt="Plate {v}, {t}" loading="lazy"></a>' for k, t in SHOTS if k in a)
    return f'''      <div class="card study plate-card" data-sid="plate-{v}">
        <div class="plate-shots">{imgs}</div>
        <h3>Plate · {v}</h3>
        <ul><li>{a.get("note", "")}</li></ul>
        <div class="meta">Lit, Night; Cycles (final light) and EEVEE (real time, closer to the app). Click a still for full 4K. The model: design/renders/plate/plate.blend, set to EEVEE.</div>
        <div class="verdict"><button data-sv="keep" disabled>Keep</button><button data-sv="drop" disabled>Drop</button></div>
        <textarea class="study-note note-in" rows="1" placeholder="Your note: what to change" disabled></textarea>
      </div>'''


def section(data):
    cards = "\n".join(card(v, data[v]) for v in sorted(data, reverse=True))
    return f'''{START}
  <section>
    <div class="sechead">
      <h2 id="plate">Phase 1 Turntable · Plate</h2>
      <p>The chosen Turntable (15 October 2026): a precise white plate, a frosted ring lit from below in the album colour. Judge it full screen on the TV from the chair; keep, or say what to change.</p>
    </div>
    <div class="grid studies">
{cards}
    </div>
  </section>
<style>.plate-card{{grid-column:1/-1}}.plate-shots{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}}@media (max-width:700px){{.plate-shots{{grid-template-columns:minmax(0,1fr)}}}}</style>
{END}
'''


if __name__ == "__main__":
    b = open(BOARD, encoding="utf-8").read()
    block = section(json.load(open(ASSETS, encoding="utf-8")))
    if START in b:
        b = b[:b.index(START)] + block + b[b.index(END) + len(END) + 1:]
    else:
        b = b.replace("<!-- intake:start -->", block + "<!-- intake:start -->", 1)
        b = b.replace('<nav class="jump mono">', '<nav class="jump mono"><a href="#plate">Plate</a>', 1)
        b = b.replace('const OPEN_BY_DEFAULT = new Set(["intake",', 'const OPEN_BY_DEFAULT = new Set(["plate", "intake",', 1)
    open(BOARD, "w", encoding="utf-8").write(b)
    print("plate section:", len(json.load(open(ASSETS, encoding="utf-8"))), "versions")
