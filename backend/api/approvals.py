from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from graph.approval_store import approval_store

router = APIRouter()


class ResolveRequest(BaseModel):
    decision: str


@router.post("/approvals/{approval_id}/resolve")
async def resolve_approval(approval_id: str, body: ResolveRequest):
    decision = (body.decision or "").strip().lower()
    if decision not in ("approved", "denied"):
        raise HTTPException(400, "decision 必须为 approved 或 denied")
    ok = approval_store.resolve(approval_id, decision)
    if not ok:
        raise HTTPException(404, "approval_id 不存在或已超时")
    return {"ok": True, "decision": decision}
