from __future__ import annotations

import logging
import traceback
from dataclasses import dataclass
from typing import Any, AsyncGenerator, Callable, Awaitable, TypeVar

from graph.models_config import (
    ModelRef,
    models_config,
    parse_model_ref,
)
from graph.errors import (
    is_likely_context_overflow_error,
    resolve_failover_reason_from_error,
)
from graph.audit_log import audit_logger

logger = logging.getLogger(__name__)

T = TypeVar("T")


def _ref_exists_in_catalog(ref: ModelRef) -> bool:
    return models_config.get_model(ref) is not None


def resolve_agent_model_primary(model_value: Any) -> str | None:
    if model_value is None:
        return None
    if isinstance(model_value, str):
        return model_value.strip() or None
    if isinstance(model_value, dict):
        primary = model_value.get("primary", "")
        if isinstance(primary, str) and primary.strip():
            return primary.strip()
    return None


def resolve_agent_model_fallbacks(model_value: Any) -> list[str]:
    if not isinstance(model_value, dict):
        return []
    fallbacks = model_value.get("fallbacks", [])
    if not isinstance(fallbacks, list):
        return []
    return [f.strip() for f in fallbacks if isinstance(f, str) and f.strip()]


def resolve_default_model_ref() -> ModelRef:
    from config import get_agent_defaults

    defaults = get_agent_defaults()
    model_value = defaults.get("model")
    primary_str = resolve_agent_model_primary(model_value)
    if primary_str:
        ref = _resolve_model_ref_with_discovery(primary_str)
        if ref and _ref_exists_in_catalog(ref):
            return ref
    raise RuntimeError(
        "未配置可用模型。请在 config.json 的 models.providers 中添加 provider（baseUrl、apiKey、models），"
        "并在 agents.defaults.model 中指定模型（如 openai/gpt-4o）。"
    )


def resolve_agent_model(agent_id: str) -> ModelRef:
    from config import resolve_agent_config

    cfg = resolve_agent_config(agent_id)
    model_value = cfg.get("model")
    primary_str = resolve_agent_model_primary(model_value)
    if primary_str:
        ref = _resolve_model_ref_with_discovery(primary_str)
        if ref and _ref_exists_in_catalog(ref):
            return ref
    return resolve_default_model_ref()


def _resolve_model_ref_with_discovery(raw: str) -> ModelRef | None:
    ref = parse_model_ref(raw)
    if not ref:
        return None
    if ref.provider:
        return ref
    found = models_config.find_model_by_id(ref.model)
    if found:
        provider, model_def = found
        return ModelRef(provider=provider.id, model=model_def.id)
    return None


def resolve_fallback_candidates(agent_id: str) -> list[ModelRef]:
    from config import resolve_agent_config

    cfg = resolve_agent_config(agent_id)
    model_value = cfg.get("model")
    candidates: list[ModelRef] = []
    seen: set[str] = set()

    def _add(ref: ModelRef | None) -> None:
        if ref and _ref_exists_in_catalog(ref):
            key = str(ref)
            if key not in seen:
                seen.add(key)
                candidates.append(ref)

    try:
        primary = resolve_agent_model(agent_id)
        _add(primary)
    except RuntimeError:
        pass
    for raw in resolve_agent_model_fallbacks(model_value):
        _add(_resolve_model_ref_with_discovery(raw))
    if len(candidates) <= 1:
        from config import get_agent_defaults

        defaults = get_agent_defaults()
        defaults_model = defaults.get("model")
        for raw in resolve_agent_model_fallbacks(defaults_model):
            _add(_resolve_model_ref_with_discovery(raw))
    try:
        _add(resolve_default_model_ref())
    except RuntimeError:
        pass
    if not candidates:
        raise RuntimeError(
            "无可用模型。请在 config.json 的 models.providers 中配置 provider（baseUrl、apiKey、models）。"
        )
    return candidates


@dataclass
class FallbackAttempt:
    provider: str
    model: str
    error: str
    reason: str | None = None


@dataclass
class FallbackResult:
    result: Any
    provider: str
    model: str
    attempts: list[FallbackAttempt]


async def run_with_fallback(
    candidates: list[ModelRef],
    run_fn: Callable[[str, str], Awaitable[T]],
    on_error: Callable[[str, str, Exception, int, int], Awaitable[None]] | None = None,
) -> FallbackResult:
    attempts: list[FallbackAttempt] = []
    last_error: Exception | None = None
    for i, candidate in enumerate(candidates):
        try:
            result = await run_fn(candidate.provider, candidate.model)
            return FallbackResult(
                result=result,
                provider=candidate.provider,
                model=candidate.model,
                attempts=attempts,
            )
        except Exception as e:
            last_error = e
            error_msg = str(e)
            if is_likely_context_overflow_error(error_msg):
                raise
            reason = resolve_failover_reason_from_error(e)
            attempts.append(
                FallbackAttempt(
                    provider=candidate.provider,
                    model=candidate.model,
                    error=error_msg,
                    reason=reason,
                )
            )
            logger.warning(
                f"Model fallback [{i+1}/{len(candidates)}]: "
                f"{candidate} failed ({reason or 'unknown'}): {error_msg[:200]}"
            )
            if on_error:
                await on_error(
                    candidate.provider, candidate.model, e, i + 1, len(candidates)
                )
    summary = " | ".join(f"{a.provider}/{a.model}: {a.error[:100]}" for a in attempts)
    raise RuntimeError(
        f"All {len(candidates)} model candidates failed: {summary}"
    ) from last_error


async def run_with_fallback_stream(
    candidates: list[ModelRef],
    run_fn: Callable[[str, str], AsyncGenerator[T, None]],
    agent_id: str = "",
) -> AsyncGenerator[T, None]:
    last_error: Exception | None = None
    fallback_chain: list[str] = [str(c) for c in candidates]
    for i, candidate in enumerate(candidates):
        try:
            async for item in run_fn(candidate.provider, candidate.model):
                yield item
            return
        except Exception as e:
            last_error = e
            error_msg = str(e)
            if is_likely_context_overflow_error(error_msg):
                raise
            reason = resolve_failover_reason_from_error(e)
            if agent_id:
                audit_logger.log(
                    agent_id,
                    "model_fallback",
                    {
                        "from_model": str(candidate),
                        "error_type": type(e).__name__,
                        "error_detail": error_msg,
                        "reason": reason,
                        "attempt": i + 1,
                        "total": len(candidates),
                        "fallback_chain": fallback_chain,
                    },
                )
            logger.warning(
                f"Model fallback [{i+1}/{len(candidates)}]: "
                f"{candidate} failed ({reason or 'unknown'}): {error_msg[:200]}"
            )
    summary = f"All {len(candidates)} model candidates failed"
    if agent_id:
        audit_logger.log(
            agent_id,
            "model_fallback_all_failed",
            {
                "fallback_chain": fallback_chain,
                "last_error_type": type(last_error).__name__ if last_error else None,
                "last_error": str(last_error)[:500] if last_error else None,
            },
        )
    raise RuntimeError(summary) from last_error


def get_model_display_name(ref: ModelRef) -> str:
    model_def = models_config.get_model(ref)
    if model_def:
        return model_def.name
    return f"{ref.provider}/{ref.model}"


def get_model_context_window(ref: ModelRef) -> int:
    return models_config.resolve_context_window(ref)


def get_model_max_tokens(ref: ModelRef) -> int:
    return models_config.resolve_max_tokens(ref)
