"""Smoke tests for OpenCASCADE kernel and 2D/mesh library imports."""

from __future__ import annotations

import math

from build123d import Box

from fab_studio.cli import run_smoke


def test_build123d_box_volume() -> None:
    solid = Box(100.0, 50.0, 20.0)
    assert math.isclose(float(solid.volume), 100_000.0, rel_tol=1e-6)


def test_cli_smoke_returns_zero() -> None:
    assert run_smoke() == 0
