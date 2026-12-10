import os
import time
import uuid
from collections import defaultdict, deque
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

APP_NAME = os.getenv("APP_NAME", "Production AI Microservice")
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
RATE_LIMIT_MAX_REQUESTS = int(os.getenv("RATE_LIMIT_MAX_REQUESTS", "10"))
RATE_LIMIT_WINDOW_SEC = int(os.getenv("RATE_LIMIT_WINDOW_SEC", "60"))

app = FastAPI(title=APP_NAME, version=APP_VERSION)

# In-memory telemetry & sliding-window rate limiter store
START_TIME = time.time()
REQUEST_LOG: dict[str, deque[float]] = defaultdict(deque)
METRICS = {
    "total_requests": 0,
    "successful_predictions": 0,
    "rate_limited_requests": 0,
    "total_latency_ms": 0.0,
}


class InferenceRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=2000)
    temperature: float = Field(default=0.2, ge=0.0, le=1.0)


class InferenceResponse(BaseModel):
    request_id: str
    output: str
    model: str
    latency_ms: float


# Middleware: Request ID Tracing & Sliding-Window Rate Limiting
@app.middleware("http")
async def request_guard_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()

    METRICS["total_requests"] += 1

    # Apply rate limiting to inference endpoints
    if request.url.path.startswith("/v1/"):
        timestamps = REQUEST_LOG[client_ip]
        while timestamps and now - timestamps[0] > RATE_LIMIT_WINDOW_SEC:
            timestamps.popleft()

        if len(timestamps) >= RATE_LIMIT_MAX_REQUESTS:
            METRICS["rate_limited_requests"] += 1
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded ({RATE_LIMIT_MAX_REQUESTS} requests per {RATE_LIMIT_WINDOW_SEC}s).",
            )
        timestamps.append(now)

    start_perf = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = round((time.perf_counter() - start_perf) * 1000, 2)

    METRICS["total_latency_ms"] += elapsed_ms
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Response-Time-Ms"] = str(elapsed_ms)
    return response


# 1. Container Health Check Endpoint (Used by Docker / Render / AWS ALB)
@app.get("/health")
def health_check():
    uptime_seconds = round(time.time() - START_TIME, 2)
    return {
        "status": "healthy",
        "service": APP_NAME,
        "version": APP_VERSION,
        "uptime_seconds": uptime_seconds,
    }


# 2. Live Observability Metrics Endpoint
@app.get("/metrics")
def get_metrics():
    total = METRICS["total_requests"]
    avg_latency = round(METRICS["total_latency_ms"] / total, 2) if total > 0 else 0.0
    return {
        "total_requests": total,
        "successful_predictions": METRICS["successful_predictions"],
        "rate_limited_requests": METRICS["rate_limited_requests"],
        "average_latency_ms": avg_latency,
    }


# 3. Core AI Inference Endpoint
@app.post("/v1/predict", response_model=InferenceResponse)
async def run_prediction(payload: InferenceRequest, request: Request):
    req_start = time.perf_counter()
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))

    # Simulated inference execution (Plug in OpenAI / Groq / local model here)
    result_text = f"Processed response for: '{payload.prompt}' (temp={payload.temperature})"

    METRICS["successful_predictions"] += 1
    latency_ms = round((time.perf_counter() - req_start) * 1000, 2)

    return InferenceResponse(
        request_id=request_id,
        output=result_text,
        model="production-llm-v1",
        latency_ms=latency_ms,
    )


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("server:app", host="0.0.0.0", port=port, workers=1)
