---
name: context
description: "Manage the agency context — shared state across tools and agents within a Fusion session. View, set, or clear context entries."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion context command](../../commands/context.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
