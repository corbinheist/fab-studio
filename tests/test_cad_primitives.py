"""Unit tests for reusable 4040 extrusion, rack hardware, and B-rep interference helpers."""

from __future__ import annotations

import math
from pathlib import Path

from build123d import Box, Location

from fab_studio.bom import Bom, BomItem
from fab_studio.cad.profiles import (
    make_4040_bar,
    make_4040_cross_section,
    make_anchor_fastener_plug,
    make_end_cap,
    make_joining_plate_2hole,
    place_corner_gusset,
)
from fab_studio.cad.rack import (
    make_brush_strip_panel,
    make_eia_rail,
    make_keystone_patch_panel,
    make_locking_caster,
    make_vented_shelf,
)
from fab_studio.cad.verify import find_solid_interferences


def test_4040_cross_section_and_bar_volume() -> None:
    face_tnutz = make_4040_cross_section("tnutz_8mm")
    face_misumi = make_4040_cross_section("misumi_10mm")
    assert 700.0 < float(face_tnutz.area) < 1200.0
    assert 700.0 < float(face_misumi.area) < 1200.0
    assert float(face_misumi.area) < float(face_tnutz.area)

    bar = make_4040_bar(500.0, "X", (0.0, 0.0, 0.0), "BAR_X", vendor_system="tnutz_8mm")
    assert bar.is_valid
    assert math.isclose(float(bar.volume), float(face_tnutz.area) * 500.0, rel_tol=1e-4)


def test_gusset_joining_plate_anchor_and_end_cap_validity() -> None:
    gusset = place_corner_gusset((0.0, 0.0, 0.0), "XZ", (1, 1), "GUSSET_0")
    plate = make_joining_plate_2hole((0.0, 0.0, 0.0), "X", "Y", 60.0, "PLATE_0")
    anchor = make_anchor_fastener_plug((0.0, 0.0, 0.0), "X", "ANCHOR_0")
    cap = make_end_cap((0.0, 0.0, 0.0), "+Z", "CAP_0")
    for part in (gusset, plate, anchor, cap):
        assert part.is_valid
        assert float(part.volume) > 0.0


def test_locking_caster_has_zero_internal_interference() -> None:
    caster_parts = make_locking_caster((20.0, 20.0), 75.0, 50.0, "-Y", "c0_r0")
    assert len(caster_parts) == 5
    for part in caster_parts:
        assert part.is_valid
    hits = find_solid_interferences(caster_parts, min_volume_mm3=0.5)
    assert hits == [], f"Unexpected internal caster overlap: {hits}"


def test_eia_rack_hardware_primitives_are_valid() -> None:
    rail = make_eia_rail("front_L", (0.0, 0.0, 0.0), "RAIL_FL")
    shelf = make_vented_shelf(380.0, 16.0, 2.5, (0.0, 0.0, 0.0), "SHELF_1")
    patch = make_keystone_patch_panel((0.0, 0.0, 0.0), "PATCH_1")
    brush = make_brush_strip_panel((0.0, 0.0, 0.0), "BRUSH_1")
    for part in (rail, shelf, patch, brush):
        assert part.is_valid
        assert float(part.volume) > 5_000.0


def test_find_solid_interferences_detects_overlap_and_clears_disjoint() -> None:
    a = Box(20.0, 20.0, 20.0)
    a.label = "A"
    b_hit = Box(20.0, 20.0, 20.0).move(Location((10.0, 0.0, 0.0)))
    b_hit.label = "B_HIT"
    b_clear = Box(20.0, 20.0, 20.0).move(Location((20.0, 0.0, 0.0)))
    b_clear.label = "B_CLEAR"

    hits = find_solid_interferences([a, b_hit])
    assert len(hits) == 1
    assert hits[0].label_a == "A"
    assert hits[0].label_b == "B_HIT"
    assert math.isclose(hits[0].volume_mm3, 4000.0, rel_tol=1e-2)

    assert find_solid_interferences([a, b_clear]) == []


def test_bom_csv_and_markdown_export(tmp_path: Path) -> None:
    bom = Bom(project="test_frame", measured=True)
    bom.add(
        BomItem(
            part_number="V-1",
            name="Vertical post",
            category="extrusion",
            material="aluminum_6063",
            profile="4040",
            length_mm=710.0,
            quantity=4,
        )
    )
    assert math.isclose(bom.total_extrusion_length_mm("4040"), 2840.0)
    csv_path = bom.write_csv(tmp_path / "bom.csv")
    md_path = bom.write_markdown(tmp_path / "bom.md")
    assert csv_path.is_file() and "V-1" in csv_path.read_text(encoding="utf-8")
    assert md_path.is_file() and "MEASURED" in md_path.read_text(encoding="utf-8")
