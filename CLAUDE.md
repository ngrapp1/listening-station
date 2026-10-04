# Listening Station

A full-screen hi-fi display for a 50" 4K mini-LED TV: a top-down, orthographic record-player instrument driven by whatever this PC is playing. Windows 11, Tauri (Rust backend, WebView2 frontend).

**Read `PLAN.md` in full before doing anything.** It is the specification. The images in `references/` are the style source for section 3c of the plan; look at them before writing any rendering code.

## How to work

- Build phase by phase, in the order in PLAN.md section 5. Do not start a phase until the previous one has passed its checks.
- Phase 0 includes the full tuning system (section 3b). Every face is built on top of it.
- A phase is done only when its acceptance checks pass and you have shown the evidence: measured numbers, logs or screenshots. Never report a check as passed on reasoning alone.
- Verify crate names and current APIs before using them. The plan was written without checking them against current releases.
- No visual value is hard-coded. Every tunable goes in the parameter registry.
- When a fix "works" but the symptom is unchanged, the diagnosis is wrong. Step back and question it; do not stack another patch on the same theory.
- Prefer the simplest approach that meets the plan. Added complexity must earn its place.

## Working with the owner

- Any question for the owner is asked as multiple choice, with your recommended option first.
- Be direct. Report what failed as plainly as what worked.
- Visual judgement belongs to the owner, made from the armchair on the TV itself. Your job is to make everything adjustable and correct, not to decide the final look.

## Before the first run (owner's machine)

- Spotify: volume normalisation off, volume at 100%.
- Windows output device: 44.1 kHz / 24-bit.
- TV: game mode, motion smoothing off, 120 Hz if the HDMI link carries it at 4K.

## First task

Confirm the toolchain (Rust, Node, WebView2, Tauri CLI), then scaffold the project and begin Phase 0.
