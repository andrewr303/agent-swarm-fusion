---
name: ballot
description: "Blind Ballot — panelists propose blind, proposals are anonymized, each votes for 2 (barred from voting for its own), votes cite reasons, and ties break on the verification gate. Group-think-proof decision-making."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion ballot command](../../commands/ballot.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
