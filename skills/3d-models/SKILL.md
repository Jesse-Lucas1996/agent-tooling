---
name: 3d-models
description: Build original 3D models in Blender for any game or project, from an AssetSmith reference plate to a verified GLB checked in the engine. Use whenever the user wants a character, creature, prop, vehicle, building, set or kit modelled, rigged, reviewed, fixed or exported; asks for turnarounds, reference sheets, model reviews, GLB export or engine import checks; or mixes Blender work with music or sound-effect generation (shared GPU lock). Covers the reference brief, authoring editable Blender sources, visual review at every modelling stage, technical review with the optional Blender Quality Lab, export checks and engine verification.
---

# 3D models: AssetSmith reference → original Blender geometry → verified GLB

Tools (from the `agent-tooling` repo, `~/Work/agent-tooling`; set `AGENT_TOOLING` if it lives elsewhere):

| Command | Does |
|---|---|
| `bin/model-studio doctor` | Blender, AssetSmith reference CLI, Quality Lab, acemusic and GPU state |
| `bin/model-studio review FILE.blend --subject COLL` | Technical inspection + orbit renders, report in `build/review/<stem>/` |
| `bin/model-studio views FILE.blend --collection COLL` | Calibrated front/side/back plate at one scale (AssetSmith projection) |
| `bin/model-studio export FILE.blend --subject COLL --target roblox` | GLB with verified structure, attributes and engine limits |
| `bin/gpu-lock run [--exclusive] --owner NAME -- CMD` | Run anything under the one shared GPU lock |
| `bin/sfx "prompt" ...` | Sound effects (own skill: `sfx`); takes the lock in exclusive mode |
| `assetsmith-reference prompt/generate/ingest/inspect BRIEF` | Reference plates (AssetSmith, `docs/references.md`) |

None of these save or change the `.blend` they read.

## 1. Plan before geometry

1. Read the request and the project's existing designs, style guide and engine conventions (axes, units, pivot, poly budget, texture or vertex-colour pipeline). Find the engine's loader for this asset type and how it will be seen: camera, distance, lighting.
2. Decide what the player sees, from which angles, and what has to move independently (jaw, fingers, doors, wheels, cloth). That decides the object split and the rig before any modelling.
3. Run `bin/model-studio doctor`. If music generation is running (`gpu.music` not empty), stop and finish or stop it first. Never start a music job as part of a modelling request.

## 2. Reference plate (AssetSmith)

Write a short JSON brief with a stable `name`, `mode` (`turnaround`, `portrait`, `grip`, `construction`, `elevation`, `kit`, `street`, `material`, …), `metres` (real height), `prompt`, `style`, `continuity` and optional `reference_images` / `palette`.

- In `continuity`, state the **anatomical** left or right of every asymmetric feature ("the strap crosses from the character's right shoulder"), what is hidden from which side, and for props the pivot and where gravity pulls.
- Use the direction the user last approved; pass earlier approved art as `reference_images` for continuity.
- `assetsmith-reference prompt BRIEF` to preview, then `generate BRIEF` or, for art from elsewhere, `ingest BRIEF ORIGINAL.png --registration REG.json`. Keep the originals, prompts and registration files.
- Read the registration: a changed expression, costume detail or proportion between views is an error even when heights match. Check hair parting, shoulder slope, wrists, thumbs, knees, soles and which items are occluded.

The plate is a guide for original modelling. Don't stretch painted art onto a mesh, and don't substitute an imported or AI-generated model unless the user asks for one (then label it as such).

## 3. Author an editable source

- One `.blend` per asset with the subject in its own collection (`ASSET` by default) and cameras, lights and guides outside it. Save variants as new files; before replacing a source, check for and keep manual edits.
- 1 Blender unit = 1 metre, Z up. Agree the forward axis with the engine (glTF is Y-up; many engines treat glTF +Z as forward, Roblox rotates 180° about Y). Standing characters' soles at z = 0; prop and vehicle pivots at their gameplay contact or grip.
- Apply scale (no negative or non-uniform scale) and set rest transforms before binding.
- Name mesh objects by part (`hand.L`, `door_front`) so a review note still points somewhere after export.
- Silhouette first, at gameplay distance; then the large planes; then details. Detail that never changes the outline, face or grip is wasted triangles.
- Hands: palm and articulated fingers with staggered knuckles, a thenar pad, a rotated thumb and a wrist transition; shape a fist around the real grip.
- Rigs: consistent rest bones, normalised weights, at most 4 influences per vertex. Keep UV seams, smoothing, shape-key names and materials stable across variants and LODs; check each LOD from its switch distance.

