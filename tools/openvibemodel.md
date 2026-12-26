# OpenVibeModel

**Upstream:** https://github.com/Somiona/OpenVibeModel (code and skills MIT; example art CC BY-NC-SA 4.0) ·
[English README](https://github.com/Somiona/OpenVibeModel/blob/main/docs/i18n/README.en.md)

19 agent skills (`ovm-*`) for building editable, native-mesh models in Blender, with a focus on characters. The skills
are plain `SKILL.md` folders plus helper scripts; there is no hosted service. The skill documents are written in
Chinese, but agents can be prompted in English.

## Install

Needs Blender (upstream recommends 5.1+) and Node for `npx`:

```bash
npx skills add Somiona/OpenVibeModel
# or only some of them, e.g. the two review skills:
npx skills add Somiona/OpenVibeModel --skill ovm-review-aesthetic --skill ovm-review-tech
```

The skills are installed from upstream, not copied into this repo, so `install.sh` doesn't manage them.

## Skills

| Stage | Skills |
|---|---|
| Entry point | `ovm-core` (setup, routing to the others) |
| Research and references | `ovm-visual-research`, `ovm-refsheet`, `ovm-imgen`, `ovm-board` (local visual board) |
| Modelling | `ovm-blockout-sculpt`, `ovm-poly-topology`, `ovm-hardsurface`, `ovm-head-face`, `ovm-body-wardrobe` |
| Finishing | `ovm-lookdev` (materials, UVs, rendering), `ovm-rig-perform`, `ovm-fabricate` (3D printing, sewing patterns) |
| Review | `ovm-review-aesthetic`, `ovm-review-tech` |
| Other | `ovm-live2d`, `ovm-blockbench`, `ovm-teach` (tutor), `ovm-contribute` (upstream feedback) |

## Working with the other tools

- **MCP for Blender:** upstream suggests running two Blender MCP servers, the official Blender Lab one on port 9876 and
  [MCP for Blender](blender-mcp.md) moved to 9877. The config in [`mcp/`](../mcp/) only sets up MCP for Blender, on its
  default port; change that port before adding the official server.
- **3d-models:** both cover Blender modelling. [`3d-models`](../skills/3d-models/SKILL.md) is this repo's
  reference → review → verified GLB → engine check pipeline; the `ovm-*` skills go deeper on individual crafts such as
  faces, hair, clothing, topology and rigging.
- **gpu-lock:** the `ovm-*` skills don't know about it, so run heavy renders through
  [`gpu-lock`](model-studio.md) yourself.
