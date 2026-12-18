# Hunyuan3D-2 (local, ROCm)

**Upstream:** https://github.com/Tencent-Hunyuan/Hunyuan3D-2
**ROCm scripts:** https://github.com/yuripourre/Hunyuan3D-2-ROCm
**Local:** `~/Work/hunyuan3d` (`Hunyuan3D-2/` checkout, `rocm-scripts/`, `weights/`)

Image (single or multi-view) → mesh → texture, running locally on the RX 9070 (`gfx1201`).

## Install

Follow the ROCm repo: it installs Hunyuan3D-2 on ROCm 6.3–6.4 and builds `custom_rasterizer` for HIP from source
(needed for texturing). Set `HY3DGEN_MODELS=~/Work/hunyuan3d/weights`.

## Lessons from the first runs (gfx1201 / RDNA4)

- Run **shape** and **texture** as separate processes so only one model is in VRAM at a time.
- Fused SDPA kernels faulted on gfx1201: disable flash / mem-efficient SDP and use the math path.
- `PYTORCH_HIP_ALLOC_CONF=expandable_segments` was a suspected cause of intermittent "page not present" GPU faults: leave it off.
- `torch.set_num_threads(4)` keeps the desktop responsive.
- Multi-view input gives noticeably better shape than single-view.

These become the [`3d-models`](../skills/3d-models/README.md) skill.
