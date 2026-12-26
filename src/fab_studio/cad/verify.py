"""Reusable exact B-rep interference and validity verification helpers for pytest suites."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from build123d import Part


@dataclass(frozen=True)
class Interference:
    """Detected 3D solid intersection between two parts."""

    label_a: str
    label_b: str
    volume_mm3: float


def _overlaps(min_a: float, max_a: float, min_b: float, max_b: float, tol: float) -> bool:
    return (max_a - min_b) > tol and (max_b - min_a) > tol


def find_solid_interferences(
    parts: Sequence[Part],
    *,
    bbox_tol_mm: float = 0.2,
    min_volume_mm3: float = 5.0,
) -> list[Interference]:
    """Run exact pairwise OpenCASCADE boolean intersection checks across a list of Parts."""
    bboxes = [p.bounding_box() for p in parts]
    hits: list[Interference] = []
    for i in range(len(parts)):
        b1 = bboxes[i]
        for j in range(i + 1, len(parts)):
            b2 = bboxes[j]
            if not (
                _overlaps(b1.min.X, b1.max.X, b2.min.X, b2.max.X, bbox_tol_mm)
                and _overlaps(b1.min.Y, b1.max.Y, b2.min.Y, b2.max.Y, bbox_tol_mm)
                and _overlaps(b1.min.Z, b1.max.Z, b2.min.Z, b2.max.Z, bbox_tol_mm)
            ):
                continue
            inter = parts[i] & parts[j]
            vol = float(inter.volume) if inter is not None else 0.0
            if vol > min_volume_mm3:
                hits.append(
                    Interference(
                        label_a=parts[i].label or f"part_{i}",
                        label_b=parts[j].label or f"part_{j}",
                        volume_mm3=round(vol, 2),
                    )
                )
    return hits
