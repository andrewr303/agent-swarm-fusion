# Fusion Codex Plugin

Fusion 3.1 adds [native coding teams and Sidekick](docs/CODING_TEAMS.md), including
genius-boss and idiot-boss leadership. The selected Codex model owns interpretation,
integration and final review. Use explicit live native worker models; planning
and preparation do not dispatch them. See `fusion-sidekick` and `fusion-team`.

The bundled [coordination MCP](docs/COORDINATION.md#the-fusion-coordination-mcp-server) is declared through native
`mcp.json`, plus `.codex-plugin/plugin.json` → `.mcp.json` for legacy loaders.
Its tools require the prepared absolute
`board_path`; no board is created at startup. It needs Python on PATH. Runtime
registration/loading must be checked in a fresh client after installation;
offline protocol tests do not establish that it is loaded here.

Do not invoke Claude/Fable without an explicit request. Authorized legacy Fable
adapter calls require `FUSION_ALLOW_CLAUDE=1`. Native modes have no default paid
CLI roster and never replace an unavailable selected model.

This is the Codex conversion of Fusion. It keeps the full backend from the
source bundle:

- `skills/` Codex skill entrypoints
- `scripts/` bash provider adapters, routing, ledger, UltraCode bridge
- `python/fusion_swarm/` stdlib swarm engine
- `config/`, `memory/`, `tests/`, `mcps/`, `commands/`, and bundled `ultracode/`

## Install

From this checkout on Windows:

```powershell
.\install-codex.ps1
# All hosts: .\install-all.ps1
```

The installer prepares a slim package at `%LOCALAPPDATA%\Fusion\plugin`,
configures the coordination MCP, installs missing prerequisites and registers
`fusion@fusion-hive` through Codex's native local marketplace commands. It checks
the enabled version and critical files in the installed cache. Use
`-SkipDependencies -SkipJq` when all required tools are already available.
Start a new Codex chat for skill discovery and check MCP loading there.

The portable source `mcp.json` uses a PATH command. Installed copies prepend the
selected Python directory to the server's PATH; legacy `.mcp.json` pins the
absolute interpreter and server. These generated paths do not change source
manifests or select any model.

AndrewCode uses its own manifest and registry; `install-andrewcode.ps1` handles
that integration. See [INSTALL.md](INSTALL.md) and [KIMI.md](KIMI.md).

## Runtime Model

Codex keeps the model and effort selected in the host session and serves as
conductor, judge, and synthesizer. For automatically selected external seats,
Fusion uses the local provider's model inventory and the formation's role.
Orchestration and integration favor premium models, normal workers favor
capable mid-tier models, and basic gathering can use an economy tier. Explicit
model and effort selections take precedence. See [Model routing](docs/CONFIGURATION.md#model-routing).

External panelists are invoked through local CLIs when available:

- `copilot`
- `opencode`
- `grok`
- `codex` (the real Codex CLI via `codex exec`) when `FUSION_HOST` is not `codex`;
  `FUSION_CODEX_TRANSPORT=andrewcode` uses the legacy AndrewCode seat instead

By default `FUSION_HOST=codex`. To explicitly include the codex seat
from an external shell:

```bash
FUSION_HOST=none bash "$FUSION_PLUGIN_ROOT/scripts/fusion.sh" panel ...
```

## MetaLoop runtime contract (`fusion:metaloop`)

The authorized Fable advisor frames the outcome, decomposition, and risks.
The Codex operator keeps critical work and integrates the results. Worker
and gathering roles use the current eligible models in their configured
providers. Two sessions from the same model family count as correlated evidence.

- Contracts are enforced in `python/fusion_swarm/contracts.py` (`TaskSpec`,
  `WorkerResult`, `AdvisorMemo`, `GateResult`); routing in `policy.py`; run state /
  waves / escalation in `metaloop.py`; workspace safety in `workspaces.py`.
- Advisor + fast-worker adapters: `scripts/providers/fable.sh` (read-only
  `claude -p`) and `scripts/providers/agy.sh` (capability-detecting Antigravity).
- The engine scaffold (config + live roster with tiers + correlation groups, and,
  with `--plan-file`, routing + dependency waves + advisor preflight):

  ```bash
  bash "$FUSION_PLUGIN_ROOT/scripts/swarm.sh" metaloop "<goal>" [--plan-file plan.json] [--json]
  ```

- Invariants: real dispatch only; absent ≠ agreement; the two `agy` fast sessions
  are ONE Gemini family (not two votes); deterministic gates outrank model opinion
  (even the CEO's); real-repo proposal mode lets workers read a disposable repo
  snapshot but keeps them out of the user checkout; budgets are hard;
  destructive/production/paid-large actions pause for a human. Full spec:
  `docs/METALOOP.md`.

## Using In Codex

Type `$fusion:` in the Codex composer to open the skill picker. Select a
formation with Enter, then add your task and any options. For example:

```text
$fusion:heavy Compare the designs and verify the tradeoffs --loops 1
$fusion:mapreduce Review the evidence from each shard
$fusion:team Design a coding team for the migration
```

The [mode catalog](docs/MODES.md) lists the same names with Claude Code's
`/fusion:` prefix. The generated `skills/codex-*/` entries use the matching
instructions and options from `commands/`. `$fusion:fusion` opens the shared
Fusion router. After editing the command catalog, regenerate the Codex entries
with `python3 scripts/sync_codex_skills.py`.

## Verify

Offline checks:

```bash
bash tests/validate.sh
python -m py_compile python/fusion_swarm/*.py
```

Live smoke checks cost CLI calls:

```bash
bash tests/smoke-providers.sh
```

