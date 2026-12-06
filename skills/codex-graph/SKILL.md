---
name: graph
description: "Graph engineering — design the structure the work runs through, not the prompt. Task graphs (typed nodes, dataflow scheduling, adversarial verification, deterministic reducers, routers, bounded loops, human gates) and knowledge graphs (ontology → extraction → fusion → GraphRAG memory with typed edges, provenance, and bitemporal facts)."
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion graph command](../../commands/graph.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
