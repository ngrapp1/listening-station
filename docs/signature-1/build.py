# Builds the signature board: python docs/signature-1/build.py
# Songs recorded from Station (node scripts/song-survey.mjs 900 --save docs/signature-1/songs) are cut to their first 90 s,
# thinned to the fields the face reads and to 60 frames a second, rounded to 2 decimals, and written to songs/<n>.jsonl; each one's cover (saved
# from Station's /art while it played) goes beside it. disc.html is the Lathe page as built (docs/dots-11/spin.html).
import os, json, glob, shutil, statistics as st
H = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(H, "songs"); OUT = os.path.join(H, "pub"); SECS = 90
KEEP = ["n", "rate", "time", "duration", "playing", "active", "peak_db", "name", "title", "artist", "album", "app", "bands", "slow", "chroma", "level", "slow_level", "key_pc", "flux", "corr", "key", "chord", "bpm", "db", "corr_s"]
def rnd(v): return round(v, 2) if isinstance(v, float) else [rnd(x) for x in v] if isinstance(v, list) else v
ORDER = json.load(open(os.path.join(H, "order.json"), encoding="utf8")) if os.path.exists(os.path.join(H, "order.json")) else None
files = sorted(glob.glob(os.path.join(S, "*.jsonl")))
if ORDER: files = [os.path.join(S, f + ".jsonl") for f in ORDER]
os.makedirs(os.path.join(OUT, "songs"), exist_ok=True)
songs = []
for i, f in enumerate(files):
    base = os.path.basename(f)[:-6]; rows = []; nn = 0
    with open(f, encoding="utf8") as fh:
        for line in fh:
            d = json.loads(line)
            if not d.get("active"): continue
            nn += 1
            if nn % 2: continue   # 60 frames a second (the disc reads ?hz=60)
            rows.append({k: (d[k] if k in ("time", "duration") else rnd(d[k])) for k in KEEP if k in d})
            if len(rows) >= SECS * 60: break
    t0 = rows[0]["time"]
    for r in rows: r["time"] = round(r["time"] - t0, 4)   # each disc starts at 0:00, its spiral from the outside
    fn = f"songs/{i + 1}.jsonl"
    open(os.path.join(OUT, fn), "w", encoding="utf8").write("\n".join(json.dumps(r, separators=(",", ":")) for r in rows) + "\n")
    art = os.path.join(S, base + ".jpg"); an = ""
    if os.path.exists(art): an = f"songs/{i + 1}.jpg"; shutil.copyfile(art, os.path.join(OUT, an))
    hart = os.path.join(H, "..", "cover-1", "art", base + ".jpg"); hn = ""   # the full-size cover (docs/cover-1), matched by eye to Windows' own
    if os.path.exists(hart): hn = f"songs/{i + 1}-full.jpg"; shutil.copyfile(hart, os.path.join(OUT, hn))
    lv = [r["level"] for r in rows]; fx = [r.get("flux", 0) for r in rows]
    cen = []
    for r in rows:
        w = sum(r["bands"]); cen.append(sum(b * k / 63 for k, b in enumerate(r["bands"])) / w if w > 0.01 else 0.3)
    bpm = st.median([r["bpm"] for r in rows if r.get("bpm")] or [0])
    q = lambda a, p: sorted(a)[min(len(a) - 1, int(p * len(a)))]
    m = {"level_p50": q(lv, .5), "level_sd": st.pstdev(lv), "cen_p50": q(cen, .5), "cen_p5": q(cen, .05), "cen_p95": q(cen, .95), "flux_mean": st.mean(fx), "flux_p95": q(fx, .95), "bpm": bpm}
    title, artist = rows[0].get("title", base), rows[0].get("artist", "")
    songs.append({"file": fn, "art": an, "hart": hn, "title": title, "artist": artist, "m": m,
                  "line": f"brightness {m['cen_p50']:.2f} ({m['cen_p5']:.2f}–{m['cen_p95']:.2f}) · loudness swing {m['level_sd']:.3f} · density {m['flux_mean']:.3f} · {bpm:.0f} BPM",
                  "row": [artist + " – " + title, f"{len(rows) / 60:.0f} s", f"{m['cen_p50']:.2f}", f"{m['cen_p5']:.2f}–{m['cen_p95']:.2f}", f"{m['level_p50']:.2f}", f"{m['level_sd']:.3f}", f"{m['flux_mean']:.3f}", f"{bpm:.0f}", "yes" if an else "no (fixed inks)"]})
    print(f"{i + 1}. {artist} - {title}: {len(rows)} frames, {os.path.getsize(os.path.join(OUT, fn)) / 1e6:.1f} MB, {m}")
