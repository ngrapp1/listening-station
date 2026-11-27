# The Surface Dial as the only control (plan, 27 Nov)

Goal: from the armchair, the Dial does everything; no keyboard, mouse or phone needed in normal use.

## What exists today (0.3.8)

- Station reads the Dial as raw HID, so it works with Station unfocused (src-tauri/src/dial.rs, core.rs `start_dial`). Events go to the face over the signals socket as `station-dial`: rotate (degrees), press, release, and click (press and release within 0.5 s, turned under 5°).
- **Click:** play or pause (`system.dial_click_plays`), unless the settings sheet holds the Dial.
- **Long press** (over 0.6 s, turned under 5°): opens or closes the settings sheet (docs/settings-1/sheets.js).
- **In the sheet:** turning moves the selection one setting per 15°. A click switches to adjusting the setting, and turning then steps its value.
- **Turning with the sheet closed:** does nothing. This is the main gap.
- **Keyboard only today:** I (label information: title and artist, none, all), F (full screen), S (screenshot), L (light state), next and previous track, volume. E and H are development keys and stay off the Dial.

## Proposed map

| Gesture | Sheet closed | Sheet open, choosing | Sheet open, adjusting |
|---|---|---|---|
| Turn | Volume (Windows output), shown on the instrument | Move the selection | Step the value |
| Click | Play or pause (after a 0.3 s wait for a second click) | Start adjusting the selected setting | Done: back to choosing |
| Double click | Next track | (as two clicks) | (as two clicks) |
| Press and turn (held, past 30°) | Not used yet (could be previous track) | Jump to the next or previous section | Coarse steps (10×) |

Owner, 27 Nov: turning is volume; skipping is a double click. Only with the sheet closed does a single click wait 0.3 s,
so inside the sheet clicks stay instant.
| Long press (0.6 s) | Open the settings sheet | Close the sheet | Close the sheet |

- **Volume:** Station sets the Windows endpoint volume, which Station already reads, and uses volume compensation to keep the instrument's readings level. The Spotify volume stays at 100 %.
- **Feedback:** each action shows on the instrument itself, in pixel-exact type and dots, and fades after about 1.5 s:
  - volume on the outer minute ring;
  - a skipped track as the needle returning;
  - play and pause as the turn stopping.
  The look gets a review board of 3–4 variants, each built in the real app's code.
- **The keyboard-only actions** become settings in the sheet: Label information, Full screen and Screenshot. With that, the sheet is the one place for everything.
- **Haptics:** the Dial has a vibration motor. Spike: can Station send it a "tick" through raw HID while Windows also has the Dial? If yes, a detent tick on every step (15° in the sheet, 30° for tracks, a soft tick per volume step), and a firm tick at the ends of a range. If not, it is dropped, and the on-screen feedback carries it.
- **Windows' own Dial menu:** Windows also grabs the Dial for its own wheel menu (volume, scroll). The Windows Dial menu settings should hold only Volume. Otherwise turning would do two things at once. That needs checking on your PC.

## Done in 0.3.9 (27 Nov)

- **Haptics spike passed.** The Dial's HID collection (page 01, usage 0E) has output report 1, laid out as [id 1, repeat count, manual trigger, retrigger period]. Station writes it directly while it also reads the Dial. You felt all three waveforms (ordinals 3, 4 and 5) as distinct, so click is the step and 4 is the firm end-stop.
- **Gesture engine** (src-tauri/src/dial.rs `Gestures`): turn, click (held 0.3 s for a double, instant inside the sheet), double, long (fires at 0.6 s while held), press-and-turn (after 5°). Tests cover each gesture and the edge cases.
- **Station:**
  - turn sets the Windows volume in 2 % steps, 50 % per full turn by default (`system.dial_volume_per_turn`), with a tick per step and a firm tick at 0 % and 100 %;
  - click plays or pauses;
  - double click goes to the next track.
- **Sheet:** a tick on every step, a firm tick at the ends, and press-and-turn as described above. New entries: Dial volume (% per turn) and Dial ticks (on or off).
- **Not done yet:**
  - the on-screen feedback (review board);
  - the Label information, Full screen and Screenshot entries;
  - checking whether Windows' own wheel menu doubles the volume.

## 0.3.9 on the real Dial, and 0.3.10 (27 Nov)

- **What failed:** a long press opened Windows' wheel menu, not Station's settings. Turning changed the volume, but that was Windows' own Volume tool. Its ticks were Windows', too.
- **Measured:**
  - over 2 minutes and then 45 s of use, Station's socket carried no Dial event;
  - a stand-alone raw reader got nothing with this chat in front;
  - with Station in front it got the reports, but one full turn read 67 counts (Station assumed 3,600).
- **Cause:** Windows now sends the Dial's raw reports only to the window in front. Its wheel had also set the Dial's resolution.
- **0.3.10:** Station's window takes the Dial through Windows' RadialController API:
  - Windows' menu is hidden and its default tools are removed while Station is in front;
  - turns arrive in degrees (1° resolution);
  - Windows' own haptics are off, so Station ticks itself.
  Raw input is kept only as a fallback if Windows refuses. Station logs which path it took.
- **Known limit:** the Dial works for Station only while Station is the window in front. That's the armchair case; with another window in front, Windows' wheel takes it again.

## Steps

1. Haptics and Windows spike: can Station make the Dial tick, and does the Windows wheel menu interfere? (small)
2. Gesture engine in Rust: one state machine for click, long press and press-and-turn, with tests for each gesture and the edge cases (a slow turn during a long press, a release mid-turn).
3. Volume and track actions in Station; the new sheet entries.
4. Review board: feedback variants on the real instrument; your keep or drop.
5. Beta: tested on the real Dial from the armchair, with every gesture in each sheet state.

## Checks

- Every action reachable from the Dial alone: walked through on the TV, logged.
- No gesture misfires. 50 of each gesture in a row with 0 wrong actions, from Station's log. Turning during a long press must not skip a track.
- Frame rate unchanged at 120 fps with the feedback showing.
