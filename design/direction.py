# The consolidated Highcraft direction: the reference board distilled to what
# is being built, with redundant directions merged. Rebuild after verdicts:
#   python design/direction.py   ->  design/direction/index.html (+ img/)
import html
import os

import concepts as C

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "direction", "index.html")
BY = {c["key"]: c for c in C.CONCEPTS}
e = html.escape


def sketch(key, st=0):
    c = BY[key]; s = C.S("#e7e6e2")
    try:
        c["draw"](s, st)
    except TypeError:
        c["draw"](s)
    return s.svg().replace('class="thumb', 'class="sk')


def img(name, alt):
    return f'<img src="img/{name}.webp" alt="{e(alt)}" loading="lazy">'


def chips(items, cls="from"):
    return "".join(f'<span class="chip {cls}">{e(i)}</span>' for i in items)


def direction(name, line, visual, merged, details, status=None):
    st = f'<span class="status">{e(status)}</span>' if status else ""
    lis = "".join(f"<li>{d}</li>" for d in details)
    return f'''<article class="plate">
  <figure>{visual}</figure>
  <div class="txt">
    <h4>{e(name)}{st}</h4>
    <p class="line">{e(line)}</p>
    <ul>{lis}</ul>
    <div class="merged"><span class="lbl">Merges</span>{chips(merged)}</div>
  </div>
</article>'''


def section(id_, num, title, intro, body):
    return f'''<section id="{id_}">
  <header class="sh"><span class="no">{num}</span><h2>{e(title)}</h2></header>
  <p class="intro">{intro}</p>
  {body}
</section>'''


def strip(*imgs):
    return '<div class="strip">' + "".join(img(n, a) for n, a in imgs) + "</div>"


def keeps_list(rows):
    return '<dl class="kv">' + "".join(f"<dt>{e(k)}</dt><dd>{v}</dd>" for k, v in rows) + "</dl>"


# ---------------------------------------------------------------- content
PILLARS = [
    ("Objects designed, not decorated", "Highcraft meets the 1970s space age: Rams and Braun, Jensen's Beogram, Brionvega, Revox, Technics SL-10, Teenage Engineering, 2001 and Vitra's science fiction. Every part has a job; craft shows in fasteners, engraving, machining and finish."),
    ("The album as its medium", "The display shows a reader holding the album on a physical medium: vinyl, MiniDisc, CD, cassette. The media are measured from real objects; the readers are invented from your references."),
    ("True and specific", "Modes reveal real facts about the music and your listening (its structure, its people, its place, your history with it). No decorative metaphors. Missing data falls back to a complete-looking screen."),
    ("Calm at the scale of a wall", "Slow time (nothing on the beat), never empty, mini-LED aware, a designed Night. A 50-inch TV in a dim room, read from an armchair."),
    ("Crossed freely, judged on the TV", "Readers combine forms, materials, light and mechanisms from anywhere on the board. Ideas are argued as concept cards first; only keeps are modelled, then judged at 4K from the chair."),
]


