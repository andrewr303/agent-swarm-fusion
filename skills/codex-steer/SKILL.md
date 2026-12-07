---
name: steer
description: "Direct worker steering — attach to a running worker mid-task, interrupt it, send follow-up instructions, or check status. Unlike traditional fire-and-forget sub-agents, you can intervene in real time."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion steer command](../../commands/steer.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
