"""True 4040 metric T-slot extrusion profile, gussets, joining plates, and anchor fasteners."""

from __future__ import annotations

import copy
from functools import lru_cache
from typing import Any, Literal

from build123d import (
    Axis,
    Box,
    BuildLine,
    BuildPart,
    BuildSketch,
    Circle,
    Color,
    Cylinder,
    Face,
    Line,
    Location,
    Locations,
    Mode,
    Part,
    Plane,
    Rectangle,
    extrude,
    make_face,
)

VendorSystem = Literal["tnutz_8mm", "misumi_10mm"]


def hex_color(hex_code: str, alpha: float = 1.0) -> Color:
    """Convert a #RRGGBB string into a build123d RGBA Color."""
    raw = hex_code.strip().lstrip("#")
    return Color(
        int(raw[0:2], 16) / 255.0,
        int(raw[2:4], 16) / 255.0,
        int(raw[4:6], 16) / 255.0,
        alpha,
    )


def as_part(shape: Any) -> Part:
    """Coerce a build123d boolean or extrude result into a typed Part."""
    if isinstance(shape, Part):
        return shape
    if hasattr(shape, "solids"):
        solids = list(shape.solids())
        if solids:
            return Part(solids)
    raise TypeError(f"Expected a build123d solid or Part, got {type(shape).__name__}")


@lru_cache(maxsize=4)
def make_4040_cross_section(vendor_system: VendorSystem = "tnutz_8mm") -> Face:
    """Build an accurate 40 x 40 mm 4-sided T-slot extrusion face centered at (0, 0)."""
    size = 40.0
    half = size / 2.0
    slot_w = 8.2 if vendor_system == "tnutz_8mm" else 10.2
    throat_depth = 3.2
    cavity_w = 13.6 if vendor_system == "tnutz_8mm" else 16.0
    cavity_depth = 10.6
    center_bore_r = 5.0 if vendor_system == "tnutz_8mm" else 5.2
    corner_hole_r = 2.6
    corner_offset = 12.2
    chamfer_len = 1.5

    with BuildSketch(Plane.XY) as sk:
        c = half - chamfer_len
        with BuildLine():
            pts = [
                (-c, half),
                (c, half),
                (half, c),
                (half, -c),
                (c, -half),
                (-c, -half),
                (-half, -c),
                (-half, c),
            ]
            for idx, p0 in enumerate(pts):
                Line(p0, pts[(idx + 1) % len(pts)])
        make_face()

        Circle(radius=center_bore_r, mode=Mode.SUBTRACT)
        with Locations(
            [
                (corner_offset, corner_offset),
                (-corner_offset, corner_offset),
                (-corner_offset, -corner_offset),
                (corner_offset, -corner_offset),
            ]
        ):
            Circle(radius=corner_hole_r, mode=Mode.SUBTRACT)

        pocket_depth = cavity_depth - throat_depth
        pocket_center = half - throat_depth - pocket_depth / 2.0
        throat_center = half - throat_depth / 2.0

        for sign in (1.0, -1.0):
            with Locations((0.0, sign * throat_center)):
                Rectangle(slot_w, throat_depth + 0.4, mode=Mode.SUBTRACT)
            with Locations((0.0, sign * pocket_center)):
                Rectangle(cavity_w, pocket_depth, mode=Mode.SUBTRACT)

        for sign in (1.0, -1.0):
            with Locations((sign * throat_center, 0.0)):
                Rectangle(throat_depth + 0.4, slot_w, mode=Mode.SUBTRACT)
            with Locations((sign * pocket_center, 0.0)):
                Rectangle(pocket_depth, cavity_w, mode=Mode.SUBTRACT)

    face = sk.sketch.face()
    if face is None:
        raise RuntimeError("Failed to generate 4040 T-slot cross-section face.")
    return face


def make_4040_bar(
    length_mm: float,
    axis: Literal["X", "Y", "Z"],
    origin_min: tuple[float, float, float],
    label: str,
    *,
    vendor_system: VendorSystem = "tnutz_8mm",
    color_hex: str = "#1C1E22",
) -> Part:
    """Extrude a true 4040 T-slot bar along X, Y, or Z starting from its minimum corner."""
    ox, oy, oz = origin_min
    face = make_4040_cross_section(vendor_system)
    bar_z = as_part(extrude(face, amount=length_mm))

    if axis == "Z":
        part = bar_z.move(Location((ox + 20.0, oy + 20.0, oz)))
    elif axis == "X":
        part = bar_z.rotate(Axis.Y, 90.0).move(Location((ox, oy + 20.0, oz + 20.0)))
    else:
        part = bar_z.rotate(Axis.X, -90.0).move(Location((ox + 20.0, oy, oz + 20.0)))

    part.label = label
    part.color = hex_color(color_hex)
    return part


