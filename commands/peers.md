---
description: Inspect peer routing or call an explicitly selected CLI peer.
argument-hint: [policy | route | ask | acp | handoff | whoami]
---

Use `PYTHONPATH=<plugin-root>/python python3 -m fusion_swarm.peers --help`. Inspect `policy` and `route` before dispatching. The `handoff` command persists delivery and the result on the board.

The Codex seat runs the real Codex CLI (`codex exec --json`) by default, on any host. Set `FUSION_ALLOW_CODEX_EXEC=0` or `FUSION_CODEX_TRANSPORT=andrewcode` to route it through AndrewCode (one-shot or ACP v1) instead. Codex hosts reach Claude via `claude -p --output-format json`.

AndrewCode has no sandbox. Use Fusion worktree or tool restrictions appropriate to the authorized task and explicit board path reservations.
