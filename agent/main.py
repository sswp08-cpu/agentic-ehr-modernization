"""
Terminology Mapping Agent - FastAPI Application.
"""

import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, Response, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from agent.settings import get_settings
from agent.logging_config import configure_logging, get_logger
from agent.security import verify_api_key
from agent.models import (
    MapRequest,
    MapResponse,
    ErrorResponse,
    CapabilitiesResponse,
    HealthResponse,
)
from agent.mapping_service import get_mapping_service
from agent.database import get_database, close_database
from agent import metrics


# Initialize settings and logging
settings = get_settings()
configure_logging(settings.log_level)
logger = get_logger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup/shutdown."""
    # Startup
    logger.info("Starting Terminology Mapping Agent", version="1.0.0")
    
    # Initialize database
    await get_database()
    
    yield
    
    # Shutdown
    logger.info("Shutting down Terminology Mapping Agent")
    await close_database()


# Create FastAPI application
app = FastAPI(
    title="Terminology Mapping Agent",
    description="A2A agent service for clinical terminology mapping",
    version="1.0.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# Health & Metrics (No Auth Required)
# =============================================================================

@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check() -> HealthResponse:
    """
    Health check endpoint for liveness/readiness probes.
    """
    try:
        db = await get_database()
        db_count = await db.count_mappings()
        db_status = "connected"
    except Exception:
        db_status = "disconnected"
    
    service = get_mapping_service()
    
    return HealthResponse(
        status="healthy",
        database=db_status,
        cache_size=service.get_cache_size(),
    )


@app.get("/metrics", tags=["Health"])
async def prometheus_metrics() -> Response:
    """
    Prometheus metrics endpoint.
    """
    return Response(
        content=metrics.get_metrics(),
        media_type=metrics.get_metrics_content_type(),
    )


# =============================================================================
# API Endpoints (Auth Required)
# =============================================================================

@app.get(
    "/capabilities",
    response_model=CapabilitiesResponse,
    tags=["API"],
    dependencies=[Depends(verify_api_key)],
)
async def get_capabilities() -> CapabilitiesResponse:
    """
    Get the capabilities of this agent service.
    
    Returns information about supported coding systems and concepts
    for service discovery.
    """
    logger.info("Capabilities requested")
    return CapabilitiesResponse()


@app.post(
    "/map",
    response_model=MapResponse,
    responses={
        401: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
    tags=["API"],
    dependencies=[Depends(verify_api_key)],
)
async def map_code(request: MapRequest) -> MapResponse:
    """
    Map a code from one terminology system to another.
    
    The mapping uses a three-tier strategy:
    1. Check in-memory cache
    2. Query UMLS API (with retries)
    3. Fall back to local SQLite database
    """
    start_time = time.time()
    
    logger.info(
        "Map request received",
        concept=request.concept,
        source_system=request.source_system,
        source_code=request.source_code,
        target_system=request.target_system,
    )
    
    try:
        service = get_mapping_service()
        result = await service.map_code(request)
        
        # Record metrics
        latency = time.time() - start_time
        metrics.map_latency_seconds.observe(latency)
        
        status = "success" if result.success else "not_found"
        metrics.map_requests_total.labels(
            concept=request.concept,
            status=status,
        ).inc()
        
        logger.info(
            "Map request completed",
            success=result.success,
            source=result.source,
            latency_ms=round(latency * 1000, 2),
        )
        
        return result
        
    except Exception as e:
        logger.exception("Map request failed", error=str(e))
        
        metrics.map_errors_total.labels(error_type="internal").inc()
        metrics.map_requests_total.labels(
            concept=request.concept,
            status="error",
        ).inc()
        
        raise HTTPException(
            status_code=500,
            detail=f"Internal error: {str(e)}",
        )


# =============================================================================
# Main Entry Point
# =============================================================================

def main():
    """Run the FastAPI application with uvicorn."""
    import uvicorn
    
    print("=" * 60)
    print("  Terminology Mapping Agent Service")
    print("=" * 60)
    
    uvicorn.run(
        "agent.main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info",
    )


if __name__ == "__main__":
    main()
