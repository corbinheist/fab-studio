"""Native structured FreeCAD .FCStd assembly generator via freecadcmd."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from build123d import Compound, Part, export_step


def find_freecadcmd() -> Path | None:
    """Locate the FreeCADCmd CLI executable on macOS or Linux."""
    candidates = [
        Path("/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd"),
        Path("/usr/bin/freecadcmd"),
        Path("/usr/bin/FreeCADCmd"),
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    found = shutil.which("freecadcmd") or shutil.which("FreeCADCmd")
    return Path(found) if found else None


def export_grouped_fcstd(
    groups: list[tuple[str, list[Part], bool]],
    output_fcstd: Path,
    *,
    doc_name: str = "Assembly",
) -> Path | None:
    """Build a native FreeCAD .FCStd document with named collapsible assembly groups.

    Each tuple in `groups` is `(group_name, parts_list, visible_by_default)`.
    Returns None gracefully if `freecadcmd` is not installed on the host.
    """
    fc_bin = find_freecadcmd()
    if fc_bin is None:
        return None

    output_fcstd.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="fab_studio_fcstd_") as tmp:
        tmp_dir = Path(tmp)
        manifest: list[dict[str, object]] = []
        for idx, (group_name, parts, visible) in enumerate(groups):
            if not parts:
                continue
            step_file = tmp_dir / f"{idx:02d}_{group_name}.step"
            compound = Compound(children=parts, label=group_name)
            export_step(compound, str(step_file))
            manifest.append(
                {
                    "group": group_name,
                    "step": str(step_file),
                    "visible": visible,
                }
            )

        manifest_path = tmp_dir / "manifest.json"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

        script_path = tmp_dir / "assemble.py"
        script_path.write_text(
            "import json\n"
            "import FreeCAD as App\n"
            "import Import\n"
            f"manifest = json.loads(open({str(manifest_path)!r}, encoding='utf-8').read())\n"
            f"doc = App.newDocument({doc_name!r})\n"
            "for entry in manifest:\n"
            "    grp = doc.addObject('App::DocumentObjectGroup', entry['group'])\n"
            "    before = set(o.Name for o in doc.Objects)\n"
            "    Import.insert(entry['step'], doc.Name)\n"
            "    added = [o for o in doc.Objects if o.Name not in before]\n"
            "    owned = set()\n"
            "    for obj in added:\n"
            "        if hasattr(obj, 'Group'):\n"
            "            for child in obj.Group:\n"
            "                owned.add(child.Name)\n"
            "    for obj in added:\n"
            "        if obj.Name not in owned and obj.Name != grp.Name:\n"
            "            try:\n"
            "                grp.addObject(obj)\n"
            "            except Exception:\n"
            "                pass\n"
            "doc.recompute()\n"
            f"doc.saveAs({str(output_fcstd.resolve())!r})\n"
            "App.closeDocument(doc.Name)\n",
            encoding="utf-8",
        )

        result = subprocess.run(
            [str(fc_bin), str(script_path)],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if result.returncode != 0 or not output_fcstd.is_file():
            return None

    return output_fcstd
