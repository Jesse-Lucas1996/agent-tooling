# assetsmith

**Repo:** https://github.com/Jesse-Lucas1996/assetsmith (private) · local checkout `~/Work/assetsmith`

Engine-agnostic game asset generator exposed as an MCP server. An agent asks for "a glossy cartoon shop UI kit"
or "a low-poly dino egg" and gets cleaned, game-ready files plus a `manifest.json`.

## MCP tools

| Tool | Output |
|---|---|
| `generate_ui_kit` | Named UI parts with 9-slice margins |
| `generate_icons` | Named icon sets, exported at multiple sizes |
| `generate_sprite` | Sprites / sprite sheets |
| `generate_texture` | Tileable textures |
| `generate_shape` | Simple shapes |
| `generate_model` | GLB via headless Blender (templates or explicit parts) |
| `list_model_templates`, `list_styles` | What's available |
| `export` | Convert a manifest for `generic`, `roblox`, `unity`, `godot` |

Pass `style_file` / `style_notes` on every call for a game with its own style bible so assets match.
Output goes to `$ASSETSMITH_OUT` (default `./out`). Always look at the preview images before using assets.

## Install

```bash
git clone https://github.com/Jesse-Lucas1996/assetsmith ~/Work/assetsmith
cd ~/Work/assetsmith
python -m venv .venv && .venv/bin/pip install -e .
```

Needs: Codex CLI logged in (image backend uses `codex exec`), Blender on `PATH` for 3D, Vulkan for Real-ESRGAN upscaling.

## Claude Code config

```json
"assetsmith": {
  "type": "stdio",
  "command": "~/Work/assetsmith/.venv/bin/assetsmith-mcp",
  "args": []
}
```
