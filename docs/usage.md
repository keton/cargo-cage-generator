# GUI and CLI reference

## GUI

If the project environment is set up (see
[Development and checks](development.md)), start the GUI with:

```bash
.venv/bin/python src/cargo_cage.py --gui
# or directly:
.venv/bin/python src/cargo_cage_gui.py
```

The left side has tabs of sliders with numeric boxes: **Main** (dimensions,
wrap, and bottom shelf), **Slots** (slot width, rows, columns, gaps, recess), and
**Rail & Mount** (rail size and keyhole mounts). Changes rebuild the preview
automatically. Sliders cover common ranges; numeric boxes accept any value and
act as overrides (outside-range values are highlighted); they apply on Enter or
when focus leaves the box. The build is attempted and any impossible
combination is reported in the status line without crashing.

In the preview, drag to orbit and use the wheel to zoom; the bottom line reports
bounds, volume and triangle count. **Export STEP + STL…** asks for a base path
and writes both files; **Reset defaults** restores the default values; **Reset
view** restores the starting camera angle and zoom.

## CLI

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

## Parameters

- `width`, `height`, `radius`, `thickness` — same meanings as the web tool.
  `width` is the chord at the outer arc and therefore caps at a semicircle.
- `wrap` — arc coverage as a percentage of a full circle. `0` (default)
  derives the arc from `width`, capping at 50 % (semicircle). Set `60` to wrap
  216° around the bottle, gripping past both sides without straps; `50` is
  explicitly a semicircle, and `100` closes the tube.
- `bottom` — `0` matches the web output; `1` adds a bottom shelf.
- `bottom_depth`, `bottom_thickness` — shelf reach toward the cargo side and
  shelf height; the first slot row keeps the standard bottom margin above
  the shelf.
- `cols`, `rows` — `0` uses the automatic Orof layout; a positive number
  overrides it.
- `slot_width`, `edge_margin`, `min_gap`, `row_gap` — tune the slot pattern.
  `slot_width = 0` selects the automatic 14 mm / one-column width.
- `pocket_width`, `pocket_depth` — centre recess width (default 14 mm) and
  depth, independent of the side-slot layout; `pocket_depth = 0` disables it.
- `rail_height`, `rail_top_width`, `rail_base_width` — rear rail size.
- `mount_bolt`, `mount_pitch`, `mount_z0`, `mount_holes` — keyhole sizing and
  spacing. Default is M5 at 64 mm pitch, centered on the slot rows so each
  keyhole stays inside its centre recess; set `mount_z0` > 0 for a fixed
  first-keyhole height.

## Common settings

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
