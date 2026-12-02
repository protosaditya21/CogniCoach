"""In-memory conversation sessions with TTL expiry and size caps.

For multiple server replicas, swap this for Redis or a database (see docs/DEPLOYMENT.md).
"""

from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass, field


@dataclass
class Session:
    id: str
    subject: str
    level: str
    mode: str
    messages: list[dict] = field(default_factory=list)
    last_seen: float = field(default_factory=time.time)


class SessionStore:
    def __init__(self, ttl: int = 3600, max_sessions: int = 1000, max_history: int = 30) -> None:
        self._ttl = ttl
        self._max = max_sessions
        self._max_history = max_history
        self._data: dict[str, Session] = {}
        self._lock = threading.Lock()

    def _purge(self, now: float) -> None:
        for sid in [s for s, v in self._data.items() if now - v.last_seen > self._ttl]:
            del self._data[sid]
        while len(self._data) >= self._max:  # evict the stalest
            oldest = min(self._data, key=lambda s: self._data[s].last_seen)
            del self._data[oldest]

    def create(self, subject: str, level: str, mode: str) -> Session:
        with self._lock:
            self._purge(time.time())
            sess = Session(id=uuid.uuid4().hex, subject=subject, level=level, mode=mode)
            self._data[sess.id] = sess
            return sess

    def get(self, sid: str) -> Session | None:
        with self._lock:
            sess = self._data.get(sid)
            if sess and time.time() - sess.last_seen > self._ttl:
                del self._data[sid]
                return None
            if sess:
                sess.last_seen = time.time()
            return sess

    def append(self, sess: Session, role: str, content: str) -> None:
        with self._lock:
            sess.messages.append({"role": role, "content": content})
            if len(sess.messages) > self._max_history:
                sess.messages = sess.messages[-self._max_history :]
            # The API requires the first message to be from the user.
            while sess.messages and sess.messages[0]["role"] != "user":
                sess.messages.pop(0)

    def delete(self, sid: str) -> bool:
        with self._lock:
            return self._data.pop(sid, None) is not None
