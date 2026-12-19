---
name: sfx
description: Generate sound effects, combat foley, impacts, UI cues, ambience and WAV variations locally with MOSS-SoundEffect v2 on the RX 9070 using sfx. Use for game and video sound design, including projects that also need ACE Music or Blender. Coordinates exclusive GPU use. For songs and background scores, use acemusic.
---

# sfx (MOSS-SoundEffect v2, local)

`sfx` (in `~/Work/agent-tooling/bin/`, use that full path if it is absent from PATH) runs [MOSS-SoundEffect v2](https://github.com/OpenMOSS/MOSS-TTS/tree/main/moss_soundeffect_v2)
(DiT + flow matching, Qwen3 text encoder, DAC VAE) from the install in `~/Work/moss-soundeffect` (`.venv/` with ROCm
PyTorch, `weights/`, about 11 GB). There is no resident service: each `sfx` run loads the model, makes everything it
was asked for, writes the files and exits, which frees the VRAM.

- One sound is at most **30 s**. The tested weights produced **48 kHz mono, 16-bit PCM WAV**.
- On this RX 9070, use **`--desktop`** to limit memory pressure while working. It restricts only the worker. It still needs the GPU lock and a clear preflight. The unmodified all-GPU path ran out of memory decoding the first 1.4 s effect. Even a short request processes a 30 s latent.
- With **`--desktop` and normal attention**, 100 steps and CFG 4, `sfx.json` reported a **22.0 s** load, **24.4, 21.1 and 21.8 s** generation times and **11.26 GiB** peak PyTorch allocation. Use this configuration first. Keep `--safe-attention` for troubleshooting.
- The first six-sound batch used `--desktop --safe-attention`, 100 steps and CFG 4. Its `sfx.json` recorded **20.6 s** to load, then **84.9, 82.6, 82.6, 82.4, 84.7 and 84.3 s** per take. Peak PyTorch allocation was **11.49 GiB**. Device usage, including the desktop and cached memory, peaked higher. See [measurements and seeds](../../tools/moss-soundeffect.md#performance-on-this-machine-rx-9070-16-gb).
- Batch every sound and variation for one task so the model only loads once.
- The Steam client, Blender, games and emulators count as GPU apps: close them first (see below).

## GPU safety: every time

The card has 16 GB. sfx needs most of it while it runs, like acemusic, so it can't share the GPU with Blender, a
running game, an emulator, ollama or the acemusic service. `sfx` takes the shared GPU lock in exclusive mode
(`gpu-lock --exclusive`) and refuses to start when:

- Blender, the Steam client, a game or another GPU app is open (exit **69**, the message names it): ask the user to save and close it.
  Never close their apps yourself.
- The acemusic service is up or VRAM in use is 1.5 GiB or more (exit **69**): finish the music step and run
  `acemusic service stop` first, or find what holds the VRAM with `gpu-lock doctor`.
- The GPU junction is above 90 °C (exit **69**): wait.
- Another GPU job holds the lock (exit **75**): wait for it; don't kill it.

`sfx doctor` (or `gpu-lock doctor`) shows the install and the GPU state without taking the lock.

Desktop mode moves the waveform decoder to four lower-priority CPU threads at most, decodes only the requested interval in overlapping windows and retains GPU denoising. It sets an 80% PyTorch allocator limit and, unless a CU mask already exists, uses 40 of the 56 compute units on this PC. There are no global driver changes. Desktop mode can trade throughput for responsiveness. Avoid unrelated GPU work while it runs.

If a run fails with a GPU fault or a hang on the first sound, try `--safe-attention` once (the RDNA4 card has faulted
inside fused attention kernels before); report the error rather than retrying blindly.

**Order work so GPU users never overlap:** Blender or game work first (user saves and closes), then sound effects
and music as separate steps (sfx exits by itself; music needs `acemusic service stop`), then back to Blender or the
game. Don't play-test a WebGL or native game while sfx is running. Playing finished audio files with mpv is fine.

## Making sounds

```bash
sfx --desktop "a heavy wooden crate smashes on stone, splinters scatter" --seconds 2 -n 3 -o sfx/crate
sfx --desktop --batch sounds.json -o sfx/game        # many sounds, one model load
```

`sounds.json` is a list; every field but `prompt` is optional and falls back to the command-line value:

```json
[
  {"name": "coin", "prompt": "a bright cartoon coin pickup chime, two quick rising notes", "seconds": 0.8, "variations": 4},
  {"name": "cannon", "prompt": "a cannon fires, deep boom with a short metallic ring and a puff of air", "seconds": 2.5},
  {"name": "crowd", "prompt": "a cheerful fairground crowd murmurs, distant laughter, no music", "seconds": 20, "variations": 1}
]
```

| Option | Default | Notes |
|---|---|---|
| `--seconds` | 3 | Up to 30. Short UI sounds: 0.3 to 1.5 s; impacts: 1 to 3 s; ambience: 10 to 30 s |
| `-n`, `--variations` | 2 | Each variation is a new seed (`seed`, `seed+1`, ...). Games want 3 to 5 for repeated sounds |
| `--seed` | 1 | Re-run a seed to reproduce a sound |
| `--steps` | 100 | Fewer is faster and rougher |
| `--cfg-scale` | 4.0 | Higher follows the prompt more literally |
| `--no-trim` | off | By default near-silent head and tail are trimmed (20 ms kept, 5 ms fades) |
| `--peak-db` | -1 | Peak-normalise each file |
| `--desktop` | off | Bound GPU allocation and decode on CPU. Use on this 16 GB workstation. |
| `--safe-attention` | off | Plain PyTorch attention for a retry after a fault or hang. This can substantially increase runtime. |

Each run writes `<name>-<seed>.wav` and `sfx.json` (prompt, seed, steps, lengths, timings, peak VRAM) in the output
folder. The prompt also gets " duration: Xs" appended by the model, which is expected.

Run it with a long Bash timeout (600000 ms) or in the background for big batches.

## Writing prompts

The model was trained on English and Chinese captions describing the sound itself.

- Describe **what is heard**: the source, the action, the material, the space. "Boots on wet cobblestones, slow
  steps, small splashes, narrow alley echo" beats "footsteps".
- Give the envelope: sharp attack, short or long tail, rising or falling, rhythmic or single.
- Say what to leave out: "no music", "no voices", "no background noise", "dry, no reverb" for game one-shots.
- One sound per prompt. Make layers (impact, debris, tail) separately when the game mixes them.
- For a set (all UI sounds, all hits of one weapon) keep the wording parallel so they sound like one family, and use
  variations rather than rewording for repeated sounds.

## Using the files

- Game engines: WAV works everywhere; convert with ffmpeg when the project uses OGG or MP3
  (`ffmpeg -i x.wav -c:a libvorbis -q:a 5 x.ogg`). Keep the WAVs as sources.
- Ambience loops: generate 20 to 30 s with `--no-trim`, then cut a loop the same way as music (see the acemusic
  skill, "Looping background music for games").
- Put sounds where the project keeps audio, matching its naming, and note the prompt and seed (from `sfx.json`) next
  to them so a sound can be regenerated.

## Reporting back

Give the folder, each file with its length, and the prompt and seed. Offer to play them with `mpv --no-video --really-quiet FILE`. To loop a preview for 30 seconds, use `mpv --no-video --loop-file=inf --really-quiet FILE` under a 30-second timeout. Stop only the preview you started. You can't hear audio,
so don't claim how a sound sounds; say what was asked for and let the user judge. Say that the GPU is free again
(sfx exits by itself).
