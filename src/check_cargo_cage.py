"""Self-checks for cargo_cage.build_cage.

Run: python src/check_cargo_cage.py
Checks one watertight solid, overall bounds and a volume band for key
configurations sampled from the Orof generator.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from cargo_cage import build_cage


def size(shape):
    b = shape.bounding_box()
    return (b.size.X, b.size.Y, b.size.Z)


def check(name, kwargs, expected_size, volume_band):
    shape = build_cage(**kwargs)
    solids = shape.solids()
    assert len(solids) == 1, f"{name}: {len(solids)} solids"
    assert shape.is_valid, f"{name}: invalid solid"
    got = size(shape)
    for axis, want, got_v in zip("XYZ", expected_size, got):
        assert abs(got_v - want) < 0.05, f"{name}: {axis} {got_v:.3f} != {want:.3f}"
    lo, hi = volume_band
    assert lo <= shape.volume <= hi, f"{name}: volume {shape.volume:.0f} outside {lo}..{hi}"
    print(f"ok  {name:12s}  bounds {got[0]:.2f} x {got[1]:.2f} x {got[2]:.2f}  vol {shape.volume:.0f} mm^3")
    return shape


if __name__ == "__main__":
    base = check("default", dict(width=100, height=260, radius=50, thickness=3),
                 (100.0, 40.42, 260.0), (68000, 71000))
    check("nalgene", dict(width=80, height=200, radius=45, thickness=3),
          (80.0, 27.13, 200.0), (42000, 45000))
    check("70mm_bottle", dict(width=80, height=200, radius=35, thickness=3, bottom=1),
          (76.0, 42.0, 200.0), (49000, 54000))
    check("minimum", dict(width=50, height=80, radius=50, thickness=1),
          (50.0, 11.42, 80.0), (5000, 6000))
    check("maximum", dict(width=200, height=340, radius=300, thickness=5),
          (200.0, 25.58, 340.0), (185000, 200000))
    check("clamped", dict(width=200, height=260, radius=50, thickness=3),
          (106.0, 57.0, 260.0), (70000, 100000))
    check("wrap50", dict(width=80, height=260, radius=50, thickness=3, wrap=50),
          (106.0, 57.0, 260.0), (70000, 100000))
    check("wrap60_35", dict(width=80, height=200, radius=35, thickness=3, wrap=60),
          (76.0, 53.74, 200.0), (59000, 62000))
    with_wrap_bottom = build_cage(
        width=80, height=200, radius=35, thickness=3, wrap=60, bottom=1
    )
    assert with_wrap_bottom.is_valid and len(with_wrap_bottom.solids()) == 1
    assert with_wrap_bottom.volume > 64000
    check("wrap100", dict(width=80, height=200, radius=35, thickness=3, wrap=100),
          (76.0, 80.0, 200.0), (73000, 76000))
    try:
        build_cage(width=80, height=200, radius=35, thickness=3, wrap=101)
    except ValueError:
        pass
    else:
        raise AssertionError("wrap > 100% must be refused")
    with_bottom = build_cage(width=100, height=260, radius=50, thickness=3, bottom=1)
    assert with_bottom.is_valid and len(with_bottom.solids()) == 1
    assert with_bottom.volume > base.volume + 4000
    assert size(with_bottom)[1] > size(base)[1]
    print(f"ok  bottom shelf  bounds {size(with_bottom)[0]:.2f} x {size(with_bottom)[1]:.2f} x {size(with_bottom)[2]:.2f}"
          f"  vol {with_bottom.volume:.0f} mm^3")
    # The 5 mm bottom margin must sit above a 5 mm shelf, so the first slot
    # row (including centre recess) starts at z = 10, not z = 5.
    thick_shelf = build_cage(
        width=100, height=260, radius=50, thickness=3,
        bottom=1, bottom_thickness=5,
    )
    assert thick_shelf.is_inside((0.0, 51.5, 7.5)), "slot cuts into shelf margin"
    assert not thick_shelf.is_inside((0.0, 51.5, 11.0)), "slot row missing above shelf"
    print("ok  shelf margin")
    # Auto keyhole mounts stay centered in the middle centre recess as height
    # changes within the same row count (180, 200, 220 all use three rows).
    for h in (180.0, 200.0, 220.0):
        cage = build_cage(width=100, height=h, radius=50, thickness=3)
        mid = (5.0 + h - 8.0) / 2.0
        assert not cage.is_inside((0.0, 52.5, mid)), f"middle mount missing at H={h}"
        assert not cage.is_inside((0.0, 52.5, mid - 64.0)), f"lower mount missing at H={h}"
        assert not cage.is_inside((0.0, 52.5, mid + 64.0)), f"upper mount missing at H={h}"
        assert cage.is_inside((0.0, 52.5, mid - 20.0)), f"stray mount hole at H={h}"
    # A positive mount_z0 still sets the first keyhole height manually.
    manual = build_cage(width=100, height=220, radius=50, thickness=3, mount_z0=32)
    assert not manual.is_inside((0.0, 52.5, 32.0))
    print("ok  mount centering")
    check("rows1cols1", dict(width=100, height=260, radius=50, thickness=3, rows=1, cols=1),
          (100.0, 40.42, 260.0), (50000, 90000))

    # A rail wider than the curved plate at its base must sit on the outer arc,
    # not overhang it and leave a void under the base corners.
    wide_rail = build_cage(
        width=100, height=260, radius=50, thickness=3,
        rail_top_width=20, rail_base_width=24,
    )
    assert wide_rail.is_valid and len(wide_rail.solids()) == 1
    assert abs(size(wide_rail)[0] - 100.0) < 0.05
    assert abs(size(wide_rail)[1] - 40.42) < 0.05
    outer_r = 53.0
    half_base = 12.0
    x_probe = half_base - 0.5
    y_arc = (outer_r * outer_r - x_probe * x_probe) ** 0.5
    probe = (x_probe, (y_arc + outer_r - 1.0) / 2.0, 10.0)
    assert wide_rail.is_inside(probe), f"void under wide rail base at {probe}"
    print(f"ok  wide_rail     bounds {size(wide_rail)[0]:.2f} x {size(wide_rail)[1]:.2f}"
          f" x {size(wide_rail)[2]:.2f}  vol {wide_rail.volume:.0f} mm^3")

    # One wide slot per side must not drag the centre recess width with it.
    wide = check(
        "cols1wide",
        dict(width=100, height=260, radius=50, thickness=3, cols=1, slot_width=36),
        (100.0, 40.42, 260.0), (62000, 64000),
    )
    narrow_pocket = build_cage(
        width=100, height=260, radius=50, thickness=3,
        cols=1, slot_width=36, pocket_width=8,
    )
    wider_pocket = build_cage(
        width=100, height=260, radius=50, thickness=3,
        cols=1, slot_width=36, pocket_width=20,
    )
    assert narrow_pocket.volume > wide.volume > wider_pocket.volume
    # The same 2 mm centre recess removes the same volume with 30 mm and 36 mm
    # side slots, proving its width is not tied to the side-slot width.
    s30_no = build_cage(
        width=100, height=260, radius=50, thickness=3,
        cols=1, slot_width=30, pocket_depth=0,
    )
    s30_yes = build_cage(
        width=100, height=260, radius=50, thickness=3,
        cols=1, slot_width=30, pocket_depth=2,
    )
    s36_no = build_cage(
        width=100, height=260, radius=50, thickness=3,
        cols=1, slot_width=36, pocket_depth=0,
    )
    removed_30 = s30_no.volume - s30_yes.volume
    removed_36 = s36_no.volume - wide.volume
    assert abs(removed_30 - removed_36) < 1.0, (removed_30, removed_36)
    # Wide slot on a small radius: the radial cutter must start inside the
    # inner wall or it leaves a leftover sliver on the inner face.
    check(
        "wide_slot_sliver",
        dict(height=180, radius=35, cols=1, slot_width=30, edge_margin=10),
        (76.0, 42.0, 180.0), (41500, 42700),
    )
    print("all checks passed")
