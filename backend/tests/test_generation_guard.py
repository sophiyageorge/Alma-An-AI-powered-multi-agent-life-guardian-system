from threading import Event, Thread

from app.services.generation_guard import generate_if_needed, reset_generation_locks


def setup_function():
    reset_generation_locks()


def test_fresh_existing_data_never_calls_generator():
    calls = 0

    def generator():
        nonlocal calls
        calls += 1
        return "new"

    result = generate_if_needed(key="nutrition:1", existing="saved", is_stale=False, generator=generator)
    assert result.status == "existing"
    assert result.value == "saved"
    assert calls == 0


def test_missing_or_stale_data_generates_once():
    result = generate_if_needed(key="nutrition:1", existing=None, is_stale=True, generator=lambda: "generated")
    assert result.status == "generated"
    assert result.value == "generated"
    assert result.attempts == 1


def test_duplicate_generation_returns_existing_while_first_request_runs():
    started, release = Event(), Event()
    first_result = []

    def generator():
        started.set()
        release.wait(timeout=2)
        return "generated"

    worker = Thread(target=lambda: first_result.append(generate_if_needed(key="nutrition:1", existing="saved", is_stale=True, generator=generator)))
    worker.start()
    assert started.wait(timeout=1)
    second = generate_if_needed(key="nutrition:1", existing="saved", is_stale=True, generator=lambda: "duplicate")
    release.set()
    worker.join(timeout=2)

    assert second.status == "generating"
    assert second.value == "saved"
    assert first_result[0].status == "generated"


def test_failed_generation_preserves_existing_data_and_limits_attempts():
    calls = 0

    def generator():
        nonlocal calls
        calls += 1
        raise RuntimeError("LLM unavailable")

    result = generate_if_needed(key="nutrition:1", existing="saved", is_stale=True, generator=generator, max_attempts=1)
    assert result.status == "failed"
    assert result.value == "saved"
    assert calls == 1
