"""Generic typed YAML specification loader."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel


def load_spec[SpecT: BaseModel](path: Path, model: type[SpecT]) -> SpecT:
    """Load and validate a YAML specification file against a Pydantic model."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return model.model_validate(raw)
