"""Reusable EIA-310 19-inch rack rails, shelves, patch panels, brush strips, and casters."""

from __future__ import annotations

import copy
from functools import lru_cache
from typing import Literal

from build123d import (
    Axis,
    Box,
    BuildSketch,
    Cylinder,
    Location,
    Locations,
    Mode,
    Part,
    Plane,
    Rectangle,
    extrude,
)

from fab_studio.cad.profiles import as_part, hex_color

RACK_WIDTH_MM = 482.6
RACK_INNER_WIDTH_MM = 446.0


@lru_cache(maxsize=4)
def _master_eia_rail(
    rail_h: float,
    flange: float,
    thick: float,
    u_count: int,
    u_height: float,
) -> Part:
    """Build an L-angle EIA-310 square-hole rack rail (e.g. Penn Elcom R0863/2MM-14)."""
    sq = 9.5
    u_offsets = (6.35, 22.225, 38.10)
    z_margin = (rail_h - u_count * u_height) / 2.0
    hole_x = flange / 2.0 + 1.0

    with BuildSketch(Plane.XZ) as front_sk:
        with Locations((flange / 2.0, rail_h / 2.0)):
            Rectangle(flange, rail_h)
        hole_pts = [
            (hole_x, z_margin + u_idx * u_height + dz)
            for u_idx in range(u_count)
            for dz in u_offsets
        ]
        with Locations(hole_pts):
            Rectangle(sq, sq, mode=Mode.SUBTRACT)

    front_face = front_sk.sketch.face()
    if front_face is None:
        raise RuntimeError("Failed to generate punched EIA-310 front rail face.")
    front_plate = extrude(front_face, amount=-thick)

    with BuildSketch(Plane.YZ) as ret_sk:
        with Locations((flange / 2.0, rail_h / 2.0)):
            Rectangle(flange, rail_h)
        m5_zs = [25.0 + i * ((rail_h - 50.0) / 6.0) for i in range(7)]
        with Locations([(flange / 2.0 + 1.0, z) for z in m5_zs]):
            Rectangle(5.5, 10.0, mode=Mode.SUBTRACT)
    ret_face = ret_sk.sketch.face()
    if ret_face is None:
        raise RuntimeError("Failed to generate EIA-310 return flange face.")
    return_plate = extrude(ret_face, amount=thick)

    return as_part(front_plate + return_plate)


def make_eia_rail(
    corner: Literal["front_L", "front_R", "rear_L", "rear_R"],
    origin: tuple[float, float, float],
    label: str,
    *,
    rail_h: float = 626.0,
    flange: float = 20.0,
    thick: float = 2.0,
    u_count: int = 14,
    u_height: float = 44.45,
) -> Part:
    """Instantiate one oriented EIA-310 punched L-angle rack rail."""
    master = _master_eia_rail(rail_h, flange, thick, u_count, u_height)
    if corner == "front_L":
        part = copy.copy(master).move(Location(origin))
    elif corner == "front_R":
        part = copy.copy(master).mirror(Plane.YZ).move(Location(origin))
    elif corner == "rear_L":
        part = copy.copy(master).mirror(Plane.XZ).move(Location(origin))
    else:
        part = copy.copy(master).rotate(Axis.Z, 180.0).move(Location(origin))

    part.label = label
    part.color = hex_color("#25282C")
    return part


