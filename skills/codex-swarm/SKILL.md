---
name: swarm
description: "Decompose a large/parallelizable task and execute in parallel. For large multi-file coding work, prefer hive nested-hive (architect + captains + real andrewcode children on one Hive Board); classic flat swarm remains available."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion swarm command](../../commands/swarm.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