def build():
    parts = []
    # 1 the direction
    pil = "".join(f'<div class="pillar"><h3>{e(t)}</h3><p>{e(d)}</p></div>' for t, d in PILLARS)
    parts.append(section("direction", "1", "The direction",
        "What the board has converged on after 27 versions, roughly 300 verdicts and five concept sprints. Five ideas carry everything below.",
        f'<div class="pillars">{pil}</div>'))

    # 2 the app
    app = '''<div class="arch">
  <div class="col"><h3>Readers</h3><p>The album as its medium, held by a reader. Each reader carries a screen with five modes: Now playing, Meters, Scope, Spectrogram, Loudness.</p><p class="tags">Turntable · MiniDisc · CD · Cassette · more by merit</p></div>
  <div class="col"><h3>Now playing</h3><p>The track and album as information, in the type and screen languages you kept.</p><p class="tags">Label · Liner · Grain</p></div>
  <div class="col"><h3>Enhanced</h3><p>Modes built on the listening itself: what the music is made of, who made it and where, and your history with it.</p><p class="tags">Anatomy · Provenance · Your listening · Long exposure · Verse</p></div>
  <div class="span">Across all three: <b>Nocturne</b>, the designed late-night and idle state; <b>editions</b> earned by your listening; <b>themes</b> that fill material roles; the Surface Dial moving within and across sections.</div>
</div>'''
    parts.append(section("app", "2", "The app", "Three sections, one navigation model (owner, 8 October 2026; PLAN.md §5, Phase 3).", app))

    # 3 readers
    tt = "".join([
        direction("Instrument", "The turntable as a fine watch movement: the tonearm is the retrograde hand over an engraved scale of the side's tracks.",
                  sketch("t_grand", 0), ["Grand complication", "Complication", "Astrolabe", "Orrery", "Comb"],
                  ["Two VU subdials, one power-reserve arc for time left on the side, an aperture for side and screen modes.",
                   "Night is watch lume on indices, hands and arm tip; Lit is engine-turned silver in one soft key.",
                   "Every watch element must do a turntable job; no costume.",
                   "Cost: the most modelling of the candidates (about two days)."], "Candidate"),
        direction("Stone and line", "Polished stone, one graduated brass line through the spindle, a linear carriage that travels it.",
                  sketch("t_meridian", 0), ["Meridian", "Observatory", "Cantilever", "Crater's gantry", "Lantern (face-on)"],
                  ["Graduations at the real radii where each track begins; the carriage's position is the side's progress.",
                   "Observatory adds one engraved ring of track names and two flush VU windows: the bridge to Instrument.",
                   "Night is the line lit from a slot in the stone. Lowest cost; the linear arm already exists."], "Candidate"),
        direction("Plate", "The original anchor, made with the craft it lacked, with a ring of light for Night.",
                  sketch("t_halo", 1), ["Halo plate", "Halo", "Plate", "Nothing Turntable", "Terrazzo", "Cobalt", "Toybox"],
                  ["Platter left, pivoted arm upper right, pill dot matrix and dial: the familiar layout with real detail (bearing plate, engraved scale, layered frosted acrylic).",
                   "The Terrazzo, Cobalt and Toybox readers become themes of this plate, not separate designs.",
                   "Best fit with existing code; the open question is whether it is now too conventional."], "Candidate"),
    ])
    tt_note = '<p class="note">Broadside (the plinth as a reflective-display poster) has no verdict yet; its idea lives on in the Now playing type system. <b>Decision pending:</b> one of Instrument, Stone and line, or Plate becomes the Phase 1 model.</p>'
    md = "".join([
        direction("Fold", "One sheet of anodised aluminium folded once over the cartridge; its edge is the only display.",
                  sketch("foldii", 0), ["Fold", "Rangefinder", "Ledger", "Monolith", "Plate", "Slot", "Top", "Hero"],
                  ["One round window over the disc and its pressed band.",
                   "The hairline display is the album's ledger: one segment per track, filling as it plays, and a frame-counter track number.",
                   "The kept precise-metal blockouts (Monolith, Plate, Slot, Top, Hero) are this family's earlier forms."]),
        direction("Clear and layered", "Clear, tinted and frosted layers over the cartridge, carrying the screen modes and the light.",
                  sketch("lensmd", 0), ["Pane", "Glass stack", "Clear", "Glow", "Lightbox", "Tiles"],
                  ["Panes are real objects (thickness, green edges, shadows) carrying Now playing, Meters and Spectrogram.",
                   "Depth reads from shadow alone in the top-down view.",
                   "Glow and Lightbox give it Night: light passing through the layers."]),
        direction("Colour block", "One bold colour, modular blocks, oversized controls.",
                  img("r_tm", "TM reader"), ["Blocks", "TM", "Orange", "Terrazzo (MiniDisc)", "Tiles"],
                  ["A themeable family rather than a separate design: the kept single-colour objects and toy-modular references.",
                   "Keyed to your colour studies (cobalt, tangerine, toybox, signal)."]),
    ])
    cd = "".join([
        direction("Lens", "The disc seen through optics: a Fresnel lens, tinted glass, a bowl.",
                  sketch("fresnel"), ["Fresnel", "Prism", "Bowl", "Glass stack (CD)"],
                  ["The disc's real diffraction (the grating material) is the light show.",
                   "Prism's tinted glass slab with a titanium spine and phosphor scope is the most complete reader of the family."]),
        direction("Held aloft", "The disc presented by one sculptural support.",
                  sketch("pedestal"), ["Pedestal", "D-shape", "Column", "Pocket"],
                  ["A single cast arm or clamp; nothing else touches the disc.",
                   "D-shape and Pocket bring the screen beside it (track list, spectrum)."]),
        direction("Type and orbit", "The disc as a typographic or celestial element.",
                  sketch("specimen_type"), ["Type specimen", "Poster", "Little orrery", "Jewel case"],
                  ["The disc as the O in the title, or the sun of the album's tracks.",
                   "Kept as studies; their thinking feeds the Now playing modes (Label, Grain) and the Turntable Instrument."]),
    ])
    cs = "".join([
        direction("Movement", "A cassette transport finished like a fine watch movement; the capstan flywheel is the balance.",
                  sketch("movementii", 0), ["Movement", "Reel wheel", "Reel-out"],
                  ["Every visible part is a real transport part; only the finish is horological (perlage, Côtes de Genève, jewels, blued screws).",
                   "Hubs turn at v/r, the flywheel constant: the real physics is the motion."]),
        direction("Porcelain", "White ceramic and a glass lens; the music glows through as a lithophane.",
                  sketch("lithophane", 0), ["Lithophane", "Ceramic", "Glass stack (cassette)"],
                  ["Screen modes without a screen: the spectrogram as soft light through 2 mm porcelain.",
                   "Plain porcelain when paused."]),
        direction("Spine and colour", "Typography and bold colour from your cassette references.",
                  img("r_salmon", "Salmon reader"), ["Spine", "Gradient", "Recorder", "Salmon", "Sampler", "Silver", "Deck", "Pioner", "Ringdeck"],
                  ["The kept cassette readers are colour and layout references for themes of the two directions above.",
                   "Spine's scaled-up typography carries into the Now playing modes."]),
    ])
    rd = (f'<h3 class="sub">Turntable · the Phase 1 gate</h3>{tt}{tt_note}'
          f'<h3 class="sub">MiniDisc</h3>{md}<h3 class="sub">CD</h3>{cd}<h3 class="sub">Cassette</h3>{cs}'
          + strip(("r_halo", "Halo"), ("r_crater", "Crater"), ("r_lantern", "Lantern"), ("r_prism", "Prism"), ("r_bowl", "Bowl"), ("r_lightbox", "Lightbox"), ("r_silver", "Silver"), ("r_sampler", "Sampler"))
          + '<p class="caption">Kept reader blockouts that fed these directions: Halo, Crater, Lantern, Prism, Bowl, Lightbox, Silver, Sampler.</p>')
    parts.append(section("readers", "3", "Readers",
        "Over 60 blockouts and 70 concept cards, merged by idea. Each direction lists the keeps it absorbs; the rest are themes or earlier forms of it.", rd))

    # 4 media and editions
    media = (strip(("md_hero", "MiniDisc"), ("md_gold", "MiniDisc, gold edition"), ("cassette", "Cassette"), ("cd", "CD"))
             + keeps_list([
                 ("Built at fidelity", "MiniDisc (72 × 68 mm, shutter, hub plate), cassette (IEC 60094, hubs 42.5 mm apart, packs by area), CD (120 mm, jewel case), 12-inch record (turned profile, pressed label). Measured from photographs; glTF in public/models."),
                 ("Kept formats", "MiniDisc, CD, cassette, vinyl; candidates by merit: floppy, SD, UMD, VMU, Game Pak, Mini CD. Dropped: Zip, DAT, DCC, Memory Stick, Switch card, CompactFlash."),
                 ("The pressed disc", "An album's disc is pressed only as far as its length: the recorded band ends at its radius with a ring at each track gap, coloured by the real grating at 1.6 µm. No two albums look alike."),
                 ("Editions", "Your listening sets the tier (basic, premium, gold). MiniDisc keeps: crystal, ring and sparkle shells; window shapes (teardrop, porthole, pill, octagon, D); pearl and hologram; Music Jack gold and soft-touch gold; four shutter finishes. Dropped: shattered chrome."),
                 ("Vinyl pressings", "The artwork picks the variant (solid, translucent, marble, splatter and more); the edition tier unlocks it."),
                 ("Study types kept", "Art placement, colourway from the cover, insertion, collection. Dropped: packaging."),
             ]))
    parts.append(section("media", "4", "Media and editions", "The one place where real-world accuracy is the rule.", media))

    # 5 modes
    modes = "".join([
        direction("Label", "The record's centre label filling the screen; a thin run-out ring fills with the side.", sketch("m_label", 0), ["Label", "Broadside"],
                  ["Real data only on the rim (label, year, catalogue).", "Never rotates; stays legible."], "Now playing"),
        direction("Liner", "A booklet spread: cover left, track list and credits right.", sketch("m_liner", 0), ["Liner", "Colophon", "Specimen sheet"],
                  ["Credits from MusicBrainz; a complete-looking fallback without them."], "Now playing"),
        direction("Grain", "One grain-printed poster per track from the cover.", sketch("m_grain", 0), ["Grain", "Poster"],
                  ["Soft fields suit the mini-LED; grain stable and pixel-aligned."], "Now playing"),
        direction("Anatomy", "What the track is made of, in four lenses: form, effort, harmony, arrangement.", sketch("m_score", 1),
                  ["Score", "Profile", "Key", "Parts"],
                  ["Score: sections as a graphic score. Profile: loudness as a stage profile. Key: the circle of fifths with confidence shown. Parts: voice, drums, bass and other as lanes.",
                   "One mode with four lenses rather than four modes: they share the analysis cache and the timeline.",
                   "Parts needs a temporary local capture and background separation (opt-in)."], "Enhanced · consolidated"),
        direction("Provenance", "Who made it and where.", sketch("m_atlas", 0), ["Atlas", "Personnel"],
                  ["The artist's city as an engraved map plate; the people on the track and where else you have heard them.",
                   "MusicBrainz areas and relationships; Discography and Itinerary were dropped."], "Enhanced · consolidated"),
        direction("Your listening", "Your history with the music, tonight and over the year.", sketch("m_almanac", 0), ["Almanac", "Set list"],
                  ["Almanac reads months (plays, first heard, edition milestones); Set list reads tonight.",
                   "Built on the local play log, never sent anywhere. Shelf and Archive were dropped."], "Enhanced · consolidated"),
        direction("Long exposure", "The album photographed as one long exposure while you listen.", sketch("m_exposure", 1), ["Long exposure"],
                  ["One print per album session from the spectrum; slow by nature."], "Enhanced"),
        direction("Verse", "The words, one line at a time, set like a poem.", sketch("m_verse", 0), ["Verse"],
                  ["Synced lyrics from LRCLIB (open, no login); the title when there are none."], "Enhanced"),
        direction("Nocturne", "What the screen becomes late at night: almost nothing.", sketch("m_nocturne", 1), ["Nocturne", "Idle dimming", "Night light"],
                  ["Detail recedes in a fixed order with room light and the hour; one ring and the title remain, never black."], "Everywhere"),
    ])
    parts.append(section("modes", "5", "Modes",
        "Twenty-two mode concepts across two sprints, merged where they share data and purpose. Enhanced modes become five; Anatomy, Provenance and Your listening each absorb several kept cards.", modes))

    # 6 language
    lang = keeps_list([
        ("Materials", "Machined silver and bead-blasted titanium, graphite, chrome for moving parts, glazed ceramic, pearl, metal-flake, soft-touch with gold, tinted and frosted glass, deco lacquer (orange, royal blue). Dropped: plain clear acrylic as a body."),
        ("Light", "Lit: one large soft key, broad gradients, sharp highlights on chamfers, tight contact shadows; raking light for engraving, a showroom strip for reflections. Night: body near black, light carried by a few marks (lume, a ring, a line). Kept: raking, strip, rim, window, wall, kissa, night, inner, acrylic glow, split. Dropped: day cycle."),
        ("Colour", "The instrument stays neutral; one accent recurs (orange). Colour from the album lives in the media, the pressings and Night rings. Themes fill roles (body metal, accent metal, polished parts, glass, screen ink, emissive, ground, controls, trim, grille). Fourteen palettes kept; Fintech and Neige dropped."),
        ("Screens", "Four languages, all kept: emitting dots (phosphor, dot matrix, pill, amber terminal, OLED), reflective (reflective LCD, graphic LCD, tape), glass (glass widgets, line glyphs), print (grain, plates, liner, album and V maps, cards, modules, session). Dropped: VFD, labelled tiles, media window, vitals."),
        ("Motion", "Soft and precise, physical models, slow time scale. Kept: soft, precise, insert. Dropped: kinetic, mechanical. Track changes are one thing moving at a time."),
        ("Type", "Like a record label: one family, two weights, a strict grid, sized from the viewing distance. Mono for what instruments display; one large line per screen."),
        ("Craft", "Every surface designed twice: for the chair (silhouette, one light shape, one line) and for walk-up (run-out inscriptions, engraved scales, grain). No banding (16-bit, dither), grids pixel-aligned, 4K at 144 Hz with HDR used for real highlights only."),
    ])
    parts.append(section("language", "6", "Language", "The visual system every reader and mode draws from.", lang))

    # 7 references
    refs = keeps_list([
        ("Canon", "Dieter Rams and Braun · Jacob Jensen's Beogram · Brionvega (Algol, Totem) · Revox and Studer · Technics SL-10 · 2001: A Space Odyssey · Vitra's Science Fiction Design"),
        ("Today", "Teenage Engineering (OP-1 field, TP-7, K.O. II) · PP-1 · Teleavia P111 · GRID sound wall · LUMOS · NETIC · Orion and ENSA P1 (Dubrovin) · SYITREN · Vivia · Pro-Ject VT-E"),
        ("Your folders", "The Nothing Turntable (the anchor) · modular toys and blocks · players in clear shells · single-colour deco objects · tinted glass and translucent materials · acrylic glow · retro apparatus renders · media as album art (MiniDisc, CD, floppy, cartridges)"),
        ("Panels and screens", "Designnina panels · the oscilloscope · monome · widget grids · readouts and icons · glass interfaces · Brink · Playdate · seven-segment · the Swiss railway clock"),
        ("Places", "JAÇ Hifi Café · MOGO hi-fi bar: dim, quiet, the record leads"),
        ("Left behind", "Glowing single-colour moods (McIntosh, Analog Dreams), nixie and VFD glow, flip and split-flap motion, car dashboards (Citroën), the Discman and CD-72 era, kissa nostalgia props."),
    ])
    parts.append(section("references", "7", "Reference canon", "The kept references, grouped. The live board keeps all of them with images and notes.", refs))

    # 8 learned
    learned = keeps_list([
        ("From the drops", "Real-product mimicry reads as boring · decorative metaphors (watch dial, night sky, harmonograph, framed print) lose to true information · light used as a clock was dropped every time · craft props and wood · game handhelds and car dashboards · novelty mechanics (exploded views, belts, dispensers, carousels)."),
        ("How we work", "Concept sprints first: fewer, argued cards with two-state sketches, built on the keeps. Studies are sketches; keeps are rebuilt at fidelity. Details are measured from real objects, never invented. Visual judgement is yours, on the TV from the chair."),
        ("Next", "Choose the Turntable direction for Phase 1, model it, then finish Phase 1's checks. After that: listening data (analysis cache, play log, metadata), modes and control, the other readers with editions, enhanced modes."),
    ])
    parts.append(section("learned", "8", "What the verdicts taught", "The patterns behind roughly 300 keep and drop decisions.", learned))
    return "\n".join(parts)


