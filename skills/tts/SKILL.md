---
name: tts
description: Design custom character voices from a text description, clone a voice from a recording, and generate spoken lines, dialogue and narration locally with MOSS-VoiceGenerator and MOSS-TTS v1.5 on the RX 9070 using tts. Use whenever the user wants a voice, voiceover, voice acting, NPC or character lines, narration, an announcer, text to speech, or voice cloning, including projects that also use sfx, ACE Music or Blender. Coordinates exclusive GPU use. For sound effects use sfx; for songs use acemusic.
---

# tts (MOSS-TTS, local)

`tts` (in `~/Work/agent-tooling/bin/`, use that full path if it is absent from PATH) runs two models from the install in
`~/Work/moss-tts`. There is no resident service: each run loads one model, writes its files and exits, which frees the VRAM.

- **`tts design`** uses MOSS-VoiceGenerator to invent a voice from a description. No recording needed.
- **`tts say`** uses MOSS-TTS-Local-Transformer v1.5 to speak any text in a saved voice (48 kHz stereo WAV).

## Commands

| Command | What it does | GPU |
|---|---|---|
| `tts design "DESCRIPTION" --save NAME [-n 3] [--text "LINE"] [--seed 1]` | Invent a voice; keeps every take, uses the first | yes |
| `tts pick NAME N` | Use take N as the voice | no |
| `tts add NAME recording.wav [--start SECONDS]` | Save a voice from a recording (30 s at most is used) | no |
| `tts voices` | List saved voices | no |
| `tts say "LINE" ["LINE"...] --voice NAME [-n 1] [--seed 1] [--language English] [-o DIR]` | Speak lines | yes |
| `tts say --file chapter.txt --voice NAME [-o DIR]` | Speak a text file as one clip | yes |
| `tts say --batch lines.json [-o DIR]` | Many lines and voices, one model load | yes |
| `tts doctor` | Install, free RAM and GPU state; takes no lock | no |

## The usual workflow for a character

```bash
tts design "Gruff old dwarf blacksmith, deep and gravelly, slow, slightly amused" --save dwarf \
    --text "Back again, are ye? Mind the forge. That blade won't sharpen itself, and neither will your wits."
# the user listens to ~/Work/moss-tts/voices/dwarf/take-1.wav, take-2.wav, take-3.wav
tts pick dwarf 2
tts say --batch lines.json -o voice/dwarf
```

Design once, then always use `say` for the character's lines: designing each line again gives a different speaker.
You can't hear the takes, so give the user the full paths and let them choose.

`lines.json` is a list; only `text` is required:

```json
[
  {"name": "greet", "text": "Back again, are ye?", "voice": "dwarf", "variations": 3},
  {"name": "warn", "text": "Careful. [pause 0.8s] That one bites.", "voice": "dwarf"}
]
```

- **Descriptions:** give age, gender, pitch, texture, pace, accent, mood and role in a sentence or two. English and Chinese only.
- **`--text` for design:** write 8 to 15 seconds in the character's own style. This clip becomes the reference, so its mood
  carries into later lines. Make separate voices (`dwarf-calm`, `dwarf-angry`) when a character needs distinct moods.
- **`say` text:** `[pause 1.5s]` inserts a pause. Spell out odd names and abbreviations. Pass `--language` for other languages.
- **Variations:** each one is a new seed. For short or important lines, make 2 to 4 and let the user choose.
- A clip that prints **"hit the length limit"** rambled or was cut off: use another seed.
- Clone a real person only when the user says it is their own voice or that the speaker agreed. Don't imitate public figures.

Each `say` run writes `<name>-<seed>.wav` and `tts.json` (text, voice, seed, timings, peak VRAM). Use a new `-o` folder per
batch: the same name and seed overwrites the earlier file. Voices live in `~/Work/moss-tts/voices/NAME/`.

## GPU safety: every time

The same rules as sfx, but always on, with no flag to remember. `tts` takes the shared GPU lock in exclusive mode, keeps the
audio codec on the CPU, caps PyTorch at 80% of VRAM, uses 40 of the 56 compute units, runs at low CPU priority, and pauses
between clips if the junction passes 90 °C. It refuses to start when:

- Blender, Steam, a game or another GPU app is open (exit **69**, the message names it): ask the user to save and close it.
  Never close their apps yourself.
- acemusic is up or VRAM in use is 1.5 GiB or more (exit **69**): finish the music step and run `acemusic service stop`,
  or find what holds the VRAM with `gpu-lock doctor`.
- The junction is above 90 °C, or less than 11 GiB of RAM is free (exit **69**): wait, or ask the user to close something.
- Another GPU job holds the lock (exit **75**): wait for it; don't kill it.

If a run ends in a GPU fault or hang, try `--safe-attention` once and report the error. Don't retry blindly.
Run music, sfx, tts and Blender as separate steps, never together. Batch all lines so the model loads once, and use a long
Bash timeout (600000 ms) or the background. Install and status: [tools/moss-tts.md](../../tools/moss-tts.md).

**Not yet proven:** no speech had been generated when this was written (2026-12-26). Start with one short `design` and one
short `say`, check the output, VRAM and temperature, then record the figures in tools/moss-tts.md and delete this note.
