"""2D soft-goods panel primitives built on shapely polygons."""

from __future__ import annotations

from dataclasses import dataclass, field

from shapely.geometry import LineString, Polygon, box


@dataclass
class PatternPanel:
    """2D flat pattern panel with cut perimeter, stitch line, and internal marks."""

    name: str
    material: str
    stitch_polygon: Polygon
    cut_polygon: Polygon
    seam_allowance_mm: float
    internal_lines: list[tuple[str, LineString]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def bounds_mm(self) -> tuple[float, float, float, float]:
        """Return (minx, miny, maxx, maxy) of the outer cut perimeter in mm."""
        return self.cut_polygon.bounds

    @property
    def cut_width_mm(self) -> float:
        """Return outer cut bounding-box width in mm."""
        minx, _, maxx, _ = self.bounds_mm
        return maxx - minx

    @property
    def cut_height_mm(self) -> float:
        """Return outer cut bounding-box height in mm."""
        _, miny, _, maxy = self.bounds_mm
        return maxy - miny


def rectangle_panel(
    name: str,
    material: str,
    width_mm: float,
    height_mm: float,
    seam_allowance_mm: float = 12.0,
    notes: list[str] | None = None,
) -> PatternPanel:
    """Create a rectangular stitch panel with a uniform mitered seam allowance."""
    stitch = box(0.0, 0.0, width_mm, height_mm)
    cut = (
        stitch.buffer(seam_allowance_mm, join_style="mitre")
        if seam_allowance_mm > 0.0
        else stitch
    )
    if not isinstance(cut, Polygon):
        raise ValueError(f"Expected Polygon cut geometry for '{name}'.")
    return PatternPanel(
        name=name,
        material=material,
        stitch_polygon=stitch,
        cut_polygon=cut,
        seam_allowance_mm=seam_allowance_mm,
        notes=list(notes or []),
    )


def rounded_rectangle_panel(
    name: str,
    material: str,
    width_mm: float,
    height_mm: float,
    corner_radius_mm: float = 6.0,
    seam_allowance_mm: float = 0.0,
    notes: list[str] | None = None,
) -> PatternPanel:
    """Create a rounded-corner 2D panel suitable for felt or veg-tan leather cuts."""
    max_r = min(width_mm, height_mm) / 2.0 - 0.1
    radius = min(max(corner_radius_mm, 0.0), max_r)
    if radius > 0.0:
        inner = box(radius, radius, width_mm - radius, height_mm - radius)
        stitch = inner.buffer(radius, quad_segs=16)
    else:
        stitch = box(0.0, 0.0, width_mm, height_mm)

    cut = (
        stitch.buffer(seam_allowance_mm, join_style="round", quad_segs=16)
        if seam_allowance_mm > 0.0
        else stitch
    )
    if not isinstance(stitch, Polygon) or not isinstance(cut, Polygon):
        raise ValueError(f"Expected Polygon geometry for '{name}'.")
    return PatternPanel(
        name=name,
        material=material,
        stitch_polygon=stitch,
        cut_polygon=cut,
        seam_allowance_mm=seam_allowance_mm,
        notes=list(notes or []),
    )


def box_liner_flat_panel(
    name: str,
    material: str,
    base_length_mm: float,
    base_width_mm: float,
    wall_height_mm: float,
    seam_allowance_mm: float,
    hem_allowance_mm: float,
    notes: list[str] | None = None,
) -> PatternPanel:
    """Create a single-piece cross-shaped flat pattern for a fitted box liner."""
    wall_total = wall_height_mm + hem_allowance_mm
    base = box(0.0, 0.0, base_length_mm, base_width_mm)
    front_wall = box(0.0, -wall_total, base_length_mm, 0.0)
    back_wall = box(0.0, base_width_mm, base_length_mm, base_width_mm + wall_total)
    left_wall = box(-wall_total, 0.0, 0.0, base_width_mm)
    right_wall = box(base_length_mm, 0.0, base_length_mm + wall_total, base_width_mm)

    stitch = base.union(front_wall).union(back_wall).union(left_wall).union(right_wall)
    cut = (
        stitch.buffer(seam_allowance_mm, join_style="mitre")
        if seam_allowance_mm > 0.0
        else stitch
    )
    if not isinstance(stitch, Polygon) or not isinstance(cut, Polygon):
        raise ValueError(f"Expected single Polygon for box liner '{name}'.")

    fold_lines = [
        ("SEAM_ALLOWANCE", LineString([(0.0, 0.0), (base_length_mm, 0.0)])),
        ("SEAM_ALLOWANCE", LineString([(0.0, base_width_mm), (base_length_mm, base_width_mm)])),
        ("SEAM_ALLOWANCE", LineString([(0.0, 0.0), (0.0, base_width_mm)])),
        ("SEAM_ALLOWANCE", LineString([(base_length_mm, 0.0), (base_length_mm, base_width_mm)])),
    ]
    return PatternPanel(
        name=name,
        material=material,
        stitch_polygon=stitch,
        cut_polygon=cut,
        seam_allowance_mm=seam_allowance_mm,
        internal_lines=fold_lines,
        notes=list(notes or []),
    )