def make_locking_caster(
    center_xy: tuple[float, float],
    total_height_mm: float,
    wheel_diameter_mm: float,
    pedal_direction: Literal["-Y", "+Y"],
    tag: str,
    *,
    plate_size_mm: float = 40.0,
) -> list[Part]:
    """Build a zero-interference total-lock polyurethane caster under a 4040 column."""
    cx, cy = center_xy
    wheel_r = wheel_diameter_mm / 2.0
    wheel_w = 24.0
    plate_t = 6.0
    swivel_h = max(total_height_mm - wheel_diameter_mm - plate_t, 8.0)
    sign_y = -1.0 if pedal_direction == "-Y" else 1.0

    # Base plate strictly touching Z = total_height_mm from below.
    plate = Box(plate_size_mm, plate_size_mm, plate_t).move(
        Location((cx, cy, total_height_mm - plate_t / 2.0))
    )
    plate.label = f"CASTER_PLATE_{tag}"
    plate.color = hex_color("#2C313A")

    # Swivel raceway collar sits strictly below plate and above wheel top (2*wheel_r).
    race_top = total_height_mm - plate_t
    race_bot = max(2.0 * wheel_r + 1.0, race_top - swivel_h)
    race_h = max(race_top - race_bot, 4.0)
    collar = Cylinder(radius=14.0, height=race_h).move(
        Location((cx, cy, race_bot + race_h / 2.0))
    )
    collar.label = f"CASTER_RACE_{tag}"
    collar.color = hex_color("#6F6E69")

    # Fork cheek plates straddle the wheel with 2 mm side clearance (zero wheel clip).
    cheek_offset = wheel_w / 2.0 + 3.5
    fork_h = wheel_r + 6.0
    fork_z = wheel_r + 3.0
    fork_l = Box(3.0, 22.0, fork_h).move(Location((cx - cheek_offset, cy, fork_z)))
    fork_r = Box(3.0, 22.0, fork_h).move(Location((cx + cheek_offset, cy, fork_z)))
    fork = as_part(fork_l + fork_r)
    fork.label = f"CASTER_FORK_{tag}"
    fork.color = hex_color("#575653")

    # Polyurethane wheel cylinder on floor Z = 0..2*wheel_r.
    wheel = Cylinder(radius=wheel_r, height=wheel_w).rotate(Axis.Y, 90.0).move(
        Location((cx, cy, wheel_r))
    )
    wheel.label = f"CASTER_WHEEL_{tag}"
    wheel.color = hex_color("#1C1B1A")

    # Total-lock red brake pedal above wheel crown, tucked inside 10 mm cabinet overhang.
    pedal_d = 10.0
    pedal_center_y = cy + sign_y * (14.0 + 4.0 + pedal_d / 2.0)  # 4 mm clear of 14 mm collar
    pedal_z = 2.0 * wheel_r + 4.0  # 2 mm above wheel crown, below base plate
    pedal = Box(16.0, pedal_d, 4.0).move(Location((cx, pedal_center_y, pedal_z)))
    pedal.label = f"CASTER_LOCK_{tag}"
    pedal.color = hex_color("#D14D41")

    return [plate, collar, fork, wheel, pedal]


def make_vented_shelf(
    depth_mm: float,
    flange_h: float,
    thick: float,
    origin_min: tuple[float, float, float],
    label: str,
    *,
    width_mm: float = RACK_WIDTH_MM,
    four_post: bool = False,
) -> Part:
    """Build a folded 19-in vented steel shelf with side flanges and EIA mounting ears."""
    ox, oy, oz = origin_min
    inner_w = RACK_INNER_WIDTH_MM
    ear_w = (width_mm - inner_w) / 2.0

    cols = 6
    rows = 4
    margin_x = 30.0
    margin_y = 35.0
    col_pitch = (inner_w - 2.0 * margin_x) / cols
    row_pitch = (depth_mm - 2.0 * margin_y) / rows
    slot_w = col_pitch * 0.72
    slot_d = row_pitch * 0.52

    with BuildSketch(Plane.XY) as deck_sk:
        with Locations((width_mm / 2.0, depth_mm / 2.0)):
            Rectangle(inner_w, depth_mm)
        pts = [
            (
                ear_w + margin_x + (c + 0.5) * col_pitch,
                margin_y + (r + 0.5) * row_pitch,
            )
            for c in range(cols)
            for r in range(rows)
        ]
        with Locations(pts):
            Rectangle(slot_w, slot_d, mode=Mode.SUBTRACT)

    deck_face = deck_sk.sketch.face()
    if deck_face is None:
        raise RuntimeError(f"Failed to sketch vented shelf '{label}'.")
    tray = extrude(deck_face, amount=thick)

    side_l = Box(thick, depth_mm, flange_h).move(
        Location((ear_w + thick / 2.0, depth_mm / 2.0, flange_h / 2.0))
    )
    side_r = Box(thick, depth_mm, flange_h).move(
        Location((width_mm - ear_w - thick / 2.0, depth_mm / 2.0, flange_h / 2.0))
    )

    ear_h = 42.0
    ears: list[Part] = [
        Box(ear_w, thick, ear_h).move(Location((ear_w / 2.0, thick / 2.0, ear_h / 2.0))),
        Box(ear_w, thick, ear_h).move(
            Location((width_mm - ear_w / 2.0, thick / 2.0, ear_h / 2.0))
        ),
    ]
    if four_post:
        ears.extend(
            [
                Box(ear_w, thick, ear_h).move(
                    Location((ear_w / 2.0, depth_mm - thick / 2.0, ear_h / 2.0))
                ),
                Box(ear_w, thick, ear_h).move(
                    Location((width_mm - ear_w / 2.0, depth_mm - thick / 2.0, ear_h / 2.0))
                ),
            ]
        )

    combined = as_part(tray + side_l + side_r)
    for ear in ears:
        combined = as_part(combined + ear)
    placed = combined.move(Location((ox, oy, oz)))
    placed.label = label
    placed.color = hex_color("#26292E")
    return placed


