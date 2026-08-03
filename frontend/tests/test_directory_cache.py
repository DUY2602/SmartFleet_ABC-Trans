import time

from frontend import directory


def setup_function() -> None:
    directory.invalidate()


def test_repeated_lookups_reuse_one_backend_call() -> None:
    calls = []

    def loader():
        calls.append(1)
        return ["branch-a"]

    first = directory.cached("branches", loader)
    second = directory.cached("branches", loader)

    assert first == second == ["branch-a"]
    assert len(calls) == 1


def test_separate_keys_do_not_share_a_slot() -> None:
    directory.cached("branches", lambda: ["branch"])
    customers = directory.cached("customers", lambda: ["customer"])

    assert customers == ["customer"]
    assert directory.cached("branches", lambda: ["unused"]) == ["branch"]


def test_entry_expires_after_its_ttl() -> None:
    calls = []

    def loader():
        calls.append(1)
        return len(calls)

    assert directory.cached("branches", loader, ttl=0.01) == 1
    time.sleep(0.02)
    assert directory.cached("branches", loader, ttl=0.01) == 2
    assert len(calls) == 2


def test_invalidate_drops_one_key_then_everything() -> None:
    directory.cached("branches", lambda: ["stale"])
    directory.cached("customers", lambda: ["kept"])

    directory.invalidate("branches")
    assert directory.cached("branches", lambda: ["fresh"]) == ["fresh"]
    assert directory.cached("customers", lambda: ["ignored"]) == ["kept"]

    directory.invalidate()
    assert directory.cached("customers", lambda: ["reloaded"]) == ["reloaded"]
