---
name: acemusic
description: Make songs on this PC with the local `acemusic` CLI (ACE Music v1 Flash, an AI music model running on the RX 9070). Use this whenever the user wants to generate, write, compose or make a song, track, soundtrack, OST, beat, jingle, theme or instrumental; wants lyrics written and sung; asks about acemusic, ACE Music, ACE-Step or "Flash"; wants a score/sheet music/MIDI of a generated song; wants to retake, rename, export or list their generated songs; or asks why acemusic changed their prompt, how fast it runs or how much VRAM it uses. Also use it for any project that mixes music with Blender, sound effects or other GPU work, because the music must run as its own step to avoid running the 16 GB card out of memory. Sound effects themselves are the sfx skill. Use it even if they just say "make me a song about X" without naming the tool.
---

# acemusic (ACE Music v1 Flash, local)

`acemusic` (at `~/.local/bin/acemusic`) talks to a resident model service at `http://127.0.0.1:23765`. The first command starts it if it isn't running. A cold start takes about 4 minutes (loading plus warmup). After that, songs start right away.

- Models: `~/.local/share/acemusic/models` (about 13 GB)
- Library: `~/.local/share/acemusic/outputs/versions/<song-id>/` (`session.json`, `events.jsonl` with per-stage timings)
- Logs: `~/.config/acemusic/service.log`, `~/.local/share/acemusic/outputs/logs/`

## What to expect on this machine

On an RX 9070 with 16 GB, ROCm, vLLM for the language model and PyTorch for the DiT:
- About **1.6× real time**. A 3-minute song takes about 110 s.
- First audio arrives about 24 s in, then it streams.
- The DiT is the bottleneck: about 9 s per window, or about 14.5 s while the language model is still writing music tokens.
- With the models loaded, only about 0.5 GiB of VRAM is free. See "GPU safety" below before any run.

The service runs one song at a time; others queue. Before starting a job, run `acemusic ps`. If the user's own song is running, tell them yours will wait in line behind it.

## GPU safety: follow these steps every time

The card has 16 GB (16,304 MiB). While the acemusic service runs it holds **about 14.5 GiB the whole time, idle or not**: about 7.6 GiB for the audio worker and about 7.0 GiB that vLLM reserves up front. The desktop needs about 0.85 GiB, which leaves only about 0.5 GiB. Anything else on the GPU at the same time (Blender, a game, Cemu, Lichii, ollama, or a sound-effect run with the `sfx` skill) overflows VRAM. The likely results are out-of-memory crashes, a frozen desktop or a lost Blender scene. The user has asked for these steps to be followed every time.

Every acemusic command except `acemusic ps` (including `list`, `show`, `score` and `plan`) can start the service and grab that memory. Treat any acemusic command as "the GPU is now taken".

If the `agent-tooling` repo is installed, run the whole music step under its shared GPU lock, which also performs the checks below and keeps Blender, engine and sound-effect jobs from starting meanwhile: `~/Work/agent-tooling/bin/gpu-lock run --exclusive --owner acemusic -- sh -c 'acemusic run ...; acemusic service stop'` (exit 69 = a check failed, 75 = another GPU job holds the lock).

### 1. Check before you start the service

```bash
d=/sys/class/drm/card1/device
echo "VRAM used: $(( $(cat $d/mem_info_vram_used)/1048576 )) / $(( $(cat $d/mem_info_vram_total)/1048576 )) MiB"
rocm-smi --showpids 2>/dev/null | sed -n '/PID/,/====/p'      # processes holding VRAM
pgrep -a 'blender|cemu|Cemu|lichii|eden|ollama|steam' | cut -c1-100
for t in $d/hwmon/hwmon*/temp2_input; do echo "junction: $(( $(cat $t)/1000 ))C"; done
```

