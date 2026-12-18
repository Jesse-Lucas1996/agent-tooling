# Blender Quality Lab (optional)

**Upstream:** https://github.com/AleBrito124356/blender-quality-lab (MIT)

Reproducible Blender scene recipes, Cycles renders, technical scene inspection and a visual quality rubric.
`model-studio review` calls its check API (version 1) on the saved `.blend` when it's importable as
`blender_quality`.

## Install

Clone it at a reviewed commit and either install it into the Python that runs `model-studio`, or point
`BLENDER_QUALITY_LAB` at the checkout (its `src/` is added to the import path):

```bash
git clone https://github.com/AleBrito124356/blender-quality-lab ~/Work/blender-quality-lab
export BLENDER_QUALITY_LAB=~/Work/blender-quality-lab
model-studio doctor        # "blender_quality_lab": true
```

## Use

- `model-studio review FILE.blend --lab auto` (default): runs it if installed, records `unavailable` otherwise.
- `--lab required`: a missing install or a failed gate blocks the review.
- `--lab off`: skip.

Results go to `build/review/<stem>/lab/`. Read failed gates against the original source; never apply its generated
repair suggestions blindly. A pass is technical only: appeal, pose and material credibility are still judged on the
renders.
