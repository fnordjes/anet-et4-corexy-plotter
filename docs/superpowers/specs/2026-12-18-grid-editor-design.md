# Grid Editor: abstract stroke drawings on a two-level grid

Date: 2026-12-18

## Intent

A browser editor for abstract plotter drawings. The sheet is divided into big squares (tiles), and each tile is
divided again into a fine grid. Drawings are made of strokes that run along that lattice, so the finished drawing
shows both scales: the big squares can be told apart, but the structure is loose, like a half-finished drawing.

**Why:** in Micha's tile portrait (`drawings/dualipa/`, plotted on A3 on 2026-12-18) the tiles of different hatch
density were readable, and the state where some strokes showed the big structure and some the small one was the
part Micha liked. A variant that shifted lines off the grid read as an error. So the looseness has to come from
where strokes go and where they stop, never from lines leaving the lattice.

## Goals

- **Sheet and grids**: a sheet (A4 or A3, portrait or landscape, margin) holds a grid of tiles; each tile is
  divided into a fine grid. Both grids are shown in the editor as faint guides.
- **Strokes placed by hand**: click a start point, any number of intermediate points and an end point; clicks snap
  to fine-grid points. Between two clicks the stroke follows the lattice with horizontal, vertical and 45° diagonal
  moves only (when two points are not on one such line: a diagonal part, then a straight part).
- **Random stroke**: a button adds a stroke that zig-zags through the picture by itself and **respects the tiles**:
  it walks from tile to tile, and inside a tile it zig-zags along the fine grid, filling part of that tile before
  moving on, so the tiles show in the drawing. It is reproducible from its seed and parameters; a new seed gives
  another one.
- **Colours**: each stroke has a colour; each colour is one pen. A small pen list (name + colour) with Micha's
  pens.
- **Editing**: select a stroke, delete it, change its colour; undo/redo.
- **Save/load** the drawing as JSON.
- **Export**: one SVG per colour plus a combined preview SVG, in mm on the chosen sheet, polylines in a `<g>` with
  the stroke colour, as the other drawings do, ready for `gcode.py` and `rescale.py`.

## Non-goals

- G-code or sending to the plotter from the browser (the Python pipeline does that).
- Curves, free (off-grid) points, fills, text.
- Tracing a photo or image into tiles (Micha places strokes, or asks for random ones).

## Anti-goals

- Lines that leave the lattice or look displaced: everything stays on grid points.
- The same line drawn twice by the same pen (wears the paper, looks blotchy with felt tips).
- A preview that differs from what gets plotted: the editor shows the strokes exactly as exported.

## Constraints

- Plotter: A4 travel, A3 via `rescale.py` (scale ≤ ~1.2 for a full-sheet A4 design). Felt tips draw ~1.3 mm wide
  and need ≥ 2 mm line spacing; fine ballpoints are fine at ~1 mm.
- Strokes under 1 mm are dropped by `gcode.py`, so the fine grid spacing must be well above that.
- Existing browser tools (`drawings/pool/`) are plain HTML + ES modules, no build step; this tool follows that.

## Approaches

1. **Browser page like the Pool Editor** (*chosen*): HTML + ES modules in `drawings/grid/`, SVG view, JSON
   save/load, per-colour SVG export into the existing pipeline. Clicking points is what a browser does well; the
   pipeline is proven.
2. The same, plus sending to the plotter from the browser (Web Serial). Saves a few commands but duplicates the
   checks in `gcode.py`/`rescale.py`/`send.py`, and pen changes are coordinated by Claude anyway.

Micha picked 1.

## Decided with Micha

- Strokes are placed by clicking start, intermediate and end points on the grid.
- Moves: horizontal, vertical and diagonal.
- A random stroke can be added that zig-zags through the picture; it respects the big squares (option "2" in the
  conversation: the tiles show up by themselves because the stroke behaves differently per tile).
- Strokes can have different colours.
- A random stroke is **one continuous line**: the pen stays down from tile to tile, and the lines that carry it
  from one tile into the next are part of the drawing.

## Design (how) — builder's calls unless marked above

**Where**: `drawings/grid/index.html` plus modules; opens from a local static server or by double-click like
`drawings/pool/`. Drawings saved as `drawings/grid/<name>.json`; exports downloaded into `drawings/grid/<name>/`.

**Coordinates**: every point is an integer pair (i, j) on the fine lattice; fine spacing `f = tile / n` mm, where
`tile` is the tile size in mm and `n` the subdivisions per tile. The grid is centred on the sheet inside the
margin. Defaults: A4 portrait, margin 15 mm, tile 20 mm, n = 6 (f ≈ 3.3 mm) → 9 × 13 tiles. Grid settings can be
changed while strokes exist; strokes keep their lattice coordinates, and those that fall outside are flagged.
Export clips flagged strokes to the grid (their lattice edges outside the grid are dropped) and says how many
strokes were clipped, so nothing ever goes past the margin. *(My call.)*

**Drawing model** (JSON):
```
{ sheet: {size: "A4", orient: "portrait", margin: 15}, grid: {tile: 20, n: 6},
  pens: [{name, colour}], strokes: [{id, pen, kind: "manual"|"random", points: [[i,j],...], params?}] }
```
For a manual stroke `points` are the clicked points; the lattice path between them is derived (diagonal first,
then straight). A random stroke stores its `params` (seed and settings) and its generated points, so it reloads
the same; "re-roll" makes a new seed.

**Random stroke** (first version; tune by eye):
- Parameters: number of tiles to visit, fill range (min–max fraction of a tile's lines drawn, e.g. 0.3–1.0),
  allowed line steps (draw every 1st, 2nd or 3rd fine line), allowed directions (horizontal, vertical, diagonal),
  pen, seed. Fill, step and direction are picked **per tile** from the seed, so neighbouring tiles differ in
  density as in the tile portrait. *(My call.)*
- Tile walk: start in a random tile; step to a random neighbouring tile (8 directions), avoiding tiles already
  visited by this stroke when possible.
- Inside a tile: pick a direction; zig-zag along the fine lines of the tile in that direction (serpentine, like
  the hatching in the tile portrait), drawing `fill` of them, then leave through a grid point on the edge shared
  with the next tile. The zig-zag is ordered to progress from the entry edge towards the exit edge, so the
  connecting moves stay short (all moves on the lattice, pen down throughout). The varying fill and direction per tile is what makes tiles readable but loose.

**Interaction**: click adds a point to the current stroke; double-click or Enter ends it; Esc cancels;
Backspace removes the last point. Click on a stroke selects it; Delete removes it; pen buttons recolour the
selection or set the pen for the next stroke. Undo/redo over the whole drawing state.

**Export**: per pen, split all its strokes into unit lattice edges, drop duplicates (removes doubled lines), and
join the remaining edges back into as few polylines as possible (walk from odd-degree points first). Files:
`<name>-1-<pen>.svg`, `<name>-2-<pen>.svg`, … in pen order, and `<name>-preview.svg`. Lines of different pens on
the same edge are both kept (overprinting is a choice).

**Tests**: node tests (no framework, `node --test`) for the lattice path between two points, the random stroke
(stays on the lattice, inside the grid, deterministic for a seed, visits tiles as asked) and the export
(no duplicate edges, total length preserved minus duplicates).

## Left to the builder

- Exact look of the editor (layout, guide colours, selection highlight).
- Default pen list (start from the pens in the memory/README: Stabilo 68 teal, red, orange, blue, black; uni-ball
  fine pens).
- Tuning of random-stroke defaults after a first preview.
