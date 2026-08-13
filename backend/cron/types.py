from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal


@dataclass
class CronSchedule:
    kind: Literal["at", "every", "cron"]
    at: str | None = None
    every_ms: int | None = None
    expr: str | None = None
    tz: str | None = None


@dataclass
class CronPayload:
    kind: Literal["systemEvent"]
    text: str


@dataclass
class CronJob:
    id: str
    name: str
    description: str = ""
    agent_id: str = "main"
    session_key: str | None = None
    enabled: bool = True
    delete_after_run: bool = False
    schedule: CronSchedule = field(
        default_factory=lambda: CronSchedule(kind="cron", expr="0 8 * * *")
    )
    payload: CronPayload = field(
        default_factory=lambda: CronPayload(kind="systemEvent", text="")
    )
    created_at_ms: int = 0
    updated_at_ms: int = 0
    next_run_at_ms: int | None = None
    last_run_at_ms: int | None = None
    last_run_status: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "agentId": self.agent_id,
            "sessionKey": self.session_key,
            "enabled": self.enabled,
            "deleteAfterRun": self.delete_after_run,
            "schedule": {
                "kind": self.schedule.kind,
                "at": self.schedule.at,
                "everyMs": self.schedule.every_ms,
                "expr": self.schedule.expr,
                "tz": self.schedule.tz,
            },
            "payload": {"kind": self.payload.kind, "text": self.payload.text},
            "createdAtMs": self.created_at_ms,
            "updatedAtMs": self.updated_at_ms,
            "nextRunAtMs": self.next_run_at_ms,
            "lastRunAtMs": self.last_run_at_ms,
            "lastRunStatus": self.last_run_status,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> CronJob:
        s = d.get("schedule") or {}
        if isinstance(s, dict):
            schedule = CronSchedule(
                kind=s.get("kind", "cron"),
                at=s.get("at"),
                every_ms=s.get("everyMs"),
                expr=s.get("expr", "0 8 * * *"),
                tz=s.get("tz"),
            )
        else:
            schedule = CronSchedule(kind="cron", expr="0 8 * * *")
        p = d.get("payload") or {}
        if isinstance(p, dict):
            payload = CronPayload(
                kind="systemEvent", text=str(p.get("text", "")).strip()
            )
        else:
            payload = CronPayload(kind="systemEvent", text="")
        return cls(
            id=str(d.get("id", "")),
            name=str(d.get("name", "未命名")),
            description=str(d.get("description", "")),
            agent_id=str(d.get("agentId", "main")),
            session_key=d.get("sessionKey"),
            enabled=bool(d.get("enabled", True)),
            delete_after_run=bool(d.get("deleteAfterRun", False)),
            schedule=schedule,
            payload=payload,
            created_at_ms=int(d.get("createdAtMs", 0)),
            updated_at_ms=int(d.get("updatedAtMs", 0)),
            next_run_at_ms=d.get("nextRunAtMs"),
            last_run_at_ms=d.get("lastRunAtMs"),
            last_run_status=d.get("lastRunStatus"),
        )


@dataclass
class CronStore:
    version: int = 1
    jobs: list[CronJob] = field(default_factory=list)
