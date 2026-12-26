"""Reusable parametric CAD primitives for extrusions, racks, FreeCAD export, and B-rep checks."""

from fab_studio.cad.fcstd import export_grouped_fcstd, find_freecadcmd
from fab_studio.cad.profiles import (
    VendorSystem,
    as_part,
    hex_color,
    make_4040_bar,
    make_4040_cross_section,
    make_anchor_fastener_plug,
    make_end_cap,
    make_joining_plate_2hole,
    place_corner_gusset,
)
from fab_studio.cad.rack import (
    RACK_INNER_WIDTH_MM,
    RACK_WIDTH_MM,
    make_brush_strip_panel,
    make_eia_rail,
    make_keystone_patch_panel,
    make_locking_caster,
    make_vented_shelf,
)
from fab_studio.cad.verify import Interference, find_solid_interferences

__all__ = [
    "Interference",
    "RACK_INNER_WIDTH_MM",
    "RACK_WIDTH_MM",
    "VendorSystem",
    "as_part",
    "export_grouped_fcstd",
    "find_freecadcmd",
    "find_solid_interferences",
    "hex_color",
    "make_4040_bar",
    "make_4040_cross_section",
    "make_anchor_fastener_plug",
    "make_brush_strip_panel",
    "make_eia_rail",
    "make_end_cap",
    "make_joining_plate_2hole",
    "make_keystone_patch_panel",
    "make_locking_caster",
    "make_vented_shelf",
    "place_corner_gusset",
]
