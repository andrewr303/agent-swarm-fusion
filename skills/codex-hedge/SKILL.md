---
name: hedge
description: "Start a backup when the primary is slow and accept the first verified answer."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion hedge command](../../commands/hedge.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
