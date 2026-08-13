from __future__ import annotations

import json


def format_tool_error(tool_name: str, error: str | Exception) -> str:
    msg = str(error) if isinstance(error, Exception) else error
    return json.dumps(
        {"status": "error", "tool": tool_name, "error": msg[:500]},
        ensure_ascii=False,
    )
