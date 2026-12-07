---
name: learn
description: "Inspect and curate what Fusion has learned — reliability, who-wins-by-task, best mode per task type — and regenerate the lessons the Conductor reads before routing."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion learn command](../../commands/learn.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
