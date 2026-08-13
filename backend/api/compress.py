from __future__ import annotations

from fastapi import APIRouter, HTTPException

router = APIRouter()


@router.post("/agents/{agent_id}/sessions/{session_id}/compress")
async def compress_session(agent_id: str, session_id: str):
    from graph.agent import agent_manager
    from graph.session_manager import session_manager

    data = session_manager.load_session(session_id, agent_id)
    if data is None:
        raise HTTPException(404, "会话不存在")
    messages = data.get("messages", [])
    if len(messages) < 4:
        raise HTTPException(400, "消息数量不足（至少需要 4 条）")
    try:
        result = await agent_manager.compress_with_flush(session_id, agent_id)
    except Exception as e:
        raise HTTPException(500, f"压缩失败: {e}")
    if "error" in result:
        raise HTTPException(400, result["error"])
    return result