- Start acemusic only when VRAM in use is **under about 1.5 GiB** (the desktop's share) and no other GPU app is running.
- If Blender or another GPU app is open, **don't start acemusic**. Ask the user to save and close it, or to confirm it's idle and holding little VRAM (check the number again). Never close their apps yourself.
- The junction temperature limit is 110°C. If junction is above about 90°C before you start, wait for it to cool.

### 2. Run the music on its own

Do the music as one separate step, with nothing else using the GPU. Don't call Blender MCP tools (`look`, `execute_blender_code`, renders, `generate_*`) or start other GPU work while the service is up. Make all the songs the step needs one after another while the service is loaded. The cold start costs about 4 minutes, so reuse it instead of starting and stopping between songs.

### 3. Free the GPU afterwards

```bash
acemusic service stop
```

Then run the VRAM check again and confirm it's back near the desktop's share (about 0.85 GiB) and that `rocm-smi --showpids` shows no acemusic or vLLM processes. Only then go back to Blender or other GPU work. Stop the service at the end of any music task too, unless the user says they're about to make more songs.

### Projects that also need sound effects

Sound effects (the `sfx` skill) need most of the card too, so music and sound effects are separate steps, never at the same time. Make the sound effects first (`sfx` exits by itself and frees the GPU), then start acemusic; or finish the music and run `acemusic service stop` before `sfx`. `sfx` refuses to start while the acemusic service is up, and acemusic must not be started while an `sfx` run is going (`gpu-lock doctor` shows it under `sfx`).

### Projects that also use Blender

Order the plan so the GPU users never overlap:

1. Do the Blender work (modeling, `look` previews, renders) and have the user **save the .blend**.
2. Ask the user to close Blender (or confirm the VRAM check passes with it open).
3. Run the VRAM and temperature check, then make all the music in one go.
4. `acemusic service stop`, then check that VRAM is free again.
5. Reopen Blender and continue (for example, adding the audio to the timeline is fine; the music files are just files once made).

If the user asks for music in the middle of Blender work, say that it needs its own step and why (acemusic needs about 14.5 GB of the 16 GB card), then follow the order above instead of running it alongside.

### Long batches

When making many songs in a row, check the junction temperature between songs. Pause if it goes above about 95°C, and tell the user. Sustained generation keeps the GPU busy for about 2 minutes per song.

## How a song gets made (and why prompts "change")

1. **Plan.** The language model rewrites the description into a long caption in the style it was trained on. It also picks the BPM, key, time signature, length and language. It does this every time, so requested details (a BPM, an opening instrument, a sitar) can drift or disappear.
2. **Music tokens.** The language model writes the song, following the plan, the lyrics and an optional ABC score.
3. **DiT and decoder.** These render audio from the tokens and the plan's caption.

**The model never writes lyrics.** Empty lyrics become `[Instrumental]`. When the user wants a song with words, you write the lyrics (see below).

## Making a song

The positional description is always required, even when you also pass `--plan-caption`. Leaving it out gives `Error: Give a description, or --example ID`.

```bash
cd ~ && acemusic run "<description>" --lyrics-file <name>.txt --abc -o <name>.mp3 -q --json
```

- Run it with a long Bash timeout (600000 ms). `-q --json` prints one result object with `id`, `seconds`, `file`, the `plan` (caption, bpm, keyscale, duration) and `score_file`.
- Save into `~` with a short slug name unless the user says otherwise. Keep the lyrics `.txt` next to the audio.
- `--duration <s>` (max 600) sets the length; otherwise the model chooses. Anime TV-size is about 90 s; a full song is about 180 s.
- `--abc` makes the model write a score first and follow it. This usually helps melody, and it's the only way to get a score without SheetSage2. Include it by default.
- `--seed N` re-rolls the same inputs. `--format flac|mp3|wav` overrides the extension.
- The library titles a song after its first lyric line (for example "(Hey! Ready? Go!)"). Set a real title afterwards with `acemusic edit <id> --title "..."`.

### Keeping the user's wording

When the user gave a detailed description and cares about it, stop the plan from replacing it:

```bash
P="<description>"; acemusic run "$P" --plan-caption "$P" --plan-caption-prompt -o out.mp3
```

`--plan-caption` makes the music tokens and DiT follow `$P` instead of the rewrite (`--plan-caption-file <file>` reads it from a file). `--plan-caption-prompt` keeps the rewrite out of the later stages too. The limit is 2048 characters. A loose description can come out better with the rewrite, so use this when the specifics matter, or when a first take dropped something. `--plan-caption` can't be combined with `--plan`; to do both, see the next section.

### Pinning BPM, key, length or meter

A BPM in the description is only a hint. Fields are pinned only through a plan file, which is plain `key: value` lines. Write one by hand and leave out any line the model should choose:

```
bpm: 128
keyscale: E minor
timesignature: 4
duration: 150
```

Then pass it with `acemusic run "$P" --plan plan.txt`. The fields are `bpm, caption, duration, keyscale, language, timesignature`.

**`--plan`, `--plan-caption` and `--plan-caption-file` are mutually exclusive.** Passing two of them fails at once with `error: the argument '--plan <file>' cannot be used with '--plan-caption <plan-caption>'` (nothing is queued). To pin fields *and* keep the user's wording, put the wording in the plan file as a `caption:` line and keep `--plan-caption-prompt`, which does combine with `--plan`:

```bash
P="<description>"
printf 'bpm: 128\nkeyscale: E minor\nduration: 150\ncaption: %s\n' "$P" > plan.txt
acemusic run "$P" --plan plan.txt --plan-caption-prompt --abc -o out.mp3 -q --json
```

**Known bug:** `acemusic plan "<description>"` fails with `Error: No such file or directory (os error 2)`, and it **still leaves a job queued in the service**. Don't use it. Write the plan file by hand, or export the plan of an existing song with `acemusic plan --from <song-id> -o plan.txt`, which works. If you ever trigger the bug, run `acemusic ps` and `acemusic stop <id>` on your stray jobs. Never stop the user's own songs.

## Looping background music for games

The model always writes a song with an ending, so a loop is cut from it afterwards. This worked well (Sideshow Smash, poc 9):

1. **Generate for looping.** Instrumental, with a plan file pinning `bpm`, `keyscale`, `timesignature: 4` and `duration` (about 120 s gives a ~100 s loop), plus `caption:` holding the description and `--plan-caption-prompt`. In the description ask for "steady tempo and constant energy the whole way, no intro, no fade-out, seamless loopable background music. No vocals." Use section tags with no lines (`[Main Theme - ...]`, `[B Section - ...]`, a last `[Main Theme - ... No Ending, Loops Back to Start]`). Output `--format wav` so the cut is sample-exact.
2. **Find the loop point by matching the opening, not by the beat grid.** The songs tend to bring the main theme back late (here at 101.05 s of 119, right after a one-bar drum break). Compute band onset envelopes (10 ms hops, low/mid/high bands), then slide the first 10 s along 70–95 % of the song and take the best correlation (a clear winner scored 0.87 against ~0.8 for the rest). Refine to the sample with a waveform correlation within ±20 ms. Folding onsets on the plan's beat grid did not work: the grid phase is unreliable.
3. **Check the seam.** Apply a 60 ms crossfade (tail after the loop point into the head), tile it three times, and compare the largest sample step at the seams with the 99.9th percentile step of the whole track: the seam should be far below it. Export the three-loop tile as a preview the user can listen to.
4. **Export** the loop plus whatever overlap the game's player expects. A Web Audio player that crossfades the last N ms into the start needs the loop plus N ms of what follows; a plain `loop = true` buffer needs exactly the loop. Read the game's audio code before deciding. Keep the original track as a backup next to the new one.

The music step still follows GPU safety: `acemusic service stop` before starting the game or anything else on the GPU.

## Writing lyrics

Write the lyrics yourself to fit the brief, then save them as a UTF-8 file. The built-in examples (`acemusic examples`, `acemusic run --example 009`) follow this format:

```
[Intro - Sparkling Synth Arpeggio, Group Shout]
(Hey! Ready? Go!)

[Verse 1 - Bright Female Vocal, Bouncy Bass]
Four short, singable lines
...

[Pre-Chorus - Rising Strings, Build]

[Chorus - Full Band, Soaring Vocal, Harmonies]

[Interlude - Sitar Riff over Fast Drums]

[Bridge - Soft Piano, Breathy Vocal]

[Final Chorus - Key Change Up, Maximum Energy]

[Outro - Fade]
```

- Section tags in square brackets can carry arrangement and vocal directions after a dash or colon. The model follows them as loose cues.
- Parentheses mark backing vocals and call-and-response.
- An instrumental section is a tag with no lines under it.
- Keep lines short and rhythmic, and repeat the chorus word for word. A hook works better than clever wordplay.
- Match the genre's conventions. For an anime OP, for example: a shouted intro, a pre-chorus build, a key change before the last chorus, and a few Japanese interjections such as "kira kira" or "ganbatte".
- When the song is about real people or cultures, use specific, warm details (places, food, holidays, sayings) instead of stereotypes.
- Put vocal type, genre, tempo and instruments in the description too, not only in the tags.

## Scores, MIDI and covers

- A song only has a score if it was made with `--abc`. `acemusic show <id> --score` prints it, and `acemusic score <id> -o x.abc|x.musicxml|x.mid` exports it.
- MIDI export needs `abc2midi` (Arch package `abcmidi`), which isn't installed yet. Without it, `.mid` export fails. Offer to install it.
- **Covers need SheetSage2 too.** `acemusic run "$P" --cover <audio file or library song>` transcribes the source first, so without SheetSage2 it fails straight away (nothing queued). To make something "like" an existing track without it, measure the track instead (tempo from onset autocorrelation, key from chroma, energy per frequency band, onsets per second) and write those into the description and plan file.
- A song made without `--abc` gets a score only through SheetSage2 transcription, which isn't installed. Installing it needs gated Hugging Face access to `m-a-p/SheetSage2` and `m-a-p/MERT-v2-FullSong`, and the weights are licensed for non-commercial use only (CC BY-NC 4.0). Set it up with `acemusic setup --sheetsage2`. Explain this before installing.

## Library commands

| Command | Does |
|---|---|
| `acemusic list [--limit 0]` | Song library |
| `acemusic show <id> [--lyrics\|--caption\|--score]` | Details, the plan the model used |
| `acemusic edit <id> --title "..."` | Rename (also `--lyrics-file`) |
| `acemusic export <id> -o x.mp3` | Re-export audio |
| `acemusic retake <id> --at 60 [--seed N] -o x.mp3` | Keep the first 60 s and regenerate the rest |
| `acemusic stop [<id>]` / `pause` / `resume` | Control a generation |
| `acemusic ps` | Service and queue status (doesn't start models) |
| `acemusic service stop` | Unload the models and free the GPU |
| `acemusic hardware` | GPU and chosen backend config |
| `acemusic profile` | Benchmark four fixed songs |

`<id>` can be a unique prefix (for example `0ede`) or the exact title.

## Reporting back

After a run, give the file path, the length, and the plan's BPM and key. Say whether the service is still loaded (holding about 14.5 GiB) or stopped. Compare the plan's caption with what the user asked for, and say plainly if it dropped or changed something they wanted (an instrument, the tempo, "no vocals"). Offer a re-run with `--plan-caption` or a plan file. You can't hear the audio, so don't claim how it sounds.

For performance questions, read the song's `events.jsonl`: `status: complete` has the total `elapsed`, and `samples / 48000` gives the song length. Each `dit` and `decoder` event has its per-window `seconds`, and `stage_end` has the language model's token counts.
