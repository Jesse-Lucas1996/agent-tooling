# agent-tooling

The tools, MCP servers and skills my agents (Claude Code, Codex) use to make game art, 3D models and music.
One place to see what's installed, where it comes from, how it fits together, and what it actually produces.

> Private while it's still being set up.

## Tools

| Tool | What it does | Agent interface | Source |
|---|---|---|---|
| **assetsmith** | Game-ready 2D assets (UI kits, icons, sprites, textures), template GLB models, modelling reference plates and engine export (Roblox, Unity, Godot) | MCP server (`assetsmith`) + `assetsmith-reference` CLI | [Jesse-Lucas1996/assetsmith](https://github.com/Jesse-Lucas1996/assetsmith) (private) |
| **model-studio** | Review, calibrated views and verified GLB export for any `.blend` | CLI in [`bin/`](bin/) + skill [`3d-models`](skills/3d-models/SKILL.md) | this repo |
| **gpu-lock** | One GPU owner at a time across Blender, engine captures and acemusic | CLI in [`bin/`](bin/) | this repo |
| **Blender Quality Lab** | Optional technical quality gates for saved scenes | Called by `model-studio review --lab` | [AleBrito124356/blender-quality-lab](https://github.com/AleBrito124356/blender-quality-lab) |
| **MCP for Blender** | Drives a live Blender: runs `bpy`, takes viewport looks | MCP server (`blender`) | [ahujasid/mcp-for-blender](https://github.com/ahujasid/mcp-for-blender) |
| **acemusic** | Local AI song generator (ACE Music V1 Flash): writes, sings and scores full songs | CLI + skill [`acemusic`](skills/acemusic/SKILL.md) | [ACE-Music/ACE-Music-V1-Flash](https://github.com/ACE-Music/ACE-Music-V1-Flash) |

Per-tool notes (install, config, gotchas) live in [`tools/`](tools/).

## Skills

| Skill | Triggers on |
|---|---|
| [`3d-models`](skills/3d-models/SKILL.md) | Modelling, rigging, reviewing or exporting characters, props, vehicles, buildings and sets: AssetSmith reference → original Blender geometry → reviewed, verified GLB → engine check |
| [`acemusic`](skills/acemusic/SKILL.md) | "Make me a song", soundtracks, looping game music, lyrics, scores/MIDI, anything mixing music with Blender/GPU work |

## How it fits together

```
idea ──> agent (Claude Code / Codex)
           ├─ assetsmith MCP ────> 2D UI / icons / sprites / textures ──> engine export
           ├─ 3d-models skill
           │    ├─ assetsmith-reference ──> reference plate + registration (scale, pose, continuity)
           │    ├─ Blender (MCP or scripts) ──> original, editable .blend
           │    ├─ model-studio review / views ──> renders + report every stage (+ Quality Lab)
           │    └─ model-studio export ──> verified GLB ──> engine capture vs reference
           └─ acemusic skill ──> ACE Music V1 Flash ──> wav/mp3 + ABC score, cut to a seamless loop
                         all GPU work goes through gpu-lock: one owner at a time
```

## What it produces

Everything below is real output from these tools, made for this README (no game art).

### assetsmith: 2D game assets

A UI kit goes from one generated sheet to cut-out, named, engine-ready parts:

![assetsmith UI kit](docs/examples/assetsmith-ui-kit.jpg)

Icon sets keep their names and native resolution, and are exported at every size:

![assetsmith icon quality](docs/examples/assetsmith-icons-quality.jpg)

### assetsmith: 3D models

Template models with generated textures, built by headless Blender into GLB (chest and dino egg turntables; the
right-hand egg was made end to end through the MCP `generate_model` call in about a minute):

![assetsmith models](docs/examples/assetsmith-models.jpg)

### 3d-models workflow: reference → review → export

`assetsmith-reference` renders a calibrated front / side / back plate of one model at a shared scale, the same layout
an illustrated turnaround is checked against:

![reference plate](docs/examples/assetsmith-reference.jpg)

`model-studio review lamp.blend --views 8` renders an orbit around the subject and writes a report:

![model-studio review](docs/examples/model-studio-review.jpg)

`--clay` overrides materials to judge the form alone:

![model-studio clay review](docs/examples/model-studio-review-clay.jpg)

```text
$ model-studio review lamp.blend --views 8
build/review/lamp/report.md  0 blocking, 6 warnings, 8 renders, lab unavailable

# lamp review
32,408 triangles in 63 objects; dimensions (m) 0.234 x 0.218 x 0.465. Quality Lab: unavailable.
## Blocking
- None.
## Warnings
- Foot: no UV map
- Fuel tank: no UV map
...
```

`model-studio export` re-reads the GLB it wrote and refuses anything the target engine would reject:

```text
$ model-studio export lamp.blend --target roblox
export: verified {"meshes": 63, "triangles": 32408, "vertices": 43146, "materials": 5, "images": 0, "skins": 0}
build/review/lamp/lamp.glb                     # largest mesh 2,300 triangles, under Roblox's 20,000 per mesh

$ model-studio export lamp.blend --max-mesh-triangles 1000
ValueError: Chimney has 1532 triangles; the target allows 1000 per mesh
model-studio: export.py failed; the reason is the Python error printed above (the .blend was not changed)
```

`model-studio views lamp.blend` produced the calibrated plate above through assetsmith.

### gpu-lock: one GPU owner

```text
$ gpu-lock doctor
{ "vram_used_mib": 944, "vram_total_mib": 16304, "junction_c": 55.0,
  "music": [], "gpu_apps": ["blender"],
  "last_holder": {"owner": "model-studio export", "pid": 134803, "music": false} }

$ gpu-lock run --music --owner acemusic -- acemusic run ...
gpu-lock: Save and close GPU applications before making music: blender      # exit 69

$ gpu-lock run --owner second -- true          # while another job holds it
gpu-lock: GPU lock busy: {"owner": "holder", "pid": 131374, "music": false}  # exit 75
```

### acemusic: music

**[angel.mp3](docs/examples/angel.mp3)** (2:54, 320 kbps). A dark-fantasy orchestral elegy for a game's main menu and
end credits: D minor, 6/8, 80 BPM. A slightly imperfect music box in an empty cathedral, a solo soprano singing in an
invented language, then cellos, violins, hammered dulcimer, French horns and a twelve-voice choir building to two
crescendos, stripped back to voice and music box at the end. Made from a single text description, with no lyrics file.

![angel.mp3 spectrogram](docs/examples/angel-spectrogram.jpg)

*Spectrogram of angel.mp3 (time left to right, pitch bottom to top).*

## Setup

```bash
git clone https://github.com/Jesse-Lucas1996/agent-tooling ~/Work/agent-tooling
cd ~/Work/agent-tooling
./install.sh                         # symlinks skills/* into ~/.claude/skills (backs up anything it replaces)
export PATH="$HOME/Work/agent-tooling/bin:$PATH"
```

Then add the MCP servers from [`mcp/claude-code.mcp.json`](mcp/claude-code.mcp.json) (see [`mcp/README.md`](mcp/README.md))
and install each tool per its page in [`tools/`](tools/). `model-studio doctor` reports what's missing.

## Layout

```
bin/      model-studio, gpu-lock and their Blender scripts (bin/blender/)
skills/   Claude Code skills (SKILL.md each), symlinked into ~/.claude/skills
tools/    One page per tool: upstream link, install, config, known issues
mcp/      MCP server config for Claude Code
docs/     Example outputs shown above
```
