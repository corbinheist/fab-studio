"""Command-line entry point for fab-studio toolkit smoke verification."""

from __future__ import annotations

import argparse
from importlib.metadata import version

from build123d import Box


def run_smoke() -> int:
    """Verify build123d OpenCASCADE kernel and 2D/mesh libraries."""
    import ezdxf
    import pypdf
    import reportlab
    import shapely
    import svgwrite
    import trimesh

    _ = (ezdxf, pypdf, reportlab, shapely, svgwrite, trimesh)
    test_box = Box(100.0, 50.0, 20.0)
    volume = float(test_box.volume)
    print(f"OCP OK: Box(100, 50, 20) volume = {volume:.1f} mm^3")
    print(
        "2D/Mesh stack OK:",
        f"ezdxf={version('ezdxf')}",
        f"shapely={version('shapely')}",
        f"trimesh={version('trimesh')}",
        f"svgwrite={version('svgwrite')}",
        f"reportlab={version('reportlab')}",
        f"pypdf={version('pypdf')}",
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments and run toolkit commands."""
    parser = argparse.ArgumentParser(
        prog="fab-studio",
        description="Reusable parametric CAD and soft-goods fabrication toolkit",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("smoke", help="Verify OpenCASCADE and 2D/mesh library imports")

    args = parser.parse_args(argv)
    if args.command == "smoke":
        return run_smoke()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
