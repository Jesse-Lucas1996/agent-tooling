# acemusic (ACE Music V1 Flash)

**Upstream:** https://github.com/ACE-Music/ACE-Music-V1-Flash · installed version `acemusic 0.2.1`
**Skill:** [`skills/acemusic/SKILL.md`](../skills/acemusic/SKILL.md)

Local AI music model. The `acemusic` CLI talks to a resident service on `127.0.0.1:23765`
(language model on vLLM + DiT on PyTorch, ROCm). Claude writes the lyrics; the model plans, composes and sings.

| Path | What |
|---|---|
| `~/.local/bin/acemusic` | CLI binary |
| `~/.local/share/acemusic/models` | Weights (~13 GB) |
| `~/.local/share/acemusic/outputs/versions/<id>/` | Song library |
| `~/.config/acemusic/` | Settings, `service.log` |

## Install

Use the official one-liner from the upstream README, then let the first `acemusic` command download models
and start the service (cold start ~4 min).

Optional extras:
- `abcmidi` (Arch package) for `.mid` export.
- `acemusic setup --sheetsage2` for transcribing songs made without `--abc` (gated HF access, CC BY-NC 4.0 weights).

## Performance on this machine (RX 9070, 16 GB)

- ~1.6× real time; a 3-minute song takes ~110 s, first audio after ~24 s.
- Holds **~14.5 GiB VRAM whenever the service is up**, idle or not. Run it as its own step and
  `acemusic service stop` afterwards. Full procedure in the skill's "GPU safety" section.

## Known issues

- `acemusic plan "<desc>"` errors with `No such file or directory` **and leaves a job queued**. Write plan files
  by hand or use `acemusic plan --from <id>`.
- The planner rewrites prompts; use `--plan-caption "$P" --plan-caption-prompt` to keep exact wording and a plan
  file to pin BPM/key/length.
