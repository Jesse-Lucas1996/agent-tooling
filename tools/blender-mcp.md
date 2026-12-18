# MCP for Blender

**Upstream:** https://github.com/ahujasid/mcp-for-blender (the old `blender-mcp` package is now a compatibility wrapper)

Lets an agent drive the live Blender session: run Python with the full `bpy` API, `look` at the viewport,
pull assets from Poly Haven / Sketchfab / Poly Pizza, and (paid, ask first) cloud generation and renders.

## Install

```bash
uvx mcp-for-blender install-addon   # installs the Blender add-on
```

Then in Blender enable the add-on and start the server from the sidebar.

## Claude Code config

```json
"blender": {
  "type": "stdio",
  "command": "uvx",
  "args": ["mcp-for-blender"]
}
```

(Currently configured as `uvx blender-mcp`, which still works; switch when convenient.)

## Rules of thumb

- Start every session with `get_addon_status` and `get_scene_info`.
- Find shader nodes by `type`, never by name; read enum identifiers instead of hardcoding them.
- Imported/generated models arrive at arbitrary scale: size them from `world_bounding_box`.
- `generate_3d`, `generate_image`, `generate_video`, `render_cloud` cost credits: only when asked.
- Shares the GPU with acemusic: never run them at the same time (`bin/gpu-lock`, see [model-studio](model-studio.md)).
- For original models, follow the [`3d-models`](../skills/3d-models/SKILL.md) skill; library imports and `generate_3d` only when the user asks.
- Roblox export: glTF is +Z forward (rotate 180° about Y before export) and single-mesh assets need exactly one UV map.
