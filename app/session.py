"""
In-memory session tracking.
Tracks API usage per user: request counts, sectors queried, timestamps.
"""

import time
import logging
from datetime import datetime, timezone
from dataclasses import dataclass, field

from app.config import get_settings

logger = logging.getLogger(__name__)


@dataclass
class Session:
    """Represents a user session."""

    session_id: str
    created_at: float = field(default_factory=time.time)
    last_request_at: float = field(default_factory=time.time)
    request_count: int = 0
    sectors_queried: list[str] = field(default_factory=list)

    def record_request(self, sector: str | None = None) -> None:
        """Record a new request in this session."""
        self.request_count += 1
        self.last_request_at = time.time()

        if sector and sector not in self.sectors_queried:
            self.sectors_queried.append(sector)

    def to_dict(self) -> dict:
        """Convert to serializable dict."""
        return {
            "session_id": self.session_id,
            "request_count": self.request_count,
            "sectors_queried": self.sectors_queried,
            "created_at": datetime.fromtimestamp(
                self.created_at, tz=timezone.utc
            ).isoformat(),
            "last_request_at": datetime.fromtimestamp(
                self.last_request_at, tz=timezone.utc
            ).isoformat(),
        }

    def is_stale(self, ttl_minutes: int) -> bool:
        """Check if session has been inactive beyond TTL."""
        return (time.time() - self.last_request_at) > (ttl_minutes * 60)


class SessionStore:
    """In-memory session store with auto-cleanup."""

    def __init__(self):
        self._sessions: dict[str, Session] = {}

    def get_or_create(self, user_id: str) -> Session:
        """Get existing session or create a new one."""
        if user_id not in self._sessions:
            self._sessions[user_id] = Session(session_id=user_id)
            logger.info(f"New session created: {user_id}")

        return self._sessions[user_id]

    def record_request(self, user_id: str, sector: str | None = None) -> Session:
        """Record a request for a user session."""
        session = self.get_or_create(user_id)
        session.record_request(sector)
        return session

    def get_session(self, user_id: str) -> Session | None:
        """Get a session by user ID."""
        return self._sessions.get(user_id)

    def cleanup_stale(self) -> int:
        """Remove stale sessions. Returns count removed."""
        settings = get_settings()
        ttl = settings.SESSION_TTL_MINUTES

        stale_ids = [
            uid
            for uid, session in self._sessions.items()
            if session.is_stale(ttl)
        ]

        for uid in stale_ids:
            del self._sessions[uid]
            logger.debug(f"Cleaned up stale session: {uid}")

        return len(stale_ids)

    @property
    def active_count(self) -> int:
        """Number of active sessions."""
        return len(self._sessions)


# Global singleton
session_store = SessionStore()
