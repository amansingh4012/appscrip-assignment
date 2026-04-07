# Trade Opportunities API 📈

> Enter a market sector, extract real-time web intelligence, and generate AI-driven trade analysis instantly.

![Python Version](https://img.shields.io/badge/Python-3.9%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-00a67d?logo=fastapi)
![License](https://img.shields.io/badge/License-MIT-green)
![Status](https://img.shields.io/badge/Status-Production-success)

---

## Overview

The Trade Opportunities API is a robust FastAPI service that provides real-time market analysis for Indian economic sectors. By passing a sector name, the API orchestrates a pipeline that scrapes current web data, synthesizes the findings via the Google Gemini API, and delivers a beautifully structured, comprehensive Markdown report. 

## Features

- **AI-Powered Analysis:** Leverages Google Gemini API to synthesize raw web data into executive-grade market reports.
- **Real-Time Data Collection:** Scrapes and searches the web dynamically for the latest news and market data.
- **Secure Authentication:** JWT-based user authentication and role management.
- **Robust Rate Limiting:** Enforces strict requests-per-minute (RPM) limits on a per-user basis.
- **Session Tracking:** In-memory session store tracks user behavior, requests, and queried sectors.
- **Structured Validation:** Pydantic models enforce strict input sanitization and response shaping.
- **Formatting Options:** Returns data natively as JSON or immediately as a downloadable `.md` file.

## Tech Stack

| Layer | Technology | Purpose |
| --- | --- | --- |
| **Framework** | FastAPI | High-performance async web framework |
| **Language** | Python 3 | Core application language |
| **AI Integration** | Google Gemini API | Synthesizing intelligence from raw market data |
| **Auth** | PyJWT / passlib | JSON Web Tokens and password hashing |
| **Validation** | Pydantic | Schemas for request and response validation |
| **Server** | Uvicorn | ASGI server for production deployment |
| **Data Collection** | httpx / BeautifulSoup | Asynchronous HTTP requests and web scraping |

## System Architecture

```mermaid
graph TD
    Client([Client]) -->|HTTP Request| FastAPI[FastAPI Application]
    FastAPI --> Auth[Auth Middleware]
    Auth --> RateLimiter[Rate Limiter]
    RateLimiter --> Handler[Route Handler /analyze]
    
    Handler --> Collector[Data Collector]
    Collector -->|Web Search & Scrape| Web((Web Sources))
    
    Handler --> Analyzer[AI Analyzer]
    Analyzer -->|API Call| Gemini[(Google Gemini API)]
    
    Handler --> Store[(In-Memory Session Store)]
    
    Handler --> Generator[Markdown Report Generator]
    Generator --> Response[Response Builder]
    Response --> Client
```

## Request Lifecycle

```mermaid
sequenceDiagram
    actor Client
    participant API as FastAPI
    participant Auth as Auth Layer
    participant Rate as Rate Limiter
    participant Col as Data Collector
    participant Gem as Gemini API

    Client->>API: GET /analyze/{sector}
    API->>Auth: Check JWT Token
    alt Invalid Token
        Auth-->>API: 401 Unauthorized
        API-->>Client: Error Response
    end
    
    Auth->>Rate: Check Limits
    alt Limit Exceeded
        Rate-->>API: 429 Too Many Requests
        API-->>Client: Error Response
    end
    
    Rate->>API: Valid & Within Limits
    API->>API: Validate Sector Input
    alt Invalid Sector
        API-->>Client: 422 Unprocessable Entity
    end
    
    API->>Col: Fetch current market data for {sector}
    Col-->>API: Array of Web Snippets & Articles
    
    API->>Gem: Dispatch data for AI analysis
    Gem-->>API: Structured Market Insights
    
    API->>API: Generate Markdown Report
    API-->>Client: 200 OK (JSON or .md format)
```

## Project Structure

```text
.
├── app/
│   ├── __init__.py          
│   ├── main.py              # Application entry point, lifespan, & routing
│   ├── auth.py              # JWT authentication & user management logic
│   ├── config.py            # Environment configuration & settings
│   ├── middleware.py        # Security headers & request logging
│   ├── models.py            # Pydantic schemas (Request/Response shapes)
│   ├── rate_limiter.py      # User rate limiting logic & state
│   ├── session.py           # In-memory session tracking & metric storage
│   └── services/
│       ├── ai_analyzer.py   # Google Gemini API integration and prompting
│       ├── data_collector.py# Web scraping & realtime data fetching
│       └── report_generator.py # Formats AI output into clean Markdown
├── tests/                   # Pytest suite (Unit & Integration tests)
├── requirements.txt         # Project dependencies
├── .env.example             # Template for required environment variables
└── README.md                # Project documentation
```

## Getting Started

### Prerequisites
- Python 3.11+
- Google Gemini API Key

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/your-username/trade-opportunities-api.git
   cd trade-opportunities-api
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   cp .env.example .env
   ```
   
   Here is the template for `.env.example`:
   ```dotenv
   # Google Gemini API Key (Required for AI analysis)
   GEMINI_API_KEY=your_gemini_api_key_here
   
   # JWT Secret for Auth (Change this in production)
   JWT_SECRET=super-secret-key-change-in-production-2024
   
   # Rate Limiting (Requests per minute, per user)
   RATE_LIMIT_RPM=10
   
   # Debug Mode (Set to false in production)
   DEBUG=true
   ```

5. **Run the server**
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```

## Configuration

Control the application's behavior via `.env`.

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `GEMINI_API_KEY` | **Yes** | `None` | Key for Google Gemini API data synthesis |
| `JWT_SECRET` | **Yes** | `None` | Cryptographic secret for signing JWTs |
| `RATE_LIMIT_RPM` | No | `10` | Maximum requests permitted per minute per user |
| `DEBUG` | No | `false` | Enables absolute traceback exposure on 500 errors |

## API Documentation

### `GET /health`
System health check endpoint.

**Success Response (200 OK)**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "2026-04-07T15:00:00Z"
}
```

### `POST /auth/signup`
Register a new user account.

**Request Body (`application/json`)**
```json
{
  "username": "johndoe",
  "password": "securepassword123"
}
```

**Success Response (201 Created)**
```json
{
  "message": "User registered successfully",
  "username": "johndoe",
  "role": "user"
}
```

### `POST /auth/login`
Authenticate to receive a JWT access token.

**Request Body (`application/json`)**
```json
{
  "username": "johndoe",
  "password": "securepassword123"
}
```

**Success Response (200 OK)**
```json
{
  "access_token": "eyJhbGciOiJIUzUXOi...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

### `GET /sectors`
List all predefined sectors natively supported by the internal logic (though custom sectors are allowed).

**Success Response (200 OK)**
```json
{
  "sectors": ["pharmaceuticals", "fintech", "..."],
  "note": "Custom sector names are also accepted in the /analyze endpoint."
}
```

### `GET /session`
Retrieves information regarding the current user's active session, including request counts and queried sectors.

**Request Headers:**
- `Authorization`: `Bearer <your_jwt_token>`

**Success Response (200 OK)**
```json
{
  "session_id": "usr_abcdef123",
  "request_count": 5,
  "sectors_queried": ["pharmaceuticals", "fintech"],
  "created_at": "2026-04-07T15:00:00Z",
  "last_request_at": "2026-04-07T15:30:00Z"
}
```

### `GET /analyze/{sector}`

Analyzes trade opportunities and market state for a given Indian economic sector.

**Path Parameters:**
- `sector` (string): The market sector to analyze (e.g., `pharmaceuticals`, `fintech`). Must only contain alphanumeric characters and hyphens.

**Query Parameters:**
- `format` (string): Output format. `json` (returns JSON payload) or `markdown` (downloads .md file directly). Default is `markdown`.

**Request Headers:**
- `Authorization`: `Bearer <your_jwt_token>`

**Success Response (200 OK) - `format=json`**
```json
{
  "success": true,
  "sector": "pharmaceuticals",
  "report": "# Trade Opportunity Report: Pharmaceuticals\n\n## Executive Summary...",
  "metadata": {
    "sector": "pharmaceuticals",
    "generated_at": "2026-04-07T15:00:00Z",
    "sources_count": 8,
    "model_used": "gemini-1.5-pro"
  },
  "sources": [
    {
      "title": "Indian Pharma Exports Hit Record Highs",
      "url": "https://example.com/news/pharma",
      "snippet": "Pharma exports from India grew by 15% this quarter..."
    }
  ]
}
```

**Common API Error Responses:**

| Status | Code | Meaning |
| --- | --- | --- |
| `401` | Unauthorized | Missing, invalid, or expired JWT token. |
| `422` | Unprocessable Entity | Parameter validation failed (e.g., sector format). |
| `429` | Too Many Requests | The user exceeded the configured `RATE_LIMIT_RPM`. |
| `500` | Internal Server Error | Scraping failure, AI provider outage, or generic fault. |

## Security Design

- **Authentication:** Secures all core endpoints via JSON Web Tokens (JWT). Users must retrieve a token via `/auth/login` and pass it via the `Authorization: Bearer` header. Tokens have an expiration time to limit compromised session windows.
- **Rate Limiting:** Enforced at the middleware level on a user ID (JWT sub claim) basis to prevent API abuse and cost overruns from the Gemini API. Exceeding the window limit generates a `429 Too Many Requests` with a `Retry-After` header.
- **Input Validation:** The `{sector}` path parameter is strictly filtered via Pydantic using Regex to allow only alphanumeric characters, spaces, and hyphens up to a strict length limit. This nullifies path-traversal and injection attacks into the scraping pipeline.

## Error Handling

Standardized JSON error structures are returned for all exception paths.

| Scenario | HTTP Status | Response Body Shape |
| --- | --- | --- |
| Malformed input | `422` | `{"success": false, "error": "Validation error", "detail": [...]}` |
| No Auth Token | `401` | `{"success": false, "error": "Not authenticated", "detail": null}` |
| Limit Exceeded | `429` | `{"success": false, "error": "Rate limit exceeded", "detail": null}` |
| Downstream API Outage | `500` | `{"success": false, "error": "Internal server error", "detail": "Generation failed"}` |

## Sample Output

*Below is an example of the generated Markdown returned for the sector `pharmaceuticals`.*

```markdown
# Trade Opportunity Report: Pharmaceuticals

## Executive Summary
The Indian pharmaceutical sector is experiencing tremendous tailwinds driven by rising domestic demand and expanding global export markets. The sector is positioned for continued growth propelled by increasing investments in R&D and highly favorable government PLI (Production Linked Incentive) policies.

## Top Opportunities
- **Active Pharmaceutical Ingredients (APIs):** Heavy government subsidies for domestic API manufacturing aim to reduce reliance on foreign markets, presenting highly lucrative CAPEX opportunities.
- **Biosimilars & Complex Generics:** Strong pipeline potential targeting developed markets that are currently facing a wave of patent cliffs.
- **Contract Research and Manufacturing (CRAMS):** India continues its dominance as the preferred destination for global pharma outsourcing due to an skilled and cost-efficient workforce.

## Risks
- **Regulatory Hurdles:** Stringent compliance requirements from the US FDA and EMA. Failure to comply can result in severe import bans.
- **Supply Chain Dependency:** Over-reliance on imported Key Starting Materials (KSMs) makes operations sensitive to geopolitical shocks.
- **Pricing Pressures:** Highly competitive domestic pricing combined with government-regulated price control frameworks can impact margins.

## Market Trends
- Increasing adoption of digital health technologies and AI in expediting early-stage drug discovery.
- Sustained shift towards specialized, high-margin precision therapies over traditional mass-market generics.

## Recommendations
- Aggressively diversify supply chains to mitigate risks associated with KSM import dependencies.
- Re-allocate capital towards advanced R&D to build a robust pipeline addressing approaching global patent cliffs.
- Maintain persistent, proactive audits to ensure strict adherence to international standard compliance.
```

## Development Notes / Assumptions

- **Scraping Limitations:** Web scrapers (`BeautifulSoup`) can break dynamically if target page structures change. The codebase assumes best-effort scraping with timeout fallbacks so the application degrades gracefully.
- **Statelessness Limitation:** Currently, session states and rate limit metrics are held in-memory. In a multi-worker production deployment, this would cause drift. Moving forward, this will be migrated to a centralized Redis cache.
- **AI Token Limits:** The prompts and concatenated scrapes are forcibly truncated prior to the Gemini API call to guarantee they do not exceed context window restrictions.

## License

This project is licensed under the MIT License. See the `LICENSE` file for details.
