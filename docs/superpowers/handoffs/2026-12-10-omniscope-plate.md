# Handoff: Omniscope plate (2026-12-10)

## Where it stands

- Branch `omniscope-plate` (6 commits on top of `main`, not merged, not pushed). All 32 Python tests pass
  (`cd drawings && ../pipeline/.venv/Scripts/python -m pytest -q tests/`).
- Spec: `docs/superpowers/specs/2026-12-10-omniscope-plate-design.md`. Plan:
  `docs/superpowers/plans/2026-12-10-omniscope-plate.md` (all 5 tasks done).
- The drawing: `drawings/omniscope.py` (layout), `drawings/omniscope_geom.py` (maths), `drawings/omniscope/`
  (scene.json, sign.py, equirect.py, layers, gcode, preview.svg). In `make.sh` and the README.
- Not plotted yet. Order: `omniscope-1-thin` (fineliner), `omniscope-2-bold` (felt tip), `omniscope-3-sign`
  (fineliner), 25 × 35 cm placed like Breakout.

## What it is

A construction plate after R. Schmidt, *Lehre der Perspektive*, Abb. 108: four boxes seen by the omniscope pinhole
camera (pinhole on top looking up, film a cylinder r = 28 mm below it, band 9.5–67 mm, 310° arc; camera drawn at
k = 0.76). Thin pen: exact construction (plan rays through O, a translated copy of the film circle, cycloids rolling
landing points onto the strip, depths from a mirrored section). Bold pen: box footprints, strip outline, the film
image (verticals straight, horizontals cosine arcs).

## Verified

- Construction meets the direct formula (tests; each new test checked against a deliberate break).
- Cross-check with the pinhole simulator (`../pinhole-simulator`, omniscope-120 preset, upright flat view):
  `drawings/omniscope/equirect.py` renders the scene as a panorama; the simulator's exported flat view lies on the
  plate's film image (median 0.11–0.13 mm, max 0.46 mm). Orientation identical.
- Final review by a fresh reviewer: no Critical; the one Important (test coverage) fixed.

## Decisions made (rulings)

1. Drawing area 200 × 245 mm (pipeline page is 210 × 297), not the spec's 230 × 320.
2. Strip orientation = simulator flat view with `uprightFlatView` ON (the preset's setting), not OFF as the spec says.
   Boxes therefore hang downward on the strip.
3. The plan does not stand on the strip line; a translated copy of its film circle does (parallel transfer lines).
4. The section is mirrored (corners left of its pinhole) so depths run straight across into the strip.

## Open

- **Ask Micha**: keep the boxes hanging on the strip, or turn the strip 180° so they stand up (then depths run
  upward, away from the section)?
- **Ask Micha**: merge `omniscope-plate` into `main` locally, push and open a PR, or keep the branch.
- Deferred minors from the review, worth fixing before plotting (the first is visible on paper):
  - Label collisions: strip label "1" sits on the band edge and gets trimmed; plan label "5" is in the transfer-line
    bundle; section labels 6/8/9 and 10/11 crowd.
  - Band-limit labels asked for by the spec are not drawn.
  - 8 near-zero-length bold runs at silhouette corners stay in the SVG (gcode filter drops them).
  - `film_image`'s jump-at-cut branch restarts a run imprecisely (unreachable with a 310° arc).
  - `equirect.py` docstring says thetaStart −155.25, code uses 155.24.
- Later idea (Micha): a busier scene ("city" of towers) once this plate works.

## How to look at it

`python -m http.server` in `drawings/`, then an HTML page overlaying `omniscope/omniscope-1-thin.svg` and
`omniscope-2-bold.svg` (Playwright cannot open `file:` URLs); or open `drawings/omniscope/preview.svg`.
