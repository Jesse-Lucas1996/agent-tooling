# model-studio and gpu-lock

**Source:** this repo, [`bin/model-studio`](../bin/model-studio), [`bin/gpu-lock`](../bin/gpu-lock),
[`bin/blender/`](../bin/blender/) · **Skill:** [`3d-models`](../skills/3d-models/SKILL.md)

Project-independent checks for Blender models, plus one GPU lock shared by every project on the machine.
Nothing here saves or changes a `.blend`. Needs Python 3.10+ and Blender (`blender` on `PATH` or `BLENDER=/path`).

## model-studio

| Command | Output |
|---|---|
| `doctor` | JSON: Blender path and version, `assetsmith-reference`, Quality Lab, acemusic, GPU state |
| `review FILE.blend [--subject COLL] [--frame N] [--views 0/1/4/8/12] [--size PX] [--samples N] [--clay] [--lab auto/required/off] [-o DIR]` | `report.md`, `report.json`, `inspection.json` and `angle-XXX.png` orbit renders (CPU Cycles) |
| `views FILE.blend [assetsmith-reference render options]` | Calibrated front / side / back plate at one scale, via assetsmith |
| `export FILE.blend [-o OUT.glb] [--subject COLL] [--frame N] [--target generic/roblox/unity/godot] [--max-triangles N] [--max-mesh-triangles N] [--max-uv-sets N]` | `OUT.glb` + `OUT.stats.json`, written only if every check passes |

Defaults: subject is the `ASSET` collection, else the whole scene; outputs go to `./build/review/<stem>/`.

**Review blocks on** no visible meshes, empty meshes, mirrored/collapsed transforms, non-finite or zero-area
geometry, missing materials or image files, skin weights over 4 influences or unnormalised, and a failed (or, with
`--lab required`, missing) Quality Lab run. **It warns on** missing or multiple UV maps and on a subject that doesn't
rest on z = 0. The renders still have to be looked at: technical checks can't judge form or appeal.

**Export** selects only the subject, applies modifiers, keeps skins at 4 influences, then re-reads the GLB: glTF 2.0
header, POSITION/NORMAL everywhere, JOINTS_0/WEIGHTS_0 on skinned meshes, triangle budget (whole file) and per-mesh
limit, UV-set count. Targets: `roblox` = 20,000 triangles per mesh and one UV map; others have no built-in limits.

Exit status: 0 ok, 1 review found blocking issues, 2 bad input or a failed Blender job (the Python error is printed
above it), 69 GPU check failed, 75 GPU lock busy.

## gpu-lock

```bash
gpu-lock doctor                                   # VRAM, junction temp, music and GPU apps, last lock holder
gpu-lock run --owner capture -- ./engine --shot   # draw job: refuses while music generation runs
gpu-lock run --exclusive --owner acemusic -- sh -c 'acemusic run ...; acemusic service stop'
                                                  # music: refuses while Blender/games are open,
                                                  # VRAM >= 1.5 GiB in use, or junction > 90 C
```

One `flock` on `~/.local/state/agent-tooling/gpu.lock` (`AGENT_GPU_LOCK` to move it), so every project and every
agent share it. The GPU is the DRM device with the most VRAM (`AGENT_GPU_DEVICE` to override). Limits:
`AGENT_GPU_DRAW_MAX_MIB` (11000) and `AGENT_GPU_MUSIC_MAX_MIB` (1536). It reads `/sys/class/drm` and `/proc` only:
it never stops processes or changes drivers.
