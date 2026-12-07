---
name: speclock
description: "Spec-Locked Parallel Cells — write a hard contract (types + signatures + test stubs) first, then fan out modules in parallel against it; a build/typecheck gate is the integrator. Makes parallel agents actually scale on a codebase."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion speclock command](../../commands/speclock.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
