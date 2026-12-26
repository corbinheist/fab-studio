"""Tests for mandatory laser-material and airbag-zone fabrication safety gates."""

from __future__ import annotations

import pytest

from fab_studio.patterns import generate_laser_panel, generate_quilt_panel
from fab_studio.safety import validate_laser_material, validate_quilt_zone


def test_chrome_tanned_leather_laser_is_blocked() -> None:
    with pytest.raises(ValueError, match="hexavalent chromium"):
        validate_laser_material("chrome_tanned_leather", "seat_trim")

    with pytest.raises(ValueError, match="hexavalent chromium"):
        generate_laser_panel("bad_trim", "chrome_tanned_leather", 100.0, 100.0, laser_cut=True)


def test_wool_felt_and_veg_tan_leather_pass_laser_gate() -> None:
    validate_laser_material("wool_felt", "drawer_liner")
    validate_laser_material("veg_tan_leather", "pull_tab")


def test_airbag_zone_quilt_template_is_blocked() -> None:
    with pytest.raises(ValueError, match="airbag"):
        validate_quilt_zone("seatback_outboard_bolster", airbag_zone=True)

    with pytest.raises(ValueError, match="airbag"):
        generate_quilt_panel("seatback_outboard_bolster", 120.0, 300.0, airbag_zone=True)