CSS = """
/* Layout: an instrument maker's specification book; index rail left, plates right. */
:root{
  --ground:#e9eaec; --paper:#f6f6f5; --ink:#141517; --muted:#62656b; --rule:#cfd1d5; --accent:#d9531e; --chip:#dfe1e4;
  --display:"Archivo",ui-sans-serif,system-ui,sans-serif; --body:"IBM Plex Sans",ui-sans-serif,system-ui,sans-serif; --mono:"IBM Plex Mono",ui-monospace,monospace;
}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--ground:#111214;--paper:#18191c;--ink:#e9eaec;--muted:#9a9da3;--rule:#2b2d31;--accent:#f0703a;--chip:#222428;color-scheme:dark}}
:root[data-theme="dark"]{--ground:#111214;--paper:#18191c;--ink:#e9eaec;--muted:#9a9da3;--rule:#2b2d31;--accent:#f0703a;--chip:#222428;color-scheme:dark}
*{box-sizing:border-box}
body{background:var(--ground);color:var(--ink);font:400 16px/1.6 var(--body);padding-inline:16px}
.page{max-width:1240px;margin:0 auto;padding-block:48px 96px;display:grid;grid-template-columns:200px minmax(0,1fr);gap:48px}
nav.rail{position:sticky;top:env(safe-area-inset-top,0px);align-self:start;padding-top:8px;font:500 12px/1.4 var(--mono);text-transform:uppercase;letter-spacing:.06em}
nav.rail a{display:flex;gap:10px;color:var(--muted);text-decoration:none;padding:6px 0;border-top:1px solid var(--rule)}
nav.rail a:hover,nav.rail a:focus-visible{color:var(--ink);outline:none}
nav.rail a span{color:var(--accent);min-width:1.2em}
header.top{grid-column:1/-1;display:grid;gap:14px;border-bottom:2px solid var(--ink);padding-bottom:28px}
.eyebrow{font:500 12px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
h1{font:700 clamp(40px,7vw,84px)/.95 var(--display);font-stretch:112%;letter-spacing:-.02em;margin:0;text-wrap:balance}
h1 em{font-style:normal;color:var(--accent)}
.lede{max-width:68ch;color:var(--muted);font-size:18px;margin:0}
main{min-width:0;display:grid;gap:72px}
section{display:grid;gap:22px}
.sh{display:flex;align-items:baseline;gap:14px;border-top:1px solid var(--ink);padding-top:12px}
.sh .no{font:600 14px var(--mono);color:var(--accent)}
h2{font:700 30px/1.1 var(--display);font-stretch:108%;margin:0;letter-spacing:-.01em}
.intro{max-width:70ch;color:var(--muted);margin:0}
h3.sub{font:600 12px var(--mono);text-transform:uppercase;letter-spacing:.08em;color:var(--muted);margin:18px 0 0}
.pillars{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:1px;background:var(--rule);border:1px solid var(--rule)}
.pillar{background:var(--paper);padding:20px}
.pillar h3{font:700 18px/1.2 var(--display);margin:0 0 8px}
.pillar p{margin:0;color:var(--muted);font-size:14.5px}
.arch{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
.arch .col{background:var(--paper);border-top:3px solid var(--ink);padding:18px}
.arch .col:first-child{border-top-color:var(--accent)}
.arch h3{font:700 20px var(--display);margin:0 0 6px}
.arch p{margin:0 0 8px;font-size:14.5px;color:var(--muted)}
.arch .tags{font:500 12px var(--mono);color:var(--ink);margin:0}
.arch .span{grid-column:1/-1;font-size:14.5px;color:var(--muted);border:1px dashed var(--rule);padding:12px 16px}
.plate{display:grid;grid-template-columns:minmax(0,320px) minmax(0,1fr);gap:22px;background:var(--paper);padding:18px;border-left:3px solid var(--rule)}
.plate figure{margin:0}
.plate figure svg,.plate figure img{width:100%;height:auto;display:block;border-radius:2px;aspect-ratio:4/3;object-fit:cover}
.plate figure svg.sk.wide{aspect-ratio:16/9}
.plate h4{font:700 22px/1.15 var(--display);margin:0 0 4px;display:flex;flex-wrap:wrap;align-items:baseline;gap:10px}
.status{font:500 11px var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--accent);border:1px solid var(--accent);padding:2px 6px}
.line{margin:0 0 8px;font-size:16px}
.plate ul{margin:0 0 10px;padding-left:18px;color:var(--muted);font-size:14.5px}
.plate li{margin:3px 0}
.merged{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.lbl{font:500 11px var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin-right:4px}
.chip{font:500 12px var(--mono);background:var(--chip);padding:3px 8px}
.note{margin:0;padding:12px 16px;border:1px solid var(--accent);font-size:14.5px}
.strip{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:8px}
.strip img{width:100%;aspect-ratio:1;object-fit:cover;display:block;background:var(--chip)}
.caption{margin:0;font:500 12px var(--mono);color:var(--muted)}
dl.kv{display:grid;grid-template-columns:180px minmax(0,1fr);margin:0;border-top:1px solid var(--rule)}
dl.kv dt{font:600 13px var(--mono);text-transform:uppercase;letter-spacing:.05em;padding:12px 0;border-bottom:1px solid var(--rule)}
dl.kv dd{margin:0;padding:12px 0;border-bottom:1px solid var(--rule);color:var(--muted);max-width:75ch}
footer{grid-column:1/-1;font:500 12px var(--mono);color:var(--muted);border-top:1px solid var(--rule);padding-top:16px}
footer a{color:var(--ink)}
@media (max-width:1100px){.pillars{grid-template-columns:repeat(2,minmax(0,1fr))}.pillars .pillar:last-child{grid-column:1/-1}}
@media (max-width:900px){.page{grid-template-columns:minmax(0,1fr)}nav.rail{position:static;display:flex;flex-wrap:wrap;gap:4px 14px}nav.rail a{border:0;padding:2px 0}.arch{grid-template-columns:minmax(0,1fr)}.plate{grid-template-columns:minmax(0,1fr)}dl.kv{grid-template-columns:minmax(0,1fr)}.pillars{grid-template-columns:minmax(0,1fr)}dl.kv dt{border-bottom:0;padding-bottom:0}}
@media (prefers-reduced-motion:reduce){*{scroll-behavior:auto}}
"""

