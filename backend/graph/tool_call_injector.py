from __future__ import annotations

import logging
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.runnables import RunnableLambda

from graph.tool_call_parser import parse_text_tool_calls, strip_tool_call_patterns

logger = logging.getLogger(__name__)


def _inject_tool_calls_from_content(msg: BaseMessage) -> BaseMessage:
    if not isinstance(msg, AIMessage):
        return msg
    content = msg.content
    if not content or not isinstance(content, str):
        return msg
    parsed = parse_text_tool_calls(content)
    if not parsed:
        return msg
    if getattr(msg, "tool_calls", None):
        return msg
    tool_calls = []
    for i, (name, args) in enumerate(parsed):
        tc = {
            "name": name,
            "args": args,
            "id": f"call_{i}",
            "type": "tool_call",
        }
        tool_calls.append(tc)
    cleaned_content = strip_tool_call_patterns(content)
    logger.info(
        "Injected %d tool call(s) from text: %s",
        len(tool_calls),
        [t["name"] for t in tool_calls],
    )
    return AIMessage(
        content=cleaned_content or "",
        tool_calls=tool_calls,
        additional_kwargs=getattr(msg, "additional_kwargs", None) or {},
    )


def create_tool_call_injector():
    return RunnableLambda(_inject_tool_calls_from_content)
