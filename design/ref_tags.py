# Reference intake: the tag vocabulary for dropped references (Midjourney and
# other style or detail images), and the board section that uses it.
# One source: the groups mirror the consolidated direction (direction.py).
# Tags save on the ref doc (`refs` collection, section "midjourney") as
# `tags` (chosen by the owner) and `suggested` (proposed by Claude on drop).
#
#   python design/ref_tags.py   ->  writes the Drop references section into design/reference-board.html
import html
import json
import os

BOARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reference-board.html")
START, END = "<!-- intake:start -->", "<!-- intake:end -->"

# (group id, group label, [(tag id, label, hint for Claude)])
TAGS = [
    ("use", "Use it for", [
        ("form", "Form", "overall shape, silhouette, proportion"),
        ("detail", "Detail", "small parts worth copying: knobs, joints, edges"),
        ("material", "Material", "what it is made of"),
        ("finish", "Finish", "surface treatment: brushed, blasted, polished, glazed"),
        ("light", "Light", "how it is lit"),
        ("colour", "Colour", "palette or colour relationships"),
        ("type", "Type", "typography or lettering"),
        ("screen", "Screen", "a display or interface"),
        ("mechanism", "Mechanism", "a moving or working part"),
        ("motion", "Motion", "implied movement or a moment in motion"),
        ("composition", "Composition", "layout, framing, arrangement"),
        ("mood", "Mood", "atmosphere only"),
        ("night", "Night state", "how it looks in the dark"),
    ]),
    ("stance", "Stance", [
        ("more", "More of this", "a strong positive reference"),
        ("hero", "Hero quality", "the finish level to reach"),
        ("avoid", "Avoid this", "an anti-reference"),
    ]),
    ("reader", "Reader direction", [
        ("tt-instrument", "Turntable · Instrument", "watch movement, retrograde arm, subdials, guilloché, lume"),
        ("tt-stone", "Turntable · Stone and line", "polished stone, one brass line, linear carriage"),
        ("tt-plate", "Turntable · Plate", "precise white plate, pivoted arm, pill dot matrix, light ring"),
        ("md-fold", "MiniDisc · Fold", "folded anodised aluminium, one window, hairline display"),
        ("md-clear", "MiniDisc · Clear and layered", "clear, tinted, frosted panes and shells"),
        ("md-colour", "MiniDisc · Colour block", "one bold colour, modular blocks, big controls"),
        ("cd-lens", "CD · Lens", "Fresnel, tinted glass, optics around the disc"),
        ("cd-aloft", "CD · Held aloft", "one sculptural arm or clamp presenting the disc"),
        ("cd-type", "CD · Type and orbit", "disc as typographic or celestial element"),
        ("cs-movement", "Cassette · Movement", "transport as a fine watch movement"),
        ("cs-porcelain", "Cassette · Porcelain", "ceramic body, glass lens, light through porcelain"),
        ("cs-spine", "Cassette · Spine and colour", "big typography, bold colour"),
        ("reader-new", "New reader idea", "suggests a reader we do not have"),
    ]),
    ("mode", "Mode", [
        ("label", "Label", "record centre label, full screen"),
        ("liner", "Liner", "booklet spread, credits"),
        ("grain", "Grain", "printed poster, grain texture"),
        ("anatomy", "Anatomy", "song structure, loudness, key, parts"),
        ("provenance", "Provenance", "maps, places, people"),
        ("listening", "Your listening", "history, almanac, set list"),
        ("exposure", "Long exposure", "accumulated light trace"),
        ("verse", "Verse", "lyrics set as type"),
        ("nocturne", "Nocturne", "late night, almost nothing"),
        ("mode-new", "New mode idea", "suggests a mode we do not have"),
    ]),
    ("media", "Medium", [
        ("vinyl", "Vinyl", ""), ("minidisc", "MiniDisc", ""), ("cd", "CD", ""), ("cassette", "Cassette", ""),
        ("editions", "Editions", "special editions, shells, finishes"), ("pressings", "Pressings", "coloured or patterned vinyl"),
        ("media-new", "Other medium", "a format we have not built"),
    ]),
    ("mat", "Material", [
        ("silver", "Machined silver", ""), ("titanium", "Titanium", ""), ("graphite", "Graphite", ""), ("chrome", "Chrome", ""),
        ("anodised", "Anodised", ""), ("brass", "Brass and gold", ""), ("ceramic", "Ceramic", ""), ("stone", "Stone", ""),
        ("pearl", "Pearl", ""), ("flake", "Metal flake", ""), ("tinted", "Tinted glass", ""), ("frosted", "Frosted glass", ""),
        ("lacquer", "Lacquer", ""), ("softtouch", "Soft-touch", ""),
    ]),
    ("light", "Light", [
        ("softkey", "Soft key (Lit)", ""), ("raking", "Raking", ""), ("strip", "Strip reflection", ""), ("rim", "Rim", ""),
        ("backlit", "Backlit", ""), ("lume", "Lume", ""), ("ring", "Light ring", ""), ("dim", "Dim room", ""),
    ]),
    ("detail", "Detail", [
        ("engraving", "Engraving", ""), ("scale", "Scale and indices", ""), ("fasteners", "Fasteners", ""), ("knurl", "Knurling", ""),
        ("perforation", "Perforation", ""), ("guilloche", "Guilloché", ""), ("chamfer", "Chamfers", ""), ("partlines", "Part lines", ""),
        ("jewels", "Jewels", ""), ("lettering", "Lettering on object", ""),
    ]),
    ("screenlang", "Screen language", [
        ("dots", "Emitting dots", "phosphor, dot matrix, OLED, amber"), ("reflective", "Reflective", "reflective LCD, graphic LCD"),
        ("glassui", "Glass", "glass panes, glyphs"), ("print", "Print", "grain, plates, maps, cards"),
    ]),
]


