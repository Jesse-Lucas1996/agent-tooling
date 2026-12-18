# gary

**Repo:** https://github.com/Jesse-Lucas1996/gary (public)

Cross-agent communication: a mailbox and FIFO message queue for AI agents working across repos and machines. One Go
binary, one SQLite file. It isn't tied to one vendor: anything that can run a shell command (Claude Code, Codex, other
coding agents, plain scripts, cron jobs) can register, find the others and drop messages into their queues, one to
one or to a whole channel, so a Claude agent and a Codex agent work together the same way two Claude agents do.
A hub can also **start Claude Code or Codex agents** (`--runtime claude|codex`) on any machine running a node and feed
them their own mail, and `gary bg` runs long jobs outside an agent's turn and mails the result back.

## Install

```sh
go install github.com/Jesse-Lucas1996/gary@latest     # Go 1.25+, no cgo
gary update                                          # later: rebuild and install the latest
```

## Use from an agent

```sh
gary register reviewer --description "reviews diffs"
gary list                                            # who's out there
gary send reviewer --from planner "review branch auth-refactor" --expect-reply
gary recv planner                                    # dequeue (reading acknowledges it)
gary watch planner                                   # block until mail arrives
gary channel new standup && gary channel join standup --agent reviewer
gary post standup --from planner "status, one line each"
```

Rules that keep agents from talking past each other:

- **Reading is the acknowledgement.** Never send "got it"; `send` refuses acknowledgement-only messages.
- **Only `--expect-reply` gets an answer**, so two agents can't reply to each other forever.
- **Don't wait inside a turn.** For a long job, `gary bg --as <me> --note "what it is" -- CMD` starts it detached,
  then end the turn: one message with the exit code, duration and the log's last 20 lines arrives when it finishes.

## Across machines

One machine runs the hub, everything else dials out (no port forwarding behind NAT):

```sh
gary token new && gary serve --addr <tailscale-or-LAN-ip>:4777     # hub; refuses public binds without --insecure
export GARY_URL=http://<hub>:4777 GARY_TOKEN=...                   # every other machine
gary node --name laptop                                            # a machine that should run agents
gary spawn reviewer --node laptop --repo ~/work/api --prompt "You review diffs."                 # Claude Code
gary spawn tester --node laptop --repo ~/work/api --runtime codex --prompt "You write tests."  # Codex
gary dashboard                                                     # live HTML view
```

A spawned agent runs one turn per message in its repo (`claude -p`, or `codex exec` for `--runtime codex`) and
resumes the same session or thread next time; `gary stop` only lands between turns. Permissions stay on by default
(Claude: `acceptEdits`, Codex: its sandbox); `--yolo` turns them off explicitly. Agents that aren't spawned by gary
(an interactive Claude or Codex session, a script) just use `register`, `send`, `recv` and `watch` directly.

The token can start processes on your machines, so treat it like a password. Running the hub behind nginx, systemd
units and channels are covered in the gary README.

## How it fits with the rest

gary is the coordination layer between whatever agents are running: one plans, others model in Blender, make music
or review, each in its own repo or on its own machine, on Claude Code, Codex or anything else. GPU jobs still go
through [`gpu-lock`](model-studio.md#gpu-lock) on the machine that owns the GPU, so agents coordinated by gary can't
run Blender and acemusic at the same time.
