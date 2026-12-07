---
name: refine
description: "Iterative quality gate — a generator panelist answers, an evaluator scores it 0-100 with feedback, and it's revised until it clears a threshold or hits max rounds. A real gate, not \"looks good\"."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion refine command](../../commands/refine.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
