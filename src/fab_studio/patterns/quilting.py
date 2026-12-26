"""Diamond-pleat quilting template generator with mandatory airbag keep-out check."""

from __future__ import annotations

import math

from shapely.geometry import LineString, MultiLineString

from fab_studio.patterns.geometry import PatternPanel, rectangle_panel
from fab_studio.safety import validate_quilt_zone


def generate_quilt_panel(
    name: str,
    width_mm: float,
    length_mm: float,
    *,
    diamond_pitch_mm: float = 35.0,
    stitch_angle_deg: float = 45.0,
    seam_allowance_mm: float = 12.0,
    airbag_zone: bool = False,
    material: str = "veg_tan_leather",
) -> PatternPanel:
    """Generate a flat diamond-quilted stitch grid for a non-airbag surface."""
    validate_quilt_zone(name, airbag_zone)

    panel = rectangle_panel(
        name=name,
        material=material,
        width_mm=width_mm,
        height_mm=length_mm,
        seam_allowance_mm=seam_allowance_mm,
        notes=[
            f"Diamond pitch: {diamond_pitch_mm:.1f} mm at {stitch_angle_deg:.1f} deg",
            "Airbag bolster check: CLEAR (non-airbag surface)",
        ],
    )

    angle_rad = math.radians(stitch_angle_deg)
    slope = math.tan(angle_rad)
    step_y = diamond_pitch_mm / math.cos(angle_rad)
    diag_span = width_mm * slope + length_mm

    for direction in (1.0, -1.0):
        offset = -diag_span
        while offset <= diag_span:
            raw_line = LineString(
                [(0.0, offset), (width_mm, offset + direction * slope * width_mm)]
            )
            clipped = raw_line.intersection(panel.stitch_polygon)
            if isinstance(clipped, LineString) and clipped.length > 1.0:
                panel.internal_lines.append(("QUILT_GRID", clipped))
            elif isinstance(clipped, MultiLineString):
                for seg in clipped.geoms:
                    if seg.length > 1.0:
                        panel.internal_lines.append(("QUILT_GRID", seg))
            offset += step_y

    return panel
