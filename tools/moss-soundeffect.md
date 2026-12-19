# MOSS-SoundEffect v2 (`sfx`)

**Upstream:** https://github.com/OpenMOSS/MOSS-TTS/tree/main/moss_soundeffect_v2 (Apache-2.0) ·
weights [OpenMOSS-Team/MOSS-SoundEffect-v2.0](https://huggingface.co/OpenMOSS-Team/MOSS-SoundEffect-v2.0) (Apache-2.0)
**Command:** [`bin/sfx`](../bin/sfx) · **Skill:** [`sfx`](../skills/sfx/SKILL.md)

Text to sound effect: a Diffusion Transformer trained with flow matching, a Qwen3 text encoder and a DAC VAE. Up to
30 s per sound. The installed weights wrote mono 48 kHz PCM16 WAV files. Runs locally on the AMD GPU with ROCm PyTorch.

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
sfx --desktop "glass bottle shatters on stone" --seconds 2 -n 3 -o sfx/bottle
sfx --desktop --batch sounds.json -o sfx/game
```

Each run takes the shared GPU lock in exclusive mode (like music), loads the model once, writes
`<name>-<seed>.wav` and `sfx.json`, and exits so the VRAM is freed. Prompts, batches, options and GPU rules are in
the [`sfx` skill](../skills/sfx/SKILL.md).

## Performance on this machine (RX 9070, 16 GB)

Tested 2026-12-18 with PyTorch 2.14.1+rocm7.2, torchaudio 2.11.0+rocm7.2, transformers 4.57.1, diffusers 0.37.1, numpy 1.26.4 and Python 3.12.

The first all-GPU run passed the preflight and finished 100 denoising steps. DAC decoding then ran out of VRAM. A convolution requested 1.60 GiB with 584 MiB free. No sound or manifest was written on that run.

The retry used `sfx --desktop --safe-attention --batch sounds.json -o sfx/test` at 100 steps and CFG 4.0. The six WAVs passed a header check for 48 kHz, mono, 16-bit PCM. These measurements come from the run's `sfx.json`.

| Sound | Seed | Requested (s) | Trimmed (s) | generation_seconds |
| --- | ---: | ---: | ---: | ---: |
| Greatsword | 91 | 1.4 | 0.918 | 84.9 |
| Greatsword | 92 | 1.4 | 1.073 | 82.6 |
| Guard | 191 | 1.8 | 1.281 | 82.6 |
| Guard | 192 | 1.8 | 1.427 | 82.4 |
| First Bell | 291 | 3.6 | 0.645 | 84.7 |
| First Bell | 292 | 3.6 | 1.273 | 84.3 |

The manifest recorded `load_seconds` **20.6**, `total_seconds` **522.1** and `peak_vram_gib` **11.49**. The last value measures live PyTorch allocations. Separate half-second board readings during generation reached 14,323 MiB including desktop, driver and reserved memory, with a maximum observed junction of 84 °C. VRAM returned to 857 MiB after exit. Service launch and interpreter startup are outside the manifest timer. One batch cannot establish a guarantee for other machines or model versions.

### Normal attention follow-up

Using `--desktop` with normal attention at the same step count and CFG gave these results. The greatsword prompt and seed repeat the first take above.

| Sound | Seed | Requested (s) | Trimmed (s) | generation_seconds |
| --- | ---: | ---: | ---: | ---: |
| Greatsword | 91 | 1.4 | 0.891 | 24.4 |
| Blade | 93 | 1.0 | 0.290 | 21.1 |
| Blade | 94 | 1.0 | 0.512 | 21.8 |

The second manifest reported `load_seconds` **22.0**, `total_seconds` **89.4** and `peak_vram_gib` **11.26**. Board readings reached 13,974 MiB and 80 °C at the junction. Usage fell to 905 MiB after exit. Start with `--desktop` alone on this machine. The repeated prompt took 24.4 s versus 84.9 s with safe attention. The trimmed output length also changed, so keep approved WAVs. This comparison measures the attention setting. We did not measure input latency or obtain successful all-GPU timings for comparison.

### Desktop mode

`--desktop` keeps the text encoder and diffusion on the GPU. The DAC decoder runs on CPU in 150-frame windows with a 32-frame halo using the 960-sample hop of this model. The worker keeps the requested prefix plus context and stitches only the interiors. This avoids allocating 30 seconds of full-resolution GPU features for a one-shot. `--safe-attention` changes attention separately.

Only the child process takes the lower scheduling priority, four-thread Torch limit and 80% PyTorch allocation cap. On this 56-CU card it defaults to `HSA_CU_MASK=0:0-39` when neither ROCm mask is supplied. AMD documents [compute unit masks](https://rocm.docs.amd.com/en/docs-6.3.1/how-to/setting-cus.html). The mask limits compute queues for the worker. Other applications can still contend for bandwidth. Keep the normal GPU checks. There is no driver installation, desktop change or resident process.

Known differences from upstream: ROCm instead of CUDA wheels, `TORCHDYNAMO_DISABLE=1`, no flash-attn (the model
falls back to PyTorch attention). torchaudio is a different minor version from torch on the ROCm index; `sfx`
writes files with soundfile, so it doesn't rely on torchaudio's compiled ops.
