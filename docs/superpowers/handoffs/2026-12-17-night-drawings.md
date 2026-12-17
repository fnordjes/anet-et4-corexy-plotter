# Night drawings, 2026-12-17

Four hatched drawings, made while Micha slept. Branch `night-drawings`, not merged or pushed. Previews: `drawings/<name>/preview.svg` (made from the G-code). All G-code passes `check_gcode`; the pen-down pause is unchanged (80 ms, as decided).

| Drawing | Pens | Paper | Files, in plotting order |
|---|---|---|---|
| Interference | 2 felt tips (orange, blue) + fine black signature | white A4 | `interference-1-orange`, `-2-blue`, `-3-sign` |
| Blocks | fine ballpoints: teal, red, black | white A4 | `blocks-1-teal`, `-2-red`, `-3-black`, `-4-sign` |
| Ringed | 2 mm white, then 1 mm white | blue A4 | `ringed-1-white2`, `-2-white1`, `-3-sign` |
| Evening House | felt tips orange, blue, then fine black | white A4 (landscape picture) | `house-1-orange`, `-2-blue`, `-3-black`, `-4-sign` |

Open points to check:
- Colours are guesses from the pens Micha mentioned; any two felt tips work, and the file names say which is which.
- Blocks: the hatch spacing (0.85 / 1.5 mm) is untested with the uni-ball Eye; if the red faces flood, raise `DENSE` in `blocks.py`.
- Ringed: the 2 mm pen's circles are 3.0 mm apart where the light is strongest (Blueprint's densest spacing worked at 3.0).
- Evening House: hatch strokes are cut at the frame, so the lawn shadow has a few extra pen lifts along the edge. One small cross-stroke in Interference (a fold across a cell) was left in.
- Shared helpers in `drawings/hatchkit.py` (folded hatching of a shapely region, SVG writer).
