#!/usr/bin/env bash
# fusion/scripts/providers/detect.sh — tri-state panelist availability probe.
#
# Emits one line per provider between markers:
#     PROVIDER_CHECK_START
#     <name>:available|missing|degraded
#     PROVIDER_CHECK_END
# `--json` prints a machine-readable object instead.
#
# Philosophy (from fusion-main + octopus): detection is a fast install-time
# presence/capability check. Real auth failures are caught at dispatch and
# trigger the runtime fallback — we do NOT block a panelist here on a slow
# auth round-trip. "degraded" = present but known quota/auth-dead this session
# (recorded by the ledger), surfaced so the roster builder can skip it.
set -uo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

FUSION_STATE_DIR="${FUSION_STATE_DIR:-$HOME/.fusion}"
DEGRADED_FILE="$FUSION_STATE_DIR/degraded-providers"
ALLOWLIST_FILE="${FUSION_ALLOWLIST:-$FUSION_STATE_DIR/panel-allowlist}"

is_degraded() {
  [ -f "$DEGRADED_FILE" ] && grep -qxF "$1" "$DEGRADED_FILE" 2>/dev/null
}
is_allowed() {
  # If an allowlist exists, only listed providers may be used.
  [ -f "$ALLOWLIST_FILE" ] || return 0
  grep -qxF "$1" "$ALLOWLIST_FILE" 2>/dev/null
}

probe() {
  local name="$1" bin="$2"
  if ! is_allowed "$name"; then echo "missing"; return; fi
  # codex is the real Codex CLI unless FUSION_CODEX_TRANSPORT=andrewcode (legacy seat).
  if [ "$name" = "andrewcode" ] || { [ "$name" = "codex" ] && [ "${FUSION_CODEX_TRANSPORT:-cli}" = "andrewcode" ]; }; then
    local entry="${FUSION_ANDREWCODE_ENTRY:-}"
    if [ -z "$entry" ]; then
      if [ -f 'C:/dev/andrew-code/apps/kimi-code/dist/main.mjs' ]; then
        entry='C:/dev/andrew-code/apps/kimi-code/dist/main.mjs'
      elif [ -f "$HOME/dev/andrew-code/apps/kimi-code/dist/main.mjs" ]; then
        entry="$HOME/dev/andrew-code/apps/kimi-code/dist/main.mjs"
      elif [ -f "$DIR/../../../../andrew-code/apps/kimi-code/dist/main.mjs" ]; then
        entry="$DIR/../../../../andrew-code/apps/kimi-code/dist/main.mjs"
      fi
    fi
    if ! command -v node >/dev/null 2>&1 || [ -z "$entry" ] || [ ! -f "$entry" ]; then
      echo "missing"; return
    fi
    # Installed transport, but legacy isolation/non-persistence is unavailable.
    echo "degraded"; return
  fi
  if ! command -v "$bin" >/dev/null 2>&1; then echo "missing"; return; fi
  if is_degraded "$name"; then echo "degraded"; return; fi
  echo "available"
}

# Codex is the default host orchestrator in this plugin. The host is marked as
# host-native so it is never counted as an external subprocess panelist.
FUSION_HOST="${FUSION_HOST:-codex}"
host_or_probe() {
  local name="$1" bin="$2"
  if [ "$name" = "$FUSION_HOST" ]; then echo "host-native"; return; fi
  probe "$name" "$bin"
}

S_CLAUDE="missing"
[ "$FUSION_HOST" = "claude" ] && S_CLAUDE="host-native"
S_CODEX="$(host_or_probe codex codex)"
S_COPILOT="$(host_or_probe copilot copilot)"
S_OPENCODE="$(host_or_probe opencode opencode)"
S_GROK="$(host_or_probe grok grok)"
# MetaLoop participants
S_AGY="$(probe agy agy)"
S_KIMI="$(host_or_probe kimi kimi)"
# Nested hive workers are always andrewcode processes. Keep this at top-level
# providers (not only under metaloop) so live_providers / roster see it.
S_ANDREWCODE="$(host_or_probe andrewcode andrewcode)"
S_FABLE="disabled"
if [ "${FUSION_ALLOW_CLAUDE:-0}" = "1" ]; then S_FABLE="$(probe fable claude)"; fi

if [ "${1:-}" = "--json" ]; then
  avail=0
  for s in "$S_CODEX" "$S_COPILOT" "$S_OPENCODE" "$S_GROK" "$S_ANDREWCODE"; do
    [ "$s" = "available" ] && avail=$((avail+1))
  done
  multi="false"; [ "$avail" -ge 1 ] && multi="true"
  printf '{"providers":{"claude":"%s","codex":"%s","copilot":"%s","opencode":"%s","grok":"%s","kimi":"%s","andrewcode":"%s"},"metaloop":{"agy":"%s","fable":"%s","andrewcode":"%s"},"live_panelists":%d,"multi_model":%s}\n' \
    "$S_CLAUDE" "$S_CODEX" "$S_COPILOT" "$S_OPENCODE" "$S_GROK" "$S_KIMI" "$S_ANDREWCODE" "$S_AGY" "$S_FABLE" "$S_ANDREWCODE" "$avail" "$multi"
  exit 0
fi

echo "PROVIDER_CHECK_START"
echo "claude:$S_CLAUDE"
echo "codex:$S_CODEX"
echo "copilot:$S_COPILOT"
echo "opencode:$S_OPENCODE"
echo "grok:$S_GROK"
echo "kimi:$S_KIMI"
echo "andrewcode:$S_ANDREWCODE"
echo "agy:$S_AGY"
echo "fable:$S_FABLE"
echo "PROVIDER_CHECK_END"
