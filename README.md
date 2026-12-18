# agent-tooling

The tools, MCP servers and skills my agents (Claude Code, Codex) use to make games, music and 3D assets.
One place to see what's installed, where it comes from, and how it's wired together.

> Private while it's still being set up. The 3D model skills are a work in progress.

## Tools

| Tool | What it does | Agent interface | Source |
|---|---|---|---|
| **assetsmith** | Game-ready assets for any engine: UI kits, icons, sprites, textures, GLB models, plus engine export (Roblox, Unity, Godot) | MCP server (`assetsmith`) | [Jesse-Lucas1996/assetsmith](https://github.com/Jesse-Lucas1996/assetsmith) (private) |
| **acemusic** | Local AI song generator (ACE Music V1 Flash): writes, sings and scores full songs on the RX 9070 | CLI + skill [`skills/acemusic`](skills/acemusic/SKILL.md) | [ACE-Music/ACE-Music-V1-Flash](https://github.com/ACE-Music/ACE-Music-V1-Flash) |
| **MCP for Blender** | Drives a live Blender: runs `bpy`, takes viewport looks, imports from Poly Haven / Sketchfab / Poly Pizza | MCP server (`blender`) | [ahujasid/mcp-for-blender](https://github.com/ahujasid/mcp-for-blender) (formerly `blender-mcp`) |
| **Hunyuan3D-2** | Local image/text → textured 3D mesh | Scripts now, skill coming ([`skills/3d-models`](skills/3d-models/README.md)) | [Tencent-Hunyuan/Hunyuan3D-2](https://github.com/Tencent-Hunyuan/Hunyuan3D-2) |
| **Hunyuan3D-2 ROCm** | Install and run scripts for Hunyuan3D-2 on AMD/ROCm (builds `custom_rasterizer` for HIP) | Used by the 3D pipeline | [yuripourre/Hunyuan3D-2-ROCm](https://github.com/yuripourre/Hunyuan3D-2-ROCm) |

Per-tool notes (install, config, gotchas) live in [`tools/`](tools/).

## Skills

| Skill | Status | Triggers on |
|---|---|---|
| [`acemusic`](skills/acemusic/SKILL.md) | ✅ in use | "make me a song", soundtracks, lyrics, scores/MIDI, anything mixing music with Blender/GPU work |
| [`3d-models`](skills/3d-models/README.md) | 🚧 planned | Generating, cleaning and exporting 3D models (Hunyuan3D-2 → Blender → assetsmith/engine) |

## How it fits together

```
idea ──> agent (Claude Code / Codex)
           ├─ assetsmith MCP ──> 2D UI/icons/sprites/textures ──> engine export
           │                └──> 3D templates via headless Blender ──> GLB
           ├─ 3d-models skill ─> Hunyuan3D-2 (ROCm) ──> raw mesh
           │                                    └──> MCP for Blender: clean, retopo, UV, look ──> GLB
           └─ acemusic skill ──> ACE Music V1 Flash ──> mp3/flac + ABC score
```

**One GPU rule:** the machine has a single 16 GB RX 9070. acemusic holds ~14.5 GB while its service is up, and
Hunyuan3D-2 / Blender also want most of the card. GPU tools run as **separate steps**, never at the same time.
Each skill spells out the check-before / free-after steps.

## Setup

```bash
git clone https://github.com/Jesse-Lucas1996/agent-tooling ~/Work/agent-tooling
cd ~/Work/agent-tooling
./install.sh            # symlinks skills/* into ~/.claude/skills (backs up anything it replaces)
```

Then add the MCP servers from [`mcp/claude-code.mcp.json`](mcp/claude-code.mcp.json) (see [`mcp/README.md`](mcp/README.md)),
and install each tool per its page in [`tools/`](tools/).

## Layout

```
skills/   Claude Code skills (SKILL.md each) — symlinked into ~/.claude/skills
tools/    One page per tool: upstream link, install, config, known issues
mcp/      MCP server config for Claude Code
```
