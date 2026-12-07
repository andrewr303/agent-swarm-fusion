---
name: vboard
description: "Use a Vercel Board-compatible local board from the CLI or MCP."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion vboard command](../../commands/vboard.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
