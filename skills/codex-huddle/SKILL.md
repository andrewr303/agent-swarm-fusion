---
name: huddle
description: "Scoping huddle — the panel analyzes the task together and advises on approach (panel/debate/council/swarm/solo) before Claude commits to a mode. For large, ambiguous, or unfamiliar tasks."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion huddle command](../../commands/huddle.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
