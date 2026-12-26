"""MOSS-TTS worker. Run by bin/tts inside the install's venv while it holds the GPU lock; not directly."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import sys
import time

from sfx_worker import finish, slug

FPS = 12.5
MAX_FRAMES = 4096


def junction() -> float:
    cards = [(int(p.read_text()), p.parent) for p in Path("/sys/class/drm").glob("card*/device/mem_info_vram_total")]
    return max(int(t.read_text()) / 1000 for t in max(cards)[1].glob("hwmon/hwmon*/temp2_input"))


def cool_down() -> None:
    if junction() > 90:
        print(f"tts: GPU junction at {junction():.0f} C, pausing until it is below 75 C", flush=True)
        while junction() > 75:
            time.sleep(2)


def frame_budget(text: str) -> int:
    """About three times the expected length, so a take that never stops can't run for minutes."""
    pauses = sum(float(s) for s in re.findall(r"\[pause ([\d.]+)s\]", text))
    return min(MAX_FRAMES, int((len(text.encode()) / 12 * 3 + pauses + 8) * FPS))


def main() -> int:
    spec = json.load(sys.stdin)
    os.nice(10)
    import torch
    import soundfile as sf
    from transformers import AutoModel, AutoProcessor

    torch.set_num_threads(4)
    if not torch.cuda.is_available():
        print("tts: no GPU visible to PyTorch (ROCm build missing?)", file=sys.stderr)
        return 2
    torch.cuda.set_per_process_memory_fraction(0.80)
    if spec["safe_attention"]:
        torch.backends.cuda.enable_flash_sdp(False)
        torch.backends.cuda.enable_mem_efficient_sdp(False)

    design = spec["action"] == "design"
    t0 = time.time()
    # The codec stays on the CPU in float32; only the language model goes on the GPU.
    extra = {"normalize_inputs": True} if design else {"codec_weight_dtype": "fp32", "codec_compute_dtype": "fp32"}
    proc = AutoProcessor.from_pretrained(spec["model"], trust_remote_code=True, codec_path=spec["codec"], **extra)
    proc.audio_tokenizer.eval()
    model = AutoModel.from_pretrained(spec["model"], trust_remote_code=True, attn_implementation="sdpa",
                                      dtype=torch.bfloat16, device_map={"": 0}).eval()
    load_s = time.time() - t0
    print(f"tts: model loaded in {load_s:.0f} s, {torch.cuda.max_memory_allocated() / 2**30:.1f} GiB", flush=True)

    out = Path(spec["out"])
    out.mkdir(parents=True, exist_ok=True)
    rate = int(proc.model_config.sampling_rate)
    if design:
        jobs = [{"text": spec["text"], "seed": spec["seed"], "variations": spec["variations"]}]
        sampling = {}
    else:
        jobs = spec["jobs"]
        sampling = {"do_sample": True, "audio_temperature": 1.7, "audio_top_p": 0.8, "audio_top_k": 25,
                    "audio_repetition_penalty": 1.0}
    refs, clips, names, failed = {}, [], set(), 0
    with torch.inference_mode():
        for job in jobs:
            if design:
                msg = proc.build_user_message(text=job["text"], instruction=spec["description"])
            else:
                ref = job["ref"]
                if ref and ref not in refs:
                    wav, sr = sf.read(ref, dtype="float32", always_2d=True)
                    refs[ref] = proc.encode_audios_from_wav([torch.from_numpy(wav.T.copy())], sr)[0]
                msg = proc.build_user_message(text=job["text"], reference=[refs[ref]] if ref else None,
                                              language=job["language"])
                name = slug(job["name"])
                while name in names:
                    name += "-x"
                names.add(name)
            batch = proc([[msg]], mode="generation")
            ids, mask = batch["input_ids"].cuda(), batch["attention_mask"].cuda()
            budget = frame_budget(job["text"])
            for k in range(job["variations"]):
                cool_down()
                seed = job["seed"] + k
                torch.manual_seed(seed)
                t = time.time()
                result = model.generate(input_ids=ids, attention_mask=mask, max_new_tokens=budget, **sampling)
                torch.cuda.synchronize()
                gen_s = time.time() - t
                frames = max(0, int(result[0][1].shape[0]) - int(result[0][0]))
                message = proc.decode([(int(n), codes.cpu()) for n, codes in result])[0]
                if message is None or not message.audio_codes_list:
                    print(f"tts: seed {seed} produced no speech", file=sys.stderr)
                    failed += 1
                    continue
                wav = message.audio_codes_list[0].float().cpu()
                wav = finish(wav.unsqueeze(0) if wav.ndim == 1 else wav, rate, True, -1.0)
                path = out / (f"take-{k + 1}.wav" if design else f"{name}-{seed}.wav")
                sf.write(path, wav.T.numpy(), rate, subtype="PCM_16")
                clip = {"file": path.name, "text": job["text"], "seed": seed, "seconds": round(wav.shape[1] / rate, 2),
                        "gpu_seconds": round(gen_s, 1), "total_seconds": round(time.time() - t, 1),
                        "hit_length_limit": frames >= budget - 1, "junction_c": junction()}
                clips.append(clip if design else {**clip, "voice": job["voice"], "language": job["language"]})
                print(f"tts: {path}  {clip['seconds']:.1f} s  (made in {clip['total_seconds']:.0f} s)"
                      + ("  WARNING: hit the length limit, may be cut off" if clip["hit_length_limit"] else ""), flush=True)

    stats = {"model": Path(spec["model"]).name, "sample_rate": rate, "load_seconds": round(load_s, 1),
             "total_seconds": round(time.time() - t0, 1),
             "peak_vram_gib": round(torch.cuda.max_memory_allocated() / 2**30, 2),
             "safe_attention": spec["safe_attention"], "clips": clips}
    if design:
        if not clips:
            out.rmdir()
            return 2
        first = clips[0]["file"]
        (out / "ref.wav").write_bytes((out / first).read_bytes())
        meta = {"description": spec["description"], "take": int(first[5:-4]), **stats}
        (out / "voice.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
        print(f"tts: saved voice {out.name} using take {meta['take']}; change it with `tts pick {out.name} N`")
    else:
        (out / "tts.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False) + "\n")
    print(f"tts: {len(clips)} clips in {out}/ ({stats['total_seconds']:.0f} s, peak {stats['peak_vram_gib']} GiB)")
    return 2 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
