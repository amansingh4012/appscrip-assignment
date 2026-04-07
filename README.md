# Trade Opportunities API 📊

A FastAPI service that analyzes market data and provides trade opportunity insights for specific sectors in India. Powered by **Google Gemini AI** and live web data via DuckDuckGo search.

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.11+**
- **Google Gemini API Key** — [Get one free](https://aistudio.google.com/apikey)

### 1. Clone & Setup

```bash
cd assignment

# Create virtual environment
python -m venv venv

# Activate (Windows)
.\venv\Scripts\activate

# Activate (macOS/Linux)
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment

```bash
# Copy the example env file
copy .env.example .env   # Windows
# cp .env.example .env   # macOS/Linux

# Edit .env and add your Gemini API key
# GEMINI_API_KEY=your_actual_key_here
```

### 4. Run the Server

```bash
uvicorn app.main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`

---

## 📖 API Documentation

Once running, visit:
- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

## 🔑 Authentication (JWT)

The API uses **JWT (JSON Web Token)** authentication. All protected endpoints require a valid token.

### Login Flow

```
POST /auth/login  →  JWT Token  →  Use in Authorization header
```

### Step 1: Login

```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin123"}'
```

Response:
```json
{
  "access_token": "eyJhbGciOi...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

### Step 2: Use Token

Pass the token in the `Authorization` header for all protected endpoints:

```bash
curl -H "Authorization: Bearer eyJhbGciOi..." \
     http://localhost:8000/analyze/pharmaceuticals
```

### Demo Accounts

| Username | Password | Role |
|----------|----------|------|
| `admin` | `admin123` | Admin |
| `analyst` | `analyst123` | Analyst |
| `demo` | `demo1234` | Viewer |

### Token Details
- **Algorithm**: HS256
- **Expiry**: 60 minutes (configurable)
- **Payload**: `sub` (username), `role`, `exp`, `iat`, `jti`

---

## 📊 Main Endpoint

### `GET /analyze/{sector}`

Analyze trade opportunities for a given Indian market sector.

**Authentication required:** Bearer token in Authorization header.

```bash
# Full flow
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}' | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

curl -H "Authorization: Bearer $TOKEN" \
     http://localhost:8000/analyze/pharmaceuticals
```

### Available Sectors

```
pharmaceuticals, technology, agriculture, textiles, automotive,
chemicals, energy, infrastructure, financial-services, fmcg,
healthcare, manufacturing, mining, real-estate, telecommunications,
defense, e-commerce, renewable-energy, food-processing, logistics
```

Custom sector names are also accepted.

### Response Format

**By default**, this endpoint downloads a complete **markdown document** (`trade_report_{sector}.md`) that can be viewed in any markdown editor.

If you prefer a JSON response, append `?format=json` to the URL:

```bash
curl -H "Authorization: Bearer $TOKEN" \
     "http://localhost:8000/analyze/pharmaceuticals?format=json"
```

Which returns:
```json
{
  "success": true,
  "sector": "pharmaceuticals",
  "report": "# Trade Opportunity Report: Pharmaceuticals Sector — India\n\n## Executive Summary\n...",
  "metadata": {
    "sector": "pharmaceuticals",
    "generated_at": "2026-04-07T15:00:00Z",
    "sources_count": 12,
    "model_used": "llama-3.3-70b-versatile",
    "disclaimer": "This report is AI-generated..."
  },
  "sources": [
    {
      "title": "India Pharma Market Report 2026",
      "url": "https://example.com/...",
      "snippet": "The Indian pharmaceutical market..."
    }
  ]
}
```

---

## 🔒 Security Features

| Feature | Implementation |
|---------|---------------|
| **Authentication** | JWT with username/password login |
| **Password Hashing** | SHA-256 hashed (bcrypt in production) |
| **Rate Limiting** | 10 requests/minute per user (sliding window) |
| **Input Validation** | Pydantic models + regex sanitization |
| **Security Headers** | X-Content-Type-Options, X-Frame-Options, HSTS, etc. |
| **CORS** | Configurable cross-origin resource sharing |
| **Error Handling** | Standardized error responses, no stack traces in production |
| **Request Logging** | All requests logged with timing + request ID |

---

## 🏗 Architecture

```
┌─────────────────────────────────────────────────┐
│                   API Layer                      │
│  FastAPI + JWT Auth + Rate Limiter + Sessions    │
└──────────────────────┬──────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────┐
│                Service Layer                     │
│  AI Analyzer (Gemini) + Report Generator         │
└──────────────────────┬──────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────┐
│                 Data Layer                        │
│  DuckDuckGo Search + Web Scraping (httpx + BS4)  │
└─────────────────────────────────────────────────┘
```

### Project Structure

```
assignment/
├── app/
│   ├── __init__.py           # Package init
│   ├── main.py               # FastAPI app, endpoints, middleware setup
│   ├── config.py             # Pydantic settings (env-based)
│   ├── auth.py               # JWT authentication (login → token)
│   ├── rate_limiter.py       # Sliding window rate limiter (in-memory)
│   ├── models.py             # Pydantic request/response models
│   ├── session.py            # In-memory session tracking
│   ├── middleware.py         # Security headers + request logging
│   └── services/
│       ├── __init__.py
│       ├── data_collector.py # DuckDuckGo search + web scraping
│       ├── ai_analyzer.py    # Google Gemini integration
│       └── report_generator.py # Markdown report assembly
├── tests/
│   ├── __init__.py
│   └── test_api.py           # API endpoint tests
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 🧪 Running Tests

```bash
pytest tests/ -v
```

---

## 🛠 API Endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/health` | ❌ | Health check |
| `POST` | `/auth/login` | ❌ | Login → JWT token |
| `GET` | `/sectors` | ❌ | List available sectors |
| `GET` | `/analyze/{sector}` | ✅ | Analyze sector opportunities |
| `GET` | `/session` | ✅ | View session statistics |

---

## ⚙️ Configuration

All settings are configurable via environment variables (`.env` file):

| Variable | Default | Description |
|----------|---------|-------------|
| `GEMINI_API_KEY` | — | Google Gemini API key (required) |
| `JWT_SECRET` | auto-generated | Secret for JWT signing |
| `JWT_EXPIRY_MINUTES` | `60` | Token expiry time |
| `RATE_LIMIT_RPM` | `10` | Max requests per minute |
| `SESSION_TTL_MINUTES` | `120` | Session auto-cleanup time |
| `DEBUG` | `false` | Enable debug mode |

---

## 📝 License

This project is for educational/assignment purposes.