def make_keystone_patch_panel(origin_min: tuple[float, float, float], label: str) -> Part:
    """Build a 1U 24-port modular keystone patch panel with 24 cutouts and rear tie bar."""
    ox, oy, oz = origin_min
    w = RACK_WIDTH_MM
    h = 44.0
    t = 2.0

    ks_w = 14.5
    ks_h = 16.0
    bank_pitch = 104.0
    port_pitch = 16.8
    start_x = (w - (3 * bank_pitch + 5 * port_pitch)) / 2.0

    with BuildSketch(Plane.XZ) as face_sk:
        with Locations((w / 2.0, h / 2.0)):
            Rectangle(w, h)
        ks_pts = [
            (start_x + b * bank_pitch + p_idx * port_pitch, h / 2.0)
            for b in range(4)
            for p_idx in range(6)
        ]
        with Locations(ks_pts):
            Rectangle(ks_w, ks_h, mode=Mode.SUBTRACT)
        with Locations([(9.0, 6.35), (9.0, h - 6.35), (w - 9.0, 6.35), (w - 9.0, h - 6.35)]):
            Rectangle(10.0, 6.5, mode=Mode.SUBTRACT)

    face = face_sk.sketch.face()
    if face is None:
        raise RuntimeError(f"Failed to sketch patch panel '{label}'.")
    plate = extrude(face, amount=-t)

    top_lip = Box(RACK_INNER_WIDTH_MM, 12.0, t).move(Location((w / 2.0, 6.0, h - t / 2.0)))
    bot_lip = Box(RACK_INNER_WIDTH_MM, 12.0, t).move(Location((w / 2.0, 6.0, t / 2.0)))
    bar_l = Box(4.0, 35.0, 12.0).move(Location((24.0, 17.5, h / 2.0)))
    bar_r = Box(4.0, 35.0, 12.0).move(Location((w - 24.0, 17.5, h / 2.0)))
    rear_bar = Box(w - 44.0, 6.0, 8.0).move(Location((w / 2.0, 35.0, h / 2.0)))

    combined = as_part(plate + top_lip + bot_lip + bar_l + bar_r + rear_bar)
    placed = combined.move(Location((ox, oy, oz)))
    placed.label = label
    placed.color = hex_color("#181A1E")
    return placed


def make_brush_strip_panel(origin_min: tuple[float, float, float], label: str) -> Part:
    """Build a 1U horizontal brush pass-through strip with 420 x 26 mm cable slot."""
    ox, oy, oz = origin_min
    w = RACK_WIDTH_MM
    h = 44.0
    t = 2.0

    with BuildSketch(Plane.XZ) as face_sk:
        with Locations((w / 2.0, h / 2.0)):
            Rectangle(w, h)
        with Locations((w / 2.0, h / 2.0)):
            Rectangle(420.0, 26.0, mode=Mode.SUBTRACT)
        with Locations([(9.0, 6.35), (9.0, h - 6.35), (w - 9.0, 6.35), (w - 9.0, h - 6.35)]):
            Rectangle(10.0, 6.5, mode=Mode.SUBTRACT)

    face = face_sk.sketch.face()
    if face is None:
        raise RuntimeError(f"Failed to sketch brush strip '{label}'.")
    frame = extrude(face, amount=-t)
    shroud = Box(424.0, 18.0, 2.0).move(Location((w / 2.0, 10.0, h - 8.0))) + Box(
        424.0, 18.0, 2.0
    ).move(Location((w / 2.0, 10.0, 8.0)))

    combined = as_part(frame + shroud)
    placed = combined.move(Location((ox, oy, oz)))
    placed.label = label
    placed.color = hex_color("#202226")
    return placed
