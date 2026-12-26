"""1:1 DXF and SVG laser-cut generator for wool felt and veg-tan bridle leather."""

from __future__ import annotations

from pathlib import Path

from fab_studio.patterns.export import export_panel_dxf, export_panel_svg
from fab_studio.patterns.geometry import PatternPanel, rounded_rectangle_panel
from fab_studio.safety import validate_laser_material


def generate_laser_panel(
    name: str,
    material: str,
    width_mm: float,
    length_mm: float,
    *,
    thickness_mm: float = 3.0,
    corner_radius_mm: float = 6.0,
    laser_cut: bool = True,
) -> PatternPanel:
    """Generate a 1:1 laser-cut panel after enforcing the material safety gate."""
    if laser_cut:
        validate_laser_material(material, name)

    return rounded_rectangle_panel(
        name=name,
        material=material,
        width_mm=width_mm,
        height_mm=length_mm,
        corner_radius_mm=corner_radius_mm,
        seam_allowance_mm=0.0,
        notes=[
            f"Material: {material} ({thickness_mm:.1f} mm)",
            "Laser-cut verified: wool felt or veg-tan leather only",
        ],
    )


def export_laser_bundle(
    name: str,
    material: str,
    width_mm: float,
    length_mm: float,
    output_dir: Path,
    *,
    thickness_mm: float = 3.0,
    corner_radius_mm: float = 6.0,
    laser_cut: bool = True,
) -> dict[str, Path]:
    """Export 1:1 DXF and SVG files for a laser-cut felt or veg-tan leather part."""
    panel = generate_laser_panel(
        name=name,
        material=material,
        width_mm=width_mm,
        length_mm=length_mm,
        thickness_mm=thickness_mm,
        corner_radius_mm=corner_radius_mm,
        laser_cut=laser_cut,
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    return {
        "dxf": export_panel_dxf(panel, output_dir / f"{panel.name}.dxf"),
        "svg": export_panel_svg(panel, output_dir / f"{panel.name}.svg"),
    }
