from __future__ import annotations

import time
import uuid
from typing import Any, Literal

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from config import get_config, is_cron_enabled
from cron.scheduler import _compute_next_run
from cron.store import load_cron_store, save_cron_store, resolve_cron_store_path
from cron.types import CronJob, CronPayload, CronSchedule


def _store_path() -> Any:
    cfg = get_config()
    cron_cfg = cfg.get("cron") or {}
    override = cron_cfg.get("store")
    return resolve_cron_store_path(override)


class CronToolInput(BaseModel):
    action: Literal["list", "add", "update", "remove", "run", "wake"] = Field(
        ...,
        description="操作类型：list 列出任务，add 创建，update 修改，remove 删除，run 立即执行，wake 立即发送提醒",
    )
    job_id: str | None = Field(
        default=None, description="任务 ID（update/remove/run 时必填）"
    )
    name: str | None = Field(default=None, description="任务名称（add 时必填）")
    description: str | None = Field(default=None, description="任务描述")
    schedule: dict | None = Field(
        default=None,
        description="调度配置：{kind: at|every|cron, at?: ISO时间, everyMs?: 间隔毫秒, expr?: cron表达式, tz?: 时区}",
    )
    payload: dict | None = Field(
        default=None,
        description="Payload：{text: 提醒内容}",
    )
    text: str | None = Field(default=None, description="wake 时使用的提醒内容")


