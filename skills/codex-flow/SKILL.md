---
name: flow
description: "Flow DSL — a custom sequential/parallel pipeline over the providers. \"codex -> copilot, opencode -> grok\" means codex, then copilot+opencode in parallel, then grok."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion flow command](../../commands/flow.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
