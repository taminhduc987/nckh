"""Test llm_retry: 429/5xx được thử lại có backoff, lỗi request thì không, số lần retry ghi vào usage.

Không gọi API, không ngủ thật (thay llm_retry._sleep).
Chạy: cd <SEATauBench> && python -m pytest <repo>/viet_gym/test_llm_retry.py -q
"""
import sys
from pathlib import Path
from types import SimpleNamespace

import litellm
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import llm_retry  # noqa: E402


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    slept = []
    monkeypatch.setattr(llm_retry, "_sleep", slept.append)
    monkeypatch.setenv("NCKH_LLM_RETRIES", "4")
    return slept


def _rate_limit():
    return litellm.RateLimitError("upstream 429", llm_provider="openrouter", model="google/gemma-4-31b-it:free")


def _flaky(errors):
    calls = []

    def gen(*a, **k):
        calls.append(1)
        if len(calls) <= len(errors):
            raise errors[len(calls) - 1]
        return SimpleNamespace(usage={"prompt_tokens": 10}, content="ok")
    return gen, calls


def test_transient_classification():
    assert llm_retry.is_transient(_rate_limit())
    assert llm_retry.is_transient(litellm.ServiceUnavailableError("503", llm_provider="x", model="m"))
    assert llm_retry.is_transient(litellm.InternalServerError("500", llm_provider="x", model="m"))
    assert llm_retry.is_transient(litellm.APIConnectionError("reset", llm_provider="x", model="m"))
    assert not llm_retry.is_transient(litellm.AuthenticationError("bad key", llm_provider="x", model="m"))
    assert not llm_retry.is_transient(litellm.BadRequestError("bad", llm_provider="x", model="m"))
    assert not llm_retry.is_transient(litellm.ContextWindowExceededError("too long 429", llm_provider="x", model="m"))
    assert not llm_retry.is_transient(ValueError("parse error"))


def test_retries_then_succeeds_and_records_count(no_sleep):
    gen, calls = _flaky([_rate_limit(), litellm.ServiceUnavailableError("503", llm_provider="x", model="m")])
    msg = llm_retry.with_retry(gen)()
    assert msg.content == "ok" and len(calls) == 3
    assert msg.usage[llm_retry.RETRY_KEY] == 2 and msg.usage["prompt_tokens"] == 10
    assert len(no_sleep) == 2 and all(d >= 0.5 for d in no_sleep)
    assert llm_retry.count_retries([msg, SimpleNamespace(usage=None)]) == 2


def test_no_retry_on_permanent_error(no_sleep):
    gen, calls = _flaky([litellm.AuthenticationError("bad key", llm_provider="x", model="m")])
    with pytest.raises(litellm.AuthenticationError):
        llm_retry.with_retry(gen)()
    assert len(calls) == 1 and no_sleep == []


def test_gives_up_after_max_retries(no_sleep):
    gen, calls = _flaky([_rate_limit()] * 10)
    with pytest.raises(litellm.RateLimitError):
        llm_retry.with_retry(gen)()
    assert len(calls) == 5 and len(no_sleep) == 4  # 1 lần đầu + NCKH_LLM_RETRIES=4


def test_success_first_try_leaves_usage_untouched():
    gen, _ = _flaky([])
    assert llm_retry.RETRY_KEY not in llm_retry.with_retry(gen)().usage


def test_backoff_is_exponential_capped_with_jitter():
    for attempt in range(10):
        for _ in range(50):
            d = llm_retry.backoff_delay(attempt, 2.0, 60.0)
            assert 0.5 <= d <= max(0.5, min(60.0, 2.0 * 2 ** attempt))


def test_install_is_idempotent():
    import tau2.agent.llm_agent as mod
    orig = mod.generate
    try:
        llm_retry.install()
        once = mod.generate
        llm_retry.install()
        assert mod.generate is once and once._nckh_retry
    finally:
        mod.generate = orig
