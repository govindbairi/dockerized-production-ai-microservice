# Dockerized Production AI Microservice

A container-ready AI inference server built with **Python**, **FastAPI**, and **Docker** featuring sliding-window rate limiting, unique Request ID tracing, automated health checks, and live telemetry metrics.

## Why I Built This
Moving an AI application from a local script to a live cloud server requires production engineering controls. Without rate limits, health probes, or consistent packaging, services fail under traffic spikes or behave differently across environments.

This repository wraps the AI API inside a hardened Docker container with:
1. **Sliding-Window Rate Limiting:** Protects `/v1/` endpoints from traffic bursts (`429 Too Many Requests`).
2. **Request ID & Latency Tracing:** Attaches `X-Request-ID` and `X-Response-Time-Ms` headers to every response for easy log debugging.
3. **Health Checks (`/health`) & Telemetry (`/metrics`):** Enables container orchestrators (Docker, Render, AWS ECS) to monitor uptime and automatically restart unhealthy containers.
4. **Non-Root Docker Security:** Runs inside `python:3.11-slim` under a restricted `appuser` account with a built-in `HEALTHCHECK`.

## Architecture Flow
```text
Client / Cloud Load Balancer
             │
             ▼
┌──────────────────────────────────────────────────────────┐
│ Docker Container (python:3.11-slim | non-root appuser)   │
│                                                          │
│  ┌────────────────────┐      ┌────────────────────────┐  │
│  │  HTTP Middleware   │─────►│   FastAPI Async Core   │  │
│  │ • Request ID Trace │      │  • POST /v1/predict    │  │
│  │ • Rate Limiter     │      │  • GET /health         │  │
│  └────────────────────┘      │  • GET /metrics        │  │
│                              └────────────────────────┘  │
└──────────────────────────────────────────────────────────┘
```

## Project Structure
```text
dockerized-production-ai-microservice/
├── server.py            # FastAPI server with rate limiting, tracing, health, and metrics endpoints
├── Dockerfile           # Slim, non-root production container definition with HEALTHCHECK
├── docker-compose.yml   # Single-command local orchestration and environment configuration
├── requirements.txt     # Minimal dependencies (fastapi, uvicorn, pydantic)
├── .gitignore           # Ignores Python cache and virtual environments
└── README.md            # Project documentation and setup guide
```

## Prerequisites
- **Option A (Recommended):** Docker & Docker Compose
- **Option B (Local Python):** Python 3.10 or higher & `pip`

## Installation & Quickstart

### Option A: Run with Docker (Recommended)

#### 1. Clone the repository
```bash
git clone [https://github.com/](https://github.com/)<your-username>/dockerized-production-ai-microservice.git
cd dockerized-production-ai-microservice
```

#### 2. Build and start the container
```bash
docker compose up --build -d
```

#### 3. Check container health status
```bash
docker ps
```

---

### Option B: Run Locally with Python

#### 1. Create and activate a virtual environment
**On Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**On macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

#### 2. Install dependencies & run server
```bash
pip install -r requirements.txt
python server.py
```

## Testing the Endpoints

### 1. Check Server Health
```bash
curl [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)
```

### 2. Send an AI Prediction Request
```bash
curl -X POST "[http://127.0.0.1:8000/v1/predict](http://127.0.0.1:8000/v1/predict)" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Summarize system status", "temperature": 0.2}'
```

### 3. View Live Metrics
```bash
curl [http://127.0.0.1:8000/metrics](http://127.0.0.1:8000/metrics)
```

## Tech Stack
- **Language:** Python 3.11
- **Web Framework:** FastAPI & Uvicorn
- **Validation:** Pydantic v2
- **Containerization:** Docker & Docker Compose
