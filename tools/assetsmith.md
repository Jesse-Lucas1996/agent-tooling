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

## Modelling references (`assetsmith-reference`)

Reference plates for original modelling, used by the [`3d-models`](../skills/3d-models/SKILL.md) skill. Full guide:
`docs/references.md` in the assetsmith repo.

```sh
assetsmith-reference prompt brief.json                     # preview the compiled art direction
assetsmith-reference generate brief.json --backend codex   # new plate (codex or claude backend)
assetsmith-reference ingest brief.json art.png --registration reg.json   # bring in existing art, measured
assetsmith-reference inspect art.png --mode turnaround --metres 1.8
assetsmith-reference render model.blend --collection ASSET --clay        # calibrated views of a real model
```

The brief holds `name`, `mode` (turnaround, portrait, grip, construction, elevation, kit, street, atlas, material),
`metres`, `prompt`, `style`, `continuity` and optional `reference_images` / `palette`. MCP equivalents:
`generate_reference`, `inspect_reference`, `ingest_reference`. `render` runs Blender, so run it through
`model-studio views` (which takes the GPU lock).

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
