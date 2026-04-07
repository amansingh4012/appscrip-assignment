"""
Pydantic models for request validation and response serialization.
"""

from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from typing import Optional
import re


# Allowed sectors for validation
ALLOWED_SECTORS = [
    "pharmaceuticals",
    "technology",
    "agriculture",
    "textiles",
    "automotive",
    "chemicals",
    "energy",
    "infrastructure",
    "financial-services",
    "fmcg",
    "healthcare",
    "manufacturing",
    "mining",
    "real-estate",
    "telecommunications",
    "defense",
    "e-commerce",
    "renewable-energy",
    "food-processing",
    "logistics",
]


class SectorParam:
    """Sector name validator used as a path parameter dependency."""

    @staticmethod
    def validate(sector: str) -> str:
        """Validate and sanitize sector input."""
        # Normalize: lowercase, strip, replace spaces with hyphens
        sector = sector.strip().lower().replace(" ", "-")

        # Remove any non-alphanumeric characters except hyphens
        sector = re.sub(r"[^a-z0-9\-]", "", sector)

        # Length check
        if len(sector) < 2 or len(sector) > 50:
            raise ValueError(
                "Sector name must be between 2 and 50 characters."
            )

        # Check if sector is in allowed list or is a reasonable custom sector
        if sector not in ALLOWED_SECTORS:
            # Allow custom sectors but log a warning
            if not re.match(r"^[a-z][a-z0-9\-]*[a-z0-9]$", sector):
                raise ValueError(
                    "Invalid sector name format. Use lowercase letters, "
                    "numbers, and hyphens only."
                )

        return sector


class LoginRequest(BaseModel):
    """Request model for JWT login."""

    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        description="Username for authentication",
    )
    password: str = Field(
        ...,
        min_length=6,
        max_length=128,
        description="Password for authentication",
    )


class SignupRequest(BaseModel):
    """Request model for user registration."""

    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        pattern=r"^[a-zA-Z0-9_]+$",
        description="Username (alphanumeric and underscores only)",
    )
    password: str = Field(
        ...,
        min_length=6,
        max_length=128,
        description="Password (minimum 6 characters)",
    )


class SignupResponse(BaseModel):
    """Response model for successful registration."""

    message: str = "User registered successfully"
    username: str
    role: str

class TokenResponse(BaseModel):
    """Response model for authentication endpoints."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int = Field(description="Token expiry in seconds")


class SourceInfo(BaseModel):
    """Information about a data source used in analysis."""

    title: str
    url: str
    snippet: Optional[str] = None


class AnalysisMetadata(BaseModel):
    """Metadata about the analysis report."""

    sector: str
    generated_at: datetime
    sources_count: int
    model_used: str = "llama-3.3-70b-versatile"
    disclaimer: str = (
        "This report is AI-generated based on publicly available data. "
        "It should not be considered as financial or investment advice."
    )


class AnalysisResponse(BaseModel):
    """Full response model for the /analyze/{sector} endpoint."""

    success: bool = True
    sector: str
    report: str = Field(description="Structured markdown analysis report")
    metadata: AnalysisMetadata
    sources: list[SourceInfo] = []


class ErrorResponse(BaseModel):
    """Standardized error response."""

    success: bool = False
    error: str
    detail: Optional[str] = None
    status_code: int


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "healthy"
    version: str
    timestamp: datetime


class SessionInfo(BaseModel):
    """Session information for tracking."""

    session_id: str
    request_count: int
    sectors_queried: list[str]
    created_at: datetime
    last_request_at: datetime
