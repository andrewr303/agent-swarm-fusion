---
name: gate
description: "Verification Gate — run a real check (tests / typecheck / build / lint) and report pass/fail + logs. For code, the test runner is a harder arbiter than any vote. Auto-detects a command if none given."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion gate command](../../commands/gate.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
