"""Mandatory fabrication safety gates.

These checks enforce two hard rules:
1. Never emit CO2 laser DXF cut files for chrome-tanned leather.
2. Never emit DIY quilting templates for seatback airbag bolster zones.
"""

from __future__ import annotations

from typing import Literal

MaterialKind = Literal[
    "wool_felt",
    "veg_tan_leather",
    "chrome_tanned_leather",
    "waxed_canvas",
    "hdpe",
    "aluminum_6063",
    "birch_ply",
    "sew_foam",
]

ALLOWED_LASER_MATERIALS: frozenset[str] = frozenset({"wool_felt", "veg_tan_leather"})


def validate_laser_material(material: str, part_name: str = "") -> None:
    """Reject materials that are unsafe or unapproved for CO2 laser cutting."""
    label = f" for '{part_name}'" if part_name else ""
    if material == "chrome_tanned_leather":
        raise ValueError(
            f"Laser cutting is prohibited{label}: chrome-tanned leather releases "
            "hexavalent chromium under a CO2 laser. Restrict laser leather cuts "
            "to veg_tan_leather."
        )
    if material not in ALLOWED_LASER_MATERIALS:
        allowed = ", ".join(sorted(ALLOWED_LASER_MATERIALS))
        raise ValueError(
            f"Material '{material}' is not approved for laser cutting{label}. "
            f"Approved materials: {allowed}."
        )


def validate_quilt_zone(panel_name: str, airbag_zone: bool) -> None:
    """Reject quilting templates that intersect a side-airbag deployment seam."""
    if airbag_zone:
        raise ValueError(
            f"Quilting template is prohibited for '{panel_name}': panel overlaps "
            "an outboard seatback airbag bolster. Limit DIY quilting to non-airbag surfaces."
        )
