"""Parametric bike cargo cage / bottle holder, rebuilt from orof.net's generator.

Geometry follows the Orof output (sampled at width 50-200, height 80-340,
radius 50-300, thickness 1-5):
  * curved plate: inner radius R, thickness T, outer chord width W, height H
  * obround side slots, rows = floor(H / 60), columns chosen to keep a gap
  * shallow obround recess down the inside centre line
 * raised rear rail with M5 keyhole mounts on a 64 mm pitch, centered on the
   slot-row layout so they stay in the centre recesses
 * flat top and bottom faces, with square corners (no corner rounding)

Deliberate differences from the web generator:
  * orof.net currently ignores `type` and `bottom`; this model adds a real
    bottom shelf when `bottom = 1`
  * the rear rail is solid instead of the generator's hollow, partly-detached
    rail; outside appearance and the M5 keyhole mount function are unchanged
  * keyhole mounts are centered on the slot rows by default instead of fixed
    at z = 32 + 64k, so they stay inside the centre recesses as height changes

Edit the numbers below and rerun the script; it prints the bounds and writes
the default STEP/STL into exports/.
"""

import math
import sys
from pathlib import Path

import build123d as bd

# --- Main cargo dimensions (mm) ---
WIDTH = 100.0  # chord width at outer arc; 0-wrap auto uses this (max semicircle)
HEIGHT = 260.0  # 80-340
RADIUS = 50.0  # 50-300
THICKNESS = 3.0  # 1-5
# Arc coverage as % of a full circle. 0 derives the arc from WIDTH (max 50% =
# semicircle). Set 60 to wrap 216 degrees, gripping past the bottle's equator.
WRAP = 0.0  # 0=auto, 1-100 (50=semicircle)

# --- Bottom shelf (0 = off, 1 = on; the web option is currently ignored) ---
BOTTOM = 0
BOTTOM_DEPTH = 15.0  # 5-40
BOTTOM_THICKNESS = 4.0  # 2-5

# --- Slot layout (0 for cols/rows/slot_width means auto, as Orof does) ---
SLOT_WIDTH = 0.0  # 0-20
COLS = 0  # per side, 0-10
ROWS = 0  # 0-10
ROW_GAP = 8.0  # 2-30
EDGE_MARGIN = 7.0  # 2-20
MIN_GAP = 3.4  # 1-20
POCKET_WIDTH = 14.0  # centre recess width, independent of side slots
POCKET_DEPTH = 2.0  # 0-5

# --- Rear rail and M5 keyhole mounting (z_pitch = 64 mm bike standard) ---
RAIL_HEIGHT = 4.0  # 0-12
RAIL_TOP_WIDTH = 12.0  # 8-30
RAIL_BASE_WIDTH = 16.0  # 8-40
MOUNT_BOLT = 5.0  # 3-8
MOUNT_PITCH = 64.0  # 20-120
MOUNT_Z0 = 0.0  # 0=auto (centered on the slot rows), >0 first keyhole height (10-100)
MOUNT_HOLES = 0  # 0 = auto, up to 10

BOTTOM_MARGIN = 5.0  # bottom of the first slot row, matching Orof

DEFAULTS = {
    "width": WIDTH,
    "height": HEIGHT,
    "radius": RADIUS,
    "thickness": THICKNESS,
    "wrap": WRAP,
    "bottom": BOTTOM,
    "bottom_depth": BOTTOM_DEPTH,
    "bottom_thickness": BOTTOM_THICKNESS,
    "slot_width": SLOT_WIDTH,
    "cols": COLS,
    "rows": ROWS,
    "row_gap": ROW_GAP,
    "edge_margin": EDGE_MARGIN,
    "min_gap": MIN_GAP,
    "pocket_width": POCKET_WIDTH,
    "pocket_depth": POCKET_DEPTH,
    "rail_height": RAIL_HEIGHT,
    "rail_top_width": RAIL_TOP_WIDTH,
    "rail_base_width": RAIL_BASE_WIDTH,
    "mount_bolt": MOUNT_BOLT,
    "mount_pitch": MOUNT_PITCH,
    "mount_z0": MOUNT_Z0,
    "mount_holes": MOUNT_HOLES,
}


