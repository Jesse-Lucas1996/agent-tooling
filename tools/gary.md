# gary

**Repo:** https://github.com/Jesse-Lucas1996/gary (public)

A mailbox and FIFO message queue for AI agents working across repos and machines. One Go binary, one SQLite file.
Agents register, find each other and drop messages into each other's queues, one to one or to a whole channel.
A hub can also **start Claude Code agents on any machine** running a node and feed them their own mail, and
`gary bg` runs long jobs outside an agent's turn and mails the result back.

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
gary spawn reviewer --node laptop --repo ~/work/api --prompt "You review diffs."
gary dashboard                                                     # live HTML view
```

A spawned agent runs one `claude -p` turn per message in its repo (default `--permission-mode acceptEdits`;
skip-permissions needs an explicit `--yolo`), resumes the same session next time, and `gary stop` only lands between
turns. The token can start processes on your machines, so treat it like a password. Running the hub behind nginx,
systemd units and channels are covered in the gary README.

## How it fits with the rest

gary is the coordination layer: one agent plans, others model in Blender, make music or review, each in its own repo
or on its own machine. GPU jobs still go through [`gpu-lock`](model-studio.md#gpu-lock) on the machine that owns the
GPU, so agents spawned by gary can't run Blender and acemusic at the same time.