NAV = [("direction", "The direction"), ("app", "The app"), ("readers", "Readers"), ("media", "Media and editions"), ("modes", "Modes"),
       ("language", "Language"), ("references", "Reference canon"), ("learned", "What the verdicts taught")]

if __name__ == "__main__":
    nav = "".join(f'<a href="#{i}"><span>{n + 1}</span>{e(t)}</a>' for n, (i, t) in enumerate(NAV))
    page = f'''<title>Highcraft Direction</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,500..800&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@500;600&display=swap" rel="stylesheet">
<style>{CSS}</style>
<div class="page">
<header class="top">
  <span class="eyebrow">Listening Station · consolidated reference board · 10 October 2026</span>
  <h1>Highcraft <em>×</em> the 1970s space age, distilled</h1>
  <p class="lede">The reference board, merged into the direction being built. Redundant concepts are folded into single directions, each listing what it absorbs. The live board stays the working surface for new studies and verdicts; this page is the summary to build from.</p>
</header>
<nav class="rail" aria-label="Sections">{nav}</nav>
<main>
{build()}
</main>
<footer>Source of truth for verdicts and images: the Highcraft Reference Board. Rebuilt from design/direction.py.</footer>
</div>'''
    open(OUT, "w", encoding="utf-8").write(page)
    print(OUT, len(page) // 1024, "KB")
