from __future__ import annotations

import json
import re
from typing import Any


_FUNC_CALL_PATTERN = re.compile(
    r"functions\.(\w+):\d+" r"(?:<\|tool_call_argument_begin\|>)?" r"\s*" r"(\{)",
    re.IGNORECASE,
)


def _extract_json_from_brace(
    text: str, start: int
) -> tuple[dict[str, Any] | None, int]:
    if start >= len(text) or text[start] != "{":
        return None, start
    depth = 0
    i = start
    in_string = False
    escape = False
    quote_char = None
    while i < len(text):
        c = text[i]
        if in_string:
            if escape:
                escape = False
            elif c == "\\":
                escape = True
            elif c == quote_char:
                in_string = False
            i += 1
            continue
        if c in ('"', "'"):
            in_string = True
            quote_char = c
            i += 1
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                try:
                    parsed = json.loads(text[start : i + 1])
                    return parsed if isinstance(parsed, dict) else {}, i + 1
                except json.JSONDecodeError:
                    return None, i + 1
        i += 1
    return None, start


def parse_text_tool_calls(content: str) -> list[tuple[str, dict[str, Any]]]:
    if not content or not isinstance(content, str):
        return []
    results: list[tuple[str, dict[str, Any]]] = []
    for m in _FUNC_CALL_PATTERN.finditer(content):
        tool_name = m.group(1)
        brace_start = m.start(2)
        parsed, _ = _extract_json_from_brace(content, brace_start)
        if parsed is not None:
            results.append((tool_name, parsed))
    return results


def strip_tool_call_patterns(content: str) -> str:
    if not content or not isinstance(content, str):
        return content
    spans: list[tuple[int, int]] = []
    for m in _FUNC_CALL_PATTERN.finditer(content):
        brace_start = m.start(2)
        _, end_pos = _extract_json_from_brace(content, brace_start)
        if end_pos > brace_start:
            spans.append((m.start(), end_pos))
    if not spans:
        return content.strip()
    result = content
    for start, end in reversed(spans):
        before = result[:start].rstrip()
        after = result[end:].lstrip()
        sep = " " if before and after and not before.endswith("\n") else ""
        result = before + sep + after
    return result.strip()
