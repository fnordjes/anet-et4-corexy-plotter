# Pool Editor: inflatable letters and shapes floating on water

Date: 2026-12-14

## Intent

A new 3D scene editor for plotter drawings: letters shaped like inflatable pool toys float on water, with other
shapes placed in the pool. The scene is composed interactively and exported as plotter-ready SVG straight from the
editor. The look is the user's established style (see Pipes, Helgaline): single-colour felt-tip lines per pen,
hatching that follows the form, light expressed as hatch density, no fills.

## Goals

- Compose a scene in the browser: type text, add shapes, move/turn them on the water, set water, light and camera.
- **Letters**: each glyph of a typed string is an inflatable body lying flat on the water, puffed up from the font outline (pillow-like,
  round at the rim, with a seam around the outline where top and bottom meet).
- **Shapes**: box, sphere, cylinder, cone, pyramid, ring (torus). Each shape is either **puffed** (rounded,
  pillowy version) or **plain** (sharp edges, flat faces).
- **Hatching that follows the surface or the outline**, chosen per object:
  - *outline*: lines parallel to the object's outline, stepping inward (on letters these are the iso-lines of the
    distance to the glyph outline, which are also the puff's contour lines);
  - *surface*: lines along the surface's own parameter directions (rings/meridians on a sphere, along the axis
    on a cylinder, parallel lines on each flat face of a plain shape).
  - Density follows the light: tight on the shadow side, sparse towards the light, none in the highlight
    (as in Pipes). Optional outline (silhouette) stroke per object.
- **Water**: a wavy surface (height field from a few seeded sine waves: amplitude, wavelength, direction, seed).
  Objects float on it: each sits at its draft (how deep it sinks) and tilts with the water surface under it;
  manual tilt/turn on top. Nothing below the water is drawn; where an object meets the water a **waterline** is
  drawn instead of the outline.
  - **Ripples on/off**: when on, the water is drawn as ripple lines (sections through the height field), which
    stop at the objects and get denser towards the horizon. When off, the water is shown only through how the
    objects sit (tilt, waterlines).
- **Hidden lines**: every line stops a set gap (default 1.8 mm) short of anything in front of it, so colours never
  run over each other.
- **Pens**: each object and the water get a pen (name + colour). Export writes **one SVG per pen** plus a combined
  preview SVG, in mm on a chosen sheet (A4/A3, portrait/landscape, margin), polylines in a `<g>` with stroke colour,
  as the existing drawings do — ready for `gcode.py` and `rescale.py`.
- Save/load the scene as JSON (and re-open it later in the editor).

## Non-goals

