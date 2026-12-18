"""MOSS-SoundEffect v2 worker. Run by bin/sfx inside the install's venv while it holds the GPU lock; not directly."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import sys
import time

MAX_SECONDS = 30.0


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "sound"


def requests(a) -> list[dict]:
    items = json.loads(Path(a.batch).read_text()) if a.batch else [{"prompt": p} for p in a.prompts]
    if not isinstance(items, list) or not items:
        raise ValueError("give one or more prompts, or --batch FILE with a JSON list")
    out, names = [], set()
    for i, it in enumerate(items):
        if isinstance(it, str):
            it = {"prompt": it}
        prompt = str(it.get("prompt", "")).strip()
        if not prompt:
            raise ValueError(f"item {i}: empty prompt")
        seconds = float(it.get("seconds", a.seconds))
        if not 0 < seconds <= MAX_SECONDS:
            raise ValueError(f"item {i}: seconds must be in (0, {MAX_SECONDS:g}]")
        name = slug(str(it.get("name") or prompt))
        while name in names:
            name += "-x"
        names.add(name)
        out.append({"name": name, "prompt": prompt, "seconds": seconds,
                    "variations": int(it.get("variations", a.variations)),
                    "seed": int(it.get("seed", a.seed)), "steps": int(it.get("steps", a.steps)),
                    "cfg_scale": float(it.get("cfg_scale", a.cfg_scale))})
    return out


def finish(wav, sr: int, trim: bool, peak_db: float):
    """Trim near-silent head/tail (keeping 20 ms) and peak-normalise; wav is (channels, samples)."""
    import torch
    if trim:
        env = wav.abs().amax(dim=0)
        loud = torch.nonzero(env > 10 ** (-50 / 20)).flatten()
        if len(loud):
            pad = int(0.02 * sr)
            wav = wav[:, max(0, int(loud[0]) - pad): min(wav.shape[1], int(loud[-1]) + pad)]
            fade = min(int(0.005 * sr), wav.shape[1] // 2)
            if fade:
                ramp = torch.linspace(0, 1, fade, device=wav.device, dtype=wav.dtype)
                wav[:, :fade] *= ramp
                wav[:, -fade:] *= ramp.flip(0)
    peak = float(wav.abs().max())
    if peak > 0 and peak_db is not None:
        wav = wav * (10 ** (peak_db / 20) / peak)
    return wav


def main() -> int:
    p = argparse.ArgumentParser(prog="sfx")
    p.add_argument("prompts", nargs="*")
    p.add_argument("--batch")
    p.add_argument("-o", "--out", default="sfx-out")
    p.add_argument("--seconds", type=float, default=3.0)
    p.add_argument("-n", "--variations", type=int, default=2)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--steps", type=int, default=100)
    p.add_argument("--cfg-scale", type=float, default=4.0)
    p.add_argument("--no-trim", action="store_true", help="keep the full length instead of trimming silence")
    p.add_argument("--peak-db", type=float, default=-1.0, help="peak-normalise to this level (dBFS)")
    p.add_argument("--safe-attention", action="store_true",
                   help="force PyTorch's plain attention path (use if the GPU faults during generation)")
    a = p.parse_args()
    try:
        jobs = requests(a)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"sfx: {exc}", file=sys.stderr)
        return 2

    import torch
    import soundfile as sf
    from moss_soundeffect_v2 import MossSoundEffectPipeline

    if a.safe_attention:
        torch.backends.cuda.enable_flash_sdp(False)
        torch.backends.cuda.enable_mem_efficient_sdp(False)
        torch.backends.cuda.enable_math_sdp(True)
    if not torch.cuda.is_available():
        print("sfx: no GPU visible to PyTorch (ROCm build missing?)", file=sys.stderr)
        return 2
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    pipe = MossSoundEffectPipeline.from_pretrained(os.environ["MOSS_SFX_WEIGHTS"], torch_dtype=torch.bfloat16, device="cuda")
    load_s = time.time() - t0
    print(f"sfx: model loaded in {load_s:.0f} s, {torch.cuda.max_memory_allocated() / 2**30:.1f} GiB", flush=True)
    manifest = {"model": "OpenMOSS-Team/MOSS-SoundEffect-v2.0", "sample_rate": pipe.sample_rate,
                "load_seconds": round(load_s, 1), "sounds": []}
    for job in jobs:
        for k in range(job["variations"]):
            seed = job["seed"] + k
            t = time.time()
            audio = pipe(prompt=job["prompt"], seconds=job["seconds"], num_inference_steps=job["steps"],
                         cfg_scale=job["cfg_scale"], seed=seed)
            wav = finish(audio[0].detach().float(), pipe.sample_rate, not a.no_trim, a.peak_db).cpu()
            path = out / f"{job['name']}-{seed}.wav"
            sf.write(path, wav.T.numpy(), pipe.sample_rate, subtype="PCM_16")
            took = time.time() - t
            manifest["sounds"].append({**{k2: job[k2] for k2 in ("name", "prompt", "steps", "cfg_scale")},
                                       "requested_seconds": job["seconds"], "seed": seed, "file": path.name,
                                       "seconds": round(wav.shape[1] / pipe.sample_rate, 3),
                                       "generation_seconds": round(took, 1)})
            print(f"sfx: {path}  {wav.shape[1] / pipe.sample_rate:.2f} s  (made in {took:.0f} s)", flush=True)
    manifest["peak_vram_gib"] = round(torch.cuda.max_memory_allocated() / 2**30, 2)
    manifest["total_seconds"] = round(time.time() - t0, 1)
    (out / "sfx.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"sfx: {len(manifest['sounds'])} sounds in {out}/ ({manifest['total_seconds']:.0f} s, peak {manifest['peak_vram_gib']} GiB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
