"""1:1 DXF, SVG, and tiled Letter/A4 PDF exporters for 2D pattern panels."""

from __future__ import annotations

import math
from collections.abc import Sequence
from pathlib import Path
from typing import Literal

import svgwrite
from ezdxf.filemanagement import new as ezdxf_new
from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib.units import mm as RL_MM
from reportlab.pdfgen import canvas as pdf_canvas

from fab_studio.patterns.geometry import PatternPanel

DXF_LAYERS: dict[str, int] = {
    "CUT": 1,             # Red
    "STITCH": 5,          # Blue
    "QUILT_GRID": 3,      # Green
    "SEAM_ALLOWANCE": 2,  # Yellow
    "NOTES": 7,           # White / Black
}

SVG_LAYER_STYLES: dict[str, tuple[str, str, str]] = {
    "CUT": ("#d62728", "0.35mm", "none"),
    "STITCH": ("#1f77b4", "0.25mm", "3,2"),
    "QUILT_GRID": ("#2ca02c", "0.20mm", "2,2"),
    "SEAM_ALLOWANCE": ("#b58900", "0.20mm", "1,2"),
    "NOTES": ("#111111", "0.20mm", "none"),
}


def _normalized_coords(
    coords: Sequence[tuple[float, ...]],
    origin_x: float,
    origin_y: float,
) -> list[tuple[float, float]]:
    return [(pt[0] - origin_x, pt[1] - origin_y) for pt in coords]


def export_panel_dxf(panel: PatternPanel, output_path: Path) -> Path:
    """Export a 1:1 millimeter DXF using the standard five-layer contract."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = ezdxf_new("R2010")
    doc.header["$INSUNITS"] = 4  # Millimeters
    for layer_name, color in DXF_LAYERS.items():
        if layer_name not in doc.layers:
            doc.layers.add(layer_name, color=color)

    msp = doc.modelspace()
    minx, miny, _, _ = panel.bounds_mm

    cut_pts = _normalized_coords(list(panel.cut_polygon.exterior.coords), minx, miny)
    msp.add_lwpolyline(cut_pts, close=True, dxfattribs={"layer": "CUT"})

    if panel.seam_allowance_mm > 0.0:
        stitch_pts = _normalized_coords(list(panel.stitch_polygon.exterior.coords), minx, miny)
        msp.add_lwpolyline(stitch_pts, close=True, dxfattribs={"layer": "STITCH"})

    for layer, line in panel.internal_lines:
        target_layer = layer if layer in DXF_LAYERS else "NOTES"
        pts = _normalized_coords(list(line.coords), minx, miny)
        msp.add_lwpolyline(pts, dxfattribs={"layer": target_layer})

    label_x = panel.cut_width_mm * 0.1
    label_y = panel.cut_height_mm * 0.5
    header = f"{panel.name} | {panel.material} | SA={panel.seam_allowance_mm:.1f}mm"
    msp.add_text(header, dxfattribs={"layer": "NOTES", "height": 5.0}).set_placement(
        (label_x, label_y)
    )
    for idx, note in enumerate(panel.notes, start=1):
        msp.add_text(note, dxfattribs={"layer": "NOTES", "height": 3.5}).set_placement(
            (label_x, label_y - idx * 6.5)
        )

    doc.saveas(str(output_path))
    return output_path


def export_panel_svg(panel: PatternPanel, output_path: Path, padding_mm: float = 10.0) -> Path:
    """Export an exact 1:1 millimeter SVG for Inkscape, plotters, or projectors."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    minx, miny, _, _ = panel.bounds_mm
    width = panel.cut_width_mm + 2.0 * padding_mm
    height = panel.cut_height_mm + 2.0 * padding_mm

    dwg = svgwrite.Drawing(
        filename=str(output_path),
        size=(f"{width:.3f}mm", f"{height:.3f}mm"),
        viewBox=f"0 0 {width:.3f} {height:.3f}",
    )

    def to_svg(pt: tuple[float, ...]) -> tuple[float, float]:
        x = (pt[0] - minx) + padding_mm
        y = height - ((pt[1] - miny) + padding_mm)
        return (round(x, 3), round(y, 3))

    groups = {layer: dwg.g(id=layer) for layer in SVG_LAYER_STYLES}

    cut_stroke, cut_w, _ = SVG_LAYER_STYLES["CUT"]
    groups["CUT"].add(
        dwg.polygon(
            points=[to_svg(p) for p in panel.cut_polygon.exterior.coords],
            fill="none",
            stroke=cut_stroke,
            stroke_width=cut_w,
        )
    )

    if panel.seam_allowance_mm > 0.0:
        st_stroke, st_w, st_dash = SVG_LAYER_STYLES["STITCH"]
        groups["STITCH"].add(
            dwg.polygon(
                points=[to_svg(p) for p in panel.stitch_polygon.exterior.coords],
                fill="none",
                stroke=st_stroke,
                stroke_width=st_w,
                stroke_dasharray=st_dash,
            )
        )

    for layer, line in panel.internal_lines:
        key = layer if layer in SVG_LAYER_STYLES else "NOTES"
        stroke, sw, dash = SVG_LAYER_STYLES[key]
        kwargs: dict[str, object] = {"fill": "none", "stroke": stroke, "stroke_width": sw}
        if dash != "none":
            kwargs["stroke_dasharray"] = dash
        groups[key].add(dwg.polyline(points=[to_svg(p) for p in line.coords], **kwargs))

    # 50 mm scale calibration bar inside NOTES layer.
    bar_x = padding_mm
    bar_y = padding_mm * 0.5
    groups["NOTES"].add(
        dwg.line(
            start=(bar_x, bar_y),
            end=(bar_x + 50.0, bar_y),
            stroke="#111111",
            stroke_width="0.4mm",
        )
    )
    groups["NOTES"].add(
        dwg.text(
            f"50 mm calibration | {panel.name} ({panel.material})",
            insert=(bar_x + 54.0, bar_y + 1.5),
            font_size="4px",
            fill="#111111",
        )
    )

    for group in groups.values():
        dwg.add(group)
    dwg.save()
    return output_path


