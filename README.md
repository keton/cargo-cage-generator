# Parametric bike cargo cage / bottle mount

Build123d rebuild of the generator behind <https://orof.net/>.

- Model source + CLI: `src/cargo_cage.py`
- Interactive GUI: `src/cargo_cage_gui.py`
- Geometry checks: `src/check_cargo_cage.py`
- Exports: `exports/`
- Standalone build123d model: no CAD server or OCP required.

## What the Orof generator actually does

I downloaded STLs across the whole UI range and measured the meshes.

| Control | UI range | Default | What changes |
| --- | --- | --- | --- |
| width | 50–200 mm, step 10 | 100 | chord width at the outer arc |
| height | 80–340 mm, step 20 | 260 | plate height and row count |
| radius | 50–300 mm, step 10 | 50 | inner radius of the curved plate |
| thickness | 1–5 mm, step 1 | 3 | plate wall thickness |
| bottom | off/on | off | **ignored by the current backend** |

Two more findings:

- `type=cargo` and `type=bottle` return byte-identical STLs for the same
  dimensions. The backend uses only width, height, radius and thickness.
- `bottom=true` and `bottom=false` also return byte-identical STLs at several
  sizes. The web option currently does nothing; this rebuild implements it.

### Geometry rules recovered from the STL samples

- **Curved plate:** inner radius `R`, thickness `T`, outer radius `R+T`, arc
  centred on `+Y`, height `H`. The outer arc is cut at chord width `W`, so the
  half-angle is `alpha = asin(min(W / (2(R+T)), 1))`. If `W` exceeds the outer
  diameter, the result clamps to a half cylinder of width `2(R+T)`. Example:
  `W=150` or `W=200` at `R=50, T=3` both produce the same 106 mm wide part.
- **Side slots:** vertical obround cut-outs, nominal 14 mm wide, through the
  plate, radially pocketed at each slot's angular position.
  - Rows: `floor(H / 60)`, minimum 1. Row height
    `(H - 5 - 8 * rows) / rows`: 5 mm bottom margin, 8 mm gaps and top margin.
  - Columns per side: `floor((s_half - 14) / (14 + 3.4))`, where
    `s_half = R * alpha` is the inner-arc half length. Edge margin is 7 mm.
  - With one column per side, the slot width grows with `W`:
    `clamp(0.2 * W, 10, 16)` mm (10 at W50, 12 at W60, 14 at W70, 16 at W80).
  - Samples: W100/R50/T3 gives 2 columns per side, centers 23.82 and 47.64 mm
    along the inner arc. W200/R100/T3 gives 6 per side. W80/R45/T3 gives 1.
- **Centre recess:** shallow obround pocket and one row tall, cut 2 mm into
  the concave face on the centreline. The reference makes it 14 mm wide, or
  the one-column width above; this rebuild gives it an independent
  `pocket_width` (default 14 mm) so wide side slots do not widen the recess
  and cut away the centre spine.
- **Rear rail:** runs the full height on the convex side, 4 mm proud of the
  outer arc at the apex, 12 mm flat top, roughly 16 mm at the base. It carries
  M5 keyhole mounting slots on a standard 64 mm pitch:
  - keyhole profile: Ø10 circle, 5 mm wide slot, rounded top, 16 mm overall
  - circle centres at `z = 32 + 64k`
  - count: `floor((H - 43) / 64) + 1` (H80→1, H120→2, H200→3, H260→4,
    H340→5)
  - cut through plate + rail.
- **Corners:** the reference rounds top corners about R8 and bottom corners
  about R3 in the developed (arc length, Z) surface. This rebuild keeps them
  square and the top and bottom faces flat.
- The reference rail is actually a hollow, partly detached shell with a cavity
  under the top cap. This rebuild makes it a solid rail: stronger and simpler.
  The outside silhouette and keyhole mounting function are the same; volume is
  about 3–5 % higher on typical sizes (roughly 18 % on the thinnest 50×80×1 mm
  case).

### Examples measured from the reference STL

| W × H × R × T | Reference bounds (mm) | Rows | Cols/side | Mount holes |
| --- | --- | --- | --- | --- |
| 100 × 260 × 50 × 3 | 100 × 40.42 × 260 | 4 | 2 | 4 |
| 80 × 200 × 45 × 3 | 80 × 27.13 × 200 | 3 | 1 | 3 |
| 50 × 80 × 50 × 1 | 50 × 11.42 × 80 | 1 | 1 | 1 |
| 200 × 340 × 300 × 5 | 200 × 25.58 × 340 | 5 | 4 | 5 |
| 200 × 260 × 50 × 3 | 106 × 57 × 260 (clamped) | 4 | 3 | 4 |
| 100 × 260 × 300 × 3 | 100 × 11.11 × 260 | 4 | 2 | 4 |

The rebuild reproduces every sampled bounding box to within 0.05 mm.

## How to adjust the model

### GUI (sliders, numeric input, 3D preview)

```bash
.venv/bin/python src/cargo_cage.py --gui
# or directly:
.venv/bin/python src/cargo_cage_gui.py
```

