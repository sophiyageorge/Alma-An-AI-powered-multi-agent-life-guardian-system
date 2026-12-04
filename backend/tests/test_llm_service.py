from types import SimpleNamespace

import pytest
from pydantic import BaseModel

from app.llm.service import LLMService, LLMServiceError


SYSTEM = "Return JSON"


def client_with(outcomes):
    class Completions:
        def __init__(self):
            self.calls = 0

        def create(self, **_kwargs):
            outcome = outcomes[min(self.calls, len(outcomes) - 1)]
            self.calls += 1
            if isinstance(outcome, Exception):
                raise outcome
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=outcome))])

    completions = Completions()
    return SimpleNamespace(chat=SimpleNamespace(completions=completions)), completions


def service(outcomes):
    client, completions = client_with(outcomes)
    return LLMService(model="test", temperature=0, max_tokens=100, client_factory=lambda: client), completions


def test_timeout_retries_once_then_returns_safe_error():
    llm, calls = service([TimeoutError(), TimeoutError()])
    with pytest.raises(LLMServiceError, match="temporarily unavailable") as error:
        llm.invoke("prompt", system_prompt=SYSTEM)
    assert error.value.code == "timeout"
    assert calls.calls == 2


def test_connection_error_retries_once_and_can_recover():
    llm, calls = service([ConnectionError(), '{"ok": true}'])
    assert llm.invoke("prompt", system_prompt=SYSTEM) == '{"ok": true}'
    assert calls.calls == 2


def test_rate_limit_is_not_retried_aggressively():
    class RateLimitError(Exception):
        status_code = 429

    llm, calls = service([RateLimitError()])
    with pytest.raises(LLMServiceError) as error:
        llm.invoke("prompt", system_prompt=SYSTEM)
    assert error.value.code == "rate_limited"
    assert calls.calls == 1


def test_provider_and_unexpected_errors_are_safe():
    class ProviderError(Exception):
        status_code = 503

    for failure in (ProviderError(), RuntimeError("unexpected")):
        llm, _ = service([failure, failure])
        with pytest.raises(LLMServiceError) as error:
            llm.invoke("prompt", system_prompt=SYSTEM)
        assert error.value.code == "provider"


def test_empty_and_malformed_responses_are_rejected():
    llm, _ = service(["   "])
    with pytest.raises(LLMServiceError) as error:
        llm.invoke("prompt", system_prompt=SYSTEM)
    assert error.value.code == "empty_response"

    llm, _ = service(["not json"])
    with pytest.raises(LLMServiceError) as error:
        llm.invoke_json("prompt", system_prompt=SYSTEM)
    assert error.value.code == "malformed_json"


def test_pydantic_validation_failure_is_rejected_without_retry():
    class Output(BaseModel):
        calories: int

    llm, calls = service(['{"calories": "not-a-number"}'])
    with pytest.raises(LLMServiceError) as error:
        llm.invoke_json("prompt", system_prompt=SYSTEM, schema=Output)
    assert error.value.code == "validation"
    assert calls.calls == 1
