---
name: memory
description: "Manage persistent agent memory — store, recall, and forget knowledge that persists across sessions. Agents can leave breadcrumbs that future agents (or the same agent in a later session) can retrieve."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion memory command](../../commands/memory.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