## 4. Review while modelling (every stage)

Review each stage yourself before the next. Render the same views each time and keep each round's renders next to the source revision.

- `bin/model-studio review FILE.blend --subject ASSET --views 8 --size 900 --clay` for form; drop `--clay` for materials. `bin/model-studio views FILE.blend --collection ASSET --clay` for a calibrated plate to lay beside the reference at matched framing.
- **Look at every render** (front, three-quarter, profile, back) next to the chosen reference. Write down specific defects and the next correction, fix, and re-render the same views. A failed visual review means another pass on that stage even when every technical check passes.
- People and creatures: clay head and neck first (silhouette, jaw, eye sockets, nose, mouth and ears in profile), then eyes and lids against the eyeball, then the hairline from above and its silhouette against a backlight, then clothing scale and tension, wrists, fingers, prop contact and feet. After binding, review a motion extreme.
- Architecture and sets: massing against a human-scale figure before any dressing; doorway clearance, cornice and balcony depth, side and back elevations, joins and seams; finish in flat daylight, then in the target lighting.
- Keep rejected versions out of any gallery or release folder. Never call an unreviewed model final.

## 5. Technical review

`bin/model-studio review FILE.blend --subject ASSET --frame N` writes `report.md`, `report.json` and renders. It blocks on: no visible meshes, empty meshes, mirrored or collapsed transforms, non-finite or zero-area geometry, missing materials or image files, more than 4 or unnormalised skin weights. It warns on missing or multiple UV maps and on assets not resting on z = 0. Fix problems at the source, then run it again, including at a motion extreme (`--frame`).

**Blender Quality Lab** (optional, [AleBrito124356/blender-quality-lab](https://github.com/AleBrito124356/blender-quality-lab)): when importable (`pip install` it, or set `BLENDER_QUALITY_LAB` to a checkout) the review runs its check API (v1) on the saved scene; `--lab required` makes it a gate, `--lab off` skips it, the default records whether it ran. Read failed gates against the original source; never apply its generated repair suggestions blindly. A pass says nothing about appeal, pose or material credibility; that judgement stays with you and the user.

## 6. Export and engine check

1. `bin/model-studio export FILE.blend --subject ASSET --target generic|roblox|unity|godot [--max-triangles N] [--max-uv-sets N]`. It exports only the subject (modifiers applied, skins at 4 influences), re-reads the GLB and checks it (glTF 2.0, POSITION/NORMAL, JOINTS/WEIGHTS on skinned meshes, triangle and UV-set limits) before writing `NAME.glb` and `NAME.stats.json`. A failed check leaves no GLB.
2. For engine-specific packaging (Roblox, Unity, Godot folders and import settings) AssetSmith's `export` MCP tool converts a manifest.
3. Load it in the engine under the same camera, pose, time of day and weather as the reference or the asset it replaces, using the project's own capture or screenshot tooling. Compare silhouette, contact shadow, normals, joint deformation and scale with the Blender renders. Shared props: check them in the editor and at runtime.
4. Report with the old and new images side by side, each labelled **concept art**, **Blender render** or **engine capture**. Give the source path, what was fixed, any visual defect still visible, the review and export results, and whether Quality Lab ran.

## GPU: one owner at a time

The machine has one GPU. acemusic holds most of it while its service is up, an `sfx` sound-effect run holds most of it until it exits, and Blender, engine captures and games need it too. Every Blender job in `model-studio` takes the shared lock automatically; wrap other GPU work yourself:

```bash
bin/gpu-lock run --owner capture -- ./my-engine --screenshot ...
bin/gpu-lock run --exclusive --owner acemusic -- sh -c 'acemusic run ...; acemusic service stop'
bin/sfx --batch sounds.json -o sfx/          # takes the lock in exclusive mode by itself
```

Draw jobs refuse to start while music or sound effects are being made, and music and sound effects refuse while Blender or a game is open, VRAM is already in use, or the GPU is hot. Exit 75 means the lock is busy (wait or ask), 69 means the GPU check failed (read the message; never close the user's apps yourself). Finish all Blender work and captures, have the user save and close Blender, then make the sound effects (sfx skill) and the music (acemusic skill) as separate steps, stop the music service, and only then go back to Blender.