- Cast shadows (on water or other objects), reflections, refraction, foam/splashes.
- Physics simulation (objects don't collide or drift; floating is a static pose computed from the water).
- G-code generation inside the editor (the existing Python pipeline does that).
- Changes to the Shape Scene Editor (cube-scene-editor); this is a separate tool.

## Anti-goals

- Shaded/filled output: the export must be lines only, plotter-friendly (no hair-thin fragments, no lines doubled
  on top of each other).
- A preview that differs from the export: the line preview in the editor is the exported SVG.

## Constraints

- Plotter: A4 travel (A3 via `rescale.py`), felt tips ~0.5 mm; hatch spacing and minimum stroke length must suit
  them (defaults: spacing 0.6–3 mm by light, strokes under 1 mm dropped — `gcode.py` drops them anyway).
- The existing Shape Scene Editor engine (BSP over convex polyhedra, filled polygons) cannot handle curved,
  concave, holed inflatables and does no hatching, so nothing of its engine is reused.

## Approaches

1. **One browser editor that also exports the SVG** — *chosen*. Single page, three.js; puffing, hatching,
   visibility and export all in the page. Everything in one place; what you see is what you plot.
2. Browser editor for composition only, Python renders the SVG (like `pipes.py`). Reuses the Python font reader
   and pipeline, but the SVG doesn't come from the editor and checking a change means a round trip.
3. Extend the Shape Scene Editor. Shares camera/light/export UI, but its engine only does flat convex solids with
   fills; the new parts would share little and bloat that tool.

The user picked 1.

## Design (how)

**Where**: `drawings/pool/index.html` (UI) and `drawings/pool/engine.js` (geometry, hatching, visibility, SVG),
three.js 0.170 via an import map from a CDN (same version as `drawings/package.json`); opens by double-click or a
local static server. Scenes are saved next to it as `drawings/pool/<name>.json`, exports into `drawings/pool/<name>/`
by browser download. *(Builder's call where the user did not decide.)*

**Fonts**: the user picks a `.ttf`/`.otf` file (e.g. from `C:/Windows/Fonts`); glyph outlines via opentype.js
(CDN), flattened to polygons with holes. The font file name is stored in the scene; on load the editor asks for
the file again if it isn't cached. *(My call: opentype.js instead of porting Helgaline's Python TrueType reader.)*

**Object model**: every object (glyph or shape) provides
- a triangle mesh (for the 3D view and the visibility buffer),
- a set of hatch curve families in 3D, each curve sampled densely, with surface normal per sample,
- its silhouette/seam curves.

**Letters (inflation)**: rasterise the glyph's distance-to-outline field d(x,y) inside the outline (fine grid);
height h = H·f(d/R) with a rounded profile (vertical at the rim, flattening to a plateau, H and R per object,
"puffiness" slider), mirrored for the underside; grid-triangulated mesh, joined at the outline seam. *Outline*
hatching = iso-lines of d lifted onto h; *surface* hatching = lines along the gradient of d (across the puff).

**Shapes**: parametric surfaces. Puffed variants: superellipsoid-style rounding for box/pyramid/cone/cylinder,
sphere and ring as is (a ring is always round). Plain variants: flat faces hatched with parallel lines (direction
per face), curved faces by their parameter lines.

**Light and density**: one directional light (azimuth, elevation). Each hatch family is generated at the finest
spacing; line k of a family is kept on the stretches where darkness ≥ level(k) (levels interleaved so dropping
lines doubles spacing smoothly), giving dense lines in shadow and none in the highlight.

**Floating**: water height z = Σ aᵢ·sin(kᵢ·x + φᵢ). Object placement: (x, y, turn) by the user; the editor
sets its height so the water level at its centre is at the chosen draft, and tilts it to the water surface normal
averaged under its footprint (tilt strength slider, plus manual tilt). Lines are clipped where the surface lies
below the water; the waterline is the intersection curve of object and water surface.

**Ripples**: sections of the height field along the camera's left-right direction at even world spacing (so
they crowd towards the horizon), sampled and projected; optional rings around each object (count, spacing).

**Visibility and gap**: render an ID + depth buffer of all meshes and the water at export resolution
(~10 px/mm on paper). A line sample is drawn only if the buffer at its pixel shows its own object at its depth
(tolerance) and no nearer other object lies within the gap radius in screen space. Samples are joined back into
polylines, simplified, and strokes shorter than the minimum are dropped.

**UI**: left panel — text field + "add letters", shape buttons, object list (select, delete, pen, puffed/plain,
hatch mode, size, draft, tilt), water (waves, seed, ripples on/off, ring count), light, camera (orbit in the view,
fov), sheet, pens. Main view toggles between shaded 3D (for placing; drag on the water to move, handle to turn)
and line preview (the exact export). Buttons: save scene, load scene, export SVGs.

## Decisions after the builder check

Decided by the user:
- **Letters lie flat on the water**, face up like pool floats (no standing-up pose). Manual tilt is a small
  extra on top of the water tilt, not a way to stand letters up.
- **Open water**, no pool edge or walls: the water is an unbounded plane cut off at the sheet margin; ripples
  crowd towards the horizon.

My calls (the user can override):
- **Outline hatching on shapes** is 3D and view-independent, like on the letters: lines parallel to the shape's
  rim/base (latitude rings on a sphere, rings parallel to the base on cone/cylinder, rings around the tube's
  equator on the torus); on a flat face of a plain shape, inset copies of that face's own edges (concentric).
- **Water and the gap**: hatching on an object runs down to its waterline without a gap; the waterline is drawn
  in the object's pen. Ripple lines keep the full gap to every object. This holds whether ripples are on or off
  (the water always hides what is below it).
- **Gap between objects** applies between any two different objects, also ones sharing a pen (neighbouring
  letters read as separate inflatables, as in Pipes). Self-occlusion inside one object only hides, no gap.
- **Typed text** becomes one object per glyph, laid out with the font's advance widths as a starting row; each
  glyph floats and tilts on its own and can be moved and given its own pen. The text field adds a new row; it
  does not re-type existing glyphs.

## Left to the builder

- Exact inflation profile function, grid resolutions, sample spacing, buffer resolution, tolerances.
- How the line preview is kept responsive (e.g. recompute on demand / debounced).
- Layout and styling of the panel.
