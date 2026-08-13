from __future__ import annotations

import copy
import json
import os
import re
import shutil
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
_DATA_DIR_OVERRIDE = os.getenv("CLAWCHAIN_DATA_DIR", "").strip()
DATA_DIR = Path(_DATA_DIR_OVERRIDE or str(BASE_DIR / "data")).resolve()
TEMPLATE_PATH = BASE_DIR / "data" / "config.template.json"

_ENV_VAR_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


DEFAULT_HEARTBEAT_PROMPT = (
    "Read HEARTBEAT.md if it exists (workspace context). Follow it strictly. "
    "Do not infer or repeat old tasks from prior chats. "
    "If nothing needs attention, reply HEARTBEAT_OK."
)
DEFAULT_HEARTBEAT_EVERY = "30m"
DEFAULT_HEARTBEAT_ACK_MAX_CHARS = 300

DEFAULT_CONFIG: dict[str, Any] = {
    "agents": {
        "defaults": {
            "model": None,
            "user_timezone": "Asia/Shanghai",
            "bootstrap_max_chars": 20000,
            "bootstrap_total_max_chars": 80000,
            "recursion_limit": 50,
            "contextTokens": 200000,
            "thinkingDefault": "off",
            "compaction": {
                "enabled": True,
                "threshold": 0.8,
                "reserveTokens": 20000,
                "keepRecentTokens": 8000,
                "maxHistoryShare": 0.5,
                "memoryFlush": True,
                "softThresholdTokens": 4000,
            },
            "contextPruning": {
                "softTrim": True,
                "toolOutputMaxChars": 3000,
                "recentPreserve": 4,
            },
            "subagents": {
                "allow_agents": ["*"],
                "max_spawn_depth": 2,
                "max_children_per_agent": 5,
                "archive_after_minutes": 60,
                "recent_minutes": 30,
                "run_timeout_seconds": 0,
            },
            "heartbeat": {
                "enabled": False,
                "every": DEFAULT_HEARTBEAT_EVERY,
                "ackMaxChars": DEFAULT_HEARTBEAT_ACK_MAX_CHARS,
                "activeHours": {"start": "08:00", "end": "24:00"},
                "target": "webchat",
            },
            "memorySearch": {
                "store": {"vector": {"enabled": False}},
                "query": {
                    "hybrid": {
                        "enabled": False,
                        "vectorWeight": 0.5,
                        "textWeight": 0.5,
                    },
                },
                "provider": "local",
                "model": "text-embedding-3-small",
                "remote": {
                    "baseUrl": "",
                    "apiKey": "",
                },
            },
        },
        "list": [
            {
                "id": "main",
                "name": "Assistant",
                "description": "Default general-purpose assistant",
            }
        ],
    },
    "models": {
        "providers": {},
    },
    "tools": {
        "fs": {"workspace_only": True, "readonly_dirs": ["docs"]},
        "exec": {
            "apply_patch": {"enabled": False},
        },
        "web": {
            "search": {
                "provider": "duckduckgo",
                "apiKey": "",
                "baseUrl": "",
            },
        },
    },
    "chat": {
        "timeoutSeconds": 120,
    },
    "session": {
        "maintenance": {
            "mode": "warn",
            "pruneAfter": "30d",
            "maxEntries": 500,
            "maxDiskBytes": None,
            "highWaterBytes": None,
        },
    },
    "cron": {
        "enabled": False,
        "store": None,
    },
    "rag_mode": False,
    "auto_compaction": {
        "enabled": True,
        "threshold_tokens": 80000,
        "warning_tokens": 60000,
    },
    "session_pruning": {
        "enabled": True,
        "tool_output_max_chars": 3000,
        "recent_preserve": 4,
    },
    "app": {
        "locale": "zh-CN",
        "theme": "system",
        "dataDir": None,
        "logLevel": "info",
        "proxy": None,
    },
    "notifications": {
        "enabled": True,
        "sound": True,
        "badge": True,
        "quietHours": {"start": "23:00", "end": "08:00"},
    },
    "sandbox": {
        "mode": "soft",
        "snapshotBeforeExec": False,
        "undoStackSize": 50,
        "writeApproval": "on_overwrite",
    },
    "backup": {
        "autoBackup": False,
        "intervalHours": 24,
        "maxSnapshots": 10,
        "backupDir": None,
    },
    "runtime": {
        "maxConcurrentSessions": 5,
        "memoryLimitMB": 0,
        "processTimeoutSeconds": 300,
        "gcIdleMinutes": 30,
    },
    "skills": {
        "autoDiscover": True,
        "trustedSources": [],
        "updateCheck": False,
    },
    "browser": {
        "enabled": False,
        "headless": True,
        "viewport": "1280x720",
        "proxy": None,
    },
}

