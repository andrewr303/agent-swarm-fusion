---
name: dashboard
description: "Launch the Fusion localhost config dashboard — live provider/model status, an editor for config/defaults.env, and a parsed view of every /fusion:<mode> command's declared roster. Read-only where it can't be safely made otherwise; localhost-only, session-token-gated writes."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion dashboard command](../../commands/dashboard.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
