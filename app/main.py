"""
Trade Opportunities API — Main FastAPI Application.

Analyzes market data and provides trade opportunity insights
for specific sectors in India.
"""

import time
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Depends, HTTPException, status, Response, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse

from app.config import get_settings
from app.auth import (
    get_current_user,
    authenticate_user,
    create_access_token,
    register_user,
)
from app.rate_limiter import rate_limiter
from app.session import session_store
from app.middleware import SecurityHeadersMiddleware, RequestLoggingMiddleware
from app.models import (
    SectorParam,
    LoginRequest,
    SignupRequest,
    SignupResponse,
    TokenResponse,
    AnalysisResponse,
    AnalysisMetadata,
    SourceInfo,
    ErrorResponse,
    HealthResponse,
    SessionInfo,
    ALLOWED_SECTORS,
)
from app.services.data_collector import data_collector
from app.services.ai_analyzer import ai_analyzer
from app.services.report_generator import report_generator

# ─── Logging Setup ───────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# ─── Lifespan (startup/shutdown) ─────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    settings = get_settings()
    logger.info(f"🚀 Starting {settings.APP_TITLE} v{settings.APP_VERSION}")
    logger.info(f"   Rate limit: {settings.RATE_LIMIT_RPM} req/min")
    logger.info(f"   Debug mode: {settings.DEBUG}")

    yield  # Application runs here

    # Shutdown
    logger.info("🛑 Shutting down...")
    await data_collector.close()
    logger.info("   Resources cleaned up.")


# ─── FastAPI App ─────────────────────────────────────────────
settings = get_settings()

app = FastAPI(
    title=settings.APP_TITLE,
    description=settings.APP_DESCRIPTION,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
        422: {"model": ErrorResponse, "description": "Validation error"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
)

# ─── Middleware ───────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestLoggingMiddleware)


# ─── Exception Handlers ─────────────────────────────────────
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": exc.detail,
            "detail": None,
            "status_code": exc.status_code,
        },
        headers=getattr(exc, "headers", None),
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": "Internal server error",
            "detail": str(exc) if settings.DEBUG else None,
            "status_code": 500,
        },
    )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


# ─── Health Check ────────────────────────────────────────────
@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["System"],
    summary="Health check",
)
async def health_check():
    """Check if the API is running and healthy."""
    return HealthResponse(
        status="healthy",
        version=settings.APP_VERSION,
        timestamp=datetime.now(timezone.utc),
    )


# ─── Authentication ──────────────────────────────────────────
@app.post(
    "/auth/login",
    response_model=TokenResponse,
    tags=["Authentication"],
    summary="Login to get a JWT token",
    description=(
        "Authenticate with username and password to receive a JWT token. "
        "Use the token in the Authorization header as: `Bearer <token>`. "
        "Demo accounts: `admin/admin123`, `analyst/analyst123`, `demo/demo1234`"
    ),
)
async def login(body: LoginRequest):
    """Authenticate and issue a JWT token."""
    user = authenticate_user(body.username, body.password)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token, expires_in = create_access_token(
        username=user["username"],
        role=user["role"],
    )

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=expires_in,
    )


@app.post(
    "/auth/signup",
    response_model=SignupResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Authentication"],
    summary="Register a new user",
    description=(
        "Create a new account with username and password. "
        "After signup, use `/auth/login` to get your JWT token."
    ),
)
async def signup(body: SignupRequest):
    """Register a new user account."""
    user = register_user(body.username, body.password)

    return SignupResponse(
        message="User registered successfully",
        username=user["username"],
        role=user["role"],
    )


# ─── Sector Info ─────────────────────────────────────────────
@app.get(
    "/sectors",
    tags=["Information"],
    summary="List available sectors",
    description="Get the list of pre-defined sector names. Custom sectors are also accepted.",
)
async def list_sectors():
    """List all pre-defined sector names."""
    return {
        "sectors": ALLOWED_SECTORS,
        "note": "Custom sector names are also accepted in the /analyze endpoint.",
    }


