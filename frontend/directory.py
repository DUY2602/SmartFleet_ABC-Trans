"""Short-lived cache for backend reference data.

Branch and customer directories are read on almost every operational screen but
change rarely. Each uncached lookup is a full Flask -> FastAPI -> Supabase round
trip (~0.9s against the hosted project), so an administrator opening the order
register paid roughly 2.6s of sequential waiting before anything rendered.

The cache is deliberately short. Reference data added during a demo appears
within one TTL window, and any write path can call :func:`invalidate` to drop the
entry immediately.
"""

from __future__ import annotations

import threading
import time
from typing import Any, Callable

#: Seconds a directory response stays fresh. Short enough that a branch or
#: customer created mid-demo shows up without a restart.
DEFAULT_TTL_SECONDS = 30.0

_lock = threading.Lock()
_entries: dict[str, tuple[float, Any]] = {}


def cached(key: str, loader: Callable[[], Any], *, ttl: float = DEFAULT_TTL_SECONDS) -> Any:
    """Return ``loader()`` for ``key``, reusing a recent result when possible.

    ``loader`` runs outside the lock so a slow backend call never blocks readers
    of unrelated keys; a benign duplicate fetch under concurrency is cheaper than
    holding the lock across a network round trip.
    """
    now = time.monotonic()
    with _lock:
        entry = _entries.get(key)
        if entry is not None and entry[0] > now:
            return entry[1]

    value = loader()

    with _lock:
        _entries[key] = (time.monotonic() + ttl, value)
    return value


def invalidate(key: str | None = None) -> None:
    """Drop one cached key, or the whole cache when ``key`` is ``None``."""
    with _lock:
        if key is None:
            _entries.clear()
        else:
            _entries.pop(key, None)
