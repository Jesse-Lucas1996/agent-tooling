# herdr

**Repo:** https://github.com/herdrdev/herdr (Apache-2.0) · **Site:** https://herdr.dev

A terminal workspace manager built for coding agents: a persistent tmux-style multiplexer (workspaces → tabs → panes)
that recognises the agent running in each pane (Claude Code, Codex, Gemini, Cursor, opencode, Copilot, pi and ~20
more) and tracks its lifecycle as `idle`, `working`, `blocked` (waiting on an approval or question), `done` or
`unknown`. Everything is scriptable through the `herdr` CLI over a socket API, so one agent can split a pane, start
another agent in it, hand it a prompt, wait for it to finish and read its output.

Two companion binaries ship alongside it:

- **`herdr-app`**: a desktop window over the same terminals, arranged in spaces and tabs (`herdr-app ls`, `do`, `shot`).
- **`herdr-core` (`hc`)**: the process that keeps terminals and agents alive when the window closes
  (`hc run`, `hc ls`, `hc get`).

## Install

```sh
sudo pacman -S herdr          # Omarchy/Arch package (replaces omarchy-herdr); elsewhere see the herdr repo
herdr update                  # or self-update to the latest release
herdr integration install claude   # agent hooks so herdr knows when Claude is working/blocked/done
herdr integration status      # which agent integrations are installed and current
```

Config lives in `~/.config/herdr/config.toml` (`herdr config check` validates it, `herdr server reload-config`
applies it). The config here mirrors Omarchy's tmux setup: tmux session → herdr workspace, window → tab, pane → pane,
prefix `ctrl+space`, new panes follow the current directory.

## Use from an agent

`herdr --skill` prints herdr's own Agent Skill; it's the authority on the CLI. Control commands only work from inside
a herdr-managed pane (`HERDR_ENV=1`), and most return JSON: read IDs from the responses rather than guessing them.

```sh
herdr pane split --current --direction right --cwd "$PWD" --no-focus   # sibling pane, keep focus here
herdr agent start reviewer --kind codex --pane w1:p2                   # start an agent in it
herdr agent prompt reviewer "review the diff on this branch" --wait    # submit, wait for idle/done/blocked
herdr agent read reviewer                                              # read what it said
herdr agent list                                                       # every agent and its state
herdr pane run w1:p3 npm test                                          # plain commands go in panes, not agents
```

- IDs look like `w1` (workspace), `w1:t1` (tab), `w1:p1` (pane); closed ones are never reused.
- `blocked` means herdr saw an approval or question UI; `unknown` doesn't mean finished.
- `herdr --machine <label> ...` runs the same commands against a saved SSH machine's session.
- `herdr worktree create` opens a git worktree as its own workspace, for agents that shouldn't share a checkout.

## How it fits with the rest

herdr is where agents *run and are watched* on one screen: panes side by side, state badges, waiting on each other's
turns. [gary](gary.md) is how agents *talk* across repos and machines without sharing a terminal. They combine: a
Claude Code planner in one herdr pane, a Codex reviewer in the next, mail between them through gary. GPU work started
from any pane still goes through [`gpu-lock`](model-studio.md#gpu-lock).
