# MOSS-SoundEffect v2 (`sfx`)

**Upstream:** https://github.com/OpenMOSS/MOSS-TTS/tree/main/moss_soundeffect_v2 (Apache-2.0) ·
weights [OpenMOSS-Team/MOSS-SoundEffect-v2.0](https://huggingface.co/OpenMOSS-Team/MOSS-SoundEffect-v2.0) (Apache-2.0)
**Command:** [`bin/sfx`](../bin/sfx) · **Skill:** [`sfx`](../skills/sfx/SKILL.md)

Text to sound effect: a Diffusion Transformer trained with flow matching, a Qwen3 text encoder and a DAC VAE. Up to
30 s per sound, 48 kHz stereo. Runs locally on the AMD GPU with ROCm PyTorch.

## Install (AMD / ROCm)

Upstream pins CUDA wheels (`torch==2.9.0+cu128`) in an optional extra; skip that extra and install ROCm PyTorch
instead. Nothing system-wide changes: everything lives in one folder.

```bash
mkdir -p ~/Work/moss-soundeffect && cd ~/Work/moss-soundeffect
git clone --depth 1 --filter=blob:none --sparse https://github.com/OpenMOSS/MOSS-TTS.git
(cd MOSS-TTS && git sparse-checkout set moss_soundeffect_v2 clis)
uv venv -p 3.12 .venv                                                    # upstream needs Python 3.12
uv pip install --python .venv/bin/python torch torchaudio --index-url https://download.pytorch.org/whl/rocm7.2
uv pip install --python .venv/bin/python -e MOSS-TTS/moss_soundeffect_v2   # no [torch-cu128] extra
uvx --from huggingface_hub hf download OpenMOSS-Team/MOSS-SoundEffect-v2.0 --local-dir weights   # ~11 GB
sfx doctor
```

`MOSS_SFX_HOME` and `MOSS_SFX_WEIGHTS` move the install. `sfx` sets `TORCHDYNAMO_DISABLE=1` (upstream's
`torch.compile` + CUDA-graph path is the part least likely to work on ROCm).

## Use

```bash
sfx "glass bottle shatters on stone" --seconds 2 -n 3 -o sfx/bottle
sfx --batch sounds.json -o sfx/game
```

Each run takes the shared GPU lock in exclusive mode (like music), loads the model once, writes
`<name>-<seed>.wav` and `sfx.json`, and exits so the VRAM is freed. Prompts, batches, options and GPU rules are in
the [`sfx` skill](../skills/sfx/SKILL.md).

## Performance on this machine (RX 9070, 16 GB)

Installed 2026-12-18: PyTorch 2.14.1+rocm7.2, torchaudio 2.11.0+rocm7.2, transformers 4.57.1, diffusers 0.37.1,
numpy 1.26.4, Python 3.12. Import verified; generation not yet benchmarked here. The first run's `sfx.json` records
`load_seconds`, `generation_seconds` per sound and `peak_vram_gib`: copy them into this section.

Known differences from upstream: ROCm instead of CUDA wheels, `TORCHDYNAMO_DISABLE=1`, no flash-attn (the model
falls back to PyTorch attention). torchaudio is a different minor version from torch on the ROCm index; `sfx`
writes files with soundfile, so it doesn't rely on torchaudio's compiled ops.
