"""
JWT Authentication module.
Simple username/password login → JWT token flow.
"""

import uuid
import hashlib
import logging
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt

from app.config import get_settings

logger = logging.getLogger(__name__)

# ─── Security scheme for Swagger UI ─────────────────────────
security_scheme = HTTPBearer(
    scheme_name="JWT",
    description="Enter JWT token obtained from POST /auth/login",
)

# ─── In-memory user store (no DB required) ──────────────────
# Passwords hashed with SHA-256 for demonstration.
# In production, use bcrypt/argon2 + a real user store.
_USERS: dict[str, dict] = {
    "admin": {
        "password_hash": hashlib.sha256("admin123".encode()).hexdigest(),
        "role": "admin",
    },
    "analyst": {
        "password_hash": hashlib.sha256("analyst123".encode()).hexdigest(),
        "role": "analyst",
    },
    "demo": {
        "password_hash": hashlib.sha256("demo1234".encode()).hexdigest(),
        "role": "viewer",
    },
}


def _hash_password(password: str) -> str:
    """Hash a password with SHA-256."""
    return hashlib.sha256(password.encode()).hexdigest()


def authenticate_user(username: str, password: str) -> dict | None:
    """
    Validate username + password against the user store.

    Returns:
        User dict if valid, None otherwise.
    """
    user = _USERS.get(username)
    if not user:
        return None

    if user["password_hash"] != _hash_password(password):
        return None

    return {"username": username, "role": user["role"]}


def register_user(username: str, password: str) -> dict:
    """
    Register a new user in the in-memory store.

    Returns:
        User dict on success.

    Raises:
        HTTPException 409 if username already taken.
    """
    if username in _USERS:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Username '{username}' is already taken",
        )

    _USERS[username] = {
        "password_hash": _hash_password(password),
        "role": "viewer",  # new users get viewer role
    }

    logger.info(f"New user registered: {username}")
    return {"username": username, "role": "viewer"}


def create_access_token(username: str, role: str) -> tuple[str, int]:
    """
    Create a signed JWT access token.

    Returns:
        Tuple of (token_string, expires_in_seconds)
    """
    settings = get_settings()
    expires_delta = timedelta(minutes=settings.JWT_EXPIRY_MINUTES)
    expires_in = int(expires_delta.total_seconds())
    expire = datetime.now(timezone.utc) + expires_delta

    payload = {
        "sub": username,
        "role": role,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "jti": str(uuid.uuid4()),
    }

    token = jwt.encode(
        payload,
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )

    logger.info(f"JWT issued for user={username}, role={role}")
    return token, expires_in


def verify_token(token: str) -> dict:
    """Verify and decode a JWT token. Raises 401 on failure."""
    settings = get_settings()

    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
        )
        return payload
    except JWTError as e:
        logger.warning(f"JWT verification failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials, Depends(security_scheme)
    ],
) -> dict:
    """
    FastAPI dependency — extracts and validates the current user from JWT.
    Inject with: user: dict = Depends(get_current_user)
    """
    payload = verify_token(credentials.credentials)

    username = payload.get("sub")
    if username is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token: missing subject",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return payload
