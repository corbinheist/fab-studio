# fab-studio

Reusable parametric mechanical CAD, EIA-310 rack hardware, 1:1 soft-goods patterning, BOM export, FreeCAD assembly packaging, and exact B-rep interference verification library.

Downstream project repositories (for example a custom `4040` rack, workbench, or soft-goods build) depend on `fab-studio` via `[tool.uv.sources]` and hold their own YAML specs, project assemblies, and Git LFS artifacts.

## Package Layout

```text
fab-studio/
├── pyproject.toml
├── .python-version
├── LICENSE
├── NOTICE
├── AGENTS.md
├── CLAUDE.md
├── Makefile
├── src/fab_studio/
│   ├── bom.py               # Cut-list and BOM CSV/Markdown exporters
│   ├── safety.py            # Mandatory laser-material and airbag-zone gates
│   ├── specs.py             # Generic typed YAML loader
│   ├── cli.py               # Smoke-check CLI (`fab-studio smoke`)
│   ├── cad/
│   │   ├── profiles.py      # True 4040 T-slot profile, gussets, joining plates, anchors
│   │   ├── rack.py          # Punched EIA-310 rails, shelves, patch panels, brush strips, casters
│   │   ├── fcstd.py         # Grouped native FreeCAD .FCStd exporter
│   │   └── verify.py        # Exact pairwise B-rep solid interference checker
│   ├── patterns/
│   │   ├── geometry.py      # 2D Shapely pattern primitives
│   │   ├── export.py        # 5-layer DXF, 1:1 SVG, and tiled Letter/A4 PDF exporters
│   │   ├── quilting.py      # Diamond quilting grid with airbag keep-out enforcement
│   │   └── laser.py         # Felt and veg-tan laser-cut panel exporter
│   └── render/
│       └── blender_scene.py # Blender Cycles studio render helper
├── scripts/
│   ├── install-addons.sh    # FreeCAD and Blender addon installer
│   └── publish-github.sh    # Leak-checked public mirror publisher
├── docs/mcp-setup.md        # Local build123d, FreeCAD, and Blender MCP setup
└── tests/                   # Toolkit primitive, pattern, safety, and OCP smoke tests
```

## Quickstart

```bash
uv sync
uv run fab-studio smoke
make check
```

## Downstream Project Dependency

Pin `fab-studio` in a project repository's `pyproject.toml`:

```toml
[project]
dependencies = ["fab-studio"]

[tool.uv.sources]
fab-studio = { git = "https://github.com/corbinheist/fab-studio.git", rev = "<commit-sha>" }
```

## Desktop Applications and MCP Servers

Install desktop applications through the OS package manager:

- **macOS:** `make setup-mac` (runs `brew install --cask freecad blender inkscape seamly2d`)
- **Arch Linux:** `make setup-linux`
- **FreeCAD and Blender addons:** `make setup-addons`

See [docs/mcp-setup.md](docs/mcp-setup.md) for local `build123d-mcp`, `freecad-mcp`, and `mcp-for-blender` configuration.

## License and Attribution

Licensed under the **Apache License, Version 2.0** — see [LICENSE](LICENSE) and [NOTICE](NOTICE). Redistributions and derivative works must preserve the copyright notice, license text, and [NOTICE](NOTICE) attribution file, and clearly mark modified files.
