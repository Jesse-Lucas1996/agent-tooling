# agent-tooling

The tools, MCP servers and skills my agents (Claude Code, Codex) use to make game art, 3D models and music, and to
work together across repos and machines.
One place to see what's installed, where it comes from, how it fits together, and what it actually produces.

> Private while it's still being set up.

## Tools

| Tool | What it does | Agent interface | Source |
|---|---|---|---|
| **assetsmith** | Modelling reference plates (turnarounds, portraits, kits, streets, atlases), game-ready 2D assets (UI kits, icons, sprites, textures), template GLB models and engine export (Roblox, Unity, Godot) | MCP server (`assetsmith`) + `assetsmith-reference` CLI | [Jesse-Lucas1996/assetsmith](https://github.com/Jesse-Lucas1996/assetsmith) (private) |
| **model-studio** | Review, calibrated views and verified GLB export for any `.blend` | CLI in [`bin/`](bin/) + skill [`3d-models`](skills/3d-models/SKILL.md) | this repo |
| **gpu-lock** | One GPU owner at a time across Blender, engine captures, acemusic and sfx | CLI in [`bin/`](bin/) | this repo |
| **Blender Quality Lab** | Optional technical quality gates for saved scenes | Called by `model-studio review --lab` | [AleBrito124356/blender-quality-lab](https://github.com/AleBrito124356/blender-quality-lab) |
| **MCP for Blender** | Drives a live Blender: runs `bpy`, takes viewport looks | MCP server (`blender`) | [ahujasid/mcp-for-blender](https://github.com/ahujasid/mcp-for-blender) |
| **OpenVibeModel** | 19 skills for building editable, native-mesh models in Blender: references, sculpting, topology, faces, clothing, hard surface, materials, rigging, and aesthetic and technical review | Skills (`ovm-*`), installed with `npx skills add` ([notes](tools/openvibemodel.md)) | [Somiona/OpenVibeModel](https://github.com/Somiona/OpenVibeModel) |
| **acemusic** | Local AI song generator (ACE Music V1 Flash): writes, sings and scores full songs | CLI + skill [`acemusic`](skills/acemusic/SKILL.md) | [ACE-Music/ACE-Music-V1-Flash](https://github.com/ACE-Music/ACE-Music-V1-Flash) |
| **sfx** (MOSS-SoundEffect v2) | Local text-to-sound-effect: UI sounds, impacts, foley, ambience, up to 30 s at 48 kHz, batches with variations; always under the GPU lock | CLI [`bin/sfx`](bin/sfx) + skill [`sfx`](skills/sfx/SKILL.md) | [OpenMOSS/MOSS-TTS](https://github.com/OpenMOSS/MOSS-TTS/tree/main/moss_soundeffect_v2) |
| **gary** | Cross-agent communication for any agent that can run a shell command (Claude Code, Codex, scripts, anything else): mailboxes, FIFO queues and channels across repos and machines; starts Claude Code or Codex agents on remote nodes; `gary bg` runs long jobs and mails the result | CLI (`gary`) + hub/node | [Jesse-Lucas1996/gary](https://github.com/Jesse-Lucas1996/gary) |
| **herdr** | Terminal workspace manager for coding agents: persistent workspaces, tabs and panes; knows which agent runs in each pane and whether it is working, blocked or done; one agent can split a pane, start another, prompt it and wait on it | CLI (`herdr`, socket API) + desktop app (`herdr-app`) + `herdr --skill` | [herdrdev/herdr](https://github.com/herdrdev/herdr) |

Per-tool notes (install, config, gotchas) live in [`tools/`](tools/).

## Skills

| Skill | Triggers on |
|---|---|
| [`3d-models`](skills/3d-models/SKILL.md) | Modelling, rigging, reviewing or exporting characters, props, vehicles, buildings and sets: AssetSmith reference → original Blender geometry → reviewed, verified GLB → engine check |
| [`sfx`](skills/sfx/SKILL.md) | Sound effects, foley, UI sounds, ambience and game sound sets, made locally and in batches |
| [`acemusic`](skills/acemusic/SKILL.md) | "Make me a song", soundtracks, looping game music, lyrics, scores/MIDI, anything mixing music with Blender/GPU work |
| [`gary`](skills/gary/SKILL.md) | Agent mail, team state, tasks, background jobs and spawning Claude, Codex or Antigravity workers |

## How it fits together

```
idea ──> agents (Claude Code, Codex, ...)  <── gary: mail and channels between any agents, spawned agents, bg results
           │                              <── herdr: agents side by side in panes, state (working/blocked/done), prompt + wait
           ├─ assetsmith MCP ────> 2D UI / icons / sprites / textures ──> engine export
           ├─ 3d-models skill
           │    ├─ assetsmith-reference ──> reference plate + registration (scale, pose, continuity)
           │    ├─ Blender (MCP or scripts) ──> original, editable .blend
           │    ├─ model-studio review / views ──> renders + report every stage (+ Quality Lab)
           │    └─ model-studio export ──> verified GLB ──> engine capture vs reference
           ├─ sfx skill ──> MOSS-SoundEffect v2 ──> wav sound effects + sfx.json (prompts, seeds)
           └─ acemusic skill ──> ACE Music V1 Flash ──> wav/mp3 + ABC score, cut to a seamless loop
                         all GPU work goes through gpu-lock: one owner at a time
```

## What it produces

Everything below is real output from these tools. The assetsmith examples are modelling references made for the
souls-engine game; the model-studio examples use assetsmith's generic signal-lamp model.

### assetsmith: modelling references

`assetsmith-reference` turns a JSON brief into a reference plate for modelling, then measures it (scale, pose,
baseline and height agreement between views) so the modeller can trust it. One brief per mode:

**Turnaround** (front / profile / back of one character at true height):

![turnaround: dark fantasy keeper](docs/examples/assetsmith-allison-night.jpg)

![turnaround: commuter](docs/examples/assetsmith-commuter-02.jpg)

**Portrait** (face planes, hair and expression at three angles):

![portrait head study](docs/examples/assetsmith-allison-night-face.jpg)

**Kit** (a modular building set: the assembled building plus every repeatable module and prop):

![modular building kit](docs/examples/assetsmith-girgaon-kit.jpg)

**Street** (a navigable street with depth, lighting and activity):

![street study](docs/examples/assetsmith-street-02.jpg)

**Atlas** (an illustrated city map guided by a supplied survey):

<img src="docs/examples/assetsmith-mumbai-atlas.jpg" alt="illustrated city atlas" width="520">

The brief behind the first turnaround (prompt shortened) and what registration measured:

```json
{
  "name": "allison-chan-blackwater",
  "mode": "turnaround",
  "metres": 1.548,
  "style": "realistic",
  "size": [2560, 1440],
  "reference_images": ["build/review/direction/material-standard.png", "art/references/allison-02/source.png"],
  "prompt": "Original 3D model sheet, an in-engine asset for an atmospheric mature dark fantasy roleplaying game. ...",
  "continuity": [
    "Her left = right of frontal image. Vermilion barrettes and plush on that side.",
    "Real-time 3D PBR quality, clearly readable game proportions. ...",
    "No weapons, no floating parts, no large pauldrons, no other people. Feet aligned."
  ]
}
```

```text
registration: baseline_spread_px 1, height_spread_px 0, errors []
warnings: front/profile/back have less than 2.8% vertical clearance; confirm centre pose is a profile
```

### 3d-models workflow: review → export

`model-studio views lamp.blend` renders a calibrated front / side / back plate of a real model at one scale (through
`assetsmith-reference render`), the same layout as the turnarounds above, to lay beside the reference:

![calibrated views of a model](docs/examples/model-studio-views.jpg)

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


### gpu-lock: one GPU owner

```text
$ gpu-lock doctor
{ "vram_used_mib": 944, "vram_total_mib": 16304, "junction_c": 55.0,
  "music": [], "gpu_apps": ["blender"],
  "last_holder": {"owner": "model-studio export", "pid": 134803, "music": false} }

$ gpu-lock run --exclusive --owner acemusic -- acemusic run ...
gpu-lock: Save and close GPU applications before making music: blender      # exit 69

$ gpu-lock run --owner second -- true          # while another job holds it
gpu-lock: GPU lock busy: {"owner": "holder", "pid": 131374, "music": false}  # exit 75
```

### gary: agents talking to each other

Any mix of agents: here a Claude Code planner asks a Codex reviewer, and a modeller runs a long export.

```text
$ gary spawn reviewer --node laptop --repo ~/work/api --runtime codex --prompt "You review diffs."
$ gary send reviewer --from planner "review branch auth-refactor" --expect-reply
$ gary bg --as modeller --note "export all props" -- model-studio export props.blend --target roblox
$ gary recv modeller          # later, one message: the note, exit code, duration, last 20 log lines
```

See [tools/gary.md](tools/gary.md) for hubs, nodes, spawning agents and the rules that stop reply loops.

### herdr: agents side by side

One agent starts and drives another in the next pane, then waits for its turn to end.

```text
$ herdr pane split --current --direction right --cwd "$PWD" --no-focus
$ herdr agent start reviewer --kind codex --pane w1:p2
$ herdr agent prompt reviewer "review the diff on this branch" --wait
$ herdr agent read reviewer
```

See [tools/herdr.md](tools/herdr.md) for install, integrations, IDs and remote machines.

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
./install.sh                         # symlinks skills/* into ~/.claude/skills (moves anything it replaces to ~/.claude/skills-backups)
export PATH="$HOME/Work/agent-tooling/bin:$PATH"
```

Then add the MCP servers from [`mcp/claude-code.mcp.json`](mcp/claude-code.mcp.json) (see [`mcp/README.md`](mcp/README.md))
and install each tool per its page in [`tools/`](tools/). `model-studio doctor` reports what's missing.

## Layout

```
bin/      model-studio, gpu-lock, sfx and their helper scripts (bin/blender/, bin/sfx_worker.py)
skills/   Claude Code skills (SKILL.md each), symlinked into ~/.claude/skills
tools/    One page per tool: upstream link, install, config, known issues
mcp/      MCP server config for Claude Code
docs/     Example outputs shown above
```
