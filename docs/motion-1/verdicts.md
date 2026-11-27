# Motion, round 1: verdicts

27 November 2026. Owner: "an animation and transition phase for things like these settings, as well as from one song to the next." Three distinct approaches on the Lathe as kept, with the Dial (now pixel-exact). Variant 1 has no motion, for comparison.

| Variant | Settings open and close | A value changing | Song to song (colours) |
|---|---|---|---|
| 1 As built | instant | instant | instant |
| 2 Dissolve and breath | pixels in a fixed 8 × 8 order, 320 ms | the same order, 180 ms | sink toward the ground 1.6 s, rise in the new inks 2.6 s |
| 3 Drawer and crossfade | slides in from the edge, whole pixels, 280 ms | instant | even blend over 6 s, no dip |
| 4 Lathe cut and pulse | a 1 px tool line wipes across, 260 ms | the same, 200 ms | one swell to 125 % over 1.2 s, new inks over 3 s |

On the board: P opens and closes the Dial, the arrows change it, and T brings a new song's cover (the disc carries on; only the inks change). The 0.5x and 0.2x buttons slow every transition.

Measured in the in-app browser at 1600 × 900 (frames during each transition; "slow" means over 12.5 ms):

| Variant | Open | Change | Song (first 1.5 s) |
|---|---|---|---|
| 1 As built | 0 slow | 1 slow, worst 15.6 ms | 3 slow, worst 32.1 ms |
| 2 Dissolve and breath | 1 slow, worst 26.0 ms | 3 slow, worst 31.9 ms | 3 slow, worst 44.5 ms |
| 3 Drawer and crossfade | 1 slow | 1 slow | 2 slow, worst 23.7 ms |
| 4 Lathe cut and pulse | 0 slow | 0 slow | 1 slow, worst 23.3 ms |

- The song column's slow frames also occur with no motion (variant 1): they are the new cover's palette being extracted, once a song.
- The dissolve composes two masked copies of the sheet each frame and is the heaviest.
- The kept approach will be measured on the TV and tuned there.

Also in this round:
- **The Dial is pixel-exact:** the label's own type, one canvas at device pixels, only 12 distinct colours in the whole sheet.
- **Every setting has a description**, and Screen reads "LARGEST" or "SCREEN 1".
- **Finish** is a Lathe setting (as kept, record groove, foil label, full finish).
- **Turn with the tempo** is a Lathe setting (off, or one turn every 4, 8 or 16 beats). It locks once the tempo is steady, 8 s into the song, and holds for the song. On the test track: 120 BPM, a turn every 4.00 s at 8 beats.

## Verdicts

27 Nov: **Dissolve and breath kept** (variant 2). Owner's note, in order:
1. One more option that **rotates the Dial in**, playing on the circle theme.
2. **Another round of motion for the song transitions**: they did not come through visibly on this board.
3. **Pixel for pixel is still not coming through on the settings**: the type hierarchy is overdone and out of character with the theme.
4. **Michroma suits titles, not long copy**: the body needs another face.
5. **Less copy**: a clear title for each setting and one sentence.

Next round:
- **settings-2**, the Dial: Michroma for titles only, small; Doto for the one-sentence body; values modest, near the title's size. Two type treatments: Doto solid at one pixel per pixel, and Doto as single-pixel dots on a 2 px pitch. Two motions: Dissolve (kept) and Rotate in.
- **breath-2**, song transitions made visible: a "next song" control and automatic changes on the board, and bolder, distinct transitions.
