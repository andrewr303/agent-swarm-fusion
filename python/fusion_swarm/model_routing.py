"""Select a role-appropriate model from the requested harness's inventory."""
from __future__ import annotations

import argparse
import os
import re
import sys
import threading
from dataclasses import dataclass
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fusion_swarm import config_store, discovery


@dataclass(frozen=True)
class ModelChoice:
    model: str
    source: str
    tier: str


QUALITY = {"economy": 0, "worker": 1, "premium": 2}
_LEAD_ROLES = {"architect", "advisor", "captain", "director", "integrator", "judge",
               "lead", "operator", "orchestrator", "reviewer", "synthesizer"}
_BASIC_ROLES = {"collector", "economy", "gatherer", "inventory", "scout"}
_PREMIUM_MODES = {"council", "debate", "refute", "ultimate-review"}
_PREMIUM = re.compile(r"\b(?:astra|opus|fable|argon|pro|max|ultra|flagship)\b", re.I)
_ECONOMY = re.compile(r"\b(?:haiku|hydrogen|lite|mini|nano|fast|flash|spark|luna|instant|small)\b", re.I)
_BALANCED = re.compile(r"\b(?:terra|sonnet|sol|neon|carbon|contributor|standard)\b", re.I)
_NON_CHAT = re.compile(r"\b(?:audio|batch|embedding|embeddings|guard|image|moderation|realtime|sam|transcribe|tts|video|whisper)\b", re.I)
_VERSION = re.compile(r"(?<!\d)(\d{1,2}(?:[.-]\d{1,2}){0,2})(?!\d)")
_guard = threading.Lock()
_provider_locks: dict[str, threading.Lock] = {}


def tier_for(role: str, mode: str = "") -> str:
    normalized = role.strip().lower().replace("_", "-")
    if normalized in _LEAD_ROLES or normalized == "premium":
        return "premium"
    if normalized in _BASIC_ROLES:
        return "economy"
    return "premium" if mode.lower() in _PREMIUM_MODES else "worker"


def _classify(name: str) -> str:
    if _PREMIUM.search(name):
        return "premium"
    if _BALANCED.search(name):
        return "worker"
    if name.lower().startswith("muse-spark-"):
        return "premium"
    if _ECONOMY.search(name):
        return "economy"
    return "worker"


def _version(name: str) -> tuple[int, ...]:
    version = _VERSION.search(name)
    return tuple(int(part) for part in re.split(r"[.-]", version[1])) if version else ()


def choose(models: list[str], tier: str, provider: str = "") -> str:
    """Prefer the role's tier and newest version. Fall up before falling down."""
    target = QUALITY[tier]
    candidates = []
    namespace = os.environ.get("FUSION_OPENCODE_MODEL_NAMESPACE", "").strip()
    allowed_namespaces = (namespace,) if namespace else ("opencode", "opencode-go")
    andrewcode_owner = os.environ.get("FUSION_ANDREWCODE_MODEL_PROVIDER", "meta")
    for model in models:
        name = model.rsplit("/", 1)[-1].replace("_", "-")
        if not name or model.startswith("__") or _NON_CHAT.search(name):
            continue
        # OpenCode advertises public catalogs for many backends. An inventory
        # entry alone does not authorize a new API account or billing lane.
        if provider == "opencode" and model.partition("/")[0] not in allowed_namespaces:
            continue
        if provider == "andrewcode" and model.partition("/")[0] != andrewcode_owner:
            continue
        if provider == "fable" and not re.search(r"\bfable\b", name, re.I):
            continue
        if provider == "agy" and not name.startswith("gemini-"):
            continue
        if provider == "kimi" and not re.search(r"\bkimi\b", name, re.I):
            continue
        quality = QUALITY[_classify(name)]
        distance = target - quality
        variant = 1 if name.endswith("-low" if tier == "economy" else "-high") else 0
        worker_shape = bool(_BALANCED.search(name)) if tier == "worker" else False
        candidates.append(((distance <= 0, -abs(distance), worker_shape, _version(name), variant), model))
    return max(candidates, default=((), ""), key=lambda item: item[0])[1]


def configured_model(provider: str, mode: str = "") -> tuple[str, str]:
    provider_key = provider.upper().replace("-", "_")
    mode_key = mode.upper().replace("-", "_")
    keys = [f"FUSION_{provider_key}_MODEL"]
    if mode:
        keys.insert(0, f"FUSION_{mode_key}_{provider_key}_MODEL")
    for key in keys:
        value = os.environ.get(key, "").strip()
        if value:
            return value, key
        effective = config_store.effective_value(key)
        if str(effective.get("source", "")).startswith("defaults.env") and effective.get("value"):
            return effective["value"].strip(), effective["source"]
    for host in ("CLAUDE", "CODEX"):
        for name in (provider_key.lower(), provider_key):
            key = f"{host}_PLUGIN_OPTION_{name}_{'MODEL' if name.isupper() else 'model'}"
            if value := os.environ.get(key, "").strip():
                return value, key
    return "", ""


def resolve(provider: str, *, role: str = "worker", mode: str = "", model: str = "",
            probe: bool = True) -> ModelChoice:
    tier = tier_for(role, mode)
    value = model.strip()
    value, source = (value, "explicit selection") if value.lower() not in {"", "auto"} else configured_model(provider, mode)
    if value and value.lower() != "auto":
        return ModelChoice(value, source, tier)
    if probe:
        with _guard:
            lock = _provider_locks.setdefault(provider, threading.Lock())
        with lock:
            catalog = discovery.discover(provider)
    else:
        catalog = discovery.cached(provider)
    if not catalog.get("is_curated") and not catalog.get("stale") and catalog.get("dispatchable"):
        candidate = choose(catalog.get("models", []), tier, provider)
        if candidate:
            return ModelChoice(candidate, catalog.get("source") or "provider inventory", tier)
    if catalog.get("missing_binary"):
        return ModelChoice("", "provider executable unavailable", tier)
    if probe and provider == "copilot" and catalog.get("source", "").startswith("discovered via `copilot --help`"):
        return ModelChoice("auto", "Copilot native automatic selection (tier unverified)", tier)
    if probe and provider == "fable" and os.environ.get("FUSION_ALLOW_CLAUDE") == "1":
        return ModelChoice("fable", "authorized Claude Code current Fable alias", tier)
    return ModelChoice("", "no eligible model in the verified provider inventory", tier)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider")
    parser.add_argument("model", nargs="?", default="")
    parser.add_argument("--role", default="worker")
    parser.add_argument("--mode", default="")
    args = parser.parse_args()
    choice = resolve(args.provider, role=args.role, mode=args.mode, model=args.model)
    if not choice.model:
        print(f"[fusion] {args.provider}: {choice.source}; select an exact model explicitly.", file=sys.stderr)
        return 127 if choice.source == "provider executable unavailable" else 1
    print(choice.model)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
