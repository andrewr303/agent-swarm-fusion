---
name: discuss
description: "Group-chat brainstorm — the panel holds a multi-round shared-thread discussion where ideas compound, then Claude synthesizes. Use when collaboration should build on itself (not blind parallel)."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion discuss command](../../commands/discuss.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
