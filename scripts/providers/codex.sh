#!/usr/bin/env bash
# Seat "codex": the real Codex CLI (`codex exec`) by default.
# Usage: codex.sh <prompt_file> <out_file> [model] [effort] [sandbox] [workspace]
# Runs one non-interactive, ephemeral `codex exec` turn from an empty scratch dir,
# with the prompt on stdin and the final message written to <out_file>. With no
# model/effort given (arg, FUSION_CODEX_MODEL/EFFORT), Codex uses ~/.codex/config.toml.
# Sandbox defaults to read-only; workspace-write applies to the scratch dir only;
# danger-full-access is refused. The workspace argument is kept for the positional
# contract and is not mounted: the prompt must be self-contained.
# FUSION_CODEX_TRANSPORT=andrewcode restores the legacy AndrewCode consult seat.
set -uo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "$DIR/_common.sh"
prompt_file="${1:?usage: codex.sh <prompt_file> <out_file> [model] [effort] [sandbox] [workspace]}"
out_file="${2:?missing out_file}"
fusion_export_identity

if [ "${FUSION_CODEX_TRANSPORT:-cli}" = "andrewcode" ]; then
  model="$(fusion_select_model codex "${3:-}")" || exit $?
  effort="${4:-${FUSION_CODEX_EFFORT:-xhigh}}"
  sandbox="${5:-${FUSION_CODEX_SANDBOX:-workspace-write}}"
  echo "mode: andrewcode-isolated-tools-disabled" > "${out_file}.log" 2>/dev/null || true
  "${FUSION_PYTHON:-python}" -B "$(fusion_winpath "$DIR/../../python/fusion_swarm/andrewcode_cli.py")" \
    "$(fusion_winpath "$prompt_file")" "$(fusion_winpath "$out_file")" \
    "$model" "$effort" --sandbox "$sandbox" --isolated
  rc=$?
  [ -s "${out_file}.raw" ] && fusion_json_out andrewcode "${out_file}.raw" "$out_file" "$model" --meta-only
  exit "$rc"
fi

bin="${FUSION_CODEX_BIN:-codex}"
command -v "$bin" >/dev/null 2>&1 || { echo "[fusion] codex CLI not found on PATH ($bin)" >&2; exit 127; }
model="${3:-${FUSION_CODEX_MODEL:-}}"; [ "$model" = "auto" ] && model=""
effort="${4:-${FUSION_CODEX_EFFORT:-}}"; [ "$effort" = "auto" ] && effort=""
sandbox="${5:-${FUSION_CODEX_SANDBOX:-read-only}}"
case "$sandbox" in
  read-only|workspace-write) ;;
  danger-full-access) echo "[fusion] codex: danger-full-access refused for a panel seat" >&2; exit 2 ;;
  *) echo "[fusion] codex: unknown sandbox '$sandbox'" >&2; exit 2 ;;
esac

scratch="$(mktemp -d "${TMPDIR:-/tmp}/fusion-codex.XXXXXX")" || exit 1
trap 'rm -rf "$scratch"' EXIT
last="$scratch/last-message.txt"
help="$("$bin" exec --help 2>&1 || true)"
argv=("$bin" exec --color never -s "$sandbox" -C "$scratch" --output-last-message "$last")
fusion_help_has "$help" --skip-git-repo-check && argv+=(--skip-git-repo-check)
fusion_help_has "$help" --ephemeral && argv+=(--ephemeral)
[ -n "$model" ] && argv+=(-m "$model")
[ -n "$effort" ] && argv+=(-c "model_reasoning_effort=\"$effort\"")
argv+=(-)

echo "mode: codex-exec sandbox=$sandbox model=${model:-config-default} effort=${effort:-config-default}" > "${out_file}.log" 2>/dev/null || true
"${argv[@]}" < "$prompt_file" >> "${out_file}.log" 2>&1
rc=$?
if [ -s "$last" ]; then
  cp "$last" "$out_file"
elif [ "$rc" -eq 0 ]; then
  echo "[fusion] codex exited 0 but wrote no final message" >&2; rc=1
fi
fusion_write_meta "$out_file" "${model:-codex-config-default}"
exit "$rc"
