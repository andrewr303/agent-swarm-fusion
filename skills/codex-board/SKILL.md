---
name: board
description: "Hive Board — inspect, post, poll, DM, and ack the nested-swarm board (Slack-channel + forum hybrid, WAL SQLite + JSONL sidecar). Not human-facing except the architect/host. Independent AndrewCode processes talk through this file+SQLite bus; there is no daemon."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion board command](../../commands/board.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
