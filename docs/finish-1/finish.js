// Look round, board 2 (owner, 27 Nov): the record finish on the Lathe. From round 11's "Platter, record finish and strobe",
// the owner liked the bowtie highlights that stay in the room while the record turns, and the foil label glinting under
// the lamp. Here they are put on the Lathe as kept (4 s a turn, one dot per pixel), separately and together. Facets and
// foil grain are chosen by their place on the disc, so they turn with it instead of reshuffling each frame.
{ const L = DEMOS[0], meta = { opts: LATHE_OPTS, status: L.status, rule: L.rule };
  const V = (m, mode, foil) => TS(Object.assign({}, meta, m), { sim: SPIN_SIM, show: SPIN_SHOW }, (s, o, self, dt) => spinExtra("lathe", mode)(s, Object.assign({}, o, { finish: (mode === "record" ? 1 : 0) + (foil ? 2 : 0) }), self, dt));
  DEMOS.length = 0;
  DEMOS.push(
    V({ name: "Lathe as kept", what: "The Lathe as you kept it, for comparison: the groove dyed by how bright each moment sounded, the label printed on paper.",
        try: ["Compare each finish with this one.", "Colours 0 and 1: the dye takes the cover's inks."], spec: [["Groove", "dyed, as kept"], ["Label", "paper, as kept"]] }, "all", 0),
    V({ name: "Record groove", what: "The groove as vinyl. Its moments are facets that catch two lamps fixed in the room, lit more readily where the music was louder, so the song so far shows as the bowtie highlight of a record. The disc turns under the highlight; the highlight stays where the lamps are. The label stays paper.",
        try: ["Watch the highlight hold still while the groove turns through it.", "Loud passages catch more light.", "Compare with Lathe as kept: light instead of dye."], spec: [["Groove", "facets lit when their fixed value is below highlight² × (0.4 + 0.6 × loudness); two lamps at fixed angles"], ["Label", "paper"]] }, "record", 0),
    V({ name: "Foil label", what: "The groove dyed as kept, and the label foil-stamped: its print glints white where the lamp's highlight crosses it and sits at 30 % elsewhere, so the title and artist catch the light once a turn as the label goes by.",
        try: ["Watch the title glint as it passes the lamp.", "I shows all the label's print: more foil to catch the light."], spec: [["Groove", "dyed, as kept"], ["Label", "foil: full ink inside the highlight, 30 % outside"]] }, "all", 1),
    V({ name: "Full record finish", what: "Both: the groove as lit vinyl and the label as foil, the whole disc a record under two lamps.",
        try: ["Compare with Record groove and Foil label alone.", "B for true black: the record on black."], spec: [["Groove", "lit facets, as Record groove"], ["Label", "foil, as Foil label"]] }, "record", 1));
}
// on this board E would jump to the last variant (the Lathe's E opens the evening view, which this board does not carry)
document.addEventListener("keydown", e => { if (e.key.toLowerCase() === "e" && !/TEXTAREA|INPUT/.test(e.target.tagName)) e.stopPropagation(); }, true);
