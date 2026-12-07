---
name: designer
description: "Swarm designer — current premium Fable and/or Codex emits a fail-closed SwarmSpec JSON for a nested hive (or any catalog form). User-specified models/providers are hard constraints; everything else is the architect's call, including a custom topology when the catalog does not fit."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion designer command](../../commands/designer.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
