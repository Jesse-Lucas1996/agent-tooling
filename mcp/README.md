# MCP servers

[`claude-code.mcp.json`](claude-code.mcp.json) lists the MCP servers the agents use. Add them to Claude Code
user-wide:

```bash
claude mcp add assetsmith --scope user -- ~/Work/assetsmith/.venv/bin/assetsmith-mcp
claude mcp add blender --scope user -- uvx mcp-for-blender
```

Or copy the file to a project root as `.mcp.json` to scope them to that project.

| Server | Page |
|---|---|
| `assetsmith` | [tools/assetsmith.md](../tools/assetsmith.md) |
| `blender` | [tools/blender-mcp.md](../tools/blender-mcp.md) |

acemusic, model-studio and gpu-lock are CLI tools driven through skills, not MCP servers.