def export_panel_tiled_pdf(
    panel: PatternPanel,
    output_path: Path,
    page_size: Literal["letter", "a4"] = "letter",
    margin_mm: float = 15.0,
) -> Path:
    """Export a 1:1 multi-page tiled PDF with registration marks and 50 mm test square."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    page_w_pt, page_h_pt = LETTER if page_size == "letter" else A4
    page_w_mm = page_w_pt / RL_MM
    page_h_mm = page_h_pt / RL_MM
    printable_w = page_w_mm - 2.0 * margin_mm
    printable_h = page_h_mm - 2.0 * margin_mm

    cols = max(1, math.ceil(panel.cut_width_mm / printable_w))
    rows = max(1, math.ceil(panel.cut_height_mm / printable_h))
    minx, miny, _, _ = panel.bounds_mm

    pdf = pdf_canvas.Canvas(str(output_path), pagesize=(page_w_pt, page_h_pt))

    for row in range(rows):
        for col in range(cols):
            tile_ox = col * printable_w
            tile_oy = row * printable_h

            pdf.setStrokeColorRGB(0.6, 0.6, 0.6)
            pdf.setLineWidth(0.4)
            pdf.rect(
                margin_mm * RL_MM,
                margin_mm * RL_MM,
                printable_w * RL_MM,
                printable_h * RL_MM,
            )
            pdf.setFont("Helvetica", 8)
            pdf.drawString(
                margin_mm * RL_MM,
                (page_h_mm - margin_mm + 3.0) * RL_MM,
                f"{panel.name} | {panel.material} | Tile R{row + 1}-C{col + 1} "
                f"({rows}x{cols}) | Print at 100% scale",
            )

            if row == 0 and col == 0:
                cal_x = (page_w_mm - margin_mm - 55.0) * RL_MM
                cal_y = (page_h_mm - margin_mm - 55.0) * RL_MM
                pdf.setStrokeColorRGB(0.0, 0.0, 0.0)
                pdf.setLineWidth(0.75)
                pdf.rect(cal_x, cal_y, 50.0 * RL_MM, 50.0 * RL_MM)
                pdf.setFont("Helvetica", 7)
                pdf.drawString(cal_x + 4.0 * RL_MM, cal_y + 24.0 * RL_MM, "50 mm x 50 mm")

            pdf.saveState()
            clip_path = pdf.beginPath()
            clip_path.rect(
                margin_mm * RL_MM,
                margin_mm * RL_MM,
                printable_w * RL_MM,
                printable_h * RL_MM,
            )
            pdf.clipPath(clip_path, stroke=0, fill=0)

            def draw_ring(
                coords: Sequence[tuple[float, ...]],
                rgb: tuple[float, float, float],
                width_pt: float,
                dash: tuple[float, ...] | None = None,
                origin_x: float = tile_ox,
                origin_y: float = tile_oy,
            ) -> None:
                pdf.setStrokeColorRGB(*rgb)
                pdf.setLineWidth(width_pt)
                if dash:
                    pdf.setDash(dash)
                else:
                    pdf.setDash()
                path = pdf.beginPath()
                for idx, pt in enumerate(coords):
                    tx = (margin_mm + (pt[0] - minx) - origin_x) * RL_MM
                    ty = (margin_mm + (pt[1] - miny) - origin_y) * RL_MM
                    if idx == 0:
                        path.moveTo(tx, ty)
                    else:
                        path.lineTo(tx, ty)
                pdf.drawPath(path, stroke=1, fill=0)

            draw_ring(list(panel.cut_polygon.exterior.coords), (0.84, 0.15, 0.16), 1.0)
            if panel.seam_allowance_mm > 0.0:
                draw_ring(
                    list(panel.stitch_polygon.exterior.coords),
                    (0.12, 0.47, 0.71),
                    0.7,
                    dash=(4.0, 3.0),
                )
            for layer, line in panel.internal_lines:
                color = (0.17, 0.63, 0.17) if layer == "QUILT_GRID" else (0.71, 0.54, 0.0)
                draw_ring(list(line.coords), color, 0.6, dash=(2.0, 2.0))

            pdf.restoreState()
            pdf.showPage()

    pdf.save()
    return output_path