# ─── Main Analysis Endpoint ─────────────────────────────────
@app.get(
    "/analyze/{sector}",
    response_model=AnalysisResponse,
    tags=["Analysis"],
    summary="Analyze trade opportunities for a sector",
    description=(
        "Accepts a sector name and returns a comprehensive markdown report "
        "with current trade opportunities in India. The report includes "
        "market overview, export/import opportunities, regulatory landscape, "
        "risk assessment, and actionable recommendations."
    ),
    responses={
        200: {
            "description": "Successful analysis",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "sector": "pharmaceuticals",
                        "report": "# Trade Opportunity Report: Pharmaceuticals...",
                        "metadata": {
                            "sector": "pharmaceuticals",
                            "generated_at": "2026-04-07T15:00:00Z",
                            "sources_count": 8,
                            "model_used": "gemini-2.0-flash",
                        },
                        "sources": [],
                    }
                }
            },
        }
    },
)
async def analyze_sector(
    sector: str,
    response: Response,
    user: dict = Depends(get_current_user),
    format: str = Query(
        default="markdown",
        description="Response format: 'markdown' (default, downloads .md file) or 'json'",
        pattern="^(json|markdown)$",
    ),
):
    """
    Main endpoint: analyze trade opportunities for a given Indian market sector.

    **Workflow:**
    1. Validate & sanitize sector input
    2. Check rate limits
    3. Search for current market data
    4. Analyze with Groq AI
    5. Generate structured markdown report

    **Authentication required:** Pass JWT token as `Bearer <token>` in Authorization header.
    Get a token from `POST /auth/login` with valid credentials.

    **Format options:**
    - `?format=markdown` — (default) downloads the report as a `.md` file
    - `?format=json` — returns JSON with report, metadata, sources
    """
    start_time = time.time()
    user_id = user.get("sub", "unknown")

    # ── Step 1: Validate sector input ──
    try:
        sector = SectorParam.validate(sector)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        )

    logger.info(f"Analysis requested: sector={sector}, user={user_id}")

    # ── Step 2: Rate limiting ──
    rate_info = rate_limiter.check_rate_limit(user_id)
    for header_name, header_value in rate_info.items():
        response.headers[header_name] = header_value

    # ── Step 3: Track session ──
    session = session_store.record_request(user_id, sector)

    # ── Step 4: Collect market data ──
    try:
        market_items = await data_collector.search_market_data(sector)
    except Exception as e:
        logger.error(f"Data collection failed: {e}")
        market_items = []

    if not market_items:
        logger.warning(f"No market data found for sector: {sector}")

    # Convert to dicts for the analyzer
    market_data_dicts = [
        {
            "title": item.title,
            "url": item.url,
            "snippet": item.snippet,
            "content": item.content,
        }
        for item in market_items
    ]

    # ── Step 5: AI Analysis ──
    ai_analysis = await ai_analyzer.analyze_sector(sector, market_data_dicts)

    # ── Step 6: Generate report ──
    generation_time = time.time() - start_time
    full_report = report_generator.generate(
        sector=sector,
        ai_analysis=ai_analysis,
        sources=market_data_dicts,
        generation_time=generation_time,
    )

    total_time = time.time() - start_time
    logger.info(
        f"Analysis complete: sector={sector}, "
        f"sources={len(market_data_dicts)}, time={total_time:.2f}s"
    )

    # ── Step 7: Return response ──
    if format == "markdown":
        # Return as downloadable .md file
        filename = f"trade_report_{sector}.md"
        return PlainTextResponse(
            content=full_report,
            media_type="text/markdown",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
            },
        )

    # Default: JSON response
    sources = [
        SourceInfo(
            title=item.get("title", ""),
            url=item.get("url", ""),
            snippet=item.get("snippet", ""),
        )
        for item in market_data_dicts
    ]

    metadata = AnalysisMetadata(
        sector=sector,
        generated_at=datetime.now(timezone.utc),
        sources_count=len(sources),
        model_used="llama-3.3-70b-versatile",
    )

    return AnalysisResponse(
        success=True,
        sector=sector,
        report=full_report,
        metadata=metadata,
        sources=sources,
    )


# ─── Session Info ────────────────────────────────────────────
@app.get(
    "/session",
    response_model=SessionInfo,
    tags=["Session"],
    summary="Get current session info",
    description="View your current session statistics including request count and sectors queried.",
)
async def get_session_info(user: dict = Depends(get_current_user)):
    """Get the current user's session information."""
    user_id = user.get("sub", "unknown")
    session = session_store.get_or_create(user_id)
    info = session.to_dict()

    return SessionInfo(
        session_id=info["session_id"],
        request_count=info["request_count"],
        sectors_queried=info["sectors_queried"],
        created_at=info["created_at"],
        last_request_at=info["last_request_at"],
    )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Entry point
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
