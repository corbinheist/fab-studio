"""Tests for 2D pattern geometry, 5-layer DXF, 1:1 SVG, and tiled PDF exporters."""

from __future__ import annotations

import math
from pathlib import Path

from ezdxf.filemanagement import readfile as ezdxf_readfile
from pypdf import PdfReader

from fab_studio.patterns import (
    DXF_LAYERS,
    box_liner_flat_panel,
    export_laser_bundle,
    export_panel_dxf,
    export_panel_svg,
    export_panel_tiled_pdf,
    generate_quilt_panel,
    rectangle_panel,
)


def test_rectangle_panel_seam_allowance() -> None:
    panel = rectangle_panel("sample_panel", "waxed_canvas", 200.0, 100.0, seam_allowance_mm=12.0)
    assert math.isclose(panel.cut_width_mm, 224.0, abs_tol=1e-3)
    assert math.isclose(panel.cut_height_mm, 124.0, abs_tol=1e-3)


def test_dxf_svg_and_tiled_pdf_exports(tmp_path: Path) -> None:
    panel = box_liner_flat_panel(
        name="sample_liner",
        material="waxed_canvas",
        base_length_mm=300.0,
        base_width_mm=200.0,
        wall_height_mm=120.0,
        seam_allowance_mm=12.0,
        hem_allowance_mm=20.0,
    )
    dxf_path = export_panel_dxf(panel, tmp_path / "liner.dxf")
    svg_path = export_panel_svg(panel, tmp_path / "liner.svg")
    pdf_path = export_panel_tiled_pdf(panel, tmp_path / "liner_tiled.pdf")

    doc = ezdxf_readfile(str(dxf_path))
    assert doc.header["$INSUNITS"] == 4
    for layer_name in DXF_LAYERS:
        assert layer_name in doc.layers

    svg_text = svg_path.read_text(encoding="utf-8")
    assert "mm" in svg_text
    assert "50 mm calibration" in svg_text

    reader = PdfReader(str(pdf_path))
    assert len(reader.pages) >= 4


def test_quilt_panel_and_laser_bundle(tmp_path: Path) -> None:
    quilt = generate_quilt_panel("console_lid", 180.0, 260.0, airbag_zone=False)
    assert len(quilt.internal_lines) > 8

    outputs = export_laser_bundle(
        "tray_liner",
        "wool_felt",
        160.0,
        240.0,
        tmp_path / "laser",
    )
    assert outputs["dxf"].is_file()
    assert outputs["svg"].is_file()
