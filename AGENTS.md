# Working on the Fusion plugin

Fusion lets a host agent (Claude Code, Codex CLI or AndrewCode) run other model CLIs as panelists, judge their answers and write the result. These notes are for changing the plugin. The installer's file list leaves them out of the installed copy.

- The skill prose is the program. Bash and Python move bytes, validate and keep the books, so an edit under `skills/` or `commands/` is a behavior change.
- `CODEX.md`, `KIMI.md`, `SYSTEM.md` and `ultracode/AGENTS.md` are written for plugin users, not for work on this repo. One exception: the "Local transport constraints" at the top of `ultracode/AGENTS.md` also apply when you edit `ultracode/`, which is vendored.
- The repo is `agent-swarm-fusion`, but the plugin id, `/fusion:*` commands, `fusion_swarm` package, MCP servers and `FUSION_*` variables keep the `fusion` name. Do not rename them.

## Skills

At the start of every task, and again when the task changes, load each skill whose trigger matches before you act. Repo skills are in `.claude/skills/<name>/SKILL.md`, with the same copies in `.agents/skills/`. The root `skills/` folder is the plugin itself, not these.

| When | Skill |
| --- | --- |
| Any coding task: writing, fixing, refactoring or reviewing code, or choosing a dependency | `ponytail` |
| Reviewing a diff, branch, commit or PR | `ponytail-review` |
| Auditing the repo or a folder, or asked what can be deleted | `ponytail-audit` |
| Listing deferred `shortcut:` comments | `ponytail-debt` |
| Asked what ponytail saves, or how to use it | `ponytail-gain`, `ponytail-help` |

Run `ponytail-task-to-pr` only when the user calls it by name, because it pushes and posts on GitHub.

For other work, check the skills your tool lists and the rest of these folders, and load the ones that fit. This file and the user's request override any skill, including on reply format, checks, review rounds and PR comments.

## Checks

There is no CI, so run these yourself. All of them are offline.

```bash
bash tests/validate.sh                                   # main check, under a minute
PYTHONPATH=python python3 -m unittest tests.test_graph   # one module
PYTHONPATH=python python3 -m unittest discover -s tests  # everything, about 5 minutes
bash scripts/ultracode.sh test                           # after touching ultracode/ or its bridge
```

- `validate.sh` also greps the skill files for required strings, because ordinary tests miss a prompt regression. Other tests pin docs. If a pinned string is stale, fix the text and the test together.
- Of the `scripts/ultracode.sh` verbs, only `test` and `doctor` are safe checks. `launch` starts a proxy, and `install` runs UltraCode's own installer on this machine.
- `validate.sh` runs only some of the unit modules. Run the full suite after engine changes. A few tests fail without a local AndrewCode checkout; see "Known environment-dependent failures" in `CONTRIBUTING.md`.

## Rules

- Do not run a real provider CLI to check a change. Offline, use `--dry-run`, the fake CLIs in `tests/fixtures/fake_cli/`, or a fake AndrewCode entry through `FUSION_ANDREWCODE_ENTRY`, as `tests/test_andrewcode_transport.py` does.
- The one live check is `tests/smoke-providers.sh`. It sends a paid prompt to every provider, so run it only after the model, effort and security controls have been verified.
- Never call the standalone Codex CLI, not even for help or version, and never bypass an adapter that fails closed. The `codex` seat (`scripts/providers/codex.sh`) goes through AndrewCode with tools disabled (`--disable-tools --ephemeral`). The gated `codex exec` route in `python/fusion_swarm/peers/policy.py` is existing product behavior. Test it with a fake CLI only. Restricted dispatch that needs tools or a sandbox stays blocked until equivalent controls are verified.
- Prompts reach a CLI through a UTF-8 `--prompt-file` (always for AndrewCode and Grok), stdin, or one `"$(cat file)"` argument. Never interpolate them into a double-quoted command string, because that allows shell injection. For the argument form, use `fusion_prompt_text` from `scripts/providers/_common.sh`, which moves a long prompt into a file so it does not overflow the command line.
- UltraCode stays session-scoped. Do not edit global `~/.claude` settings, and do not commit `ultracode/config.json` or `ultracode.env`.
- The engine uses only the Python standard library. It ports patterns from the `swarms` package but must not depend on it.

Keep these product rules true in every skill, script and engine change:

- The conductor never simulates a panelist. Dispatch is real, and a panelist with no `.out` file is absent.
- Absent is not agreement. Consensus counts only the panelists that returned.
- The judge stays off the panel by default, so it does not prefer its own answer. The conductor and judge is whichever host model loaded the skill.
- Diversity means different model families. Do not collapse the default panel to one vendor.
- If UltraSwarm model discovery falls back to defaults, say so. Do not claim complete live discovery.

## Platform traps

The plugin runs on Windows with Git Bash and on macOS with bash 3.2.

- On Windows, `subprocess.run(["bash", ...])` starts WSL bash, which cannot see the Windows CLIs, so every dispatch comes back as 127 (absent). Use `BASH` and `_fs()` from `python/fusion_swarm/adapter.py`.
- In shell scripts, use `fusion_timeout`, `fusion_winpath` and `${arr[@]+"${arr[@]}"}`. The reasons are under "Rules that must not regress" in `CONTRIBUTING.md`.

## Read before you change

`CONTRIBUTING.md` has the detail, and `docs/ARCHITECTURE.md` maps the modules. Read the matching `CONTRIBUTING.md` section first:

- A mode, runtime form, provider adapter or skill: "Add a ...". A mode, form or adapter must be registered in several files.
- An adapter's flags: "Add a provider adapter", plus the adapter's header comment, which records the last verified invocation. Re-verify it when the CLI updates.
- The run ledger schema: update `skills/fusion-orchestrate/references/learning.md` and its record example too.
- `graph.py` or `kgraph.py`: "Change the graph engine". Do not turn the scheduler back into waves.
- `scripts/ureview.sh` or the ultimate-review skill: "Change Ultimate Review".
- Anything under `docs/`: "Docs that tests pin". It also lists the historical records that must not be updated.
- Before opening a PR: "Pull request checklist".
