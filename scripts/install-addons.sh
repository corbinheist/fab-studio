#!/usr/bin/env bash
# Install recommended FreeCAD and Blender addons from upstream repositories.
# Works on both macOS and Linux.
set -euo pipefail

OS_NAME="$(uname -s)"
if [ "$OS_NAME" = "Darwin" ]; then
  FREECAD_MOD_DIR="$HOME/Library/Application Support/FreeCAD/Mod"
  BLENDER_BASE_DIR="$HOME/Library/Application Support/Blender"
else
  FREECAD_MOD_DIR="$HOME/.local/share/FreeCAD/Mod"
  BLENDER_BASE_DIR="$HOME/.config/blender"
fi

mkdir -p "$FREECAD_MOD_DIR"

clone_or_pull() {
  local name="$1" url="$2" dest="$3"
  if [ -d "$dest/.git" ]; then
    echo "==> Updating $name ($dest)"
    git -C "$dest" pull --ff-only
  else
    echo "==> Cloning $name -> $dest"
    rm -rf "$dest"
    git clone --depth 1 "$url" "$dest"
  fi
}

# 1. FreeCAD workbenches and MCP bridge
clone_or_pull "SheetMetal" "https://github.com/shaise/FreeCAD_SheetMetal.git" "$FREECAD_MOD_DIR/SheetMetal"
clone_or_pull "Curves" "https://github.com/tomate44/CurvesWB.git" "$FREECAD_MOD_DIR/Curves"
clone_or_pull "Fasteners" "https://github.com/shaise/FreeCAD_FastenersWB.git" "$FREECAD_MOD_DIR/Fasteners"

echo "==> Installing FreeCADMCP addon"
tmp_fc="$(mktemp -d)"
trap 'rm -rf "$tmp_fc"' EXIT
git clone --depth 1 "https://github.com/neka-nat/freecad-mcp.git" "$tmp_fc"
rm -rf "$FREECAD_MOD_DIR/FreeCADMCP"
cp -R "$tmp_fc/addon/FreeCADMCP" "$FREECAD_MOD_DIR/FreeCADMCP"

# 2. Blender addons (MCP bridge + Seams to Sewing Pattern)
BLENDER_VER=""
if command -v blender >/dev/null 2>&1; then
  BLENDER_VER="$(blender --version 2>/dev/null | awk 'NR==1 {split($2, a, "."); print a[1]"."a[2]}')"
fi
if [ -z "$BLENDER_VER" ] && [ -d "$BLENDER_BASE_DIR" ]; then
  BLENDER_VER="$(ls -1 "$BLENDER_BASE_DIR" | grep -E '^[0-9]+\.[0-9]+$' | sort -V | tail -n 1 || true)"
fi

if [ -n "$BLENDER_VER" ]; then
  BLENDER_ADDONS_DIR="$BLENDER_BASE_DIR/$BLENDER_VER/scripts/addons"
  mkdir -p "$BLENDER_ADDONS_DIR"
  echo "==> Installing MCP for Blender addon into $BLENDER_ADDONS_DIR"
  BLENDERMCP_ADDONS_DIR="$BLENDER_ADDONS_DIR" uvx mcp-for-blender install-addon

  echo "==> Installing Seams to Sewing Pattern addon into $BLENDER_ADDONS_DIR"
  tmp_bl="$(mktemp -d)"
  git clone --depth 1 "https://github.com/artyredd/blender-seams-to-sewing-pattern.git" "$tmp_bl"
  rm -rf "$BLENDER_ADDONS_DIR/seams_to_sewing_pattern"
  cp -R "$tmp_bl" "$BLENDER_ADDONS_DIR/seams_to_sewing_pattern"
  rm -rf "$BLENDER_ADDONS_DIR/seams_to_sewing_pattern/.git" "$tmp_bl"

  if command -v blender >/dev/null 2>&1; then
    blender --background --python-expr \
      "import bpy, addon_utils; [addon_utils.enable(m, default_set=True, persistent=True) for m in ('blender_mcp', 'seams_to_sewing_pattern')]; bpy.ops.wm.save_userpref()" \
      >/dev/null 2>&1 || true
  fi
else
  echo "WARNING: Blender not detected; skipping Blender addon installation." >&2
fi

echo "Done. FreeCAD mods in $FREECAD_MOD_DIR"