json.dump([s["m"] | {"song": s["artist"] + " - " + s["title"]} for s in songs], open(os.path.join(H, "measures.json"), "w"), indent=1)
SONG_COLS = ["Song", "Length", "Brightness (median centroid)", "Brightness range (5–95 %)", "Loudness (median)", "Loudness swing (sd)", "Density (mean flux)", "Tempo", "Cover"]
CV = os.path.join(H, "..", "cover-1")
BOARDS = [("signature.html", os.path.join(H, "variants.json"), {"id": "signature-1", "title": "Song Signatures", "h1": "Every song its own signature", "art": "art", "sfin": 0,
            "lede": "Six songs recorded from Station, each replayed through the Lathe as it ships, side by side. Variant 1 is 0.3.6 as built. Variants 2 and 3 calibrate the groove's colour, its width, the score and the turn to the song, in two different ways. The question is whether the six discs now read as six different songs, and whether each still moves with its music."}),
          ("cover.html", os.path.join(CV, "variants.json"), {"id": "cover-1", "title": "Cover Label", "h1": "The cover as the label", "art": "hart", "sfin": 1,
            "lede": "The album artwork printed on the label, always turning with the disc, pixel for pixel. Variant 1 is the label as built. Variants 2 and 3 are the cover itself at full resolution; variant 4 reinterprets it one to one in the cover's own five inks. S switches the new Score finish option (the outer ring lit like a record, with the bowtie highlights) on every variant."}),
          ("cover-2.html", os.path.join(H, "..", "cover-2", "variants.json"), {"id": "cover-2", "title": "Cover Label 2", "h1": "The cover as the label, round 2", "art": "hart", "sfin": 1,
            "lede": "Your round 1 keep, redrawn as your note asked: the cover in full colour, one pixel on and one pixel off, always turning with the disc, with the label's print optional. S switches the Score finish (the outer ring lit like a record) on every variant."}),
          ("cover-3.html", os.path.join(H, "..", "cover-3", "variants.json"), {"id": "cover-3", "title": "Cover Label 3", "h1": "The cover as the label, round 3: no moire", "art": "hart", "sfin": 1,
            "lede": "Round 2's dots shimmered with moire as the disc turned: a regular dot grid turning over the screen's regular pixel grid. Two ways out, beside round 2 for reference: keep the dot screen still in the room with the cover turning beneath it, or keep the dots on the disc but place them irregularly. Moire measured for each in the numbers."}),
          ("cover-4.html", os.path.join(H, "..", "cover-4", "variants.json"), {"id": "cover-4", "title": "Cover Label 4", "h1": "The cover as the label, round 4: quiet and natural", "art": "hart", "sfin": 1,
            "lede": "Round 3's two moire-free ways, and a hybrid of them: irregular dots like 2's natural texture, but fixed to the room like 1's quiet panel, with the cover turning beneath. Measured on a grey test cover in the numbers."}),
          ("colour-1.html", os.path.join(H, "..", "colour-1", "variants.json"), {"id": "colour-1", "title": "Colour from the Cover", "h1": "How the station takes its colour from the cover", "art": "hart", "sfin": 0,
            "lede": "Six songs, each replayed through the Lathe. Variant 1 is 0.3.11 as built. The others change one thing at a time: which colour the score takes, a single-hue palette, a full-colour ground with the readings in its tints and shades, and an atmospheric glow behind the disc."}),
          ("song-1.html", os.path.join(H, "..", "song-1", "variants.json"), {"id": "song-1", "title": "Song Change", "h1": "From one song to the next", "art": "hart", "sfin": 0, "change": 20,
            "lede": "Each disc plays its song for 20 s, then the next disc's song (with its cover), so every variant shows six song changes. Variant 1 is 0.3.12 as built: only the colours crossfade, and the record is replaced at once. The others play out the change of record in different ways; 4 and 5 keep cutting the old record through the player's crossfade (6 s here)."}),
          ("colour-2.html", os.path.join(H, "..", "colour-2", "variants.json"), {"id": "colour-2", "title": "Colour from the Cover 2", "h1": "Colour from the cover, round 2: the atmosphere", "art": "hart", "sfin": 0,
            "lede": "Round 1 is kept whole and is now in Station's settings. This round redoes the atmosphere as you described it: a subtle colour ground, and a linear gradient across the whole background where everything outside the quarter-mark circle takes the gradient and the record inside stays one flat colour."}),
          ("label-1.html", os.path.join(H, "..", "label-1", "variants.json"), {"id": "label-1", "title": "Paper Label", "h1": "The paper label, when the cover is not shown", "art": "hart", "sfin": 0,
            "lede": "Simple flat tones on the paper label, each turning with the record. In every variant the title and artist keep their size unless they would meet; then both shrink together, and only past the smallest legible size is anything shortened."}),
          ("cover-5.html", os.path.join(H, "..", "cover-5", "variants.json"), {"id": "cover-5", "title": "Cover Label 5", "h1": "The cover label: brightness and one colour", "art": "hart", "sfin": 0,
            "lede": "The kept cover label (irregular dots, full colour), brighter or dimmer, or redrawn in one colour from the cover's own palette so it joins the disc's inks."})]
for page_name, vf, meta in BOARDS:
    V = json.load(open(vf, encoding="utf8"))
    meta["nav"] = " · ".join(("<b>" + m["title"] + "</b>") if m["id"] == meta["id"] else m["title"] for _, _, m in BOARDS)
    data = "const META = " + json.dumps(meta, ensure_ascii=False) + ";\nconst SONGS = " + json.dumps(songs, ensure_ascii=False) + ";\nconst SONG_COLS = " + json.dumps(SONG_COLS) + ";\nconst VARIANTS = " + json.dumps(V, ensure_ascii=False) + ";"
    page = open(os.path.join(H, "board.html"), encoding="utf8").read().replace("/*TITLE*/", meta["title"]).replace("/*DATA*/", data.replace("</", "<\\/"))
    open(os.path.join(OUT, page_name), "w", encoding="utf8").write(page)
# disc.html is served beside the board as its own page, so it carries its own doctype
open(os.path.join(OUT, "disc.html"), "w", encoding="utf8").write("<!doctype html>" + chr(10) + open(os.path.join(H, "..", "dots-11", "spin.html"), encoding="utf8").read())
shutil.copyfile(os.path.join(H, "..", "dots-11", "face.js"), os.path.join(OUT, "face.js"))
print("pub/signature.html, cover.html, cover-2/3/4/5.html, colour-1.html, disc.html")
