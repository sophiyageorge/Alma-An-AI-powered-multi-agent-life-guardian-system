"""Provider-agnostic, bounded, safe LLM invocation service."""
from __future__ import annotations

import json
import logging
import os
import time
from collections.abc import Callable
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class LLMServiceError(Exception):
    """Safe application error; provider details remain in server logs only."""

    def __init__(self, code: str, message: str = "AI generation is temporarily unavailable."):
        super().__init__(message)
        self.code = code


class LLMService:
    def __init__(self, *, model: str, temperature: float, max_tokens: int, timeout_seconds: float = 20.0, client_factory: Callable[[], Any] | None = None):
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout_seconds = timeout_seconds
        self._client_factory = client_factory or self._groq_client
        self._client: Any | None = None

    @staticmethod
    def _groq_client():
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise LLMServiceError("configuration")
        from groq import Groq
        return Groq(api_key=api_key)

    def _get_client(self):
        if self._client is None:
            self._client = self._client_factory()
        return self._client

    @staticmethod
    def _classify(error: Exception) -> tuple[str, bool]:
        name = type(error).__name__.lower()
        status = getattr(error, "status_code", None)
        if "json_validate_failed" in str(error):
            # Retry without provider-side JSON mode; the caller still validates
            # the response locally before any persistence occurs.
            return "malformed_json", True
        if "timeout" in name:
            return "timeout", True
        if "connection" in name or "connect" in name:
            return "connection", True
        if status == 429 or "rate" in name:
            return "rate_limited", False
        if status and status >= 500:
            return "provider", True
        return "provider", False

    def invoke(self, prompt: str, *, system_prompt: str) -> str:
        if not prompt or not prompt.strip():
            raise LLMServiceError("invalid_request", "AI generation request is invalid.")

        # One retry only for transient transport/provider errors. Rate limits and
        # invalid responses are never retried here.
        for attempt in range(2):
            try:
                request = dict(
                    model=self.model,
                    messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": prompt}],
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                    timeout=self.timeout_seconds,
                    reasoning_effort="low",
                    include_reasoning=False,
                )
                # JSON mode is ideal when the provider accepts it. If its
                # constrained decoder rejects a response, the retry relies on
                # the same strict prompt and Alma's local JSON validation.
                if attempt == 0:
                    request["response_format"] = {"type": "json_object"}
                response = self._get_client().chat.completions.create(**request)
                content = response.choices[0].message.content
                if not isinstance(content, str) or not content.strip():
                    raise LLMServiceError("empty_response", "AI generation returned no usable content.")
                return content.strip()
            except LLMServiceError:
                raise
            except Exception as error:
                code, retryable = self._classify(error)
                logger.warning("LLM provider request failed code=%s attempt=%s error_type=%s", code, attempt + 1, type(error).__name__)
                if retryable and attempt == 0:
                    time.sleep(0.1)
                    continue
                raise LLMServiceError(code) from error
        raise LLMServiceError("provider")

    def invoke_json(self, prompt: str, *, system_prompt: str, schema: type[T] | None = None) -> dict[str, Any] | T:
        content = self.invoke(prompt, system_prompt=system_prompt)
        try:
            payload = json.loads(content)
        except json.JSONDecodeError as error:
            logger.warning("LLM returned malformed JSON error=%s", error.msg)
            raise LLMServiceError("malformed_json", "AI generation returned invalid data.") from error
        if not isinstance(payload, dict):
            raise LLMServiceError("invalid_response", "AI generation returned invalid data.")
        if schema is None:
            return payload
        try:
            return schema.model_validate(payload)
        except ValidationError as error:
            logger.warning("LLM response failed validation schema=%s errors=%s", schema.__name__, error.error_count())
            raise LLMServiceError("validation", "AI generation returned invalid data.") from error