@lru_cache(maxsize=2)
def _master_corner_gusset() -> Part:
    """Build a cast 40 x 40 x 36 mm triangular gusset corner bracket in the +X/+Z corner."""
    leg = 38.0
    width = 36.0
    web_t = 5.5
    rib_t = 4.5

    with BuildPart() as bp:
        with Locations((leg / 2.0, 0.0, web_t / 2.0)):
            Box(leg, width, web_t)
        with Locations((web_t / 2.0, 0.0, leg / 2.0)):
            Box(web_t, width, leg)

        with BuildSketch(Plane.XZ) as rib_sk:
            with BuildLine():
                Line((web_t, web_t), (leg, web_t))
                Line((leg, web_t), (web_t, leg))
                Line((web_t, leg), (web_t, web_t))
            make_face()
        rib_face = rib_sk.sketch.face()
        if rib_face is not None:
            for y_off in (width / 2.0 - rib_t, -width / 2.0):
                extrude(rib_face.move(Location((0.0, y_off, 0.0))), amount=rib_t)

        with Locations((22.0, 0.0, web_t + 2.2)):
            Cylinder(radius=7.0, height=4.4)
        with Locations((web_t + 2.2, 0.0, 22.0)):
            Cylinder(radius=7.0, height=4.4, rotation=(0.0, 90.0, 0.0))

    part = bp.part
    if part is None:
        raise RuntimeError("Failed to build master 4040 corner gusset.")
    return part


def place_corner_gusset(
    vertex: tuple[float, float, float],
    plane: Literal["XZ", "YZ", "XY"],
    signs: tuple[int, int],
    label: str,
) -> Part:
    """Orient and place a cast 4040 corner gusset at an inside beam-to-beam vertex."""
    base = copy.copy(_master_corner_gusset())
    s1, s2 = signs

    if plane == "XZ":
        if (s1, s2) == (1, 1):
            p = base
        elif (s1, s2) == (-1, 1):
            p = base.rotate(Axis.Z, 180.0)
        elif (s1, s2) == (1, -1):
            p = base.rotate(Axis.X, 180.0)
        else:
            p = base.rotate(Axis.Y, 180.0)
    elif plane == "YZ":
        p0 = base.rotate(Axis.Z, 90.0)
        if (s1, s2) == (1, 1):
            p = p0
        elif (s1, s2) == (-1, 1):
            p = p0.rotate(Axis.Z, 180.0)
        elif (s1, s2) == (1, -1):
            p = p0.rotate(Axis.Y, 180.0)
        else:
            p = p0.rotate(Axis.X, 180.0)
    else:
        p0 = base.rotate(Axis.X, -90.0)
        if (s1, s2) == (1, 1):
            p = p0
        elif (s1, s2) == (-1, 1):
            p = p0.rotate(Axis.Y, 180.0)
        elif (s1, s2) == (1, -1):
            p = p0.rotate(Axis.X, 180.0)
        else:
            p = p0.rotate(Axis.Z, 180.0)

    placed = p.move(Location(vertex))
    placed.label = label
    placed.color = hex_color("#2A2D32")
    return placed


def make_joining_plate_2hole(
    center: tuple[float, float, float],
    normal_axis: Literal["X", "Y", "Z"],
    span_axis: Literal["X", "Y", "Z"],
    length_mm: float,
    label: str,
    *,
    width_mm: float = 36.0,
    thickness_mm: float = 5.0,
) -> Part:
    """Build a flat anodized aluminum 4040 joining plate with two M8 BHCS heads."""
    dims = {"X": width_mm, "Y": width_mm, "Z": width_mm}
    dims[normal_axis] = thickness_mm
    dims[span_axis] = length_mm
    plate = Box(dims["X"], dims["Y"], dims["Z"]).move(Location(center))
    plate.label = label
    plate.color = hex_color("#343331")
    return plate


def make_anchor_fastener_plug(
    center: tuple[float, float, float],
    axis: Literal["X", "Y", "Z"],
    label: str,
) -> Part:
    """Represent a recessed M8 internal anchor fastener hidden inside a 4040 T-slot."""
    cyl = Cylinder(radius=3.5, height=16.0)
    if axis == "X":
        cyl = cyl.rotate(Axis.Y, 90.0)
    elif axis == "Y":
        cyl = cyl.rotate(Axis.X, 90.0)
    plug = cyl.move(Location(center))
    plug.label = label
    plug.color = hex_color("#878580")
    return plug


def make_end_cap(
    origin_min: tuple[float, float, float],
    face_axis: Literal["+Z", "-Z", "+Y", "-Y"],
    label: str,
) -> Part:
    """Create a 40 x 40 x 4 mm molded black nylon 4040 end cap."""
    ox, oy, oz = origin_min
    if face_axis in ("+Z", "-Z"):
        cap = Box(40.0, 40.0, 4.0).move(Location((ox + 20.0, oy + 20.0, oz + 2.0)))
    else:
        cap = Box(40.0, 4.0, 40.0).move(Location((ox + 20.0, oy + 2.0, oz + 20.0)))
    cap.label = label
    cap.color = hex_color("#121316")
    return cap
