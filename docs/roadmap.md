# Roadmap: parked for later

Findings and ideas set aside so the current phase keeps its focus. Each entry
says what was learned, and when it becomes worth doing.

## Rendering quality (parked 18 October 2026, during the Phase 1 model pass)

- **Anisotropic shading is inert in this project.** A plain grey metal
  material at anisotropy -1 and +1 renders identically on the record
  (mean pixel difference 0.001-0.002): with Nanite on or off, with Lumen
  reflections on or off, `r.AnisotropicMaterials` 1, Substrate off. So it is
  neither our material nor Nanite. It blocks the root fix for the groove moire
  (the averaged radial sheen) and brushed metals. Candidate fix: enable
  Substrate, which renders anisotropy natively.
- **Flickering black ring at the platter edge** (owner, 18 Oct): measured on a
  still platter, pixels jump 210 <-> 29 frame to frame. Pulling the old
  frosted ring 0.3 mm off the coincident bezel and recess walls (r 167 and
  158 mm) did not remove it, so z-fighting is unproven. Next: isolate by burst
  with VSM shadows, Lumen and FSR each switched off. The saved Plate level
  still holds that 0.998 ring scale: reset it to 1.
- **Groove filtering through anisotropic roughness** (alpha^2 += spread x slope^2)
  is the textbook fix for sub-pixel grooves. It is blocked by the item above.
  For now the grooves are drawn at a pitch the screen can resolve
  (`render.groove_fade` 1, `instrument.groove_min_px` 2.5).
- **Residual moire at grazing angles.** In the oblique hero view there is a
  little moire at the far rim. The TV view is top-down, so this matters only
  if the camera ever tilts.
- **"Living" grooves.** Real records glint as they spin because groove
  modulation varies around the circle. Our grooves are rotationally symmetric,
  so a filtered record looks still. Idea: angular variation of the wall slope
  in loud passages. Worth doing after the model pass, judged on the TV.
- **Other graphics glitches** the owner saw on Ultra (to be captured on video).
- **Tuning the other graphics tiers**, and checking power and fan noise.

## Turntable design ideas (owner, 18 October 2026; after lighting, materials and physics are correct)

Ideas from noticing less obvious connections, to explore as concept cards
(several visual executions each) before any modelling:

- **Night light on the arm head**: in Night, a light on the headshell that
  picks out the record's bridges (the land between grooves) and the passage
  being played.
- **The arm pivot's 1-6 scale as time remaining**: the numbers around the arm's
  rotation origin read the song's remaining time, like a manual gauge.