def section():
    vocab = [{"g": g, "label": gl, "tags": [{"id": t, "label": tl, "hint": h} for t, tl, h in ts]} for g, gl, ts in TAGS]
    data = json.dumps(vocab, ensure_ascii=False)
    return START + '''
  <section id="intake-sec">
    <div class="sechead">
      <h2 id="intake">Drop references</h2>
      <p>Drop Midjourney images (or any style and detail references) here. Click the tags that say why you are giving each one (Claude suggests some on drop, dashed; one click accepts them), then Submit to close it. Submitted references are the ones I use; Edit tags reopens one.</p>
    </div>
    <label class="drop" id="dropzone" hidden>
      <input id="dropinput" type="file" accept="image/png,image/jpeg,image/webp,image/gif" multiple>
      <span><b>Drop images here</b> or click to choose. PNG, JPEG, WebP or GIF, up to 20 MB each.</span>
    </label>
    <p id="intakestate" class="meta">Loading…</p>
    <div class="intakebar" id="intakebar"></div>
    <div class="intake" id="intakelist"></div>
  </section>
<style>
.drop{display:block;border:1.5px dashed var(--rule);border-radius:4px;padding:28px;text-align:center;color:var(--dim);cursor:pointer;background:var(--panel)}
.drop.over,.drop:focus-within{border-color:var(--accent);color:var(--ink)}
.drop input{position:absolute;width:1px;height:1px;opacity:0}
.intakebar{display:flex;flex-wrap:wrap;gap:6px}
.intakebar button{font:600 11px "JetBrains Mono",monospace;text-transform:uppercase;letter-spacing:.04em;border:1px solid var(--rule);background:var(--panel);color:var(--dim);border-radius:3px;padding:5px 8px;cursor:pointer}
.intakebar button[aria-pressed="true"]{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.intake{display:grid;gap:16px;margin-top:12px}
.icard{display:grid;grid-template-columns:minmax(0,280px) minmax(0,1fr);gap:18px;background:var(--panel);border:1px solid var(--rule);border-radius:4px;padding:14px}
.icard img{width:100%;border-radius:3px;display:block;background:#1a1a1a}
.icard .ihead{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between}
.icard .ihead input{font:inherit;font-weight:600;border:1px solid transparent;background:none;color:var(--ink);padding:2px 4px;border-radius:3px;min-width:0;flex:1}
.icard .ihead input:focus{border-color:var(--rule);outline:none}
.icard .acts{display:flex;gap:6px;flex-wrap:wrap}
.icard .acts button{font:600 11px "JetBrains Mono",monospace;text-transform:uppercase;border:1px solid var(--rule);background:var(--panel);color:var(--dim);border-radius:3px;padding:5px 8px;cursor:pointer}
.tg{margin-top:10px}
.tg h4{margin:0 0 5px;font:600 11px "JetBrains Mono",monospace;text-transform:uppercase;letter-spacing:.05em;color:var(--dim)}
.tg .chips{display:flex;flex-wrap:wrap;gap:5px}
.tag{font:500 12.5px Inter,system-ui,sans-serif;border:1px solid var(--rule);background:none;color:var(--dim);border-radius:999px;padding:4px 10px;cursor:pointer}
.tag:hover{color:var(--ink);border-color:var(--ink)}
.tag.sug{border-style:dashed;border-color:var(--accent);color:var(--ink)}
.tag[aria-pressed="true"]{background:var(--ink);color:var(--bg);border-color:var(--ink);border-style:solid}
.tag[data-t="avoid"][aria-pressed="true"]{background:#b23a2a;border-color:#b23a2a;color:#fff}
.icard textarea{margin-top:10px}
.icard .sugstate{font:500 11px "JetBrains Mono",monospace;color:var(--dim)}
.icard .acts button[data-a="submit"]{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.icard .acts button[data-a="submit"]:disabled{opacity:.4;cursor:not-allowed}
.icard.done{grid-template-columns:96px minmax(0,1fr);padding:10px;opacity:.92}
.icard.done .chips{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}
.icard.done .chip{font:500 11.5px Inter,system-ui,sans-serif;border:1px solid var(--rule);border-radius:999px;padding:2px 8px;color:var(--dim)}
.icard.done .chip.avoid{border-color:#b23a2a;color:#b23a2a}
.icard .when{font:500 11px "JetBrains Mono",monospace;color:var(--dim)}
.intake h3.ih{margin:14px 0 0;font:600 12px "JetBrains Mono",monospace;text-transform:uppercase;letter-spacing:.06em;color:var(--dim)}
.icard .learn{margin-top:10px;border-top:1px solid var(--rule);padding-top:8px}
.icard .learn h4{margin:0 0 4px;display:flex;gap:8px;align-items:center;font:600 11px "JetBrains Mono",monospace;text-transform:uppercase;letter-spacing:.05em;color:var(--dim)}
.icard .learn ul{margin:0;padding-left:18px}
.icard .learn li,.icard .learn p{font-size:13.5px;line-height:1.45;margin:3px 0}
.icard .learn button{font:600 10.5px "JetBrains Mono",monospace;text-transform:uppercase;border:1px solid var(--rule);background:none;color:var(--dim);border-radius:3px;padding:3px 6px;cursor:pointer;margin-left:auto}
@media (max-width:700px){.icard{grid-template-columns:minmax(0,1fr)}}
</style>
<script>
(() => {
  const VOCAB = ''' + data + ''';
  const ALL = VOCAB.flatMap((g) => g.tags.map((t) => ({ ...t, g: g.g })));
  const LABEL = new Map(ALL.map((t) => [t.id, t.label]));
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const list = document.getElementById("intakelist"), state = document.getElementById("intakestate");
  const zone = document.getElementById("dropzone"), input = document.getElementById("dropinput"), bar = document.getElementById("intakebar");
  let imgOK = false, claudeNote = "", db = null, assets = null, sample = null, canWrite = false, items = [], filter = "all";
  try { filter = localStorage.getItem("intakeFilter") || "all"; } catch (e) {}
  const pending = new Map();  // id -> suggestion status text

  const PROMPT = "You are tagging a style or detail reference image for the Listening Station, a full-screen hi-fi display: "
    + "objects in a Highcraft x 1970s space-age language (readers that hold an album as vinyl, MiniDisc, CD or cassette) and calm full-screen modes. "
    + "Pick the tags that this image clearly shows or would clearly inform, at most 10, including at least one from 'Use it for'. "
    + "Do not pick stance tags (more, hero, avoid). Reply with only a JSON array of tag ids, for example [\\"form\\",\\"material\\",\\"tt-instrument\\",\\"silver\\"].\\n\\nTags:\\n"
    + VOCAB.filter((g) => g.g !== "stance").map((g) => g.label + ": " + g.tags.map((t) => t.id + " (" + t.label + (t.hint ? ", " + t.hint : "") + ")").join("; ")).join("\\n");

  const LEARN = "You are writing a learning card for a style or detail reference the owner just submitted for the Listening Station: "
    + "a full-screen hi-fi display on a 50 inch 4K TV seen from an armchair, drawn as a fixed top-down orthographic view. Its readers are objects that hold the playing album "
    + "(vinyl, MiniDisc, CD, cassette) in a Highcraft x 1970s space-age language; its modes are calm full-screen views. "
    + "The owner's tags say why they gave this image; treat them as the brief. Stance: 'avoid' means anti-reference (say what to steer away from), 'more' and 'hero' mean push hard. "
    + "Write 4 to 6 takeaways, each one plain sentence that names a specific visible thing and what it would do for the app (how it reads from the chair, how it moves, how light or material behaves). "
    + "No generic praise, nothing you cannot see. Then one line saying which directions or modes it feeds and anything that does not carry over (for example camera moves, since the view is fixed). "
    + "Reply with only JSON: {\\"take\\": [\\"...\\"], \\"use\\": \\"...\\"}.";
  const sameTags = (a, b) => [...(a || [])].sort().join() === [...(b || [])].sort().join();
  async function learn(r) {
    if (!sample || pending.get(r.id) === "Claude is writing learnings…") return;
    pending.set(r.id, "Claude is writing learnings…"); render();
    let img = null;
    if (imgOK) try { img = await still(await (await fetch((r.images || [])[0])).blob()); } catch (e) { img = null; }
    try {
      const brief = "Owner's tags: " + (r.tags || []).map((t) => t + " (" + [LABEL.get(t), ALL.find((x) => x.id === t)?.hint].filter(Boolean).join(", ") + ")").join("; ")
        + (r.note ? ". Owner's note: " + r.note : "") + ". Title: " + (r.title || "");
      const blind = img ? "" : "\\n\\nYou cannot see the image this time. Work only from the title (the Midjourney prompt), the tags and the note; do not invent visual specifics they do not state.";
      const out = await sample.json(LEARN + blind + "\\n\\n" + brief, img ? { images: img, modelTier: "default" } : { modelTier: "default" });
      const take = Array.isArray(out?.take) ? out.take.map(String).slice(0, 6) : [];
      if (!take.length) throw { code: "empty" };
      pending.delete(r.id);
      await save(r.id, { take, use: String(out.use || ""), learnedTags: r.tags || [], learnedAt: new Date().toISOString(), learnedFrom: img ? "image" : "text", learnError: null });
    } catch (e) {
      pending.set(r.id, ({ not_granted: "You declined Claude on this page; reload to be asked again.", rate_limited: "Too many requests; try again shortly." }[e.code] || "No learnings this time") + " (" + (e.code || "error") + ")");
      render();
      save(r.id, { learnError: { code: String(e.code || "error"), message: String(e.message || e).slice(0, 300), at: new Date().toISOString() } });
    }
  }
  function learnings(r) {
    const st = pending.get(r.id);
    const retry = canWrite && sample && !st?.endsWith("…") ? `<button data-a="learn">${r.take?.length ? "Rewrite" : "Write learnings"}</button>` : "";
    const why = st || (r.learnError ? "Last try failed (" + r.learnError.code + ")." : sample ? "No learnings yet." : "Claude isn't available in this view; I'll write these in session.");
    if (!r.take?.length) return `<div class="learn"><span class="sugstate">${esc(why)}</span>${retry}</div>`;
    return `<div class="learn"><h4>Learnings${st ? ` <span class="sugstate">${esc(st)}</span>` : ""}${retry}</h4><ul>${r.take.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>${r.use ? `<p><b>Use:</b> ${esc(r.use)}</p>` : ""}</div>`;
  }
  function done(r) {
    const when = r.submitted ? new Date(r.submitted).toLocaleDateString(undefined, { day: "numeric", month: "short" }) : "";
    return `<article class="icard done" data-id="${esc(r.id)}">
      <img src="${esc((r.images || [])[0] || "")}" alt="${esc(r.title || "Reference")}" loading="lazy">
      <div>
        <div class="ihead"><b>${esc(r.title || "Reference")}</b><div class="acts"><span class="when">Submitted ${esc(when)}</span>${canWrite ? '<button data-a="reopen">Edit tags</button>' : ""}</div></div>
        <div class="chips">${(r.tags || []).map((t) => `<span class="chip${t === "avoid" ? " avoid" : ""}">${esc(LABEL.get(t) || t)}</span>`).join("")}</div>
        ${r.note ? `<p class="meta" style="margin:6px 0 0">${esc(r.note)}</p>` : ""}
        ${learnings(r)}
      </div>
    </article>`;
  }
  function card(r) {
    if (r.status === "submitted") return done(r);
    const tags = new Set(r.tags || []), sug = new Set((r.suggested || []).filter((t) => !tags.has(t)));
    const groups = VOCAB.map((g) => `<div class="tg"><h4>${esc(g.label)}</h4><div class="chips">${g.tags.map((t) =>
      `<button class="tag${sug.has(t.id) ? " sug" : ""}" data-t="${t.id}" aria-pressed="${tags.has(t.id)}" ${canWrite ? "" : "disabled"} title="${esc(t.hint)}">${esc(t.label)}</button>`).join("")}</div></div>`).join("");
    const st = pending.get(r.id) || (sug.size ? sug.size + " suggested" : "");
    return `<article class="icard" data-id="${esc(r.id)}">
      <img src="${esc((r.images || [])[0] || "")}" alt="${esc(r.title || "Reference")}" loading="lazy">
      <div>
        <div class="ihead"><input value="${esc(r.title || "")}" aria-label="Name" ${canWrite ? "" : "disabled"}>
          <div class="acts"><span class="sugstate">${esc(st)}</span>${sug.size && canWrite ? '<button data-a="accept">Accept suggestions</button>' : ""}${canWrite ? `<button data-a="submit" ${tags.size ? "" : 'disabled title="Choose at least one tag"'}>Submit</button>` : ""}</div></div>
        ${groups}
        <textarea class="note-in" rows="1" placeholder="Your note (optional)" ${canWrite ? "" : "disabled"}>${esc(r.note || "")}</textarea>
      </div>
    </article>`;
  }
  function renderBar() {
    const counts = new Map();
    items.forEach((r) => (r.tags || []).forEach((t) => counts.set(t, (counts.get(t) || 0) + 1)));
    const open = items.filter((r) => r.status !== "submitted").length;
    const btn = (k, l) => `<button data-f="${esc(k)}" aria-pressed="${filter === k}">${esc(l)}</button>`;
    bar.innerHTML = items.length ? btn("all", "All " + items.length) + btn("open", "To tag " + open) + btn("submitted", "Submitted " + (items.length - open))
      + [...counts].sort((a, b) => b[1] - a[1]).map(([t, n]) => btn(t, (LABEL.get(t) || t) + " " + n)).join("") : "";
  }
  function render() {
    renderBar();
    const show = items.filter((r) => filter === "all" ? true : filter === "open" ? r.status !== "submitted" : filter === "submitted" ? r.status === "submitted" : (r.tags || []).includes(filter));
    const todo = show.filter((r) => r.status !== "submitted"), sent = show.filter((r) => r.status === "submitted");
    list.innerHTML = todo.map(card).join("") + (sent.length ? `<h3 class="ih">Submitted</h3>` + sent.map(card).join("") : "");
    const n = items.filter((r) => r.status !== "submitted").length;
    state.textContent = (items.length ? `${n} to tag · ${items.length - n} submitted` : "No dropped references yet.") + claudeNote;
  }
  async function save(id, patch) {
    try { await db.collection("refs").doc(id).update(patch); }
    catch (err) { state.textContent = "Couldn't save that (" + err.code + ")."; }
  }
  // One still frame as JPEG, at most 1600 px: GIFs and large files exceed the image input otherwise.
  async function still(file) {
    const bm = await createImageBitmap(file), k = Math.min(1, 1600 / Math.max(bm.width, bm.height));
    const c = document.createElement("canvas"); c.width = Math.round(bm.width * k); c.height = Math.round(bm.height * k);
    c.getContext("2d").drawImage(bm, 0, 0, c.width, c.height);
    return new Promise((ok) => c.toBlob(ok, "image/jpeg", 0.9));
  }
  async function suggest(id, file) {
    if (!sample || !imgOK) return;
    pending.set(id, "Claude is suggesting tags…"); render();
    try {
      const out = await sample.json(PROMPT, { images: await still(file), modelTier: "quick" });
      const ok = Array.isArray(out) ? out.map(String).filter((t) => LABEL.has(t) && !["more", "hero", "avoid"].includes(t)).slice(0, 10) : [];
      pending.delete(id);
      await save(id, { suggested: ok });
    } catch (e) {
      pending.set(id, { not_granted: "Suggestions are off for this view.", rate_limited: "Too many requests; tag by hand.", image_rejected: "Claude couldn't read this image." }[e.code] || "No suggestions this time.");
      if (["not_granted", "sampling_disabled", "not_declared", "capability_disabled", "capability_removed", "images_unavailable"].includes(e.code)) sample = null;
      render();
    }
  }
  async function add(files) {
    for (const file of files) {
      if (!/^image\\/(png|jpeg|webp|gif)$/.test(file.type)) { state.textContent = file.name + " is not a PNG, JPEG, WebP or GIF."; continue; }
      state.textContent = "Uploading " + file.name + "…";
      try {
        const up = await assets.upload(file);
        const id = "mj-" + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
        await db.collection("refs").doc(id).set({ id, section: "midjourney", source: "Midjourney", title: file.name.replace(/\\.[^.]+$/, ""), images: ["/_blob/" + up.id], asset: up.id,
          by: "you", added: new Date().toISOString(), tags: [], suggested: [], note: "", verdict: "", status: "open" });
        suggest(id, file);
      } catch (err) {
        state.textContent = { too_large: file.name + " is over 20 MB.", quota_or_state: "The board's storage is full.", unsupported_type: file.name + " is not a supported image." }[err.code] || "Couldn't upload " + file.name + " (" + err.code + ").";
      }
    }
  }
  list.addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b || !canWrite) return;
    const el = b.closest(".icard"), r = items.find((x) => x.id === el.dataset.id); if (!r) return;
    if (b.dataset.t) {
      const t = b.dataset.t, cur = new Set(r.tags || []);
      cur.has(t) ? cur.delete(t) : cur.add(t);
      if (t === "avoid") { cur.delete("more"); cur.delete("hero"); } else if (t === "more" || t === "hero") cur.delete("avoid");
      r.tags = [...cur]; render(); save(r.id, { tags: r.tags });
    } else if (b.dataset.a === "accept") {
      r.tags = [...new Set([...(r.tags || []), ...(r.suggested || [])])]; render(); save(r.id, { tags: r.tags });
    } else if (b.dataset.a === "submit" && (r.tags || []).length) {
      const ta = el.querySelector("textarea"), nm = el.querySelector(".ihead input");
      Object.assign(r, { status: "submitted", submitted: new Date().toISOString(), note: ta ? ta.value.trim() : r.note, title: nm ? nm.value.trim() : r.title });
      render(); save(r.id, { status: r.status, submitted: r.submitted, note: r.note || "", title: r.title || "", tags: r.tags });
      if (!r.take?.length || !sameTags(r.tags, r.learnedTags)) learn(r);
    } else if (b.dataset.a === "learn") {
      learn(r);
    } else if (b.dataset.a === "reopen") {
      r.status = "open"; render(); save(r.id, { status: "open" });
    }
  });
  list.addEventListener("change", (e) => {
    const el = e.target.closest(".icard"); if (!el) return;
    if (e.target.matches("textarea")) save(el.dataset.id, { note: e.target.value.trim() });
    if (e.target.matches("input")) save(el.dataset.id, { title: e.target.value.trim() });
  });
  bar.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-f]"); if (!b) return;
    filter = filter === b.dataset.f ? "all" : b.dataset.f;
    try { localStorage.setItem("intakeFilter", filter); } catch (err) {}
    render();
  });
  input.addEventListener("change", () => { add([...input.files]); input.value = ""; });
  ["dragenter", "dragover"].forEach((ev) => zone.addEventListener(ev, (e) => { e.preventDefault(); zone.classList.add("over"); }));
  ["dragleave", "drop"].forEach((ev) => zone.addEventListener(ev, () => zone.classList.remove("over")));
  zone.addEventListener("drop", (e) => { e.preventDefault(); add([...e.dataTransfer.files]); });
  (async () => {
    if (!window.claude) { state.textContent = "Dropping references needs the board open in Claude."; return; }
    db = await claude.use("db");
    if (!db) { state.textContent = "The library isn't available in this view."; return; }
    const user = await claude.use("user");
    canWrite = (user ? await user.can("data.write") : null) !== false;
    assets = canWrite ? await claude.use("assets") : null;
    sample = await claude.use("sample");
    imgOK = !!(sample && (await sample.limits().catch(() => null))?.images);
    claudeNote = !sample ? " · Claude isn't available in this view, so learnings get written in session" : imgOK ? "" : " · Claude can't see images in this view; learnings come from tags, note and title";
    zone.hidden = !(canWrite && assets);
    db.collection("refs").where("section", "==", "midjourney").onSnapshot((snap) => {
      items = snap.docs.map((d) => ({ ...d.data(), id: d.id })).sort((a, b) => String(b.added || "").localeCompare(String(a.added || "")));
      if (document.activeElement && list.contains(document.activeElement) && document.activeElement.matches("input, textarea")) return;
      render();
    }, (err) => { state.textContent = "Stopped updating (" + err.code + "). Reload to reconnect."; });
  })();
})();
</script>
''' + END


if __name__ == "__main__":
    b = open(BOARD, encoding="utf-8").read()
    if START in b:
        b = b[:b.index(START)] + section() + b[b.index(END) + len(END):]
    else:
        anchor = "<!-- concepts:start -->"
        assert b.count(anchor) == 1
        b = b.replace(anchor, section() + "\n\n" + anchor)
        b = b.replace('<a href="#studies-modes">Modes</a>', '<a href="#intake">Drop</a><a href="#studies-modes">Modes</a>')
        b = b.replace('const OPEN_BY_DEFAULT = new Set(["studies-modes", "studies-concepts"]);', 'const OPEN_BY_DEFAULT = new Set(["intake", "studies-modes", "studies-concepts"]);')
    open(BOARD, "w", encoding="utf-8").write(b)
    print(sum(len(g[2]) for g in TAGS), "tags in", len(TAGS), "groups")
