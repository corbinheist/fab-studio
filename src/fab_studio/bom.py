"""Cut-list and bill-of-materials models and exporters."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

BomCategory = Literal["extrusion", "fastener", "sheet", "hardware", "soft_goods"]


class BomItem(BaseModel):
    """Single line item in a fabrication BOM or cut list."""

    part_number: str
    name: str
    category: BomCategory
    material: str
    profile: str = ""
    length_mm: float | None = Field(default=None, ge=0.0)
    width_mm: float | None = Field(default=None, ge=0.0)
    thickness_mm: float | None = Field(default=None, ge=0.0)
    quantity: int = Field(ge=1)
    notes: str = ""


class Bom(BaseModel):
    """Collection of fabrication BOM items with CSV and Markdown export."""

    project: str
    measured: bool = False
    items: list[BomItem] = Field(default_factory=list)

    def add(self, item: BomItem) -> None:
        """Append a BOM item to this list."""
        self.items.append(item)

    def total_extrusion_length_mm(self, profile: str | None = None) -> float:
        """Return total cut length in millimeters for extrusion items."""
        total = 0.0
        for item in self.items:
            if item.category != "extrusion" or item.length_mm is None:
                continue
            if profile is not None and item.profile != profile:
                continue
            total += item.length_mm * item.quantity
        return total

    def write_csv(self, output_path: Path) -> Path:
        """Write BOM items to a UTF-8 CSV file."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = [
            "part_number",
            "name",
            "category",
            "material",
            "profile",
            "length_mm",
            "width_mm",
            "thickness_mm",
            "quantity",
            "notes",
        ]
        with output_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            for item in self.items:
                writer.writerow(item.model_dump())
        return output_path

    def write_markdown(self, output_path: Path) -> Path:
        """Write a human-readable Markdown BOM table."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        status = "MEASURED" if self.measured else "UNMEASURED PLACEHOLDER - DO NOT CUT"
        header = (
            "| Part | Name | Category | Material | Profile "
            "| Length (mm) | Width (mm) | Qty | Notes |"
        )
        lines = [
            f"# BOM: {self.project}",
            "",
            f"Specification status: **{status}**",
            "",
            header,
            "| :--- | :--- | :--- | :--- | :--- | ---: | ---: | ---: | :--- |",
        ]
        for item in self.items:
            length_str = f"{item.length_mm:.1f}" if item.length_mm is not None else "-"
            width_str = f"{item.width_mm:.1f}" if item.width_mm is not None else "-"
            lines.append(
                f"| {item.part_number} | {item.name} | {item.category} | {item.material} "
                f"| {item.profile or '-'} | {length_str} | {width_str} | {item.quantity} "
                f"| {item.notes} |"
            )
        output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return output_path
