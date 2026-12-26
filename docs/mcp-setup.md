# Host Applications and Local MCP Configuration

This guide configures the local MCP servers and desktop GUI companions on macOS (Apple Silicon) and Linux.

## 1. Install Desktop Applications

**macOS (Homebrew):**

```bash
brew install --cask freecad blender inkscape seamly2d
```

**Arch / Omarchy Linux:**

```bash
sudo pacman -S --needed uv freecad blender inkscape
yay -S seamly2d-bin
```

## 2. Portable `chezmoi` MCP Snippet

All three local MCP servers are published on PyPI and run via `uvx` without cloning repositories or hardcoding user paths.

Add these entries to `~/.local/share/chezmoi/dot_gemini/config/mcp_config.json.tmpl` inside `"mcpServers"`:

```json
    "build123d": {
      "command": "{{ if eq .chezmoi.os "darwin" }}{{ .chezmoi.homeDir }}/.local/bin/uvx{{ else }}uvx{{ end }}",
      "args": [
        "--python",
        "3.12",
        "build123d-mcp"
      ]
    },
    "freecad": {
      "command": "{{ if eq .chezmoi.os "darwin" }}{{ .chezmoi.homeDir }}/.local/bin/uvx{{ else }}uvx{{ end }}",
      "args": [
        "freecad-mcp"
      ]
    },
    "blender": {
      "command": "{{ if eq .chezmoi.os "darwin" }}{{ .chezmoi.homeDir }}/.local/bin/uvx{{ else }}uvx{{ end }}",
      "args": [
        "mcp-for-blender"
      ]
    }
```

Apply with:

```bash
chezmoi apply ~/.gemini/config/mcp_config.json
```

## 3. Install In-App Companion Addons

### FreeCAD (`FreeCADMCP` + recommended workbenches)

1. Copy `addon/FreeCADMCP` from `https://github.com/neka-nat/freecad-mcp` into the FreeCAD `Mod` directory:
   - **macOS:** `~/Library/Application Support/FreeCAD/Mod/FreeCADMCP`
   - **Linux:** `~/.local/share/FreeCAD/Mod/FreeCADMCP`
2. Open FreeCAD and install `SheetMetal`, `Curves`, and `Fasteners` from `Tools > Addon Manager`.
3. Switch to the **MCP Addon** workbench and click **Start RPC Server**.

### Blender (`mcp-for-blender` + `Seams to Sewing Pattern`)

1. Install the MCP addon automatically:

```bash
uvx mcp-for-blender install-addon
```

2. Open Blender, go to `Edit > Preferences > Add-ons`, and enable **Interface: MCP for Blender**.
3. Open the 3D Viewport sidebar (`N`), select the **MCP for Blender** tab, and click **Start MCP Server**.
4. Install `artyredd/blender-seams-to-sewing-pattern` for 3D curved-panel unwrapping to 1:1 SVG.
