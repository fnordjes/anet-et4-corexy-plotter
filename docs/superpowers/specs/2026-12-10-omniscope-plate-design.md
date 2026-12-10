# Omniscope plate: a perspective construction of the omniscope pinhole camera

## Intent

A plotter drawing in the style of the construction plates in R. Schmidt, *Lehre der Perspektive und ihre
Anwendung* (Bauverlag), especially Abb. 108 (spherical perspective). Micha likes two things about those plates:

- the **hierarchy of thin and bold lines**: thin construction lines carry the sheet, the objects are bold;
- **drawing the perspective distortion that is normally unwanted**, here on purpose and **mathematically correct**.

The camera is Micha's own omniscope (repo `omniscope-pinhole`, simulated in `pinhole-simulator`): a pinhole on
top, looking straight up, film wrapped as a cylinder around the axis below it. Its developed film shows a
correct but strongly distorted world: vertical edges stay straight, horizontal edges become cosine curves.

## Goals

- One sheet, like Abb. 108, with three views tied together by thin construction lines:
  - **plan** (seen from above): box footprints around the pinhole O, the film circle, rays from box corners
    through O to the film circle, dots where they land;
  - **section** through the camera axis: pinhole, film wall, image band limits, and rays from the corners (each
    turned into the section plane about the axis) through O to their depth on the film;
  - **developed film**: the film band unrolled flat, with the boxes as the camera records them, in bold.
- The bold image is computed with the exact pinhole projection, and the thin construction finds the same points
  the way the book would: the two must agree (to plotter precision, < 0.1 mm).
- The scene: 3–4 plain boxes standing around the camera at different directions, distances and heights, like
  the book cover. Their top edges fall inside the image band, so they appear as cosine arcs.

## Non-goals

- A busier scene (a "city" of towers): later, once this plate works.
- Shadows and grey shading (the book has some; left out for the first plate).
- Interactive editing. The scene is a small JSON file; a later version may read the cube-scene editor's JSON.
- Changes to the editor's engine or the pinhole simulator.

## Anti-goals

- Approximate construction. The book itself transfers arc points onto a straight line by approximation in
  Abb. 108 and says so; here every construction line is exact.
- A tangle: if the construction no longer reads like a book plate, there are too many lines.

## The camera and the maths

Camera: the omniscope-120 preset (`pinhole-simulator/src/presets/omniscope-120.json`): film radius r = 28 mm,
image band from 9.5 mm to 67 mm below the pinhole (57.5 mm wide), film arc 310°.

The pinhole projection is unchanged by scaling the whole scene uniformly, so the scene is modelled directly at
drawing scale (boxes at tens of millimetres from O). Plan, section and film then share one scale, and the film
circle in the plan is the real film at that scale (the scale factor k for the camera is the builder's choice,
around 1–1.3, to fit the sheet).

A point P at azimuth φ, horizontal distance ρ from the axis and height H above the pinhole lands on the film
at azimuth φ + 180° and at depth d = r·H/ρ below the pinhole. It is recorded if 9.5 ≤ d ≤ 67 (elevations of
about 19° to 67°) and if its azimuth falls inside the 310° film arc.

Consequences the plate shows:
- a vertical edge is a straight vertical line on the developed film;
- a horizontal edge at height H whose line passes the axis at closest distance D, nearest at azimuth φ₀, lands
  at depth d(φ) = (r·H/D)·cos(φ − φ₀): an exact cosine arc on the developed film.

Hidden lines are removed in the bold film image: a point on an edge is visible if the straight segment from it
to O hits no box. (The cover shows solid boxes, not wireframes.)

## Construction (thin pen), exact

- **Plan**: the film circle (radius r·k), the 50° gap in the arc where the film ends, rays from each
  constructed corner through O to the far side of the circle, a dot where each lands.
- **Section**: O, the film wall, the band limits at 9.5 and 67 mm; each constructed corner turned into the
  section plane (distance ρ, height H) with its ray through O to the wall, a dot at its depth.
- **Transfer to the developed film**:
  - *depth*: the section sits beside the film strip at the same height, so each depth is carried across by a
    horizontal thin line;
  - *position along the film*: the film circle in the plan stands on the strip's top line, touching it where
    the film is cut, and each landing point is carried onto the strip along the **cycloid** it traces when the
    circle rolls along that line. A point at arc length s from the cut touches the line exactly s from the
    start: the exact version of the book's transfer arcs. All cycloids stay within 2·r·k above the line (about
    70 mm), unlike involutes (peeling the film off), which would spiral out to about 180 mm and leave the sheet.
    The rolling direction follows from the required film orientation (see Checks).
- Constructed corners: the box corners whose images fall inside the band (top corners in particular), each
  numbered, with the same number in plan, section and film, as in Abb. 108.

## Pens and sheet (Claude's call, open to change)

- Two pens: thin = Stabilo point 88 fineliner (construction, dots, labels); bold = Stabilo pen 68 felt tip
  (box outlines in the plan, the developed image, the film strip outline). Black or dark grey for both, like the
  book.
- Construction points as small open circles, landing points as filled dots, as in the book. Labels in a plain
  single-stroke font: O, corner numbers, and the band limits.
- Sheet: 25 × 35 cm placed as for Breakout (drawing area up to about 230 × 320 mm), since A4 is too small for
  plan, section and a strip of about 150·k mm.

## Approaches considered

1. **A new Python generator in `drawings/`** (picked): numpy for the maths, shapely where useful, the scene as a
   small JSON file; writes a thin and a bold layer SVG, then the existing `gcode.py` and `preview.py`. Every
   formula in one readable file; same style as `wire_scene.py` and the hatchers.
2. Add a cylindrical camera to the editor's three.js engine: interactive, but the engine assumes a flat picture
   plane throughout (hidden lines, shadows, clipping), and the plan and section views would be new UI.
3. Line export from the pinhole simulator: it renders a panorama photo through a shader, so it has no lines.

## Checks

- Unit tests (pytest, `drawings/tests/`): a vertical edge maps to a vertical line; a horizontal edge maps to the
  cosine formula; a corner's image from the direct formula equals the point found by the construction (cycloid
  touchdown and depth line crossing); visibility hides an edge behind a nearer box; points outside the band or the
  film arc are not drawn.
- The developed film image should match the pinhole simulator's unwrapped flat view for the same camera and the
  same boxes (orientation included: as on the negative, like the simulator with `uprightFlatView` off), so the two
  can be compared side by side.
- `gcode.py` reports no problems for either layer; the preview shows both pens.

## Left to the builder

- The scale k, the exact arrangement of the three views on the sheet, the box positions and sizes (within the
  goals above), label size and placement, the order of strokes. The views may overlap where needed (the book's
  plates do), as long as the plate stays readable; the section naturally sits left of the strip with its film
  wall next to the strip's start, at the strip's height (depth 0 = pinhole level = the strip's top line).
- Where to cut the 310° film (at one end of the 50° gap: the film's ends), which way the gap points in the
  scene, and the ground height (box bottoms below the band are simply not recorded). At least most of every box
  top should be recorded; one box may cross the gap or the band edge to show the limits.
- Test tolerances: < 0.1 mm between construction and direct formula.