class CronTool(BaseTool):
    name: str = "cron"
    description: str = (
        "管理定时任务与提醒。action: list 列出任务；add 创建（需 name、schedule、payload）；"
        "update 修改（需 job_id）；remove 删除（需 job_id）；run 立即执行（需 job_id）；"
        "wake 立即发送提醒到主会话（需 text）。"
    )
    args_schema: type[BaseModel] = CronToolInput
    current_agent_id: str = "main"

    def _run(
        self,
        action: str,
        job_id: str | None = None,
        name: str | None = None,
        description: str | None = None,
        schedule: dict | None = None,
        payload: dict | None = None,
        text: str | None = None,
    ) -> str:
        if not is_cron_enabled():
            if action == "list":
                return "cron 调度器当前处于禁用状态（config.cron.enabled=false）。可查看任务，但不会自动触发。"
            return "cron 调度器当前处于禁用状态（config.cron.enabled=false）。请先启用后再执行该操作。"
        path = _store_path()
        store = load_cron_store(path)
        if action == "list":
            """
            列出当前 cron store 中保存的所有定时任务。
            业务逻辑：
            - 如果没有任务，返回“暂无定时任务”。
            - 如果有任务，就遍历 store.jobs。
            - 根据 schedule.kind 将调度规则格式化成可读文本：
              at    -> 指定时间执行一次
              every -> 每隔多少毫秒执行一次
              cron  -> 按 cron 表达式执行
            - 每个任务返回任务 ID、任务名、调度规则、启用状态和提醒内容预览。
            注意：
            - 当前没有显示 next_run_at_ms，因此用户看不到下一次实际触发时间。
            """
            if not store.jobs:
                return "暂无定时任务。"
            lines = []
            for j in store.jobs:
                s = j.schedule
                sched_str = ""
                if s.kind == "at":
                    sched_str = f"at {s.at}"
                elif s.kind == "every":
                    sched_str = f"every {s.every_ms}ms"
                else:
                    sched_str = f"cron {s.expr or ''}"
                lines.append(
                    f"- {j.id}: {j.name} ({sched_str}) "
                    f"[{'启用' if j.enabled else '禁用'}] {j.payload.text[:50]}..."
                )
            return "\n".join(lines)
        if action == "wake":
            """
            立即发送一条临时提醒到当前 Agent 的主会话。
            业务逻辑：
            - wake 不会创建持久化 cron 任务。
            - wake 只要求提供 text，表示本次立即提醒的内容。
            - 先解析当前 Agent 的主会话 session_key。
            - 再把 text 写入 system_events，context_key 固定为 cron:wake。
            - 最后调用 request_heartbeat_now()，让 heartbeat 后台循环尽快醒来处理这条提醒。
            - 真正把提醒发给用户的逻辑不在这里，而在 heartbeat.py 中完成。
            注意：
            - 这里只是入队系统事件并唤醒 heartbeat。
            - 如果 heartbeat 没有运行，提醒不会立刻展示。
            """
            if not (text or "").strip():
                return "wake 需要提供 text 参数。"
            from infra.system_events import enqueue_system_event
            from graph.heartbeat import request_heartbeat_now
            from graph.session_manager import session_manager

            agent_id = self.current_agent_id or "main"
            main_sid = session_manager.resolve_main_session_id(agent_id)
            session_key = session_manager.session_key_from_session_id(
                agent_id, main_sid
            )
            enqueue_system_event(
                (text or "").strip(),
                session_key=session_key,
                context_key="cron:wake",
            )
            request_heartbeat_now(agent_id, "wake")
            return f"已发送提醒到主会话，内容：{(text or '').strip()[:100]}..."
        if action == "add":
            """
            创建新的 cron 定时任务。
            业务逻辑：
            - add 必须提供 name、schedule 和 payload.text。
            - name 是任务名称。
            - schedule 表示任务什么时候触发，支持 at、every、cron 三种类型。
            - payload.text 是任务触发后要提醒用户的内容。
            - 生成当前时间 now_ms，作为创建时间和更新时间。
            - 生成 cron-xxxx 格式的唯一任务 ID。
            - 将传入的 schedule dict 转换成 CronSchedule 对象。
            - 将提醒文本转换成 CronPayload，kind 固定为 systemEvent。
            - 创建 CronJob，并绑定到当前 Agent。
            - 如果是 at 类型任务，说明只执行一次，因此 delete_after_run=True。
            - 调用 _compute_next_run() 计算下一次触发时间。
            - 将任务追加到 store.jobs，并保存到 cron store 文件。
            注意：
            - 当前对 schedule 的校验较弱。
            - cron 类型没有 expr 时会默认使用 0 8 * * *，可能导致误创建每天 8 点任务。
            """
            if not (name or "").strip():
                return "add 需要提供 name 参数。"
            s = schedule or {}
            if not s.get("kind"):
                return "add 需要提供 schedule，含 kind (at|every|cron)。"
            p = payload or {}
            payload_text = str(p.get("text", "")).strip()
            if not payload_text:
                return "add 需要提供 payload.text（提醒内容）。"
            now_ms = int(time.time() * 1000)
            job_id_new = f"cron-{uuid.uuid4().hex[:12]}"
            schedule_obj = CronSchedule(
                kind=s.get("kind", "cron"),
                at=s.get("at"),
                every_ms=s.get("everyMs"),
                expr=s.get("expr", "0 8 * * *"),
                tz=s.get("tz"),
            )
            payload_obj = CronPayload(kind="systemEvent", text=payload_text)
            job = CronJob(
                id=job_id_new,
                name=(name or "").strip(),
                description=(description or "").strip(),
                agent_id=self.current_agent_id or "main",
                enabled=True,
                delete_after_run=schedule_obj.kind == "at",
                schedule=schedule_obj,
                payload=payload_obj,
                created_at_ms=now_ms,
                updated_at_ms=now_ms,
            )
            job.next_run_at_ms = _compute_next_run(job, now_ms, None)
            store.jobs.append(job)
            save_cron_store(store, path)
            return f"已创建任务 {job_id_new}：{job.name}"
        if action in ("update", "remove", "run"):
            if not (job_id or "").strip():
                return f"{action} 需要提供 job_id 参数。"
            target = None
            for j in store.jobs:
                if j.id == (job_id or "").strip():
                    target = j
                    break
            if not target:
                return f"未找到任务 {job_id}。"
            if action == "remove":
                """
                删除指定 cron 任务。
                业务逻辑：
                - 前面已经根据 job_id 找到了 target。
                - 这里重新构造 store.jobs，只保留 ID 不等于 target.id 的任务。
                - 然后保存 cron store，让删除操作持久化。
                - 返回删除成功提示。
                注意：
                - 如果不调用 save_cron_store()，任务下次启动还会恢复。
                """
                store.jobs = [j for j in store.jobs if j.id != target.id]
                save_cron_store(store, path)
                return f"已删除任务 {target.id}。"
            if action == "run":
                """
                立即触发一个已有 cron 任务。
                业务逻辑：
                - run 必须提供 job_id，并且前面已经找到对应 target 任务。
                - 使用 target.agent_id 找到该任务所属 Agent。
                - 找到该 Agent 的主会话 session_key。
                - 将 target.payload.text 写入 system_events。
                - context_key 使用 cron:{target.id}，表示这是某个 cron 任务产生的事件。
                - 调用 request_heartbeat_now() 立即唤醒 heartbeat。
                - 真正把提醒发给用户的逻辑由 heartbeat.py 负责。
                注意：
                - 当前 run 不会更新 last_run_at_ms 或 next_run_at_ms。
                - 也就是说，手动触发不会影响任务原本的自动调度时间。
                """
                from infra.system_events import enqueue_system_event
                from graph.heartbeat import request_heartbeat_now
                from graph.session_manager import session_manager

                agent_id = target.agent_id or "main"
                main_sid = session_manager.resolve_main_session_id(agent_id)
                session_key = session_manager.session_key_from_session_id(
                    agent_id, main_sid
                )
                enqueue_system_event(
                    target.payload.text,
                    session_key=session_key,
                    context_key=f"cron:{target.id}",
                )
                request_heartbeat_now(agent_id, f"cron:{target.id}")
                return f"已触发任务 {target.id}：{target.payload.text[:50]}..."
            if action == "update":
                """
                更新已有 cron 任务。
                业务逻辑：
                - 前面已经根据 job_id 找到了 target。
                - 如果传入了 schedule，就用新字段覆盖旧字段；
                  没传的字段继续保留 target.schedule 中的旧值。
                - 如果传入了 payload.text，就更新提醒内容。
                - 如果传入了 name，就更新任务名称。
                - 如果传入了 description，就更新任务描述。
                - 修改完成后刷新 updated_at_ms。
                - 重新调用 _compute_next_run() 计算下一次触发时间。
                - 最后保存 cron store，让修改持久化。
                注意：
                - 当前更新 schedule.kind 后，没有同步更新 delete_after_run。
                  如果任务从 cron/every 改成 at，执行后可能不会自动删除。
                - 当前允许 payload.text 更新为空字符串，可能导致任务触发后没有有效提醒内容。
                - 当前 schedule 参数校验较弱。
                """
                if isinstance(schedule, dict) and schedule:
                    s = schedule
                    target.schedule = CronSchedule(
                        kind=s.get("kind", target.schedule.kind),
                        at=s.get("at", target.schedule.at),
                        every_ms=s.get("everyMs", target.schedule.every_ms),
                        expr=s.get("expr", target.schedule.expr),
                        tz=s.get("tz", target.schedule.tz),
                    )
                if isinstance(payload, dict) and payload.get("text") is not None:
                    target.payload = CronPayload(
                        kind="systemEvent", text=str(payload.get("text", "")).strip()
                    )
                if name is not None:
                    target.name = str(name).strip()
                if description is not None:
                    target.description = str(description).strip()
                target.updated_at_ms = int(time.time() * 1000)
                target.next_run_at_ms = _compute_next_run(
                    target, target.updated_at_ms, target.last_run_at_ms
                )
                save_cron_store(store, path)
                return f"已更新任务 {target.id}。"
        return f"未知操作：{action}"


def get_cron_tools(agent_id: str = "main") -> list[BaseTool]:
    tool = CronTool(current_agent_id=agent_id)
    return [tool]
