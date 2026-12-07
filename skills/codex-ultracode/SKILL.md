---
name: ultracode
description: "Launch or validate the bundled UltraCode-Shim as a Fusion mode, giving Claude Code UltraCode routing over any configured backend."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion ultracode command](../../commands/ultracode.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