_config: dict[str, Any] | None = None
_raw_config: dict[str, Any] | None = None


def _config_path() -> Path:
    override = os.getenv("CLAWCHAIN_CONFIG_PATH", "").strip()
    if override:
        return Path(override).resolve()
    return DATA_DIR / "config.json"


def get_config_path() -> str:
    return str(_config_path())


def _deep_merge(base: dict, override: dict) -> dict:
    result = base.copy()
    for k, v in override.items():
        if k in result and isinstance(result[k], dict) and isinstance(v, dict):
            result[k] = _deep_merge(result[k], v)
        else:
            result[k] = v
    return result


def _resolve_env_vars(obj: Any) -> Any:
    if isinstance(obj, str):

        def _replace(m: re.Match) -> str:
            var_name = m.group(1)
            return os.environ.get(var_name, m.group(0))

        return _ENV_VAR_RE.sub(_replace, obj)
    elif isinstance(obj, dict):
        return {k: _resolve_env_vars(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_resolve_env_vars(item) for item in obj]
    return obj


def _init_from_template() -> dict[str, Any]:
    if TEMPLATE_PATH.exists():
        with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return DEFAULT_CONFIG.copy()


def is_initialized() -> bool:
    return _config_path().exists()


def load_config() -> dict[str, Any]:
    global _config, _raw_config
    p = _config_path()
    if p.exists():
        with open(p, "r", encoding="utf-8") as f:
            saved = json.load(f)
        _raw_config = _deep_merge(DEFAULT_CONFIG, saved)
    else:
        _raw_config = _init_from_template()
        save_config(_raw_config, validate=False)
    legacy_hb = _raw_config.get("heartbeat")
    if legacy_hb and isinstance(legacy_hb, dict):
        agents_cfg = _raw_config.setdefault("agents", {})
        defaults_cfg = agents_cfg.setdefault("defaults", {})
        defaults_cfg["heartbeat"] = {
            "enabled": legacy_hb.get("enabled", True),
            "every": f"{legacy_hb.get('interval_seconds', 1800) // 60}m",
            "prompt": DEFAULT_HEARTBEAT_PROMPT,
            "ackMaxChars": 300,
            "target": "webchat",
        }
        qh = legacy_hb.get("quiet_hours") or {}
        if qh:
            sh, eh = qh.get("start", 23), qh.get("end", 8)
            defaults_cfg["heartbeat"]["activeHours"] = {
                "start": f"{sh:02d}:00",
                "end": f"{eh:02d}:00" if eh < 24 else "24:00",
            }
        else:
            defaults_cfg["heartbeat"]["activeHours"] = {
                "start": "08:00",
                "end": "24:00",
            }
        del _raw_config["heartbeat"]
        save_config(_raw_config, validate=False)
    agents_list = _raw_config.get("agents", {}).get("list", [])
    if not agents_list:
        main_agent = {
            "id": "main",
            "name": "Assistant",
            "description": "Default general-purpose assistant",
        }
        _raw_config.setdefault("agents", {})["list"] = [main_agent]
        save_config(_raw_config, validate=False)
    _config = _resolve_env_vars(copy.deepcopy(_raw_config))
    _init_models_config(_config)
    return _config


def _init_models_config(cfg: dict[str, Any]) -> None:
    try:
        from graph.models_config import models_config

        models_config.initialize(cfg.get("models"))
    except Exception as e:
        import logging

        logging.getLogger(__name__).warning(f"Failed to initialize models config: {e}")


def get_config() -> dict[str, Any]:
    if _config is None:
        return load_config()
    return _config


def get_raw_config() -> dict[str, Any]:
    global _raw_config
    if _raw_config is None:
        load_config()
    return copy.deepcopy(_raw_config if _raw_config is not None else DEFAULT_CONFIG)


def save_config(cfg: dict[str, Any], *, validate: bool = True) -> None:
    global _config, _raw_config
    if validate:
        from config_schema import validate_config

        result = validate_config(cfg)
        if not result.ok:
            raise ValueError(f"Config validation failed: {'; '.join(result.errors)}")
    _raw_config = copy.deepcopy(cfg)
    _config = _resolve_env_vars(copy.deepcopy(cfg))
    p = _config_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    shutil.move(str(tmp), str(p))


def get_rag_mode() -> bool:
    return get_config().get("rag_mode", False)


def resolve_chat_timeout_seconds() -> int:
    raw = get_config().get("chat", {}).get("timeoutSeconds")
    if raw is None:
        return 120
    try:
        v = int(raw)
        return max(0, v)
    except (TypeError, ValueError):
        return 120


def set_rag_mode(enabled: bool) -> None:
    cfg = get_raw_config()
    cfg["rag_mode"] = enabled
    save_config(cfg)


def list_agents() -> list[dict[str, Any]]:
    return get_config().get("agents", {}).get("list", [])


def get_agent_defaults() -> dict[str, Any]:
    return get_config().get("agents", {}).get("defaults", {})


def resolve_agent_config(agent_id: str) -> dict[str, Any]:
    defaults = get_agent_defaults()
    for agent in list_agents():
        if agent["id"] == agent_id:
            merged = {**defaults, **{k: v for k, v in agent.items() if v is not None}}
            merged["subagents"] = agent.get("subagents", defaults.get("subagents", {}))
            return merged
    return defaults


def is_tool_allowed_by_policy(agent_id: str, tool_name: str) -> bool:
    cfg = get_config()
    agent_entry = None
    for a in cfg.get("agents", {}).get("list") or []:
        if a.get("id") == agent_id:
            agent_entry = a
            break
    policy = (agent_entry or {}).get("tools") or {}
    defaults_policy = (cfg.get("agents", {}).get("defaults", {}).get("tools")) or {}
    deny = list(policy.get("deny") or defaults_policy.get("deny") or [])
    allow = list(policy.get("allow") or defaults_policy.get("allow") or [])

    def _normalize(name: str) -> str:
        return name.replace("-", "_").lower().strip()

    n = _normalize(tool_name)
    deny_set = {_normalize(d) for d in deny if d}
    allow_set = {_normalize(a) for a in allow if a} if allow else None
    if n in deny_set:
        return False
    if allow_set is None:
        return True
    if n in allow_set:
        return True
    if n == "apply_patch" and "exec" in allow_set:
        return True
    return False


def get_exec_approval_config() -> dict[str, Any]:
    cfg = get_config()
    exec_cfg = (cfg.get("tools") or {}).get("exec") or {}
    approval = exec_cfg.get("approval")
    if approval is None:
        base = {
            "security": "full",
            "ask": "on_miss",
            "ask_timeout_seconds": 60,
            "allowlist": [],
        }
    else:
        base = {
            "security": approval.get("security", "allowlist"),
            "ask": approval.get("ask", "on_miss"),
            "ask_timeout_seconds": int(approval.get("ask_timeout_seconds", 60)),
            "allowlist": list(approval.get("allowlist") or []),
        }
    approvals_path = DATA_DIR / "exec-approvals.json"
    if approvals_path.exists():
        try:
            with open(approvals_path, "r", encoding="utf-8") as f:
                extra = json.load(f)
            extra_list = extra.get("allowlist") or []
            if extra_list:
                seen = {p for p in base["allowlist"]}
                for p in extra_list:
                    if p and p not in seen:
                        base["allowlist"].append(p)
                        seen.add(p)
        except Exception:
            pass
    return base


def resolve_agent_dir(agent_id: str) -> Path:
    return DATA_DIR / "agents" / agent_id


def resolve_agent_workspace(agent_id: str) -> Path:
    return resolve_agent_dir(agent_id) / "workspace"


def resolve_agent_memory_dir(agent_id: str) -> Path:
    return resolve_agent_dir(agent_id) / "workspace" / "memory"


def resolve_agent_skills_dir(agent_id: str) -> Path:
    return resolve_agent_workspace(agent_id) / "skills"


def resolve_agent_sessions_dir(agent_id: str) -> Path:
    return resolve_agent_dir(agent_id) / "sessions"


def resolve_agent_knowledge_dir(agent_id: str) -> Path:
    return resolve_agent_dir(agent_id) / "knowledge"


def resolve_agent_storage_dir(agent_id: str) -> Path:
    return resolve_agent_dir(agent_id) / "storage"


def resolve_global_skills_dir() -> Path:
    return DATA_DIR / "skills"


def resolve_heartbeat_prompt(raw: str | None = None) -> str:
    trimmed = raw.strip() if isinstance(raw, str) else ""
    return trimmed or DEFAULT_HEARTBEAT_PROMPT


def _parse_every_to_seconds(raw: str | None) -> int | None:
    if not raw or not str(raw).strip():
        return None
    s = str(raw).strip().lower()
    if s in ("0", "0m", "0h", "disabled", "off"):
        return None
    import re

    m = re.match(r"^(\d+)\s*(m|min|h|hr|s)?$", s)
    if not m:
        return None
    num = int(m.group(1))
    unit = (m.group(2) or "m").lower()
    if unit.startswith("h"):
        return num * 3600
    if unit.startswith("s"):
        return num
    return num * 60


def get_heartbeat_config(agent_id: str) -> dict[str, Any]:
    cfg = get_config()
    defaults = cfg.get("agents", {}).get("defaults", {})
    hb_defaults = defaults.get("heartbeat") or {}
    legacy = cfg.get("heartbeat") or {}
    if not hb_defaults and legacy:
        hb_defaults = {
            "enabled": legacy.get("enabled", True),
            "every": f"{legacy.get('interval_seconds', 1800) // 60}m",
            "ackMaxChars": DEFAULT_HEARTBEAT_ACK_MAX_CHARS,
            "activeHours": None,
            "target": "webchat",
        }
        qh = legacy.get("quiet_hours") or {}
        if qh:
            start_h, end_h = qh.get("start", 23), qh.get("end", 8)
            hb_defaults["activeHours"] = {
                "start": f"{start_h:02d}:00",
                "end": f"{end_h:02d}:00" if end_h < 24 else "24:00",
            }
    if not hb_defaults:
        hb_defaults = {
            "enabled": False,
            "every": DEFAULT_HEARTBEAT_EVERY,
            "ackMaxChars": DEFAULT_HEARTBEAT_ACK_MAX_CHARS,
            "activeHours": {"start": "08:00", "end": "24:00"},
            "target": "webchat",
        }
    override = {}
    for agent in list_agents():
        if agent.get("id") == agent_id and agent.get("heartbeat"):
            override = agent["heartbeat"]
            break
    merged = {**hb_defaults, **{k: v for k, v in override.items() if v is not None}}
    merged["prompt"] = resolve_heartbeat_prompt(merged.get("prompt"))
    every_raw = merged.get("every", DEFAULT_HEARTBEAT_EVERY)
    interval_sec = _parse_every_to_seconds(every_raw)
    merged["interval_seconds"] = interval_sec
    return merged


def is_cron_enabled() -> bool:
    cfg = get_config()
    cron_cfg = cfg.get("cron") or {}
    return bool(cron_cfg.get("enabled", False))


def add_agent_to_config(agent_cfg: dict[str, Any]) -> None:
    cfg = get_raw_config()
    agents_list = cfg.setdefault("agents", {}).setdefault("list", [])
    for existing in agents_list:
        if existing["id"] == agent_cfg["id"]:
            existing.update(agent_cfg)
            save_config(cfg)
            return
    agents_list.append(agent_cfg)
    save_config(cfg)


def remove_agent_from_config(agent_id: str) -> bool:
    cfg = get_raw_config()
    agents_list = cfg.get("agents", {}).get("list", [])
    if len(agents_list) <= 1:
        return False
    new_list = [a for a in agents_list if a.get("id") != agent_id]
    if len(new_list) == len(agents_list):
        return False
    cfg["agents"]["list"] = new_list
    save_config(cfg)
    return True
