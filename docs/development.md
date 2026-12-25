# Development and checks

Standalone build123d model: no CAD server or OCP required.

## Project layout

- Model source + CLI: `src/cargo_cage.py`
- Interactive GUI: `src/cargo_cage_gui.py`
- Geometry checks: `src/check_cargo_cage.py`
- Exports: `exports/`

## Local test venv

Uses standalone `build123d` only; works on the system Python 3.15 (no 3.14 or
CAD server needed):

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python src/check_cargo_cage.py
```

## Verification

```bash
.venv/bin/python src/check_cargo_cage.py
```

Checks default, Nalgene, minimum, maximum, clamped-width, wrap 50/60/100,
one-row/one-column, one-wide-column-per-side, independent-centre-recess and
bottom-shelf configurations: one valid solid, bounds against the reference
samples and expected volume bands.

The build was also verified with shaded snapshots from front, back, top,
bottom, left and iso cameras, and by inspecting the end faces: one planar face
at Z=0 and one at Z=H, with no corner-blend faces.

Reference samples and the list of deliberate differences from the web
generator are in [Geometry and Orof comparison](geometry.md).
