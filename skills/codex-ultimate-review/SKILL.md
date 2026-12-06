---
name: ultimate-review
description: "Ultimate Review mode — Claude plans in depth, Codex audits the plan before any code exists, Claude adjudicates + pride-gates + locks it, implements, then Codex does a fast final review and Claude applies the tweaks. No user round-trips in between."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion ultimate-review command](../../commands/ultimate-review.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
