"""
In-memory sliding window rate limiter.
Tracks requests per user (JWT subject) within a time window.
"""

import time
import logging
from collections import defaultdict, deque

from fastapi import HTTPException, status

from app.config import get_settings

logger = logging.getLogger(__name__)


class RateLimiter:
    """
    Sliding window rate limiter using in-memory storage.

    Tracks timestamps of requests per user in a deque.
    Expired entries are lazily pruned on each check.
    """

    def __init__(self):
        # user_id -> deque of request timestamps
        self._requests: dict[str, deque] = defaultdict(deque)
        self._window_seconds: int = 60  # 1-minute window

    def _prune_expired(self, user_id: str) -> None:
        """Remove timestamps older than the sliding window."""
        cutoff = time.time() - self._window_seconds
        window = self._requests[user_id]

        while window and window[0] < cutoff:
            window.popleft()

    def check_rate_limit(self, user_id: str) -> dict:
        """
        Check if the user is within rate limits.

        Returns:
            Dict with rate limit info (remaining, reset_at)

        Raises:
            HTTPException 429 if rate limit exceeded
        """
        settings = get_settings()
        max_requests = settings.RATE_LIMIT_RPM

        self._prune_expired(user_id)
        window = self._requests[user_id]
        current_count = len(window)

        if current_count >= max_requests:
            # Calculate retry-after
            oldest = window[0]
            retry_after = int(self._window_seconds - (time.time() - oldest)) + 1

            logger.warning(
                f"Rate limit exceeded for user={user_id}, "
                f"count={current_count}/{max_requests}"
            )

            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    f"Rate limit exceeded. Maximum {max_requests} requests "
                    f"per minute. Try again in {retry_after} seconds."
                ),
                headers={"Retry-After": str(retry_after)},
            )

        # Record this request
        now = time.time()
        window.append(now)

        remaining = max_requests - len(window)
        reset_at = int(window[0] + self._window_seconds) if window else int(now + self._window_seconds)

        logger.debug(
            f"Rate limit check: user={user_id}, "
            f"used={len(window)}/{max_requests}, remaining={remaining}"
        )

        return {
            "X-RateLimit-Limit": str(max_requests),
            "X-RateLimit-Remaining": str(remaining),
            "X-RateLimit-Reset": str(reset_at),
        }

    def get_usage(self, user_id: str) -> dict:
        """Get current rate limit usage for a user without recording."""
        settings = get_settings()
        self._prune_expired(user_id)

        current = len(self._requests[user_id])
        return {
            "limit": settings.RATE_LIMIT_RPM,
            "used": current,
            "remaining": settings.RATE_LIMIT_RPM - current,
        }

    def cleanup_all(self) -> int:
        """Remove all expired entries across all users. Returns count cleaned."""
        cleaned = 0
        empty_users = []

        for user_id in self._requests:
            before = len(self._requests[user_id])
            self._prune_expired(user_id)
            after = len(self._requests[user_id])
            cleaned += before - after

            if not self._requests[user_id]:
                empty_users.append(user_id)

        # Remove empty user entries
        for user_id in empty_users:
            del self._requests[user_id]

        return cleaned


# Global singleton
rate_limiter = RateLimiter()
