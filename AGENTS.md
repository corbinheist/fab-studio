# fab-studio Agent Instructions

Start with [README.md](README.md) for package layout, quickstart, and downstream `[tool.uv.sources]` usage, and see [docs/mcp-setup.md](docs/mcp-setup.md) for local `build123d-mcp`, `freecad-mcp`, and `mcp-for-blender` setup.

This repository holds the reusable fabrication toolkit library (`src/fab_studio`). Individual physical projects live in separate Git LFS repositories that pin `fab-studio` via `[tool.uv.sources]`.

## Core Principles

1. **Keep project specs out of the toolkit.** Never store project-specific YAML specs, assemblies, or generated binaries in `fab-studio`.
2. **Use millimeters everywhere.** All geometry, DXF exports, SVG exports, and tiled PDF exports use millimeters (`mm`). State units explicitly on parameter names (`_mm`, `_deg`, `_kg`).
3. **Verify zero solid interference.** Run `fab_studio.cad.verify.find_solid_interferences` on multi-part mechanical primitives in `tests/`.
4. **Preserve copy safety on cached solids.** Never mutate `@lru_cache` `build123d` shapes in place. Call `copy.copy()` before `.move()`, `.rotate()`, or `.mirror()`.

## Hard Safety Gates

`src/fab_studio/safety.py` enforces two mandatory rules. Do not bypass or weaken these checks:

1. **No laser DXF output for chrome-tanned leather.** CO2 laser cutting of chrome-tanned leather releases hexavalent chromium. Allow only `wool_felt` and `veg_tan_leather`.
2. **No DIY quilting templates on airbag zones.** Reject any panel with `airbag_zone=True`.

## DXF Layer Contract

Every 2D DXF pattern uses five layers:

- `CUT`: outer cut perimeter including seam allowance.
- `STITCH`: finished seam line before seam allowance.
- `QUILT_GRID`: diamond or parallel quilting guide lines.
- `SEAM_ALLOWANCE`: fold lines, box-corner cutouts, and notch marks.
- `NOTES`: part name, material callout, scale bar, and notes.

## Writing Register

Write all documentation, comments, docstrings, and commit messages in ASD-STE100 Simplified Technical English:

- Short sentences with one idea per sentence.
- Active voice with articles present.
- No idiom and no metaphor.
- Use "and", not "+".

## Verification Gate

Run these commands before committing any change:

```bash
make check
```

(`uv run ruff check .`, `pyright`, `uv run pytest`, and `uv run fab-studio smoke`).

## Public Mirror Rule

If you publish to a public GitHub mirror, run `make publish-github` (`scripts/publish-github.sh`) instead of `git push github main`. That script enforces the leak scanner and updates the isolated orphan `public` branch.
