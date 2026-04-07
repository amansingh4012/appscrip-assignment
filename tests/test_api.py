"""
Tests for the Trade Opportunities API.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


# ─── Helper ──────────────────────────────────────────────────
def _login(username: str = "admin", password: str = "admin123") -> str:
    """Helper: login and return the JWT token."""
    response = client.post(
        "/auth/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


# ─── Health ──────────────────────────────────────────────────
class TestHealthCheck:
    """Tests for the /health endpoint."""

    def test_health_check(self):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "timestamp" in data


# ─── Authentication ──────────────────────────────────────────
class TestAuthentication:
    """Tests for JWT authentication."""

    def test_login_success(self):
        """Test successful login with valid credentials."""
        response = client.post(
            "/auth/login",
            json={"username": "admin", "password": "admin123"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["expires_in"] > 0

    def test_login_all_users(self):
        """Test login works for all demo accounts."""
        accounts = [
            ("admin", "admin123"),
            ("analyst", "analyst123"),
            ("demo", "demo1234"),
        ]
        for username, password in accounts:
            response = client.post(
                "/auth/login",
                json={"username": username, "password": password},
            )
            assert response.status_code == 200, f"Login failed for {username}"

    def test_login_wrong_password(self):
        """Test login fails with wrong password."""
        response = client.post(
            "/auth/login",
            json={"username": "admin", "password": "wrongpass"},
        )
        assert response.status_code == 401

    def test_login_wrong_username(self):
        """Test login fails with non-existent user."""
        response = client.post(
            "/auth/login",
            json={"username": "nouser", "password": "admin123"},
        )
        assert response.status_code == 401

    def test_login_short_username(self):
        """Test validation: username too short."""
        response = client.post(
            "/auth/login",
            json={"username": "ab", "password": "admin123"},
        )
        assert response.status_code == 422

    def test_login_short_password(self):
        """Test validation: password too short."""
        response = client.post(
            "/auth/login",
            json={"username": "admin", "password": "short"},
        )
        assert response.status_code == 422


# ─── Sectors ─────────────────────────────────────────────────
class TestSectors:
    """Tests for the /sectors endpoint."""

    def test_list_sectors(self):
        response = client.get("/sectors")
        assert response.status_code == 200
        data = response.json()
        assert "sectors" in data
        assert isinstance(data["sectors"], list)
        assert "pharmaceuticals" in data["sectors"]
        assert "technology" in data["sectors"]


# ─── Analyze Endpoint ────────────────────────────────────────
class TestAnalyzeEndpoint:
    """Tests for the /analyze/{sector} endpoint."""

    def test_analyze_no_auth(self):
        """Test that /analyze requires authentication."""
        response = client.get("/analyze/pharmaceuticals")
        assert response.status_code in (401, 403)

    def test_analyze_invalid_sector(self):
        """Test with an invalid sector name (too short after sanitization)."""
        token = _login()
        response = client.get(
            "/analyze/!!",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 422

    def test_analyze_sector_too_short(self):
        """Test with sector name that's too short."""
        token = _login()
        response = client.get(
            "/analyze/a",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 422

    def test_analyze_with_expired_token(self):
        """Test that an invalid/fake token is rejected."""
        response = client.get(
            "/analyze/technology",
            headers={"Authorization": "Bearer fake.invalid.token"},
        )
        assert response.status_code == 401


# ─── Session ─────────────────────────────────────────────────
class TestSession:
    """Tests for session tracking."""

    def test_session_info_requires_auth(self):
        """Test that /session requires authentication."""
        response = client.get("/session")
        assert response.status_code in (401, 403)

    def test_session_info(self):
        """Test getting session info with valid token."""
        token = _login()
        response = client.get(
            "/session",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "session_id" in data
        assert "request_count" in data


# ─── Security Headers ────────────────────────────────────────
class TestSecurityHeaders:
    """Tests for security headers."""

    def test_security_headers_present(self):
        """Test that security headers are set on responses."""
        response = client.get("/health")
        assert response.headers.get("X-Content-Type-Options") == "nosniff"
        assert response.headers.get("X-Frame-Options") == "DENY"
        assert "X-Request-ID" in response.headers
        assert "X-Response-Time" in response.headers
