# Geometry and Orof comparison

This project is a build123d rebuild of the generator behind
<https://orof.net/>. The model rules below were recovered by downloading STLs
across the whole Orof UI range and measuring the meshes.

## What the Orof generator does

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

## Geometry rules recovered from the STL samples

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
  - With one column per side, the slot width grows with `W` as
    `clamp(0.2 * W, 10, 16)` mm (10 mm at W50, 12 at W60, 14 at W70, 16 at W80).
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
  - keyhole profile has a Ø10 circle and a 5 mm wide slot, rounded at the top,
    16 mm overall
  - reference circle centres at `z = 32 + 64k`; this rebuild centers the
    pattern on the slot-row layout by default (`mount_z0 = 0`) so each
    keyhole stays inside its centre recess as height changes, or starts at
    `mount_z0` when that is positive
  - count is `floor((H - 43) / 64) + 1`, giving 1 at H80, 2 at H120,
    3 at H200, 4 at H260 and 5 at H340
  - cut through plate + rail.
- **Corners:** the reference rounds top corners about R8 and bottom corners
  about R3 in the developed (arc length, Z) surface. This rebuild keeps them
  square and the top and bottom faces flat.
- The reference rail is actually a hollow, partly detached shell with a cavity
  under the top cap. This rebuild makes it a solid rail: stronger and simpler.
  The outside silhouette and keyhole mounting function are the same; volume is
  about 3–5 % higher on typical sizes (roughly 18 % on the thinnest 50×80×1 mm
  case).

## Examples measured from the reference STL

| W × H × R × T | Reference bounds (mm) | Rows | Cols/side | Mount holes |
| --- | --- | --- | --- | --- |
| 100 × 260 × 50 × 3 | 100 × 40.42 × 260 | 4 | 2 | 4 |
| 80 × 200 × 45 × 3 | 80 × 27.13 × 200 | 3 | 1 | 3 |
| 50 × 80 × 50 × 1 | 50 × 11.42 × 80 | 1 | 1 | 1 |
| 200 × 340 × 300 × 5 | 200 × 25.58 × 340 | 5 | 4 | 5 |
| 200 × 260 × 50 × 3 | 106 × 57 × 260 (clamped) | 4 | 3 | 4 |
| 100 × 260 × 300 × 3 | 100 × 11.11 × 260 | 4 | 2 | 4 |

The rebuild reproduces every sampled bounding box to within 0.05 mm.

## Deliberate differences from the web generator

1. `bottom = 1` creates a real shelf instead of being ignored, with the
   slot rows shifted up so the 5 mm bottom margin sits above the shelf.
2. The rear rail is solid instead of hollow.
3. Sub-70 mm widths use the same 7 mm edge margin as larger cages; the
   reference pulls the edge margin in slightly for W50–W60. The slot widths,
   counts and keyhole positions still match.
4. Top and bottom faces are flat square-cornered caps instead of the
   reference's rounded corners; the corner blend faces are intentionally gone.
5. The centre recess width is controlled by `pocket_width` (default 14 mm)
   instead of following the side-slot width, so a single wide column per side
   cannot collapse the centre spine.
6. Keyhole mounts are centered on the slot rows by default instead of fixed
   at `z = 32 + 64k`, keeping them inside the centre recesses as the height
   changes within one row count.