# ---------------------------------------------------------------------------
# construction helpers
# ---------------------------------------------------------------------------

def _wire_face(points):
    """Closed planar polygon from 2D points, as a face."""
    edges = [
        bd.Line(points[i], points[(i + 1) % len(points)])
        for i in range(len(points))
    ]
    return bd.make_face(bd.Wire(edges))


def _annular_sector(r_in, r_out, height, alpha, z0=0.0):
    """Annular sector r_in..r_out, +/-alpha about +Y, z0..z0+height."""
    outer = bd.Cylinder(r_out, height, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    inner = bd.Cylinder(r_in, height, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    tube = outer - inner

    if alpha >= math.pi - 1e-9:
        # Full circle: no radial opening to cut.
        sector = tube
    elif alpha > math.pi / 2 + 1e-9:
        # Past a semicircle: remove the wedge of angular width 2*(pi-alpha)
        # centred on -Y instead of keeping a +Y wedge.
        beta = math.pi - alpha
        length = (r_out + 2.0) / math.cos(beta)
        gap = bd.extrude(
            _wire_face([
                (0.0, 0.0),
                (-length * math.sin(beta), -length * math.cos(beta)),
                (length * math.sin(beta), -length * math.cos(beta)),
            ]),
            amount=height,
        )
        sector = tube - gap
    elif alpha >= math.pi / 2 - 1e-9:
        clip = bd.Box(
            2 * r_out + 4,
            r_out + 4,
            height,
            align=(bd.Align.CENTER, bd.Align.MIN, bd.Align.MIN),
        )
        sector = tube & clip
    else:
        length = (r_out + 2.0) / math.cos(alpha)
        clip = bd.extrude(
            _wire_face([
                (0.0, 0.0),
                (length * math.sin(alpha), length * math.cos(alpha)),
                (-length * math.sin(alpha), length * math.cos(alpha)),
            ]),
            amount=height,
        )
        sector = tube & clip

    return bd.Pos(0, 0, z0) * sector if z0 else sector


def _slot_profile(width, height):
    """Vertical obround slot in local (u, z), centred on the origin."""
    return bd.SlotOverall(height, width, rotation=90)


def _keyhole_profile(bolt):
    """M5-style keyhole in local (u, z): round head circle below, slot above."""
    slot_len = 1.7 * bolt
    return (
        bd.Circle(bolt)
        + bd.Pos(0, slot_len / 2.0) * bd.Rectangle(bolt, slot_len)
        + bd.Pos(0, slot_len) * bd.Circle(bolt / 2.0)
    )


def _radial_cut(profile, r0, z_center, theta, depth):
    """Extrude a local (u, z) profile along the radial direction at theta."""
    s, c = math.sin(theta), math.cos(theta)
    plane = bd.Plane(
        origin=(r0 * s, r0 * c, z_center),
        x_dir=(-c, s, 0.0),
        z_dir=(s, c, 0.0),
    )
    return bd.extrude(plane * profile, amount=depth)


def _radial_start(radius, half_width):
    """Start radius where a straight radial cutter stays inside the inner wall.

    A cutter prism is straight, so a profile at tangential offset u sits at
    sqrt(r0^2 + u^2) from the cage axis. Starting at radius - 1 leaves a sliver
    of material on the inner face when the slot is wide relative to the radius.
    """
    inner = math.sqrt(max(radius * radius - half_width * half_width, 0.0))
    return max(0.0, inner - 1.0)


def build_cage(
    *,
    width=100.0,
    height=260.0,
    radius=50.0,
    thickness=3.0,
    wrap=0.0,
    bottom=0,
    bottom_depth=15.0,
    bottom_thickness=4.0,
    slot_width=0.0,
    cols=0,
    rows=0,
    row_gap=8.0,
    edge_margin=7.0,
    min_gap=3.4,
    pocket_width=14.0,
    pocket_depth=2.0,
    rail_height=4.0,
    rail_top_width=12.0,
    rail_base_width=16.0,
    mount_bolt=5.0,
    mount_pitch=64.0,
    mount_z0=0.0,
    mount_holes=0,
):
    """Build one cargo cage. All dimensions in millimetres.

    The return value is a build123d solid. The web generator's parameters map
    directly to width, height, radius, thickness and bottom.
    """
    width = float(width)
    height = float(height)
    radius = float(radius)
    thickness = float(thickness)
    wrap = float(wrap)
    bottom = bool(bottom)
    pocket_width = float(pocket_width)

    outer_r = radius + thickness
    if wrap > 0.0:
        if wrap > 100.0 + 1e-9:
            raise ValueError("wrap must be between 0 and 100 percent of a circle")
        # Explicit arc coverage: 50% is a semicircle, 60% wraps 216 degrees.
        alpha = math.pi * min(wrap, 100.0) / 100.0
    else:
        # The generator truncates the plate at chord width W on the outer
        # surface, clamping to a half cylinder when W exceeds the outer
        # diameter.
        ratio = min(width / (2.0 * outer_r), 1.0)
        alpha = math.asin(ratio)
    s_half = radius * alpha  # arc length from centre line to edge, inner face

    # --- optional bottom shelf, laid out before the rows so it adds to their margin ---
    shelf_t = 0.0
    shelf_depth = 0.0
    if bottom:
        shelf_depth = min(float(bottom_depth), radius - 5.0)
        if shelf_depth > 0 and float(bottom_thickness) > 0:
            shelf_t = float(bottom_thickness)

    # --- rows and columns, matching the sampled Orof layout ---
    # The bottom margin sits above the shelf, so the shelf does not eat into it.
    bottom_margin = BOTTOM_MARGIN + shelf_t
    nrows = rows if rows > 0 else max(1, int(height // 60.0))
    row_h = (height - bottom_margin - nrows * row_gap) / nrows
    if row_h <= 2.0:
        raise ValueError("height is too small for the requested rows / row_gap")
    row_zs = [bottom_margin + i * (row_h + row_gap) for i in range(nrows)]
    row_centers = [z + row_h / 2.0 for z in row_zs]

    if cols > 0:
        ncols = int(cols)
    else:
        probe_w = 14.0 if slot_width <= 0 else float(slot_width)
        ncols = max(1, int(math.floor((s_half - probe_w) / (probe_w + min_gap))))

    if slot_width > 0:
        w_slot = float(slot_width)
    elif ncols == 1:
        w_slot = min(max(0.2 * width, 10.0), 16.0)
    else:
        w_slot = 14.0

    w_key = max(pocket_width, 0.0)
    start = w_key / 2.0
    end = s_half - edge_margin
    gap = (end - start - ncols * w_slot) / ncols
    if gap <= 0.0:
        raise ValueError("too many columns for this width/radius/thickness")
    centers_s = [
        start + gap + w_slot / 2.0 + i * (gap + w_slot)
        for i in range(ncols)
    ]

    # --- main curved plate ---
    body = _annular_sector(radius, outer_r, height, alpha)

    # --- rear rail (solid; the web version is hollow) ---
    if rail_height > 0 and rail_top_width > 0:
        y1 = outer_r + rail_height
        half_base = max(rail_base_width, rail_top_width) / 2.0
        half_top = min(rail_base_width, rail_top_width) / 2.0
        # Base corners sit on the outer arc, so the rail meets the curved
        # plate instead of overhanging it with a flat base.
        y_base = math.sqrt(max(outer_r * outer_r - half_base * half_base, 0.0))
        rail_pts = [
            (-half_base, y_base),
            (half_base, y_base),
            (half_top, y1),
            (-half_top, y1),
        ]
        rail = bd.extrude(_wire_face(rail_pts), amount=height)
        if y_base < radius:
            # A wide base chord dips into the bottle cavity: trim it flush.
            rail -= bd.Cylinder(
                radius, height, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
            )
        body = body + rail

    # --- optional bottom shelf ---
    if shelf_t > 0:
        body = body + _annular_sector(radius - shelf_depth, radius, shelf_t, alpha)

    # --- cutters ---
    cutters = []
    side_r0 = _radial_start(radius, w_slot / 2.0)
    side_depth = outer_r + 1.0 - side_r0

    # side slots (full through)
    side_profile = _slot_profile(w_slot, row_h)
    for zc in row_centers:
        for s_c in centers_s:
            theta = s_c / radius
            cutters.append(_radial_cut(side_profile, side_r0, zc, theta, side_depth))
            cutters.append(_radial_cut(side_profile, side_r0, zc, -theta, side_depth))

    # shallow centre pockets on the inner face; width is independent of side slots
    if pocket_depth > 0 and w_key > 0:
        pocket_r0 = _radial_start(radius, w_key / 2.0)
        pocket_depth_r = radius + pocket_depth - pocket_r0
        pocket_profile = _slot_profile(w_key, row_h)
        for zc in row_centers:
            cutters.append(
                _radial_cut(pocket_profile, pocket_r0, zc, 0.0, pocket_depth_r)
            )

    # M5 keyhole mount slots through plate + rail, on a 64 mm pitch
    top_extent = 1.7 * mount_bolt + mount_bolt / 2.0
    manual_z0 = float(mount_z0)
    nominal_z0 = manual_z0 if manual_z0 > 0 else 32.0  # Orof's first keyhole
    if mount_holes > 0:
        n_mount = int(mount_holes)
    else:
        n_mount = max(0, int(math.floor((height - nominal_z0 - top_extent) / mount_pitch)) + 1)
    if manual_z0 > 0:
        mount_zs = [manual_z0 + k * mount_pitch for k in range(n_mount)]
    else:
        # Center the pattern on the slot-row layout so a keyhole stays in its
        # centre recess as height changes within one row count.
        mid = (bottom_margin + height - row_gap) / 2.0
        mount_zs = [
            mid + (k - (n_mount - 1) / 2.0) * mount_pitch
            for k in range(n_mount)
        ]
    keyhole_profile = _keyhole_profile(mount_bolt)
    keyhole_r0 = _radial_start(radius, mount_bolt)
    keyhole_depth = (outer_r + max(rail_height, 0.0) + 1.0 - keyhole_r0)
    for zk in mount_zs:
        cutters.append(_radial_cut(keyhole_profile, keyhole_r0, zk, 0.0, keyhole_depth))

    if cutters:
        body = body - cutters

    body.label = "cargo_cage"
    body.color = "#6f9ceb"
    return body


def cargo_cage(**overrides):
    """Build the cage from the module defaults plus any keyword overrides."""
    return build_cage(**{**DEFAULTS, **overrides})


def main(argv=None):
    import argparse

    argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(
        description="Build a parametric bike cargo cage / bottle mount. "
                    "Run with no options to rebuild exports/cargo_cage_default.*, "
                    "or use --gui for sliders and a live 3D preview.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--gui", action="store_true", help="open the interactive GUI")
    g = parser.add_argument_group("main dimensions (mm)")
    g.add_argument("--width", type=float, default=WIDTH, help="chord width at outer arc (50-200)")
    g.add_argument("--height", type=float, default=HEIGHT, help="plate height (80-340)")
    g.add_argument("--radius", type=float, default=RADIUS, help="inner bend radius (20-300)")
    g.add_argument("--thickness", type=float, default=THICKNESS, help="plate thickness (1-5)")
    g.add_argument("--wrap", type=float, default=WRAP,
                   help="arc coverage as %% of full circle (0=derive from width, "
                        "50=semicircle, 60=216 degrees)")
    g.add_argument("--bottom", action="store_true", default=bool(BOTTOM),
                   help="add the bottom shelf")
    g.add_argument("--bottom-depth", type=float, default=BOTTOM_DEPTH, help="shelf reach (5-40)")
    g.add_argument("--bottom-thickness", type=float, default=BOTTOM_THICKNESS,
                   help="shelf thickness (2-5)")

    g = parser.add_argument_group("slot layout (mm; 0 = automatic)")
    g.add_argument("--slot-width", type=float, default=SLOT_WIDTH, help="side slot width (0-20)")
    g.add_argument("--cols", type=int, default=COLS, help="slot columns per side (0-10)")
    g.add_argument("--rows", type=int, default=ROWS, help="slot rows (0-10)")
    g.add_argument("--row-gap", type=float, default=ROW_GAP, help="gap between slot rows (2-30)")
    g.add_argument("--edge-margin", type=float, default=EDGE_MARGIN,
                   help="slot margin from the side edge (2-20)")
    g.add_argument("--min-gap", type=float, default=MIN_GAP, help="minimum gap between slots (1-20)")
    g.add_argument("--pocket-width", type=float, default=POCKET_WIDTH,
                   help="centre recess width (4-40), independent of side slots")
    g.add_argument("--pocket-depth", type=float, default=POCKET_DEPTH,
                   help="centre recess depth (0-5; 0 = off)")

    g = parser.add_argument_group("rear rail and keyhole mounts (mm)")
    g.add_argument("--rail-height", type=float, default=RAIL_HEIGHT, help="rail height above plate (0-12)")
    g.add_argument("--rail-top-width", type=float, default=RAIL_TOP_WIDTH, help="rail top width (8-30)")
    g.add_argument("--rail-base-width", type=float, default=RAIL_BASE_WIDTH, help="rail base width (8-40)")
    g.add_argument("--mount-bolt", type=float, default=MOUNT_BOLT, help="keyhole bolt size (3-8)")
    g.add_argument("--mount-pitch", type=float, default=MOUNT_PITCH, help="keyhole pitch (20-120)")
    g.add_argument("--mount-z0", type=float, default=MOUNT_Z0,
                   help="first keyhole height (0 = auto, centered on the slot rows)")
    g.add_argument("--mount-holes", type=int, default=MOUNT_HOLES,
                   help="number of keyhole mounts (0 = automatic)")

    g = parser.add_argument_group("output")
    g.add_argument("--step", type=Path, help="write STEP to this path")
    g.add_argument("--stl", type=Path, help="write STL to this path")
    g.add_argument("--no-export", action="store_true",
                   help="with no other options, skip writing exports/cargo_cage_default.*")
    args = parser.parse_args(argv)

    keys = list(DEFAULTS)
    kwargs = {key: getattr(args, key) for key in keys}
    if args.gui:
        from cargo_cage_gui import main as gui_main
        return gui_main(kwargs)

    shape = build_cage(**kwargs)
    bb = shape.bounding_box()
    print(f"bounds {bb.size.X:.2f} x {bb.size.Y:.2f} x {bb.size.Z:.2f} mm, "
          f"volume {shape.volume:.0f} mm^3")

    step, stl = args.step, args.stl
    if not argv and not args.no_export:
        exports = Path(__file__).resolve().parent.parent / "exports"
        exports.mkdir(exist_ok=True)
        step = exports / "cargo_cage_default.step"
        stl = exports / "cargo_cage_default.stl"

    written = []
    if step:
        step = Path(step)
        step.parent.mkdir(parents=True, exist_ok=True)
        if not bd.export_step(shape, step):
            raise RuntimeError(f"failed to write {step}")
        written.append(str(step))
    if stl:
        stl = Path(stl)
        stl.parent.mkdir(parents=True, exist_ok=True)
        if not bd.export_stl(shape, stl):
            raise RuntimeError(f"failed to write {stl}")
        written.append(str(stl))
    if written:
        print("wrote " + " and ".join(written))
    elif argv and not args.no_export:
        print("pass --step PATH and/or --stl PATH to export files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
