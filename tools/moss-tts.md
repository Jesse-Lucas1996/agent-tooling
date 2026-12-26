# MOSS-TTS and MOSS-VoiceGenerator (`tts`)

**Upstream:** https://github.com/OpenMOSS/MOSS-TTS (Apache-2.0)
**Command:** [`bin/tts`](../bin/tts) · **Skill:** [`tts`](../skills/tts/SKILL.md)

| Command | Model | Audio codec (on the CPU) | Output |
|---|---|---|---|
| `tts design` | [MOSS-VoiceGenerator](https://huggingface.co/OpenMOSS-Team/MOSS-VoiceGenerator), 3.9 GiB | [MOSS-Audio-Tokenizer](https://huggingface.co/OpenMOSS-Team/MOSS-Audio-Tokenizer), 6.6 GiB | 24 kHz mono |
| `tts say` | [MOSS-TTS-Local-Transformer-v1.5](https://huggingface.co/OpenMOSS-Team/MOSS-TTS-Local-Transformer-v1.5), 8.5 GiB | [MOSS-Audio-Tokenizer-v2](https://huggingface.co/OpenMOSS-Team/MOSS-Audio-Tokenizer-v2), 7.9 GiB | 48 kHz stereo |

## Status

Installed 2026-12-26. The commands that need no GPU, the input checks and the busy-lock refusal were tested. **No speech
had been generated when this page was written**, so there are no speed, VRAM or temperature figures yet. The first runs
write them to `voice.json` (design) and `tts.json` (say); add them here.

## Install (AMD / ROCm)

Upstream pins CUDA wheels in its `torch-runtime` extra; use ROCm PyTorch instead. The model code ships with the weights,
so no clone of the repo is needed. About 27 GiB of weights.

```bash
mkdir -p ~/Work/moss-tts && cd ~/Work/moss-tts
uv venv -p 3.12 .venv
uv pip install --python .venv/bin/python torch==2.14.1 torchaudio==2.11.0 --index-url https://download.pytorch.org/whl/rocm7.2
uv pip install --python .venv/bin/python transformers==5.0.0 'accelerate>=1.10.1' safetensors 'numpy<2.3' soundfile scipy einops librosa tiktoken orjson PyYAML psutil
dl() { uvx --from huggingface_hub hf download "OpenMOSS-Team/$1" --revision "$2" --local-dir "weights/$1"; }
dl MOSS-VoiceGenerator 702ec467e43d4eb8c1ab48acc1de2f4c6455305c
dl MOSS-Audio-Tokenizer 3cd226ba2947efa357ef453bcad111b6eafba782
dl MOSS-TTS-Local-Transformer-v1.5 d6c6076c164060c822fbc6ef9fce409cb5f99cc6
dl MOSS-Audio-Tokenizer-v2 f6e20e543b33d2c252a7ef71bdf8aa71e5ff9169
tts doctor
```

If the torch download stalls and `sfx` is installed, its `.venv` has the same torch build: copy its `site-packages` over
(`cp -a --reflink=auto`), uninstall `moss-soundeffect-v2` from the copy, then run the second `uv pip install`.

`MOSS_TTS_HOME` and `MOSS_TTS_WEIGHTS` move the install. Saved voices are in `$MOSS_TTS_HOME/voices/`.

## Protection

Always on, modelled on `sfx --desktop`: exclusive GPU lock and preflight, codec on the CPU in float32 with four threads,
80% PyTorch VRAM cap, `HSA_CU_MASK=0:0-39` (40 of 56 compute units) when no ROCm mask is set, and low CPU priority.
Two additions: it needs 11 GiB of free RAM for the codec, and it pauses between clips above 90 °C until below 75 °C.
Each clip has a length limit of about three times the expected duration, so a take that never stops can't run on.

`HF_HUB_OFFLINE=1` is set, so a run uses only the local weights and their pinned model code.
