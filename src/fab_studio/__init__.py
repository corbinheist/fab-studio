"""fab-studio: reusable parametric CAD, soft-goods patterning, BOM, and verification toolkit."""

from fab_studio.bom import Bom, BomCategory, BomItem
from fab_studio.safety import (
    ALLOWED_LASER_MATERIALS,
    MaterialKind,
    validate_laser_material,
    validate_quilt_zone,
)
from fab_studio.specs import load_spec

__all__ = [
    "ALLOWED_LASER_MATERIALS",
    "Bom",
    "BomCategory",
    "BomItem",
    "MaterialKind",
    "load_spec",
    "validate_laser_material",
    "validate_quilt_zone",
]
