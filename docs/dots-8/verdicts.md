# Pixel dots, round 8: dimensional illusions (verdicts)

11 studies on three boards (19 November 2026). Owner asked for dimensional illusions within the single-pixel concept (glass, liquid, cosmetic deformations) and chose all 11 ideas. Rule: an illusion only changes which source pixel each screen pixel shows (one per channel for the lens fringe); nothing is blended or blurred. Scenes are kept studies: record with printed label, minute spiral, pinhole plate, title in large dots.

| Board | Published | Local | Studies |
|---|---|---|---|
| Glass | https://claude.ai/artifact/3bXH37LZbXXVDuSgtY7iQU | /dots/glass.html | Lens, Fluted glass, Marble, Droplets |
| Liquid and surface | https://claude.ai/artifact/Wdny13AVLH96JpMSR8zc28 | /dots/liquid.html | Water over type, Mercury, Raking light, Oil on vinyl |
| Space | https://claude.ai/artifact/GJps1VhhGtWDo3KSkTSgjd | /dots/space.html | Lenticular, Record in perspective, Parallax |

Measured at 3840 x 2160 (with a pixel read-back each frame, so conservative): Glass 104 to 145 fps, Liquid 70 to 88, Space 150 to 191. Flagged: Lens, Droplets, Water and Mercury remap regions every frame (tests the no-flicker rule); Lenticular switches columns (tests the no-moire rule). Mercury reads dim on a dark scene.

## Verdicts

Owner, 19 Nov: "I don't think we did anything interesting with the dimensional illusions." None kept. Diagnosis: they were screen-space warps laid over existing scenes, effects any image filter does; no pixel gained a new job, and nothing appeared that the pixels could not obviously make.
