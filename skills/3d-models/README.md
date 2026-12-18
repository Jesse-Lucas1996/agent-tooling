# 3d-models skill (planned)

🚧 Not written yet. This folder has no `SKILL.md`, so `install.sh` skips it until it does.

## Scope

Give agents one reliable path from an idea to a game-ready 3D model:

1. **Reference** — concept image(s), ideally multi-view (assetsmith `generate_sprite` / image gen).
2. **Shape** — Hunyuan3D-2 locally on ROCm ([tools/hunyuan3d.md](../../tools/hunyuan3d.md)).
3. **Texture** — Hunyuan3D-2 paint stage, separate process.
4. **Clean up** — MCP for Blender: decimate to a poly budget, fix normals, one UV map, scale, origin, `look` checks
   ([tools/blender-mcp.md](../../tools/blender-mcp.md)).
5. **Export** — GLB, then assetsmith `export` for the target engine (Roblox axis/UV rules).

## Must include

- GPU safety: check VRAM first, one GPU tool at a time, never alongside acemusic.
- gfx1201 workarounds (math SDP path, no expandable segments).
- Poly / texture budgets per engine.
- When to use a template (`assetsmith generate_model`) or a library asset instead of generating.
