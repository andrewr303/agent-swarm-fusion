---
name: breaker
description: "Builder vs Breaker — a builder writes a solution, an adversary writes RUNNABLE failing tests / edge cases / security probes, the test runner judges, and the builder fixes; loop until the breaker can't break it. Robust code, not \"looked fine\"."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion breaker command](../../commands/breaker.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
