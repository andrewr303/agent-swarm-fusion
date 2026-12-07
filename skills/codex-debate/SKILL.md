---
name: debate
description: "Stage an adversarial two-model debate on a contested either/or, then adjudicate the cruxes and decide. For A-vs-B tensions where the disagreement is the signal."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion debate command](../../commands/debate.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
