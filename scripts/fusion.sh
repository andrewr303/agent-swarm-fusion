#!/usr/bin/env bash
# fusion/scripts/fusion.sh — the Fusion command surface (bash side).
#
# The Conductor (Codex) does all reasoning/judging/synthesis. This
# script owns the I/O-bound, deterministic plumbing: detect providers, dispatch
# one panelist, fan out a whole panel concurrently, advise a mode, and read/write
# the learning ledger. Nothing here decides the answer — it only moves bytes and
# keeps books, so the orchestration model stays in control.
#
# Verbs:
#   fusion.sh detect [--json]                provider availability (tri-state)
#   fusion.sh route "<task>"                 advisory mode + ledger evidence
#   fusion.sh dispatch <prov> <pf> <of> [m] [e] [ws]  run one panelist adapter
#       [ws] = a repo dir a MetaLoop worker should snapshot for READ context;
#              omit it (or set empty) for blind panel modes.
#   fusion.sh panel <pf> <out_dir> [csv]     fan out a panel concurrently, report status
#   fusion.sh huddle <pf> <out_dir> [csv]    panel advises on APPROACH before a mode is chosen
#   fusion.sh ledger <args...>               passthrough to ledger.sh
#   fusion.sh board <args...>                passthrough to board.sh (Hive Board CLI)
#   fusion.sh hive <args...>                 passthrough to hive.sh (nested hive runner)
#   fusion.sh team|sidekick|genius-boss|idiot-boss|forms <args...>  native coding plans
#   fusion.sh providers                      list known panelists + defaults
#   fusion.sh version | help
set -uo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROV_DIR="$DIR/providers"
LEDGER="$DIR/ledger.sh"
ROUTE="$DIR/route.sh"
DETECT="$PROV_DIR/detect.sh"
BOARD="$DIR/board.sh"
HIVE="$DIR/hive.sh"
FUSION_VERSION="3.3.0+swarm"

# Host-recursion guard: never subprocess the CLI we are running *inside*.
# Codex is the default. Other hosts set FUSION_HOST explicitly; never launch
# the selected host recursively or infer a host from an installation path.
FUSION_HOST="${FUSION_HOST:-codex}"
export FUSION_HOST

adapter_for() {
  case "$1" in
    codex)    echo "$PROV_DIR/codex.sh";;
    copilot)  echo "$PROV_DIR/copilot.sh";;
    opencode) echo "$PROV_DIR/opencode.sh";;
    grok)     echo "$PROV_DIR/grok.sh";;
    kimi)     echo "$PROV_DIR/kimi.sh";;
    andrewcode) echo "$PROV_DIR/andrewcode.sh";;
    # MetaLoop (fusion:metaloop) participants:
    agy)      echo "$PROV_DIR/agy.sh";;
    fable)    echo "$PROV_DIR/fable.sh";;
    *) return 1;;
  esac
}

live_providers() {
  bash "$DETECT" --json 2>/dev/null \
    | { command -v jq >/dev/null 2>&1 \
        && jq -r --arg host "$FUSION_HOST" '.providers | to_entries[] | select(.key!="claude" and .key!=$host and .value=="available") | .key' \
        || tr ',' '\n' | grep -oE '"(codex|copilot|opencode|grok|kimi|andrewcode)":"available"' | sed -E 's/"([a-z]+)":.*/\1/'; } \
    | tr -d '\r'   # jq on Windows appends CR; strip it or downstream provider matching breaks
}

cmd_dispatch() {
  local prov="${1:?usage: dispatch <provider> <prompt_file> <out_file> [model] [effort] [workspace]}"
  local pf="${2:?missing prompt_file}"; local of="${3:?missing out_file}"
  local model="${4:-}"; local effort="${5:-}"; local workspace="${6:-}"
  if [ "$prov" = "$FUSION_HOST" ]; then
    echo "[fusion] '$prov' is the host runtime — fold its view in-context, not as a subprocess." >&2
    return 3
  fi
  local adapter; adapter="$(adapter_for "$prov")" || { echo "[fusion] unknown provider '$prov'" >&2; return 2; }
  export FUSION_MODEL_ROLE="${7:-${FUSION_MODEL_ROLE:-worker}}"
  export FUSION_INVOKED_MODE="${8:-${FUSION_INVOKED_MODE:-}}"
  # A MetaLoop worker gets a repo to snapshot for READ context (proposal mode).
  # Pass it both positionally and via env so adapters can resolve either.
  [ -n "$workspace" ] && export FUSION_WORKER_REPO="$workspace"
  if [ "$prov" = "codex" ]; then
    # codex.sh has an extra positional (sandbox) before workspace: (pf, of,
    # model, effort, sandbox, workspace). Leave sandbox empty so the adapter
    # falls back to FUSION_CODEX_SANDBOX/default, and pass workspace at $6 —
    # otherwise workspace lands in the sandbox slot and corrupts --sandbox.
    bash "$adapter" "$pf" "$of" "$model" "$effort" "" "$workspace"
  else
    bash "$adapter" "$pf" "$of" "$model" "$effort" "$workspace"
  fi
}

