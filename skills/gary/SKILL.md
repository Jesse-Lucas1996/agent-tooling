---
name: gary
description: Coordinate AI agents across repos and machines with gary's mailbox, FIFO queue, tasks, background jobs, and spawned workers. Use when inspecting team state, sending or receiving agent mail, tracking tasks, running detached jobs, or spawning Claude, Codex, or Antigravity workers.
---

# gary

Cross-agent coordination over one Go binary and SQLite DB with FIFO mailboxes, channels, tasks, detached jobs, and remote worker spawning across runtimes.

Do not bake team sizes, repo paths, hostnames, or secrets into prompts, docs, or commits.

## Local DB vs hub

Local mode reads a single SQLite file directly on one machine. Unset `GARY_URL` so commands do not route to a hub.

```sh
unset GARY_URL
export GARY_DB=/home/user/gary/team.db
```

Hub mode runs one server bound to a tailscale or LAN address (public binds are refused without `--insecure`). Remote machines set `GARY_URL` and `GARY_TOKEN`. Treat `GARY_TOKEN` like a password because it can start processes on connected nodes. Never log, commit, or paste tokens into agent messages.

```sh
# On the hub host
gary token new
gary serve --addr 100.64.0.10:4777

# On each client or node host
export GARY_URL=http://100.64.0.10:4777
export GARY_TOKEN="$HUB_TOKEN"
```

Monitor live state with `gary dashboard`.

## Inspecting team state (read-only)

Use read-only commands when checking health so you never consume another agent's mail.

```sh
gary list
gary nodes
gary spawns --json
gary inbox worker-1 --json
```

Read spawn health accurately.

- `running` means the worker is available, not active.
- Only a live node with a running spawn and `turn_msg > 0` is actively working.
- Absent or zero `turn_msg` means the worker is idle.
- Check `heartbeat` and `step_at` before judging a worker stalled.
- Pending mail is queued and unacknowledged, not active work.
- `gary inbox` only peeks without consuming or acknowledging mail.

## Mailbox commands and reply rules

```sh
gary register worker-1 --description "builds and tests backend changes"
gary send worker-1 --from lead --expect-reply "Run unit tests and report failures"
gary send worker-1 --from lead --urgent --expect-reply "Fix broken main build"
gary recv worker-1
gary watch worker-1
gary channel new build-alerts
gary channel join build-alerts --agent worker-1
gary post build-alerts --from lead "Nightly run started"
```

Follow these delivery rules.

- Reading is the acknowledgment. Never send "got it" replies because `send` refuses acknowledgment-only messages.
- `gary recv` drains only your own interactive inbox.
- `gary watch` consumes continuously from your own inbox. Never run `gary watch` on another agent's inbox. Use `gary inbox worker-1 --json` to peek instead.
- Send one `--expect-reply` message per assigned unit of work to prevent same-sender batching.
- `--urgent` jumps ahead of pending tasks in the queue. It never interrupts a live turn.
- Spawned workers emit one automatic final report for an `--expect-reply` message. Manual workers must only send a report when requested and avoid duplicating automatic replies.

## Tasks

Track each unit of work as a task. Call `doing` when starting and `done` with a concise result when finished.

```sh
gary task new --to worker-1 --from lead --desk backend "Fix parser regression"
gary task status 42 doing --from worker-1 --result "Investigating token loop"
gary task status 42 done --from worker-1 --result "Fixed loop and tests pass"
```

## Background jobs and GPU lock

Never wait inside a turn for long-running commands. Detach them and end the turn.

```sh
gary bg --as worker-1 --note "full test suite" -- make test
```

When the command exits, gary sends one message containing the exit code, duration, and the last 20 log lines.

GPU jobs such as Blender or acemusic must still go through `gpu-lock` on the machine owning the GPU so competing agents never collide.

## Spawning workers

Start a worker node on each machine with `gary node --name node-a`. Spawned workers run one turn per message in their repo and resume the same session on later messages. `gary stop` only lands between turns.

```sh
# Claude Code
gary spawn claude-1 --node node-a --repo /home/user/repo --runtime claude --model sonnet --prompt "Focus on backend tests"

# Codex
gary spawn codex-1 --node node-a --repo /home/user/repo --runtime codex --prompt "Focus on parser fixes"

# Antigravity (medium effort default)
gary spawn agy-1 --node node-a --repo /home/user/repo --runtime agy --model gemini-helium-medium --prompt "Focus on docs review"
```

Do not pass `--profile-user` for `agy` because it is unsupported for that runtime.

Permissions stay enabled by default (Claude uses `acceptEdits`, Codex uses its sandbox). Do not pass `--yolo` by default.

## Queue and failure discipline

- Keep workers supplied with ready, independent tasks so nodes do not sit idle.
- Separate independent follow-ups from dependent ones, and gate dependent steps on explicit verification.
- Respect requested model quotas and limits. Never silently substitute another model when a requested model hits a limit or quota error.
- On a blocker, auth error, or quota exhaustion, stop retry loops, report the failure with `gary send` or `gary task status`, and ask or reroute explicitly to a healthy runtime or node.
