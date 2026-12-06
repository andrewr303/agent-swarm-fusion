---
name: hive
description: "Nested Hive — architect (Fable 5.1 / Astra) plus live-CLI captains, each spawning real AndrewCode worker processes that talk on one Hive Board (Slack-channel + forum hybrid, file+SQLite). Nested swarm with cross-talk; the human talks only to the architect/host."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion hive command](../../commands/hive.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