panel_board() {
  local py="${FUSION_PYTHON:-}"
  if [ -z "$py" ]; then
    py="$(command -v python3 || command -v python || command -v py)" || return 0
  fi
  PYTHONPATH="$DIR/../python${PYTHONPATH:+:$PYTHONPATH}" PYTHONUTF8=1 \
    "$py" -m fusion_swarm.panel_board "$@"
}

# Fan out a panel concurrently. Each panelist writes to <out_dir>/<prov>.out.
# Prints a status line per provider and a manifest. Embodies absent≠agreement:
# a provider that fails/times out is reported absent, never silently merged.
cmd_panel() {
  local pf="${1:?usage: panel <prompt_file> <out_dir> [csv_providers]}"
  local out_dir="${2:?missing out_dir}"
  local csv="${3:-}"
  local mode="${4:-panel}"
  mkdir -p "$out_dir"

  local providers
  if [ -n "$csv" ]; then
    providers="$(printf '%s' "$csv" | tr ',\r' '  ')"
  else
    providers="$(live_providers | tr '\n' ' ')"
  fi

  local manifest="$out_dir/manifest.txt"; : > "$manifest"
  local pids=()
  local prov
  local board_dir=""
  local board_providers=()
  if [ -n "${FUSION_SWARMBOARD_COMMAND:-}${FUSION_SWARMBOARD_ROOT:-}" ] || command -v swarmboard >/dev/null 2>&1; then
    for prov in $providers; do
      [ "$prov" = "$FUSION_HOST" ] && continue
      adapter_for "$prov" >/dev/null 2>&1 && board_providers+=("$prov")
    done
    if [ "${#board_providers[@]}" -gt 0 ]; then
      board_dir="$(mktemp -d "${TMPDIR:-/tmp}/fusion-panel.XXXXXX")" || board_dir=""
      if [ -n "$board_dir" ]; then
        panel_board prepare "$mode" "$pf" "$board_dir" "${board_providers[@]}" || true
      fi
    fi
  fi
  for prov in $providers; do
    [ "$prov" = "$FUSION_HOST" ] && { echo "$prov:host-native" >> "$manifest"; continue; }
    adapter_for "$prov" >/dev/null 2>&1 || { echo "$prov:unknown" >> "$manifest"; continue; }
    local of="$out_dir/$prov.out"
    local sf="$out_dir/$prov.status"
    local worker_pf="$pf"
    [ -n "$board_dir" ] && [ -f "$board_dir/$prov.prompt" ] && worker_pf="$board_dir/$prov.prompt"
    date +%s > "$out_dir/$prov.start"
    ( bash "$(adapter_for "$prov")" "$worker_pf" "$of" >/dev/null 2>"$out_dir/$prov.log"; echo $? > "$sf" ) &
    pids+=("$!")
  done

  # await all (Bash 3.2 set -u safe expansion)
  local pid
  for pid in ${pids[@]+"${pids[@]}"}; do wait "$pid" 2>/dev/null || true; done

  # report
  for prov in $providers; do
    [ "$prov" = "$FUSION_HOST" ] && continue
    adapter_for "$prov" >/dev/null 2>&1 || continue
    local sf="$out_dir/$prov.status"
    local stf="$out_dir/$prov.start"
    local rc=1; [ -f "$sf" ] && rc="$(cat "$sf" 2>/dev/null || echo 1)"
    local now; now=$(date +%s)
    local start_ts="$now"; [ -f "$stf" ] && start_ts="$(cat "$stf" 2>/dev/null || echo "$now")"
    local ms=$(( now - start_ts ))
    local status="returned"
    case "$rc" in
      0) status="returned";;
      124) status="timeout";;
      127) status="absent";;
      *) status="error";;
    esac
    [ -s "$out_dir/$prov.out" ] || { [ "$status" = "returned" ] && status="error"; }
    echo "$prov:$status sec=$ms"
    echo "$prov:$status:$ms" >> "$manifest"
  done
  if [ -n "$board_dir" ]; then
    panel_board settle "$board_dir" "$out_dir" || true
    rm -f "$board_dir"/*.prompt "$board_dir/state.json"
    rmdir "$board_dir" 2>/dev/null || true
  fi
}

# Scoping huddle: the panel collectively advises on APPROACH before any mode is
# chosen. This is how "the models analyze the task together and determine the
# best way to move forward" — the conductor reads their framings, then decides.
cmd_huddle() {
  local task_file="${1:?usage: huddle <task_file> <out_dir> [csv]}"
  local out_dir="${2:?missing out_dir}"; local csv="${3:-}"
  mkdir -p "$out_dir"
  local mp="$out_dir/huddle-prompt.txt"
  { echo "We are a panel of AI models about to collaborate on the task below. Advise on APPROACH only — do NOT solve it yet."
    echo ""; echo "TASK:"; cat "$task_file"; echo ""
    echo "In under 120 words: (1) how would you frame or decompose this; (2) which collaboration style fits best — independent panel, structured debate, multi-round council, parallel division of labor (swarm), or whether a single model already suffices; (3) the biggest risk or blind spot to watch. Be concrete."
  } > "$mp"
  echo "[fusion] huddle: panel advising on approach (not solving yet) → $out_dir" >&2
  cmd_panel "$mp" "$out_dir" "$csv" huddle
}

case "${1:-help}" in
  detect)    shift; bash "$DETECT" "$@";;
  route)     shift; bash "$ROUTE" "$@";;
  dispatch)  shift; cmd_dispatch "$@";;
  panel)     shift; cmd_panel "$@";;
  huddle)    shift; cmd_huddle "$@";;
  ledger)    shift; bash "$LEDGER" "$@";;
  providers)
    # Resolve from the SAME layer dispatch reads (config/defaults.env), so this
    # listing can never drift from what a panel would actually run. Hardcoding
    # the models here is how the old output ended up advertising glm-5.2 long
    # after the default had moved.
    . "$DIR/../config/defaults.env" 2>/dev/null || true
    echo "Fusion default panel (orchestrator = in-context host: \$FUSION_HOST=$FUSION_HOST):"
    printf '  %-11s %-32s %-16s %s\n' \
      "codex"    "${FUSION_CODEX_MODEL:-auto (role + provider catalog)}"        "effort ${FUSION_CODEX_EFFORT:-xhigh}"        "(OpenAI — dispatchable unless FUSION_HOST=codex)" \
      "kimi"     "${FUSION_KIMI_MODEL:-auto (role + provider catalog)}"       ""                                            "(Moonshot)" \
      "opencode" "${FUSION_OPENCODE_MODEL:-auto (role + provider catalog)}"                "variant ${FUSION_OPENCODE_VARIANT:-xhigh}"   "(OpenCode)" \
      "grok"     "${FUSION_GROK_MODEL:-auto (role + provider catalog)}"            "web-search on"                               "(xAI)" \
      "copilot"  "${FUSION_COPILOT_MODEL:-auto (role + provider catalog)}"                 ""                                            "(GitHub Copilot)" \
      "andrewcode" "${FUSION_ANDREWCODE_MODEL:-auto (role + provider catalog)}" "effort ${FUSION_ANDREWCODE_EFFORT:-xhigh}" "(AndrewCode — nested hive workers)"
    echo ""
    echo "MetaLoop participants (fusion:metaloop):"
    printf '  %-9s %-32s %-16s %s\n' \
      "fable"    "${FUSION_FABLE_MODEL:-auto (role + provider catalog)}"              "CEO / advisor"  "(Anthropic; frames every run first — never a worker/vote)" \
      "codex"    "${FUSION_CODEX_MODEL:-auto (role + provider catalog)}"        "CHIEF OPERATOR" "(dispatched: plan, adjudicate, integration review)" \
      "agy x2"   "${FUSION_AGY_MODEL:-auto (role + provider catalog)}" "fast tier"     "(Antigravity CLI; two sessions = one gemini family)"
    echo "  opencode/grok serve as MetaLoop EXPERT-tier workers. copilot is NOT a MetaLoop worker."
    echo "  Nested hive workers are always andrewcode processes (FUSION_ANDREWCODE_AUTO=1 → --auto -y)."
    ;;
  board)     shift; exec bash "$BOARD" "$@";;
  hive)      shift; exec bash "$HIVE" "$@";;
  team|sidekick|genius-boss|idiot-boss|forms|race|speculate|tournament|harden|evolve|island-evolve|ledger-moe|tui)
    exec bash "$DIR/swarm.sh" "$@";;
  version)   echo "fusion $FUSION_VERSION";;
  help|*)
    sed -n '2,22p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
    ;;
esac