The left side has tabs of sliders with numeric boxes: **Main** (dimensions,
wrap, and bottom shelf), **Slots** (slot width, rows, columns, gaps, recess), and
**Rail & Mount** (rail size and keyhole mounts). Changes rebuild the preview
automatically. Sliders cover common ranges; numeric boxes accept any value and
act as overrides (outside-range values are highlighted). The build is attempted
and any impossible combination is reported in the status line without crashing.
In the preview, drag to orbit and use the wheel to zoom; the bottom line reports
bounds, volume and triangle count. **Export STEP + STL…** asks for a base path
and writes both files; **Reset defaults** restores the default values.

### CLI

```bash
.venv/bin/python src/cargo_cage.py --help
.venv/bin/python src/cargo_cage.py --width 80 --height 200 --radius 45 --bottom
.venv/bin/python src/cargo_cage.py --width 80 --height 200 --radius 45 --bottom \
    --step nalgene.step --stl nalgene.stl
```

With no arguments it builds the defaults and rewrites
`exports/cargo_cage_default.*`. With parameter options it prints bounds and
volume; add `--step PATH` and/or `--stl PATH` to export. Editing the constants
at the top of `src/cargo_cage.py` changes the GUI/CLI defaults too.

Parameters:

- `width`, `height`, `radius`, `thickness` — same meanings as the web tool.
  `width` is the chord at the outer arc and therefore caps at a semicircle.
- `wrap` — arc coverage as a percentage of a full circle. `0` (default)
  derives the arc from `width`, capping at 50 % (semicircle). Set `60` to wrap
  216° around the bottle, gripping past both sides without straps; `50` is
  explicitly a semicircle, and `100` closes the tube.
- `bottom` — `0` matches the web output; `1` adds a bottom shelf.
- `bottom_depth`, `bottom_thickness` — shelf reach toward the cargo side and
  shelf height; the shelf is clamped to stay below the first slot row.
- `cols`, `rows` — `0` uses the automatic Orof layout; a positive number
  overrides it.
- `slot_width`, `edge_margin`, `min_gap`, `row_gap` — tune the slot pattern.
  `slot_width = 0` selects the automatic 14 mm / one-column width.
- `pocket_width`, `pocket_depth` — centre recess width (default 14 mm) and
  depth, independent of the side-slot layout; `pocket_depth = 0` disables it.
- `rail_height`, `rail_top_width`, `rail_base_width` — rear rail size.
- `mount_bolt`, `mount_pitch`, `mount_z0`, `mount_holes` — keyhole sizing and
  spacing. Default is M5 at 64 mm pitch, starting at z = 32 mm.

### Common settings

- **Nalgene bottle:** width 80, height 200 (≥160 for 32 oz, ≥200 for 48 oz),
  radius 45, thickness 3, `bottom = 1`. This is exported as
  `exports/cargo_cage_nalgene_bottom.*`.
- **70 mm diameter bottle:** radius 35, width 80 (clamps to the 76 mm outer
  width), height 200, thickness 3, `bottom = 1`. Add `wrap = 60` (`--wrap 60`
  or the GUI **Wrap %** control) for a 216° grip that wraps past the bottle's
  equator instead of stopping at the semicircle. Radius works below the Orof
  50 mm minimum; sliders go down to 20 mm, and numeric entry can go lower.
- **Cargo / dry bag:** measure the loaded diameter, set `radius` to that
  radius, `width` roughly 80–100 mm or more, and `height` to the supported
  length. Use `bottom = 1` for loads above about 450 g. For a rigid box, a
  larger `radius` and/or `slot_width` / `cols` override can be used to add
  strap positions.

## Standalone binaries

PyInstaller one-file builds of the GUI are in `dist/` (ignored by git):

- `dist/cargo-cage-gui` — Linux x86-64
- `dist/cargo-cage-gui.exe` — Windows x64

Both bundle Python, tkinter, build123d, nanocct and lib3mf, so no system Python
or dependencies are needed. Rebuild on the target OS (PyInstaller does not
cross-compile) with `./build_linux.sh` or `build_windows.bat`; both create or
reuse the local `.venv`, install the pinned dependencies into it and write to
`dist/`. `PYTHON` picks the base interpreter (`python3` / `python` by default)
only when `.venv` has to be created.

Pushing a git tag runs `.github/workflows/release.yml`, builds both binaries on
GitHub runners and attaches them to a draft GitHub release. The first launch
unpacks the bundle to a temp directory, so startup takes a few seconds.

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
samples and expected volume bands. Also verified with shaded snapshots from
front, back, top, bottom, left and iso cameras, and by inspecting the end
faces: one planar face at Z=0 and one at Z=H, with no corner-blend faces.

Deliberate differences from the web generator:

1. `bottom = 1` creates a real shelf instead of being ignored.
2. The rear rail is solid instead of hollow.
3. Sub-70 mm widths use the same 7 mm edge margin as larger cages; the
   reference pulls the edge margin in slightly for W50–W60. The slot widths,
   counts and keyhole positions still match.
4. Top and bottom faces are flat square-cornered caps instead of the
   reference's rounded corners; the corner blend faces are intentionally gone.
5. The centre recess width is controlled by `pocket_width` (default 14 mm)
   instead of following the side-slot width, so a single wide column per side
   cannot collapse the centre spine.
