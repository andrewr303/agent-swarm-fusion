---
name: ladder
description: "Escalation Ladder — cheapest model first; a gate failure (or low confidence) escalates to a stronger, costlier model with the failure log attached. Spend the minimum; only hard cases reach the flagship."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion ladder command](../../commands/ladder.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
