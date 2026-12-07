---
name: bestof
description: "Best-of-N (Self-MoA-Seq) — sample one strong provider N times and fold them into a single best answer via a rolling champion. A hardened solo, or a fusion when only one CLI is live."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion bestof command](../../commands/bestof.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
