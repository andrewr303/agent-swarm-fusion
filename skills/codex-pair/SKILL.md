---
name: pair
description: "Use ledger history to choose who writes and who reviews a cross-provider pair."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion pair command](../../commands/pair.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
